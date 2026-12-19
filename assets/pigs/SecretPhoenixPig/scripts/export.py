import bpy as B
from pathlib import Path
from mathutils.bvhtree import BVHTree
import sys,os,json,numpy as np
D=Path(B.data.filepath).parent
S=Path(os.getenv('BLENDER_SKILLS',Path(__file__).resolve().parents[1]/'blender-skills-main'/'skills'))
for n in ['game-optimization','animation','asset-qa','character-rigging','export-pipelines']:
    sys.path.insert(0,str(S/('blender-'+n)/'scripts'))
import mesh_stats,qa_check,rig_check,loop_check,export_asset
forms=['Normal_Pig','Phoenix_01','Phoenix_02','Phoenix_03']
last_only='last' in sys.argv
report=json.loads((D/'QA.json').read_text()) if last_only else {}
quick='check' in sys.argv
def play(o,a):
    ad=o.animation_data_create()
    ad.action=a
    ad.action_slot=a.slots[0]

def active(o):
    for ob in list(B.context.selected_objects):ob.select_set(False)
    o.select_set(True)
    B.context.view_layer.objects.active=o

def shape(objs,dg):
    vertices=[]
    faces=[]
    for ob in objs:
        o=ob.evaluated_get(dg)
        me=o.to_mesh()
        start=len(vertices)
        vertices.extend([v.co.copy() for v in me.vertices])
        faces.extend([tuple(start+k for k in p.vertices) for p in me.polygons])
        o.to_mesh_clear()
    return BVHTree.FromPolygons(vertices,faces)

def check_pose(objs,frames):
    wings=[o for o in objs if o.get('section','').startswith('Wing')]
    obstacles=[o for o in objs if o.get('section') in ('Ear','Train','Gorget','Face') or o.name.startswith(('Royal torque','Heart of dawn','Filigree'))]
    issues=[]
    for f in frames:
        sc.frame_set(f)
        dg=B.context.evaluated_depsgraph_get()
        crossing=shape(wings,dg).overlap(shape(obstacles,dg))
        if crossing:
            issues.append((f,len(crossing)))
            if len(issues)==1:
                for ob in obstacles:
                    if shape(wings,dg).overlap(shape([ob],dg)):print('HIT',f,ob.name,flush=True)
    sc.frame_set(1)
    return issues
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

for i,name in enumerate(forms):
    if last_only and i!=3:continue
    sc=B.data.scenes[name]
    B.context.window.scene=sc
    collection=B.data.collections[name]
    rig=next(o for o in collection.objects if o.type=='ARMATURE')
    meshes=[o for o in collection.objects if o.type=='MESH']
    loops=[a for a in B.data.actions if a.name.startswith(name+' • ') and a.name.split(' • ')[-1] in ['Walk','Walk_Flap','Idle','Hover','Fly']]
    transforms=[B.data.actions['Transform_To_%02d'%i]] if i else [B.data.actions['Transform_To_%02d • Normal'%j] for j in [1,2,3]]
    report[name]=record={'loops':{},'crossings':{},'files':[]}
    for a in loops+transforms:
        play(rig,a)
        if a in loops:record['loops'][a.name]=loop_check.run(object=rig.name,action=a.name)
        if i>=2:
            frames=([1,7,13,19,24] if quick else range(1,int(a.frame_range[1])+1)) if a in loops else ([29,35,40,50,60,72] if quick else range(29,73))
            issues=check_pose(meshes,frames)
            record['crossings'][a.name]=issues
            print('WINGS',a.name,issues[:4],flush=True)
    rig.data.pose_position='REST'
    sc.frame_set(1)
    groups=combined(meshes)
    names=[o.name for o in groups]
    record['geometry']=qa_check.run(objects=names,profile='roblox',eps=.00018)
    record['stats']=mesh_stats.run(objects=names,budget='roblox')
    record['rig']=rig_check.run(armature=rig.name,meshes=names,profile='game')
    record['rigRoblox']=rig_check.run(armature=rig.name,meshes=names,profile='roblox')
    record['tris']=[len(o.data.loop_triangles) for o in groups]
    pts=np.array([v.co[:] for o in groups for v in o.data.vertices])
    record['dimensions']=np.ptp(pts,axis=0).tolist()
    print('RESULT',name,record['tris'],record['geometry']['errors'][:8],record['rig']['errors'],flush=True)
    rig.data.pose_position='POSE'
    if not quick:
        for a in loops+transforms:
            play(rig,a)
            sc.frame_start=1
            sc.frame_end=int(a.frame_range[1])
            sc.frame_set(1)
            out=D/'FBX'/(a.name.replace(' • ','_')+'.fbx')
            result=export_asset.run(preset='roblox',collection=collection.name,out=str(out),set=['bake_anim=true','bake_anim_step=1.0','bake_anim_use_all_bones=true'])
            assert result['ok'] and out.stat().st_size>0
            record['files'].append(out.name)
    (D/'QA.json').write_text(json.dumps(report,indent=2,default=str),encoding='utf8')
