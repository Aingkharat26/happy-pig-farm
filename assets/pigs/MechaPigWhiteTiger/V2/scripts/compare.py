"""Side-by-side contact strip: python compare.py out.png h img1 img2 ... (label=path allowed)."""
import sys
from PIL import Image, ImageDraw, ImageFont

out, h = sys.argv[1], int(sys.argv[2])
ims = []
for a in sys.argv[3:]:
    lab, _, p = a.rpartition('=')
    im = Image.open(p).convert('RGB')
    w = int(im.width * h / im.height)
    im = im.resize((w, h), Image.LANCZOS)
    if lab:
        d = ImageDraw.Draw(im)
        try:
            f = ImageFont.truetype('arial.ttf', 18)
        except Exception:
            f = None
        d.rectangle((0, 0, 10 + 10 * len(lab), 26), fill=(20, 24, 30))
        d.text((5, 3), lab, fill=(120, 220, 255), font=f)
    ims.append(im)
W = sum(i.width for i in ims) + 6 * (len(ims) - 1)
sheet = Image.new('RGB', (W, h), (235, 238, 242))
x = 0
for i in ims:
    sheet.paste(i, (x, 0))
    x += i.width + 6
sheet.save(out)
print(out, sheet.size)
