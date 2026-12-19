legs=['Fore.L','Hind.R','Fore.R','Hind.L']
loops=[['Idle','Walk'],['Idle','Walk'],['Idle','Walk','Walk_Flap'],['Hover','Fly']]
def skeleton():
    arm=B.data.armatures.new(forms[age])
    rig=obj(forms[age]+' • Rig',arm,model)
    active(rig)
    arm.display_type='STICK'
    rig.show_in_front=True
    assert B.ops.object.mode_set(mode='EDIT')=={'FINISHED'}
    def bone(name,p,parent='Body'):
        b=arm.edit_bones.new(name)
        b.head=V(p)*scale
        b.tail=b.head+V((0,.318,0))
        if parent:b.parent=arm.edit_bones[parent]
    bone('Root',(0,0,0),None)
    bone('Body',(0,0,1.371),'Root')
    bone('Head',(0,-.797,1.885))
    for s,side in sides:
        bone('Ear'+side,(s*.676,-1.179,2.71),'Head')
        for d,n in [(-1,'Fore'),(1,'Hind')]:
            bone(n+side,(s*.628,d*.941+.105,.894),'Body' if age==3 else 'Root')
        if age>=2:
            parent='Body'
            for n,t in [('WingBase',0),('WingMid',.375),('WingTip',.706)]:
                bone(n+side,wingpoint(s,t),parent)
                parent=n+side
    bone('Tail',(0,1.49,1.812))
    if age>=2:
        bone('TailMid',(0,2.34,1.588),'Tail')
        bone('TailTip',(0,2.915,1.074),'TailMid')
    assert B.ops.object.mode_set(mode='OBJECT')=={'FINISHED'}
    for name in ['Core','Wings','Legs','Train']:
        bc=arm.collections.new(name)
        for b in arm.bones:
            cat='Legs' if b.name in legs else 'Wings' if b.name.startswith('Wing') else 'Train' if b.name.startswith('Tail') else 'Core'
            if cat==name:bc.assign(b)
    for p in rig.pose.bones:p.rotation_mode='XYZ'
    return rig

def markers():
    sockets={'Chest':('Body',(0,-2.236,.738) if age==3 else (0,-1.96,1.18)),'Underbody':('Body',(0,0,.24))}
    if age>1:
        for s,side in sides:
            sockets['WingBase'+side]=('WingBase'+side,wingpoint(s,0))
            wing=model.objects.get('Flight 1 00'+side)
            candidates=[o for o in model.objects if o.name.startswith('Flight 1 00'+side)]
            tip=max(candidates[0].data.vertices,key=lambda v:v.co.z).co/scale
            sockets['WingTip'+side]=('WingTip'+side,tip)
        tail=next(o for o in model.objects if o.name.startswith('Streamer 06'))
        sockets['TailTip']=('TailTip',tail.data.vertices[-1].co/scale)
    else:sockets['TailTip']=('Tail',(.33,2.13,2.05))
    result={}
    for name,(bone,pos) in sockets.items():
        o=obj('FX_'+name+'_Att',None,socketcol)
        o.empty_display_type='CIRCLE'
        o.empty_display_size=.118
        o.parent=rig
        o.parent_type='BONE'
        o.parent_bone=bone
        point=V(pos)*scale
        o.location=point-rig.data.bones[bone].tail_local
        result[name]=dict(bone=bone,restXYZ=list(point),offsetFromBoneHead=list(point-rig.data.bones[bone].head_local))
    return result

def sample(f,track):
    if f<=track[0][0]:return track[0][1]
    for (a,x),(b,y) in zip(track,track[1:]):
        if f<=b:
            t=(f-a)/(b-a)
            return x+(y-x)*t*t*(3-2*t)
    return track[-1][1]

def play(o,action):
    ad=o.animation_data_create()
    ad.action=action
    ad.action_slot=action.slots[0]

