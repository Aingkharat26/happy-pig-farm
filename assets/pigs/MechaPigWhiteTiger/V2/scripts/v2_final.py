"""Final presentation stills (01-20). Globals: ONLY = list of shot numbers (optional), RES = (w, h)."""
import sys, importlib, math, os
sys.path.insert(0, r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts")
import bpy
from mathutils import Vector, Matrix
import v2_render as RD
importlib.reload(RD)

G = globals()
OUT = RD.V2 + r"\renders"
RES = G.get('RES', (1920, 1080))
arm = bpy.data.objects[RD.ARM]
sc = bpy.context.scene
CHAR_COLLS = ['02_Shared_Mechanical_Core', '03_Head_Mechanisms', '04_Torso_Armor', '05_Shoulder_Armor',
              '06_Front_Leg_Mechanisms', '07_Rear_Leg_Mechanisms', '08_Paw_And_Claw_Mechanisms', '09_Tail_Mechanisms']
PROPS = {'TransformAmount': 0.0, 'EnergyPulse': 0.0, 'RunTrail': 0.0, 'Shockwave': 0.0}


def char_objs(colls=CHAR_COLLS, filt=None):
    obs = []
    for cn in colls:
        for o in bpy.data.collections[cn].all_objects:
            if o.type == 'MESH' and (filt is None or filt(o)):
                obs.append(o)
    return obs


def bbox(obs):
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in obs:
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, p))
            hi = Vector(map(max, hi, p))
    return lo, hi


def pose_rest(ta, **props):
    """No action, controls at rest, props as given."""
    ad = arm.animation_data
    ad.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)
    rp = arm.pose.bones['Root_CTRL']
    for k, v in PROPS.items():
        rp[k] = float(props.get(k, v))
    rp['TransformAmount'] = float(ta)
    arm.update_tag()
    sc.frame_set(1)
    bpy.context.view_layer.update()


def pose_action(an, frame):
    act = bpy.data.actions[an]
    arm.animation_data.action = act
    arm.animation_data.action_slot = act.slots[0]
    sc.frame_set(frame)
    bpy.context.view_layer.update()


def cam_basis(fwd, up_hint):
    fwd = Vector(fwd).normalized()
    right = fwd.cross(Vector(up_hint)).normalized()
    up = right.cross(fwd).normalized()
    return fwd, right, up


def place(cam, fwd, up_hint, lo, hi, ortho, margin=1.12, lens=50.0, dist=None, shift=(0, 0)):
    fwd, right, up = cam_basis(fwd, up_hint)
    cen = (lo + hi) / 2
    corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    w = max(abs((c - cen).dot(right)) for c in corners) * 2
    h = max(abs((c - cen).dot(up)) for c in corners) * 2
    asp = RES[0] / RES[1]
    M = Matrix((right, up, -fwd)).transposed().to_4x4()
    cd = cam.data
    if ortho:
        cd.type = 'ORTHO'
        cd.ortho_scale = max(w, h * asp) * margin
        loc = cen - fwd * 3.0                    # in front of the cyclorama cove and below the top strip light
    else:
        cd.type = 'PERSP'
        cd.lens = lens
        cd.sensor_fit = 'HORIZONTAL'
        fov_h = 2 * math.atan(cd.sensor_width / (2 * lens))
        fov_v = 2 * math.atan(math.tan(fov_h / 2) / asp)
        depth = max(abs((c - cen).dot(fwd)) for c in corners)
        need = max((w / 2) / math.tan(fov_h / 2), (h / 2) / math.tan(fov_v / 2)) * margin * 0.85 + depth * 0.5
        loc = cen - fwd * (dist or need)
    cd.clip_start, cd.clip_end = 0.1, 60          # 0.01 makes EEVEE render black at ~4 m (depth precision)
    cd.shift_x, cd.shift_y = shift
    M.translation = loc
    cam.matrix_world = M
    sc.camera = cam


def cam():
    c = bpy.data.objects.get('CAM_Final')
    if c is None:
        c = bpy.data.objects.new('CAM_Final', bpy.data.cameras.new('CAM_Final'))
        bpy.data.collections['18_Preview_Cameras'].objects.link(c)
    return c


FRONT, SIDE, BACK, TOP = (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, -1)
TQ = (-0.62, 0.72, -0.30)          # three-quarter from the front-left (character's left side)


