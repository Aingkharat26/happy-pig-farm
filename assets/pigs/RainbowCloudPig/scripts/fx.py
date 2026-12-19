rng=random.Random(148)
R=preview.rotation_euler.to_matrix()
right,up,forward=[R.col[i].copy() for i in range(3)]
def screen(x,y,depth=0):return Vector((0,0,2.35))+right*x+up*y+forward*depth
def one(t):return (t,)*3
def parent(o):
 o.parent=fxroot
 for k in ('visible_diffuse','visible_glossy','visible_shadow','visible_transmission'):setattr(o,k,False)
 return o
def pulse(o,keys):
 track=dict([(1,0),(48,0),(49,0)]+keys);keyed(o,'scale',[(f,one(t)) for f,t in sorted(track.items())])
def travel(o,keys):
 keyed(o,'location',[(1,keys[0][1])]+keys+[(48,keys[0][1]),(49,keys[0][1])])
def sparkle(n,m):
 rr=[]
 for z,r in [(-.082,.055),(0,1),(.082,.055)]:
  rr.append([(r*sin(a)*.77*(1 if j%2==0 else .231),r*cos(a)*(1 if j%2==0 else .231),z) for j,a in enumerate(np.arange(8)*pi/4)])
 o=parent(rings(n,rr,m,stars));o.rotation_euler=preview.rotation_euler
 return o
sun=mat('Fairy • Honey','ffb63a',.25,7)
pearl=mat('Fairy • Pearl','fff0d6',.25,6)
iris=mat('Fairy • Lilac','ff95ec',.25,5)
ice=mat('Fairy • Frost','83deff',.25,5)
starmats=[sun,pearl,iris,ice]
for j in range(43):
 a=j*2.399;rad=rng.uniform(2.12,2.78)
 x,z=rad*cos(a),rad*.82*sin(a)
 size=rng.uniform(.047,.127) if j<22 else rng.uniform(.021,.044)
 o=sparkle('Twinkle • %02d'%j,starmats[j%4])
 b=rng.uniform(-.61,.69)
 keyed(o,'location',[(f,screen(x+.11*sin(a+f*pi/24),z+b+lift,-.25)) for f,lift in [(1,-.235),(8,-.383),(16,.18),(24,.459),(34,-.33),(41,-.16),(49,-.235)]])
 t=rng.randrange(5,15);h=rng.randrange(22,31);v=rng.randrange(35,42);k=size*rng.uniform(.18,.84)
 keyed(o,'scale',[(f,one(u)) for f,u in [(1,k),(t,size*.8),(t+4,.003),(h,size),(h+3,size*.09),(v,size*.66),(46,k),(49,k)]])
def fade(m,keys):
 nt=m.node_tree;p=bs(m);out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
 mix=nt.nodes.new('ShaderNodeMixShader');tr=nt.nodes.new('ShaderNodeBsdfTransparent')
 out.location=(620,140);mix.location=(343,130);tr.location=(30,350)
 nt.links.new(tr.outputs[0],mix.inputs[1]);nt.links.new(p.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],out.inputs['Surface'])
 keyed(mix.inputs[0],'default_value',[(1,0.)]+keys+[(48,0.),(49,0.)])
def circle(n,m,c,r,w):
 return parent(tube(n,[(r*cos(t),r*sin(t),0) for t in np.arange(96)*pi/48],w,m,c,8,(0,0,1),True))
flare=mat('Charge • Peach filament','ffb44f',.22,5)
fade(flare,[(3,0),(8,.82),(12,0)])
for i in [0,1]:
 o=circle('Charge • %d'%i,flare,trails,1,.008)
 o.location.z=.023 if i==0 else .67
 if i:o.rotation_euler.x=.16
 pulse(o,[(3,.25),(8,1.54+i*.61),(12,2.23+i*.42),(13,0)])
# Build curves at every exposed frame from real foot socket positions.
footpaths={k:{} for k in feet};arcs={}
for f in range(1,50):
 sc.frame_set(f)
 for k in feet:footpaths[k][f]=socks[k].matrix_world.translation.copy()
 arcs[f]=rig.pose.bones['Body'].matrix@arm.bones['Body'].matrix_local.inverted()
streak=mat('Lift • Solar ribbon','ffbd4d',.25,6.5)
for name in feet:
 for j in range(2):
  cr=B.data.curves.new('Filament '+name+str(j),'CURVE');cr.dimensions='3D';cr.bevel_depth=.026 if j==0 else .009;cr.bevel_resolution=3;cr.use_fill_caps=True
  cr.materials.append(streak if j==0 else pearl)
  o=parent(obj('Trace '+name+' • '+str(j),cr,trails));sp=cr.splines.new('NURBS');sp.points.add(9);sp.order_u=4;sp.use_endpoint_u=True
  for i,p in enumerate(sp.points):
   t=i/9;p.radius=(1-t)**.89+.018
   for f in [1]+list(range(11,25))+[49]:
    q=footpaths[name][1 if f in (1,49) else f].copy()
    q.z-=min(max(0,q.z-.03),.96)*t
    q+=right*((-.43+.19*j)*t**1.65+.113*sin(t*pi*1.6)*j+.075*j)
    p.co=(*q,1);p.keyframe_insert(data_path='co',frame=f)
  keyed(cr,'bevel_depth',[(f,v*(1 if j==0 else .36)) for f,v in [(1,0),(11,0),(14,.027),(16,.027),(19,.02),(23,0),(49,0)]])
