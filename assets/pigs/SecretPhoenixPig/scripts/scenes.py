def instance(i,link,visible=None):
    original,collection,source,act,mount=assets[i]
    duplicate=source.copy()
    duplicate.animation_data_clear()
    link.objects.link(duplicate)
    copies=[]
    for ob in collection.objects:
        if ob.type!='MESH':continue
        copy=ob.copy()
        copy.parent=duplicate
        copy.modifiers[0].object=duplicate
        link.objects.link(copy)
        copies.append(copy)
        if visible is not None:
            for key in ['hide_render','hide_viewport']:
                keys(copy,key,[(1,visible),(28,visible),(29,not visible),(72,not visible)])
    return duplicate,copies

def frame_safe(i):
    # Check the posed meshes against the square camera gate, allowing a margin.
    values=[]
    for f in (1,14,28,35,40,43,50,56,62,72):
        sc.frame_set(f)
        dg=B.context.evaluated_depsgraph_get()
        view=hero.matrix_world.inverted()
        half=0
        for ob in sc.objects:
            if ob.type!='MESH' or ob.hide_render or not ob.get('section'):continue
            ev=ob.evaluated_get(dg)
            for v in ev.bound_box:
                p=view@ev.matrix_world@V(v)
                half=max(half,abs(p.x),abs(p.y))
        if f in (28,35):
            p=view@V(sc['Shell center'])
            half=max(half,max(sc['Shell radii'])*1.09+max(abs(p.x),abs(p.y)))
        values.append((f,max(hero.data.ortho_scale,2.19*half)))
    hero.data.animation_data_clear()
    keys(hero.data,'ortho_scale',values)
    print('GATE',i,[(f,round(l,2)) for f,l in values],flush=True)

def setup():
    sc.frame_set(1)
    sc.render.resolution_x=sc.render.resolution_y=960
    sc.cycles.samples=24
    sc.render.filepath='//Preview/'+sc.name+'_'
    for area in B.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.region_3d.view_perspective='CAMERA'
            space.overlay.show_overlays=False
            space.shading.type='SOLID'
            space.shading.color_type='TEXTURE'
            space.shading.show_cavity=True

module('aura')
shots=[]
for age in [3,2,1]:
    name='Transform_To_%02d'%age
    scene(name)
    incoming,normal=instance(0,group(name+' • Before'),False)
    target,skinmeshes=instance(age,group(name+' • After'),True)
    animate(incoming,0,'Transform',name+' • Normal')
    animate(target,age,'Transform',name)
    stage(age,tr=True)
    fx_setup()
    cocoon(age,normal,skinmeshes)
    afterglow(age,target,'Transform',42,72)
    if age==3:edge_fire(target,skinmeshes,39,72)
    frame_safe(age)
    for f,n in [(1,'Ready'),(7,'Crouch'),(14,'Leap'),(28,'Enclosed'),(29,'Swap'),(36,'Open'),(40,'Reveal'),(52,'Embers'),(72,'Hover' if age==3 else 'Idle')]:
        sc.timeline_markers.new(n,frame=f)
    active(target)
    setup()
    shots.append(sc)
    if 'look' in args:
        for f in ([1,14,28,29,38,40,52,72] if age==3 else [28,40,72]):
            render(W/('T%d_%d.png'%(age,f)),f,512,6)
        setup()
for age,(base,collection,source,act,mount) in enumerate(assets):
    for j,(name,action) in enumerate(act.items()):
        if j:
            scene(forms[age]+' • '+name)
            copy,objects=instance(age,group(sc.name))
            play(copy,action)
            stage(age)
        else:
            sc=base
            B.context.window.scene=sc
            copy=source
            hero=sc.camera
            studio=hero.users_collection[0]
        sc.frame_end=int(action.frame_range[1])-1
        fx_setup()
        afterglow(age,copy,name,1,sc.frame_end)
        if age==3:edge_fire(copy,[obj for obj in sc.objects if obj.parent==copy and obj.type=='MESH'],1,sc.frame_end)
        active(copy)
        setup()
scene('BEFORE • Smooth nape')
sc.collection.children.link(precoat)
stage(3)
sc.frame_end=48
setup()
scene('CURRENT • backed up')
sc.collection.children.link(saved)
stage(3)
sc.frame_end=48
setup()
sc=B.data.scenes['Phoenix_03']
B.context.window.scene=sc
sc.frame_set(10)
for title,center,direction,size in [
    ('Review · Face',(-.009,-1.53,6.272),(.49,-13,.132),4.597),
    ('Review · Dorsal',(-.26569,.55256,3.369),(.52917,.632427,.565698),55.5),
    ('Review · Shoulder',(0,.556,4.461),(-4.68,12.12,9.312),6.84),
    ('Review · Portrait',(1.03,.436,4.049),(5.77,-12,1.435),12.962)]:
    cam=sc.camera.copy()
    cam.data=cam.data.copy()
    cam.name=title
    sc.camera.users_collection[0].objects.link(cam)
    cam.location=V(center)+20.369*V(direction).normalized()
    point(cam,center)
    if title.endswith('Dorsal'):
        cam.data.type='PERSP'
        cam.data.lens=size
    else:cam.data.ortho_scale=size
for base,collection,source,act,mount in assets:
    for camera in [ob for ob in base.objects if ob.type=='CAMERA' and ob.name.startswith('Bottom')]:
        for ob in base.objects:
            if ob.type=='MESH' and ob.parent is None and ob.name.startswith(('Obsidian','Solar altar','Rune','Inlay')):
                ob.hide_render=True
                ob.hide_viewport=True
text=B.data.texts.new('READ ME • Secret Phoenix Pig')
text.write("""Scene menu > Transform_To_01 / 02 / 03. Space plays 1–72 at 24 fps.
Normal_Pig and Phoenix_01/02 open on Idle, Phoenix_03 opens on Hover.
Choose a Walk, Walk_Flap or Fly scene to preview movement and detached trails.
The source armatures use matching Root bones. Models in the transitions share mesh data.
All transition scenes use a separate source action and target action. Swap at frame 29.
Edit visibility on the skinned meshes. VFX are keyed in world space.
For orthographic inspection select a source scene and camera. Hide the stage floor and altar for bottom view.
Select Phoenix_03 to find the Dorsal, Shoulder and Portrait review cameras.
BEFORE shows the smooth nape version. CURRENT retains the initial crown and wing design.
FBX clips keep the skin and bone motion. See the companion socket table and guide for Studio.
""")
B.data.scenes.remove(B.data.scenes['Scene'])
assert B.ops.wm.save_as_mainfile(filepath=str(D/'SecretPhoenixPig.blend'),compress=True)=={'FINISHED'}
(D/'Sockets.json').write_text(json.dumps({forms[j]:a[4] for j,a in enumerate(assets)},indent=2),encoding='utf8')
