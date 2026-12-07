# Lager kicad/adv2b.kicad_pcb: kortet fra forsiden (SVG-en i index.html) med komponentene fra krets.py,
# rutet med Freerouting. Kjøres med KiCads egen Python, som har pcbnew:
#   ~/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
#       kicad/skript/lag_kort.py [--freerouting sti/til/freerouting.jar] [--java sti/til/java]
import argparse
import math
import os
import subprocess
import sys
import uuid

import pcbnew as pn

sys.path.insert(0, os.path.dirname(__file__))
from krets import NETS, NO_CONNECT, PARTS, POWER  # noqa: E402
from sexpr import Q, dump, find, first, parse  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--freerouting", default="")
ap.add_argument("--java", default="/opt/homebrew/opt/openjdk@25/bin/java")
ap.add_argument("--passes", type=int, default=40)
args = ap.parse_args()

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "adv2b.kicad_pcb"))
KICAD = os.path.expanduser("~/Applications/KiCad/KiCad.app/Contents/SharedSupport")
NS = uuid.UUID("5a244a2e-0000-4000-8000-000000000ad2")  # samme som lag_skjema.py

S = 19.0 / 72  # mm per SVG-enhet: telyskoppen har r=72 i SVG-en og er 38 mm i virkeligheten
OX, OY = 40.0, 40.0
mm = pn.FromMM


def P(x, y):
    return pn.VECTOR2I(mm(OX + (x - 8) * S), mm(OY + (y - 8) * S))


def sym_uuid(ref):
    return str(uuid.uuid5(NS, f"sym/{ref}/1"))


board = pn.CreateEmptyBoard()
board.SetCopperLayerCount(2)
ds = board.GetDesignSettings()
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetTrackWidth(mm(0.4))
nc.SetClearance(mm(0.25))
nc.SetViaDiameter(mm(0.8))
nc.SetViaDrill(mm(0.4))
ds.SetBoardThickness(mm(1.6))

tb = board.GetTitleBlock()
tb.SetTitle("ADV-2B · 2 Bit Advent")
tb.SetRevision("A")
tb.SetDate("2026-12-07")
tb.SetCompany("advent.teinum.no")
tb.SetComment(0, "Bruksnotat AN-01")
tb.SetComment(1, "2 lag, 1,6 mm FR4, grønn loddemaske, hvitt silketrykk, ENIG")

# ---------------------------------------------------------------- kortkant: avrundet rektangel
def edge_rounded_rect(x0, y0, x1, y1, r):
    def seg(a, b):
        s = pn.PCB_SHAPE(board, pn.SHAPE_T_SEGMENT)
        s.SetStart(P(*a))
        s.SetEnd(P(*b))
        s.SetLayer(pn.Edge_Cuts)
        s.SetWidth(mm(0.1))
        board.Add(s)

    def arc(c, a0):
        pts = [(c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a))) for a in (a0, a0 + 45, a0 + 90)]
        s = pn.PCB_SHAPE(board, pn.SHAPE_T_ARC)
        s.SetArcGeometry(P(*pts[0]), P(*pts[1]), P(*pts[2]))
        s.SetLayer(pn.Edge_Cuts)
        s.SetWidth(mm(0.1))
        board.Add(s)

    seg((x0 + r, y0), (x1 - r, y0))
    seg((x1, y0 + r), (x1, y1 - r))
    seg((x1 - r, y1), (x0 + r, y1))
    seg((x0, y1 - r), (x0, y0 + r))
    arc((x1 - r, y0 + r), 270)
    arc((x1 - r, y1 - r), 0)
    arc((x0 + r, y1 - r), 90)
    arc((x0 + r, y0 + r), 180)


edge_rounded_rect(8, 8, 672, 372, 18)

# ---------------------------------------------------------------- nett
nets = {}
for name in NETS:
    ni = pn.NETINFO_ITEM(board, name if name in POWER else "/" + name)  # lokale lapper får sti i skjemaet
    board.Add(ni)
    nets[name] = ni
pin_net = {(r, p): n for n, lst in NETS.items() for r, p in lst}
for r, p in NO_CONNECT:  # samme navn som eeschema gir ukoblede pinner
    name = f"unconnected-({r}-Pin_{p}-Pad{p})" if r.startswith("J") else f"unconnected-({r}-Pad{p})"
    nets[name] = pn.NETINFO_ITEM(board, name)
    board.Add(nets[name])
    pin_net[(r, p)] = name

