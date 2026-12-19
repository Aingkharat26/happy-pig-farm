from pathlib import Path
W=Path(__file__).resolve().parent
D=W.parent
exec((W/'studio.py').read_text(encoding='utf-8-sig'))
assert B.app.background and 'Phoenix_Rebirth' not in B.data.actions
B.context.preferences.filepaths.save_version=0
original=B.data.scenes['Phoenix_03']
B.context.window.scene=original
base=B.data.collections['Phoenix_03']
source=next(o for o in base.objects if o.type=='ARMATURE')
randomizer=random.Random(2606)
rng=randomizer
hot=material('Rebirth | Sun core','ffe291',e=11)
amber=material('Rebirth | Liquid gold','ff9516',e=5.5)
scarlet=material('Rebirth | Vermilion','ff4008',e=3.4)
ruby=material('Rebirth | Garnet','e61604',e=1.44)
aqua=material('Rebirth | Vitality','54ffb2',e=3.52)
pink=material('Rebirth | Heart','ff3d62',e=3.34)
def wave(f,pairs):
    if f<=pairs[0][0]:return pairs[0][1]
    for (a,x),(b,y) in zip(pairs,pairs[1:]):
        if f<=b:
            t=(f-a)/(b-a)
            return x+(y-x)*t*t*(3-2*t)
    return pairs[-1][1]

# Sample the existing Hover action to preserve the exact start and return pose.
samples=[]
for f in range(1,74):
    frame=f-24*wave(f,[(1,0),(73,1)])
    original.frame_set(int(frame),subframe=frame-int(frame))
    samples.append({p.name:(p.location.copy(),p.rotation_euler.copy()) for p in source.pose.bones})
original.frame_set(10)
scene('Rebirth • Chain')
cast=sc
hero_group=group('Rebirth • Phoenix')
rig=source.copy()
rig.animation_data_clear()
hero_group.objects.link(rig)
rig.name='Rebirth • Rig'
for ob in base.objects:
    if ob.type!='MESH':continue
    copy=ob.copy()
    copy.parent=rig
    copy.modifiers[0].object=rig
    hero_group.objects.link(copy)
action=B.data.actions.new('Phoenix_Rebirth')
action.use_fake_user=True
slot=action.slots.new(id_type='OBJECT',name=rig.name)
ad=rig.animation_data_create()
ad.action=action
ad.action_slot=slot
beats=[(1,'Hover'),(11,'Bow'),(22,'Kindle'),(29,'Lift'),(33,'Release'),(41,'Impact_1'),(49,'Impact_2'),(57,'Impact_3'),(66,'Afterglow'),(73,'Return')]
for f,label in beats:
    action.pose_markers.new(label).frame=f
    sc.timeline_markers.new(label,frame=f)
