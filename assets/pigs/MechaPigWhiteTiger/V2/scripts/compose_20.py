"""20_Final_Pig_Tiger_Comparison: composite the two transparent side renders (system Python + Pillow)."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter

V2 = r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2"
W, H = 2800, 1240
bg = Image.linear_gradient('L').resize((W, H))
bg = Image.merge('RGB', [bg.point(lambda v, a=a, b=b: int(a + (b - a) * v / 255)) for a, b in ((12, 34), (16, 42), (22, 56))])
d = ImageDraw.Draw(bg)
# soft floor glow under each form
for cx in (700, 2100):
    glow = Image.new('L', (W, H), 0)
    ImageDraw.Draw(glow).ellipse([cx - 560, 1010, cx + 560, 1110], fill=90)
    glow = glow.filter(ImageFilter.GaussianBlur(40))
    bg.paste(Image.new('RGB', (W, H), (101, 217, 255)), (0, 0), glow.point(lambda v: v // 3))
for i, form in enumerate(('pig', 'tiger')):
    im = Image.open(V2 + r"\renders\checks\cmp20_%s.png" % form).convert('RGBA')
    bg.paste(im, (i * 1400, 100), im)
try:
    f1 = ImageFont.truetype('arialbd.ttf', 64)
    f2 = ImageFont.truetype('arial.ttf', 32)
except OSError:
    f1 = f2 = ImageFont.load_default()
d = ImageDraw.Draw(bg)
d.text((60, 40), 'PIG MODE', font=f1, fill=(242, 244, 247))
d.text((1460, 40), 'WHITE TIGER MODE', font=f1, fill=(242, 244, 247))
d.text((60, H - 80), 'TransformAmount 0.0  |  compact round body, short piston legs, split hooves', font=f2, fill=(101, 217, 255))
d.text((1460, H - 80), 'TransformAmount 1.0  |  same parts re-folded: long torso, thick legs, claws, 14-segment tail',
       font=f2, fill=(101, 217, 255))
d.line([(1400, 140), (1400, H - 120)], fill=(48, 54, 61), width=4)
bg.save(V2 + r"\renders\20_Final_Pig_Tiger_Comparison.png")
print('ok')
