"""Christmas Sleigh Event - Santa, baby Reindeer, Sleigh, drop items + flying assembly.

LIVE build in the Blender that is already open (MCP add-on socket 127.0.0.1:9876):
    python scripts/blender_live.py D:/ModelPigHappyPigFarm/ChristmasSleighEvent/scripts/xmas_build.py
Builds into its own scene "ChristmasSleighEvent"; everything it creates is tagged ["xmas"]=1 and
is removed/rebuilt on every run (nothing else in the open file is touched).

Units metres (1 stud = 0.28 m), front = -Y, up = +Z.
Colours: one vertex-colour attribute "Col" + one material (M_XMAS_VCol); lantern glass = M_XMAS_LanternGlass.
Models are designed in "design units" and scaled to their target size in Model.finish().
"""
import os, sys, math, json, random, importlib
import bpy, bmesh
from mathutils import Vector, Matrix, Euler, Quaternion

HERE = os.path.dirname(os.path.abspath(globals().get("__file__") or sys.argv[0]))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import xmas_lib_base as L
importlib.reload(L)

random.seed(25)
STUD = 0.28
SCN = "ChristmasSleighEvent"


def tag(idb):
    idb["xmas"] = 1
    return idb


# ------------------------------------------------------------------ scene (own scene, cleanup of previous run)
scn = bpy.data.scenes.get(SCN) or bpy.data.scenes.new(SCN)
win = bpy.context.window_manager.windows[0]
win.scene = scn
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.armatures, bpy.data.actions, bpy.data.materials,
             bpy.data.cameras, bpy.data.lights, bpy.data.collections, bpy.data.images, bpy.data.worlds):
    for idb in [i for i in coll if i.get("xmas")]:
        coll.remove(idb)
scn.unit_settings.system = "METRIC"
scn.unit_settings.scale_length = 1.0
scn.render.fps = 24
scn.frame_start, scn.frame_end = 1, 49
VL = scn.view_layers[0]

COLS = {}
for nm in ("Santa", "Reindeer", "Sleigh", "Items", "Assembly"):
    c = tag(bpy.data.collections.new("XMAS_" + nm))
    scn.collection.children.link(c)
    COLS[nm] = c


# ------------------------------------------------------------------ palette (sRGB hex -> linear)
def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


PAL = dict(red="#C82333", gold="#F2C94C", pine="#2E6F40", snow="#F8F9FA", brown="#8D5B4C", brass="#D4A359",
           skin="#F9D3B4", cheek="#F29C9A", boot="#4E3127", belt="#262021", cream="#F3E2C4", nose="#3A2420",
           eye="#1C1717", white="#FFFFFF", berry="#D8232F", burlap="#C8A46E", burlapdk="#A9864F",
           blue="#4A8FD9", purple="#9C6CD4", lime="#7CC05A", pink="#F4A3BE", leaf="#2B7A44", antler="#6E4430",
           hoof="#43302A", seat="#2E6F40", seatdk="#245734", glasslens="#BFE4F5", ribbon="#F8F9FA")
CL = {k: lin(v) for k, v in PAL.items()}

# ------------------------------------------------------------------ materials
mv = tag(bpy.data.materials.new("M_XMAS_VCol"))
bs = L._bsdf(mv)
vc = mv.node_tree.nodes.new("ShaderNodeVertexColor")
vc.layer_name = "Col"
vc.location = (-400, 200)
mv.node_tree.links.new(vc.outputs["Color"], bs.inputs["Base Color"])
L.setin(bs, "Roughness", 0.55)
L.setin(bs, "Specular IOR Level", 0.35)
mg = tag(L.principled("M_XMAS_LanternGlass", lin("#FFD98A"), rough=0.2, emit=lin("#FFC55A"), estr=6.0))


# ------------------------------------------------------------------ geometry helpers (design units)
DET = [1.0]     # per-model detail factor (tri budgets)


def dn(n, lo=4):
    return max(lo, int(round(n * DET[0])))


def ell(c, r, seg=16, rings=10, rot=None):
    return L.place(L.bm_ellipsoid(r, dn(seg, 6), dn(rings, 4)), c, rot)


def sph(c, r, seg=12, rings=8):
    return ell(c, (r, r, r), seg, rings)


def tube(pts, r, sides=8, per=0, closed=False):
    if per:
        pts = L.catmull(pts, per, closed)
    return L.tube_bm(pts, r, dn(sides), closed=closed)


def torus(c, R, r, seg=24, sides=8, rot=None, sx=1.0, sy=1.0):
    seg = dn(seg, 8)
    pts = [Vector((R * sx * math.cos(2 * math.pi * k / seg), R * sy * math.sin(2 * math.pi * k / seg), 0))
           for k in range(seg)]
    return L.place(L.tube_bm(pts, r, dn(sides), closed=True), c, rot)


def box(c, s, rot=None, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(s), verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bevel, segments=2, affect="EDGES")
    return L.place(bm, c, rot)


