import bpy as B,sys
from pathlib import Path
D=Path(B.data.filepath).parent
sc=B.context.scene
prefs=B.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.refresh_devices()
if any(d.type=='OPTIX' for d in prefs.devices):
 for d in prefs.devices:d.use=d.type=='OPTIX'
 sc.cycles.device='GPU'
sc.cycles.samples=20
sc.render.resolution_x=sc.render.resolution_y=832
sc.render.filepath=str(D/'Frames'/'Hop_')
sc.render.use_persistent_data=True
def render(n,f,cam,res):
 sc.frame_set(f);sc.camera=B.data.objects[cam];sc.render.resolution_x=sc.render.resolution_y=res
 sc.render.filepath=str(D/'Preview'/(n+'.png'));assert B.ops.render.render(write_still=True)=={'FINISHED'}
render('Nimbus',24,sc.camera.name,1280)
sc.cycles.samples=14
sc.render.resolution_x=sc.render.resolution_y=832;sc.render.filepath=str(D/'Frames'/'Hop_')
assert B.ops.render.render(animation=True)=={'FINISHED'}
ad=B.data.objects['Nimbus_Rig'].animation_data;ad.action=B.data.actions['Idle'];ad.action_slot=ad.action.slots[0]
B.data.objects['Lilac • Ground'].hide_render=True
for n in ['Front','Back','Left','Right','Top','Bottom']:render(n,1,n,672)
