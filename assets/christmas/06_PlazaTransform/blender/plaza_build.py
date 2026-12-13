"""Plaza Event Transformation (Fountain <-> Christmas Tree) - asset build, live Blender.

python D:/ModelPigHappyPigFarm/ChristmasSleighEvent/scripts/blender_live.py D:/ModelPigHappyPigFarm/PlazaTransform/scripts/plaza_build.py

Scene "PlazaTransform". Units = Roblox studs (1 Blender unit = 1 stud: the Roblox FBX importer reads metres 1:1).
Origin of every group = bottom centre (0,0,0); +Z up in Blender (= +Y in Roblox), front = -Y (= -Z in Roblox).
Every ID is tagged ["plaza"]=1 and rebuilt on rerun. One material (M_PLAZA_VCol), colour in vertex colour "Col".

Groups (collections, one FBX each):
  ChristmasTreeModel : Tree_Base (skirt + trunk), Tree_Foliage (6 snowy tiers), Tree_Ribbon, Tree_Ornaments
                       (baubles, candy canes, gingerbread), Tree_PigOrnaments, StarTopper,
                       LightBulb_Warm / _Red / _Green / _Blue (white vertex colour, coloured + Neon in Roblox)
  TrapdoorRing       : Trapdoor_Seg1..8 (stone ring slices r 1.6-8.4), Trapdoor_Center, Trapdoor_Pit
  EventProps         : Gift_01..10, PigFigure_1..2, SnowPile_01..12, BenchGarland (+ BenchGarland_Lights),
                       placed for the CommunityPlaza (benches at (+-11, +-11), 45 deg)
"""
import os, sys, math, json, random, importlib
import bpy, bmesh
from mathutils import Vector, Matrix

ROOT = r"D:/ModelPigHappyPigFarm/PlazaTransform"
sys.path.insert(0, r"D:/ModelPigHappyPigFarm/ChristmasSleighEvent/scripts")
import xmas_lib_base as L
importlib.reload(L)
V = Vector
rnd = random.Random(1225)

# ------------------------------------------------------------------ scene
scn = bpy.data.scenes.get("PlazaTransform") or bpy.data.scenes.new("PlazaTransform")
scn["plaza_scene"] = 1
win = bpy.context.window_manager.windows[0]
win.scene = scn
scn.unit_settings.system = "METRIC"
scn.unit_settings.scale_length = 1.0
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.collections):
    for idb in [i for i in coll if i.get("plaza")]:
        coll.remove(idb)


def tag(i):
    i["plaza"] = 1
    return i


COLS = {}
for n in ("ChristmasTreeModel", "TrapdoorRing", "EventProps"):
    c = tag(bpy.data.collections.new(n))
    scn.collection.children.link(c)
    COLS[n] = c

