"""Build stylized 3D Normal Pig mesh, UVs, lookdev material, and hidden reference planes in Blender 5.3.

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_normal_pig.py
  blender -b --factory-startup --python-exit-code 1 -P build_normal_pig.py -- --render-check out.png
"""
import argparse
import heapq
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

REPO_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
REF_DIR = os.path.join(REPO_ROOT, "assets", "pigs", "references", "NormalPig")
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", "NormalPig")
OUT_BLEND = os.path.join(OUT_DIR, "NormalPig_Mesh.blend")


def srgb_to_linear(hex_str):
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def c(v):
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return (c(r), c(g), c(b), 1.0)


def ctx_override(ob):
    return bpy.context.temp_override(
        object=ob,
        active_object=ob,
        selected_objects=[ob],
        selected_editable_objects=[ob],
    )


def apply_all_modifiers(ob):
    for name in [m.name for m in ob.modifiers]:
        with ctx_override(ob):
            bpy.ops.object.modifier_apply(modifier=name)


def make_mesh_object(name, bm, collection):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    return ob


def clear_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)
    for img in list(bpy.data.images):
        bpy.data.images.remove(img, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)


def cap_even_ring_quads(bm, ring, spine_fn, mat_idx=0, flip=False):
    """Watertight 100%-quad cap for ANY even ring of length m >= 6 (0 boundary edges, 0 tris, 0 n-gons).

    Uses (half - 1) spine vertices so every boundary edge is covered once and every interior edge twice.
    """
    m = len(ring)
    assert m >= 6 and m % 2 == 0, f"Ring must be even >= 6, got {m}"
    half = m // 2
    spine = [bm.verts.new(spine_fn(k, ring[k].co, ring[m - k].co)) for k in range(1, half)]
    quads = [(ring[m - 1], ring[0], ring[1], spine[0])]
    for k in range(len(spine) - 1):
        quads.append((ring[k + 1], ring[k + 2], spine[k + 1], spine[k]))
        quads.append((spine[k], spine[k + 1], ring[m - k - 2], ring[m - k - 1]))
    quads.append((ring[half - 1], ring[half], ring[half + 1], spine[-1]))
    for q in quads:
        f = bm.faces.new(tuple(reversed(q)) if flip else q)
        f.material_index = mat_idx


