"""Geometry, material and animation helpers for the Christmas Pork Factory build.
Units: metres. 1 Roblox stud = 0.28 m. Blender front = -Y, right = +X, up = +Z.
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix, Euler

STUD = 0.28
FPS = 60
CLIP_LEN = 252
CLIP_GAP = 300           # clip k starts at 1 + (k-1)*300
SCENE_END = 1200


def clip_start(k):
    return 1 + (k - 1) * CLIP_GAP


def clip_end(k):
    return clip_start(k) + CLIP_LEN - 1


# ---------------------------------------------------------------- materials
MATS = {}


def mat(name, color, rough=0.55, metal=0.0, emit=None, emit_strength=0.0, alpha=1.0, spec=0.5):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    m.diffuse_color = (*color, alpha)
    MATS[name] = m
    return m


def emission_input(m):
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    return bsdf.inputs["Emission Strength"]


# ---------------------------------------------------------------- builder
def _M(loc=(0, 0, 0), rot=(0, 0, 0)):
    return Matrix.Translation(Vector(loc)) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()


def _S(s):
    return Matrix.Diagonal((s[0], s[1], s[2], 1.0))


class B:
    """Accumulates primitives (world coordinates) into one mesh object."""

    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []

    def _mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _tag(self, verts, m, smooth):
        idx = self._mi(m)
        faces = {f for v in verts for f in v.link_faces}
        for f in faces:
            f.material_index = idx
            f.smooth = smooth
        return faces

    def box(self, m, size, loc=(0, 0, 0), rot=(0, 0, 0), M=None):
        M = (M if M is not None else _M(loc, rot)) @ _S(size)
        r = bmesh.ops.create_cube(self.bm, size=1.0, matrix=M)
        self._tag(r["verts"], m, False)
        return self

    def cyl(self, m, r, h, loc=(0, 0, 0), rot=(0, 0, 0), segs=16, r2=None, M=None, smooth=True):
        """Cylinder/cone centred on loc, axis local Z."""
        M = M if M is not None else _M(loc, rot)
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segs,
                                    radius1=r, radius2=(r if r2 is None else r2), depth=h, matrix=M)
        faces = self._tag(res["verts"], m, smooth)
        for f in faces:  # flat caps
            if len(f.verts) > 4:
                f.smooth = False
        return self

    def sph(self, m, r, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), u=14, v=8, M=None):
        M = (M if M is not None else _M(loc, rot)) @ _S(scale)
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=u, v_segments=v, radius=r, matrix=M)
        self._tag(res["verts"], m, True)
        return self

    def tor(self, m, R, r, loc=(0, 0, 0), rot=(0, 0, 0), seg=24, sseg=8, arc=360.0, M=None):
        M = M if M is not None else _M(loc, rot)
        n = seg if arc >= 360 else seg + 1
        rings = []
        for i in range(n):
            a = math.radians(arc) * i / seg
            c = Vector((math.cos(a) * R, math.sin(a) * R, 0))
            out = Vector((math.cos(a), math.sin(a), 0))
            ring = []
            for j in range(sseg):
                b = 2 * math.pi * j / sseg
                p = c + out * (math.cos(b) * r) + Vector((0, 0, math.sin(b) * r))
                ring.append(self.bm.verts.new(M @ p))
            rings.append(ring)
        allv = [v for rr in rings for v in rr]
        pairs = range(n) if arc >= 360 else range(n - 1)
        for i in pairs:
            a, b2 = rings[i], rings[(i + 1) % n]
            for j in range(sseg):
                self.bm.faces.new((a[j], a[(j + 1) % sseg], b2[(j + 1) % sseg], b2[j]))
        if arc < 360:
            self.bm.faces.new(list(reversed(rings[0])))
            self.bm.faces.new(rings[-1])
        self._tag(allv, m, True)
        return self

    def prism(self, m, pts, thick, M):
        """pts: 2D (x, z) outline in local XZ, extruded along local Y by thick (centred)."""
        f = [self.bm.verts.new(M @ Vector((x, -thick / 2, z))) for x, z in pts]
        b = [self.bm.verts.new(M @ Vector((x, thick / 2, z))) for x, z in pts]
        n = len(pts)
        self.bm.faces.new(list(reversed(f)))
        self.bm.faces.new(b)
        for i in range(n):
            self.bm.faces.new((f[i], f[(i + 1) % n], b[(i + 1) % n], b[i]))
        self._tag(f + b, m, False)
        return self

    def tube(self, m, pts, r, segs=8, caps=True):
        pts = [Vector(p) for p in pts]
        n = len(pts)
        tans = []
        for i in range(n):
            a = pts[max(i - 1, 0)]
            b = pts[min(i + 1, n - 1)]
            tans.append((b - a).normalized())
        up = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
        u = tans[0].cross(up).normalized()
        rings = []
        prev_t = tans[0]
        for i in range(n):
            t = tans[i]
            q = prev_t.rotation_difference(t)
            u = (q @ u).normalized()
            v = t.cross(u).normalized()
            prev_t = t
            ring = [self.bm.verts.new(pts[i] + (u * math.cos(2 * math.pi * j / segs) + v * math.sin(2 * math.pi * j / segs)) * r)
                    for j in range(segs)]
            rings.append(ring)
        for i in range(n - 1):
            a, b = rings[i], rings[i + 1]
            for j in range(segs):
                self.bm.faces.new((a[j], a[(j + 1) % segs], b[(j + 1) % segs], b[j]))
        if caps:
            self.bm.faces.new(list(reversed(rings[0])))
            self.bm.faces.new(rings[-1])
        self._tag([v for rr in rings for v in rr], m, True)
        return self

    def done(self, name, coll, pivot=(0, 0, 0), bevel=0.0, segs=2, parent=None):
        piv = Vector(pivot)
        bmesh.ops.translate(self.bm, verts=self.bm.verts, vec=-piv)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        ob.location = piv
        coll.objects.link(ob)
        if bevel > 0:
            md = ob.modifiers.new("Bevel", "BEVEL")
            md.width = bevel
            md.segments = segs
            md.limit_method = "ANGLE"
            md.angle_limit = math.radians(35)
            md.use_clamp_overlap = True
        if parent is not None:
            ob.parent = parent
            ob.matrix_parent_inverse = parent.matrix_world.inverted()
        return ob


def arc(center, R, a0, a1, n, plane="XZ"):
    pts = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        c, s = math.cos(a) * R, math.sin(a) * R
        if plane == "XZ":
            pts.append((center[0] + c, center[1], center[2] + s))
        elif plane == "YZ":
            pts.append((center[0], center[1] + c, center[2] + s))
        else:
            pts.append((center[0] + c, center[1] + s, center[2]))
    return pts


# ---------------------------------------------------------------- animation
ACTIONS = {}
TWEENS = []          # exported to JSON for Roblox TweenService


def action_for(name):
    if name not in ACTIONS:
        a = bpy.data.actions.new(name)
        a.use_fake_user = True
        ACTIONS[name] = a
    return ACTIONS[name]


def bind(idb, action_name):
    act = action_for(action_name)
    ad = idb.animation_data or idb.animation_data_create()
    if ad.action is not None and ad.action != act:
        raise RuntimeError(f"{idb.name} already uses {ad.action.name}, not {action_name}")
    if ad.action is None:
        slot = act.slots.new(id_type=idb.id_type, name=idb.name)
        ad.action = act
        ad.action_slot = slot
    return act


def clip_action(k):
    return f"Upgrade_LV0{k}_to_LV0{k + 1}"


def _set_interp(ob, mode_by_path):
    ad = ob.animation_data
    if not ad or not ad.action:
        return
    for layer in ad.action.layers:
        for st in layer.strips:
            cb = st.channelbag(ad.action_slot)
            if cb is None:
                continue
            for fc in cb.fcurves:
                mode = mode_by_path.get(fc.data_path)
                for kp in fc.keyframe_points:
                    if mode:
                        kp.interpolation = mode
                    else:
                        kp.interpolation = "BEZIER"
                        kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def show_at(ob, frame, action_name):
    """Hidden before `frame`, visible from it (constant keys)."""
    bind(ob, action_name)
    for f, hid in ((frame - 1, True), (frame, False)):
        ob.hide_render = hid
        ob.hide_viewport = hid
        ob.keyframe_insert("hide_render", frame=f)
        ob.keyframe_insert("hide_viewport", frame=f)
    ob.hide_render = ob.hide_viewport = False


def assemble(ob, k, t, dur, off=(0, 0, 0), rot=(0, 0, 0), scale=None, settle=0.06, new=True, kind="fly", order=None):
    """Key a physical assembly move inside clip k at local frame t (0..251)."""
    an = clip_action(k)
    f0 = clip_start(k) + t
    f1 = f0 + dur
    assert f1 <= clip_end(k), (ob.name, f1, clip_end(k))
    bind(ob, an)
    fin_loc = ob.location.copy()
    fin_rot = ob.rotation_euler.copy()
    fin_scl = ob.scale.copy()
    off = Vector(off)
    rr = Vector([math.radians(a) for a in rot])
    if new:
        show_at(ob, f0, an)
    # start
    ob.location = fin_loc + off
    ob.rotation_euler = Euler(Vector(fin_rot) + rr)
    if scale is not None:
        ob.scale = Vector([fin_scl[i] * scale[i] for i in range(3)])
    ob.keyframe_insert("location", frame=f0)
    ob.keyframe_insert("rotation_euler", frame=f0)
    ob.keyframe_insert("scale", frame=f0)
    # overshoot / settle
    if settle > 0:
        fm = f0 + int(dur * 0.72)
        d = -off.normalized() * settle if off.length > 1e-6 else Vector((0, 0, -settle))
        ob.location = fin_loc + d
        ob.rotation_euler = Euler(Vector(fin_rot) - rr * 0.05)
        if scale is not None:
            ob.scale = Vector([fin_scl[0] * 1.06, fin_scl[1] * 1.06, fin_scl[2] * 0.92])
        else:
            ob.scale = fin_scl
        ob.keyframe_insert("location", frame=fm)
        ob.keyframe_insert("rotation_euler", frame=fm)
        ob.keyframe_insert("scale", frame=fm)
    ob.location, ob.rotation_euler, ob.scale = fin_loc, fin_rot, fin_scl
    ob.keyframe_insert("location", frame=f1)
    ob.keyframe_insert("rotation_euler", frame=f1)
    ob.keyframe_insert("scale", frame=f1)
    _set_interp(ob, {"hide_render": "CONSTANT", "hide_viewport": "CONSTANT"})
    ob["anim_clip"] = an
    ob["anim_start_frame"] = f0
    TWEENS.append(dict(name=ob.name, clip=an, kind=kind, start_s=round(t / FPS, 4), dur_s=round(dur / FPS, 4),
                       offset_m=list(off), rot_offset_deg=list(rot), scale_from=(list(scale) if scale else None),
                       settle_m=settle, appears=new))


def wiggle(ob, k, t, dur, axis=1, amp=6.0, cycles=3):
    """Damped swing of an object already in place (bells, sausages)."""
    an = clip_action(k)
    bind(ob, an)
    base = ob.rotation_euler.copy()
    f0 = clip_start(k) + t
    steps = cycles * 2
    for i in range(steps + 1):
        f = f0 + int(dur * i / steps)
        r = base.copy()
        if 0 < i < steps:
            r[axis] = base[axis] + math.radians(amp) * (1 - i / steps) * (1 if i % 2 else -1)
        ob.rotation_euler = r
        ob.keyframe_insert("rotation_euler", frame=f)
    ob.rotation_euler = base
    _set_interp(ob, {"hide_render": "CONSTANT", "hide_viewport": "CONSTANT"})
    TWEENS.append(dict(name=ob.name, clip=an, kind="swing", start_s=round(t / FPS, 4), dur_s=round(dur / FPS, 4),
                       axis="XYZ"[axis], amp_deg=amp, cycles=cycles))


def light_on(idb_list, k, t, dur):
    """Fade light energies / emission strengths up inside clip k. idb_list: [(id, data_path_owner, attr, value)]."""
    an = clip_action(k)
    f0 = clip_start(k) + t
    for owner, attr, value, idb in idb_list:
        bind(idb, an)
        setattr(owner, attr, 0.0)
        owner.keyframe_insert(attr, frame=f0)
        setattr(owner, attr, value)
        owner.keyframe_insert(attr, frame=f0 + dur)
    TWEENS.append(dict(name=",".join(i[3].name for i in idb_list), clip=an, kind="lights_on",
                       start_s=round(t / FPS, 4), dur_s=round(dur / FPS, 4)))