def rx(a):
    return Matrix.Rotation(math.radians(a), 4, "X")


def ry(a):
    return Matrix.Rotation(math.radians(a), 4, "Y")


def rz(a):
    return Matrix.Rotation(math.radians(a), 4, "Z")


V = Vector


class Model:
    """Accumulates parts (bmesh + colour + bone) into one mesh with a 'Col' attribute and rigid vertex groups."""

    def __init__(s, name):
        s.name, s.bm, s.vcol, s.groups, s.k = name, bmesh.new(), [], {}, 1.0

    def add(s, bm, col, bone=None, smooth=True):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        for f in bm.faces:
            f.smooth = smooth
        n = len(bm.verts)
        if callable(col):
            cols = [col(i, v.co) for i, v in enumerate(bm.verts)]
        else:
            cols = [col] * n
        n0 = len(s.bm.verts)
        L.merge_bm(s.bm, bm)
        s.vcol += [CL[c] if isinstance(c, str) else c for c in cols]
        if bone:
            s.groups.setdefault(bone, []).extend(range(n0, n0 + n))

    def zmax(s):
        return max(v.co.z for v in s.bm.verts)

    def finish(s, coll, mat=mv, k=None, height=None, shift=V((0, 0, 0)), name=None):
        bm = s.bm
        if height:
            k = height / s.zmax()
        s.k = k or 1.0
        bmesh.ops.transform(bm, matrix=Matrix.Scale(s.k, 4), verts=bm.verts[:])
        bmesh.ops.translate(bm, vec=-shift, verts=bm.verts[:])
        nm = name or s.name
        me = tag(bpy.data.meshes.new(nm))
        bm.to_mesh(me)
        bm.free()
        ob = tag(bpy.data.objects.new(nm, me))
        coll.objects.link(ob)
        me.materials.append(mat)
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
        for bone, idx in s.groups.items():
            ob.vertex_groups.new(name=bone).add(idx, 1.0, "REPLACE")
        return ob


