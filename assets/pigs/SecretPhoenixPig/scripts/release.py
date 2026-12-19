"""Validate the release directory using Python, Pillow and OpenCV."""
import json, sys, hashlib, cv2
from pathlib import Path
from PIL import Image
D=Path(sys.argv[1]).resolve()
def read(key):return json.loads((D/(key+'.json')).read_text(encoding="utf-8-sig"))
qa,tests,clearance,sockets=map(read,['QA','Reimport','WingClearance','Sockets'])
assert len(qa)==len(tests)==len(sockets)==4
files=['SecretPhoenixPig.blend','Textures/Phoenix_Atlas.png','Textures/Phoenix_Normal.png','QA.json','Reimport.json','Sockets.json','WingClearance.json']
for name in ['Current','Studio','Reveal','BeforeFace','Detail','Portrait','FaceComparison','BeforeCoat','BodyComparison','BeforeRearSolid','RearSolid','RearComparison','Comparison','Front','Side','FullBack','WingTailDetail']:
    files.append('Preview/'+name+'.png')
assert len(list((D/'FBX').glob('*.fbx')))==15
for form,q in qa.items():
    print(form,sum(q['tris']),max(q['tris']),q['geometry']['errors'],q['rig']['errors'])
    assert not q['geometry']['errors'] and not q['rig']['errors']
    assert not any(q['crossings'].values()) and all(a['loops'] for a in q['loops'].values())
    assert max(q['tris'])<=20000
    result=tests[form]
    assert all(j<.0001 for j in result.get('join',{}).values())
    if 'inside' in result:assert result['inside']<1
    if 'originalBoneDeviation' in result:assert result['originalBoneDeviation']<1e-6
    for f in q['files']:
        t=result['animations'][f]
        assert t['passed'] and {'Phoenix_Atlas','Phoenix_Normal'}<=set(t['images'])
        assert sorted(t['triangles'])==sorted(q['tris'])
        files.append('FBX/'+f)
for name,q in clearance.items():
    assert not q['otherHits']
    assert max(v[0] for v in q['contactWithBody'].values())<=.25
for f in files:
    assert (D/f).stat().st_size
    if f.endswith('.png'):
        with Image.open(D/f) as im:
            im.verify()
for n in range(1,4):
    name=f'Preview/Transform_To_0{n}.mp4'
    v=cv2.VideoCapture(str(D/name))
    assert v.isOpened() and abs(v.get(cv2.CAP_PROP_FPS)-24)<.01
    f=0
    while True:
        ok,im=v.read()
        if not ok:break
        assert im.shape==(720,720,3) and im.std()>1
        f+=1
    v.release()
    print(name,f,'frames')
    assert f==72
    files.append(name)
if (D/'README.md').is_file():files.append('README.md')
m={f:hashlib.sha256((D/f).read_bytes()).hexdigest() for f in sorted(files)}
(D/'Checksums.json').write_text(json.dumps(m,indent=2),encoding='utf8')
print(len(files),'files verified')
