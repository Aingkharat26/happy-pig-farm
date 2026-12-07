"""Part primitives for the V2 transformer: curved armour shields, arc bands, leg sleeves, hubs,
pistons, claws, and flush tiger-stripe fields (a per-vertex float the stripe material thresholds)."""
import bpy, math
import numpy as np
from mathutils import Vector, Matrix
import v2_lib as L

TAU = math.tau


class Ctx:
    def __init__(self, S, arm, M, colls):
        self.S, self.arm, self.M, self.C = S, arm, M, colls
        self.parts = []

    def frame(self, bone, form):
        b = self.S.bones[bone]
        return b.P if form == 'P' else b.T

    def part(self, name, bone, geo, coll, mats, space='L', mods=None, smooth=True):
        """space: 'L' geo in bone-local coords, 'T' tiger world, 'P' pig world."""
        b = self.S.bones[bone]
        if space == 'T':
            geo.transform(b.T.inverted())
        elif space == 'P':
            geo.transform(b.P.inverted())
        ob = L.make_obj(name, geo, self.C[coll], [self.M[m] for m in mats], smooth=smooth, mods=mods)
        L.parent_to_bone(ob, self.arm, bone, b.P)
        ob['tf_bone'] = bone
        self.parts.append(ob)
        return ob


def mirror_geo(g):
    """Mirror across local X (for right-side parts); keeps winding outward."""
    h = L.Geo()
    h.v = [Vector((-v.x, v.y, v.z)) for v in g.v]
    h.f = [tuple(reversed(f)) for f in g.f]
    h.mi = list(g.mi)
    h.vattr = {k: list(v) for k, v in g.vattr.items()}
    return h


def plate_frame(center, normal, up):
    z = Vector(normal).normalized()
    y = Vector(up) - Vector(up).dot(z) * z
    y.normalize()
    x = y.cross(z)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(center)
    return m


# --------------------------------------------------------------------------- outlines (2D, CCW from +Z)
def ol_superellipse(w, h, p=3.0, n=56):
    pts = []
    for i in range(n):
        a = TAU * i / n
        c, s = math.cos(a), math.sin(a)
        pts.append((w / 2 * math.copysign(abs(c) ** (2 / p), c), h / 2 * math.copysign(abs(s) ** (2 / p), s)))
    return pts


def ol_teardrop(wb, wt, h, p=2.6, n=56, yoff=0.0):
    """Wide at the bottom (-y), narrow at the top (+y)."""
    pts = []
    for i in range(n):
        a = TAU * i / n
        c, s = math.cos(a), math.sin(a)
        y = h / 2 * math.copysign(abs(s) ** (2 / p), s)
        f = (y + h / 2) / h
        w = wb + (wt - wb) * f ** 1.2
        pts.append((w / 2 * math.copysign(abs(c) ** (2 / p), c), y + yoff))
    return pts


def ol_poly(points, iters=3):
    """Chaikin-rounded polygon outline."""
    pts = [tuple(p) for p in points]
    for _ in range(iters):
        q = []
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            q.append((a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25))
            q.append((a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75))
        pts = q
    return pts


