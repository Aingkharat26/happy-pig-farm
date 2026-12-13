"""Santa Sleigh Event - notice board with clock (live Blender, scene ChristmasSleighEvent).

python scripts/blender_live.py D:/ModelPigHappyPigFarm/ChristmasSleighEvent/scripts/xmas_board.py
Metres, front = -Y, origin = centre of the base at Z=0. Everything is tagged ["xmas_board"]=1 and rebuilt on rerun
(xmas_build.py does not touch it). Made for the game's EventPlaza.EventNoticeBoard anchor.

Exported meshes (all with vertex colour "Col", material M_XMAS_VCol):
  EventBoard                 - posts, frame, header plank, snow, holly, bells, gifts, clock body
  EventBoard_Screen          - flat chalkboard quad (front face) for a SurfaceGui countdown / schedule
  EventBoard_Header          - flat cream quad for a SurfaceGui title
  EventBoard_ClockHandHour   - pivot at the clock centre, rest = 12 o'clock; rotate about the board normal
  EventBoard_ClockHandMinute - same
Preview-only text objects live in collection XMAS_BoardPreview (not exported).
"""
import os, sys, math, json, importlib
import bpy, bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(globals().get("__file__") or sys.argv[0]))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import xmas_lib_base as L
importlib.reload(L)
V = Vector

scn = bpy.data.scenes["ChristmasSleighEvent"]
win = bpy.context.window_manager.windows[0]
win.scene = scn
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.curves, bpy.data.collections, bpy.data.fonts):
    for idb in [i for i in coll if i.get("xmas_board")]:
        coll.remove(idb)


def tag(i):
    i["xmas_board"] = 1
    return i


COL = tag(bpy.data.collections.new("XMAS_Board"))
PRE = tag(bpy.data.collections.new("XMAS_BoardPreview"))
scn.collection.children.link(COL)
scn.collection.children.link(PRE)
MAT = bpy.data.materials["M_XMAS_VCol"]


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


CL = {k: lin(v) for k, v in dict(red="#C82333", gold="#F2C94C", pine="#2E6F40", snow="#F8F9FA", wood="#9A6A45",
                                   wooddk="#6B4530", cream="#FFF4DC", chalk="#1F4D33", berry="#D8232F",
                                   leaf="#2B7A44", ink="#3A2420", face="#FFFDF5", blue="#4A8FD9",
                                   purple="#9C6CD4").items()}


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


def torus(c, R, r, seg=24, sides=6, rot=None):
    pts = [V((R * math.cos(2 * math.pi * k / seg), R * math.sin(2 * math.pi * k / seg), 0)) for k in range(seg)]
    return L.place(L.tube_bm(pts, r, sides, closed=True), c, rot)


