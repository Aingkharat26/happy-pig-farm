"""P027 Celestial Star Princess Pig - shared helpers (meshes, frames, materials).

Works both headless (blender -b -P) and inside the live Blender (blender_live.py).
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Quaternion

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


# ------------------------------------------------------------------ basics
def link(ob, col):
    col.objects.link(ob)
    return ob


def obj_from_bm(name, bm, mats, col, smooth=True, mat_index=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        me.materials.append(m)
    if mat_index is not None:
        idx = [mat_index(p) for p in me.polygons]
        me.polygons.foreach_set("material_index", idx)
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    return link(ob, col)


def frame(n, up=Z):
    """Matrix whose local Z = n, local Y ~ up."""
    z = Vector(n).normalized()
    x = Vector(up).cross(z)
    if x.length < 1e-6:
        x = Y.cross(z)
    x.normalize()
    y = z.cross(x)
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2] = x[i], y[i], z[i]
    return m


def place(bm, pos, rotm=None):
    M = Matrix.Translation(Vector(pos)) @ (rotm if rotm is not None else Matrix.Identity(4))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    return bm


# ------------------------------------------------------------------ primitives (return bmesh)
def bm_ellipsoid(r, seg=24, rings=12, p=2.0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    for v in bm.verts:
        n = v.co.normalized()
        s = (abs(n.x) ** p + abs(n.y) ** p + abs(n.z) ** p) ** (-1.0 / p)
        v.co = Vector((n.x * s * r[0], n.y * s * r[1], n.z * s * r[2]))
    return bm


def bm_sphere(rad, seg=16, rings=8):
    return bm_ellipsoid((rad, rad, rad), seg, rings)


def bm_star(n=5, ro=1.0, ri=0.45, front=0.3, back=0.3):
    """Puffy bipyramid star in the XY plane, points along +Y, front along +Z."""
    bm = bmesh.new()
    ring = []
    for k in range(2 * n):
        a = math.pi / 2 + math.pi * k / n
        r = ro if k % 2 == 0 else ri
        ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), 0)))
    top = bm.verts.new((0, 0, front))
    bot = bm.verts.new((0, 0, -back))
    m = len(ring)
    for k in range(m):
        a, b = ring[k], ring[(k + 1) % m]
        bm.faces.new((a, b, top))
        bm.faces.new((b, a, bot))
    return bm


def bm_prism(poly, depth):
    """Extrude a 2D polygon (XY, may be concave) along Z from -depth/2..depth/2."""
    bm = bmesh.new()
    A = [bm.verts.new((x, y, -depth / 2)) for x, y in poly]
    B = [bm.verts.new((x, y, depth / 2)) for x, y in poly]
    n = len(poly)
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((A[k], A[k2], B[k2], B[k]))
    fa = bm.faces.new(A[::-1])
    fb = bm.faces.new(B)
    bmesh.ops.triangulate(bm, faces=[fa, fb], quad_method="BEAUTY", ngon_method="EAR_CLIP")
    return bm


def crescent_poly(R, k=0.78, off=0.42, n=28):
    """Crescent: outer circle R minus inner circle k*R shifted by off*R along +X (opening on +X)."""
    # outer arc angles where outside inner circle
    pts = []
    a0, a1 = math.radians(48), math.radians(312)
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        pts.append((R * math.cos(a), R * math.sin(a)))
    # inner arc back
    ex, ey = pts[-1]
    sx, sy = pts[0]
    cx = off * R
    b_end = math.atan2(ey, ex - cx)
    b_start = math.atan2(sy, sx - cx)
    if b_end < 0:
        b_end += 2 * math.pi
    if b_start < 0:
        b_start += 2 * math.pi
    rr = k * R
    for i in range(1, n):
        b = b_end + (b_start - b_end) * i / n
        pts.append((cx + rr * math.cos(b), rr * math.sin(b)))
    return pts


def tube_bm(pts, radii, sides=8, closed=False, aspect=1.0, normals=None, bm=None, caps=True):
    """Tube along pts. radii float or list. normals: optional list of 'a' axis hints."""
    pts = [Vector(p) for p in pts]
    N = len(pts)
    radii = radii if isinstance(radii, (list, tuple)) else [radii] * N
    bm = bm or bmesh.new()
    rings, a_prev = [], None
    for i, p in enumerate(pts):
        t = (pts[(i + 1) % N] - pts[i - 1]) if closed else (pts[min(i + 1, N - 1)] - pts[max(i - 1, 0)])
        if t.length < 1e-9:
            t = Vector((0, 0, 1))
        t.normalize()
        if normals is not None:
            a = Vector(normals[i])
        else:
            a = t.orthogonal() if a_prev is None else a_prev
        a = a - t * a.dot(t)
        if a.length < 1e-9:
            a = t.orthogonal()
        a.normalize()
        a_prev = a
        b = t.cross(a).normalized()
        r = radii[i]
        rings.append([bm.verts.new(p + a * (r * aspect * math.cos(2 * math.pi * k / sides)) +
                                   b * (r * math.sin(2 * math.pi * k / sides))) for k in range(sides)])
    pairs = [(i, i + 1) for i in range(N - 1)] + ([(N - 1, 0)] if closed else [])
    for i, j in pairs:
        for k in range(sides):
            k2 = (k + 1) % sides
            bm.faces.new((rings[i][k], rings[i][k2], rings[j][k2], rings[j][k]))
    if not closed and caps:
        c0 = bm.verts.new(pts[0] - (pts[1] - pts[0]).normalized() * radii[0] * 0.3)
        c1 = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * radii[-1] * 0.3)
        for k in range(sides):
            k2 = (k + 1) % sides
            bm.faces.new((rings[0][k2], rings[0][k], c0))
            bm.faces.new((rings[-1][k], rings[-1][k2], c1))
    return bm


def merge_bm(dst, src):
    """Append src bmesh into dst (frees src)."""
    me = bpy.data.meshes.new("_tmp")
    src.to_mesh(me)
    src.free()
    dst.from_mesh(me)
    bpy.data.meshes.remove(me)
    return dst


def catmull(pts, per=6, closed=False):
    P = [Vector(p) for p in pts]
    n = len(P)
    out = []
    segs = n if closed else n - 1
    for i in range(segs):
        p0 = P[(i - 1) % n] if closed else P[max(i - 1, 0)]
        p1, p2 = P[i % n], P[(i + 1) % n]
        p3 = P[(i + 2) % n] if closed else P[min(i + 2, n - 1)]
        for k in range(per):
            u = k / per
            u2, u3 = u * u, u * u * u
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 +
                              (-p0 + 3 * p1 - 3 * p2 + p3) * u3))
    if not closed:
        out.append(P[-1])
    return out


# ------------------------------------------------------------------ materials
def _bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def setin(node, name, val):
    if name in node.inputs:
        node.inputs[name].default_value = val


def principled(name, color, metal=0.0, rough=0.5, emit=None, estr=0.0, coat=0.0, alpha=1.0,
               trans=0.0, sheen=0.0, sheen_tint=(1, 1, 1), thin_film=0.0, ior=1.45, viewport=None):
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    m = bpy.data.materials.new(name)
    b = _bsdf(m)
    setin(b, "Base Color", (*color, 1))
    setin(b, "Metallic", metal)
    setin(b, "Roughness", rough)
    setin(b, "IOR", ior)
    setin(b, "Coat Weight", coat)
    setin(b, "Coat Roughness", 0.15)
    setin(b, "Sheen Weight", sheen)
    setin(b, "Sheen Tint", (*sheen_tint, 1))
    setin(b, "Transmission Weight", trans)
    setin(b, "Thin Film Thickness", thin_film)
    setin(b, "Alpha", alpha)
    if emit is not None:
        setin(b, "Emission Color", (*emit, 1))
        setin(b, "Emission Strength", estr)
    if alpha < 1.0:
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    m.diffuse_color = (*(viewport or color), 1)
    m.metallic = metal
    m.roughness = rough
    return m


class NT:
    """Tiny node-tree builder."""
    def __init__(self, mat):
        self.nt = mat.node_tree
        self.x = -1400

    def n(self, kind, **props):
        nd = self.nt.nodes.new(kind)
        nd.location = (self.x, 0)
        self.x += 160
        for k, v in props.items():
            if k.startswith("in_"):
                nd.inputs[k[3:].replace("_", " ")].default_value = v
            else:
                setattr(nd, k, v)
        return nd

    def l(self, a, b):
        self.nt.links.new(a, b)


def math_node(t, op, a=None, b=None, clamp=False):
    nd = t.n("ShaderNodeMath", operation=op, use_clamp=clamp)
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            nd.inputs[i].default_value = v
        else:
            t.l(v, nd.inputs[i])
    return nd.outputs[0]


def ramp(t, src, stops, interp="LINEAR"):
    nd = t.n("ShaderNodeValToRGB")
    cr = nd.color_ramp
    cr.interpolation = interp
    while len(cr.elements) > len(stops):
        cr.elements.remove(cr.elements[-1])
    while len(cr.elements) < len(stops):
        cr.elements.new(0.5)
    for el, (pos, col) in zip(cr.elements, stops):
        el.position = pos
        el.color = (*col, 1) if len(col) == 3 else col
    t.l(src, nd.inputs[0])
    return nd
