import bpy as B,sys
from pathlib import Path
from mathutils import Vector as V
W=Path(__file__).resolve().parent
exec((W/'stage.py').read_text(encoding='utf-8-sig'))
test='draft' in sys.argv
D=W if test else Path(B.data.filepath).parent/'Preview'
def check(scene,prefix):
    global sc
    sc=B.data.scenes[scene]
    B.context.window.scene=sc
    sc.frame_set(10)
    rig=next(o for o in sc.objects if o.type=='ARMATURE')
    for o in sc.objects:
        if o.type=='MESH' and o.parent!=rig:o.hide_render=True
    sc.render.use_compositing=False
    sc.render.engine='BLENDER_WORKBENCH'
    sh=sc.display.shading
    sh.light='STUDIO'
    sh.color_type='SINGLE'
    sh.single_color=(.627,.632,.65)
    sh.studio_light='paint.sl'
    sh.show_cavity=True
    sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.453
    sh.curvature_valley_factor=1.93
    sh.cavity_ridge_factor=1.128
    sh.cavity_valley_factor=1.766
    sc.display.matcap_ssao_distance=.264
    sc.display.matcap_ssao_samples=24
    sc.display.render_aa='16'
    sc.world.color=(.065,.065,.065)
    sc.view_settings.view_transform='Standard'
    cam=sc.camera
    cam.data.type='PERSP'
    target=V((-.26569,.55256,3.369))
    direction=V((.52917,.632427,.565698)).normalized()
    cam.location=target+20.369*direction
    point(cam,target)
    cam.data.lens=55.5
    render(D/(prefix+'RearSolid.png'),10,780 if test else 1920,1)
    if prefix:return
    cam.data.type='ORTHO'
    target=V((0,.556,4.461))
    cam.location=target+V((-4.68,12.12,9.312))
    point(cam,target)
    cam.data.ortho_scale=6.84
    render(D/'WingTailDetail.png',10,738 if test else 1680,1)
    target=V((0,.07,3.788))
    cam.location=target+V((.04,11,3.76))
    point(cam,target)
    cam.data.ortho_scale=12.83
    render(D/'FullBack.png',10,678 if test else 1380,1)
check('Phoenix_03','')
if not test:check('BEFORE • Smooth nape','Before')
