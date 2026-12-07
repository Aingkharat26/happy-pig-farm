"""Build Christmas_Pork_Factory.blend: 5 levels, 4 upgrade actions, FX, camera, lights.
Run: blender -b --factory-startup --python-exit-code 1 -P build_factory.py -- <out.blend>
"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import fx_lib as F
from fx_lib import B, assemble, wiggle, light_on, show_at, clip_start, clip_end, arc
import parts as Pt
from parts import T, Ry, Rz, box_obj, gable_obj, gable_roof, roof_z, glow

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Christmas_Pork_Factory.blend")

# ------------------------------------------------------------------ scene
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"
sc.unit_settings.scale_length = 1.0
sc.render.fps = F.FPS
sc.frame_start, sc.frame_end = 1, F.SCENE_END

COLL = {}
for n in ["Factory_Common", "Factory_LV01", "Factory_LV02", "Factory_LV03", "Factory_LV04", "Factory_LV05", "Render_Setup"]:
    c = bpy.data.collections.new(n)
    sc.collection.children.link(c)
    COLL[n] = c
CM, C1, C2, C3, C4, C5, CR = (COLL[n] for n in ["Factory_Common", "Factory_LV01", "Factory_LV02", "Factory_LV03",
                                                  "Factory_LV04", "Factory_LV05", "Render_Setup"])
P = Pt.M_()

# Plot limits (Roblox Farm plot: factory slot 30 x 26 x 26 studs, origin = slot centre on the ground)
BOX = dict(x=(-15 * F.STUD, 15 * F.STUD), y=(-13 * F.STUD, 13 * F.STUD), z=(0.0, 26 * F.STUD))

LIGHTS = []


def point_light(name, coll, pos, energy, color=(1.0, 0.72, 0.4), radius=0.08):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    ob.location = pos
    coll.objects.link(ob)
    LIGHTS.append(ob)
    return ob


# ================================================================== COMMON
b = B()
b.box(P["snow"], (8.3, 7.0, 0.04), loc=(0, 0.1, 0.02))
F_pad = b.done("Common_SnowPad", CM, pivot=(0, 0.1, 0), bevel=0.02)

# ================================================================== LV1  Christmas Pork Butcher Shop
x0, x1, y0, y1, He, Hr, fh = -3.95, -1.95, -1.1, 1.1, 2.0, 3.05, 0.22
cx = (x0 + x1) / 2
L1 = {}
L1["found"] = box_obj("LV01_Foundation", C1, P["stone"], x0 - 0.04, x1 + 0.04, y0 - 0.06, y1 + 0.06, 0, fh, bevel=0.03)
b = B()
for xx in (x0 + 0.1, x1 - 0.06):
    for zz in (0.0, 0.16):
        b.box(P["gray"], (0.3, 0.3, 0.17), loc=(xx, y0 - 0.02, zz + 0.085))
L1["corner"] = b.done("LV01_CornerStones", C1, pivot=(cx, y0, 0), bevel=0.03)
L1["wall_back"] = box_obj("LV01_Wall_Back", C1, P["red"], x0, x1, y1 - 0.09, y1, fh, He)
L1["wall_left"] = box_obj("LV01_Wall_Left", C1, P["red"], x0, x0 + 0.09, y0, y1 - 0.09, fh, He)
L1["wall_right"] = box_obj("LV01_Wall_Right", C1, P["red"], x1 - 0.09, x1, y0, y1 - 0.09, fh, He)
L1["wall_front"] = box_obj("LV01_Wall_Front", C1, P["red"], x0 + 0.09, x1 - 0.09, y0, y0 + 0.09, fh, He)
L1["gable_f"] = gable_obj("LV01_Gable_Front", C1, P["red"], x0, x1, He, Hr - 0.02, y0 + 0.045, trim=P["beam"])
L1["gable_b"] = gable_obj("LV01_Gable_Back", C1, P["red"], x0, x1, He, Hr - 0.02, y1 - 0.045, trim=P["beam"])
b = B()
for xx in (x0 + 0.05, x1 - 0.05):
    b.box(P["beam"], (0.14, 0.14, He - fh + 0.04), loc=(xx, y0 - 0.02, (He + fh) / 2))
for xx in (x0 + 0.05, x1 - 0.05):
    b.box(P["beam"], (0.14, 0.14, He - fh + 0.04), loc=(xx, y1 - 0.02, (He + fh) / 2))
b.box(P["beam"], (x1 - x0 + 0.06, 0.13, 0.12), loc=(cx, y0 - 0.02, He))
b.box(P["beam"], (x1 - x0 - 0.2, 0.1, 0.08), loc=(cx, y0 - 0.02, 1.43))
for xx in (-0.55, 0.55):  # plank grooves on the front wall
    b.box(P["beam"], (0.03, 0.03, He - 1.43), loc=(cx + xx, y0 - 0.005, (He + 1.43) / 2))
L1["beams"] = b.done("LV01_Beams", C1, pivot=(cx, y0, fh), bevel=0.012)
L1["roof"] = gable_roof(P, "LV01", C1, cx, (y0 + y1) / 2, (x1 - x0) / 2, y1 - y0, He, Hr, ovL=0.12, ovR=0.14)
L1["finial"] = Pt.finial(P, "LV01_Finial", C1, (cx, y0 - 0.2, Hr + 0.12))
b = B()
Pt.holly(P, b, (cx - 0.16, y0 - 0.22, Hr + 0.04), 1.2, 20)
Pt.holly(P, b, (cx + 0.16, y0 - 0.22, Hr + 0.04), 1.2, 160)
L1["holly_ridge"] = b.done("LV01_HollyRidge", C1, pivot=(cx, y0 - 0.2, Hr))
# garland under the gable with berries and gold baubles
gp = [(x0 + 0.02 + (x1 - x0 - 0.04) * i / 12, y0 - 0.1, He - 0.03 - 0.08 * math.sin(math.pi * ((i % 4) / 4))) for i in range(13)]
b = B().tube(P["holly"], gp, 0.055, segs=8)
for i, p in enumerate(gp[1:-1]):
    b.sph(P["berry"] if i % 2 else P["gold"], 0.03, loc=(p[0], p[1] - 0.05, p[2] - 0.03), u=8, v=6)
    Pt.holly(P, b, (p[0], p[1] - 0.04, p[2] + 0.02), 0.7, i * 40)
L1["garland"] = b.done("LV01_Garland", C1, pivot=(cx, y0 - 0.1, He))
L1["bow"] = Pt.bow(P, "LV01_Bow", C1, (cx, y0 - 0.14, 2.3), 1.2)
L1["bell_l"] = Pt.bell(P, "LV01_Bell_L", C1, (cx - 0.11, y0 - 0.16, 2.27))
L1["bell_r"] = Pt.bell(P, "LV01_Bell_R", C1, (cx + 0.11, y0 - 0.16, 2.27))
# golden sleigh emblem in the gable
b = B()
ey = y0 - 0.06
b.box(P["gold"], (0.36, 0.05, 0.13), loc=(cx + 0.02, ey, 2.58))
b.box(P["gold"], (0.1, 0.05, 0.2), loc=(cx + 0.17, ey, 2.63))
b.tube(P["gold"], [(cx - 0.24, ey, 2.47), (cx + 0.18, ey, 2.47), (cx + 0.24, ey, 2.5)] + arc((cx - 0.24, ey, 2.53), 0.06, 270, 90, 8)[::-1][::-1], 0.018, segs=6)
b.tube(P["gold"], arc((cx - 0.17, ey, 2.6), 0.08, -90, 200, 10), 0.03, segs=6)
L1["sleigh_emblem"] = b.done("LV01_SleighEmblem", C1, pivot=(cx, ey, 2.47))
# meat sign with laurels
b = B()
Pt.emblem_frame(P, b, (cx, y0 - 0.06, 1.72), 0.9, 0.42, inner=P["bow"])
RX = Matrix.Rotation(math.radians(90), 4, "X")
b.cyl(P["fat"], 0.5, 0.03, M=T((cx, y0 - 0.1, 1.72)) @ RX @ Matrix.Diagonal((0.36, 0.22, 1, 1)), segs=20)
b.cyl(P["pork"], 0.46, 0.04, M=T((cx + 0.01, y0 - 0.105, 1.72)) @ RX @ Matrix.Diagonal((0.34, 0.19, 1, 1)), segs=20)
b.sph(P["fat"], 0.02, loc=(cx - 0.05, y0 - 0.13, 1.74), scale=(2.6, 0.3, 1.0), u=8, v=4)
L1["sign"] = b.done("LV01_MeatSign", C1, pivot=(cx, y0 - 0.06, 1.5))
# awning
b = B()
n = 8
aw0, aw1 = x0 + 0.12, x1 - 0.12
for i in range(n):
    xa = aw0 + (aw1 - aw0) * (i + 0.5) / n
    m = P["stripe"] if i % 2 == 0 else P["white"]
    b.box(m, ((aw1 - aw0) / n + 0.002, 0.5, 0.035), M=T((xa, y0 - 0.23, 1.33)) @ Matrix.Rotation(math.radians(-24), 4, "X"))
    b.cyl(m, (aw1 - aw0) / n / 2, 0.035, M=T((xa, y0 - 0.46, 1.21)) @ Matrix.Rotation(math.radians(90), 4, "X"), segs=12)
b.tube(P["gold"], [(aw0 - 0.02, y0 - 0.46, 1.225), (aw1 + 0.02, y0 - 0.46, 1.225)], 0.015, segs=6)
L1["awning"] = b.done("LV01_Awning", C1, pivot=(cx, y0, 1.43))
# display cabinet (teal) + refrigerated glass case + pork
b = B()
b.box(P["teal"], (1.6, 0.42, 0.53), loc=(cx, y0 - 0.25, fh + 0.265))
b.box(P["gold"], (1.64, 0.45, 0.04), loc=(cx, y0 - 0.25, fh + 0.54))
b.box(P["gold"], (1.64, 0.45, 0.04), loc=(cx, y0 - 0.25, fh + 0.02))
for xx in (-0.5, 0.5):
    b.box(P["holly"], (0.5, 0.02, 0.32), loc=(cx + xx, y0 - 0.465, fh + 0.27))
    b.box(P["gold"], (0.52, 0.022, 0.02), loc=(cx + xx, y0 - 0.468, fh + 0.44))
    b.box(P["gold"], (0.52, 0.022, 0.02), loc=(cx + xx, y0 - 0.468, fh + 0.1))
Pt.snowflake(P, b, (cx, y0 - 0.475, fh + 0.27), 0.13)
L1["cabinet"] = b.done("LV01_DisplayCabinet", C1, pivot=(cx, y0 - 0.25, fh), bevel=0.0)
b = B()
gz = fh + 0.56
b.box(P["white"], (1.5, 0.36, 0.03), loc=(cx, y0 - 0.25, gz + 0.015))
b.box(P["glass"], (1.5, 0.02, 0.3), M=T((cx, y0 - 0.42, gz + 0.15)) @ Matrix.Rotation(math.radians(-12), 4, "X"))
b.box(P["glass"], (1.5, 0.3, 0.02), loc=(cx, y0 - 0.26, gz + 0.3))
for xx in (-0.75, 0.75):
    b.box(P["steel"], (0.03, 0.38, 0.32), loc=(cx + xx, y0 - 0.26, gz + 0.16))
b.box(P["steel"], (1.53, 0.03, 0.03), loc=(cx, y0 - 0.44, gz + 0.3))
L1["glasscase"] = b.done("LV01_RefrigeratedCase", C1, pivot=(cx, y0 - 0.25, gz), bevel=0.005)
L1["pork"] = []
for i, xx in enumerate((-0.45, 0.0, 0.45)):
    b = B()
    b.box(P["white"], (0.4, 0.24, 0.02), loc=(cx + xx, y0 - 0.25, gz + 0.04))
    Pt.pork_slab(P, b, (cx + xx - 0.06, y0 - 0.25, gz + 0.05), 0.2, 0.13, 0.045)
    Pt.pork_slab(P, b, (cx + xx + 0.08, y0 - 0.23, gz + 0.05), 0.18, 0.12, 0.045)
    L1["pork"].append(b.done(f"LV01_PorkProduct_0{i + 1}", C1, pivot=(cx + xx, y0 - 0.25, gz + 0.03)))
L1["lamp_l"], lc1 = Pt.lantern(P, "LV01_WallLamp_L", C1, (x0 + 0.05, y0 - 0.1, 1.55), 1)
L1["lamp_r"], lc2 = Pt.lantern(P, "LV01_WallLamp_R", C1, (x1 - 0.05, y0 - 0.1, 1.55), 1)
L1["wreath_l"] = Pt.wreath(P, "LV01_Wreath_L", C1, (x0 + 0.05, y0 - 0.12, 0.98))
L1["wreath_r"] = Pt.wreath(P, "LV01_Wreath_R", C1, (x1 - 0.05, y0 - 0.12, 0.98))
L1["window_r"] = Pt.arched_window(P, "LV01_Window_R", C1, (x1, 0.25, 0.95), 0.36, 0.5, 1, face="+X")
L1["window_l"] = Pt.arched_window(P, "LV01_Window_L", C1, (x0 - 0.02, 0.25, 0.95), 0.36, 0.5, 1, face="+X")
L1["window_l"].rotation_euler.z = math.radians(180)
L1["window_l"].location.x = x0
b = B()
for (px, py, s) in ((x0 + 0.25, y0 - 0.3, 1.0), (x1 - 0.05, y0 - 0.32, 0.8), (cx - 0.9, y0 - 0.6, 0.7), (cx + 0.85, y0 - 0.62, 0.6)):
    b.sph(P["snow"], 0.18 * s, loc=(px, py, 0.02), scale=(1.6, 1.0, 0.45), u=12, v=6)
L1["ground_snow"] = b.done("LV01_GroundSnow", C1, pivot=(cx, y0 - 0.3, 0))
point_light("LT_LV01_Lamp_L", C1, lc1, 25)
point_light("LT_LV01_Lamp_R", C1, lc2, 25)
point_light("LT_LV01_Case", C1, (cx, y0 - 0.3, 1.15), 15, (1.0, 0.85, 0.7))

# ================================================================== LV2  Sausage factory (right of LV1)
x0, x1, y0, y1, He, Hr, fh = -1.95, -0.05, -0.95, 1.1, 1.55, 2.45, 0.15
cx = (x0 + x1) / 2
hs = (x1 - x0) / 2
L2 = {}
b = B()
b.box(P["floor"], (x1 - x0, y1 - y0 + 0.3, fh), loc=(cx, (y0 - 0.3 + y1) / 2, fh / 2))
for i in range(5):
    b.box(P["stone"], ((x1 - x0) / 5 - 0.015, 0.28, 0.012), loc=(x0 + (i + 0.5) * (x1 - x0) / 5, y0 - 0.14, fh + 0.006))
L2["found"] = b.done("LV02_Foundation", C2, pivot=(cx, y0, 0), bevel=0.005)
b = B()
b.box(P["gray"], (0.28, 0.28, 0.3), loc=(x1 - 0.06, y0 - 0.22, 0.15))
L2["corner"] = b.done("LV02_CornerStone", C2, pivot=(x1 - 0.06, y0 - 0.22, 0), bevel=0.03)
L2["wall_back"] = box_obj("LV02_Wall_Back", C2, P["red"], x0, x1, y1 - 0.09, y1, fh, He)
L2["wall_right"] = box_obj("LV02_Wall_Right", C2, P["red"], x1 - 0.09, x1, y0 + 0.1, y1 - 0.09, fh, He)
L2["gable_f"] = gable_obj("LV02_Gable_Front", C2, P["red"], x0, x1, He, Hr - 0.02, y0 + 0.045, trim=P["beam"])
L2["gable_b"] = gable_obj("LV02_Gable_Back", C2, P["red"], x0, x1, He, Hr - 0.02, y1 - 0.045, trim=P["beam"])
L2["post_l"] = box_obj("LV02_Post_FrontL", C2, P["beam"], x0, x0 + 0.13, y0 - 0.05, y0 + 0.08, fh, He, bevel=0.012)
L2["post_r"] = box_obj("LV02_Post_FrontR", C2, P["beam"], x1 - 0.13, x1, y0 - 0.05, y0 + 0.08, fh, He, bevel=0.012)
L2["beam_top"] = box_obj("LV02_Beam_FrontTop", C2, P["beam"], x0, x1, y0 - 0.06, y0 + 0.09, He - 0.12, He + 0.02, bevel=0.012)
b = B()
for s in (-1, 1):
    xc = (x0 + 0.2) if s < 0 else (x1 - 0.2)
    b.box(P["beam"], (0.28, 0.08, 0.06), M=T((xc, y0 + 0.01, He - 0.17)) @ Ry(math.radians(35 * s)))
L2["braces"] = b.done("LV02_Braces", C2, pivot=(cx, y0, He - 0.17), bevel=0.01)
a2 = math.atan2(Hr - He, hs)
L2["rafters"] = []
for s in (-1, 1):
    b = B()
    Lr = hs / math.cos(a2)
    for yy in (y0 + 0.5, y1 - 0.6):
        b.box(P["wood"], (Lr, 0.07, 0.09), M=T((cx + s * hs / 2, yy, (He + Hr) / 2 - 0.08)) @ Ry(a2 if s > 0 else -a2))
    L2["rafters"].append(b.done(f"LV02_RoofBeam_{'R' if s > 0 else 'L'}", C2, pivot=(cx, (y0 + y1) / 2, Hr - 0.08), bevel=0.008))
L2["roof"] = gable_roof(P, "LV02", C2, cx, (y0 + y1) / 2, hs, y1 - y0, He, Hr, ovL=0.0, ovR=0.0)
vx = cx - 0.42
vz = roof_z(cx, hs, He, Hr, vx)
b = B()
b.cyl(P["steel"], 0.1, 0.5, loc=(vx, 0.55, vz + 0.18), segs=16)
b.cyl(P["dsteel"], 0.16, 0.08, loc=(vx, 0.55, vz + 0.48), r2=0.13, segs=16)
b.cyl(P["steel"], 0.13, 0.04, loc=(vx, 0.55, vz + 0.42), segs=16)
L2["vent"] = b.done("LV02_VentChimney", C2, pivot=(vx, 0.55, vz - 0.07))
b = B()
b.sph(P["snow"], 0.15, loc=(vx, 0.55, vz + 0.54), scale=(1.1, 1.1, 0.45), u=14, v=7)
L2["vent_snow"] = b.done("LV02_VentChimneySnow", C2, pivot=(vx, 0.55, vz + 0.52))
# sausage sign
b = B()
Pt.emblem_frame(P, b, (cx, y0 - 0.02, 1.88), 0.62, 0.3, inner=P["bow"])
b.sph(P["sausage"], 0.06, loc=(cx, y0 - 0.07, 1.88), scale=(3.6, 0.7, 1.0), u=14, v=8)
b.sph(P["fat"], 0.02, loc=(cx - 0.12, y0 - 0.115, 1.9), scale=(2.5, 0.5, 0.6), u=8, v=5)
L2["sign"] = b.done("LV02_SausageSign", C2, pivot=(cx, y0 - 0.02, 1.7))
# interior machinery
gx, gy = x0 + 0.42, 0.25
b = B()
b.box(P["steel"], (0.36, 0.42, 0.5), loc=(gx, gy, fh + 0.25))
b.box(P["dsteel"], (0.4, 0.46, 0.05), loc=(gx, gy, fh + 0.025))
b.cyl(P["steel"], 0.12, 0.34, M=T((gx + 0.22, gy - 0.02, fh + 0.42)) @ Matrix.Rotation(math.radians(90), 4, "Y"), segs=16)
b.tor(P["gold"], 0.09, 0.025, M=T((gx + 0.41, gy - 0.02, fh + 0.42)) @ Matrix.Rotation(math.radians(90), 4, "Y"), seg=16, sseg=6)
for i in range(8):
    a = 2 * math.pi * i / 8
    b.box(P["gold"], (0.03, 0.04, 0.04), loc=(gx + 0.41, gy - 0.02 + math.cos(a) * 0.12, fh + 0.42 + math.sin(a) * 0.12))
b.tube(P["sausage"], [(gx + 0.1, gy - 0.22, fh + 0.36), (gx + 0.1, gy - 0.4, fh + 0.3), (gx + 0.08, gy - 0.45, fh + 0.15), (gx + 0.14, gy - 0.52, fh + 0.06)], 0.045, segs=10)
L2["grinder"] = b.done("LV02_MeatGrinder", C2, pivot=(gx, gy, fh), bevel=0.02)
b = B()
b.cyl(P["steel"], 0.2, 0.26, loc=(gx, gy, fh + 0.66), r2=0.08, segs=20)
b.tor(P["steel"], 0.2, 0.018, loc=(gx, gy, fh + 0.79), seg=20, sseg=6)
b.cyl(P["steel"], 0.07, 0.08, loc=(gx, gy, fh + 0.51), segs=16)
L2["hopper"] = b.done("LV02_GrinderHopper", C2, pivot=(gx, gy, fh + 0.5))
sx_, sy_ = x0 + 0.95, 0.72
b = B()
b.cyl(P["steel"], 0.1, 0.45, loc=(sx_, sy_, fh + 0.3), segs=16)
b.box(P["dsteel"], (0.3, 0.3, 0.07), loc=(sx_, sy_, fh + 0.035))
b.tube(P["dsteel"], [(sx_, sy_, fh + 0.55), (sx_, sy_, fh + 0.62), (sx_ + 0.12, sy_, fh + 0.62), (sx_ + 0.12, sy_ - 0.06, fh + 0.66)], 0.012, segs=6)
b.tube(P["steel"], [(sx_, sy_ - 0.1, fh + 0.18), (sx_, sy_ - 0.25, fh + 0.14)], 0.02, segs=8)
L2["stuffer"] = b.done("LV02_SausageStuffer", C2, pivot=(sx_, sy_, fh))
tx, ty, tz = x1 - 0.55, -0.15, fh + 0.5
b = B()
for dx in (-0.25, 0.25):
    for dy in (-0.16, 0.16):
        b.box(P["steel"], (0.04, 0.04, 0.48), loc=(tx + dx, ty + dy, fh + 0.24))
b.box(P["steel"], (0.52, 0.34, 0.025), loc=(tx, ty, fh + 0.12))
L2["table_legs"] = b.done("LV02_PrepTable_Legs", C2, pivot=(tx, ty, fh))
L2["table_top"] = box_obj("LV02_PrepTable_Top", C2, P["steel"], tx - 0.3, tx + 0.3, ty - 0.2, ty + 0.2, tz - 0.02, tz + 0.02, bevel=0.008)
b = B()
b.box(P["steel"], (0.4, 0.26, 0.04), loc=(tx, ty, tz + 0.04))
for i in range(6):
    b.sph(P["sausage"], 0.03, loc=(tx - 0.14 + 0.055 * i, ty + (0.03 if i % 2 else -0.03), tz + 0.08), scale=(1, 3.2, 1), u=10, v=6)
L2["tray"] = b.done("LV02_MeatTray", C2, pivot=(tx, ty, tz + 0.02))
rz_ = 1.32
rx0, rx1, ry = x0 + 0.7, x1 - 0.42, 0.12
b = B()
b.tube(P["gold"], [(rx0, ry, rz_), (rx1, ry, rz_)], 0.022, segs=8)
for xx in (rx0, rx1):
    b.tube(P["gold"], [(xx, ry, rz_), (xx, ry, rz_ + 0.1), (xx, y1 - 0.09, rz_ + 0.1)], 0.015, segs=6)
L2["rail"] = b.done("LV02_SausageRail", C2, pivot=((rx0 + rx1) / 2, ry, rz_))
L2["sausages"] = []
for i in range(6):
    sxp = rx0 + 0.08 + (rx1 - rx0 - 0.16) * i / 5
    b = B()
    Pt.sausage(P, b, (sxp, ry, rz_ - 0.01), length=0.42 + 0.04 * (i % 2))
    L2["sausages"].append(b.done(f"LV02_HangingSausage_0{i + 1}", C2, pivot=(sxp, ry, rz_ - 0.01)))
L2["pend1"], pc1 = Pt.pendant(P, "LV02_PendantLamp_1", C2, (cx - 0.45, -0.25, roof_z(cx, hs, He, Hr, cx - 0.45) - 0.02), 0.3, 2)
L2["pend2"], pc2 = Pt.pendant(P, "LV02_PendantLamp_2", C2, (cx + 0.3, -0.25, roof_z(cx, hs, He, Hr, cx + 0.3) - 0.02), 0.3, 2)
L2["lamp"], lc = Pt.lantern(P, "LV02_WallLamp", C2, (x1 - 0.06, y0 - 0.06, 1.25), 2)
L2["lights"] = [point_light("LT_LV02_Pendant_1", C2, pc1, 35), point_light("LT_LV02_Pendant_2", C2, pc2, 35),
                point_light("LT_LV02_Lamp", C2, lc, 20)]
b = B()
for (px, py, s) in ((x1 + 0.05, y0 - 0.35, 0.8), (cx - 0.3, y0 - 0.45, 0.5)):
    b.sph(P["snow"], 0.18 * s, loc=(px, py, 0.02), scale=(1.6, 1.0, 0.45), u=12, v=6)
L2["ground_snow"] = b.done("LV02_GroundSnow", C2, pivot=(cx, y0 - 0.4, 0))

# ================================================================== LV3  Smokehouse (brick)
x0, x1, y0, y1, He, Hr, fh = -0.05, 1.45, -0.95, 1.1, 2.1, 2.9, 0.2
cx = (x0 + x1) / 2
hs = (x1 - x0) / 2
L3 = {}
b = B()
b.box(P["stone"], (x1 - x0 + 0.08, y1 - y0 + 0.08, fh), loc=(cx, (y0 + y1) / 2, fh / 2))
b.box(P["floor"], (0.9, 0.3, 0.06), loc=(cx, y0 - 0.12, 0.03))
L3["found"] = b.done("LV03_Foundation", C3, pivot=(cx, y0, 0), bevel=0.03)
b = B()
for xx in (x1 + 0.02,):
    for zz in (0.0, 0.2):
        b.box(P["gray"], (0.28, 0.28, 0.21), loc=(xx - 0.1, y0 - 0.02, zz + 0.105))
L3["corner"] = b.done("LV03_CornerStones", C3, pivot=(x1, y0, 0), bevel=0.03)
ax0, ax1, arz, arR = 0.25, 1.15, 1.35, 0.45   # oven opening (rect top + semicircle)
ncourse = 6
ch = (He - fh) / ncourse
L3["courses"] = []
for k in range(ncourse):
    z0, z1 = fh + k * ch, fh + (k + 1) * ch
    m = P["brick"] if k % 2 == 0 else P["brick2"]
    b = B()
    t = 0.1
    b.box(m, (x1 - x0, t, ch - 0.012), loc=(cx, y1 - t / 2, (z0 + z1) / 2))
    b.box(m, (t, y1 - y0 - 2 * t, ch - 0.012), loc=(x0 + t / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    b.box(m, (t, y1 - y0 - 2 * t, ch - 0.012), loc=(x1 - t / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    if z1 <= arz + 0.001:
        b.box(m, (ax0 - x0, t, ch - 0.012), loc=((x0 + ax0) / 2, y0 + t / 2, (z0 + z1) / 2))
        b.box(m, (x1 - ax1, t, ch - 0.012), loc=((x1 + ax1) / 2, y0 + t / 2, (z0 + z1) / 2))
    else:
        b.box(m, (ax0 - x0, t, ch - 0.012), loc=((x0 + ax0) / 2, y0 + t / 2, (z0 + z1) / 2))
        b.box(m, (x1 - ax1, t, ch - 0.012), loc=((x1 + ax1) / 2, y0 + t / 2, (z0 + z1) / 2))
    L3["courses"].append(b.done(f"LV03_BrickCourse_0{k + 1}", C3, pivot=(cx, (y0 + y1) / 2, z0), bevel=0.012))
pts = [(ax0, He), (ax1, He), (ax1, arz)] + [(cx + math.cos(math.radians(a)) * arR, arz + math.sin(math.radians(a)) * arR) for a in range(10, 171, 10)] + [(ax0, arz)]
L3["arch_wall"] = B().prism(P["brick"], pts, 0.1, T((0, y0 + 0.05, 0))).done("LV03_ArchWall", C3, pivot=(cx, y0 + 0.05, arz), bevel=0.0)
L3["gable_f"] = gable_obj("LV03_Gable_Front", C3, P["brick2"], x0, x1, He, Hr - 0.02, y0 + 0.05, trim=P["gold"])
L3["gable_b"] = gable_obj("LV03_Gable_Back", C3, P["brick2"], x0, x1, He, Hr - 0.02, y1 - 0.05, trim=P["beam"])
b = B()
b.box(P["gold"], (x1 - x0 + 0.04, 0.05, 0.06), loc=(cx, y0 - 0.01, He - 0.03))
for xx in (x0 + 0.15, x1 - 0.15):
    b.box(P["gold"], (0.32, 0.06, 0.07), loc=(xx, y0 - 0.01, arz + 0.02))
L3["gold_trim"] = b.done("LV03_GoldTrim", C3, pivot=(cx, y0, He - 0.06), bevel=0.01)
L3["connector"] = box_obj("LV03_ConnectorBeam", C3, P["beam"], x0 - 0.18, x0 + 0.12, y0 - 0.03, y0 + 0.08, 1.48, 1.6, bevel=0.012)
b = B()
b.tube(P["gold"], [(ax0, y0 - 0.02, 0.22), (ax0, y0 - 0.02, arz)] + arc((cx, y0 - 0.02, arz), arR, 180, 0, 14) + [(ax1, y0 - 0.02, arz), (ax1, y0 - 0.02, 0.22)], 0.035, segs=8, caps=True)
b.box(P["gold"], (0.1, 0.06, 0.12), loc=(cx, y0 - 0.03, arz + arR + 0.02))
L3["arch_frame"] = b.done("LV03_OvenArchFrame", C3, pivot=(cx, y0, 0.22))
b = B()
b.box(oven_glow := Pt.oven_glow(), (ax1 - ax0 + 0.1, 0.04, He - fh), loc=(cx, 0.55, (He + fh) / 2))
b.box(P["dark"], (0.04, 1.4, He - fh), loc=(ax0 - 0.04, -0.15, (He + fh) / 2))
b.box(P["dark"], (0.04, 1.4, He - fh), loc=(ax1 + 0.04, -0.15, (He + fh) / 2))
b.box(P["dark"], (ax1 - ax0 + 0.12, 1.4, 0.04), loc=(cx, -0.15, arz + arR + 0.05))
L3["oven_inner"] = b.done("LV03_OvenInterior", C3, pivot=(cx, -0.15, fh))
L3["shelves"] = []
for i, zz in enumerate((0.95, 1.55)):
    b = B()
    b.tube(P["steel"], [(ax0 + 0.08, -0.25, zz), (ax1 - 0.08, -0.25, zz)], 0.018, segs=8)
    b.tube(P["steel"], [(ax0 + 0.08, 0.15, zz), (ax1 - 0.08, 0.15, zz)], 0.018, segs=8)
    for xx in (ax0 + 0.1, ax1 - 0.1):
        b.box(P["dsteel"], (0.03, 0.45, 0.03), loc=(xx, -0.05, zz))
    L3["shelves"].append(b.done(f"LV03_SmokeRack_0{i + 1}", C3, pivot=(cx, -0.05, zz)))
L3["hams"] = []
for row, zz in enumerate((0.95, 1.55)):
    for j in range(3):
        hx = ax0 + 0.17 + j * 0.28
        b = B()
        b.tor(P["gold"], 0.02, 0.006, loc=(hx, -0.25, zz - 0.015), rot=(90, 0, 0), seg=10, sseg=5)
        b.tube(P["bone"], [(hx, -0.25, zz - 0.03), (hx, -0.25, zz - 0.1)], 0.016, segs=6)
        b.sph(P["ham"], 0.11, loc=(hx, -0.25, zz - 0.22), scale=(1.0, 0.8, 1.25), u=14, v=8)
        b.sph(P["sausage"], 0.06, loc=(hx, -0.25, zz - 0.32), scale=(1.4, 1.1, 0.8), u=10, v=6)
        L3["hams"].append(b.done(f"LV03_SmokedHam_0{row * 3 + j + 1}", C3, pivot=(hx, -0.25, zz)))
L3["doors"] = []
for s in (-1, 1):
    hxp = ax0 if s < 0 else ax1
    w = (ax1 - ax0) / 2
    xm = hxp + (-s) * w / 2
    b = B()
    for zz in (0.24, arz - 0.02, (0.24 + arz) / 2):
        b.box(P["gold"], (w - 0.02, 0.035, 0.035), loc=(xm, y0 - 0.06, zz))
    for xx in (hxp - s * 0.02, hxp - s * (w - 0.02), xm):
        b.box(P["gold"], (0.035, 0.035, arz - 0.22), loc=(xx, y0 - 0.06, (0.24 + arz) / 2))
    L3["doors"].append(b.done(f"LV03_OvenDoor_{'L' if s < 0 else 'R'}", C3, pivot=(hxp, y0 - 0.06, 0.24)))
b = B()
sy0 = y0 - 0.03
b.cyl(P["gold"], 0.2, 0.04, M=T((cx, sy0, 2.42)) @ Matrix.Rotation(math.radians(90), 4, "X"), segs=24)
b.cyl(P["bow"], 0.17, 0.05, M=T((cx, sy0 - 0.005, 2.42)) @ Matrix.Rotation(math.radians(90), 4, "X"), segs=24)
for dx in (-0.07, 0.0, 0.07):
    b.tube(P["gold"], [(cx + dx + 0.02 * math.sin(i * 1.4), sy0 - 0.035, 2.32 + i * 0.035) for i in range(7)], 0.014, segs=6)
b.box(P["gold"], (0.22, 0.03, 0.025), loc=(cx, sy0 - 0.035, 2.3))
L3["smoke_symbol"] = b.done("LV03_SmokeSymbol", C3, pivot=(cx, sy0, 2.2))
L3["roof"] = gable_roof(P, "LV03", C3, cx, (y0 + y1) / 2, hs, y1 - y0, He, Hr, ovL=0.2, ovR=0.0)
chx, chy = cx + 0.36, 0.6
crz = roof_z(cx, hs, He, Hr, chx + 0.22)
L3["chim_base"] = box_obj("LV03_ChimneyBase", C3, P["brick2"], chx - 0.22, chx + 0.22, chy - 0.22, chy + 0.22, crz - 0.1, Hr + 0.12, bevel=0.015)
L3["chim"] = []
for k in range(3):
    z0 = Hr + 0.12 + k * 0.42
    L3["chim"].append(box_obj(f"LV03_ChimneySection_0{k + 1}", C3, P["brick"] if k % 2 == 0 else P["brick2"],
                              chx - 0.2, chx + 0.2, chy - 0.2, chy + 0.2, z0, z0 + 0.41, bevel=0.015))
ctop = Hr + 0.12 + 3 * 0.42
b = B()
b.box(P["stone"], (0.5, 0.5, 0.1), loc=(chx, chy, ctop + 0.05))
b.box(P["gold"], (0.52, 0.52, 0.03), loc=(chx, chy, ctop + 0.015))
b.cyl(P["dark"], 0.13, 0.1, loc=(chx, chy, ctop + 0.12), segs=12)
L3["chim_cap"] = b.done("LV03_ChimneyCap", C3, pivot=(chx, chy, ctop), bevel=0.015)
b = B()
for dx, dy in ((-0.15, -0.15), (0.15, -0.15), (-0.15, 0.15), (0.15, 0.15)):
    b.sph(P["snow"], 0.1, loc=(chx + dx, chy + dy, ctop + 0.11), scale=(1.4, 1.4, 0.55), u=10, v=6)
L3["chim_snow"] = b.done("LV03_ChimneySnowCap", C3, pivot=(chx, chy, ctop + 0.1))
L3["lamp"], lc = Pt.lantern(P, "LV03_WallLamp", C3, (x1 - 0.05, y0 - 0.06, 1.6), 3)
L3["lights"] = [point_light("LT_LV03_Oven", C3, (cx, 0.0, 1.2), 45, (1.0, 0.45, 0.12), 0.3),
                point_light("LT_LV03_Lamp", C3, lc, 20)]
SMOKE_SRC = Vector((chx, chy, ctop + 0.2))

# ================================================================== LV4  Modern glass processing building
x0, x1, y0, y1, He, Hr, fh = 1.45, 3.0, -1.25, 1.6, 2.7, 3.6, 0.2
cx = (x0 + x1) / 2
hs = (x1 - x0) / 2
L4 = {}
b = B()
b.box(P["stone"], (x1 - x0, y1 - y0 + 0.06, fh), loc=(cx, (y0 + y1) / 2, fh / 2))
b.box(P["floor"], (x1 - x0 - 0.2, y1 - y0 - 0.2, 0.01), loc=(cx, (y0 + y1) / 2, fh + 0.005))
L4["found"] = b.done("LV04_Foundation", C4, pivot=(x0, (y0 + y1) / 2, 0), bevel=0.03)
b = B()
b.box(P["holly"], (x1 - x0 - 0.04, 0.12, 0.4), loc=(cx, y0 - 0.02, fh + 0.2))
b.box(P["gold"], (x1 - x0, 0.14, 0.04), loc=(cx, y0 - 0.02, fh + 0.41))
for i in range(3):
    Pt.snowflake(P, b, (x0 + 0.28 + i * 0.5, y0 - 0.085, fh + 0.2), 0.11, m=P["gold"])
L4["base"] = b.done("LV04_BaseCabinet", C4, pivot=(cx, y0, fh), bevel=0.0)
L4["wall_left"] = box_obj("LV04_Wall_Left", C4, P["red"], x0, x0 + 0.1, y0 + 0.1, y1 - 0.1, fh, He)
L4["wall_right"] = box_obj("LV04_Wall_Right", C4, P["red"], x1 - 0.1, x1, y0 + 0.1, y1 - 0.1, fh, He)
L4["wall_back"] = box_obj("LV04_Wall_Back", C4, P["red"], x0, x1, y1 - 0.1, y1, fh, He)
L4["gable_f"] = gable_obj("LV04_Gable_Front", C4, P["red"], x0, x1, He, Hr - 0.02, y0 + 0.05, trim=P["beam"])
L4["gable_b"] = gable_obj("LV04_Gable_Back", C4, P["red"], x0, x1, He, Hr - 0.02, y1 - 0.05, trim=P["beam"])
L4["win_r"] = Pt.arched_window(P, "LV04_Window_R", C4, (x1, 0.2, 1.2), 0.4, 0.7, 4, face="+X")
posts_x = [x0 + 0.06, x0 + 0.06 + (x1 - x0 - 0.12) / 3, x0 + 0.06 + 2 * (x1 - x0 - 0.12) / 3, x1 - 0.06]
L4["posts"] = [box_obj(f"LV04_Frame_Post_0{i + 1}", C4, P["beam"], px - 0.06, px + 0.06, y0 - 0.06, y0 + 0.08, fh + 0.4, He, bevel=0.012)
               for i, px in enumerate(posts_x)]
L4["top_beam"] = box_obj("LV04_Frame_TopBeam", C4, P["beam"], x0, x1, y0 - 0.07, y0 + 0.09, He - 0.12, He + 0.03, bevel=0.012)
L4["transom"] = box_obj("LV04_Frame_Transom", C4, P["beam"], x0 + 0.06, x1 - 0.06, y0 - 0.05, y0 + 0.06, 1.62, 1.7, bevel=0.01)
L4["steel"] = []
for i, yy in enumerate((0.15, 0.95)):
    b = B()
    b.box(P["dsteel"], (x1 - x0 - 0.2, 0.12, 0.02), loc=(cx, yy, He - 0.05))
    b.box(P["dsteel"], (x1 - x0 - 0.2, 0.12, 0.02), loc=(cx, yy, He - 0.2))
    b.box(P["dsteel"], (x1 - x0 - 0.2, 0.02, 0.15), loc=(cx, yy, He - 0.125))
    L4["steel"].append(b.done(f"LV04_SteelBeam_0{i + 1}", C4, pivot=(cx, yy, He - 0.2)))
b = B()
for i in range(3):
    xa, xb = posts_x[i] + 0.06, posts_x[i + 1] - 0.06
    xm = (xa + xb) / 2
    b.box(P["gold"], (0.025, 0.03, He - 0.12 - fh - 0.4), loc=(xm, y0 - 0.0, (He - 0.12 + fh + 0.4) / 2))
    for zz in (fh + 0.42, 1.0):
        b.box(P["gold"], (xb - xa, 0.03, 0.025), loc=(xm, y0 - 0.0, zz))
L4["glass_frame"] = b.done("LV04_GlassFrame", C4, pivot=(cx, y0, fh + 0.4))
L4["glass"] = []
k = 0
for row, (za, zb) in enumerate(((fh + 0.45, 1.62), (1.7, He - 0.12))):
    for i in range(3):
        xa, xb = posts_x[i] + 0.06, posts_x[i + 1] - 0.06
        k += 1
        L4["glass"].append(box_obj(f"LV04_GlassPanel_0{k}", C4, P["glass"], xa - 0.05, xb + 0.05, y0 - 0.09, y0 - 0.07, za, zb, bevel=0.0,
                                   pivot=((xa + xb) / 2, y0 - 0.08, (za + zb) / 2)))
cvz, cvy = 0.62, -0.45
cx0, cx1 = x0 + 0.18, x1 - 0.18
L4["conveyor"] = []
nseg = 3
for i in range(nseg):
    xa = cx0 + (cx1 - cx0) * i / nseg
    xb = cx0 + (cx1 - cx0) * (i + 1) / nseg
    b = B()
    b.box(P["rubber"], (xb - xa, 0.34, 0.04), loc=((xa + xb) / 2, cvy, cvz))
    b.box(P["steel"], (xb - xa, 0.03, 0.08), loc=((xa + xb) / 2, cvy - 0.185, cvz))
    b.box(P["steel"], (xb - xa, 0.03, 0.08), loc=((xa + xb) / 2, cvy + 0.185, cvz))
    for xx in (xa + 0.05, xb - 0.05):
        for yy in (cvy - 0.17, cvy + 0.17):
            b.box(P["steel"], (0.035, 0.035, cvz - fh), loc=(xx, yy, (cvz + fh) / 2))
    L4["conveyor"].append(b.done(f"LV04_ConveyorSection_0{i + 1}", C4, pivot=((xa + xb) / 2, cvy, fh), bevel=0.005))
b = B()
mx = cx0 + 0.18
b.box(P["steel"], (0.3, 0.46, 0.3), loc=(mx, cvy, cvz + 0.42))
for yy in (cvy - 0.21, cvy + 0.21):
    b.box(P["steel"], (0.06, 0.04, 0.3), loc=(mx, yy, cvz + 0.15))
b.cyl(P["dsteel"], 0.12, 0.03, M=T((mx, cvy - 0.24, cvz + 0.42)) @ Matrix.Rotation(math.radians(90), 4, "X"), segs=18)
b.box(P["yellow"], (0.3, 0.02, 0.04), loc=(mx, cvy - 0.235, cvz + 0.56))
L4["cutter"] = b.done("LV04_MeatCutter", C4, pivot=(mx, cvy, cvz + 0.27), bevel=0.012)
b = B()
px_ = cx1 - 0.2
b.box(P["steel"], (0.36, 0.5, 0.42), loc=(px_, cvy, cvz + 0.42))
for yy in (cvy - 0.22, cvy + 0.22):
    b.box(P["steel"], (0.36, 0.04, 0.24), loc=(px_, yy, cvz + 0.1))
b.box(P["dsteel"], (0.3, 0.02, 0.12), loc=(px_, cvy - 0.255, cvz + 0.32))
b.box(glow(4, (0.3, 1.0, 0.4), 3.0), (0.05, 0.015, 0.03), loc=(px_ + 0.1, cvy - 0.262, cvz + 0.52))
L4["packer"] = b.done("LV04_PackagingMachine", C4, pivot=(px_, cvy, cvz + 0.2), bevel=0.015)
b = B()
b.cyl(P["film"], 0.09, 0.44, M=T((px_, cvy, cvz + 0.73)) @ Matrix.Rotation(math.radians(90), 4, "X"), segs=18)
b.cyl(P["dsteel"], 0.03, 0.5, M=T((px_, cvy, cvz + 0.73)) @ Matrix.Rotation(math.radians(90), 4, "X"), segs=10)
L4["film_roll"] = b.done("LV04_FilmRoll", C4, pivot=(px_, cvy, cvz + 0.64))
L4["products"] = []
for i in range(5):
    ppx = cx0 + 0.4 + i * 0.2
    b = B()
    b.box(P["white"], (0.16, 0.22, 0.03), loc=(ppx, cvy, cvz + 0.035))
    Pt.pork_slab(P, b, (ppx, cvy, cvz + 0.05), 0.13, 0.17, 0.03)
    b.box(P["glass"], (0.16, 0.22, 0.04), loc=(ppx, cvy, cvz + 0.07))
    L4["products"].append(b.done(f"LV04_PackagedPork_0{i + 1}", C4, pivot=(ppx, cvy, cvz + 0.02)))
b = B()
dy_ = 0.55
b.box(P["teal"], (x1 - x0 - 0.5, 0.4, 0.55), loc=(cx + 0.1, dy_, fh + 0.275))
b.box(P["rubber"], (x1 - x0 - 0.5, 0.34, 0.03), loc=(cx + 0.1, dy_, fh + 0.565))
b.box(P["glass"], (x1 - x0 - 0.5, 0.38, 0.22), loc=(cx + 0.1, dy_, fh + 0.69))
for i in range(4):
    Pt.pork_slab(P, b, (cx - 0.35 + i * 0.25, dy_, fh + 0.58), 0.16, 0.12, 0.03)
L4["display_conv"] = b.done("LV04_RefrigeratedDisplayConveyor", C4, pivot=(cx + 0.1, dy_, fh), bevel=0.008)
b = B()
cpx, cpy = x0 + 0.28, 1.2
b.box(P["steel"], (0.3, 0.2, 0.9), loc=(cpx, cpy, fh + 0.45))
b.box(P["screen"], (0.2, 0.02, 0.14), loc=(cpx, cpy - 0.105, fh + 0.72))
for i, mm in enumerate((P["berry"], P["yellow"], glow(4, (0.3, 1.0, 0.4), 3.0))):
    b.cyl(mm, 0.02, 0.03, M=T((cpx - 0.06 + i * 0.06, cpy - 0.11, fh + 0.5)) @ Matrix.Rotation(math.radians(90), 4, "X"), segs=10)
L4["control"] = b.done("LV04_ControlPanel", C4, pivot=(cpx, cpy, fh), bevel=0.01)
# sign
b = B()
sz = He + 0.45
b.box(P["gold"], (0.75, 0.05, 0.4), loc=(cx, y0 - 0.04, sz))
b.box(P["bow"], (0.66, 0.055, 0.32), loc=(cx, y0 - 0.045, sz))
b.box(P["white"], (0.42, 0.04, 0.2), loc=(cx, y0 - 0.08, sz))
for i in range(3):
    b.sph(P["pork"], 0.05, loc=(cx - 0.12 + i * 0.12, y0 - 0.1, sz), scale=(1.1, 0.4, 1.5), u=10, v=6)
L4["sign"] = b.done("LV04_ProductSign", C4, pivot=(cx, y0 - 0.04, sz - 0.2), bevel=0.012)
L4["roof"] = gable_roof(P, "LV04", C4, cx, (y0 + y1) / 2, hs, y1 - y0, He, Hr, ovL=0.2, ovR=0.1)
L4["finial"] = Pt.finial(P, "LV04_Finial", C4, (cx, y0 - 0.15, Hr + 0.12))
L4["lamps"] = []
L4["lights"] = []
for i, lx in enumerate((x0 + 0.35, cx, x1 - 0.35)):
    ob, c = Pt.pendant(P, f"LV04_CeilingLamp_0{i + 1}", C4, (lx, -0.4, He - 0.2), 0.25, 4)
    L4["lamps"].append(ob)
    L4["lights"].append(point_light(f"LT_LV04_Ceiling_0{i + 1}", C4, c, 40))
L4["wreath"] = Pt.wreath(P, "LV04_Wreath", C4, (x0 + 0.06, y0 - 0.1, 2.25), R=0.12)
# belt cleats that move when the line runs (FX)
L4["cleats"] = []
for i in range(6):
    b = B()
    b.box(P["dsteel"], (0.025, 0.3, 0.012), loc=(cx0 + 0.05, cvy, cvz + 0.026))
    L4["cleats"].append(b.done(f"FX_LV04_BeltCleat_0{i + 1}", C4, pivot=(cx0 + 0.05, cvy, cvz + 0.02)))

# ================================================================== LV5  Cold storage block + rear wing + dock + sleigh
x0, x1, y0, y1, He, fh = 3.14, 4.12, -1.0, 3.55, 3.9, 0.2
cx = (x0 + x1) / 2
L5 = {}
b = B()
b.box(P["stone"], (x1 - x0 + 0.04, y1 - y0 + 0.04, fh), loc=(cx, (y0 + y1) / 2, fh / 2))
L5["found"] = b.done("LV05_Foundation_ColdBlock", C5, pivot=(cx, (y0 + y1) / 2, 0), bevel=0.03)
wx0, wx1, wy0, wy1, wH = -0.15, x0, 1.8, 3.55, 3.2
L5["found_w"] = box_obj("LV05_Foundation_RearWing", C5, P["stone"], wx0, wx1, wy0, wy1, 0, fh, bevel=0.03)
b = B()
b.box(P["concrete"], (x1 - x0, 0.62, 0.22), loc=(cx, y0 - 0.31, 0.11))
for i in range(9):
    b.box(P["yellow"] if i % 2 == 0 else P["black"], ((x1 - x0) / 9, 0.02, 0.2), loc=(x0 + (i + 0.5) * (x1 - x0) / 9, y0 - 0.625, 0.11))
L5["dock"] = b.done("LV05_LoadingDock", C5, pivot=(cx, y0 - 0.31, 0), bevel=0.01)
b = B()
for i in range(5):
    xx = x0 + 0.1 + i * 0.17
    b.box(P["yellow"] if i % 2 == 0 else P["black"], (0.17, 0.08, 0.006), M=T((xx + 0.08, y0 - 0.56, 0.223)))
b.box(P["yellow"], (0.03, 0.5, 0.006), loc=(x0 + 0.12, y0 - 0.3, 0.223))
b.box(P["yellow"], (0.03, 0.5, 0.006), loc=(x1 - 0.12, y0 - 0.3, 0.223))
L5["markings"] = b.done("LV05_SafetyMarkings", C5, pivot=(cx, y0 - 0.3, 0.22))
# columns / ring beams
b = B()
for xx in (x0 + 0.06, x1 - 0.06):
    for yy in (y0 + 0.06, y1 - 0.06):
        b.box(P["dsteel"], (0.12, 0.12, He - fh), loc=(xx, yy, (He + fh) / 2))
L5["columns"] = b.done("LV05_StructuralColumns", C5, pivot=(cx, (y0 + y1) / 2, fh), bevel=0.01)
b = B()
b.box(P["beam"], (x1 - x0 + 0.04, 0.12, 0.14), loc=(cx, y0 - 0.02, He - 0.07))
b.box(P["beam"], (x1 - x0 + 0.04, 0.12, 0.14), loc=(cx, y1 - 0.02, He - 0.07))
b.box(P["beam"], (0.12, y1 - y0, 0.14), loc=(x1 + 0.0, (y0 + y1) / 2, He - 0.07))
b.box(P["beam"], (0.12, y1 - y0, 0.14), loc=(x0 + 0.06, (y0 + y1) / 2, He - 0.07))
L5["ring"] = b.done("LV05_RingBeam", C5, pivot=(cx, (y0 + y1) / 2, He - 0.14), bevel=0.01)
dx0, dx1, dz1 = x0 + 0.16, x1 - 0.16, 1.75   # garage opening
L5["panels"] = []


def ins_panel(name, xa, xb, ya, yb, za, zb, ribs_axis="x", face_y=None):
    b = B()
    b.box(P["green"], (xb - xa, yb - ya, zb - za), loc=((xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2))
    if ribs_axis == "x":
        nr = max(2, int((xb - xa) / 0.16))
        for i in range(1, nr):
            b.box(P["roof2"], (0.02, 0.012, zb - za - 0.04), loc=(xa + (xb - xa) * i / nr, ya - 0.006, (za + zb) / 2))
    else:
        nr = max(2, int((yb - ya) / 0.16))
        for i in range(1, nr):
            b.box(P["roof2"], (0.012, 0.02, zb - za - 0.04), loc=(xb + 0.006, ya + (yb - ya) * i / nr, (za + zb) / 2))
    ob = b.done(name, C5, pivot=((xa + xb) / 2, (ya + yb) / 2, za), bevel=0.006)
    L5["panels"].append(ob)
    return ob


ins_panel("LV05_WallPanel_FrontJambL", x0 + 0.02, dx0, y0, y0 + 0.08, fh, dz1)
ins_panel("LV05_WallPanel_FrontJambR", dx1, x1 - 0.02, y0, y0 + 0.08, fh, dz1)
ins_panel("LV05_WallPanel_FrontHeader", x0 + 0.02, x1 - 0.02, y0, y0 + 0.08, dz1, 2.35)
for i in range(3):
    xa = x0 + 0.02 + (x1 - x0 - 0.04) * i / 3
    xb = x0 + 0.02 + (x1 - x0 - 0.04) * (i + 1) / 3
    ins_panel(f"LV05_WallPanel_FrontUpper_0{i + 1}", xa, xb, y0, y0 + 0.08, 2.35, He - 0.14)
for i in range(4):
    ya = y0 + 0.08 + (y1 - y0 - 0.16) * i / 4
    yb = y0 + 0.08 + (y1 - y0 - 0.16) * (i + 1) / 4
    ins_panel(f"LV05_WallPanel_Right_0{i + 1}", x1 - 0.08, x1, ya, yb, fh, He - 0.14, ribs_axis="y")
for i in range(3):
    ya = y0 + 0.08 + (y1 - y0 - 0.16) * i / 3
    yb = y0 + 0.08 + (y1 - y0 - 0.16) * (i + 1) / 3
    zlo = fh
    ins_panel(f"LV05_WallPanel_Left_0{i + 1}", x0, x0 + 0.08, ya, yb, zlo, He - 0.14, ribs_axis="y")
ins_panel("LV05_WallPanel_Back", x0, x1, y1 - 0.08, y1, fh, He - 0.14)
# rear wing panels
for i in range(3):
    xa = wx0 + (wx1 - wx0) * i / 3
    xb = wx0 + (wx1 - wx0) * (i + 1) / 3
    ins_panel(f"LV05_RearWing_FrontPanel_0{i + 1}", xa, xb, wy0, wy0 + 0.08, fh, wH)
ins_panel("LV05_RearWing_LeftPanel", wx0, wx0 + 0.08, wy0 + 0.08, wy1 - 0.08, fh, wH, ribs_axis="y")
ins_panel("LV05_RearWing_BackPanel", wx0, wx1, wy1 - 0.08, wy1, fh, wH)
# roofs
L5["roof_secs"] = []
L5["roof_snow"] = []
for i, (ya, yb) in enumerate(((y0 - 0.06, 1.3), (1.3, y1 + 0.06))):
    L5["roof_secs"].append(box_obj(f"LV05_RoofSection_0{i + 1}", C5, P["roof"], x0 - 0.06, x1 + 0.06, ya, yb, He, He + 0.08, bevel=0.01))
    b = B()
    b.box(P["snow"], (x1 - x0 + 0.14, yb - ya + (0.06 if i == 0 else 0.04), 0.1), loc=(cx, (ya + yb) / 2 - (0.03 if i == 0 else 0), He + 0.13))
    if i == 0:
        for j in range(5):
            b.sph(P["snow"], 0.045, loc=(x0 + 0.1 + j * 0.21, y0 - 0.1, He + 0.06), scale=(1, 1, 1.6 + 0.3 * (j % 2)), u=10, v=6)
    L5["roof_snow"].append(b.done(f"LV05_RoofSnow_0{i + 1}", C5, pivot=(cx, (ya + yb) / 2, He + 0.08), bevel=0.04, segs=3))
for i, (xa, xb) in enumerate(((wx0 - 0.06, 1.5), (1.5, wx1))):
    L5["roof_secs"].append(box_obj(f"LV05_RearWing_RoofSection_0{i + 1}", C5, P["roof"], xa, xb, wy0 - 0.06, wy1 + 0.06, wH, wH + 0.08, bevel=0.01))
    b = B()
    b.box(P["snow"], (xb - xa + 0.04, wy1 - wy0 + 0.16, 0.1), loc=((xa + xb) / 2, (wy0 + wy1) / 2, wH + 0.13))
    L5["roof_snow"].append(b.done(f"LV05_RearWing_RoofSnow_0{i + 1}", C5, pivot=((xa + xb) / 2, (wy0 + wy1) / 2, wH + 0.08), bevel=0.04, segs=3))
# emblem
b = B()
Pt.snowflake(P, b, (cx, y0 - 0.03, 3.05), 0.38)
L5["emblem"] = b.done("LV05_SnowflakeEmblem", C5, pivot=(cx, y0 - 0.03, 3.05))
# garage door: housing + slats (door rolled 1/3 down), dock interior
L5["housing"] = box_obj("LV05_DoorHousing", C5, P["dsteel"], dx0 - 0.02, dx1 + 0.02, y0 - 0.08, y0 + 0.0, dz1 - 0.1, dz1 + 0.06, bevel=0.01)
L5["slats"] = []
for i in range(4):
    za = dz1 - 0.1 - (i + 1) * 0.11
    L5["slats"].append(box_obj(f"LV05_DoorSlat_0{i + 1}", C5, P["steel"], dx0, dx1, y0 - 0.06, y0 - 0.02, za, za + 0.105, bevel=0.008))
b = B()
b.box(glow(5, (1.0, 0.78, 0.45), 2.5), (dx1 - dx0, 0.04, dz1 - fh), loc=(cx, 0.4, (dz1 + fh) / 2))
b.box(P["concrete"], (dx1 - dx0, 1.4, 0.02), loc=(cx, -0.3, fh + 0.01))
for xx in (dx0 - 0.02, dx1 + 0.02):
    b.box(P["green"], (0.04, 1.4, dz1 - fh), loc=(xx, -0.3, (dz1 + fh) / 2))
b.box(P["green"], (dx1 - dx0 + 0.08, 1.4, 0.04), loc=(cx, -0.3, dz1 + 0.02))
L5["interior"] = b.done("LV05_DockInterior", C5, pivot=(cx, -0.3, fh))
L5["dock_light"] = box_obj("LV05_DockLightBar", C5, glow(5, (1.0, 0.9, 0.6), 6.0), dx0 + 0.1, dx1 - 0.1, y0 - 0.12, y0 - 0.06, 2.0, 2.06, bevel=0.01)
L5["lamp_l"], lcl = Pt.lantern(P, "LV05_WallLamp_L", C5, (x0 + 0.08, y0 - 0.02, 1.95), 5, out=0.12)
L5["lamp_r"], lcr = Pt.lantern(P, "LV05_WallLamp_R", C5, (x1 - 0.08, y0 - 0.02, 1.95), 5, out=0.12)
L5["wreath"] = Pt.wreath(P, "LV05_Wreath", C5, (x1 - 0.09, y0 - 0.04, 1.3), R=0.11)
# pallets + delivery boxes
L5["pallets"] = []
L5["boxes"] = []
for pi, (px, py) in enumerate(((x0 + 0.33, y0 - 0.3), (cx + 0.05, -0.45))):
    pz = 0.22
    b = B()
    for yy in (-0.15, 0.0, 0.15):
        b.box(P["pallet"], (0.42, 0.06, 0.05), loc=(px, py + yy, pz + 0.025))
    b.box(P["pallet"], (0.44, 0.38, 0.02), loc=(px, py, pz + 0.06))
    L5["pallets"].append(b.done(f"LV05_Pallet_0{pi + 1}", C5, pivot=(px, py, pz), bevel=0.004))
    for j, (ox, oy, oz) in enumerate(((-0.1, 0, 0), (0.1, 0, 0), (0.0, 0, 1))):
        s = 0.19
        bz = pz + 0.07 + oz * s
        b = B()
        bm_ = P["white"] if (j + pi) % 2 == 0 else P["bow"]
        rib = P["bow"] if bm_ is P["white"] else P["gold"]
        b.box(bm_, (s, s, s), loc=(px + ox, py + oy, bz + s / 2))
        b.box(rib, (s + 0.006, 0.03, s + 0.006), loc=(px + ox, py + oy, bz + s / 2))
        b.box(rib, (0.03, s + 0.006, s + 0.006), loc=(px + ox, py + oy, bz + s / 2))
        if bm_ is P["white"]:
            Pt.snowflake(P, b, (px + ox - 0.05, py + oy - s / 2 - 0.004, bz + s * 0.7), 0.035, m=P["bow"])
        L5["boxes"].append(b.done(f"LV05_DeliveryBox_0{len(L5['boxes']) + 1}", C5, pivot=(px + ox, py + oy, bz), bevel=0.0))
# refrigeration units, fans, pipes
L5["units"] = []
L5["fans"] = []
for i, (ux, uy, uz) in enumerate(((cx - 0.25, y0 + 0.4, He + 0.18), (cx + 0.25, y0 + 0.4, He + 0.18), (1.0, 2.6, wH + 0.18))):
    b = B()
    b.box(P["steel"], (0.44, 0.4, 0.42), loc=(ux, uy, uz + 0.21))
    b.tor(P["dsteel"], 0.15, 0.02, M=T((ux, uy - 0.205, uz + 0.22)) @ Matrix.Rotation(math.radians(90), 4, "X"), seg=20, sseg=6)
    b.box(P["snow"], (0.46, 0.42, 0.05), loc=(ux, uy, uz + 0.445))
    L5["units"].append(b.done(f"LV05_RefrigerationUnit_0{i + 1}", C5, pivot=(ux, uy, uz), bevel=0.012))
    b = B()
    for k in range(4):
        b.box(P["dsteel"], (0.12, 0.012, 0.04), M=T((ux, uy - 0.21, uz + 0.22)) @ Matrix.Rotation(math.radians(45 + 90 * k), 4, "Y") @ T((0.07, 0, 0)))
    b.cyl(P["gold"], 0.03, 0.03, M=T((ux, uy - 0.215, uz + 0.22)) @ Matrix.Rotation(math.radians(90), 4, "X"), segs=10)
    fan = b.done(f"FX_LV05_Fan_0{i + 1}", C5, pivot=(ux, uy - 0.21, uz + 0.22))
    L5["fans"].append(fan)
L5["pipes"] = []
for i, pts in enumerate((
        [(cx - 0.25, y0 + 0.62, He + 0.4), (cx - 0.25, y0 + 0.9, He + 0.4), (cx - 0.25, y0 + 0.9, He + 0.12)],
        [(cx + 0.25, y0 + 0.62, He + 0.35), (cx + 0.25, y0 + 1.1, He + 0.35), (x1 - 0.05, y0 + 1.1, He + 0.35), (x1 + 0.03, y0 + 1.1, He), (x1 + 0.03, y0 + 1.1, 2.6)],
        [(1.22, 2.6, wH + 0.35), (1.9, 2.6, wH + 0.35), (2.0, 2.6, wH + 0.12)])):
    b = B().tube(P["steel"], pts, 0.04, segs=10)
    for p in pts[1:-1]:
        b.sph(P["steel"], 0.05, loc=p, u=10, v=6)
    L5["pipes"].append(b.done(f"LV05_CoolingPipe_0{i + 1}", C5, pivot=pts[0]))
# cupola (upper-level tower like the reference)
qx0, qx1, qy0, qy1, qz = x0 + 0.17, x1 - 0.17, 2.2, 3.1, He + 0.08
qcx = (qx0 + qx1) / 2
L5["cupola_walls"] = box_obj("LV05_Cupola_Walls", C5, P["red"], qx0, qx1, qy0, qy1, qz, qz + 0.6, bevel=0.012)
L5["cupola_gable"] = gable_obj("LV05_Cupola_Gable", C5, P["red"], qx0, qx1, qz + 0.6, qz + 0.98, qy0 + 0.04)
L5["cupola_win"] = Pt.arched_window(P, "LV05_Cupola_Window", C5, (qcx, qy0, qz + 0.15), 0.22, 0.25, 5, face="-Y")
L5["cupola_roof"] = gable_roof(P, "LV05_Cupola", C5, qcx, (qy0 + qy1) / 2, (qx1 - qx0) / 2, qy1 - qy0, qz + 0.6, qz + 1.0, ovL=0.1, ovR=0.1, ovY=0.1)
L5["cupola_finial"] = Pt.finial(P, "LV05_Cupola_Finial", C5, (qcx, qy0 - 0.08, qz + 1.1), h=0.22)
# sleigh
sx, sy = 3.35, -2.15
sleigh = bpy.data.objects.new("LV05_Sleigh", None)
sleigh.empty_display_type = "PLAIN_AXES"
sleigh.location = (sx, sy, 0)
C5.objects.link(sleigh)
bpy.context.view_layer.update()
L5["sleigh"] = sleigh
SL = {}
b = B()
for yy in (sy - 0.22, sy + 0.22):
    pts = [(sx + 0.55, yy, 0.03), (sx - 0.4, yy, 0.03)] + arc((sx - 0.4, yy, 0.16), 0.13, 270, 120, 8)[1:]
    pts += arc((sx - 0.53, yy, 0.3), 0.06, 300, 20, 6)
    b.tube(P["gold"], pts, 0.022, segs=8)
    for xx in (sx - 0.2, sx + 0.3):
        b.tube(P["gold"], [(xx, yy, 0.03), (xx, yy, 0.2)], 0.018, segs=6)
SL["runners"] = b.done("LV05_Sleigh_Runners", C5, pivot=(sx, sy, 0), parent=sleigh)
b = B()
b.box(P["bow"], (0.8, 0.5, 0.2), loc=(sx + 0.05, sy, 0.3))
b.box(P["bow"], (0.25, 0.5, 0.36), loc=(sx + 0.36, sy, 0.38))
b.cyl(P["bow"], 0.25, 0.5, M=T((sx - 0.32, sy, 0.38)) @ Matrix.Rotation(math.radians(90), 4, "X"), segs=16)
SL["body"] = b.done("LV05_Sleigh_Body", C5, pivot=(sx, sy, 0.2), bevel=0.03, parent=sleigh)
b = B()
b.box(P["holly"], (0.32, 0.42, 0.08), loc=(sx + 0.12, sy, 0.43))
b.box(P["holly"], (0.08, 0.42, 0.25), loc=(sx + 0.3, sy, 0.55))
SL["seat"] = b.done("LV05_Sleigh_Seat", C5, pivot=(sx + 0.2, sy, 0.4), bevel=0.02, parent=sleigh)
b = B()
for yy in (sy - 0.255, sy + 0.255):
    b.tube(P["gold"], [(sx - 0.4, yy, 0.42), (sx + 0.1, yy, 0.42), (sx + 0.5, yy, 0.58)], 0.018, segs=6)
    b.tube(P["gold"], arc((sx - 0.4, yy, 0.62), 0.12, 230, 40, 10), 0.03, segs=8)
    b.sph(P["gold"], 0.04, loc=(sx + 0.5, yy, 0.6), u=10, v=6)
    Pt.snowflake(P, b, (sx + 0.05, yy - 0.005 if yy < sy else yy + 0.005, 0.3), 0.07, m=P["gold"])
SL["trim"] = b.done("LV05_Sleigh_GoldTrim", C5, pivot=(sx, sy, 0.4), parent=sleigh)
b = B()
for (ox, oy, oz, s, m1, m2) in ((-0.2, -0.08, 0.4, 0.2, P["white"], P["bow"]), (-0.02, 0.1, 0.4, 0.17, P["bow"], P["gold"]), (-0.15, 0.08, 0.6, 0.14, P["holly"], P["gold"])):
    b.box(m1, (s, s, s), loc=(sx + ox, sy + oy, oz + s / 2))
    b.box(m2, (s + 0.006, 0.025, s + 0.006), loc=(sx + ox, sy + oy, oz + s / 2))
    b.box(m2, (0.025, s + 0.006, s + 0.006), loc=(sx + ox, sy + oy, oz + s / 2))
SL["gifts"] = b.done("LV05_Sleigh_Gifts", C5, pivot=(sx - 0.1, sy, 0.4), bevel=0.006, parent=sleigh)
SL["lantern"], slc = Pt.lantern(P, "LV05_Sleigh_Lantern", C5, (sx - 0.5, sy - 0.26, 0.5), 5, face="-Y", out=0.1)
SL["lantern"].parent = sleigh
SL["lantern"].matrix_parent_inverse = sleigh.matrix_world.inverted()
L5["lights"] = [point_light("LT_LV05_DockInterior", C5, (cx, -0.4, 1.2), 30, (1.0, 0.8, 0.55), 0.3),
                point_light("LT_LV05_DockBar", C5, (cx, y0 - 0.35, 1.9), 25, (1.0, 0.9, 0.7)),
                point_light("LT_LV05_Lamp_L", C5, lcl, 18), point_light("LT_LV05_Lamp_R", C5, lcr, 18),
                point_light("LT_LV05_Sleigh", C5, slc, 12), point_light("LT_LV05_Cupola", C5, (qcx, qy0 - 0.2, qz + 0.3), 10)]
b = B()
for (px, py, s) in ((x1 - 0.3, y0 - 0.75, 0.8), (x0 - 0.1, -1.9, 0.7), (sx + 0.55, sy + 0.2, 0.6)):
    b.sph(P["snow"], 0.18 * s, loc=(px, py, 0.02), scale=(1.6, 1.0, 0.45), u=12, v=6)
L5["ground_snow"] = b.done("LV05_GroundSnow", C5, pivot=(cx, -1.8, 0))

# ================================================================== ANIMATION
bpy.context.view_layer.update()
UP = (0, 0, 3.0)
FRONT = (0, -3.5, 1.2)


def fly(ob, k, t, dur, off=FRONT, rot=(0, 0, 0), settle=0.05, scale=None, kind="fly"):
    assemble(ob, k, t, dur, off=off, rot=rot, settle=settle, scale=scale, kind=kind)


def rise(ob, k, t, dur, depth=0.45):
    assemble(ob, k, t, dur, off=(0, 0, -depth), settle=0.0, kind="rise")


def drop(ob, k, t, dur, h=2.5, rot=(0, 0, 0)):
    assemble(ob, k, t, dur, off=(0, 0, h), rot=rot, settle=0.04, kind="drop")


def snow_settle(ob, k, t, dur):
    assemble(ob, k, t, dur, off=(0, 0, 0.6), scale=(1.0, 1.0, 0.15), settle=0.02, kind="snow_settle")


def roof_panel(ob, k, t, dur, side):
    # rotates in around the ridge hinge from upright, while lowering into place
    assemble(ob, k, t, dur, off=(0, 0, 0.8), rot=(0, -60 if side == "R" else 60, 0), settle=0.03, kind="hinge")


# ---------- clip 1 : LV1 -> LV2
K = 1
for i, ob in enumerate((L1["bell_l"], L1["bell_r"])):
    wiggle(ob, K, 8 + i * 4, 60, axis=0, amp=7, cycles=3)
wiggle(L1["bow"], K, 10, 50, axis=1, amp=3, cycles=2)
wiggle(L1["sleigh_emblem"], K, 14, 46, axis=1, amp=2, cycles=2)
rise(L2["found"], K, 18, 32)
rise(L2["corner"], K, 26, 28, 0.35)
fly(L2["post_l"], K, 40, 32, off=(0.4, -2.5, 2.2), rot=(0, 0, 40))
fly(L2["post_r"], K, 48, 32, off=(1.5, -2.5, 2.2), rot=(0, 0, -40))
fly(L2["beam_top"], K, 58, 32, off=(0, -2.0, 2.5), rot=(0, 25, 0))
fly(L2["braces"], K, 66, 28, off=(0, -1.6, 1.5))
fly(L2["wall_back"], K, 70, 34, off=(0, 2.5, 0), settle=0.04, kind="slide")
fly(L2["wall_right"], K, 78, 34, off=(2.5, 0, 0), settle=0.04, kind="slide")
fly(L2["gable_b"], K, 86, 30, off=(0, 2.0, 1.0), kind="slide")
fly(L2["gable_f"], K, 92, 30, off=(0, -2.0, 1.0), kind="slide")
roof_panel(L2["rafters"][0], K, 100, 30, "L")
roof_panel(L2["rafters"][1], K, 106, 30, "R")
roof_panel(L2["roof"]["panel_L"], K, 114, 30, "L")
roof_panel(L2["roof"]["panel_R"], K, 122, 30, "R")
snow_settle(L2["roof"]["snow_L"], K, 142, 24)
snow_settle(L2["roof"]["snow_R"], K, 148, 24)
snow_settle(L2["roof"]["ridge"], K, 156, 22)
drop(L2["vent"], K, 150, 26, 2.0)
snow_settle(L2["vent_snow"], K, 172, 20)
fly(L2["sign"], K, 168, 26, off=(0, -1.8, 0.6), rot=(0, 0, 30))
fly(L2["stuffer"], K, 152, 30, off=(0, -3.0, 0.45), rot=(0, 0, 90))
fly(L2["grinder"], K, 162, 32, off=(0, -3.2, 0.6), rot=(0, 0, -45))
drop(L2["hopper"], K, 188, 24, 0.75, rot=(0, 0, 90))
fly(L2["table_legs"], K, 182, 26, off=(0, -2.8, 0.5))
drop(L2["table_top"], K, 196, 22, 0.8)
fly(L2["tray"], K, 206, 22, off=(0, -1.8, 0.8))
drop(L2["rail"], K, 198, 22, 0.25)
for i, ob in enumerate(L2["sausages"]):
    t0 = 208 + i * 4
    fly(ob, K, t0, 16, off=(0.0, -2.0, 0.0), rot=(25, 0, 0), settle=0.02)
    wiggle(ob, K, t0 + 16, min(251 - t0 - 16, 26), axis=0, amp=9, cycles=2)
drop(L2["pend1"], K, 84, 18, 1.2)
drop(L2["pend2"], K, 88, 18, 1.2)
fly(L2["lamp"], K, 210, 20, off=(0.6, -1.0, 0.3))
rise(L2["ground_snow"], K, 214, 20, 0.12)
light_on([(l.data, "energy", l.data.energy, l.data) for l in L2["lights"]]
         + [(F.emission_input(glow(2)), "default_value", 4.0, glow(2).node_tree)], K, 228, 20)

# ---------- clip 2 : LV2 -> LV3
K = 2
rise(L3["found"], K, 15, 30)
rise(L3["corner"], K, 24, 26, 0.45)
for i, ob in enumerate(L3["courses"]):
    fly(ob, K, 34 + i * 11, 22, off=(0, 0, 1.4), settle=0.025, kind="stack")
fly(L3["arch_wall"], K, 100, 26, off=(0, -1.5, 1.2))
fly(L3["connector"], K, 104, 24, off=(-0.6, -1.5, 1.0), rot=(0, 0, 30))
fly(L3["gable_b"], K, 108, 26, off=(0, 2.0, 1.0), kind="slide")
fly(L3["gable_f"], K, 114, 26, off=(0, -2.0, 1.0), kind="slide")
fly(L3["arch_frame"], K, 118, 26, off=(0, -1.6, 0.5))
fly(L3["gold_trim"], K, 122, 24, off=(0, -1.4, 0.8))
roof_panel(L3["roof"]["panel_L"], K, 124, 28, "L")
roof_panel(L3["roof"]["panel_R"], K, 130, 28, "R")
snow_settle(L3["roof"]["snow_L"], K, 150, 22)
snow_settle(L3["roof"]["snow_R"], K, 156, 22)
snow_settle(L3["roof"]["ridge"], K, 162, 20)
fly(L3["oven_inner"], K, 96, 26, off=(0, 0, 2.6), settle=0.02)
for i, ob in enumerate(L3["shelves"]):
    fly(ob, K, 136 + i * 7, 24, off=(0, -2.2, 0), settle=0.03, kind="slide")
# doors: fly to hinge already swung open, then close after the hams are in
for s, ob in zip((-1, 1), L3["doors"]):
    an = F.clip_action(K)
    f0 = clip_start(K) + 150
    F.bind(ob, an)
    show_at(ob, f0, an)
    fin = ob.location.copy()
    ob.location = fin + Vector((s * 1.0, -1.5, 0.5))
    ob.rotation_euler = (0, 0, math.radians(s * 100))
    ob.keyframe_insert("location", frame=f0)
    ob.keyframe_insert("rotation_euler", frame=f0)
    ob.location = fin
    ob.keyframe_insert("location", frame=f0 + 24)
    ob.rotation_euler = (0, 0, math.radians(s * 100))
    ob.keyframe_insert("rotation_euler", frame=f0 + 24)
    ob.keyframe_insert("rotation_euler", frame=clip_start(K) + 226)
    ob.rotation_euler = (0, 0, math.radians(-s * 3))
    ob.keyframe_insert("rotation_euler", frame=clip_start(K) + 240)
    ob.rotation_euler = (0, 0, 0)
    ob.keyframe_insert("rotation_euler", frame=clip_start(K) + 246)
    F._set_interp(ob, {"hide_render": "CONSTANT", "hide_viewport": "CONSTANT"})
    F.TWEENS.append(dict(name=ob.name, clip=an, kind="door_open_then_close", start_s=150 / 60, open_deg=s * 100,
                         close_start_s=226 / 60, close_end_s=246 / 60))
for i, ob in enumerate(L3["hams"]):
    fly(ob, K, 180 + i * 6, 18, off=(0, -2.0, 0.0), rot=(20, 0, 0), settle=0.02)
fly(L3["smoke_symbol"], K, 176, 22, off=(0, -1.6, 0.5), rot=(0, 180, 0))
drop(L3["chim_base"], K, 160, 22, 1.6)
for i, ob in enumerate(L3["chim"]):
    fly(ob, K, 174 + i * 10, 18, off=(0, 0, 1.2), settle=0.025, kind="stack")
drop(L3["chim_cap"], K, 206, 18, 1.0)
snow_settle(L3["chim_snow"], K, 218, 20)
fly(L3["lamp"], K, 200, 20, off=(0.6, -1.0, 0.3))
light_on([(l.data, "energy", l.data.energy, l.data) for l in L3["lights"]]
         + [(F.emission_input(glow(3)), "default_value", 4.0, glow(3).node_tree),
            (F.emission_input(Pt.oven_glow()), "default_value", 6.0, Pt.oven_glow().node_tree)], K, 224, 20)

# ---------- clip 3 : LV3 -> LV4
K = 3
assemble(L4["found"], K, 15, 32, scale=(0.02, 1, 1), settle=0.0, kind="expand_right")
fly(L4["base"], K, 40, 24, off=(0, -1.8, 0))
for i, ob in enumerate(L4["posts"]):
    fly(ob, K, 34 + i * 8, 24, off=(0.8, -2.4, 2.4), rot=(0, 0, 35))
fly(L4["top_beam"], K, 70, 24, off=(0, -2.0, 2.0), rot=(0, 20, 0))
fly(L4["transom"], K, 78, 22, off=(0, -2.0, 1.2))
fly(L4["wall_left"], K, 58, 30, off=(0, 0, 3.0), settle=0.03, kind="slide")
fly(L4["wall_back"], K, 62, 30, off=(0, 2.4, 0), settle=0.03, kind="slide")
fly(L4["wall_right"], K, 66, 30, off=(2.4, 0, 0), settle=0.03, kind="slide")
fly(L4["win_r"], K, 96, 22, off=(1.2, 0, 0))
for i, ob in enumerate(L4["steel"]):
    drop(ob, K, 88 + i * 8, 24, 1.8)
fly(L4["glass_frame"], K, 104, 24, off=(0, -1.8, 0.5))
fly(L4["gable_b"], K, 96, 26, off=(0, 2.0, 1.0), kind="slide")
fly(L4["gable_f"], K, 100, 26, off=(0, -2.0, 1.0), kind="slide")
for i, ob in enumerate(L4["conveyor"]):
    drop(ob, K, 112 + i * 8, 22, 2.6)
drop(L4["display_conv"], K, 124, 26, 2.6)
drop(L4["cutter"], K, 136, 24, 2.2)
drop(L4["control"], K, 140, 22, 2.4)
drop(L4["packer"], K, 146, 24, 2.2)
drop(L4["film_roll"], K, 162, 18, 1.0, rot=(0, 0, 90))
for i, ob in enumerate(L4["products"]):
    assemble(ob, K, 166 + i * 4, 14, off=(0, 0, 0.5), scale=(0.2, 0.2, 0.2), settle=0.02, kind="pop")
for i, ob in enumerate(L4["cleats"]):
    show_at(ob, clip_start(K) + 166, "FX_ConveyorLine_LV04")
for i, ob in enumerate(L4["lamps"]):
    drop(ob, K, 168 + i * 4, 18, 1.0)
for i, ob in enumerate(L4["glass"]):
    fly(ob, K, 176 + i * 5, 16, off=(0, -2.0, 0.0), settle=0.015, kind="glass_in")
roof_panel(L4["roof"]["panel_L"], K, 188, 24, "L")
roof_panel(L4["roof"]["panel_R"], K, 194, 24, "R")
snow_settle(L4["roof"]["snow_L"], K, 210, 18)
snow_settle(L4["roof"]["snow_R"], K, 214, 18)
snow_settle(L4["roof"]["ridge"], K, 220, 16)
drop(L4["finial"], K, 226, 16, 0.8)
fly(L4["sign"], K, 206, 22, off=(0, -1.8, 0.6), rot=(0, 0, 25))
fly(L4["wreath"], K, 214, 20, off=(-0.4, -1.4, 0.2), rot=(0, 90, 0))
light_on([(l.data, "energy", l.data.energy, l.data) for l in L4["lights"]]
         + [(F.emission_input(glow(4)), "default_value", 4.0, glow(4).node_tree)], K, 228, 18)

# ---------- clip 4 : LV4 -> LV5
K = 4
rise(L5["found"], K, 12, 28)
rise(L5["found_w"], K, 16, 28)
rise(L5["dock"], K, 20, 26, 0.4)
drop(L5["columns"], K, 30, 26, 2.8)
for i, ob in enumerate(L5["panels"]):
    nm = ob.name
    if "Right" in nm:
        off = (2.4, 0, 0.6)
    elif "Left" in nm and "RearWing" not in nm:
        off = (0, 0, 3.0)
    elif "Back" in nm:
        off = (0, 2.4, 0.5)
    elif "RearWing_LeftPanel" in nm:
        off = (-2.4, 0, 0.5)
    elif "RearWing" in nm:
        off = (0, 0, 3.2)
    else:
        off = (0, -2.6, 1.0)
    t0 = 36 + i * 4 if "Jamb" not in nm and "Header" not in nm else 90 + (2 if "JambR" in nm else (6 if "Header" in nm else 0))
    fly(ob, K, t0, 20, off=off, settle=0.025, kind="panel_in")
drop(L5["ring"], K, 84, 24, 2.0)
for i, ob in enumerate(L5["roof_secs"]):
    fly(ob, K, 112 + i * 6, 22, off=(0, 0, 2.6), rot=(0, 0, 15), settle=0.02)
for i, ob in enumerate(L5["roof_snow"]):
    snow_settle(ob, K, 134 + i * 4, 20)
for i, ob in enumerate((L5["cupola_walls"], L5["cupola_gable"], L5["cupola_win"])):
    drop(ob, K, 140 + i * 5, 18, 1.6)
roof_panel(L5["cupola_roof"]["panel_L"], K, 156, 20, "L")
roof_panel(L5["cupola_roof"]["panel_R"], K, 160, 20, "R")
snow_settle(L5["cupola_roof"]["snow_L"], K, 176, 16)
snow_settle(L5["cupola_roof"]["snow_R"], K, 178, 16)
snow_settle(L5["cupola_roof"]["ridge"], K, 182, 14)
drop(L5["cupola_finial"], K, 190, 16, 0.6)
for i, ob in enumerate(L5["units"]):
    drop(ob, K, 146 + i * 7, 24, 2.4)
for i, ob in enumerate(L5["pipes"]):
    fly(ob, K, 172 + i * 6, 20, off=(0, -1.2, 1.4), rot=(0, 0, 20), settle=0.015)
fly(L5["emblem"], K, 160, 24, off=(0, -2.0, 0.4), rot=(0, 180, 0))
drop(L5["housing"], K, 150, 20, 1.0)
for i, ob in enumerate(L5["slats"]):
    fly(ob, K, 166 + i * 6, 16, off=(0, 0, 0.5 + 0.11 * i), settle=0.01, kind="slat_down")
drop(L5["interior"], K, 60, 26, 3.0)
fly(L5["markings"], K, 176, 18, off=(0, 0, 0.3), scale=(1, 1, 0.1), settle=0.0, kind="paint")
for i, ob in enumerate(L5["pallets"]):
    fly(ob, K, 168 + i * 6, 18, off=(0, -2.2, 0.8))
for i, ob in enumerate(L5["boxes"]):
    fly(ob, K, 180 + i * 5, 18, off=(0.3, -2.4, 1.6), rot=(0, 0, 40), settle=0.02)
fly(L5["lamp_l"], K, 196, 18, off=(-0.6, -1.0, 0.3))
fly(L5["lamp_r"], K, 198, 18, off=(0.6, -1.0, 0.3))
fly(L5["wreath"], K, 202, 18, off=(0.5, -1.2, 0.2), rot=(0, 90, 0))
fly(L5["dock_light"], K, 192, 18, off=(0, -1.2, 0.5))
rise(L5["ground_snow"], K, 204, 18, 0.12)
show_at(L5["sleigh"], clip_start(K) + 190, F.clip_action(K))
fly(SL["runners"], K, 190, 20, off=(1.5, -1.8, 0.0), rot=(0, 0, 20))
drop(SL["body"], K, 198, 20, 1.6)
drop(SL["seat"], K, 205, 18, 1.0)
fly(SL["trim"], K, 212, 18, off=(0, -1.0, 0.6), scale=(0.3, 0.3, 0.3))
drop(SL["gifts"], K, 218, 18, 1.2, rot=(0, 0, 30))
fly(SL["lantern"], K, 224, 16, off=(-0.5, -0.6, 0.4))
light_on([(l.data, "energy", l.data.energy, l.data) for l in L5["lights"][1:5]], K, 230, 16)
light_on([(L5["lights"][0].data, "energy", L5["lights"][0].data.energy, L5["lights"][0].data),
          (L5["lights"][5].data, "energy", L5["lights"][5].data.energy, L5["lights"][5].data),
          (F.emission_input(glow(5)), "default_value", 4.0, glow(5).node_tree)], K, 234, 16)
for fan, unit in zip(L5["fans"], L5["units"]):
    # fans ride on their unit, spin once the plant powers up
    fan.parent = unit
    fan.matrix_parent_inverse = Matrix.Translation(unit.location).inverted()

# ------------------------------------------------------------------ FX (continuous loops, separate actions)
def add_cycles(ob):
    ad = ob.animation_data
    for layer in ad.action.layers:
        for st in layer.strips:
            cb = st.channelbag(ad.action_slot)
            for fc in cb.fcurves:
                if fc.data_path in ("location", "rotation_euler", "scale"):
                    fc.modifiers.new("CYCLES")


def linear(ob):
    F._set_interp(ob, {"hide_render": "CONSTANT", "hide_viewport": "CONSTANT", "location": "LINEAR",
                       "rotation_euler": "LINEAR", "scale": "LINEAR"})


import random
random.seed(7)
# snowfall
for i in range(36):
    b = B()
    b.sph(P["snow"], 0.025 + 0.015 * random.random(), u=6, v=4)
    x, y = random.uniform(-4.4, 4.4), random.uniform(-3.4, 1.2)
    ob = b.done(f"FX_Snowflake_{i:02d}", CM, pivot=(0, 0, 0))
    F.bind(ob, "FX_Snowfall")
    period = random.randint(220, 320)
    ph = random.randint(0, period)
    ob.location = (x, y, 5.6)
    ob.keyframe_insert("location", frame=1 - ph)
    ob.location = (x + random.uniform(-0.4, 0.4), y + random.uniform(-0.3, 0.3), -0.05)
    ob.keyframe_insert("location", frame=1 - ph + period)
    linear(ob)
    add_cycles(ob)
# chimney smoke (LV3), steam (LV5)
def puffs(prefix, coll, src, n, start_frame, action, rise_h=1.6, period=150, drift=(0.35, 0.15), size=0.12):
    obs = []
    for i in range(n):
        b = B()
        b.sph(P["smoke"], size, u=10, v=6)
        b.sph(P["smoke"], size * 0.75, loc=(size * 0.7, 0, size * 0.2), u=8, v=6)
        b.sph(P["smoke"], size * 0.7, loc=(-size * 0.6, size * 0.2, size * 0.15), u=8, v=6)
        ob = b.done(f"{prefix}_{i + 1:02d}", coll, pivot=(0, 0, 0))
        ob.location = src
        F.bind(ob, action)
        show_at(ob, start_frame + i * (period // n), action)
        f0 = start_frame + i * (period // n)
        ob.location = src
        ob.scale = (0.3, 0.3, 0.3)
        ob.keyframe_insert("location", frame=f0)
        ob.keyframe_insert("scale", frame=f0)
        ob.location = Vector(src) + Vector((drift[0], drift[1], rise_h))
        ob.scale = (1.6, 1.6, 1.4)
        ob.keyframe_insert("location", frame=f0 + period)
        ob.keyframe_insert("scale", frame=f0 + period)
        linear(ob)
        add_cycles(ob)
        obs.append(ob)
    return obs
SMOKE3 = puffs("FX_LV03_ChimneySmoke", C3, SMOKE_SRC, 7, clip_start(2) + 238, "FX_ChimneySmoke_LV03", rise_h=1.3, size=0.16)
STEAM5 = []
for ui, unit in enumerate(L5["units"][:2]):
    src = unit.location + Vector((0, 0.05, 0.47))
    STEAM5 += puffs(f"FX_LV05_Steam_U{ui + 1}", C5, src, 3, clip_start(4) + 238 + ui * 10, "FX_RefrigerationSteam_LV05",
                    rise_h=0.9, period=120, drift=(0.1, 0.25), size=0.08)
# fans spinning
for fan in L5["fans"]:
    F.bind(fan, "FX_Fans_LV05")
    show_at(fan, clip_start(4) + 146, "FX_Fans_LV05")
    fan.keyframe_insert("rotation_euler", frame=clip_start(4) + 236)
    r = fan.rotation_euler.copy()
    r.y += math.radians(360)
    fan.rotation_euler = r
    fan.keyframe_insert("rotation_euler", frame=clip_start(4) + 236 + 20)
    linear(fan)
    for layer in fan.animation_data.action.layers:
        for st in layer.strips:
            cb = st.channelbag(fan.animation_data.action_slot)
            for fc in cb.fcurves:
                if fc.data_path == "rotation_euler":
                    m = fc.modifiers.new("CYCLES")
                    m.mode_before = "NONE"
                    m.mode_after = "REPEAT_OFFSET"
# conveyor cleats moving
for i, ob in enumerate(L4["cleats"]):
    base = ob.location.copy()
    length = (cx1 - cx0) - 0.1
    f0 = clip_start(3) + 232
    ob.keyframe_insert("location", frame=f0)
    ob.location = base + Vector((length, 0, 0))
    ob.keyframe_insert("location", frame=f0 + 120)
    ob.location = base
    linear(ob)
    ad = ob.animation_data
    for layer in ad.action.layers:
        for st in layer.strips:
            cb = st.channelbag(ad.action_slot)
            for fc in cb.fcurves:
                if fc.data_path == "location":
                    for kp in fc.keyframe_points:
                        kp.co.x += i * 20
                        kp.handle_left.x += i * 20
                        kp.handle_right.x += i * 20
                    m = fc.modifiers.new("CYCLES")
                    m.mode_before = "NONE"

# ------------------------------------------------------------------ actions: frame ranges + markers
for k in range(1, 5):
    a = F.ACTIONS[F.clip_action(k)]
    a.use_frame_range = True
    a.frame_start, a.frame_end = clip_start(k), clip_end(k)
    sc.timeline_markers.new(f"{a.name}_start", frame=clip_start(k))
    sc.timeline_markers.new(f"{a.name}_end", frame=clip_end(k))
for lv, f in ((1, 1), (2, 280), (3, 580), (4, 880), (5, 1180)):
    sc.timeline_markers.new(f"LV0{lv}_complete", frame=f)

# ------------------------------------------------------------------ camera, light, world
cam_d = bpy.data.cameras.new("CAM_Factory")
cam_d.lens = 40
cam = bpy.data.objects.new("CAM_Factory_Fixed", cam_d)
CR.objects.link(cam)
cam.location = (0.3, -14.5, 4.3)
tgt = Vector((0.12, 0.4, 2.05))
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam
sun_d = bpy.data.lights.new("SUN_Key", "SUN")
sun_d.energy = 3.2
sun_d.color = (1.0, 0.95, 0.88)
sun_d.angle = math.radians(8)
sun = bpy.data.objects.new("SUN_Key", sun_d)
sun.rotation_euler = (math.radians(52), math.radians(-8), math.radians(-28))
CR.objects.link(sun)
fill_d = bpy.data.lights.new("AREA_Fill", "AREA")
fill_d.energy = 900
fill_d.size = 8
fill = bpy.data.objects.new("AREA_Fill", fill_d)
fill.location = (-3, -9, 6)
fill.rotation_euler = (Vector((0, 0, 1.5)) - fill.location).to_track_quat("-Z", "Y").to_euler()
CR.objects.link(fill)
b = B()
b.cyl(P["snow"], 40.0, 0.1, loc=(0, 0, -0.05), segs=64)
B_ground = b.done("RENDER_GroundSnow", CR, pivot=(0, 0, -0.1))
B_ground.location.z = -0.1 + 0.0  # top at z = -0.0 slightly below pad
world = bpy.data.worlds.new("W_Cream")
sc.world = world
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (1.0, 0.9, 0.76, 1)
bg.inputs["Strength"].default_value = 0.75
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

# ------------------------------------------------------------------ metadata & checks
ALL = {1: C1, 2: C2, 3: C3, 4: C4, 5: C5}
for lv, c in ALL.items():
    for ob in c.all_objects:
        ob["factory_level"] = lv
        ob["anim_role"] = "fx" if ob.name.startswith("FX_") else ("light" if ob.type == "LIGHT" else
                          ("animated_on_upgrade" if ob.animation_data else "static"))
        if ob.name.startswith("FX_LV05_Fan") or ob.name.startswith("FX_LV04"):
            ob["anim_role"] = "idle_loop"

text = bpy.data.texts.new("README_Factory")
text.write("""Christmas Pork Factory (scripted build)
Units: metres, 1 Roblox stud = 0.28 m. Plot slot max 30 x 26 x 26 studs (8.4 x 7.28 x 7.28 m), origin = slot centre on the ground, front = -Y.
Collections: Factory_Common, Factory_LV01..05 (each holds only what that level adds), Render_Setup (camera, sun, preview ground).
Actions (60 fps, 252 frames each, placed back to back on the timeline):
  Upgrade_LV01_to_LV02  frames    1-252
  Upgrade_LV02_to_LV03  frames  301-552
  Upgrade_LV03_to_LV04  frames  601-852
  Upgrade_LV04_to_LV05  frames  901-1152
