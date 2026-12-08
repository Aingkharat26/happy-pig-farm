"""Build Sakura Blossom Pig (P014) from P001 v2 NormalPig.blend (read-only) in Blender 5.3.

Preserves 100% of P001 v2 base body proportions, 24-bone armature (`SakuraBlossomPig_Armature`),
skin weights, and 3 looping 30fps actions (`Idle`, `Walk`, `HappyHop`) + NLA tracks, while adding:
  - A clean, closed, manifold 3D 5-petal sakura blossom tucked gracefully at the front-lower base
    of the left ear (+X side), rigidly skinned 1.0 to bone `Head`, joined into `SakuraBlossomPig_Mesh`.
  - Single non-overlapping 2K UV atlas: base pig mapped affinely into U in [0.01, 0.80], V in [0.01, 0.99]
    and 3D sakura flower cleanly mapped into U in [0.83, 0.99], V in [0.01, 0.99].
  - 100% 3D Object-coordinate + Face-Corner Color Attribute lookdev shader (`M_SakuraBlossomPig_Lookdev`)
    styled to match Quadrant D (`Sakura Blossom`), featuring soft sakura-pink coat, creamy-blush belly fade,
    rosy snout & cheek blush, warm pink inner ears, dark espresso hooves, crisp 5-petal sakura blossom &
    drifting petals on both flanks, and rosy-to-pale-pink gradient 3D flower petals with cream stamen buds.

Usage:
  blender -b --factory-startup --python-exit-code 1 -P build_sakura_blossom_pig.py
  blender -b --factory-startup --python-exit-code 1 -P build_sakura_blossom_pig.py -- --preview-render preview.png
"""
import argparse
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

REPO_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SRC_BLEND = os.path.join(REPO_ROOT, "assets", "pigs", "NormalPig", "NormalPig.blend")
OUT_DIR = os.path.join(REPO_ROOT, "assets", "pigs", "SakuraBlossomPig")
OUT_BLEND = os.path.join(OUT_DIR, "SakuraBlossomPig.blend")


def srgb_to_linear(hex_str):
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def c(v):
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return (c(r), c(g), c(b), 1.0)


