# ADV-2B i Blender: kretskortet fra forsiden bygget slik bruksnotatet AN-01 beskriver det,
# med 74HC74, 74HC14, 2N7000, knapper og LED-telys. Kjøres av render.applescript:
#   Blender -b --factory-startup -P blender/adv2b.py -- --state 11 --out blender/render/adv2b-11.png
# Tilstander: xx, 00, 01, 10, 11 og jul (begge lys + NISSE_DETECT).
# Med --kort brukes kortet fra KiCad (kicad/adv2b.kicad_pcb); uten tegnes det for hånd etter forsiden.
# Koordinatene er de samme som SVG-en i index.html (viewBox 680x380), skalert så telyset er 38 mm.
import argparse
import math
import re
import sys

import bmesh
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--state", default="11", choices=["xx", "00", "01", "10", "11", "jul"])
ap.add_argument("--out", default="")
ap.add_argument("--blend", default="")
ap.add_argument("--samples", type=int, default=256)
ap.add_argument("--res", default="1600x1000")
ap.add_argument("--view", default="front", choices=["front", "top", "low"])
ap.add_argument("--kort", default="", help="GLB fra kicad-cli pcb export glb")
args = ap.parse_args(argv)

STATE = args.state
Q1, Q0 = (1, 1) if STATE == "jul" else (0, 0) if STATE == "xx" else (int(STATE[0]), int(STATE[1]))
NISSE = STATE == "jul"
lit_any = Q1 or Q0 or NISSE

MM = 0.001
S = 19.0 * MM / 72  # SVG-enhet i meter: telyskoppen har r=72 i SVG-en og 19 mm i virkeligheten


def P(x, y, z=0.0):
    return Vector(((x - 340) * S, (190 - y) * S, z))


# ---------------------------------------------------------------- scene
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
scene = bpy.context.scene
col = scene.collection


def link(ob, parent=None):
    col.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob


def empty(name, loc, rot_z=0.0):
    e = link(bpy.data.objects.new(name, None))
    e.location = loc
    e.rotation_euler.z = rot_z
    return e


# ---------------------------------------------------------------- materialer
def mat(name, color, rough=0.5, metal=0.0, **kw):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for k, v in kw.items():
        sock = b.inputs[k.replace("_", " ")]
        if isinstance(v, tuple) and len(v) == 3 and len(sock.default_value) == 4:
            v = (*v, 1)
        sock.default_value = v
    return m


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


M = {
    "mask": mat("loddemaske", srgb("#0b5a34"), 0.32, Coat_Weight=0.6, Coat_Roughness=0.15),
    "trace": mat("leder under maske", srgb("#1b7a47"), 0.28, Coat_Weight=0.6, Coat_Roughness=0.15),
    "fr4": mat("FR4", srgb("#c9c08a"), 0.7),
    "enig": mat("ENIG", (0.93, 0.72, 0.36), 0.22, 1.0),
    "silk": mat("silketrykk", srgb("#eef0e6"), 0.65),
    "epoxy": mat("epoksy", srgb("#1b1d1c"), 0.5),
    "mark": mat("lasermerking", srgb("#9a9a94"), 0.7),
    "tin": mat("tinn", (0.78, 0.78, 0.76), 0.28, 1.0),
    "alu": mat("aluminium", (0.86, 0.87, 0.88), 0.2, 1.0, Anisotropic=0.6),
    "wax": mat("telys", srgb("#fbf8f1"), 0.45, Subsurface_Weight=0.6, Subsurface_Radius=(1.0, 0.6, 0.35)),
    "black": mat("svart plast", (0.02, 0.02, 0.02), 0.45),
    "res": mat("motstand", srgb("#d9c39a"), 0.45),
    "cap1u": mat("1 µF", srgb("#c8901e"), 0.35),
    "cap100n": mat("100 nF", srgb("#2f5d9a"), 0.35),
    "capclk": mat("CLK-knapp", srgb("#ffb547"), 0.35),
    "caprst": mat("RST-knapp", srgb("#c8322b"), 0.35),
    "brass": mat("messing", (0.85, 0.62, 0.3), 0.3, 1.0),
    "steel": mat("stål", (0.75, 0.75, 0.77), 0.3, 1.0),
    "pcbJ1": mat("breakout", (0.04, 0.03, 0.08), 0.35, Coat_Weight=0.5),
}
BAND = {k: mat("ring " + k, srgb(v), 0.4) for k, v in {
    "brun": "#6b3a1e", "svart": "#111111", "gul": "#e0b000", "fiolett": "#6a2c91",
    "oransje": "#e0661b", "gull": "#b8923a"}.items()}


