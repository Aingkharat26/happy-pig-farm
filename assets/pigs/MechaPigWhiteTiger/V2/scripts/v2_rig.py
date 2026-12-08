"""Skeleton + transformation rig for the V2 Mecha Pig <-> White Tiger.

Every moving joint is a pair of bones:
    MCH_TF_<name>  driven only (drivers read Root_CTRL["TransformAmount"], never keyframed)
    <name>         animation control (keyframed by the locomotion actions, never driven)
so the transform layer and the locomotion layer never touch the same channel.
"""
import bpy, math
from mathutils import Vector, Matrix, Euler
import v2_lib as L

ARM_NAME = 'ARM_Mecha_Pig_WhiteTiger'
PROP_OWNER = 'Root_CTRL'
PROP = 'TransformAmount'


class Bone:
    def __init__(self, name, parent, P=None, T=None, Prel=None, Trel=None, length=0.05, coll='Body',
                 mch=True, win=(0.3, 0.7), keys=None, zP=None, zT=None, deform=False, shape='circle',
                 shape_scale=1.0, tscale=None, pscale=None):
        self.tscale = tscale      # optional local scale reached in the tiger form (retracting panels)
        self.pscale = pscale      # optional local scale held in the pig form (1 at the tiger end unless tscale)
        self.name, self.parent = name, parent
        self.P_def, self.T_def, self.Prel, self.Trel = P, T, Prel, Trel
        self.length, self.coll, self.mch, self.win = length, coll, mch, win
        self.keys = keys            # optional extra keys: list of (t, frac, offset Matrix)
        self.zP, self.zT = zP, zT
        self.shape, self.shape_scale = shape, shape_scale
        self.P = self.T = None


class Skeleton:
    def __init__(self):
        self.bones = {}
        self.order = []
        self.seg_len = {}   # telescopic segment -> (pig length, tiger length, extra stages)

    def add(self, name, parent, **kw):
        b = Bone(name, parent, **kw)
        self.bones[name] = b
        self.order.append(name)
        return b

    # resolve absolute frames in both forms
    def resolve(self):
        for n in self.order:
            b = self.bones[n]
            par = self.bones.get(b.parent)
            if isinstance(b.P_def, Matrix):
                b.P = b.P_def.copy()
            elif b.P_def is not None:
                b.P = L.bone_frame(*b.P_def, z_hint=b.zP)
                if b.length == 0.05:
                    b.length = max((Vector(b.P_def[1]) - Vector(b.P_def[0])).length, 0.02)
            else:
                b.P = par.P @ (b.Prel or Matrix())
            if isinstance(b.T_def, Matrix):
                b.T = b.T_def.copy()
            elif b.T_def is not None:
                b.T = L.bone_frame(*b.T_def, z_hint=b.zT)
            elif b.Trel is not None:
                b.T = par.T @ b.Trel
            else:
                # follows its parent rigidly: same local relation as in the pig form
                b.T = par.T @ (par.P.inverted() @ b.P)

    def frame(self, name, form):
        b = self.bones[name]
        return b.P if form == 'P' else b.T


def mirror_pts(pts):
    return tuple((-p[0], p[1], p[2]) for p in pts)