def tris(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


# ================================================================== SANTA (design units, scaled to 1.4 m)
DET[0] = 0.82
S = Model("Santa")
for sx, side in ((1, "L"), (-1, "R")):
    leg, arm = f"Leg_{side}", f"Arm_{side}"
    S.add(ell((sx * 0.42, -0.12, 0.22), (0.33, 0.48, 0.24), 14, 8), "boot", leg)
    S.add(torus((sx * 0.42, -0.02, 0.45), 0.27, 0.08, 16, 6), "snow", leg)
    S.add(tube([(sx * 0.42, 0, 0.42), (sx * 0.43, 0, 0.98)], 0.27, 10), "red", leg)
    sh, el = V((sx * 0.80, 0.0, 2.06)), V((sx * 1.36, -0.04, 1.42))
    d = (el - sh).normalized()
    S.add(tube([sh, sh.lerp(el, 0.5) + V((sx * 0.05, 0, 0)), el], [0.28, 0.26, 0.24], 10), "red", arm)
    S.add(L.place(torus((0, 0, 0), 0.22, 0.085, 16, 6), el, L.frame(d)), "snow", arm)
    S.add(sph(el + d * 0.24, 0.21, 12, 8), "boot", arm)
    S.add(sph(el + d * 0.17 + V((0, -0.15, 0.05)), 0.09, 8, 6), "boot", arm)
S.add(ell((0, 0, 1.52), (1.02, 0.88, 0.98), 20, 12), "red", "S_Spine")
S.add(torus((0, 0, 0.78), 0.86, 0.17, 28, 8, sy=0.84), "snow", "S_Spine")
S.add(ell((0, -0.80, 1.30), (0.17, 0.12, 0.55), 10, 8), "snow", "S_Spine")
S.add(torus((0, -0.03, 2.27), 0.52, 0.14, 24, 8, sy=0.85), "snow", "S_Spine")
S.add(torus((0, 0, 1.22), 0.985, 0.10, 32, 6, sy=0.865), "belt", "S_Spine")
S.add(box((0, -0.87, 1.22), (0.44, 0.09, 0.34), bevel=0.03), "gold", "S_Spine")
S.add(box((0, -0.915, 1.22), (0.24, 0.04, 0.16)), "belt", "S_Spine")
H = V((0, -0.02, 2.95))
S.add(sph(H, 0.76, 20, 12), "skin", "S_Head")
S.add(ell(H + V((0, -0.32, -0.48)), (0.72, 0.48, 0.70), 18, 10), "snow", "S_Head")
S.add(ell(H + V((0, -0.42, -0.98)), (0.40, 0.32, 0.36), 12, 8), "snow", "S_Head")
S.add(ell(H + V((0, 0.20, -0.08)), (0.81, 0.62, 0.58), 16, 10), "snow", "S_Head")
for sx in (1, -1):
    S.add(ell(H + V((sx * 0.22, -0.72, -0.20)), (0.27, 0.14, 0.12), 12, 6, rz(-sx * 12) @ ry(sx * 16)), "snow", "S_Head")
    S.add(ell(H + V((sx * 0.42, -0.58, -0.04)), (0.15, 0.06, 0.10), 10, 6), "cheek", "S_Head")
    S.add(ell(H + V((sx * 0.24, -0.70, 0.13)), (0.075, 0.045, 0.10), 10, 6), "eye", "S_Head")
    S.add(sph(H + V((sx * 0.215, -0.74, 0.17)), 0.028, 6, 4), "white", "S_Head")
    S.add(ell(H + V((sx * 0.26, -0.66, 0.37)), (0.16, 0.06, 0.06), 10, 6, rz(sx * 8)), "snow", "S_Head")
    S.add(L.place(torus((0, 0, 0), 0.165, 0.024, 20, 5), H + V((sx * 0.24, -0.79, 0.13)), rx(90)), "gold", "S_Head")
    S.add(tube([H + V((sx * 0.40, -0.78, 0.15)), H + V((sx * 0.62, -0.45, 0.17)), H + V((sx * 0.70, -0.1, 0.14))],
               0.02, 5), "gold", "S_Head")
S.add(tube([H + V((-0.08, -0.81, 0.15)), H + V((0, -0.84, 0.19)), H + V((0.08, -0.81, 0.15))], 0.022, 5), "gold",
      "S_Head")
S.add(sph(H + V((0, -0.80, -0.03)), 0.13, 12, 8), "cheek", "S_Head")
S.add(torus(H + V((0, 0.03, 0.47)), 0.70, 0.17, 28, 8), "snow", "S_Head")
hp = [H + V(p) for p in ((0, 0.05, 0.5), (0, 0.12, 0.95), (-0.08, 0.30, 1.28), (-0.40, 0.48, 1.32),
                         (-0.70, 0.55, 1.05))]
hpp = L.catmull(hp, 4)
S.add(L.tube_bm(hpp, [0.66 - 0.56 * (k / (len(hpp) - 1)) ** 0.8 for k in range(len(hpp))], 14), "red", "S_Head")
S.add(sph(hp[-1] + V((-0.06, 0.0, -0.10)), 0.23, 12, 8), "snow", "S_Head")
santa = S.finish(COLS["Santa"], height=1.40)
KS = S.k

# ================================================================== REINDEER (design units, scaled to 1.4 m)
DET[0] = 0.80
R = Model("Reindeer")
R.add(ell((0, 0.25, 1.38), (0.62, 1.02, 0.60), 18, 12), "brown", "R_Body")
R.add(ell((0, 0.20, 1.14), (0.47, 0.82, 0.40), 14, 8), "cream", "R_Body")
R.add(ell((0, -0.52, 1.55), (0.44, 0.40, 0.48), 14, 8), "cream", "R_Body")
for k in range(6):
    a, y = random.uniform(-0.32, 0.32), random.uniform(0.0, 0.95)
    z = 1.38 + 0.60 * math.sqrt(max(0.0, 1 - (a / 0.62) ** 2 - ((y - 0.25) / 1.02) ** 2)) - 0.004
    R.add(ell((a, y, z), (0.075, 0.075, 0.03), 8, 4), "cream", "R_Body")
R.add(tube([(0, -0.48, 1.60), (0, -0.70, 2.0), (0, -0.82, 2.28)], [0.36, 0.32, 0.30], 12), "brown", "R_Neck")
HD = V((0, -0.92, 2.55))
R.add(ell(HD, (0.56, 0.50, 0.52), 18, 12), "brown", "R_Head")
R.add(ell(HD + V((0, -0.42, -0.17)), (0.32, 0.30, 0.25), 14, 8), "cream", "R_Head")
R.add(sph(HD + V((0, -0.70, -0.07)), 0.11, 12, 8), "nose", "R_Head")
R.add(tube([HD + V((-0.10, -0.655, -0.28)), HD + V((0, -0.695, -0.31)), HD + V((0.10, -0.655, -0.28))], 0.018, 5),
      "nose", "R_Head")
for sx in (1, -1):
    R.add(ell(HD + V((sx * 0.25, -0.40, 0.10)), (0.10, 0.07, 0.13), 10, 6), "eye", "R_Head")
    R.add(sph(HD + V((sx * 0.22, -0.465, 0.155)), 0.035, 6, 4), "white", "R_Head")
    R.add(sph(HD + V((sx * 0.28, -0.46, 0.06)), 0.015, 4, 3), "white", "R_Head")
    R.add(ell(HD + V((sx * 0.37, -0.33, -0.09)), (0.10, 0.05, 0.07), 8, 6), "pink", "R_Head")
    ec = HD + V((sx * 0.56, -0.02, 0.20))
    R.add(ell(ec, (0.29, 0.08, 0.14), 12, 6, rz(sx * -18) @ ry(sx * -22)), "brown", "R_Head")
    R.add(ell(ec + V((0, -0.05, 0)), (0.19, 0.04, 0.085), 10, 6, rz(sx * -18) @ ry(sx * -22)), "pink", "R_Head")
    a0 = HD + V((sx * 0.22, 0.04, 0.42))
    beam = [a0, a0 + V((sx * 0.08, 0.02, 0.30)), a0 + V((sx * 0.24, 0.08, 0.58)), a0 + V((sx * 0.26, 0.14, 0.82))]
    R.add(tube(beam, 0.075, 7, per=3), "antler", "R_Head")
    t1 = beam[1] + V((sx * 0.24, -0.10, 0.18))
    R.add(tube([beam[1], t1], 0.055, 6), "antler", "R_Head")
    R.add(tube([beam[2], beam[2] + V((-sx * 0.08, -0.13, 0.20))], 0.05, 6), "antler", "R_Head")
    R.add(sph(t1 + V((sx * 0.03, -0.01, -0.12)), 0.075, 8, 6), "gold", "R_Head")
    R.add(sph(beam[-1] + V((0, 0, -0.03)), 0.06, 8, 6), "gold", "R_Head")
    for fb, yy in (("F", -0.40), ("B", 0.82)):
        lg = f"Leg_{fb}{'L' if sx > 0 else 'R'}"
        hip, knee, foot = V((sx * 0.32, yy, 1.18)), V((sx * 0.33, yy, 0.62)), V((sx * 0.33, yy, 0.16))
        R.add(tube([hip, knee], [0.22, 0.15], 10), "brown", lg)
        R.add(sph(knee, 0.15, 10, 6), "brown", lg)
        R.add(tube([knee, foot], [0.14, 0.12], 10), "brown", lg)
        R.add(ell(foot + V((0, -0.03, -0.06)), (0.14, 0.17, 0.11), 10, 6), "hoof", lg)
R.add(ell((0, 1.26, 1.62), (0.18, 0.16, 0.26), 12, 8, rx(-35)), "cream", "R_Tail")
NC = V((0, -0.66, 1.95))
CR = rx(-35)
R.add(L.place(torus((0, 0, 0), 0.40, 0.08, 28, 6, sy=0.9), NC, CR), "red", "R_Neck")
for k in range(8):
    a = 2 * math.pi * k / 8
    p = NC + CR.to_3x3() @ V((0.40 * math.cos(a), 0.36 * math.sin(a), 0))
    R.add(sph(p + (p - NC).normalized() * 0.07, 0.045, 6, 4), "gold", "R_Neck")
R.add(sph(NC + V((0, -0.40, -0.30)), 0.13, 12, 8), "gold", "R_Neck")
R.add(box(NC + V((0, -0.52, -0.34)), (0.12, 0.02, 0.03)), "boot", "R_Neck")
# girth harness around the body (ring in the XZ plane)
HC = V((0, -0.12, 1.38))
R.add(L.place(torus((0, 0, 0), 0.64, 0.075, 32, 6, sy=0.98), HC, rx(90)), "red", "R_Body")
for k in range(10):
    a = 2 * math.pi * k / 10
    p = HC + V((0.64 * math.cos(a) * 1.06, -0.05, 0.64 * 0.98 * math.sin(a) * 1.06))
    R.add(sph(p, 0.045, 6, 4), "gold", "R_Body")
for sx in (1, -1):
    R.add(sph((sx * 0.69, -0.12, 1.38), 0.09, 10, 6), "gold", "R_Body")
reindeer = R.finish(COLS["Reindeer"], height=1.40)
KR = R.k

# ================================================================== SLEIGH (design units x0.5 -> ~3 m)
KSL = 0.5
DET[0] = 0.62
SB, SK, SLN, SLG = Model("Sleigh_Body"), Model("Sleigh_GiftSack"), Model("Sleigh_Lantern"), Model("Sleigh_LanternGlass")
prof = [(2.30, 2.35), (2.12, 0.82), (1.20, 0.74), (-1.40, 0.74), (-2.20, 0.95), (-2.72, 1.45), (-2.86, 2.05),
        (-2.66, 2.46), (-2.36, 2.36), (-2.30, 2.05), (-2.05, 1.72), (-1.55, 1.55), (-0.55, 1.60), (0.70, 1.88),
        (1.75, 2.22)]
prof2 = [(p.x, p.y) for p in L.catmull([V((y, z, 0)) for y, z in prof], 3, closed=True)]
MAP = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # (a,b,c) -> (c,a,b)
NP = len(prof2)
for sx in (1, -1):
    bm = L.bm_prism(prof2, 0.14)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((sx * 1.2, 0, 0)) @ MAP, verts=bm.verts[:])
    SB.add(bm, "red", smooth=False)
    i0 = 3 * 7      # curl top onwards = upper rim
    rim = [V((sx * 1.28, y, z)) for y, z in prof2[i0:]] + [V((sx * 1.28, *prof2[0]))]
    SB.add(tube(rim, 0.065, 6), "gold")
    low = [V((sx * 1.28, y, z)) for y, z in prof2[1:i0 - 1]]
    SB.add(tube(low, 0.05, 6), "gold")
    for cy, cz, s, turn in ((-1.80, 1.17, 0.30, 1), (0.95, 1.20, 0.27, -1), (-0.40, 1.08, 0.20, 1)):
        pts = []
        for k in range(17):
            t = k / 16
            a = turn * t * 2 * math.pi * 1.5
            r = s * (1 - 0.75 * t)
            pts.append(V((sx * 1.285, cy + r * math.cos(a), cz + r * math.sin(a))))
        SB.add(tube(pts, 0.03, 5), "gold")
    gpts = [V((sx * 1.33, y, z)) for y, z in ((-1.95, 1.62), (-1.45, 1.40), (-0.85, 1.60), (-0.25, 1.42),
                                               (0.35, 1.68), (0.95, 1.52), (1.55, 1.84), (2.05, 1.84))]
    SB.add(tube(gpts, 0.10, 7, per=4), "pine")
    for gi in (0, 2, 4, 6):
        c = gpts[gi]
        for ang in (-35, 35, 150):
            SB.add(ell(c + V((sx * 0.06, 0.18 * math.cos(math.radians(ang)), 0.18 * math.sin(math.radians(ang)))),
                       (0.03, 0.17, 0.08), 8, 4, rx(ang)), "leaf")
        for bi in range(2):
            SB.add(sph(c + V((sx * 0.10, 0.08 * (bi - 0.5), 0.05 + 0.05 * (bi % 2))), 0.065, 8, 5), "berry")
    rp = [V((sx * 1.02, y, z)) for y, z in ((2.55, 0.16), (2.0, 0.10), (0.0, 0.10), (-2.2, 0.10), (-2.9, 0.22),
                                             (-3.25, 0.58), (-3.15, 0.96), (-2.88, 1.04), (-2.78, 0.82),
                                             (-2.95, 0.70))]
    SB.add(tube(rp, 0.085, 8, per=4), "gold")
    SB.add(sph(rp[0] + V((0, 0.05, 0.03)), 0.10, 8, 6), "gold")
    for y in (1.6, 0.0, -1.55):
        SB.add(tube([V((sx * 1.03, y, 0.12)), V((sx * 1.10, y - 0.08, 0.80))], 0.06, 6), "gold")
