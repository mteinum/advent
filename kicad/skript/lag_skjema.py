# Lager kicad/adv2b.kicad_sch fra krets.py med symbolene fra KiCads egne biblioteker.
# Hver pinne får en nettlapp (eller et VCC/GND-symbol) rett på pinneenden, så skjemaet er
# lett å lese som koblingsliste og alltid stemmer med kortet.
#   python3 kicad/skript/lag_skjema.py
import copy
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(__file__))
from krets import NETS, NO_CONNECT, PARTS, POWER  # noqa: E402
from sexpr import Q, dump, find, first, parse  # noqa: E402

KICAD = os.path.expanduser("~/Applications/KiCad/KiCad.app/Contents/SharedSupport")
OUT = os.path.join(os.path.dirname(__file__), "..", "adv2b.kicad_sch")
NS = uuid.UUID("5a244a2e-0000-4000-8000-000000000ad2")  # faste UUID-er, så diffene blir små


def uid(*k):
    return Q(str(uuid.uuid5(NS, "/".join(map(str, k)))))


ROOT = uid("rot")
_libs = {}


def lib_symbol(lib_id):
    lib, name = lib_id.split(":")
    if lib not in _libs:
        _libs[lib] = parse(open(f"{KICAD}/symbols/{lib}.kicad_sym").read())
    syms = {s[1]: s for s in find(_libs[lib], "symbol")}
    s = copy.deepcopy(syms[name])
    ext = first(s, "extends")
    if ext:  # 74HC74 arver tegningen fra 74LS74: flat den ut slik eeschema gjør
        parent = copy.deepcopy(syms[ext[1]])
        own = {p[1]: p for p in find(s, "property")}
        for i, c in enumerate(parent):
            if isinstance(c, list) and c[0] == "property" and c[1] in own:
                parent[i] = own.pop(c[1])
            elif isinstance(c, list) and c[0] == "symbol":
                c[1] = Q(name + c[1][len(ext[1]):])
        s = parent
    s[1] = Q(lib_id)
    return s


def pins(sym, unit):
    name = sym[1].split(":")[1]
    out = []
    for sub in find(sym, "symbol"):
        u, st = (int(v) for v in sub[1][len(name) + 1:].split("_"))
        if u in (0, unit) and st in (0, 1):
            for p in find(sub, "pin"):
                at = first(p, "at")
                out.append((first(p, "number")[1], float(at[1]), float(at[2]), int(float(at[3]))))
    return out


def units(sym):
    name = sym[1].split(":")[1]
    return max(int(s[1][len(name) + 1:].split("_")[0]) for s in find(sym, "symbol"))


def font(size=1.27, hide=False, justify=None):
    e = ["effects", ["font", ["size", size, size]]]
    if justify:
        e.append(["justify", *justify])
    if hide:
        e.append(["hide", "yes"])
    return e


def r2(v):
    return round(v, 2)


net_of = {(r, p): n for n, lst in NETS.items() for r, p in lst}
nc = set(NO_CONNECT)
lib = {}
items = []
counter = {"pwr": 0, "flg": 0}
seen = set()


def instance(lib_id, ref, value, x, y, unit=1, footprint="", desc="", rot=0, key=None):
    sym = lib.setdefault(lib_id, lib_symbol(lib_id))
    key = key or (ref, unit)
    s = ["symbol", ["lib_id", Q(lib_id)], ["at", r2(x), r2(y), rot], ["unit", unit],
         ["exclude_from_sim", "no"], ["in_bom", "no" if ref.startswith("#") else first(sym, "in_bom")[1]],
         ["on_board", "no" if ref.startswith("#") else "yes"], ["dnp", "no"], ["uuid", uid("sym", *key)]]
    vals = {"Reference": ref, "Value": value, "Footprint": footprint, "Datasheet": "~", "Description": desc}
    for p in find(sym, "property"):
        if p[1] not in vals:
            continue
        at = first(p, "at")
        hidden = p[1] in ("Footprint", "Datasheet", "Description") or ref.startswith("#") and p[1] == "Reference"
        s.append(["property", Q(p[1]), Q(vals[p[1]]), ["at", r2(x + float(at[1])), r2(y - float(at[2])), int(float(at[3]))],
                  font(hide=hidden)])
    for n, *_ in pins(sym, unit):
        s.append(["pin", Q(n), ["uuid", uid("pin", *key, n)]])
    s.append(["instances", ["project", Q("adv2b"), ["path", Q("/" + ROOT), ["reference", Q(ref)], ["unit", unit]]]])
    items.append(s)
    return sym


def power(net, x, y, rot):
    counter["pwr"] += 1
    instance(f"power:{net}", f"#PWR{counter['pwr']:03d}", net, x, y, rot=rot, key=("pwr", counter["pwr"]))


def flag(x, y):
    counter["flg"] += 1
    instance("power:PWR_FLAG", f"#FLG{counter['flg']:02d}", "PWR_FLAG", x, y, key=("flg", counter["flg"]))


def place(ref, unit, x, y):
    lib_id, value, fp, desc = PARTS[ref]
    sym = instance(lib_id, ref, value, x, y, unit, fp, desc)
    for n, px, py, a in pins(sym, unit):
        X, Y = r2(x + px), r2(y - py)
        seen.add((ref, n))
        if (ref, n) in nc:
            items.append(["no_connect", ["at", X, Y], ["uuid", uid("nc", ref, n)]])
            continue
        net = net_of.get((ref, n))
        if net is None:
            raise SystemExit(f"{ref} pinne {n} er ikke koblet")
        # Pinnen peker innover mot symbolet: lappen skal ut den andre veien
        out = {0: 180, 180: 0, 90: 270, 270: 90}[a]
        if net in POWER:
            # GND-symbolet peker ned og VCC opp ved rotasjon 0
            rot = {"GND": {270: 0, 90: 180, 180: 270, 0: 90}, "VCC": {90: 0, 270: 180, 0: 270, 180: 90}}[net][out]
            power(net, X, Y, rot)
        else:
            just = {0: ["left", "bottom"], 180: ["right", "bottom"], 90: ["left", "bottom"], 270: ["right", "bottom"]}[out]
            items.append(["label", Q(net), ["at", X, Y, out], ["fields_autoplaced", "yes"],
                          font(justify=just), ["uuid", uid("lbl", ref, n)]])


