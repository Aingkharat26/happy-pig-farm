arm=B.data.armatures.new('Nimbus • FK')
rig=obj('Nimbus_Rig',arm,rigs);active(rig);rig.show_in_front=True
arm.display_type='STICK'
assert B.ops.object.mode_set(mode='EDIT')=={'FINISHED'}
def bone(n,p,parent='Root',l=.31):
 b=arm.edit_bones.new(n);b.head=p;b.tail=Vector(p)+Vector((0,l,0))
 if parent:b.parent=arm.edit_bones[parent]
bone('Root',(0,0,0),None,.75)
bone('Body',(0,0,1.6),'Root',.78)
bone('Tail',(0,1.65,1.82),'Body',.54)
for s,side in [(1,'.L'),(-1,'.R')]:bone('Ear'+side,(s*.52,-1.02,2.59),'Body')
for name,(x,y) in feet.items():bone(name,(x,y,.87))
bone('BlinkTop',(0,-1.81,2.13),'Body',.23);bone('BlinkBottom',(0,-1.81,1.77),'Body',.23)
assert B.ops.object.mode_set(mode='OBJECT')=={'FINISHED'}
for label,names in [('01 • Core',['Root','Body']),('02 • Feet',feet),('03 • Follow',['Tail','Ear.L','Ear.R']),('04 • Blink',['BlinkTop','BlinkBottom'])]:
 group=arm.collections.new(label)
 for n in names:group.assign(arm.bones[n])
for o,b in parts.items():
 o.parent=rig;o.modifiers.new('Nimbus • Skin','ARMATURE').object=rig
 if b=='Blink':
  u,l=[o.vertex_groups.new(name=n) for n in ('BlinkTop','BlinkBottom')]
  for v in o.data.vertices:
   w=max(0,min(1,.5+(v.co.z-1.951)/.362))
   if w>0:u.add([v.index],w,'REPLACE')
   if w<1:l.add([v.index],1-w,'REPLACE')
 else:o.vertex_groups.new(name=b).add(list(range(len(o.data.vertices))),1.,'REPLACE')
socks={}
for key,pos in [(key,(*xy,.015)) for key,xy in feet.items()]+[('Body',(0,.25,3.014))]:
 o=obj('FX_'+(key if key!='Body' else 'Back')+'_Att',None,sockets)
 o.empty_display_type='CIRCLE';o.empty_display_size=.117;o.parent=rig;o.parent_type='BONE';o.parent_bone=key
 o.location=Vector(pos)-arm.bones[key].tail_local
 socks[key]=o
rig['Charge']=.0;rig['HopFX']=1.
for k in ('Charge','HopFX'):rig.id_properties_ui(k).update(min=0.,max=1.)
def keyed(o,attr,data):
 for f,v in data:
  setattr(o,attr,v);o.keyframe_insert(data_path=attr,frame=f)
def drive(o,attr,prop,expr,index=None):
 fc=o.driver_add(attr) if index==None else o.driver_add(attr,index)
 d=fc.driver;d.type='SCRIPTED';v=d.variables.new();v.name='x';v.type='SINGLE_PROP';v.targets[0].id=rig;v.targets[0].data_path='["'+prop+'"]';d.expression=expr
drive(bs(bolt).inputs['Emission Strength'],'default_value','Charge','2.15+7.8*x')
fxroot=obj('FX • Hop only',None,trails)
for i in range(3):drive(fxroot,'scale','HopFX','x',i)
ad=rig.animation_data_create()
def action(n,end,level):
 a=B.data.actions.new(n);a.use_fake_user=True;ad.action=a
 ad.action_slot=a.slots.new(id_type='OBJECT',name=rig.name)
 for k in ['Charge','HopFX']:
  rig[k]=0. if k=='Charge' else float(level)
  for f in (1,end):rig.keyframe_insert(data_path='["'+k+'"]',frame=f,group='Lighting')
 return a
def pose(n,track):
 pb=rig.pose.bones[n];pb.rotation_mode='XYZ'
 for f,z,rx,ry,rz in track:
  pb.location=(0,0,z);pb.rotation_euler=tuple(map(radians,(rx,ry,rz)))
  for prop in ('location','rotation_euler'):pb.keyframe_insert(data_path=prop,frame=f,group=n)