def build_skeleton():
    S = Skeleton()
    A = S.add
    A('Root_CTRL', None, P=((0, 0, 0), (0, 0.32, 0)), T=((0, 0, 0), (0, 0.32, 0)), mch=False, coll='Root',
      shape='root', shape_scale=1.0)
    # ground lock: driven Z correction keeps the lowest paw on the floor through the transformation
    A('MCH_GroundLock', 'Root_CTRL', P=((0, 0, 0), (0, 0.1, 0)), T=((0, 0, 0), (0, 0.1, 0)), mch=False,
      coll='MCH')
    A('Body_CTRL', 'MCH_GroundLock', P=((0, 0.05, 0.30), (0, -0.07, 0.30)), T=((0, 0.05, 0.64), (0, -0.07, 0.64)),
      win=(0.28, 0.72), coll='Body', shape='box', shape_scale=2.2)
    A('Pelvis_CTRL', 'Body_CTRL', P=((0, 0.24, 0.31), (0, 0.14, 0.315)), T=((0, 0.50, 0.625), (0, 0.38, 0.645)),
      win=(0.28, 0.72), coll='Body', shape='circle', shape_scale=1.6)
    # telescopic spine pelvis -> chest
    py = [0.14, 0.096, 0.052, 0.008, -0.036, -0.08]
    pz = [0.315, 0.318, 0.322, 0.325, 0.328, 0.33]
    ty = [0.38, 0.232, 0.084, -0.064, -0.212, -0.36]
    tz = [0.645, 0.665, 0.672, 0.672, 0.668, 0.660]
    prev = 'Pelvis_CTRL'
    for i in range(5):
        n = 'Spine_%02d' % (i + 1)
        A(n, prev, P=((0, py[i], pz[i]), (0, py[i + 1], pz[i + 1])),
          T=((0, ty[i], tz[i]), (0, ty[i + 1], tz[i + 1])), win=(0.30 + 0.02 * i, 0.68 + 0.02 * i),
          coll='Spine', shape='circle', shape_scale=1.3)
        prev = n
    A('Chest_CTRL', prev, P=((0, -0.08, 0.33), (0, -0.15, 0.335)), T=((0, -0.36, 0.66), (0, -0.48, 0.66)),
      win=(0.30, 0.72), coll='Body', shape='circle', shape_scale=1.7)
    A('Neck_CTRL', 'Chest_CTRL', P=((0, -0.15, 0.36), (0, -0.225, 0.355)), T=((0, -0.48, 0.66), (0, -0.62, 0.615)),
      win=(0.45, 0.82), coll='Head', shape='circle', shape_scale=1.2)
    A('Head_CTRL', 'Neck_CTRL', P=((0, -0.225, 0.355), (0, -0.345, 0.355)), T=((0, -0.62, 0.615), (0, -0.74, 0.59)), pscale=(1.22, 1.22, 1.22), tscale=(1.18, 1.18, 1.18),
      win=(0.55, 0.88), coll='Head', shape='circle', shape_scale=1.6)

    # ---------------- legs (left defined, right mirrored)
    legs = {
        'FL': dict(parent='Chest_CTRL', chain=[
            ('Shoulder', ((0.135, -0.03, 0.40), (0.16, -0.05, 0.30)), ((0.20, -0.31, 0.845), (0.235, -0.40, 0.60))),
            ('Upper', ((0.16, -0.05, 0.30), (0.16, -0.09, 0.12)), ((0.235, -0.40, 0.60), (0.235, -0.31, 0.35))),   # Ref03 side: elbow tucked under the chest
            ('Lower', ((0.16, -0.09, 0.12), (0.16, -0.09, -0.02)), ((0.235, -0.31, 0.35), (0.235, -0.64, 0.125))),   # forearm reaches far forward (stalk)
            ('Wrist', ((0.16, -0.09, -0.02), (0.16, -0.09, -0.065)), ((0.235, -0.64, 0.125), (0.235, -0.69, 0.058))),
            ('Paw', ((0.16, -0.09, -0.065), (0.16, -0.14, -0.07)), ((0.235, -0.69, 0.058), (0.235, -0.78, 0.036))),
        ], stages={'Upper': (1, 0.15), 'Lower': (2, 0.085), 'Wrist': (1, 0.04)}),
        'RL': dict(parent='Pelvis_CTRL', chain=[
            ('Hip', ((0.08, 0.22, 0.32), (0.16, 0.25, 0.30)), ((0.10, 0.50, 0.63), (0.205, 0.53, 0.60))),
            ('Upper', ((0.16, 0.25, 0.30), (0.16, 0.30, 0.125)), ((0.205, 0.53, 0.60), (0.205, 0.38, 0.37))),
            ('Lower', ((0.16, 0.30, 0.125), (0.16, 0.33, -0.015)), ((0.205, 0.38, 0.37), (0.205, 0.61, 0.17))),
            ('Hock', ((0.16, 0.33, -0.015), (0.16, 0.33, -0.065)), ((0.205, 0.61, 0.17), (0.205, 0.575, 0.058))),
            ('Paw', ((0.16, 0.33, -0.065), (0.16, 0.28, -0.07)), ((0.205, 0.575, 0.058), (0.205, 0.485, 0.036))),
        ], stages={'Upper': (1, 0.15), 'Lower': (2, 0.095), 'Hock': (1, 0.06)}),
    }
    wins = {'Shoulder': (0.36, 0.70), 'Hip': (0.36, 0.70), 'Upper': (0.38, 0.72), 'Lower': (0.40, 0.74),
            'Wrist': (0.55, 0.84), 'Hock': (0.55, 0.84), 'Paw': (0.62, 0.88)}
    for side in ('L', 'R'):
        for leg, d in legs.items():
            lg = leg[0] + side       # FL -> FL / FR ; RL -> RL / RR
            prev = d['parent']
            for seg, Pp, Tp in d['chain']:
                if side == 'R':
                    Pp, Tp = mirror_pts(Pp), mirror_pts(Tp)
                n = 'Leg_%s_%s' % (lg, seg)
                A(n, prev, P=Pp, T=Tp, win=wins[seg], coll='Leg_' + ('Front' if leg == 'FL' else 'Rear'),
                  shape='circle', shape_scale=0.9)
                prev = n
                st = d['stages'].get(seg)
                if st:
                    count, _ = st
                    lp = (Vector(Pp[1]) - Vector(Pp[0])).length
                    lt = (Vector(Tp[1]) - Vector(Tp[0])).length
                    ext = (lt - lp) / count          # each stage slides out by an equal share
                    S.seg_len[n] = (lp, lt, count)
                    for k in range(count):
                        sn = '%s_Stage%d' % (n, k + 2)
                        # telescopic stage: nested at rest (pig), slid out along the segment in tiger form
                        A(sn, prev, Prel=Matrix.Translation((0, 0.0, 0)), Trel=Matrix.Translation((0, ext, 0)),
                          length=0.04, win=(wins[seg][0] + 0.03 + 0.03 * k, wins[seg][1] + 0.02), coll='Telescopic',
                          shape='box', shape_scale=0.5)
                        prev = sn
    S.resolve()
    return S


