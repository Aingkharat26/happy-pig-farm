"""Contact sheet of N evenly spaced frames from a video (cv2). Usage: python video_sheet.py in.mp4 out.png [n] [cols] [crop x0,y0,x1,y1]"""
import sys
import cv2
import numpy as np

src, out = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 12
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 4
crop = [int(v) for v in sys.argv[5].split(",")] if len(sys.argv) > 5 else None
cap = cv2.VideoCapture(src)
total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
tiles = []
for i in range(n):
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(i * (total - 1) / max(1, n - 1)))
    ok, fr = cap.read()
    if not ok:
        continue
    if crop:
        fr = fr[crop[1]:crop[3], crop[0]:crop[2]]
    h, w = fr.shape[:2]
    s = 400 / w
    fr = cv2.resize(fr, (400, int(h * s)))
    cv2.putText(fr, str(i), (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    tiles.append(fr)
rows = [np.hstack(tiles[r:r + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[r:r + cols]))) for r in range(0, len(tiles), cols)]
cv2.imwrite(out, np.vstack(rows))
print(out, len(tiles), total)
