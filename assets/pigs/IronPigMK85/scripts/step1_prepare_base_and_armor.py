"""Step 1 (V3 — Clean Architectural Hard-Surface Low-Poly Sculpting):
Non-destructively preserves the original pig (Mesh_0) inside `01_Base_Pig` and builds
clean, chunky, beveled, symmetrical Iron Man MK 85 low-poly armor matching ALL 4 VIEWS
of the reference turnaround (Front 3/4, Front, Side, Back):

KEY UPGRADE OVER RAW RAY-PROJECTION:
  Every armor plate is sculpted on a smooth mathematical envelope fitted to BasePig_LowPoly
  with `max(smooth_r, bvh_pig_r + clearance)` + Laplacian relaxation -> ZERO crumpled foil,
  ZERO floating sticks, ZERO jagged cheek shards, ZERO dents — pure crisp Iron Man MK 85
  large-facet hard-surface geometry!

Exact 10 collections:
  01_Base_Pig, 02_Arc_Reactor, 03_Chest_Armor, 04_Body_Armor, 05_Leg_Armor,
  06_Helmet, 07_Nanotech_Blades, 08_Nanotech_Particles, 09_Energy_VFX, 10_Animation_Controls
"""
import os
import math
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

OUT_DIR = r"D:\ModelPigHappyPigFarm\IronPigMK85_Special"
TEX_DIR = os.path.join(OUT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)
V2_ARMOR_BLEND = os.path.join(OUT_DIR, "IronPigMK85_V2_Armored.blend")

COLLECTION_NAMES = [
    "01_Base_Pig",
    "02_Arc_Reactor",
    "03_Chest_Armor",
    "04_Body_Armor",
    "05_Leg_Armor",
    "06_Helmet",
    "07_Nanotech_Blades",
    "08_Nanotech_Particles",
    "09_Energy_VFX",
    "10_Animation_Controls",
]


def setup_collections():
    cols = {}
    root = bpy.context.scene.collection
    for cname in COLLECTION_NAMES:
        c = bpy.data.collections.get(cname)
        if not c:
            c = bpy.data.collections.new(cname)
            root.children.link(c)
        cols[cname] = c
    return cols


