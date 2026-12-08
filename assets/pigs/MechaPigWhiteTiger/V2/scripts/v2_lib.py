"""Shared helpers for the Mecha Pig <-> White Tiger V2 build (Blender 5.3, data API only).

Conventions
- 1 unit = 1 m, character faces -Y, +X is the character's left, Z up, ground at z = 0.
- Every bone has two armature-space frames: P (pig form, = rest pose) and T (tiger form).
- Mesh parts are rigid: parented to one bone (parent_type BONE), never deformed.
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix, Euler, Quaternion

TAU = math.tau


# --------------------------------------------------------------------------- colours / materials
def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexcol(h, a=1.0):
    h = h.lstrip('#')
    return tuple(srgb_to_lin(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4)) + (a,)


PALETTE = {
    'Ceramic_White': '#F2F4F7', 'Graphite_Black': '#15191F', 'Dark_Titanium': '#30363D',
    'Brushed_Silver': '#A8B3BD', 'Ice_Blue': '#65D9FF', 'White_Energy': '#DFFAFF',
}


def _bsdf(m):
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            return n


def _reset(m):
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (600, 0)
    return nt, out


def mat_pbr(name, base, metallic=0.0, rough=0.4, coat=0.0, coat_rough=0.08, aniso=0.0,
            emission=None, estr=0.0, spec=0.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt, out = _reset(m)
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = base
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = coat_rough
    b.inputs['Specular IOR Level'].default_value = spec
    if aniso:
        b.inputs['Anisotropic'].default_value = aniso
    if emission:
        b.inputs['Emission Color'].default_value = emission
        b.inputs['Emission Strength'].default_value = estr
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    return m


def mat_striped(name, field_attr='StripeField'):
    """Ceramic white armour with flush black tiger stripes read from a per-vertex float attribute
    (StripeField > 0 inside a stripe). The stripes are colour only: no geometry is raised."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt, out = _reset(m)
    attr = nt.nodes.new('ShaderNodeAttribute')
    attr.attribute_type = 'GEOMETRY'
    attr.attribute_name = field_attr
    attr.location = (-700, 0)
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.interpolation_type = 'SMOOTHSTEP'
    mr.inputs['From Min'].default_value = -0.0025
    mr.inputs['From Max'].default_value = 0.0025
    mr.location = (-480, 0)
    nt.links.new(attr.outputs['Fac'], mr.inputs['Value'])
    # stripes are revealed by TransformAmount (driver on StripeReveal); objects with the custom property
    # stripe_always = 1 keep their markings in the pig form
    rev = nt.nodes.new('ShaderNodeValue')
    rev.name = rev.label = 'StripeReveal'
    rev.outputs[0].default_value = 1.0
    oa = nt.nodes.new('ShaderNodeAttribute')
    oa.attribute_type = 'OBJECT'
    oa.attribute_name = 'stripe_always'
    mxn = nt.nodes.new('ShaderNodeMath')
    mxn.operation = 'MAXIMUM'
    nt.links.new(rev.outputs[0], mxn.inputs[0])
    nt.links.new(oa.outputs['Fac'], mxn.inputs[1])
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(mr.outputs['Result'], mul.inputs[0])
    nt.links.new(mxn.outputs[0], mul.inputs[1])
    # shared plates with the object property pig_dark = 1 read graphite in the pig form (Ref03: dark pig body)
    # and turn white as the stripes are revealed
    pd = nt.nodes.new('ShaderNodeAttribute')
    pd.attribute_type = 'OBJECT'
    pd.attribute_name = 'pig_dark'
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    nt.links.new(rev.outputs[0], inv.inputs[1])
    dk = nt.nodes.new('ShaderNodeMath')
    dk.operation = 'MULTIPLY'
    nt.links.new(pd.outputs['Fac'], dk.inputs[0])
    nt.links.new(inv.outputs[0], dk.inputs[1])
    mx2 = nt.nodes.new('ShaderNodeMath')
    mx2.operation = 'MAXIMUM'
    nt.links.new(mul.outputs[0], mx2.inputs[0])
    nt.links.new(dk.outputs[0], mx2.inputs[1])
    stripe_out = mx2.outputs[0]
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.inputs['A'].default_value = hexcol(PALETTE['Ceramic_White'])
    mix.inputs['B'].default_value = hexcol(PALETTE['Graphite_Black'])
    mix.location = (-250, 100)
    nt.links.new(stripe_out, mix.inputs['Factor'])
    rmix = nt.nodes.new('ShaderNodeMapRange')
    rmix.inputs['To Min'].default_value = 0.26
    rmix.inputs['To Max'].default_value = 0.34
    rmix.location = (-250, -150)
    nt.links.new(stripe_out, rmix.inputs['Value'])
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    b.location = (100, 0)
    b.inputs['Coat Weight'].default_value = 0.35
    b.inputs['Coat Roughness'].default_value = 0.08
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    nt.links.new(rmix.outputs['Result'], b.inputs['Roughness'])
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    return m


