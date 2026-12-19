import os
import bpy as B, json,sys, numpy as np
from pathlib import Path
D=Path(B.data.filepath).parent
sys.path.insert(0,str(Path(os.environ['BLENDER_SKILLS']).resolve()/'blender-asset-qa'/'scripts'))
import qa_check
s=B.context.scene
rig=B.data.objects['Nimbus_Rig']
data={}
def state(f):
 s.frame_set(f);B.context.view_layer.update()
 return np.array([x for o in s.objects for row in o.matrix_world for x in row]+[x for p in rig.pose.bones for row in p.matrix for x in row]+[p.co[i] for c in B.data.curves if c.splines for sp in c.splines for p in sp.points for i in range(4)]+[c.bevel_depth for c in B.data.curves]+[v.default_value for m in B.data.materials if m.node_tree for n in m.node_tree.nodes for v in n.inputs if v.type=='VALUE'])
def coords(obs,f):
 s.frame_set(f);dg=B.context.evaluated_depsgraph_get()
 ar=[]
 for o in obs:
  o=o.evaluated_get(dg);me=o.to_mesh()
  c=np.empty(len(me.vertices)*3,dtype='f');me.vertices.foreach_get('co',c)
  ar.append(c.reshape((-1,3))@np.array(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation))
  o.to_mesh_clear()
 return np.concatenate(ar)
def matrices(f):
 s.frame_set(f);B.context.view_layer.update()
 return {p.name:np.array(rig.matrix_world@p.matrix@p.bone.matrix_local.inverted()@rig.matrix_world.inverted()) for p in rig.pose.bones}
data['seam_max']=float(np.abs(state(1)-state(49)).max())
print('SEAM',data['seam_max'])
s.frame_set(1)
source=[o for o in s.objects if o.type=='MESH' and o.parent==rig]
p=coords(source,1)
data['source']={'bounds':np.ptp(p,axis=0).tolist(),'objects':len(source),'materials':len(set(m.name for o in source for m in o.data.materials)),'scene_objects':len(s.objects),'rig_bones':len(rig.pose.bones),'cameras':len([o for o in s.objects if o.type=='CAMERA']),'sockets':{o.name:[round(x,4) for x in o.matrix_world.translation] for o in s.objects if o.name.endswith('_Att')}}
print('SOURCE',data['source'])
clips={}
for act,frames in [('Idle',73),('Rainbow_Hop',49)]:
 ad=rig.animation_data;ad.action=B.data.actions[act];ad.action_slot=ad.action.slots[0]
 clips[act]=[matrices(f) for f in range(1,frames+1)]
 if act=='Idle':
  data['idle_contact']=max(abs(float(coords([o],f)[:,2].min())) for o in source if o.name.startswith('Hoof') for f in range(1,74))
  print('feet',data['idle_contact'],'FX',B.data.objects['FX • Hop only'].scale[:])
for act,states in clips.items():
 B.ops.wm.read_factory_settings(use_empty=True)
 s=B.context.scene;s.render.fps=24
 assert B.ops.import_scene.fbx(filepath=str(D/('RainbowCloudPig_'+act+'.fbx')),anim_offset=0.0, use_anim=True)=={'FINISHED'}
 rig=next(o for o in s.objects if o.type=='ARMATURE')
 meshes=[o for o in s.objects if o.type=='MESH']
 a=rig.animation_data.action;start,end=[round(i) for i in a.frame_range]
 p=coords(meshes,start)
 result={'range':[start,end],'actions':len(B.data.actions),'keys':len(states),'rig_scale':list(rig.scale),'bones':len(rig.pose.bones),'bounds':np.ptp(p,axis=0).tolist(),'tris':{o.name:len(o.data.loop_triangles) for o in meshes},'uv_sets':[len(o.data.uv_layers) for o in meshes],'materials':[m.name for m in B.data.materials if m.users],'images':[(im.name,im.size[:],bool(im.packed_file)) for im in B.data.images if im.users and im.type=='IMAGE']}
 delta=[]
 for i,ref in enumerate(states):
  new=matrices(start+i)
  delta.extend(float(abs(ref[n]-new[n]).max()) for n in ref)
 result['matrix_max_error']=max(delta)
 s.frame_set(start)
 qa=qa_check.run(objects=[o.name for o in meshes],profile='roblox')
 result['qa_errors']=qa['errors'];result['qa_warnings']=qa['warnings']
 print(act,result,flush=True);data[act]=result
(D/'Reimport.json').write_text(json.dumps(data,indent=2),encoding='utf8')