def classify_islands(ob):
    """Classify the 11 connected anatomical islands of the unified P001 mesh."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    visited = [False] * len(bm.verts)
    islands = []
    for v in bm.verts:
        if visited[v.index]:
            continue
        stack = [v]
        visited[v.index] = True
        comp = []
        while stack:
            cur = stack.pop()
            comp.append(cur.index)
            for e in cur.link_edges:
                other = e.other_vert(cur)
                if not visited[other.index]:
                    visited[other.index] = True
                    stack.append(other)
        pts = [me.vertices[i].co for i in comp]
        bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        cen = sum(pts, Vector((0.0, 0.0, 0.0))) / len(pts)
        islands.append({
            "verts": set(comp),
            "count": len(comp),
            "center": cen,
            "min": bmin,
            "max": bmax,
            "dims": bmax - bmin,
        })
    bm.free()

    all_min = Vector((min(d["min"].x for d in islands), min(d["min"].y for d in islands), min(d["min"].z for d in islands)))
    all_max = Vector((max(d["max"].x for d in islands), max(d["max"].y for d in islands), max(d["max"].z for d in islands)))
    W, D, H = all_max.x - all_min.x, all_max.y - all_min.y, all_max.z - all_min.z

    body_isl = max(islands, key=lambda d: d["dims"].x * d["dims"].y * d["dims"].z)
    parts = {"body": body_isl}
    others = [d for d in islands if d is not body_isl]

    hoof_isls = [d for d in others if d["min"].z < all_min.z + 0.02 * H and d["max"].z < all_min.z + 0.22 * H]
    parts["hooves"] = set().union(*(d["verts"] for d in hoof_isls))
    others = [d for d in others if d not in hoof_isls]

    tail_isl = max([d for d in others if d["center"].y > all_max.y - 0.18 * D and abs(d["center"].x) < 0.15 * W], key=lambda d: d["max"].y)
    parts["tail"] = tail_isl
    others.remove(tail_isl)

    snout_isl = min([d for d in others if d["min"].y < all_min.y + 0.08 * D and abs(d["center"].x) < 0.12 * W], key=lambda d: d["min"].y)
    parts["snout"] = snout_isl
    others.remove(snout_isl)

    ear_cands = [d for d in others if d["center"].z > all_min.z + 0.78 * H and abs(d["center"].x) > 0.12 * W]
    for d in ear_cands:
        parts["ear_l" if d["center"].x > 0 else "ear_r"] = d
        others.remove(d)

    eye_cands = [d for d in others if abs(d["center"].x) > 0.06 * W and d["center"].z > all_min.z + 0.50 * H]
    for d in eye_cands:
        parts["eye_l" if d["center"].x > 0 else "eye_r"] = d

    return parts


def remap_body_uvs(ob, u_range=(0.01, 0.80), v_range=(0.01, 0.99)):
    """Affinely remap existing P001 UVs into U in [0.01, 0.80], V in [0.01, 0.99], preserving all seams."""
    me = ob.data
    uv_layer = me.uv_layers.active
    if uv_layer is None:
        raise RuntimeError("Base mesh missing UVMap")
    n = len(uv_layer.data)
    uvs = np.empty(n * 2, dtype=np.float32)
    uv_layer.data.foreach_get("uv", uvs)
    uv2 = uvs.reshape(-1, 2)
    u_min, u_max = float(uv2[:, 0].min()), float(uv2[:, 0].max())
    v_min, v_max = float(uv2[:, 1].min()), float(uv2[:, 1].max())
    du = max(u_max - u_min, 1e-6)
    dv = max(v_max - v_min, 1e-6)
    uv2[:, 0] = u_range[0] + ((uv2[:, 0] - u_min) / du) * (u_range[1] - u_range[0])
    uv2[:, 1] = v_range[0] + ((uv2[:, 1] - v_min) / dv) * (v_range[1] - v_range[0])
    uv_layer.data.foreach_set("uv", uv2.ravel())
    me.update()


# =============================================================================
# 3D 5-PETAL SAKURA BLOSSOM GENERATOR (All-Quad, Closed, Manifold, Clean UVs)
# =============================================================================
def _make_closed_quad_petal(bm, xform, petal_idx, uv_band_v0, uv_band_v1,
                            length=0.098, max_half_w=0.043, base_r=0.012,
                            n_u=8, n_v=8):
    """Add one closed, manifold, plump all-quad sakura petal with smooth rounded lobes & iconic outer notch.

    Local coordinates before `xform`:
      +Y = radial outward along petal centerline
      +X = lateral width across petal
      +Z = forward (cupped blossom face toward viewer)
    """
    def petal_point(t_len, s_lat, side_z):
        """Evaluate 3D point on sakura petal using an exact corner-free square-to-disk obcordate mapping.
        t_len in [0, 1] along petal length (0=base embedded in receptacle, 1=notched outer rim).
        s_lat in [-1, 1] across petal width (-1=left rim, 0=centerline, +1=right rim).
        side_z in [-1, 1] (+1=front face, 0=rounded rim, -1=back face).
        """
        # Exact Fernandez/elliptical square-to-disk map: maps [-1,1]^2 onto unit disk with ZERO corners!
        v_sq = 2.0 * t_len - 1.0
        u_d = s_lat * math.sqrt(max(0.0, 1.0 - 0.5 * v_sq * v_sq))
        v_d = v_sq * math.sqrt(max(0.0, 1.0 - 0.5 * s_lat * s_lat))

        r_d = math.sqrt(u_d * u_d + v_d * v_d)
        t_d = max(0.0, min(1.0, (v_d + 1.0) * 0.5))  # 0 at base, 1 at outer tip
        a_u = abs(u_d)

        # Obcordate sakura petal shape: gently tapered base, lush full upper lobes
        # At t_d=0 (base): narrow stem; at t_d=0.68: full plush width; at t_d=1.0: smooth rounded twin lobes
        width_scale = 0.30 + 0.78 * (t_d ** 0.62)
        x = u_d * max_half_w * width_scale

        # Iconic sakura V-notch at the top center (u_d near 0, v_d > 0)
        notch_gauss = math.exp(-((a_u / 0.25) ** 2.0))
        notch_depth = 0.19 * length * notch_gauss * (t_d ** 2.1)

        # Gentle twin-lobe fullness on either side of the notch
        lobe_swell = 0.055 * length * math.exp(-(((a_u - 0.44) / 0.34) ** 2.0)) * (t_d ** 1.5)

        y = base_r + t_d * length - notch_depth + lobe_swell

        # Soft cupped forward contour (+Z) with delicate midline crease
        z_cup_len = 0.022 * math.sin(math.pi * (t_d ** 0.85)) + 0.008 * t_d
        z_cup_lat = 0.0095 * (a_u ** 1.7) * math.sin(math.pi * min(1.0, t_d * 0.95))
        z_crease = -0.0024 * math.exp(-((a_u / 0.22) ** 2.0)) * math.sin(math.pi * t_d)

        # Plump stylized vinyl/plush petal thickness (smooth rounded pillow fading gently toward outer disk rim)
        thick_len = 0.0088 * (1.0 - 0.34 * t_d)
        rim_dome = math.sqrt(max(0.14, 1.0 - 0.82 * (r_d ** 2.2)))
        half_t = thick_len * rim_dome

        z_mid = z_cup_len + z_cup_lat
        z = z_mid + side_z * half_t + (z_crease if side_z > 0 else 0.0)
        return Vector((x, y, z))

    # Create a clean closed all-quad pillow using a (n_u + 1) x (n_v + 1) front grid
    # and matching back grid, connected cleanly around the entire perimeter by a 1-quad rim strip!
    # Wait: that's SO clean, 100% all-quads, ZERO poles, ZERO triangles, ZERO degenerate faces,
    # and front vs back UV separation is literally trivial (front grid -> left UV box, back grid -> right UV box)!
    # Let's verify topology:
    #   Front grid: (n_u + 1) x (n_v + 1) verts (i in 0..n_u, j in 0..n_v), side_z = +1 on interior, +0.42 on boundary
    #   Back grid:  (n_u + 1) x (n_v + 1) verts (i in 0..n_u, j in 0..n_v), side_z = -1 on interior, -0.42 on boundary
    #   Perimeter rim: connects boundary loop of Front grid to boundary loop of Back grid (all quads, 1 ring thick)!
    #   Wait: if we also add a middle rim ring (side_z = 0, pushed slightly outward by ~1.5mm) between Front and Back
    #   boundaries, the outer petal rim becomes super plump and rounded (2 quad strips around rim)!
    #   Let's check tri count per petal with n_u = 7, n_v = 8:
    #     Front faces: 7 * 8 = 56 quads
    #     Back faces:  7 * 8 = 56 quads
    #     Rim (2 strips around 2*(7+8)=30 edges): 60 quads
    #     Total = 172 quads = 344 tris per petal -> 5 petals = 1,720 tris! Super smooth AND super lean!

    front_grid = [[None] * (n_v + 1) for _ in range(n_u + 1)]
    back_grid = [[None] * (n_v + 1) for _ in range(n_u + 1)]

    # Store per-vert UV & FlowerData metadata
    v_meta = {}

    for i in range(n_u + 1):
        t = i / float(n_u)
        for j in range(n_v + 1):
            s = -1.0 + 2.0 * (j / float(n_v))
            is_bdy = (i == 0 or i == n_u or j == 0 or j == n_v)
            zf = 0.55 if is_bdy else 1.0
            zb = -0.55 if is_bdy else -1.0
            pf = xform @ petal_point(t, s, zf)
            pb = xform @ petal_point(t, s, zb)
            vf = bm.verts.new(pf)
            vb = bm.verts.new(pb)
            front_grid[i][j] = vf
            back_grid[i][j] = vb

            mid_crease = math.exp(-((abs(s) / 0.25) ** 2.0)) * math.sin(math.pi * t)
            v_meta[vf] = (t, j / float(n_v), mid_crease, True)
            v_meta[vb] = (t, j / float(n_v), mid_crease, False)

    # Ordered boundary loops (counter-clockwise when looking from +Z)
    bdy_indices = []
    for j in range(0, n_v):
        bdy_indices.append((0, j))
    for i in range(0, n_u):
        bdy_indices.append((i, n_v))
    for j in range(n_v, 0, -1):
        bdy_indices.append((n_u, j))
    for i in range(n_u, 0, -1):
        bdy_indices.append((i, 0))

    # Mid-rim ring pushed slightly outward along smooth disk normal for plush rounded edges
    mid_ring = []
    for (i, j) in bdy_indices:
        t = i / float(n_u)
        s = -1.0 + 2.0 * (j / float(n_v))
        p_mid = petal_point(t, s, 0.0)
        v_sq = 2.0 * t - 1.0
        u_d = s * math.sqrt(max(0.0, 1.0 - 0.5 * v_sq * v_sq))
        v_d = v_sq * math.sqrt(max(0.0, 1.0 - 0.5 * s * s))
        # Smooth radial outward puff (~2.2mm) following the smooth unit disk normal!
        p_mid = p_mid + Vector((0.0022 * u_d, 0.0022 * v_d, 0.0))
        vm = bm.verts.new(xform @ p_mid)
        mid_ring.append(vm)
        mid_crease = math.exp(-((abs(s) / 0.25) ** 2.0)) * math.sin(math.pi * t)
        v_meta[vm] = (t, j / float(n_v), mid_crease, True)

    created_faces = []

    # Front faces (+Z normal: (i,j) -> (i,j+1) -> (i+1,j+1) -> (i+1,j) — wait check winding!)
    # +X is j increasing, +Y is i increasing, so X cross Y = +Z -> (i,j), (i,j+1), (i+1,j+1), (i+1,j) has +Z normal!
    for i in range(n_u):
        for j in range(n_v):
            f = bm.faces.new((
                front_grid[i][j],
                front_grid[i][j + 1],
                front_grid[i + 1][j + 1],
                front_grid[i + 1][j],
            ))
            f.smooth = True
            created_faces.append((f, "front"))

    # Back faces (-Z normal: reverse winding)
    for i in range(n_u):
        for j in range(n_v):
            f = bm.faces.new((
                back_grid[i][j],
                back_grid[i + 1][j],
                back_grid[i + 1][j + 1],
                back_grid[i][j + 1],
            ))
            f.smooth = True
            created_faces.append((f, "back"))

    # Rim faces: connect front boundary -> mid_ring -> back boundary (outward normal)
    # Wait: bdy_indices runs CCW around +Z (bottom L->R, right B->T, top R->L, left T->B).
    # For outward normal on side wall from front (high Z) to mid (mid Z) along CCW step k -> k+1:
    # (front[k], mid[k], mid[k+1], front[k+1]) -> tangent1=(0,0,-1), tangent2=CCW -> cross = outward!
    n_bdy = len(bdy_indices)
    for k in range(n_bdy):
        k2 = (k + 1) % n_bdy
        i1, j1 = bdy_indices[k]
        i2, j2 = bdy_indices[k2]
        f1 = bm.faces.new((front_grid[i1][j1], mid_ring[k], mid_ring[k2], front_grid[i2][j2]))
        f1.smooth = True
        created_faces.append((f1, "front"))

        f2 = bm.faces.new((mid_ring[k], back_grid[i1][j1], back_grid[i2][j2], mid_ring[k2]))
        f2.smooth = True
        created_faces.append((f2, "back"))

    # UV boxes inside U in [0.835, 0.985], V in [uv_band_v0, uv_band_v1]
    # Front half: U in [0.836, 0.905], Back half: U in [0.916, 0.985] (margin ~22px at 2048!)
    uv_boxes = {
        "front": (0.836, 0.905, uv_band_v0, uv_band_v1),
        "back":  (0.916, 0.985, uv_band_v0, uv_band_v1),
    }

    # Attach UV & FlowerData specs to return
    face_records = []
    for f, side in created_faces:
        u0, u1, v0, v1 = uv_boxes[side]
        loop_uvs = []
        loop_fdata = []
        for loop in f.loops:
            t_len, s01, mid_c, _is_f = v_meta[loop.vert]
            # Slight inset for mid-ring vs interior to avoid zero-area UV strips on rim!
            if loop.vert in mid_ring:
                # Push rim UV slightly outward toward box border by 4%
                su = -0.04 if s01 <= 0.001 else (1.04 if s01 >= 0.999 else s01)
                tv = -0.04 if t_len <= 0.001 else (1.04 if t_len >= 0.999 else t_len)
            else:
                su = s01
                tv = t_len
            # Remap [-0.04, 1.04] into [0, 1] inside box
            su_n = (su + 0.04) / 1.08
            tv_n = (tv + 0.04) / 1.08
            uu = u0 + su_n * (u1 - u0)
            vv = v0 + tv_n * (v1 - v0)
            loop_uvs.append((uu, vv))
            # FlowerData: R=radial_t, G=mid_crease, B=0.33 (petal), A=0.0
            loop_fdata.append((t_len, mid_c, 0.33, 0.0))
        face_records.append((f, loop_uvs, loop_fdata))

    return face_records


def _make_closed_quad_sphere_part(bm, xform, rx, ry, rz, uv_box, part_id,
                                  taper_bottom=1.0, z_shift=0.0, segs=3):
    """Add a closed, manifold all-quad cube-sphere (no poles, 100% quads) mapped cleanly into uv_box.

    If `taper_bottom != 1.0`, scales XY smoothly for negative local Z (great for receptacle/stem or teardrop buds).
    """
    # Build a unit cube subdivided `segs` times per face -> 6 * segs^2 quads, projected onto unit sphere!
    # Clean box-projection UV: 3x2 grid of the 6 cube faces inside `uv_box` -> ZERO UV overlap, ZERO distortion!
    u0, u1, v0, v1 = uv_box
    cell_u = (u1 - u0) / 3.0
    cell_v = (v1 - v0) / 2.0
    pad_u = cell_u * 0.08
    pad_v = cell_v * 0.08

    # 6 cube faces: (normal, axis_u, axis_v, grid_col, grid_row)
    cube_faces = [
        (Vector((0, 0, 1)),  Vector((1, 0, 0)),  Vector((0, 1, 0)),  0, 0),
        (Vector((0, 0, -1)), Vector((-1, 0, 0)), Vector((0, 1, 0)),  1, 0),
        (Vector((1, 0, 0)),  Vector((0, 1, 0)),  Vector((0, 0, 1)),  2, 0),
        (Vector((-1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)),  0, 1),
        (Vector((0, 1, 0)),  Vector((-1, 0, 0)), Vector((0, 0, 1)),  1, 1),
        (Vector((0, -1, 0)), Vector((1, 0, 0)),  Vector((0, 0, 1)),  2, 1),
    ]

    # Deduplicate shared cube-corner/edge verts cleanly by quantized integer cube grid key!
    vert_cache = {}

    def get_vert(nrm, au, av, iu, iv):
        fu = -1.0 + 2.0 * (iu / float(segs))
        fv = -1.0 + 2.0 * (iv / float(segs))
        p_cube = nrm + au * fu + av * fv
        key = (round(p_cube.x * 1000), round(p_cube.y * 1000), round(p_cube.z * 1000))
        if key not in vert_cache:
            d = p_cube.normalized()
            # Optional taper for lower hemisphere (z < 0)
            tap = 1.0 + (taper_bottom - 1.0) * max(0.0, -d.z)
            local_p = Vector((d.x * rx * tap, d.y * ry * tap, d.z * rz + z_shift))
            v = bm.verts.new(xform @ local_p)
            vert_cache[key] = (v, d.z)
        return vert_cache[key]

    face_records = []
    for nrm, au, av, gc, gr in cube_faces:
        bu0 = u0 + gc * cell_u + pad_u
        bu1 = u0 + (gc + 1) * cell_u - pad_u
        bv0 = v0 + gr * cell_v + pad_v
        bv1 = v0 + (gr + 1) * cell_v - pad_v
        for iu in range(segs):
            for iv in range(segs):
                v00, z00 = get_vert(nrm, au, av, iu, iv)
                v10, z10 = get_vert(nrm, au, av, iu + 1, iv)
                v11, z11 = get_vert(nrm, au, av, iu + 1, iv + 1)
                v01, z01 = get_vert(nrm, au, av, iu, iv + 1)
                f = bm.faces.new((v00, v10, v11, v01))
                f.smooth = True

                luvs = [
                    (bu0 + (iu / segs) * (bu1 - bu0),       bv0 + (iv / segs) * (bv1 - bv0)),
                    (bu0 + ((iu + 1) / segs) * (bu1 - bu0), bv0 + (iv / segs) * (bv1 - bv0)),
                    (bu0 + ((iu + 1) / segs) * (bu1 - bu0), bv0 + ((iv + 1) / segs) * (bv1 - bv0)),
                    (bu0 + (iu / segs) * (bu1 - bu0),       bv0 + ((iv + 1) / segs) * (bv1 - bv0)),
                ]
                lfdata = []
                for zz in (z00, z10, z11, z01):
                    # tip_t in [0, 1] from bottom (-1) to top (+1)
                    tip_t = max(0.0, min(1.0, (zz + 1.0) * 0.5))
                    lfdata.append((tip_t, 0.0, part_id, tip_t))
                face_records.append((f, luvs, lfdata))

    return face_records


def create_sakura_flower_object(target_collection):
    """Create the closed, manifold 3D 5-petal sakura blossom positioned at the front-lower base of Ear_L."""
    # Exact placement derived from NormalPig head/ear measurements:
    #   Head surface near front-lower left ear junction: ~(0.290, -0.368, 0.778), normal ~(0.81, -0.32, 0.49)
    #   Ear_L frontmost tip: [0.3136, -0.4048, 0.9025]
    #   Eye_L center: [0.1508, -0.5234, 0.7027]
    # Place flower center snugly on the head surface at (0.290, -0.370, 0.785), facing outward/forward
    # toward the 3/4 camera (normal ~ normalize(0.76, -0.52, 0.39)), with receptacle stem embedded ~18mm into head!
    anchor = Vector((0.294, -0.376, 0.779))
    z_axis = Vector((0.72, -0.57, 0.39)).normalized()
    # Local +Y points generally upward-back so Petal 0 tucks cleanly under the front-lower lip of Ear_L
    up_hint = Vector((0.04, 0.12, 1.0)).normalized()
    x_axis = up_hint.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()

    flower_mat = Matrix((
        (x_axis.x, y_axis.x, z_axis.x, anchor.x),
        (x_axis.y, y_axis.y, z_axis.y, anchor.y),
        (x_axis.z, y_axis.z, z_axis.z, anchor.z),
        (0.0,      0.0,      0.0,      1.0),
    ))

    bm = bmesh.new()
    all_records = []

    # 1. Five notched cupped sakura petals (diameter ~0.214 m)
    # Phase rotated slightly so top petal nestles cleanly below Ear_L's front flap
    petal_band_specs = [
        (0.015, 0.155),
        (0.175, 0.315),
        (0.335, 0.475),
        (0.495, 0.635),
        (0.655, 0.795),
    ]
    phase_deg = 4.0
    for k in range(5):
        ang = math.radians(phase_deg + k * 72.0)
        # Subtle organic imbrication (staggered z-lift & tiny pitch/roll) so petals never z-fight
        z_off = 0.0024 * math.sin(k * 2.1) + 0.0045
        # Gentle backward sweep around the curved head (~13 deg cup hug!)
        pitch_hug = math.radians(-13.0 + 2.0 * math.cos(k * 1.7))
        roll_organic = math.radians(3.5 * math.sin(k * 2.3))

        p_rot = Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(pitch_hug, 4, "X") @ Matrix.Rotation(roll_organic, 4, "Y")
        p_trans = Matrix.Translation(Vector((0.0, 0.0, z_off)))
        p_xform = flower_mat @ p_trans @ p_rot

        v0, v1 = petal_band_specs[k]
        recs = _make_closed_quad_petal(
            bm, p_xform, k, v0, v1,
            length=0.098,      # radius ~0.109m -> diameter ~0.218m
            max_half_w=0.045,
            base_r=0.013,
            n_u=8,
            n_v=8,
        )
        all_records.extend(recs)

    # 2. Central receptacle dome + embedded stem (anchors all 5 petals & embeds ~20mm into head)
    rec_xform = flower_mat @ Matrix.Translation(Vector((0.0, 0.0, -0.005)))
    all_records.extend(_make_closed_quad_sphere_part(
        bm, rec_xform,
        rx=0.025, ry=0.025, rz=0.024,
        uv_box=(0.836, 0.905, 0.818, 0.985),
        part_id=0.67,
        taper_bottom=0.62,
        z_shift=0.0,
        segs=3,
    ))

    # 3. Center Stamen Bud Cluster (1 center bud + 5 radial pollen buds nestled delicately in the flower heart)
    stamen_specs = [
        (0.0, 0.0, 0.0175, 0.0098, 0.0098, 0.0098, 0.0, 0.0),
    ]
    for s_idx in range(5):
        s_ang = math.radians(phase_deg + 36.0 + s_idx * 72.0)
        r_ring = 0.0165
        sx = r_ring * math.cos(s_ang)
        sy = r_ring * math.sin(s_ang)
        stamen_specs.append((sx, sy, 0.0155, 0.0068, 0.0068, 0.0092, 24.0, math.degrees(s_ang)))

    su0, su1 = 0.916, 0.985
    sv0, sv1 = 0.818, 0.985
    scw = (su1 - su0) / 2.0
    sch = (sv1 - sv0) / 3.0
    for idx, (sx, sy, sz, rx, ry, rz, tilt_deg, rot_z_deg) in enumerate(stamen_specs):
        col_i = idx % 2
        row_i = idx // 2
        box = (
            su0 + col_i * scw + 0.003,
            su0 + (col_i + 1) * scw - 0.003,
            sv0 + row_i * sch + 0.004,
            sv0 + (row_i + 1) * sch - 0.004,
        )
        s_rot = Matrix.Rotation(math.radians(rot_z_deg), 4, "Z") @ Matrix.Rotation(math.radians(tilt_deg), 4, "Y")
        s_xform = flower_mat @ Matrix.Translation(Vector((sx, sy, sz))) @ s_rot
        all_records.extend(_make_closed_quad_sphere_part(
            bm, s_xform,
            rx=rx, ry=ry, rz=rz,
            uv_box=box,
            part_id=1.0,
            taper_bottom=0.58,
            z_shift=0.0,
            segs=2,
        ))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Create UV & FlowerData layers on bmesh before writing to Mesh
    uv_layer = bm.loops.layers.uv.new("UVMap")
    fl_layer = bm.loops.layers.float_color.new("FlowerData")

    for f, luvs, lfdata in all_records:
        for loop, uv_co, fd in zip(f.loops, luvs, lfdata):
            loop[uv_layer].uv = uv_co
            loop[fl_layer] = fd

    me = bpy.data.meshes.new("SakuraFlower_Temp")
    bm.to_mesh(me)
    bm.free()

    ob = bpy.data.objects.new("SakuraFlower_Temp", me)
    target_collection.objects.link(ob)

    # Rigid 1.0 skin weight to bone `Head`
    vg = ob.vertex_groups.new(name="Head")
    vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")

    return ob


# =============================================================================
# COLOR ATTRIBUTES (PartBase, PartMask, IslandMask, FlowerData)
# =============================================================================
def paint_body_color_attributes(ob):
    """Update Face-Corner Color Attributes (`PartBase`, `PartMask`, `IslandMask`, `FlowerData`) on the base pig."""
    me = ob.data
    parts = classify_islands(ob)

    snout_v = parts["snout"]["verts"]
    ear_l_v = parts["ear_l"]["verts"]
    ear_r_v = parts["ear_r"]["verts"]
    eye_v = parts["eye_l"]["verts"] | parts["eye_r"]["verts"]
    hoof_v = parts["hooves"]
    tail_v = parts["tail"]["verts"]

    old_mask_attr = me.color_attributes.get("PartMask")
    if old_mask_attr is None:
        raise RuntimeError("Source P001 mesh missing PartMask color attribute")

    orig_mask_data = [tuple(old_mask_attr.data[i].color) for i in range(len(old_mask_attr.data))]

    def ensure_attr(name):
        if name in me.color_attributes:
            me.color_attributes.remove(me.color_attributes[name])
        return me.color_attributes.new(name=name, type="FLOAT_COLOR", domain="CORNER")

    attr_base = ensure_attr("PartBase")
    attr_mask = ensure_attr("PartMask")
    attr_isl = ensure_attr("IslandMask")
    attr_flower = ensure_attr("FlowerData")

    # Quadrant D: Sakura Blossom Palette (linear RGBA where A = base roughness)
    col_coat = srgb_to_linear("#FCC3D4")[:3]        # Soft luminous sakura-pink coat
    col_snout = srgb_to_linear("#F289A7")[:3]       # Rosy-pink snout
    col_nostril = srgb_to_linear("#A84868")[:3]     # Deeper rose recessed nostrils
    col_eye = srgb_to_linear("#1A100D")[:3]         # Glossy dark button eyes
    col_hoof = srgb_to_linear("#4A2C23")[:3]        # Dark espresso-brown hooves

    for poly in me.polygons:
        v0 = poly.vertices[0]
        l0 = poly.loop_start
        om = orig_mask_data[l0]

        if v0 in eye_v:
            base = (*col_eye, 0.06)
            mask = (0.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in hoof_v:
            base = (*col_hoof, 0.34)
            mask = (0.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in snout_v:
            if om[1] > 0.5:
                base = (*col_snout, 0.30)
                mask = (0.0, 1.0, 0.0, 1.0)
            else:
                base = (*col_nostril, 0.56)
                mask = (0.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 0.0)
        elif v0 in ear_l_v:
            is_inner = om[2] > 0.5
            base = (*col_coat, 0.55 if is_inner else 0.52)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 1.0)
            isl = (0.0, 1.0, 0.0, 0.0)
        elif v0 in ear_r_v:
            is_inner = om[2] > 0.5
            base = (*col_coat, 0.55 if is_inner else 0.52)
            mask = (1.0, 0.0, 1.0 if is_inner else 0.0, 1.0)
            isl = (0.0, 0.0, 1.0, 0.0)
        elif v0 in tail_v:
            base = (*col_coat, 0.52)
            mask = (1.0, 0.0, 0.0, 1.0)
            isl = (0.0, 0.0, 0.0, 1.0)
        else:
            base = (*col_coat, 0.52)
            mask = (1.0, 0.0, 0.0, 1.0)
            isl = (1.0, 0.0, 0.0, 0.0)

        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            attr_base.data[li].color = base
            attr_mask.data[li].color = mask
            attr_isl.data[li].color = isl
            attr_flower.data[li].color = (0.0, 0.0, 0.0, 0.0)

    me.update()


def paint_flower_base_attrs(flower_ob):
    """Ensure Flower mesh has matching PartBase, PartMask, IslandMask before joining into SakuraBlossomPig_Mesh."""
    me = flower_ob.data
    col_petal_base = srgb_to_linear("#FCDCE6")[:3]
    for name, val in (
        ("PartBase", (*col_petal_base, 0.46)),
        ("PartMask", (0.0, 0.0, 0.0, 0.0)),
        ("IslandMask", (0.0, 0.0, 0.0, 0.0)),
    ):
        if name in me.color_attributes:
            me.color_attributes.remove(me.color_attributes[name])
        attr = me.color_attributes.new(name=name, type="FLOAT_COLOR", domain="CORNER")
        for i in range(len(attr.data)):
            attr.data[i].color = val
    me.update()


# =============================================================================
# SHADER NODE HELPERS (Crisp 2D-Tangent Sakura Blossom & Floating Petals)
# =============================================================================
def _math(nodes, links, op, a, b=None, clamp=False, loc=(0, 0)):
    n = nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    n.location = loc
    if isinstance(a, (int, float)):
        n.inputs[0].default_value = a
    else:
        links.new(a, n.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            n.inputs[1].default_value = b
        else:
            links.new(b, n.inputs[1])
    return n.outputs["Value"]


def _map_range(nodes, links, val_sock, fmin, fmax, tmin, tmax, smooth=True, clamp=True, loc=(0, 0)):
    mr = nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP" if smooth else "LINEAR"
    mr.clamp = clamp
    mr.inputs["From Min"].default_value = fmin
    mr.inputs["From Max"].default_value = fmax
    mr.inputs["To Min"].default_value = tmin
    mr.inputs["To Max"].default_value = tmax
    mr.location = loc
    links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def _mix_rgba(nodes, links, fac_sock, col_a_sock, col_b, loc=(0, 0)):
    m = nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.clamp_factor = True
    m.location = loc
    links.new(fac_sock, m.inputs["Factor"])
    links.new(col_a_sock, m.inputs["A"])
    if isinstance(col_b, tuple):
        m.inputs["B"].default_value = col_b
    else:
        links.new(col_b, m.inputs["B"])
    return m.outputs["Result"]


def _add_ellipsoid_mask(nodes, links, pos_sock, center, radii, edge_in=0.2, edge_out=1.0, strength=1.0, loc=(0, 0)):
    x0, y0 = loc
    sub = nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = center
    sub.location = (x0, y0)
    links.new(pos_sock, sub.inputs[0])

    mul = nodes.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = (1.0 / radii[0], 1.0 / radii[1], 1.0 / radii[2])
    mul.location = (x0 + 160, y0)
    links.new(sub.outputs["Vector"], mul.inputs[0])

    ln = nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    ln.location = (x0 + 320, y0)
    links.new(mul.outputs["Vector"], ln.inputs[0])

    return _map_range(nodes, links, ln.outputs["Value"], edge_in, edge_out, strength, 0.0, smooth=True, loc=(x0 + 480, y0))


def _project_to_tangent_uv(nodes, links, pos_sock, center, u_axis, v_axis, n_axis, max_depth=0.14):
    """Project 3D object position onto a local tangent plane (u, v) with depth fade along n_axis."""
    sub = nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = center
    links.new(pos_sock, sub.inputs[0])

    def dot_axis(ax):
        d = nodes.new("ShaderNodeVectorMath")
        d.operation = "DOT_PRODUCT"
        d.inputs[1].default_value = tuple(ax)
        links.new(sub.outputs["Vector"], d.inputs[0])
        return d.outputs["Value"]

    u = dot_axis(u_axis)
    v = dot_axis(v_axis)
    n = dot_axis(n_axis)
    abs_n = _math(nodes, links, "ABSOLUTE", n)
    depth_mask = _map_range(nodes, links, abs_n, max_depth * 0.55, max_depth, 1.0, 0.0, smooth=True)
    return u, v, depth_mask


def _notched_petal_mask_uv(nodes, links, u_sock, v_sock, R, lobe_u=0.58, lobe_v=0.118,
                           a_rad=0.375, b_rad=0.148, tilt_deg=14.0):
    """Evaluate a crisp sakura petal (with iconic outer heart-notch) in local (u=length, v=width) coords."""
    # Mirror v -> abs(v) so two symmetric tilted ellipse lobes form an exact obcordate notched sakura petal!
    v_abs = _math(nodes, links, "ABSOLUTE", v_sock)
    du = _math(nodes, links, "SUBTRACT", u_sock, lobe_u * R)
    dv = _math(nodes, links, "SUBTRACT", v_abs, lobe_v * R)

    ct = math.cos(math.radians(tilt_deg))
    st = math.sin(math.radians(tilt_deg))
    # Rotate (du, dv) by -tilt_deg
    ru = _math(nodes, links, "ADD", _math(nodes, links, "MULTIPLY", du, ct), _math(nodes, links, "MULTIPLY", dv, st))
    rv = _math(nodes, links, "SUBTRACT", _math(nodes, links, "MULTIPLY", dv, ct), _math(nodes, links, "MULTIPLY", du, st))

    su = _math(nodes, links, "DIVIDE", ru, a_rad * R)
    sv = _math(nodes, links, "DIVIDE", rv, b_rad * R)
    d2 = _math(nodes, links, "ADD", _math(nodes, links, "MULTIPLY", su, su), _math(nodes, links, "MULTIPLY", sv, sv))
    dist = _math(nodes, links, "SQRT", d2)
    return _map_range(nodes, links, dist, 0.88, 1.00, 1.0, 0.0, smooth=True)


def _add_flank_sakura_blossom(nodes, links, pos_sock, center, normal_vec, radius=0.068, phase_deg=18.0):
    """Paint a crisp 5-petal notched sakura blossom + tiny deeper-pink center on a flank surface."""
    n_ax = Vector(normal_vec).normalized()
    up = Vector((0.0, 0.0, 1.0))
    u_ax = up.cross(n_ax).normalized()
    v_ax = n_ax.cross(u_ax).normalized()

    u, v, dmask = _project_to_tangent_uv(nodes, links, pos_sock, center, u_ax, v_ax, n_ax, max_depth=0.14)

    # Polar (r, theta)
    r = _math(nodes, links, "SQRT", _math(nodes, links, "ADD",
              _math(nodes, links, "MULTIPLY", u, u), _math(nodes, links, "MULTIPLY", v, v)))
    theta = _math(nodes, links, "ARCTAN2", v, u)

    # Fold theta modulo 2*pi/5 centered at 0:
    # phi = mod(theta - phase + pi/5 + 2*pi, 2*pi/5) - pi/5
    sector = 2.0 * math.pi / 5.0
    th_shift = _math(nodes, links, "ADD", theta, 2.0 * math.pi + sector * 0.5 - math.radians(phase_deg))
    th_mod = _math(nodes, links, "MODULO", th_shift, sector)
    phi = _math(nodes, links, "SUBTRACT", th_mod, sector * 0.5)

    p_u = _math(nodes, links, "MULTIPLY", r, _math(nodes, links, "COSINE", phi))
    p_v = _math(nodes, links, "MULTIPLY", r, _math(nodes, links, "SINE", phi))

    petals_raw = _notched_petal_mask_uv(nodes, links, p_u, p_v, radius,
                                        lobe_u=0.59, lobe_v=0.115, a_rad=0.37, b_rad=0.150, tilt_deg=15.0)
    petals_mask = _math(nodes, links, "MULTIPLY", petals_raw, dmask, clamp=True)

    # Tiny deeper rose center dot
    center_raw = _map_range(nodes, links, r, radius * 0.10, radius * 0.16, 1.0, 0.0, smooth=True)
    center_mask = _math(nodes, links, "MULTIPLY", center_raw, dmask, clamp=True)
    return petals_mask, center_mask


def _add_flank_floating_petal(nodes, links, pos_sock, center, normal_vec, length=0.032, angle_deg=30.0):
    """Paint one crisp drifting sakura petal (with cute outer notch) on a flank surface."""
    n_ax = Vector(normal_vec).normalized()
    up = Vector((0.0, 0.0, 1.0))
    u_ax = up.cross(n_ax).normalized()
    v_ax = n_ax.cross(u_ax).normalized()

    u, v, dmask = _project_to_tangent_uv(nodes, links, pos_sock, center, u_ax, v_ax, n_ax, max_depth=0.14)

    # Rotate (u, v) by angle_deg and shift origin slightly so petal center sits at `center`
    ca = math.cos(math.radians(angle_deg))
    sa = math.sin(math.radians(angle_deg))
    ru = _math(nodes, links, "ADD", _math(nodes, links, "MULTIPLY", u, ca), _math(nodes, links, "MULTIPLY", v, sa))
    rv = _math(nodes, links, "SUBTRACT", _math(nodes, links, "MULTIPLY", v, ca), _math(nodes, links, "MULTIPLY", u, sa))
    ru_shifted = _math(nodes, links, "ADD", ru, 0.56 * length)

    raw = _notched_petal_mask_uv(nodes, links, ru_shifted, rv, length,
                                 lobe_u=0.58, lobe_v=0.115, a_rad=0.40, b_rad=0.175, tilt_deg=13.0)
    return _math(nodes, links, "MULTIPLY", raw, dmask, clamp=True)


def build_sakura_blossom_lookdev_material():
    """Create 100% 3D Object-coordinate + Color-Attribute Principled BSDF shader for Quadrant D: Sakura Blossom."""
    mat = bpy.data.materials.new(name="M_SakuraBlossomPig_Lookdev")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.location = (2400, 100)

    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1600, 0)
    pos_sock = tex_coord.outputs["Object"]

    attr_base = nodes.new("ShaderNodeAttribute")
    attr_base.attribute_name = "PartBase"
    attr_mask = nodes.new("ShaderNodeAttribute")
    attr_mask.attribute_name = "PartMask"
    attr_isl = nodes.new("ShaderNodeAttribute")
    attr_isl.attribute_name = "IslandMask"
    attr_flower = nodes.new("ShaderNodeAttribute")
    attr_flower.attribute_name = "FlowerData"

    sep_mask = nodes.new("ShaderNodeSeparateColor")
    links.new(attr_mask.outputs["Color"], sep_mask.inputs["Color"])
    sep_isl = nodes.new("ShaderNodeSeparateColor")
    links.new(attr_isl.outputs["Color"], sep_isl.inputs["Color"])
    sep_fl = nodes.new("ShaderNodeSeparateColor")
    links.new(attr_flower.outputs["Color"], sep_fl.inputs["Color"])

    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    links.new(pos_sock, sep_xyz.inputs["Vector"])
    abs_x = _math(nodes, links, "ABSOLUTE", sep_xyz.outputs["X"])

    # Symmetric XYZ (abs(X), Y, Z) for cheeks, inner ears, smile crease
    comb_sym = nodes.new("ShaderNodeCombineXYZ")
    links.new(abs_x, comb_sym.inputs["X"])
    links.new(sep_xyz.outputs["Y"], comb_sym.inputs["Y"])
    links.new(sep_xyz.outputs["Z"], comb_sym.inputs["Z"])

    # =========================================================================
    # 1. SOFT LUMINOUS SAKURA-PINK COAT + CREAMY-BLUSH BELLY FADE
    # =========================================================================
    coat_noise = nodes.new("ShaderNodeTexNoise")
    coat_noise.inputs["Scale"].default_value = 7.5
    coat_noise.inputs["Detail"].default_value = 3.0
    links.new(pos_sock, coat_noise.inputs["Vector"])

    coat_var = _map_range(nodes, links, coat_noise.outputs["Fac"], 0.28, 0.72, 0.0, 0.22)
    coat_var_fac = _math(nodes, links, "MULTIPLY", coat_var, sep_mask.outputs["Red"], clamp=True)
    col_cur = _mix_rgba(nodes, links, coat_var_fac, attr_base.outputs["Color"], srgb_to_linear("#FBD3DF"))

    # Delicate creamy-blush belly & lower-chest fade (#FDE6ED) on body
    belly_z = _map_range(nodes, links, sep_xyz.outputs["Z"], 0.22, 0.46, 0.85, 0.0, smooth=True)
    # Also softly brighten under-chin / lower chest area
    chin_blush = _add_ellipsoid_mask(
        nodes, links, comb_sym.outputs["Vector"],
        center=(0.0, -0.34, 0.34), radii=(0.24, 0.24, 0.18),
        edge_in=0.15, edge_out=1.0, strength=0.68,
    )
    belly_comb = _math(nodes, links, "MAXIMUM", belly_z, chin_blush, clamp=True)
    belly_fac = _math(nodes, links, "MULTIPLY", belly_comb, sep_isl.outputs["Red"], clamp=True)
    col_cur = _mix_rgba(nodes, links, belly_fac, col_cur, srgb_to_linear("#FDE6ED"))

    # Subtle gentle top-crown luminous highlight (very soft sakura glow on forehead/back)
    top_z = _map_range(nodes, links, sep_xyz.outputs["Z"], 0.68, 0.94, 0.0, 0.24, smooth=True)
    top_fac = _math(nodes, links, "MULTIPLY", top_z, sep_isl.outputs["Red"], clamp=True)
    col_cur = _mix_rgba(nodes, links, top_fac, col_cur, srgb_to_linear("#FDDCE6"))

    # =========================================================================
    # 2. ROSY SAKURA CHEEK BLUSH (Soft airbrushed oval below each eye)
    # =========================================================================
    cheek_mask = _add_ellipsoid_mask(
        nodes, links, comb_sym.outputs["Vector"],
        center=(0.198, -0.462, 0.576),
        radii=(0.088, 0.095, 0.056),
        edge_in=0.10, edge_out=1.00, strength=0.72,
    )
    cheek_fac = _math(nodes, links, "MULTIPLY", cheek_mask, sep_isl.outputs["Red"], clamp=True)
    col_cur = _mix_rgba(nodes, links, cheek_fac, col_cur, srgb_to_linear("#F48DA9"))

    # =========================================================================
    # 3. SAKURA BLOSSOM + FLOATING PETALS ON BOTH FLANKS (+X & -X)
    # =========================================================================
    # Foreground (+X) flank matching Quadrant D:
    # Positioned so the entire 5-petal sakura blossom + drifting petals read clearly in BOTH 3/4 Hero & Side views!
    bl_L_petals, bl_L_center = _add_flank_sakura_blossom(
        nodes, links, pos_sock,
        center=(0.320, 0.215, 0.548),
        normal_vec=(0.95, 0.24, 0.19),
        radius=0.076,
        phase_deg=22.0,
    )
    float_L_specs = [
        # (center, normal, length, angle_deg)
        ((0.335, 0.115, 0.505), (0.99, 0.08, 0.10), 0.042, 132.0),   # mid-front drifting petal
        ((0.333, 0.145, 0.402), (0.98, 0.12, -0.15), 0.048, -140.0), # prominent lower-mid drifting petal
        ((0.308, 0.275, 0.430), (0.91, 0.40, -0.10), 0.042, -38.0),  # rear-hip drifting petal
        ((0.314, 0.220, 0.332), (0.92, 0.27, -0.28), 0.036, 162.0),  # lower-hip drifting petal
        ((0.332, 0.055, 0.435), (0.99, -0.02, -0.05), 0.032, 68.0),  # delicate forward-most petal
    ]
    petals_L = bl_L_petals
    for cen, nrm, ln, ang in float_L_specs:
        pm = _add_flank_floating_petal(nodes, links, pos_sock, cen, nrm, length=ln, angle_deg=ang)
        petals_L = _math(nodes, links, "MAXIMUM", petals_L, pm, clamp=True)

    # Opposite (-X) flank: matching graceful 5-petal blossom + 4 drifting petals for 360-degree Roblox charm!
    bl_R_petals, bl_R_center = _add_flank_sakura_blossom(
        nodes, links, pos_sock,
        center=(-0.320, 0.215, 0.548),
        normal_vec=(-0.95, 0.24, 0.19),
        radius=0.074,
        phase_deg=-20.0,
    )
    float_R_specs = [
        ((-0.335, 0.115, 0.505), (-0.99, 0.08, 0.10), 0.040, 48.0),
        ((-0.333, 0.145, 0.402), (-0.98, 0.12, -0.15), 0.046, -38.0),
        ((-0.308, 0.275, 0.430), (-0.91, 0.40, -0.10), 0.040, -142.0),
        ((-0.314, 0.220, 0.332), (-0.92, 0.27, -0.28), 0.034, 18.0),
    ]
    petals_R = bl_R_petals
    for cen, nrm, ln, ang in float_R_specs:
        pm = _add_flank_floating_petal(nodes, links, pos_sock, cen, nrm, length=ln, angle_deg=ang)
        petals_R = _math(nodes, links, "MAXIMUM", petals_R, pm, clamp=True)

    flank_petals_all = _math(nodes, links, "MAXIMUM", petals_L, petals_R, clamp=True)
    flank_petals_fac = _math(nodes, links, "MULTIPLY", flank_petals_all, sep_isl.outputs["Red"], clamp=True)
    col_cur = _mix_rgba(nodes, links, flank_petals_fac, col_cur, srgb_to_linear("#EE7DA1"))

    flank_centers_all = _math(nodes, links, "MAXIMUM", bl_L_center, bl_R_center, clamp=True)
    flank_centers_fac = _math(nodes, links, "MULTIPLY", flank_centers_all, sep_isl.outputs["Red"], clamp=True)
    col_cur = _mix_rgba(nodes, links, flank_centers_fac, col_cur, srgb_to_linear("#D24B78"))

    # =========================================================================
    # 4. EARS (Warm Pink Inner Ear Pocket + Soft Sakura Outer Ear Blush)
    # =========================================================================
    sub_ear_in = nodes.new("ShaderNodeVectorMath")
    sub_ear_in.operation = "SUBTRACT"
    sub_ear_in.inputs[1].default_value = (0.235, -0.280, 0.875)
    links.new(comb_sym.outputs["Vector"], sub_ear_in.inputs[0])

    len_ear_in = nodes.new("ShaderNodeVectorMath")
    len_ear_in.operation = "LENGTH"
    links.new(sub_ear_in.outputs["Vector"], len_ear_in.inputs[0])

    mr_ear_in = _map_range(nodes, links, len_ear_in.outputs["Value"], 0.02, 0.18, 0.92, 0.55)
    ear_in_fac = _math(nodes, links, "MULTIPLY", mr_ear_in, sep_mask.outputs["Blue"], clamp=True)
    col_cur = _mix_rgba(nodes, links, ear_in_fac, col_cur, srgb_to_linear("#EB93AC"))

    # Slightly deeper warm rose right inside ear crease
    mr_ear_deep = _map_range(nodes, links, len_ear_in.outputs["Value"], 0.00, 0.11, 0.45, 0.0)
    ear_deep_fac = _math(nodes, links, "MULTIPLY", mr_ear_deep, sep_mask.outputs["Blue"], clamp=True)
    col_cur = _mix_rgba(nodes, links, ear_deep_fac, col_cur, srgb_to_linear("#DF7897"))

    # Soft rosy tip tint on upper/outer ears matching Quadrant D
    ear_outer_any = _math(nodes, links, "MAXIMUM", sep_isl.outputs["Green"], sep_isl.outputs["Blue"], clamp=True)
    inv_inner = _math(nodes, links, "SUBTRACT", 1.0, sep_mask.outputs["Blue"], clamp=True)
    ear_out_mask = _math(nodes, links, "MULTIPLY", ear_outer_any, inv_inner, clamp=True)
    ear_tip_z = _map_range(nodes, links, sep_xyz.outputs["Z"], 0.86, 0.99, 0.0, 0.30, smooth=True)
    ear_tip_fac = _math(nodes, links, "MULTIPLY", ear_tip_z, ear_out_mask, clamp=True)
    col_cur = _mix_rgba(nodes, links, ear_tip_fac, col_cur, srgb_to_linear("#F6A4BC"))

    # =========================================================================
    # 5. SNOUT SOFT DEPTH GRADIENT & SMILE CREASE ACCENT
    # =========================================================================
    mr_snout_y = _map_range(nodes, links, sep_xyz.outputs["Y"], -0.600, -0.535, 0.0, 0.36)
    snout_rim_fac = _math(nodes, links, "MULTIPLY", mr_snout_y, sep_mask.outputs["Green"], clamp=True)
    col_cur = _mix_rgba(nodes, links, snout_rim_fac, col_cur, srgb_to_linear("#DE6C8F"))

    # Cute subtle warm rose smile crease accent directly inside the carved smile groove
    mul_x2 = _math(nodes, links, "MULTIPLY", abs_x, abs_x)
    ma_curve = nodes.new("ShaderNodeMath")
    ma_curve.operation = "MULTIPLY_ADD"
    ma_curve.inputs[1].default_value = 5.74
    ma_curve.inputs[2].default_value = 0.470
    links.new(mul_x2, ma_curve.inputs[0])

    sub_dz = _math(nodes, links, "SUBTRACT", sep_xyz.outputs["Z"], ma_curve.outputs["Value"])
    sub_dy_sm = _math(nodes, links, "SUBTRACT", sep_xyz.outputs["Y"], -0.508)
    comb_sm = nodes.new("ShaderNodeCombineXYZ")
    links.new(abs_x, comb_sm.inputs["X"])
    links.new(sub_dy_sm, comb_sm.inputs["Y"])
    links.new(sub_dz, comb_sm.inputs["Z"])

    scale_sm = nodes.new("ShaderNodeVectorMath")
    scale_sm.operation = "MULTIPLY"
    scale_sm.inputs[1].default_value = (1.0 / 0.056, 1.0 / 0.050, 1.0 / 0.011)
    links.new(comb_sm.outputs["Vector"], scale_sm.inputs[0])

    len_sm = nodes.new("ShaderNodeVectorMath")
    len_sm.operation = "LENGTH"
    links.new(scale_sm.outputs["Vector"], len_sm.inputs[0])

    map_sm = _map_range(nodes, links, len_sm.outputs["Value"], 0.0, 1.0, 0.55, 0.0)
    mul_sm = _math(nodes, links, "MULTIPLY", map_sm, sep_isl.outputs["Red"], clamp=True)
    col_cur = _mix_rgba(nodes, links, mul_sm, col_cur, srgb_to_linear("#C96584"))

    # =========================================================================
    # 6. 3D SAKURA BLOSSOM SHADER (Driven by FlowerData attribute!)
    #    FlowerData.B: 0.0 = Pig, 0.33 = Petal, 0.67 = Calyx/Receptacle, 1.0 = Stamen Bud
    # =========================================================================
    # Masks for flower subparts
    is_flower = _map_range(nodes, links, sep_fl.outputs["Blue"], 0.10, 0.20, 0.0, 1.0, smooth=False)
    is_calyx = _map_range(nodes, links, sep_fl.outputs["Blue"], 0.50, 0.58, 0.0, 1.0, smooth=False)
    is_stamen = _map_range(nodes, links, sep_fl.outputs["Blue"], 0.82, 0.90, 0.0, 1.0, smooth=False)

    # Petal color: smooth gradient from deeper rosy-pink base (#E86A92) to soft pale sakura-pink tips (#FCDCE6)
    # with subtle delicate deeper rose midline vein tint near the base!
    petal_grad_t = _map_range(nodes, links, sep_fl.outputs["Red"], 0.06, 0.82, 0.0, 1.0, smooth=True)
    petal_col_node = nodes.new("ShaderNodeMix")
    petal_col_node.data_type = "RGBA"
    petal_col_node.clamp_factor = True
    petal_col_node.inputs["A"].default_value = srgb_to_linear("#E86A92")
    petal_col_node.inputs["B"].default_value = srgb_to_linear("#FCDCE6")
    links.new(petal_grad_t, petal_col_node.inputs["Factor"])

    # Delicate rosy inner petal blush / center vein near base (t < 0.55)
    vein_t = _math(nodes, links, "MULTIPLY",
                   sep_fl.outputs["Green"],
                   _map_range(nodes, links, sep_fl.outputs["Red"], 0.15, 0.68, 0.38, 0.0, smooth=True),
                   clamp=True)
    petal_col = _mix_rgba(nodes, links, vein_t, petal_col_node.outputs["Result"], srgb_to_linear("#DE5983"))

    # Calyx/receptacle: warm deep sakura rose (#E05A84)
    fl_col = _mix_rgba(nodes, links, is_calyx, petal_col, srgb_to_linear("#E05A84"))

    # Stamen buds: rosy base (#E05A84) -> warm cream-gold pollen tips (#FCE2A6)
    stamen_tip = _map_range(nodes, links, attr_flower.outputs["Alpha"], 0.25, 0.78, 0.0, 1.0, smooth=True)
    stamen_col_node = nodes.new("ShaderNodeMix")
    stamen_col_node.data_type = "RGBA"
    stamen_col_node.clamp_factor = True
    stamen_col_node.inputs["A"].default_value = srgb_to_linear("#E05A84")
    stamen_col_node.inputs["B"].default_value = srgb_to_linear("#FCE2A6")
    links.new(stamen_tip, stamen_col_node.inputs["Factor"])

    fl_col = _mix_rgba(nodes, links, is_stamen, fl_col, stamen_col_node.outputs["Result"])

    # Blend flower shader over pig shader cleanly via is_flower
    col_final = _mix_rgba(nodes, links, is_flower, col_cur, fl_col)
    links.new(col_final, bsdf.inputs["Base Color"])

    # =========================================================================
    # 7. ROUGHNESS & PLUSH SUBSURFACE
    # =========================================================================
    noise_r = nodes.new("ShaderNodeTexNoise")
    noise_r.inputs["Scale"].default_value = 28.0
    noise_r.inputs["Detail"].default_value = 4.0
    links.new(pos_sock, noise_r.inputs["Vector"])

    map_nr = _map_range(nodes, links, noise_r.outputs["Fac"], 0.25, 0.75, -0.030, +0.030, smooth=False)
    mul_nr = _math(nodes, links, "MULTIPLY", map_nr, sep_mask.outputs["Red"])
    pig_rough = _math(nodes, links, "ADD", attr_base.outputs["Alpha"], mul_nr, clamp=True)

    # Flower roughness: soft silky petals ~0.46, cream stamen tips ~0.36
    fl_rough_mix = nodes.new("ShaderNodeMix")
    fl_rough_mix.data_type = "FLOAT"
    fl_rough_mix.clamp_factor = True
    fl_rough_mix.inputs["A"].default_value = 0.46
    fl_rough_mix.inputs["B"].default_value = 0.36
    links.new(is_stamen, fl_rough_mix.inputs["Factor"])

    final_rough = nodes.new("ShaderNodeMix")
    final_rough.data_type = "FLOAT"
    final_rough.clamp_factor = True
    links.new(is_flower, final_rough.inputs["Factor"])
    links.new(pig_rough, final_rough.inputs["A"])
    links.new(fl_rough_mix.outputs["Result"], final_rough.inputs["B"])
    links.new(final_rough.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.5
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5

    sss_mask = _math(nodes, links, "MAXIMUM", sep_mask.outputs["Red"], is_flower, clamp=True)
    mul_sss = _math(nodes, links, "MULTIPLY", sss_mask, 0.08)
    if "Subsurface Weight" in bsdf.inputs:
        links.new(mul_sss, bsdf.inputs["Subsurface Weight"])
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.015

    return mat


def build_sakura_blossom_pig():
    if not os.path.exists(SRC_BLEND):
        raise FileNotFoundError(f"Read-only P001 base blend not found: {SRC_BLEND}")

    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)

    for col in list(bpy.data.collections):
        if "ref" in col.name.lower():
            for o in list(col.all_objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(col)

    pig_col = bpy.data.collections.get("NormalPig")
    if pig_col:
        pig_col.name = "SakuraBlossomPig"
    else:
        pig_col = bpy.context.scene.collection

    ob = bpy.data.objects["NormalPig_Mesh"]
    ob.name = "SakuraBlossomPig_Mesh"
    ob.data.name = "SakuraBlossomPig_Mesh"

    arm = bpy.data.objects["NormalPig_Armature"]
    arm.name = "SakuraBlossomPig_Armature"
    arm.data.name = "SakuraBlossomPig_Armature"

    for act in bpy.data.actions:
        if hasattr(act, "slots"):
            for sl in act.slots:
                if "NormalPig" in sl.name_display:
                    sl.name_display = sl.name_display.replace("NormalPig", "SakuraBlossomPig")

    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    for m in ob.modifiers:
        if m.type == "ARMATURE":
            m.object = arm

    # Clear old materials and images
    ob.data.materials.clear()
    for m in list(bpy.data.materials):
        m.use_fake_user = False
        bpy.data.materials.remove(m, do_unlink=True)
    for im in list(bpy.data.images):
        bpy.data.images.remove(im, do_unlink=True)

    # 1. Paint body Color Attributes & remap base pig UVs to U in [0.01, 0.80]
    paint_body_color_attributes(ob)
    remap_body_uvs(ob, u_range=(0.01, 0.80), v_range=(0.01, 0.99))

    # 2. Build 3D 5-petal sakura blossom (UVs in U in [0.83, 0.99], weighted 1.0 to `Head`)
    flower_ob = create_sakura_flower_object(pig_col)
    paint_flower_base_attrs(flower_ob)
    flower_tris = sum(len(p.vertices) - 2 for p in flower_ob.data.polygons)
    flower_verts = len(flower_ob.data.vertices)

    # 3. Join 3D sakura flower cleanly into SakuraBlossomPig_Mesh
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    flower_ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    with bpy.context.temp_override(
        active_object=ob,
        object=ob,
        selected_objects=[ob, flower_ob],
        selected_editable_objects=[ob, flower_ob],
    ):
        r = bpy.ops.object.join()
        if r != {"FINISHED"}:
            raise RuntimeError(f"Failed to join sakura flower into pig mesh: {r}")

    # Clean up unused mesh datablock from joined temp object
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)

    # Ensure single lookdev material assigned to all polygons
    mat = build_sakura_blossom_lookdev_material()
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    if ob.data.polygons:
        ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))

    # Verify rest-pose bounds & UV ranges
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    pts = [v.co for v in ob.data.vertices]
    dims = [round(max(p[k] for p in pts) - min(p[k] for p in pts), 4) for k in range(3)]
    min_z = round(min(p.z for p in pts), 4)
    max_z = round(max(p.z for p in pts), 4)
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)

    uv_data = ob.data.uv_layers.active.data
    u_vals = [d.uv.x for d in uv_data]
    v_vals = [d.uv.y for d in uv_data]

    arm.data.pose_position = "POSE"
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

    info = {
        "ok": True,
        "saved": OUT_BLEND,
        "mesh": ob.name,
        "armature": arm.name,
        "verts_total": len(ob.data.vertices),
        "tris_total": tris,
        "flower_verts": flower_verts,
        "flower_tris": flower_tris,
        "dims_rest_m": dims,
        "min_z_rest": min_z,
        "max_z_rest": max_z,
        "uv_range": [round(min(u_vals), 4), round(max(u_vals), 4), round(min(v_vals), 4), round(max(v_vals), 4)],
        "uv_maps": [u.name for u in ob.data.uv_layers],
        "color_attrs": [a.name for a in ob.data.color_attributes],
        "materials": [m.name for m in ob.data.materials],
        "bones": len(arm.data.bones),
        "actions": sorted(a.name for a in bpy.data.actions),
    }
    print("@@BUILD@@" + json.dumps(info))
    return ob, arm


def render_preview_sheet(ob, arm, out_path):
    """Render a fast 6-panel Cycles GPU preview:
       Row 1: 3/4 Hero | Flower Close-up | Left Flank (+X)
       Row 2: Front    | Right Flank (-X)| HappyHop f17 (Ear_L clip check!)
    """
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            gpus = [d for d in prefs.devices if d.type != "CPU"]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type != "CPU"
                sc.cycles.device = "GPU"
                break
        except Exception:
            pass

    sc.cycles.samples = 40
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 512
    sc.render.resolution_y = 512
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    try:
        sc.view_settings.view_transform = "Khronos PBR Neutral"
    except TypeError:
        sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.16

    world = bpy.data.worlds.new("_PreviewWorld")
    sc.world = world
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = srgb_to_linear("#E6EAEF")
    bg.inputs["Strength"].default_value = 0.62

    lcol = bpy.data.collections.new("_PreviewStudio")
    sc.collection.children.link(lcol)

    def add_area(name, loc, target, energy, size, color=(1.0, 0.99, 0.97)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.shape = "DISK"
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        lcol.objects.link(lo)

    add_area("Key", (+1.9, -2.3, 2.4), (0, 0, 0.50), 220, 2.0, (1.0, 0.985, 0.97))
    add_area("Fill", (-2.4, -1.7, 1.4), (0, 0, 0.48), 110, 2.5, (0.96, 0.98, 1.0))
    add_area("Rim", (-0.5, +2.4, 2.1), (0, 0, 0.52), 140, 2.0, (1.0, 0.97, 0.96))

    cam_d = bpy.data.cameras.new("_PrevCam")
    cam_d.lens = 58.0
    cam = bpy.data.objects.new("_PrevCam", cam_d)
    lcol.objects.link(cam)
    sc.camera = cam

    views = [
        # (name, cam_loc, aim, pose_mode, action_name, frame)
        ("Hero34",      (+1.75, -1.72, 0.90), (0.0, -0.05, 0.49), "REST", None, 1),
        ("FlowerClose", (+0.90, -0.82, 1.04), (0.27, -0.35, 0.80), "REST", None, 1),
        ("LeftFlank",   (+2.25, +0.02, 0.56), (0.0, +0.02, 0.50), "REST", None, 1),
        ("Front",       (0.0,   -2.18, 0.62), (0.0, -0.05, 0.50), "REST", None, 1),
        ("Idle47",      (+0.98, -0.88, 1.06), (0.26, -0.35, 0.80), "POSE", "Idle", 47),
        ("Walk03",      (+0.98, -0.88, 1.06), (0.26, -0.35, 0.80), "POSE", "Walk", 3),
    ]

    imgs = []
    tmp_dir = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(tmp_dir, exist_ok=True)
    for name, loc, aim, pmode, act_name, frm in views:
        arm.data.pose_position = pmode
        if pmode == "POSE" and act_name:
            if arm.animation_data:
                for tr in arm.animation_data.nla_tracks:
                    tr.mute = True
                act = bpy.data.actions[act_name]
                arm.animation_data.action = act
                if hasattr(act, "slots") and len(act.slots) > 0:
                    arm.animation_data.action_slot = act.slots[0]
            sc.frame_set(frm)
        bpy.context.view_layer.update()

        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(aim) - cam.location).normalized().to_track_quat("-Z", "Y").to_euler()
        vp = os.path.join(tmp_dir, f"_tmp_{name}.png")
        sc.render.filepath = vp
        bpy.ops.render.render(write_still=True)

        im = bpy.data.images.load(vp, check_existing=False)
        im.colorspace_settings.name = "Non-Color"
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        imgs.append(buf.reshape(h, w, 4)[::-1, :, :3].copy())
        bpy.data.images.remove(im)
        os.remove(vp)

    H, W = 512, 512
    sheet = np.zeros((H * 2, W * 3, 3), dtype=np.float32)
    for idx, arr in enumerate(imgs):
        r, c = divmod(idx, 3)
        sheet[r * H:(r + 1) * H, c * W:(c + 1) * W] = arr

    out_rgba = np.ones((H * 2, W * 3, 4), dtype=np.float32)
    out_rgba[..., :3] = np.clip(sheet[::-1], 0.0, 1.0)
    out_im = bpy.data.images.new("_PrevSheet", W * 3, H * 2, alpha=False, is_data=True)
    out_im.colorspace_settings.name = "Non-Color"
    out_im.pixels.foreach_set(out_rgba.ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)
    print("@@PREVIEW@@", out_path)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--preview-render", default=None)
    args = p.parse_args(argv)

    ob, arm = build_sakura_blossom_pig()
    if args.preview_render:
        render_preview_sheet(ob, arm, args.preview_render)


if __name__ == "__main__":
    main()
