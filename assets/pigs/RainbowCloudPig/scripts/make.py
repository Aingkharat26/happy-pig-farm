import os
import bpy as B,bmesh,sys,numpy as np, math, random, json
from mathutils import Vector,Matrix, Euler
from math import sin,cos,pi,sqrt,exp,radians
from pathlib import Path
W=Path(__file__).resolve().parent
D=Path(os.environ['NIMBUS_OUT']).resolve()
S=Path(os.environ['BLENDER_SKILLS']).resolve()
for n in ['asset-qa','animation','character-rigging','export-pipelines']:
 sys.path.insert(0,str(S/('blender-'+n)/'scripts'))
import qa_check,rig_check,loop_check,export_asset
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
assert B.app.background
B.ops.wm.read_factory_settings(use_empty=True)
sc=B.context.scene
sc.name='NIMBUS  /  Rainbow Cloud Pig'
sc.render.fps=24
sc.frame_start=1
sc.frame_end=48
def collection(n):
 c=B.data.collections.new(n); sc.collection.children.link(c); return c
geo=collection('01   CHARACTER   •   Skin')
rigs=collection('02   RIG   •   Motion')
boltcol=collection('03   VFX   •   Lightning')
trails=collection('04   VFX   •   Foot trails & rainbow sweep')
stars=collection('05   VFX   •   Starlight')
clouds=collection('06   VFX   •   Nimbus & rain')
land=collection('07   VFX   •   Landing rings & mist')
sockets=collection('08   SOCKETS   •   Foot & back')
stage=collection('09   STUDIO   •   Hide for turnarounds')
cams=collection('10   CAMERAS   •   Orthographic')
def obj(n,d,c):
 o=B.data.objects.new(n,d);c.objects.link(o);return o
def active(o):
 B.ops.object.select_all(action='DESELECT');o.select_set(True);B.context.view_layer.objects.active=o
def apply(o,t,**kw):
 m=o.modifiers.new(t,t)
 for k,v in kw.items():setattr(m,k,v)
 active(o);assert B.ops.object.modifier_apply(modifier=m.name)=={'FINISHED'}
def rgb(h):
 return tuple(((int(h[k:k+2],16)/255+.055)/1.055)**2.4 for k in (0,2,4))+(1,)
def mat(n,h,r=.46,e=0,metal=0):
 m=B.data.materials.new(n)
 p=next(v for v in m.node_tree.nodes if v.type=='BSDF_PRINCIPLED')
 for key,val in [('Base Color',rgb(h)),('Roughness',r),('Metallic',metal),('Emission Color',rgb(h)),('Emission Strength',e)]:p.inputs[key].default_value=val
 m.diffuse_color=rgb(h);m.roughness=r
 return m
def bs(m):
 return next(v for v in m.node_tree.nodes if v.type=='BSDF_PRINCIPLED')
white=mat('Cloud • Porcelain','eff4ff',.54)
bodymat=mat('Cloud • Blush','eff4ff',.58)
nosemat=mat('Peony • Snout','ffcada')
earmat=mat('Petal • Ear','ffe1ef')
black=mat('Espresso • Glass','201522',.20)
glint=mat('Star • Catchlight','fff9f2',.22,.68)
gold=mat('Vanilla • Gold','ffcc62',.31,.13,.19)
bolt=mat('Thunder • Animated strength','ffdc45',.29,2.15)
colors=['ff3f62','ff922d','ffdf37','65e782','40caff','9562ed']
rain=[mat('Arc %02d • '%(i+1)+n,h,.32,.15) for i,(n,h) in enumerate(zip(['Cherry','Tangerine','Lemon','Mint','Sky','Iris'],colors))]
palette=[white,bodymat,nosemat,earmat,black,glint,gold,bolt]+rain
# 1k game atlas. Left column carries front projection for the cloud, lower right for snout.
Y,X=np.mgrid[0:1024,0:1024].astype('f')/1024
tex=np.ones((1024,1024,4),'f')
def color(h):return np.array([int(h[k:k+2],16)/255 for k in (0,2,4)])
def mix(a,b,t):return color(a)+(color(b)-color(a))*t[:,:,None]
x=(X-.25)*7.6; z=(Y-.5)*6.8+1.72
tex[:,:,:3]=mix('eff4ff','ffacc7',np.exp(-((abs(x)-.88)/.245)**2-((z-1.49)/.22)**2)*.67)
x=(X-.75)*2.45;z=(Y-.24)*2.28+1.56
pink=mix('ffd1df','b5496f',np.exp(-(((abs(x)-.196)/.095)**2+((z-1.585)/.128)**2)**2)*.96)
tex[:512,512:,:3]=pink[:512,512:,:]
for i,m in enumerate(palette):
 a,b=i%4,i//4
 tex[512+b*128:640+b*128,512+a*128:640+a*128,:3]=[1.055*(v**(1/2.4))-.055 for v in m.diffuse_color[:3]]