def g(n):
    return n * 2.54


# Plassering i skjemaet (A4). Rekkefølgen følger figur 1 og 2 i AN-01.
place("R1", 1, g(18), g(11))
place("C1", 1, g(23), g(24))
place("SW1", 1, g(16), g(30))
place("R5", 1, g(26), g(31))
place("U2", 1, g(32), g(20))
place("U1", 1, g(48), g(20))
place("U1", 2, g(66), g(20))
place("R2", 1, g(18), g(39))
place("C2", 1, g(23), g(50))
place("SW2", 1, g(16), g(56))
place("R6", 1, g(26), g(57))
place("D3", 1, g(27), g(40))
for i, (r, t, d) in enumerate((("R3", "T1", "D1"), ("R4", "T2", "D2"))):
    x = g(86 + 16 * i)
    place(r, 1, x, g(9))
    place(d, 1, x, g(18))
    place(t, 1, x - g(2), g(27))
place("U1", 3, g(46), g(42))
place("U2", 7, g(58), g(42))
place("C3", 1, g(68), g(42))
place("C4", 1, g(74), g(42))
for k in range(4):
    place(f"H{k + 1}", 1, g(84 + 6 * k), g(42))
# Modulen og NISSE_DETECT, til høyre på arket
J3_AT = (g(140), g(16))
place("J2", 1, g(124), g(16))
place("J3", 1, *J3_AT)
place("T3", 1, g(122), g(34))
place("R7", 1, g(132), g(34))
place("T4", 1, g(144), g(34))
place("R8", 1, g(154), g(34))
place("R9", 1, g(124), g(48))
place("R10", 1, g(132), g(48))
place("R11", 1, g(146), g(48))
place("R12", 1, g(154), g(48))
place("J4", 1, g(124), g(62))
place("D4", 1, g(140), g(62))
place("R13", 1, g(150), g(62))
place("R14", 1, g(124), g(74))
place("BZ1", 1, g(134), g(74))
for k, u in enumerate(range(2, 7)):
    place("U2", u, g(32 + 12 * k), g(56))

# PWR_FLAG: J3 er en passiv kontakt, så ERC trenger å vite at 5V og GND på XIAO-en driver VCC og GND
for n, px, py, a in pins(lib["Connector_Generic:Conn_01x07"], 1):
    if n in ("1", "2"):
        flag(r2(J3_AT[0] + px), r2(J3_AT[1] - py))

missing = {k for k in net_of if k not in seen}
if missing:
    raise SystemExit(f"Ikke plassert: {sorted(missing)}")

notes = [
    ("ADV-2B · 2-bit adventsregister · bruksnotat AN-01", g(6), g(64), 2.0),
    ("PRE på begge vippene (pinne 4 og 10) til VCC. Ubrukte innganger på 74HC14 til GND.", g(6), g(67), 1.5),
    ("C2 gir power-on reset, så registeret starter i 00. D3 tømmer C2 når strømmen går. 100 nF tett ved hver brikke.", g(6), g(69), 1.5),
    ("D1 = venstre lys (Q1, 2¹), D2 = høyre (Q0, 2⁰).", g(6), g(71), 1.5),
    ("made with ♥ and off-by-one", g(6), g(73.5), 1.5),
    ("Klokkemodulen XIAO ESP32-C3 i J2 og J3 gir 5 V fra USB-C. T3 og T4 står over knappene og trykker for modulen.", g(108), g(4), 1.5),
    ("XIAO sett ovenfra med USB opp: J2 er venstre rad (D0 øverst), J3 er høyre rad (5V øverst).", g(108), g(6), 1.5),
    ("R9–R12 deler Q0 og Q1 ned fra 5 V til 3,4 V. NISSE_DETECT: AM312 i J4, rød lysdiode D4.", g(108), g(8), 1.5),
]
for i, (t, x, y, s) in enumerate(notes):
    eff = font(s, justify=["left", "bottom"])
    if "♥" in t:  # KiCad-fonten har ikke hjerte
        eff[1].insert(1, ["face", Q("Menlo")])
    items.append(["text", Q(t), ["exclude_from_sim", "no"], ["at", r2(x), r2(y), 0], eff, ["uuid", uid("note", i)]])

sch = ["kicad_sch", ["version", "20250114"], ["generator", Q("eeschema")], ["generator_version", Q("9.0")],
       ["uuid", ROOT], ["paper", Q("A3")],
       ["title_block", ["title", Q("ADV-2B · 2 Bit Advent")], ["date", Q("2026-12-07")], ["rev", Q("A")],
        ["company", Q("advent.teinum.no")], ["comment", 1, Q("74HC74 + 74HC14, strøm og klokke fra XIAO ESP32-C3")],
        ["comment", 2, Q("Bruksnotat AN-01, https://advent.teinum.no/diy")]],
       ["lib_symbols", *lib.values()], *items,
       ["sheet_instances", ["path", Q("/"), ["page", Q("1")]]], ["embedded_fonts", "no"]]
open(OUT, "w").write(dump(sch) + "\n")
print("skrev", os.path.normpath(OUT), len(items), "elementer")
