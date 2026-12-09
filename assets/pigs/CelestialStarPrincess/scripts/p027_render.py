"""P027 renders.  blender -b P027_CelestialStarPrincess.blend -P p027_render.py -- [options]

--shots beauty,front,side,back,q34,tiara,collar,beauty_far   (default all stills)
--engine CYCLES|EEVEE   --samples N   --scale 100   --out <dir>   --video (idle/aura loop mp4)
--prefix name_   (file prefix)
"""
import os
import sys
import math
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


SHOTS = arg("--shots", "beauty,front,side,back,q34,tiara,collar").split(",")
ENGINE = arg("--engine", "CYCLES")
SAMPLES = int(arg("--samples", "160"))
SCALE = int(arg("--scale", "100"))
OUT = os.path.abspath(arg("--out", os.path.join(ROOT, "renders")))
PREFIX = arg("--prefix", "P027_")
VIDEO = "--video" in argv
os.makedirs(OUT, exist_ok=True)
scn = bpy.context.scene
vl = scn.view_layers[0]

# camera presets: (location, target, lens, ortho_scale or None, vfx on?)
TGT = Vector((0, -0.05, 0.62))
CAMS = {
    "beauty": ((-2.75, -3.85, 1.65), (0.05, -0.05, 0.78), 45, None, True),
    "beauty_far": ((-3.2, -4.4, 1.9), (0.0, 0.0, 0.62), 45, None, True),
    "front": ((0, -6, 0.62), (0, 0, 0.62), 0, 1.45, False),
    "side": ((6, 0, 0.62), (0, 0, 0.62), 0, 1.45, False),
    "back": ((0, 6, 0.62), (0, 0, 0.62), 0, 1.45, False),
    "q34": ((-3.2, -3.9, 1.6), (0, -0.05, 0.58), 0, 1.6, False),
    "tiara": ((-0.50, -1.80, 1.42), (0.0, -0.52, 0.98), 70, None, False),
    "collar": ((0.50, -1.95, 0.50), (0.0, -0.40, 0.44), 70, None, False),
}


def vfx(on):
    for c in vl.layer_collection.children["P027_CelestialStarPrincess"].children:
        if c.name == "P027_VFX_Aura":
            c.exclude = not on
    bpy.data.collections["P027_VFX_Aura"].hide_render = not on


def set_cam(name):
    loc, tgt, lens, ortho, fx = CAMS[name]
    cam = bpy.data.objects.get("P027_Cam")
    if cam is None:
        cam = bpy.data.objects.new("P027_Cam", bpy.data.cameras.new("P027_Cam"))
        bpy.data.collections["P027_Stage"].objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_start, cam.data.clip_end = 0.05, 100
    if ortho:
        cam.data.type, cam.data.ortho_scale = "ORTHO", ortho * 16 / 9 * 1.02
    else:
        cam.data.type, cam.data.lens = "PERSP", lens
    scn.camera = cam
    vfx(fx)


def setup_engine():
    scn.render.resolution_percentage = SCALE
    if ENGINE == "CYCLES":
        scn.render.engine = "CYCLES"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dt in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dt
                prefs.get_devices()
                devs = [d for d in prefs.devices if d.type == dt]
                if devs:
                    for d in prefs.devices:
                        d.use = d.type == dt
                    scn.cycles.device = "GPU"
                    break
            except TypeError:
                continue
        scn.cycles.samples = SAMPLES
        scn.cycles.use_denoising = True
        scn.cycles.max_bounces = 8
        scn.cycles.transparent_max_bounces = 24
    else:
        scn.render.engine = "BLENDER_EEVEE"
        ee = scn.eevee
        ee.taa_render_samples = SAMPLES
        for k, v in (("use_raytracing", True), ("use_shadows", True)):
            if hasattr(ee, k):
                setattr(ee, k, v)


def setup_comp():
    ng = bpy.data.node_groups.get("P027_Comp")
    if ng is None:
        ng = bpy.data.node_groups.new("P027_Comp", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")
        gl = ng.nodes.new("CompositorNodeGlare")
        out = ng.nodes.new("NodeGroupOutput")
        for k, v in (("Type", "Bloom"), ("Threshold", 0.9), ("Strength", 0.85), ("Size", 0.6)):
            if k in gl.inputs:
                try:
                    gl.inputs[k].default_value = v
                except Exception as e:
                    print("glare input", k, e)
        if "Type" not in gl.inputs and hasattr(gl, "glare_type"):
            gl.glare_type = "BLOOM"
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs["Image"], out.inputs[0])
    scn.compositing_node_group = ng
    scn.render.use_compositing = True


GAME = "--game" in argv   # preview the baked game meshes instead of the hero pig (use with *_Game.blend)
if GAME:
    root_lc = vl.layer_collection.children["P027_CelestialStarPrincess"]
    for c in root_lc.children:
        if c.name in ("P027_Pig", "P027_Accessories"):
            c.exclude = True
    for c in vl.layer_collection.children:
        if c.name == "P027_Game_VFX":
            c.exclude = True
    _vfx = vfx
    vfx = lambda on: _vfx(False)  # noqa: E731
setup_engine()
setup_comp()
scn.render.image_settings.file_format = "PNG"
written = []
if not VIDEO:
    scn.frame_set(int(arg("--frame", "21")))
    for s in SHOTS:
        set_cam(s)
        scn.render.filepath = os.path.join(OUT, f"{PREFIX}{s}.png")
        bpy.ops.render.render(write_still=True)
        written.append(scn.render.filepath)
else:
    set_cam(arg("--cam", "beauty"))
    scn.frame_start, scn.frame_end = 1, 120
    try:
        scn.render.image_settings.media_type = "VIDEO"
    except Exception:
        pass
    scn.render.image_settings.file_format = "FFMPEG"
    scn.render.ffmpeg.format = "MPEG4"
    scn.render.ffmpeg.codec = "H264"
    scn.render.ffmpeg.constant_rate_factor = "HIGH"
    scn.render.filepath = os.path.join(OUT, f"{PREFIX}idle_aura_loop_")
    print("video settings", scn.render.image_settings.file_format, scn.frame_start, scn.frame_end,
          scn.render.resolution_x * SCALE // 100, scn.render.resolution_y * SCALE // 100)
    bpy.ops.render.render(animation=True)
    written.append(scn.render.frame_path(frame=scn.frame_start))
print("P027_RENDER_OK", written)
