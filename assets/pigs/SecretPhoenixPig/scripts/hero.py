import bpy as B
from pathlib import Path
from mathutils import Vector as V
D=Path(B.data.filepath).parent
W=Path(__file__).resolve().parent
exec((W/'stage.py').read_text(encoding='utf-8-sig'))
sc=B.data.scenes['Phoenix_03']
B.context.window.scene=sc
gpu()
cam=sc.camera
cam.location=V((.925,.416,3.905))+V((5.77,-12,1.435))
point(cam,(.925,.416,3.905))
cam.data.ortho_scale=14.13
for o in sc.objects:
    if o.type=='LIGHT' and o.name.startswith('Sunset edge'):
        o.data.energy=2425
        o.data.color=(1,.444,.069)
    if o.type=='MESH' and o.name.startswith(('Obsidian','Solar altar','Rune','Inlay')):
        o.hide_render=False
render(D/'Preview'/'Reveal.png',10,1800,28)
