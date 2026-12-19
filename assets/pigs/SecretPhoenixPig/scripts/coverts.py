from mathutils.bvhtree import BVHTree
def coat(torso):
    head=next(o for o in model.objects if o.name.startswith('cheeks'))
    # The three masters share a rounded basal chord and a tapered, shallow keeled section.
    masters={'Down':(.51,.151,.032),'Contour':(.675,.198,.039),'Saddle':(.782,.248,.047)}
    rng=random.Random(703)
    def hull(ob,center,radii):
        c,r=V(center),V(radii)
        tree=BVHTree.FromPolygons([v.co/scale for v in ob.data.vertices],[tuple(p.vertices) for p in ob.data.polygons])
        def project(d):
            d=V(tuple(v*k for v,k in zip(d,r))).normalized()
            hit,n,_,_=tree.ray_cast(c+d*3.4,-d,5)
            assert hit is not None
            if n.dot(d)<0:n=-n
            return hit,n
        return project
    skull=hull(head,(0,-1.21,2.16),(1.008,.914,1.018))
    trunk=hull(torso,(0,.214,1.372),(1.094,1.624,1.097))
    count={}
    def scale_leaf(region,master,track,bone,brightness=1,fat=1.,petite=False):
        length,width,depth=masters[master]
        width*=fat*rng.uniform(.96,1.07)
        lift=rng.uniform(.092,.136)*(.84 if master=='Down' else 1.05)
        skew=rng.uniform(-.078,.078)
        if petite:
            lift*=.53
            depth*=.73
        points=[track(t) for t in [0,.102,.276,.48,.677,.864,1]]
        rows=[]
        for k,(p,n) in enumerate(points):
            t=[0,.102,.276,.48,.677,.864,1][k]
            tangent=points[min(6,k+1)][0]-points[max(0,k-1)][0]
            a=tangent.cross(n).normalized()
            b=a.cross(tangent.normalized())
            w=width*[.16,.66,.949,1,.787,.425,.025][k]
            h=depth*[.213,.725,1,.96,.85,.493,.075][k]
            foot=-.051*(1-t)**6+lift*t**1.04+.023*sin(pi*t)
            row=[]
            for q in angles(8):
                x=w*(cos(q)+skew*cos(q)**2)
                camber=h*(.75*sin(q)+.41*max(0,sin(q))**8)-.79*x*x
                row.append(p+a*x+b*(camber+foot))
            rows.append(row)
        tag=region+' · '+master+' %02d'%count.get(region,0)
        count[region]=count.get(region,0)+1
        o=rings(tag,rows,['Ember','Garnet','Red','Cream'][brightness])
        skin(o,bone,None,region)
        vane_uv(o,len(rows),brightness*4+rng.randint(0,3))
        ensure_uv(o)
        o['Master']=master
    # Trail parted at the crest, opening behind each pinna. Geodesic-like rows on the skull.
    for row,(a0,n,extent) in enumerate([(-.088,4,1.79),(.194,7,1.73),(.495,10,1.43),(.802,12,1.42),(1.121,13,1.58),(1.431,14,1.746),(1.761,13,1.817),(2.083,11,1.686)]):
        for j in range(n):
            b0=((j+.5+(row%2-.5)*.42)/n*2-1)*extent
            a=a0+.036*cos(b0*3)+rng.uniform(-.032,.032)
            length=rng.uniform(.497,.577)
            def curve(t):
                phi=a+length*t
                theta=b0+.095*t*sin(1.55*b0)
                return skull((sin(phi)*sin(theta),sin(phi)*cos(theta),cos(phi)))
            scale_leaf('Nape','Down',curve,'Head',(1 if (j+2*row)%4 else 0) if row<5 else 2,1.08)
    # Sweep to the croup, wider on the flanks and angled back into the central train.
    for row,(a0,n) in enumerate([(-.858,9),(-.586,11),(-.309,12),(-.05,12),(.195,12),(.462,11),(.721,9),(.993,7),(1.231,5)]):
        for j in range(n):
            b0=((j+.5+(row%2-.5)*.447)/n*2-1)*1.966
            a=a0+.039*cos(3*b0)+rng.uniform(-.021,.021)
            length=rng.uniform(.424,.491)+max(0,a)*.035
            def curve(t):
                phi=a+length*t
                theta=b0+(.163 if row<=4 else -.221)*t*sin(b0)
                return trunk((sin(theta)*cos(phi),sin(phi),cos(theta)*cos(phi)))
            scale_leaf('Saddle' if row<5 else 'Haunch','Contour' if row<5 else 'Saddle',curve,'Body',0 if (j+row*2)%5==0 else 1 if row%2 else 2,1.16)
    # Contour around each side of the tail base and the lower haunch.
    for s,side in sides:
        for row in range(2):
            for j in range(4):
                az=.041+.318*j+.118*row
                h=.994+.31*row+.194*sin(az)
                def curve(t):
                    a=h+t*.679
                    b=az-.159*t+.068*sin(t*pi)
                    return trunk((s*sin(a)*sin(b),sin(a)*cos(b),cos(a)))
                scale_leaf('Crupper','Saddle',curve,'Body',row+1,1.013)
        # Scapulohumeral fan. Root and outer coverts follow the same shoulder pivot.
        for row in range(2):
            for j in range(6):
                t=j/5
                x=.784+.069*row+.014*sin(5*t)
                z=1.911-.39*t+.064*row
                y=-.028+.659*t+.052*row
                root=trunk((x,y*.8-.13,z-1.37))[0]
                root.x=abs(root.x)*s
                root-=V((.084*s,.025,.035))
                tip=V((s*(1.58+.415*row-.219*t),.013+.926*t+.119*row,2.596-.984*t+.199*row))
                path=vectorpath([root,root+V((s*.216,.226,.198)),tip+V((-s*.201,.074,-.142)),tip],8)
                feather('Shoulder covert'+side,path,.194 if row==1 else .177,'Red' if row==0 else 'Garnet','WingBase'+side,(0,1,.3),'Wing'+side,thin=.29)
    # Countershading along the lower ribs, belly and rump. Leave the base of each hoof clean.
    for row in range(8):
        a0=-1.161+.302*row
        n=[6,8,9,10,10,10,9,8][row]
        for j in range(n):
            b0=pi+((j+.5+(row%2-.5)*.42)/n*2-1)*1.579
            def curve(t):
                a=a0+t*.512-.072*sin(b0*3)
                b=b0-.147*sin(b0-pi)*t
                return trunk((sin(b)*cos(a),sin(a),cos(b)*cos(a)))
            scale_leaf('Belly','Contour',curve,'Body',3 if abs(b0-pi)<1.08 and row<7 else 0 if (row+j)%3 else 2,1.04)
    for s,side in sides:
        # Layer the bib into the sternum following the sloping breastplate.
        for row in range(3):
            for j in range(5):
                u=(j+.24+.35*(row%2))/5
                z0=1.439-.259*row+.161*u
                def chest(t):
                    x=s*(.764*u-.139*t*u)
                    z=z0-.457*t
                    y=-1.92+.782*u*u+.317*row+.468*t-.119*sin(pi*t)
                    n=V((s*.638*u,-1,-.913)).normalized()
                    return V((x,y,z)),n
                scale_leaf('Brisket','Down',chest,'Body',3 if u<.785 else 0,1.056)
        for fore,title in [(-1,'Fore'),(1,'Hind')]:
            bone=title+side
            leg=next(o for o in model.objects if o.name.startswith('Hock '+bone))
            limb=hull(leg,(s*.628,fore*.941+.105,.727),(.307,.362,.639))
            for row in range(3):
                for j in range(8):
                    phi=(j+.478*(row%2))*pi/4
                    def sweep(t):
                        a=phi+s*.148*sin(t*1.539)
                        b=.563-row*.427-.776*t+.061*cos(phi*3)
                        return limb((cos(a)*cos(b),sin(a)*cos(b),sin(b)))
                    scale_leaf('Leg '+bone,'Down',sweep,bone,3 if row==2 else (0 if row==1 else 1+(j%2)),.858,True)
        # Fine subauricular tufts against the cheek, clear of the eye, snout and inner pinna.
        for row in range(3):
            for j in range(4):
                a0=1.555+.278*row+.043*sin(j)
                b0=1.314+.195*j+.112*(row%2)
                def sweep(t):
                    a=a0+t*.461
                    b=b0-.291*t
                    return skull((s*sin(a)*sin(b),sin(a)*cos(b),cos(a)))
                scale_leaf('Jaw'+side,'Down',sweep,'Head',3 if row>0 else 0,1.063,True)
    if 'space' not in args and (W/'spacing.json').is_file():
        for name,offset in json.loads((W/'spacing.json').read_text()).items():
            part=model.objects[name]
            for v in part.data.vertices:v.co+=V(offset)
            part.data.update()
    print('COVERAGE',count,flush=True)
