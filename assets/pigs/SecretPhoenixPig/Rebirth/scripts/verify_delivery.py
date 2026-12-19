"""Check the local package and decode each frame, using Python with OpenCV."""
import hashlib
import json
from pathlib import Path
import cv2

root = Path(__file__).resolve().parents[1]
qa = json.loads((root/'QA.json').read_text())
assert qa['roundTrip']['passed'] and qa['roundTrip']['bones'] == 18
assert max(qa['tris']) < 20000 and qa['geometry']['pass']
assert not qa['rig']['errors'] and qa['loop']['loops'] and qa['join'] < .0001
assert not json.loads((root/'WingClearance.json').read_text())['Phoenix_Rebirth']['otherHits']
for file in ['SecretPhoenixPig_Rebirth.blend', 'FBX/Phoenix_Rebirth.fbx', 'Skill/PhoenixRebirth.lua','Skill/Tests.luau','Skill/run.mjs']:
    assert (root/file).stat().st_size > 0
for poster in ['Chain26','Chain34','Chain50','Chain52','Miss42','Single44','Hover10']:
    img = cv2.imread(str(root/'Preview'/f'{poster}.png'))
    assert img is not None and img.std()>8
frames = {}
for branch in ['Chain','Single','Miss']:
    video = cv2.VideoCapture(str(root/'Preview'/f'Phoenix_Rebirth_{branch}.mp4'))
    assert video.isOpened() and video.get(cv2.CAP_PROP_FPS) == 24
    n = 0
    while True:
        ok, pixels = video.read()
        if not ok:
            break
        n += 1
        assert pixels.shape[:2]==(572,704) and pixels.std()>8
        if n in (5,44,52,59):
            frames[branch,n] = pixels
    video.release()
    assert n == 72, (branch,n)
    print(branch,n,'frames at 24 fps')
for left,right,f in [('Single','Miss',44),('Single','Chain',52),('Single','Chain',59)]:
    delta = cv2.absdiff(frames[left,f],frames[right,f])
    assert (delta.max(axis=2)>50).sum()>50, (left,right,f)
    print('Visible branch difference',left,right,f)
items = {}
for path in sorted(root.rglob('*')):
    if not path.is_file() or path.name == 'Checksums.json' or 'Original' in path.parts:
        continue
    assert path.stat().st_size > 0
    items[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
(root/'Checksums.json').write_text(json.dumps(items,indent=2)+'\n',encoding='utf8')
print('Verified',len(items),'files')