# light runs along the actual moving crest
for j in range(6):
 o=sparkle('Prism • Running spark %02d'%j,pearl if j%2==0 else sun)
 travel(o,[(f,arcs[f]@(arc(j,pi*(1-(f-18)/12)) + Vector((0,-.093,0)))) for f in range(18,31)])
 pulse(o,[(18,0),(22,.073),(24,.158 if j==0 else .069),(27,.074),(30,0)])
for idx,sg in enumerate([1,-1]):
 pts=[screen(sg*2.63*cos(t),.44+1.535*sin(t)+.39*cos(t),-1.05) for t in np.linspace(-.98,1.36,59)]
 glow=mat('Orbit • %d'%idx,['ff96ff','70eeff'][idx],.3,4)
 fade(glow,[(15,0),(23,.78),(28,.6),(32,0)])
 o=parent(tube('Prismatic wisp • %d'%idx,pts,[.009*sin(pi*i/59)**.8+.0004 for i in range(59)],glow,trails,6,forward))
 pulse(o,[(14,0),(18,.94),(24,1),(31,1.023),(33,0)])
mist=mat('Mini cloud • Marshmallow','fcf6ff',.64,.16)
water=[mat('Raindrop • '+h,h,.18,.29,.1) for h in ['51beff','c18aff']]
def puff(n,col):
 li=[ell(n,(x,.03,z),one(r),mist,col,18,12) for x,z,r in [(-.58,0,.427),(.55,0,.45),(0,.235,.594),(.016,-.083,.428)]]
 active(li[0])
 for o in li:o.select_set(True)
 assert B.ops.object.join()=={'FINISHED'}
 o=li[0];o.name=n;o.rotation_euler=preview.rotation_euler;return parent(o)
for j,(x,z) in enumerate([(-2.09,1.74),(2.071,1.06),(-2.142,-.74)]):
 o=puff('Nimbus satellite %d'%(j+1),clouds)
 travel(o,[(17,screen(x*.84,z-.32,.66)),(24,screen(x,z,.66)),(31,screen(x*1.08,z+.16,.66))])
 pulse(o,[(17,0),(22,.412),(24,.386),(27,.38),(32,0)])
 for i in [-1,0,1]:
  o=parent(rings('Rain %d • %d'%(j,i+2),[[(r*cos(t),r*sin(t),h) for t in np.arange(14)*pi/7] for h,r in [(-.086,.015),(-.077,.04),(-.05,.057),(-.011,.06),(.045,.04),(.148,.004)]],water[int(i==0)],clouds))
  u=x+.19*i;v=z-(.525 if i==0 else .36)
  travel(o,[(20,screen(u,z-.04,.67)),(24,screen(u,v,.67)),(31,screen(u,v-.68,.67))])
  pulse(o,[(20,0),(23,.97),(26,.94),(30,0)])
for i,h in enumerate(colors):
 m=mat('Ripples • '+h,h,.39,2.17)
 fade(m,[(32,0),(34,.94),(37,.68),(41,.195),(46,0)])
 o=circle('Prism landing • %02d'%i,m,land,1,.019)
 o.location.z=.060
 pulse(o,[(32,0),(33,.77),(34,1.864-i*.085),(39,2.36-i*.1),(46,2.82-i*.1),(48,0)])
for i in range(10):
 s=(-1)**i;d=rng.uniform(-.63,.52);size=rng.uniform(.15,.317)
 o=puff('Touchdown • %02d'%i,land)
 travel(o,[(32,right*s*.98+Vector((0,d,.06))),(35,right*s*(1.6+.115*(i//2))+Vector((0,d,.105))),(44,right*s*2.63+Vector((0,d,.48)))])
 pulse(o,[(32,0),(35,size),(38,size*.77),(44,0)])
for i in range(18):
 s=(-1)**i;o=sparkle('Pop • %02d'%i,sun if i%3 else pearl)
 a=rng.uniform(.26,1.1)
 travel(o,[(32,right*s*1.31+Vector((0,0,.074))),(35,right*s*(1.5+cos(a)*.66)+Vector((0,0,.08+.83*sin(a)))),(42,right*s*(1.7+cos(a)*1.2)+Vector((0,0,.2+sin(a)*.87)))])
 pulse(o,[(32,0),(35,rng.uniform(.032,.082)),(41,0)])
clip(hop)
if 'look' in args:
 for f in [1,8,16,24,34,48]:render(W/('review%d.png'%f),preview,f,592,12)
