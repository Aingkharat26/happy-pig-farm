"""Render P024 presentation shots (Cycles). Usage: run_in_blender.py --blend P024.blend render_p024.py -- --tag hero --samples 64"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

PROJ = r"D:\ModelPigHappyPigFarm\P024_AuroraFrostPig"
REN = os.path.join(PROJ, "renders")
os.makedirs(REN, exist_ok=True)

SHOTS = {
    "Hero":      dict(az=-38, el=16, dist=5.6, tgt=(0, -0.25, 1.15), res=(1280, 960)),
    "Front":     dict(az=0,   el=8,  dist=5.4, tgt=(0, -0.30, 1.20), res=(960, 960)),
    "Side":      dict(az=-90, el=6,  dist=6.0, tgt=(0, -0.20, 1.15), res=(1280, 960)),
    "Back":      dict(az=-150, el=20, dist=5.6, tgt=(0, 0.10, 1.15), res=(1280, 960)),
    "FaceClose": dict(az=-25, el=10, dist=2.9, tgt=(0, -1.20, 1.45), res=(960, 960)),
}


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = {"shots": list(SHOTS), "samples": 64, "prefix": "P024"}
    i = 0
    while i < len(a):
        if a[i] == "--shots":
            out["shots"] = a[i + 1].split(","); i += 2
        elif a[i] == "--samples":
            out["samples"] = int(a[i + 1]); i += 2
        elif a[i] == "--prefix":
            out["prefix"] = a[i + 1]; i += 2
        else:
            i += 1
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
        sc.world = bpy.data.worlds.new("P024_World")
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.020, 0.032, 0.060, 1.0)
    bg.inputs["Strength"].default_value = 1.0

    # presentation floor (not exported)
    me = bpy.data.meshes.new("_Studio_Floor")
    s = 12
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    fl = bpy.data.objects.new("_Studio_Floor", me)
    sc.collection.objects.link(fl)
    fm = bpy.data.materials.new("_Studio_FloorMat")
    b = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.05, 0.08, 0.14, 1)
    b.inputs["Roughness"].default_value = 0.55
    me.materials.append(fm)

    def area(name, loc, energy, size, color, tgt=(0, -0.2, 1.1)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy, ld.size, ld.color = energy, size, color
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()
    area("_Studio_Key", (-3.6, -4.2, 4.0), 650, 3.4, (1.0, 0.95, 0.90))
    area("_Studio_Fill", (4.2, -2.8, 2.2), 260, 4.0, (0.72, 0.86, 1.0))
    area("_Studio_Rim", (0.8, 4.4, 3.2), 520, 2.8, (0.62, 0.55, 1.0))
    area("_Studio_Rim2", (-3.0, 3.0, 1.6), 260, 2.0, (0.45, 1.0, 0.85))

    cd = bpy.data.cameras.new("_Studio_Cam")
    cd.lens = 50
    cam = bpy.data.objects.new("_Studio_Cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def run():
    a = args()
    cam = setup(a["samples"])
    sc = bpy.context.scene
    out = []
    for name in a["shots"]:
        s = SHOTS[name]
        az, el = math.radians(s["az"]), math.radians(s["el"])
        tgt = Vector(s["tgt"])
        eye = tgt + Vector((s["dist"] * math.cos(el) * math.sin(az), -s["dist"] * math.cos(el) * math.cos(az), s["dist"] * math.sin(el)))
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
