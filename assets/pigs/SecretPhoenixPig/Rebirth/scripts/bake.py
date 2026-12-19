import bpy as B
from pathlib import Path
import sys,os,json,numpy as np
D=Path(B.data.filepath).parent
S=Path(os.getenv('BLENDER_SKILLS',Path.cwd()/'work'/'blender-skills-main'/'skills'))
for n in ['game-optimization','animation','asset-qa','character-rigging','export-pipelines']:
    sys.path.insert(0,str(S/('blender-'+n)/'scripts'))
import mesh_stats,qa_check,rig_check,loop_check,export_asset
def play(o,a):
    ad=o.animation_data_create()
    ad.action=a
    ad.action_slot=a.slots[0]

def active(o):
    for ob in list(B.context.selected_objects):ob.select_set(False)
    o.select_set(True)
    B.context.view_layer.objects.active=o

def combined(meshes):
    atlas=B.data.materials.new('Phoenix_Atlas')
    p=next(n for n in atlas.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    t=atlas.node_tree.nodes.new('ShaderNodeTexImage')
    t.image=B.data.images['Phoenix_Atlas']
    atlas.node_tree.links.new(t.outputs[0],p.inputs[0])
    nt=atlas.node_tree
    detail=nt.nodes.new("ShaderNodeTexImage")
    detail.image=B.data.images['Phoenix_Normal']
    bump=nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(detail.outputs[0],bump.inputs['Color'])
    nt.links.new(bump.outputs[0],p.inputs['Normal'])
    results=[]
    groups={}
    for o in meshes:
        o.data=o.data.copy()
        assert len(o.data.uv_layers)==1
        o.data.uv_layers[0].name='Pigment'
        o.data.materials.clear()
        o.data.materials.append(atlas)
        for p in o.data.polygons:p.material_index=0
        part=o['section']
        groups.setdefault(part,[]).append(o)
    batches=[]
    for section,objects in groups.items():
        for o in objects:
            tri=len(o.data.loop_triangles)
            valid=next((b for b in batches if b[0]+tri<19200),None)
            if not valid:
                valid=[0,[]]
                batches.append(valid)
            valid[0]+=tri
            valid[1].append(o)
    for j,(count,batch) in enumerate(batches):
        active(batch[0])
        for o in batch:o.select_set(True)
        if len(batch)>1:assert B.ops.object.join()=={'FINISHED'}
        ob=batch[0]
        ob.name=name+'_Skin_%d'%(j+1)
        ob.data.name=ob.name
        results.append(ob)
    return results



def transforms(s,o,f):
    s.frame_set(f)
    return {b.name:np.asarray(o.matrix_world@b.matrix@b.bone.matrix_local.inverted()@o.matrix_world.inverted()) for b in o.pose.bones}
assert B.app.background
name='Phoenix_03'
sc=B.data.scenes[name]
B.context.window.scene=sc
collection=B.data.collections[name]
rig=next(o for o in collection.objects if o.type=='ARMATURE')
meshes=[o for o in collection.objects if o.type=='MESH']
sc.frame_start,sc.frame_end=1,73
sc.render.fps=24
a=B.data.actions['Phoenix_Rebirth']
play(rig,a)
ref=[transforms(sc,rig,f) for f in range(1,74)]
record=dict(loop=loop_check.run(object=rig.name,action=a.name))
play(rig,B.data.actions[name+' • Hover'])
hover=transforms(sc,rig,1)
record['join']=max(float(np.max(abs(v-hover[k]))) for i in (0,-1) for k,v in ref[i].items())
assert record['join']<.0001
rig.data.pose_position='REST'
sc.frame_set(1)
groups=combined(meshes)
names=[o.name for o in groups]
record['geometry']=qa_check.run(objects=names,profile='roblox',eps=.00018)
record['stats']=mesh_stats.run(objects=names,budget='roblox')
record['rig']=rig_check.run(armature=rig.name,meshes=names,profile='game')
record['tris']=[len(o.data.loop_triangles) for o in groups]
dims=np.ptp(np.asarray([v.co[:] for o in groups for v in o.data.vertices]),axis=0)
print('RESULT',record['tris'],record['geometry']['errors'][:8],record['rig']['errors'],flush=True)
rig.data.pose_position='POSE'
play(rig,a)
sc.frame_set(1)
out=D/'FBX'/'Phoenix_Rebirth.fbx'
result=export_asset.run(preset='roblox',collection=collection.name,out=str(out),set=['bake_anim=true','bake_anim_step=1.0','bake_anim_use_all_bones=true'])
assert result['ok'] and out.stat().st_size>0
B.ops.wm.read_factory_settings(use_empty=True)
sc=B.context.scene
sc.render.fps=24
assert B.ops.import_scene.fbx(filepath=str(out),anim_offset=0.,use_anim=True)=={'FINISHED'}
rig=next(o for o in sc.objects if o.type=='ARMATURE')
meshes=[o for o in sc.objects if o.type=='MESH']
start,end=map(round,rig.animation_data.action.frame_range)
errors=[]
for f,pose in enumerate(ref,start):
    actual=transforms(sc,rig,f)
    errors.extend(float(np.max(abs(v-actual[k]))) for k,v in pose.items())
rig.data.pose_position='REST'
B.context.view_layer.update()
points=np.array([tuple(o.matrix_world@v.co) for o in meshes for v in o.data.vertices])
diff=float(np.max(abs(np.ptp(points,axis=0)-dims)))
tri=sorted(len(o.data.loop_triangles) for o in meshes)
passed=bool(diff<.0001 and max(errors)<.0001 and tri==sorted(record['tris']) and max(tri)<20000 and end-start+1==len(ref) and all(len(o.data.uv_layers)==1 for o in meshes) and len(B.data.actions)==1)
record['roundTrip']=dict(passed=passed,range=[start,end],bones=len(rig.pose.bones),triangles=tri,maxTransformError=max(errors),sizeDelta=diff,images=[im.name for im in B.data.images if im.packed_file])
print('ROUND',record['roundTrip'],flush=True)
(D/'QA.json').write_text(json.dumps(record,indent=2,default=str),encoding='utf8')
assert passed
