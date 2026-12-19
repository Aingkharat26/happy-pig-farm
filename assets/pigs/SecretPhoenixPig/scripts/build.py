import bpy as B
import bmesh
import os, sys, math, random, json
import numpy as np
from math import sin,cos,pi,radians,sqrt,exp
from pathlib import Path
from mathutils import Vector as V, Matrix
W=Path(__file__).resolve().parent
D=Path(os.getenv('PHOENIX_OUT',W.parents[1]/'outputs'/'SecretPhoenixPig'))
D.mkdir(exist_ok=True,parents=True)
for folder in ('FBX','Preview','Textures'):
    (D/folder).mkdir(exist_ok=True)
args=sys.argv[sys.argv.index('--')+1:]
assert B.app.background
B.ops.wm.read_factory_settings(use_empty=True)
B.context.preferences.filepaths.save_version=0
tau=2*pi
forms=['Normal_Pig','Phoenix_01','Phoenix_02','Phoenix_03']
sizes=[1,1,1.115,1.16]
sides=[(1,'.L'),(-1,'.R')]
def module(name):
    file=W/(name+'.py')
    exec(compile(file.read_text(encoding='utf-8-sig'),str(file),'exec'),globals())

def scene(name):
    global sc
    sc=B.data.scenes.new(name)
    B.context.window.scene=sc
    sc.render.fps=24
    sc.frame_start=1
    sc.frame_end=72
    return sc

def group(n,parent=None):
    c=B.data.collections.new(n)
    (parent or sc.collection).children.link(c)
    return c

def obj(n,d,c):
    ob=B.data.objects.new(n,d)
    c.objects.link(ob)
    return ob

def active(o):
    for ob in list(B.context.selected_objects):
        ob.select_set(False)
    o.select_set(True)
    B.context.view_layer.objects.active=o

def apply(o,t,**kw):
    m=o.modifiers.new(t,t)
    for k,v in kw.items():
        setattr(m,k,v)
    active(o)
    assert B.ops.object.modifier_apply(modifier=m.name)=={'FINISHED'}

def rgb(h):
    return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)

def bs(m):
    return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')

def material(n,h,rough=.44,metal=0,e=0):
    m=B.data.materials.new(n)
    m.diffuse_color=rgb(h)
    p=bs(m)
    for key,val in [('Base Color',rgb(h)),('Metallic',metal),('Roughness',rough),('Emission Color',rgb(h)),('Emission Strength',e)]:
        p.inputs[key].default_value=val
    return m

ramps={
 'Rose':'df7c75 f9988a ffc3ae ffd7c2','Peach':'f8ac8b ff9c66 ffd077 f76b24 df3421',
 'Cinder':'ffd69a ffad47 f9751b c72d12 96241d','Velvet':'ffe2ac ffb154 e14b13 9c1422 680e23',
 'Cheek':'fff2d2 ffd48d ef7831 c43515 93201c','Nose':'8a2834 dc5b59 ff827c ff9d8c',
 'Petal':'a93639 e86d5d ffa292 ffc7ad','Gold':'a54610 fcb337 ffe079 ffa12f',
 'Bronze':'80330b c87212 ffb638','Ruby':'48001c ae0418 e10a12 ff4126','Shoe':'431e20 81392b a35438',
 'White':'fff7d8','Ink':'190f17','Brow':'733129','Iris':'6b260c f27c14 ffcb3d','Smile':'4b1017',
 'Tongue':'e44952 ff8673','Blush':'ff776d','Flame':'610822 951321 b01c14 e0390f f9700c ffa21b ffd646',
 'Garnet':'6c1321 b01a14 db3914 fb7014 ffb525','Saffron':'c2310a ff8412 ffc534 fff39d',
 'Ember':'950d1b b4230c e3420a f7830e ffd241','Light':'ff9b12 ffda47 fff1ac','Red':'98152a e22e11 f96c17',
 'Vermilion':'b53318 f95d17 ffb03c','Cream':'ffb354 ffde95 fff4cc'}