flap=[(1,-12),(12,12),(20,-3),(27,-16),(34,19),(44,-8),(51,9),(61,-10),(73,-12)]
for f in range(1,74):
    u=wave(f,[(1,0),(8,1),(62,1),(72,0)])
    lift=wave(f,[(1,0),(11,-.18),(18,.04),(29,1.075),(34,.72),(40,.91),(51,.48),(63,.12),(73,0)])
    bow=wave(f,[(1,0),(12,10),(25,-6),(30,-4),(36,7),(48,1),(57,3),(73,0)])
    for p in rig.pose.bones:
        name=p.name
        sign=1 if name.endswith('.L') else -1
        loc,rot=samples[f-1][name]
        loc=loc.copy()
        rot=rot.copy()
        if name=='Body':
            loc.z+=lift
            rot.x+=radians(bow*.65)
        elif name=='Head':
            rot.x+=radians(bow*1.08)
            rot.z+=radians(wave(f,[(1,0),(15,-5),(28,1),(40,11),(49,-1),(56,-12),(73,0)]))
        elif name.startswith('Wing'):
            k=['WingBase','WingMid','WingTip'].index(name.split('.')[0])
            angle=wave(f-k*1.62,flap)
            rot.y=rot.y*(1-u)+u*radians(sign*angle*[1,.50,.285][k])
            rot.z=rot.z*(1-u)+u*radians(sign*wave(f,[(1,4),(15,10),(29,.5),(36,6),(49,4),(73,4)])*[1,.086,-.082][k])
            if k==0:loc.x=(1-u)*loc.x+u*sign*(.06+.17*max(0,angle/21))
        elif name.startswith('Tail'):
            d=['Tail','TailMid','TailTip'].index(name)*2.6
            rot.z+=radians(wave(f-d,[(1,0),(11,-5),(25,9),(37,-7),(50,6),(66,0)]))
            rot.x+=radians(wave(f-d,[(1,0),(14,4),(27,-4),(39,5),(65,0)]))
        elif name.startswith('Ear'):
            rot.y+=radians(sign*wave(f,[(1,0),(14,11),(30,-9),(36,16),(45,-6),(59,0)]))
        elif name.startswith(('Fore','Hind')):
            rot.x+=radians((1 if name.startswith('Fore') else -.42)*wave(f,[(1,0),(13,15),(29,-17),(37,17),(54,-5),(72,0)]))
        p.location=loc
        p.rotation_euler=rot
        for path in ('location','rotation_euler'):p.keyframe_insert(data_path=path,group=name,frame=f)
stage(3)
hero.location=V((4.41,-15.6,7.9))
point(hero,(.35,.21,4.887))
hero.data.ortho_scale=17.614
sc.render.resolution_x=1120
sc.render.resolution_y=910
sc.frame_end=72
sc.render.filepath='//Preview/Rebirth_'
sc.cycles.samples=18
sc.frame_set(33)
B.context.view_layer.update()
right=hero.matrix_world.col[0].xyz
up=hero.matrix_world.col[1].xyz
toward=hero.matrix_world.col[2].xyz
def root(c,n,p):
    o=obj(n,None,c)
    o.location=p
    o.empty_display_size=.055
    return o
def strip(c,n,pts,r,m,axis=(0,0,1),parent=None,closed=False):
    o=effect(tube(n,pts,r,m,axis,5,closed,c))
    if parent:o.parent=parent
    return o
def ring(c,r,w,m,h=0,parent=None):
    return strip(c,'Solar orbit',[(r*cos(a),r*sin(a),h) for a in angles(128)],w,m,parent=parent,closed=True)
def sunwheel(c,center,scale,sky,energy,stop,cycle=48):
    p=root(c,'Solar compass',center)
    if sky:p.rotation_euler=hero.rotation_euler
    pulse(p,[(f,s*scale) for f,s in energy])
    rotor=root(c,'Wheel rotation',(0,0,0))
    rotor.parent=p
    keys(rotor,'rotation_euler',[(1,(0,0,0)),(stop,(0,0,tau*(stop-1)/cycle/6))])
    for r,w,m in [(1,.0039,amber),(.958,.0019,ruby),(.784,.0033,scarlet),(.752,.0018,amber)]:
        ring(c,r,w,m,0,rotor)
    for j,a in enumerate(angles(24)):
        size=.078 if j%3 else .163
        coords=[(r*cos(a+q),r*sin(a+q),.002) for q,r in [(0,.84),(.034,.908),(0,1+size),(-.034,.908)]]
        strip(c,'Kite inlay',coords,.0037,amber if j%3==0 else scarlet,parent=rotor,closed=True)
        pts=[(.873*cos(a+t),.873*sin(a+t),.003) for t in np.linspace(.062,.195,10)]
        strip(c,'Lacquer',pts,.005,scarlet,parent=rotor)
        if j%2==0:
            petal=[(r*cos(a+t),r*sin(a+t),0) for t,r in [(-.24,.667),(-.114,.796),(0,.905),(.114,.796),(.24,.667)]]
            strip(c,'Petal',petal,.0028,amber,parent=rotor)
    return p
def firelight(c,where,name,energy,size,color):
    L=B.data.lights.new(name,'POINT')
    L.color=rgb(color)[:3]
    L.shadow_soft_size=size
    keys(L,'energy',energy)
    return obj_at(c,L,name,where)