def shot(n, name, setup, fwd, ortho, up=(0, 0, 1), target=None, margin=1.12, lens=50.0, look='dark', bloom=0.3, rough=None, notop=False):
    if G.get('ONLY') and n not in G['ONLY']:
        return
    setup()
    lo, hi = bbox(target() if target else char_objs())
    if target is None:
        lo.z = min(lo.z, 0.0)                    # full-body shots keep the floor contact in frame
    c = cam()
    place(c, fwd, up, lo, hi, ortho, margin, lens)
    RD.look(look, bloom)
    if rough is not None:                        # top views: matte floor so the top light does not mirror behind the model
        bs = [x for x in bpy.data.materials['M_Studio_Floor'].node_tree.nodes if x.type == 'BSDF_PRINCIPLED'][0]
        bs.inputs['Roughness'].default_value = rough
    p = OUT + r"\%02d_%s.png" % (n, name)
    top = bpy.data.objects['Light_Top_Strip']
    top.hide_render = notop
    RD.render_cam(c.name, p, res=RES)
    top.hide_render = False
    print('wrote', os.path.basename(p))


pig = lambda: pose_rest(0.0)
tiger = lambda: pose_rest(1.0)
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = G.get('SAMPLES', 48)

shot(1, 'Pig_Front', pig, FRONT, True, margin=1.25)
shot(2, 'Pig_Side', pig, SIDE, True, margin=1.15)
shot(3, 'Pig_Back', pig, BACK, True, margin=1.25)
shot(4, 'Pig_Top', pig, TOP, True, up=(0, -1, 0), margin=1.2, rough=0.85, notop=True)
shot(5, 'Pig_ThreeQuarter', pig, TQ, False, margin=1.0, lens=60)
shot(6, 'Tiger_Front', tiger, FRONT, True, margin=1.15)
shot(7, 'Tiger_Side', tiger, SIDE, True, margin=1.08)
shot(8, 'Tiger_Back', tiger, BACK, True, margin=1.15)
shot(9, 'Tiger_Top', tiger, TOP, True, up=(0, -1, 0), margin=1.1, rough=0.85, notop=True)
shot(10, 'Tiger_ThreeQuarter', tiger, TQ, False, margin=0.98, lens=60)
shot(11, 'Tiger_Head_Closeup', tiger, (-0.55, 0.78, -0.22), False,
     target=lambda: char_objs(['03_Head_Mechanisms']), margin=1.45, lens=85)
shot(12, 'Tiger_Shoulder_Closeup', tiger, (-0.88, 0.35, -0.25), False,
     target=lambda: char_objs(['05_Shoulder_Armor', '06_Front_Leg_Mechanisms'], lambda o: 'FL' in o.name or '_L' in o.name[-3:]),
     margin=1.15, lens=85)
shot(13, 'Tiger_Paw_Closeup', tiger, (-0.55, 0.80, -0.20), False,
     target=lambda: char_objs(['08_Paw_And_Claw_Mechanisms'], lambda o: 'FL' in o.name), margin=1.35, lens=100)
shot(14, 'Tail_Mechanism', tiger, (-0.75, -0.45, -0.35), False,
     target=lambda: char_objs(['09_Tail_Mechanisms']), margin=1.35, lens=70)
both = lambda: char_objs()
shot(15, 'Transformation_25Percent', lambda: pose_action('TRANSFORM_PIG_TO_TIGER', 35), TQ, False, margin=1.05, lens=60)
shot(16, 'Transformation_50Percent', lambda: pose_action('TRANSFORM_PIG_TO_TIGER', 65), TQ, False, margin=1.02, lens=60)
shot(17, 'Transformation_75Percent', lambda: pose_action('TRANSFORM_PIG_TO_TIGER', 95), TQ, False, margin=1.0, lens=60)
shot(18, 'Transformation_Complete', lambda: pose_action('TRANSFORM_PIG_TO_TIGER', 142), TQ, False, margin=1.25, lens=60, bloom=0.7)
shot(19, 'Tiger_Roar_VFX', lambda: pose_action('TIGER_ROAR', 30), (-0.55, 0.80, -0.12), False, margin=1.2, lens=60, bloom=0.7)


def comparison(n=20, name='Final_Pig_Tiger_Comparison'):
    """Pig and tiger side views at the same orthographic scale, rendered transparent and composited side by side."""
    if G.get('ONLY') and n not in G['ONLY']:
        return
    c = cam()
    tiger()
    tlo, thi = bbox(char_objs())
    tlo.z = 0.0
    paths = {}
    cyc = bpy.data.objects['Studio_Cyclorama']
    cyc.hide_render = True                           # transparent cut-outs for the side-by-side layout
    for form, setup in (('pig', pig), ('tiger', tiger)):
        setup()
        lo, hi = bbox(char_objs())
        lo.z = 0.0
        lo.y, hi.y = tlo.y, thi.y                    # same framing box for both forms -> same scale
        hi.z = thi.z
        place(c, SIDE, (0, 0, 1), lo, hi, True, 1.06)
        RD.look('dark', 0.25)
        paths[form] = OUT + r"\checks\cmp20_%s.png" % form
        RD.render_cam(c.name, paths[form], res=(1400, 1000), transparent=True)
    cyc.hide_render = False
    print('wrote cmp20 renders (compose with compose_20.py)')


comparison()
arm.animation_data.action = None
print('done')
