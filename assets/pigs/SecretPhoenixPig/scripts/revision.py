def import_current():
    global saved,precoat
    archive=W/'CURRENT.blend'
    with B.data.libraries.load(str(archive),link=False) as (src,dst):
        dst.collections=['Phoenix_03']
        dst.actions=[n for n in src.actions if n in ['Phoenix_03 • Hover','Phoenix_03 • Fly','Transform_To_03']]
    saved=dst.collections[0]
    saved.name='CURRENT • Original character'
    for action in dst.actions:
        if action:
            action.use_fake_user=True
            action.name='CURRENT • '+action.name
    for o in saved.objects:
        o.name='CURRENT • '+o.name
    with B.data.libraries.load(str(W/'Before_Coverts.blend'),link=False) as (src,dst):
        dst.collections=['Phoenix_03']
        dst.actions=[n for n in src.actions if n in ['Phoenix_03 • Hover','Phoenix_03 • Fly','Transform_To_03']]
    precoat=dst.collections[0]
    precoat.name='BEFORE • Smooth nape'
    for action in dst.actions:
        if action:
            action.name='BEFORE • '+action.name
            action.use_fake_user=True
    for ob in precoat.objects:ob.name='BEFORE • '+ob.name
    return saved

def original_rig():
    old=next(o for o in precoat.objects if o.type=='ARMATURE')
    revised=old.copy()
    revised.name='Phoenix_03 • Rig'
    revised.data=old.data.copy()
    revised.animation_data_clear()
    model.objects.link(revised)
    for p in revised.pose.bones:
        p.matrix_basis=Matrix.Identity(4)
    return revised

def preserve_shape(label):
    original=next(o for o in precoat.objects if o.name.startswith('BEFORE • '+label))
    part=original.copy()
    part.data=original.data.copy()
    part.name=label+' • Refit'
    part.data.materials.clear()
    for layer in list(part.data.uv_layers):
        part.data.uv_layers.remove(layer)
    part.modifiers.clear()
    part.vertex_groups.clear()
    part.animation_data_clear()
    part.parent=None
    part.matrix_world=Matrix.Identity(4)
    part.data.transform(Matrix.Scale(1/scale,4))
    model.objects.link(part)
    return part

def fire_train():
    def bind_train(p,i):
        return weights(['Tail','TailMid','TailTip'],min(1,i//8/20))
    for layer,N in enumerate((9,8,7)):
        for k in range(N):
            u=k/(N-1)*2-1
            r=abs(u)
            sweep=[1,.782,.542][layer]*(1-.089*r+.078*sin(2.11*k+.67*layer))
            root=V((.153*u,1.251+.023*layer,1.802+.089*layer-.054*r))
            hip=V(( .37*u+.18,1.938,1.845+.122*layer))
            turn=V((1.12*u+1.65,2.428+.051*layer,1.473-.611*sweep))
            mid=V((1.063*u+1.357,2.721+.431*sweep,1.804-2.532*sweep+.191*r+.075*sin(k*3.7)))
            c1=mid+(mid-turn)*.606
            c2=V((u*1.62-.333+.48*sin(k*2.359),3.421+.865*sweep-.44*r,1.326-3.408*sweep+.399*r))
            tip=V((u*1.918+.24+.43*sin(k*4.5),3.27+1.917*sweep-.29*r,1.437-2.793*sweep+.532*r+.34*sin(k*1.9)-.453*(u<-.51)))
            path=vectorpath([root,hip,turn,mid],10)+vectorpath([mid,c1,c2,tip],10)[1:]
            feather('Streamer %02d • tier %d'%(k+2,layer),path,(.309-.029*layer)*(.945+.094*sin(2*k+.385)),['Flame','Garnet','Red'][layer],bind_train,(.07,-.91,.43),'Train',layer==0,.254)

    for j in range(7):
        u=(j-3)/3
        root=(.392*u,1.302,1.895-.095*abs(u))
        tip=(.847*u+.695,2.781-.235*u*u,1.152+.236*u*u-.107*(j%2))
        path=vectorpath([root,(.52*u+.124,1.904,2.173),(.681*u+.346,2.512,2.012),tip],11)
        feather('Train covert',path,.203,'Ember' if j%2 else 'Garnet',bind_train,(.1,.76,.76),'Train',False,.273)

def contour():
    for sign,side in sides:
        for j in range(6):
            u=(j+.5)/6
            path=vectorpath([(sign*(.092+.662*u),-1.744+.174*u,1.569+.033*u),(sign*(.203+.638*u),-2.094+.146*u,1.423),(sign*.474*u,-2.214+.119*u,1.193),(sign*(.027+.417*u),-2.164+.183*u,.992+.249*u)],10)
            feather('Ivory bib'+side,path,.128,'Cream','Body',kind='Ruff',thin=.46)
        for row in range(2):
            for j in range(6):
                u=(j+.19*row)/6
                x=.63+.227*sin(pi*u)
                y=-.672+u*1.82
                z=1.754+.089*sin(pi*u)-row*.257
                path=vectorpath([(sign*x,y,z),(sign*1.101,y+.072,z-.034),(sign*1.186,y+.287,z-.271),(sign*(1.041-.17*u),y+.479,z-.448+.379*u)],8)
                feather('Scapular'+side,path,.131,'Garnet' if row==0 else 'Vermilion','Body',(sign,0,0),'Shoulder',thin=.35)
        for k in range(3):
            path=vectorpath([(sign*(.551+.111*k),-1.036,.981),(sign*(.56+.125*k),-1.269,.832),(sign*(.584+.13*k),-1.236,.769),(sign*(.589+.14*k),-1.147,.574+.049*k)],7)
            feather('Fetlock'+side,path,.089,'Ember','Fore'+side,kind='Shoulder',thin=.32)
