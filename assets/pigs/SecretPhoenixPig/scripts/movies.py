from pathlib import Path
import bpy as B, sys
D=Path(B.data.filepath).parent
W=Path(__file__).resolve().parent
exec((W/'stage.py').read_text(encoding='utf-8-sig'))
for index in sys.argv[sys.argv.index('--')+1:]:
    name='Transform_To_0'+index
    sc=B.data.scenes[name]
    B.context.window.scene=sc
    gpu()
    sc.render.use_persistent_data=True
    sc.cycles.samples=6
    sc.cycles.max_bounces=2
    sc.render.resolution_x=sc.render.resolution_y=720
    sc.render.image_settings.media_type='VIDEO'
    sc.render.image_settings.file_format='FFMPEG'
    sc.render.ffmpeg.format='MPEG4'
    sc.render.ffmpeg.codec='H264'
    sc.render.ffmpeg.constant_rate_factor='HIGH'
    sc.render.filepath=str(D/'Preview'/(name+'.mp4'))
    sc.frame_start=1
    sc.frame_end=72
    assert B.ops.render.render(animation=True,scene=name)=={'FINISHED'}
    print('ENCODED',name,flush=True)
