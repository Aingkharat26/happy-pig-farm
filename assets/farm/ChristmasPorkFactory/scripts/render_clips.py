"""Render the four upgrade clips to MP4 (H.264, 60 fps). Args after --: out_dir width height samples"""
import bpy, sys, os, json
a = sys.argv[sys.argv.index("--") + 1:]
out, w, h, spp = a[0], int(a[1]), int(a[2]), int(a[3])
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = w, h
sc.render.resolution_percentage = 100
sc.eevee.taa_render_samples = spp
sc.render.fps = 60
sc.render.image_settings.media_type = "VIDEO"
sc.render.image_settings.file_format = "FFMPEG"
try:
    sc.eevee.shadow_pool_size = "1024"
except Exception as e:
    print("pool", e)
sc.render.ffmpeg.format = "MPEG4"
sc.render.ffmpeg.codec = "H264"
sc.render.ffmpeg.constant_rate_factor = "HIGH"
sc.render.ffmpeg.ffmpeg_preset = "GOOD"
os.makedirs(out, exist_ok=True)
res = []
for k in range(1, 5):
    act = bpy.data.actions[f"Upgrade_LV0{k}_to_LV0{k + 1}"]
    sc.frame_start, sc.frame_end = int(act.frame_start), int(act.frame_end)
    p = os.path.join(out, f"{act.name}.mp4")
    sc.render.filepath = p
    bpy.ops.render.render(animation=True)
    res.append(p)
    print("CLIP_DONE", p, flush=True)
print("@@JSON@@" + json.dumps(res))
