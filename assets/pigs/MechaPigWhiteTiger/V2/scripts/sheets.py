"""Presentation sheets A-D (3840x2160) composed from the final renders. System Python + Pillow."""
import json
from PIL import Image, ImageDraw, ImageFont

V2 = r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2"
R = V2 + r"\renders"
OUT = V2 + r"\sheets"
W, H = 3840, 2160
ST = json.load(open(V2 + r"\stats.json"))
WHITE, GRAPH, TITAN, SILVER, ICE, WHITE_E = '#F2F4F7', '#15191F', '#30363D', '#A8B3BD', '#65D9FF', '#DFFAFF'


def font(sz, bold=False):
    try:
        return ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf', sz)
    except OSError:
        return ImageFont.load_default()


def canvas(title, sub):
    im = Image.linear_gradient('L').resize((W, H))
    im = Image.merge('RGB', [im.point(lambda v, a=a, b=b: int(a + (b - a) * v / 255)) for a, b in ((14, 30), (18, 37), (25, 50))])
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 150], fill=(12, 15, 20))
    d.rectangle([0, 148, W, 152], fill=ICE)
    d.text((70, 28), title, font=font(70, True), fill=WHITE)
    d.text((72, 108), sub, font=font(30), fill=SILVER)
    d.text((W - 900, 52), 'MECHA PIG <-> WHITE TIGER  |  V2', font=font(40, True), fill=ICE)
    return im, d


def fit(path, w, h, crop=True):
    im = Image.open(path).convert('RGB')
    if crop:                                     # cover the box, centre crop
        s = max(w / im.width, h / im.height)
        im = im.resize((int(im.width * s + 0.5), int(im.height * s + 0.5)), Image.LANCZOS)
        x, y = (im.width - w) // 2, (im.height - h) // 2
        return im.crop((x, y, x + w, y + h))
    s = min(w / im.width, h / im.height)
    return im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)


