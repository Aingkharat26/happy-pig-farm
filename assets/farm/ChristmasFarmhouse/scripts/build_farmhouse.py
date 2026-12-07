"""Build HappyPigFarm_ChristmasFarmhouse.blend: 5 static levels, 4 construction rigs (bone-based,
baked), idle rigs, collision, footprint guide, render setup, validation, Roblox tween/runtime data.
Run: blender -b --factory-startup --python-exit-code 1 -P build_farmhouse.py -- [out.blend]
"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix, Euler, Quaternion
import fh_lib as F
from fh_lib import B, T, Rx, Ry, Rz, make_object, arc
import parts_fh as Pt
from parts_fh import plank_wall, gable, column, beam, garland, snowflake, holly

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT_BLEND = argv[0] if argv else os.path.join(ROOT_DIR, "HappyPigFarm_ChristmasFarmhouse.blend")
EXPORT_DIR = os.path.join(ROOT_DIR, "export")
os.makedirs(EXPORT_DIR, exist_ok=True)

# ------------------------------------------------------------------ configurable footprint
# Max building box in Roblox studs (X width, Y depth, Z height). Origin = centre of the box on the
# ground = centre of the old Farmhouse slot (Farm N.FarmObstacles.Farmhouse, 22.3 x 19.4 x 22.3 studs).
FOOT_STUDS = dict(x=30.0, y=26.0, z=30.0)
STUD = F.STUD
FX, FY, FZ = FOOT_STUDS["x"] * STUD / 2, FOOT_STUDS["y"] * STUD / 2, FOOT_STUDS["z"] * STUD
CLIP_LEN = {1: 252, 2: 288, 3: 312, 4: 360}
CLIP_NAME = {k: f"Farmhouse_Upgrade_LV0{k}_LV0{k + 1}" for k in range(1, 5)}

# ------------------------------------------------------------------ scene reset
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
sc = bpy.context.scene
sc.name = "HappyPigFarm_ChristmasFarmhouse"
sc.unit_settings.system = "METRIC"
sc.unit_settings.scale_length = 1.0
sc.unit_settings.length_unit = "METERS"
sc.render.fps = F.FPS
sc.render.fps_base = 1.0
sc.frame_start, sc.frame_end = 0, 360

CN = ["00_Reference", "01_Shared_Modules", "02_Materials", "03_Footprint_Guide",
      "10_Farmhouse_LV01", "11_Farmhouse_LV02", "12_Farmhouse_LV03", "13_Farmhouse_LV04", "14_Farmhouse_LV05",
      "20_Upgrade_LV01_LV02", "21_Upgrade_LV02_LV03", "22_Upgrade_LV03_LV04", "23_Upgrade_LV04_LV05",
      "30_Idle_Animations", "40_Collision", "50_Export", "90_Render_Setup"]
ROOT = bpy.data.collections.new("HAPPY_PIG_FARM_FARMHOUSE")
sc.collection.children.link(ROOT)
CO = {}
for n in CN:
    c = bpy.data.collections.new(n)
    ROOT.children.link(c)
    CO[n] = c
LVC = {lv: CO[f"1{lv - 1}_Farmhouse_LV0{lv}"] for lv in range(1, 6)}
UPC = {k: CO[f"2{k - 1}_Upgrade_LV0{k}_LV0{k + 1}"] for k in range(1, 5)}
P = Pt.palette()

# ------------------------------------------------------------------ registry
COMPS = {}      # name -> dict(meshes, M{lv: Matrix}, light)
MODS = {}
WARN = []


def L(a, b):
    return set(range(a, b + 1))


ALL = L(1, 5)


def PL(x, y, z=0.0, rz=0.0):
    return T((x, y, z)) @ Rz(rz)


def mod(name, built, bevel=0.012, segs=2):
    light = None
    if isinstance(built, tuple):
        built, light = built
    MODS[name] = dict(meshes=built.meshes("MOD_" + name, (0, 0, 0), bevel, segs), light=light)


def add(name, b, pivot=(0, 0, 0), levels=ALL, bevel=0.012, segs=2, alt=None, M=None, light=None):
    """b built in world coordinates (pivot subtracted) or, when M is given, around the origin."""
    if name in COMPS:
        raise RuntimeError("duplicate comp " + name)
    if M is None:
        meshes = b.meshes("SRC_" + name, pivot, bevel, segs)
        M = T(pivot)
    else:
        meshes = b.meshes("SRC_" + name, (0, 0, 0), bevel, segs)
    COMPS[name] = dict(meshes=meshes, M={lv: (alt[lv] if alt and lv in alt else M) for lv in levels}, light=light)


def use(name, modname, M, levels=ALL, alt=None, energy=None):
    if name in COMPS:
        raise RuntimeError("duplicate comp " + name)
    md = MODS[modname]
    light = (md["light"], energy) if md["light"] is not None and energy else None
    COMPS[name] = dict(meshes=md["meshes"], M={lv: (alt[lv] if alt and lv in alt else M) for lv in levels}, light=light)


def add_roof(prefix, R, levels, snow_bevel=0.03):
    for key, nm in (("panel_L", "_Roof_L"), ("panel_R", "_Roof_R")):
        b, piv = R[key]
        add(prefix + nm, b, piv, levels, bevel=0.01)
    for key, nm in (("snow_L", "_RoofSnow_L"), ("snow_R", "_RoofSnow_R")):
        b, piv = R[key]
        add(prefix + nm, b, piv, levels, bevel=snow_bevel, segs=3)
    b, piv = R["ridge"]
    add(prefix + "_RidgeSnow", b, piv, levels, bevel=0.0)


def wall(name, x0, x1, y0, y1, z0, z1, faces, levels, pivot=None):
    b = plank_wall(B(), P, x0, x1, y0, y1, z0, z1, faces=faces)
    add(name, b, pivot or ((x0 + x1) / 2, (y0 + y1) / 2, z0), levels, bevel=0.012)


def snow_mounds(b, pts, r=0.2):
    for x, y, s in pts:
        b.sph(P["snow"], r * s, loc=(x, y, 0.0), scale=(1.6, 1.0, 0.42), u=12, v=6)
    return b


# ================================================================== MODULES
mod("Bell", Pt.bell(P), bevel=0.0)
mod("WinArch", Pt.window_arched(P, 0.46, 0.42), bevel=0.006)
mod("WinArchSmall", Pt.window_arched(P, 0.44, 0.34), bevel=0.006)
mod("WinArchTiny", Pt.window_arched(P, 0.32, 0.26), bevel=0.006)
mod("WinSquare", Pt.window_square(P, 0.6, 0.62), bevel=0.006)
mod("WinSquareSmall", Pt.window_square(P, 0.36, 0.3), bevel=0.006)
mod("DoorDouble", Pt.door_double(P), bevel=0.008)
mod("Wreath", Pt.wreath(P, 0.15), bevel=0.0)
mod("LanternWall", Pt.lantern_wall(P), bevel=0.0)
mod("LanternHang", Pt.lantern_hanging(P), bevel=0.0)
mod("LanternPost", Pt.lantern_post(P), bevel=0.0)
mod("Fence", Pt.fence_section(P), bevel=0.012)
mod("Barrel", Pt.barrel(P), bevel=0.0)
mod("HayBale", Pt.hay_bale(P), bevel=0.04, segs=2)
mod("Sack", Pt.sack(P), bevel=0.0)
mod("Crate", Pt.crate(P), bevel=0.01)
mod("HollyBush", Pt.holly_bush(P), bevel=0.0)
mod("Dormer", Pt.dormer(P), bevel=0.008)
mod("Finial", Pt.finial(P), bevel=0.0)
mod("Star", Pt.star(P), bevel=0.01)
mod("Wheat", Pt.wheat_emblem(P), bevel=0.0)
mod("Blade", Pt.blade(P), bevel=0.008)
b = B()
b.tube(P["dsteel"], [(0, 0, 0), (0, 0, -0.3)], 0.008, segs=6)
b.cyl(P["gold"], 0.09, 0.07, loc=(0, 0, -0.33), r2=0.03, segs=14)
b.sph(P["glow"], 0.05, loc=(0, 0, -0.39), u=10, v=8)
mod("PendantLamp", (b, Vector((0, 0, -0.42))), bevel=0.0)
b = B()
b.box2(P["wood"], -0.45, 0.45, -0.13, 0.13, 0, 0.28)
b.box2(P["trim"], -0.47, 0.47, -0.15, 0.15, 0.27, 0.31)
b.box2(P["soil"], -0.42, 0.42, -0.1, 0.1, 0.28, 0.32)
for i, x in enumerate((-0.3, -0.1, 0.1, 0.3)):
    b.sph(P["holly"], 0.13, loc=(x, 0, 0.4), scale=(1, 0.9, 0.85), u=10, v=6)
    b.sph(P["berry"], 0.03, loc=(x + 0.04, -0.1, 0.43), u=8, v=6)
    b.sph(P["snow"], 0.09, loc=(x, 0.0, 0.49), scale=(1.2, 1, 0.35), u=10, v=5)
mod("PlanterBox", b, bevel=0.01)
b = B()
b.cyl(P["trim"], 0.17, 0.26, loc=(0, 0, 0.13), r2=0.2, segs=14)
b.tor(P["gold"], 0.2, 0.02, loc=(0, 0, 0.25), seg=16, sseg=5)
for i, (r, z, h) in enumerate(((0.3, 0.35, 0.4), (0.24, 0.6, 0.35), (0.17, 0.82, 0.32))):
    b.cyl(P["holly"], r, h, loc=(0, 0, z + h / 2 - 0.05), r2=0.04, segs=12)
    b.cyl(P["snow"], r * 0.6, 0.05, loc=(0, 0, z + h * 0.62), r2=r * 0.3, segs=12)
for i in range(7):
    a = i * 2.2
    zz = 0.42 + 0.08 * i
    rr = 0.27 - 0.025 * i
    b.sph(P["berry"] if i % 2 else P["gold"], 0.035, loc=(math.cos(a) * rr, math.sin(a) * rr, zz), u=8, v=6)
b.prism(P["gold"], [(math.cos(math.radians(90 + k * 36)) * (0.09 if k % 2 == 0 else 0.04),
                     1.17 + math.sin(math.radians(90 + k * 36)) * (0.09 if k % 2 == 0 else 0.04)) for k in range(10)],
        0.03, Matrix.Identity(4))
mod("PottedTree", b, bevel=0.0)

# ================================================================== MAIN HOUSE (all levels)
FH = 0.25
MX0, MX1, MY0, MY1, HE, HR = -1.4, 1.4, -1.2, 1.4, 2.35, 3.95
CY = (MY0 + MY1) / 2
b = B().box2(P["stone"], -1.52, 1.52, -1.32, 1.52, 0, FH)
for row, z in enumerate((0.065, 0.185)):
    for i in range(8):
        x = -1.52 + 0.19 + i * 0.38 + (0.095 if row else 0)
        if x > 1.45:
            continue
        b.box(P["stone2"] if (i + row) % 2 else P["stone"], (0.33, 0.035, 0.1), loc=(x, -1.335, z))
add("Main_Foundation", b, (0, CY, 0), bevel=0.02)
wall("Main_Wall_Front", MX0, MX1, MY0, MY0 + 0.1, FH, HE, ("-Y",), ALL)
wall("Main_Wall_Back", MX0, MX1, MY1 - 0.1, MY1, FH, HE, ("+Y",), ALL)
wall("Main_Wall_Left", MX0, MX0 + 0.1, MY0 + 0.1, MY1 - 0.1, FH, HE, ("-X",), ALL)
wall("Main_Wall_Right", MX1 - 0.1, MX1, MY0 + 0.1, MY1 - 0.1, FH, HE, ("+X",), ALL)
add("Main_Gable_Front", gable(B(), P, MX0, MX1, HE, HR - 0.03, MY0 + 0.045, face="-Y"), (0, MY0, HE), bevel=0.01)
add("Main_Gable_Back", gable(B(), P, MX0, MX1, HE, HR - 0.03, MY1 - 0.045, face="+Y"), (0, MY1, HE), bevel=0.01)
b = B()
for x in (MX0 - 0.005, MX1 + 0.005):
    for y in (MY0 - 0.005, MY1 + 0.005):
        column(b, P, x, y, FH, HE, s=0.13, base=False)
for y in (MY0 - 0.03, MY1 + 0.03):
    b.box2(P["trim"], MX0 - 0.08, MX1 + 0.08, y - 0.06, y + 0.06, HE - 0.1, HE + 0.02)
    b.box2(P["gold"], MX0 - 0.06, MX1 + 0.06, y - 0.075 if y < 0 else y + 0.055, y - 0.055 if y < 0 else y + 0.075, HE - 0.07, HE - 0.04)
b.box2(P["trim"], MX0 - 0.06, MX1 + 0.06, MY0 - 0.08, MY0 + 0.0, FH, FH + 0.09)
add("Main_CornerBeams", b, (0, MY0, FH), bevel=0.012)
R_MAIN = Pt.gable_roof(P, 0.0, CY, 1.4, MY1 - MY0, HE, HR, ovL=0.16, ovR=0.16, ovY=0.18)
add_roof("Main", R_MAIN, ALL)
fr = R_MAIN["front_ridge"]
use("Main_Finial", "Finial", T(fr + Vector((0, 0.02, 0.05))))
use("Main_Bell_L", "Bell", T((-0.12, MY0 - 0.1, 3.36)))
use("Main_Bell_R", "Bell", T((0.12, MY0 - 0.1, 3.36)))
add("Main_Bow", Pt.bow(B(), P, (0, MY0 - 0.09, 3.42), 1.15), (0, MY0 - 0.09, 3.42), bevel=0.0)
use("Main_GableWindow", "WinArchSmall", T((0, MY0 - 0.025, 2.45)))
add("Main_Garland", garland(B(), P, MX0 + 0.02, MX1 - 0.02, MY0 - 0.1, 2.3, 0.2, swags=2), (0, MY0 - 0.1, 2.3), bevel=0.0)
add("Main_Snowflake", snowflake(B(), P, (0, MY0 - 0.16, 2.3), 0.14), (0, MY0 - 0.16, 2.3), bevel=0.0)
use("Main_Door", "DoorDouble", T((0, MY0, FH)))
use("Main_Wreath", "Wreath", T((0, MY0 - 0.14, 1.42)))
use("Main_Lantern_L", "LanternWall", T((-0.88, MY0, 1.45)), energy=8)
use("Main_Lantern_R", "LanternWall", T((0.88, MY0, 1.45)), energy=8)
use("Main_Window_L", "WinArch", T((MX0, 0.15, 0.95)) @ Rz(-90))
use("Main_Window_R", "WinArch", T((MX1, 0.15, 0.95)) @ Rz(90))
b = B()
b.box2(P["stone2"], -0.62, 0.62, -1.7, -1.32, 0, 0.085)
b.box2(P["stone"], -0.55, 0.55, -1.52, -1.32, 0.085, 0.17)
for x in (-0.6, 0.62):
    b.sph(P["snow"], 0.09, loc=(x, -1.6, 0.09), scale=(1.4, 1.2, 0.5), u=10, v=6)
add("Main_Steps", b, (0, -1.5, 0), bevel=0.015)
b = B()
for s in (-1, 1):
    b.box(P["stone"], (0.24, 0.24, 0.42), loc=(s * 0.8, -1.55, 0.21))
    b.box(P["stone2"], (0.28, 0.28, 0.06), loc=(s * 0.8, -1.55, 0.45))
    b.sph(P["snow"], 0.15, loc=(s * 0.8, -1.55, 0.48), scale=(1.1, 1.1, 0.45), u=12, v=6)
add("Main_StepPillars", b, (0, -1.55, 0), bevel=0.015)
add("Main_GroundSnow", snow_mounds(B(), [(-1.5, -1.42, 0.9), (1.5, -1.44, 0.9), (-0.32, -1.86, 0.6), (0.36, -1.88, 0.55),
                                          (-1.55, 1.55, 0.8), (1.0, 1.6, 0.7)]), (0, -1.4, 0), bevel=0.0)
use("Bush_L", "HollyBush", T((-1.12, -1.66, 0)))
use("Fence_L", "Fence", PL(-2.38, -0.95), L(1, 4))
use("Fence_L2", "Fence", PL(-2.38, -0.95, 0, 90), L(1, 4))
use("Fence_R1", "Fence", PL(1.6, -0.95), {1})
use("Barrel", "Barrel", PL(2.02, -1.32), ALL,
    alt={2: PL(1.72, -0.75, 0.22), 3: PL(1.72, -0.75, 0.22), 4: PL(3.28, -1.6), 5: PL(3.35, -1.42, 0.06)})

# ================================================================== LV2 storage extension
add("Ext2_Foundation", B().box2(P["stone"], 1.4, 3.2, -1.3, 1.5, 0, 0.18).box2(P["stone2"], 1.45, 3.15, -1.33, -1.28, 0.04, 0.14),
    (2.3, 0.1, 0), L(2, 5), bevel=0.02)
b = B().box2(P["wood"], 1.45, 3.1, -1.18, 1.42, 0.18, 0.22)
for i in range(1, 7):
    x = 1.45 + 1.65 * i / 7
    b.box2(P["dwood"], x - 0.008, x + 0.008, -1.18, 1.42, 0.219, 0.224)
add("Ext2_Floor", b, (2.3, 0.1, 0.18), L(2, 5), bevel=0.0)
add("Ext2_Wall_Back", B().prism(P["red"], [(1.5, 0.22), (3.1, 0.22), (3.1, 1.72), (1.5, 2.1)], 0.1, T((0, 1.35, 0))),
    (2.3, 1.35, 0.22), {2}, bevel=0.012)
wall("Ext2_Wall_Right", 3.0, 3.1, -0.35, 1.3, 0.22, 1.72, ("+X",), {2})


def zlean(x):
    return 2.12 - (x - 1.4) * 0.4 / 1.7


add("Ext2_Column_FL", column(B(), P, 1.52, -1.1, 0.22, zlean(1.52) - 0.02), (1.52, -1.1, 0.22), {2})
add("Ext2_Column_FR", column(B(), P, 3.02, -1.1, 0.22, zlean(3.02) - 0.02), (3.02, -1.1, 0.22), {2})
b = beam(B(), P, (1.45, -1.1, zlean(1.45) - 0.07), (3.1, -1.1, zlean(3.1) - 0.07), s=0.11)
beam(b, P, (1.55, -1.1, 1.72), (1.85, -1.1, zlean(1.85) - 0.1), s=0.08)
beam(b, P, (2.99, -1.1, 1.4), (2.7, -1.1, zlean(2.7) - 0.1), s=0.08)
add("Ext2_Beam_Front", b, (2.3, -1.1, 1.8), {2})
b = B()
for y in (-0.45, 0.4, 1.22):
    beam(b, P, (1.42, y, zlean(1.42) - 0.05), (3.15, y, zlean(3.15) - 0.05), s=0.08)
add("Ext2_RoofFrame", b, (2.3, 0.4, 1.9), {2})
LR2 = Pt.lean_roof(P, 1.4, 3.1, -1.2, 1.4, 2.12, 1.72, ov=0.18, ovS=0.16, axis="X")
add("Ext2_Roof", LR2["panel"][0], LR2["panel"][1], {2}, bevel=0.01)
add("Ext2_RoofSnow", LR2["snow"][0], LR2["snow"][1], {2}, bevel=0.03, segs=3)
b = B()
b.cyl(P["steel"], 0.11, 1.0, loc=(0.75, 0.6, 3.45), segs=14)
b.tor(P["gold"], 0.115, 0.022, loc=(0.75, 0.6, 3.25), seg=16, sseg=5)
b.tor(P["gold"], 0.115, 0.022, loc=(0.75, 0.6, 3.7), seg=16, sseg=5)
add("Ext2_Vent_Pipe", b, (0.75, 0.6, 2.95), L(2, 3), bevel=0.0)
b = B()
b.cyl(P["gold"], 0.15, 0.05, loc=(0.75, 0.6, 3.97), segs=14)
b.cyl(P["steel"], 0.18, 0.14, loc=(0.75, 0.6, 4.07), r2=0.05, segs=14)
b.sph(P["snow"], 0.14, loc=(0.75, 0.6, 4.12), scale=(1.1, 1.1, 0.45), u=12, v=6)
add("Ext2_Vent_Cap", b, (0.75, 0.6, 3.95), L(2, 3), bevel=0.0)
use("Ext2_Lantern_Hanging", "LanternHang", T((2.3, -1.1, zlean(2.3) - 0.075)), L(2, 5),
    alt={3: T((1.95, -1.1, 1.95)), 4: T((3.58, -1.12, 1.7)), 5: T((3.61, -1.6, 1.79))}, energy=8)
# props
use("HayBale_1", "HayBale", PL(1.9, 0.85, 0.22), L(2, 5), alt={4: PL(3.62, 0.72, 0.22, 90), 5: PL(3.62, 0.72, 0.22, 90)})
use("HayBale_2", "HayBale", PL(2.5, 0.85, 0.22), L(2, 3))
use("HayBale_3", "HayBale", PL(2.2, 0.85, 0.6), L(2, 5), alt={4: PL(3.62, 0.72, 0.6, 90), 5: PL(3.62, 0.72, 0.6, 90)})
use("Sack_1", "Sack", PL(2.55, -0.7, 0.22), L(2, 5), alt={4: PL(3.42, -0.55, 0.22), 5: PL(3.42, -0.55, 0.22)})
use("Sack_2", "Sack", PL(2.82, -0.52, 0.22, 25), L(2, 5), alt={4: PL(3.77, -0.45, 0.22, -20), 5: PL(3.77, -0.45, 0.22, -20)})
use("Crate_1", "Crate", PL(1.85, 0.2, 0.22), L(2, 5), alt={4: PL(3.66, 0.05, 0.22), 5: PL(3.66, 0.05, 0.22)})
use("Crate_2", "Crate", PL(2.75, 0.25, 0.22, 10), L(2, 5), alt={4: PL(3.95, -1.6), 5: PL(2.05, -1.78)})
use("Fence_R2", "Fence", PL(3.2, -0.95), L(2, 3))
use("Fence_R2_Side", "Fence", PL(4.1, -0.95, 0, 90), L(2, 3))

# ================================================================== LV3 advanced
add("Ext3_Foundation_Rear", B().box2(P["stone"], 1.4, 3.2, 1.5, 2.75, 0, 0.18), (2.3, 2.1, 0), L(3, 5), bevel=0.02)
add("Ext3_Floor_Rear", B().box2(P["wood"], 1.5, 3.1, 1.42, 2.6, 0.18, 0.22), (2.3, 2.0, 0.18), L(3, 5), bevel=0.0)
wall("Ext3_Wall_Back", 1.4, 3.1, 2.5, 2.6, 0.22, 2.0, ("+Y",), L(3, 5))
wall("Ext3_Wall_Right", 3.0, 3.1, -0.35, 2.6, 0.22, 2.0, ("+X",), L(3, 5))
wall("Ext3_Wall_Left_Rear", 1.4, 1.5, 1.4, 2.5, 0.22, 2.0, ("-X",), L(3, 5))
add("Ext3_Column_FL", column(B(), P, 1.52, -1.1, 0.22, 1.95), (1.52, -1.1, 0.22), L(3, 5))
add("Ext3_Column_FR", column(B(), P, 3.02, -1.1, 0.22, 1.95), (3.02, -1.1, 0.22), L(3, 5))
b = B().box2(P["trim"], 1.45, 3.1, -1.16, -1.04, 1.95, 2.07)
b.box2(P["gold"], 1.47, 3.08, -1.175, -1.16, 1.99, 2.02)
beam(b, P, (1.55, -1.1, 1.62), (1.85, -1.1, 1.95), s=0.08)
beam(b, P, (2.99, -1.1, 1.62), (2.69, -1.1, 1.95), s=0.08)
add("Ext3_Beams", b, (2.27, -1.1, 1.95), L(3, 5))
R3 = Pt.gable_roof(P, 2.25, 0.7, 0.85, 3.8, 2.07, 3.05, ovL=0.0, ovR=0.15, ovY=0.16)
add_roof("Ext3", R3, {3})
add("Ext3_Gable_Front", gable(B(), P, 1.4, 3.1, 2.07, 3.02, -1.155, face="-Y"), (2.25, -1.155, 2.07), {3}, bevel=0.01)
add("Ext3_Gable_Back", gable(B(), P, 1.4, 3.1, 2.0, 3.02, 2.555, face="+Y"), (2.25, 2.555, 2.0), {3}, bevel=0.01)
use("Ext3_GableWindow", "WinSquareSmall", T((2.25, -1.2, 2.3)), {3})
use("Ext3_Dormer", "Dormer", T((0.65, -0.3, 2.83)) @ Rz(90), L(3, 5))
use("Ext3_PostLantern", "LanternPost", PL(-1.85, -1.45), L(3, 5), alt={5: PL(-1.62, -1.98)}, energy=8)
use("Ext3_Lantern_Hanging_2", "LanternHang", T((2.6, -1.1, 1.95)), {3}, energy=8)
SILO_R = 0.46
parts3, ztop3 = Pt.silo_parts(P, (3.63, 0.3), r=SILO_R)
for k, (bb, piv) in parts3.items():
    add("Silo3_" + k, bb, piv, {3}, bevel=0.0)
use("Silo3_Wheat", "Wheat", T((3.63, 0.3 - SILO_R - 0.025, 2.05)), {3})
use("Crate_3", "Crate", PL(1.85, 0.2, 0.64, 15), L(3, 5), alt={4: PL(3.95, -1.6, 0.42, 8), 5: PL(2.05, -1.78, 0.42, 12)})
use("Sack_3", "Sack", PL(2.25, -0.85, 0.22), L(3, 5), alt={4: PL(3.6, -1.95), 5: PL(3.78, -1.42, 0.06)})
use("HayBale_4", "HayBale", PL(2.5, 1.75, 0.22, 90), {3})

# ================================================================== LV4 deluxe (two-storey wing, chimney, new storage)
b = B()
b.box2(P["trim"], 1.4, 3.16, -1.26, -1.12, 2.0, 2.14)
b.box2(P["gold"], 1.42, 3.14, -1.275, -1.26, 2.05, 2.08)
b.box2(P["trim"], 3.06, 3.17, -1.26, 1.44, 2.0, 2.14)
b.box2(P["trim"], 1.4, 3.16, 1.32, 1.44, 2.0, 2.14)
add("Wing4_FloorBelt", b, (2.27, -1.2, 2.0), L(4, 5))
wall("Wing4_Wall_Front_Lower", 1.59, 2.95, -1.04, -0.96, 0.22, 1.95, ("-Y",), L(4, 5))
use("Wing4_Window_Lower", "WinSquare", T((2.27, -1.04, 0.74)), L(4, 5))
b = B().box2(P["wood"], 1.86, 2.68, -1.62, -1.36, 0, 0.3)
b.box2(P["trim"], 1.84, 2.7, -1.64, -1.34, 0.29, 0.33).box2(P["soil"], 1.89, 2.65, -1.59, -1.39, 0.3, 0.34)
for x in (2.0, 2.27, 2.54):
    b.sph(P["holly"], 0.14, loc=(x, -1.49, 0.42), scale=(1, 0.9, 0.8), u=10, v=6)
    b.sph(P["berry"], 0.03, loc=(x + 0.05, -1.6, 0.45), u=8, v=6)
    b.sph(P["snow"], 0.1, loc=(x, -1.49, 0.51), scale=(1.2, 1, 0.35), u=10, v=5)
add("Wing4_Planter", b, (2.27, -1.49, 0), L(4, 5), bevel=0.01)
wall("Wing4_Wall_Upper_Front", 1.4, 3.12, -1.2, -1.1, 2.14, 3.6, ("-Y",), L(4, 5))
use("Wing4_Window_Upper", "WinArch", T((2.26, -1.2, 2.45)), L(4, 5))
wall("Wing4_Wall_Upper_Right", 3.02, 3.12, -1.1, 1.4, 2.0, 3.6, ("+X",), L(4, 5))
wall("Wing4_Wall_Upper_Back", 1.4, 3.12, 1.3, 1.4, 2.0, 3.6, ("+Y",), L(4, 5))
wall("Wing4_Wall_Upper_Left", 1.4, 1.5, -1.1, 1.3, 2.3, 3.6, ("-X",), L(4, 5))
add("Wing4_Gable_Front", gable(B(), P, 1.4, 3.12, 3.6, 4.57, -1.155, face="-Y"), (2.26, -1.155, 3.6), L(4, 5), bevel=0.01)
add("Wing4_Gable_Back", gable(B(), P, 1.4, 3.12, 3.6, 4.57, 1.355, face="+Y"), (2.26, 1.355, 3.6), L(4, 5), bevel=0.01)
R4 = Pt.gable_roof(P, 2.26, 0.1, 0.86, 2.6, 3.6, 4.6, ovL=0.1, ovR=0.16, ovY=0.18)
add_roof("Wing4", R4, L(4, 5))
use("Wing4_Finial", "Finial", T(R4["front_ridge"] + Vector((0, 0.02, 0.05))), {4})
use("Wing5_Star", "Star", T(R4["front_ridge"] + Vector((0, 0.02, 0.06))), {5})
use("Wing4_Dormer_1", "Dormer", T((2.63, -0.5, 3.79)) @ Rz(90), L(4, 5))
use("Wing4_Dormer_2", "Dormer", T((2.63, 0.65, 3.79)) @ Rz(90), L(4, 5))
LR4 = Pt.lean_roof(P, 1.4, 2.6, 1.4, 3.1, 2.3, 2.0, ov=0.15, ovS=0.12, axis="Y")
add("Wing4_RearRoof", LR4["panel"][0], LR4["panel"][1], L(4, 5), bevel=0.01)
add("Wing4_RearRoofSnow", LR4["snow"][0], LR4["snow"][1], L(4, 5), bevel=0.03, segs=3)
b = B()
for x in (1.45, 3.05):
    b.prism(P["red"], [(1.4, 2.0), (2.6, 2.0), (1.4, 2.3)], 0.1, T((x, 0, 0)) @ Rz(90) @ Matrix.Diagonal((1, 1, 1, 1)))
add("Wing4_RearInfill", b, (2.25, 1.6, 2.0), L(4, 5), bevel=0.0)
b = garland(B(), P, 1.45, 3.12, -1.33, 2.1, 0.13, swags=2)
Pt.bow(b, P, (2.27, -1.36, 2.12), 0.8)
add("Wing4_Garland", b, (2.27, -1.33, 2.1), L(4, 5), bevel=0.0)
use("Wing4_Wreath", "Wreath", T((2.26, -1.27, 3.95)), L(4, 5))
use("Wing4_Lantern", "LanternWall", T((2.82, -1.04, 1.35)), L(4, 5), energy=8)
b = B()
for i in range(9):
    x = 1.43 + 0.2 * i
    b.box2(P["stone2"] if i % 2 else P["stone"], x - 0.09, x + 0.09, -1.36, -1.29, 0.0, 0.2)
b.box2(P["stone2"], 1.4, 3.2, -1.38, -1.28, 0.2, 0.24)
add("Found4_FrontStones", b, (2.3, -1.33, 0), L(4, 5), bevel=0.012)


def brick_block(x0, x1, y0, y1, z0, z1, m=None):
    b = B().box2(m or P["brick"], x0, x1, y0, y1, z0, z1)
    rows = max(1, int((z1 - z0) / 0.1))
    for r in range(1, rows):
        z = z0 + (z1 - z0) * r / rows
        b.box2(P["brick2"], x0 - 0.006, x1 + 0.006, y0 - 0.006, y1 + 0.006, z - 0.008, z + 0.008)
    return b


CHX, CHY = 1.17, 0.9
add("Chim4_Base", brick_block(CHX - 0.22, CHX + 0.22, CHY - 0.22, CHY + 0.22, 2.3, 2.95), (CHX, CHY, 2.3), L(4, 5), bevel=0.01)
for i, (za, zb) in enumerate(((2.95, 3.55), (3.55, 4.15), (4.15, 4.65))):
    add(f"Chim4_Sec_{i + 1}", brick_block(CHX - 0.2, CHX + 0.2, CHY - 0.2, CHY + 0.2, za, zb), (CHX, CHY, za), L(4, 5), bevel=0.01)
b = B().box2(P["gold"], CHX - 0.25, CHX + 0.25, CHY - 0.25, CHY + 0.25, 4.65, 4.72)
b.box2(P["brick2"], CHX - 0.23, CHX + 0.23, CHY - 0.23, CHY + 0.23, 4.72, 4.82)
b.cyl(P["dsteel"], 0.08, 0.1, loc=(CHX, CHY, 4.87), segs=10)
add("Chim4_Cap", b, (CHX, CHY, 4.65), L(4, 5), bevel=0.01)
b = B()
for sx in (-1, 1):
    b.sph(P["snow"], 0.12, loc=(CHX + sx * 0.12, CHY, 4.84), scale=(1.1, 1.8, 0.4), u=10, v=6)
add("Chim4_CapSnow", b, (CHX, CHY, 4.82), L(4, 5), bevel=0.0)
SMOKE_SRC = Vector((CHX, CHY, 4.95))
# storage 4
add("Sto4_Foundation", B().box2(P["stone"], 3.12, 4.14, -1.3, 1.28, 0, 0.18).box2(P["stone2"], 3.16, 4.1, -1.33, -1.28, 0.04, 0.14),
    (3.65, 0, 0), L(4, 5), bevel=0.02)
b = B().box2(P["wood"], 3.12, 4.04, -1.2, 1.2, 0.18, 0.22)
for i in range(1, 5):
    x = 3.12 + 0.92 * i / 5
    b.box2(P["dwood"], x - 0.008, x + 0.008, -1.2, 1.2, 0.219, 0.224)
add("Sto4_Floor", b, (3.6, 0, 0.18), L(4, 5), bevel=0.0)
wall("Sto4_Wall_Back", 3.12, 4.04, 1.1, 1.2, 0.22, 1.8, ("+Y",), L(4, 5))
wall("Sto4_Wall_Right", 3.94, 4.04, -0.4, 1.1, 0.22, 1.8, ("+X",), L(4, 5))
add("Sto4_Column_FR", column(B(), P, 3.97, -1.12, 0.22, 1.7), (3.97, -1.12, 0.22), L(4, 5))
b = B().box2(P["trim"], 3.12, 4.04, -1.18, -1.06, 1.7, 1.8)
beam(b, P, (3.94, -1.12, 1.42), (3.76, -1.12, 1.7), s=0.07)
add("Sto4_Beam_Front", b, (3.61, -1.12, 1.7), L(4, 5))
R_S4 = Pt.gable_roof(P, 3.58, 0.0, 0.46, 2.4, 1.8, 2.36, ovL=0.0, ovR=0.0, ovY=0.15)
add_roof("Sto4", R_S4, {4})
add("Sto4_Gable_Front", gable(B(), P, 3.12, 4.04, 1.8, 2.33, -1.155, face="-Y"), (3.58, -1.155, 1.8), {4}, bevel=0.01)

# ================================================================== LV5 grand
# greenhouse
GX0, GX1, GY0, GY1, GKW, GEZ, GRZ, GRY = -4.12, -1.45, -1.35, 1.05, 0.42, 1.75, 2.42, -0.15
b = B()
b.box2(P["stone"], GX0 - 0.02, GX1 + 0.02, GY0 - 0.02, GY0 + 0.1, 0, GKW)
b.box2(P["stone"], GX0 - 0.02, GX1 + 0.02, GY1 - 0.1, GY1 + 0.02, 0, GKW)
b.box2(P["stone"], GX0 - 0.02, GX0 + 0.1, GY0 + 0.1, GY1 - 0.1, 0, GKW)
for (x0, x1, y0, y1) in ((GX0 - 0.05, GX1 + 0.04, GY0 - 0.05, GY0 + 0.11), (GX0 - 0.05, GX1 + 0.04, GY1 - 0.11, GY1 + 0.05),
                         (GX0 - 0.05, GX0 + 0.11, GY0, GY1)):
    b.box2(P["trim"], x0, x1, y0, y1, GKW, GKW + 0.04)
b.box2(P["stone2"], GX0 + 0.1, GX1, GY0 + 0.1, GY1 - 0.1, 0, 0.06)
for i in range(7):
    x = GX0 + 0.2 + i * 0.38
    b.box2(P["stone2"], x - 0.16, x + 0.16, GY0 - 0.035, GY0 - 0.015, 0.06, 0.34)
add("GH5_Foundation", b, ((GX0 + GX1) / 2, GRY, 0), {5}, bevel=0.015)
GXS = [GX0 + 0.04, -3.23, -2.34, GX1 - 0.03]
b = B()
for x in GXS:
    for y in (GY0 + 0.04, GY1 - 0.04):
        b.box2(P["gold"], x - 0.03, x + 0.03, y - 0.03, y + 0.03, GKW, GEZ)
b.box2(P["gold"], GXS[0] - 0.03, GXS[0] + 0.03, GRY - 0.03, GRY + 0.03, GKW, GRZ)
add("GH5_Frame_Posts", b, ((GX0 + GX1) / 2, GRY, GKW), {5}, bevel=0.0)
b = B()
for y in (GY0 + 0.04, GY1 - 0.04):
    b.box2(P["gold"], GX0 + 0.01, GX1, y - 0.035, y + 0.035, GEZ - 0.03, GEZ + 0.04)
b.box2(P["gold"], GXS[0] - 0.035, GXS[0] + 0.035, GY0 + 0.04, GY1 - 0.04, GEZ - 0.03, GEZ + 0.04)
b.box2(P["gold"], GX0 + 0.01, GX1, GRY - 0.04, GRY + 0.04, GRZ - 0.04, GRZ + 0.04)
add("GH5_Frame_Beams", b, ((GX0 + GX1) / 2, GRY, GEZ), {5}, bevel=0.0)
b = B()
for x in GXS:
    beam(b, P, (x, GY0 + 0.04, GEZ), (x, GRY, GRZ), s=0.05, m=P["gold"])
    beam(b, P, (x, GY1 - 0.04, GEZ), (x, GRY, GRZ), s=0.05, m=P["gold"])
add("GH5_Rafters", b, ((GX0 + GX1) / 2, GRY, GRZ), {5}, bevel=0.0)
for i in range(3):
    x0, x1 = GXS[i] + 0.035, GXS[i + 1] - 0.035
    b = B().box2(P["glass"], x0, x1, GY0 + 0.03, GY0 + 0.05, GKW + 0.03, GEZ - 0.03)
    b.box2(P["gold"], x0, x1, GY0 + 0.025, GY0 + 0.055, (GKW + GEZ) / 2 - 0.012, (GKW + GEZ) / 2 + 0.012)
    b.box2(P["gold"], (x0 + x1) / 2 - 0.012, (x0 + x1) / 2 + 0.012, GY0 + 0.025, GY0 + 0.055, GKW + 0.03, GEZ - 0.03)
    add(f"GH5_Glass_Front_{i + 1}", b, ((x0 + x1) / 2, GY0 + 0.04, GKW), {5}, bevel=0.0)
for i, (y0, y1) in enumerate(((GY0 + 0.075, GRY - 0.035), (GRY + 0.035, GY1 - 0.075))):
    b = B().box2(P["glass"], GXS[0] - 0.01, GXS[0] + 0.01, y0, y1, GKW + 0.03, GEZ - 0.03)
    b.box2(P["gold"], GXS[0] - 0.015, GXS[0] + 0.015, y0, y1, (GKW + GEZ) / 2 - 0.012, (GKW + GEZ) / 2 + 0.012)
    add(f"GH5_Glass_Left_{i + 1}", b, (GXS[0], (y0 + y1) / 2, GKW), {5}, bevel=0.0)
b = B().prism(P["glass"], [(GY0 + 0.08, GEZ + 0.04), (GY1 - 0.08, GEZ + 0.04), (GRY, GRZ - 0.05)], 0.02,
              T((GXS[0], 0, 0)) @ Rz(90) @ Matrix.Diagonal((-1, 1, 1, 1)))
add("GH5_Glass_Gable", b, (GXS[0], GRY, GEZ), {5}, bevel=0.0)
slope_f = math.degrees(math.atan2(GRZ - GEZ, GRY - (GY0 + 0.04)))
slope_b = math.degrees(math.atan2(GRZ - GEZ, (GY1 - 0.04) - GRY))
Lf = math.hypot(GRZ - GEZ, GRY - (GY0 + 0.04))
Lb = math.hypot(GRZ - GEZ, (GY1 - 0.04) - GRY)
for i in range(3):
    x0, x1 = GXS[i] + 0.03, GXS[i + 1] - 0.03
    xc = (x0 + x1) / 2
    yc = (GY0 + 0.04 + GRY) / 2
    b = B().box(P["glass"], (x1 - x0, Lf - 0.06, 0.02), M=T((xc, yc, (GEZ + GRZ) / 2 + 0.03)) @ Rx(slope_f))
    add(f"GH5_Glass_Roof_F{i + 1}", b, (xc, GRY, GRZ), {5}, bevel=0.0)
    yc = (GY1 - 0.04 + GRY) / 2
    b = B().box(P["glass"], (x1 - x0, Lb - 0.06, 0.02), M=T((xc, yc, (GEZ + GRZ) / 2 + 0.03)) @ Rx(-slope_b))
    add(f"GH5_Glass_Roof_B{i + 1}", b, (xc, GRY, GRZ), {5}, bevel=0.0)
b = B().tube(P["snow"], [(GX0 - 0.04, GRY, GRZ + 0.06), ((GX0 + GX1) / 2, GRY, GRZ + 0.07), (GX1, GRY, GRZ + 0.06)], 0.07, segs=8)
add("GH5_RidgeSnow", b, ((GX0 + GX1) / 2, GRY, GRZ), {5}, bevel=0.0)
b = B()
for y, s in ((GY0 + 0.02, -1), (GY1 - 0.02, 1)):
    b.box2(P["snow"], GX0 - 0.04, GX1, y - 0.07, y + 0.07, GEZ + 0.03, GEZ + 0.11)
    for i in range(7):
        x = GX0 + 0.15 + i * 0.4
        b.sph(P["snow"], 0.05, loc=(x, y + s * 0.07, GEZ + 0.03), scale=(1.2, 1, 1.6), u=8, v=6)
b.box2(P["snow"], GX0 - 0.06, GX0 + 0.06, GY0, GY1, GEZ + 0.03, GEZ + 0.1)
add("GH5_EaveSnow", b, ((GX0 + GX1) / 2, GRY, GEZ), {5}, bevel=0.02, segs=2)
b = B()
for y in (GY0 + 0.3, GY1 - 0.3):
    b.box2(P["wood"], GX0 + 0.2, GX1 - 0.12, y - 0.16, y + 0.16, 0.48, 0.54)
    for x in (GX0 + 0.25, GX1 - 0.17):
        b.box2(P["dwood"], x - 0.03, x + 0.03, y - 0.13, y + 0.13, 0.06, 0.48)
add("GH5_Bench", b, ((GX0 + GX1) / 2, GRY, 0.06), {5}, bevel=0.008)
for nm, y in (("GH5_Plants", GY0 + 0.3), ("GH5_PlantsBack", GY1 - 0.3)):
    b = B()
    for i in range(8):
        x = GX0 + 0.38 + i * 0.3
        b.cyl(P["trim"], 0.08, 0.13, loc=(x, y, 0.605), r2=0.1, segs=8)
        b.cyl(P["soil"], 0.085, 0.015, loc=(x, y, 0.67), segs=6)
        if i % 3 == 1:
            for k in range(5):
                a = k * 1.256
                b.sph(P["berry"], 0.07, loc=(x + math.cos(a) * 0.06, y + math.sin(a) * 0.06, 0.78), scale=(1.3, 1.3, 0.5), u=5, v=3)
            b.sph(P["gold"], 0.03, loc=(x, y, 0.8), u=8, v=5)
        else:
            b.sph(P["leaf"], 0.12, loc=(x, y, 0.8), scale=(1, 1, 0.9), u=8, v=5)
            b.sph(P["leaf"], 0.08, loc=(x + 0.05, y - 0.03, 0.9), u=8, v=6)
    add(nm, b, ((GX0 + GX1) / 2, y, 0.54), {5}, bevel=0.0)
for i, x in enumerate((-3.6, -2.78, -1.98)):
    use(f"GH5_Lamp_{i + 1}", "PendantLamp", T((x, GRY, GRZ - 0.05)), {5}, energy=12)
use("GH5_Planter_1", "PlanterBox", PL(-3.5, -1.55), {5})
use("GH5_Planter_2", "PlanterBox", PL(-2.42, -1.55), {5})
add("GH5_Garland", garland(B(), P, GX0, GX1 - 0.05, GY0 - 0.06, GEZ - 0.02, 0.13, swags=3), ((GX0 + GX1) / 2, GY0 - 0.06, GEZ), {5}, bevel=0.0)
use("GH5_Lantern", "LanternPost", PL(-4.05, -1.8), {5}, energy=8)
# rear-left wing
add("Rear5_Foundation", B().box2(P["stone"], -3.35, -1.42, 1.12, 2.8, 0, 0.22), (-2.38, 1.96, 0), {5}, bevel=0.02)
b = B()
plank_wall(b, P, -3.3, -1.45, 1.15, 1.25, 0.22, 2.6, faces=("-Y",))
plank_wall(b, P, -3.3, -1.45, 2.65, 2.75, 0.22, 2.6, faces=("+Y",))
plank_wall(b, P, -3.3, -3.2, 1.25, 2.65, 0.22, 2.6, faces=("-X",))
plank_wall(b, P, -1.55, -1.45, 1.25, 2.65, 0.22, 2.6, faces=())
for x in (-3.31, -1.44):
    for y in (1.14, 2.76):
        column(b, P, x, y, 0.22, 2.6, s=0.12, base=False)
add("Rear5_Walls", b, (-2.38, 1.95, 0.22), {5}, bevel=0.012)
add("Rear5_Gable_Front", gable(B(), P, -3.3, -1.45, 2.6, 3.55, 1.195, face="-Y"), (-2.375, 1.195, 2.6), {5}, bevel=0.01)
add("Rear5_Gable_Back", gable(B(), P, -3.3, -1.45, 2.6, 3.55, 2.705, face="+Y"), (-2.375, 2.705, 2.6), {5}, bevel=0.01)
R5 = Pt.gable_roof(P, -2.375, 1.95, 0.925, 1.6, 2.6, 3.58, ovL=0.15, ovR=0.12, ovY=0.15)
add_roof("Rear5", R5, {5})
use("Rear5_Window", "WinArchTiny", T((-2.375, 1.15, 2.66)), {5})
use("Rear5_Finial", "Finial", T(R5["front_ridge"] + Vector((0, 0.02, 0.05))), {5})
# windmill
WX, WY = 0.8, 2.65
b = B().cyl(P["stone"], 0.58, 0.3, loc=(WX, WY, 0.15), segs=20)
for i in range(10):
    a = 2 * math.pi * i / 10
    b.box(P["stone2"], (0.2, 0.05, 0.22), M=T((WX + math.cos(a) * 0.585, WY + math.sin(a) * 0.585, 0.15)) @ Rz(math.degrees(a) + 90))
add("Wind5_Base", b, (WX, WY, 0), {5}, bevel=0.0)
for i, (za, zb, ra, rb) in enumerate(((0.3, 1.8, 0.5, 0.46), (1.8, 3.3, 0.46, 0.42), (3.3, 4.6, 0.42, 0.38))):
    b = B().cyl(P["red"], ra, zb - za, loc=(WX, WY, (za + zb) / 2), r2=rb, segs=20)
    for k in range(10):
        a = 2 * math.pi * (k + 0.5) / 10
        rr = (ra + rb) / 2 + 0.004
        b.box(P["groove"], (0.018, 0.02, zb - za - 0.04), M=T((WX + math.cos(a) * rr, WY + math.sin(a) * rr, (za + zb) / 2)) @ Rz(math.degrees(a)))
    if i == 2:
        b.box(P["glow"], (0.2, 0.03, 0.26), loc=(WX, WY - 0.4, 3.95))
        b.box(P["trim"], (0.28, 0.04, 0.05), loc=(WX, WY - 0.41, 3.8))
        b.box(P["trim"], (0.28, 0.04, 0.05), loc=(WX, WY - 0.41, 4.1))
    add(f"Wind5_Tower_{i + 1}", b, (WX, WY, za), {5}, bevel=0.0)
b = B()
for z, r in ((1.8, 0.47), (3.3, 0.43), (4.6, 0.39)):
    b.tor(P["gold"], r, 0.03, loc=(WX, WY, z), seg=24, sseg=6)
add("Wind5_Rings", b, (WX, WY, 1.8), {5}, bevel=0.0)
b = B().cyl(P["roof"], 0.56, 0.85, loc=(WX, WY, 4.6 + 0.425), r2=0.02, segs=16)
b.tor(P["gold"], 0.56, 0.03, loc=(WX, WY, 4.62), seg=20, sseg=6)
b.sph(P["gold"], 0.07, loc=(WX, WY, 5.5), u=10, v=8)
b.cyl(P["gold"], 0.03, 0.16, loc=(WX, WY, 5.63), r2=0.0, segs=8)
add("Wind5_Cap", b, (WX, WY, 4.6), {5}, bevel=0.0)
b = B().cyl(P["snow"], 0.43, 0.3, loc=(WX, WY, 5.0), r2=0.16, segs=16)
for i in range(9):
    a = 2 * math.pi * i / 9
    b.sph(P["snow"], 0.07, loc=(WX + math.cos(a) * 0.55, WY + math.sin(a) * 0.55, 4.66), scale=(1, 1, 1.4), u=8, v=6)
add("Wind5_CapSnow", b, (WX, WY, 4.85), {5}, bevel=0.0)
HUB = Vector((WX, WY - 0.6, 5.0))
b = B().cyl(P["gold"], 0.13, 0.22, loc=HUB, rot=(90, 0, 0), segs=16)
b.cyl(P["dwood"], 0.05, 0.4, loc=(WX, WY - 0.42, 5.0), rot=(90, 0, 0), segs=10)
b.sph(P["gold"], 0.08, loc=HUB + Vector((0, -0.12, 0)), u=10, v=8)
add("Wind5_Hub", b, tuple(HUB), {5}, bevel=0.0)
BLADE_C = HUB + Vector((0, -0.08, 0))
for i in range(4):
    use(f"Wind5_Blade_{i + 1}", "Blade", T(BLADE_C) @ Ry(45 + 90 * i), {5})
# silo 5
parts5, ztop5 = Pt.silo_parts(P, (3.63, 1.95), r=SILO_R)
for k, (bb, piv) in parts5.items():
    add("Silo5_" + k, bb, piv, {5}, bevel=0.0)
use("Silo5_Wheat", "Wheat", T((3.63, 1.95 - SILO_R - 0.025, 2.75)), {5})
# pipes + hopper
HPX, HPY = 3.0, -1.92
gold_pts = [(3.63, 1.47, 3.05), (3.63, -1.4, 3.05), (3.58, -1.75, 3.0), (3.3, -1.92, 2.95), (3.08, HPY, 2.85), (HPX, HPY, 2.6), (HPX, HPY, 1.45)]
b = B().tube(P["gold"], gold_pts, 0.055, segs=10)
for p in (gold_pts[0], gold_pts[1], gold_pts[-1], (3.63, 0.0, 3.05)):
    b.cyl(P["steel"], 0.085, 0.05, loc=p, rot=((90, 0, 0) if p[2] > 2.9 and p != gold_pts[-1] else (0, 0, 0)), segs=12)
add("Pipe5_Gold", b, (3.4, -0.2, 3.0), {5}, bevel=0.0)
steel_pts = [(3.22, 1.88, 2.55), (3.0, 1.8, 2.55), (2.85, 1.6, 2.55), (2.85, 1.38, 2.55)]
b = B().tube(P["steel"], steel_pts, 0.05, segs=10)
b.cyl(P["gold"], 0.075, 0.04, loc=steel_pts[-1], rot=(90, 0, 0), segs=12)
b.cyl(P["gold"], 0.075, 0.04, loc=(3.2, 1.88, 2.55), rot=(0, 90, 0), segs=12)
add("Pipe5_Steel", b, (3.0, 1.65, 2.55), {5}, bevel=0.0)
b = B().box(P["stone"], (0.18, 0.18, 0.1), loc=(3.45, -1.84, 0.05))
b.cyl(P["gold"], 0.035, 2.9, loc=(3.45, -1.84, 1.5), segs=10)
b.box(P["gold"], (0.14, 0.14, 0.04), loc=(3.45, -1.84, 2.94))
add("Pipe5_Support", b, (3.45, -1.84, 0), {5}, bevel=0.0)
b = B()
for dx in (-0.24, 0.24):
    for dy in (-0.24, 0.24):
        b.box(P["dsteel"], (0.05, 0.05, 0.78), loc=(HPX + dx, HPY + dy, 0.39))
b.box2(P["dsteel"], HPX - 0.25, HPX + 0.25, HPY - 0.255, HPY - 0.225, 0.25, 0.29)
b.box2(P["dsteel"], HPX - 0.25, HPX + 0.25, HPY + 0.225, HPY + 0.255, 0.25, 0.29)
add("Hopper5_Legs", b, (HPX, HPY, 0), {5}, bevel=0.0)
b = B().cyl(P["steel"], 0.33, 0.55, loc=(HPX, HPY, 0.78 + 0.275), segs=20)
b.tor(P["gold"], 0.335, 0.022, loc=(HPX, HPY, 0.9), seg=22, sseg=5)
b.tor(P["gold"], 0.335, 0.022, loc=(HPX, HPY, 1.22), seg=22, sseg=5)
b.cyl(P["gold"], 0.35, 0.06, loc=(HPX, HPY, 1.36), r2=0.2, segs=20)
b.cyl(P["steel"], 0.08, 0.1, loc=(HPX, HPY, 1.42), segs=12)
b.sph(P["snow"], 0.24, loc=(HPX, HPY, 1.36), scale=(1, 1, 0.3), u=14, v=6)
add("Hopper5_Tank", b, (HPX, HPY, 0.78), {5}, bevel=0.0)
b = B().cyl(P["steel"], 0.08, 0.32, loc=(HPX, HPY, 0.62), r2=0.33, segs=20)
b.cyl(P["dsteel"], 0.05, 0.22, loc=(HPX, HPY, 0.36), segs=10)
b.box(P["gold"], (0.14, 0.2, 0.03), loc=(HPX, HPY - 0.05, 0.25), rot=(25, 0, 0))
add("Hopper5_Spout", b, (HPX, HPY, 0.78), {5}, bevel=0.0)
# storage 5 upgrade
b = B().box2(P["stone2"], 3.12, 4.12, -1.68, -1.25, 0, 0.06)
for i in range(6):
    x = 3.2 + i * 0.17
    b.box(P["yellow"] if i % 2 == 0 else P["black"], (0.12, 0.3, 0.012), loc=(x, -1.5, 0.064), rot=(0, 0, 30))
add("Sto5_Dock", b, (3.62, -1.46, 0), {5}, bevel=0.0)
add("Sto5_Column_FL", column(B(), P, 3.19, -1.6, 0.06, 1.84), (3.19, -1.6, 0.06), {5})
add("Sto5_Column_FR", column(B(), P, 3.97, -1.6, 0.06, 1.84), (3.97, -1.6, 0.06), {5})
b = B().box2(P["trim"], 3.12, 4.04, -1.66, -1.54, 1.79, 1.89)
b.box2(P["gold"], 3.14, 4.02, -1.675, -1.66, 1.82, 1.85)
add("Sto5_Beam_Front", b, (3.61, -1.6, 1.79), {5})
R_S5 = Pt.gable_roof(P, 3.58, -0.24, 0.46, 2.88, 1.89, 2.53, ovL=0.0, ovR=0.0, ovY=0.12)
add_roof("Sto5", R_S5, {5})
add("Sto5_Gable_Front", gable(B(), P, 3.12, 4.04, 1.89, 2.5, -1.63, face="-Y"), (3.58, -1.63, 1.89), {5}, bevel=0.01)
use("Sto5_Wreath", "Wreath", T((3.58, -1.74, 2.12)), {5})
add("Sto5_Garland", garland(B(), P, 3.15, 4.01, -1.72, 1.83, 0.1, swags=2), (3.58, -1.72, 1.83), {5}, bevel=0.0)
use("Ent5_Tree_L", "PottedTree", PL(-0.86, -2.08), {5})
use("Ent5_Tree_R", "PottedTree", PL(0.86, -2.08), {5})

EXTRA_LIGHTS = [  # warm interior light so windows read as lit
    ("Main_Interior", ALL, (0.0, 0.1, 1.5), 40.0),
    ("Wing_Interior", L(4, 5), (2.25, 0.1, 2.8), 30.0),
    ("GH_Interior", {5}, (-2.8, -0.15, 1.3), 30.0),
]

# ================================================================== static level collections
OBJ = {}   # (lv, comp) -> [objects]


def part_name(prefix, comp, me):
    return f"{prefix}_{comp}" + ("_Glow" if me.name.endswith("_Glow") else "")


for name, c in COMPS.items():
    for me in c["meshes"]:
        me["fh_comp"] = name
for lv in range(1, 6):
    coll = LVC[lv]
    for name, c in COMPS.items():
        if lv not in c["M"]:
            continue
        obs = []
        for me in c["meshes"]:
            ob = make_object(part_name(f"LV0{lv}", name, me), me, c["M"][lv], coll)
            ob["fh_comp"] = name
            ob["fh_level"] = lv
            obs.append(ob)
        OBJ[(lv, name)] = obs
        if c["light"]:
            off, energy = c["light"]
            ld = bpy.data.lights.new(f"LV0{lv}_{name}_Light", "POINT")
            ld.energy = energy
            ld.color = (1.0, 0.72, 0.42)
            ld.shadow_soft_size = 0.06
            lo = bpy.data.objects.new(f"LV0{lv}_{name}_Light", ld)
            lo.location = c["M"][lv] @ Vector(off)
            coll.objects.link(lo)
    for nm, lvs, pos, energy in EXTRA_LIGHTS:
        if lv in lvs:
            ld = bpy.data.lights.new(f"LV0{lv}_{nm}_Light", "POINT")
            ld.energy = energy
            ld.color = (1.0, 0.7, 0.4)
            ld.shadow_soft_size = 0.3
            lo = bpy.data.objects.new(f"LV0{lv}_{nm}_Light", ld)
            lo.location = pos
            coll.objects.link(lo)

# shared modules / editable sources (excluded from view layer, kept for editing + reuse)
seen = set()
for name, c in COMPS.items():
    for me in c["meshes"]:
        if me.name in seen:
            continue
        seen.add(me.name)
        M = Matrix.Identity(4) if me.name.startswith("MOD_") else next(iter(c["M"].values()))
        make_object(me.name, me, M, CO["01_Shared_Modules"])
# material board
for i, m in enumerate(sorted(F.MATS.values(), key=lambda m: m.name)):
    b = B().box(m, (0.25, 0.25, 0.25), loc=(0, 0, 0))
    ob = make_object("MATSWATCH_" + m.name, b.meshes("MATSWATCH_" + m.name)[0], T((-6 + (i % 8) * 0.35, -6 - (i // 8) * 0.35, 0.125)), CO["02_Materials"])
# reference image
img_path = os.path.join(ROOT_DIR, "reference", "Farmhouse_Reference.png")
if os.path.exists(img_path):
    img = bpy.data.images.load(img_path, check_existing=True)
    ref = bpy.data.objects.new("REF_Farmhouse_Reference", None)
    ref.empty_display_type = "IMAGE"
    ref.data = img
    ref.empty_display_size = 8.0
    ref.location = (0, 6, 4)
    ref.rotation_euler = (math.radians(90), 0, 0)
    CO["00_Reference"].objects.link(ref)
# footprint guide
me = bpy.data.meshes.new("Farmhouse_MaxFootprint")
vs = [(x, y, z) for z in (0.0, FZ) for y in (-FY, FY) for x in (-FX, FX)]
es = [(0, 1), (1, 3), (3, 2), (2, 0), (4, 5), (5, 7), (7, 6), (6, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
me.from_pydata(vs, es, [])
fp = bpy.data.objects.new("Farmhouse_MaxFootprint", me)
fp.display_type = "WIRE"
fp.hide_render = True
fp["footprint_studs"] = [FOOT_STUDS["x"], FOOT_STUDS["y"], FOOT_STUDS["z"]]
fp["note"] = "Non-rendering max build box. Edit FOOT_STUDS in build_farmhouse.py and rebuild."
CO["03_Footprint_Guide"].objects.link(fp)
org = bpy.data.objects.new("Farmhouse_Origin", None)
org.empty_display_type = "ARROWS"
org.empty_display_size = 0.6
CO["03_Footprint_Guide"].objects.link(org)

# ================================================================== animation events
EV = {k: [] for k in range(1, 5)}
LIGHT_T = {k: {} for k in range(1, 5)}
RUNTIME = {k: [] for k in range(1, 5)}


def E(k, comp, kind, t, d=0.0, **kw):
    EV[k].append(dict(comp=comp, kind=kind, t=t, d=d, **kw))


def IN(k, c, t, d, off=(0, -2.0, 1.0), rot=(0, 0, 0), settle=0.04, scale=None):
    E(k, c, "in", t, d, off=off, rot=rot, settle=settle, scale=scale)


def DROP(k, c, t, d, h=2.0, rot=(0, 0, 0)):
    IN(k, c, t, d, off=(0, 0, h), rot=rot, settle=0.04)


def RISE(k, c, t, d, depth=0.4):
    IN(k, c, t, d, off=(0, 0, -depth), settle=0.0)


def STACK(k, c, t, d, h=1.2):
    IN(k, c, t, d, off=(0, 0, h), settle=0.025)


def SLIDE(k, c, t, d, off):
    IN(k, c, t, d, off=off, settle=0.03)


def SNOW(k, c, t, d):
    IN(k, c, t, d, off=(0, 0, 0.45), scale=(1.0, 1.0, 0.2), settle=0.015)


def POP(k, c, t, d):
    IN(k, c, t, d, off=(0, 0, 0.0), scale=(0.15, 0.15, 0.15), settle=0.0)


def HINGE(k, c, t, d, side):
    IN(k, c, t, d, off=(0, 0, 0.5), rot=(0, 55 if side == "L" else -55, 0), settle=0.03)


def HINGEX(k, c, t, d, side):
    IN(k, c, t, d, off=(0, 0, 0.4), rot=(-50 if side == "F" else 50, 0, 0), settle=0.02)


def OUT(k, c, t, d, off=(0, -2.0, 1.0), rot=(0, 0, 0), lift=0.12):
    E(k, c, "out", t, d, off=off, rot=rot, lift=lift)


def VIA(k, c, t_out, d_out, park, t_in, d_in, lift=0.35):
    E(k, c, "via", t_out, d_out, park=park, t_in=t_in, d_in=d_in, lift=lift)


def SWING(k, c, t, d, axis=0, amp=6.0, cycles=3):
    E(k, c, "swing", t, d, axis=axis, amp=amp, cycles=cycles, secondary=True)


def SPININ(k, c, t, d, off, rot, pre, spin_t):
    E(k, c, "spinin", t, d, off=off, rot=rot, pre=pre, spin_t=spin_t)


def LIGHT(k, c, t):
    LIGHT_T[k][c] = t


# ---------- clip 1 : LV1 -> LV2 (4.2 s)
K = 1
OUT(K, "Fence_R1", 0.0, 0.5, off=(1.4, -1.6, 0.6), rot=(0, 0, 35))
VIA(K, "Barrel", 0.08, 0.5, (0.6, -1.0, 0.0), 2.85, 0.45)
VIA(K, "Main_RoofSnow_R", 0.12, 0.45, (0.25, 0, 0.55), 2.05, 0.35, lift=0.08)
RISE(K, "Ext2_Foundation", 0.5, 0.35, 0.35)
DROP(K, "Ext2_Floor", 0.72, 0.3, 0.9)
IN(K, "Ext2_Column_FL", 0.85, 0.32, off=(0.3, -2.2, 2.0), rot=(0, 0, 35))
IN(K, "Ext2_Column_FR", 0.95, 0.32, off=(1.2, -2.2, 2.0), rot=(0, 0, -35))
SLIDE(K, "Ext2_Wall_Back", 0.92, 0.4, (0, 2.2, 0.3))
SLIDE(K, "Ext2_Wall_Right", 1.02, 0.4, (2.2, 0, 0.3))
IN(K, "Ext2_Beam_Front", 1.15, 0.35, off=(0, -1.8, 1.6), rot=(0, 25, 0))
IN(K, "Ext2_RoofFrame", 1.4, 0.32, off=(0, 0, 1.6), rot=(0, 0, 12))
IN(K, "Ext2_Roof", 1.62, 0.4, off=(0.9, 0, 1.3), rot=(0, -35, 0))
SNOW(K, "Ext2_RoofSnow", 2.0, 0.35)
DROP(K, "Ext2_Vent_Pipe", 1.85, 0.4, 1.6)
DROP(K, "Ext2_Vent_Cap", 2.2, 0.28, 0.8, rot=(0, 0, 90))
DROP(K, "Crate_1", 2.3, 0.35, 1.6, rot=(0, 0, 30))
DROP(K, "Crate_2", 2.4, 0.35, 1.6, rot=(0, 0, -30))
DROP(K, "HayBale_1", 2.5, 0.4, 1.8)
DROP(K, "HayBale_2", 2.62, 0.4, 1.8)
DROP(K, "HayBale_3", 2.78, 0.4, 1.8)
IN(K, "Sack_1", 2.9, 0.35, off=(0, -1.8, 1.0), rot=(0, 0, 40))
IN(K, "Sack_2", 3.02, 0.35, off=(0.4, -1.8, 1.0), rot=(0, 0, -40))
IN(K, "Ext2_Lantern_Hanging", 3.4, 0.35, off=(0.3, -1.2, 0.6))
SWING(K, "Ext2_Lantern_Hanging", 3.75, 0.45, axis=0, amp=10, cycles=3)
IN(K, "Fence_R2", 3.45, 0.4, off=(1.2, -1.6, 0.5), rot=(0, 0, -30))
IN(K, "Fence_R2_Side", 3.55, 0.4, off=(1.4, 0, 0.5), rot=(0, 0, 30))
LIGHT(K, "Ext2_Lantern_Hanging", 3.85)
SWING(K, "Main_Bell_L", 3.72, 0.48, amp=5, cycles=2)
SWING(K, "Main_Bell_R", 3.78, 0.42, amp=5, cycles=2)

# ---------- clip 2 : LV2 -> LV3 (4.8 s)
K = 2
OUT(K, "Ext2_RoofSnow", 0.0, 0.45, off=(0.5, 0, 1.2))
OUT(K, "Ext2_Roof", 0.12, 0.55, off=(1.6, 0.3, 1.8), rot=(0, -40, 15))
OUT(K, "Ext2_RoofFrame", 0.3, 0.5, off=(0.4, 0, 2.0), rot=(0, 0, 20))
OUT(K, "Ext2_Beam_Front", 0.35, 0.45, off=(0, -1.8, 1.6), rot=(0, 25, 0))
OUT(K, "Ext2_Column_FL", 0.42, 0.4, off=(0.3, -2.0, 1.8), rot=(0, 0, 30))
OUT(K, "Ext2_Column_FR", 0.48, 0.4, off=(1.0, -2.0, 1.8), rot=(0, 0, -30))
OUT(K, "Ext2_Wall_Back", 0.4, 0.45, off=(0, 2.0, 0.4))
OUT(K, "Ext2_Wall_Right", 0.45, 0.45, off=(2.0, 0, 0.4))
VIA(K, "Crate_1", 0.05, 0.45, (-0.1, -1.7, 0), 3.95, 0.4)
VIA(K, "Crate_2", 0.1, 0.45, (0.3, -1.9, 0), 4.05, 0.4)
VIA(K, "HayBale_1", 0.12, 0.45, (-0.2, -2.0, 0), 4.15, 0.4)
VIA(K, "HayBale_2", 0.18, 0.45, (0.3, -2.0, 0), 4.25, 0.4)
VIA(K, "HayBale_3", 0.02, 0.45, (0.0, -2.5, -0.38), 4.35, 0.4)
VIA(K, "Sack_1", 0.15, 0.4, (-0.2, -1.0, 0), 4.0, 0.35)
VIA(K, "Sack_2", 0.2, 0.4, (0.4, -1.0, 0), 4.1, 0.35)
VIA(K, "Barrel", 0.25, 0.4, (-0.5, -0.9, -0.22), 3.9, 0.4)
VIA(K, "Ext2_Lantern_Hanging", 0.1, 0.4, (0, -1.0, 0.5), 3.75, 0.35)
VIA(K, "Fence_R2_Side", 0.15, 0.4, (0.5, -0.6, 0.4), 4.2, 0.4)
RISE(K, "Ext3_Foundation_Rear", 0.7, 0.35)
DROP(K, "Ext3_Floor_Rear", 0.85, 0.3, 0.8)
IN(K, "Ext3_Column_FL", 0.9, 0.35, off=(0.3, -2.2, 2.0), rot=(0, 0, 35))
IN(K, "Ext3_Column_FR", 1.0, 0.35, off=(1.2, -2.2, 2.0), rot=(0, 0, -35))
SLIDE(K, "Ext3_Wall_Right", 1.1, 0.4, (2.2, 0, 0.3))
SLIDE(K, "Ext3_Wall_Left_Rear", 1.2, 0.4, (0, 2.0, 1.5))
SLIDE(K, "Ext3_Wall_Back", 1.3, 0.4, (0, 2.2, 0.3))
IN(K, "Ext3_Beams", 1.4, 0.35, off=(0, -1.8, 1.5), rot=(0, 20, 0))
SLIDE(K, "Ext3_Gable_Front", 1.6, 0.35, (0, -1.8, 1.0))
SLIDE(K, "Ext3_Gable_Back", 1.66, 0.35, (0, 1.8, 1.0))
DROP(K, "Ext3_Dormer", 1.75, 0.4, 1.2, rot=(0, 0, 25))
HINGE(K, "Ext3_Roof_L", 1.9, 0.4, "L")
HINGE(K, "Ext3_Roof_R", 2.0, 0.4, "R")
SNOW(K, "Ext3_RoofSnow_L", 2.3, 0.3)
SNOW(K, "Ext3_RoofSnow_R", 2.36, 0.3)
SNOW(K, "Ext3_RidgeSnow", 2.45, 0.3)
IN(K, "Ext3_GableWindow", 2.4, 0.3, off=(0, -1.2, 0.2))
RISE(K, "Silo3_Base", 2.6, 0.3, 0.3)
for i in range(4):
    STACK(K, f"Silo3_Wall_{i + 1}", 2.72 + 0.13 * i, 0.3, 1.4)
    DROP(K, f"Silo3_Ring_{i + 1}", 3.02 + 0.13 * i, 0.22, 0.9)
DROP(K, "Silo3_Roof", 3.42, 0.3, 1.2)
SNOW(K, "Silo3_RoofSnow", 3.6, 0.2)
DROP(K, "Silo3_Ornament", 3.62, 0.18, 0.6)
IN(K, "Silo3_Wheat", 3.65, 0.35, off=(0, -1.6, 0.3), rot=(0, 0, 180))
RISE(K, "Ext3_PostLantern", 3.7, 0.35, 0.6)
IN(K, "Ext3_Lantern_Hanging_2", 3.75, 0.35, off=(0.3, -1.2, 0.6))
SWING(K, "Ext3_Lantern_Hanging_2", 4.1, 0.5, amp=10, cycles=3)
IN(K, "Crate_3", 4.2, 0.3, off=(0, -1.6, 1.4), rot=(0, 0, 40))
IN(K, "Sack_3", 4.3, 0.3, off=(0.2, -1.5, 0.9), rot=(0, 0, -30))
DROP(K, "HayBale_4", 4.4, 0.35, 1.6)
LIGHT(K, "Ext3_PostLantern", 4.3)
LIGHT(K, "Ext3_Lantern_Hanging_2", 4.35)
LIGHT(K, "Ext2_Lantern_Hanging", 4.35)
SWING(K, "Main_Bell_L", 4.3, 0.5, amp=5, cycles=2)
SWING(K, "Main_Bell_R", 4.35, 0.45, amp=5, cycles=2)

# ---------- clip 3 : LV3 -> LV4 (5.2 s)
K = 3
OUT(K, "Ext3_RidgeSnow", 0.0, 0.4, off=(0, 0, 1.4))
OUT(K, "Ext3_RoofSnow_L", 0.02, 0.45, off=(-0.4, 0, 1.3))
OUT(K, "Ext3_RoofSnow_R", 0.05, 0.45, off=(0.4, 0, 1.3))
OUT(K, "Ext3_Roof_L", 0.2, 0.55, off=(-0.3, 0, 2.2), rot=(0, 40, 0))
OUT(K, "Ext3_Roof_R", 0.25, 0.55, off=(0.6, 0, 2.2), rot=(0, -40, 0))
OUT(K, "Ext3_GableWindow", 0.3, 0.4, off=(0, -1.4, 0.4))
OUT(K, "Ext3_Gable_Front", 0.38, 0.5, off=(0, -2.0, 1.2))
OUT(K, "Ext3_Gable_Back", 0.42, 0.5, off=(0, 2.0, 1.2))
OUT(K, "Silo3_Ornament", 0.0, 0.4, off=(0.6, 0, 2.0))
OUT(K, "Silo3_RoofSnow", 0.03, 0.4, off=(0.4, 0, 1.6))
OUT(K, "Silo3_Roof", 0.1, 0.5, off=(1.0, 0, 1.8), rot=(0, -30, 0))
OUT(K, "Silo3_Wheat", 0.1, 0.4, off=(0.4, -1.6, 0.4))
for i, n in enumerate((4, 3, 2, 1)):
    OUT(K, f"Silo3_Ring_{n}", 0.2 + 0.14 * i, 0.4, off=(1.2, 0, 1.0))
    OUT(K, f"Silo3_Wall_{n}", 0.28 + 0.14 * i, 0.45, off=(1.4, 0.2, 0.8))
OUT(K, "Silo3_Base", 0.8, 0.35, off=(1.0, 0, -0.4))
OUT(K, "Ext2_Vent_Cap", 0.15, 0.4, off=(0.3, 0, 1.6))
OUT(K, "Ext2_Vent_Pipe", 0.3, 0.5, off=(0.6, 0, 1.8))
OUT(K, "Fence_R2", 0.05, 0.45, off=(1.4, -1.6, 0.5), rot=(0, 0, -30))
OUT(K, "Fence_R2_Side", 0.12, 0.45, off=(1.4, 0, 0.5), rot=(0, 0, 30))
OUT(K, "Ext3_Lantern_Hanging_2", 0.15, 0.4, off=(0.3, -1.6, 0.6))
OUT(K, "HayBale_4", 0.1, 0.45, off=(0.3, -2.0, 0.8))
OUT(K, "HayBale_2", 0.15, 0.45, off=(0.2, -2.0, 0.8))
VIA(K, "Crate_1", 0.05, 0.4, (0, -2.3, -0.22), 4.3, 0.4)
VIA(K, "Crate_3", 0.0, 0.4, (0.2, -2.6, -0.64), 4.62, 0.4)
VIA(K, "Crate_2", 0.1, 0.4, (0.3, -2.4, -0.22), 4.35, 0.4)
VIA(K, "HayBale_1", 0.12, 0.45, (0, -2.5, -0.22), 4.4, 0.4)
VIA(K, "HayBale_3", 0.02, 0.45, (0.2, -2.8, -0.6), 4.65, 0.4)
VIA(K, "Sack_1", 0.15, 0.4, (0, -1.6, -0.22), 4.5, 0.35)
VIA(K, "Sack_2", 0.2, 0.4, (0, -1.6, -0.22), 4.55, 0.35)
VIA(K, "Sack_3", 0.22, 0.4, (0, -1.4, -0.22), 4.6, 0.35)
VIA(K, "Barrel", 0.25, 0.4, (-0.3, -1.2, -0.22), 4.4, 0.4)
VIA(K, "Ext2_Lantern_Hanging", 0.1, 0.4, (0, -1.2, 0.4), 4.45, 0.35)
SWING(K, "Ext2_Lantern_Hanging", 4.8, 0.4, amp=8, cycles=2)
RISE(K, "Found4_FrontStones", 0.85, 0.3, 0.3)
IN(K, "Wing4_FloorBelt", 0.9, 0.4, off=(0, -1.8, 1.4))
SLIDE(K, "Wing4_Wall_Front_Lower", 0.95, 0.4, (0, -2.0, 0.2))
SLIDE(K, "Wing4_Wall_Upper_Front", 1.1, 0.4, (0, -2.0, 1.0))
SLIDE(K, "Wing4_Wall_Upper_Right", 1.2, 0.4, (2.0, 0, 0.8))
SLIDE(K, "Wing4_Wall_Upper_Back", 1.3, 0.4, (0, 2.0, 0.8))
SLIDE(K, "Wing4_Wall_Upper_Left", 1.36, 0.4, (0, 0, 2.0))
IN(K, "Wing4_RearInfill", 1.5, 0.3, off=(0, 1.5, 0.5))
IN(K, "Wing4_RearRoof", 1.55, 0.4, off=(0, 1.6, 1.0), rot=(-20, 0, 0))
SLIDE(K, "Wing4_Gable_Front", 1.6, 0.35, (0, -1.8, 1.0))
SLIDE(K, "Wing4_Gable_Back", 1.66, 0.35, (0, 1.8, 1.0))
IN(K, "Wing4_Window_Upper", 1.8, 0.3, off=(0, -1.2, 0.2))
IN(K, "Wing4_Window_Lower", 1.85, 0.3, off=(0, -1.2, 0.2))
HINGE(K, "Wing4_Roof_L", 1.95, 0.4, "L")
HINGE(K, "Wing4_Roof_R", 2.05, 0.4, "R")
DROP(K, "Wing4_Dormer_1", 2.25, 0.4, 1.2, rot=(0, 0, 25))
DROP(K, "Wing4_Dormer_2", 2.38, 0.4, 1.2, rot=(0, 0, -25))
SNOW(K, "Wing4_RoofSnow_L", 2.5, 0.3)
SNOW(K, "Wing4_RoofSnow_R", 2.56, 0.3)
SNOW(K, "Wing4_RearRoofSnow", 2.62, 0.3)
SNOW(K, "Wing4_RidgeSnow", 2.7, 0.3)
DROP(K, "Wing4_Finial", 2.85, 0.25, 0.8)
IN(K, "Wing4_Wreath", 2.9, 0.3, off=(0, -1.2, 0.2), rot=(0, 0, 180))
DROP(K, "Chim4_Base", 3.0, 0.3, 1.4)
for i in range(3):
    STACK(K, f"Chim4_Sec_{i + 1}", 3.15 + 0.15 * i, 0.28, 1.2)
DROP(K, "Chim4_Cap", 3.72, 0.28, 0.8)
SNOW(K, "Chim4_CapSnow", 3.95, 0.25)
RISE(K, "Sto4_Foundation", 3.0, 0.3, 0.3)
DROP(K, "Sto4_Floor", 3.12, 0.3, 0.8)
IN(K, "Sto4_Column_FR", 3.2, 0.3, off=(1.0, -2.0, 1.8), rot=(0, 0, -35))
SLIDE(K, "Sto4_Wall_Back", 3.25, 0.35, (0, 2.0, 0.3))
SLIDE(K, "Sto4_Wall_Right", 3.3, 0.35, (2.0, 0, 0.3))
IN(K, "Sto4_Beam_Front", 3.45, 0.3, off=(0, -1.6, 1.4), rot=(0, 20, 0))
SLIDE(K, "Sto4_Gable_Front", 3.52, 0.3, (0, -1.6, 0.8))
HINGE(K, "Sto4_Roof_L", 3.6, 0.35, "L")
HINGE(K, "Sto4_Roof_R", 3.7, 0.35, "R")
SNOW(K, "Sto4_RoofSnow_L", 3.95, 0.25)
SNOW(K, "Sto4_RoofSnow_R", 4.0, 0.25)
SNOW(K, "Sto4_RidgeSnow", 4.05, 0.22)
IN(K, "Wing4_Lantern", 4.1, 0.3, off=(0.4, -1.2, 0.3))
IN(K, "Wing4_Garland", 4.2, 0.4, off=(0, -1.0, 0.6))
IN(K, "Wing4_Planter", 4.25, 0.35, off=(0, -1.6, 0.0))
LIGHT(K, "Wing4_Lantern", 4.45)
LIGHT(K, "Ext2_Lantern_Hanging", 4.8)
SWING(K, "Main_Bell_L", 4.7, 0.5, amp=5, cycles=2)
SWING(K, "Main_Bell_R", 4.75, 0.45, amp=5, cycles=2)
RUNTIME[K].append(dict(t=4.8, event="smoke_start", target="Chim4_Cap"))
RUNTIME[K].append(dict(t=4.4, event="windows_glow", target="Wing4"))

# ---------- clip 4 : LV4 -> LV5 (6.0 s)
K = 4
OUT(K, "Fence_L", 0.0, 0.5, off=(-1.6, -1.2, 0.5), rot=(0, 0, 30))
OUT(K, "Fence_L2", 0.08, 0.5, off=(-1.6, 0.3, 0.5), rot=(0, 0, -30))
OUT(K, "Sto4_RidgeSnow", 0.0, 0.4, off=(0, 0, 1.2))
OUT(K, "Sto4_RoofSnow_L", 0.02, 0.4, off=(-0.3, 0, 1.1))
OUT(K, "Sto4_RoofSnow_R", 0.05, 0.4, off=(0.4, 0, 1.1))
OUT(K, "Sto4_Roof_L", 0.2, 0.5, off=(-0.2, 0, 1.8), rot=(0, 40, 0))
OUT(K, "Sto4_Roof_R", 0.25, 0.5, off=(0.6, 0, 1.8), rot=(0, -40, 0))
OUT(K, "Sto4_Gable_Front", 0.32, 0.5, off=(0, -1.8, 1.0))
OUT(K, "Wing4_Finial", 0.1, 0.4, off=(0, 0, 1.2))
VIA(K, "Main_Lantern_L", 0.1, 0.4, (-0.2, -0.9, 0.3), 5.0, 0.35)
VIA(K, "Ext3_PostLantern", 0.15, 0.4, (0, -1.0, 0.3), 4.6, 0.4)
VIA(K, "Crate_2", 0.2, 0.4, (0.3, -1.0, 0), 4.4, 0.4)
VIA(K, "Crate_3", 0.15, 0.4, (0.3, -1.2, -0.42), 4.62, 0.4)
VIA(K, "Sack_3", 0.22, 0.4, (0.2, -0.8, 0), 4.5, 0.35)
VIA(K, "Barrel", 0.25, 0.4, (-0.2, -0.8, 0), 4.45, 0.4)
VIA(K, "Ext2_Lantern_Hanging", 0.25, 0.4, (0, -1.0, 0.4), 4.55, 0.35)
RISE(K, "GH5_Foundation", 0.8, 0.35, 0.4)
IN(K, "GH5_Frame_Posts", 1.0, 0.35, off=(0, 0, 2.0), rot=(0, 0, 10))
IN(K, "GH5_Frame_Beams", 1.15, 0.35, off=(0, -1.6, 1.4))
IN(K, "GH5_Rafters", 1.3, 0.35, off=(0, 0, 1.6))
for i in range(3):
    IN(K, f"GH5_Glass_Front_{i + 1}", 1.45 + 0.08 * i, 0.3, off=(0, -1.8, 0.3), settle=0.015)
IN(K, "GH5_Glass_Left_1", 1.6, 0.3, off=(-1.8, 0, 0.3), settle=0.015)
IN(K, "GH5_Glass_Left_2", 1.68, 0.3, off=(-1.8, 0, 0.3), settle=0.015)
IN(K, "GH5_Glass_Gable", 1.76, 0.3, off=(-1.8, 0, 0.5), settle=0.015)
for i in range(3):
    HINGEX(K, f"GH5_Glass_Roof_F{i + 1}", 1.8 + 0.06 * i, 0.32, "F")
    HINGEX(K, f"GH5_Glass_Roof_B{i + 1}", 1.86 + 0.06 * i, 0.32, "B")
RISE(K, "Rear5_Foundation", 0.9, 0.3, 0.3)
DROP(K, "Rear5_Walls", 1.05, 0.4, 2.0)
SLIDE(K, "Rear5_Gable_Front", 1.25, 0.35, (0, -1.6, 1.0))
SLIDE(K, "Rear5_Gable_Back", 1.3, 0.35, (0, 1.6, 1.0))
HINGE(K, "Rear5_Roof_L", 1.42, 0.35, "L")
HINGE(K, "Rear5_Roof_R", 1.5, 0.35, "R")
SNOW(K, "Rear5_RoofSnow_L", 1.75, 0.25)
SNOW(K, "Rear5_RoofSnow_R", 1.8, 0.25)
SNOW(K, "Rear5_RidgeSnow", 1.86, 0.22)
IN(K, "Rear5_Window", 1.9, 0.25, off=(0, -1.0, 0.2))
DROP(K, "Rear5_Finial", 2.0, 0.2, 0.6)
RISE(K, "Wind5_Base", 2.0, 0.3, 0.3)
for i in range(3):
    STACK(K, f"Wind5_Tower_{i + 1}", 2.1 + 0.12 * i, 0.28, 1.6)
DROP(K, "Wind5_Rings", 2.5, 0.25, 1.0)
DROP(K, "Wind5_Cap", 2.55, 0.28, 1.0)
SNOW(K, "Wind5_CapSnow", 2.75, 0.2)
IN(K, "Wind5_Hub", 2.7, 0.22, off=(0, -1.2, 0.3))
for i in range(4):
    a = math.radians(45 + 90 * i)
    SPININ(K, f"Wind5_Blade_{i + 1}", 2.8 + 0.06 * i, 0.22, off=(math.sin(a) * 1.2, -1.0, math.cos(a) * 1.2),
           rot=(0, 30, 0), pre=-45, spin_t=5.0)
RISE(K, "Silo5_Base", 3.0, 0.3, 0.3)
for i in range(4):
    STACK(K, f"Silo5_Wall_{i + 1}", 3.1 + 0.12 * i, 0.28, 1.4)
    DROP(K, f"Silo5_Ring_{i + 1}", 3.4 + 0.12 * i, 0.22, 0.9)
DROP(K, "Silo5_Roof", 3.8, 0.28, 1.2)
SNOW(K, "Silo5_RoofSnow", 3.98, 0.2)
DROP(K, "Silo5_Ornament", 4.02, 0.2, 0.6)
IN(K, "Silo5_Wheat", 3.95, 0.25, off=(0, -1.6, 0.3), rot=(0, 0, 180))
RISE(K, "Hopper5_Legs", 3.45, 0.3, 0.4)
DROP(K, "Hopper5_Spout", 3.62, 0.28, 1.0)
DROP(K, "Hopper5_Tank", 3.72, 0.3, 1.2)
RISE(K, "Pipe5_Support", 3.55, 0.3, 0.6)
IN(K, "Pipe5_Gold", 3.78, 0.38, off=(0.3, 0, 1.2), rot=(0, 0, 12))
IN(K, "Pipe5_Steel", 3.88, 0.32, off=(-0.3, 0.6, 0.8), rot=(0, 0, -15))
RISE(K, "Sto5_Dock", 4.0, 0.3, 0.15)
IN(K, "Sto5_Column_FL", 4.08, 0.3, off=(0.3, -1.8, 1.6), rot=(0, 0, 30))
IN(K, "Sto5_Column_FR", 4.14, 0.3, off=(1.0, -1.8, 1.6), rot=(0, 0, -30))
IN(K, "Sto5_Beam_Front", 4.25, 0.3, off=(0, -1.6, 1.3), rot=(0, 20, 0))
SLIDE(K, "Sto5_Gable_Front", 4.33, 0.3, (0, -1.6, 0.8))
HINGE(K, "Sto5_Roof_L", 4.42, 0.35, "L")
HINGE(K, "Sto5_Roof_R", 4.52, 0.35, "R")
SNOW(K, "Sto5_RoofSnow_L", 4.8, 0.25)
SNOW(K, "Sto5_RoofSnow_R", 4.85, 0.25)
SNOW(K, "Sto5_RidgeSnow", 4.9, 0.22)
RISE(K, "GH5_Bench", 4.3, 0.3, 0.5)
POP(K, "GH5_Plants", 4.5, 0.4)
POP(K, "GH5_PlantsBack", 4.6, 0.4)
SLIDE(K, "GH5_Planter_1", 4.6, 0.35, (0, -1.4, 0))
SLIDE(K, "GH5_Planter_2", 4.7, 0.35, (0, -1.4, 0))
for i in range(3):
    POP(K, f"GH5_Lamp_{i + 1}", 4.65 + 0.05 * i, 0.25)
SNOW(K, "GH5_RidgeSnow", 4.75, 0.3)
SNOW(K, "GH5_EaveSnow", 4.82, 0.3)
IN(K, "GH5_Garland", 4.95, 0.25, off=(0, -0.8, 0.3))
DROP(K, "Wing5_Star", 4.9, 0.25, 0.8, rot=(0, 0, 180))
IN(K, "Sto5_Wreath", 5.0, 0.22, off=(0, -1.0, 0.2), rot=(0, 0, 180))
IN(K, "Sto5_Garland", 5.0, 0.25, off=(0, -0.8, 0.4))
RISE(K, "GH5_Lantern", 5.0, 0.3, 0.6)
IN(K, "Ent5_Tree_L", 4.6, 0.35, off=(-0.4, -1.4, 0.6), rot=(0, 0, 40))
IN(K, "Ent5_Tree_R", 4.68, 0.35, off=(0.4, -1.4, 0.6), rot=(0, 0, -40))
SWING(K, "Main_Bell_L", 5.1, 0.9, amp=6, cycles=3)
SWING(K, "Main_Bell_R", 5.16, 0.84, amp=6, cycles=3)
SWING(K, "Ext2_Lantern_Hanging", 4.9, 0.6, amp=9, cycles=3)
for i, c in enumerate(("GH5_Lantern", "Ext3_PostLantern", "Main_Lantern_L", "Ext2_Lantern_Hanging")):
    LIGHT(K, c, 5.3 + 0.1 * i)
for i in range(3):
    LIGHT(K, f"GH5_Lamp_{i + 1}", 5.4 + 0.08 * i)
RUNTIME[K].append(dict(t=5.4, event="windows_glow", target="GH5"))
RUNTIME[K].append(dict(t=5.0, event="windmill_start", target="Wind5_Blade"))
RUNTIME[K].append(dict(t=5.5, event="smoke_start", target="Chim4_Cap"))
for k in range(1, 5):
    RUNTIME[k].append(dict(t=CLIP_LEN[k] / 60.0, event="swap_to_static", target=f"Farmhouse_LV0{k + 1}"))

# ================================================================== keyframe generation
PARK = T((0, 0, -60.0))


def fr(t):
    return int(round(t * F.FPS))


def Dm(p, off=(0, 0, 0), rot=(0, 0, 0), scl=(1, 1, 1)):
    R = Euler([math.radians(a) for a in rot], "XYZ").to_matrix().to_4x4()
    return T(Vector(p) + Vector(off)) @ R @ Matrix.Diagonal((scl[0], scl[1], scl[2], 1.0)) @ T(-Vector(p))


def keys_primary(ev, p, D0, N):
    """List of [frame, D, interp, park]."""
    kind, t, d = ev["kind"], ev["t"], ev["d"]
    f0, f1 = fr(t), fr(t + d)
    K_ = []
    if kind in ("in", "spinin"):
        off, rot = Vector(ev["off"]), ev["rot"]
        pre = (0, ev.get("pre", 0), 0) if kind == "spinin" else (0, 0, 0)
        scl = ev.get("scale") or (1, 1, 1)
        if f0 > 0:
            K_.append([0, PARK, "CONSTANT", True])
        R0 = tuple(rot[i] + pre[i] for i in range(3))
        K_.append([f0, Dm(p, off, R0, scl), "BEZIER", False])
        st = ev.get("settle", 0.0)
        if st and st > 0:
            fm = f0 + max(1, int(round((f1 - f0) * 0.72)))
            dirv = -off.normalized() if off.length > 1e-6 else Vector((0, 0, -1))
            sq = (1.05, 1.05, 0.9) if ev.get("scale") else (1, 1, 1)
            K_.append([fm, Dm(p, dirv * st, tuple(pre[i] - rot[i] * 0.04 for i in range(3)), sq), "BEZIER", False])
        K_.append([f1, Dm(p, (0, 0, 0), pre), "BEZIER", False])
        if kind == "spinin":
            fs = fr(ev["spin_t"])
            K_.append([fs, Dm(p, (0, 0, 0), pre), "BEZIER", False])
            K_.append([fs + (N - fs) // 2, Dm(p, (0, 0, 0), (0, pre[1] * 2 / 3, 0)), "LINEAR", False])
            K_.append([N, Matrix.Identity(4), "LINEAR", False])
    elif kind == "out":
        fl = f0 + max(1, int(round((f1 - f0) * 0.22)))
        K_ += [[0, Matrix.Identity(4), "BEZIER", False], [f0, Matrix.Identity(4), "BEZIER", False],
               [fl, Dm(p, (0, 0, ev["lift"])), "BEZIER", False],
               [f1, Dm(p, ev["off"], ev["rot"]), "CONSTANT", False], [min(f1 + 1, N), PARK, "CONSTANT", True]]
        if f0 == 0:
            K_.pop(0)
    elif kind == "via":
        fo0, fo1 = f0, f1
        fi0, fi1 = fr(ev["t_in"]), fr(ev["t_in"] + ev["d_in"])
        lift = ev["lift"]
        Dp = T(Vector(ev["park"])) @ D0
        K_ += [[0, D0, "BEZIER", False], [fo0, D0, "BEZIER", False],
               [fo0 + max(1, int((fo1 - fo0) * 0.3)), T((0, 0, lift)) @ D0, "BEZIER", False],
               [fo1, Dp, "BEZIER", False], [fi0, Dp, "BEZIER", False],
               [fi0 + max(1, int((fi1 - fi0) * 0.55)), T((0, 0, lift)), "BEZIER", False],
               [fi0 + max(2, int((fi1 - fi0) * 0.85)), T((0, 0, -0.015)), "BEZIER", False],
               [fi1, Matrix.Identity(4), "BEZIER", False]]
        if fo0 == 0:
            K_.pop(0)
    elif kind == "move":
        lift = ev.get("lift", 0.4)
        K_ += [[0, D0, "BEZIER", False], [f0, D0, "BEZIER", False],
               [f0 + max(1, int((f1 - f0) * 0.3)), T((0, 0, lift)) @ D0, "BEZIER", False],
               [f0 + max(2, int((f1 - f0) * 0.75)), T((0, 0, lift * 0.5)), "BEZIER", False],
               [f1, Matrix.Identity(4), "BEZIER", False]]
        if f0 == 0:
            K_.pop(0)
    return K_


def keys_secondary(ev, p):
    f0, f1 = fr(ev["t"]), fr(ev["t"] + ev["d"])
    K_ = []
    if ev["kind"] == "swing":
        steps = ev["cycles"] * 2
        for i in range(steps + 1):
            f = f0 + int(round((f1 - f0) * i / steps))
            r = [0, 0, 0]
            if 0 < i < steps:
                r[ev["axis"]] = ev["amp"] * (1 - i / steps) * (1 if i % 2 else -1)
            K_.append([f, Dm(p, (0, 0, 0), tuple(r)), "BEZIER", False])
    return K_


def default_event(name, Ma, Mb, N):
    """Safety net: any component that appears/disappears/moves without an authored event."""
    if Ma is None:
        return dict(comp=name, kind="in", t=N / 60 - 0.6, d=0.4, off=(0, 0, 1.5), rot=(0, 0, 0), settle=0.03, scale=None)
    if Mb is None:
        return dict(comp=name, kind="out", t=0.0, d=0.4, off=(0, 0, 1.5), rot=(0, 0, 0), lift=0.1)
    return dict(comp=name, kind="move", t=0.2, d=0.6, lift=0.4)


RIGS = {}
TWEEN = {}
rest_mats = {}


def ensure_rest(rig):
    return {b.name: b.matrix_local.copy() for b in rig.data.bones}


def make_rig(name, coll, bones):
    """bones: dict bone_name -> head Vector. Root at origin."""
    arm = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, arm)
    coll.objects.link(rig)
    arm.display_type = "STICK"
    rig.show_in_front = False
    bpy.context.view_layer.objects.active = rig
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    rig.select_set(True)
    with bpy.context.temp_override(active_object=rig, object=rig, selected_objects=[rig], selected_editable_objects=[rig]):
        bpy.ops.object.mode_set(mode="EDIT")
        root = arm.edit_bones.new("Root")
        root.head, root.tail = (0, 0, 0), (0, 0, 0.4)
        for bn, h in bones.items():
            eb = arm.edit_bones.new(bn)
            eb.head = h
            eb.tail = Vector(h) + Vector((0, 0, 0.2))
            eb.roll = 0.0
            eb.parent = root
            eb.use_connect = False
        bpy.ops.object.mode_set(mode="OBJECT")
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return rig


def new_action(idb, name):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    ad = idb.animation_data or idb.animation_data_create()
    slot = act.slots.new(id_type=idb.id_type, name=idb.name)
    ad.action = act
    ad.action_slot = slot
    return act


def set_interp(idb, interp_by_key):
    """interp_by_key: {(bone_or_None, frame): mode}"""
    ad = idb.animation_data
    for layer in ad.action.layers:
        for st in layer.strips:
            cb = st.channelbag(ad.action_slot)
            if cb is None:
                continue
            for fc in cb.fcurves:
                bn = None
                if fc.data_path.startswith('pose.bones["'):
                    bn = fc.data_path.split('"')[1]
                for kp in fc.keyframe_points:
                    mode = interp_by_key.get((bn, int(round(kp.co.x))), "BEZIER")
                    kp.interpolation = mode
                    if mode == "BEZIER":
                        kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def key_bone(rig, pb, rest, keys, interp_map):
    prev_q = None
    for f, D, mode, park in sorted(keys, key=lambda k: k[0]):
        pb.matrix = D @ rest
        q = pb.rotation_quaternion.copy()
        if prev_q is not None and prev_q.dot(q) < 0:
            q.negate()
            pb.rotation_quaternion = q
        prev_q = q
        pb.keyframe_insert("location", frame=f)
        pb.keyframe_insert("rotation_quaternion", frame=f)
        pb.keyframe_insert("scale", frame=f)
        interp_map[(pb.name, f)] = mode


def skin(ob, rig, group):
    vg = ob.vertex_groups.new(name=group)
    vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    md = ob.modifiers.new("Armature", "ARMATURE")
    md.object = rig
    ob.parent = rig
    ob.matrix_parent_inverse = Matrix.Identity(4)


def to_rbx_delta(D):
    """Blender world delta -> Roblox (studs, Roblox axes). Returns pos, quat(x,y,z,w), scale."""
    C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
    Dr = C @ D @ C.inverted()
    loc, rot, scl = Dr.decompose()
    return ([round(loc.x / STUD, 4), round(loc.y / STUD, 4), round(loc.z / STUD, 4)],
            [round(rot.x, 5), round(rot.y, 5), round(rot.z, 5), round(rot.w, 5)],
            [round(scl.x, 4), round(scl.y, 4), round(scl.z, 4)])


def rbx_pos(v):
    return [round(v[0] / STUD, 4), round(v[2] / STUD, 4), round(-v[1] / STUD, 4)]


for k in range(1, 5):
    a, bl = k, k + 1
    N = CLIP_LEN[k]
    coll = UPC[k]
    names = [n for n, c in COMPS.items() if a in c["M"] or bl in c["M"]]
    by_comp = {}
    for ev in EV[k]:
        if ev["comp"] not in COMPS:
            WARN.append(f"clip{k}: unknown comp {ev['comp']}")
            continue
        by_comp.setdefault(ev["comp"], []).append(ev)
    for n in names:
        c = COMPS[n]
        Ma, Mb = c["M"].get(a), c["M"].get(bl)
        evs = [e for e in by_comp.get(n, []) if not e.get("secondary")]
        need = Ma is None or Mb is None or (Ma - Mb).to_quaternion().angle > 1e-5 or (Ma.translation - Mb.translation).length > 1e-5 \
            if (Ma is not None and Mb is not None) else True
        if Ma is not None and Mb is not None:
            need = (Ma.translation - Mb.translation).length > 1e-5 or abs((Ma.to_quaternion().rotation_difference(Mb.to_quaternion())).angle) > 1e-4
        if need and not evs:
            WARN.append(f"clip{k}: auto event for {n}")
            by_comp.setdefault(n, []).insert(0, default_event(n, Ma, Mb, N))
        for e in evs:
            if e["kind"] == "out" and Mb is not None:
                WARN.append(f"clip{k}: {n} has 'out' but exists in LV{bl}")
            if e["kind"] in ("in", "spinin") and Ma is not None:
                WARN.append(f"clip{k}: {n} has 'in' but exists in LV{a}")
    animated = [n for n in names if n in by_comp]
    heads = {}
    for n in animated:
        c = COMPS[n]
        base = c["M"].get(bl) or c["M"].get(a)
        heads[n] = base.translation.copy()
    rig = make_rig(CLIP_NAME[k] + "_Rig", coll, heads)
    rest = ensure_rest(rig)
    act = new_action(rig, CLIP_NAME[k])
    act.use_frame_range = True
    act.frame_start, act.frame_end = 0, N
    interp_map = {}
    clip_tw = {}
    for n in animated:
        c = COMPS[n]
        Ma, Mb = c["M"].get(a), c["M"].get(bl)
        base = Mb if Mb is not None else Ma
        p = base.translation.copy()
        D0 = (Ma @ base.inverted()) if Ma is not None else Matrix.Identity(4)
        keys = []
        for e in by_comp[n]:
            if e.get("secondary"):
                continue
            keys += keys_primary(e, p, D0, N)
        if not keys:
            keys = [[0, D0, "BEZIER", False]]
        kf = {kk[0]: kk for kk in keys}
        for e in by_comp[n]:
            if e.get("secondary"):
                for kk in keys_secondary(e, p):
                    kf[kk[0]] = kk
        if 0 not in kf:
            kf[0] = [0, D0 if Ma is not None else PARK, "BEZIER" if Ma is not None else "CONSTANT", Ma is None]
        if N not in kf:
            last = kf[max(kf)]
            kf[N] = [N, Matrix.Identity(4) if Mb is not None else PARK, "BEZIER", Mb is None]
        keys = [kf[f] for f in sorted(kf)]
        for kk in keys:
            if kk[0] > N:
                WARN.append(f"clip{k}: {n} key at {kk[0]} > {N}")
        key_bone(rig, rig.pose.bones[n], rest[n], keys, interp_map)
        vis = [kk for kk in keys if not kk[3]]
        appear = None if Ma is not None else round(vis[0][0] / 60.0, 4)
        hide = None if Mb is not None else round([kk for kk in keys if kk[3]][-1][0] / 60.0, 4)
        tw_keys = []
        for kk in vis:
            pos, q, s = to_rbx_delta(kk[1])
            e = dict(t=round(kk[0] / 60.0, 4), p=pos, q=q, ease=kk[2])
            if max(abs(x - 1) for x in s) > 1e-3:
                e["s"] = s
            tw_keys.append(e)
        clip_tw[n] = dict(appear=appear, hide=hide, pivot=rbx_pos(p), keys=tw_keys,
                          fromLevel=(a if Ma is not None else None), toLevel=(bl if Mb is not None else None))
    set_interp(rig, interp_map)
    # meshes skinned to the rig
    for n in names:
        c = COMPS[n]
        base = c["M"].get(bl) or c["M"].get(a)
        grp = n if n in animated else "Root"
        for me in c["meshes"]:
            ob = make_object(part_name(f"U{a}{bl}", n, me), me.copy(), base, coll)
            ob.data.name = ob.name
            ob["fh_comp"] = n
            skin(ob, rig, grp)
    # lights following their lantern bones (preview of Roblox-side activation)
    for n in names:
        c = COMPS[n]
        if not c["light"] or bl not in c["M"]:
            continue
        off, energy = c["light"]
        ld = bpy.data.lights.new(f"U{a}{bl}_{n}_Light", "POINT")
        ld.color = (1.0, 0.72, 0.42)
        ld.shadow_soft_size = 0.06
        lo = bpy.data.objects.new(f"U{a}{bl}_{n}_Light", ld)
        coll.objects.link(lo)
        world = c["M"][bl] @ Vector(off)
        if n in animated:
            bone = rig.data.bones[n]
            tail = rig.matrix_world @ bone.matrix_local @ T((0, bone.length, 0))
            lo.parent = rig
            lo.parent_type = "BONE"
            lo.parent_bone = n
            lo.matrix_parent_inverse = tail.inverted()
            lo.location = world
        else:
            lo.location = world
        t_on = LIGHT_T[k].get(n)
        if t_on is None and n in animated and c["M"].get(a) is None:
            t_on = max(e["t"] + e["d"] for e in by_comp[n] if not e.get("secondary")) + 0.1
        if t_on is not None:
            new_action(ld, f"U{a}{bl}_{n}_LightOn")
            ld.energy = 0.0
            ld.keyframe_insert("energy", frame=0)
            ld.keyframe_insert("energy", frame=max(1, fr(t_on)))
            ld.energy = energy
            ld.keyframe_insert("energy", frame=min(N, fr(t_on) + 15))
            RUNTIME[k].append(dict(t=round(t_on, 3), event="light_on", target=n))
        else:
            ld.energy = energy
    for nm, lvs, pos, energy in EXTRA_LIGHTS:
        if bl in lvs:
            ld = bpy.data.lights.new(f"U{a}{bl}_{nm}_Light", "POINT")
            ld.energy = energy
            ld.color = (1.0, 0.7, 0.4)
            ld.shadow_soft_size = 0.3
            lo = bpy.data.objects.new(f"U{a}{bl}_{nm}_Light", ld)
            lo.location = pos
            coll.objects.link(lo)
    RIGS[k] = rig
    TWEEN[CLIP_NAME[k]] = dict(fromLevel=a, toLevel=bl, length=round(N / 60.0, 4), frames=N, comps=clip_tw,
                               stationary=sorted(n for n in names if n not in animated),
                               events=sorted(RUNTIME[k], key=lambda e: e["t"]))

# ================================================================== idle animations
IC = CO["30_Idle_Animations"]
rig = make_rig("Farmhouse_Idle_Windmill_Rig", IC, {"WindmillRotor": BLADE_C.copy()})
rest = ensure_rest(rig)
new_action(rig, "Farmhouse_Idle_Windmill").use_fake_user = True
im = {}
keys = []
for i in range(13):
    ang = 30 * i
    keys.append([i * 30, Dm(BLADE_C, (0, 0, 0), (0, ang, 0)), "LINEAR", False])
key_bone(rig, rig.pose.bones["WindmillRotor"], rest["WindmillRotor"], keys, im)
set_interp(rig, im)
for fc in rig.animation_data.action.layers[0].strips[0].channelbag(rig.animation_data.action_slot).fcurves:
    fc.modifiers.new("CYCLES")
rig.animation_data.action.frame_start, rig.animation_data.action.frame_end = 0, 360
rig.animation_data.action.use_frame_range = True
for i in range(4):
    for me in COMPS[f"Wind5_Blade_{i + 1}"]["meshes"]:
        ob = make_object(f"IDLE_Wind5_Blade_{i + 1}", me.copy(), COMPS[f"Wind5_Blade_{i + 1}"]["M"][5], IC)
        skin(ob, rig, "WindmillRotor")
for me in COMPS["Wind5_Hub"]["meshes"]:
    ob = make_object("IDLE_Wind5_Hub", me.copy(), COMPS["Wind5_Hub"]["M"][5], IC)
    skin(ob, rig, "WindmillRotor")
WIND_RIG = rig
bells = {"Main_Bell_L": 0, "Main_Bell_R": 12}
rig = make_rig("Farmhouse_Idle_ChristmasBells_Rig", IC, {n: COMPS[n]["M"][1].translation.copy() for n in bells})
rest = ensure_rest(rig)
act = new_action(rig, "Farmhouse_Idle_ChristmasBells")
im = {}
for n, ph in bells.items():
    p = COMPS[n]["M"][1].translation
    amp = 4.0 if ph == 0 else -3.5
    keys = [[f, Dm(p, (0, 0, 0), (amp * math.sin(2 * math.pi * f / 120.0), 0, 0)), "BEZIER", False] for f in (0, 30, 60, 90, 120)]
    key_bone(rig, rig.pose.bones[n], rest[n], keys, im)
    for me in COMPS[n]["meshes"]:
        ob = make_object("IDLE_" + n, me.copy(), COMPS[n]["M"][1], IC)
        skin(ob, rig, n)
set_interp(rig, im)
for fc in act.layers[0].strips[0].channelbag(rig.animation_data.action_slot).fcurves:
    fc.modifiers.new("CYCLES")
act.use_frame_range = True
act.frame_start, act.frame_end = 0, 120
BELL_RIG = rig
# smoke preview (Blender only; Roblox uses a ParticleEmitter, see Farmhouse_RuntimeEffects.json)
smoke_act = None
for i in range(6):
    b = B()
    s = 0.11
    b.sph(P["smoke"], s, u=10, v=6)
    b.sph(P["smoke"], s * 0.75, loc=(s * 0.7, 0, s * 0.2), u=8, v=6)
    b.sph(P["smoke"], s * 0.7, loc=(-s * 0.6, s * 0.2, s * 0.15), u=8, v=6)
    ob = make_object(f"IDLE_SmokePuff_{i + 1:02d}", b.meshes(f"IDLE_SmokePuff_{i + 1:02d}")[0], T(SMOKE_SRC), IC)
    if smoke_act is None:
        smoke_act = new_action(ob, "Farmhouse_Idle_ChimneySmoke")
    else:
        ad = ob.animation_data_create()
        slot = smoke_act.slots.new(id_type="OBJECT", name=ob.name)
        ad.action = smoke_act
        ad.action_slot = slot
    period = 150
    f0 = -i * (period // 6)
    ob.location, ob.scale = SMOKE_SRC, (0.35, 0.35, 0.35)
    ob.keyframe_insert("location", frame=f0)
    ob.keyframe_insert("scale", frame=f0)
    ob.location, ob.scale = SMOKE_SRC + Vector((0.35, 0.15, 1.5)), (1.7, 1.7, 1.5)
    ob.keyframe_insert("location", frame=f0 + period)
    ob.keyframe_insert("scale", frame=f0 + period)
    ad = ob.animation_data
    cb = smoke_act.layers[0].strips[0].channelbag(ad.action_slot)
    for fc in cb.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        fc.modifiers.new("CYCLES")
smoke_act.use_frame_range = True
smoke_act.frame_start, smoke_act.frame_end = 0, 150

# ================================================================== collision (simplified, per level)
GROUPS_BOX = ("Main", "Ext2", "Ext3", "Wing4", "Sto4", "Sto5", "Chim4", "GH5", "Rear5", "Hopper5")
GROUPS_CYL = ("Silo3", "Silo5", "Wind5")
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()


def world_bbox(obs):
    mn = Vector((1e9, 1e9, 1e9))
    mx = -mn
    for ob in obs:
        if ob.type != "MESH":
            continue
        ev = ob.evaluated_get(dg)
        me_ = ev.to_mesh()
        for v in me_.vertices:
            w = ob.matrix_world @ v.co
            mn = Vector(map(min, mn, w))
            mx = Vector(map(max, mx, w))
        ev.to_mesh_clear()
    return mn, mx


COL_INFO = {}
for lv in range(1, 6):
    groups = {}
    for (l2, n), obs in OBJ.items():
        if l2 != lv:
            continue
        g = n.split("_")[0]
        if g in GROUPS_BOX + GROUPS_CYL and "Snow" not in n and "Garland" not in n and "Lantern" not in n:
            groups.setdefault(g, []).extend(obs)
    COL_INFO[lv] = []
    for g, obs in groups.items():
        mn, mx = world_bbox(obs)
        mx.z = min(mx.z, FZ)
        nm = f"COL_LV0{lv}_{g}"
        b = B()
        if g in GROUPS_CYL:
            c_ = (mn + mx) / 2
            r = min(mx.x - mn.x, mx.y - mn.y) / 2 * 0.95
            top = mx.z if g != "Wind5" else 4.6
            b.cyl(P["stone"], r, top, loc=(c_.x, c_.y, top / 2), segs=8, smooth=False)
        else:
            b.box2(P["stone"], mn.x, mx.x, mn.y, mx.y, 0.0, mx.z)
        me_ = b.meshes(nm)[0]
        ob = make_object(nm, me_, Matrix.Identity(4), CO["40_Collision"])
        ob.display_type = "WIRE"
        ob.hide_render = True
        ob["fh_level"] = lv
        COL_INFO[lv].append(nm)

# ================================================================== render setup
CR = CO["90_Render_Setup"]
cam_d = bpy.data.cameras.new("CAM_Farmhouse")
cam_d.lens = 50
cam = bpy.data.objects.new("CAM_Farmhouse_Preview", cam_d)
CR.objects.link(cam)
cam.location = (5.2, -15.5, 7.4)
tgt = Vector((0.0, 0.3, 2.2))
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam
sun_d = bpy.data.lights.new("SUN_Key", "SUN")
sun_d.energy = 3.0
sun_d.color = (1.0, 0.95, 0.88)
sun_d.angle = math.radians(10)
sun = bpy.data.objects.new("SUN_Key", sun_d)
sun.rotation_euler = (math.radians(50), math.radians(-6), math.radians(-32))
CR.objects.link(sun)
fill_d = bpy.data.lights.new("AREA_Fill", "AREA")
fill_d.energy = 1200
fill_d.size = 10
fill = bpy.data.objects.new("AREA_Fill", fill_d)
fill.location = (-4, -10, 7)
fill.rotation_euler = (Vector((0, 0, 1.5)) - fill.location).to_track_quat("-Z", "Y").to_euler()
CR.objects.link(fill)
b = B().cyl(P["snow"], 60.0, 0.1, loc=(0, 0, -0.05), segs=64)
gnd = make_object("RENDER_GroundSnow", b.meshes("RENDER_GroundSnow")[0], T((0, 0, -0.001)), CR)
world = bpy.data.worlds.new("W_Cream")
sc.world = world
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (1.0, 0.92, 0.8, 1)
bg.inputs["Strength"].default_value = 0.8
sc.render.engine = "BLENDER_EEVEE"
try:
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
except TypeError:
    pass
sc.eevee.taa_render_samples = 48
try:
    sc.eevee.use_raytracing = True
except Exception:
    pass
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080

# ================================================================== validation
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
REPORT = dict(levels={}, transitions={}, warnings=WARN)
for lv in range(1, 6):
    obs = [o for o in LVC[lv].objects if o.type == "MESH"]
    mn, mx = world_bbox(obs)
    tris = 0
    mats = set()
    for ob in obs:
        ev = ob.evaluated_get(dg)
        me_ = ev.to_mesh()
        tris += sum(len(p.vertices) - 2 for p in me_.polygons)
        mats |= {m.name for m in me_.materials if m}
        ev.to_mesh_clear()
    inside = mn.x >= -FX - 1e-3 and mx.x <= FX + 1e-3 and mn.y >= -FY - 1e-3 and mx.y <= FY + 1e-3 and mn.z >= -0.1 and mx.z <= FZ + 1e-3
    door = COMPS["Main_Door"]["M"][lv].translation
    # floating check: every object must touch the ground or another object (bbox gap <= 3 cm)
    boxes = {}
    for ob in obs:
        bmn, bmx = world_bbox([ob])
        boxes[ob.name] = (bmn, bmx)
    floating = []
    for nm, (bmn, bmx) in boxes.items():
        if bmn.z <= 0.03:
            continue
        ok = False
        for nm2, (cmn, cmx) in boxes.items():
            if nm2 == nm:
                continue
            if all(bmn[i] <= cmx[i] + 0.03 and bmx[i] >= cmn[i] - 0.03 for i in range(3)):
                ok = True
                break
        if not ok:
            floating.append(nm)
    REPORT["levels"][lv] = dict(objects=len(obs), tris=tris, materials=len(mats), bbox_min=[round(v, 3) for v in mn],
                                bbox_max=[round(v, 3) for v in mx],
                                size_studs=[round((mx[i] - mn[i]) / STUD, 2) for i in range(3)], inside_footprint=inside,
                                door_pos=[round(v, 4) for v in door], floating=floating,
                                lights=len([o for o in LVC[lv].objects if o.type == "LIGHT"]))
for k in range(1, 5):
    a, bl = k, k + 1
    N = CLIP_LEN[k]
    res = {}
    for f, lv in ((0, a), (N, bl)):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        maxerr, worst, missing = 0.0, None, 0
        for ob in UPC[k].objects:
            if ob.type != "MESH":
                continue
            n = ob["fh_comp"]
            st = OBJ.get((lv, n))
            if st is None:
                continue
            twin = next((o for o in st if o.name[5:] == ob.name[4:]), None)
            if twin is None:
                missing += 1
                continue
            e1 = ob.evaluated_get(dg).to_mesh()
            e2 = twin.evaluated_get(dg).to_mesh()
            nv = min(len(e1.vertices), len(e2.vertices))
            step = max(1, nv // 40)
            err = 0.0
            for i in range(0, nv, step):
                w1 = ob.matrix_world @ e1.vertices[i].co
                w2 = twin.matrix_world @ e2.vertices[i].co
                err = max(err, (w1 - w2).length)
            ob.evaluated_get(dg).to_mesh_clear()
            twin.evaluated_get(dg).to_mesh_clear()
            if err > maxerr:
                maxerr, worst = err, ob.name
        res[f"frame{f}_vs_LV0{lv}"] = dict(max_err_m=round(maxerr, 6), worst=worst, unmatched=missing)
    act = RIGS[k].animation_data.action
    res["action"] = act.name
    res["frames"] = [int(act.frame_start), int(act.frame_end)]
    res["bones"] = len(RIGS[k].data.bones)
    res["animated_components"] = len(TWEEN[CLIP_NAME[k]]["comps"])
    REPORT["transitions"][CLIP_NAME[k]] = res
sc.frame_set(0)

# ================================================================== data files
FOOT = dict(studs=FOOT_STUDS, metres=dict(x=round(2 * FX, 3), y=round(2 * FY, 3), z=round(FZ, 3)),
            origin="centre of the box on the ground; front = Blender -Y = Roblox +Z (FBX import turned 180 deg, see docs)")
levels_parts = {}
for lv in range(1, 6):
    levels_parts[str(lv)] = sorted(n for n, c in COMPS.items() if lv in c["M"])
glow_parts = {str(lv): sorted(o.name for o in LVC[lv].objects if o.name.endswith("_Glow")) for lv in range(1, 6)}
glass_parts = {str(lv): sorted(o.name for o in LVC[lv].objects if o.type == "MESH" and any(m and m.get("fh_glass") for m in o.data.materials))
               for lv in range(1, 6)}
lights_rt = {}
for lv in range(1, 6):
    arr = []
    for n, c in COMPS.items():
        if lv in c["M"] and c["light"]:
            off, energy = c["light"]
            arr.append(dict(comp=n, part=f"LV0{lv}_{n}_Glow", pos=rbx_pos(c["M"][lv] @ Vector(off)), brightness=1.6, range=9,
                            color=[255, 190, 120]))
    for nm, lvs, pos, energy in EXTRA_LIGHTS:
        if lv in lvs:
            arr.append(dict(comp=nm, part=None, pos=rbx_pos(pos), brightness=1.2, range=14, color=[255, 180, 110]))
    lights_rt[str(lv)] = arr
upgrade_data = dict(
    generatedFrom="HappyPigFarm_ChristmasFarmhouse.blend (scripts/build_farmhouse.py)",
    units="studs; Roblox axes (X right, Y up, Z toward viewer = Blender -Y); 1 stud = 0.28 m",
    fps=60, footprint=FOOT,
    partNaming="Static FBX parts are named LV0N_<Component>[_Glow]. Strip the 'LV0N_' prefix to get the component name.",
    keyFormat="Each key: t (s), p = position delta (studs), q = rotation delta quaternion (x,y,z,w), optional s = scale, "
              "ease = interpolation INTO the next key (BEZIER=sine in-out, LINEAR, CONSTANT=hold). The delta is "
              "applied in model space: part.CFrame = origin * CFrame(p, q) * (origin:Inverse() * finalPartCFrame). "
              "'appear' = time the part becomes visible (hidden before), 'hide' = time it is removed.",
    levels=levels_parts, clips=TWEEN,
    idle=dict(
        Farmhouse_Idle_Windmill=dict(levels=[5], parts=[f"Wind5_Blade_{i + 1}" for i in range(4)] + ["Wind5_Hub"],
                                     pivot=rbx_pos(BLADE_C), axis=[0, 0, 1], periodSeconds=6.0, interpolation="linear",
                                     direction="clockwise seen from the front"),
        Farmhouse_Idle_ChristmasBells=dict(levels=[1, 2, 3, 4, 5], parts=list(bells), axis=[1, 0, 0], amplitudeDeg=4.0,
                                           periodSeconds=2.0, phaseSeconds={"Main_Bell_L": 0.0, "Main_Bell_R": 0.2},
                                           pivots={n: rbx_pos(COMPS[n]["M"][1].translation) for n in bells}),
        Farmhouse_Idle_ChimneySmoke=dict(levels=[4, 5], emitter="see Farmhouse_RuntimeEffects.json smoke")))
runtime = dict(
    units="studs, Roblox axes, positions relative to the farmhouse origin",
    neonParts=glow_parts, glassParts=glass_parts, glassTransparency=0.55, pointLights=lights_rt,
    smoke=dict(levels=[4, 5], pos=rbx_pos(SMOKE_SRC), attachTo="Chim4_Cap",
               particleEmitter=dict(Texture="rbxasset://textures/particles/smoke_main.dds", Color=[[0, [245, 245, 248]], [1, [220, 220, 228]]],
                                    LightEmission=0.0, LightInfluence=1.0, Size=[[0, 1.2], [0.5, 2.6], [1, 3.6]],
                                    Transparency=[[0, 0.25], [0.7, 0.55], [1, 1]], Lifetime=[3.2, 4.4], Rate=4,
                                    Speed=[2.2, 3.2], SpreadAngle=[10, 10], Acceleration=[0.6, 0.4, 0.2],
                                    RotSpeed=[-25, 25], Rotation=[0, 360], Drag=0.6, EmissionDirection="Top")),
    windmill=upgrade_data["idle"]["Farmhouse_Idle_Windmill"],
    bells=upgrade_data["idle"]["Farmhouse_Idle_ChristmasBells"],
    clipEvents={CLIP_NAME[k]: TWEEN[CLIP_NAME[k]]["events"] for k in range(1, 5)},
    collision={str(lv): COL_INFO[lv] for lv in range(1, 6)})
with open(os.path.join(EXPORT_DIR, "Farmhouse_UpgradeData.json"), "w", encoding="utf-8") as fh_:
    json.dump(upgrade_data, fh_, indent=1)
with open(os.path.join(EXPORT_DIR, "Farmhouse_RuntimeEffects.json"), "w", encoding="utf-8") as fh_:
    json.dump(runtime, fh_, indent=1)
with open(os.path.join(EXPORT_DIR, "build_report.json"), "w", encoding="utf-8") as fh_:
    json.dump(REPORT, fh_, indent=1)

# view layer: hide helper collections from renders / viewport clutter
vl = bpy.context.view_layer


def lc(name, node=None):
    node = node or vl.layer_collection
    for ch in node.children:
        if ch.name == name:
            return ch
        r = lc(name, ch)
        if r:
            return r


for n in ("01_Shared_Modules", "02_Materials", "40_Collision", "50_Export", "00_Reference"):
    lc(n).exclude = True
for n in ["11_Farmhouse_LV02", "12_Farmhouse_LV03", "13_Farmhouse_LV04", "14_Farmhouse_LV05",
          "20_Upgrade_LV01_LV02", "21_Upgrade_LV02_LV03", "22_Upgrade_LV03_LV04", "23_Upgrade_LV04_LV05", "30_Idle_Animations"]:
    lc(n).hide_viewport = True
text = bpy.data.texts.new("README_Farmhouse")
text.write(f"""Happy Pig Farm - Christmas Farmhouse LV1-LV5 (scripted build: scripts/build_farmhouse.py)
Units metres, 1 stud = 0.28 m. Max footprint {FOOT_STUDS} studs = guide object Farmhouse_MaxFootprint. Origin = footprint centre on the ground. Front = -Y.
10-14: complete static levels (independent objects; linked mesh data shared with 01_Shared_Modules).
20-23: construction rigs. Each has one armature (Root + one bone per moving component, rigid weights) and one baked action:
  {', '.join(f'{CLIP_NAME[k]} 0-{CLIP_LEN[k]}' for k in range(1, 5))}  (60 fps)
  Parts that are not on screen yet / any more are parked 60 m below ground (Roblox: use the appear/hide times in Farmhouse_UpgradeData.json).
30: idle rigs Farmhouse_Idle_Windmill (0-360, 1 turn / 6 s), Farmhouse_Idle_ChristmasBells (0-120), smoke preview Farmhouse_Idle_ChimneySmoke.
40: simplified collision boxes per level.  Preview: show one 1x/2x collection at a time.
""")
sc.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
summary = dict(ok=True, out=OUT_BLEND, comps=len(COMPS), mods=len(MODS), warnings=WARN,
               levels={lv: dict(tris=r["tris"], objects=r["objects"], materials=r["materials"], size_studs=r["size_studs"],
                                inside=r["inside_footprint"], floating=len(r["floating"])) for lv, r in REPORT["levels"].items()},
               transitions={n: {kk: v for kk, v in r.items() if kk.startswith("frame")} for n, r in REPORT["transitions"].items()})
print("@@JSON@@" + json.dumps(summary))
