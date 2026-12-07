"""Shared mesh/material helpers for P025 (imported inside the live Blender session)."""
import os
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

PID = "P025"
RES = 1024
# (col,row, top, bottom, metallic, roughness, emissive)
TILES = {
    "SKIN":    (0, 0, (1.00, 0.80, 0.83), (0.96, 0.62, 0.70), 0.00, 0.45, 0.0),
    "RED":     (1, 0, (0.92, 0.12, 0.14), (0.55, 0.03, 0.06), 0.00, 0.32, 0.0),
    "GOLD":    (2, 0, (1.00, 0.86, 0.42), (0.82, 0.54, 0.14), 1.00, 0.22, 0.0),
    "LEATHER": (3, 0, (0.62, 0.38, 0.20), (0.34, 0.19, 0.09), 0.00, 0.55, 0.0),
    "FUR":     (0, 1, (1.00, 1.00, 1.00), (0.86, 0.90, 0.96), 0.00, 0.85, 0.0),
    "GREEN":   (1, 1, (0.30, 0.78, 0.36), (0.08, 0.42, 0.18), 0.00, 0.40, 0.0),
    "DARK":    (2, 1, (0.08, 0.07, 0.09), (0.02, 0.02, 0.03), 0.00, 0.10, 0.0),
    "GLOW":    (3, 1, (1.00, 0.86, 0.45), (0.35, 0.82, 1.00), 0.00, 0.10, 1.0),
}
VGRAD = {"SKIN", "RED", "GREEN"}
S = {"mat": None, "col": None, "cell": {}}


def build_material(tex_dir, name="M_P025_Atlas"):
    os.makedirs(tex_dir, exist_ok=True)
    TW, TH = RES // 4, RES // 2
    col, met, rgh, emc, emm = (np.zeros((RES, RES, 4), np.float32) for _ in range(5))
    yy = np.linspace(0, 1, TH, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, TW, dtype=np.float32)[None, :]
    grain = 0.05 * np.sin(xx * math.pi * 40) * np.sin(yy * math.pi * 90)
    for key, (tc, tr, top, bot, m, r, e) in TILES.items():
        x0, x1, y0, y1 = tc * TW, (tc + 1) * TW, tr * TH, (tr + 1) * TH
        for c in range(3):
            col[y0:y1, x0:x1, c] = bot[c] * (1 - yy) + top[c] * yy
            emc[y0:y1, x0:x1, c] = e * col[y0:y1, x0:x1, c]
            emm[y0:y1, x0:x1, c] = e
            met[y0:y1, x0:x1, c] = m
            rgh[y0:y1, x0:x1, c] = np.clip(r + (grain if key in ("LEATHER", "FUR") else 0.0), 0.04, 0.95)
    for b in (col, met, rgh, emc, emm):
        b[..., 3] = 1.0

    def save(iname, buf, data):
        old = bpy.data.images.get(iname)
        if old:
            bpy.data.images.remove(old)
        img = bpy.data.images.new(iname, RES, RES, alpha=False)
        img.colorspace_settings.name = "Non-Color" if data else "sRGB"
        img.pixels.foreach_set(buf.ravel())
        img.filepath_raw = os.path.join(tex_dir, iname + ".png")
        img.file_format = "PNG"
        img.save()
        img.pack()
        return img
    ic = save("T_P025_ColorMap", col, False)
    im = save("T_P025_MetalnessMap", met, True)
    ir = save("T_P025_RoughnessMap", rgh, True)
    ie = save("T_P025_EmissiveColor", emc, False)
    save("T_P025_EmissiveMask", emm, True)
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for img, sock, y in ((ic, "Base Color", 300), (im, "Metallic", 40), (ir, "Roughness", -220), (ie, "Emission Color", -480)):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image, t.location = img, (-520, y)
        nt.links.new(t.outputs["Color"], bsdf.inputs[sock])
    bsdf.inputs["Emission Strength"].default_value = 2.5
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.15
    mat.diffuse_color = (1.0, 0.75, 0.8, 1.0)
    S["mat"] = mat
    return mat


# ------------------------------------------------------------------ shapes
def new_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return bpy.data.objects.new(name, me)


def se_dir(t, phi):
    r = math.sqrt(max(0.0, 1 - t * t))
    return Vector((r * math.cos(phi), t, r * math.sin(phi)))