# --------------------------------------------------------------------------- rig construction
def ensure_widgets(coll):
    """Simple control shapes stored in a hidden widget collection."""
    W = {}

    def wgt(name, verts, edges):
        me = bpy.data.meshes.get(name) or bpy.data.meshes.new(name)
        me.clear_geometry()
        me.from_pydata(verts, edges, [])
        ob = bpy.data.objects.get(name) or bpy.data.objects.new(name, me)
        if ob.name not in coll.objects:
            coll.objects.link(ob)
        return ob

    n = 32
    circ = [(math.cos(L.TAU * i / n) * 0.5, 0.0, math.sin(L.TAU * i / n) * 0.5) for i in range(n)]
    W['circle'] = wgt('WGT_Circle', circ, [(i, (i + 1) % n) for i in range(n)])
    box = [(-.5, 0, -.5), (.5, 0, -.5), (.5, 0, .5), (-.5, 0, .5), (-.5, 1, -.5), (.5, 1, -.5), (.5, 1, .5), (-.5, 1, .5)]
    W['box'] = wgt('WGT_Box', [(x * .4, y, z * .4) for x, y, z in box],
                   [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)])
    rt = [(math.cos(L.TAU * i / n) * 0.9, math.sin(L.TAU * i / n) * 0.9, 0) for i in range(n)]
    arrow = [(0, -1.25, 0), (-0.15, -1.0, 0), (0.15, -1.0, 0)]
    W['root'] = wgt('WGT_Root', rt + arrow, [(i, (i + 1) % n) for i in range(n)] + [(n, n + 1), (n + 1, n + 2), (n + 2, n)])
    dia = [(0, 0, .5), (.5, 0, 0), (0, 0, -.5), (-.5, 0, 0)]
    W['diamond'] = wgt('WGT_Diamond', dia, [(0, 1), (1, 2), (2, 3), (3, 0)])
    for o in W.values():
        o.hide_render = True
        o.hide_viewport = True
    return W


