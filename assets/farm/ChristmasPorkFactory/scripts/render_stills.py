"""Render level previews. Args after --: out_dir width height [frames...]"""
import bpy, sys, os, json
a = sys.argv[sys.argv.index("--") + 1:]
out, w, h = a[0], int(a[1]), int(a[2])
frames = [int(x) for x in a[3:]] or [1, 280, 580, 880, 1180]
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = w, h
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
try:
    sc.eevee.shadow_pool_size = "1024"
except Exception as e:
    print("pool", e)
names = {1: "LV01", 280: "LV02", 580: "LV03", 880: "LV04", 1180: "LV05"}
os.makedirs(out, exist_ok=True)
res = []
for f in frames:
    sc.frame_set(f)
    p = os.path.join(out, f"Preview_{names.get(f, 'F%04d' % f)}.png")
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    res.append(p)
print("@@JSON@@" + json.dumps(res))