Play one clip: set the scene frame range to the action's Manual Frame Range (or jump to its markers).
Level states: LV1 frame 1, LV2 280, LV3 580, LV4 880, LV5 1180.
FX actions (loops): FX_Snowfall, FX_ChimneySmoke_LV03, FX_ConveyorLine_LV04, FX_Fans_LV05, FX_RefrigerationSteam_LV05.
""")

bpy.context.view_layer.update()
sc.frame_set(F.SCENE_END)
mins = Vector((1e9, 1e9, 1e9))
maxs = -mins
for c in ALL.values():
    for ob in c.all_objects:
        if ob.type != "MESH" or ob.name.startswith("FX_"):
            continue
        for v in ob.bound_box:
            w = ob.matrix_world @ Vector(v)
            mins = Vector(map(min, mins, w))
            maxs = Vector(map(max, maxs, w))
bbox_ok = (mins.x >= BOX["x"][0] - 1e-3 and maxs.x <= BOX["x"][1] + 1e-3 and mins.y >= BOX["y"][0] - 1e-3
           and maxs.y <= BOX["y"][1] + 1e-3 and maxs.z <= BOX["z"][1])
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(os.path.join(os.path.dirname(OUT), "export", "tween_data_raw.json"), "w") as fh_:
    json.dump(F.TWEENS, fh_, indent=1)
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
counts = {n: len(c.all_objects) for n, c in COLL.items()}
print("@@JSON@@" + json.dumps(dict(ok=True, out=OUT, counts=counts, bbox_min=list(mins), bbox_max=list(maxs),
                                   bbox_studs=[(maxs[i] - mins[i]) / F.STUD for i in range(3)], bbox_ok=bbox_ok,
                                   actions=[a.name for a in bpy.data.actions])))