def cyl(c, r, depth, seg=28):
    """Flat-capped disc whose axis is Y, centred at c."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r, depth=depth)
    return L.place(bm, c, rx(90))


def quad(c, w, h):
    """Flat quad facing -Y (normal -Y), centred at c."""
    bm = bmesh.new()
    vs = [bm.verts.new(c + V(p)) for p in ((-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2),
                                            (-w / 2, 0, h / 2))]
    bm.faces.new(vs)
    return bm


class Model:
    def __init__(s, name):
        s.name, s.bm, s.vcol = name, bmesh.new(), []

    def add(s, bm, col, smooth=True, recalc=True):
        if recalc:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        for f in bm.faces:
            f.smooth = smooth
        cols = [col(i, v.co) for i, v in enumerate(bm.verts)] if callable(col) else [col] * len(bm.verts)
        L.merge_bm(s.bm, bm)
        s.vcol += [CL[c] if isinstance(c, str) else c for c in cols]

    def finish(s, origin=V((0, 0, 0))):
        bmesh.ops.translate(s.bm, vec=-origin, verts=s.bm.verts[:])
        me = tag(bpy.data.meshes.new(s.name))
        s.bm.to_mesh(me)
        s.bm.free()
        ob = tag(bpy.data.objects.new(s.name, me))
        COL.objects.link(ob)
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
        ob.location = origin
        return ob


B = Model("EventBoard")
# ---- candy-cane posts with gold ball tops and snow mounds
PX, PTOP = 1.25, 2.30
for sx in (1, -1):
    pts = [V((sx * PX, 0.0, z)) for z in [PTOP * k / 24 for k in range(25)]]
    SIDES = 8

    def stripe(i, co, pts=pts):
        ring, k = divmod(i, SIDES)
        if ring >= len(pts):
            return "snow"
        return "red" if ((pts[ring].z * 3.2 + k / SIDES) % 1.0) < 0.5 else "snow"

    B.add(L.tube_bm(pts, 0.085, SIDES), stripe)
    B.add(sph(V((sx * PX, 0, PTOP + 0.10)), 0.12, 12, 8), "gold")
    B.add(ell(V((sx * PX, 0, 0.03)), (0.34, 0.30, 0.12), 14, 6), "snow")
# ---- main board: wooden frame + chalkboard (screen is its own object) + header plank
BC, BW, BH = V((0, 0, 1.36)), 2.32, 1.50
B.add(box(BC, (BW, 0.10, BH), bevel=0.03), "wood", smooth=False)
B.add(box(BC + V((0, -0.03, 0)), (BW - 0.22, 0.06, BH - 0.22)), "wooddk", smooth=False)
for z in (BC.z - BH / 2 + 0.05, BC.z + BH / 2 - 0.05):
    B.add(L.tube_bm([V((-BW / 2, -0.06, z)), V((BW / 2, -0.06, z))], 0.035, 6), "gold")
HC = V((0, -0.02, 2.30))
B.add(box(HC, (2.06, 0.10, 0.42), bevel=0.04), "red", smooth=False)
rim = [HC + V((x, -0.06, z)) for x, z in ((-0.99, -0.17), (0.99, -0.17), (0.99, 0.17), (-0.99, 0.17))]
B.add(L.tube_bm(rim, 0.025, 6, closed=True), "gold")
# ---- snow cap on the header (lumpy row) and on the frame's top corners
for k in range(9):
    x = -0.96 + k * 0.24
    B.add(ell(HC + V((x, 0.0, 0.22 + 0.02 * ((k * 7) % 3))), (0.17, 0.10, 0.08), 10, 5), "snow")
for sx in (1, -1):
    B.add(ell(V((sx * 1.06, -0.01, BC.z + BH / 2 + 0.03)), (0.16, 0.09, 0.07), 10, 5), "snow")
# ---- clock on top (body here; face/hands separate where they move)
CC = V((0, -0.03, 2.86))
B.add(cyl(CC, 0.34, 0.10), "gold", smooth=False)
B.add(L.place(torus(V((0, 0, 0)), 0.34, 0.05, 28, 6), CC + V((0, -0.05, 0)), rx(90)), "gold")
B.add(cyl(CC + V((0, -0.056, 0)), 0.30, 0.012), "face", smooth=False)
for h in range(12):
    a = math.radians(h * 30)
    p = CC + V((0.24 * math.sin(a), -0.068, 0.24 * math.cos(a)))
    big = h % 3 == 0
    B.add(box(p, (0.022 if big else 0.014, 0.01, 0.06 if big else 0.035), ry(-h * 30)), "ink", smooth=False)
B.add(cyl(CC + V((0, -0.08, 0)), 0.03, 0.03, 10), "gold", smooth=False)
B.add(box(CC + V((0, 0.0, -0.36)), (0.10, 0.06, 0.14)), "gold", smooth=False)      # neck onto the header
# holly sprig on the clock + bow
for sx in (1, -1):
    B.add(ell(CC + V((sx * 0.15, -0.02, 0.36)), (0.15, 0.03, 0.07), 8, 4, ry(sx * -25)), "leaf")
for bx in (-0.05, 0.05, 0.0):
    B.add(sph(CC + V((bx, -0.05, 0.37 + (0.06 if bx == 0 else 0))), 0.05, 8, 5), "berry")
# ---- holly garland along the bottom of the board + hanging bells with red bows
g = [V((x, -0.09, BC.z - BH / 2 + 0.02 - 0.06 * math.cos(x * 2.7))) for x in [(-1.1 + 2.2 * k / 10) for k in range(11)]]
B.add(L.tube_bm(L.catmull(g, 2), 0.07, 6), "pine")
for i in (1, 3, 5, 7, 9):
    c = g[i]
    for ang in (-35, 35, 160):
        B.add(ell(c + V((0.13 * math.cos(math.radians(ang)), -0.04, 0.13 * math.sin(math.radians(ang)))),
                  (0.12, 0.025, 0.055), 8, 4, ry(-ang)), "leaf")
    for bi in (-1, 1):
        B.add(sph(c + V((0.04 * bi, -0.08, 0.03)), 0.045, 6, 4), "berry")
for sx in (1, -1):
    top = V((sx * 1.0, -0.10, BC.z - BH / 2 - 0.02))
    bell = top + V((0, -0.02, -0.22))
    B.add(L.tube_bm([top, bell + V((0, 0, 0.10))], 0.012, 5), "red")
    B.add(L.place(L.bm_ellipsoid((0.11, 0.11, 0.12), 12, 8), bell), "gold")
    B.add(L.place(torus(V((0, 0, 0)), 0.11, 0.02, 14, 4), bell + V((0, 0, -0.06)), None), "gold")
    B.add(sph(bell + V((0, 0, -0.12)), 0.03, 6, 4), "ink")
    for side in (-1, 1):
        B.add(ell(top + V((side * 0.07, -0.02, 0)), (0.08, 0.03, 0.05), 8, 4, ry(side * 20)), "red")
# ---- presents at the foot
for c, s, col, rib, yaw in ((V((0.78, -0.30, 0.14)), 0.28, "blue", "gold", 18), (V((-0.80, -0.32, 0.12)), 0.24,
                                                                                  "purple", "snow", -12),
                            (V((0.50, -0.36, 0.10)), 0.20, "red", "gold", -30)):
    R = rz(yaw)
    B.add(box(c, (s, s, s * 0.85), R, bevel=0.015), col, smooth=False)
    B.add(box(c, (s * 1.02, s * 0.18, s * 0.87), R), rib, smooth=False)
    B.add(box(c, (s * 0.18, s * 1.02, s * 0.87), R), rib, smooth=False)
board = B.finish()

# ---- separate faces for SurfaceGui + clock hands (pivot = clock centre)
SC = V((0, -0.065, BC.z))
SW, SH = BW - 0.30, BH - 0.30
SCR = Model("EventBoard_Screen")
SCR.add(quad(SC, SW, SH), "chalk", smooth=False, recalc=False)
screen = SCR.finish()
HD = Model("EventBoard_Header")
HD.add(quad(HC + V((0, -0.062, 0)), 1.86, 0.28), "cream", smooth=False, recalc=False)
header = HD.finish()
hands = {}
for nm, ln, w, y in (("EventBoard_ClockHandHour", 0.15, 0.035, -0.072), ("EventBoard_ClockHandMinute", 0.23, 0.024,
                                                                           -0.080)):
    M = Model(nm)
    M.add(box(CC + V((0, y, ln / 2 - 0.03)), (w, 0.012, ln)), "ink", smooth=False)
    M.add(ell(CC + V((0, y, ln - 0.03)), (w * 0.9, 0.007, w * 1.2), 6, 3), "ink")
    # hidden counter-dot inside the gold clock body: makes the bbox centre (= Roblox MeshPart pivot) lie on the
    # clock axis in X/Z, so rotating the part about the board normal through its centre turns it about the clock
    M.add(sph(CC + V((0, 0.0, -(ln - 0.03 + w * 1.2) + 0.01)), 0.01, 4, 3), "gold")
    hands[nm] = M.finish(origin=CC)
for o in (screen, header, *hands.values()):
    o.parent = board
    o.matrix_parent_inverse = board.matrix_world.inverted()

# demo pose for renders: 10:10
hands["EventBoard_ClockHandHour"].rotation_euler = (0, math.radians(-(10 * 30 + 5)), 0)
hands["EventBoard_ClockHandMinute"].rotation_euler = (0, math.radians(-60), 0)

# ---- preview text (not exported): how the SurfaceGui could look
font_path = r"C:\Windows\Fonts\tahomabd.ttf"
fnt = tag(bpy.data.fonts.load(font_path, check_existing=False)) if os.path.exists(font_path) else None


def text(body, c, size, col_hex, name):
    cu = tag(bpy.data.curves.new(name, "FONT"))
    cu.body = body
    cu.size = size
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    if fnt:
        cu.font = fnt
    ob = tag(bpy.data.objects.new(name, cu))
    ob.location = c
    ob.rotation_euler = (math.radians(90), 0, 0)
    m = bpy.data.materials.get("M_XMAS_PreviewText_" + col_hex) or bpy.data.materials.new("M_XMAS_PreviewText_" + col_hex)
    tag(m)
    bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value = (*lin(col_hex), 1)
    bs.inputs["Emission Color"].default_value = (*lin(col_hex), 1)
    bs.inputs["Emission Strength"].default_value = 0.3
    cu.materials.append(m)
    PRE.objects.link(ob)
    return ob


text("SANTA'S SLEIGH EVENT", HC + V((0, -0.075, -0.005)), 0.17, "#C82333", "Preview_Title")
text("ซานต้ามาในอีก", SC + V((0, -0.01, 0.34)), 0.17, "#FFF4DC", "Preview_Line1")
text("04:59", SC + V((0, -0.01, 0.02)), 0.42, "#F2C94C", "Preview_Count")
text("แจกของขวัญทั่วฟาร์ม!", SC + V((0, -0.01, -0.36)), 0.13, "#FFF4DC", "Preview_Line3")

board.location = (-3.6, 0, 0)
for o in bpy.data.objects:
    if o.get("xmas_board") and o.parent is None and o.name.startswith("Preview_"):
        o.location += V((-3.6, 0, 0))

objs = [board, screen, header, *hands.values()]
for o in objs:
    o.data.calc_loop_triangles()
rep = {"tris": {o.name: len(o.data.loop_triangles) for o in objs},
       "dims_m": [round(x, 3) for x in board.dimensions],
       "screen_m": [SW, SH], "header_m": [1.86, 0.28], "clock_centre_m": list(CC),
       "studs": {"board": [round(x / 0.28, 2) for x in board.dimensions], "screen": [round(SW / 0.28, 2),
                                                                                    round(SH / 0.28, 2)]}}
rep["tris"]["total"] = sum(rep["tris"].values())
json.dump(rep, open(os.path.join(ROOT, "exports", "board_report.json"), "w"), indent=1)
print(json.dumps(rep, indent=1))
