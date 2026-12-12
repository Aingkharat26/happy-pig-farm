"""Review renders for the Christmas Sleigh Event build (run in the live Blender after xmas_build.py).

python scripts/blender_live.py D:/.../scripts/xmas_render.py [-- quick]
Writes renders/*.png and renders/ChristmasSleigh_ContactSheet.png.
"""
import os, sys, math
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(globals().get("__file__") or sys.argv[0]))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "renders")
os.makedirs(OUT, exist_ok=True)
scn = bpy.data.scenes["ChristmasSleighEvent"]
bpy.context.window_manager.windows[0].scene = scn
VL = scn.view_layers[0]
SZ = 480


def tag(idb):
    idb["xmas"] = 1
    return idb


# ------------------------------------------------------------------ stage (camera, lights, world)
for o in [o for o in scn.objects if o.get("xmas_stage")]:
    bpy.data.objects.remove(o)
cam = tag(bpy.data.objects.new("XMAS_Cam", tag(bpy.data.cameras.new("XMAS_Cam"))))
cam["xmas_stage"] = 1
scn.collection.objects.link(cam)
scn.camera = cam


def light(name, kind, energy, rot, size=1.0, col=(1, 1, 1)):
    ld = tag(bpy.data.lights.new(name, kind))
    ld.energy = energy
    ld.color = col
    if kind == "SUN":
        ld.angle = math.radians(8)
    else:
        ld.size = size
    ob = tag(bpy.data.objects.new(name, ld))
    ob["xmas_stage"] = 1
    ob.rotation_euler = [math.radians(a) for a in rot]
    scn.collection.objects.link(ob)
    return ob


light("XMAS_Key", "SUN", 3.2, (50, 0, -35), col=(1.0, 0.96, 0.9))
light("XMAS_Fill", "SUN", 1.2, (60, 0, 140), col=(0.85, 0.9, 1.0))
light("XMAS_Rim", "SUN", 1.5, (-60, 0, 10))
w = bpy.data.worlds.get("XMAS_World") or tag(bpy.data.worlds.new("XMAS_World"))
scn.world = w
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (0.55, 0.62, 0.72, 1)
bg.inputs["Strength"].default_value = 0.9
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scn.render.engine = eng
        break
    except TypeError:
        pass
try:
    scn.view_settings.view_transform = "Standard"
except TypeError:
    pass
scn.render.resolution_x = scn.render.resolution_y = SZ
scn.render.resolution_percentage = 100
scn.render.film_transparent = False
scn.render.image_settings.file_format = "PNG"
try:
    scn.eevee.taa_render_samples = 16
except Exception:
    pass

MODELS = {
    "Santa": ["SantaRig", "Santa"],
    "Reindeer": ["ReindeerRig", "Reindeer"],
    "Sleigh": ["Sleigh_Body", "Sleigh_GiftSack", "Sleigh_Lantern", "Sleigh_LanternGlass"],
    "Items": ["DropItem_GiftBox", "DropItem_CandyCane"],
    "Assembly": [o.name for o in scn.objects if o.name.startswith("ASM_")] + ["SantaSleigh_Assembly"],
}


def show_only(names):
    for o in scn.objects:
        if o.get("xmas_stage"):
            continue
        o.hide_render = o.name not in names
    VL.update()


def bbox(names):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for n in names:
        o = scn.objects[n]
        if o.type != "MESH":
            continue
        oe = o.evaluated_get(dg)
        pts += [oe.matrix_world @ Vector(c) for c in oe.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)])
    mx = Vector([max(p[i] for p in pts) for i in range(3)])
    return (mn + mx) / 2, (mx - mn)


def shoot(names, path, direction, ortho=True, elev=8, pad=1.18, lens=50):
    show_only(names)
    c, size = bbox(names)
    d = Vector(direction).normalized()
    d = (d * math.cos(math.radians(elev)) + Vector((0, 0, math.sin(math.radians(elev))))).normalized()
    rad = size.length / 2
    cam.data.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cam.data.ortho_scale = max(size.x, size.y, size.z) * pad
        cam.location = c + d * (rad * 4 + 2)
    else:
        cam.data.lens = lens
        cam.location = c + d * rad * 2.9 * pad
    cam.data.clip_end = 200
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


VIEWS = [("front", (0, -1, 0)), ("side", (1, 0, 0)), ("back", (0, 1, 0)), ("34", (-0.8, -1, 0))]
rows = []
rigs = [bpy.data.objects["SantaRig"], bpy.data.objects["ReindeerRig"]]
for r in rigs:
    r.data.pose_position = "REST"
scn.frame_set(1)
for key in ("Santa", "Reindeer", "Sleigh"):
    rows.append([shoot(MODELS[key], os.path.join(OUT, f"{key}_{v}.png"), d) for v, d in VIEWS])
for r in rigs:
    r.data.pose_position = "POSE"
run = []
for f in (1, 7, 13, 19):
    scn.frame_set(f)
    run.append(shoot(MODELS["Reindeer"], os.path.join(OUT, f"Reindeer_run_f{f:02d}.png"), (1, -0.25, 0)))
rows.append(run)
scn.frame_set(1)
sit = shoot(MODELS["Santa"], os.path.join(OUT, "Santa_sitwave_f01.png"), (-0.8, -1, 0))
scn.frame_set(7)
sit2 = shoot(MODELS["Santa"], os.path.join(OUT, "Santa_sitwave_f07.png"), (-0.8, -1, 0))
scn.frame_set(1)
items = shoot(MODELS["Items"], os.path.join(OUT, "DropItems.png"), (-0.5, -1, 0), elev=15)
scn.render.resolution_x = SZ * 2
hero = shoot(MODELS["Assembly"], os.path.join(OUT, "Assembly_hero.png"), (-1.5, -0.75, 0), ortho=False, elev=16,
             pad=0.75, lens=35)
scn.render.resolution_x = SZ
for o in scn.objects:
    o.hide_render = False


# ------------------------------------------------------------------ contact sheet
def load(p):
    im = bpy.data.images.load(p, check_existing=False)
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4)
    bpy.data.images.remove(im)
    return a


W, Hh = SZ * 4, SZ * 5
sheet = np.ones((Hh, W, 4), np.float32)
grid = rows + [[hero, None, sit, items]]
for ri, row in enumerate(grid):
    y0 = Hh - (ri + 1) * SZ          # image rows go bottom->top
    for ci, p in enumerate(row):
        if not p:
            continue
        a = load(p)
        h, w_ = a.shape[:2]
        sheet[y0:y0 + h, ci * SZ:ci * SZ + w_] = a
im = bpy.data.images.new("XMAS_ContactSheet", W, Hh, alpha=True)
im.pixels.foreach_set(sheet.ravel())
im.filepath_raw = os.path.join(OUT, "ChristmasSleigh_ContactSheet.png")
im.file_format = "PNG"
im.save()
bpy.data.images.remove(im)
print("RENDER_OK", OUT)