def glow(name, color, strength, lit):
    """Lysende plast: matt og blek når den er av, varm emisjon når den er på."""
    m = mat(name, color if lit else (0.92, 0.9, 0.86), 0.35,
            Subsurface_Weight=0.0 if lit else 0.4, Transmission_Weight=0.0 if lit else 0.35)
    b = m.node_tree.nodes["Principled BSDF"]
    if lit:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


# ---------------------------------------------------------------- geometri
def mesh_obj(name, bm, material, parent=None, smooth_angle=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new(name, me), parent)
    if material:
        me.materials.append(material)
    if smooth_angle is not None:
        _auto_smooth(ob, smooth_angle)
    return ob


def _auto_smooth(ob, angle):
    me = ob.data
    for p in me.polygons:
        p.use_smooth = True
    # Skarpe kanter over vinkelen: marker dem slik at flatene forblir flate
    bm = bmesh.new()
    bm.from_mesh(me)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > angle:
            e.smooth = False
    bm.to_mesh(me)
    bm.free()


def box(name, size, loc, material, parent=None, bevel=0.0, segs=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) + Vector(loc)
    ob = mesh_obj(name, bm, material, parent)
    if bevel:
        m = ob.modifiers.new("fas", "BEVEL")
        m.width = bevel
        m.segments = segs
        m.limit_method = "NONE"
        _auto_smooth(ob, 0.6)
    return ob


def cyl(name, r, z0, z1, material, parent=None, loc=(0, 0), segs=48, prof=None, top=True, bottom=True):
    """Sylinder langs Z. prof(theta) gir radiusfaktor (bølget telyskopp)."""
    bm = bmesh.new()
    rings = []
    for z in (z0, z1):
        ring = []
        for i in range(segs):
            t = 2 * math.pi * i / segs
            k = prof(t) if prof else 1.0
            ring.append(bm.verts.new((loc[0] + r * k * math.cos(t), loc[1] + r * k * math.sin(t), z)))
        rings.append(ring)
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    if bottom:
        bm.faces.new(list(reversed(rings[0])))
    if top:
        bm.faces.new(rings[1])
    ob = mesh_obj(name, bm, material, parent)
    _auto_smooth(ob, 0.7)
    return ob


def ring(name, r0, r1, z0, z1, material, parent=None, loc=(0, 0), segs=64):
    bm = bmesh.new()
    v = [[[bm.verts.new((loc[0] + r * math.cos(2 * math.pi * i / segs),
                         loc[1] + r * math.sin(2 * math.pi * i / segs), z))
           for i in range(segs)] for z in (z0, z1)] for r in (r0, r1)]
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((v[1][0][i], v[1][0][j], v[1][1][j], v[1][1][i]))  # yttervegg
        bm.faces.new((v[0][1][i], v[0][1][j], v[0][0][j], v[0][0][i]))  # innervegg
        bm.faces.new((v[0][1][i], v[1][1][i], v[1][1][j], v[0][1][j]))  # topp
        bm.faces.new((v[0][0][j], v[1][0][j], v[1][0][i], v[0][0][i]))  # bunn
    ob = mesh_obj(name, bm, material, parent)
    _auto_smooth(ob, 0.7)
    return ob


def sphere(name, scale, loc, material, parent=None, shape=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        if shape:
            x, y, z = shape(x, y, z)
        v.co = Vector((x * scale[0], y * scale[1], z * scale[2])) + Vector(loc)
    ob = mesh_obj(name, bm, material, parent)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def rounded_rect(x0, y0, x1, y1, r, n=12):
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def slab(name, pts, z0, z1, material, parent=None):
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in pts]
    top = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    return mesh_obj(name, bm, material, parent)


FONT = bpy.data.fonts.load("/System/Library/Fonts/Menlo.ttc")


def text(body, x, y, size, material=None, align="CENTER", z=0.00004, parent=None, loc=None, rot=None):
    cu = bpy.data.curves.new("tekst", "FONT")
    cu.body = body
    cu.font = FONT
    cu.size = size
    cu.align_x = align
    cu.extrude = 0.000012
    ob = link(bpy.data.objects.new("silk " + body, cu), parent)
    ob.location = loc if loc is not None else P(x, y, z)
    if rot:
        ob.rotation_euler = rot
    ob.data.materials.append(material or M["silk"])
    return ob


