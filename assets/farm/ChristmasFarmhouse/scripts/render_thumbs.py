"""UI thumbnails per farmhouse level (sky backdrop, no labels), same style as the factory cards.
Run: blender -b HappyPigFarm_ChristmasFarmhouse.blend -P render_thumbs.py -- <out_dir> 852 400
Does not save the .blend."""
import bpy, sys, os, json, math
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
out, w, h = a[0], int(a[1]), int(a[2])
# optional 4th arg "cutout": transparent film, no ground, wider margin (for scripts/compose_cards.py)
CUTOUT = len(a) > 3 and a[3] == "cutout"
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
vl = bpy.context.view_layer
sc.render.resolution_x, sc.render.resolution_y = w, h
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.film_transparent = CUTOUT
sc.eevee.taa_render_samples = 96 if CUTOUT else 64
if CUTOUT:
    sc.render.image_settings.color_mode = "RGBA"
    for ob in bpy.data.objects:
        if ob.name.startswith("RENDER_Ground"):
            ob.hide_render = True

# sky backdrop seen only by camera rays (lighting unchanged)
nt = sc.world.node_tree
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
nt.links.new(lit, mix.inputs[1])
nt.links.new(bg.outputs[0], mix.inputs[2])
nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
nt.links.new(mix.outputs[0], outn.inputs["Surface"])


def lc(name, node=None):
    node = node or vl.layer_collection
    for ch in node.children:
        if ch.name == name:
            return ch
        r = lc(name, ch)
        if r:
            return r


LEVEL_C = {lv: f"1{lv - 1}_Farmhouse_LV0{lv}" for lv in range(1, 6)}
for n in ["20_Upgrade_LV01_LV02", "21_Upgrade_LV02_LV03", "22_Upgrade_LV03_LV04", "23_Upgrade_LV04_LV05",
          "30_Idle_Animations", "03_Footprint_Guide", "40_Collision", "01_Shared_Modules", "02_Materials", "00_Reference", "50_Export"]:
    c = lc(n)
    if c:
        c.exclude = True
cam = sc.camera
cam.data.lens = 40
aspect = w / h
res = []
for lv in range(1, 6):
    for l2, n in LEVEL_C.items():
        lc(n).exclude = (l2 != lv)
        lc(n).hide_viewport = False
    vl.update()
    pts = []
    for ob in bpy.data.collections[LEVEL_C[lv]].objects:
        if ob.type == "MESH":
            pts += [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)])
    mx = Vector([max(p[i] for p in pts) for i in range(3)])
    center = (mn + mx) / 2
    center.z = mn.z + (mx.z - mn.z) * 0.45
    radius = (mx - mn).length / 2
    d = Vector((0.40, -1.0, 0.22)).normalized()
    fov_h = 2 * math.atan(cam.data.sensor_width / 2 / cam.data.lens)
    fov_v = 2 * math.atan(math.tan(fov_h / 2) / aspect)
    span_h = (abs(mx.x - mn.x) * 0.92 + abs(mx.y - mn.y) * 0.38) * 0.6
    span_v = (mx.z - mn.z) * 0.62 + 0.3
    dist = max(span_h / math.tan(fov_h / 2), span_v / math.tan(fov_v / 2), radius * 1.0)
    if CUTOUT:
        dist *= 1.18
    cam.location = center + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    p = os.path.join(out, f"FarmThumb_LV0{lv}.png")
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    res.append(p)
print("@@JSON@@" + json.dumps(res))