def build_body_legs_head(collection):
    """Build seamless plump torso + smooth chest bridge + 4 chubby legs + oversized pear-cheek head + cute smile crease."""
    # --- Stage A: Plump Torso + Smooth Chest Bridge + 4 Seamlessly Blended Chubby Legs ---
    bm_torso = bmesh.new()

    bmesh.ops.create_uvsphere(bm_torso, u_segments=56, v_segments=36, radius=1.0)
    for v in bm_torso.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        rear_full = 1.0 + 0.055 * y
        z_mod = -((-z) ** 0.87) if z < 0.0 else z
        back_arch = 0.024 * max(0.0, 1.0 - (y * 1.1) ** 2) * max(0.0, z)
        px = x * 0.330 * rear_full
        py = 0.118 + y * 0.362
        pz = 0.456 + z_mod * 0.312 + back_arch
        v.co = Vector((px, py, pz))

    # Plump rounded chest/brisket transition volume tucked under the chin/neck so the
    # front shoulders and upper front legs emerge organically from a round chest (zero flat ledge!).
    bm_chest = bmesh.new()
    bmesh.ops.create_uvsphere(bm_chest, u_segments=40, v_segments=28, radius=1.0)
    for v in bm_chest.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        px = x * 0.258
        py = -0.052 + y * 0.188
        pz = 0.415 + z * 0.212
        v.co = Vector((px, py, pz))
    bmesh.ops.recalc_face_normals(bm_chest, faces=bm_chest.faces[:])
    me_chest = bpy.data.meshes.new("_tmp_chest")
    bm_chest.to_mesh(me_chest)
    bm_chest.free()
    bm_torso.from_mesh(me_chest)
    bpy.data.meshes.remove(me_chest)

    leg_specs = [
        # (lx, ly, is_front)
        (+0.140, -0.125, True),   # FL
        (-0.140, -0.125, True),   # FR
        (+0.140, +0.295, False),  # BL
        (-0.140, +0.295, False),  # BR
    ]
    for lx, ly, is_front in leg_specs:
        bm_leg = bmesh.new()
        rings, segs = 22, 28
        z_bot = 0.036  # sits safely mid-interior of hoof (0.000..0.085) -> zero coplanar faces!
        z_top = 0.415
        ring_verts = []
        for ri in range(rings + 1):
            t = ri / rings
            z = z_bot + t * (z_top - z_bot)
            if is_front:
                # Chubby tapered front leg whose top curves gently INWARD & BACK into the chest/torso
                # and rounds off inside the torso volume so NO flat cap or shoulder shelf ever protrudes!
                if t < 0.14:
                    r = 0.057 + 0.015 * (t / 0.14)
                elif t < 0.72:
                    tt = (t - 0.14) / 0.58
                    # Smooth chubby swell from ankle (0.072) to upper shoulder (0.098)
                    r = 0.072 + 0.026 * math.sin(0.5 * math.pi * tt)
                else:
                    # Smooth rounded dome tucked deep inside chest/torso (t: 0.72 -> 1.0)
                    td = (t - 0.72) / 0.28
                    r = 0.098 * math.sqrt(max(0.02, 1.0 - 0.94 * (td ** 2)))
                u_in = max(0.0, (t - 0.35) / 0.65)
                x_shift = -math.copysign(0.036 * (u_in ** 1.6), lx)   # curves INWARD into chest!
                y_shift = +0.068 * (u_in ** 1.5)                      # curves BACK into torso!
                rx_mul, ry_mul = 0.96, 1.02
            else:
                # Plump rounded back leg tucked smoothly inside the wide rump
                if t < 0.14:
                    r = 0.057 + 0.015 * (t / 0.14)
                elif t < 0.78:
                    tt = (t - 0.14) / 0.64
                    r = 0.072 + 0.044 * (tt ** 1.15)
                else:
                    td = (t - 0.78) / 0.22
                    r = 0.116 * math.sqrt(max(0.02, 1.0 - 0.92 * (td ** 2)))
                u_in = max(0.0, (t - 0.45) / 0.55)
                x_shift = +math.copysign(0.010 * (t ** 1.4) - 0.022 * (u_in ** 2), lx)
                y_shift = -0.028 * (u_in ** 1.6)
                rx_mul, ry_mul = 0.96, 1.04

            rv = []
            for si in range(segs):
                ang = 2.0 * math.pi * si / segs
                rv.append(bm_leg.verts.new((
                    lx + x_shift + math.cos(ang) * r * rx_mul,
                    ly + y_shift + math.sin(ang) * r * ry_mul,
                    z,
                )))
            ring_verts.append(rv)
        for ri in range(rings):
            for si in range(segs):
                sn = (si + 1) % segs
                bm_leg.faces.new((
                    ring_verts[ri][si], ring_verts[ri][sn],
                    ring_verts[ri + 1][sn], ring_verts[ri + 1][si],
                ))
        bm_leg.faces.new(list(reversed(ring_verts[0])))
        bm_leg.faces.new(ring_verts[-1])
        bmesh.ops.recalc_face_normals(bm_leg, faces=bm_leg.faces[:])
        me_tmp = bpy.data.meshes.new("_tmp_leg")
        bm_leg.to_mesh(me_tmp)
        bm_leg.free()
        bm_torso.from_mesh(me_tmp)
        bpy.data.meshes.remove(me_tmp)

    ob_torso = make_mesh_object("_TorsoLegs_High", bm_torso, collection)
    ob_torso.data.remesh_voxel_size = 0.0065
    with ctx_override(ob_torso):
        bpy.ops.object.voxel_remesh()
    sm = ob_torso.modifiers.new("Smooth", "SMOOTH")
    sm.factor = 0.5
    sm.iterations = 28
    apply_all_modifiers(ob_torso)

    # --- Stage B: Oversized Chubby Pear-Cheek Head with Cute Smile Crease ---
    bm_head = bmesh.new()
    bmesh.ops.create_uvsphere(bm_head, u_segments=64, v_segments=48, radius=1.0)
    for v in bm_head.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        cheek_bulge = 1.0 + 0.088 * math.exp(-((z + 0.18) / 0.45) ** 2) - 0.125 * max(0.0, z) ** 1.6
        front_cheek = 1.0 + 0.038 * max(0.0, -y) * math.exp(-((z + 0.15) / 0.42) ** 2)
        rx = 0.314 * cheek_bulge * front_cheek
        ry = 0.276 * (1.0 - 0.05 * max(0.0, z) ** 1.4)
        rz = 0.300
        z_pos = 0.642 + z * rz
        if z < -0.5:
            z_pos += 0.015 * ((-z - 0.5) / 0.5) ** 2
        px = x * rx
        py = -0.278 + y * ry
        pz = z_pos

        # Carve cute subtle smiling mouth crease directly under the snout!
        if py < -0.38 and 0.42 < pz < 0.53 and abs(px) < 0.105:
            t_x = px / 0.056
            if abs(t_x) <= 1.40:
                z_curve = 0.470 + 0.018 * (t_x ** 2)
                dz = pz - z_curve
                along = math.exp(-(max(0.0, abs(t_x) - 0.76) / 0.28) ** 2)
                across = math.exp(-((dz) / 0.0095) ** 2)
                py += 0.024 * along * across
                # Subtle chubby lower lip pillow right beneath the smile
                lip = math.exp(-((dz + 0.017) / 0.014) ** 2) * along
                py -= 0.009 * lip

        v.co = Vector((px, py, pz))

    bmesh.ops.recalc_face_normals(bm_head, faces=bm_head.faces[:])
    ob_head = make_mesh_object("_Head_High", bm_head, collection)

    # --- Stage C: Union Torso+Legs with Head -> Voxel Remesh -> Smile-Safe Shoulder/Neck Smooth -> Quadriflow ---
    bm_comb = bmesh.new()
    bm_comb.from_mesh(ob_torso.data)
    bm_comb.from_mesh(ob_head.data)
    ob_high = make_mesh_object("_BodyHead_High", bm_comb, collection)
    bpy.data.objects.remove(ob_torso, do_unlink=True)
    bpy.data.objects.remove(ob_head, do_unlink=True)

    ob_high.data.remesh_voxel_size = 0.0062
    with ctx_override(ob_high):
        bpy.ops.object.voxel_remesh()
    sm2 = ob_high.modifiers.new("SmoothGlobal", "SMOOTH")
    sm2.factor = 0.5
    sm2.iterations = 4
    apply_all_modifiers(ob_high)

    def _add_body_smooth_mask(obj):
        """Vertex group weighting legs, armpits, chest & neck junction = 1.0 while protecting the smile crease."""
        vg = obj.vertex_groups.new(name="_SmoothBodyMask")
        for v in obj.data.vertices:
            x, y, z = v.co.x, v.co.y, v.co.z
            # Protect the carved smile & front face (y < -0.34 and z > 0.40)
            if y < -0.32 and z > 0.39 and abs(x) < 0.16:
                continue
            # Full smooth on legs, belly, chest, shoulders, and neck-to-torso collar
            w_leg_chest = max(0.0, min(1.0, (0.50 - z) / 0.12))
            # Also gently blend the chin/throat/neck collar behind y > -0.34
            w_neck = max(0.0, min(1.0, (y + 0.34) / 0.12)) * max(0.0, min(1.0, (0.64 - z) / 0.14))
            w = max(w_leg_chest, 0.75 * w_neck)
            if w > 0.01:
                vg.add([v.index], w, "REPLACE")
        return vg

    _add_body_smooth_mask(ob_high)
    sm_neck = ob_high.modifiers.new("SmoothShoulderNeck", "SMOOTH")
    sm_neck.factor = 0.5
    sm_neck.iterations = 18
    sm_neck.vertex_group = "_SmoothBodyMask"
    apply_all_modifiers(ob_high)
    ob_high.vertex_groups.clear()

    ob_low = ob_high.copy()
    ob_low.data = ob_high.data.copy()
    ob_low.name = "_BodyHead_Low"
    collection.objects.link(ob_low)

    with ctx_override(ob_low):
        res = bpy.ops.object.quadriflow_remesh(
            mode="FACES",
            target_faces=2800,
            use_mesh_symmetry=True,
            use_preserve_sharp=False,
            use_preserve_boundary=False,
            smooth_normals=True,
            seed=0,
        )
    if res != {"FINISHED"}:
        raise RuntimeError(f"Quadriflow failed on BodyHead: {res}")

    sw = ob_low.modifiers.new("Shrinkwrap", "SHRINKWRAP")
    sw.target = ob_high
    sw.wrap_method = "NEAREST_SURFACEPOINT"
    sw.wrap_mode = "ON_SURFACE"
    apply_all_modifiers(ob_low)

    # Relax Quadriflow poles/creases on legs & shoulders while keeping crisp smile & plump volume!
    _add_body_smooth_mask(ob_low)
    sm3 = ob_low.modifiers.new("SmoothFinal", "SMOOTH")
    sm3.factor = 0.25
    sm3.iterations = 1
    apply_all_modifiers(ob_low)

    cs = ob_low.modifiers.new("CorrectiveSmoothLegs", "CORRECTIVE_SMOOTH")
    cs.smooth_type = "LENGTH_WEIGHTED"
    cs.factor = 0.55
    cs.iterations = 6
    cs.use_only_smooth = True
    cs.vertex_group = "_SmoothBodyMask"
    apply_all_modifiers(ob_low)
    ob_low.vertex_groups.clear()

    me_hi = ob_high.data
    bpy.data.objects.remove(ob_high, do_unlink=True)
    bpy.data.meshes.remove(me_hi, do_unlink=True)

    bm = bmesh.new()
    bm.from_mesh(ob_low.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me_lo = ob_low.data
    bpy.data.objects.remove(ob_low, do_unlink=True)
    bpy.data.meshes.remove(me_lo, do_unlink=True)
    return bm


def build_snout_bm(collection):
    """Build crisp rounded oval snout with 2 recessed vertical oval nostrils (all quads, lean ~2.1k tris)."""
    bm = bmesh.new()
    srx, srz = 0.123, 0.086
    nx_c, nz_c = 0.044, 0.002
    nrx, nrz = 0.0155, 0.0385

    nx_g, nz_g = 12, 8  # ix=6 is X=0, iz=4 is Z=0

    def map_grid_to_stadium(u, v, scale=1.0):
        sx = u * math.sqrt(max(0.0, 1.0 - 0.5 * v * v))
        sz = v * math.sqrt(max(0.0, 1.0 - 0.5 * u * u))
        r = math.hypot(sx, sz)
        if r > 1e-6:
            ca, sa = sx / r, sz / r
            p = 2.6
            rn = (abs(ca) ** p + abs(sa) ** p) ** (-1.0 / p)
            sx = sx * (0.45 + 0.55 * rn)
            sz = sz * (0.45 + 0.55 * rn)
        return sx * srx * scale, sz * srz * scale

    grid = [[None] * (nz_g + 1) for _ in range(nx_g + 1)]
    for ix in range(nx_g + 1):
        u = -1.0 + 2.0 * ix / nx_g
        for iz in range(nz_g + 1):
            v = -1.0 + 2.0 * iz / nz_g
            px, pz = map_grid_to_stadium(u, v, scale=0.88)
            dome = 0.008 * ((px / srx) ** 2 + (pz / srz) ** 2)
            grid[ix][iz] = bm.verts.new((px, -0.002 + dome, pz))

    # Symmetric 2x4 quad nostril windows:
    # Right: ix in {7, 8} (verts 7..9), iz in {2, 3, 4, 5} (verts 2..6) -> 12-vert perimeter!
    # Left:  ix in {3, 4} (verts 3..5), iz in {2, 3, 4, 5} (verts 2..6) -> 12-vert perimeter!
    right_quads = {(ix, iz) for ix in (7, 8) for iz in (2, 3, 4, 5)}
    left_quads = {(ix, iz) for ix in (3, 4) for iz in (2, 3, 4, 5)}
    hole_quads = right_quads | left_quads

    for ix in range(nx_g):
        for iz in range(nz_g):
            if (ix, iz) in hole_quads:
                continue
            f = bm.faces.new((
                grid[ix][iz], grid[ix + 1][iz],
                grid[ix + 1][iz + 1], grid[ix][iz + 1],
            ))
            f.material_index = 1

    for ix in (4, 8):
        for iz in (3, 4, 5):
            bm.verts.remove(grid[ix][iz])

    def build_nostril_recess(sign, ix0, ix1, iz0, iz1):
        perim = [
            grid[ix0][iz0], grid[ix0 + 1][iz0], grid[ix1][iz0],
            grid[ix1][iz0 + 1], grid[ix1][iz0 + 2], grid[ix1][iz0 + 3], grid[ix1][iz1],
            grid[ix0 + 1][iz1], grid[ix0][iz1],
            grid[ix0][iz1 - 1], grid[ix0][iz1 - 2], grid[ix0][iz1 - 3],
        ]
        cx, cz = sign * nx_c, nz_c
        n_p = len(perim)
        angs = [math.atan2((v.co.z - cz) / nrz, (v.co.x - cx) / nrx) for v in perim]

        def oval_co(ang, scale, y_val):
            ca, sa = math.cos(ang), math.sin(ang)
            p = 2.2
            rn = (abs(ca) ** p + abs(sa) ** p) ** (-1.0 / p)
            px = cx + ca * rn * nrx * scale
            pz = cz + sa * rn * nrz * scale
            dome = 0.008 * ((px / srx) ** 2 + (pz / srz) ** 2)
            return Vector((px, y_val + dome, pz))

        for v, ang in zip(perim, angs):
            v.co = oval_co(ang, 1.24, -0.002)

        recess_specs = [
            (1.02, +0.002, False),
            (0.94, +0.013, True),
            (0.76, +0.025, True),
        ]
        prev_r = perim
        for sc, yv, is_dark in recess_specs:
            cur_r = [bm.verts.new(oval_co(a, sc, yv)) for a in angs]
            for i in range(n_p):
                j = (i + 1) % n_p
                f = bm.faces.new((prev_r[i], prev_r[j], cur_r[j], cur_r[i]))
                f.material_index = 2 if is_dark else 1
            prev_r = cur_r

        # Watertight 8-quad cap for 12-vert nostril floor
        spine = []
        for l_i, r_i in ((11, 3), (10, 4), (9, 5)):
            co = 0.5 * (prev_r[l_i].co + prev_r[r_i].co)
            co.y += 0.002
            spine.append(bm.verts.new(co))
        for q in [
            (prev_r[0], prev_r[1], spine[0], prev_r[11]),
            (prev_r[1], prev_r[2], prev_r[3], spine[0]),
            (prev_r[11], spine[0], spine[1], prev_r[10]),
            (spine[0], prev_r[3], prev_r[4], spine[1]),
            (prev_r[10], spine[1], spine[2], prev_r[9]),
            (spine[1], prev_r[4], prev_r[5], spine[2]),
            (prev_r[9], spine[2], prev_r[7], prev_r[8]),
            (spine[2], prev_r[5], prev_r[6], prev_r[7]),
        ]:
            f = bm.faces.new(q)
            f.material_index = 2

    build_nostril_recess(+1.0, 7, 9, 2, 6)
    build_nostril_recess(-1.0, 3, 5, 2, 6)

    # Outer perimeter of 12x8 grid (40 verts)
    outer_uv, outer_verts = [], []
    for ix in range(nx_g):
        outer_uv.append((-1.0 + 2.0 * ix / nx_g, -1.0))
        outer_verts.append(grid[ix][0])
    for iz in range(nz_g):
        outer_uv.append((1.0, -1.0 + 2.0 * iz / nz_g))
        outer_verts.append(grid[nx_g][iz])
    for ix in range(nx_g, 0, -1):
        outer_uv.append((-1.0 + 2.0 * ix / nx_g, 1.0))
        outer_verts.append(grid[ix][nz_g])
    for iz in range(nz_g, 0, -1):
        outer_uv.append((-1.0, -1.0 + 2.0 * iz / nz_g))
        outer_verts.append(grid[0][iz])

    ext_specs = [
        (0.97, 0.018),
        (1.00, 0.048),
        (0.86, 0.108),
    ]
    prev_ring = outer_verts
    n_out = len(outer_verts)
    for sc, yv in ext_specs:
        new_ring = []
        for u, v in outer_uv:
            px, pz = map_grid_to_stadium(u, v, scale=sc)
            new_ring.append(bm.verts.new((px, yv, pz)))
        for i in range(n_out):
            j = (i + 1) % n_out
            f = bm.faces.new((prev_ring[i], prev_ring[j], new_ring[j], new_ring[i]))
            f.material_index = 1
        prev_ring = new_ring

    # Watertight 12x8 rear cap embedded cleanly inside face
    rear_grid = [[None] * (nz_g + 1) for _ in range(nx_g + 1)]
    idx = 0
    for ix in range(nx_g):
        rear_grid[ix][0] = prev_ring[idx]; idx += 1
    for iz in range(nz_g):
        rear_grid[nx_g][iz] = prev_ring[idx]; idx += 1
    for ix in range(nx_g, 0, -1):
        rear_grid[ix][nz_g] = prev_ring[idx]; idx += 1
    for iz in range(nz_g, 0, -1):
        rear_grid[0][iz] = prev_ring[idx]; idx += 1
    for ix in range(1, nx_g):
        u = -1.0 + 2.0 * ix / nx_g
        for iz in range(1, nz_g):
            v = -1.0 + 2.0 * iz / nz_g
            px, pz = map_grid_to_stadium(u, v, scale=0.84)
            rear_grid[ix][iz] = bm.verts.new((px, 0.118, pz))
    for ix in range(nx_g):
        for iz in range(nz_g):
            f = bm.faces.new((
                rear_grid[ix][iz], rear_grid[ix][iz + 1],
                rear_grid[ix + 1][iz + 1], rear_grid[ix + 1][iz],
            ))
            f.material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    # Position snout at Z=0.588 so cute smile has clean generous space right underneath!
    for v in bm.verts:
        v.co += Vector((0.0, -0.619, 0.588))

    ob_snout = make_mesh_object("_Snout_Tmp", bm, collection)
    sub = ob_snout.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    apply_all_modifiers(ob_snout)

    bm_out = bmesh.new()
    bm_out.from_mesh(ob_snout.data)
    bmesh.ops.remove_doubles(bm_out, verts=bm_out.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(bm_out, faces=bm_out.faces[:])
    me_s = ob_snout.data
    bpy.data.objects.remove(ob_snout, do_unlink=True)
    bpy.data.meshes.remove(me_s, do_unlink=True)
    return bm_out


def build_ear_bm(collection, side=+1):
    """Build one plump, twist-free, softly folded triangular pig ear matching ALL 6 reference views.

    Constructed along a clean planar 2D bend curve in local ear space (zero frame twist -> guaranteed
    outward normals and plump rounded triangle silhouette!), then posed snugly onto the upper skull.
    """
    nu = 8
    nv = 5  # 10-vert cross-section -> SubD 1 -> ~720 tris per ear, 100% watertight quads!

    # Planar 2D spine in ear local (Y_e, Z_e) plane:
    # Rises smoothly from skull, crests at soft fold peak, then droops cleanly forward-downward
    # over the warm-pink cupped inner ear pocket!
    ctrl_yz = [
        (0.000, -0.025),
        (0.004,  0.105),
        (-0.025, 0.215),
        (-0.132, 0.178),
        (-0.178, 0.082),
    ]

    def eval_spine_2d(u):
        t, mt = u, 1.0 - u
        y = (
            ctrl_yz[0][0] * (mt ** 4)
            + ctrl_yz[1][0] * (4 * (mt ** 3) * t)
            + ctrl_yz[2][0] * (6 * (mt ** 2) * (t ** 2))
            + ctrl_yz[3][0] * (4 * mt * (t ** 3))
            + ctrl_yz[4][0] * (t ** 4)
        )
        z = (
            ctrl_yz[0][1] * (mt ** 4)
            + ctrl_yz[1][1] * (4 * (mt ** 3) * t)
            + ctrl_yz[2][1] * (6 * (mt ** 2) * (t ** 2))
            + ctrl_yz[3][1] * (4 * mt * (t ** 3))
            + ctrl_yz[4][1] * (t ** 4)
        )
        dy = (
            (ctrl_yz[1][0] - ctrl_yz[0][0]) * (4 * (mt ** 3))
            + (ctrl_yz[2][0] - ctrl_yz[1][0]) * (12 * (mt ** 2) * t)
            + (ctrl_yz[3][0] - ctrl_yz[2][0]) * (12 * mt * (t ** 2))
            + (ctrl_yz[4][0] - ctrl_yz[3][0]) * (4 * (t ** 3))
        )
        dz = (
            (ctrl_yz[1][1] - ctrl_yz[0][1]) * (4 * (mt ** 3))
            + (ctrl_yz[2][1] - ctrl_yz[1][1]) * (12 * (mt ** 2) * t)
            + (ctrl_yz[3][1] - ctrl_yz[2][1]) * (12 * mt * (t ** 2))
            + (ctrl_yz[4][1] - ctrl_yz[3][1]) * (4 * (t ** 3))
        )
        tang = Vector((0.0, dy, dz)).normalized()
        # Constant width axis along local +X -> ZERO TWIST EVER!
        b = Vector((1.0, 0.0, 0.0))
        # Outer/back-top normal = b x tang = (0, -tang.z, +tang.y)? Check at u=0: tang=(0,0,1) ->
        # outer/back should point +Y! tang.cross(b) = (0,0,1)x(1,0,0) = (0,1,0) = +Y!
        # At u=1: tang=(0,-0.7,-0.7) -> tang.cross(b) = (0, -0.7, +0.7) -> points UP & BACK (+Z)! PERFECT!
        n = tang.cross(b).normalized()

        # Soft triangular pig ear width: broad plump base (~0.115m) tapering smoothly to a cute rounded point (~0.015m)!
        w = 0.116 * ((1.0 - 0.88 * (u ** 1.35)) ** 0.72)
        w = max(w, 0.014)
        thick = 0.025 * (1.0 - 0.42 * u)
        return Vector((0.0, y, z)), b, n, tang, w, thick

    # Placement transform for Left (+X) ear: hugs upper-side head snugly, folding forward & slightly outward!
    ear_rot = Euler((math.radians(-4.0), math.radians(40.0), math.radians(+22.0)), "XYZ").to_matrix().to_4x4()
    ear_origin = Vector((0.186, -0.252, 0.790))

    def to_world(local_co):
        w_co = (ear_rot @ local_co) + ear_origin
        if side < 0:
            w_co.x = -w_co.x
        return w_co

    bm = bmesh.new()
    n_ring = 2 * nv
    rings = []
    for iu in range(nu + 1):
        u = (iu / nu) * 0.96
        p, b, n, _t, w, thick = eval_spine_2d(u)
        rv = []
        for iv in range(n_ring):
            ang = 2.0 * math.pi * iv / n_ring
            v_p = math.cos(ang)  # -1..+1 across width
            s_p = math.sin(ang)  # +1 outer/back, -1 inner/front cupped hollow
            # Gentle concave cup inside the ear fold so inner ear hollow looks lush and sculpted!
            cup = 0.024 * math.sin(math.pi * min(1.0, u * 1.05)) * (1.0 - v_p ** 2)
            if s_p >= 0:
                h = thick * (s_p ** 0.85) + cup
            else:
                h = -thick * ((-s_p) ** 0.85) + cup * 0.85
            co_local = p + b * (v_p * w) + n * h
            rv.append(bm.verts.new(to_world(co_local)))
        rings.append(rv)

    for iu in range(nu):
        u_mid = (iu + 0.5) / nu
        for iv in range(n_ring):
            jn = (iv + 1) % n_ring
            ang_mid = 2.0 * math.pi * (iv + 0.5) / n_ring
            quad = (rings[iu][iv], rings[iu][jn], rings[iu + 1][jn], rings[iu + 1][iv])
            if side < 0:
                quad = tuple(reversed(quad))
            f = bm.faces.new(quad)
            # Tag cupped inner/front surface for soft deeper rose-pink shading!
            if math.sin(ang_mid) < -0.10 and 0.05 < u_mid < 0.94:
                f.material_index = 5
            else:
                f.material_index = 0

    # Watertight 100%-quad dome caps on root & tip
    def cap_end(ring, u_val, push_sign):
        p, _, _, tang, _, _ = eval_spine_2d(u_val)
        p_out = to_world(p + tang * (push_sign * 0.015))
        p_in = to_world(p)
        out_dir = (p_out - p_in).normalized()
        cen = sum((v.co for v in ring), Vector()) / len(ring)
        inner = [bm.verts.new(cen.lerp(v.co, 0.55) + out_dir * 0.011) for v in ring]
        for iv in range(n_ring):
            jn = (iv + 1) % n_ring
            q = (ring[iv], ring[jn], inner[jn], inner[iv])
            bm.faces.new(tuple(reversed(q)) if side < 0 else q).material_index = 0
        cap_even_ring_quads(
            bm, inner,
            lambda _k, a, b_co: 0.5 * (a + b_co) + out_dir * 0.005,
            mat_idx=0, flip=(side < 0),
        )

    cap_end(rings[0], 0.0, -1.0)
    cap_end(rings[-1], 0.96, +1.0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob_ear = make_mesh_object("_Ear_Tmp", bm, collection)
    sub = ob_ear.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    apply_all_modifiers(ob_ear)

    bm_out = bmesh.new()
    bm_out.from_mesh(ob_ear.data)
    bmesh.ops.remove_doubles(bm_out, verts=bm_out.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(bm_out, faces=bm_out.faces[:])
    # Guarantee outward normals via signed volume check!
    bm_out.verts.ensure_lookup_table()
    vol = 0.0
    o_ref = bm_out.verts[0].co.copy()
    for f in bm_out.faces:
        vs = [v.co - o_ref for v in f.verts]
        for k in range(1, len(vs) - 1):
            vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6.0
    if vol < 0:
        bmesh.ops.reverse_faces(bm_out, faces=bm_out.faces[:])
    me_e = ob_ear.data
    bpy.data.objects.remove(ob_ear, do_unlink=True)
    bpy.data.meshes.remove(me_e, do_unlink=True)
    return bm_out


def build_hoof_bm(collection, center_xy):
    """Build one lean (~460 tris) watertight cloven brown hoof sitting cleanly at exact Z = 0.000."""
    cx, cy = center_xy
    bm = bmesh.new()
    segs = 14  # even, i=0 exact front (-Y) for crisp centered cloven groove!
    ring_specs = [
        (0.000, 0.062, 0.072, -0.006, 0.012),  # 0: flat sole perimeter
        (0.012, 0.076, 0.085, -0.008, 0.017),  # 1: rounded lower toe
        (0.058, 0.076, 0.082, -0.003, 0.011),  # 2: upper hoof wall
        (0.084, 0.064, 0.067,  0.000, 0.000),  # 3: rounded ankle cuff tucking into leg
    ]

    rings = []
    for z, rx, ry, y_sh, cleft in ring_specs:
        rv = []
        for i in range(segs):
            ang = -math.pi / 2.0 + 2.0 * math.pi * i / segs
            ca, sa = math.cos(ang), math.sin(ang)
            p = 2.2
            rn = (abs(ca) ** p + abs(sa) ** p) ** (-1.0 / p)
            lx = ca * rn * rx
            ly = sa * rn * ry + y_sh
            if sa < -0.35 and cleft > 0.0:
                groove = math.exp(-(ca / 0.25) ** 2) * max(0.0, (-sa - 0.35) / 0.65)
                ly += cleft * groove
                lobe = math.exp(-((abs(ca) - 0.44) / 0.26) ** 2) * max(0.0, (-sa - 0.25) / 0.75)
                ly -= 0.0045 * lobe
            rv.append(bm.verts.new((cx + lx, cy + ly, z)))
        rings.append(rv)

    for ri in range(len(rings) - 1):
        for i in range(segs):
            j = (i + 1) % segs
            f = bm.faces.new((rings[ri][i], rings[ri][j], rings[ri + 1][j], rings[ri + 1][i]))
            f.material_index = 4

    cap_even_ring_quads(bm, rings[0], lambda _k, a, b: Vector((0.5 * (a.x + b.x), 0.5 * (a.y + b.y), 0.000)), mat_idx=4, flip=True)
    cap_even_ring_quads(bm, rings[-1], lambda _k, a, b: Vector((0.5 * (a.x + b.x), 0.5 * (a.y + b.y), 0.092)), mat_idx=4, flip=False)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob_h = make_mesh_object("_Hoof_Tmp", bm, collection)
    sub = ob_h.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    apply_all_modifiers(ob_h)

    bm_out = bmesh.new()
    bm_out.from_mesh(ob_h.data)
    min_z = min(v.co.z for v in bm_out.verts)
    for v in bm_out.verts:
        if v.co.z < min_z + 0.002:
            v.co.z = 0.0
        else:
            v.co.z -= min_z
    bmesh.ops.remove_doubles(bm_out, verts=bm_out.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(bm_out, faces=bm_out.faces[:])
    me_h = ob_h.data
    bpy.data.objects.remove(ob_h, do_unlink=True)
    bpy.data.meshes.remove(me_h, do_unlink=True)
    return bm_out


def build_eye_bm(collection, body_bm, side=+1):
    """Build one big glossy espresso-brown eye raycast-seated directly onto the head surface!"""
    bvh = BVHTree.FromBMesh(body_bm)
    origin = Vector((side * 0.152, -1.0, 0.682))
    direction = Vector((0.0, 1.0, 0.0))
    hit_loc, hit_norm, _idx, _dist = bvh.ray_cast(origin, direction)
    if hit_loc is None:
        hit_loc = Vector((side * 0.152, -0.505, 0.682))
        hit_norm = Vector((side * 0.35, -0.92, 0.10)).normalized()
    else:
        hit_norm = hit_norm.normalized()

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    ob_e = make_mesh_object("_Eye_Tmp", bm, collection)
    sub = ob_e.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    apply_all_modifiers(ob_e)

    bm_out = bmesh.new()
    bm_out.from_mesh(ob_e.data)
    # Big adorable round glossy doll eyes matching Front & 3/4 reference!
    for v in bm_out.verts:
        n = v.co.normalized()
        v.co = Vector((n.x * 0.0435, n.y * 0.038, n.z * 0.0455))

    rot_q = hit_norm.to_track_quat("-Y", "Z")
    pos = hit_loc - hit_norm * 0.015
    rot_m = rot_q.to_matrix().to_4x4()
    for v in bm_out.verts:
        v.co = (rot_m @ v.co) + pos

    for f in bm_out.faces:
        f.material_index = 3
    bmesh.ops.recalc_face_normals(bm_out, faces=bm_out.faces[:])
    me_e = ob_e.data
    bpy.data.objects.remove(ob_e, do_unlink=True)
    bpy.data.meshes.remove(me_e, do_unlink=True)
    return bm_out


def build_tail_bm(collection):
    """Build cute compact upright coiled spiral pigtail centered on upper rump (~460 tris, watertight)."""
    n_pts = 26
    pts, radii = [], []
    for i in range(n_pts + 1):
        t = i / n_pts
        if t < 0.16:
            s = t / 0.16
            x = 0.002 * s
            y = 0.448 + s * 0.048
            z = 0.560 + s * 0.006
        else:
            s = (t - 0.16) / 0.84
            # Compact upright curly-Q loop visible cleanly in Side, Back, and Top views!
            theta = -math.pi * 0.52 + s * (2.0 * math.pi * 1.18)
            loop_r = 0.043 * (1.0 - 0.14 * s)
            cy = 0.526 + 0.052 * s
            cz = 0.602 + 0.014 * s
            x = 0.032 * math.sin(theta + 0.35) * (1.0 - 0.15 * s)
            y = cy + loop_r * math.cos(theta)
            z = cz + loop_r * math.sin(theta)
            if s > 0.76:
                u = (s - 0.76) / 0.24
                y += 0.024 * (u ** 1.3)
                z += 0.024 * (u ** 1.2)
        pts.append(Vector((x, y, z)))
        r = 0.026 * (1.0 - t) ** 1.6 + 0.020 * (1.0 - 0.34 * t) * (1.0 - (1.0 - t) ** 1.6)
        if t > 0.88:
            r *= (1.0 - 0.25 * ((t - 0.88) / 0.12) ** 1.4)
        radii.append(r)

    segs = 8  # even >= 6
    bm = bmesh.new()
    tangents = []
    for i in range(len(pts)):
        if i == 0:
            tv = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tv = (pts[-1] - pts[-2]).normalized()
        else:
            tv = (pts[i + 1] - pts[i - 1]).normalized()
        tangents.append(tv)

    n_vec = Vector((1.0, 0.0, 0.0))
    n_vec = (n_vec - tangents[0] * n_vec.dot(tangents[0])).normalized()
    b_vec = tangents[0].cross(n_vec).normalized()

    rings = []
    for i, (p, r) in enumerate(zip(pts, radii)):
        if i > 0:
            axis = tangents[i - 1].cross(tangents[i])
            if axis.length > 1e-6:
                ang = math.acos(max(-1.0, min(1.0, tangents[i - 1].dot(tangents[i]))))
                n_vec = (Matrix.Rotation(ang, 3, axis.normalized()) @ n_vec).normalized()
            b_vec = tangents[i].cross(n_vec).normalized()
        rv = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            rv.append(bm.verts.new(p + (n_vec * math.cos(a) + b_vec * math.sin(a)) * r))
        rings.append(rv)

    for i in range(len(rings) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
            f.material_index = 0

    def cap_tail_end(ring, center, tangent, r_tip, flip=False):
        inner = [bm.verts.new(center.lerp(v.co, 0.55) + tangent * (r_tip * 0.55)) for v in ring]
        for s in range(segs):
            sn = (s + 1) % segs
            q = (ring[s], ring[sn], inner[sn], inner[s])
            bm.faces.new(tuple(reversed(q)) if flip else q).material_index = 0
        cap_even_ring_quads(
            bm, inner,
            lambda _k, a, b: 0.5 * (a + b) + tangent * (r_tip * 0.32),
            mat_idx=0, flip=flip,
        )

    cap_tail_end(rings[0], pts[0], -tangents[0], radii[0] * 0.4, flip=True)
    cap_tail_end(rings[-1], pts[-1], tangents[-1], radii[-1], flip=False)

    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def mark_hidden_seams_on_island(bm, island_verts, island_id_name):
    """Mark clean hidden UV seams on each closed mesh island for distortion-free SLIM unwrap."""
    vset = set(island_verts)
    edges = [e for e in bm.edges if e.verts[0] in vset and e.verts[1] in vset]
    verts = list(island_verts)
    if not verts:
        return

    xs = [v.co.x for v in verts]
    ys = [v.co.y for v in verts]
    zs = [v.co.z for v in verts]
    cx, cy, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs))

    def mark_shortest_path(v_start, v_end, weight_fn):
        dist = {v_start: 0.0}
        prev = {}
        pq = [(0.0, v_start.index, v_start)]
        while pq:
            d, _, u = heapq.heappop(pq)
            if u == v_end:
                break
            if d > dist.get(u, 1e18):
                continue
            for e in u.link_edges:
                w_v = e.other_vert(u)
                if w_v not in vset:
                    continue
                nd = d + weight_fn(e)
                if nd < dist.get(w_v, 1e18):
                    dist[w_v] = nd
                    prev[w_v] = (u, e)
                    heapq.heappush(pq, (nd, w_v.index, w_v))
        cur = v_end
        while cur in prev:
            u, e = prev[cur]
            e.seam = True
            cur = u

    def nearest_vert(target):
        t = Vector(target)
        return min(verts, key=lambda v: (v.co - t).length_squared)

    if island_id_name == "body":
        v_chin = nearest_vert((0.0, -0.30, 0.34))
        v_belly_mid = nearest_vert((0.0, 0.12, 0.14))
        v_rump = nearest_vert((0.0, 0.49, 0.45))
        v_neck_top = nearest_vert((0.0, -0.05, 0.78))
        v_crown = nearest_vert((0.0, -0.24, 0.94))

        def w_center_x(e):
            mid = 0.5 * (e.verts[0].co + e.verts[1].co)
            return e.calc_length() * (1.0 + 25.0 * abs(mid.x))

        mark_shortest_path(v_chin, v_belly_mid, w_center_x)
        mark_shortest_path(v_belly_mid, v_rump, w_center_x)
        mark_shortest_path(v_rump, v_neck_top, w_center_x)
        mark_shortest_path(v_neck_top, v_crown, w_center_x)

        leg_specs = [
            ((+0.14, -0.125, 0.04), (0.0, -0.125, 0.15)),
            ((-0.14, -0.125, 0.04), (0.0, -0.125, 0.15)),
            ((+0.14, +0.295, 0.04), (0.0, +0.295, 0.15)),
            ((-0.14, +0.295, 0.04), (0.0, +0.295, 0.15)),
        ]
        for bot_pt, hip_pt in leg_specs:
            vb = nearest_vert(bot_pt)
            vh = nearest_vert(hip_pt)
            mark_shortest_path(
                vb, vh,
                lambda e, y0=bot_pt[1]: e.calc_length() * (
                    1.0 + 12.0 * abs(0.5 * (e.verts[0].co.y + e.verts[1].co.y) - y0)
                    + 6.0 * abs(0.5 * (e.verts[0].co.x + e.verts[1].co.x))
                ),
            )
            for e in edges:
                mid = 0.5 * (e.verts[0].co + e.verts[1].co)
                if (mid.x - bot_pt[0]) ** 2 + (mid.y - bot_pt[1]) ** 2 < 0.085 ** 2 and 0.042 < mid.z < 0.056:
                    if abs(e.verts[0].co.z - e.verts[1].co.z) < 0.008:
                        e.seam = True
    elif island_id_name == "snout":
        for e in edges:
            y0, y1 = e.verts[0].co.y, e.verts[1].co.y
            if abs(y0 - (-0.525)) < 0.015 and abs(y1 - (-0.525)) < 0.015:
                e.seam = True
        v_bot_f = nearest_vert((0.0, -0.585, 0.502))
        v_bot_b = nearest_vert((0.0, -0.515, 0.530))
        mark_shortest_path(v_bot_f, v_bot_b, lambda e: e.calc_length() * (1.0 + 15.0 * abs(0.5 * (e.verts[0].co.x + e.verts[1].co.x))))
    elif island_id_name == "ear":
        for e in edges:
            if len(e.link_faces) == 2 and e.link_faces[0].material_index != e.link_faces[1].material_index:
                e.seam = True
        v_a = nearest_vert((cx, cy + 0.08, cz - 0.08))
        v_b = nearest_vert((cx, cy - 0.08, cz - 0.08))
        mark_shortest_path(v_a, v_b, lambda e: e.calc_length())
    elif island_id_name == "hoof":
        for e in edges:
            z0, z1 = e.verts[0].co.z, e.verts[1].co.z
            if (z0 < 0.004 and z1 < 0.004) or (z0 > 0.082 and z1 > 0.082):
                if len(e.link_faces) == 2 and abs(e.link_faces[0].normal.z - e.link_faces[1].normal.z) > 0.45:
                    e.seam = True
        v_back_b = nearest_vert((cx, max(ys), 0.002))
        v_back_t = nearest_vert((cx, max(ys), 0.082))
        mark_shortest_path(v_back_b, v_back_t, lambda e: e.calc_length() * (1.0 + 15.0 * abs(0.5 * (e.verts[0].co.x + e.verts[1].co.x) - cx)))
    elif island_id_name == "eye":
        v_l = nearest_vert((min(xs), cy + 0.01, cz))
        v_r = nearest_vert((max(xs), cy + 0.01, cz))
        mark_shortest_path(v_l, v_r, lambda e: e.calc_length() * (1.0 + 12.0 * abs(0.5 * (e.verts[0].co.z + e.verts[1].co.z) - cz)))
    elif island_id_name == "tail":
        v_root = nearest_vert((0.0, min(ys), cz))
        v_tip = nearest_vert((cx, max(ys), max(zs)))
        mark_shortest_path(v_root, v_tip, lambda e: e.calc_length() * (1.0 + 4.0 * max(0.0, 0.5 * (e.verts[0].co.z + e.verts[1].co.z) - cz)))


def build_lookdev_material():
    """Create bake-ready Cycles Principled BSDF lookdev material (M_NormalPig_Lookdev).

    100% driven by Object Coordinates + Face-Corner Color Attributes (`PartBase`, `PartMask`) —
    ZERO view-dependent hacks, so Cycles 2K baking reproduces every gradient & blush 1:1!
    """
    mat = bpy.data.materials.new(name="M_NormalPig_Lookdev")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    bsdf.location = (1050, 0)
    out.location = (1380, 0)

    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1250, 200)

    attr_base = nodes.new("ShaderNodeAttribute")
    attr_base.attribute_name = "PartBase"
    attr_base.location = (-950, 460)

    attr_mask = nodes.new("ShaderNodeAttribute")
    attr_mask.attribute_name = "PartMask"
    attr_mask.location = (-950, 150)

    sep_mask = nodes.new("ShaderNodeSeparateColor")
    sep_mask.location = (-720, 150)
    links.new(attr_mask.outputs["Color"], sep_mask.inputs["Color"])

    # Mirror X for symmetric 3D facial shading (cheek blush, smile, inner ear)
    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-1000, -150)
    links.new(tex_coord.outputs["Object"], sep_xyz.inputs["Vector"])

    abs_x = nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    abs_x.location = (-800, -100)
    links.new(sep_xyz.outputs["X"], abs_x.inputs[0])

    comb_sym = nodes.new("ShaderNodeCombineXYZ")
    comb_sym.location = (-620, -150)
    links.new(abs_x.outputs["Value"], comb_sym.inputs["X"])
    links.new(sep_xyz.outputs["Y"], comb_sym.inputs["Y"])
    links.new(sep_xyz.outputs["Z"], comb_sym.inputs["Z"])

    # --- 1. Soft Rosy Cheek Blush (#EE7A96) symmetrically below/outside both eyes ---
    vec_sub_blush = nodes.new("ShaderNodeVectorMath")
    vec_sub_blush.operation = "SUBTRACT"
    vec_sub_blush.inputs[1].default_value = (0.228, -0.460, 0.585)
    vec_sub_blush.location = (-420, -150)
    links.new(comb_sym.outputs["Vector"], vec_sub_blush.inputs[0])

    vec_scale_blush = nodes.new("ShaderNodeVectorMath")
    vec_scale_blush.operation = "MULTIPLY"
    vec_scale_blush.inputs[1].default_value = (1.0 / 0.082, 1.0 / 0.090, 1.0 / 0.062)
    vec_scale_blush.location = (-230, -150)
    links.new(vec_sub_blush.outputs["Vector"], vec_scale_blush.inputs[0])

    vec_len_blush = nodes.new("ShaderNodeVectorMath")
    vec_len_blush.operation = "LENGTH"
    vec_len_blush.location = (-40, -150)
    links.new(vec_scale_blush.outputs["Vector"], vec_len_blush.inputs[0])

    map_blush = nodes.new("ShaderNodeMapRange")
    map_blush.interpolation_type = "SMOOTHSTEP"
    map_blush.clamp = True
    map_blush.inputs["From Min"].default_value = 0.0
    map_blush.inputs["From Max"].default_value = 1.0
    map_blush.inputs["To Min"].default_value = 0.92
    map_blush.inputs["To Max"].default_value = 0.0
    map_blush.location = (140, -150)
    links.new(vec_len_blush.outputs["Value"], map_blush.inputs["Value"])

    mul_blush = nodes.new("ShaderNodeMath")
    mul_blush.operation = "MULTIPLY"
    mul_blush.location = (330, -100)
    links.new(map_blush.outputs["Result"], mul_blush.inputs[0])
    links.new(sep_mask.outputs["Red"], mul_blush.inputs[1])

    mix_blush = nodes.new("ShaderNodeMix")
    mix_blush.data_type = "RGBA"
    mix_blush.inputs["B"].default_value = srgb_to_linear("#EE7894")
    mix_blush.location = (500, 320)
    links.new(mul_blush.outputs["Value"], mix_blush.inputs["Factor"])
    links.new(attr_base.outputs["Color"], mix_blush.inputs["A"])

    # --- 2. Cute Curved Smile Shadow Accent directly inside the carved smile groove ---
    mul_x2 = nodes.new("ShaderNodeMath")
    mul_x2.operation = "MULTIPLY"
    mul_x2.location = (-420, -370)
    links.new(abs_x.outputs["Value"], mul_x2.inputs[0])
    links.new(abs_x.outputs["Value"], mul_x2.inputs[1])

    ma_curve = nodes.new("ShaderNodeMath")
    ma_curve.operation = "MULTIPLY_ADD"
    ma_curve.inputs[1].default_value = 5.74
    ma_curve.inputs[2].default_value = 0.470
    ma_curve.location = (-240, -370)
    links.new(mul_x2.outputs["Value"], ma_curve.inputs[0])

    sub_dz = nodes.new("ShaderNodeMath")
    sub_dz.operation = "SUBTRACT"
    sub_dz.location = (-60, -370)
    links.new(sep_xyz.outputs["Z"], sub_dz.inputs[0])
    links.new(ma_curve.outputs["Value"], sub_dz.inputs[1])

    sub_dy_sm = nodes.new("ShaderNodeMath")
    sub_dy_sm.operation = "SUBTRACT"
    sub_dy_sm.inputs[1].default_value = -0.508
    sub_dy_sm.location = (-60, -520)
    links.new(sep_xyz.outputs["Y"], sub_dy_sm.inputs[0])

    comb_sm = nodes.new("ShaderNodeCombineXYZ")
    comb_sm.location = (110, -420)
    links.new(abs_x.outputs["Value"], comb_sm.inputs["X"])
    links.new(sub_dy_sm.outputs["Value"], comb_sm.inputs["Y"])
    links.new(sub_dz.outputs["Value"], comb_sm.inputs["Z"])

    scale_sm = nodes.new("ShaderNodeVectorMath")
    scale_sm.operation = "MULTIPLY"
    scale_sm.inputs[1].default_value = (1.0 / 0.056, 1.0 / 0.050, 1.0 / 0.011)
    scale_sm.location = (280, -420)
    links.new(comb_sm.outputs["Vector"], scale_sm.inputs[0])

    len_sm = nodes.new("ShaderNodeVectorMath")
    len_sm.operation = "LENGTH"
    len_sm.location = (440, -420)
    links.new(scale_sm.outputs["Vector"], len_sm.inputs[0])

    map_sm = nodes.new("ShaderNodeMapRange")
    map_sm.interpolation_type = "SMOOTHSTEP"
    map_sm.clamp = True
    map_sm.inputs["From Min"].default_value = 0.0
    map_sm.inputs["From Max"].default_value = 1.0
    map_sm.inputs["To Min"].default_value = 0.82
    map_sm.inputs["To Max"].default_value = 0.0
    map_sm.location = (590, -420)
    links.new(len_sm.outputs["Value"], map_sm.inputs["Value"])

    mul_sm = nodes.new("ShaderNodeMath")
    mul_sm.operation = "MULTIPLY"
    mul_sm.location = (740, -380)
    links.new(map_sm.outputs["Result"], mul_sm.inputs[0])
    links.new(sep_mask.outputs["Red"], mul_sm.inputs[1])

    mix_smile = nodes.new("ShaderNodeMix")
    mix_smile.data_type = "RGBA"
    mix_smile.inputs["B"].default_value = srgb_to_linear("#B8536B")
    mix_smile.location = (690, 280)
    links.new(mul_sm.outputs["Value"], mix_smile.inputs["Factor"])
    links.new(mix_blush.outputs["Result"], mix_smile.inputs["A"])

    # --- 3. Soft Deeper Pink Inner Ear Pocket Gradient ---
    vec_sub_ear = nodes.new("ShaderNodeVectorMath")
    vec_sub_ear.operation = "SUBTRACT"
    vec_sub_ear.inputs[1].default_value = (0.235, -0.280, 0.875)
    vec_sub_ear.location = (-400, -700)
    links.new(comb_sym.outputs["Vector"], vec_sub_ear.inputs[0])

    vec_len_ear = nodes.new("ShaderNodeVectorMath")
    vec_len_ear.operation = "LENGTH"
    vec_len_ear.location = (-200, -700)
    links.new(vec_sub_ear.outputs["Vector"], vec_len_ear.inputs[0])

    map_ear = nodes.new("ShaderNodeMapRange")
    map_ear.interpolation_type = "SMOOTHSTEP"
    map_ear.clamp = True
    map_ear.inputs["From Min"].default_value = 0.02
    map_ear.inputs["From Max"].default_value = 0.20
    map_ear.inputs["To Min"].default_value = 0.95
    map_ear.inputs["To Max"].default_value = 0.45
    map_ear.location = (0, -700)
    links.new(vec_len_ear.outputs["Value"], map_ear.inputs["Value"])

    mul_ear = nodes.new("ShaderNodeMath")
    mul_ear.operation = "MULTIPLY"
    mul_ear.location = (220, -680)
    links.new(map_ear.outputs["Result"], mul_ear.inputs[0])
    links.new(sep_mask.outputs["Blue"], mul_ear.inputs[1])

    mix_ear = nodes.new("ShaderNodeMix")
    mix_ear.data_type = "RGBA"
    mix_ear.inputs["B"].default_value = srgb_to_linear("#DB6E88")
    mix_ear.location = (860, 220)
    links.new(mul_ear.outputs["Value"], mix_ear.inputs["Factor"])
    links.new(mix_smile.outputs["Result"], mix_ear.inputs["A"])

    links.new(mix_ear.outputs["Result"], bsdf.inputs["Base Color"])

    # --- 4. Roughness with subtle organic micro-breakup on skin (keeps eyes mirror-glossy ~0.06) ---
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 26.0
    noise.inputs["Detail"].default_value = 4.0
    noise.location = (-200, -920)
    links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    map_n = nodes.new("ShaderNodeMapRange")
    map_n.inputs["From Min"].default_value = 0.25
    map_n.inputs["From Max"].default_value = 0.75
    map_n.inputs["To Min"].default_value = -0.04
    map_n.inputs["To Max"].default_value = +0.04
    map_n.location = (20, -920)
    links.new(noise.outputs["Fac"], map_n.inputs["Value"])

    mul_n = nodes.new("ShaderNodeMath")
    mul_n.operation = "MULTIPLY"
    mul_n.location = (240, -920)
    links.new(map_n.outputs["Result"], mul_n.inputs[0])
    links.new(sep_mask.outputs["Red"], mul_n.inputs[1])

    add_rough = nodes.new("ShaderNodeMath")
    add_rough.operation = "ADD"
    add_rough.use_clamp = True
    add_rough.location = (460, -860)
    links.new(attr_base.outputs["Alpha"], add_rough.inputs[0])
    links.new(mul_n.outputs["Value"], add_rough.inputs[1])
    links.new(add_rough.outputs["Value"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.5
    bsdf.inputs["Specular IOR Level"].default_value = 0.5

    # Subtle subsurface on skin only for warm soft plush-vinyl look
    mul_sss = nodes.new("ShaderNodeMath")
    mul_sss.operation = "MULTIPLY"
    mul_sss.inputs[1].default_value = 0.14
    mul_sss.location = (740, -620)
    links.new(sep_mask.outputs["Red"], mul_sss.inputs[0])
    links.new(mul_sss.outputs["Value"], bsdf.inputs["Subsurface Weight"])
    bsdf.inputs["Subsurface Scale"].default_value = 0.015

    return mat


def add_hidden_references():
    """Place the 4 cropped orthographic reference PNGs in a hidden `References` collection."""
    ref_col = bpy.data.collections.new("References")
    bpy.context.scene.collection.children.link(ref_col)

    img_size = 506.0 / 365.0
    z_center = (253.0 - 50.0) / 365.0

    specs = [
        ("Ref_Front",  "NormalPig_Front.png",  (0.0,  0.85, z_center), (math.radians(90), 0.0, 0.0)),
        ("Ref_Side",   "NormalPig_Side.png",   (0.85, 0.00, z_center), (math.radians(90), 0.0, math.radians(-90))),
        ("Ref_Top",    "NormalPig_Top.png",    (0.0,  0.02, -0.35),    (0.0, 0.0, 0.0)),
        ("Ref_Bottom", "NormalPig_Bottom.png", (0.0,  0.02, 1.35),     (math.radians(180), 0.0, 0.0)),
    ]
    for name, fname, loc, rot in specs:
        fpath = os.path.join(REF_DIR, fname)
        if not os.path.exists(fpath):
            continue
        img = bpy.data.images.load(fpath, check_existing=True)
        emp = bpy.data.objects.new(name, None)
        emp.empty_display_type = "IMAGE"
        emp.data = img
        emp.empty_display_size = img_size
        emp.location = loc
        emp.rotation_euler = rot
        emp.use_empty_image_alpha = True
        emp.color[3] = 0.65
        emp.hide_viewport = True
        emp.hide_render = True
        ref_col.objects.link(emp)

    ref_col.hide_viewport = True
    ref_col.hide_render = True
    return ref_col


def build_normal_pig():
    clear_scene()
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.engine = "CYCLES"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"

    pig_col = bpy.data.collections.new("NormalPig")
    scene.collection.children.link(pig_col)

    # 1. Build all parts as clean closed manifold all-quad bmeshes
    bm_body = build_body_legs_head(pig_col)
    for f in bm_body.faces:
        f.material_index = 0

    bm_snout = build_snout_bm(pig_col)
    bm_ear_l = build_ear_bm(pig_col, side=+1)
    bm_ear_r = build_ear_bm(pig_col, side=-1)
    # Raycast eyes onto finalized body surface so they pop cleanly out of the cheeks!
    bm_eye_l = build_eye_bm(pig_col, bm_body, side=+1)
    bm_eye_r = build_eye_bm(pig_col, bm_body, side=-1)
    bm_tail = build_tail_bm(pig_col)

    hoof_centers = [
        (+0.140, -0.125),
        (-0.140, -0.125),
        (+0.140, +0.295),
        (-0.140, +0.295),
    ]
    bm_hooves = [build_hoof_bm(pig_col, xy) for xy in hoof_centers]

    # 2. Mark clean hidden UV seams on each part BEFORE unifying
    parts = [
        ("body", bm_body),
        ("snout", bm_snout),
        ("ear", bm_ear_l),
        ("ear", bm_ear_r),
        ("eye", bm_eye_l),
        ("eye", bm_eye_r),
        ("tail", bm_tail),
    ] + [("hoof", bh) for bh in bm_hooves]

    for kind, pbm in parts:
        pbm.verts.ensure_lookup_table()
        pbm.edges.ensure_lookup_table()
        pbm.faces.ensure_lookup_table()
        mark_hidden_seams_on_island(pbm, pbm.verts[:], kind)

    # 3. Combine into ONE clean unified mesh object `NormalPig_Mesh`
    bm_all = bmesh.new()
    for _kind, pbm in parts:
        me_tmp = bpy.data.meshes.new("_part_tmp")
        pbm.to_mesh(me_tmp)
        pbm.free()
        bm_all.from_mesh(me_tmp)
        bpy.data.meshes.remove(me_tmp)

    bm_all.verts.ensure_lookup_table()
    bm_all.faces.ensure_lookup_table()

    # Exact Z = 0.000 ground contact and ~1.00 m height
    min_z = min(v.co.z for v in bm_all.verts)
    max_z = max(v.co.z for v in bm_all.verts)
    if abs(min_z) > 1e-6:
        for v in bm_all.verts:
            v.co.z -= min_z
        max_z -= min_z
    if not (0.97 <= max_z <= 1.03):
        s_fac = 1.00 / max_z
        for v in bm_all.verts:
            v.co *= s_fac

    # Face-corner attributes: PartBase (RGB=linear albedo, A=roughness) + PartMask (R=skin, G=snout, B=inner_ear)
    palette = {
        0: (srgb_to_linear("#FFD0DA")[:3], 0.58, (1.0, 0.0, 0.0, 1.0)),  # Creamy soft pastel baby-pink skin
        1: (srgb_to_linear("#F27E98")[:3], 0.42, (0.0, 1.0, 0.0, 1.0)),  # Rosy pink snout
        2: (srgb_to_linear("#B0445E")[:3], 0.62, (0.0, 0.0, 0.0, 1.0)),  # Berry-rose recessed nostrils
        3: (srgb_to_linear("#341C14")[:3], 0.06, (0.0, 0.0, 0.0, 1.0)),  # Glossy warm espresso-brown eyes
        4: (srgb_to_linear("#7A523D")[:3], 0.36, (0.0, 0.0, 0.0, 1.0)),  # Warm chocolate-brown hooves
        5: (srgb_to_linear("#FFD0DA")[:3], 0.60, (1.0, 0.0, 1.0, 1.0)),  # Inner ear pocket (shaded deeper rose)
    }

    col_base = bm_all.loops.layers.color.new("PartBase")
    col_mask = bm_all.loops.layers.color.new("PartMask")

    for f in bm_all.faces:
        rgb, rough, mask = palette.get(f.material_index, palette[0])
        rgba = (rgb[0], rgb[1], rgb[2], rough)
        for loop in f.loops:
            loop[col_base] = rgba
            loop[col_mask] = mask
        f.material_index = 0
        f.smooth = True

    ob = make_mesh_object("NormalPig_Mesh", bm_all, pig_col)
    ob.data.name = "NormalPig_Mesh"

    mat = build_lookdev_material()
    ob.data.materials.append(mat)

    # 4. Unwrap single clean non-overlapping UV map (`UVMap`) using SLIM + 8px/2048 margin packing
    uv_layer = ob.data.uv_layers.new(name="UVMap")
    ob.data.uv_layers.active = uv_layer
    margin = 8.0 / 2048.0

    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(
        method="MINIMUM_STRETCH",
        fill_holes=True,
        correct_aspect=True,
        margin_method="FRACTION",
        margin=margin,
    )
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(
        rotate=True,
        rotate_method="ANY",
        scale=True,
        shape_method="CONVEX",
        margin_method="FRACTION",
        margin=margin,
    )
    bpy.ops.object.mode_set(mode="OBJECT")

    ob.location = (0.0, 0.0, 0.0)
    ob.rotation_euler = (0.0, 0.0, 0.0)
    ob.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()

    # 5. Add hidden Reference planes collection
    add_hidden_references()

    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    dims = tuple(round(d, 4) for d in ob.dimensions)
    print(f"BUILT NormalPig_Mesh: verts={len(ob.data.vertices)}, faces={len(ob.data.polygons)}, "
          f"tris={tris}, dims={dims}, uv_maps={[u.name for u in ob.data.uv_layers]}")

    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print(f"SAVED: {OUT_BLEND}")
    return ob


def render_5view_check(ob, out_path):
    """Render a fast Cycles GPU 6-view check composite matching the exact reference camera orientations."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            if any(d.type == backend for d in prefs.devices):
                for d in prefs.devices:
                    d.use = (d.type == backend)
                scene.cycles.device = "GPU"
                break
        except Exception:
            pass

    scene.cycles.samples = 36
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Khronos PBR Neutral"

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = srgb_to_linear("#E6EAEF")
    bg.inputs["Strength"].default_value = 0.90

    light_col = bpy.data.collections.new("_CheckLights")
    scene.collection.children.link(light_col)

    def add_area(name, loc, target, energy, size, color=(1.0, 0.99, 0.98)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        light_col.objects.link(lo)

    add_area("Key",  (-1.6, -2.3, 2.2), (0, 0, 0.50), 230, 2.0, (1.0, 0.99, 0.97))
    add_area("Fill", ( 2.2, -1.8, 1.3), (0, 0, 0.48), 125, 2.5, (0.95, 0.98, 1.0))
    add_area("Rim",  ( 0.4,  2.5, 2.0), (0, 0, 0.50), 140, 2.0, (1.0, 0.97, 0.99))

    cam_data = bpy.data.cameras.new("_CheckCam")
    cam_ob = bpy.data.objects.new("_CheckCam", cam_data)
    light_col.objects.link(cam_ob)
    scene.camera = cam_ob

    center = Vector((0.0, -0.02, 0.49))
    views = [
        ("FRONT", "ORTHO", 1.36, Vector((0.0, -3.0, 0.49)),   center),
        ("SIDE",  "ORTHO", 1.42, Vector((+3.0, 0.0, 0.49)),   center),  # Pig faces LEFT matching reference!
        ("TOP",   "ORTHO", 1.42, Vector((0.0, -0.02, 3.0)),   Vector((0.0, -0.02, 0.49))),
        ("BACK",  "ORTHO", 1.36, Vector((0.0,  3.0, 0.49)),   center),
        ("34",    "PERSP", 52.0, Vector((+1.70, -2.15, 0.92)), Vector((0.0, -0.05, 0.49))),  # Facing front-left matching 3/4 reference!
        ("BOT",   "ORTHO", 1.42, Vector((0.0, -0.02, -3.0)),  Vector((0.0, -0.02, 0.49))),
    ]

    tmp_dir = os.path.dirname(out_path)
    os.makedirs(tmp_dir, exist_ok=True)
    tiles = []
    for label, ctype, val, loc, tgt in views:
        cam_data.type = ctype
        if ctype == "ORTHO":
            cam_data.ortho_scale = val
        else:
            cam_data.lens = val
        cam_ob.location = loc
        direction = tgt - loc
        if label == "TOP":
            cam_ob.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        elif label == "BOT":
            cam_ob.rotation_euler = Euler((math.radians(180), 0.0, 0.0), "XYZ")
        else:
            cam_ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        tpath = os.path.join(tmp_dir, f"_tile_{label}.png")
        scene.render.filepath = tpath
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(tpath)
        w, h = img.size
        arr = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
        tiles.append(arr)
        bpy.data.images.remove(img)
        os.remove(tpath)

    top_row = np.concatenate([tiles[0], tiles[1], tiles[4]], axis=1)
    bot_row = np.concatenate([tiles[2], tiles[5], tiles[3]], axis=1)
    grid = np.concatenate([bot_row, top_row], axis=0)

    out_h, out_w, _ = grid.shape
    out_img = bpy.data.images.new("_CheckGrid", width=out_w, height=out_h, alpha=True)
    out_img.pixels.foreach_set(grid.ravel())
    out_img.filepath_raw = out_path
    out_img.file_format = "PNG"
    out_img.save()
    bpy.data.images.remove(out_img)
    print(f"RENDERED 6-view check: {out_path} ({out_w}x{out_h})")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--render-check", default=None, help="Optional path for 6-view Cycles check PNG")
    args = p.parse_args(argv)

    ob = build_normal_pig()
    if args.render_check:
        render_5view_check(ob, args.render_check)


if __name__ == "__main__":
    main()