BONE_COLLS = {
    'Root': ('CTRL_Root_Master', 'THEME09'), 'Body': ('CTRL_Body_Spine', 'THEME03'),
    'Spine': ('CTRL_Body_Spine', 'THEME03'), 'Head': ('CTRL_Head_Face', 'THEME04'),
    'Face': ('CTRL_Head_Face', 'THEME04'), 'Leg_Front': ('CTRL_Front_Legs', 'THEME01'),
    'Leg_Rear': ('CTRL_Rear_Legs', 'THEME01'), 'Paw': ('CTRL_Paws_Claws', 'THEME07'),
    'Armor': ('CTRL_Armor', 'THEME11'), 'Tail': ('CTRL_Tail', 'THEME06'),
    'Telescopic': ('CTRL_Telescopic', 'THEME12'), 'IK': ('CTRL_IK', 'THEME02'),
    'FX': ('CTRL_Energy_FX', 'THEME05'), 'MCH': ('MCH_Transform', None), 'Piston': ('MCH_Pistons', None),
}


def build_armature(S, coll, widgets):
    old = bpy.data.objects.get(ARM_NAME)
    if old:
        arm_data = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if arm_data.users == 0:
            bpy.data.armatures.remove(arm_data)
    ad = bpy.data.armatures.new(ARM_NAME)
    arm = bpy.data.objects.new(ARM_NAME, ad)
    coll.objects.link(arm)
    ad.display_type = 'STICK'
    arm.show_in_front = True
    vl = bpy.context.view_layer
    for o in vl.objects:
        o.select_set(False)
    vl.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = ad.edit_bones
    made = {}
    for n in S.order:
        b = S.bones[n]
        par_name = b.parent
        if b.mch:
            m = eb.new('MCH_TF_' + n)
            m.length = b.length
            m.matrix = b.P
            m.use_deform = False
            if par_name:
                m.parent = made[par_name]
            made['MCH_TF_' + n] = m
            c = eb.new(n)
            c.length = b.length * 0.8
            c.matrix = b.P
            c.parent = m
            c.use_deform = False
            made[n] = c
        else:
            c = eb.new(n)
            c.length = b.length
            c.matrix = b.P
            c.use_deform = False
            if par_name:
                c.parent = made[par_name]
            made[n] = c
    bpy.ops.object.mode_set(mode='OBJECT')
    # bone collections
    bcs = {}
    for key, (cname, theme) in BONE_COLLS.items():
        bc = ad.collections.get(cname) or ad.collections.new(cname)
        bcs[key] = bc
    for n in S.order:
        b = S.bones[n]
        key = b.coll if b.coll in bcs else 'Body'
        if b.mch:
            bcs['MCH'].assign(ad.bones['MCH_TF_' + n])
            bcs[key].assign(ad.bones[n])
        else:
            bcs[key].assign(ad.bones[n])
    bcs['MCH'].is_visible = False
    bcs['Piston'].is_visible = False
    for n in S.order:
        b = S.bones[n]
        pb = arm.pose.bones[n]
        theme = BONE_COLLS.get(b.coll, ('', 'THEME03'))[1]
        if b.coll not in ('MCH', 'Piston'):
            pb.custom_shape = widgets.get(b.shape, widgets['circle'])
            s = b.shape_scale
            pb.custom_shape_scale_xyz = (s, s, s)
            if theme:
                pb.color.palette = theme
        pb.rotation_mode = 'XYZ'
        if b.mch:
            arm.pose.bones['MCH_TF_' + n].rotation_mode = 'XYZ'
    return arm


