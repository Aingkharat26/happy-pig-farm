"""Reference turnaround (Ref03) vs model renders, every view. python turnaround_cmp.py TAG
Rows: pig ref, pig model, tiger ref, tiger model. Columns: front, side, back, top, 3/4."""
import sys, os
from PIL import Image, ImageDraw

V2 = r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2"
TAG = sys.argv[1]
REF = Image.open(V2 + r"\reference\Ref03_Turnaround_Sheet.png").convert('RGB')
CROPS = {'pig': [(30, 165, 275, 455), (280, 165, 590, 455), (595, 165, 805, 455), (808, 165, 1125, 455), (1130, 165, 1420, 455)],
         'tiger': [(30, 600, 225, 965), (230, 600, 615, 965), (618, 600, 790, 965), (792, 600, 1100, 965), (1102, 600, 1420, 965)]}
VIEWS = ['front', 'side', 'back', 'top', '34']
CW, CH = 360, 280


def fit(im):
    im = im.copy()
    im.thumbnail((CW, CH))
    cell = Image.new('RGB', (CW, CH), (232, 236, 242))
    cell.paste(im, ((CW - im.width) // 2, (CH - im.height) // 2))
    return cell


def autocrop(im):
    """Trim the transparent background around the model and flatten it on the reference's light grey."""
    bb = im.split()[3].point(lambda a: 255 if a > 8 else 0).getbbox()
    flat = Image.new('RGB', im.size, (232, 236, 242))
    flat.paste(im, mask=im.split()[3])
    im = flat
    if bb:
        pad = 12
        bb = (max(0, bb[0] - pad), max(0, bb[1] - pad), min(im.width, bb[2] + pad), min(im.height, bb[3] + pad))
        im = im.crop(bb)
    return im


sheet = Image.new('RGB', (CW * 5, CH * 4 + 24), (20, 22, 28))
d = ImageDraw.Draw(sheet)
for r, (form, kind) in enumerate([('pig', 'ref'), ('pig', 'model'), ('tiger', 'ref'), ('tiger', 'model')]):
    for c, v in enumerate(VIEWS):
        if kind == 'ref':
            im = REF.crop(CROPS[form][c])
        else:
            p = V2 + r"\renders\checks\ta_%s_%s_%s.png" % (TAG, form, v)
            im = autocrop(Image.open(p).convert('RGBA')) if os.path.exists(p) else Image.new('RGB', (10, 10))
        sheet.paste(fit(im), (c * CW, 24 + r * CH))
        d.rectangle([c * CW, 24 + r * CH, c * CW + 150, 24 + r * CH + 16], fill=(0, 0, 0))
        d.text((c * CW + 4, 24 + r * CH + 3), '%s %s %s' % (form, kind, v), fill=(120, 220, 255))
d.text((6, 6), 'turnaround compare %s (ref = Ref03 sheet)' % TAG, fill=(230, 230, 230))
out = V2 + r"\renders\checks\turn_%s.png" % TAG
sheet.save(out)
print(out)