def mat_emission(name, color, strength=6.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt, out = _reset(m)
    e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = color
    e.inputs['Strength'].default_value = strength
    nt.links.new(e.outputs['Emission'], out.inputs['Surface'])
    return m


def build_materials():
    P = {k: hexcol(v) for k, v in PALETTE.items()}
    M = {}
    M['white'] = mat_pbr('M_Ceramic_White', P['Ceramic_White'], 0.0, 0.3, coat=0.35)
    M['stripe'] = mat_striped('M_Ceramic_White_Tiger_Stripes')
    M['black'] = mat_pbr('M_Graphite_Black', P['Graphite_Black'], 0.15, 0.32, coat=0.4)
    M['titanium'] = mat_pbr('M_Dark_Titanium', P['Dark_Titanium'], 1.0, 0.42)
    M['silver'] = mat_pbr('M_Brushed_Silver', P['Brushed_Silver'], 1.0, 0.24, aniso=0.45)
    M['chrome'] = mat_pbr('M_Claw_Chrome', hexcol('#C9D2DA'), 1.0, 0.12)
    M['glow'] = mat_emission('M_Ice_Blue_Glow', P['Ice_Blue'], 4.0)
    M['energy'] = mat_emission('M_White_Energy', P['White_Energy'], 7.0)
    M['eye'] = mat_emission('M_Eye_Ice_Blue', hexcol('#65D9FF'), 3.2)
    M['rubber'] = mat_pbr('M_Paw_Pad_Graphite', hexcol('#1C2026'), 0.0, 0.7)
    M['inner'] = mat_pbr('M_Ear_Inner_Titanium', hexcol('#23282F'), 0.3, 0.45)   # dark ear inner (Ref03)
    M['tooth'] = mat_pbr('M_Fang_Ceramic', hexcol('#E9EEF2'), 0.0, 0.2, coat=0.6)
    return M


# --------------------------------------------------------------------------- collections
def get_coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    parent = parent or bpy.context.scene.collection
    if c.name not in [ch.name for ch in parent.children]:
        parent.children.link(c)
    return c


def clear_coll(c):
    for o in list(c.objects):
        bpy.data.objects.remove(o, do_unlink=True)


# --------------------------------------------------------------------------- frames
def bone_frame(head, tail, z_hint=None):
    """4x4 armature-space matrix of a bone: Y = head->tail, X stays as close to world +X as possible
    (so pitch is always a rotation about local X), unless z_hint forces the Z axis."""
    head, tail = Vector(head), Vector(tail)
    y = (tail - head).normalized()
    if z_hint is not None:
        z = Vector(z_hint)
        x = y.cross(z).normalized()
        z = x.cross(y).normalized()
    else:
        xw = Vector((1, 0, 0))
        if abs(y.dot(xw)) > 0.95:
            xw = Vector((0, 0, 1)) if y.x > 0 else Vector((0, 0, -1))
        z = xw.cross(y).normalized()
        x = y.cross(z).normalized()
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = head
    return m


def lerp_mat(a, b, f):
    la, ra, sa = a.decompose()
    lb, rb, sb = b.decompose()
    return Matrix.LocRotScale(la.lerp(lb, f), ra.slerp(rb, f), Vector((1, 1, 1)))


# --------------------------------------------------------------------------- geometry builders
class Geo:
    """Accumulates verts/faces/material indices/attributes for one mesh object."""

    def __init__(self):
        self.v, self.f, self.mi = [], [], []
        self.vattr = {}     # name -> list per vertex (float)
        self.sharp = set()  # vertex-index pairs

    def add(self, verts, faces, mat=0, attrs=None):
        o = len(self.v)
        self.v.extend(Vector(p) for p in verts)
        self.f.extend(tuple(i + o for i in fc) for fc in faces)
        self.mi.extend([mat] * len(faces))
        for k in set(list(self.vattr.keys()) + list((attrs or {}).keys())):
            arr = self.vattr.setdefault(k, [-1.0] * o)
            if len(arr) < o:
                arr.extend([-1.0] * (o - len(arr)))
            vals = (attrs or {}).get(k)
            arr.extend(vals if vals is not None else [-1.0] * len(verts))
        return o

    def transform(self, M, start=0):
        for i in range(start, len(self.v)):
            self.v[i] = M @ self.v[i]


def ring(n, rx, ry, p=2.0, phase=0.0):
    """Superellipse ring in the local XZ plane (y = 0). p=2 ellipse, larger p = boxier."""
    pts = []
    for i in range(n):
        a = phase + TAU * i / n
        c, s = math.cos(a), math.sin(a)
        x = rx * math.copysign(abs(c) ** (2.0 / p), c)
        z = ry * math.copysign(abs(s) ** (2.0 / p), s)
        pts.append(Vector((x, 0, z)))
    return pts


def loft_rings(rings, closed=True, cap0=True, cap1=True):
    """rings: list of equal-length point lists. Returns verts, faces."""
    n = len(rings[0])
    verts = [p for r in rings for p in r]
    faces = []
    m = n if closed else n - 1
    for k in range(len(rings) - 1):
        for i in range(m):
            j = (i + 1) % n
            faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    if closed and cap0:
        c = len(verts)
        verts.append(sum(rings[0], Vector()) / n)
        for i in range(n):
            faces.append((c, (i + 1) % n, i))
    if closed and cap1:
        c = len(verts)
        verts.append(sum(rings[-1], Vector()) / n)
        b = (len(rings) - 1) * n
        for i in range(n):
            faces.append((c, b + i, b + (i + 1) % n))
    return verts, faces


def path_frames(path, up=Vector((0, 0, 1))):
    """Parallel-transport frames (tangent, normal, binormal) along a polyline."""
    path = [Vector(p) for p in path]
    T = []
    for i in range(len(path)):
        a = path[max(i - 1, 0)]
        b = path[min(i + 1, len(path) - 1)]
        T.append((b - a).normalized())
    n0 = up - up.dot(T[0]) * T[0]
    if n0.length < 1e-6:
        n0 = Vector((1, 0, 0)) - T[0].x * T[0]
    N = [n0.normalized()]
    for i in range(1, len(path)):
        n = N[-1] - N[-1].dot(T[i]) * T[i]
        N.append(n.normalized())
    B = [t.cross(n) for t, n in zip(T, N)]
    return path, T, N, B


def sweep(path, radii, n=16, p=2.0, up=Vector((0, 0, 1)), cap0='flat', cap1='flat', round_k=3):
    """Sweep a superellipse section (rx along binormal, ry along normal) along a path.
    radii: list of (rx, ry) per path point. cap: 'flat' | 'round' | None."""
    path, T, N, B = path_frames(path, up)
    rings = []
    for i, c in enumerate(path):
        rx, ry = radii[i]
        rings.append([c + B[i] * q.x + N[i] * q.z for q in ring(n, rx, ry, p)])
    if cap0 == 'round':
        rx, ry = radii[0]
        add = []
        for k in range(1, round_k + 1):
            a = (math.pi / 2) * k / (round_k + 0.35)
            s = math.cos(a)
            off = -T[0] * math.sin(a) * min(rx, ry) * 0.9
            add.insert(0, [path[0] + off + B[0] * q.x * s + N[0] * q.z * s for q in ring(n, rx, ry, p)])
        rings = add + rings
    elif cap0 == 'flat':
        rx, ry = radii[0]
        rings.insert(0, [path[0] - T[0] * 0.0005 + B[0] * q.x * 0.9 + N[0] * q.z * 0.9 for q in ring(n, rx, ry, p)])
    if cap1 == 'round':
        rx, ry = radii[-1]
        for k in range(1, round_k + 1):
            a = (math.pi / 2) * k / (round_k + 0.35)
            s = math.cos(a)
            off = T[-1] * math.sin(a) * min(rx, ry) * 0.9
            rings.append([path[-1] + off + B[-1] * q.x * s + N[-1] * q.z * s for q in ring(n, rx, ry, p)])
    elif cap1 == 'flat':
        rx, ry = radii[-1]
        rings.append([path[-1] + T[-1] * 0.0005 + B[-1] * q.x * 0.9 + N[-1] * q.z * 0.9 for q in ring(n, rx, ry, p)])
    return loft_rings(rings, True, cap0 is not None, cap1 is not None)


def tube(p0, p1, r0, r1=None, n=20, p=2.0, cap0='flat', cap1='flat', segs=1, up=Vector((0, 0, 1))):
    r1 = r0 if r1 is None else r1
    p0, p1 = Vector(p0), Vector(p1)
    path = [p0.lerp(p1, i / segs) for i in range(segs + 1)]
    rad = [(r0 + (r1 - r0) * i / segs,) * 2 for i in range(segs + 1)]
    if abs((p1 - p0).normalized().dot(up)) > 0.95:
        up = Vector((0, 1, 0))
    return sweep(path, rad, n, p, up, cap0, cap1)


def superellipsoid(rx, ry, rz, p1=2.5, p2=2.5, nu=24, nv=16):
    """Rounded-box primitive centred at origin (y = long axis)."""
    verts, faces = [], []
    for j in range(nv + 1):
        b = -math.pi / 2 + math.pi * j / nv
        cb, sb = math.cos(b), math.sin(b)
        fb = math.copysign(abs(cb) ** (2 / p2), cb)
        gb = math.copysign(abs(sb) ** (2 / p2), sb)
        for i in range(nu):
            a = TAU * i / nu
            ca, sa = math.cos(a), math.sin(a)
            x = rx * fb * math.copysign(abs(ca) ** (2 / p1), ca)
            z = rz * fb * math.copysign(abs(sa) ** (2 / p1), sa)
            y = ry * gb
            verts.append(Vector((x, y, z)))
    for j in range(nv):
        for i in range(nu):
            a = j * nu + i
            b = j * nu + (i + 1) % nu
            faces.append((a, b, b + nu, a + nu))
    # weld the pole rings
    return verts, faces


def patch(S, u0, u1, v0, v1, nu, nv):
    """Grid patch from parametric surface S(u, v) -> Vector. Returns verts, faces, uv-params."""
    verts, faces, prm = [], [], []
    for j in range(nv + 1):
        v = v0 + (v1 - v0) * j / nv
        for i in range(nu + 1):
            u = u0 + (u1 - u0) * i / nu
            verts.append(S(u, v))
            prm.append((u, v))
    w = nu + 1
    for j in range(nv):
        for i in range(nu):
            a = j * w + i
            faces.append((a, a + 1, a + w + 1, a + w))
    return verts, faces, prm


def slab(outline, thickness, bevel_in=0.0):
    """Extrude a 2D outline (list of (x, z) in local XZ, CCW seen from -Y) along +Y by thickness."""
    n = len(outline)
    front = [Vector((x, 0, z)) for x, z in outline]
    back = [Vector((x, thickness, z)) for x, z in outline]
    verts = front + back
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return verts, faces


def solidify_patch(verts, faces, nu, nv, thickness, normal_sign=1.0):
    """Turn a single grid patch (from patch()) into a closed thick shell (inward offset)."""
    w = nu + 1
    me = bpy.data.meshes.new('_tmp')
    me.from_pydata(verts, [], faces)
    me.update()
    nrm = [Vector(v.normal) for v in me.vertices]
    bpy.data.meshes.remove(me)
    inner = [v - n * thickness * normal_sign for v, n in zip(verts, nrm)]
    N = len(verts)
    allv = list(verts) + inner
    allf = list(faces) + [tuple(i + N for i in f[::-1]) for f in faces]
    # rim
    border = []
    for i in range(nu):
        border.append((i, i + 1))
    for j in range(nv):
        border.append((j * w + nu, (j + 1) * w + nu))
    for i in range(nu, 0, -1):
        border.append((nv * w + i, nv * w + i - 1))
    for j in range(nv, 0, -1):
        border.append((j * w, (j - 1) * w))
    for a, b in border:
        allf.append((b, a, a + N, b + N))
    return allv, allf


# --------------------------------------------------------------------------- objects
def make_obj(name, geo, coll, mats, smooth=True, mods=None, recalc=True):
    me = bpy.data.meshes.get(name)
    if me:
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in geo.v], [], geo.f)
    me.validate(clean_customdata=False)
    if recalc:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
    for m in mats:
        me.materials.append(m)
    if geo.mi and len(geo.mi) == len(me.polygons):
        me.polygons.foreach_set('material_index', geo.mi)
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    for k, vals in geo.vattr.items():
        if len(vals) < len(me.vertices):
            vals = vals + [-1.0] * (len(me.vertices) - len(vals))
        a = me.attributes.new(k, 'FLOAT', 'POINT')
        a.data.foreach_set('value', vals[:len(me.vertices)])
    me.update()
    ob = bpy.data.objects.get(name)
    if ob:
        bpy.data.objects.remove(ob, do_unlink=True)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    hard_mods(ob, **(mods or {}))
    return ob


def hard_mods(ob, bevel=0.0025, segs=2, angle=35, wn=True, subsurf=0):
    if subsurf:
        s = ob.modifiers.new('Subdivision', 'SUBSURF')
        s.levels = subsurf
        s.render_levels = subsurf
    if bevel:
        b = ob.modifiers.new('Bevel', 'BEVEL')
        b.width = bevel
        b.segments = segs
        b.limit_method = 'ANGLE'
        b.angle_limit = math.radians(angle)
        b.harden_normals = False
        b.use_clamp_overlap = True
    if wn:
        w = ob.modifiers.new('WeightedNormal', 'WEIGHTED_NORMAL')
        w.keep_sharp = True
        w.weight = 50
        w.mode = 'FACE_AREA'


def parent_to_bone(ob, arm, bone_name, world_matrix):
    """Rigid bone parenting; world_matrix = where the object sits in the rest (pig) pose."""
    b = arm.data.bones[bone_name]
    tailm = arm.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))
    ob.parent = arm
    ob.parent_type = 'BONE'
    ob.parent_bone = bone_name
    ob.matrix_parent_inverse = tailm.inverted()
    ob.matrix_basis = world_matrix