class SuperEllipsoid:
    def __init__(self, c, r, p=2.0, deform=None):
        self.c, self.r, self.p, self.deform = Vector(c), Vector(r), p, deform

    def local(self, n):
        p = self.p
        s = (abs(n.x) ** p + abs(n.y) ** p + abs(n.z) ** p) ** (-1.0 / p)
        q = Vector((n.x * s * self.r.x, n.y * s * self.r.y, n.z * s * self.r.z))
        return self.deform(q, n) if self.deform else q

    def point(self, t, phi, off=0.0):
        q = self.local(se_dir(t, phi))
        e = 1e-3
        a = self.local(se_dir(min(0.9999, t + e), phi)) - self.local(se_dir(max(-0.9999, t - e), phi))
        b = self.local(se_dir(t, phi + e)) - self.local(se_dir(t, phi - e))
        nn = b.cross(a)
        if nn.length < 1e-9:
            nn = q.copy()
        if nn.dot(q) < 0:
            nn = -nn
        return self.c + q + nn.normalized() * off

    def mesh(self, name, seg=32, rings=16):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
        for v in bm.verts:
            v.co = self.c + self.local(v.co.normalized())
        return new_obj(name, bm)


def ellipsoid(name, center, radii, seg=16, rings=8, rot=None, p=2.0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    for v in bm.verts:
        n = v.co.normalized()
        s = (abs(n.x) ** p + abs(n.y) ** p + abs(n.z) ** p) ** (-1.0 / p)
        v.co = Vector((n.x * s * radii[0], n.y * s * radii[1], n.z * s * radii[2]))
    M = Matrix.Translation(Vector(center)) @ (rot.to_matrix().to_4x4() if rot is not None else Matrix.Identity(4))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    return new_obj(name, bm)


def box(name, center, size, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    R = rot.to_matrix().to_4x4() if rot is not None else Matrix.Identity(4)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ R, verts=bm.verts[:])
    return new_obj(name, bm)


def loft(name, rings, cap0=True, cap1=True, closed=False):
    bm = bmesh.new()
    R = [[bm.verts.new(Vector(p)) for p in r] for r in rings]
    n = len(R[0])
    pairs = [(i, i + 1) for i in range(len(R) - 1)] + ([(len(R) - 1, 0)] if closed else [])
    for i, j in pairs:
        for k in range(n):
            k2 = (k + 1) % n
            bm.faces.new((R[i][k], R[i][k2], R[j][k2], R[j][k]))
    if not closed:
        if cap0:
            bm.faces.new(R[0][::-1])
        if cap1:
            bm.faces.new(R[-1])
    return new_obj(name, bm)


def ring_xy(c, rx, ry, n=16):
    c = Vector(c)
    return [c + Vector((rx * math.cos(2 * math.pi * k / n), ry * math.sin(2 * math.pi * k / n), 0)) for k in range(n)]


def ring_xz(c, rx, rz, n=16):
    c = Vector(c)
    return [c + Vector((rx * math.cos(2 * math.pi * k / n), 0, rz * math.sin(2 * math.pi * k / n))) for k in range(n)]


def tube_rings(pts, radii, n=10, closed=False, axis_fn=None, aspect=1.0):
    pts = [Vector(p) for p in pts]
    N = len(pts)
    radii = radii if isinstance(radii, (list, tuple)) else [radii] * N
    rings, a_prev = [], None
    for i, p in enumerate(pts):
        t = (pts[(i + 1) % N] - pts[i - 1]) if closed else (pts[min(i + 1, N - 1)] - pts[max(i - 1, 0)])
        t.normalize()
        if axis_fn is not None:
            a = axis_fn(i, t)
        else:
            a = t.orthogonal() if a_prev is None else a_prev
        a = (a - t * a.dot(t)).normalized()
        a_prev = a
        b = t.cross(a).normalized()
        rings.append([p + a * (radii[i] * aspect * math.cos(2 * math.pi * k / n)) + b * (radii[i] * math.sin(2 * math.pi * k / n)) for k in range(n)])
    return rings


def tube(name, pts, radii, n=10, closed=False, axis_fn=None, aspect=1.0):
    return loft(name, tube_rings(pts, radii, n, closed, axis_fn, aspect), closed=closed)


def torus(name, center, R, r, normal=(0, 0, 1), n=32, m=8):
    nrm = Vector(normal).normalized()
    q = Vector((0, 0, 1)).rotation_difference(nrm)
    pts = [Vector(center) + q @ Vector((R * math.cos(2 * math.pi * k / n), R * math.sin(2 * math.pi * k / n), 0)) for k in range(n)]
    return tube(name, pts, r, m, closed=True)


def crystal(name, base, direction, length, radius, sides=6, tip=0.32, under=0.15, spin=0.0):
    bm = bmesh.new()
    q = Vector((0, 0, 1)).rotation_difference(Vector(direction).normalized())
    M = Matrix.Translation(Vector(base)) @ q.to_matrix().to_4x4() @ Matrix.Rotation(spin, 4, "Z")
    bot = bm.verts.new((0, 0, -under * length))
    r0 = [bm.verts.new((0.8 * radius * math.cos(2 * math.pi * k / sides), 0.8 * radius * math.sin(2 * math.pi * k / sides), 0)) for k in range(sides)]
    r1 = [bm.verts.new((radius * math.cos(2 * math.pi * k / sides), radius * math.sin(2 * math.pi * k / sides), (1 - tip) * length)) for k in range(sides)]
    top = bm.verts.new((0, 0, length))
    for k in range(sides):
        k2 = (k + 1) % sides
        bm.faces.new((bot, r0[k2], r0[k]))
        bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
        bm.faces.new((r1[k], r1[k2], top))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    return new_obj(name, bm)


def prism_profile(name, profile_yz, x0, x1):
    """Extrude a closed YZ polygon (list of (y,z)) between x0 and x1."""
    bm = bmesh.new()
    A = [bm.verts.new((x0, y, z)) for y, z in profile_yz]
    B = [bm.verts.new((x1, y, z)) for y, z in profile_yz]
    n = len(A)
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((A[k], A[k2], B[k2], B[k]))
    bm.faces.new(A[::-1])
    bm.faces.new(B)
    return new_obj(name, bm)


def shell(name, surf, t0, t1, f0, f1, nu, nv, off, th):
    bm = bmesh.new()
    T = [t0 + (t1 - t0) * i / (nu - 1) for i in range(nu)]
    F = [f0 + (f1 - f0) * j / (nv - 1) for j in range(nv)]
    O = [[bm.verts.new(surf(t, f, off + th)) for f in F] for t in T]
    I = [[bm.verts.new(surf(t, f, off)) for f in F] for t in T]
    for i in range(nu - 1):
        for j in range(nv - 1):
            bm.faces.new((O[i][j], O[i + 1][j], O[i + 1][j + 1], O[i][j + 1]))
            bm.faces.new((I[i][j + 1], I[i + 1][j + 1], I[i + 1][j], I[i][j]))
    border = [(i, 0) for i in range(nu)] + [(nu - 1, j) for j in range(1, nv)] + \
             [(i, nv - 1) for i in range(nu - 2, -1, -1)] + [(0, j) for j in range(nv - 2, 0, -1)]
    for k in range(len(border)):
        a, b = border[k], border[(k + 1) % len(border)]
        bm.faces.new((O[a[0]][a[1]], O[b[0]][b[1]], I[b[0]][b[1]], I[a[0]][a[1]]))
    rim = [surf(T[i], F[j], off + th * 0.55) for i, j in border]
    return new_obj(name, bm), rim


def oval_patch(name, surf, tc, fc, rt, rf, nr, ns, off, th):
    """Rounded thick patch: an ellipse in (t, phi) parameter space mapped onto surf."""
    bm = bmesh.new()

    def tp(r, k):
        a = 2 * math.pi * k / ns
        return tc + rt * r * math.sin(a), fc + rf * r * math.cos(a)
    Oc = bm.verts.new(surf(tc, fc, off + th))
    Ic = bm.verts.new(surf(tc, fc, off))
    O = [[bm.verts.new(surf(*tp(i / nr, k), off + th)) for k in range(ns)] for i in range(1, nr + 1)]
    I = [[bm.verts.new(surf(*tp(i / nr, k), off)) for k in range(ns)] for i in range(1, nr + 1)]
    for k in range(ns):
        k2 = (k + 1) % ns
        bm.faces.new((Oc, O[0][k], O[0][k2]))
        bm.faces.new((Ic, I[0][k2], I[0][k]))
        for i in range(nr - 1):
            bm.faces.new((O[i][k], O[i + 1][k], O[i + 1][k2], O[i][k2]))
            bm.faces.new((I[i][k2], I[i + 1][k2], I[i + 1][k], I[i][k]))
        bm.faces.new((O[-1][k], I[-1][k], I[-1][k2], O[-1][k2]))
    rim = [surf(*tp(1.0, k), off + th * 0.55) for k in range(ns)]
    return new_obj(name, bm), rim


def catmull(pts, per=6, closed=False):
    """Catmull-Rom resample of a polyline (smooth curls without hand-placed points)."""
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
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u3))
    if not closed:
        out.append(P[-1])
    return out


