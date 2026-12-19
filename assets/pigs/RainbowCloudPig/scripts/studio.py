def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def camera(n,pos,target,span):
 d=B.data.cameras.new(n); d.type='ORTHO';d.ortho_scale=span
 o=obj(n,d,cams);o.location=pos;aim(o,target);return o
preview=camera('Hero • Three Quarter',(7.56,-11,4.72),(0,0,2.35),6.39)
views=[camera(k,p,(0,0,1.86),5.57) for k,p in [('Front',(0,-12,1.86)),('Back',(0,12,1.86)),('Left',(-12,0,1.86)),('Right',(12,0,1.86)),('Top',(0,0,12)),('Bottom',(0,0,-12))]]
sc.camera=preview
def area(n,pos,power,h,size):
 d=B.data.lights.new(n,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=rgb(h)[:3]
 o=obj(n,d,stage);o.location=pos;aim(o,(0,0,1.5))
area('01 • Softbox',(-4,-5,7),680,'fff3f0',4)
area('02 • Fill',(4,-4,4),300,'d8e3ff',4)
area('03 • Peach edge',(2,4,6),815,'ffe9ee',3.4)
area('04 • Skylight',(-3,1,6),390,'b9dfff',3)
world=B.data.worlds.new('Lavender sky');sc.world=world
if not world.node_tree:world.use_nodes=True
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs[0].default_value=rgb('f5f6ff');bg.inputs[1].default_value=.41
floor=mesh('Lilac • Ground',[(-200,-200,-.006),(200,-200,-.006),(200,200,-.006),(-200,200,-.006)],[(0,1,2,3)],mat('Lilac velvet','decded',.85,.23),stage)
fm=floor.data.materials[0];nt=fm.node_tree;out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
mix=nt.nodes.new('ShaderNodeMixShader');tr=nt.nodes.new('ShaderNodeBsdfTransparent');geoN=nt.nodes.new('ShaderNodeNewGeometry')
out.location=(600,0);mix.location=(344,40);tr.location=(-35,310);geoN.location=(-320,350)
nt.links.new(geoN.outputs['Backfacing'],mix.inputs[0]);nt.links.new(bs(fm).outputs[0],mix.inputs[1]);nt.links.new(tr.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],out.inputs['Surface'])
try:sc.render.engine='CYCLES'
except TypeError:raise
sc.cycles.samples=20;sc.cycles.max_bounces=4;sc.cycles.use_denoising=True
sc.cycles.sample_clamp_indirect=3;sc.render.use_persistent_data=True
try:
 prefs=B.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.refresh_devices()
 if any(d.type=='OPTIX' for d in prefs.devices):
  for d in prefs.devices:d.use=d.type=='OPTIX'
  sc.cycles.device='GPU'
except Exception as e:print(e)
try:sc.view_settings.view_transform='Khronos PBR Neutral'
except TypeError:pass
try:sc.view_settings.look='AgX - Medium High Contrast'
except TypeError:pass
sc.render.image_settings.file_format='PNG'
sc.render.resolution_x=sc.render.resolution_y=1024;sc.render.resolution_percentage=100
ng=B.data.node_groups.new('Halo • Highlight diffusion','CompositorNodeTree')
ng.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
sc.compositing_node_group=ng
rl,g,out=[ng.nodes.new(t) for t in ['CompositorNodeRLayers','CompositorNodeGlare','NodeGroupOutput']]
g.inputs['Type'].default_value='Fog Glow';g.inputs['Threshold'].default_value=1.15;g.inputs['Size'].default_value=.64;g.inputs['Strength'].default_value=.84
rl.location=(-360,120);out.location=(310,120)
ng.links.new(rl.outputs['Image'],g.inputs['Image']);ng.links.new(g.outputs['Image'],out.inputs[0])
def render(file,cam,frame,res,samples):
 sc.frame_set(frame);sc.camera=cam;sc.render.resolution_x=sc.render.resolution_y=res;sc.cycles.samples=samples
 sc.render.filepath=str(file);assert B.ops.render.render(write_still=True)=={'FINISHED'}
if 'test' in args:
 preview.data.ortho_scale=5.45;preview.location.z-=.37
 render(W/'test.png',preview,1,640,12)
 floor.hide_render=True
 for v in views:render(W/(v.name+'.png'),v,1,360,6)
