import bpy as B, sys,json, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
from pathlib import Path
D=Path(B.data.filepath).parent
scene=B.data.scenes['Phoenix_03']
B.context.window.scene=scene
col=B.data.collections['Phoenix_03']
rig=next(o for o in col.objects if o.type=='ARMATURE')
wings=[o for o in col.objects if o.get('section','').startswith('Wing')]
torso=next(o for o in col.objects if o.name.startswith('Pear shaped body'))
nearby=[o for o in col.objects if o.get('section') in ('Ear','Train','Gorget','Face','FaceVanes','Nape','Ruff','Brisket') or o.name.startswith(('Royal torque','Heart of dawn','Filigree','Chased edge','Acanthus','Raised edge','Flame onlay'))]
def geometry(objects,dg,labels=False):
    positions=[]
    faces=[]
    ranges=[]
    for ob in objects:
        m=ob.evaluated_get(dg).data
        base=len(positions)
        positions.extend(v.co.copy() for v in m.vertices)
        N=(len(m.vertices)-2)//8
        for p in m.polygons:
            f=tuple(p.vertices)
            faces.append(tuple(base+i for i in f))
            if labels:
                chord=max(((k//8)/(N-1) if k<8*N else k-8*N) for k in f)
                ranges.append((ob.name,chord))
    return BVHTree.FromPolygons(positions,faces),ranges
report={}
motions=[('Hover',1,49),('Fly',1,25)]
if 'Transform_To_03' in B.data.actions:motions.append(('Transform_To_03',29,72))
for mode,start,end in motions:
    ad=rig.animation_data
    a=B.data.actions['Phoenix_03 • '+mode if mode in ('Hover','Fly') else mode]
    ad.action=a
    ad.action_slot=a.slots[0]
    peaks={}
    bad={}
    for f in range(start,end+1):
        scene.frame_set(f)
        dg=B.context.evaluated_depsgraph_get()
        wing,labels=geometry(wings,dg,True)
        trunk,_=geometry([torso],dg)
        obstacles,_=geometry(nearby,dg)
        for k,_ in wing.overlap(trunk):
            name,depth=labels[k]
            if name not in peaks or peaks[name][0]<depth:peaks[name]=(depth,f)
        for k,j in wing.overlap(obstacles):
            name,depth=labels[k]
            if name not in bad:
                who=[o.name for o in nearby if geometry([o],dg)[0].overlap(geometry([B.data.objects[name]],dg)[0])]
                bad[name]=(f,who)
    print('FLEX',mode,'worst contact bands',sorted(peaks.items(),key=lambda x:-x[1][0])[:8],'other hits',list(bad.items())[:10],flush=True)
    report[mode]=dict(frames=[start,end],contactWithBody=peaks,otherHits=bad)
    (D/'WingClearance.json').write_text(json.dumps(report,indent=2),encoding='utf8')