SB.add(box((0, 0.20, 0.82), (2.30, 3.9, 0.14)), "red", smooth=False)
SB.add(box((0, -2.30, 1.40), (2.30, 0.12, 1.10), rx(25)), "red", smooth=False)
SB.add(box((0, 2.18, 1.55), (2.30, 0.14, 1.55), rx(-6)), "red", smooth=False)
SB.add(box((0, 0.35, 1.08), (2.2, 1.35, 0.42), bevel=0.09), "seat")
SB.add(box((0, 1.12, 1.80), (2.2, 0.30, 1.15), rx(-10), bevel=0.09), "seat")
for x in (-0.66, 0.0, 0.66):
    for z in (1.55, 2.05):
        y = 1.12 - 0.15 - (z - 1.80) * math.tan(math.radians(10)) - 0.01
        SB.add(sph((x, y, z), 0.06, 8, 5), "gold")
    SB.add(sph((x, 0.0, 1.30), 0.055, 8, 5), "gold")
seat_top_design = 1.08 + 0.21
# lantern on a pole at the front-left corner
pole = [V((1.10, -2.30, 1.70)), V((1.10, -2.32, 2.85)), V((1.10, -2.45, 3.05)), V((1.10, -2.75, 3.05))]
SLN.add(tube(pole, 0.045, 6, per=3), "brass")
LC = V((1.10, -2.78, 2.55))
SLN.add(tube([V((1.10, -2.75, 3.05)), LC + V((0, 0, 0.42))], 0.015, 4), "brass")
SLN.add(L.place(torus((0, 0, 0), 0.06, 0.018, 12, 5), LC + V((0, 0, 0.40)), rx(90)), "brass")
SLN.add(L.place(L.bm_ellipsoid((0.21, 0.21, 0.11), 12, 6), LC + V((0, 0, 0.27))), "brass")
SLN.add(box(LC + V((0, 0, -0.24)), (0.32, 0.32, 0.07)), "brass")
for cx, cy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
    SLN.add(box(LC + V((cx * 0.13, cy * 0.13, 0.0)), (0.04, 0.04, 0.48)), "brass")