def svg_path(d):
    """Bare M/H/V/L, som sporene i index.html."""
    tok = re.findall(r"[MHVL]|-?[\d.]+", d)
    pts, i, cur, cmd = [], 0, (0, 0), None
    while i < len(tok):
        if tok[i] in "MHVL":
            cmd = tok[i]
            i += 1
        if cmd in "ML":
            cur = (float(tok[i]), float(tok[i + 1]))
            i += 2
        elif cmd == "H":
            cur = (float(tok[i]), cur[1])
            i += 1
        elif cmd == "V":
            cur = (cur[0], float(tok[i]))
            i += 1
        pts.append(cur)
    return pts


def trace(d, width=5):
    cu = bpy.data.curves.new("spor", "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("POLY")
    pts = svg_path(d)
    sp.points.add(len(pts) - 1)
    for p, (x, y) in zip(sp.points, pts):
        p.co = (*P(x, y), 1)
    cu.bevel_depth = width * S / 2
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    ob = link(bpy.data.objects.new("spor", cu))
    ob.scale.z = 0.05  # flatt: kobber under loddemaske
    ob.data.materials.append(M["trace"])
    return ob


# ---------------------------------------------------------------- kortet
T = 1.6 * MM
def handmade_board():
    """Kortet tegnet etter SVG-en på forsiden, for når KiCad-modellen mangler."""
    board = slab("kretskort", [tuple(P(x, y))[:2] for x, y in rounded_rect(8, 8, 672, 372, 18)], -T, 0, M["mask"])
    for x, y in HOLES:
        cut = cyl("hull", 6 * S, -T - MM, MM, None, loc=P(x, y)[:2], segs=32)
        cut.hide_render = True
        cut.display_type = "WIRE"
        b = board.modifiers.new("hull", "BOOLEAN")
        b.object = cut
        b.solver = "EXACT"
        ring("monteringshull", 6 * S, 11 * S, -T - 0.035 * MM, 0.035 * MM, M["enig"], loc=P(x, y)[:2])

    for d in ("M300 300 H230 L200 270 V230", "M380 300 H450 L480 270 V230",
              "M300 316 H120 L90 286 V120", "M380 316 H560 L590 286 V120",
              "M268 76 V100 L248 120", "M548 76 V100 L528 120", "M340 203 V260 L360 278"):
        trace(d)

    # Kobberringene rundt telyskoppene og loddeøyene der knappene sitter
    for cx in (200, 480):
        ring("kobberring", 81 * S, 87 * S, 0, 0.035 * MM, M["enig"], loc=P(cx, 145)[:2], segs=128)

    # ---------------------------------------------------------------- silketrykk
    star = [(0, -9), (2.6, -2.6), (9, -2.6), (3.9, 1.9), (5.8, 8.4), (0, 4.5), (-5.8, 8.4), (-3.9, 1.9), (-9, -2.6), (-2.6, -2.6)]
    for sx, sy, k in ((340, 60, 1.0), (316, 76, 0.75), (364, 76, 0.75)):
        slab("stjerne", [tuple(P(sx + px * k, sy + py * k))[:2] for px, py in reversed(star)], 0, 0.00004, M["silk"])

    text("2 Bit Advent", 340, 120, 17 * S)
    text("rev. A · ikke rør flammen", 340, 140, 11 * S)
    text("D1 · Q1 · 2¹", 200, 252, 14 * S)
    text("D2 · Q0 · 2⁰", 480, 252, 14 * S)
    text("CLK", 90, 100, 12 * S)
    text("søndag", 90, 84, 11 * S)
    text("RST", 590, 100, 12 * S)
    text("25. des", 590, 84, 11 * S)
    text(str(Q1), 268, 54, 11 * S)
    text(str(Q0), 548, 54, 11 * S)
    text("NISSE_DETECT", 340, 226, 10 * S)
    text("made with ♥ and off-by-one", 640, 364, 10 * S, align="RIGHT")
    text("U1", 340, 342, 11 * S)
    for t, x, y, a in (("U2", 190, 324, "CENTER"), ("C4", 130, 324, "CENTER"), ("C1", 238, 324, "CENTER"),
                       ("R1", 278, 324, "CENTER"), ("R2", 402, 324, "CENTER"), ("C2", 442, 324, "CENTER"),
                       ("C3", 476, 324, "CENTER"), ("T1", 132, 220, "LEFT"), ("R3", 126, 268, "LEFT"),
                       ("T2", 548, 220, "RIGHT"), ("R4", 554, 268, "RIGHT"), ("J1 5V", 648, 230, "CENTER"),
                       ("SW1", 90, 150, "CENTER"), ("SW2", 590, 150, "CENTER")):
        text(t, x, y, 8 * S, align=a)


# ---------------------------------------------------------------- komponenter
def pad(parent, x, y):
    cyl("loddeøye", 0.85 * MM, 0, 0.035 * MM, M["enig"], parent, loc=(x, y), segs=24)
    cyl("lodding", 0.55 * MM, 0.035 * MM, 0.25 * MM, M["tin"], parent, loc=(x, y), segs=16)


def dip14(name, x, y, mark1, mark2):
    e = empty(name, P(x, y))
    L, W, H, z0 = 19.3 * MM, 6.35 * MM, 3.3 * MM, 0.6 * MM
    body = box(name + " hus", (L, W, H), (0, 0, z0 + H / 2), M["epoxy"], e, bevel=0.25 * MM)
    notch = cyl("hakk", 1.0 * MM, z0 + H - 0.6 * MM, z0 + H + MM, None, e, loc=(-L / 2, 0), segs=24)
    dimple = cyl("pinne 1", 0.45 * MM, z0 + H - 0.15 * MM, z0 + H + MM, None, e, loc=(-L / 2 + 1.6 * MM, -W / 2 + 1.3 * MM), segs=24)
    for c in (notch, dimple):
        c.hide_render = True
        c.display_type = "WIRE"
        b = body.modifiers.new("kutt", "BOOLEAN")
        b.object = c
        b.solver = "EXACT"
    for i in range(7):
        px = (i - 3) * 2.54 * MM
        for s in (-1, 1):
            box("ben", (0.5 * MM, 0.75 * MM, 0.25 * MM), (px, s * (W / 2 + 0.3 * MM), z0 + 1.0 * MM), M["tin"], e)
            box("ben", (0.5 * MM, 0.25 * MM, z0 + 1.1 * MM), (px, s * 3.81 * MM, (z0 + 1.1 * MM) / 2), M["tin"], e)
            pad(e, px, s * 3.81 * MM)
    top = z0 + H + 0.00001
    text(mark1, 0, 0, 1.7 * MM, M["mark"], parent=e, loc=Vector((-0.5 * MM, -0.3 * MM, top)))
    text(mark2, 0, 0, 1.1 * MM, M["mark"], parent=e, loc=Vector((-0.5 * MM, -2.0 * MM, top)))


def to92(name, x, y, rot=0.0):
    e = empty(name, P(x, y), rot)
    z0 = 3.0 * MM
    body = cyl(name + " hus", 2.4 * MM, z0, z0 + 4.6 * MM, M["epoxy"], e, segs=48)
    cut = box("flate", (6 * MM, 3 * MM, 8 * MM), (0, -1.1 * MM - 1.5 * MM, z0 + 2.3 * MM), None, e)
    cut.hide_render = True
    cut.display_type = "WIRE"
    b = body.modifiers.new("flate", "BOOLEAN")
    b.object = cut
    b.solver = "EXACT"
    text("N7000", 0, 0, 0.75 * MM, M["mark"], parent=e, loc=Vector((0, -1.11 * MM, z0 + 3.0 * MM)), rot=(math.pi / 2, 0, 0))
    for i in (-1, 0, 1):
        box("ben", (0.42 * MM, 0.38 * MM, z0), (i * 1.27 * MM, 0, z0 / 2), M["tin"], e)
        pad(e, i * 1.27 * MM, 0)


def resistor(name, x, y, bands, rot=0.0):
    e = empty(name, P(x, y), rot)
    zc, r, half = 1.6 * MM, 1.15 * MM, 3.15 * MM
    body = cyl(name, r, -half, half, M["res"], e, segs=40)
    body.rotation_euler.y = math.pi / 2
    body.location.z = zc
    bv = body.modifiers.new("ender", "BEVEL")
    bv.width = 0.6 * MM
    bv.segments = 5
    for k, (bx, c) in enumerate(zip((-1.9, -1.1, -0.3, 1.9), bands)):
        bnd = cyl("ring", r * 1.01, bx * MM - 0.3 * MM, bx * MM + 0.3 * MM, BAND[c], e, segs=40, top=False, bottom=False)
        bnd.rotation_euler.y = math.pi / 2
        bnd.location.z = zc
    lead = 5.08 * MM
    for s in (-1, 1):
        w = cyl("ledning", 0.3 * MM, half, lead, M["tin"], e, segs=12)
        w.rotation_euler.y = math.pi / 2
        w.location = (0, 0, zc)
        if s < 0:
            w.rotation_euler.y = -math.pi / 2
        cyl("ledning", 0.3 * MM, 0, zc, M["tin"], e, loc=(s * lead, 0), segs=12)
        sphere("bøy", (0.3 * MM,) * 3, (s * lead, 0, zc), M["tin"], e)
        pad(e, s * lead, 0)


def capacitor(name, x, y, material):
    e = empty(name, P(x, y))
    sphere(name, (2.1 * MM, 1.25 * MM, 2.3 * MM), (0, 0, 4.4 * MM), material, e,
           shape=lambda x, y, z: (x * (1 - 0.12 * z), y, z))
    for s in (-1, 1):
        cyl("ben", 0.25 * MM, 0, 3.0 * MM, M["tin"], e, loc=(s * 1.27 * MM, 0), segs=12)
        pad(e, s * 1.27 * MM, 0)


def tact(name, x, y, capmat):
    e = empty(name, P(x, y))
    box("hus", (6 * MM, 6 * MM, 3.4 * MM), (0, 0, 1.7 * MM), M["black"], e, bevel=0.2 * MM)
    box("ramme", (6.2 * MM, 6.2 * MM, 0.3 * MM), (0, 0, 3.55 * MM), M["steel"], e, bevel=0.1 * MM)
    c = cyl("knapp", 1.9 * MM, 3.7 * MM, 5.9 * MM, capmat, e, segs=40)
    bv = c.modifiers.new("fas", "BEVEL")
    bv.width = 0.4 * MM
    bv.segments = 4
    for sx in (-1, 1):
        for sy in (-1, 1):
            box("ben", (0.7 * MM, 0.3 * MM, 1.0 * MM), (sx * 2.25 * MM, sy * 3.2 * MM, 0.5 * MM), M["steel"], e)


def usb_c(name, x, y):
    e = empty(name, P(x, y))
    box("stiftlist", (2.54 * MM, 10 * MM, 2.5 * MM), (-4.5 * MM, 0, 1.25 * MM), M["black"], e)
    box("breakout", (12.7 * MM, 10.4 * MM, 1.0 * MM), (0, 0, 3.0 * MM), M["pcbJ1"], e, bevel=0.3 * MM)
    rec = box("USB-C", (7.4 * MM, 8.94 * MM, 3.2 * MM), (2.8 * MM, 0, 5.1 * MM), M["steel"], e, bevel=1.4 * MM, segs=8)
    box("munning", (0.4 * MM, 7.0 * MM, 1.6 * MM), (6.35 * MM, 0, 5.1 * MM), M["black"], e, bevel=0.5 * MM, segs=4)
    for i in range(4):
        box("stift", (0.6 * MM, 0.6 * MM, 1.2 * MM), (-4.5 * MM, (i - 1.5) * 2.54 * MM, 3.9 * MM), M["tin"], e)


def xiao(name, x, y):
    """Klokkemodulen: Seeed XIAO ESP32-C3 (21 × 17,8 mm) i hylselistene J2 og J3, med USB-C ut over venstre kortkant."""
    e = empty(name, P(x, y))
    z = 11.0 * MM  # hylselist 8,5 mm + plasten på stiftlisten 2,5 mm
    for s in (-1, 1):
        box("stiftlist", (17.78 * MM, 2.5 * MM, 2.5 * MM), (0, s * 7.62 * MM, z - 1.25 * MM), M["black"], e)
        for i in range(7):
            cyl("lodding", 0.75 * MM, z + 1.0 * MM, z + 1.35 * MM, M["tin"], e, loc=((i - 3) * 2.54 * MM, s * 7.62 * MM), segs=16)
    box("kort", (21 * MM, 17.8 * MM, 1.0 * MM), (0, 0, z + 0.5 * MM), M["pcbJ1"], e, bevel=0.4 * MM)
    box("USB-C", (7.35 * MM, 8.94 * MM, 3.2 * MM), (-8.3 * MM, 0, z + 2.6 * MM), M["steel"], e, bevel=1.4 * MM, segs=8)
    box("munning", (0.4 * MM, 7.0 * MM, 1.6 * MM), (-11.9 * MM, 0, z + 2.6 * MM), M["black"], e, bevel=0.5 * MM, segs=4)
    box("skjerm", (9.0 * MM, 10.0 * MM, 2.0 * MM), (2.6 * MM, 0, z + 2.0 * MM), M["tin"], e, bevel=0.3 * MM)
    cyl("U.FL", 1.0 * MM, z + 1.0 * MM, z + 1.9 * MM, M["enig"], e, loc=(8.9 * MM, -3.4 * MM), segs=24)
    for s, n in ((-1, "BOOT"), (1, "RESET")):
        box(n, (1.6 * MM, 2.6 * MM, 1.0 * MM), (9.0 * MM, s * 3.0 * MM + 1.4 * MM, z + 1.5 * MM), M["steel"], e, bevel=0.2 * MM)


def am312(name, x, y):
    """PIR-sensoren til NISSE_DETECT: hvit kuppel på et lite rundt kort, oppå stiftlisten J4."""
    e = empty(name, P(x, y))
    cyl("kort", 5.0 * MM, 6.0 * MM, 7.0 * MM, M["pcbJ1"], e, segs=40)
    cyl("hus", 4.4 * MM, 7.0 * MM, 10.5 * MM, M["silk"], e, segs=40)
    sphere("kuppel", (4.4 * MM, 4.4 * MM, 4.4 * MM), (0, 0, 10.5 * MM), M["wax"], e, shape=lambda x, y, z: (x, y, max(z, 0)))


def smd_led(name, x, y, lit):
    e = empty(name, P(x, y))
    box("led hus", (2.0 * MM, 1.25 * MM, 0.6 * MM), (0, 0, 0.3 * MM), M["silk"], e, bevel=0.05 * MM)
    box("led linse", (1.6 * MM, 1.0 * MM, 0.15 * MM), (0, 0, 0.62 * MM), glow("indikator", (1.0, 0.45, 0.08), 8, lit), e)


def led_3mm(name, x, y, color, lit):
    e = empty(name, P(x, y))
    m = glow(name, color, 18, lit) if lit else mat(name, (0.55, 0.06, 0.05), 0.1, Transmission_Weight=0.8)
    cyl("led", 1.5 * MM, 1.0 * MM, 4.0 * MM, m, e, segs=32)
    sphere("kuppel", (1.5 * MM,) * 3, (0, 0, 4.0 * MM), m, e, shape=lambda x, y, z: (x, y, max(z, 0)))
    cyl("krage", 1.75 * MM, 1.0 * MM, 1.6 * MM, m, e, segs=32)
    if lit:
        light(name + " lys", P(x, y, 6 * MM), color, 0.08, 1.5 * MM)


def light(name, loc, color, watts, radius):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = watts
    ld.color = color
    ld.shadow_soft_size = radius
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = loc
    return ob


def teardrop(x, y, z):
    if z > 0:
        return x * (1 - 0.55 * z), y * (1 - 0.55 * z), z * 2.4
    return x, y, z * 0.9


def tealight(name, cx, lit):
    """LED-telys i aluminiumskopp. Errata E4: aldri ekte telys på kortet."""
    e = empty(name, P(cx, 145))
    R = 19.0 * MM
    pleat = lambda t: 1 + 0.0035 * math.sin(96 * t)
    cup = cyl("kopp", R, 0.0, 15.5 * MM, M["alu"], e, segs=384, prof=pleat, top=False)
    so = cup.modifiers.new("vegg", "SOLIDIFY")
    so.thickness = 0.12 * MM
    cyl("telys", R - 0.25 * MM, 0.1 * MM, 14.0 * MM, M["wax"], e, segs=128)
    ring("kant", R - 0.6 * MM, R - 0.25 * MM, 13.6 * MM, 14.25 * MM, M["wax"], e, segs=128)
    warm = (1.0, 0.42, 0.08)
    fl = sphere("flamme", (4.0 * MM, 4.0 * MM, 4.6 * MM), (0, 0, 17.5 * MM), glow("flamme " + name, warm, 14, lit), e, shape=teardrop)
    fl.visible_shadow = not lit  # punktlyset sitter inni flammen
    fl.visible_diffuse = not lit  # og står for lyset på voks og kort
    cyl("flammefot", 2.2 * MM, 13.9 * MM, 14.8 * MM, M["wax"], e, segs=48)
    if lit:
        # Kjerne litt lysere enn kanten, og et punktlys som lyser opp kortet
        core = sphere("kjerne", (1.8 * MM, 1.8 * MM, 2.6 * MM), (0, 0, 17.2 * MM),
               glow("kjerne " + name, (1.0, 0.75, 0.4), 30, True), e, shape=teardrop)
        core.visible_shadow = core.visible_diffuse = False
        light(name + " lys", P(cx, 145, 22 * MM), (1.0, 0.55, 0.2), 0.03, 2 * MM)


def handmade_parts():
    smd_led("Q1 indikator", 268, 70, Q1)
    smd_led("Q0 indikator", 548, 70, Q0)
    dip14("U1", 340, 306, "74HC74", "ADV-2B 2647")
    dip14("U2", 190, 345, "74HC14", "2647")
    to92("T1", 110, 215)
    to92("T2", 570, 215)
    resistor("R1", 278, 345, ("gul", "fiolett", "oransje", "gull"))
    resistor("R2", 402, 345, ("gul", "fiolett", "oransje", "gull"))
    resistor("R3", 110, 258, ("brun", "svart", "brun", "gull"), rot=math.pi / 2)
    resistor("R4", 570, 258, ("brun", "svart", "brun", "gull"), rot=math.pi / 2)
    capacitor("C1", 238, 345, M["cap1u"])
    capacitor("C2", 442, 345, M["cap1u"])
    capacitor("C3", 476, 345, M["cap100n"])
    capacitor("C4", 130, 345, M["cap100n"])
    tact("SW1", 90, 120, M["capclk"])
    tact("SW2", 590, 120, M["caprst"])
    usb_c("J1", 648, 262)


def import_kort(path):
    """Kortet fra KiCad (kicad-cli pcb export glb), med scenens egne materialer."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.parent is None:
            o.location.z -= T  # KiCad har kortet fra z=0 til 1,6 mm; scenen har toppen i z=0
    mask = mat("loddemaske KiCad", srgb("#0b5a34"), 0.3, Coat_Weight=0.6, Coat_Roughness=0.12, Alpha=0.9)
    # KiCad nummererer materialene etter rekkefølgen i kortfilen, så de kjennes igjen på fargen i stedet.
    swap = {"#2a2a2a": M["epoxy"], "#d1d0c6": M["tin"], "#cd6c2a": M["cap1u"], "#e0b47d": M["res"], "#dabb7e": M["enig"],
            "#d9cc00": M["enig"], "#bababa": M["enig"], "#ffffff": M["silk"], "#517b68": mask, "#acb191": M["fr4"]}

    def farge(m):
        c = m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
        return "#%02x%02x%02x" % tuple(int(round(v ** (1 / 2.2) * 255)) for v in c[:3])

    ukjent = set()
    for o in new:
        if o.type != "MESH":
            continue
        ref = o.parent.name if o.parent else ""
        for slot in o.material_slots:
            name = farge(slot.material) if slot.material else ""
            m = M["cap100n"] if name == "#cd6c2a" and ref in ("C3", "C4") else swap.get(name)
            if m:
                slot.link = "OBJECT"
                slot.material = m
            elif name:
                ukjent.add((ref, name))
    if ukjent:
        print("ADV-2B: beholder KiCads materiale for", sorted(ukjent))

HOLES = ((36, 36), (644, 36), (36, 344), (644, 344))
for x, y in HOLES:  # M3-skrue oppå og messingavstandsstykke under
    sphere("skruehode", (2.7 * MM, 2.7 * MM, 1.4 * MM), P(x, y, 0.035 * MM), M["steel"],
           shape=lambda x, y, z: (x, y, max(z, 0)))
    box("spor i skrue", (3.2 * MM, 0.5 * MM, 0.8 * MM), P(x, y, 1.4 * MM), M["black"])
    cyl("avstandsstykke", 3.2 * MM, -T - 6 * MM, -T, M["brass"], loc=P(x, y)[:2], segs=6)


tealight("D1", 200, Q1)
tealight("D2", 480, Q0)
if NISSE or not args.kort:  # NISSE_DETECT er bare et silketrykk på kortet til den monteres
    led_3mm("NISSE_DETECT", 340, 196, srgb("#ff3b30"), NISSE)
if args.kort:
    import_kort(args.kort)
    xiao("klokkemodul", 47.8, 275)  # hylselistene kommer fra KiCad, modulen står oppå
    am312("AM312", 340, 168)
else:
    handmade_board()
    handmade_parts()


# ---------------------------------------------------------------- bord og lys
TABLE_Z = -T - 6 * MM
wood = bpy.data.materials.new("eik")
wood.use_nodes = True
nt = wood.node_tree
bsdf = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord")
mp = nt.nodes.new("ShaderNodeMapping")
mp.inputs["Scale"].default_value = (2.5, 30.0, 2.5)
noise = nt.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 1.5
noise.inputs["Detail"].default_value = 10.0
wave = nt.nodes.new("ShaderNodeTexWave")
wave.wave_type = "BANDS"
wave.bands_direction = "Y"
wave.inputs["Scale"].default_value = 0.5
wave.inputs["Distortion"].default_value = 9.0
wave.inputs["Detail"].default_value = 6.0
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (*srgb("#33200f"), 1)
ramp.color_ramp.elements[1].color = (*srgb("#4a2b14"), 1)
nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
nt.links.new(wave.outputs["Color"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.42
bsdf.inputs["Coat Weight"].default_value = 0.3
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.5)
table = mesh_obj("bord", bm, wood)
table.location.z = TABLE_Z

world = bpy.data.worlds.new("verden")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (*srgb("#1a1410"), 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.04 if lit_any else 0.12



def area(name, loc, target, watts, size, color):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = watts
    ld.size = size
    ld.color = color
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    ob.visible_camera = False
    return ob


# Kjølig vinduslys fra venstre, svakere når lysene brenner så flammene får bestemme
area("vindu", (-0.45, 0.15, 0.4), (0, 0, 0), 4 if lit_any else 14, 0.5, (0.75, 0.85, 1.0))
area("bakkant", (0.35, 0.45, 0.18), (0, 0, 0), 1.5, 0.3, (1.0, 0.75, 0.5))

# ---------------------------------------------------------------- kamera
cam_d = bpy.data.cameras.new("kamera")
cam = link(bpy.data.objects.new("kamera", cam_d))
scene.camera = cam
target = Vector((0, -2 * MM, 6 * MM))
if args.view == "top":
    cam.location = Vector((0, -0.01, 0.5))
    cam_d.lens = 85
elif args.view == "low":
    cam.location = Vector((0.06, -0.24, 0.07))
    cam_d.lens = 50
else:
    cam.location = Vector((0.035, -0.255, 0.2))
    cam_d.lens = 55
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_d.dof.use_dof = args.view != "top"
cam_d.dof.focus_distance = (target - cam.location).length
cam_d.dof.aperture_fstop = 6.3

# ---------------------------------------------------------------- render
rx, ry = (int(v) for v in args.res.split("x"))
r = scene.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y, r.resolution_percentage = rx, ry, 100
r.image_settings.file_format = "PNG"
r.film_transparent = False
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = 0.0
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for dev in prefs.devices:
        dev.use = True
    scene.cycles.device = "GPU"
except Exception as exc:  # faller tilbake til CPU
    print("ADV-2B: ingen Metal-GPU:", exc)

# Svak glød rundt flammene
try:
    ng = bpy.data.node_groups.new("ADV-2B glød", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers")
    gl = ng.nodes.new("CompositorNodeGlare")
    out = ng.nodes.new("NodeGroupOutput")
    for k, v in {"Type": "Fog Glow", "Quality": "High", "Threshold": 4.0, "Strength": 0.35, "Size": 0.6}.items():
        if k in gl.inputs:
            gl.inputs[k].default_value = v
    ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ng.links.new(gl.outputs["Image"], out.inputs[0])
    scene.compositing_node_group = ng
except Exception as exc:
    print("ADV-2B: uten glød:", exc)

if args.blend:
    bpy.ops.wm.save_as_mainfile(filepath=args.blend)
if args.out:
    r.filepath = args.out
    bpy.ops.render.render(write_still=True)
    print("ADV-2B: skrev", args.out)