# ---------------------------------------------------------------- komponenter
# ref: (x, y i SVG-enheter, vinkel). Samme plassering som Blender-scenen i blender/adv2b.py.
PLACE = {
    "D1": (200, 145, 0), "D2": (480, 145, 0),
    "SW1": (90, 125, 0), "SW2": (590, 125, 0),
    "T1": (110, 212, 0), "T2": (570, 212, 0),
    "R3": (110, 258, 90), "R4": (570, 258, 90),
    "U1": (340, 306, 90), "C3": (340, 270, 0),
    "U2": (190, 345, 90), "C4": (130, 345, 0),
    "C1": (242, 345, 0), "R1": (282, 345, 0),
    "R2": (398, 345, 0), "C2": (440, 345, 0),
    "R5": (62, 190, 90), "R6": (618, 190, 90), "D3": (488, 345, 0),
    # XIAO-en ligger med USB-C ut over venstre kortkant. J3 er raden med 5V, J2 raden med D0.
    "J3": (48, 246.1, 90), "J2": (48, 303.9, 90),
    "R9": (160, 285, 0), "R10": (210, 285, 0), "R7": (150, 310, 0), "T3": (205, 312, 0),
    "R11": (420, 285, 0), "R12": (470, 285, 0), "R8": (430, 310, 0), "T4": (485, 312, 0),
    "BZ1": (622, 292, 0), "R14": (560, 312, 0),
    "J4": (340, 168, 90), "D4": (340, 196, 0), "R13": (340, 243, 0),
    "H1": (36, 36, 0), "H2": (644, 36, 0), "H3": (36, 344, 0), "H4": (644, 344, 0),
}

for ref, (lib_id, value, fpid, desc) in PARTS.items():
    lib, name = fpid.split(":")
    fp = pn.FootprintLoad(f"{KICAD}/footprints/{lib}.pretty", name)
    fp.SetFPID(pn.LIB_ID(lib, name))
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetField("Description", desc)
    fp.SetPath(pn.KIID_PATH("/" + sym_uuid(ref)))
    board.Add(fp)
    x, y, a = PLACE[ref]
    fp.SetOrientationDegrees(a)
    fp.SetPosition(pn.VECTOR2I(0, 0))
    pads = list(fp.Pads())
    cx = sum(p.GetPosition().x for p in pads) / len(pads)
    cy = sum(p.GetPosition().y for p in pads) / len(pads)
    target = P(x, y)
    fp.SetPosition(pn.VECTOR2I(int(target.x - cx), int(target.y - cy)))
    for p in pads:
        n = pin_net.get((ref, p.GetNumber()))
        if n:
            p.SetNet(nets[n])
            if n.startswith("unconnected-"):
                p.SetPinType("no_connect")
            # TO-92-pinnene og de jordede inngangene på U2 står for tett for termiske eiker
            if n == "GND" and ref in ("T1", "T2", "T3", "T4", "U2"):
                p.SetLocalZoneConnection(pn.ZONE_CONNECTION_FULL)
    if ref.startswith("H") or ref in ("J2", "J3"):  # J2 og J3 er merket «XIAO ESP32-C3» i silketrykket
        fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)