def panel(im, d, path, box, label=None, crop=True, zoom=1.0):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    p = fit(path, int(w * zoom), int(h * zoom), crop)
    if zoom != 1.0:
        cx, cy = p.width // 2, p.height // 2
        p = p.crop((cx - w // 2, cy - h // 2, cx - w // 2 + w, cy - h // 2 + h))
    im.paste(p, (x0 + (w - p.width) // 2, y0 + (h - p.height) // 2))
    d.rectangle(box, outline=TITAN, width=3)
    if label:
        tw = d.textlength(label, font=font(30, True))
        d.rectangle([x0, y0, x0 + tw + 36, y0 + 50], fill=(12, 15, 20))
        d.text((x0 + 18, y0 + 9), label, font=font(30, True), fill=ICE)


def swatches(d, x, y):
    for i, (n, c) in enumerate((('White', WHITE), ('Graphite', GRAPH), ('Titanium', TITAN), ('Silver', SILVER),
                                ('Ice Blue', ICE), ('White Energy', WHITE_E))):
        xx = x + i * 190
        d.rounded_rectangle([xx, y, xx + 160, y + 90], 12, fill=c, outline=SILVER, width=2)
        d.text((xx, y + 100), n, font=font(24, True), fill=WHITE)
        d.text((xx, y + 130), c, font=font(24), fill=SILVER)


def bullets(d, x, y, lines, size=30, gap=46, col=WHITE):
    for i, t in enumerate(lines):
        if t.startswith('#'):
            d.text((x, y + i * gap), t[1:], font=font(size + 4, True), fill=ICE)
        else:
            d.ellipse([x, y + i * gap + 12, x + 10, y + i * gap + 22], fill=ICE)
            d.text((x + 26, y + i * gap), t, font=font(size), fill=col)


# ---------------------------------------------------------------- A: main concept
im, d = canvas('SHEET A  -  MAIN CONCEPT', 'High-rarity transforming pet: a compact mecha pig that mechanically re-folds into a white robotic tiger')
panel(im, d, R + r"\05_Pig_ThreeQuarter.png", (70, 200, 1520, 1180), 'PIG MODE', zoom=1.35)
panel(im, d, R + r"\10_Tiger_ThreeQuarter.png", (1640, 200, 3770, 1180), 'WHITE TIGER MODE', zoom=1.3)
d.polygon([(1532, 640), (1600, 690), (1532, 740)], fill=ICE)
panel(im, d, R + r"\16_Transformation_50Percent.png", (70, 1240, 1000, 1760), 'TRANSFORM 50%', zoom=1.4)
panel(im, d, R + r"\19_Tiger_Roar_VFX.png", (1040, 1240, 1970, 1760), 'ROAR + SHOCKWAVE', zoom=1.25)
panel(im, d, R + r"\11_Tiger_Head_Closeup.png", (2010, 1240, 2940, 1760), 'TIGER HEAD')
swatches(d, 70, 1860)
acts = ST['actions']
bullets(d, 2990, 1240, ['#BUILD', '%d rigid parts, %s tris (render master)' % (ST['parts'], format(ST['tris'], ',')),
                        '%d bones, %d drivers' % (ST['bones'], ST['drivers']),
                        'TransformAmount 0..1 drives every part', '%d actions at 30 FPS' % len(acts),
                        '%d VFX objects in 4 collections' % sum(ST['vfx'].values()),
                        'No visibility swap: parts slide,', '  rotate and re-lock'], size=28, gap=44)
d.text((1320, 1880), 'Same parts in both forms: plates slide, rotate and lock; no part is hidden or swapped.',
       font=font(34), fill=WHITE)
d.text((1320, 1940), 'Stripes are flush paint on the white ceramic plates. Glow is ice blue #65D9FF.', font=font(34), fill=SILVER)
im.save(OUT + r"\A_Main_Concept.png")

# ---------------------------------------------------------------- B: turnaround
im, d = canvas('SHEET B  -  TURNAROUND', 'Orthographic front / side / back / top plus three-quarter, both forms at TransformAmount 0 and 1')
cw, chh = 700, 860
for row, (form, ids) in enumerate((('PIG', ('01_Pig_Front', '02_Pig_Side', '03_Pig_Back', '04_Pig_Top', '05_Pig_ThreeQuarter')),
                                   ('TIGER', ('06_Tiger_Front', '07_Tiger_Side', '08_Tiger_Back', '09_Tiger_Top', '10_Tiger_ThreeQuarter')))):
    y0 = 220 + row * (chh + 80)
    for i, n in enumerate(ids):
        x0 = 70 + i * (cw + 30)
        z = 1.0 if 'Side' in n else 1.25 if form == 'PIG' and 'Three' not in n else 1.05
        panel(im, d, R + "\\" + n + ".png", (x0, y0, x0 + cw, y0 + chh), n.split('_', 1)[1].replace('_', ' ').upper(), zoom=z)
im.save(OUT + r"\B_Turnaround.png")

# ---------------------------------------------------------------- C: transformation sequence
im, d = canvas('SHEET C  -  TRANSFORMATION SEQUENCE', 'TRANSFORM_PIG_TO_TIGER: 151 frames (5 s at 30 FPS); TransformAmount drives every mechanism')
seq = [('05_Pig_ThreeQuarter', 'F1  |  TA 0.00'), ('15_Transformation_25Percent', 'F35  |  TA 0.25'),
       ('16_Transformation_50Percent', 'F65  |  TA 0.50'), ('17_Transformation_75Percent', 'F95  |  TA 0.75'),
       ('18_Transformation_Complete', 'F142  |  LOCK + SHOCKWAVE'), ('19_Tiger_Roar_VFX', 'TIGER_ROAR  |  F30')]
for i, (n, lab) in enumerate(seq):
    x0, y0 = 70 + (i % 3) * 1240, 200 + (i // 3) * 760
    panel(im, d, R + "\\" + n + ".png", (x0, y0, x0 + 1200, y0 + 720), lab, zoom=1.3 if i < 2 else 1.15)
phases = [(1, 15, 'ENERGY ACTIVATION'), (16, 35, 'ARMOR UNLOCKING'), (36, 65, 'TORSO EXPANSION'), (66, 95, 'LEGS AND PAWS'),
          (96, 120, 'HEAD AND TAIL'), (121, 140, 'ARMOR LOCKING'), (141, 151, 'TIGER AWAKENING')]
x0, x1, y = 70, W - 70, 1790
d.text((x0, y - 70), 'PHASE TIMELINE (frames)', font=font(34, True), fill=ICE)
cols = ['#1E3A4C', '#24465A', '#2A5268', '#305E76', '#366A84', '#3C7692', '#65D9FF']
for i, (a, b, name) in enumerate(phases):
    xa = x0 + (x1 - x0) * (a - 1) / 151
    xb = x0 + (x1 - x0) * b / 151
    d.rectangle([xa + 2, y, xb - 2, y + 120], fill=cols[i])
    d.text((xa + 12, y + 14), '%d-%d' % (a, b), font=font(28, True), fill=WHITE)
    d.text((xa + 12, y + 60), name, font=font(24 if (b - a) > 18 else 20, True), fill=WHITE if i < 6 else GRAPH)
d.text((x0, y + 150), 'Reverse TRANSFORM_TIGER_TO_PIG mirrors the curve.  FULL_TRANSFORMATION_LOOP (16 s): pig idle -> transform -> roar -> run -> reverse -> pig idle; first and last frames match.',
       font=font(28), fill=SILVER)
im.save(OUT + r"\C_Transformation_Sequence.png")

# ---------------------------------------------------------------- D: component breakdown
im, d = canvas('SHEET D  -  COMPONENT BREAKDOWN', 'Where each pig component goes in the tiger form (rigid parts on a two-frame rig: pig frame P -> tiger frame T)')
panel(im, d, R + r"\11_Tiger_Head_Closeup.png", (70, 200, 1290, 900), 'HEAD: FOREHEAD SHIELD, BROWS, MUZZLE, JAW + FANGS')
panel(im, d, R + r"\12_Tiger_Shoulder_Closeup.png", (1320, 200, 2540, 900), 'SHOULDER BLADE + FRONT LEG STAGES')
panel(im, d, R + r"\13_Tiger_Paw_Closeup.png", (2570, 200, 3770, 900), 'PAW: 4 TOES + CHROME CLAWS')
panel(im, d, R + r"\14_Tail_Mechanism.png", (70, 940, 1290, 1640), 'TAIL: 14 SEGMENTS (PIG CURL -> TIGER S-CURVE)')
panel(im, d, R + r"\02_Pig_Side.png", (1320, 940, 2540, 1640), 'PIG SOURCE PARTS', zoom=1.15)
panel(im, d, R + r"\07_Tiger_Side.png", (2570, 940, 3770, 1640), 'TIGER RESULT', zoom=1.05)
mapping = [
    '#PIG PART  ->  TIGER PART',
    'Black saddle shell  ->  splits and folds down as the flank armor',
    'Pig spine (5 segments)  ->  extends; 4 striped torso bands slide out',
    'Short piston legs  ->  stage sleeves telescope into long thick legs',
    'Split hooves  ->  open into paw pads; 4 toes + claws deploy',
    'Snout disc  ->  telescopes back; muzzle bridge + nose slide forward',
]
mapping2 = [
    '#',
    'Big pig ears  ->  tilt back and lower into tiger ears',
    'Cheek plates  ->  swing out as cheek blades (ruff)',
    'Jaw  ->  drops forward; upper/lower fangs deploy for the roar',
    'Curled, nested tail  ->  uncoils into 14 segments',
    'Back light strip  ->  slides down into the spine channel',
]
bullets(d, 70, 1690, mapping, size=30, gap=46)
bullets(d, 1980, 1690, mapping2, size=30, gap=46)
im.save(OUT + r"\D_Component_Breakdown.png")
print('ok')