MAT = bpy.data.materials.get("M_PLAZA_VCol")
if MAT is None:
    MAT = bpy.data.materials.new("M_PLAZA_VCol")
    nt = MAT.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    ca = nt.nodes.new("ShaderNodeVertexColor")
    ca.layer_name = "Col"
    nt.links.new(ca.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


PAL = dict(pine="#2F7A45", pinedk="#1F5A35", pinelt="#4E9A55", snow="#F7FAFC", snowsh="#DCE8F2",
           red="#D2283A", reddk="#9E1C2B", gold="#F2C14E", golddk="#C8962E", trunk="#7A4E30", trunkdk="#5A3822",
           pink="#F7A8C0", pinkdk="#E57C9E", nose="#F48FB1", ink="#3A2420", white="#FFFFFF",
           blue="#3F7FD6", purple="#9B6AD6", green="#3DAA5A", yellow="#F6D14A", teal="#3CC3B5", silver="#D8DEE6",
           cookie="#C27A3E", icing="#FFF7EE", stone="#E4D3B4", stonedk="#C9B58E", stonelt="#F0E4CC",
           pit="#1C2233", velvet="#B81F35", fur="#FFFDF7", wood="#8A5A36")
CL = {k: lin(v) for k, v in PAL.items()}


def C(c):
    return CL[c] if isinstance(c, str) else c


def mix(a, b, t):
    a, b = C(a), C(b)
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def rx(a):
    return Matrix.Rotation(math.radians(a), 4, "X")


def ry(a):
    return Matrix.Rotation(math.radians(a), 4, "Y")


def rz(a):
    return Matrix.Rotation(math.radians(a), 4, "Z")


def ell(c, r, seg=12, rings=6, rot=None):
    return L.place(L.bm_ellipsoid(r, seg, rings), c, rot)


def sph(c, r, seg=10, rings=6):
    return ell(c, (r, r, r), seg, rings)


def box(c, s, rot=None, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=V(s), verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bevel, segments=2, affect="EDGES")
    return L.place(bm, c, rot)


def cone(c, r1, r2, h, seg=16, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h)
    bmesh.ops.translate(bm, vec=V((0, 0, h / 2)), verts=bm.verts[:])
    return L.place(bm, c, rot)


def torus(c, R, r, seg=24, sides=6, rot=None):
    pts = [V((R * math.cos(2 * math.pi * k / seg), R * math.sin(2 * math.pi * k / seg), 0)) for k in range(seg)]
    return L.place(L.tube_bm(pts, r, sides, closed=True), c, rot)


class Model:
    def __init__(s, name, col):
        s.name, s.col, s.bm, s.vcol = name, col, bmesh.new(), []

    def add(s, bm, col, smooth=True):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        for f in bm.faces:
            f.smooth = smooth
        cols = [col(i, v.co) for i, v in enumerate(bm.verts)] if callable(col) else [col] * len(bm.verts)
        L.merge_bm(s.bm, bm)
        s.vcol += [C(c) for c in cols]
        return s

    def finish(s):
        me = tag(bpy.data.meshes.new(s.name))
        s.bm.to_mesh(me)
        s.bm.free()
        ob = tag(bpy.data.objects.new(s.name, me))
        COLS[s.col].objects.link(ob)
        me.materials.append(MAT)
        ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        lv = [0] * len(me.loops)
        me.loops.foreach_get("vertex_index", lv)
        flat = []
        for vi in lv:
            c = s.vcol[vi]
            flat += (c[0], c[1], c[2], 1.0)
        ca.data.foreach_set("color", flat)
        for a in ("active_color_name", "default_color_name"):
            try:
                setattr(me.color_attributes, a, "Col")
            except Exception:
                pass
        return ob


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


REPORT = {"objects": {}}

# ================================================================== CHRISTMAS TREE (studs)
TIERS = [(3.2, 11.4, 7.9), (6.9, 14.8, 6.8), (10.4, 18.0, 5.6), (13.9, 21.2, 4.4), (17.2, 24.3, 3.2),
         (20.4, 27.4, 2.0)]
SCALLOP = 9


def env(z):
    """Radius of the foliage surface at height z (outermost tier)."""
    best = 0.0
    for zb, zt, R in TIERS:
        if zb - 0.4 <= z <= zt:
            t = (zt - max(z, zb)) / (zt - zb)
            best = max(best, R * t)
    return best


# ---- base: red velvet skirt with fur trim + trunk
B = Model("Tree_Base", "ChristmasTreeModel")
sk = bmesh.new()
bmesh.ops.create_cone(sk, cap_ends=True, cap_tris=False, segments=40, radius1=5.6, radius2=2.0, depth=0.9)
for v in sk.verts:
    a = math.atan2(v.co.y, v.co.x)
    if v.co.z < 0:
        v.co.z += 0.12 * math.sin(a * 8)
bmesh.ops.translate(sk, vec=V((0, 0, 0.45)), verts=sk.verts[:])
B.add(sk, "velvet")
B.add(torus((0, 0, 0.12), 5.55, 0.34, 40, 8), "fur")
B.add(cone((0, 0, 0), 1.25, 1.0, 4.2, 14), lambda i, co: mix("trunkdk", "trunk", min(1, co.z / 4.2)))
tree_base = B.finish()

# ---- foliage: scalloped cones with snow on the shoulders
F = Model("Tree_Foliage", "ChristmasTreeModel")
for ti, (zb, zt, R) in enumerate(TIERS):
    seg = 36 if ti < 3 else 28
    bm = bmesh.new()
    rings_t = [0.0, 0.05, 0.12, 0.2, 0.32, 0.5, 0.75]  # 0 = rim
    rings = []
    for t in rings_t:
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg + ti * 0.35
            sc = 1 + 0.09 * math.cos(a * SCALLOP) * (1 - t)
            r = R * (1 - t) * sc
            z = zb + (zt - zb) * t - (0.55 * (1 - t) * (0.5 + 0.5 * math.cos(a * SCALLOP)) if t < 0.2 else 0)
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    apex = bm.verts.new((0, 0, zt + 0.25))
    for i in range(len(rings) - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
    for k in range(seg):
        bm.faces.new((rings[-1][k], rings[-1][(k + 1) % seg], apex))
    # underside (closed, slightly domed) so every tier is watertight
    under = []
    for k in range(seg):
        v = rings[0][k].co
        under.append(bm.verts.new((v.x * 0.55, v.y * 0.55, zb + 0.9)))
    cu = bm.verts.new((0, 0, zb + 1.4))
    for k in range(seg):
        k2 = (k + 1) % seg
        bm.faces.new((rings[0][k2], rings[0][k], under[k], under[k2]))
        bm.faces.new((under[k2], under[k], cu))
    nv = len(bm.verts)

    def fcol(i, co, zb=zb, zt=zt, R=R, ti=ti):
        h = (co.z - zb) / max(zt - zb, 1e-6)
        rr = math.hypot(co.x, co.y)
        if rr < R * 0.6 and co.z < zb + 1.5:  # underside
            return "pinedk"
        a = math.atan2(co.y, co.x)
        snow = 0.5 + 0.5 * math.sin(a * 5 + ti * 1.7) * math.cos(a * 3 - ti)
        if 0.03 < h < 0.15 and snow > 0.35:
            return "snow" if snow > 0.55 else "snowsh"
        if h > 0.86 and ti == len(TIERS) - 1:
            return "snow"
        return mix("pinedk", "pinelt", min(1, max(0, h * 0.9 + (0.15 if ti > 2 else 0))))

    F.add(bm, fcol)
# soft sculpted snow lumps on the tier shoulders
for ti, (zb, zt, R) in enumerate(TIERS):
    n = max(4, int(R * 1.3))
    for k in range(n):
        a = 2 * math.pi * (k + rnd.random() * 0.4) / n + ti
        t = 0.14 + rnd.random() * 0.12
        r = R * (1 - t) + 0.05
        z = zb + (zt - zb) * t + 0.05
        s = 0.35 + R * 0.06
        F.add(ell((r * math.cos(a), r * math.sin(a), z), (s * 1.5, s * 1.1, s * 0.55), 10, 5, rz(math.degrees(a) + 90)),
              lambda i, co: "snow")
foliage = F.finish()

# ---- spiral helper on the foliage envelope
def spiral(z0, z1, turns, off, phase, step=0.35):
    pts, z = [], z0
    n = int((z1 - z0) / step * 3)
    for i in range(n + 1):
        u = i / n
        z = z0 + (z1 - z0) * u
        a = phase + turns * 2 * math.pi * u
        r = env(z) + off
        pts.append(V((r * math.cos(a), r * math.sin(a), z)))
    return pts


# ---- ribbons: wide red ribbon with gold edging + thin gold ribbon
RB = Model("Tree_Ribbon", "ChristmasTreeModel")
red_pts = spiral(4.2, 25.0, 2.6, 0.32, 0.4)
RB.add(L.tube_bm(red_pts, 0.62, 8, aspect=0.22, normals=[V((0, 0, 1))] * len(red_pts)),
       lambda i, co: "gold" if (i % 8) in (0, 4) else "red")
gold_pts = spiral(5.0, 25.6, 2.6, 0.3, 0.4 + math.pi)
RB.add(L.tube_bm(gold_pts, 0.34, 6, aspect=0.3, normals=[V((0, 0, 1))] * len(gold_pts)), "gold")
ribbon = RB.finish()

# ---- string lights: wire + bulbs split by colour
ORN = Model("Tree_Ornaments", "ChristmasTreeModel")
wire_pts = spiral(3.8, 26.2, 3.4, 0.38, 2.1, 0.3)
ORN.add(L.tube_bm(wire_pts, 0.07, 4), "pinedk")
bulbs = {"Warm": Model("LightBulb_Warm", "ChristmasTreeModel"), "Red": Model("LightBulb_Red", "ChristmasTreeModel"),
         "Green": Model("LightBulb_Green", "ChristmasTreeModel"), "Blue": Model("LightBulb_Blue", "ChristmasTreeModel")}
order = ["Warm", "Red", "Warm", "Green", "Warm", "Blue"]
acc, last, bi = 0.0, wire_pts[0], 0
BULB_POS = []
for p in wire_pts[1:]:
    acc += (p - last).length
    last = p
    if acc >= 1.25:
        acc = 0.0
        n = V((p.x, p.y, 0)).normalized()
        c = p + n * 0.22 + V((0, 0, -0.18))
        bm = ell(c, (0.24, 0.24, 0.34), 8, 5)
        bm2 = L.place(bmesh.new(), (0, 0, 0))
        cap = cone(c + V((0, 0, 0.22)), 0.14, 0.12, 0.16, 6)
        bulbs[order[bi % len(order)]].add(bm, "white")
        ORN.add(cap, "golddk")
        BULB_POS.append([round(x, 2) for x in c])
        bi += 1
        bm2.free()

# ---- baubles, candy canes, gingerbread on the envelope (golden-angle distribution)
def surface_point(z, a, out):
    r = env(z) + out
    return V((r * math.cos(a), r * math.sin(a), z)), V((math.cos(a), math.sin(a), 0))


GA = math.pi * (3 - math.sqrt(5))
bcols = ["red", "gold", "blue", "red", "silver", "purple", "gold", "teal"]
slots = []
for i in range(46):
    z = 5.0 + (24.0 - 5.0) * ((i * 0.618) % 1.0)
    a = i * GA * 2.3
    slots.append((z, a))
slots.sort(key=lambda s: s[0])
used = []


def free_slot(z, a, minsep):
    p, _ = surface_point(z, a, 0)
    for q in used:
        if (q - p).length < minsep:
            return False
    used.append(p)
    return True


for p in BULB_POS:
    used.append(V(p))
kinds = (["bauble"] * 22 + ["cane"] * 8 + ["ginger"] * 6 + ["pig"] * 8)
rnd.shuffle(kinds)
PIG = Model("Tree_PigOrnaments", "ChristmasTreeModel")
placed = {"bauble": 0, "cane": 0, "ginger": 0, "pig": 0}
ki = 0
tries = 0
while ki < len(kinds) and tries < 2000:
    tries += 1
    kind = kinds[ki]
    z = 5.2 + rnd.random() * (23.5 - 5.2)
    a = rnd.random() * 2 * math.pi
    sep = {"bauble": 1.4, "cane": 1.8, "ginger": 1.9, "pig": 2.4}[kind]
    if not free_slot(z, a, sep):
        continue
    ki += 1
    placed[kind] += 1
    deg = math.degrees(a)
    if kind == "bauble":
        r = 0.48 + rnd.random() * 0.22
        c, n = surface_point(z, a, r * 0.75)
        c.z -= 0.25
        col = bcols[placed[kind] % len(bcols)]
        ORN.add(sph(c, r, 12, 8), lambda i, co, c=c, col=col: mix(col, "white", 0.55) if (co - c).dot(V((0.3, -0.5, 0.8)).normalized()) > r * 0.72 else col)
        ORN.add(cone(c + V((0, 0, r * 0.85)), 0.14, 0.14, 0.2, 6), "golddk")
    elif kind == "cane":
        c, n = surface_point(z, a, 0.35)
        hook = [V((0, 0, -1.0)), V((0, 0, 0.3)), V((0, 0, 0.62)), V((0.18, 0, 0.82)), V((0.42, 0, 0.82)),
                V((0.55, 0, 0.62)), V((0.55, 0, 0.45))]
        M = Matrix.Translation(c) @ rz(deg + 90) @ ry(-8)
        pts = [M @ p for p in L.catmull(hook, 4)]
        CS = 8
        ORN.add(L.tube_bm(pts, 0.13, CS), lambda i, co, pts=pts: "white" if (((i // CS) + (i % CS) / CS * 2) % 4) < 2 else "red")
    elif kind == "ginger":
        c, n = surface_point(z, a, 0.3)
        M = Matrix.Translation(c) @ rz(deg + 90) @ rx(90)  # cookie front (+Z) -> outward, head up
        def gpart(bm):
            bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
            return bm
        ORN.add(gpart(ell((0, 0.55, 0), (0.42, 0.42, 0.16), 10, 5)), "cookie")          # head
        ORN.add(gpart(ell((0, -0.15, 0), (0.42, 0.55, 0.16), 10, 5)), "cookie")         # body
        for sx in (-1, 1):
            ORN.add(gpart(ell((sx * 0.48, 0.05, 0), (0.3, 0.15, 0.14), 8, 4)), "cookie")  # arms
            ORN.add(gpart(ell((sx * 0.24, -0.7, 0), (0.17, 0.3, 0.14), 8, 4)), "cookie")  # legs
            ORN.add(gpart(sph((sx * 0.13, 0.62, 0.15), 0.05, 6, 3)), "ink")               # eyes
        for yy in (0.0, -0.25):
            ORN.add(gpart(sph((0, yy, 0.16), 0.06, 6, 3)), "red")                          # buttons
        ORN.add(gpart(L.tube_bm([V((-0.15, 0.42, 0.14)), V((0, 0.36, 0.16)), V((0.15, 0.42, 0.14))], 0.03, 4)), "icing")
    else:  # pig face ornament with a mini Santa hat
        c, n = surface_point(z, a, 0.55)
        M = Matrix.Translation(c) @ rz(deg - 90)  # local -Y = outward? -> local +Y outward after rz(deg-90)
        def pp(bm):
            bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
            return bm
        PIG.add(pp(ell((0, 0, 0), (0.72, 0.62, 0.66), 14, 8)), "pink")
        PIG.add(pp(ell((0, 0.58, -0.08), (0.3, 0.16, 0.22), 10, 5)), "nose")
        for sx in (-1, 1):
            PIG.add(pp(sph((sx * 0.1, 0.72, -0.08), 0.055, 6, 3)), "pinkdk")
            PIG.add(pp(sph((sx * 0.26, 0.52, 0.17), 0.075, 6, 4)), "ink")
            PIG.add(pp(ell((sx * 0.5, 0.18, 0.52), (0.2, 0.08, 0.26), 8, 4, ry(sx * 30))), "pinkdk")
            PIG.add(pp(sph((sx * 0.42, 0.5, -0.1), 0.1, 6, 3)), mix("pink", "red", 0.35))  # cheeks
        PIG.add(pp(cone((0, -0.05, 0.42), 0.55, 0.05, 0.75, 12, ry(-18))), "red")
        PIG.add(pp(torus((0, -0.03, 0.45), 0.52, 0.11, 16, 6)), "fur")
        PIG.add(pp(sph((-0.27, -0.05, 1.12), 0.14, 8, 4)), "fur")
        PIG.add(pp(cone((0, 0, 0.62), 0.05, 0.05, 0.25, 6)), "golddk")
REPORT["ornaments"] = placed
pigs = PIG.finish()
orn = ORN.finish()
bulb_objs = [m.finish() for m in bulbs.values()]

# ---- star topper (plump, front -Y) on a short stem
ST = Model("StarTopper", "ChristmasTreeModel")
star = L.bm_star(5, 2.3, 1.05, 0.75, 0.75)
L.place(star, (0, 0, 29.6), rx(90))
ST.add(star, lambda i, co: mix("gold", "white", 0.35) if co.y < -0.5 else "gold", smooth=False)
ST.add(cone((0, 0, 27.0), 0.28, 0.2, 1.0, 8), "golddk")
star_ob = ST.finish()

# ================================================================== TRAPDOOR RING
RIN, ROUT, TH, NSEG = 1.6, 8.4, 0.55, 8
for s in range(NSEG):
    T = Model("Trapdoor_Seg%d" % (s + 1), "TrapdoorRing")
    a0 = 2 * math.pi * s / NSEG + 0.012
    a1 = 2 * math.pi * (s + 1) / NSEG - 0.012
    arc = 10
    outer = [(ROUT * math.cos(a0 + (a1 - a0) * k / arc), ROUT * math.sin(a0 + (a1 - a0) * k / arc)) for k in range(arc + 1)]
    inner = [(RIN * math.cos(a1 - (a1 - a0) * k / arc), RIN * math.sin(a1 - (a1 - a0) * k / arc)) for k in range(arc + 1)]
    bm = L.bm_prism(outer + inner, TH)
    bmesh.ops.translate(bm, vec=V((0, 0, TH / 2)), verts=bm.verts[:])
    # chamfer the top outer edge a little
    for v in bm.verts:
        rr = math.hypot(v.co.x, v.co.y)
        if v.co.z > TH * 0.9 and rr > ROUT - 0.05:
            v.co.x *= (ROUT - 0.22) / rr
            v.co.y *= (ROUT - 0.22) / rr

    def tcol(i, co):
        rr = math.hypot(co.x, co.y)
        if co.z < TH * 0.5:
            return "stonedk"
        if rr > ROUT - 0.9:
            return "stonedk"
        if abs(rr - 5.0) < 0.12:
            return "golddk"
        return "stonelt" if rr < 5.0 else "stone"

    T.add(bm, tcol, smooth=False)
    T.finish()
TC = Model("Trapdoor_Center", "TrapdoorRing")
cb = bmesh.new()
bmesh.ops.create_cone(cb, cap_ends=True, cap_tris=False, segments=24, radius1=RIN - 0.03, radius2=RIN - 0.03, depth=TH)
bmesh.ops.translate(cb, vec=V((0, 0, TH / 2)), verts=cb.verts[:])
TC.add(cb, lambda i, co: "gold" if co.z > TH * 0.9 else "stonedk", smooth=False)
TC.finish()
PT = Model("Trapdoor_Pit", "TrapdoorRing")
pb = bmesh.new()
bmesh.ops.create_cone(pb, cap_ends=True, cap_tris=False, segments=40, radius1=ROUT - 0.1, radius2=ROUT - 0.1, depth=0.06)
bmesh.ops.translate(pb, vec=V((0, 0, 0.03)), verts=pb.verts[:])
PT.add(pb, lambda i, co: "pit", smooth=False)
PT.add(torus((0, 0, 0.07), ROUT - 0.35, 0.12, 40, 6), "gold")
PT.finish()

# ================================================================== EVENT PROPS
# plaza-local placement (studs, Blender XY == Roblox X/-Z mirrored axes handled in Roblox by name lookup)
GIFT_COLS = [("red", "gold"), ("green", "red"), ("blue", "white"), ("purple", "gold"), ("pink", "white"),
             ("yellow", "red"), ("teal", "gold"), ("red", "white"), ("blue", "gold"), ("green", "gold")]
GIFT_ANG = [-14, 8, 72, 94, 112, 160, 186, 204, 262, 284]
GIFTS = []
for gi in range(10):
    G = Model("Gift_%02d" % (gi + 1), "EventProps")
    w = 1.7 + rnd.random() * 1.3
    d = 1.6 + rnd.random() * 1.2
    h = 1.5 + rnd.random() * 1.5
    ang = math.radians(GIFT_ANG[gi])
    rr = 9.3 + (gi % 3) * 0.9
    cx, cy = rr * math.cos(ang), rr * math.sin(ang)
    rot = rz(math.degrees(ang) + rnd.uniform(-25, 25))
    base, rib = GIFT_COLS[gi]
    M = Matrix.Translation(V((cx, cy, 0))) @ rot

    def gp(bm):
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
        return bm
    G.add(gp(box((0, 0, h / 2), (w, d, h), bevel=0.08)), base, smooth=False)
    G.add(gp(box((0, 0, h / 2), (w + 0.04, 0.38, h + 0.04))), rib, smooth=False)
    G.add(gp(box((0, 0, h / 2), (0.38, d + 0.04, h + 0.04))), rib, smooth=False)
    G.add(gp(box((0, 0, h + 0.06), (w * 0.55, d * 0.55, 0.1))), rib, smooth=False)
    for sx in (-1, 1):
        G.add(gp(ell((sx * 0.34, 0, h + 0.3), (0.38, 0.16, 0.26), 10, 5, ry(sx * 25))), rib)
        G.add(gp(ell((sx * 0.22, -0.2, h + 0.05), (0.09, 0.28, 0.06), 6, 3, rz(sx * 25))), rib)
    G.add(gp(sph((0, 0, h + 0.2), 0.14, 8, 4)), rib)
    ob = G.finish()
    GIFTS.append({"name": ob.name, "pos": [round(cx, 2), round(cy, 2)], "size": [round(w, 2), round(d, 2), round(h, 2)]})

# two little pig figurines with scarves
for pi, (ang, rr) in enumerate([(40, 10.6), (225, 10.4)]):
    P = Model("PigFigure_%d" % (pi + 1), "EventProps")
    a = math.radians(ang)
    M = Matrix.Translation(V((rr * math.cos(a), rr * math.sin(a), 0))) @ rz(ang + 90)

    def fp(bm):
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
        return bm
    P.add(fp(ell((0, 0, 0.75), (0.75, 0.85, 0.72), 14, 8)), "pink")             # body
    P.add(fp(ell((0, -0.55, 1.55), (0.62, 0.55, 0.55), 14, 8)), "pink")        # head
    P.add(fp(ell((0, -1.05, 1.45), (0.26, 0.14, 0.2), 10, 5)), "nose")
    for sx in (-1, 1):
        P.add(fp(sph((sx * 0.22, -0.98, 1.7), 0.07, 6, 3)), "ink")
        P.add(fp(ell((sx * 0.42, -0.4, 2.02), (0.18, 0.08, 0.24), 8, 4, ry(sx * 25))), "pinkdk")
        P.add(fp(ell((sx * 0.45, -0.35, 0.2), (0.2, 0.25, 0.2), 8, 4)), "pinkdk")
    P.add(fp(torus((0, -0.4, 1.12), 0.48, 0.13, 18, 6)), "red")
    P.add(fp(ell((0.3, -0.75, 0.85), (0.12, 0.1, 0.35), 6, 4, ry(15))), "red")
    P.finish()

# snow piles: 8 around the plaza edge (between paths) + 4 flat patches under the benches
SNOW = []
for si, ang in enumerate([24, 64, 116, 156, 204, 244, 296, 336]):
    S = Model("SnowPile_%02d" % (si + 1), "EventProps")
    a = math.radians(ang)
    rr = 32.5
    cx, cy = rr * math.cos(a), rr * math.sin(a)
    for k in range(4):
        da = (k - 1.5) * 0.06
        rx_ = 1.8 + rnd.random() * 1.0
        S.add(ell((rr * math.cos(a + da) + rnd.uniform(-0.6, 0.6), rr * math.sin(a + da) + rnd.uniform(-0.6, 0.6), 0.05),
                  (rx_, rx_ * 0.8, 0.7 + rnd.random() * 0.5), 14, 7, rz(ang + rnd.uniform(-30, 30))),
              lambda i, co: "snow" if co.z > 0.25 else "snowsh")
    S.finish()
    SNOW.append([round(cx, 2), round(cy, 2)])
for bi, (sx, sy) in enumerate([(1, 1), (1, -1), (-1, -1), (-1, 1)]):
    S = Model("SnowPile_%02d" % (9 + bi), "EventProps")
    cx, cy = sx * 11.0, sy * 11.0
    ang = math.degrees(math.atan2(cy, cx)) + 90
    for k in range(3):
        off = (k - 1) * 2.3
        S.add(ell((cx + math.cos(math.radians(ang)) * off, cy + math.sin(math.radians(ang)) * off, 0.0),
                  (2.2, 1.7, 0.32), 14, 6, rz(ang)), lambda i, co: "snow" if co.z > 0.12 else "snowsh")
    S.finish()

# bench garland template (bench-local: length along X, backrest at +Y (= +Z in Roblox), bottom of bench = 0)
GL = Model("BenchGarland", "EventProps")
GLL = Model("BenchGarland_Lights", "EventProps")
BACK_Y, TOP_Z, HALF = 0.0, 3.05, 3.05
rope = [V((x, BACK_Y, TOP_Z + 0.05 * math.sin(x * 2))) for x in [(-HALF + 2 * HALF * k / 30) for k in range(31)]]
swag = []
for k in range(41):
    x = -HALF + 2 * HALF * k / 40
    sag = 0.75 * abs(math.sin(math.pi * (x + HALF) / HALF))
    swag.append(V((x, BACK_Y - 0.35, TOP_Z - 0.15 - sag)))
for path, rad in ((rope, 0.3), (swag, 0.24)):
    bm = L.tube_bm(path, rad, 8)
    for v in bm.verts:
        v.co += V((rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05)))
    GL.add(bm, lambda i, co: "pine" if (i // 8) % 3 else "pinedk")
    for k in range(0, len(path), 3):
        p = path[k]
        GL.add(ell(p + V((rnd.uniform(-0.2, 0.2), -0.12, rnd.uniform(-0.1, 0.15))), (0.22, 0.12, 0.14), 6, 3,
                   rz(rnd.uniform(0, 180))), "pinelt")
    for k in range(1, len(path), 4):
        GLL.add(sph(path[k] + V((0, -rad - 0.05, -0.1)), 0.11, 6, 4), "white")
for x in (-HALF, 0.0, HALF):
    c = V((x, BACK_Y - 0.4, TOP_Z + 0.05))
    for sx in (-1, 1):
        GL.add(ell(c + V((sx * 0.3, 0, 0.12)), (0.34, 0.12, 0.22), 10, 5, ry(sx * 25)), "red")
        GL.add(ell(c + V((sx * 0.18, 0, -0.42)), (0.08, 0.06, 0.38), 6, 3, ry(sx * 20)), "reddk")
    GL.add(sph(c, 0.13, 8, 4), "reddk")
    GL.add(sph(c + V((0, -0.05, -0.08)), 0.1, 6, 3), "gold")
GL.finish()
GLL.finish()

# ================================================================== report
VL = scn.view_layers[0]
VL.update()
for o in scn.objects:
    if o.get("plaza") and o.type == "MESH":
        REPORT["objects"][o.name] = {"tris": tris(o), "dims": [round(x, 2) for x in o.dimensions],
                                     "group": o.users_collection[0].name}
REPORT["tris_per_group"] = {}
for g in COLS:
    REPORT["tris_per_group"][g] = sum(v["tris"] for v in REPORT["objects"].values() if v["group"] == g)
REPORT["gifts"] = GIFTS
REPORT["bulbs"] = len(BULB_POS)
os.makedirs(os.path.join(ROOT, "exports"), exist_ok=True)
json.dump(REPORT, open(os.path.join(ROOT, "exports", "build_report.json"), "w"), indent=1)
print(json.dumps({"tris_per_group": REPORT["tris_per_group"], "ornaments": placed, "bulbs": len(BULB_POS),
                  "tree_h": round(max(v["dims"][2] for k, v in REPORT["objects"].items() if v["group"] == "ChristmasTreeModel"), 2),
                  "n_objects": len(REPORT["objects"])}, indent=1))