def obj_at(c,L,name,where):
    p=obj(name,L,c)
    p.location=where
    return p
def spark(c,pt,velocity,f,life,r):
    particle(c,pt,velocity,f,life,r)
def sparkstar(c,pt,f,sz):
    p=root(c,'Star flare',pt)
    for axis,length in [(up,1),(right,.56)]:
        strip(c,'Ray',[axis*-length,V(),axis*length],[.002,.139,.002],hot,toward,p)
    pulse(p,[(f-4,0),(f,sz),(f+5,0)])
def flare(c,p,dx,dz,sz,start,life):
    holder=root(c,'Flicker',p)
    for k,(w,m) in enumerate([(.155,scarlet),(.084,amber),(.029,hot)]):
        path=[(right*(dx*t+(.21*sin(7.3*t)-.109*sin(t*2*pi))*dz)+up*t*dz)*(1-.147*k)+toward*k*.037 for t in np.linspace(0,1,14)]
        o=sheet('Flame tongue',path,w,m,c,toward)
        o.parent=holder
    pulse(holder,[(start,0),(start+life*.28,sz),(start+life*.63,sz*.75),(start+life,0)])
    keys(holder,'location',[(start,p),(start+life,p+up*.625+right*dx*.51)])
def enhance(s,r,label,first,last,is_cast=False):
    global sc
    sc=s
    B.context.window.scene=s
    parent=group(label+' | Rebirth FX')
    tongues=group(label+' | Wing fire',parent)
    motes=group(label+' | Embers',parent)
    feathers=group(label+' | Falling gold',parent)
    geometry=[o for o in s.objects if o.type=='MESH' and o.parent==r]
    vanes=[ob for ob in geometry if ob.name.startswith(('Streamer','Flight 1 ')) and ('tier 0' in ob.name or ob.name.startswith('Flight'))]
    assert len(vanes)>=24,(label,len(vanes))
    marks={}
    for f in range(first,last+1):
        s.frame_set(f)
        dg=B.context.evaluated_depsgraph_get()
        marks[f]=[]
        for o in vanes:
            ev=o.evaluated_get(dg)
            marks[f].append(ev.matrix_world@ev.data.vertices[-1].co)
    # Detached world-space fire fragments. Mirror the active lifetimes across the Hover seam.
    period=last-first+1
    loop=label=='Hover'
    for f in range(first,last+1,3):
        for j in rng.sample(range(len(vanes)),6 if is_cast else 4):
            p=marks[f][j]
            sg=1 if p.x>0 else -1
            size=rng.uniform(.58,1.24) if is_cast else rng.uniform(.37,.847)
            if vanes[j].name.startswith('Streamer'):size*=.73
            dx=sg*rng.uniform(.165,.643)
            dz=rng.uniform(.692,1.435)
            drift=right*dx+up*rng.uniform(.628,1.83)
            for start in ([f,f-period] if loop and f+16>last else [f]):
                flare(tongues,p,dx,dz,size,start,10)
                for k in range(2):
                    spark(motes,p,drift*(1+.45*k),start,14,.021 if k else .032)
        if f%2:
            q=rng.choice(marks[f])
            particle(feathers,q,(.77 if q.x>0 else -.77,.42,-1.49),f,19,.516,True)
    # Continuous narrow flames grow from the actual animated pinion tips.
    for j,ob in enumerate(vanes):
        sign=1 if marks[first][j].x>0 else -1
        is_tail=ob.name.startswith('Streamer')
        if is_tail and j%2==1:continue
        rootfx=root(tongues,'Filament · '+ob.name,(0,0,0))
        length=rng.uniform(.53,1.079)
        for layer,(color,width) in enumerate([(ruby,.134),(scarlet,.082),(amber,.039),(hot,.009)]):
            path=[]
            for t in np.linspace(0,1,18):
                u=t*(1-.112*layer)
                offset=right*sign*(.28*u+.125*sin(7*u+j*.27)*u)+up*(u*.857+.158*u*sin(u*pi))
                if is_tail:offset=right*(-.314*u+.085*sin(6*u))+up*.663*u
                path.append(offset*length+toward*.033*layer)
            ray=sheet('Incandescent filament',path,width,color,tongues,toward)
            ray.parent=rootfx
        table=[]
        for f in range(first,last+1):
            t=tau*(f-first)/period
            table.append((f,.79+.234*sin(4*t+2.49*j)+.226*cos(2*t+j*.168)))
        if loop:
            marks[last+1]=marks[first]
            table.append((last+1,table[0][1]))
        if first>1:table.insert(0,(first-1,0))
        pulse(rootfx,table)
        keys(rootfx,'location',[(f,marks[f][j]-toward*.083) for f in range(first,last+1+int(loop))])
    for i in range(252 if is_cast else 107):
        a=rng.uniform(0,tau)
        radius=rng.uniform(3.1,6.52)
        f=rng.randint(first,last)
        p=V((.24,0,4.28))+right*(radius*cos(a))+up*(radius*.712*sin(a))-toward*.661
        if i%5==0:sparkstar(motes,p,f,rng.uniform(.082,.186))
        else:spark(motes,p,up*rng.uniform(1,2.2)+right*.84,f-7,21,rng.uniform(.017,.041))
    if label=='Hover':
        sunwheel(parent,(0,0,.035),3.672,False,[(1,.94),(25,1.01),(49,.94)],49)
        firelight(parent,(0,1.36,3.47),'Radiance',[(1,158),(25,384),(49,158)],2,'ff6015')
    if is_cast:
        return parent,marks

