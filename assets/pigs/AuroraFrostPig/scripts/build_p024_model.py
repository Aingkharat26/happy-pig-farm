"""Build P024 Aurora Frost Pig (Limited, Christmas event) in Blender 5.3, headless-safe.

Design: chubby, rounded frost-white pig with an ice-crystal tiara, a floating snowflake
halo, glowing aurora crystal shards along the spine, a curly aurora crystal tail,
red/white striped knit scarf with a gold bell, crystal hooves with silver cuffs.

Conventions (same as P023): Z up, front = -Y, grounded at Z = 0, 1 unit = 1 m.
One material (M_P024_Atlas) on a 4x2 PBR atlas: each part gets a private UV cell
inside its colour tile, so there is no UV overlap and Roblox gets 1 SurfaceAppearance.
Rigid / blended vertex groups, 25-bone rig, joined into P024_HeadAssembly + P024_Body.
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
NAME = "P024_AuroraFrostPig"
PROJ = r"D:\ModelPigHappyPigFarm\P024_AuroraFrostPig"
TEX = os.path.join(PROJ, "textures")
os.makedirs(TEX, exist_ok=True)

# (col, row, top_rgb, bottom_rgb, metallic, roughness, emissive)
TILES = {
    "FUR":    (0, 0, (0.97, 0.99, 1.00), (0.50, 0.70, 0.98), 0.00, 0.62, 0.00),
    "SKIN":   (1, 0, (1.00, 0.78, 0.84), (0.95, 0.58, 0.70), 0.00, 0.45, 0.00),
    "ICE":    (2, 0, (0.78, 0.98, 1.00), (0.16, 0.52, 0.98), 0.05, 0.06, 0.55),
    "AURORA": (3, 0, (0.20, 1.00, 0.70), (0.52, 0.10, 1.00), 0.00, 0.10, 1.00),
    "RED":    (0, 1, (0.86, 0.09, 0.13), (0.56, 0.03, 0.07), 0.00, 0.85, 0.00),
    "GOLD":   (1, 1, (1.00, 0.86, 0.40), (0.86, 0.60, 0.18), 1.00, 0.18, 0.00),
    "SILVER": (2, 1, (0.90, 0.94, 0.98), (0.64, 0.70, 0.78), 0.95, 0.20, 0.00),
    "DARK":   (3, 1, (0.06, 0.07, 0.12), (0.02, 0.02, 0.05), 0.00, 0.12, 0.00),
}
RES = 1024
VGRAD = {"FUR", "ICE", "AURORA"}
MAT = None
COL_MESH = None
CELL = {}


# ----------------------------------------------------------------------------- textures
def build_material():
    global MAT
    TW, TH = RES // 4, RES // 2
    col = np.zeros((RES, RES, 4), np.float32)
    met = np.zeros((RES, RES, 4), np.float32)
    rgh = np.zeros((RES, RES, 4), np.float32)
    emc = np.zeros((RES, RES, 4), np.float32)
    emm = np.zeros((RES, RES, 4), np.float32)
    yy = np.linspace(0, 1, TH, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, TW, dtype=np.float32)[None, :]
    knit = 0.06 * (np.sin(xx * math.pi * 48) * np.sin(yy * math.pi * 96)) ** 2
    for key, (tc, tr, top, bot, m, r, e) in TILES.items():
        x0, x1, y0, y1 = tc * TW, (tc + 1) * TW, tr * TH, (tr + 1) * TH
        for c in range(3):
            col[y0:y1, x0:x1, c] = bot[c] * (1 - yy) + top[c] * yy
            emc[y0:y1, x0:x1, c] = e * col[y0:y1, x0:x1, c]
            emm[y0:y1, x0:x1, c] = e
            met[y0:y1, x0:x1, c] = m
            rr = r + (knit if key == "RED" else 0.0)
            rgh[y0:y1, x0:x1, c] = np.clip(rr, 0.04, 0.95)
    for b in (col, met, rgh, emc, emm):
        b[..., 3] = 1.0

    def save(name, buf, data):
        img = bpy.data.images.new(name, RES, RES, alpha=False)
        img.colorspace_settings.name = "Non-Color" if data else "sRGB"
        img.pixels.foreach_set(buf.ravel())
        img.filepath_raw = os.path.join(TEX, name + ".png")
        img.file_format = "PNG"
        img.save()
        return img

    i_col = save("T_P024_ColorMap", col, False)
    i_met = save("T_P024_MetalnessMap", met, True)
    i_rgh = save("T_P024_RoughnessMap", rgh, True)
    i_emc = save("T_P024_EmissiveColor", emc, False)
    save("T_P024_EmissiveMask", emm, True)

    MAT = bpy.data.materials.new("M_P024_Atlas")
    nt = MAT.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for img, sock, y in ((i_col, "Base Color", 300), (i_met, "Metallic", 40), (i_rgh, "Roughness", -220), (i_emc, "Emission Color", -480)):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        t.location = (-520, y)
        t.interpolation = "Closest"
        nt.links.new(t.outputs["Color"], bsdf.inputs[sock])
    bsdf.inputs["Emission Strength"].default_value = 1.8
    MAT.diffuse_color = (0.85, 0.92, 1.0, 1.0)


# ----------------------------------------------------------------------------- mesh helpers
def new_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return bpy.data.objects.new(name, me)


def ellipsoid(name, center, radii, p=2.0, seg=24, rings=12, rot=None, deform=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    for v in bm.verts:
        n = v.co.normalized()
        s = (abs(n.x) ** p + abs(n.y) ** p + abs(n.z) ** p) ** (-1.0 / p)
        co = Vector((n.x * s * radii[0], n.y * s * radii[1], n.z * s * radii[2]))
        if deform:
            co = deform(co, n)
        v.co = co
    M = Matrix.Translation(Vector(center)) @ (rot.to_matrix().to_4x4() if rot is not None else Matrix.Identity(4))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    return new_obj(name, bm)


def loft(name, rings, cap0=True, cap1=True, closed=False, seg_of_ring=None):
    """Quad loft between rings. seg_of_ring(i) -> int stored per face (for stripes)."""
    bm = bmesh.new()
    lay = bm.faces.layers.int.new("seg")
    R = [[bm.verts.new(Vector(p)) for p in r] for r in rings]
    n = len(R[0])
    pairs = [(i, i + 1) for i in range(len(R) - 1)]
    if closed:
        pairs.append((len(R) - 1, 0))
    for i, j in pairs:
        for k in range(n):
            k2 = (k + 1) % n
            f = bm.faces.new((R[i][k], R[i][k2], R[j][k2], R[j][k]))
            f[lay] = seg_of_ring(i) if seg_of_ring else 0
    if cap0 and not closed:
        f = bm.faces.new(R[0][::-1])
        f[lay] = seg_of_ring(0) if seg_of_ring else 0
    if cap1 and not closed:
        f = bm.faces.new(R[-1])
        f[lay] = seg_of_ring(len(R) - 2) if seg_of_ring else 0
    return new_obj(name, bm)


def ring_xz(c, rx, rz, n=16):
    c = Vector(c)
    return [c + Vector((rx * math.cos(2 * math.pi * k / n), 0, rz * math.sin(2 * math.pi * k / n))) for k in range(n)]


def ring_xy(c, rx, ry, n=16):
    c = Vector(c)
    return [c + Vector((rx * math.cos(2 * math.pi * k / n), ry * math.sin(2 * math.pi * k / n), 0)) for k in range(n)]


def tube_rings(pts, radii, n=12, closed=False, axis_fn=None, aspect=1.0):
    pts = [Vector(p) for p in pts]
    N = len(pts)
    radii = radii if isinstance(radii, (list, tuple)) else [radii] * N
    rings, a_prev = [], None
    for i, p in enumerate(pts):
        if closed:
            t = pts[(i + 1) % N] - pts[i - 1]
        else:
            t = pts[min(i + 1, N - 1)] - pts[max(i - 1, 0)]
        t.normalize()
        if axis_fn is not None:
            a = axis_fn(i, t)
        elif a_prev is None:
            a = t.orthogonal()
        else:
            a = a_prev
        a = (a - t * a.dot(t)).normalized()
        a_prev = a
        b = t.cross(a).normalized()
        r = radii[i]
        rings.append([p + a * (r * aspect * math.cos(2 * math.pi * k / n)) + b * (r * math.sin(2 * math.pi * k / n)) for k in range(n)])
    return rings


def crystal(name, base, direction, length, radius, sides=6, tip=0.34, under=0.14, spin=0.0):
    bm = bmesh.new()
    d = Vector(direction).normalized()
    q = Vector((0, 0, 1)).rotation_difference(d)
    M = Matrix.Translation(Vector(base)) @ q.to_matrix().to_4x4() @ Matrix.Rotation(spin, 4, "Z")
    bot = bm.verts.new((0, 0, -under * length))
    r0 = [bm.verts.new((0.82 * radius * math.cos(2 * math.pi * k / sides), 0.82 * radius * math.sin(2 * math.pi * k / sides), 0)) for k in range(sides)]
    r1 = [bm.verts.new((radius * math.cos(2 * math.pi * k / sides), radius * math.sin(2 * math.pi * k / sides), (1 - tip) * length)) for k in range(sides)]
    top = bm.verts.new((0, 0, length))
    for k in range(sides):
        k2 = (k + 1) % sides
        bm.faces.new((bot, r0[k2], r0[k]))
        bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
        bm.faces.new((r1[k], r1[k2], top))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    return new_obj(name, bm)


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
        raise RuntimeError(f"ray miss from {origin} dir {direction}")
    return loc, nor.normalized()


# ----------------------------------------------------------------------------- finalize
def finalize(ob, tile, bone=None, smooth=True, weights=None, tile_by_seg=None, white=False):
    COL_MESH.objects.link(ob)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    seg = bm.faces.layers.int.get("seg")
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    c = sum((v.co for v in bm.verts), Vector()) / max(1, len(bm.verts))
    vol = 0.0
    for f in bm.faces:
        a, b_, d = (v.co - c for v in f.verts)
        vol += a.dot(b_.cross(d)) / 6.0
    if vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.normal_update()

    uv = bm.loops.layers.uv.new("UVMap")
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
    mn = Vector((min(xs), min(ys), min(zs)))
    sz = Vector((max(1e-5, max(xs) - mn.x), max(1e-5, max(ys) - mn.y), max(1e-5, max(zs) - mn.z)))
    faces_by_tile = {}
    for f in bm.faces:
        key = tile_by_seg(f[seg]) if (seg is not None and tile_by_seg) else tile
        faces_by_tile.setdefault(key, []).append(f)
    for key, faces in faces_by_tile.items():
        tc, tr = TILES[key][0], TILES[key][1]
        use_white = white and key == "FUR"
        ckey = "FUR_WHITE" if use_white else key
        idx = CELL.get(ckey, 0)
        CELL[ckey] = idx + 1
        if use_white:
            idx += 24          # rows 4-5 of the FUR tile = near-white band
        pad = 12 / RES
        tu0, tu1 = tc * 0.25 + pad, (tc + 1) * 0.25 - pad
        tv0, tv1 = tr * 0.5 + pad, (tr + 1) * 0.5 - pad
        cp = 1.5 / RES
        if key in VGRAD and not use_white:
            # full-height strip: V follows world Z over the part so the whole gradient shows
            cw = (tu1 - tu0) / 32
            gx = idx % 32
            u0, u1 = tu0 + gx * cw + cp, tu0 + (gx + 1) * cw - cp
            w6 = (u1 - u0) / 6
            for f in faces:
                n = f.normal
                ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
                if ax >= ay and ax >= az:
                    k, h = (0 if n.x >= 0 else 1), (lambda co: (co.y - mn.y) / sz.y)
                elif ay >= az:
                    k, h = (2 if n.y >= 0 else 3), (lambda co: (co.x - mn.x) / sz.x)
                else:
                    k, h = (4 if n.z >= 0 else 5), (lambda co: (co.x - mn.x) / sz.x)
                for l in f.loops:
                    co = l.vert.co
                    vz = (co.z - mn.z) / sz.z
                    if k >= 4:   # flat-ish caps: mix in Y so no UV face collapses to zero area
                        vz = 0.85 * vz + 0.15 * (co.y - mn.y) / sz.y
                    l[uv].uv = (u0 + k * w6 + 0.5 / RES + h(co) * (w6 - 1 / RES),
                                tv0 + cp + vz * (tv1 - tv0 - 2 * cp))
                f.smooth = smooth
            continue
        gx, gy = idx % 6, (idx // 6) % 6
        cw, ch = (tu1 - tu0) / 6, (tv1 - tv0) / 6
        u0, u1 = tu0 + gx * cw + cp, tu0 + (gx + 1) * cw - cp
        v0, v1 = tv0 + gy * ch + cp, tv0 + (gy + 1) * ch - cp
        sw, sh, mp = (u1 - u0) / 3, (v1 - v0) / 2, 0.5 / RES
        for f in faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            if ax >= ay and ax >= az:
                bx, by, pr = 0, (0 if n.x >= 0 else 1), (lambda co: ((co.y - mn.y) / sz.y, (co.z - mn.z) / sz.z))
            elif ay >= az:
                bx, by, pr = 1, (0 if n.y >= 0 else 1), (lambda co: ((co.x - mn.x) / sz.x, (co.z - mn.z) / sz.z))
            else:
                bx, by, pr = 2, (0 if n.z >= 0 else 1), (lambda co: ((co.x - mn.x) / sz.x, (co.y - mn.y) / sz.y))
            su0, su1 = u0 + bx * sw + mp, u0 + (bx + 1) * sw - mp
            sv0, sv1 = v0 + by * sh + mp, v0 + (by + 1) * sh - mp
            for l in f.loops:
                pu, pv = pr(l.vert.co)
                l[uv].uv = (su0 + pu * (su1 - su0), sv0 + pv * (sv1 - sv0))
        for f in faces:
            f.smooth = smooth
    if seg is not None:
        bm.faces.layers.int.remove(seg)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.materials.clear()
    ob.data.materials.append(MAT)

    if weights is None:
        vg = ob.vertex_groups.new(name=bone)
        vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    else:
        groups = {}
        for v in ob.data.vertices:
            for bname, w in weights(v.co).items():
                if w <= 1e-4:
                    continue
                if bname not in groups:
                    groups[bname] = ob.vertex_groups.new(name=bname)
                groups[bname].add([v.index], w, "REPLACE")
    ob["bind_bone"] = bone or "mixed"
    ob["group"] = "Head" if bone in ("Head", "Snout", "Ear_L", "Ear_R", "Crown", "Halo") else "Body"
    return ob


def smoothstep(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


# ----------------------------------------------------------------------------- build
def run():
    global COL_MESH
    CELL.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)  # headless fresh file only
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    sc.render.fps = 30
    root = bpy.data.collections.new(NAME)
    sc.collection.children.link(root)
    COL_MESH = bpy.data.collections.new(f"{PID}_Meshes")
    root.children.link(COL_MESH)
    build_material()
    meta = {}

    # ---------------- BODY (rounded superellipsoid barrel)
    def body_def(co, n):
        if n.z < 0:
            co.z *= 1.06            # soft belly
        if n.y > 0.3:
            co.x *= 1.0 + 0.06 * (n.y - 0.3)   # plump rump
        return co
    body = ellipsoid(f"{PID}_Body", (0, 0.08, 1.00), (0.70, 0.98, 0.50), p=2.5, seg=40, rings=22, deform=body_def)
    # ---------------- HEAD
    def head_def(co, n):
        if n.z < 0.1 and n.y < 0.2:
            co.x *= 1.0 + 0.10 * min(1.0, (0.1 - n.z))   # chubby cheeks
        return co
    head = ellipsoid(f"{PID}_Head", (0, -1.02, 1.32), (0.56, 0.50, 0.50), seg=36, rings=20, deform=head_def)
    b_head = bvh_of(head)
    b_body = bvh_of(body)
    b_both = bvh_of(head, body)

    # ---------------- SNOUT + NOSTRILS + MOUTH
    s_loc, _ = hit(b_head, (0, -3, 1.20), (0, 1, 0))
    ys = s_loc.y
    sn = [ring_xz((0, ys + 0.10, 1.20), 0.23, 0.17, 20), ring_xz((0, ys - 0.08, 1.20), 0.245, 0.18, 20),
          ring_xz((0, ys - 0.16, 1.20), 0.23, 0.17, 20), ring_xz((0, ys - 0.195, 1.20), 0.19, 0.14, 20),
          ring_xz((0, ys - 0.21, 1.20), 0.12, 0.09, 20)]
    snout_front = ys - 0.21
    finalize(loft(f"{PID}_Snout", sn), "SKIN", "Snout")
    for side, s in (("L", -1), ("R", 1)):
        finalize(ellipsoid(f"{PID}_Nostril_{side}", (s * 0.075, snout_front + 0.006, 1.205), (0.038, 0.016, 0.058), seg=12, rings=6), "DARK", "Snout")
    mouth_pts = []
    for i in range(9):
        x = -0.10 + 0.2 * i / 8
        z = 0.95 + 3.2 * x * x
        loc, nor = hit(b_head, (x, -3, z), (0, 1, 0))
        mouth_pts.append(loc - nor * 0.004)
    finalize(loft(f"{PID}_Mouth", tube_rings(mouth_pts, 0.013, n=8)), "DARK", "Snout")

    # ---------------- EYES (big glossy, two highlights) + BLUSH
    for side, s in (("L", -1), ("R", 1)):
        loc, nor = hit(b_head, (s * 0.25, -3, 1.47), (0, 1, 0))
        q = Vector((0, -1, 0)).rotation_difference(nor)
        R = q.to_matrix()
        ec = loc - nor * 0.012
        finalize(ellipsoid(f"{PID}_Eye_{side}", ec, (0.105, 0.055, 0.125), seg=20, rings=12, rot=q), "DARK", "Head")
        for j, (hx, hz, hr) in enumerate(((-0.035, 0.048, 0.030), (0.040, -0.045, 0.015))):
            hy = -0.055 * math.sqrt(max(0.0, 1 - (hx / 0.105) ** 2 - (hz / 0.125) ** 2))
            hc = ec + R @ Vector((hx, hy, hz))
            finalize(ellipsoid(f"{PID}_EyeShine_{side}{j}", hc, (hr, hr * 0.6, hr), seg=10, rings=6, rot=q), "FUR", "Head", white=True)
        bl, bn = hit(b_head, (s * 0.37, -3, 1.24), (0, 1, 0))
        bq = Vector((0, -1, 0)).rotation_difference(bn)
        finalize(ellipsoid(f"{PID}_Blush_{side}", bl - bn * 0.004, (0.085, 0.016, 0.055), seg=14, rings=6, rot=bq), "SKIN", "Head")

    # ---------------- EARS (outer frost fur + inner pink)
    ear_meta = {}
    for side, s in (("L", -1), ("R", 1)):
        loc, nor = hit(b_head, (s * 0.36, -0.92, 3), (0, 0, -1))
        base = loc - Vector((0, 0, 0.07))
        Rm = Euler((math.radians(16), math.radians(s * 30), 0), "XYZ").to_matrix().to_4x4()
        M = Matrix.Translation(base) @ Rm
        prof = [(0.00, 0.16, 0.070), (0.12, 0.17, 0.065), (0.26, 0.13, 0.050), (0.38, 0.06, 0.030), (0.45, 0.015, 0.010)]
        outer = [[M @ p for p in ring_xy((0, 0, z), rx, ry, 14)] for z, rx, ry in prof]
        inner = [[M @ p for p in ring_xy((0, -0.052, z + 0.05), rx * 0.66, ry * 0.40, 14)] for z, rx, ry in prof[:-1]]
        finalize(loft(f"{PID}_Ear_{side}", outer), "FUR", f"Ear_{side}")
        finalize(loft(f"{PID}_EarInner_{side}", inner), "SKIN", f"Ear_{side}")
        ear_meta[side] = (list(base), list(M @ Vector((0, 0, 0.42))))

    # ---------------- ICE TIARA (silver band + 5 crystals)
    top, tn = hit(b_head, (0, -1.02, 3), (0, 0, -1))
    band_c = top - Vector((0, 0, 0.018))
    band_r = 0.15
    band_pts = [band_c + Vector((band_r * math.cos(2 * math.pi * k / 28), band_r * math.sin(2 * math.pi * k / 28), 0)) for k in range(28)]
    finalize(loft(f"{PID}_TiaraBand", tube_rings(band_pts, 0.028, n=10, closed=True), closed=True), "SILVER", "Crown")
    for i, (ang, h, r) in enumerate(((-90, 0.34, 0.048), (-55, 0.24, 0.040), (-125, 0.24, 0.040), (-20, 0.15, 0.032), (-160, 0.15, 0.032))):
        a = math.radians(ang)
        p = band_c + Vector((band_r * math.cos(a), band_r * math.sin(a), 0.0))
        d = Vector((math.cos(a) * 0.22, math.sin(a) * 0.22, 1.0))
        finalize(crystal(f"{PID}_TiaraCrystal_{i}", p, d, h, r, spin=0.3), "ICE", "Crown", smooth=False)
    finalize(ellipsoid(f"{PID}_TiaraGem", band_c + Vector((0, -band_r - 0.022, 0.0)), (0.035, 0.022, 0.035), seg=12, rings=8), "GOLD", "Crown")
    crown_meta = (list(band_c), list(band_c + Vector((0, 0, 0.3))))

    # ---------------- FLOATING SNOWFLAKE HALO
    H = Vector((0, -1.0, 2.36))
    hq = Euler((math.radians(-18), 0, 0), "XYZ").to_matrix()
    hn = hq @ Vector((0, 0, 1))
    halo_pts = [H + hq @ Vector((0.30 * math.cos(2 * math.pi * k / 36), 0.30 * math.sin(2 * math.pi * k / 36), 0)) for k in range(36)]
    finalize(loft(f"{PID}_HaloRing", tube_rings(halo_pts, 0.022, n=8, closed=True), closed=True), "ICE", "Halo")
    for k in range(6):
        a = 2 * math.pi * k / 6 + math.pi / 6
        p = H + hq @ Vector((0.27 * math.cos(a), 0.27 * math.sin(a), 0))
        d = hq @ Vector((math.cos(a), math.sin(a), 0))
        finalize(crystal(f"{PID}_HaloSpike_{k}", p, d, 0.13, 0.024, sides=4, under=0.25), "ICE", "Halo", smooth=False)
    halo_meta = (list(H), list(H + hn * 0.25))

    # ---------------- STRIPED KNIT SCARF (ring conforms to neck)
    sc_c = Vector((0, -0.60, 1.08))
    sq = Euler((math.radians(-24), 0, 0), "XYZ").to_matrix()   # top leans back behind the head
    s_axis_u, s_axis_v, s_norm = sq @ Vector((1, 0, 0)), sq @ Vector((0, 0, 1)), sq @ Vector((0, -1, 0))
    ring_pts, NS = [], 48
    for k in range(NS):
        a = 2 * math.pi * k / NS
        d = (s_axis_u * math.cos(a) + s_axis_v * math.sin(a)).normalized()
        dists = []
        for bv in (b_head, b_body):
            loc, nor, idx, dist = bv.ray_cast(sc_c, d)
            if loc is not None:
                dists.append(dist)
        ring_pts.append(sc_c + d * (max(dists) + 0.022))
    scarf_rings = tube_rings(ring_pts, 0.052, n=12, closed=True, axis_fn=lambda i, t: s_norm, aspect=2.1)
    finalize(loft(f"{PID}_Scarf", scarf_rings, closed=True, seg_of_ring=lambda i: (i // 3) % 2),
             "RED", "Scarf", tile_by_seg=lambda v: "RED" if v == 0 else "FUR", white=True)
    # knot at front-right-low, ribbon tail hanging over the chest
    kdir = (s_axis_u * 0.55 - s_axis_v * 0.83).normalized()
    knot = max(ring_pts, key=lambda p: (p - sc_c).normalized().dot(kdir)) + s_norm * 0.06
    finalize(ellipsoid(f"{PID}_ScarfKnot", knot, (0.10, 0.075, 0.085), seg=16, rings=10), "RED", "Scarf")
    tail_pts = []
    for i, (dx, dz) in enumerate(((0.0, 0.0), (0.03, -0.12), (0.055, -0.24), (0.07, -0.36), (0.08, -0.46))):
        x, z = knot.x + dx, knot.z + dz
        y = knot.y - 0.02 * i
        try:
            loc, nor = hit(b_body, (x, -3, z), (0, 1, 0))
            y = min(y, loc.y - 0.07)
        except RuntimeError:
            pass
        tail_pts.append(Vector((x, y, z)))
    tail_rings = tube_rings(tail_pts, [0.055, 0.060, 0.065, 0.068, 0.070], n=10,
                            axis_fn=lambda i, t: Vector((1, 0, 0)), aspect=1.6)
    for r in tail_rings:  # flatten into a ribbon (thin along Y)
        cc = sum(r, Vector()) / len(r)
        for p in r:
            p.y = cc.y + (p.y - cc.y) * 0.35
    finalize(loft(f"{PID}_ScarfTail", tail_rings, seg_of_ring=lambda i: i % 2),
             "RED", "ScarfTail", tile_by_seg=lambda v: "RED" if v == 0 else "FUR", white=True)
    end = tail_pts[-1] + Vector((0, 0, -0.06))
    finalize(ellipsoid(f"{PID}_ScarfPompom", end, (0.065, 0.055, 0.065), seg=14, rings=8), "FUR", "ScarfTail", white=True)

    # ---------------- FROST SNOWFLAKE EMBLEMS ON BOTH FLANKS
    for side, s in (("L", -1), ("R", 1)):
        loc, nor = hit(b_body, (s * 3, 0.12, 1.04), (-s, 0, 0))
        up = (Vector((0, 0, 1)) - nor * nor.z).normalized()
        fw = nor.cross(up).normalized()
        cen = loc - nor * 0.010
        for k in range(6):
            a = 2 * math.pi * k / 6
            d = up * math.cos(a) + fw * math.sin(a)
            finalize(crystal(f"{PID}_Snowflake_{side}{k}", cen, d, 0.17, 0.026, sides=4, tip=0.30, under=0.05), "ICE", "BodyCore", smooth=False)
    bell = knot + Vector((-0.02, -0.07, -0.10))
    finalize(ellipsoid(f"{PID}_Bell", bell, (0.062, 0.058, 0.066), seg=16, rings=10), "GOLD", "Scarf")
    finalize(ellipsoid(f"{PID}_BellSlit", bell + Vector((0, -0.052, -0.022)), (0.034, 0.012, 0.010), seg=10, rings=6), "DARK", "Scarf")
    scarf_meta = (list(sc_c), list(sc_c + Vector((0, -0.2, 0))))
    scarf_tail_meta = (list(knot), list(tail_pts[-1]))

    # ---------------- LEGS (chubby fur legs, silver cuffs, crystal hooves)
    legs = {"FL": (-0.40, -0.52), "FR": (0.40, -0.52), "BL": (-0.42, 0.60), "BR": (0.42, 0.60)}
    for tag, (lx, ly) in legs.items():
        prof = [(0.92, 0.18), (0.60, 0.178), (0.44, 0.165), (0.30, 0.152), (0.21, 0.146), (0.17, 0.138)]
        rings = [ring_xy((lx, ly, z), r, r, 16) for z, r in prof]
        def lw(co, tag=tag):
            w = smoothstep(0.36, 0.50, co.z)
            return {f"LegUpper_{tag}": w, f"LegLower_{tag}": 1 - w}
        finalize(loft(f"{PID}_Leg_{tag}", rings), "FUR", None, weights=lw)
        cuff = [Vector((lx + 0.155 * math.cos(2 * math.pi * k / 20), ly + 0.155 * math.sin(2 * math.pi * k / 20), 0.20)) for k in range(20)]
        finalize(loft(f"{PID}_Cuff_{tag}", tube_rings(cuff, 0.026, n=8, closed=True), closed=True), "SILVER", f"LegLower_{tag}")
        hoof = [ring_xy((lx, ly, 0.19), 0.13, 0.13, 8), ring_xy((lx, ly, 0.12), 0.152, 0.152, 8),
                ring_xy((lx, ly, 0.025), 0.158, 0.158, 8), ring_xy((lx, ly, 0.0), 0.14, 0.14, 8)]
        finalize(loft(f"{PID}_Hoof_{tag}", hoof), "ICE", f"Hoof_{tag}", smooth=False)

    # ---------------- AURORA SPINE CRYSTALS
    spine = [(0.0, -0.42, 0.30, 0.070), (0.0, -0.12, 0.42, 0.085), (0.0, 0.20, 0.36, 0.080),
             (0.0, 0.48, 0.27, 0.065), (0.0, 0.74, 0.18, 0.050),
             (-0.17, -0.25, 0.17, 0.045), (0.17, -0.25, 0.17, 0.045), (-0.17, 0.32, 0.15, 0.042), (0.17, 0.32, 0.15, 0.042)]
    for i, (x, y, h, r) in enumerate(spine):
        loc, nor = hit(b_body, (x, y, 3), (0, 0, -1))
        d = (nor * 0.7 + Vector((x * 1.2, 0.45, 0.55))).normalized()
        finalize(crystal(f"{PID}_SpineCrystal_{i}", loc - nor * 0.05, d, h, r, spin=0.4 * i), "AURORA", "BackCrystals", smooth=False)

    # ---------------- CURLY AURORA TAIL
    rloc, _ = hit(b_body, (0, 3, 1.12), (0, -1, 0))
    P0 = rloc - Vector((0, 0.06, 0))
    S = rloc + Vector((0, 0.07, 0.02))
    C = S + Vector((0.0, 0.04, 0.12))
    r0 = (S - C).length
    th0 = math.atan2(S.z - C.z, S.y - C.y)
    tail = [P0]
    NT = 18
    for i in range(NT):
        t = i / (NT - 1)
        th = th0 + 2 * math.pi * 1.4 * t
        rad = r0 * (1 - 0.55 * t)
        tail.append(C + Vector((0.07 * t, rad * math.cos(th), rad * math.sin(th))))
    tr = [0.060] + [0.058 - 0.036 * (i / (NT - 1)) for i in range(NT)]
    t_rings = tube_rings(tail, tr, n=10)
    t_rings.append([sum(t_rings[-1], Vector()) / 10 + (tail[-1] - tail[-2]).normalized() * 0.02 + (p - sum(t_rings[-1], Vector()) / 10) * 0.3 for p in t_rings[-1]])
    split = tail[6]
    def tw(co):
        w = smoothstep(0.0, 0.08, (co - P0).length - (split - P0).length + 0.04)
        return {"Tail1": 1 - w, "Tail2": w}
    finalize(loft(f"{PID}_Tail", t_rings), "AURORA", None, weights=tw)

    # body + head go last so their UV cells are allocated deterministically
    finalize(body, "FUR", "BodyCore")
    finalize(head, "FUR", "Head")

    # ============================================================== RIG
    arm = bpy.data.armatures.new(f"{PID}_Rig")
    rig = bpy.data.objects.new(f"{PID}_Rig", arm)
    root.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    with bpy.context.temp_override(object=rig, active_object=rig, selected_objects=[rig]):
        bpy.ops.object.mode_set(mode="EDIT")
        eb = arm.edit_bones

        def add(name, h, t, parent=None, deform=True):
            b = eb.new(name)
            b.head, b.tail = Vector(h), Vector(t)
            b.use_deform = deform
            if parent:
                b.parent = eb[parent]
            return b
        add("Root", (0, 0, 0), (0, -0.5, 0), None, deform=False)
        add("BodyCore", (0, 0.30, 1.00), (0, -0.40, 1.02), "Root")
        add("Head", (0, -0.85, 1.22), (0, -1.25, 1.30), "BodyCore")
        add("Snout", (0, ys + 0.05, 1.20), (0, snout_front, 1.20), "Head")
        for side in ("L", "R"):
            add(f"Ear_{side}", *ear_meta[side], "Head")
        add("Crown", *crown_meta, "Head")
        add("Halo", *halo_meta, "Head")
        add("Scarf", *scarf_meta, "BodyCore")
        add("ScarfTail", *scarf_tail_meta, "Scarf")
        add("BackCrystals", (0, 0.10, 1.45), (0, 0.10, 1.75), "BodyCore")
        add("Tail1", P0, split, "BodyCore")
        add("Tail2", split, tail[-1], "Tail1")
        for tag, (lx, ly) in legs.items():
            add(f"LegUpper_{tag}", (lx, ly, 0.85), (lx, ly, 0.42), "BodyCore")
            add(f"LegLower_{tag}", (lx, ly, 0.42), (lx, ly, 0.16), f"LegUpper_{tag}")
            add(f"Hoof_{tag}", (lx, ly, 0.16), (lx, ly - 0.15, 0.02), f"LegLower_{tag}")
        bpy.ops.object.mode_set(mode="OBJECT")
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"

    def join(objs, name):
        targ = objs[0]
        with bpy.context.temp_override(object=targ, active_object=targ, selected_objects=objs, selected_editable_objects=objs):
            bpy.ops.object.join()
        targ.name = name
        targ.data.name = name
        targ.parent = rig
        m = targ.modifiers.new("Armature", "ARMATURE")
        m.object = rig
        return targ

    head_parts = [o for o in COL_MESH.objects if o.get("group") == "Head"]
    body_parts = [o for o in COL_MESH.objects if o.get("group") != "Head"]
    m_head = join(head_parts, f"{PID}_HeadAssembly")
    m_body = join(body_parts, f"{PID}_Body")

    bpy.context.view_layer.update()
    allz = [(m.matrix_world @ v.co).z for m in (m_head, m_body) for v in m.data.vertices]
    bpy.ops.file.pack_all()
    out = os.path.join(PROJ, f"{NAME}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out)
    dims = {}
    for m in (m_head, m_body):
        dims[m.name] = {"tris": len(m.data.polygons), "verts": len(m.data.vertices), "dims": [round(d, 3) for d in m.dimensions]}
    return {"ok": True, "blend": out, "bones": len(arm.bones), "meshes": dims,
            "z_range": [round(min(allz), 4), round(max(allz), 4)]}


if __name__ == "__main__":
    print("@@JSON@@" + json.dumps(run()))
