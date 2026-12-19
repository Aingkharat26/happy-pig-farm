def point(o,target):
    o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()

def keys(o,key,values):
    for f,v in values:
        setattr(o,key,v)
        o.keyframe_insert(data_path=key,frame=f)

def gpu():
    try:
        prefs=B.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type='OPTIX'
        prefs.refresh_devices()
        if any(d.type=='OPTIX' for d in prefs.devices):
            for d in prefs.devices:d.use=d.type=='OPTIX'
            sc.cycles.device='GPU'
    except Exception as err:print(err)

def stage(i,tr=False,views=False):
    global studio,hero
    studio=group('Twilight • '+sc.name)
    sc.world=B.data.worlds.new('Dusk')
    if not sc.world.node_tree:sc.world.use_nodes=True
    bg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=rgb('423148')
    bg.inputs[1].default_value=.45
    try:sc.render.engine='CYCLES'
    except TypeError:raise
    gpu()
    sc.cycles.samples=16
    sc.cycles.max_bounces=3
    sc.cycles.use_denoising=True
    sc.render.use_persistent_data=True
    sc.render.resolution_x=sc.render.resolution_y=800
    sc.render.resolution_percentage=100
    try:sc.view_settings.look='AgX - Medium High Contrast'
    except TypeError:pass
    def area(name,p,power,color,size):
        light=B.data.lights.new(name,'AREA')
        light.energy=power
        light.color=rgb(color)[:3]
        light.shape='DISK'
        light.size=size
        o=obj(name,light,studio)
        o.location=p
        point(o,(0,0,2))
    area('Apricot',(-4,-6,8),1020,'ffe9d2',4)
    area('Violet fill',(5,-4,4.5),670,'ecdfff',4)
    area('Sunset edge',(-1,4,6),1470,'ff9838',3.4)
    area('Eye catch',(-2,-5,3.5),128,'fff5ee',1.5)
    floor=mesh('Obsidian',[(-100,-100,-.06),(100,-100,-.06),(100,100,-.06),(-100,100,-.06)],[(0,1,2,3)],material('Indigo','20172d',.7),studio)
    dais=material('Smoked quartz','453442',.39,.32)
    rings('Solar altar',[[(r*cos(a),r*sin(a),h) for a in angles(72)] for r,h in [(3.5,-.055),(3.5,-.026),(3.41,-.003)]],dais,studio)
    rim=material('Engraving','dc8330',.34,.77,.32)
    for r in [2.76,2.83,3.33]:
        tube('Inlay',[(r*cos(t),r*sin(t),.001) for t in angles(92)],.009,rim,(0,0,1),6,True,studio)
    for a in angles(24):
        pts=[(r*cos(a+w),r*sin(a+w),.001) for r,w in [(2.866,0),(3.051,.021),(3.277,0),(3.051,-.021)]]
        tube('Rune',pts,.012,rim,(0,0,1),5,True,studio)
    def camera(name,loc,target,span):
        d=B.data.cameras.new(name)
        d.type='ORTHO'
        d.ortho_scale=span
        o=obj(name,d,studio)
        o.location=loc
        point(o,target)
        return o
    center=[1.779,1.599,1.938,3.752][i]
    extent=[5.52,5.52,7.93,13.694][i]
    hero=camera('Hero • '+sc.name,(5.77 if i==3 else 4.05,-12,center+2.36),(0,0,center),extent)
    sc.camera=hero
    if views:
        for name,direction in [('Front',(0,-1,0)),('Back',(0,1,0)),('Left',(-1,0,0)),('Right',(1,0,0)),('Top',(0,0,1)),('Bottom',(0,0,-1))]:
            target=V((0,.97 if i>1 else 0,center))
            camera(name+' • '+forms[i],target+V(direction)*14,target,max(5.64,extent+.59))
    if tr:
        for f,z,l in [(1,1.79,5.59),(7,1.74,5.48),(18,2.55,7.18),(28,3.017,[0,7.63,8.972,10.255][i]),(36,3.017,[0,7.71,9.53,11.36][i]),(40,3.68 if i==3 else 3.07,[0,7.46,9.68,12.33][i]),(53,2.715 if i<3 else 3.76,[0,7.23,9.12,12.62][i]),(70,center,extent),(72,center,extent)]:
            hero.location.z=z+2.36
            hero.keyframe_insert(data_path='location',frame=f)
            hero.data.ortho_scale=l
            hero.data.keyframe_insert(data_path='ortho_scale',frame=f)
    comp=B.data.node_groups.new('Cinders • '+sc.name,'CompositorNodeTree')
    comp.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    sc.compositing_node_group=comp
    layers,glare,out=[comp.nodes.new(n) for n in ['CompositorNodeRLayers','CompositorNodeGlare','NodeGroupOutput']]
    layers.scene=sc
    glare.inputs['Type'].default_value='Fog Glow'
    glare.inputs['Threshold'].default_value=1.11
    glare.inputs['Size'].default_value=.59
    glare.inputs['Strength'].default_value=.81
    layers.location=(-330,110)
    out.location=(310,110)
    comp.links.new(layers.outputs['Image'],glare.inputs['Image'])
    comp.links.new(glare.outputs['Image'],out.inputs[0])

def render(dest,f,res=480,samples=6):
    sc.frame_set(f)
    sc.cycles.samples=samples
    sc.render.resolution_x=sc.render.resolution_y=res
    sc.render.image_settings.file_format='PNG'
    sc.render.filepath=str(dest)
    assert B.ops.render.render(scene=sc.name,write_still=True)=={'FINISHED'}