def animate(o,i,clip,actionname):
    tr=clip=='Transform'
    fly=clip=='Fly'
    air=i==3
    walk=clip.startswith('Walk')
    period=24 if walk or fly else 48
    end=72 if tr else period+1
    a=B.data.actions.new(actionname)
    a.use_fake_user=True
    a.slots.new(id_type='OBJECT',name=o.name)
    play(o,a)
    for f in range(1,end+1):
        t=tau*(f-(72 if tr else 1))/period
        breath=cos(t)
        z=(2.794 if fly else 3.143)+.106*breath if air else (.043*(1-cos(2*t)) if walk else .027*(1-breath))
        pitch=9 if fly else -21 if air else 0
        fold=(4 if air else 23)+(4 if not walk else 7)*sin(t)
        beat=((-5.0-7*cos(2*t)) if air else cos(2*t)) if not fly else 21*sin(t)
        if clip=='Walk_Flap':
            beat=26*cos(t)
            fold=18+10*sin(t)
        if tr:
            w=sample(f,[(1,0),(55,0),(68,1)])
            lift=sample(f,[(1,0),(7,-.176),(12,.491),(18,1.116),(28,1.408),(35,1.408),(40,2.653 if air else 1.688),(48,2.847 if air else 1.316),(57,2.932 if air else .705),(63,3.082 if air else -.092),(68,3.12 if air else .021),(72,3.143 if air else 0)])
            z=lift*(1-w)+z*w
            pitch=sample(f,[(1,0),(7,5),(15,-9),(25,0),(35,0),(40,-21 if air else -7),(53,-5),(62,2),(70,pitch)])
            fold=sample(f,[(1,38),(35,38),(40,3 if air else 28),(45,6 if air else 23),(57,17 if air else 38),(70,fold)])*(1-w)+fold*w
            beat=sample(f,[(1,13),(35,13),(40,1),(48,19),(57,-13),(65,0),(72,beat)])*(1-w)+beat*w
        for p in o.pose.bones:
            name=p.name
            s=1 if name.endswith('.L') else -1
            x=y=r=0
            move=(0,0,0)
            if name=='Body':
                move=(0,0,z)
                x=pitch+.77*sin(2*t) if not tr or f>=69 else pitch
                y=(2.1 if walk else .91)*sin(t) if not tr or f>=69 else 0
            elif name=='Head':
                if air:move=(0,.068,.151)
                x=-pitch*.81-(2 if walk else 1.1)*sin(t)
                r=2.21*sin(t) if not tr or f>=69 else 0
            elif name.startswith('Ear'):
                y=s*((6 if walk else 4)*sin(2*t-.74)+(sample(f,[(1,0),(9,14),(18,-12),(28,0),(37,0),(42,12),(50,0)]) if tr else 0))
            elif name in legs:
                j=legs.index(name)
                if air:
                    x=(-28 if j%2==0 else 16)+5*sin(t+j)
                elif tr:
                    move=(0,0,max(0,z-.077)*(1-sample(f,[(1,0),(57,0),(63,1)])))
                    x=sample(f,[(1,0),(9,0),(18,19),(32,12),(42,21),(59,0)])*(-1 if j%2==0 else 1)
                elif walk:
                    u=((f-1)/period+[0,.116,.5,.616][j])%1
                    move=(0,-.244*cos(tau*u),.233*max(0,-sin(tau*u))**2)
            elif name.startswith('Tail'):
                lag={'Tail':0,'TailMid':.58,'TailTip':1.18}[name]
                x=(4.5 if i>=2 else 9)*sin(t-lag)
                r=(4 if i>=2 else 19)*sin(2*t-lag)
                if tr and i>=2:x+=sample(f,[(1,0),(28,10),(35,10),(43,7),(56,0)])*(1 if lag==0 else .32)
            elif name.startswith('Wing'):
                k=['WingBase','WingMid','WingTip'].index(name.split('.')[0])
                r=s*fold*[1,.086,-.082][k]
                tuck=max(0,min(1,(fold-10)/28)) if air and tr else 0
                if air and k==0:move=(s*(.048+.154*max(0,beat/21)+.095*tuck),.114,0)
                y=s*(beat*[1,.39,.21][k]+(4*k*sin(2*t-.51*k) if not tr or f>=69 else 0))
                if tuck:
                    r=s*(fold-25*tuck)*[1,.31,.12][k]
                    y=y*(1-tuck)-s*tuck*[9,21,13][k]
            p.location=move
            p.rotation_euler=tuple(map(radians,(x,y,r)))
            p.keyframe_insert(data_path='rotation_euler',frame=f,group=name)
            p.keyframe_insert(data_path='location',frame=f,group=name)
    return a