def blink(frames):
 for n,s in [('BlinkTop',-1),('BlinkBottom',1)]:
  pose(n,[(f,.168*s*a,0,0,0) for f,a in frames])
idle=action('Idle',73,0)
pose('Body',[(1,0,0,0,0),(18,.064,-1.25,0,0),(37,0,0,0,0),(54,.056,-.84,0,0),(73,0,0,0,0)])
for n in feet:pose(n,[(1,0,0,0,0),(73,0,0,0,0)])
for sign,side in [(1,'.L'),(-1,'.R')]:
 pose('Ear'+side,[(f,0,0,k*sign,0) for f,k in [(1,0),(21,-4),(38,1),(49,6),(54,-6),(60,2),(73,0)]])
pose('Tail',[(f,0,k*.46,0,k) for f,k in [(1,0),(9,18),(23,-21),(37,17),(52,-20),(65,12),(73,0)]])
blink([(1,0),(25,0),(27,1),(28,1),(31,0),(57,0),(59,1),(62,0),(73,0)])
hop=action('Rainbow_Hop',49,1)
for f,v in [(5,.21),(8,1),(12,.78),(16,.9),(24,.39),(31,.26),(34,1),(39,.24),(46,0)]:
 rig['Charge']=v;rig.keyframe_insert(data_path='["Charge"]',frame=f,group='Lighting')
pose('Body',[(1,0,0,0,0),(3,.018,-.6,0,0),(8,-.28,3.8,0,0),(10,-.247,3.1,0,0),(13,.276,-3.5,0,0),(16,.738,-6,0,0),(24,1.165,-2.4,-2.7,0),(28,.965,2.7,-1,0),(31,.487,4,0,0),(33,-.02,1,0,0),(34,-.233,2.9,0,0),(35,-.248,2.5,0,0),(39,.052,-1.1,0,0),(44,-.014,.2,0,0),(48,0,0,0,0),(49,0,0,0,0)])
for n in feet:
 a=1 if n.startswith('Front') else -1;s=1 if n.endswith('L') else -1
 pose(n,[(f,z,r*a,roll*s,0) for f,z,r,roll in [(1,0,0,0),(11,0,0,0),(13,.18,3,2),(16,.61,6,4),(21,1.079,-7,-3),(24,1.18,-14,-7),(28,.953,-11,-4),(31,.418,-5,-2),(33,0,0,0),(34,0,0,0),(49,0,0,0)]])
for s,side in [(1,'.L'),(-1,'.R')]:
 pose('Ear'+side,[(f,0,r,k*s,0) for f,k,r in [(1,0,0),(5,-3,0),(8,12,6),(11,17,9),(16,13,8),(20,6,1),(25,-14,-5),(31,-19,-6),(34,-3,-4),(36,14,5),(41,-6,-2),(45,2,0),(48,0,0),(49,0,0)]])
pose('Tail',[(f,0,r,0,k) for f,r,k in [(1,0,0),(9,13,9),(15,-20,4),(19,-14,-8),(26,17,-12),(32,24,8),(36,-16,7),(41,7,-6),(46,0,0),(49,0,0)]])
blink([(1,0),(5,0),(8,.41),(11,.14),(13,0),(31,0),(33,1),(34,.15),(36,0),(49,0)])
for f,n in [(1,'Ready'),(8,'Charge'),(16,'Lift'),(24,'Apex'),(34,'Touchdown'),(48,'Reset'),(49,'Seam')]:sc.timeline_markers.new(n,frame=f)
def clip(a):
 ad.action=a;ad.action_slot=a.slots[0];sc.frame_set(1);B.context.view_layer.update()
clip(hop)
names=[o.name for o in parts]
def qa():
 result=qa_check.run(objects=names,profile='roblox')
 report={'geometry':result,'rig':rig_check.run(armature=rig.name,meshes=names,profile='roblox'),'custom':rig_check.run(armature=rig.name,meshes=names,profile='game')}
 for a in [idle,hop]:
  clip(a);report[a.name]=loop_check.run(object=rig.name,action=a.name)
 print('QA',result['errors'][:10],result['warnings'][:8],flush=True)
 for k in ['custom','rig','Idle','Rainbow_Hop']:print(k,str(report[k])[:480])
 (D/'QA.json').write_text(json.dumps(report,indent=2,default=str),encoding='utf8')
if 'qa' in args:qa()
