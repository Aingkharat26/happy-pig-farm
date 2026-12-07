"""V2 actions (30 FPS, in place). Locomotion legs are solved per frame with a planar 2-bone solve on the FK
controls (paw head follows a stance/swing foot path; wrist/hock and paw angles are set explicitly), so feet
stay planted without baking an IK constraint. Transform actions only key Root_CTRL["TransformAmount"] (the
drivers move every MCH_TF bone) plus light body/head/jaw acting. No channel is both keyed and driven:
actions key control bones and Root_CTRL props only; drivers only write MCH_TF_* bones and MCH_GroundLock."""
import sys, importlib, math
sys.path.insert(0, r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts")
import bpy
from mathutils import Vector, Matrix
from bpy_extras import anim_utils

ARM = 'ARM_Mecha_Pig_WhiteTiger'
arm = bpy.data.objects[ARM]
PB = arm.pose.bones
TAU = math.tau
FPS = 30
LEGS = ('FL', 'FR', 'RL', 'RR')
CONTROLS = [pb for pb in PB if not pb.name.startswith('MCH_') and not pb.name.startswith('Piston_')]


def segs(lg):
    mid = 'Wrist' if lg[0] == 'F' else 'Hock'
    return ['Leg_%s_Upper' % lg, 'Leg_%s_Lower' % lg, 'Leg_%s_%s' % (lg, mid), 'Leg_%s_Paw' % lg]


# ------------------------------------------------------------------ channel set keyed by every action
TAIL = ['Tail_%02d' % (k + 1) for k in range(14)]
CH = []
for lg in LEGS:
    CH.append(('Leg_%s_%s' % (lg, 'Shoulder' if lg[0] == 'F' else 'Hip'), 'rotation_euler', 0))
    for n in segs(lg):
        CH.append((n, 'rotation_euler', 0))
CH += [('Body_CTRL', 'location', 1), ('Body_CTRL', 'location', 2), ('Body_CTRL', 'rotation_euler', 0)]
for i in range(1, 6):
    CH += [('Spine_%02d' % i, 'rotation_euler', 0), ('Spine_%02d' % i, 'rotation_euler', 2)]
CH += [('Chest_CTRL', 'rotation_euler', 0), ('Neck_CTRL', 'rotation_euler', 0), ('Neck_CTRL', 'rotation_euler', 2),
       ('Head_CTRL', 'rotation_euler', 0), ('Head_CTRL', 'rotation_euler', 2), ('Jaw_CTRL', 'rotation_euler', 0),
       ('Head_Ear_L', 'rotation_euler', 0), ('Head_Ear_R', 'rotation_euler', 0)]
for t in TAIL:
    CH += [(t, 'rotation_euler', 0), (t, 'rotation_euler', 2)]
PROPS = ['TransformAmount', 'EnergyPulse', 'RunTrail', 'Shockwave']


# ------------------------------------------------------------------ helpers
def ss(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def ramp(f, f0, f1):
    return ss((f - f0) / float(f1 - f0)) if f1 != f0 else float(f >= f1)


def ang(v):
    return math.atan2(v[2], v[1])


def wrap(a):
    return (a + math.pi) % TAU - math.pi


def rad(d):
    return math.radians(d)


def world_body(dy=0.0, dz=0.0, pitch=0.0):
    """Body_CTRL points forward (local Y = world -Y, local Z = world down)."""
    return {('Body_CTRL', 'location', 1): -dy, ('Body_CTRL', 'location', 2): -dz,
            ('Body_CTRL', 'rotation_euler', 0): pitch}


def apply(ch, props):
    for pb in CONTROLS:
        pb.location = (0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
    for (b, path, i), v in ch.items():
        getattr(PB[b], path)[i] = v
    for k, v in props.items():
        PB['Root_CTRL'][k] = float(v)
    arm.update_tag()
    bpy.context.view_layer.update()


def joints(lg):
    mw = arm.matrix_world
    n = segs(lg)
    return [mw @ PB[n[0]].head, mw @ PB[n[1]].head, mw @ PB[n[2]].head, mw @ PB[n[3]].head, mw @ PB[n[3]].tail]


REST = {}


def capture_rest():
    for ta in (0.0, 1.0):
        apply({}, {'TransformAmount': ta, 'EnergyPulse': 0, 'RunTrail': 0})
        REST[ta] = {lg: [p.copy() for p in joints(lg)] for lg in LEGS}


def bend_sign(J):
    a, b = J[1] - J[0], J[2] - J[1]
    return 1 if (a.y * b.z - a.z * b.y) >= 0 else -1


def solve(lg, ta, spec, out):
    """spec = (dy, dz, wrist_flex, paw_curl) offsets of the paw head from its rest position (world)."""
    dy, dz, flex, curl = spec
    R = REST[ta][lg]
    J = joints(lg)
    l1, l2, l3 = (J[1] - J[0]).length, (J[2] - J[1]).length, (J[3] - J[2]).length
    P3 = R[3] + Vector((0, dy, dz))
    phw = ang(R[3] - R[2]) + flex
    php = ang(R[4] - R[3]) + curl
    P2 = P3 - l3 * Vector((0, math.cos(phw), math.sin(phw)))
    dv = Vector((0, P2.y - J[0].y, P2.z - J[0].z))
    d = min(max(dv.length, abs(l1 - l2) * 1.001 + 1e-4), (l1 + l2) * 0.999)
    a1 = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    beta = math.atan2(dv.z, dv.y)
    want = bend_sign(R)
    best = None
    for s in (1, -1):
        t1 = beta + s * a1
        J1 = J[0] + l1 * Vector((0, math.cos(t1), math.sin(t1)))
        a, b = J1 - J[0], P2 - J1
        sg = 1 if (a.y * b.z - a.z * b.y) >= 0 else -1
        if best is None or sg == want:
            best = (t1, J1)
            if sg == want:
                break
    t1, J1 = best
    t2 = ang(P2 - J1)
    c1, c2, cw, cp = ang(J[1] - J[0]), ang(J[2] - J[1]), ang(J[3] - J[2]), ang(J[4] - J[3])
    d1 = wrap(t1 - c1)
    d2 = wrap(t2 - (c2 + d1))
    d3 = wrap(phw - (cw + d1 + d2))
    d4 = wrap(php - (cp + d1 + d2 + d3))
    n = segs(lg)
    for nm, v in zip(n, (d1, d2, d3, d4)):
        out[(nm, 'rotation_euler', 0)] = v


def bake_frame(fn, f):
    """fn(f) -> (channels, props, legs or None, ta_for_rest). Returns full channel/prop values for frame f."""
    ch, props, legs = fn(f)
    full = {c: 0.0 for c in CH}
    full.update(ch)
    apply(full, props)
    if legs:
        ta = 1.0 if props.get('TransformAmount', 0) > 0.5 else 0.0
        for lg in LEGS:
            solve(lg, ta, legs[lg], full)
    for p in PROPS:
        full[('PROP', p)] = float(props.get(p, 0.0))
    return full


# ------------------------------------------------------------------ gait
def foot(phase, duty, stride, lift):
    phase %= 1.0
    if phase < duty:
        s = phase / duty
        return -stride / 2 + stride * s, 0.0, 0.0
    s = (phase - duty) / (1 - duty)
    e = 0.5 - 0.5 * math.cos(math.pi * s)
    return stride / 2 - stride * e, lift * math.sin(math.pi * s) ** 0.85, math.sin(math.pi * s)


def gait_legs(t, cfg):
    legs = {}
    sh = {}
    for lg in LEGS:
        y, z, sw = foot(t + cfg['phase'][lg], cfg['duty'], cfg['stride'], cfg['lift'])
        fr = lg[0] == 'F'
        flex = sw * rad(cfg['flex_f'] if fr else cfg['flex_r'])
        curl = sw * rad(cfg['curl'])
        legs[lg] = (y, z, flex, curl)
        sh[('Leg_%s_%s' % (lg, 'Shoulder' if fr else 'Hip'), 'rotation_euler', 0)] = y * cfg.get('scap', 0.6)
    return legs, sh


def tail_wave(t, amp_x, amp_z, lag, base_x=0.0, freq=1.0, start=0):
    ch = {}
    for k, n in enumerate(TAIL):
        if k < start:
            continue
        w = (k - start + 1) / (len(TAIL) - start)
        ch[(n, 'rotation_euler', 0)] = base_x + amp_x * w * math.sin(TAU * (freq * t) - k * lag)
        ch[(n, 'rotation_euler', 2)] = amp_z * w * math.sin(TAU * (freq * t) - k * lag + 0.6)
    return ch


def head_level(ch, pitch_total, k=0.75):
    ch[('Neck_CTRL', 'rotation_euler', 0)] = ch.get(('Neck_CTRL', 'rotation_euler', 0), 0) - pitch_total * k * 0.5
    ch[('Head_CTRL', 'rotation_euler', 0)] = ch.get(('Head_CTRL', 'rotation_euler', 0), 0) - pitch_total * k * 0.5


# ------------------------------------------------------------------ actions
def make_cycle(N, cfg, ta, form):
    def fn(f):
        t = (f - 1) / float(N)
        legs, ch = gait_legs(t, cfg)
        bob = cfg['bob'] * math.cos(TAU * cfg['bobf'] * t + cfg.get('bob_ph', 0))
        pitch = rad(cfg['pitch']) * math.sin(TAU * t + cfg.get('pitch_ph', 0))
        ch.update(world_body(0, bob, pitch))
        flex = rad(cfg['spine']) * math.sin(TAU * t + cfg.get('spine_ph', 0))
        yaw = rad(cfg['yaw']) * math.sin(TAU * t)
        for i in range(1, 6):
            ch[('Spine_%02d' % i, 'rotation_euler', 0)] = flex / 5
            ch[('Spine_%02d' % i, 'rotation_euler', 2)] = yaw / 5
        head_level(ch, pitch + flex, 0.8)
        ch[('Head_CTRL', 'rotation_euler', 2)] = -yaw * 0.6
        ch.update(tail_wave(t, rad(cfg['tail_x']), rad(cfg['tail_z']), 0.35, rad(cfg.get('tail_base', 0)),
                            cfg.get('tail_f', 1), start=cfg.get('tail_start', 0)))
        ear = rad(cfg.get('ear', 0)) * math.sin(TAU * cfg['bobf'] * t + 1.2)
        ch[('Head_Ear_L', 'rotation_euler', 0)] = ear
        ch[('Head_Ear_R', 'rotation_euler', 0)] = ear
        if form == 'T':
            ch[('Jaw_CTRL', 'rotation_euler', 0)] = rad(cfg.get('jaw', 0)) * (0.5 + 0.5 * math.sin(TAU * t))
        props = {'TransformAmount': ta, 'EnergyPulse': cfg.get('energy', 0.15), 'RunTrail': cfg.get('trail', 0)}
        return ch, props, legs
    return fn


PIG_WALK = dict(phase={'RL': 0.0, 'FL': 0.25, 'RR': 0.5, 'FR': 0.75}, duty=0.64, stride=0.11, lift=0.035,
                flex_f=32, flex_r=22, curl=20, bob=0.006, bobf=2, bob_ph=0.0, pitch=1.2, spine=1.5, yaw=3.0,
                tail_x=8, tail_z=16, tail_start=10, ear=8, energy=0.12, scap=0.9)
PIG_RUN = dict(phase={'FL': 0.0, 'RR': 0.0, 'FR': 0.5, 'RL': 0.5}, duty=0.42, stride=0.18, lift=0.055,
               flex_f=45, flex_r=30, curl=25, bob=0.012, bobf=2, bob_ph=0.3, pitch=2.5, spine=3, yaw=2.0,
               tail_x=14, tail_z=22, tail_f=2, tail_start=10, ear=16, energy=0.2, scap=0.9)
TIGER_WALK = dict(phase={'RL': 0.0, 'FL': 0.25, 'RR': 0.5, 'FR': 0.75}, duty=0.62, stride=0.34, lift=0.075,
                  flex_f=48, flex_r=28, curl=22, bob=0.012, bobf=2, bob_ph=0.0, pitch=1.5, spine=2.0, yaw=4.0,
                  tail_x=5, tail_z=9, tail_base=-1.5, ear=0, jaw=2, energy=0.15, scap=0.8)
TIGER_RUN = dict(phase={'RL': 0.0, 'RR': 0.09, 'FL': 0.46, 'FR': 0.56}, duty=0.36, stride=0.62, lift=0.13,
                 flex_f=70, flex_r=40, curl=30, bob=0.032, bobf=1, bob_ph=1.9, pitch=5.0, pitch_ph=0.6,
                 spine=8.0, spine_ph=2.2, yaw=1.0, tail_x=7, tail_z=5, tail_base=-3.0, ear=0, jaw=4,
                 energy=0.35, trail=1.0, scap=0.5)
TIGER_SPRINT = dict(TIGER_RUN, duty=0.31, stride=0.80, lift=0.15, bob=0.04, pitch=6.0, spine=11.0, tail_base=-4.0,
                    energy=0.5, jaw=6)


def idle_fn(N, ta, form):
    def fn(f):
        t = (f - 1) / float(N)
        breath = math.sin(TAU * 2 * t)
        ch = world_body(0, 0.0035 * breath, rad(0.6) * breath)
        ch[('Chest_CTRL', 'rotation_euler', 0)] = rad(0.8) * breath
        ch[('Head_CTRL', 'rotation_euler', 2)] = rad(10 if form == 'P' else 8) * math.sin(TAU * t)
        ch[('Head_CTRL', 'rotation_euler', 0)] = rad(3) * math.sin(TAU * 2 * t + 0.8)
        ch[('Neck_CTRL', 'rotation_euler', 2)] = rad(4) * math.sin(TAU * t - 0.4)
        flick = math.exp(-((f - 30) / 3.0) ** 2) + math.exp(-((f - 72) / 3.0) ** 2)
        ch[('Head_Ear_L', 'rotation_euler', 0)] = rad(18) * flick
        ch[('Head_Ear_R', 'rotation_euler', 0)] = rad(18) * math.exp(-((f - 52) / 3.0) ** 2)
        if form == 'P':
            ch.update(tail_wave(t, rad(6), rad(14), 0.5, 0, 3, start=10))
        else:
            ch.update(tail_wave(t, rad(4), rad(10), 0.4, 0, 1, start=0))
            ch[('Jaw_CTRL', 'rotation_euler', 0)] = rad(3) * (0.5 - 0.5 * math.cos(TAU * t))
        props = {'TransformAmount': ta, 'EnergyPulse': 0.15 + 0.08 * (0.5 + 0.5 * breath), 'RunTrail': 0}
        legs = {lg: (0.0, 0.0, 0.0, 0.0) for lg in LEGS}
        return ch, props, legs
    return fn


def jump_fn(N, ta, form):
    big = form == 'T'
    if big:
        keys = [(1, 0), (9, -0.08), (13, 0.06), (20, 0.40), (27, 0.06), (30, -0.09), (37, 0)]
        pk = [(1, 0), (9, rad(3)), (13, rad(-9)), (20, 0), (27, rad(4)), (30, rad(5)), (37, 0)]
        tk0, tk1, la0, la1 = 11, 14, 25, 28
    else:
        keys = [(1, 0), (8, -0.035), (11, 0.03), (16, 0.16), (21, 0.02), (24, -0.045), (31, 0)]
        pk = [(1, 0), (8, rad(2)), (11, rad(-6)), (16, 0), (21, rad(3)), (24, rad(4)), (31, 0)]
        tk0, tk1, la0, la1 = 10, 12, 19, 22

    def interp(K, f):
        for (f0, v0), (f1, v1) in zip(K, K[1:]):
            if f0 <= f <= f1:
                return v0 + (v1 - v0) * ss((f - f0) / float(f1 - f0))
        return K[-1][1]

    def fn(f):
        dz = interp(keys, f)
        pitch = interp(pk, f)
        ch = world_body(0, dz, pitch)
        air = ramp(f, tk0, tk1) * (1 - ramp(f, la0, la1))
        head_level(ch, pitch, 0.6)
        ch.update(tail_wave((f - 1) / N, rad(10) * air, rad(4), 0.3, rad(-10 if big else 0) * air,
                            1, start=0 if big else 10))
        legs = {}
        for lg in LEGS:
            fr = lg[0] == 'F'
            reach = (-0.10 if fr else 0.10) if big else (-0.02 if fr else 0.03)
            tuck = 0.07 if big else 0.04
            legs[lg] = (air * reach, air * (max(dz, 0) + tuck), air * rad(35 if fr else 15), air * rad(20))
        if big:
            ch[('Jaw_CTRL', 'rotation_euler', 0)] = rad(8) * air
        props = {'TransformAmount': ta, 'EnergyPulse': 0.2 + 0.5 * air, 'RunTrail': 0.6 * air}
        return ch, props, legs
    return fn


def roar_fn(N=60, speed=1.0):
    def fn(f):
        g = 1 + (f - 1) * speed
        lean = ramp(g, 1, 10) * (1 - ramp(g, 12, 20))          # rear back, head up
        lunge = ramp(g, 12, 20) * (1 - ramp(g, 46, 58))         # thrust forward and down
        ch = world_body(0.03 * lean - 0.05 * lunge, -0.04 * lunge, rad(-4) * lean + rad(4) * lunge)
        ch[('Neck_CTRL', 'rotation_euler', 0)] = rad(-12) * lean + rad(-6) * lunge
        ch[('Head_CTRL', 'rotation_euler', 0)] = rad(-14) * lean + rad(-10) * lunge
        jaw = ramp(g, 14, 22) * (1 - ramp(g, 44, 56))
        shake = math.sin(g * 1.9) * rad(2.0) * jaw
        ch[('Jaw_CTRL', 'rotation_euler', 0)] = rad(34) * jaw + shake
        ch[('Head_CTRL', 'rotation_euler', 2)] = shake * 1.5
        ch[('Head_Ear_L', 'rotation_euler', 0)] = rad(-32) * jaw
        ch[('Head_Ear_R', 'rotation_euler', 0)] = rad(-32) * jaw
        for i in range(1, 6):
            ch[('Spine_%02d' % i, 'rotation_euler', 0)] = rad(-1.5) * lunge
        ch.update(tail_wave((g - 1) / 60.0, rad(12), rad(16), 0.4, rad(-8) * jaw, 2, start=0))
        props = {'TransformAmount': 1.0, 'EnergyPulse': 0.2 + 0.8 * jaw, 'RunTrail': 0,
                 'Shockwave': min(1.0, max(0.0, (g - 18) / 30.0))}
        legs = {lg: (0.0, 0.0, 0.0, 0.0) for lg in LEGS}
        return ch, props, legs
    return fn


# TransformAmount stage curve (frames 1..151), stages per the brief
STAGES = [(1, 0.0), (15, 0.10), (35, 0.25), (65, 0.50), (95, 0.75), (120, 0.90), (140, 1.0), (151, 1.0)]


def ta_curve(f):
    if f <= STAGES[0][0]:
        return 0.0
    for (f0, v0), (f1, v1) in zip(STAGES, STAGES[1:]):
        if f0 <= f <= f1:
            x = (f - f0) / float(f1 - f0)
            return v0 + (v1 - v0) * (0.55 * ss(x) + 0.45 * x)
    return STAGES[-1][1]


def transform_fn(reverse=False):
    def fn(f):
        g = 152 - f if reverse else f
        ta = ta_curve(g)
        energy = ramp(g, 1, 15) * (0.85 + 0.15 * math.sin(g * 0.6))
        if reverse:
            energy = ramp(f, 1, 12) * (1 - ramp(f, 132, 151)) * (0.85 + 0.15 * math.sin(f * 0.6))
        else:
            energy *= 1 - 0.4 * ramp(g, 140, 151)
        crouch = ramp(g, 16, 30) * (1 - ramp(g, 60, 90))
        ch = world_body(0, -0.02 * crouch, rad(1.5) * crouch)
        if not reverse:
            roar = ramp(g, 141, 146)
            ch[('Jaw_CTRL', 'rotation_euler', 0)] = rad(30) * roar
            ch[('Head_CTRL', 'rotation_euler', 0)] = rad(-10) * roar
            ch[('Neck_CTRL', 'rotation_euler', 0)] = rad(-6) * roar
            ch[('Head_Ear_L', 'rotation_euler', 0)] = rad(-25) * roar
            ch[('Head_Ear_R', 'rotation_euler', 0)] = rad(-25) * roar
        else:
            settle = math.exp(-((f - 144) / 3.0) ** 2)
            ch[('Head_CTRL', 'rotation_euler', 2)] = rad(8) * settle * math.sin(f * 1.4)
            ch[('Head_Ear_L', 'rotation_euler', 0)] = rad(15) * settle
            ch[('Head_Ear_R', 'rotation_euler', 0)] = rad(15) * settle
        sw = 0.0 if reverse else min(1.0, max(0.0, (g - 128) / 22.0))
        props = {'TransformAmount': ta, 'EnergyPulse': energy, 'RunTrail': 0, 'Shockwave': sw}
        return ch, props, None
    return fn


ACTIONS = [
    ('PIG_IDLE', 90, idle_fn(90, 0.0, 'P'), True),
    ('PIG_WALK', 36, make_cycle(36, PIG_WALK, 0.0, 'P'), True),
    ('PIG_RUN', 24, make_cycle(24, PIG_RUN, 0.0, 'P'), True),
    ('PIG_JUMP', 30, jump_fn(30, 0.0, 'P'), False),
    ('TRANSFORM_PIG_TO_TIGER', 150, transform_fn(False), False),
    ('TIGER_IDLE', 90, idle_fn(90, 1.0, 'T'), True),
    ('TIGER_WALK', 42, make_cycle(42, TIGER_WALK, 1.0, 'T'), True),
    ('TIGER_RUN', 24, make_cycle(24, TIGER_RUN, 1.0, 'T'), True),
    ('TIGER_SPRINT', 18, make_cycle(18, TIGER_SPRINT, 1.0, 'T'), True),
    ('TIGER_ROAR', 60, roar_fn(60), False),
    ('TIGER_JUMP', 36, jump_fn(36, 1.0, 'T'), False),
    ('TRANSFORM_TIGER_TO_PIG', 150, transform_fn(True), False),
]


def full_loop_plan():
    """FULL_TRANSFORMATION_LOOP (480 frames): list of (start, length, fn, local_offset)."""
    pig_idle = idle_fn(90, 0.0, 'P')
    return [(1, 60, pig_idle, 0), (61, 150, transform_fn(False), 0), (211, 30, roar_fn(60, 2.0), 0),
            (241, 60, make_cycle(24, TIGER_RUN, 1.0, 'T'), 0), (301, 150, transform_fn(True), 0),
            (451, 30, pig_idle, 60)]


# ------------------------------------------------------------------ writing actions
def write_action(name, frames, data, cyclic):
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = act
    slot = act.slots[0] if len(act.slots) else act.slots.new(id_type='OBJECT', name=arm.name)
    arm.animation_data.action_slot = slot
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)
    keys = list(data[0].keys())
    for key in keys:
        if key[0] == 'PROP':
            dp, idx, grp = 'pose.bones["Root_CTRL"]["%s"]' % key[1], 0, 'Transform'
        else:
            dp, idx, grp = 'pose.bones["%s"].%s' % (key[0], key[1]), key[2], key[0]
        fc = cb.fcurves.new(dp, index=idx, group_name=grp)
        n = len(frames)
        fc.keyframe_points.add(n)
        co = []
        for f, d in zip(frames, data):
            co += [float(f), float(d[key])]
        fc.keyframe_points.foreach_set('co', co)
        fc.keyframe_points.foreach_set('interpolation', [1] * n)      # LINEAR (every frame is keyed)
        fc.update()
    act.use_frame_range = True
    act.frame_start, act.frame_end = frames[0], frames[-1]
    act.use_cyclic = cyclic
    return act


def bake(name, N, fn, cyclic):
    frames = list(range(1, N + 2))           # last frame == first frame for loops; N+1 frames otherwise
    data = []
    for f in frames:
        data.append(bake_frame(fn, 1 if (cyclic and f == N + 1) else f))
    return write_action(name, frames, data, cyclic)


def bake_full():
    plan = full_loop_plan()
    frames = list(range(1, 482))
    data = []
    X = 8                                     # crossfade frames between sections

    def sec_at(f):
        for s, ln, fn, off in plan:
            if s <= f < s + ln or (f == 481 and s == plan[-1][0]):
                return s, ln, fn, off
        return plan[-1]

    for f in frames:
        if f == 481:
            data.append(dict(data[0]))
            continue
        s, ln, fn, off = sec_at(f)
        cur = bake_frame(fn, f - s + 1 + off)
        i = [p[0] for p in plan].index(s)
        if i > 0 and f - s < X:
            ps, pln, pfn, poff = plan[i - 1]
            prev = bake_frame(pfn, pln + poff + (f - s) + 1)
            w = ss((f - s + 1) / float(X + 1))
            cur = {k: prev[k] * (1 - w) + cur[k] * w for k in cur}
        data.append(cur)
    return write_action('FULL_TRANSFORMATION_LOOP', frames, data, True)


def run(only=None):
    sc = bpy.context.scene
    sc.render.fps = FPS
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = None
    # IK off for all baked FK actions
    for lg in LEGS:
        PB['Root_CTRL']['IK_FK_Leg_' + lg] = 0.0
    capture_rest()
    made = []
    for name, N, fn, cyc in ACTIONS:
        if only and name not in only:
            continue
        ad.action = None
        made.append(bake(name, N, fn, cyc))
    if not only or 'FULL_TRANSFORMATION_LOOP' in only:
        ad.action = None
        made.append(bake_full())
    ad.action = None
    apply({c: 0.0 for c in CH}, {'TransformAmount': 0.0, 'EnergyPulse': 0.0, 'RunTrail': 0.0, 'Shockwave': 0.0})
    return [(a.name, tuple(a.frame_range), len(anim_utils.action_get_channelbag_for_slot(a, a.slots[0]).fcurves))
            for a in made]


if __name__ == '__main__' or True:
    print(run(globals().get('ONLY')))
