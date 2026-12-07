"""P024 Frost Knight Pig (Limited) - built live in the open Blender through the MCP add-on socket.

Pink chubby pig in ice-crystal knight armour: crystal helmet with gold brow rim and ice crown,
three layered back lames with gold trim, pauldrons, chest plate with a glowing gem, armoured
greaves, royal-blue velvet cape with white fur collar and gold snowflake, aurora crystals
growing out of the back, curly tail with a crystal tip.

Conventions as P023: Z up, front -Y, ground Z = 0, metres. One atlas material, 4x2 tiles.
The script only removes data it created itself (collection/materials/images prefixed P024).
"""
import os
import math
import json
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

PID = "P024"
NAME = "P024_FrostKnightPig"
PROJ = r"D:\ModelPigHappyPigFarm\P024_FrostKnightPig"
TEX = os.path.join(PROJ, "textures")
os.makedirs(TEX, exist_ok=True)

# (col,row, top, bottom, metallic, roughness, emissive)
TILES = {
    "SKIN":   (0, 0, (1.00, 0.80, 0.84), (0.95, 0.58, 0.68), 0.00, 0.45, 0.0),
    "ARMOR":  (1, 0, (0.84, 0.95, 1.00), (0.26, 0.50, 0.90), 0.55, 0.16, 0.0),
    "GOLD":   (2, 0, (1.00, 0.86, 0.42), (0.84, 0.56, 0.14), 1.00, 0.20, 0.0),
    "ICE":    (3, 0, (0.82, 0.99, 1.00), (0.18, 0.60, 1.00), 0.00, 0.05, 0.6),
    "AURORA": (0, 1, (0.25, 1.00, 0.75), (0.55, 0.15, 1.00), 0.00, 0.08, 1.0),
    "CAPE":   (1, 1, (0.18, 0.30, 0.85), (0.05, 0.08, 0.36), 0.00, 0.72, 0.0),
    "FUR":    (2, 1, (1.00, 1.00, 1.00), (0.84, 0.91, 1.00), 0.00, 0.85, 0.0),
    "DARK":   (3, 1, (0.07, 0.08, 0.13), (0.02, 0.02, 0.05), 0.00, 0.12, 0.0),
}
VGRAD = {"SKIN", "ARMOR", "ICE", "AURORA", "CAPE"}
RES = 1024
S = {"mat": None, "col": None, "cell": {}}


# ============================================================ material
def build_material():
    TW, TH = RES // 4, RES // 2
    col, met, rgh, emc, emm = (np.zeros((RES, RES, 4), np.float32) for _ in range(5))
    yy = np.linspace(0, 1, TH, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, TW, dtype=np.float32)[None, :]
    velvet = 0.05 * np.sin(xx * math.pi * 60) * np.sin(yy * math.pi * 120)
    for key, (tc, tr, top, bot, m, r, e) in TILES.items():
        x0, x1, y0, y1 = tc * TW, (tc + 1) * TW, tr * TH, (tr + 1) * TH
        for c in range(3):
            col[y0:y1, x0:x1, c] = bot[c] * (1 - yy) + top[c] * yy
            emc[y0:y1, x0:x1, c] = e * col[y0:y1, x0:x1, c]
            emm[y0:y1, x0:x1, c] = e
            met[y0:y1, x0:x1, c] = m
            rgh[y0:y1, x0:x1, c] = np.clip(r + (velvet if key in ("CAPE", "FUR") else 0.0), 0.04, 0.95)
    for b in (col, met, rgh, emc, emm):
        b[..., 3] = 1.0

    def save(name, buf, data):
        old = bpy.data.images.get(name)
        if old:
            bpy.data.images.remove(old)
        img = bpy.data.images.new(name, RES, RES, alpha=False)
        img.colorspace_settings.name = "Non-Color" if data else "sRGB"
        img.pixels.foreach_set(buf.ravel())
        img.filepath_raw = os.path.join(TEX, name + ".png")
        img.file_format = "PNG"
        img.save()
        img.pack()
        return img

    ic = save("T_P024_ColorMap", col, False)
    im = save("T_P024_MetalnessMap", met, True)
    ir = save("T_P024_RoughnessMap", rgh, True)
    ie = save("T_P024_EmissiveColor", emc, False)
    save("T_P024_EmissiveMask", emm, True)
    mat = bpy.data.materials.new("M_P024_Atlas")
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for img, sock, y in ((ic, "Base Color", 300), (im, "Metallic", 40), (ir, "Roughness", -220), (ie, "Emission Color", -480)):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image, t.location = img, (-520, y)
        nt.links.new(t.outputs["Color"], bsdf.inputs[sock])
    bsdf.inputs["Emission Strength"].default_value = 2.2
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.25
        bsdf.inputs["Coat Roughness"].default_value = 0.12
    mat.diffuse_color = (1.0, 0.75, 0.8, 1.0)
    S["mat"] = mat


