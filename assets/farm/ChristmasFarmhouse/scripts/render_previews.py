"""Render one preview per level + a comparison sheet (3 top / 2 bottom, like the reference).
Run: blender -b HappyPigFarm_ChristmasFarmhouse.blend -P render_previews.py -- <out_dir> [res_x res_y samples] [levels]
Does not save the .blend. Labels exist only in the render (temporary text objects), never in the building geometry.
"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]
RX = int(a[1]) if len(a) > 1 else 1200
RY = int(a[2]) if len(a) > 2 else 1000
SAMPLES = int(a[3]) if len(a) > 3 else 48
LEVELS = [int(x) for x in a[4].split(",")] if len(a) > 4 else [1, 2, 3, 4, 5]
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
vl = bpy.context.view_layer
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.resolution_percentage = 100
sc.eevee.taa_render_samples = SAMPLES
sc.render.image_settings.file_format = "PNG"
sc.render.film_transparent = False


def lc(name, node=None):
    node = node or vl.layer_collection
    for ch in node.children:
        if ch.name == name:
            return ch
        r = lc(name, ch)
        if r:
            return r


LEVEL_C = {lv: f"1{lv - 1}_Farmhouse_LV0{lv}" for lv in range(1, 6)}
OTHER = ["20_Upgrade_LV01_LV02", "21_Upgrade_LV02_LV03", "22_Upgrade_LV03_LV04", "23_Upgrade_LV04_LV05",
         "30_Idle_Animations", "03_Footprint_Guide", "40_Collision", "01_Shared_Modules", "02_Materials", "00_Reference", "50_Export"]
cam = sc.camera
DIR = (Vector((5.2, -15.5, 7.4)) - Vector((0.0, 0.3, 2.2))).normalized()
lbl_mat = bpy.data.materials.new("TMP_Label")
bsdf = next(n for n in lbl_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bsdf.inputs["Base Color"].default_value = (0.55, 0.05, 0.06, 1)
bsdf.inputs["Emission Color"].default_value = (0.55, 0.05, 0.06, 1)
bsdf.inputs["Emission Strength"].default_value = 0.6
files = {}
for lv in LEVELS:
    for n in OTHER:
        c = lc(n)
        if c:
            c.exclude = True
    for l2, n in LEVEL_C.items():
        lc(n).exclude = (l2 != lv)
        lc(n).hide_viewport = False
    vl.update()
    obs = [o for o in bpy.data.collections[LEVEL_C[lv]].objects if o.type == "MESH"]
    mn = Vector((1e9,) * 3)
    mx = -mn
    for o in obs:
        for v in o.bound_box:
            w = o.matrix_world @ Vector(v)
            mn = Vector(map(min, mn, w))
            mx = Vector(map(max, mx, w))
    top = mx.copy()
    top.z += 1.0  # leave room for the render-only label
    c = (mn + top) / 2
    r = (top - mn).length / 2
    cam.data.lens = 50
    fov = 2 * math.atan(cam.data.sensor_width / (2 * cam.data.lens))
    if RY > RX:
        fov = fov * RX / RY
    d = r / math.sin(fov / 2) * 0.92
    tgt = c + Vector((0, 0, -0.15))
    cam.location = tgt + DIR * d
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    # temporary label (render only)
    cu = bpy.data.curves.new(f"TMP_LV{lv}", "FONT")
    cu.body = f"LV.{lv}"
    cu.align_x = "CENTER"
    cu.size = 0.45 + 0.08 * lv
    cu.extrude = 0.02
    lab = bpy.data.objects.new(f"TMP_Label_LV{lv}", cu)
    lab.data.materials.append(lbl_mat)
    sc.collection.objects.link(lab)
    lab.location = Vector((c.x, mx.y + 0.2, mx.z + 0.45 + 0.05 * lv))
    lab.rotation_euler = (tgt - cam.location).to_track_quat("Z", "Y").to_euler()
    lab.rotation_euler = cam.rotation_euler
    p = os.path.join(OUT, f"Preview_LV0{lv}.png")
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    files[lv] = p
    bpy.data.objects.remove(lab)

# comparison sheet: 3 on top, 2 below (cream background)
if len(files) == 5:
    W, H = RX * 3, RY * 2
    canvas = np.ones((H, W, 4), dtype=np.float32)
    canvas[..., 0], canvas[..., 1], canvas[..., 2] = 0.99, 0.95, 0.89
    slots = {1: (0, 0), 2: (RX, 0), 3: (2 * RX, 0), 4: (RX // 2, RY), 5: (RX // 2 + RX, RY)}
    for lv, (x0, y0) in slots.items():
        img = bpy.data.images.load(files[lv])
        px = np.array(img.pixels[:], dtype=np.float32).reshape(RY, RX, 4)
        # blender pixel rows start at the bottom
        yb = H - y0 - RY
        canvas[yb:yb + RY, x0:x0 + RX, :] = px
        bpy.data.images.remove(img)
    out = bpy.data.images.new("Comparison", W, H, alpha=True)
    out.pixels[:] = canvas.ravel()
    out.filepath_raw = os.path.join(OUT, "Comparison_LV1-LV5.png")
    out.file_format = "PNG"
    out.save()
print("@@JSON@@" + str(files))
