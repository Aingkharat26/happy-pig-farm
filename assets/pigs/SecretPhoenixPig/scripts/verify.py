import bpy as B
from pathlib import Path
import json,numpy as np,sys
D=Path(B.data.filepath).parent
qa=json.loads((D/'QA.json').read_text())
records={}
source={}
def transforms(s,o,f):
    s.frame_set(f)
    return {b.name:np.asarray(o.matrix_world@b.matrix@b.bone.matrix_local.inverted()@o.matrix_world.inverted()) for b in o.pose.bones}
def pose_end(s,o,a,f):
    o.animation_data.action=a
    o.animation_data.action_slot=a.slots[0]
    return transforms(s,o,f)
for label,entry in qa.items():
    sc=B.data.scenes[label]
    B.context.window.scene=sc
    r=next(o for o in sc.objects if o.type=='ARMATURE')
    records[label]=dict(animations={},skinned=len([o for o in sc.objects if o.parent==r and o.type=='MESH']),bones=len(r.data.bones),materials=len({m.name for o in sc.objects if o.parent==r and o.type=='MESH' for m in o.data.materials}),cameras=len([o for o in sc.objects if o.type=='CAMERA']))
    for file in entry['files']:
        stem=Path(file).stem
        if stem.startswith('Transform_To_'):
            key=stem.replace('_Normal',' • Normal')
        else:key=label+' • '+stem[len(label)+1:]
        action=B.data.actions[key]
        r.animation_data.action=action
        r.animation_data.action_slot=action.slots[0]
        end=int(action.frame_range[1])
        source[file]=[transforms(sc,r,f) for f in range(1,end+1)]
        if stem.startswith('Transform_To_') and 'Normal' not in key:
            loop=B.data.actions[label+' • '+('Hover' if label=='Phoenix_03' else 'Idle')]
            loopstart=pose_end(sc,r,loop,1)
            loopprev=pose_end(sc,r,loop,int(loop.frame_range[1])-1)
            diff=max(float(np.max(abs(v-source[file][-1][k]))) for k,v in loopstart.items())
            speed=max(float(np.max(abs(v-source[file][-2][k]))) for k,v in loopprev.items())
            records[label]['join']={'pose':diff,'lastStep':speed}
        records[label]['animations'][file]=end
    if label=='Phoenix_03':
        old=next(o for o in B.data.scenes['CURRENT • backed up'].objects if o.type=='ARMATURE')
        records[label]['originalBoneDeviation']=max(float(np.max(abs(np.asarray(b.matrix_local)-np.asarray(old.data.bones[b.name].matrix_local)))) for b in r.data.bones)
for i in range(1,4):
    s=B.data.scenes['Transform_To_%02d'%i]
    B.context.window.scene=s
    counts=[]
    for f in [28,29,35,40]:
        s.frame_set(f)
        counts.append(len([o for o in s.objects if o.get('section') and not o.hide_render and not o.hide_viewport]))
    records['Phoenix_0'+str(i)]['swapCounts']=counts
    records['Phoenix_0'+str(i)]['inside']=s['Containment maximum']
print('BASE',[(n,v.get('join'),v.get('swapCounts'),v.get('originalBoneDeviation')) for n,v in records.items()],flush=True)
for label,entry in qa.items():
    for file in entry['files']:
        B.ops.wm.read_factory_settings(use_empty=True)
        sc=B.context.scene
        sc.render.fps=24
        assert B.ops.import_scene.fbx(filepath=str(D/'FBX'/file),anim_offset=0.,use_anim=True)=={'FINISHED'}
        rig=next(o for o in sc.objects if o.type=='ARMATURE')
        meshes=[o for o in sc.objects if o.type=='MESH']
        start,end=map(round,rig.animation_data.action.frame_range)
        errors=[]
        for f,ref in enumerate(source[file],start):
            actual=transforms(sc,rig,f)
            errors.extend(float(np.max(abs(v-actual[k]))) for k,v in ref.items())
        rig.data.pose_position='REST'
        B.context.view_layer.update()
        points=np.array([tuple(o.matrix_world@v.co) for o in meshes for v in o.data.vertices])
        diff=float(np.max(abs(np.ptp(points,axis=0)-np.array(entry['dimensions']))))
        tri=sorted(len(o.data.loop_triangles) for o in meshes)
        passed=(diff<.0001 and max(errors)<.0001 and tri==sorted(entry['tris']) and end-start+1==len(source[file]) and all(len(o.data.uv_layers)==1 for o in meshes) and len(B.data.actions)==1)
        result=dict(passed=passed,scale=list(rig.scale),range=[start,end],triangles=tri,maxTransformError=max(errors),sizeDelta=diff,images=[im.name for im in B.data.images if im.packed_file])
        records[label]['animations'][file]=result
        print('ROUND',file,passed,max(errors),diff,result['images'],flush=True)
        (D/'Reimport.json').write_text(json.dumps(records,indent=2),encoding='utf8')
