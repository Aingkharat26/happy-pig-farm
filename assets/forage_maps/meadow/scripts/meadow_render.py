"""Render review images of Meadow.blend (Workbench, texture colours). Usage: blender -b ../Meadow.blend --python meadow_render.py"""
import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("--python") + 1])))
REN = os.path.join(ROOT, "renders")
os.makedirs(REN, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "TEXTURE"
sc.display.shading.show_shadows = True
sc.display.shading.shadow_intensity = 0.35
sc.display.shading.show_cavity = False
sc.render.resolution_x, sc.render.resolution_y = 1400, 800
sc.render.film_transparent = False
w = bpy.data.worlds.new("W") if not bpy.data.worlds else bpy.data.worlds[0]
sc.world = w
w.color = (0.55, 0.78, 0.95)
sc.display.shading.background_type = "WORLD"
sc.view_settings.view_transform = "Standard"


def R(x, y, z):
    return Vector((-x, z, y))


cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam
cam_data.clip_end = 5000


def shot(name, pos, look, lens=28):
    cam.location = R(*pos)
    d = R(*look) - R(*pos)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = lens
    sc.render.filepath = os.path.join(REN, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("[render]", name)


def show(coll, on):
    c = bpy.data.collections.get(coll)
    if c:
        c.hide_render = not on


views = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["all"]
if "all" in views or "world" in views:
    show("Kit", False)
    shot("01_overview", (300, 300, 360), (0, 0, -10), 24)
    shot("02_pad_north", (0, 14, 236), (0, 8, 120), 30)
    shot("03_windmill", (34, 18, 64), (0, 20, 0), 30)
    shot("04_dock", (-30, 34, 268), (16, 6, 192), 28)
    shot("05_secret_edge", (-178, 46, -176), (-420, 60, -420), 24)
    shot("06_pond_bridge", (90, 22, 40), (160, 0, -20), 30)
    shot("07_farm", (-130, 30, 50), (-190, 0, 0), 30)
    shot("08_east_edge", (200, 12, 0), (400, 60, 0), 28)
if "trees" in views:
    show("Kit", True)
    for c in ("Terrain", "Scenery", "Detail", "Instances"):
        show(c, False)
    for o in bpy.data.collections["Kit"].objects:
        o.location = R(10000, 0, 0)
    row = [("PineTall", 0, 1.0), ("PineRound", 22, 1.0), ("Node_BerryBush", 40, 1.0), ("Node_GoldenBerryBush", 52, 1.0),
           ("Node_GoldenBerries", 52, 1.0)]
    for name, x, _ in row:
        o = bpy.data.objects[name]
        o.location = R(x, o.dimensions.z / 2, 0)
    gb = bpy.data.objects["Node_GoldenBerries"]
    bb = bpy.data.objects["Node_GoldenBerryBush"]
    # berries share the bush's base point: offset by the stored centre difference
    import json
    man = json.load(open(os.path.join(ROOT, "export", "meadow_manifest.json"), encoding="utf-8"))
    cb, cg = man["protos"]["Node_GoldenBerryBush"]["center"], man["protos"]["Node_GoldenBerries"]["center"]
    bb.location = R(52 + cb[0], cb[1], cb[2])
    gb.location = R(52 + cg[0], cg[1], cg[2])
    pb = bpy.data.objects["Node_BerryBush"]
    cpb = man["protos"]["Node_BerryBush"]["center"]
    pb.location = R(40 + cpb[0], cpb[1], cpb[2])
    shot("20_trees_front", (26, 16, 52), (26, 12, 0), 32)
    shot("21_trees_high", (26, 40, 40), (26, 8, 0), 32)
    shot("22_berry_close", (40, 5.5, 10), (40, 2, 0), 40)
    shot("23_golden_close", (52, 5.5, 10), (52, 2, 0), 40)
    shot("23b_bushes_back", (46, 6, -13), (46, 2, 0), 34)
    shot("24_pine_under", (6, 3, 14), (0, 14, 0), 24)
    sc.display.shading.light = "FLAT"
    shot("25_trees_albedo", (26, 16, 52), (26, 12, 0), 32)
    sc.display.shading.light = "STUDIO"
if "all" in views or "kit" in views:
    show("Kit", True)
    for c in ("Terrain", "Scenery", "Detail", "Instances"):
        show(c, False)
    kit = [o for o in bpy.data.collections["Kit"].objects]
    big = ["Windmill", "Airship", "MooringDeck", "LandingPad", "ForageStall", "Bridge"]
    small = [o for o in kit if o.name not in big]
    # big sheet
    x = 0.0
    for o in [bpy.data.objects[n] for n in big]:
        o.location = R(x, o.dimensions.z / 2, 0)
        x += max(o.dimensions.x, o.dimensions.y) + 8
    shot("10_kit_big", (x / 2, 55, 150), (x / 2, 10, 0), 30)
    for o in [bpy.data.objects[n] for n in big]:
        o.location = R(10000, 0, 0)
    cols = 8
    for i, o in enumerate(small):
        cx, cz = (i % cols) * 14, (i // cols) * 16
        o.location = R(cx, o.dimensions.z / 2, cz)
    shot("11_kit_small", (49, 46, 110), (49, 2, 30), 32)
