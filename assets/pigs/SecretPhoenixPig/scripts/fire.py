def fx_setup():
    global fx,hot,amber,scarlet,soft,randomizer
    fx={n:group(n) for n in ['Sparks','Fire_Cocoon','Reveal_Burst','Ground_Shockwave','Feather_Trail','Body_Aura']}
    randomizer=random.Random(9345+age)
    hot=material('Spark core','ffe57f',e=8.5)
    amber=material('Marigold','ff8b12',e=5.6)
    scarlet=material('Solar flare','ff3907',e=3.7)
    soft=material('Burnished ember','ed2005',e=2.53)

def effect(o):
    o.visible_diffuse=False
    o.visible_shadow=False
    o.visible_glossy=False
    return o

def pulse(o,table):
    keys(o,'scale',[(f,(r,)*3) for f,r in table])

def orb(n,c,m):
    return effect(ball(n,(0,0,0),(.59,.59,1.46),m,6,4,c))

def scale3(r):
    return (r,)*3

def particle(c,origin,delta,birth,life,width,feathered=False):
    rng=randomizer
    if feathered:
        path=vectorpath([(0,0,0),(-.17,.02,.28),(.36,0,.56),(.24,0,1)],9)
        rows=[]
        for j,p in enumerate(path):
            r=.008+.152*sin(pi*j/9)
            rows.append([p+V((r*cos(t),.29*r*sin(t),0)) for t in angles(6)])
        o=effect(rings('Fire vane',rows,scarlet,c))
        o.data.materials.append(amber)
        for poly in o.data.polygons:
            if min(poly.vertices)>29:poly.material_index=1
    else:o=orb('Cinder',c,rng.choice((amber,amber,scarlet,hot)))
    p=V(origin)
    shift=V(delta)
    lift=V((0,0,.181 if feathered else .058))
    end=birth+life
    pulse(o,[(birth-1,0),(birth+1,width),(birth+life*.55,width*.76),(end,0)])
    keys(o,'location',[(birth,p),(birth+life*.46,p+shift*.52+lift),(end,p+shift)])
    a=rng.uniform(-2,2)
    keys(o,'rotation_euler',[(birth,(.08,a,0)),(end,(.67,a+2.71,.74))])

def sheet(n,path,w,m,c,normal,thickness=.13):
    pts=list(map(V,path))
    rows=[]
    for i,p in enumerate(pts):
        a=i/(len(pts)-1)
        tangent=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        side=tangent.cross(V(normal)).normalized()
        if side.length<.1:side=tangent.orthogonal().normalized()
        depth=tangent.cross(side)
        r=w*(.013+sin(a*pi)**.78*(1+.217*sin(a*17)))
        rows.append([p+(side*cos(t)+depth*(thickness*sin(t)))*r for t in angles(6)])
    return effect(rings(n,rows,m,c))