im=B.data.images.new('Nimbus • Palette and blush',width=1024,height=1024)
im.pixels.foreach_set(tex.ravel());im.filepath_raw=str(D/'Nimbus_Color.png');im.file_format='PNG';im.save();im.pack()
def linktex(m):
 nt=m.node_tree;t=nt.nodes.new('ShaderNodeTexImage');t.image=im;t.location=(-390,310);nt.links.new(t.outputs[0],bs(m).inputs['Base Color'])
linktex(bodymat);linktex(nosemat)
def normals(o):
 bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
def mesh(n,v,f,m,c=geo):
 d=B.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
 o=obj(n,d,c);d.materials.append(m); normals(o)
 for p in d.polygons:p.use_smooth=True
 return o
def rings(n,rr,m,c=geo,close=False):
 N=len(rr[0]); L=len(rr);v=[p for row in rr for p in row]
 f=[(i*N+j,i*N+(j+1)%N,((i+1)%L)*N+(j+1)%N,((i+1)%L)*N+j) for i in range(L if close else L-1) for j in range(N)]
 if not close:
  for k in [0,L-1]:
   v.append(tuple(sum(map(Vector,rr[k]),Vector())/N))
   f.extend([(len(v)-1,k*N+j,k*N+(j+1)%N) for j in range(N)])
 return mesh(n,v,f,m,c)
def ell(n,p,s,m,c=geo,u=16,w=10):
 bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=u,v_segments=w,radius=1)
 bm.verts.ensure_lookup_table(); v=[tuple(Vector(p)+Vector((e.co.x*s[0],e.co.y*s[1],e.co.z*s[2]))) for e in bm.verts];f=[tuple(q.index for q in a.verts) for a in bm.faces];bm.free()
 return mesh(n,v,f,m,c)
def tube(n,path,r,m,c=geo,N=10,axis=(0,1,0),close=False):
 pts=list(map(Vector,path));rr=[]
 for j,p in enumerate(pts):
  t=(pts[(j+1)%len(pts) if close else min(j+1,len(pts)-1)]-pts[j-1 if close else max(0,j-1)]).normalized()
  a=t.cross(Vector(axis)).normalized();b=a.cross(t).normalized()
  R=r[j] if isinstance(r,list) else r
  rr.append([tuple(p+float(R)*(a*cos(i*2*pi/N)+b*sin(i*2*pi/N))) for i in range(N)])
 return rings(n,rr,m,c,close)
parts={}
def skin(o,b='Body'):
 parts[o]=b;return o
def sdf(name,n,m,count):
 a=np.load(W/(name+'.npz'))
 o=mesh(n,a['v'].tolist(),a['f'].tolist(),m)
 apply(o,'DECIMATE',ratio=count/len(o.data.polygons))
 apply(o,'SMOOTH',factor=.48,iterations=2)
 normals(o);return skin(o)
body=sdf('puff','Nimbus • Continuous Cloud',bodymat,11900)
nose=sdf('nose','Snout • Dimples',nosemat,3600)
# eyes seated on the actual sculpt
for s,side in [(1,'.L'),(-1,'.R')]:
 x=s*.594;z=1.951
 hit,v,_,_=body.ray_cast(Vector((x,-3,z)),Vector((0,1,0)))
 assert hit
 y=v.y-.032
 skin(ell('Eye'+side,(x,y,z),(.168,.122,.181),black,u=24,w=16),'Blink')
 for i,(dx,dz,r) in enumerate([(-.051,.065,.039),(.061,-.034,.014)]):
  skin(ell('Dew %d'%i+side,(x+dx,y-.105,z+dz),(r,.016 if i==0 else .009,r),glint,u=12,w=8),'Blink')
 # folded, teardrop-shaped lobes
 rr=[]
 for t in np.linspace(0,1,23):
  x=.51+.87*t;y=-1.02-.35*t+.09*sin(pi*t);z=2.593+.274*sin(1.42*pi*t)-.099*t
  a=Vector((.87,0,.265*1.42*pi*cos(1.42*pi*t)-.099)).normalized()
  b=Vector((-a.z,0,a.x));w=.077*(1-t)+.283*sin(pi*t)**.48+.028
  forrow=[]
  for j in range(24):
   q=2*pi*j/24
   p=Vector((x,y,z))+b*(w*.687*cos(q)+.07*sin(q)**2*sin(pi*t))+Vector((.11*sin(q)*sin(pi*t),w*sin(q),0))
   forrow.append((p.x*s,p.y,p.z))
  rr.append(forrow)
 ear=skin(rings('Fold'+side,rr,white),'Ear'+side)
 ear.data.materials.append(earmat)
 for p in ear.data.polygons:
  if p.normal.z<-.26 and p.center.z<2.66:p.material_index=1
 apply(ear,'SMOOTH',factor=.52,iterations=4)