# --------------------------------------------------------------------------- curved shield plate
def shield(outline, Rx=0.25, Ry=0.35, thick=0.014, nr=7, center=(0.0, 0.0), dome=0.0):
    """Curved plate in plate-local coords: outer surface z = -(x^2/2Rx + y^2/2Ry) (+ dome bulge).
    Returns Geo and the surface function."""
    cx, cy = center

    def surf(x, y):
        return -((x * x) / (2 * Rx) + (y * y) / (2 * Ry)) + dome * max(0.0, 1 - (x * x + y * y) / 0.04)

    def nrm(x, y):
        return Vector((x / Rx, y / Ry, 1.0)).normalized()

    n = len(outline)
    top = [Vector((cx, cy, surf(cx, cy)))]
    for k in range(1, nr + 1):
        s = (k / nr) ** 0.85
        for (x, y) in outline:
            px, py = cx + (x - cx) * s, cy + (y - cy) * s
            top.append(Vector((px, py, surf(px, py))))
    faces = []
    for i in range(n):
        faces.append((0, 1 + i, 1 + (i + 1) % n))
    for k in range(nr - 1):
        a0 = 1 + k * n
        a1 = 1 + (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            faces.append((a0 + i, a1 + i, a1 + j, a0 + j))
    N = len(top)
    bot = [p - nrm(p.x, p.y) * thick for p in top]
    verts = top + bot
    allf = [f for f in faces] + [tuple(i + N for i in reversed(f)) for f in faces]
    o = 1 + (nr - 1) * n
    for i in range(n):
        j = (i + 1) % n
        allf.append((o + j, o + i, o + i + N, o + j + N))
    # outward faces must point +Z: flip top faces if needed
    g = L.Geo()
    g.add(verts, allf)
    return g, surf


# --------------------------------------------------------------------------- arc band around an axis (local Y)
def arc_band(y0, y1, rx, rz, v0, v1, thick=0.012, nu=10, nv=40, p=2.3, flare=0.03, zc=0.0, lip=0.0):
    """Band around the local Y axis, covering angle v0..v1 (0 = +Z top, +pi/2 = +X)."""
    def S(u, v):
        f = (u - y0) / (y1 - y0)
        k = 1.0 + flare * math.sin(math.pi * f) + lip * max(0.0, 1 - f * 6)
        s, c = math.sin(v), math.cos(v)
        x = rx * k * math.copysign(abs(s) ** (2 / p), s)
        z = zc + rz * k * math.copysign(abs(c) ** (2 / p), c)
        return Vector((x, u, z))

    verts, faces, prm = L.patch(S, y0, y1, v0, v1, nu, nv)
    # patch normals point (du x dv): make sure outward; solidify inward
    v, f = L.solidify_patch(verts, faces, nu, nv, thick, normal_sign=-1.0)
    g = L.Geo()
    g.add(v, [tuple(reversed(x)) for x in f])
    return g, S


def sleeve(y0, y1, r0, r1, a0, a1, thick=0.010, nu=10, nv=28, p=2.4, bulge=0.0, ry_scale=1.0, zoff=0.0):
    """Partial cylindrical armour shell around local Y (bone axis), angles in ring() convention
    (0 = +X outer for left limbs, +pi/2 = +Z back, -pi/2 = -Z front)."""
    def S(u, a):
        f = (u - y0) / (y1 - y0)
        r = r0 + (r1 - r0) * f + bulge * math.sin(math.pi * f)
        c, s = math.cos(a), math.sin(a)
        x = r * math.copysign(abs(c) ** (2 / p), c)
        z = zoff + r * ry_scale * math.copysign(abs(s) ** (2 / p), s)
        return Vector((x, u, z))

    verts, faces, prm = L.patch(S, y0, y1, a0, a1, nu, nv)
    v, f = L.solidify_patch(verts, faces, nu, nv, thick, normal_sign=1.0)
    g = L.Geo()
    g.add(v, f)
    return g, S


# --------------------------------------------------------------------------- mechanical bits
def hub(r, h, axis='X', n=28, ring_r=None, ring_mat=None, g=None, mat=0, at=(0, 0, 0)):
    """Joint drum: cylinder of radius r, length h along axis (local), with an inner raised cap."""
    g = g or L.Geo()
    ax = {'X': Vector((1, 0, 0)), 'Y': Vector((0, 1, 0)), 'Z': Vector((0, 0, 1))}[axis]
    at = Vector(at)
    v, f = L.tube(at - ax * h / 2, at + ax * h / 2, r, n=n, cap0='flat', cap1='flat')
    g.add(v, f, mat)
    if ring_r:
        v, f = L.tube(at + ax * h / 2, at + ax * (h / 2 + 0.006), ring_r, n=n, cap0='flat', cap1='flat')
        g.add(v, f, ring_mat if ring_mat is not None else mat)
    return g


def bolt_ring(g, center, normal, radius, count, r=0.0045, mat=0):
    c = Vector(center)
    nz = Vector(normal).normalized()
    tx = nz.orthogonal().normalized()
    ty = nz.cross(tx)
    for i in range(count):
        a = TAU * i / count
        p = c + (tx * math.cos(a) + ty * math.sin(a)) * radius
        v, f = L.tube(p - nz * 0.002, p + nz * 0.0025, r, n=8, cap0='flat', cap1='flat')
        g.add(v, f, mat)


def claw(length=0.07, base_r=0.014, curl=1.3, n=12, steps=10):
    """Curved metal claw from the origin along +Y curling down (-Z), tapering to a point."""
    path, rad = [], []
    for i in range(steps + 1):
        t = i / steps
        a = curl * t
        R = length / curl
        path.append(Vector((0, R * math.sin(a), -R * (1 - math.cos(a)))))
        r = base_r * (1 - t) ** 0.85 + 0.0008
        rad.append((r * 0.75, r))
    return L.sweep(path, rad, n=n, p=2.0, up=Vector((0, 0, 1)), cap0='flat', cap1=None)


def fang(length=0.06, base_r=0.012, curl=0.45, steps=8):
    path, rad = [], []
    for i in range(steps + 1):
        t = i / steps
        a = curl * t
        R = length / max(curl, 1e-3)
        path.append(Vector((0, R * (1 - math.cos(a)) * 0.6, -R * math.sin(a))))
        r = base_r * (1 - t) ** 0.9 + 0.0006
        rad.append((r * 0.8, r))
    return L.sweep(path, rad, n=10, p=2.0, up=Vector((0, 1, 0)), cap0='flat', cap1=None)


# --------------------------------------------------------------------------- flush stripes
def stripe_field(points, curves, base=-1.0):
    """points: Nx3 array-like; curves: list of (polyline [(x,y,z)...], halfwidths [...]).
    Returns per-point float: >0 inside a stripe."""
    P = np.array([tuple(p) for p in points], dtype=np.float64)
    out = np.full(len(P), base)
    for pts, hws in curves:
        C = np.array([tuple(p) for p in pts], dtype=np.float64)
        H = np.array(hws, dtype=np.float64)
        for i in range(len(C) - 1):
            a, b = C[i], C[i + 1]
            ab = b - a
            L2 = max(ab.dot(ab), 1e-12)
            t = np.clip(((P - a) @ ab) / L2, 0.0, 1.0)
            proj = a + t[:, None] * ab
            d = np.linalg.norm(P - proj, axis=1)
            hw = H[i] + (H[i + 1] - H[i]) * t
            out = np.maximum(out, hw - d)
    return out.tolist()


def taper(n, w, start=0.25, end=1.0, tip=0.0):
    """Half-width profile: grows over the first `start` fraction, then tapers to `tip` at the end."""
    out = []
    for i in range(n):
        s = i / (n - 1)
        if s < start:
            k = 0.55 + 0.45 * (s / start)
        else:
            k = 1.0 - (s - start) / (end - start) * (1 - tip)
        out.append(max(w * k, 0.0))
    return out


def apply_stripes(g, curves, start=0):
    vals = stripe_field(g.v[start:], curves)
    arr = g.vattr.setdefault('StripeField', [-1.0] * start)
    if len(arr) < start:
        arr.extend([-1.0] * (start - len(arr)))
    arr[start:] = vals
    g.vattr['StripeField'] = arr
