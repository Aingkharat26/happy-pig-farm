"""Preview renders (EEVEE, vertex colours) of the plaza assets -> renders/blender/*.png
args: -- <shot> ...  shots: tree, tree_close, ring, props, all"""
import os, sys, math, json
import bpy
from mathutils import Vector

ROOT = r"D:/ModelPigHappyPigFarm/PlazaTransform"
OUT = os.path.join(ROOT, "renders", "blender")
os.makedirs(OUT, exist_ok=True)
scn = bpy.data.scenes["PlazaTransform"]
bpy.context.window_manager.windows[0].scene = scn
shots = sys.argv[1:] or ["all"]

for o in [o for o in scn.objects if o.get("plaza_preview")]:
    bpy.data.objects.remove(o)


def mk(name, data):
    o = bpy.data.objects.new(name, data)
    o["plaza_preview"] = 1
    scn.collection.objects.link(o)
    return o


# ground + lights + camera (preview only, never exported)
import bmesh
gm = bpy.data.meshes.get("_pv_ground") or bpy.data.meshes.new("_pv_ground")
bm = bmesh.new()
bmesh.ops.create_circle(bm, cap_ends=True, segments=64, radius=34)
bm.to_mesh(gm)
bm.free()
g = mk("_pv_ground", gm)
gmat = bpy.data.materials.get("_pv_stone") or bpy.data.materials.new("_pv_stone")
b = next(n for n in gmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
b.inputs["Base Color"].default_value = (0.62, 0.52, 0.38, 1)
b.inputs["Roughness"].default_value = 0.8
if not gm.materials:
    gm.materials.append(gmat)
g.location.z = -0.01
sun = mk("_pv_sun", bpy.data.lights.get("_pv_sun") or bpy.data.lights.new("_pv_sun", "SUN"))
sun.data.energy = 3.2
sun.data.angle = math.radians(8)
sun.rotation_euler = (math.radians(50), 0, math.radians(35))
fill = mk("_pv_fill", bpy.data.lights.get("_pv_fill") or bpy.data.lights.new("_pv_fill", "SUN"))
fill.data.energy = 0.8
fill.rotation_euler = (math.radians(60), 0, math.radians(215))
cam = mk("_pv_cam", bpy.data.cameras.get("_pv_cam") or bpy.data.cameras.new("_pv_cam"))
scn.camera = cam
w = scn.world or bpy.data.worlds.new("_pv_world")
scn.world = w
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (0.55, 0.68, 0.85, 1)
bg.inputs["Strength"].default_value = 0.9
try:
    scn.render.engine = "BLENDER_EEVEE"
except TypeError:
    pass
scn.render.resolution_x, scn.render.resolution_y = 1280, 1280
scn.render.film_transparent = False
scn.view_settings.view_transform = "Standard"
# bulbs and star glow in the preview
for o in scn.objects:
    if o.name.startswith("LightBulb") or o.name.startswith("StarTopper") or o.name == "BenchGarland_Lights":
        o.data.materials.clear()
        em = bpy.data.materials.get("_pv_glow_" + o.name) or bpy.data.materials.new("_pv_glow_" + o.name)
        bb = next(n for n in em.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        col = {"LightBulb_Red": (1, 0.15, 0.15), "LightBulb_Green": (0.2, 1, 0.3), "LightBulb_Blue": (0.25, 0.5, 1),
               "StarTopper": (1, 0.75, 0.2)}.get(o.name, (1, 0.8, 0.45))
        bb.inputs["Base Color"].default_value = (*col, 1)
        bb.inputs["Emission Color"].default_value = (*col, 1)
        bb.inputs["Emission Strength"].default_value = 4.0
        o.data.materials.append(em)

COLL = {c.name: c for c in scn.collection.children}


def show(groups):
    for n, c in COLL.items():
        c.hide_render = n not in groups


def look(loc, target, lens=40):
    cam.location = Vector(loc)
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens


def shoot(name):
    scn.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    return scn.render.filepath


done = []
if "tree" in shots or "all" in shots:
    show(["ChristmasTreeModel", "EventProps", "TrapdoorRing"])
    look((30, -52, 22), (0, 0, 12), 38)
    done.append(shoot("01_Tree_Props"))
if "tree_close" in shots or "all" in shots:
    show(["ChristmasTreeModel"])
    look((10, -20, 17), (0, 0, 15), 40)
    done.append(shoot("02_Tree_Close"))
if "ring" in shots or "all" in shots:
    show(["TrapdoorRing"])
    look((12, -16, 14), (0, 0, 0), 40)
    done.append(shoot("03_TrapdoorRing"))
if "props" in shots or "all" in shots:
    show(["EventProps"])
    look((0, -48, 40), (0, 0, 0), 32)
    done.append(shoot("04_EventProps"))
for c in COLL.values():
    c.hide_render = False
for o in [o for o in scn.objects if o.get("plaza_preview")]:
    o.hide_render = True
print(json.dumps(done))