# ============================================================ geometry helpers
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
        n = se_dir(t, phi)
        q = self.local(n)
        # numeric normal from neighbouring params
        e = 1e-3
        a = self.local(se_dir(min(0.9999, t + e), phi)) - self.local(se_dir(max(-0.9999, t - e), phi))
        b = self.local(se_dir(t, phi + e)) - self.local(se_dir(t, phi - e))
        nn = b.cross(a)
        if nn.length < 1e-9 or nn.dot(q) < 0:
            nn = -nn if nn.length > 1e-9 else q.copy()
        return self.c + q + nn.normalized() * off

    def mesh(self, name, seg=40, rings=22):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
        for v in bm.verts:
            v.co = self.c + self.local(v.co.normalized())
        return new_obj(name, bm)


def ellipsoid(name, center, radii, seg=20, rings=10, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * radii[0], v.co.y * radii[1], v.co.z * radii[2]))
    M = Matrix.Translation(Vector(center)) @ (rot.to_matrix().to_4x4() if rot is not None else Matrix.Identity(4))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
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


def tube_rings(pts, radii, n=10, closed=False):
    pts = [Vector(p) for p in pts]
    N = len(pts)
    radii = radii if isinstance(radii, (list, tuple)) else [radii] * N
    rings, a_prev = [], None
    for i, p in enumerate(pts):
        t = (pts[(i + 1) % N] - pts[i - 1]) if closed else (pts[min(i + 1, N - 1)] - pts[max(i - 1, 0)])
        t.normalize()
        a = t.orthogonal() if a_prev is None else a_prev
        a = (a - t * a.dot(t)).normalized()
        a_prev = a
        b = t.cross(a).normalized()
        rings.append([p + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * radii[i] for k in range(n)])
    return rings


def tube(name, pts, radii, n=10, closed=False):
    return loft(name, tube_rings(pts, radii, n, closed), closed=closed)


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


def shell(name, surf, t0, t1, f0, f1, nu, nv, off, th):
    """Solid armour plate conforming to a surface patch. surf(t, phi, off) -> Vector.
    Returns (object, rim_points) where rim_points is the closed border at mid-thickness."""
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


def bvh_of(*objs):
    verts, polys = [], []
    for ob in objs:
        off = len(verts)
        verts.extend(v.co.copy() for v in ob.data.vertices)
        polys.extend([i + off for i in p.vertices] for p in ob.data.polygons)
    return BVHTree.FromPolygons(verts, polys)


def hit(bvh, origin, direction):
    loc, nor, idx, dist = bvh.ray_cast(Vector(origin), Vector(direction).normalized())
    if loc is None:
        raise RuntimeError(f"ray miss {origin} {direction}")
    return loc, nor.normalized()