SLG.add(L.place(L.bm_ellipsoid((0.12, 0.12, 0.18), 12, 8), LC), (1.0, 0.85, 0.5))
# gift sack + presents
SK.add(ell((0, 1.64, 2.10), (0.95, 0.52, 0.78), 18, 12), "burlap")
SK.add(ell((0.0, 1.58, 2.84), (0.50, 0.34, 0.18), 14, 6), "burlap")
SK.add(torus((0, 1.58, 2.80), 0.42, 0.05, 20, 5, sy=0.72), "red")
for k in range(4):
    a = -0.6 + 0.4 * k
    SK.add(tube([V((a, 1.15, 1.75 + 0.1 * (k % 2))), V((a * 1.05, 1.13, 2.45))], 0.02, 4), "burlapdk")
GIFTS = [((-0.42, 1.48, 3.05), 0.48, "red", "gold", 12), ((0.32, 1.66, 3.12), 0.52, "blue", "snow", -18),
         ((-0.05, 1.90, 3.32), 0.40, "lime", "red", 30), ((0.62, 1.32, 2.95), 0.34, "purple", "gold", 8)]
for c, s, col, rib, yaw in GIFTS:
    Rm = rz(yaw) @ rx(random.uniform(-10, 10))
    SK.add(box(c, (s, s, s * 0.85), Rm, bevel=0.02), col, smooth=False)
    SK.add(box(c, (s * 1.02, s * 0.16, s * 0.87), Rm), rib, smooth=False)
    SK.add(box(c, (s * 0.16, s * 1.02, s * 0.87), Rm), rib, smooth=False)
    top = V(c) + Rm.to_3x3() @ V((0, 0, s * 0.45))
    for sxx in (1, -1):
        SK.add(ell(top + Rm.to_3x3() @ V((sxx * 0.09, 0, 0.04)), (0.10, 0.05, 0.06), 8, 4, Rm @ rz(sxx * 20)), rib)