atlas=B.data.images.new('Phoenix • Pigment',width=1024,height=1024)
pixels=np.ones((1024,1024,4),'f')
mats={}
for i,(name,keys) in enumerate(ramps.items()):
    colors=keys.split()
    stops=np.array([[int(h[j:j+2],16)/255 for j in [0,2,4]] for h in colors])
    for j in range(3):
        pixels[32*i:32*(i+1),:,j]=np.interp(np.linspace(0,1,1024),np.linspace(0,1,len(stops)),stops[:,j])
    m=material(name,colors[len(colors)//2],.2 if name in ['Ruby','Ink','Iris'] else .38,.65 if name in ['Gold','Bronze'] else 0,{'Light':1.42,'Ruby':.42,'White':.21}.get(name,0))
    mats[name]=m
    t=m.node_tree.nodes.new('ShaderNodeTexImage')
    t.image=atlas
    t.location=(-365,256)
    m.node_tree.links.new(t.outputs[0],bs(m).inputs['Base Color'])
B.data.images.remove(atlas)
module('pigment')

def mesh(n,verts,faces,m,c=None,smooth=True):
    data=B.data.meshes.new(n)
    data.from_pydata(verts,[],faces)
    data.update()
    bm=bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bm.calc_volume(signed=True)<0:
        bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    data.materials.append(mats[m] if isinstance(m,str) else m)
    for p in data.polygons:
        p.use_smooth=smooth
    return obj(n,data,c or model)

def rings(n,rows,m,c=None,closed=False,smooth=True):
    a,b=len(rows),len(rows[0])
    verts=[tuple(p) for row in rows for p in row]
    faces=[]
    for i in range(a if closed else a-1):
        for j in range(b):
            h=(j+1)%b
            k=(i+1)%a
            faces.append((i*b+j,i*b+h,k*b+h,k*b+j))
    if not closed:
        for k in (0,a-1):
            verts.append(tuple(sum(map(V,rows[k]),V())/b))
            faces.extend([(len(verts)-1,k*b+j,k*b+(j+1)%b) for j in range(b)])
    return mesh(n,verts,faces,m,c,smooth)

def angles(n):
    return [i*tau/n for i in range(n)]

def ball(n,p,r,m,u=16,v=10,c=None):
    rows=[]
    for j in range(1,v+1):
        a=pi*(j-.83)/(v-.66)
        rows.append([(p[0]+r[0]*sin(a)*cos(t),p[1]+r[1]*sin(a)*sin(t),p[2]-r[2]*cos(a)) for t in angles(u)])
    return rings(n,rows,m,c)

def tube(n,path,r,m,axis=(0,1,0),steps=8,closed=False,c=None):
    pts=list(map(V,path))
    rows=[]
    for i,p in enumerate(pts):
        d=(pts[(i+1)%len(pts) if closed else min(len(pts)-1,i+1)]-pts[i-1 if closed else max(i-1,0)]).normalized()
        a=d.cross(V(axis)).normalized()
        if a.length<.01:
            a=d.orthogonal().normalized()
        b=d.cross(a)
        radius=float(r[i]) if hasattr(r,'__len__') else r
        rows.append([p+(a*cos(q)+b*sin(q))*radius for q in angles(steps)])
    return rings(n,rows,m,c,closed)

def shade(o,func=None):
    d=o.data
    uv=d.uv_layers.new(name='Pigment')
    values=[func(v.co,v.index) if func else .55+.13*sin(v.co.z*6+v.co.y*3) for v in d.vertices]
    for p in d.polygons:
        m=d.materials[p.material_index]
        row=list(mats.values()).index(m)
        for li in p.loop_indices:
            v=d.loops[li].vertex_index
            u=max(.005,min(.995,values[v]))
            uv.data[li].uv=(u+.0027*cos(v*2.397),(row+.5+.29*sin(v*2.397))/64)

def ensure_uv(o):
    data=o.data
    uv=data.uv_layers.active.data
    for p in data.polygons:
        indices=list(p.loop_indices)
        points=[uv[k].uv.copy() for k in indices]
        area=sum(v.x*w.y-v.y*w.x for v,w in zip(points,points[1:]+points[:1]))
        if abs(area)<1e-9:
            center=sum(points,V((0,0)))/len(points)
            for k,t in zip(indices,angles(len(points))):
                uv[k].uv=center+V((.00096*cos(t),.00096*sin(t)))

def skin(o,b='Body',paint=None,kind=None):
    shade(o,paint)
    ensure_uv(o)
    o.data.transform(Matrix.Scale(scale,4))
    o.parent=rig
    o.modifiers.new('Flight • Skin','ARMATURE').object=rig
    if callable(b):
        groups={}
        for v in o.data.vertices:
            for bone,w in b(v.co/scale,v.index):
                if w<.00001:continue
                if bone not in groups:groups[bone]=o.vertex_groups.new(name=bone)
                groups[bone].add([v.index],float(w),'REPLACE')
    else:
        o.vertex_groups.new(name=b).add(list(range(len(o.data.vertices))),1,'REPLACE')
    o['section']=kind or ('Face' if b=='Head' else 'Body')
    return o

def line(n,path,r,m,b='Head',axis=(0,1,0)):
    return skin(tube(n,path,r,m,axis),b)

def vectorpath(points,steps):
    a,b,c,d=map(V,points)
    return [a*(1-t)**3+b*(3*t*(1-t)**2)+c*(3*t*t*(1-t))+d*t**3 for t in [i/steps for i in range(steps+1)]]

def feather(n,path,width,m,b,axis=(0,-1,0),kind='Plume',lit=False,thin=.24):
    path=list(map(V,path))
    whole=len(path)-1
    rows=[]
    for j,p in enumerate(path):
        t=j/whole
        tangent=(path[min(whole,j+1)]-path[max(0,j-1)]).normalized()
        across=tangent.cross(V(axis)).normalized()
        normal=across.cross(tangent)
        if age==3 and kind.startswith(('Wing','Train')):
            if kind=='Train':
                lateral=V((1,.05,.031))
                across=(lateral-tangent*tangent.dot(lateral)).normalized()
            else:
                across=tangent.cross(V((0,-1,-.161-.242*t))).normalized()
            twist=.17*t*t*sin(whole*.137+len(n))+.134*t
            across=Matrix.Rotation(twist,3,tangent)@across
            normal=across.cross(tangent)
            widthfactor=.58 if n.startswith('Mantle') else .713
            w=width*(1.226 if kind.startswith("Wing") else 1.04)*(.021+sin(pi*t)**widthfactor*(1.192-.31*t))
            rows.append([p+across*(w*(cos(a)+.112*cos(a)**2))+
              normal*(w*thin*(sin(a)+.259*sin(a)**7)) for a in angles(8)])
            continue
        w=width*(.026+sin(pi*t)**.76*(1.13-.24*t))
        rows.append([p+across*(w*cos(a))+normal*(thin*w*sin(a)) for a in angles(8)])
    if age==3 and kind.startswith('Wing'):
        for k,ring in enumerate(rows):
            s=1 if path[k].x>0 else -1
            t=k/whole
            lo=min(s*p.x for p in ring)
            droop=max(0,1.99-path[k].z)
            sweep=max(0,path[k].y-.112)
            target=1.144+.224*droop+.174*sweep+.068*t
            push=max(0,target-lo)*(1-(max(0,1-t/.297))**1.46)
            for p in ring:p.x+=push*s
    o=rings(n,rows,{'Vanilla':'Cream','Honey':'Saffron'}.get(m,m))
    if lit and age!=3:
        o.data.materials.append(mats['Light'])
        for f in o.data.polygons:
            if min(f.vertices)>=8*(whole-1) and 0 not in f.vertices:f.material_index=1
    def color(v,i):
        return (.021+.946*((i//8)/whole)**1.51+.066*sin(i%8*pi/4)) if i<len(rows)*8 else float(i-len(rows)*8)
    skin(o,b,color,kind)
    if age==3 and kind.startswith(('Wing','Train','Ruff','FaceVanes','Shoulder')):
        row={'Flame':0,'Ember':0,'Garnet':1,'Saffron':0,'Cream':3}.get(m,2)
        vane_uv(o,len(rows),row*4+sum(map(ord,o.name))%4)
        ensure_uv(o)
        if lit and sum(map(ord,n))%3==0:
            o.data.materials.append(mats['Light'])
            for f in o.data.polygons:
                if min(f.vertices)>=8*(whole-1) and f.index%8 in (1,2):f.material_index=1
    return o

def sdf(name,m,target):
    if age==3:
        part=preserve_shape(name)
        part.data.materials.append(mats[m])
        if name=='snout':
            for v in part.data.vertices:
                v.co.x*=.939-.136*max(-1,min(1,(v.co.z-2.027)/.266))
                v.co.z=2.027+.915*(v.co.z-2.027)
        return part
    z=np.load(W/(name+'.npz'))
    o=mesh(name,z['v'].tolist(),z['f'].tolist(),m)
    apply(o,'DECIMATE',ratio=target/len(z['f']))
    apply(o,'SMOOTH',factor=.38,iterations=2)
    return o

module('revision')
module('coverts')
module('mask')
module('anatomy')
module('flight')
module('motion')
module('stage')
module('fire')
module('assemble')
