import bpy as B,sys
from mathutils import Vector as V
from pathlib import Path
D=Path(B.data.filepath).parent
W=Path(__file__).resolve().parent
exec((W/'stage.py').read_text(encoding='utf-8-sig'))
opts=sys.argv[sys.argv.index('--')+1:]
proof='draft' in opts
def aim(cam,center,dir,span):
    cam.location=V(center)+V(dir)
    point(cam,center)
    cam.data.ortho_scale=span

def turn(name,filename):
    global sc
    sc=B.data.scenes[name]
    B.context.window.scene=sc
    gpu()
    rig=next(o for o in sc.objects if o.type=='ARMATURE')
    for ob in sc.objects:
        if ob.type=='MESH' and ob.parent!=rig:ob.hide_render=True
        if ob.type=='LIGHT':
            if ob.data.type=='AREA':
                ob.data.energy*=.71
                ob.data.color=(1,.904,.815)
                ob.data.size=5.5
            else:ob.hide_render=True
    for m in B.data.materials:
        if m.node_tree:
            for p in m.node_tree.nodes:
                if p.type=='BSDF_PRINCIPLED':p.inputs['Emission Strength'].default_value=0
    sc.render.use_compositing=False
    bg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=(.106,.095,.103,1)
    bg.inputs[1].default_value=.617
    cam=sc.camera
    aim(cam,(1.03,.436,4.049),(5.77,-12,1.435),12.962)
    render(D/'Preview'/(filename+'.png'),10,832 if proof else 1800,8 if proof else 28)
    if name=='Phoenix_03':
        aim(cam,(-.26,-1.04,5.564),(4.73,-12,1.2),5.096)
        render(D/'Preview'/'Detail.png',10,720 if proof else 1220,9 if proof else 24)
        aim(cam,(-.009,-1.53,6.272),(.49,-13,.132),4.597)
        render(D/'Preview'/'Portrait.png',10,720 if proof else 1440,10 if proof else 32)
        for label,d in [('Front',(0,-15,0)),('Side',(15,0,0))]:
            aim(cam,(0,.609,3.754),d,13.817 if label=='Front' else 10.97)
            render(D/'Preview'/(label+'.png'),10,720 if proof else 1080,8 if proof else 15)
turn('Phoenix_03','Studio')
turn('BEFORE • Smooth nape','BeforeCoat')
turn('CURRENT • backed up','Current')