shared,marks=enhance(cast,rig,'Cast',1,72,True)
sky=group('Rebirth | Solar seal',shared)
floor=group('Rebirth | Ground runes',shared)
vortex=group('Rebirth | Ascension',shared)
sunwheel(sky,V((-.2,0,5.222))-toward*4.32,3.945,True,[(1,0),(9,.03),(22,.742),(32,1.06),(37,1),(48,.867),(65,0)],73,68)
sunwheel(floor,(0,0,.046),4.27,False,[(1,.68),(12,.76),(30,1.033),(40,.965),(59,.825),(73,.68)],73)
firelight(sky,(-1.2,1.7,5.2),'Solar rim',[(1,144),(23,601),(32,1340),(38,628),(72,144)],1.86,'ff6511')
firelight(floor,(0,-1,1.21),'Ground fire',[(1,61),(20,420),(33,985),(44,137),(72,61)],2,'ff7606')
for i in range(3):
    p=root(vortex,'Orbit '+str(i+1),(0,0,0))
    for k in (0,1):
        ts=np.linspace(.0,1,72)
        pts=[]
        for t in ts:
            a=3.728*t+tau*i/3+.093*k
            radius=3.09-.91*t
            pts.append((radius*cos(a),radius*sin(a),.2+1.678*t+.055*k))
        strip(vortex,'Trailing spiral',pts,[.003+.034*sin(pi*t)**1.24/(1+k) for t in ts],amber if k else scarlet,parent=p)
    pulse(p,[(5,0),(12,1),(23,.868),(31,.201),(34,0)])
    keys(p,'rotation_euler',[(4,(0,0,0)),(34,(0,0,tau*1.227))])
    keys(p,'location',[(4,(0,0,.02)),(24,(0,0,1.965)),(34,(0,0,4.37))])
for j,a in enumerate(angles(64)):
    f=rng.randint(12,27)
    p=V((3.621*cos(a),3.621*sin(a),.082))
    spark(vortex,p,(-1.062*cos(a),-1.062*sin(a),rng.uniform(1.74,3.922)),f-6,16,rng.uniform(.028,.049))