def arc(i,t):
 r=1.55-i*.122
 return Vector((r*cos(t),.041+i*.088,2.325+r*sin(t)))
for i,m in enumerate(rain):
 skin(tube('Rainbow %02d'%(i+1),[arc(i,t) for t in np.linspace(-.55,pi+.55,49)],.085,m,N=12))
path=[(0,1.59,1.82),(.06,1.78,1.816),(.252,2.014,1.814)]
for t in np.linspace(0,2.43*pi,47):
 r=.337-.032*t;d=r*cos(t-pi/2)
 path.append((+.635*d+.49,2.235+.774*d,2.21+r*sin(t-pi/2)))
tail=skin(tube('Tail • One curl',path,list(np.linspace(.122,.068,len(path))),white,N=12,axis=(.774,-.635,0)),'Tail')
skin(ell('Tail • Round tip',path[-1],(.071,)*3,white,u=12,w=8),'Tail')
feet={}
for s,side in [(1,'.L'),(-1,'.R')]:
 for d,label in [(-1,'Front'),(1,'Rear')]:
  X0=s*.753;Y0=.865*d; name=label+side
  feet[name]=(X0,Y0)
  profile=[(0,.185),(.012,.218),(.041,.239),(.092,.25),(.68,.352),(.94,.369),(1.13,.295)]
  skin(rings('Hoof '+name,[[(X0+r*cos(t),Y0+r*sin(t),h) for t in np.arange(24)*pi/12] for h,r in profile],gold),name)
  outline=[(-.008,.787),(.141,.787),(.009,.48),(.175,.48),(-.082,.067),(-.018,.378),(-.157,.378)]
  v=[]
  for dep in [-.044,.038]:
   for u,h in outline:
    angle=.35+u/(.236+.17*h);r=.236+.17*h+dep
    v.append((X0+s*r*sin(angle),Y0+d*r*cos(angle),h))
  f=[tuple(range(7)),tuple(range(7,14))]+[(i,(i+1)%7,(i+1)%7+7,i+7) for i in range(7)]
  o=skin(mesh('Volt '+name,v,f,bolt,boltcol),name)
  apply(o,'BEVEL',width=.009,segments=2)
  apply(o,'TRIANGULATE')
  for p in o.data.polygons:p.use_smooth=False
  if d==1:
   twin=skin(mesh('Volt Flank '+name,[(X0+s*(b-Y0),Y0-s*(a-X0),c) for a,b,c in v],f,bolt,boltcol),name)
   apply(twin,'BEVEL',width=.009,segments=2);apply(twin,'TRIANGULATE')
   for p in twin.data.polygons:p.use_smooth=False
for o in parts:
 uv=o.data.uv_layers.new(name='UVMap')
 for p in o.data.polygons:
  m=o.data.materials[p.material_index];j=palette.index(m)
  for li in p.loop_indices:
   x,y,z=o.data.vertices[o.data.loops[li].vertex_index].co
   if m==bodymat and p.center.y<-.83:co=(.25+x/7.6,.5+(z-1.72)/6.8)
   elif m==nosemat:co=(.75+x/2.45,.24+(z-1.56)/2.28)
   else:co=(.5625+.125*(j%4)+x*.012,.5625+.125*(j//4)+(z-1.8+y*.38)*.014)
   uv.data[li].uv=co
print('parts',len(parts),'tris',sum(len(o.data.loop_triangles) for o in parts),flush=True)