def move_to_col(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def make_pbr_mat(name, base_color, metallic=0.80, roughness=0.20, coat=0.88):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (420, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (100, 0)
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.06
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_rich_cyan_mat(name, core=(0.12, 0.88, 1.0), edge=(0.0, 0.36, 1.0), strength=2.6):
    """Deeply saturated electric Stark aqua-cyan that NEVER washes out to flat white under AgX!"""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (580, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (260, 0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.14

    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.location = (-360, -80)
    lw.inputs["Blend"].default_value = 0.55
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.location = (-180, -80)
    pw.inputs[1].default_value = 2.0
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])

    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.location = (0, -60)
    mix.inputs[6].default_value = (*edge, 1.0)  # Facing 0 (grazing/majority) = rich electric blue-cyan!
    mix.inputs[7].default_value = (*core, 1.0)  # Facing 1 (dead center) = bright icy cyan highlight!
    nt.links.new(pw.outputs[0], mix.inputs[0])

    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(mix.outputs[2], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_blade_progressive_plasma_mat(name, blade_length):
    """Base-to-tip progressive electric-cyan energy blade shader (rich cyan, never flat white!)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (760, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (460, 0)
    bsdf.inputs["Base Color"].default_value = (0.02, 0.25, 0.45, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.10
    bsdf.inputs["Roughness"].default_value = 0.15

    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-680, -140)
    vlen = nt.nodes.new("ShaderNodeVectorMath"); vlen.operation = "LENGTH"; vlen.location = (-480, -140)
    nt.links.new(tc.outputs["Object"], vlen.inputs[0])

    norm_d = nt.nodes.new("ShaderNodeMath"); norm_d.operation = "DIVIDE"; norm_d.location = (-300, -140)
    norm_d.inputs[1].default_value = max(0.05, blade_length)
    nt.links.new(vlen.outputs["Value"], norm_d.inputs[0])

    prog = nt.nodes.new("ShaderNodeValue"); prog.name = "ChargeProgress"; prog.location = (-300, 60)
    prog.outputs[0].default_value = 1.20

    sub = nt.nodes.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.location = (-100, -40)
    nt.links.new(prog.outputs[0], sub.inputs[0])
    nt.links.new(norm_d.outputs[0], sub.inputs[1])

    mr = nt.nodes.new("ShaderNodeMapRange"); mr.location = (80, -40)
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.16
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    nt.links.new(sub.outputs[0], mr.inputs["Value"])

    strength_v = nt.nodes.new("ShaderNodeValue"); strength_v.name = "PeakStrength"; strength_v.location = (80, -260)
    strength_v.outputs[0].default_value = 2.8

    em_mul = nt.nodes.new("ShaderNodeMath"); em_mul.operation = "MULTIPLY"; em_mul.location = (270, -140)
    nt.links.new(mr.outputs["Result"], em_mul.inputs[0])
    nt.links.new(strength_v.outputs[0], em_mul.inputs[1])

    # Rich electric sky-cyan outer + glowing ice-cyan core!
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.location = (-100, 220)
    lw.inputs["Blend"].default_value = 0.55
    cmix = nt.nodes.new("ShaderNodeMix"); cmix.data_type = "RGBA"; cmix.location = (180, 180)
    cmix.inputs[6].default_value = (0.00, 0.42, 1.00, 1.0)
    cmix.inputs[7].default_value = (0.18, 0.90, 1.00, 1.0)
    nt.links.new(lw.outputs["Facing"], cmix.inputs[0])

    nt.links.new(cmix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(cmix.outputs[2], bsdf.inputs["Emission Color"])
    nt.links.new(em_mul.outputs[0], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_materials():
    return {
        "red":          make_pbr_mat("M_MK85_Red",       (0.76, 0.022, 0.024), metallic=0.78, roughness=0.18, coat=0.90),
        "red_dark":     make_pbr_mat("M_MK85_RedDark",   (0.38, 0.012, 0.016), metallic=0.82, roughness=0.25, coat=0.60),
        "gold":         make_pbr_mat("M_MK85_Gold",      (1.00, 0.68, 0.09),   metallic=0.86, roughness=0.17, coat=0.82),
        "titanium":     make_pbr_mat("M_MK85_Titanium",  (0.68, 0.74, 0.82),   metallic=0.88, roughness=0.22, coat=0.50),
        "gunmetal":     make_pbr_mat("M_MK85_DarkGray",  (0.08, 0.09, 0.12),   metallic=0.86, roughness=0.32, coat=0.28),
        "arc_core":     make_rich_cyan_mat("M_MK85_ArcCore",    core=(0.24, 0.92, 1.0), edge=(0.0, 0.42, 1.0), strength=2.6),
        "arc_bright":   make_rich_cyan_mat("M_MK85_ArcBright",  core=(0.62, 0.98, 1.0), edge=(0.05, 0.72, 1.0), strength=3.4),
        "cyan_chest":   make_rich_cyan_mat("M_MK85_Cyan_Chest", core=(0.14, 0.88, 1.0), edge=(0.0, 0.38, 1.0), strength=2.6),
        "cyan_body":    make_rich_cyan_mat("M_MK85_Cyan_Body",  core=(0.14, 0.88, 1.0), edge=(0.0, 0.38, 1.0), strength=2.6),
        "cyan_legs":    make_rich_cyan_mat("M_MK85_Cyan_Legs",  core=(0.14, 0.88, 1.0), edge=(0.0, 0.38, 1.0), strength=2.6),
        "cyan_helmet":  make_rich_cyan_mat("M_MK85_Cyan_Helmet",core=(0.18, 0.90, 1.0), edge=(0.0, 0.44, 1.0), strength=2.9),
        "blade_p1":     make_blade_progressive_plasma_mat("M_MK85_BladePlasma_1", 0.46),
        "blade_p2":     make_blade_progressive_plasma_mat("M_MK85_BladePlasma_2", 0.41),
        "blade_p3":     make_blade_progressive_plasma_mat("M_MK85_BladePlasma_3", 0.35),
    }


def set_flat(obj):
    for p in obj.data.polygons:
        p.use_smooth = False


def load_or_prepare_base_pig(col_base):
    """Always start from the pristine original pig (BasePig_Original_Archive or IronPigMK85_SourceBackup.blend)."""
    bkp = os.path.join(OUT_DIR, "IronPigMK85_SourceBackup.blend")
    if bpy.data.objects.get("BasePig_LowPoly") is None and bpy.data.objects.get("Mesh_0") is None:
        bpy.ops.wm.open_mainfile(filepath=bkp)
    elif bpy.data.objects.get("BasePig_LowPoly") is not None:
        # Clean out all old armor/rig/vfx objects while keeping BasePig_LowPoly & archive intact!
        keep = {"BasePig_LowPoly", "BasePig_Original_Archive"}
        for ob in list(bpy.data.objects):
            if ob.name not in keep:
                bpy.data.objects.remove(ob, do_unlink=True)
        for col in list(bpy.data.collections):
            if col.name not in COLLECTION_NAMES:
                bpy.data.collections.remove(col)
        pig = bpy.data.objects["BasePig_LowPoly"]
        pig.parent = None
        pig.modifiers.clear()
        pig.vertex_groups.clear()
        pig.matrix_world = Matrix.Identity(4)
        move_to_col(pig, col_base)
        return pig

    # First-time prep directly from Mesh_0
    for stray in ("Cube", "Camera", "Light"):
        ob = bpy.data.objects.get(stray)
        if ob:
            bpy.data.objects.remove(ob, do_unlink=True)

    src = bpy.data.objects["Mesh_0"]
    src.name = "BasePig_Original_Archive"
    move_to_col(src, col_base)

    pig = src.copy()
    pig.data = src.data.copy()
    pig.name = "BasePig_LowPoly"
    pig.data.name = "BasePig_LowPoly_Mesh"
    move_to_col(pig, col_base)

    mw = pig.matrix_world.copy()
    pig.data.transform(mw)
    pig.matrix_world = Matrix.Identity(4)
    min_z = min(v.co.z for v in pig.data.vertices)
    if abs(min_z) > 1e-5:
        pig.data.transform(Matrix.Translation((0.0, 0.0, -min_z)))
    pig.data.update()

    dec = pig.modifiers.new("Decimate", type="DECIMATE")
    dec.decimate_type = "COLLAPSE"
    dec.ratio = 0.018
    dec.use_collapse_triangulate = True
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    new_me = bpy.data.meshes.new_from_object(pig.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old_me = pig.data
    pig.modifiers.clear()
    pig.data = new_me
    bpy.data.meshes.remove(old_me)

    bm = bmesh.new()
    bm.from_mesh(pig.data)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(pig.data)
    bm.free()
    pig.data.update()
    set_flat(pig)

    src.hide_viewport = True
    src.hide_render = True

    if pig.data.materials:
        base_mat = pig.data.materials[0]
        base_mat.name = "M_BasePig_Original"
        if base_mat.use_nodes:
            for n in base_mat.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    old = n.image.name.lower()
                    if "roughness" in old: tpath, cs = os.path.join(TEX_DIR, "T_SP003_BasePig_Roughness.png"), "Non-Color"
                    elif "metallic" in old: tpath, cs = os.path.join(TEX_DIR, "T_SP003_BasePig_Metallic.png"), "Non-Color"
                    elif "normal" in old: tpath, cs = os.path.join(TEX_DIR, "T_SP003_BasePig_Normal.png"), "Non-Color"
                    else: tpath, cs = os.path.join(TEX_DIR, "T_SP003_BasePig_Color.png"), "sRGB"
                    if os.path.exists(tpath):
                        im = bpy.data.images.load(tpath, check_existing=True)
                        im.colorspace_settings.name = cs
                        im.pack()
                        n.image = im
    return pig


# ==============================================================================
# SMOOTH ENVELOPE + MINIMUM-CLEARANCE CLAMP (ZERO CRUMPLED FOIL, ZERO CLIPPING!)
# ==============================================================================

def build_clean_bvh(base_obj):
    bm = bmesh.new()
    bm.from_mesh(base_obj.data)
    bm.transform(base_obj.matrix_world)
    to_del = []
    for f in bm.faces:
        c = f.calc_center_median()
        if abs(c.x) > 0.205 and -0.34 < c.y < -0.02 and c.z > 0.410:
            to_del.append(f)
        elif c.y > 0.490:
            to_del.append(f)
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="FACES")
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def smooth_clamp_pt(bvh, center, direction, analytic_r, min_clearance=0.009, max_dist=0.55):
    """Evaluate clean smooth architectural point `center + d * analytic_r`, and ONLY push it
    outward if the pig's skin pokes past it! Guarantees silky smooth Iron Man curvature with
    ZERO dents, ZERO crumpled triangles, and ZERO clipping into the pink pig!
    """
    d = direction.normalized()
    start = center + d * max_dist
    hit, nrm, idx, dist = bvh.ray_cast(start, -d, max_dist * 1.15)
    r_use = analytic_r
    if hit is not None:
        r_pig = (hit - center).dot(d)
        if r_pig + min_clearance > r_use:
            r_use = r_pig + min_clearance
    p = center + d * r_use
    if p.z < 0.002:
        p.z = 0.002
    return p, d


def relax_grid(pts, iters=2, weight=0.35, wrap_u=False, keep_z_floor=0.002):
    """Laplacian smoothing on grid points so every armor edge flows with silky Iron Man curvature!"""
    R, C = len(pts), len(pts[0])
    cur = [[p.copy() for p in row] for row in pts]
    for _ in range(iters):
        nxt = [[p.copy() for p in row] for row in cur]
        for r in range(R):
            for c in range(C):
                nbrs = []
                if r > 0: nbrs.append(cur[r - 1][c])
                if r < R - 1: nbrs.append(cur[r + 1][c])
                if c > 0: nbrs.append(cur[r][c - 1])
                elif wrap_u: nbrs.append(cur[r][C - 1])
                if c < C - 1: nbrs.append(cur[r][c + 1])
                elif wrap_u: nbrs.append(cur[r][0])
                if len(nbrs) >= 2:
                    avg = sum(nbrs, Vector((0, 0, 0))) / len(nbrs)
                    # Gentle smoothing on boundaries (0.5x), fuller in interior
                    is_edge = (r == 0 or r == R - 1 or (not wrap_u and (c == 0 or c == C - 1)))
                    w = weight * (0.45 if is_edge else 1.0)
                    p = cur[r][c].lerp(avg, w)
                    if p.z < keep_z_floor: p.z = keep_z_floor
                    nxt[r][c] = p
        cur = nxt
    return cur


def recompute_grid_normals(pts, center_fn, wrap_u=False):
    R, C = len(pts), len(pts[0])
    nrms = [[None] * C for _ in range(R)]
    for r in range(R):
        for c in range(C):
            p = pts[r][c]
            ctr = center_fn(r, c, p)
            rad = (p - ctr).normalized()
            # Estimate smooth tangent normal from neighbors
            pr0 = pts[max(0, r - 1)][c]
            pr1 = pts[min(R - 1, r + 1)][c]
            pc0 = pts[r][(c - 1) % C if wrap_u else max(0, c - 1)]
            pc1 = pts[r][(c + 1) % C if wrap_u else min(C - 1, c + 1)]
            n = (pc1 - pc0).cross(pr1 - pr0)
            if n.length > 1e-6:
                n.normalize()
                if n.dot(rad) < 0:
                    n = -n
                n = (n * 0.65 + rad * 0.35).normalized()
            else:
                n = rad
            nrms[r][c] = n
    return nrms


def add_clean_plate(bm, pts, nrms, thickness, mat_outer, mat_rim=2, wrap_u=False, mask_fn=None, edge_taper=0.55):
    """Add a crisp, watertight, beveled 3D hard-surface armor plate with clean dark-gray rim."""
    R, C = len(pts), len(pts[0])
    c_max = C if wrap_u else (C - 1)
    active = [[True] * c_max for _ in range(R - 1)]
    if mask_fn:
        for r in range(R - 1):
            for c in range(c_max):
                c2 = (c + 1) % C
                ctr = (pts[r][c] + pts[r][c2] + pts[r+1][c2] + pts[r+1][c]) * 0.25
                active[r][c] = bool(mask_fn(r, c, ctr))

    used = [[False] * C for _ in range(R)]
    for r in range(R - 1):
        for c in range(c_max):
            if active[r][c]:
                c2 = (c + 1) % C
                used[r][c] = used[r][c2] = used[r+1][c] = used[r+1][c2] = True

    is_bd = [[False] * C for _ in range(R)]
    for r in range(R):
        for c in range(C):
            if not used[r][c]: continue
            adj = 0
            for dr in (-1, 0):
                rr = r + dr
                if 0 <= rr < R - 1:
                    for dc in (-1, 0):
                        cc = (c + dc) % C if wrap_u else (c + dc)
                        if 0 <= cc < c_max and active[rr][cc]:
                            adj += 1
            if adj < 4:
                is_bd[r][c] = True

    iv = [[None] * C for _ in range(R)]
    ov = [[None] * C for _ in range(R)]
    for r in range(R):
        for c in range(C):
            if not used[r][c]: continue
            p = pts[r][c].copy()
            n = nrms[r][c]
            t = thickness * (edge_taper if is_bd[r][c] else 1.0)
            pi = p
            po = p + n * t
            if pi.z < 0.002: pi.z = 0.002
            if po.z < 0.002: po.z = 0.002
            iv[r][c] = bm.verts.new(pi)
            ov[r][c] = bm.verts.new(po)

    ec = {}
    def inc_e(a, b):
        k = (a, b) if a < b else (b, a)
        ec[k] = ec.get(k, 0) + 1

    for r in range(R - 1):
        for c in range(c_max):
            if not active[r][c]: continue
            c2 = (c + 1) % C
            mo = mat_outer(r, c) if callable(mat_outer) else mat_outer
            bm.faces.new([ov[r][c], ov[r][c2], ov[r+1][c2], ov[r+1][c]]).material_index = mo
            bm.faces.new([iv[r][c], iv[r+1][c], iv[r+1][c2], iv[r][c2]]).material_index = mat_rim
            q = [(r, c), (r, c2), (r+1, c2), (r+1, c)]
            for i in range(4):
                inc_e(q[i], q[(i + 1) % 4])

    for r in range(R - 1):
        for c in range(c_max):
            if not active[r][c]: continue
            c2 = (c + 1) % C
            q = [(r, c), (r, c2), (r+1, c2), (r+1, c)]
            for i in range(4):
                a, b = q[i], q[(i + 1) % 4]
                k = (a, b) if a < b else (b, a)
                if ec.get(k, 0) == 1:
                    bm.faces.new([ov[a[0]][a[1]], iv[a[0]][a[1]], iv[b[0]][b[1]], ov[b[0]][b[1]]]).material_index = mat_rim


def add_flush_inlay_bar(bm, curve_pts, curve_nrms, width, thick, mat_idx, bezel_mat=2, end_taper=0.55):
    """Add a razor-clean, FLUSH, zero-floating glowing cyan LED / titanium bar right onto a smooth curve!"""
    n_pts = len(curve_pts)

    def _strip(hw, off, th, mi):
        gp = [[None] * n_pts for _ in range(2)]
        gn = [[None] * n_pts for _ in range(2)]
        for i in range(n_pts):
            t_vec = (curve_pts[min(n_pts-1, i+1)] - curve_pts[max(0, i-1)]).normalized()
            n = curve_nrms[i]
            side = t_vec.cross(n).normalized()
            tap = end_taper if (i == 0 or i == n_pts - 1) else 1.0
            p0 = curve_pts[i] + n * off
            gp[0][i] = p0 - side * (hw * tap)
            gp[1][i] = p0 + side * (hw * tap)
            gn[0][i] = n; gn[1][i] = n
        add_clean_plate(bm, gp, gn, th, mi, mat_rim=mi, edge_taper=0.72)

    if bezel_mat is not None:
        _strip(width * 0.88, -0.001, thick * 0.85, bezel_mat)
    _strip(width * 0.50, 0.0015, thick, mat_idx)


def finalize_obj(name, bm, mat_list, col, triangulate=True):
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
    if triangulate:
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="ALTERNATE")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for v in bm.verts:
        if v.co.z < 0.001: v.co.z = 0.001
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
    ctr = Vector(((min(xs)+max(xs))*0.5, (min(ys)+max(ys))*0.5, (min(zs)+max(zs))*0.5))
    for v in bm.verts:
        v.co -= ctr
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.location = ctr
    for m in mat_list:
        ob.data.materials.append(m)
    set_flat(ob)
    return ob


# ==============================================================================
# SMOOTH ELLIPSOID HELPER FOR SILKY IRON MAN CURVATURE!
# ==============================================================================

def ellipsoid_r(d, rx, ry, rz):
    """Exact radius of ellipsoid (rx, ry, rz) along unit direction `d`."""
    denom = math.sqrt((d.x / rx) ** 2 + (d.y / ry) ** 2 + (d.z / rz) ** 2)
    return 1.0 / max(1e-5, denom)


# ==============================================================================
# 1. 02_Arc_Reactor (Flush Triangular Cyan Arc Reactor)
# ==============================================================================

def build_arc_reactor(mats, col_arc):
    center = Vector((0.0, -0.256, 0.228))
    rot_m = Euler((math.radians(17.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()

    def make_tri(name, r_out, depth, bevel, mat, y_off):
        bm = bmesh.new()
        pts_2d = [
            (-r_out * 0.95,  r_out * 0.56), ( r_out * 0.95,  r_out * 0.56),
            ( r_out * 1.03,  r_out * 0.34), ( r_out * 0.14, -r_out * 0.98),
            (-r_out * 0.14, -r_out * 0.98), (-r_out * 1.03,  r_out * 0.34),
        ]
        back = [bm.verts.new((x,  depth * 0.5 + y_off, z)) for (x, z) in pts_2d]
        front = [bm.verts.new((x * bevel, -depth * 0.5 + y_off, z * bevel)) for (x, z) in pts_2d]
        bm.faces.new(back); bm.faces.new(list(reversed(front)))
        for i in range(6):
            j = (i + 1) % 6
            bm.faces.new([back[i], back[j], front[j], front[i]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me); bm.free(); me.transform(rot_m)
        ob = bpy.data.objects.new(name, me)
        col_arc.objects.link(ob); ob.location = center
        ob.data.materials.append(mat); set_flat(ob)

    make_tri("ArcReactor_Rim",       0.100, 0.024, 0.88, mats["titanium"],   0.008)
    make_tri("ArcReactor_Bezel",     0.086, 0.018, 0.90, mats["gunmetal"],   0.001)
    make_tri("ArcReactor_GlowCore",  0.077, 0.014, 0.86, mats["arc_core"],  -0.005)
    make_tri("ArcReactor_InnerTri",  0.042, 0.010, 0.78, mats["arc_bright"],-0.010)


# ==============================================================================
# 2. 06_Helmet — SMOOTH, CHUNKY, SCULPTED IRON MAN MK 85 OPEN-FACE HELMET!
#    Matches Front 3/4, Front, Side, and Back Views with ZERO crumpled cheek shards!
# ==============================================================================

def build_helmet(bvh, mats, col_helmet):
    head_c = Vector((0.0, -0.180, 0.538))
    # Smooth ideal Iron Man helmet ellipsoid hugging BasePig's round skull cleanly!
    HRX, HRY, HRZ = 0.242, 0.228, 0.226
    mat_list = [mats["red"], mats["gold"], mats["gunmetal"], mats["titanium"], mats["cyan_helmet"]]

    def head_pt(az_rad, el_rad, facing_back=False, extra_r=0.0, clamp_clear=0.010):
        y_sgn = 1.0 if facing_back else -1.0
        d = Vector((math.sin(az_rad) * math.cos(el_rad), y_sgn * math.cos(az_rad) * math.cos(el_rad), math.sin(el_rad)))
        r_ana = ellipsoid_r(d, HRX + extra_r, HRY + extra_r, HRZ + extra_r)
        return smooth_clamp_pt(bvh, head_c, d, r_ana, min_clearance=clamp_clear + extra_r)

    # --- A. RED HELMET DOME (Silky spherical faceted red shell curving cleanly behind ears!) ---
    bm_d = bmesh.new()
    Rb, Cb = 7, 13
    bp = [[None] * Cb for _ in range(Rb)]
    for r in range(Rb):
        vr = r / (Rb - 1)
        for c in range(Cb):
            uc = (c / (Cb - 1)) * 2.0 - 1.0
            az = math.radians(uc * 74.0)
            # Smooth continuous ear-arch clearance along lower sides!
            el_lo = -14.0 + 26.0 * (abs(uc) ** 1.4)
            el_hi = 100.0 - 10.0 * (abs(uc) ** 1.2)
            el = math.radians(el_lo + (el_hi - el_lo) * vr)
            bp[r][c], _ = head_pt(az, el, facing_back=True, extra_r=0.004)
    bp = relax_grid(bp, iters=3, weight=0.42)
    bn = recompute_grid_normals(bp, lambda r, c, p: head_c)
    add_clean_plate(bm_d, bp, bn, thickness=0.016, mat_outer=0, mat_rim=2, edge_taper=0.58)

    # Sleek twin GOLD crown rails flanking top-back of dome (Side & Back view exact detail!)
    for sgn in (-1.0, 1.0):
        c_pts, c_nrm = [], []
        for i in range(6):
            u = i / 5.0
            p, n = head_pt(math.radians(sgn * (16.0 + 4.0*(1-u))), math.radians(24.0 + u * 66.0), facing_back=True, extra_r=0.020)
            c_pts.append(p); c_nrm.append(n)
        add_flush_inlay_bar(bm_d, c_pts, c_nrm, width=0.024, thick=0.008, mat_idx=1, bezel_mat=2)

        # Clean flush cyan neck-vent accent right behind each ear (Side View exact detail!)
        n_pts, n_nrm = [], []
        for i in range(4):
            u = i / 3.0
            p, n = head_pt(math.radians(sgn * (50.0 + u * 18.0)), math.radians(-2.0 + u * 8.0), facing_back=True, extra_r=0.020)
            n_pts.append(p); n_nrm.append(n)
        add_flush_inlay_bar(bm_d, n_pts, n_nrm, width=0.015, thick=0.005, mat_idx=4, bezel_mat=2)

    finalize_obj("Armor_Helmet_Dome", bm_d, mat_list, col_helmet, triangulate=True)

    # --- B. GOLD UPPER FACEPLATE & RED CENTER CROWN (Smooth chunky Front/3-4 silhouette!) ---
    bm_f = bmesh.new()
    # Base red forehead temple cowl bridging cleanly into dome
    R1, C1 = 6, 13
    p1 = [[None] * C1 for _ in range(R1)]
    for r in range(R1):
        vr = r / (R1 - 1)
        for c in range(C1):
            uc = (c / (C1 - 1)) * 2.0 - 1.0
            az = math.radians(uc * 56.0)
            el_lo = 13.0 + 13.0 * (abs(uc) ** 0.85) - 4.5 * math.exp(-(uc / 0.24) ** 2)
            el_hi = 102.0 - 12.0 * (abs(uc) ** 1.3)
            el = math.radians(el_lo + (el_hi - el_lo) * vr)
            p1[r][c], _ = head_pt(az, el, facing_back=False, extra_r=0.004)
    p1 = relax_grid(p1, iters=3, weight=0.40)
    n1 = recompute_grid_normals(p1, lambda r, c, p: head_c)
    add_clean_plate(bm_f, p1, n1, thickness=0.014, mat_outer=0, mat_rim=2, edge_taper=0.60)

    # Iconic chunky raised GOLD Iron Man V-brow faceplate + twin gold upper forehead arches!
    R2, C2 = 6, 13
    p2 = [[None] * C2 for _ in range(R2)]
    for r in range(R2):
        vr = r / (R2 - 1)
        for c in range(C2):
            uc = (c / (C2 - 1)) * 2.0 - 1.0
            az = math.radians(uc * 48.0)
            el_lo = 11.5 + 14.0 * (abs(uc) ** 0.82) - 5.5 * math.exp(-(uc / 0.22) ** 2)
            el_hi = 54.0 + 38.0 * math.sin(min(1.0, abs(uc) * 1.35) * math.pi * 0.72) - 14.0 * max(0.0, abs(uc) - 0.65)
            el = math.radians(el_lo + (el_hi - el_lo) * vr)
            p, n = head_pt(az, el, facing_back=False, extra_r=0.016)
            p += n * (0.006 * math.exp(-((vr - 0.16) / 0.24) ** 2))
            p2[r][c] = p
    p2 = relax_grid(p2, iters=2, weight=0.35)
    n2 = recompute_grid_normals(p2, lambda r, c, p: head_c)
    add_clean_plate(bm_f, p2, n2, thickness=0.014, mat_outer=1, mat_rim=2, edge_taper=0.50)

    # Bold RED center forehead trapezoid crown plate (exact Front View centerpiece!)
    R3, C3 = 4, 5
    p3 = [[None] * C3 for _ in range(R3)]
    for r in range(R3):
        vr = r / (R3 - 1)
        for c in range(C3):
            uc = (c / (C3 - 1)) * 2.0 - 1.0
            az = math.radians(uc * (12.0 + 10.0 * vr))
            el = math.radians(40.0 + vr * 54.0)
            p3[r][c], _ = head_pt(az, el, facing_back=False, extra_r=0.020)
    p3 = relax_grid(p3, iters=2, weight=0.30)
    n3 = recompute_grid_normals(p3, lambda r, c, p: head_c)
    add_clean_plate(bm_f, p3, n3, thickness=0.012, mat_outer=0, mat_rim=2, edge_taper=0.52)

    face_obj = finalize_obj("Armor_Helmet_Faceplate", bm_f, mat_list, col_helmet, triangulate=True)

    # --- C. GLOWING CYAN HELMET BROW VISOR LIGHTS (Sleek flush beveled glow right on the gold brow!) ---
    bm_vis = bmesh.new()
    vis_mats = [mats["cyan_helmet"], mats["gunmetal"]]
    for sgn in (-1.0, 1.0):
        pv = [[None] * 5 for _ in range(2)]; pb = [[None] * 5 for _ in range(2)]
        for i in range(5):
            u = i / 4.0
            az = math.radians(sgn * (10.5 + u * 27.5))
            el_b = math.radians(24.5 + u * 5.8)
            el_t = math.radians(31.8 + u * 5.2 - 1.2 * (u ** 2))
            for ri, el in ((0, el_b), (1, el_t)):
                pv[ri][i], _ = head_pt(az, el, facing_back=False, extra_r=0.032)
                elb = el + math.radians(-1.8 if ri == 0 else 1.8)
                pb[ri][i], _ = head_pt(az, elb, facing_back=False, extra_r=0.028)
        nv = recompute_grid_normals(pv, lambda r, c, p: head_c)
        nb = recompute_grid_normals(pb, lambda r, c, p: head_c)
        add_clean_plate(bm_vis, pb, nb, thickness=0.005, mat_outer=1, mat_rim=1, edge_taper=0.7)
        add_clean_plate(bm_vis, pv, nv, thickness=0.007, mat_outer=0, mat_rim=1, edge_taper=0.65)
    finalize_obj("Armor_Helmet_VisorLights", bm_vis, vis_mats, col_helmet, triangulate=False)

    # --- D. SMOOTH, CHUNKY GOLD CHEEK/JAW MANDIBLES (Seamless wrap connecting cleanly behind ears!) ---
    for side_name, sgn in (("L", -1.0), ("R", 1.0)):
        bm_ch = bmesh.new()
        Rc, Cc = 5, 9
        cp = [[None] * Cc for _ in range(Rc)]
        for r in range(Rc):
            vr = r / (Rc - 1)
            for c in range(Cc):
                uc = c / (Cc - 1)
                az = math.radians(sgn * (34.0 + uc * 78.0))
                el_lo = -42.0 + 14.0 * uc
                el_hi = -17.0 + 11.0 * math.sin(uc * math.pi * 0.85) - 5.0 * (1.0 - uc)
                el = math.radians(el_lo + (el_hi - el_lo) * vr)
                cp[r][c], _ = head_pt(az, el, facing_back=False, extra_r=0.006, clamp_clear=0.008)
        cp = relax_grid(cp, iters=4, weight=0.45)
        cn = recompute_grid_normals(cp, lambda r, c, p: head_c)
        add_clean_plate(bm_ch, cp, cn, thickness=0.016, mat_outer=1, mat_rim=2, edge_taper=0.50)

        # Clean flush angular TITANIUM/DARK-GRAY side cheek panel + tight CYAN corner slit!
        s_pts, s_nrm = [], []
        for i in range(4):
            u = i / 3.0
            p, n = head_pt(math.radians(sgn * (54.0 + u * 34.0)), math.radians(-28.0 + u * 7.0), facing_back=False, extra_r=0.022)
            s_pts.append(p); s_nrm.append(n)
        add_flush_inlay_bar(bm_ch, s_pts, s_nrm, width=0.022, thick=0.005, mat_idx=3, bezel_mat=2)
        add_flush_inlay_bar(bm_ch, s_pts[1:], s_nrm[1:], width=0.010, thick=0.004, mat_idx=4, bezel_mat=2)

        finalize_obj(f"Armor_Helmet_Cheek_{side_name}", bm_ch, mat_list, col_helmet, triangulate=True)


# ==============================================================================
# 3. 03_Chest_Armor & 04_Body_Armor — CLEAN GEM-FACETED CARAPACE + ANGULAR GOLD SHOULDERS!
# ==============================================================================

def build_chest_and_body(bvh, mats, col_chest, col_body):
    # Smooth analytical torso envelope matching BasePig's plump rounded barrel torso!
    def torso_pt(y, ang_rad, extra_r=0.0, clamp_clear=0.010):
        # Smoothly tapered barrel radii along Y in [-0.15 .. +0.47]
        u = max(0.0, min(1.0, (y + 0.15) / 0.62))
        belly = math.sin(u * math.pi) ** 0.38
        rx = (0.215 + 0.056 * belly) + extra_r
        rz = (0.175 + 0.048 * belly) + extra_r
        zc = 0.328 + 0.012 * math.sin(u * math.pi)
        ctr = Vector((0.0, y, zc))
        d = Vector((math.sin(ang_rad), 0.0, math.cos(ang_rad)))
        r_ana = 1.0 / math.sqrt((d.x / rx) ** 2 + (d.z / rz) ** 2)
        return smooth_clamp_pt(bvh, ctr, d, r_ana, min_clearance=clamp_clear + extra_r)

    # --- 03_Chest_Armor: Clean Crimson V-Breastplate + Gold Clavicle Bars + Flush Cyan Chevron Slits! ---
    chest_mats = [mats["red"], mats["gold"], mats["gunmetal"], mats["titanium"], mats["cyan_chest"]]
    bm_ch = bmesh.new()
    ch_ctr = Vector((0.0, -0.05, 0.24))
    R, C = 7, 13
    cp = [[None] * C for _ in range(R)]
    for r in range(R):
        vr = r / (R - 1)
        z = 0.132 + vr * 0.218
        for c in range(C):
            uc = (c / (C - 1)) * 2.0 - 1.0
            az = math.radians(uc * (42.0 + 26.0 * vr))
            d = Vector((math.sin(az), -math.cos(az), 0.0))
            rx_c = 0.232; ry_c = 0.216 - 0.015 * abs(vr - 0.5)
            r_ana = 1.0 / math.sqrt((d.x / rx_c) ** 2 + (d.y / ry_c) ** 2)
            cp[r][c], _ = smooth_clamp_pt(bvh, Vector((0.0, -0.04, z)), d, r_ana, min_clearance=0.011)
    cp = relax_grid(cp, iters=3, weight=0.40)
    cn = recompute_grid_normals(cp, lambda r, c, p: Vector((0.0, -0.04, p.z)))

    def mask_chest(r, c, ctr):
        if ctr.y < -0.170 and 0.145 < ctr.z < 0.298:
            t = max(0.0, min(1.0, (ctr.z - 0.145) / 0.153))
            if abs(ctr.x) < (0.024 + 0.080 * t):
                return False
        return True

    add_clean_plate(bm_ch, cp, cn, thickness=0.014, mat_outer=0, mat_rim=2, mask_fn=mask_chest, edge_taper=0.52)

    # Sleek beveled GOLD clavicle collar bars flanking upper chest
    for sgn in (-1.0, 1.0):
        g_pts, g_nrm = [], []
        for i in range(5):
            u = i / 4.0
            z = 0.325 - u * 0.025
            az = math.radians(sgn * (24.0 + u * 34.0))
            d = Vector((math.sin(az), -math.cos(az), 0.12)).normalized()
            p, n = smooth_clamp_pt(bvh, Vector((0.0, -0.04, z)), d, 0.244, min_clearance=0.022)
            g_pts.append(p); g_nrm.append(n)
        add_flush_inlay_bar(bm_ch, g_pts, g_nrm, width=0.032, thick=0.008, mat_idx=1, bezel_mat=2)

    # Two razor-clean FLUSH diagonal glowing CYAN chest energy chevron slits (`\ V /`)!
    for sgn in (-1.0, 1.0):
        c_pts, c_nrm = [], []
        for i in range(5):
            u = i / 4.0
            z = 0.158 + u * 0.068
            az = math.radians(sgn * (20.0 + u * 26.0))
            d = Vector((math.sin(az), -math.cos(az), 0.0))
            r_ana = 1.0 / math.sqrt((d.x / 0.246) ** 2 + (d.y / 0.230) ** 2)
            p, n = smooth_clamp_pt(bvh, Vector((0.0, -0.04, z)), d, r_ana, min_clearance=0.023)
            c_pts.append(p); c_nrm.append(n)
        add_flush_inlay_bar(bm_ch, c_pts, c_nrm, width=0.012, thick=0.005, mat_idx=4, bezel_mat=2)

    finalize_obj("Armor_ChestPlate", bm_ch, chest_mats, col_chest, triangulate=True)

    # --- 04_Body_Armor ---
    body_mats = [mats["red"], mats["gold"], mats["gunmetal"], mats["titanium"], mats["cyan_body"]]

    # 1. Clean Dark-Gray Mechanical Undersuit (wraps belly & armpits completely so ZERO pink skin peeks through!)
    bm_u = bmesh.new()
    Ru, Cu = 9, 16
    up = [[None] * Cu for _ in range(Ru)]
    for r in range(Ru):
        y = -0.17 + (r / (Ru - 1)) * 0.64
        for c in range(Cu):
            ang = (c / Cu) * 2.0 * math.pi
            up[r][c], _ = torso_pt(y, ang, extra_r=-0.003, clamp_clear=0.007)
    up = relax_grid(up, iters=2, weight=0.35, wrap_u=True)
    un = recompute_grid_normals(up, lambda r, c, p: Vector((0.0, p.y, 0.32)), wrap_u=True)
    add_clean_plate(bm_u, up, un, thickness=0.007, mat_outer=2, mat_rim=2, wrap_u=True,
                    mask_fn=lambda r, c, ctr: ctr.z >= 0.088 and not (ctr.y < -0.15 and ctr.z > 0.34), edge_taper=0.8)
    finalize_obj("Armor_Undersuit", bm_u, body_mats, col_body, triangulate=True)

    # 2. RAZOR-CRISP ANGULAR HEXAGONAL GOLD SHOULDER PAULDRONS (NOT round potatoes!! Exact Side & 3/4 View!)
    for side_name, sgn in (("L", -1.0), ("R", 1.0)):
        bm_sh = bmesh.new()
        # Clean angular hexagonal diamond-faceted gold pauldron shield over front shoulder!
        # Built as crisp 3x4 angular faceted armor plate curving smoothly over the shoulder!
        Rs, Cs = 4, 5
        sp = [[None] * Cs for _ in range(Rs)]
        for r in range(Rs):
            vr = r / (Rs - 1)  # 0=lower sharp edge, 1=upper angled shoulder crest
            for c in range(Cs):
                uc = (c / (Cs - 1)) * 2.0 - 1.0  # -1=front tip, +1=back corner
                # Crisp angular hexagonal diamond silhouette tapering at front & back tips!
                span_y = 0.105 * (1.0 - 0.42 * abs(vr - 0.5) * 2.0)
                y = -0.068 + uc * span_y
                ang_lo = 62.0 + 14.0 * abs(uc)   # measured from +Z downward toward side (90° = pure horizontal side!)
                ang_hi = 112.0 - 14.0 * abs(uc)
                ang = math.radians(sgn * (ang_lo + (ang_hi - ang_lo) * (1.0 - vr)))
                p, n = torso_pt(y, ang, extra_r=0.018, clamp_clear=0.022)
                # Crisp central angular ridge facet (classic Iron Man hexagonal shoulder bevel!)
                ridge = 0.014 * (1.0 - abs(vr - 0.52) * 1.8) * (1.0 - 0.55 * abs(uc))
                p += n * max(0.0, ridge)
                sp[r][c] = p
        sn = recompute_grid_normals(sp, lambda r, c, p: Vector((0.0, p.y, 0.30)))
        add_clean_plate(bm_sh, sp, sn, thickness=0.014, mat_outer=1, mat_rim=2, edge_taper=0.42)
        finalize_obj(f"Armor_Shoulder_{side_name}", bm_sh, body_mats, col_body, triangulate=True)

    # 3. LARGE-FACET GLOSSY CRIMSON-RED TORSO CARAPACE (extends cleanly over armpit & lower ribs!)
    bm_t = bmesh.new()
    Rt, Ct = 8, 13
    tp = [[None] * Ct for _ in range(Rt)]
    for r in range(Rt):
        y = -0.06 + (r / (Rt - 1)) * 0.52
        for c in range(Ct):
            uc = (c / (Ct - 1)) * 2.0 - 1.0
            ang = math.radians(uc * 124.0)
            tp[r][c], _ = torso_pt(y, ang, extra_r=0.006, clamp_clear=0.012)
    tp = relax_grid(tp, iters=3, weight=0.40)
    tn = recompute_grid_normals(tp, lambda r, c, p: Vector((0.0, p.y, 0.33)))
    add_clean_plate(bm_t, tp, tn, thickness=0.014, mat_outer=0, mat_rim=2,
                    mask_fn=lambda r, c, ctr: ctr.z >= 0.140, edge_taper=0.52)

    # Sleek FLUSH Gold dorsal collar + Smooth arched Silver/Cyan flank collar behind shoulder (exact Side View!)
    for sgn in (-1.0, 1.0):
        # Gold upper back saddle plate right under wing roots
        gp, gn = [], []
        for i in range(5):
            u = i / 4.0
            p, n = torso_pt(0.04 + u * 0.24, math.radians(sgn * (32.0 + u * 14.0)), extra_r=0.018, clamp_clear=0.022)
            gp.append(p); gn.append(n)
        add_flush_inlay_bar(bm_t, gp, gn, width=0.042, thick=0.008, mat_idx=1, bezel_mat=2)

        # Smooth arched Silver mechanical band + FLUSH glowing Cyan crescent right behind gold shoulder!
        fp, fn = [], []
        for i in range(6):
            u = i / 5.0
            y = 0.04 + u * 0.13
            ang = math.radians(sgn * (38.0 + u * 64.0))
            p, n = torso_pt(y, ang, extra_r=0.018, clamp_clear=0.022)
            fp.append(p); fn.append(n)
        add_flush_inlay_bar(bm_t, fp, fn, width=0.022, thick=0.005, mat_idx=3, bezel_mat=2)
        add_flush_inlay_bar(bm_t, fp[2:], fn[2:], width=0.010, thick=0.004, mat_idx=4, bezel_mat=2)

        # Clean short horizontal-angled Cyan accent notch above hind thigh (Side View lower hip glow!)
        hp, hn = [], []
        for i in range(4):
            u = i / 3.0
            y = 0.23 + u * 0.13
            ang = math.radians(sgn * (94.0 - u * 16.0))
            p, n = torso_pt(y, ang, extra_r=0.018, clamp_clear=0.022)
            hp.append(p); hn.append(n)
        add_flush_inlay_bar(bm_t, hp, hn, width=0.011, thick=0.004, mat_idx=4, bezel_mat=2)

    finalize_obj("Armor_TorsoCarapace", bm_t, body_mats, col_body, triangulate=True)

    # 4. REAR RUMP CARAPACE + BOLD GOLD HAUNCH SHIELDS + HORIZONTAL CYAN DORSAL THRUSTER (Exact Back View!)
    bm_r = bmesh.new()
    rc = Vector((0.0, 0.29, 0.345))
    RRX, RRY, RRZ = 0.268, 0.228, 0.215
    Rr, Cr = 7, 11
    rp = [[None] * Cr for _ in range(Rr)]
    for r in range(Rr):
        el = math.radians(-34.0 + (r / (Rr - 1)) * 88.0)
        for c in range(Cr):
            az = math.radians(((c / (Cr - 1)) * 2.0 - 1.0) * 74.0)
            d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
            rp[r][c], _ = smooth_clamp_pt(bvh, rc, d, ellipsoid_r(d, RRX, RRY, RRZ), min_clearance=0.011)
    rp = relax_grid(rp, iters=3, weight=0.40)
    rn = recompute_grid_normals(rp, lambda r, c, p: rc)

    def mask_rump(r, c, ctr):
        if abs(ctr.x) < 0.056 and 0.382 < ctr.z < 0.492 and ctr.y > 0.455:
            return False
        return ctr.z >= 0.190

    add_clean_plate(bm_r, rp, rn, thickness=0.014, mat_outer=0, mat_rim=2, mask_fn=mask_rump, edge_taper=0.55)

    # Bold sculpted angular GOLD rear haunch shield plates (exact Back & Side View!)
    for sgn in (-1.0, 1.0):
        Rh, Ch = 4, 4
        hp = [[None] * Ch for _ in range(Rh)]
        for r in range(Rh):
            vr = r / (Rh - 1)
            el = math.radians(-16.0 + vr * 40.0)
            for c in range(Ch):
                uc = c / (Ch - 1)
                az = math.radians(sgn * (40.0 + uc * 30.0))
                d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
                p, n = smooth_clamp_pt(bvh, rc, d, ellipsoid_r(d, RRX+0.014, RRY+0.014, RRZ+0.014), min_clearance=0.022)
                p += n * (0.008 * math.sin(vr * math.pi) * math.sin(uc * math.pi))
                hp[r][c] = p
        hn = recompute_grid_normals(hp, lambda r, c, p: rc)
        add_clean_plate(bm_r, hp, hn, thickness=0.012, mat_outer=1, mat_rim=2, edge_taper=0.45)

    # Beveled GOLD Dorsal Exhaust Cowl + HORIZONTAL GLOWING CYAN THRUSTER BAR directly above tail!
    dp_l, dn_l = [], []
    for i in range(7):
        az = math.radians(((i / 6.0) * 2.0 - 1.0) * 26.0)
        el = math.radians(38.0)
        d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
        p, n = smooth_clamp_pt(bvh, rc, d, ellipsoid_r(d, RRX+0.016, RRY+0.016, RRZ+0.016), min_clearance=0.023)
        dp_l.append(p); dn_l.append(n)
    add_flush_inlay_bar(bm_r, dp_l, dn_l, width=0.068, thick=0.012, mat_idx=1, bezel_mat=2)
    add_flush_inlay_bar(bm_r, dp_l[1:-1], dn_l[1:-1], width=0.028, thick=0.007, mat_idx=4, bezel_mat=2)
    finalize_obj("Armor_RumpPlate", bm_r, body_mats, col_body, triangulate=True)

    # 5. Compact Gold & Red Dorsal Wing Hub
    bm_bp = bmesh.new()
    sections = [
        (0.08, 0.085, 0.525, 0.592), (0.16, 0.132, 0.515, 0.622),
        (0.28, 0.128, 0.515, 0.618), (0.37, 0.086, 0.520, 0.585),
    ]
    rings = []
    for y, hw, zb, zt in sections:
        zm = (zb + zt) * 0.5
        rings.append([bm_bp.verts.new(p) for p in [
            (-hw*0.65, y, zt), (hw*0.65, y, zt), (hw, y, zm),
            (hw*0.72, y, zb), (-hw*0.72, y, zb), (-hw, y, zm),
        ]])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(6):
            k2 = (k + 1) % 6
            bm_bp.faces.new([r0[k], r0[k2], r1[k2], r1[k]])
    bm_bp.faces.new(list(reversed(rings[0]))); bm_bp.faces.new(rings[-1])
    for f in bm_bp.faces:
        c = f.calc_center_median()
        f.material_index = 1 if (abs(c.x) < 0.062 and c.z > 0.582) else (2 if c.z < 0.540 else 0)
    finalize_obj("Armor_BackPack", bm_bp, body_mats, col_body, triangulate=True)


# ==============================================================================
# 4. 05_Leg_Armor — CRISP 8-SIDED MECHA IRON MAN LEGS & FLUSH REPULSOR HOOVES!
#    (ZERO floating hoof tabs! Exact 4-view turnaround tiering!)
# ==============================================================================

def build_leg_armor(bvh, mats, col_legs):
    mat_list = [mats["red"], mats["gold"], mats["gunmetal"], mats["titanium"], mats["cyan_legs"]]
    leg_specs = [
        ("Armor_Leg_FL", -0.128, -0.104, 0.005, 0.224, -1.0, True),
        ("Armor_Leg_FR",  0.128, -0.104, 0.005, 0.224,  1.0, True),
        ("Armor_Leg_BL", -0.145,  0.318, 0.005, 0.230, -1.0, False),
        ("Armor_Leg_BR",  0.145,  0.318, 0.005, 0.230,  1.0, False),
    ]
    C = 10  # Crisp stylized low-poly faceted octagonal/decagonal Iron Man legs!
    for lname, lx, ly, zb, zt, sgn, is_front in leg_specs:
        bm = bmesh.new()

        def leg_r(z):
            # Smooth clean tapered mecha leg radius from hoof (0.072) to upper thigh (0.098)
            u = max(0.0, min(1.0, (z - zb) / (zt - zb)))
            return 0.072 + 0.026 * (u ** 0.85)

        def make_tier(z0, z1, r_extra, thick, mat_fn, front_peak=0.0, flare_bot=0.0, rows=3):
            gp = [[None] * C for _ in range(rows)]
            for r in range(rows):
                vr = r / (rows - 1)
                for c in range(C):
                    ang = (c / C) * 2.0 * math.pi  # 0=front (-Y), pi=back (+Y)
                    ff = max(0.0, math.cos(ang)) ** 2
                    z = max(0.004, z0 + vr * (z1 - z0) + front_peak * ff * (1.0 if vr > 0.5 else -0.35))
                    d = Vector((math.sin(ang), -math.cos(ang), 0.0))
                    r_ana = leg_r(z) + r_extra + flare_bot * (1.0 - vr)
                    p, _ = smooth_clamp_pt(bvh, Vector((lx, ly, z)), d, r_ana, min_clearance=0.009 + r_extra, max_dist=0.14)
                    # Cap max outward bulge so back legs never snag belly edge!
                    dv = Vector((p.x - lx, p.y - ly, 0.0))
                    if dv.length > r_ana + 0.014:
                        dv = dv.normalized() * (r_ana + 0.014)
                        p = Vector((lx + dv.x, ly + dv.y, p.z))
                    if sgn < 0 and p.x > -0.015: p.x = -0.015
                    elif sgn > 0 and p.x < 0.015: p.x = 0.015
                    gp[r][c] = p
            gn = recompute_grid_normals(gp, lambda r, c, p: Vector((lx, ly, p.z)), wrap_u=True)
            add_clean_plate(bm, gp, gn, thickness=thick, mat_outer=mat_fn, mat_rim=2, wrap_u=True, edge_taper=0.58)

        # 1. Dark Gunmetal inner mechanical sleeve
        make_tier(0.006, zt - 0.006, -0.002, 0.005, 2, rows=3)
        # 2. Faceted Crimson-Red Upper Thigh Shield
        make_tier(0.142, zt,         0.005, 0.012, 0, front_peak=-0.006, rows=3)
        # 3. Silver-Titanium Knee Joint Band
        make_tier(0.126, 0.148,      0.004, 0.009, 3, rows=2)
        # 4. Prominent Angular Beveled GOLD Shin/Knee-Cap Guard!
        make_tier(0.072, 0.128,      0.009, 0.013, 1, front_peak=0.009, rows=3)
        # 5. Flared Crimson-Red Lower Ankle Boot Cuff!
        make_tier(0.032, 0.076,      0.006, 0.012, 0, flare_bot=0.005, rows=3)
        # 6. INTEGRATED Mechanical Dark-Gray Hoof Boot WITH FLUSH GLOWING CYAN TOE PANEL!
        # Built DIRECTLY into the hoof faces (c=0, 9 front facing -Y; c=4,5 back on hind legs) -> ZERO floating tabs!!
        def hoof_mat(r, c):
            # Front center hoof faces glow vivid electric cyan right inside the boot!
            if c in (0, C - 1):
                return 4  # cyan_legs
            if (not is_front) and c in (C // 2 - 1, C // 2):
                return 4
            return 2  # dark gunmetal mechanical hoof

        make_tier(0.004, 0.036, 0.007, 0.012, hoof_mat, flare_bot=0.004, rows=2)
        finalize_obj(lname, bm, mat_list, col_legs, triangulate=True)


# ==============================================================================
# 5. 07_Nanotech_Blades — 6 CHUNKY, SCULPTED, BEVELED MK 85 WING BLADES!
#    Bold gold wing-root arms + thick red beveled blade frame + vivid cyan plasma crystal core!
# ==============================================================================

def build_nanotech_blades(mats, col_blades):
    def make_blade(name, root_pos, rot_deg, length, width, thick, plasma_mat):
        bm = bmesh.new()
        w_mats = [mats["red"], mats["gold"], plasma_mat, mats["gunmetal"]]

        # Bold sculptural GOLD mechanical wing-root arm (prominent golden chevron harness in Back View!)
        arm_prof = [
            (0.00,          0.46 * width, -0.36 * width, 0.85 * thick),
            (0.16 * length, 0.68 * width, -0.46 * width, 1.00 * thick),
            (0.36 * length, 0.56 * width, -0.38 * width, 0.78 * thick),
        ]
        a_rings = []
        for y, zt, zb, tx in arm_prof:
            a_rings.append([bm.verts.new(p) for p in [
                (0.0, y, zt), (tx, y, zt * 0.35), (tx * 0.85, y, zb * 0.35),
                (0.0, y, zb), (-tx * 0.85, y, zb * 0.35), (-tx, y, zt * 0.35),
            ]])
        for i in range(len(a_rings) - 1):
            a, b = a_rings[i], a_rings[i + 1]
            for k in range(6):
                k2 = (k + 1) % 6
                bm.faces.new([a[k], a[k2], b[k2], b[k]]).material_index = 1
        bm.faces.new(list(reversed(a_rings[0]))).material_index = 3
        bm.faces.new(a_rings[-1]).material_index = 1

        # Thick sculpted Crimson-Red upper blade spine & point
        red_prof = [
            (0.20 * length,  0.64 * width,  0.06 * width, 0.72 * thick),
            (0.46 * length,  0.84 * width,  0.12 * width, 0.68 * thick),
            (0.75 * length,  0.66 * width,  0.08 * width, 0.48 * thick),
            (0.94 * length,  0.24 * width,  0.00 * width, 0.22 * thick),
        ]
        s_rings = []
        for y, zt, zb, tx in red_prof:
            zm = 0.55 * zt + 0.45 * zb
            s_rings.append([bm.verts.new(p) for p in [
                (0.0, y, zt), (tx, y, zm), (tx * 0.55, y, zb), (-tx * 0.55, y, zb), (-tx, y, zm)
            ]])
        for i in range(len(s_rings) - 1):
            a, b = s_rings[i], s_rings[i + 1]
            for k in range(5):
                k2 = (k + 1) % 5
                bm.faces.new([a[k], a[k2], b[k2], b[k]]).material_index = 1 if k == 2 else 0
        bm.faces.new(list(reversed(s_rings[0]))).material_index = 1
        tip = bm.verts.new((0.0, 1.06 * length, 0.05 * width))
        for k in range(5):
            k2 = (k + 1) % 5
            bm.faces.new([s_rings[-1][k], s_rings[-1][k2], tip]).material_index = 0

        # Vivid glowing electric-cyan energy edge core (subdivided cleanly along length for base-to-tip lighting!)
        pl_prof = [
            (0.22 * length,  0.16 * width, -0.34 * width, 0.52 * thick),
            (0.38 * length,  0.18 * width, -0.45 * width, 0.50 * thick),
            (0.56 * length,  0.16 * width, -0.46 * width, 0.44 * thick),
            (0.74 * length,  0.12 * width, -0.35 * width, 0.32 * thick),
            (0.89 * length,  0.05 * width, -0.12 * width, 0.18 * thick),
        ]
        p_rings = []
        for y, zt, zb, tx in pl_prof:
            zm = 0.5 * (zt + zb)
            p_rings.append([bm.verts.new(p) for p in [
                (0.0, y, zt), (tx, y, zm), (0.0, y, zb), (-tx, y, zm)
            ]])
        for i in range(len(p_rings) - 1):
            a, b = p_rings[i], p_rings[i + 1]
            for k in range(4):
                k2 = (k + 1) % 4
                bm.faces.new([a[k], a[k2], b[k2], b[k]]).material_index = 2
        bm.faces.new(list(reversed(p_rings[0]))).material_index = 2
        p_tip = bm.verts.new((0.0, 0.98 * length, -0.02 * width))
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new([p_rings[-1][k], p_rings[-1][k2], p_tip]).material_index = 2

        # Lower red beveled fin rail
        fin_prof = [
            (0.26 * length, -0.30 * width, -0.48 * width, 0.54 * thick),
            (0.58 * length, -0.36 * width, -0.50 * width, 0.32 * thick),
        ]
        f_rings = []
        for y, zt, zb, tx in fin_prof:
            zm = 0.5 * (zt + zb)
            f_rings.append([bm.verts.new(p) for p in [
                (0.0, y, zt), (tx, y, zm), (0.0, y, zb), (-tx, y, zm)
            ]])
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new([f_rings[0][k], f_rings[0][k2], f_rings[1][k2], f_rings[1][k]]).material_index = 0
        ftip = bm.verts.new((0.0, 0.70 * length, -0.34 * width))
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new([f_rings[1][k], f_rings[1][k2], ftip]).material_index = 0
        bm.faces.new(list(reversed(f_rings[0]))).material_index = 1

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(name, me)
        col_blades.objects.link(ob)
        for m in w_mats:
            ob.data.materials.append(m)
        ob.location = Vector(root_pos)
        rot_m = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
        ob.data.transform(rot_m)
        ob.rotation_euler = (0.0, 0.0, 0.0)
        ob.data.update()
        set_flat(ob)

    # Compact heroic swept V-fan matching Side View & Back View of media_1797419573256_1b8c5516.jpg!
    specs = [
        ("Blade_L1", (-0.092, 0.20, 0.570), (42.0,  22.0,  38.0), 0.46, 0.132, 0.040, mats["blade_p1"]),
        ("Blade_L2", (-0.106, 0.22, 0.542), (22.0,  34.0,  54.0), 0.41, 0.118, 0.036, mats["blade_p2"]),
        ("Blade_L3", (-0.112, 0.24, 0.510), ( 3.0,  44.0,  68.0), 0.35, 0.106, 0.032, mats["blade_p3"]),
        ("Blade_R1", ( 0.092, 0.20, 0.570), (42.0, -22.0, -38.0), 0.46, 0.132, 0.040, mats["blade_p1"]),
        ("Blade_R2", ( 0.106, 0.22, 0.542), (22.0, -34.0, -54.0), 0.41, 0.118, 0.036, mats["blade_p2"]),
        ("Blade_R3", ( 0.112, 0.24, 0.510), ( 3.0, -44.0, -68.0), 0.35, 0.106, 0.032, mats["blade_p3"]),
    ]
    for sp in specs:
        make_blade(*sp)


def render_4view_check():
    """Render clean 4-view comparison sheet (Front 3/4 | Front | Side | Back) with Blender 5.3 Bloom!"""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.view_settings.view_transform = "AgX"

    # Quick Blender 5.3 FOG_GLOW bloom so electric cyan glows richly like the reference!
    ng = bpy.data.node_groups.get("_CheckComp")
    if ng: bpy.data.node_groups.remove(ng)
    ng = bpy.data.node_groups.new("_CheckComp", "CompositorNodeTree")
    scene.compositing_node_group = ng
    scene.render.use_compositing = True
    if hasattr(ng, "interface"):
        ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers")
    gl = ng.nodes.new("CompositorNodeGlare")
    out_n = ng.nodes.new("NodeGroupOutput")
    for inp in gl.inputs:
        nm = inp.name.lower()
        if nm == "type": inp.default_value = "Bloom"
        elif nm == "quality": inp.default_value = "High"
        elif nm == "threshold": inp.default_value = 1.65
        elif nm == "strength": inp.default_value = 0.45
        elif nm == "size": inp.default_value = 0.54
    ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ng.links.new(gl.outputs["Image"], out_n.inputs["Image"])

    if not scene.world:
        scene.world = bpy.data.worlds.new("_CheckWorld")
    scene.world.use_nodes = True
    nt = scene.world.node_tree; nt.nodes.clear()
    wo = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (0.04, 0.045, 0.058, 1.0)
    bg.inputs[1].default_value = 1.0
    nt.links.new(bg.outputs[0], wo.inputs[0])

    bm_f = bmesh.new(); bmesh.ops.create_grid(bm_f, x_segments=1, y_segments=1, size=8.0)
    m_f = bpy.data.meshes.new("_ChkFloor"); bm_f.to_mesh(m_f); bm_f.free()
    o_f = bpy.data.objects.new("_ChkFloor", m_f); o_f.location = (0, 0, -0.002)
    mf = make_pbr_mat("_ChkFloorMat", (0.035, 0.04, 0.055), metallic=0.35, roughness=0.20, coat=0.4)
    o_f.data.materials.append(mf); scene.collection.objects.link(o_f)

    lights = []
    for ln, loc, rot, en, col_rgb, sz in [
        ("_K", (1.6, -2.0, 2.0), (50, 0, 38), 320, (1.0, 0.96, 0.92), 1.8),
        ("_F", (-2.0, -1.6, 1.2), (66, 0, -52), 160, (0.65, 0.85, 1.0), 2.0),
        ("_R", (0.2, 2.2, 1.9), (120, 0, 5), 240, (0.35, 0.80, 1.0), 1.8),
        ("_B", (0.0, -2.2, 0.65), (82, 0, 0), 110, (0.92, 0.96, 1.0), 1.5),
    ]:
        ld = bpy.data.lights.new(ln, type="AREA"); ld.energy = en; ld.color = col_rgb; ld.size = sz
        lo = bpy.data.objects.new(ln, ld); lo.location = loc; lo.rotation_euler = tuple(math.radians(a) for a in rot)
        scene.collection.objects.link(lo); lights.append((lo, ld))

    cd = bpy.data.cameras.new("_ChkCam"); cd.lens = 52
    co = bpy.data.objects.new("_ChkCam", cd); scene.collection.objects.link(co); scene.camera = co
    center = Vector((0.0, 0.12, 0.40))
    # Match EXACT turnaround orientation of media_1797419573256_1b8c5516.jpg:
    # 1. Front 3/4 (pig looking left-front -> camera at +X, -Y!)
    # 2. Front (camera at 0, -Y)
    # 3. Side (pig looking left -> camera at +X, 0!)
    # 4. Back (camera at 0, +Y)
    views = [
        ("v3_34.png",    Vector(( 1.38, -1.58, 0.56))),
        ("v3_front.png", Vector(( 0.00, -2.02, 0.42))),
        ("v3_side.png",  Vector(( 2.08,  0.14, 0.42))),
        ("v3_back.png",  Vector(( 0.00,  2.18, 0.46))),
    ]
    paths = []
    for fn, pos in views:
        co.location = pos
        co.rotation_euler = (center - pos).to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(OUT_DIR, fn)
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths.append(p)

    # Stitch 4-view horizontal strip right matching the reference sheet layout!
    tiles = []
    for p in paths:
        im = bpy.data.images.load(p, check_existing=False)
        arr = np.empty(640 * 640 * 4, dtype=np.float32)
        im.pixels.foreach_get(arr)
        tiles.append(arr.reshape((640, 640, 4)))
        bpy.data.images.remove(im)
    strip = np.concatenate(tiles, axis=1)
    out_im = bpy.data.images.new("_V3Strip", width=640*4, height=640, alpha=True)
    out_im.pixels.foreach_set(strip.ravel())
    out_path = os.path.join(OUT_DIR, "v3_turnaround_4view.png")
    out_im.filepath_raw = out_path; out_im.file_format = "PNG"; out_im.save()
    bpy.data.images.remove(out_im)

    bpy.data.objects.remove(co, do_unlink=True); bpy.data.cameras.remove(cd)
    bpy.data.objects.remove(o_f, do_unlink=True); bpy.data.meshes.remove(m_f); bpy.data.materials.remove(mf)
    for lo, ld in lights:
        bpy.data.objects.remove(lo, do_unlink=True); bpy.data.lights.remove(ld)
    print("Rendered V3 4-view turnaround sheet:", out_path)


def fix_pig_curly_tail(pig):
    """Replace the glitched AI-generated forked tail (Y > 0.515) on BasePig_LowPoly
    with an adorable, watertight, low-poly spiral curly pink pig tail matching the
    Back View of the reference turnaround, UV-mapped seamlessly to the pig's own pink skin!
    """
    bm = bmesh.new()
    bm.from_mesh(pig.data)
    uv_layer = bm.loops.layers.uv.active
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Sample clean pink rump skin UV from faces right next to the tail root (Y in 0.44..0.50, Z in 0.39..0.46)
    sample_uvs = []
    for f in bm.faces:
        c = f.calc_center_median()
        if 0.44 < c.y < 0.50 and 0.39 < c.z < 0.46 and abs(c.x) < 0.08:
            for lp in f.loops:
                sample_uvs.append(lp[uv_layer].uv.copy())
    if sample_uvs:
        pink_uv = Vector((sum(u.x for u in sample_uvs) / len(sample_uvs),
                          sum(u.y for u in sample_uvs) / len(sample_uvs)))
    else:
        pink_uv = Vector((0.5, 0.5))

    # Delete glitched forked tail geometry strictly past Y > 0.512
    del_verts = [v for v in bm.verts if v.co.y > 0.512]
    if del_verts:
        bmesh.ops.delete(bm, geom=del_verts, context="VERTS")

    # Cap any small open boundary hole at the tail root on the rump cleanly
    open_edges = [e for e in bm.edges if e.is_boundary and e.verts[0].co.y > 0.46]
    if open_edges:
        bmesh.ops.holes_fill(bm, edges=open_edges, sides=0)

    # Sculpt a super cute, plump, clean low-poly spiral curly pig tail tucked neatly at (0, 0.495, 0.432)!
    # Matches Back View of reference turnaround: tight cute cinnamon-roll curl facing backward!
    n_seg = 18
    n_ring = 7
    rings = []
    # Smooth spiral curve starting embedded inside rump (Y=0.475) -> emerging backward to Y=0.555 -> tight spiral coil!
    pts_path = []
    rads_path = []
    for i in range(n_seg + 1):
        u = i / n_seg
        if u < 0.25:
            # Smooth stem emerging slightly back from rump
            t = u / 0.25
            pt = Vector((0.0, 0.475 + 0.055 * t, 0.425 + 0.008 * t))
            rad = 0.022 - 0.004 * t
        else:
            # Cute spiral coil (1.35 full turns in XZ plane with slight +Y spiral depth!)
            t = (u - 0.25) / 0.75
            theta = t * (1.38 * 2.0 * math.pi) - 0.45 * math.pi
            coil_r = 0.044 * (1.0 - 0.58 * t)
            x = math.cos(theta) * coil_r
            z = 0.448 + math.sin(theta) * coil_r
            y = 0.530 + 0.036 * math.sin(t * math.pi * 0.85) + 0.014 * t
            pt = Vector((x, y, z))
            rad = 0.018 * (1.0 - 0.62 * t)
        pts_path.append(pt)
        rads_path.append(rad)

    for i in range(n_seg + 1):
        p = pts_path[i]
        rad = rads_path[i]
        tang = (pts_path[min(n_seg, i + 1)] - pts_path[max(0, i - 1)]).normalized()
        up_ref = Vector((0.0, 1.0, 0.0)) if abs(tang.y) < 0.85 else Vector((0.0, 0.0, 1.0))
        binorm = tang.cross(up_ref).normalized()
        norm = binorm.cross(tang).normalized()
        ring = []
        for k in range(n_ring):
            a = (k / n_ring) * 2.0 * math.pi
            v = bm.verts.new(p + (norm * math.cos(a) + binorm * math.sin(a)) * rad)
            ring.append(v)
        rings.append(ring)

    new_faces = []
    for i in range(n_seg):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n_ring):
            k2 = (k + 1) % n_ring
            new_faces.append(bm.faces.new([r0[k], r0[k2], r1[k2], r1[k]]))
    # Rounded tapered tip cap
    tip_v = bm.verts.new(pts_path[-1] + (pts_path[-1] - pts_path[-2]).normalized() * 0.008)
    for k in range(n_ring):
        k2 = (k + 1) % n_ring
        new_faces.append(bm.faces.new([rings[-1][k], rings[-1][k2], tip_v]))
    # Base cap inside rump
    new_faces.append(bm.faces.new(list(reversed(rings[0]))))

    # Assign pig's exact pink skin UV to every new curly tail loop!
    for f in new_faces:
        f.material_index = 0
        for lp in f.loops:
            lp[uv_layer].uv = pink_uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(pig.data)
    bm.free()
    pig.data.update()
    set_flat(pig)
    print(f"Replaced glitched forked tail with clean spiral curly pig tail! (pink_uv=({pink_uv.x:.3f},{pink_uv.y:.3f}))")


def run_step1():
    cols = setup_collections()
    pig = load_or_prepare_base_pig(cols["01_Base_Pig"])
    fix_pig_curly_tail(pig)
    mats = build_materials()
    bvh = build_clean_bvh(pig)

    build_arc_reactor(mats, cols["02_Arc_Reactor"])
    build_chest_and_body(bvh, mats, cols["03_Chest_Armor"], cols["04_Body_Armor"])
    build_leg_armor(bvh, mats, cols["05_Leg_Armor"])
    build_helmet(bvh, mats, cols["06_Helmet"])
    build_nanotech_blades(mats, cols["07_Nanotech_Blades"])

    tot = 0
    for cname in COLLECTION_NAMES[:7]:
        c = cols[cname]
        ct = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in c.objects if o.type == "MESH" and not o.hide_render)
        tot += ct
        print(f"  [{cname:20s}] {ct:5d} tris")
    print(f"TOTAL V3 CLEAN SCULPTED GAME-READY POLYS: {tot} tris")

    bpy.ops.wm.save_as_mainfile(filepath=V2_ARMOR_BLEND)
    render_4view_check()


if __name__ == "__main__":
    run_step1()