# sleigh origin = bbox centre of the sleigh body
co = [v.co.copy() for v in SB.bm.verts]
mn = V([min(c[i] for c in co) for i in range(3)])
mx = V([max(c[i] for c in co) for i in range(3)])
CTR = (mn + mx) / 2 * KSL               # metres, in "pre-shift" sleigh space
sleigh = SB.finish(COLS["Sleigh"], k=KSL, shift=CTR)
sack = SK.finish(COLS["Sleigh"], k=KSL, shift=CTR)
lantern = SLN.finish(COLS["Sleigh"], k=KSL, shift=CTR)
glass = SLG.finish(COLS["Sleigh"], mat=mg, k=KSL, shift=CTR)
for o in (sack, lantern, glass):
    o.parent = sleigh


# ================================================================== rigs
def build_rig(name, ob, bones, k, coll):
    ad = tag(bpy.data.armatures.new(name))
    rig = tag(bpy.data.objects.new(name, ad))
    coll.objects.link(rig)
    VL.objects.active = rig
    with bpy.context.temp_override(window=win, scene=scn, view_layer=VL, active_object=rig, object=rig,
                                   selected_objects=[rig], selected_editable_objects=[rig]):
        bpy.ops.object.mode_set(mode="EDIT")
        for nm, par, h, t in bones:
            eb = ad.edit_bones.new(nm)
            eb.head, eb.tail, eb.roll = V(h) * k, V(t) * k, 0.0
            if par:
                eb.parent = ad.edit_bones[par]
        bpy.ops.object.mode_set(mode="OBJECT")
    ob.parent = rig
    md = ob.modifiers.new("Armature", "ARMATURE")
    md.object = rig
    ad.display_type = "STICK"
    rig.show_in_front = True
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return rig


SANTA_BONES = [("S_Root", None, (0, 0, 0), (0, 0, 0.6)),
               ("S_Spine", "S_Root", (0, 0, 0.95), (0, 0, 2.2)),
               ("S_Head", "S_Spine", (0, -0.02, 2.25), (0, -0.02, 3.45)),
               ("Arm_L", "S_Spine", (0.80, 0, 2.06), (1.48, -0.05, 1.27)),
               ("Arm_R", "S_Spine", (-0.80, 0, 2.06), (-1.48, -0.05, 1.27)),
               ("Leg_L", "S_Root", (0.42, 0, 0.98), (0.42, -0.1, 0.1)),
               ("Leg_R", "S_Root", (-0.42, 0, 0.98), (-0.42, -0.1, 0.1))]
DEER_BONES = [("R_Root", None, (0, 0, 0), (0, 0, 0.6)),
              ("R_Body", "R_Root", (0, 0.65, 1.40), (0, -0.40, 1.45)),
              ("R_Neck", "R_Body", (0, -0.50, 1.62), (0, -0.82, 2.25)),
              ("R_Head", "R_Neck", (0, -0.85, 2.28), (0, -0.92, 3.10)),
              ("R_Tail", "R_Body", (0, 1.16, 1.55), (0, 1.38, 1.85))] + \
             [(f"Leg_{fb}{s}", "R_Body", (sx * 0.32, yy, 1.18), (sx * 0.33, yy, 0.12))
              for fb, yy in (("F", -0.40), ("B", 0.82)) for s, sx in (("L", 1), ("R", -1))]
santa_rig = build_rig("SantaRig", santa, SANTA_BONES, KS, COLS["Santa"])
deer_rig = build_rig("ReindeerRig", reindeer, DEER_BONES, KR, COLS["Reindeer"])


