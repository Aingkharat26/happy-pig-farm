import bpy as B, json,sys,os,random
from pathlib import Path
from mathutils import Vector as V
W=Path(__file__).resolve().parent
S=Path(os.getenv('BLENDER_SKILLS',W.parent/'blender-skills-main'/'skills'))
sys.path.insert(0,str(S/'blender-asset-qa/scripts'))
import qa_check
col=B.data.collections['Phoenix_03']
B.context.window.scene=B.data.scenes['Phoenix_03']
rig=next(o for o in col.objects if o.type=='ARMATURE')
rig.data.pose_position='REST'
objects=[o.name for o in col.objects if o.type=='MESH']
rng=random.Random(95)
offsets={}
for attempt in range(8):
    B.context.view_layer.update()
    result=qa_check.run(objects=objects,profile='roblox',uv=False,eps=.00018)
    pairs=result['zfighting']
    print('PASS',attempt,pairs,'FLOAT',result['floating'],flush=True)
    if not pairs:break
    for item in pairs:
        label=item['where'].split('<->')[-1]
        if label not in objects:continue
        ob=col.objects[label]
        d=V((rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(-1,1))).normalized()*.00625
        for v in ob.data.vertices:v.co+=d
        ob.data.update()
        offsets[label]=list(V(offsets.get(label,(0,0,0)))+d)
    (W/'spacing.json').write_text(json.dumps(offsets,indent=2),encoding='utf8')
rig.data.pose_position='POSE'
B.ops.wm.save_as_mainfile(filepath=str(W/'clearance.blend'),compress=True)