for i,a in enumerate(angles(38)):
    p=V((0,0,5.36))-toward*4.68
    radial=right*cos(a)+up*sin(a)
    cross=up*cos(a)-right*sin(a)
    size=rng.uniform(3.779,6.233)
    streak=sheet('Starburst',[(radial*(2.804+t*(size-2.804))+cross*.061*sin(7*t+.51*i)) for t in np.linspace(0,1,21)],rng.uniform(.013,.044),hot if i%5==0 else amber if i%2 else scarlet,vortex,toward)
    streak.location=p
    pulse(streak,[(30,0),(34,.99),(38,0)])
    sparkstar(vortex,p+radial*size,35+i%4,.181)
    spark(vortex,p+radial*2,radial*size,33,14,.044)
# Branch templates share one rig, action, camera and common casting sequence.
common=list(cast.collection.children)
def variant(name):
    s=B.data.scenes.new(name)
    for c in common:s.collection.children.link(c)
    s.world=cast.world
    s.camera=hero
    s.render.engine='CYCLES'
    s.render.fps=24
    s.render.resolution_x,s.render.resolution_y=1120,910
    s.frame_end=72
    s.render.filepath='//Preview/'+name+'_'
    s.cycles.samples=18
    s.cycles.max_bounces=3
    s.cycles.use_denoising=True
    s.view_settings.look=cast.view_settings.look
    comp=cast.compositing_node_group.copy()
    s.compositing_node_group=comp
    for node in comp.nodes:
        if node.type=='R_LAYERS':node.scene=s
    for f,label in beats[:5]+beats[-2:]:s.timeline_markers.new(label,frame=f)
    return s
one=variant('Rebirth • Single')
one.timeline_markers.new('Impact_1',frame=41)
miss=variant('Rebirth • Miss')
sc=cast
success=group('Rebirth | Cure wave')
one.collection.children.link(success)
bounce=group('Rebirth | Ricochet')
def sigil(c,p,t,step):
    hub=root(c,'Blessing '+str(step),p)
    pulse(hub,[(t-2,0),(t+2,1.17),(t+5,.933),(t+9,.98),(min(t+16,72),0)])
    for r,m in [(.559,aqua),(.651,amber)]:ring(c,r,.019,m,.021,hub)
    holder=root(c,'Restored',V((0,0,.929)))
    holder.parent=hub
    holder.rotation_euler=hero.rotation_euler
    pts=[(.026*16*sin(a)**3,.026*(13*cos(a)-5*cos(2*a)-2*cos(3*a)-cos(4*a)),0) for a in angles(56)]
    strip(c,'Heart flame',pts,.043,pink,parent=holder,closed=True)
    for j in range(2):
        v=V((.142,0,0)) if j else V((0,.142,0))
        strip(c,'Mend',[-v,v],.033,aqua,parent=holder)
    for j,a in enumerate(angles(11)):
        spark(c,p+V((.369*cos(a),.369*sin(a),.14)),(.234*cos(a),.234*sin(a),rng.uniform(.931,1.543)),t,11,.029)
    firelight(c,p+V((0,0,.443)),'Vital spark',[(t-2,0),(t+1,156),(t+11,0)],.76,'50ffab')
def leap(c,start,end,f):
    # A separate moving head and tapering ribbon for each hop.
    dist=end-start
    path=vectorpath([start,start+dist*.35+up*1.64,start+dist*.75+up*1.63,end],32)
    for part in range(8):
        pts=path[part*4:part*4+5]
        for j,material_ in enumerate([scarlet,hot]):
            stripobj=strip(c,'Rebirth pulse',[q-pts[0]+toward*.071*j for q in pts],.066 if not j else .019,material_,toward)
            stripobj.location=pts[0]
            pulse(stripobj,[(f+part-.3,0),(f+part+1,1),(f+part+2,1),(f+part+4,0)])
        spark(c,pts[2],(rng.uniform(-.36,.36),.24,.61),f+part,7,.046)
    o=orb('Sun seed',c,hot)
    keys(o,'location',[(f+k,path[k*4]) for k in range(9)])
    pulse(o,[(f-1,0),(f+1,.214),(f+7,.186),(f+9,0)])
    o.rotation_euler=hero.rotation_euler