def make_action(rig, name, nframes, fn, k):
    rig.animation_data_create()
    rig.animation_data.action = None
    B = {b.name: b.matrix_local.to_3x3() for b in rig.data.bones}
    prev = {}
    for f in range(nframes + 1):
        pose = fn(f / nframes)
        for pb in rig.pose.bones:
            rot, loc = pose.get(pb.name, ((0, 0, 0), (0, 0, 0)))
            b = B[pb.name]
            rw = Euler([math.radians(a) for a in rot], "XYZ").to_matrix()
            q = (b.inverted() @ rw @ b).to_quaternion()
            if pb.name in prev and q.dot(prev[pb.name]) < 0:
                q.negate()
            prev[pb.name] = q
            pb.rotation_quaternion = q
            pb.location = b.inverted() @ (V(loc) * k)
            pb.keyframe_insert("rotation_quaternion", frame=f + 1, group=pb.name)
            pb.keyframe_insert("location", frame=f + 1, group=pb.name)
    act = rig.animation_data.action
    act.name = name
    tag(act)
    act.use_fake_user = True
    return act


TAU = 2 * math.pi


def santa_sit_wave(t):          # 48 frames = 2 s
    w = TAU * t
    return {"Leg_L": ((-86, 0, 7), (0, 0, 0)), "Leg_R": ((-86, 0, -7), (0, 0, 0)),
            "S_Spine": ((-5 + 1.5 * math.sin(2 * w), 0, 3 * math.sin(w)), (0, 0, 0)),
            "S_Head": ((3 * math.sin(2 * w), -5 + 4 * math.sin(w), 8 * math.sin(w)), (0, 0, 0)),
            "Arm_L": ((-62 + 3 * math.sin(2 * w), 0, -18), (0, 0, 0)),
            "Arm_R": ((-12, 118 + 16 * math.sin(4 * w), 0), (0, 0, 0))}


def deer_fly_run(t):            # 24 frames = 1 s
    w = TAU * t
    d = {"R_Body": ((5 * math.sin(w), 0, 0), (0, 0, 0.07 * math.sin(2 * w))),
         "R_Neck": ((-6 * math.sin(w + 0.6), 0, 0), (0, 0, 0)),
         "R_Head": ((5 * math.sin(w + 1.2), 0, 0), (0, 0, 0)),
         "R_Tail": ((18 * math.sin(2 * w), 0, 10 * math.sin(w)), (0, 0, 0))}
    for s, off in (("L", 0.0), ("R", 0.45)):
        d[f"Leg_F{s}"] = ((-28 + 34 * math.sin(w + off), 0, 0), (0, 0, 0))
        d[f"Leg_B{s}"] = ((24 + 34 * math.sin(w + math.pi + off), 0, 0), (0, 0, 0))
    return d


act_santa = make_action(santa_rig, "Santa_SitWave", 48, santa_sit_wave, KS)
act_deer = make_action(deer_rig, "Reindeer_FlyRun", 24, deer_fly_run, KR)

# ================================================================== flying assembly layout (sleigh-local metres)
DEER_SCALE = 1.45
seat_top = seat_top_design * KSL
SANTA_LOC = V((0, 0.17, seat_top - 0.54 * KS + 0.03)) - CTR
DEER_LOC = V((0, -2.95, 0.30)) - CTR

scn.frame_set(1)
VL.update()
pb_l = santa_rig.pose.bones["Arm_L"]
HAND_L = SANTA_LOC + pb_l.tail                      # rig space == design*KS posed
mouth = [V((sx * 0.30, -1.30, 2.40)) * KR * DEER_SCALE + DEER_LOC for sx in (1, -1)]
harness = [V((sx * 0.70, -0.12, 1.38)) * KR * DEER_SCALE + DEER_LOC for sx in (1, -1)]

DET[0] = 0.7
RE = Model("Sleigh_Reins")
for m in mouth:
    mid = HAND_L.lerp(m, 0.5) + V((0, 0, -0.18))
    RE.add(tube([HAND_L, HAND_L.lerp(mid, 0.6), mid, mid.lerp(m, 0.5), m], 0.014, 6, per=4), "red")
    RE.add(L.place(torus((0, 0, 0), 0.035, 0.01, 12, 4), m, ry(90)), "gold")
reins = RE.finish(COLS["Sleigh"], k=1.0)
SH = Model("Sleigh_Shafts")
for sx, h in zip((1, -1), harness):
    st = V((sx * 0.58, -1.02, 0.42)) - CTR
    mid = st.lerp(h, 0.5) + V((0, 0, 0.10))
    SH.add(tube([st, mid, h], 0.028, 8, per=4), "gold")
    SH.add(sph(h, 0.045, 8, 6), "gold")
    SH.add(sph(st, 0.045, 8, 6), "gold")
# red traces from the harness ring over the back (strap) - part of the shafts set
top_strap = [harness[0], V((0, harness[0].y, harness[0].z + 0.40 * KR * DEER_SCALE)), harness[1]]
SH.add(tube(top_strap, 0.025, 6, per=4), "red")
shafts = SH.finish(COLS["Sleigh"], k=1.0)
for o in (reins, shafts):
    o.parent = sleigh