def basis_for(S, name, form, arm):
    """Local basis that brings bone `name` (or MCH) to its frame in `form`, with all controls at rest."""
    b = S.bones[name]
    par = S.bones.get(b.parent)
    if par is None:
        return Matrix()
    rest_rel = par.P.inverted() @ b.P
    want_rel = (par.P if form == 'P' else par.T).inverted() @ (b.P if form == 'P' else b.T)
    return rest_rel.inverted() @ want_rel


def add_prop(arm, owner, prop, val=0.0, mn=0.0, mx=1.0, desc=''):
    pb = arm.pose.bones[owner]
    pb[prop] = val
    ui = pb.id_properties_ui(prop)
    ui.update(min=mn, max=mx, soft_min=mn, soft_max=mx, default=val, description=desc)
    pb.property_overridable_library_set('["%s"]' % prop, True)


def ease_keys(win, n=7):
    """Default key fractions for a window: smooth ease in/out samples."""
    t0, t1 = win
    out = []
    for i in range(n):
        f = i / (n - 1)
        s = f * f * (3 - 2 * f)
        out.append((t0 + (t1 - t0) * f, s))
    return out


def driven_channels(arm, S, name, keys, scales=None):
    """keys: list of (t, Matrix basis). Writes drivers on MCH_TF_<name> loc/rot reading TransformAmount."""
    pbn = 'MCH_TF_' + name if S.bones[name].mch else name
    pb = arm.pose.bones[pbn]
    pb.rotation_mode = 'XYZ'
    locs, rots = [], []
    prev_e = None
    for t, M in keys:
        l, q, s = M.decompose()
        e = q.to_euler('XYZ', prev_e) if prev_e else q.to_euler('XYZ')
        prev_e = e
        locs.append((t, l))
        rots.append((t, e))
    made = 0
    chans = [('location', locs), ('rotation_euler', rots)]
    if scales:
        chans.append(('scale', scales))
    for path, series in chans:
        for i in range(3):
            vals = [v[i] for _, v in series]
            if path != 'scale' and max(abs(x) for x in vals) < 1e-5 and abs(vals[-1] - vals[0]) < 1e-5:
                continue
            if path == 'scale' and max(abs(x - 1.0) for x in vals) < 1e-5:
                continue
            fc = pb.driver_add(path, i)
            dr = fc.driver
            dr.type = 'AVERAGE'
            for v in list(dr.variables):
                dr.variables.remove(v)
            var = dr.variables.new()
            var.name = 'ta'
            var.type = 'SINGLE_PROP'
            var.targets[0].id_type = 'OBJECT'
            var.targets[0].id = arm
            var.targets[0].data_path = 'pose.bones["%s"]["%s"]' % (PROP_OWNER, PROP)
            for m in list(fc.modifiers):
                fc.modifiers.remove(m)
            fc.keyframe_points.clear()
            for (t, _), x in zip(series, vals):
                kp = fc.keyframe_points.insert(t, x, options={'FAST'})
                kp.interpolation = 'BEZIER'
                kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
            fc.extrapolation = 'CONSTANT'
            fc.update()
            made += 1
    return made


def wire_transform_drivers(arm, S):
    total = 0
    for n in S.order:
        b = S.bones[n]
        if not b.mch:
            continue
        BT = basis_for(S, n, 'T', arm)
        fr = []
        if b.keys:
            keys = []
            for t, frac, off in b.keys:
                keys.append((t, L.lerp_mat(Matrix(), BT, frac) @ off))
                fr.append((t, frac))
        else:
            keys = [(t, L.lerp_mat(Matrix(), BT, f)) for t, f in ease_keys(b.win)]
            fr = list(ease_keys(b.win))
        scales = None
        if b.tscale or b.pscale:
            s0, s1 = b.pscale or (1.0, 1.0, 1.0), b.tscale or (1.0, 1.0, 1.0)
            scales = [(t, Vector([a + (c - a) * f for a, c in zip(s0, s1)])) for t, f in fr]
        total += driven_channels(arm, S, n, keys, scales)
    return total