cast.frame_set(33)
jewel=next(o for o in hero_group.objects if o.name.startswith('Heart of dawn') and 'Ruby' in o.name)
ev=jewel.evaluated_get(B.context.evaluated_depsgraph_get())
origin=sum((ev.matrix_world@v.co for v in ev.data.vertices),V())/len(ev.data.vertices)

points=[right*x+V((.317,-3.3,.08)) for x in (-3.493,1.004,5.469)]
for j,p in enumerate(points):
    c=success if j==0 else bounce
    leap(c,origin if j==0 else points[j-1]+V((0,0,.87)),p+V((0,0,.817)),33+8*j)
    sigil(c,p,41+8*j,j+1)
for j in range(3):
    spread=ring(success,1,.012 if j else .017,amber if j<2 else scarlet,.088+.01*j)
    keys(spread,'scale',[(32+j,(.021,.021,.021)),(44+j,(5.68,5.68,1)),(48+j,(6.7,6.7,1))])
    keys(spread,'hide_render',[(47+j,False),(48+j,True)])
    keys(spread,'hide_viewport',[(47+j,False),(48+j,True)])
sc=miss
ashes=group('Rebirth | Ashfall')
for j in range(22):
    a=tau*j/22
    p=V((2*cos(a),2*sin(a),3.7+.86*sin(a*3)))
    particle(ashes,p,(2.2*cos(a),.98*sin(a),-2.33),34+j%6,20,.449,True)
for title,label,start in [('Phoenix_03','Hover',1),('Phoenix_03 • Fly','Fly',1),('Transform_To_03','Awakening',40)]:
    s=B.data.scenes[title]
    r=next(o for o in s.objects if o.type=='ARMATURE' and o.animation_data and o.animation_data.action and (label!='Awakening' or o.animation_data.action.name=='Transform_To_03'))
    enhance(s,r,label,start,s.frame_end)
    s.frame_set(10 if start==1 else 52)
for s in (one,miss,cast):
    B.context.window.scene=s
    sc=s
    gpu()
    s.frame_set(49 if s!=miss else 40)
    s.render.resolution_percentage=100
    s['Ability']='Phoenix Rebirth'
    s['Release']=33
    s['Outcome']=s.name.split(' • ')[1]
for s in (one,miss,cast,original,B.data.scenes['Phoenix_03 • Fly'],B.data.scenes['Transform_To_03']):
    s.render.use_compositing=True
    for n in s.compositing_node_group.nodes:
        if n.type=='GLARE':
            n.inputs['Threshold'].default_value=1.321
            n.inputs['Size'].default_value=.763
            n.inputs['Strength'].default_value=3.56
            n.inputs['Saturation'].default_value=1.37
            n.inputs['Tint'].default_value=(1,.562,.203,1)
B.context.view_layer.objects.active=rig
for a in B.context.screen.areas:
    if a.type=='VIEW_3D':
        v=a.spaces.active
        v.use_local_camera=False
        v.camera=hero
        v.region_3d.view_camera_offset=(0,0)
        v.region_3d.view_camera_zoom=10
        v.region_3d.view_perspective='CAMERA'
        v.shading.type='SOLID'
        v.shading.color_type='TEXTURE'
        v.overlay.show_overlays=False
B.data.texts.new('Rebirth | cues').write("""Choose Rebirth • Miss, Single or Chain. Space plays the cast. All three scenes share Phoenix_Rebirth and the same skinned mesh datablocks. One key per frame. The extra key on 73 matches Hover 1. Rebirth FX can be hidden by collection. 33 releases a successful wave, 41, 49, 57 are target cues. The hearts show a successful effect at a placeholder target. Actual target placement is server driven. Existing poses and transformation scenes remain available.""")
assert B.ops.wm.save_as_mainfile(filepath=str(D/'SecretPhoenixPig_Rebirth.blend'),compress=True)=={'FINISHED'}
print('READY',len(cast.objects),len(action.fcurves) if hasattr(action,'fcurves') else len(action.slots),flush=True)
