import bpy as B
import bmesh
import os, sys, math, random, json
import numpy as np
from math import sin,cos,pi,radians,sqrt,exp
from pathlib import Path
from mathutils import Vector as V, Matrix

tau=2*pi
mats={}
forms=['Normal_Pig','Phoenix_01','Phoenix_02','Phoenix_03']
sides=[(1,'.L'),(-1,'.R')]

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


def vectorpath(points,steps):
    a,b,c,d=map(V,points)
    return [a*(1-t)**3+b*(3*t*(1-t)**2)+c*(3*t*t*(1-t))+d*t**3 for t in [i/steps for i in range(steps+1)]]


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