# ================================================================== drop items
DET[0] = 1.0
G = Model("DropItem_GiftBox")
G.add(box((0, 0, 0.55), (1.1, 1.1, 1.0), bevel=0.05), "red", smooth=False)
G.add(box((0, 0, 1.10), (1.2, 1.2, 0.22), bevel=0.05), "red", smooth=False)
G.add(box((0, 0, 0.62), (1.22, 0.24, 1.16)), "gold", smooth=False)
G.add(box((0, 0, 0.62), (0.24, 1.22, 1.16)), "gold", smooth=False)
for sxx in (1, -1):
    G.add(ell((sxx * 0.22, 0, 1.36), (0.26, 0.11, 0.15), 12, 6, ry(sxx * -25)), "gold")
    G.add(ell((sxx * 0.15, -0.05, 1.15), (0.06, 0.03, 0.18), 8, 4, ry(sxx * 30)), "gold")
G.add(sph((0, 0, 1.32), 0.11, 10, 6), "gold")
gift = G.finish(COLS["Items"], k=0.42)

C = Model("DropItem_CandyCane")
cpath = [V((0, 0, 0.0)), V((0, 0, 0.6)), V((0, 0, 1.2))] + \
        [V((0.35 - 0.35 * math.cos(a), 0, 1.2 + 0.35 * math.sin(a))) for a in [math.pi * k / 8 for k in range(1, 9)]]
cpath = L.catmull(cpath, 5)
SIDES = 12
arc = [0.0]
for i in range(1, len(cpath)):
    arc.append(arc[-1] + (cpath[i] - cpath[i - 1]).length)


def cane_col(i, co):
    ring, k = divmod(i, SIDES)
    if ring >= len(cpath):
        return "red"
    return "red" if ((arc[ring] * 2.2 + k / SIDES) % 1.0) < 0.5 else "snow"


C.add(L.tube_bm(cpath, 0.13, SIDES), cane_col)
cane = C.finish(COLS["Items"], k=0.36)

# ================================================================== viewport layout (masters spread out)
santa_rig.location = (-1.6, 0, 0)
deer_rig.location = (0.2, 0, 0)
sleigh.location = (3.0, 0, CTR.z)
gift.location = (5.2, -0.6, 0)
cane.location = (5.9, -0.6, 0)

# ================================================================== assembly (static posed copies, ASM_ prefix)
asm = tag(bpy.data.objects.new("SantaSleigh_Assembly", None))
COLS["Assembly"].objects.link(asm)
asm.location = (0.8, 5.5, 1.8)
asm.empty_display_size = 0.4


def static_copy(src_mesh_ob, name, frame):
    scn.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(src_mesh_ob.evaluated_get(dg))
    me.name = name
    tag(me)
    ob = tag(bpy.data.objects.new(name, me))
    COLS["Assembly"].objects.link(ob)
    return ob


a_santa = static_copy(santa, "ASM_Santa", 1)
a_deer = static_copy(reindeer, "ASM_Reindeer", 19)
scn.frame_set(1)
a_body = tag(sleigh.copy())
a_body.name = "ASM_Sleigh_Body"
COLS["Assembly"].objects.link(a_body)
a_body.parent = asm
a_body.location = (0, 0, 0)
for o in (sack, lantern, glass, reins, shafts):
    c = tag(o.copy())
    c.name = "ASM_" + o.name
    COLS["Assembly"].objects.link(c)
    c.parent = a_body
a_santa.parent = a_body
a_santa.location = SANTA_LOC
a_deer.parent = a_body
a_deer.location = DEER_LOC
a_deer.scale = (DEER_SCALE,) * 3
asm.rotation_euler = (math.radians(6), 0, 0)

# ================================================================== report
VL.update()
rep = {"scale": {"santa_k": KS, "reindeer_k": KR, "sleigh_k": KSL},
       "tris": {o.name: tris(o) for o in (santa, reindeer, sleigh, sack, lantern, glass, reins, shafts, gift, cane)},
       "dims_m": {o.name: [round(x, 3) for x in o.dimensions] for o in (santa, reindeer, sleigh, gift, cane)},
       "layout_sleigh_local_m": {"santa_root": list(SANTA_LOC), "reindeer_root": list(DEER_LOC),
                                 "reindeer_scale": DEER_SCALE, "sleigh_origin_from_floor": CTR.z},
       "actions": {a.name: list(a.frame_range) for a in (act_santa, act_deer)}}
rep["tris"]["Sleigh_total"] = sum(v for k2, v in rep["tris"].items() if k2.startswith("Sleigh"))
os.makedirs(os.path.join(ROOT, "exports"), exist_ok=True)
json.dump(rep, open(os.path.join(ROOT, "exports", "build_report.json"), "w"), indent=1)
print(json.dumps(rep, indent=1))