# ---------------------------------------------------------------- telyskoppene
# Ingen spor eller vias på F.Cu under koppene: der går den eksponerte kobberringen.
def circle_poly(c, r, n=48):
    return [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def zone(points, layer, net=None, rule=False, name=""):
    z = pn.ZONE(board)
    z.SetLayer(layer)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in points:
        v = P(x, y)
        ol.Append(v.x, v.y)
    if rule:
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        z.SetZoneName(name)
    else:
        z.SetNet(net)
        z.SetMinThickness(mm(0.25))
        z.SetLocalClearance(mm(0.4))
        z.SetThermalReliefGap(mm(0.4))
        z.SetThermalReliefSpokeWidth(mm(0.5))
        z.SetPadConnection(pn.ZONE_CONNECTION_THERMAL)
        z.SetZoneName(name)
    board.Add(z)
    return z


for cx in (200, 480):
    zone(circle_poly((cx, 145), 92), pn.F_Cu, rule=True, name=f"telyskopp {cx}")

# Freerouting legger gjerne spor helt ute ved kortkanten: hold en stripe på 1,2 mm fri på begge sider.
K = 1.2 / S
for layer in (pn.F_Cu, pn.B_Cu):
    for x0, y0, x1, y1 in ((8, 8, 672, 8 + K), (8, 372 - K, 672, 372), (8, 8, 8 + K, 372), (672 - K, 8, 672, 372)):
        zone([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], layer, rule=True, name="kortkant")

# ---------------------------------------------------------------- silketrykk
def text(s, x, y, h, just="c", thick=None, layer=pn.F_SilkS):
    t = pn.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(P(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pn.VECTOR2I(mm(h), mm(h)))
    t.SetTextThickness(mm(thick or max(0.15, h * 0.15)))
    t.SetHorizJustify({"c": pn.GR_TEXT_H_ALIGN_CENTER, "l": pn.GR_TEXT_H_ALIGN_LEFT, "r": pn.GR_TEXT_H_ALIGN_RIGHT}[just])
    t.SetVertJustify(pn.GR_TEXT_V_ALIGN_BOTTOM)
    board.Add(t)
    return t


def silk_circle(c, r, w=0.15):
    s = pn.PCB_SHAPE(board, pn.SHAPE_T_CIRCLE)
    s.SetCenter(P(*c))
    s.SetEnd(P(c[0] + r, c[1]))
    s.SetLayer(pn.F_SilkS)
    s.SetWidth(mm(w))
    board.Add(s)


def poly(points, layer):
    s = pn.PCB_SHAPE(board, pn.SHAPE_T_POLY)
    s.SetPolyPoints([P(x, y) for x, y in points])
    s.SetLayer(layer)
    s.SetFilled(True)
    s.SetWidth(0)
    board.Add(s)


text("2 Bit Advent", 340, 122, 2.2, thick=0.35)
text("rev. A · ikke rør flammen", 340, 138, 1.0)
text("D1 · Q1 · 2¹", 200, 250, 1.8)
text("D2 · Q0 · 2⁰", 480, 250, 1.8)
text("CLK", 90, 96, 1.6)
text("søndag", 90, 82, 1.2)
text("RST", 590, 96, 1.6)
text("25. des", 590, 82, 1.2)
text("NISSE_DETECT", 340, 222, 1.0)
for i, t in enumerate(("+", "UT", "−")):
    text(t, 340 + (i - 1) * 2.54 / S, 159, 1.0)
text("XIAO ESP32-C3", 48, 273, 1.0)
text("← USB-C, 5 V", 48, 283, 1.0)
text("made with ♥ and off-by-one", 640, 366, 1.2, just="r")
text("ADV-2B · rev. A · advent.teinum.no/diy", 340, 28, 1.0)
star = [(0, -9), (2.6, -2.6), (9, -2.6), (3.9, 1.9), (5.8, 8.4), (0, 4.5), (-5.8, 8.4), (-3.9, 1.9), (-9, -2.6), (-2.6, -2.6)]
for sx, sy, k in ((340, 60, 1.0), (316, 76, 0.75), (364, 76, 0.75)):
    poly([(sx + px * k, sy + py * k) for px, py in star], pn.F_SilkS)
for cx in (200, 480):
    silk_circle((cx, 145), 72)  # telyskoppen, 38 mm

pn.SaveBoard(OUT, board)
print("plassert:", OUT)

# ---------------------------------------------------------------- ruting
if args.freerouting:
    dsn = OUT.replace(".kicad_pcb", ".dsn")
    ses = OUT.replace(".kicad_pcb", ".ses")
    if not pn.ExportSpecctraDSN(board, dsn):
        raise SystemExit("DSN-eksport feilet")
    subprocess.run([args.java, "-jar", args.freerouting, "-de", dsn, "-do", ses, "-mp", str(args.passes),
                    "--gui.enabled=false"], check=True)
    if not pn.ImportSpecctraSES(board, ses):
        raise SystemExit("SES-import feilet")
    os.remove(dsn)
    os.remove(ses)
    print("rutet med Freerouting")

# ---------------------------------------------------------------- GND-flater og kobberringen
outline = [(8 + 0.5, 8 + 0.5), (672 - 0.5, 8 + 0.5), (672 - 0.5, 372 - 0.5), (8 + 0.5, 372 - 0.5)]
zone(outline, pn.F_Cu, nets["GND"], name="GND F")
zone(outline, pn.B_Cu, nets["GND"], name="GND B")
for cx in (200, 480):
    for layer in (pn.F_Cu, pn.F_Mask):  # eksponert ENIG-ring rundt koppen, som på forsiden
        s = pn.PCB_SHAPE(board, pn.SHAPE_T_CIRCLE)
        s.SetCenter(P(cx, 145))
        s.SetEnd(P(cx + 84, 145))
        s.SetWidth(mm(6 * S))
        s.SetLayer(layer)
        board.Add(s)
pn.ZONE_FILLER(board).Fill(board.Zones())
pn.SaveBoard(OUT, board)

# ---------------------------------------------------------------- hjertet: KiCad-fonten har det ikke
pcb = parse(open(OUT).read())
for t in find(pcb, "gr_text"):
    if "♥" in t[1]:
        f = first(first(t, "effects"), "font")
        f.insert(1, ["face", Q("Menlo")])
        f.append(["bold", "yes"])
open(OUT, "w").write(dump(pcb) + "\n")
print("ferdig:", OUT)