def smoothstep(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


# ============================================================ finalize: normals, bevel, UV, weights
def finalize(ob, tile, bone=None, smooth=True, weights=None, bevel=0.0, white=False, group=None):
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
    ckey = tile + ("_W" if white else "")
    idx = S["cell"].get(ckey, 0)
    S["cell"][ckey] = idx + 1

    def proj(f):
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        if ax >= ay and ax >= az:
            return (0 if n.x >= 0 else 1), (lambda co: ((co.y - mn.y) / sz.y, (co.z - mn.z) / sz.z))
        if ay >= az:
            return (2 if n.y >= 0 else 3), (lambda co: ((co.x - mn.x) / sz.x, (co.z - mn.z) / sz.z))
        return (4 if n.z >= 0 else 5), (lambda co: ((co.x - mn.x) / sz.x, 0.85 * (co.z - mn.z) / sz.z + 0.15 * (co.y - mn.y) / sz.y))

    if tile in VGRAD and not white:
        cw = (tu1 - tu0) / 40
        u0 = tu0 + (idx % 40) * cw + cp
        w6 = (cw - 2 * cp) / 6
        for f in bm.faces:
            k, pr = proj(f)
            for l in f.loops:
                pu, pv = pr(l.vert.co)
                vz = (l.vert.co.z - mn.z) / sz.z if k < 4 else pv
                l[uv].uv = (u0 + k * w6 + 0.5 / RES + pu * (w6 - 1 / RES), tv0 + cp + vz * (tv1 - tv0 - 2 * cp))
    else:
        if white:
            idx += 30          # top row band of the tile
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
    ob["group"] = group or ("Head" if bone in ("Head", "Snout", "Ear_L", "Ear_R", "Crown") else "Body")
    return ob


# ============================================================ build
def clear_previous():
    col = bpy.data.collections.get(NAME)
    if col:
        for ob in list(col.all_objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        for ch in list(col.children):
            bpy.data.collections.remove(ch)
        bpy.data.collections.remove(col)
    for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.materials):
        for d in list(coll):
            if d.name.startswith(PID) or d.name.startswith("M_P024"):
                if d.users == 0:
                    coll.remove(d)


def run():
    clear_previous()
    S["cell"].clear()
    sc = bpy.context.scene
    root = bpy.data.collections.new(NAME)
    sc.collection.children.link(root)
    S["col"] = bpy.data.collections.new(f"{PID}_Meshes")
    root.children.link(S["col"])
    build_material()

    # ---------- body + head (pink)
    def body_def(q, n):
        if n.z < 0:
            q.z *= 1.06
        if n.y > 0.3:
            q.x *= 1.0 + 0.06 * (n.y - 0.3)
        return q
    BODY = SuperEllipsoid((0, 0.08, 1.00), (0.70, 0.98, 0.50), 2.5, body_def)
    def head_def(q, n):
        if n.z < 0.1 and n.y < 0.2:
            q.x *= 1.0 + 0.10 * min(1.0, 0.1 - n.z)
        return q
    HEAD = SuperEllipsoid((0, -1.02, 1.32), (0.56, 0.50, 0.50), 2.0, head_def)
    body = BODY.mesh(f"{PID}_Body", 36, 20)
    head = HEAD.mesh(f"{PID}_Head", 40, 22)
    b_head, b_body = bvh_of(head), bvh_of(body)
    bsurf = lambda t, f, o: BODY.point(t, f, o)
    hsurf = lambda t, f, o: HEAD.point(t, f, o)
    D = math.radians

    # ---------- snout, nostrils, mouth
    s_loc, _ = hit(b_head, (0, -3, 1.20), (0, 1, 0))
    ys = s_loc.y
    sn = [ring_xz((0, ys + 0.10, 1.20), 0.23, 0.17, 20), ring_xz((0, ys - 0.08, 1.20), 0.245, 0.18, 20),
          ring_xz((0, ys - 0.16, 1.20), 0.23, 0.17, 20), ring_xz((0, ys - 0.195, 1.20), 0.19, 0.14, 20),
          ring_xz((0, ys - 0.21, 1.20), 0.12, 0.09, 20)]
    snout_front = ys - 0.21
    finalize(loft(f"{PID}_Snout", sn), "SKIN", "Snout")
    for side, s in (("L", -1), ("R", 1)):
        finalize(ellipsoid(f"{PID}_Nostril_{side}", (s * 0.075, snout_front + 0.006, 1.205), (0.038, 0.016, 0.058), 12, 6), "DARK", "Snout")
    mouth = []
    for i in range(9):
        x = -0.10 + 0.2 * i / 8
        loc, nor = hit(b_head, (x, -3, 0.95 + 3.2 * x * x), (0, 1, 0))
        mouth.append(loc - nor * 0.004)
    finalize(tube(f"{PID}_Mouth", mouth, 0.013, 8), "DARK", "Snout")

    # ---------- eyes with ice-blue iris glint + highlights, blush
    for side, s in (("L", -1), ("R", 1)):
        loc, nor = hit(b_head, (s * 0.25, -3, 1.46), (0, 1, 0))
        q = Vector((0, -1, 0)).rotation_difference(nor)
        R = q.to_matrix()
        ec = loc - nor * 0.012
        finalize(ellipsoid(f"{PID}_Eye_{side}", ec, (0.105, 0.055, 0.125), 22, 12, q), "DARK", "Head")
        def on_eye(hx, hz, lift=0.0):
            hy = -0.055 * math.sqrt(max(0.0, 1 - (hx / 0.105) ** 2 - (hz / 0.125) ** 2)) - lift
            return ec + R @ Vector((hx, hy, hz))
        for j, (hx, hz, hr) in enumerate(((-0.035, 0.048, 0.030), (0.040, -0.030, 0.014))):
            finalize(ellipsoid(f"{PID}_EyeShine_{side}{j}", on_eye(hx, hz), (hr, hr * 0.6, hr), 10, 6, q), "FUR", "Head", white=True)
        bl, bn = hit(b_head, (s * 0.37, -3, 1.24), (0, 1, 0))
        finalize(ellipsoid(f"{PID}_Blush_{side}", bl - bn * 0.004, (0.085, 0.016, 0.055), 14, 6,
                           Vector((0, -1, 0)).rotation_difference(bn)), "SKIN", "Head")

    # ---------- helmet (crystal armour + gold brow rim) and ice crown
    helm, rim = shell(f"{PID}_Helmet", hsurf, -0.58, 0.88, D(28), D(152), 14, 16, 0.018, 0.04)
    finalize(helm, "ARMOR", "Head", bevel=0.008)
    finalize(tube(f"{PID}_HelmetRim", rim, 0.024, 8, closed=True), "GOLD", "Head")
    # center ridge
    ridge = [hsurf(-0.58 + 1.40 * i / 12, D(90), 0.065) for i in range(13)]
    finalize(tube(f"{PID}_HelmetRidge", ridge, [0.026] * 12 + [0.012], 8), "GOLD", "Head")
    for i, (fd, h, r) in enumerate(((90, 0.40, 0.055), (73, 0.27, 0.044), (107, 0.27, 0.044), (58, 0.17, 0.034), (122, 0.17, 0.034))):
        base = hsurf(-0.50, D(fd), 0.03)
        d = (base - HEAD.c).normalized() * 0.5 + Vector((0, -0.12, 0.6))
        finalize(crystal(f"{PID}_CrownCrystal_{i}", base, d, h, r, spin=0.25), "ICE", "Crown", smooth=False)
    gem_c = hsurf(-0.62, D(90), 0.03)
    finalize(ellipsoid(f"{PID}_HelmGem", gem_c + Vector((0, -0.02, -0.03)), (0.05, 0.03, 0.06), 14, 8), "AURORA", "Head")

    # ---------- ears (pink) poking through helmet slots, gold ear cuffs
    for side, s in (("L", -1), ("R", 1)):
        loc, _ = hit(b_head, (s * 0.36, -0.92, 3), (0, 0, -1))
        base = loc - Vector((0, 0, 0.07))
        M = Matrix.Translation(base) @ Euler((D(14), D(s * 32), 0), "XYZ").to_matrix().to_4x4()
        prof = [(0.00, 0.15, 0.065), (0.14, 0.16, 0.06), (0.28, 0.12, 0.047), (0.40, 0.055, 0.028), (0.47, 0.012, 0.01)]
        finalize(loft(f"{PID}_Ear_{side}", [[M @ p for p in ring_xy((0, 0, z), rx, ry, 14)] for z, rx, ry in prof]), "SKIN", f"Ear_{side}")
        inner = [[M @ p for p in ring_xy((0, -0.05, z + 0.06), rx * 0.62, ry * 0.40, 14)] for z, rx, ry in prof[:-1]]
        finalize(loft(f"{PID}_EarInner_{side}", inner), "SKIN", f"Ear_{side}")
        cuff = [M @ Vector((0.155 * math.cos(2 * math.pi * k / 16), 0.07 * math.sin(2 * math.pi * k / 16), 0.10)) for k in range(16)]
        finalize(tube(f"{PID}_EarCuff_{side}", cuff, 0.018, 6, closed=True), "GOLD", f"Ear_{side}")

    # ---------- back lames (3 layered plates) with gold rims
    lames = ((-0.52, -0.14, 0.020), (-0.20, 0.18, 0.050), (0.12, 0.46, 0.080))
    for i, (t0, t1, off) in enumerate(lames):
        pl, rim = shell(f"{PID}_BackLame_{i}", bsurf, t0, t1, D(26), D(154), 7, 15, off, 0.038)
        finalize(pl, "ARMOR", "BodyCore", bevel=0.008)
        finalize(tube(f"{PID}_BackLameRim_{i}", rim, 0.021, 8, closed=True), "GOLD", "BodyCore")
    # pauldrons + chest plate
    for side, (f0, f1) in (("R", (-38, 48)), ("L", (132, 218))):
        pl, rim = shell(f"{PID}_Pauldron_{side}", bsurf, -0.80, -0.36, D(f0), D(f1), 9, 12, 0.03, 0.045)
        finalize(pl, "ARMOR", "BodyCore", bevel=0.009)
        finalize(tube(f"{PID}_PauldronRim_{side}", rim, 0.022, 8, closed=True), "GOLD", "BodyCore")
        c = bsurf(-0.58, D((f0 + f1) / 2), 0.07)
        d = (c - BODY.c).normalized()
        finalize(crystal(f"{PID}_PauldronStud_{side}", c, d, 0.12, 0.04, sides=6, under=0.3), "ICE", "BodyCore", smooth=False)
    pl, rim = shell(f"{PID}_ChestPlate", bsurf, -0.97, -0.62, D(-168), D(-12), 8, 14, 0.065, 0.04)
    finalize(pl, "ARMOR", "BodyCore", bevel=0.008)
    finalize(tube(f"{PID}_ChestRim", rim, 0.02, 8, closed=True), "GOLD", "BodyCore")
    gc = bsurf(-0.86, D(-90), 0.10)
    finalize(crystal(f"{PID}_ChestGem", gc, (gc - BODY.c).normalized(), 0.10, 0.06, sides=8, tip=0.5, under=0.5), "AURORA", "BodyCore", smooth=False)

    # ---------- aurora crystals through the gaps between lames
    for i, (t, fd, h, r) in enumerate(((-0.17, 90, 0.46, 0.085), (-0.17, 66, 0.30, 0.062), (-0.17, 114, 0.30, 0.062),
                                       (0.15, 90, 0.38, 0.075), (0.15, 68, 0.24, 0.055), (0.15, 112, 0.24, 0.055),
                                       (-0.48, 90, 0.26, 0.06))):
        base = bsurf(t, D(fd), 0.0)
        d = (base - BODY.c).normalized() * 0.6 + Vector((0, 0.45, 0.55))
        finalize(crystal(f"{PID}_AuroraCrystal_{i}", base, d, h, r, spin=0.4 * i), "AURORA", "BackCrystals", smooth=False)

    # ---------- royal velvet cape with fur collar, gold hem, snowflake emblem
    def cape_surf(t, f, o):
        fe = min(max(f, D(18)), D(162))
        p = BODY.point(t, fe, o)
        drop = abs(f - fe)
        if drop > 0:
            side = 1 if f < D(90) else -1
            p = p + Vector((side * 0.10 * drop, 0.04 * drop, -0.95 * drop))
        wave = 0.018 * math.sin(t * 22.0) * (drop / D(40)) if drop > 0 else 0.0
        return p + Vector((0, wave, 0))
    cape, rim = shell(f"{PID}_Cape", cape_surf, 0.30, 0.86, D(-22), D(202), 12, 30, 0.13, 0.022)
    finalize(cape, "CAPE", "Cape", bevel=0.0)
    nu, nv = 12, 30
    collar = [cape_surf(0.30, D(-22) + D(224) * j / (nv - 1), 0.145) for j in range(nv)]
    finalize(tube(f"{PID}_CapeCollar", collar, 0.05, 10), "FUR", "Cape", white=True)
    hem = rim[:len(rim) - (nv - 2)]   # sides + bottom edge, without the front collar row
    finalize(tube(f"{PID}_CapeHem", hem, 0.016, 6), "GOLD", "Cape")
    for side, s in (("L", -1), ("R", 1)):
        clasp = cape_surf(0.30, D(90 - s * 70), 0.17)
        finalize(ellipsoid(f"{PID}_CapeClasp_{side}", clasp, (0.06, 0.04, 0.06), 14, 8), "GOLD", "Cape")
    ec = cape_surf(0.60, D(90), 0.146)
    en = (ec - BODY.c).normalized()
    up = Vector((0, 1, 0)) - en * en.y
    up.normalize()
    rt = en.cross(up).normalized()
    for k in range(6):
        a = 2 * math.pi * k / 6
        finalize(crystal(f"{PID}_CapeFlake_{k}", ec, up * math.cos(a) + rt * math.sin(a), 0.14, 0.026, sides=4, under=0.05), "GOLD", "Cape", smooth=False)

    # ---------- legs with armoured greaves and gold bands
    legs = {"FL": (-0.40, -0.52), "FR": (0.40, -0.52), "BL": (-0.42, 0.60), "BR": (0.42, 0.60)}
    for tag, (lx, ly) in legs.items():
        prof = [(0.92, 0.18), (0.60, 0.178), (0.44, 0.165), (0.30, 0.152), (0.18, 0.146), (0.13, 0.14)]
        def lw(co, tag=tag):
            w = smoothstep(0.36, 0.50, co.z)
            return {f"LegUpper_{tag}": w, f"LegLower_{tag}": 1 - w}
        finalize(loft(f"{PID}_Leg_{tag}", [ring_xy((lx, ly, z), r, r, 16) for z, r in prof]), "SKIN", None, weights=lw)
        greave = [ring_xy((lx, ly, 0.42), 0.180, 0.180, 16), ring_xy((lx, ly, 0.30), 0.172, 0.172, 16),
                  ring_xy((lx, ly, 0.16), 0.170, 0.170, 16)]
        inner = [ring_xy((lx, ly, z), r - 0.013, r - 0.013, 16) for z, r in ((0.42, 0.180), (0.30, 0.172), (0.16, 0.170))]
        bm = bmesh.new()
        Ov = [[bm.verts.new(p) for p in r] for r in greave]
        Iv = [[bm.verts.new(p) for p in r] for r in inner]
        for i in range(2):
            for k in range(16):
                k2 = (k + 1) % 16
                bm.faces.new((Ov[i][k], Ov[i][k2], Ov[i + 1][k2], Ov[i + 1][k]))
                bm.faces.new((Iv[i + 1][k], Iv[i + 1][k2], Iv[i][k2], Iv[i][k]))
        for k in range(16):
            k2 = (k + 1) % 16
            bm.faces.new((Ov[0][k2], Ov[0][k], Iv[0][k], Iv[0][k2]))
            bm.faces.new((Ov[2][k], Ov[2][k2], Iv[2][k2], Iv[2][k]))
        finalize(new_obj(f"{PID}_Greave_{tag}", bm), "ARMOR", f"LegLower_{tag}")
        for zb, rb in ((0.43, 0.182), (0.16, 0.172)):
            band = [Vector((lx + rb * math.cos(2 * math.pi * k / 20), ly + rb * math.sin(2 * math.pi * k / 20), zb)) for k in range(20)]
            finalize(tube(f"{PID}_GreaveBand_{tag}_{int(zb*100)}", band, 0.022, 8, closed=True), "GOLD", f"LegLower_{tag}")
        hoof = [ring_xy((lx, ly, 0.15), 0.13, 0.13, 10), ring_xy((lx, ly, 0.10), 0.155, 0.15, 10),
                ring_xy((lx, ly, 0.02), 0.16, 0.155, 10), ring_xy((lx, ly, 0.0), 0.145, 0.14, 10)]
        finalize(loft(f"{PID}_Hoof_{tag}", hoof), "DARK", f"Hoof_{tag}", bevel=0.006)

    # ---------- curly pink tail with crystal tip (below the cape)
    rloc, _ = hit(b_body, (0, 3, 0.96), (0, -1, 0))
    P0 = rloc - Vector((0, 0.06, 0))
    St = rloc + Vector((0, 0.07, 0.0))
    C = St + Vector((0, 0.05, 0.11))
    r0, th0 = (St - C).length, math.atan2(St.z - C.z, St.y - C.y)
    tail = [P0]
    for i in range(18):
        t = i / 17
        th, rad = th0 + 2 * math.pi * 1.35 * t, r0 * (1 - 0.5 * t)
        tail.append(C + Vector((0.06 * t, rad * math.cos(th), rad * math.sin(th))))
    split = tail[6]
    def tw(co):
        w = smoothstep(0.0, 0.08, (co - P0).length - (split - P0).length + 0.04)
        return {"Tail1": 1 - w, "Tail2": w}
    finalize(tube(f"{PID}_Tail", tail, [0.055] + [0.053 - 0.028 * i / 17 for i in range(18)], 10), "SKIN", None, weights=tw)
    tip_d = (tail[-1] - tail[-2]).normalized()
    finalize(crystal(f"{PID}_TailCrystal", tail[-1] - tip_d * 0.02, tip_d, 0.14, 0.035, under=0.3), "ICE", "Tail2", smooth=False)

    finalize(body, "SKIN", "BodyCore")
    finalize(head, "SKIN", "Head")

    # ============================================================ rig
    win = bpy.context.window_manager.windows[0]
    arm = bpy.data.armatures.new(f"{PID}_Rig")
    rig = bpy.data.objects.new(f"{PID}_Rig", arm)
    root.objects.link(rig)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    with bpy.context.temp_override(window=win, object=rig, active_object=rig, selected_objects=[rig]):
        bpy.ops.object.mode_set(mode="EDIT")
        eb = arm.edit_bones
        def add(name, h, t, parent=None, deform=True):
            b = eb.new(name)
            b.head, b.tail, b.use_deform = Vector(h), Vector(t), deform
            if parent:
                b.parent = eb[parent]
        add("Root", (0, 0, 0), (0, -0.5, 0), None, False)
        add("BodyCore", (0, 0.30, 1.00), (0, -0.40, 1.02), "Root")
        add("Head", (0, -0.85, 1.22), (0, -1.25, 1.30), "BodyCore")
        add("Snout", (0, ys + 0.05, 1.20), (0, snout_front, 1.20), "Head")
        for side, s in (("L", -1), ("R", 1)):
            add(f"Ear_{side}", (s * 0.36, -0.92, 1.66), (s * 0.58, -0.98, 2.05), "Head")
        add("Crown", (0, -1.28, 1.74), (0, -1.36, 2.10), "Head")
        add("Cape", tuple(BODY.point(0.30, D(90), 0.14)), tuple(BODY.point(0.86, D(90), 0.14)), "BodyCore")
        add("BackCrystals", (0, 0.0, 1.48), (0, 0.10, 1.85), "BodyCore")
        add("Tail1", tuple(P0), tuple(split), "BodyCore")
        add("Tail2", tuple(split), tuple(tail[-1]), "Tail1")
        for tag, (lx, ly) in legs.items():
            add(f"LegUpper_{tag}", (lx, ly, 0.85), (lx, ly, 0.42), "BodyCore")
            add(f"LegLower_{tag}", (lx, ly, 0.42), (lx, ly, 0.15), f"LegUpper_{tag}")
            add(f"Hoof_{tag}", (lx, ly, 0.15), (lx, ly - 0.15, 0.02), f"LegLower_{tag}")
        bpy.ops.object.mode_set(mode="OBJECT")
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"

    def join(objs, name):
        targ = objs[0]
        with bpy.context.temp_override(window=win, object=targ, active_object=targ, selected_objects=objs, selected_editable_objects=objs):
            bpy.ops.object.join()
        targ.name = targ.data.name = name
        targ.parent = rig
        targ.modifiers.new("Armature", "ARMATURE").object = rig
        return targ
    head_parts = [o for o in S["col"].objects if o.get("group") == "Head"]
    body_parts = [o for o in S["col"].objects if o.get("group") != "Head"]
    import sys
    if "--nojoin" in sys.argv:
        return {"parts": len(S["col"].objects)}
    mh = join(head_parts, f"{PID}_HeadAssembly")
    mb = join(body_parts, f"{PID}_Body")

    # viewport: material preview, frame the pig
    for area in win.screen.areas:
        if area.type == "VIEW_3D":
            sp = area.spaces.active
            sp.shading.type = "MATERIAL"
            region = next(r for r in area.regions if r.type == "WINDOW")
            for o in bpy.context.view_layer.objects:
                o.select_set(o in (mh, mb))
            with bpy.context.temp_override(window=win, area=area, region=region):
                bpy.ops.view3d.view_selected()
            break
    for o in bpy.context.view_layer.objects:
        o.select_set(False)

    allz = [(m.matrix_world @ v.co).z for m in (mh, mb) for v in m.data.vertices]
    return {"ok": True, "bones": len(arm.bones),
            "meshes": {m.name: {"tris": len(m.data.polygons), "dims": [round(d, 3) for d in m.dimensions]} for m in (mh, mb)},
            "z": [round(min(allz), 4), round(max(allz), 4)]}


if __name__ == "__main__":
    print(json.dumps(run()))
