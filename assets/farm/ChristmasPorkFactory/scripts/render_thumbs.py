"""Render UI thumbnails per level (framed on that level, sky backdrop).
Args after --: out_dir width height
Does not save the .blend."""
import bpy, sys, os, json, math
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
out, w, h = a[0], int(a[1]), int(a[2])
# optional 4th arg "cutout": transparent film, no ground, wider margin (for scripts/compose_cards.py)
CUTOUT = len(a) > 3 and a[3] == "cutout"
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = w, h
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.film_transparent = CUTOUT
if CUTOUT:
    sc.render.image_settings.color_mode = "RGBA"
    sc.eevee.taa_render_samples = 96
    # remove (not hide: visibility may be keyframed); the .blend is never saved
    for ob in [o for o in bpy.data.objects if o.name.startswith("RENDER_Ground") or o.name == "Common_SnowPad"]:
        bpy.data.objects.remove(ob)
try:
    sc.eevee.shadow_pool_size = "1024"
except Exception as e:
    print("pool", e)

# ---- sky backdrop seen only by camera rays (lighting unchanged)
world = sc.world
nt = world.node_tree
outn = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
lit = outn.inputs["Surface"].links[0].from_socket
lp = nt.nodes.new("ShaderNodeLightPath")
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
ramp = nt.nodes.new("ShaderNodeValToRGB")
bg = nt.nodes.new("ShaderNodeBackground")
mix = nt.nodes.new("ShaderNodeMixShader")
nt.links.new(tc.outputs["Window"], sep.inputs[0])
nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
ramp.color_ramp.elements[0].position = 0.25
ramp.color_ramp.elements[0].color = (0.62, 0.84, 0.98, 1)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.16, 0.48, 0.88, 1)
nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 1.0
nt.links.new(lit, mix.inputs[1])
nt.links.new(bg.outputs[0], mix.inputs[2])
nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
nt.links.new(mix.outputs[0], outn.inputs["Surface"])

cam = sc.camera
cam.data.lens = 40
frames = {1: 1, 2: 280, 3: 580, 4: 880, 5: 1180}
aspect = w / h
res = []
for lv, f in frames.items():
    sc.frame_set(f)
    pts = []
    for k in range(1, lv + 1):
        for ob in bpy.data.collections[f"Factory_LV0{k}"].all_objects:
            if ob.type != "MESH" or ob.name.startswith("FX_") or ob.hide_render:
                continue
            pts += [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)])
    mx = Vector([max(p[i] for p in pts) for i in range(3)])
    center = (mn + mx) / 2
    center.z = mn.z + (mx.z - mn.z) * 0.42
    radius = (mx - mn).length / 2
    d = Vector((0.40, -1.0, 0.16)).normalized()
    fov_v = 2 * math.atan(cam.data.sensor_width / aspect / 2 / cam.data.lens) if cam.data.sensor_fit != "VERTICAL" else cam.data.angle_y
    fov_h = fov_v * aspect
    fit = min(fov_v, fov_h)
    # wide cards: width usually limits, so fit the horizontal span with a little margin
    span_h = (abs(mx.x - mn.x) * 0.92 + abs(mx.y - mn.y) * 0.38) * 0.6
    span_v = (mx.z - mn.z) * 0.66 + 0.3
    dist = max(span_h / math.tan(fov_h / 2), span_v / math.tan(fov_v / 2), radius * 1.05)
    if CUTOUT:
        dist *= 1.18
    cam.location = center + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    p = os.path.join(out, f"Thumb_LV0{lv}.png")
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    res.append(p)
print("@@JSON@@" + json.dumps(res))

