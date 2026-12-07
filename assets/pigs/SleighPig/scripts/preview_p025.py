"""Render clip frames (EEVEE) with the runtime's form/ring visibility rules, for review sheets and video.
Usage: run_in_blender.py --blend P025.blend preview_p025.py -- --clip Full_Transform_Loop --step 4 --res 480x360 --out renders/seq_full
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

PROJ = r"D:\ModelPigHappyPigFarm\P025_SleighPig"


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    o = {"clip": "Full_Transform_Loop", "step": 4, "res": (480, 360), "out": None, "az": -58, "el": 14, "dist": 7.6,
         "tgt": (0, 0.15, 1.0), "engine": "EEVEE"}
    for i in range(0, len(a) - 1, 2):
        k, v = a[i][2:], a[i + 1]
        if k == "res":
            o["res"] = tuple(int(x) for x in v.split("x"))
        elif k in ("step",):
            o[k] = int(v)
        elif k in ("az", "el", "dist"):
            o[k] = float(v)
        elif k == "tgt":
            o["tgt"] = tuple(float(x) for x in v.split(","))
        else:
            o[k] = v
    return o


def visibility(clip, f):
    meta = json.load(open(os.path.join(PROJ, "P025_Clips.json")))["clips"][clip]
    t = f / 30.0
    sleigh = meta["start_form"] == "Sleigh"
    rings = False
    for name, mt in meta["markers"]:
        if mt > t + 1e-6:
            continue
        if name == "SwapToSleigh":
            sleigh = True
        elif name == "SwapToPig":
            sleigh = False
        elif name in ("TransformStart", "TransformBack"):
            rings = True
        elif name in ("TransformEnd", "FlightStart") and mt <= t - 1e-6:
            rings = False
    return sleigh, rings


def setup(o):
    sc = bpy.context.scene
    try:
        sc.render.engine = "BLENDER_EEVEE_NEXT" if o["engine"] == "EEVEE" else "CYCLES"
    except TypeError:
        sc.render.engine = "BLENDER_EEVEE"
    if sc.render.engine == "CYCLES":
        sc.cycles.samples = 24
        sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = o["res"]
    sc.render.resolution_percentage = 100
    try:
        sc.view_settings.view_transform = "AgX"
    except TypeError:
        pass
    if not sc.world:
        sc.world = bpy.data.worlds.new("P025_World")
    sc.world.use_nodes = True
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.03, 0.06, 0.12, 1.0)
    bg.inputs["Strength"].default_value = 1.2
    for ob in bpy.data.objects:
        if ob.type in ("CAMERA", "LIGHT"):
            ob.hide_render = True

    def area(name, loc, energy, size, color):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy, ld.size, ld.color = energy, size, color
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector((0, 0, 1.0)) - lo.location).to_track_quat("-Z", "Y").to_euler()
    area("_K", (-4, -5, 4.5), 800, 4, (1, 0.95, 0.9))
    area("_F", (5, -3, 2.5), 320, 4, (0.8, 0.88, 1))
    area("_R", (1, 5, 3.5), 600, 3, (1, 0.85, 0.65))
    me = bpy.data.meshes.new("_Floor")
    s = 16
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    fl = bpy.data.objects.new("_Floor", me)
    sc.collection.objects.link(fl)
    fm = bpy.data.materials.new("_FloorMat")
    b = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.75, 0.82, 0.92, 1)
    me.materials.append(fm)
    cd = bpy.data.cameras.new("_Cam")
    cd.lens = 50
    cam = bpy.data.objects.new("_Cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    az, el = math.radians(o["az"]), math.radians(o["el"])
    tgt = Vector(o["tgt"])
    cam.location = tgt + Vector((o["dist"] * math.cos(el) * math.sin(az), -o["dist"] * math.cos(el) * math.cos(az), o["dist"] * math.sin(el)))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()


def run():
    o = args()
    setup(o)
    sc = bpy.context.scene
    rig = bpy.data.objects["P025_Rig"]
    act = bpy.data.actions[o["clip"]]
    rig.animation_data_create()
    for tr in rig.animation_data.nla_tracks:
        tr.mute = True
    rig.animation_data.action = act
    rig.animation_data.action_slot = act.slots[0]
    sleigh, rings = bpy.data.objects["P025_SleighForm"], bpy.data.objects["P025_FX_Rings"]
    out = o["out"] or os.path.join(PROJ, "renders", "seq_" + o["clip"])
    if not os.path.isabs(out):
        out = os.path.join(PROJ, out)
    os.makedirs(out, exist_ok=True)
    last = int(act.frame_range[1])
    files = []
    for f in range(0, last + 1, o["step"]):
        sv, rv = visibility(o["clip"], f)
        sleigh.hide_render = not sv
        rings.hide_render = not rv
        sc.frame_set(f)
        p = os.path.join(out, f"f{f:03d}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        files.append(p)
    return {"ok": True, "n": len(files), "dir": out, "engine": sc.render.engine}


if __name__ == "__main__":
    print("@@JSON@@" + json.dumps(run()))
