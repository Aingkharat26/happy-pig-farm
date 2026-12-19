def scene_setup():
 clip(hop);sc.camera=preview;sc.render.resolution_x=sc.render.resolution_y=1080;sc.cycles.samples=48
 sc.render.filepath='//Frames/Hop_';sc.render.fps=24;sc.frame_start=1;sc.frame_end=48
 for screen in B.data.screens:
  for a in screen.areas:
   if a.type=='VIEW_3D':
    sp=a.spaces.active;sp.overlay.show_overlays=False;sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=10
    sp.shading.type='SOLID';sp.shading.color_type='MATERIAL';sp.shading.show_cavity=True
 for o in [rig,*socks.values(),*cams.objects,*stage.objects]:o.hide_set(False)
 active(rig)
 B.context.preferences.filepaths.save_version=0
 B.data.texts.new('START HERE • Nimbus').write("""NIMBUS | Rainbow Cloud Pig
Space plays Rainbow_Hop (1-48 at 24 fps, duplicate seam at 49). The rig is selected.
Switch Nimbus_Rig to Idle in Action Editor, set end to 72. BlinkTop and BlinkBottom translate towards each other.
Turn overlays on to see the bones and attachment markers. Alt-H if hidden. Cameras in collection 10.
Charge is a keyed property of Nimbus_Rig and drives Thunder emission. HopFX hides the transient effects on Idle.
Collections 03-07 hold the bolts, trails, stars, droplets and landing. Trail control points follow the authored hop.
FBX is a custom quadruped. Rebuild effects at the indicated foot and back sockets in Studio.
""")
 assert B.ops.wm.save_as_mainfile(filepath=str(D/'RainbowCloudPig.blend'),compress=True)=={'FINISHED'}
def game():
 clip(hop)
 for e in socks.values():e.parent=None
 m=mat('Nimbus_Atlas','ffffff');linktex(m)
 groups=[]
 for name,items in [('Nimbus_Cloud',[body]),('Nimbus_Details',[o for o in parts if o!=body and o not in list(boltcol.objects)]),('Nimbus_Voltage',list(boltcol.objects))]:
  for o in items:
   o.data.materials.clear();o.data.materials.append(m)
   for p in o.data.polygons:p.material_index=0
  active(items[0])
  if len(items)>1:
   for o in items:o.select_set(True)
   assert B.ops.object.join()=={'FINISHED'}
  o=items[0];o.name=name;o.data.name=name;groups.append(name)
 clip(hop)
 q=qa_check.run(objects=groups,profile='roblox')
 print('GAME',q['pass'],q['errors'][:9],q['warnings'][:5],flush=True)
 result={'geometry':q,'rig':rig_check.run(armature=rig.name,meshes=groups,profile='game')}
 (D/'GameQA.json').write_text(json.dumps(result,indent=2,default=str),encoding='utf8')
 assert q['pass'] and result['rig']['pass']
 for a,end in [(idle,73),(hop,49)]:
  clip(a);sc.frame_end=end
  out=D/('RainbowCloudPig_'+a.name+'.fbx')
  res=export_asset.run(preset='roblox',objects=groups+[rig.name],out=str(out),set=['bake_anim=true','bake_anim_step=1.0','bake_anim_use_all_bones=true'])
  print(res,flush=True);assert out.stat().st_size>0
if 'save' in args:scene_setup()
if 'export' in args:game()
