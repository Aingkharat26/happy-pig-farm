"""Component transformation map (live Blender): for every render part, its OWN motion between TransformAmount 0 and 1
(relative to the parent part it rides on), and the TransformAmount window in which it moves, read from the driver
curves of its MCH_TF bone (and any driver on the part object). Writes V2/TRANSFORMATION_MAP.md."""
import bpy, math
from mathutils import Vector

V2 = r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2"
STEP = 'none'
exec(open(V2 + r"\scripts\v2_game.py", encoding='utf-8').read())
PHASES = [(1, 15, 'Energy activation'), (16, 35, 'Armor unlocking'), (36, 65, 'Torso expansion'),
          (66, 95, 'Legs and paws'), (96, 120, 'Head and tail'), (121, 140, 'Armor locking'), (141, 151, 'Tiger awakening')]
PH_TH = {'Energy activation': 'ปลุกพลังงาน', 'Armor unlocking': 'ปลดล็อกเกราะ', 'Torso expansion': 'ขยายลำตัว',
         'Legs and paws': 'ขาและอุ้งเท้า', 'Head and tail': 'หัวและหาง', 'Armor locking': 'ล็อกเกราะ',
         'Tiger awakening': 'เสือตื่น'}


def ta_curve():
    """TransformAmount per frame of TRANSFORM_PIG_TO_TIGER, read from the action itself."""
    act = bpy.data.actions['TRANSFORM_PIG_TO_TIGER']
    ad = arm.animation_data
    ad.action = act
    if ad.action_slot is None and act.slots:
        ad.action_slot = act.slots[0]
    out = []
    for f in range(int(act.frame_range[0]), int(act.frame_range[1]) + 1):
        sc.frame_set(f)
        out.append((f, float(arm.pose.bones['Root_CTRL']['TransformAmount'])))
    ad.action = None
    return out


CURVE = ta_curve()


def frame_of(ta, last=False):
    if last:      # last frame still below the end of the window, +1
        for f, v in CURVE:
            if v >= ta - 1e-4:
                return f
        return CURVE[-1][0]
    for f, v in CURVE:
        if v > ta + 1e-4:
            return max(CURVE[0][0], f - 1)
    return CURVE[-1][0]


def phase_of(f):
    for a, b, n in PHASES:
        if a <= f <= b:
            return n
    return PHASES[-1][2]


def window(fcs):
    """TA range where any of the driver curves changes value."""
    xs = [i / 400 for i in range(401)]
    lo, hi = None, None
    for fc in fcs:
        vals = [fc.evaluate(x) for x in xs]
        for i in range(400):
            if abs(vals[i + 1] - vals[i]) > 1e-6:
                lo = xs[i] if lo is None else min(lo, xs[i])
                hi = xs[i + 1] if hi is None else max(hi, xs[i + 1])
    return lo, hi


def anchor_of(bone_name):
    """The bone the part rides on: first ancestor that is not an MCH_TF helper."""
    for b in arm.data.bones[bone_name].parent_recursive:
        if not b.name.startswith('MCH_TF_'):
            return b.name
    return None


def anchor_matrix(name):
    return arm.matrix_world @ arm.pose.bones[name].matrix if name else arm.matrix_world.copy()


def centre_local(o):
    return sum((Vector(c) for c in o.bound_box), Vector()) / 8


ps = parts()
ad = arm.animation_data
bone_fc = {}
for fc in ad.drivers:
    if fc.data_path.startswith('pose.bones["MCH_TF_'):
        bone_fc.setdefault(fc.data_path.split('"')[1][len('MCH_TF_'):], []).append(fc)

state = {}
for ta in (0.0, 1.0):
    pose_form(ta)
    for o in ps:
        an = anchor_of(o.parent_bone) if o.parent_bone else None
        rel = anchor_matrix(an).inverted() @ o.matrix_world
        state[(o.name, ta)] = (rel @ centre_local(o), rel.to_quaternion(), rel.to_scale(), o.matrix_world @ centre_local(o))
# parts moved by a scripted object driver or by bone constraints (pistons): sample the motion relative to the anchor
def needs_sampling(o):
    if o.animation_data and len(o.animation_data.drivers):
        return True
    return bool(o.parent_bone and arm.pose.bones[o.parent_bone].constraints) or o.parent_bone not in bone_fc