def afterglow(i,o,clip,first,last):
    rng=randomizer
    moving=clip in ['Walk','Walk_Flap','Fly']
    speed=.04 if clip!='Fly' else .107
    if moving:
        travel=obj('Path • world movement',None,studio)
        o.parent=travel
        start=(last-1)*speed*.5
        for f in range(1,last+1):
            dy=start-speed*(f-1)
            travel.location=(0,dy,0)
            travel.keyframe_insert(data_path='location',frame=f)
            hero.location.y=-12+dy
            hero.keyframe_insert(data_path='location',frame=f)
    for f in range(first,last+1):
        sc.frame_set(f)
        if i==0:continue
        if (f-first)%([1,5,3,2][i])==0:
            center=o.matrix_world@o.pose.bones['Body'].head
            a=rng.uniform(-.57,3.656)
            pos=center+V((1.287*cos(a),1.46*sin(a),rng.uniform(-.75,.66)))
            particle(fx['Sparks'],pos,(.21*cos(a),.24,.918),f,17,.027)
        if i>=2 and (moving or clip=='Transform' or i==3) and (f-first)%4==0:
            side='.L' if ((f-first)//4)%2 else '.R'
            b=o.pose.bones['WingTip'+side]
            pos=o.matrix_world@b.head
            particle(fx['Feather_Trail'],pos,(rng.uniform(-.53,.53),.57,-1.41),f,21,.42,True)
            particle(fx['Sparks'],pos,(.14,.41,-.44),f,16,.039)
        if i==3 and (f-first)%2==0:
            a=rng.uniform(-.19,3.355)
            center=o.matrix_world@o.pose.bones['Body'].head
            pos=center+V((1.31*cos(a),1.43*sin(a),-.75))
            pts=[(.18*sin(8*t+a)*t, .186*t,1.31*t) for t in np.linspace(0,1,15)]
            flame=sheet('Rising wisp',pts,rng.uniform(.098,.171),rng.choice([amber,scarlet,soft]),fx['Body_Aura'],(0,-1,0))
            pulse(flame,[(f-1,0),(f+3,.72),(f+7,.46),(f+13,0)])
            keys(flame,'location',[(f,pos),(f+13,pos+V((.15*cos(a),.116,1.44)))])

def core_material():
    m=material('Incandescent shell','ff4f05',e=1)
    nt=m.node_tree
    node=nt.nodes.new
    uv=node('ShaderNodeTexCoord')
    noise=node('ShaderNodeTexNoise')
    ramp=node('ShaderNodeValToRGB')
    noise.inputs['Scale'].default_value=5.8
    noise.inputs['Detail'].default_value=5
    noise.inputs['Distortion'].default_value=.58
    noise.noise_dimensions='4D'
    keys(noise.inputs['W'],'default_value',[(18,0),(41,1.15)])
    ramp.color_ramp.elements[0].color=(.27,.003,.0001,1)
    ramp.color_ramp.elements[1].color=(8,3,.06,1)
    for fac,col in [(.31,(.212,.002,.0001,1)),(.47,(.611,.059,.001,1)),(.585,(2.66,.382,.002,1)),(.672,(6.7,2.886,.082,1))]:
        ramp.color_ramp.elements.new(fac).color=col
    uv.location=(-930,250)
    noise.location=(-710,250)
    ramp.location=(-432,250)
    nt.links.new(uv.outputs['Generated'],noise.inputs['Vector'])
    nt.links.new(noise.outputs[0],ramp.inputs[0])
    nt.links.new(ramp.outputs[0],bs(m).inputs['Emission Color'])
    return m

def fitted(source,dest):
    points=[]
    for f,obs in [(28,source)]+[(j,dest) for j in range(29,36)]:
        sc.frame_set(f)
        dg=B.context.evaluated_depsgraph_get()
        for ob in obs:
            ev=ob.evaluated_get(dg)
            me=ev.to_mesh()
            coords=np.empty(3*len(me.vertices),'f')
            me.vertices.foreach_get('co',coords)
            points.append(coords.reshape(-1,3))
            ev.to_mesh_clear()
    points=np.vstack(points)
    center=(points.max(0)+points.min(0))/2
    r=np.ptp(points,axis=0)/2
    r[0]=max(r[0],r[1]*.821,r[2]*.905)
    r[2]=max(r[2],r[0]*1.152)
    r*=np.max(np.linalg.norm((points-center)/r,axis=1))*1.062
    radius=float(np.max(np.linalg.norm((points-center)/r,axis=1)))
    assert radius<.96
    print('SHELL',age,center,r,radius,flush=True)
    return V(center),V(r),radius

def cocoon(i,normal,target):
    C=fx['Fire_Cocoon']
    center,r,inside=fitted(normal,target)
    sc['Containment maximum']=inside
    sc['Shell radii']=list(r)
    sc['Shell center']=list(center)
    m=core_material()
    rng=randomizer
    for s in [-1,1]:
        rows=[]
        for j in range(25):
            t=(.001+(pi-.002)*j/24)
            rows.append([(s*max(.00001,sin(t)*cos(a))-.008*s,sin(t)*sin(a),cos(t)) for a in np.linspace(-pi/2,pi/2,33)])
        o=effect(rings('Cocoon • hemisphere',rows,m,C))
        o.location=center
        keys(o,'scale',[(f,r*v) for f,v in [(18,0),(21,.29),(25,.875),(28,1),(35,1),(36,1.015),(38,.74),(40,0)]])
        keys(o,'location',[(35,center),(37,center+V((s*.48*r.x,0,0))),(40,center+V((s*r.x*1.51,0,.21)))])
    for j in range(39):
        a0=j*2.39996
        phi=rng.uniform(-1.47,.941)
        pts=[]
        for u in np.linspace(0,1,29):
            a=a0+u*2.536
            h=phi+u*.56+.057*sin(13*u+a0)
            v=1.035+.049*sin(8*u+a0)+.079*u
            pts.append((v*cos(h)*cos(a),v*cos(h)*sin(a),v*sin(h)))
        o=sheet('Flame spiral %02d'%j,pts,rng.uniform(.018,.061),[hot,amber,scarlet,soft][j%4],C,(0,0,1))
        o.location=center
        keys(o,'scale',[(f,V((max(r.x,r.y)*v,max(r.x,r.y)*v,r.z*v))) for f,v in [(16+j%6,0),(24,.75),(28,1),(35,1.026),(38,1.167),(40,0)]])
        keys(o,'rotation_euler',[(16,(0,0,-3.7)),(28,(0,0,.11)),(40,(0,0,5.39))])
    for j in range(4):
        pts=[]
        for u in np.linspace(0,1,56):
            a=u*tau*1.21+j*1.57
            pts.append((cos(a)*(1.53+.36*u),sin(a)*(1.53+.36*u),2.24*u))
        o=sheet('Ignition',pts,.031+j*.007,[amber,hot,scarlet,amber][j],C,(0,0,1))
        keys(o,'location',[(8,(0,0,.02)),(16,(0,0,.53)),(24,(0,0,2.51))])
        keys(o,'rotation_euler',[(7,(0,0,0)),(25,(0,0,6.41))])
        pulse(o,[(7+j,0),(14,.968),(21,1.123),(26,0)])
    for j in range(32+i*12):
        a=rng.random()*tau
        t=8+j%16
        o=orb('Spiral mote',fx['Sparks'],rng.choice((hot,scarlet,amber)))
        pulse(o,[(t,0),(t+3,.028),(t+9,.013),(t+14,0)])
        keys(o,'location',[(t+k,(1.83*cos(a+k*.239),1.83*sin(a+k*.239),.015+.157*(t-8)+.231*k)) for k in range(15)])
    glow=B.data.lights.new('Sun ignition','POINT')
    glow.color=(1,.295,.037)
    light=obj('First light',glow,fx['Reveal_Burst'])
    light.location=(0,-2,2.34)
    glow.shadow_soft_size=1.53
    keys(glow,'energy',[(1,0),(10,28),(27,497),(35,640),(37,1808*i),(39,89),(43,0)])
    for j in range(12+i*9):
        a=j*2.399
        r0=rng.uniform(.64,.99)*[0,3.12,4.26,5.64][i]
        curve=[]
        for u in np.linspace(0,1,17):
            r1=r0*(.179+.821*u)
            theta=a+.089*sin(u*11+a)+.196*u
            curve.append((r1*cos(theta),.213*sin(12*u+a),r1*sin(theta)))
        o=sheet('Solar plume',curve,rng.uniform(.037,.128),[amber,hot,scarlet,soft][j%4],fx['Reveal_Burst'],(0,-1,0))
        o.location=(0,1.17,2.94)
        pulse(o,[(35,0),(37,.53),(40,1),(43,.921),(46+j%4,0)])
    for j in range(58*i):
        a=tau*rng.random()
        delta=V((cos(a),rng.uniform(-.49,.66),sin(a)))
        start=V((0,.33,2.87))+delta*1.262
        particle(fx['Sparks'],start,delta*rng.uniform(1.16,2.123+i*.749),rng.randint(35,42),rng.randint(9,22),rng.uniform(.014,.063))
    if i==3:
        for k in range(4):
            pts=[]
            for t in angles(132):
                q=1+.015*sin(11*t+k)+.009*cos(19*t)
                pts.append((q*cos(t),q*sin(t),.007*sin(13*t)))
            ring=effect(tube('Impact wave',pts,.006+k*.002,[hot,amber,scarlet,soft][k],(0,0,1),6,True,fx['Ground_Shockwave']))
            ring.location.z=.062
            pulse(ring,[(45+k,0),(52+k,3.892),(58+k,5.624),(63+k,6.403)])
            keys(ring,'hide_render',[(57+k,False),(58+k,True)])
            keys(ring,'hide_viewport',[(57+k,False),(58+k,True)])
        for j in range(52):
            a=j*2.399
            p=V((cos(a),sin(a),0))
            particle(fx['Ground_Shockwave'],p*2.1,p*2.01+V((0,0,rng.uniform(.19,1.01))),rng.randint(47,53),11,.061)
