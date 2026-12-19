def countenance():
    # Longitudinal sweeps follow the pre-existing forehead and cheek volumes.
    def vane(label,ctrl,width,dye,idx=0):
        path=vectorpath(ctrl,11)
        section='FaceVanes'
        o=feather(label,path,width,dye,'Head',kind=section,thin=.46)
        # Place the brightest part of the pigment on the leading ridge rather than on the tip alone.
        if dye in ('Saffron','Cream','Honey','Vanilla','Red'):
            row=3 if dye in ['Cream','Vanilla'] else 0 if dye=='Saffron' else 2 if dye=='Red' else 1
            uv=o.data.uv_layers.active.data
            for l in o.data.loops:
                k=l.vertex_index
                t=min(1,k//8/11) if k<96 else k-96
                ramp={'Saffron':.637,'Honey':.432,'Vanilla':.679,'Cream':.305,'Red':.039}[dye]
                u=ramp+(.971-ramp)*t
                uv[l.index].uv=((idx%4+u)/4,.5+(row+.5+.448*cos(k*pi/4))/8)
            ensure_uv(o)
        return o
    for s,side in sides:
        def leaf(label,points,w,m,i):
            return vane(label+side,[(s*x,y,z) for x,y,z in points],w,m,i)
        # Dark liner follows the tilted upper lid, under a tapered amber crest.
        line('Upper lash'+side,vectorpath([(s*.248,-2.186,2.333),(s*.351,-2.268,2.568),(s*.574,-2.082,2.485),(s*.694,-1.947,2.494)],14),[.009+.022*sin(pi*j/14) for j in range(15)],'Brow')
        for j in range(4):
            x=.187+.05*j
            leaf('Brow mantle',[(x,-2.121+.011*j,2.35+.073*j),(.316,-2.239+.039*j,2.588+.055*j),(.621,-1.994+.005*j,2.449+.082*j),(.843-.052*j,-1.693-.016*j,2.648+.069*j)],.091-.009*j,'Red',j)
        for j,(tx,ty,tz,w) in enumerate([(.832,-1.774,2.656,.056),(.699,-1.899,2.768,.082),(.564,-1.976,2.739,.074),(.427,-2.034,2.717,.054)]):
            leaf('Sunrise brow',[(.201+.008*j,-2.157+.004*j,2.345+.014*j),(.274,-2.214+.015*j,2.56+.047*j),(.501-.042*j,-2.078-.023*j,2.429+.087*j),(tx,ty,tz)],w,'Saffron' if j<3 else 'Honey',3-j)
        # Small central split fans downhill from the foot of the diadem.
        for j in range(4):
            x=.05+j*.089
            leaf('Crown down',[(x*1.33,-1.818+.014*j,2.915-.015*j),(x*1.23,-1.961+.014*j,2.766+.026*j),(x*.828,-2.03+.01*j,2.697+.029*j),(x*.224,-2.053+.005*j,2.574+.011*j)],.072,'Honey' if j<2 else 'Red',j)
        # Flushed temples behind the ivory cheek. Outer silhouette is jagged only near the ear.
        for j,(x,y,z) in enumerate([(1.078,-1.408,2.566),(1.174,-1.467,2.414),(1.203,-1.469,2.263),(1.194,-1.466,2.084),(1.132,-1.49,1.925),(1.044,-1.506,1.762)]):
            u=j/5
            leaf('Facial ruff',[(.512,-1.881-.138*u,2.391-.424*u),(.743,-1.957-.145*u,2.325-.421*u),(.944,-1.727-.234*u,2.276-.556*u),(x*.956,y,z+.053)],.147,'Red' if j<3 else 'Honey',j)
        # Sweep outwards, preserving the rounded silhouette below the eye and the corner of the smile.
        for j in range(6):
            u=j/5
            leaf('Porcelain cheek',[(.382+.087*u,-2.086,2.078-.198*u),(.564,-2.162+.05*u,2.132-.202*u),(.815,-2.078+.039*u,2.061-.253*u),(1.042-.093*u,-1.759-.038*u,2.181-.394*u)],.059+.021*u,'Vanilla',j)
        for j,(tx,ty,tz,w) in enumerate([(1.092,-1.706,2.247,.053),(1.04,-1.813,2.076,.047),(.983,-1.909,1.959,.036)]):
            leaf('Cheek flame',[(.556+.061*j,-2.082+.024*j,2.097-.045*j),(.694+.039*j,-2.181+.039*j,2.132-.041*j),(.894-.018*j,-2.012-.031*j,1.996-.093*j),(tx,ty,tz)],w*.749,'Saffron' if j==1 else 'Vanilla',j)
        earline=vectorpath([(s*.811,-1.421,2.703),(s*1.074,-1.524,2.942),(s*1.315,-1.569,2.924),(s*1.399,-1.628,3.176)],12)
        feather('Ear gilt'+side,earline,.065,'Ember','Ear'+side,kind='FaceVanes',thin=.64)
        # Longer gold-tipped ear edge feathers stay outside the pink cartilage.
        for j in range(4):
            p=vectorpath([(s*(.774+.08*j),-1.259,2.357+.112*j),(s*1.041,-1.472,2.281+.122*j),(s*1.234,-1.486,2.35+.166*j),(s*(1.209+.041*j),-1.45,2.504+.176*j)],10)
            feather('Auricular plume'+side,p,.082,'Ember','Ear'+side,kind='FaceVanes',thin=.384)
    vane('Forelock heart',[(0,-1.866,2.935),(0,-1.99,2.772),(0,-2.074,2.65),(0,-2.111,2.491)],.091,'Honey',1)

def sun_crown():
    def center(q,z,offset=0):
        r=.638+.144*(z-2.91)+offset
        return V((r*sin(q),-1.34-r*cos(q)+.163*(z-2.91),z))
    def rim(q):
        return 2.834+.087*(1-cos(q))+.082*abs(sin(q))**.58-.045*max(0,cos(q))**12
    rows=[]
    for q in angles(120):
        base=rim(q)
        tooth=.267*abs(cos(5*q))**4
        h=.183+tooth
        rows.append([center(q,base+u,r) for u,r in [(0,-.049),(0,.029),(.105,.056),(h,.029),(h+.022,-.033),(.098,-.049)]])
    skin(rings('Crown · tooled band',rows,'Bronze',closed=True),'Head',lambda p,i:.19+.719*min(1,max(0,(p.z-2.831)/.462)))
    for lift,rad in [(0,.033),(.128,.019)]:
        skin(tube('Crown · rolled gold',[center(q,rim(q)+lift,.052) for q in angles(92)],rad,'Gold',(0,0,1),8,True),'Head')
    for s,side in sides:
        for j in range(2):
            base=.044+.762*j
            tip=base+.574
            h=3.541-.075*j
            mid=center(s*tip,h,.029)
            for n,q in enumerate([base+.126,base+1.006]):
                path=vectorpath([center(s*q,rim(q)+.047,.068),center(s*(q+.038),3.158,.106),center(s*(tip-.024),3.283,.054),mid+V((.009*s*n,.005*n,-.021*n))],12)
                line('Crown · flame'+side,path,[.041-.028*k/12 for k in range(13)],'Gold')
            path=[]
            for k in range(18):
                a=k/17*tau*1.13
                r=.161-.017*a
                path.append(center(s*(base+.557+r*cos(a)),3.074+.075*j+r*sin(a),.077))
            line('Crown · arabesque'+side,path,.019,'Gold')
        line('Crown · royal bezel'+side,[(s*.002,-2.069,2.788),(s*.284,-2.061,3.193),(s*.005,-2.027,3.63)],[.033,.045,.033],'Gold')
    gem('Sunstone',0,-2.039,3.193,.206,.305,'Head')
    gem('Crown · star point',0,-2.003,3.702,.073,.133,'Head')
    for obj in list(model.objects):
        if obj.name.startswith('Crown · star point') and obj.data.materials[0]==mats['Ruby']:
            obj.data.materials[0]=mats['Gold']
            shade(obj,lambda p,i:.56+.28*(i%2))
            obj.data.uv_layers.remove(obj.data.uv_layers[0])
            obj.data.uv_layers.active.name='Pigment'
            ensure_uv(obj)