SAMPLED = {}
smp = [o for o in ps if needs_sampling(o)]
NS = 40
prev = {}
for i in range(NS + 1):
    pose_form(i / NS)
    for o in smp:
        an = anchor_of(o.parent_bone) if o.parent_bone else None
        rel = anchor_matrix(an).inverted() @ o.matrix_world
        cur = (rel @ centre_local(o), rel.to_quaternion())
        if o.name in prev:
            c0, q0 = prev[o.name]
            da = math.degrees(q0.rotation_difference(cur[1]).angle)
            if (cur[0] - c0).length > 0.0005 or min(da, 360 - da) > 0.3:
                lo, hi = SAMPLED.get(o.name, (None, None))
                SAMPLED[o.name] = ((i - 1) / NS if lo is None else lo, i / NS)
        prev[o.name] = cur
CONSTRAINED = {o.name: sorted({c.type for c in arm.pose.bones[o.parent_bone].constraints})
               for o in smp if o.parent_bone and arm.pose.bones[o.parent_bone].constraints}
print('sampled', len(smp), {k: v for k, v in SAMPLED.items()}, CONSTRAINED)
rest(False)
pose_form(0.0)

rows = []
for o in ps:
    c0, q0, s0, w0 = state[(o.name, 0.0)]
    c1, q1, s1, w1 = state[(o.name, 1.0)]
    slide = (c1 - c0).length * 100
    ang = math.degrees(q0.rotation_difference(q1).angle)
    ang = min(ang, 360 - ang)
    grow = max(s1[i] / s0[i] for i in range(3)) if min(s0) > 1e-6 else 1.0
    fcs = list(bone_fc.get(o.parent_bone, []))
    if o.name in SAMPLED:
        lo, hi = SAMPLED[o.name]
    else:
        lo, hi = window(fcs) if fcs else (None, None)
    if lo is not None and (slide > 0.05 or ang > 0.5 or abs(grow - 1) > 0.01):
        f0, f1 = frame_of(lo), frame_of(hi, last=True)
        win, frames = '%.2f-%.2f' % (lo, hi), '%d-%d' % (f0, f1)
        p0, p1 = phase_of(f0), phase_of(f1)
        ph = PH_TH[p0] if p0 == p1 else '%s → %s' % (PH_TH[p0], PH_TH[p1])
        if 'DAMPED_TRACK' in CONSTRAINED.get(o.name, ()):
            ph += ' (ลูกสูบเล็งตามขา: Damped Track)'
        elif 'IK' in CONSTRAINED.get(o.name, ()):
            ph += ' (ข้อพับตาม IK)'
    else:
        win, frames, ph = '-', '-', 'เคลื่อนตามชิ้นแม่'
    coll = [c.name for c in o.users_collection][0]
    rows.append(dict(coll=coll, name=o.name, bone=o.parent_bone, anchor=anchor_of(o.parent_bone) or 'armature',
                     slide=slide, ang=ang, grow=grow, win=win, frames=frames, ph=ph, world=(w1 - w0).length * 100))

TH = {'02_Shared_Mechanical_Core': 'แกนกลไก (Shared mechanical core)', '03_Head_Mechanisms': 'หัว (Head)',
      '04_Torso_Armor': 'เกราะลำตัว (Torso armor)', '05_Shoulder_Armor': 'เกราะไหล่ (Shoulder armor)',
      '06_Front_Leg_Mechanisms': 'ขาหน้า (Front legs)', '07_Rear_Leg_Mechanisms': 'ขาหลัง (Rear legs)',
      '08_Paw_And_Claw_Mechanisms': 'กีบ/อุ้งเท้า/กรงเล็บ (Hooves, paws, claws)', '09_Tail_Mechanisms': 'หาง (Tail)'}
