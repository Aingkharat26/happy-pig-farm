"""Render P025 shots (Cycles, headless).
Usage: run_in_blender.py --blend P025.blend render_p025.py -- --shots Hero,Front --samples 48 --prefix WIP --hide P025_SleighForm,P025_FX_Rings --action Sleigh_Fly --frame 10
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

PROJ = r"D:\ModelPigHappyPigFarm\P025_SleighPig"
REN = os.path.join(PROJ, "renders")
os.makedirs(REN, exist_ok=True)

SHOTS = {
    "Hero":      dict(az=-40, el=18, dist=6.4, tgt=(0, 0.05, 0.85), res=(1280, 960)),
    "Front":     dict(az=0,   el=8,  dist=6.0, tgt=(0, 0.0, 0.85), res=(960, 960)),
    "Side":      dict(az=-90, el=6,  dist=6.6, tgt=(0, 0.1, 0.80), res=(1280, 960)),
    "Back":      dict(az=-150, el=22, dist=6.4, tgt=(0, 0.2, 0.85), res=(1280, 960)),
    "FaceClose": dict(az=-25, el=10, dist=3.0, tgt=(0, -0.55, 1.15), res=(960, 960)),
    "GifSide":   dict(az=-72, el=12, dist=6.4, tgt=(0, 0.1, 0.85), res=(1280, 960)),
}


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = {"shots": list(SHOTS), "samples": 48, "prefix": "P025", "hide": [], "action": None, "frame": 1, "tz": 0.0, "dz": 0.0}
    i = 0
    while i < len(a):
        k = a[i]
        if k == "--shots":
            out["shots"] = a[i + 1].split(",")
        elif k == "--samples":
            out["samples"] = int(a[i + 1])
        elif k == "--prefix":
            out["prefix"] = a[i + 1]
        elif k == "--hide":
            out["hide"] = [x for x in a[i + 1].split(",") if x]
        elif k == "--action":
            out["action"] = a[i + 1]
        elif k in ("--tz", "--dz"):
            out[k[2:]] = float(a[i + 1])
        elif k == "--frame":
            out["frame"] = int(a[i + 1])
        else:
            i += 1
            continue
        i += 2
    return out


def setup(samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons.get("cycles")
    if prefs:
        cp = prefs.preferences
        for dt in ("OPTIX", "CUDA", "HIP"):
            try:
                cp.compute_device_type = dt
                cp.get_devices()
                if any(d.type != "CPU" for d in cp.devices):
                    for d in cp.devices:
                        d.use = True
                    sc.cycles.device = "GPU"
                    break
            except Exception:
                pass
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    if not sc.world:
        sc.world = bpy.data.worlds.new("P025_World")
    sc.world.use_nodes = True
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.020, 0.040, 0.075, 1.0)
    bg.inputs["Strength"].default_value = 1.0

    me = bpy.data.meshes.new("_Studio_Floor")
    s = 14
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    fl = bpy.data.objects.new("_Studio_Floor", me)
    sc.collection.objects.link(fl)
    fm = bpy.data.materials.new("_Studio_FloorMat")
    b = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.70, 0.78, 0.88, 1)
    b.inputs["Roughness"].default_value = 0.6
    me.materials.append(fm)

    def area(name, loc, energy, size, color, tgt=(0, 0, 0.9)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy, ld.size, ld.color = energy, size, color
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()
    area("_Studio_Key", (-3.8, -4.6, 4.2), 700, 3.6, (1.0, 0.95, 0.90))
    area("_Studio_Fill", (4.4, -3.0, 2.4), 280, 4.0, (0.80, 0.88, 1.0))
    area("_Studio_Rim", (0.8, 4.8, 3.4), 520, 3.0, (1.0, 0.85, 0.65))
    area("_Studio_Rim2", (-3.2, 3.2, 1.8), 260, 2.0, (0.45, 0.85, 1.0))

    cd = bpy.data.cameras.new("_Studio_Cam")
    cd.lens = 50
    cam = bpy.data.objects.new("_Studio_Cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    for o in bpy.data.objects:
        if o.type in ("CAMERA", "LIGHT") and not o.name.startswith("_Studio"):
            o.hide_render = True
    return cam


def run():
    a = args()
    cam = setup(a["samples"])
    sc = bpy.context.scene
    for n in a["hide"]:
        o = bpy.data.objects.get(n)
        if o:
            o.hide_render = True
    rig = bpy.data.objects.get("P025_Rig")
    if a["action"] and rig:
        act = bpy.data.actions.get(a["action"])
        if act:
            rig.animation_data_create()
            rig.animation_data.action = act
            if act.slots:
                rig.animation_data.action_slot = act.slots[0]
    sc.frame_set(a["frame"])
    out = []
    for name in a["shots"]:
        s = SHOTS[name]
        az, el = math.radians(s["az"]), math.radians(s["el"])
        tgt = Vector(s["tgt"]) + Vector((0, 0, a["tz"]))
        dist = s["dist"] + a["dz"]
        eye = tgt + Vector((dist * math.cos(el) * math.sin(az), -dist * math.cos(el) * math.cos(az), dist * math.sin(el)))
        cam.location = eye
        cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
        sc.render.resolution_x, sc.render.resolution_y = s["res"]
        p = os.path.join(REN, f"{a['prefix']}_{name}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        out.append(p)
    return {"ok": True, "renders": out, "device": sc.cycles.device}


if __name__ == "__main__":
    print("@@JSON@@" + json.dumps(run()))
