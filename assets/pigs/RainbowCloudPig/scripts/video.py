import os
import bpy as B
from pathlib import Path
D=Path(os.environ['NIMBUS_OUT']).resolve()
s=B.context.scene
s.render.resolution_x=s.render.resolution_y=832
s.render.resolution_percentage=100;s.render.fps=24;s.frame_start=1;s.frame_end=48
s.view_settings.view_transform='Standard'
s.render.image_settings.media_type='VIDEO';s.render.image_settings.file_format='FFMPEG'
s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264';s.render.ffmpeg.constant_rate_factor='HIGH'
s.render.filepath=str(D/'Preview'/'Rainbow_Hop.mp4')
ed=s.sequence_editor_create()
for f in range(1,49):
 p=D/'Frames'/('Hop_%04d.png'%f)
 assert p.stat().st_size>1000
 strip=ed.strips.new_image(name=p.stem,filepath=str(p),channel=1,frame_start=f)
 strip.frame_final_duration=1
assert B.ops.render.render(animation=True)=={'FINISHED'}