def bvh_of(*objs):
    verts, polys = [], []
    for ob in objs:
        o = len(verts)
        verts.extend(v.co.copy() for v in ob.data.vertices)
        polys.extend([i + o for i in p.vertices] for p in ob.data.polygons)
    return BVHTree.FromPolygons(verts, polys)


def hit(bvh, origin, direction):
    loc, nor, idx, dist = bvh.ray_cast(Vector(origin), Vector(direction).normalized())
    if loc is None:
        raise RuntimeError(f"ray miss {tuple(origin)} {tuple(direction)}")
    return loc, nor.normalized()


def smoothstep(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ finalize
def finalize(ob, tile, bone=None, form="Pig", smooth=True, weights=None, bevel=0.0, band=None):
    """band: None (auto), 'top' or 'bottom' to pick a light/dark band of the tile."""
    S["col"].objects.link(ob)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel > 0:
        edges = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > math.radians(38)]
        if edges:
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, affect="EDGES", profile=0.5, clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    c = sum((v.co for v in bm.verts), Vector()) / max(1, len(bm.verts))
    vol = sum((f.verts[0].co - c).dot((f.verts[1].co - c).cross(f.verts[2].co - c)) for f in bm.faces)
    if vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.normal_update()

    uv = bm.loops.layers.uv.new("UVMap")
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
    mn = Vector((min(xs), min(ys), min(zs)))
    sz = Vector((max(1e-5, max(xs) - mn.x), max(1e-5, max(ys) - mn.y), max(1e-5, max(zs) - mn.z)))
    tc, tr = TILES[tile][0], TILES[tile][1]
    pad, cp = 12 / RES, 1.5 / RES
    tu0, tu1 = tc * 0.25 + pad, (tc + 1) * 0.25 - pad
    tv0, tv1 = tr * 0.5 + pad, (tr + 1) * 0.5 - pad
    ckey = tile + (band or "")
    idx = S["cell"].get(ckey, 0)
    S["cell"][ckey] = idx + 1

    def proj(f):
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        if ax >= ay and ax >= az:
            return (0 if n.x >= 0 else 1), (lambda co: ((co.y - mn.y) / sz.y, (co.z - mn.z) / sz.z))
        if ay >= az:
            return (2 if n.y >= 0 else 3), (lambda co: ((co.x - mn.x) / sz.x, (co.z - mn.z) / sz.z))
        return (4 if n.z >= 0 else 5), (lambda co: ((co.x - mn.x) / sz.x, 0.85 * (co.y - mn.y) / sz.y + 0.15 * (co.z - mn.z) / sz.z))

    if tile in VGRAD and band is None:
        cw = (tu1 - tu0) / 48
        u0 = tu0 + (idx % 48) * cw + cp
        w6 = (cw - 2 * cp) / 6
        for f in bm.faces:
            k, pr = proj(f)
            for l in f.loops:
                pu, pv = pr(l.vert.co)
                vz = (l.vert.co.z - mn.z) / sz.z if k < 4 else 0.15 + 0.7 * pv
                l[uv].uv = (u0 + k * w6 + 0.5 / RES + pu * (w6 - 1 / RES), tv0 + cp + vz * (tv1 - tv0 - 2 * cp))
    else:
        if band == "top":
            idx = 30 + idx % 6
        elif band == "bottom":
            idx = idx % 6
        elif band is None:
            idx = 6 + idx % 24          # middle rows
        gx, gy = idx % 6, (idx // 6) % 6
        cw, ch = (tu1 - tu0) / 6, (tv1 - tv0) / 6
        u0, v0 = tu0 + gx * cw + cp, tv0 + gy * ch + cp
        sw, sh = (cw - 2 * cp) / 3, (ch - 2 * cp) / 2
        for f in bm.faces:
            k, pr = proj(f)
            bx, by = k // 2, k % 2
            for l in f.loops:
                pu, pv = pr(l.vert.co)
                l[uv].uv = (u0 + bx * sw + 0.5 / RES + pu * (sw - 1 / RES), v0 + by * sh + 0.5 / RES + pv * (sh - 1 / RES))
    for f in bm.faces:
        f.smooth = smooth
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.materials.clear()
    ob.data.materials.append(S["mat"])
    if weights is None:
        ob.vertex_groups.new(name=bone).add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    else:
        groups = {}
        for v in ob.data.vertices:
            for bname, w in weights(v.co).items():
                if w > 1e-4:
                    if bname not in groups:
                        groups[bname] = ob.vertex_groups.new(name=bname)
                    groups[bname].add([v.index], w, "REPLACE")
    ob["form"] = form
    return ob