MAPPING = [
    ('Black saddle shell (อานสีดำ)', 'แยกออกแล้วพับลงเป็นเกราะสีข้าง (flank armor)'),
    ('Pig spine 5 segments (กระดูกสันหลัง 5 ข้อ)', 'ยืดออก และแถบลายเสือ 4 แถบเลื่อนออกมา'),
    ('Short piston legs (ขาลูกสูบสั้น)', 'ปลอกขาแต่ละชั้นยืดซ้อน (telescope) เป็นขาเสือยาวหนา'),
    ('Split hooves (กีบแยก)', 'กางออกเป็นอุ้งเท้า นิ้ว 4 นิ้ว + กรงเล็บกางออก'),
    ('Snout disc (จมูกหมู)', 'หดถอยเข้าไป สันจมูกเสือ + จมูกเลื่อนออกมาข้างหน้า'),
    ('Big pig ears (หูหมูใหญ่)', 'เอียงไปด้านหลังและลดต่ำลงเป็นหูเสือ'),
    ('Cheek plates (แผ่นแก้ม)', 'เหวี่ยงออกเป็นใบมีดแก้ม (ruff)'),
    ('Jaw (ขากรรไกร)', 'ยื่นลงมาข้างหน้า เขี้ยวบน/ล่างกางออกตอนคำราม'),
    ('Curled, nested tail (หางม้วนซ้อน)', 'คลายออกเป็นหาง 14 ข้อ'),
    ('Back light strip (แถบไฟหลัง)', 'เลื่อนลงเก็บในร่องกระดูกสันหลัง'),
]
moving = [r for r in rows if r['win'] != '-']
L = ['# แผนที่การแปลงร่างของชิ้นส่วน: Mecha Pig ↔ White Tiger (V2)', '',
     'สร้างอัตโนมัติจาก `scripts/v2_map.py` โดยวัดชิ้นส่วนจริงทั้ง %d ชิ้นในไฟล์ `Mecha_Pig_White_Tiger_Transformer_V2.blend`'
     % len(rows), '',
     'ไม่มีการซ่อนหรือสลับชิ้น (no visibility swap): ทุกชิ้นอยู่ในฉากทั้งสองร่าง แล้วเลื่อน หมุน และล็อกเข้าที่ '
     'ด้วยกระดูก MCH_TF ที่ TransformAmount ขับผ่าน driver curve', '',
     '## สรุปชิ้นหลัก (หมู → เสือ)', '', '| ร่างหมู | กลายเป็นร่างเสือ |', '|---|---|']
L += ['| %s | %s |' % m for m in MAPPING]
L += ['', '## ช่วงของการแปลงร่าง (TRANSFORM_PIG_TO_TIGER, 151 เฟรม, 30 FPS)', '',
      '| เฟรม | ช่วง | TransformAmount |', '|---|---|---|']
for a, b, n in PHASES:
    va = [v for f, v in CURVE if f == a][0]
    vb = [v for f, v in CURVE if f == b][0]
    L.append('| %d-%d | %s (%s) | %.2f → %.2f |' % (a, b, PH_TH[n], n, va, vb))
L += ['', 'TIGER_TO_PIG ใช้กลไกชุดเดียวกันย้อนกลับ (TransformAmount 1 → 0)', '',
      '## วิธีอ่านตาราง', '',
      '- **เลื่อน (ซม.)** คือระยะที่จุดกึ่งกลางชิ้นเลื่อนเทียบกับชิ้นแม่ที่มันเกาะอยู่ (ไม่รวมการขยายของทั้งตัว)',
      '- **หมุน (°)** คือมุมหมุนของชิ้นเทียบกับชิ้นแม่',
      '- **ช่วง TA / เฟรม** อ่านจาก driver curve ของกระดูก MCH_TF ของชิ้นนั้นโดยตรง',
      '- **เคลื่อนตามชิ้นแม่** คือชิ้นที่ไม่มีกลไกของตัวเอง เกาะไปกับชิ้นแม่ (ระยะเลื่อนในโลกรวมอยู่ในคอลัมน์สุดท้าย)', '',
      'ชิ้นที่มีกลไกของตัวเอง: **%d / %d** ชิ้น' % (len(moving), len(rows)), '']
for coll in TH:
    rs = sorted([r for r in rows if r['coll'] == coll], key=lambda r: r['name'])
    if not rs:
        continue
    L += ['## %s' % TH[coll], '',
          '| ชิ้นส่วน | กระดูก | เกาะกับ | เลื่อน (ซม.) | หมุน (°) | ช่วง TA | เฟรม | ช่วงการแปลงร่าง | เลื่อนในโลก (ซม.) |',
          '|---|---|---|---:|---:|---|---|---|---:|']
    L += ['| %s | %s | %s | %.1f | %.0f | %s | %s | %s | %.1f |' % (
        r['name'], r['bone'], r['anchor'], r['slide'], r['ang'], r['win'], r['frames'], r['ph'], r['world']) for r in rs]
    L.append('')
open(V2 + r"\TRANSFORMATION_MAP.md", 'w', encoding='utf-8', newline='\n').write('\n'.join(L))
print('map rows', len(rows), 'own mechanism', len(moving))
from collections import Counter
print(Counter(r['ph'] for r in rows).most_common())
