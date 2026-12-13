"""Review renders for the event board (run after xmas_board.py and once after xmas_render.py for the stage).
Writes renders/EventBoard_{front,side,back,34,hero}.png and renders/EventBoard_Sheet.png."""
import os, sys, math
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(globals().get("__file__") or sys.argv[0]))
OUT = os.path.join(os.path.dirname(HERE), "renders")
scn = bpy.data.scenes["ChristmasSleighEvent"]
bpy.context.window_manager.windows[0].scene = scn
cam = bpy.data.objects["XMAS_Cam"]
scn.camera = cam
SZ = 480
board_objs = [o for o in scn.objects if o.get("xmas_board")]
mesh_names = {o.name for o in board_objs if o.type == "MESH"}


def shoot(names, path, direction, ortho=True, elev=8, pad=1.12, lens=50):
    for o in scn.objects:
        if not o.get("xmas_stage"):
            o.hide_render = o.name not in names
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for n in mesh_names:
        oe = scn.objects[n].evaluated_get(dg)
        pts += [oe.matrix_world @ Vector(c) for c in oe.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)])
    mx = Vector([max(p[i] for p in pts) for i in range(3)])
    c, size = (mn + mx) / 2, mx - mn
    d = Vector(direction).normalized()
    d = (d * math.cos(math.radians(elev)) + Vector((0, 0, math.sin(math.radians(elev))))).normalized()
    cam.data.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cam.data.ortho_scale = max(size) * pad
        cam.location = c + d * (size.length * 2 + 2)
    else:
        cam.data.lens = lens
        cam.location = c + d * size.length * 1.45 * pad
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


scn.render.resolution_x = scn.render.resolution_y = SZ
plain = mesh_names
with_text = {o.name for o in board_objs}
paths = [shoot(plain, os.path.join(OUT, f"EventBoard_{v}.png"), d) for v, d in
         (("front", (0, -1, 0)), ("side", (1, 0, 0)), ("back", (0, 1, 0)), ("34", (-0.8, -1, 0)))]
hero = shoot(with_text, os.path.join(OUT, "EventBoard_hero_preview.png"), (-0.35, -1, 0), ortho=False, elev=10)
for o in scn.objects:
    o.hide_render = False


def load(p):
    im = bpy.data.images.load(p, check_existing=False)
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(SZ, SZ, 4)


sheet = np.ones((SZ * 2, SZ * 3, 4), np.float32)
sheet[..., :3] = load(hero)[0, 0, :3]
for i, p in enumerate(paths):
    r, c = divmod(i, 2)
    sheet[SZ * (1 - r):SZ * (2 - r), c * SZ:(c + 1) * SZ] = load(p)
h = load(hero)
sheet[SZ // 2:SZ // 2 + SZ, 2 * SZ:3 * SZ] = h
im = bpy.data.images.new("XMAS_BoardSheet", SZ * 3, SZ * 2, alpha=True)
im.pixels.foreach_set(sheet.ravel())
im.filepath_raw = os.path.join(OUT, "EventBoard_Sheet.png")
im.file_format = "PNG"
im.save()
bpy.data.images.remove(im)
print("BOARD_RENDER_OK")
