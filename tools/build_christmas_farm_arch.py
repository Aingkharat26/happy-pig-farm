"""
Build 'Christmas Farm Arch' Skin in Blender 5.3+ for Roblox ('Raise a Piggy!').

Visual reference:
  Christmas Farm Arch (Candy Cane Exchange Shop - Event Special, 300 CC)
  - Centered at (0, 0, 0) on ground Z = 0, facing -Y (+Z Up) -> Roblox -Z Forward, +Y Up
  - Total width ~5.42 m (arch opening width 3.20 m, total height ~3.85 m)
  - Warm brown chunky wooden arch posts curving into a smooth semi-circular top arch (#7B4A28)
  - Left & right wooden picket fence wings (2 vertical pickets + 2 horizontal rails per side)
    topped with cute fluffy white snow pillows
  - Soft sculpted white snow mounds at the base of both main arch posts (flat on Z = 0.000)
  - Lush dark pine-green garland (#2F6D36) spiralling symmetrically up both posts & across the arch
  - Warm glowing golden fairy-light bulbs (#FFE082, emissive/Neon-ready) nestled along the garland
  - Thick fluffy scalloped white snow cap draped over the top crown of the arch
  - Bright Christmas-red bow (#D63031) with center knot, 2 plump loops, and 2 notched swallowtail
    hanging tails mounted at the front-top center of the arch
  - Watertight quad-dominant topology (0 ngons, 0 non-manifold, 0 z-fighting, 0 floating parts,
    clean 0-1 smart_project UVs, scale (1, 1, 1), Roblox qa_check profile ready!)
  - Collection: 'ChristmasFarmArch_Skin'

Usage:
  Live Blender / MCP:
    import build_christmas_farm_arch
    result = build_christmas_farm_arch.run()

  Headless Blender CLI (optional save/export):
    blender -b -P build_christmas_farm_arch.py -- --save-blend --export-fbx
"""

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# ============================================================
# CONFIG & PALETTE
# ============================================================
OUT_DIR = Path(r"D:\ModelPigHappyPigFarm\happy-pig-farm\assets\farm\christmas_farm_arch")
COLLECTION_NAME = "ChristmasFarmArch_Skin"

# Core architectural dimensions (meters; 1 m ~ 3.57 Roblox studs)
R_ARCH_X = 1.81       # Arch spine horizontal half-span (inner opening = 2*(1.81 - 0.21) = 3.20 m)
R_ARCH_Z = 1.66       # Arch spine vertical radius above springline
Z_SPRING = 1.80       # Height where vertical timber legs curve into the arch
POST_RX = 0.21        # Timber arch half-thickness in arch plane (0.42 m diameter)
POST_RY = 0.22        # Timber arch half-depth front-to-back (0.44 m deep)

# Picket fence wing dimensions
PICKET_XS = (2.26, 2.55)
PICKET_W = 0.15       # Width along X
PICKET_D = 0.115      # Depth along Y (proud of rails on both front and back -> 0 z-fighting!)
PICKET_TOP_Z = 0.96   # Height of rounded picket top (before snow pillow)
RAIL_X_IN = 1.90      # Anchored solidly inside main arch post (outer edge at 2.02)
RAIL_X_OUT = 2.71     # Slight overhang past outer picket -> total width = 5.42 m
RAIL_ZS = (0.29, 0.67)
RAIL_H = 0.12
RAIL_D = 0.075        # Strictly narrower than PICKET_D (0.115) & main post (0.44)


def hex_to_linear(h: str):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def s2l(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (s2l(r), s2l(g), s2l(b), 1.0)


# (hex_color, roughness, metallic, emission_hex, emission_strength)
PALETTE = {
    "M_Arch_Wood":        ("#7B4A28", 0.68, 0.0, None, 0.0),
    "M_Arch_Wood_Rail":   ("#693D20", 0.72, 0.0, None, 0.0),
    "M_Arch_Garland":     ("#2F6D36", 0.78, 0.0, None, 0.0),
    "M_Arch_Garland_Deep": ("#235629", 0.80, 0.0, None, 0.0),
    "M_Arch_FairyLight":  ("#FFE082", 0.14, 0.0, "#FFB833", 3.6),
    "M_Arch_Snow":        ("#F5F8FC", 0.76, 0.0, None, 0.0),
    "M_Arch_Bow_Red":     ("#D63031", 0.42, 0.0, None, 0.0),
}


def get_or_create_materials():
    """Create or update clean Blender 5.3 Principled BSDF materials."""
    mats = {}
    for name, (hex_col, rough, metal, em_hex, em_str) in PALETTE.items():
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            nt.nodes.clear()
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        bsdf.inputs["Base Color"].default_value = hex_to_linear(hex_col)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal

        if em_hex and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = hex_to_linear(em_hex)
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = em_str
        elif "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.0

        if name == "M_Arch_Bow_Red" and "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.25
        elif name == "M_Arch_Snow" and "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.12
            bsdf.inputs["Coat Roughness"].default_value = 0.35

        mats[name] = mat
    return mats


# ============================================================
# COLLECTION & MESH FINALIZATION HELPERS
# ============================================================
def ensure_collection(name: str):
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def remove_collection_and_objects(col_name: str):
    col = bpy.data.collections.get(col_name)
    if not col:
        return
    for ob in list(col.objects):
        mesh = ob.data if ob.type == "MESH" else None
        bpy.data.objects.remove(ob, do_unlink=True)
        if mesh and mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    bpy.data.collections.remove(col)


def cleanup_previous(clear_other_collections: bool = False):
    """Remove previous ChristmasFarmArch_Skin cleanly without touching MerryTheElf_* unless requested."""
    if bpy.context.mode != "OBJECT":
        try:
            bpy.ops.object.mode_set(mode="OBJECT")
        except Exception:
            pass

    remove_collection_and_objects(COLLECTION_NAME)

    if clear_other_collections:
        for col in list(bpy.data.collections):
            remove_collection_and_objects(col.name)
        for ob in list(bpy.context.scene.collection.objects):
            mesh = ob.data if ob.type == "MESH" else None
            bpy.data.objects.remove(ob, do_unlink=True)
            if mesh and mesh.users == 0:
                bpy.data.meshes.remove(mesh)


def finalize_mesh(bm: bmesh.types.BMesh, name: str, collection, mat_list, smooth: bool = True, auto_uv: bool = True):
    """Clean, validate (0 ngons, outward normals), convert BMesh to Object, and UV unwrap 0-1."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)

    # Guarantee 0 ngons (strict Roblox QA requirement)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Trim any unused material slots so QA reports 0 unused material slots
    used_indices = sorted({f.material_index for f in bm.faces})
    remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
    for f in bm.faces:
        f.material_index = remap[f.material_index]
    active_mats = [mat_list[i] for i in used_indices if i < len(mat_list)]

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    for m in active_mats:
        mesh.materials.append(m)

    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))

    mesh.update()

    ob = bpy.data.objects.new(name, mesh)
    collection.objects.link(ob)
    ob.location = (0.0, 0.0, 0.0)
    ob.rotation_euler = (0.0, 0.0, 0.0)
    ob.scale = (1.0, 1.0, 1.0)

    if auto_uv:
        if not mesh.uv_layers:
            mesh.uv_layers.new(name="UVMap")
        if bpy.context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(
            angle_limit=math.radians(66.0),
            island_margin=0.02,
            correct_aspect=True,
        )
        bpy.ops.object.mode_set(mode="OBJECT")
        ob.select_set(False)

    return ob


# ============================================================
# GEOMETRY PRIMITIVES (WATERTIGHT ALL-QUAD)
# ============================================================
def add_quad_sphere(bm, center, radii, subdiv=2, mat_idx=0, rot_euler=None):
    """Add a clean watertight quad sphere (0 poles, 0 ngons)."""
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.subdivide_edges(tmp, edges=tmp.edges, cuts=subdiv, use_grid_fill=True)
    for v in tmp.verts:
        v.co = v.co.normalized()
    rx, ry, rz = radii
    rot = Euler(rot_euler, "XYZ").to_matrix() if rot_euler else Matrix.Identity(3)
    c = Vector(center)
    vmap = {}
    for v in tmp.verts:
        p = Vector((v.co.x * rx, v.co.y * ry, v.co.z * rz))
        vmap[v] = bm.verts.new(c + rot @ p)
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = mat_idx
    tmp.free()
    return list(vmap.values())


def add_rounded_box(bm, center, size, rot_euler=(0.0, 0.0, 0.0), bevel_w=0.012, segments=2, mat_idx=0):
    """Add a clean watertight beveled box (quads/tris only, 0 ngons)."""
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    sx, sy, sz = size
    for v in tmp.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    if bevel_w > 0.0:
        bmesh.ops.bevel(
            tmp,
            geom=list(tmp.edges),
            offset=bevel_w,
            segments=segments,
            affect="EDGES",
            clamp_overlap=True,
        )
    ngons = [f for f in tmp.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(tmp, faces=ngons)
    rot = Euler(rot_euler, "XYZ").to_matrix()
    c = Vector(center)
    vmap = {v: bm.verts.new(c + rot @ v.co) for v in tmp.verts}
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = mat_idx
    tmp.free()


def add_lofted_tube(bm, rings, closed_caps=(True, True), mat_indices=None):
    """Create a watertight quad-dominant lofted tube from a list of equal-length rings."""
    n_rings = len(rings)
    n_seg = len(rings[0])
    bm_rings = [[bm.verts.new(p) for p in ring] for ring in rings]

    for r_i in range(n_rings - 1):
        r0 = bm_rings[r_i]
        r1 = bm_rings[r_i + 1]
        m_idx = mat_indices[r_i] if mat_indices is not None else 0
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = m_idx

    def cap_ring(ring_verts, flip=False, m_idx=0):
        center = sum((v.co for v in ring_verts), Vector((0.0, 0.0, 0.0))) / len(ring_verts)
        n_v = len(ring_verts)
        if n_v % 2 == 0 and n_v >= 6:
            inner = [bm.verts.new(center.lerp(v.co, 0.46)) for v in ring_verts]
            for s in range(n_v):
                sn = (s + 1) % n_v
                verts = (ring_verts[s], ring_verts[sn], inner[sn], inner[s])
                if flip:
                    verts = tuple(reversed(verts))
                f = bm.faces.new(verts)
                f.material_index = m_idx
            cv = bm.verts.new(center)
            if n_v % 4 == 0:
                for s in range(0, n_v, 2):
                    s1 = (s + 1) % n_v
                    s2 = (s + 2) % n_v
                    verts = (inner[s], inner[s1], inner[s2], cv)
                    if flip:
                        verts = tuple(reversed(verts))
                    f = bm.faces.new(verts)
                    f.material_index = m_idx
            else:
                for s in range(n_v):
                    sn = (s + 1) % n_v
                    verts = (inner[s], inner[sn], cv)
                    if flip:
                        verts = tuple(reversed(verts))
                    f = bm.faces.new(verts)
                    f.material_index = m_idx
        else:
            cv = bm.verts.new(center)
            for s in range(n_v):
                sn = (s + 1) % n_v
                verts = (ring_verts[s], ring_verts[sn], cv)
                if flip:
                    verts = tuple(reversed(verts))
                f = bm.faces.new(verts)
                f.material_index = m_idx

    if closed_caps[0]:
        m0 = mat_indices[0] if mat_indices else 0
        cap_ring(bm_rings[0], flip=True, m_idx=m0)
    if closed_caps[1]:
        m1 = mat_indices[-1] if mat_indices else 0
        cap_ring(bm_rings[-1], flip=False, m_idx=m1)
    return bm_rings


def make_frame_ring(center, tangent, up_hint, rx, ry, n_seg=12, roll=0.0):
    t = tangent.normalized()
    if abs(t.dot(up_hint)) > 0.96:
        up_hint = Vector((1.0, 0.0, 0.0))
    right = t.cross(up_hint).normalized()
    up = right.cross(t).normalized()
    pts = []
    for i in range(n_seg):
        a = (2.0 * math.pi * i / n_seg) + roll
        pts.append(center + right * (math.cos(a) * rx) + up * (math.sin(a) * ry))
    return pts


# ============================================================
# ARC-LENGTH PARAMETERIZED ARCH SPINE
# ============================================================
class ArchSpine:
    """
    Smooth continuous left-to-right arch spine in the XZ plane (y = 0):
      - Left vertical leg:  (-R_ARCH_X, 0, z_start) -> (-R_ARCH_X, 0, Z_SPRING)
      - Top arch curve:     theta = pi -> 0, (R_ARCH_X*cos(t), 0, Z_SPRING + R_ARCH_Z*sin(t))
      - Right vertical leg: (+R_ARCH_X, 0, Z_SPRING) -> (+R_ARCH_X, 0, z_start)

    Provides exact arc-length lookup returning (pos, tangent, n_out, b_y).
    """

    def __init__(self, z_start: float = 0.03, n_leg: int = 40, n_arc: int = 120):
        raw_pts = []
        # Left leg (bottom -> springline)
        for i in range(n_leg):
            t = i / n_leg
            raw_pts.append(Vector((-R_ARCH_X, 0.0, z_start + (Z_SPRING - z_start) * t)))
        # Top curved arch (pi -> 0 inclusive)
        for i in range(n_arc + 1):
            theta = math.pi * (1.0 - i / n_arc)
            raw_pts.append(Vector((
                R_ARCH_X * math.cos(theta),
                0.0,
                Z_SPRING + R_ARCH_Z * math.sin(theta),
            )))
        # Right leg (springline -> bottom)
        for i in range(1, n_leg + 1):
            t = i / n_leg
            raw_pts.append(Vector((R_ARCH_X, 0.0, Z_SPRING - (Z_SPRING - z_start) * t)))

        self.pts = raw_pts
        self.cum_s = [0.0]
        for i in range(1, len(raw_pts)):
            self.cum_s.append(self.cum_s[-1] + (raw_pts[i] - raw_pts[i - 1]).length)
        self.total_len = self.cum_s[-1]

    def sample(self, s_norm: float):
        """Return (pos, tangent, n_out, b_y) at normalized arc-length s_norm in [0, 1]."""
        s_norm = max(0.0, min(1.0, s_norm))
        target = s_norm * self.total_len
        # Binary search
        lo, hi = 0, len(self.cum_s) - 1
        while lo + 1 < hi:
            mid = (lo + hi) // 2
            if self.cum_s[mid] <= target:
                lo = mid
            else:
                hi = mid
        seg_len = max(1e-8, self.cum_s[hi] - self.cum_s[lo])
        alpha = (target - self.cum_s[lo]) / seg_len
        pos = self.pts[lo].lerp(self.pts[hi], alpha)

        # Smooth tangent from neighbors
        i0 = max(0, lo - 1)
        i1 = min(len(self.pts) - 1, hi + 1)
        tang = (self.pts[i1] - self.pts[i0]).normalized()
        # Outward radial normal in XZ plane: left leg -> (-1,0,0), crown -> (0,0,1), right leg -> (+1,0,0)
        n_out = Vector((-tang.z, 0.0, tang.x)).normalized()
        b_y = Vector((0.0, 1.0, 0.0))
        return pos, tang, n_out, b_y


# ============================================================
# 1. WOODEN ARCH FRAME & PICKET FENCE WINGS
# ============================================================
def build_wood_arch_and_fences(col, mats, spine: ArchSpine):
    """
    Build the chunky warm-brown curved wooden arch and left/right wooden picket fence wings.
    Bottoms of all posts sit at Z = 0.025..0.030 m (solidly buried inside the Z=0 snow mounds)
    so there are ZERO coplanar z-fighting overlaps at Z = 0.000!
    """
    bm = bmesh.new()

    # --- A. Main Continuous Curved Wooden Arch ---
    n_rings = 46
    n_seg = 16
    arch_rings = []
    for i in range(n_rings):
        s = i / (n_rings - 1)
        pos, _tang, n_out, b_y = spine.sample(s)

        # Subtle sturdy base flare near the bottom of each post (buried nicely in snow mound)
        dist_end = min(s, 1.0 - s)
        base_flare = 1.0 + 0.075 * math.exp(-((dist_end / 0.045) ** 2))

        rx = POST_RX * base_flare
        ry = POST_RY * base_flare
        ring = []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / n_seg
            ca, sa = math.cos(a), math.sin(a)
            # Soft super-ellipse shaping for warm handcrafted timber log feel
            sign_c = 1.0 if ca >= 0.0 else -1.0
            sign_s = 1.0 if sa >= 0.0 else -1.0
            sx = sign_c * (abs(ca) ** 0.94)
            sy = sign_s * (abs(sa) ** 0.94)
            ring.append(pos + n_out * (sx * rx) + (-b_y) * (sy * ry))
        arch_rings.append(ring)

    add_lofted_tube(bm, arch_rings, closed_caps=(True, True), mat_indices=[0] * (n_rings - 1))

    # --- B. Left & Right Picket Fence Wings (2 vertical pickets + 2 horizontal rails per side) ---
    for side in (-1, 1):
        # 2 Vertical Pickets (rounded rectangular timber posts with cute domed tops)
        for px_abs in PICKET_XS:
            px = side * px_abs
            picket_profile = [
                # (z, scale_x, scale_y)
                (0.025, 1.02, 1.02),   # Buried solidly inside Z=0 base snow mound
                (0.280, 1.00, 1.00),
                (0.680, 1.00, 1.00),
                (0.860, 1.00, 1.00),
                (0.915, 0.92, 0.92),   # Soft rounded shoulder
                (0.950, 0.64, 0.64),
                (PICKET_TOP_Z, 0.34, 0.34),
            ]
            p_rings = []
            hw = PICKET_W * 0.5
            hd = PICKET_D * 0.5
            for z, sc_x, sc_y in picket_profile:
                ring = []
                for k in range(12):
                    a = 2.0 * math.pi * k / 12
                    ca, sa = math.cos(a), math.sin(a)
                    # Squircle (beveled rectangle) profile for chunky stylized fence pickets
                    sc = (1.0 if ca >= 0.0 else -1.0) * (abs(ca) ** 0.58)
                    ss = (1.0 if sa >= 0.0 else -1.0) * (abs(sa) ** 0.58)
                    ring.append(Vector((px + sc * hw * sc_x, ss * hd * sc_y, z)))
                p_rings.append(ring)
            add_lofted_tube(bm, p_rings, closed_caps=(True, True), mat_indices=[0] * (len(picket_profile) - 1))

        # 2 Horizontal Rails connecting main arch post cleanly through both pickets with cute end overhang
        rail_len = RAIL_X_OUT - RAIL_X_IN
        rail_cx = side * (RAIL_X_IN + rail_len * 0.5)
        for rz in RAIL_ZS:
            add_rounded_box(
                bm,
                center=(rail_cx, 0.0, rz),
                size=(rail_len, RAIL_D, RAIL_H),
                bevel_w=0.015,
                segments=2,
                mat_idx=1,
            )

    return finalize_mesh(
        bm,
        "ChristmasFarmArch_Wood",
        col,
        [mats["M_Arch_Wood"], mats["M_Arch_Wood_Rail"]],
        smooth=True,
        auto_uv=True,
    )


# ============================================================
# 2. LUSH SPIRALLING PINE GARLAND & CROWN SWAG
# ============================================================
def _garland_helix_point(spine: ArchSpine, side: int, t: float, n_turns_half: float = 8.0):
    """
    Compute (center_pos, radial_out_dir, approx_tangent) for the symmetric spiralling garland.
    side = -1: left half (s = 0.025 -> 0.500)
    side = +1: right half (mirrored smoothly across X=0 so both halves meet at front-crown behind bow!)
    """
    s_base = 0.028
    s_top = 0.492
    s_left = s_base + (s_top - s_base) * t
    pos_l, _tang_l, n_out_l, b_y = spine.sample(s_left)

    # phi(t): starts at pi/2 (front base above snow), ends at pi/2 (front crown behind red bow)
    # Decreasing phi as t increases produces the exact '\' slant on left post & '/' slant on right post!
    phi = math.pi * 0.5 + (1.0 - t) * (n_turns_half * 2.0 * math.pi)

    # Seat garland snugly into the wooden arch (~48% embedded -> zero gaps, zero floating!)
    orb_x = POST_RX + 0.046
    orb_y = POST_RY + 0.046
    offset_l = n_out_l * (math.cos(phi) * orb_x) + (-b_y) * (math.sin(phi) * orb_y)
    pt_l = pos_l + offset_l
    out_dir_l = (n_out_l * math.cos(phi) + (-b_y) * math.sin(phi)).normalized()

    if side < 0:
        return pt_l, out_dir_l
    # Mirror across YZ plane (x -> -x) for exact bilateral symmetry
    return Vector((-pt_l.x, pt_l.y, pt_l.z)), Vector((-out_dir_l.x, out_dir_l.y, out_dir_l.z))


def build_garland(col, mats, spine: ArchSpine):
    """
    Build the lush dark pine-green garland spiralling up both arch legs and across the arch curve,
    plus a dense crown pine swag tucked behind the red bow and beneath the snow cap.
    Also returns a list of (center, outward_normal, local_radius) anchors for the fairy-light bulbs.
    """
    bm = bmesh.new()
    bulb_anchors = []

    n_turns_half = 8.0
    n_steps = 92
    n_seg = 8
    base_r = 0.094

    for side in (-1, 1):
        # Sample centerline points along the helix
        pts = []
        outs = []
        for i in range(n_steps):
            t = i / (n_steps - 1)
            pt, out_dir = _garland_helix_point(spine, side, t, n_turns_half=n_turns_half)
            pts.append(pt)
            outs.append(out_dir)

        rings = []
        for i in range(n_steps):
            t = i / (n_steps - 1)
            p_prev = pts[max(0, i - 1)]
            p_next = pts[min(n_steps - 1, i + 1)]
            tang = (p_next - p_prev).normalized()
            # Stable normal frame using radial outward direction
            n_rad = outs[i]
            b_side = tang.cross(n_rad)
            if b_side.length < 1e-5:
                b_side = Vector((0.0, 0.0, 1.0))
            else:
                b_side.normalize()
            u_rad = b_side.cross(tang).normalized()

            # Smooth taper at very start/end tips so ends tuck cleanly into snow/bow
            tip_taper = 1.0
            if i == 0:
                tip_taper = 0.58
            elif i == 1:
                tip_taper = 0.85
            elif i == n_steps - 1:
                tip_taper = 0.68

            # Organic ruffled pine-bough silhouette (no smooth rubber-hose look!)
            ring = []
            for k in range(n_seg):
                a = 2.0 * math.pi * k / n_seg
                ruffle = (
                    1.0
                    + 0.14 * math.sin(4.0 * a + i * 1.65)
                    + 0.09 * math.cos(3.0 * a - i * 1.10)
                )
                r_loc = base_r * tip_taper * ruffle
                ring.append(pts[i] + u_rad * (math.cos(a) * r_loc) + b_side * (math.sin(a) * r_loc))
            rings.append(ring)

        add_lofted_tube(bm, rings, closed_caps=(True, True), mat_indices=[0] * (n_steps - 1))

        # Collect evenly spaced fairy-light bulb anchors along this half-garland
        # Skip bulbs buried under the top snow cap so none poke through the white snow!
        n_bulbs_half = 34
        for bi in range(n_bulbs_half):
            bt = 0.022 + (0.945 - 0.022) * (bi / (n_bulbs_half - 1))
            b_pt, b_out = _garland_helix_point(spine, side, bt, n_turns_half=n_turns_half)
            # Check if point is under the top snow cap or inside the front red bow ears
            in_snow_arc = b_pt.z > (Z_SPRING + R_ARCH_Z * 0.50)
            if in_snow_arc and b_out.z > 0.35 and abs(b_out.y) < 0.65:
                continue
            if abs(b_pt.x) < 0.54 and b_pt.z > (Z_SPRING + R_ARCH_Z - 0.32) and b_pt.y < -0.05:
                continue
            bulb_anchors.append((b_pt, b_out, base_r))

    # --- Crown Pine Swag framing the Red Bow beneath the Snow Cap ---
    n_swag = 22
    swag_pts = []
    swag_outs = []
    for i in range(n_swag):
        u = i / (n_swag - 1)
        theta = math.radians(114.0 - 48.0 * u)  # Smooth arc framing bow beneath snow cap
        cx = R_ARCH_X * math.cos(theta)
        cz = Z_SPRING + R_ARCH_Z * math.sin(theta)
        n_out = Vector((R_ARCH_Z * math.cos(theta), 0.0, R_ARCH_X * math.sin(theta))).normalized()
        # Curve ends smoothly back into the wooden arch so no stick tips protrude
        y_protrude = POST_RY + 0.045 * (math.sin(math.pi * u) ** 0.7)
        pt = Vector((cx, -y_protrude, cz)) + n_out * 0.045
        swag_pts.append(pt)
        swag_outs.append((Vector((0.0, -1.0, 0.0)) * 0.90 + n_out * 0.42).normalized())

    swag_rings = []
    for i in range(n_swag):
        u = i / (n_swag - 1)
        env = 0.35 + 0.65 * (math.sin(math.pi * u) ** 0.65)
        p_prev = swag_pts[max(0, i - 1)]
        p_next = swag_pts[min(n_swag - 1, i + 1)]
        tang = (p_next - p_prev).normalized()
        n_rad = swag_outs[i]
        b_side = tang.cross(n_rad).normalized()
        u_rad = b_side.cross(tang).normalized()
        ring = []
        for k in range(8):
            a = 2.0 * math.pi * k / 8
            ruffle = 1.0 + 0.14 * math.sin(4.0 * a + i * 1.4)
            r_loc = 0.105 * env * ruffle
            ring.append(swag_pts[i] + u_rad * (math.cos(a) * r_loc) + b_side * (math.sin(a) * r_loc))
        swag_rings.append(ring)

    add_lofted_tube(bm, swag_rings, closed_caps=(True, True), mat_indices=[1] * (n_swag - 1))

    # Add 2 glowing fairy-light bulbs twinkling cleanly along the crown swag just outside the red bow ears
    for idx_s in (2, 19):
        bulb_anchors.append((swag_pts[idx_s], swag_outs[idx_s], 0.095))

    ob = finalize_mesh(
        bm,
        "ChristmasFarmArch_Garland",
        col,
        [mats["M_Arch_Garland"], mats["M_Arch_Garland_Deep"]],
        smooth=True,
        auto_uv=True,
    )
    return ob, bulb_anchors


# ============================================================
# 3. WARM GLOWING GOLDEN FAIRY-LIGHT BULBS
# ============================================================
def build_fairy_lights(col, mats, bulb_anchors):
    """
    Place warm emissive golden fairy-light bulbs nestled cleanly into the outer pine garland.
    Every bulb embeds ~35% inside the garland surface -> ZERO floating parts!
    """
    bm = bmesh.new()
    bulb_r = 0.044

    for b_pt, b_out, garl_r in bulb_anchors:
        # Seat bulb center at 0.80 * garl_r so inner surface (0.80*0.094 - 0.044 = 0.031 m)
        # penetrates deeply into the pine garland (radius >= 0.075 m) while protruding brightly!
        center = b_pt + b_out * (garl_r * 0.80)
        # Align slight teardrop elongation along b_out
        q = Vector((0.0, 0.0, 1.0)).rotation_difference(b_out)
        rot_e = q.to_euler("XYZ")
        add_quad_sphere(
            bm,
            center=center,
            radii=(bulb_r, bulb_r, bulb_r * 1.12),
            subdiv=1,
            mat_idx=0,
            rot_euler=rot_e,
        )

    return finalize_mesh(
        bm,
        "ChristmasFarmArch_Lights",
        col,
        [mats["M_Arch_FairyLight"]],
        smooth=True,
        auto_uv=True,
    )


# ============================================================
# 4. FLUFFY SNOW CAP, PICKET SNOW PILLOWS & BASE SNOW MOUNDS
# ============================================================
def build_snow(col, mats):
    """
    Build all snow elements cleanly in one mesh:
      - Thick fluffy scalloped snow cap draped over the top crown of the arch
      - 4 cute snow pillows resting snugly atop all 4 wooden fence pickets
      - 2 organic soft snow drift mounds at the base of the arch posts (strictly flat on Z = 0.000)
    """
    bm = bmesh.new()

    # --- A. Thick Fluffy White Snow Cap Draped Over Arch Crown ---
    n_cap = 28
    n_cseg = 12
    cap_rings = []
    theta_start = math.radians(146.0)
    theta_end = math.radians(34.0)

    for i in range(n_cap):
        u = i / (n_cap - 1)
        theta = theta_start + (theta_end - theta_start) * u
        cx = R_ARCH_X * math.cos(theta)
        cz = Z_SPRING + R_ARCH_Z * math.sin(theta)
        c = Vector((cx, 0.0, cz))
        n_out = Vector((R_ARCH_Z * math.cos(theta), 0.0, R_ARCH_X * math.sin(theta))).normalized()
        b_y = Vector((0.0, 1.0, 0.0))

        # Smooth pillowy envelope with rounded non-degenerate end tips
        s_env = math.sin(math.pi * u) ** 0.55
        if i in (0, n_cap - 1):
            env = 0.34
        elif i in (1, n_cap - 2):
            env = 0.62
        else:
            env = 0.25 + 0.75 * s_env

        # Soft wavy scallop drip along front & back overhangs (lifted gently behind red bow at center)
        bow_clear = 0.045 * math.exp(-(((u - 0.5) / 0.11) ** 2))
        drip_wave = (0.052 + 0.036 * math.sin(u * 7.0 * math.pi) + 0.018 * math.cos(u * 13.0 * math.pi)) * env
        crest_puff = 1.0 + 0.10 * math.sin(u * 5.0 * math.pi) + 0.06 * math.cos(u * 9.0 * math.pi)

        # Center of cross-section sits cleanly proud over the upper wood & garland (zero tangential z-fighting!)
        c_snow = c + n_out * (POST_RX + 0.055 * env)

        ring = []
        for k in range(n_cseg):
            a = 2.0 * math.pi * k / n_cseg
            ca = math.cos(a)  # Along front/back (-Y / +Y)
            sa = math.sin(a)  # Along radial (+n_out / -n_out)

            # Width front-to-back: drapes generously over arch depth + garland
            y_half = POST_RY + 0.115 * env
            y_val = -ca * y_half

            # Radial height: thick fluffy pillow on top, embedded solidly into wood on bottom
            if sa >= 0.0:
                # Plump organic snow crest (at crown ~3.88 m)
                r_n = sa * (0.175 * env * crest_puff)
            else:
                # Underside embedded inside wood arch + scalloped front/back lip overhang
                flank = abs(ca) ** 1.4
                front_lift = bow_clear if ca > 0.2 else 0.0
                r_n = sa * (0.140 * env + drip_wave * flank) + front_lift * flank

            ring.append(c_snow + n_out * r_n + b_y * y_val)
        cap_rings.append(ring)

    add_lofted_tube(bm, cap_rings, closed_caps=(True, True), mat_indices=[0] * (n_cap - 1))

    # --- B. Cute White Snow Pillows on All 4 Fence Pickets ---
    for side in (-1, 1):
        for idx_p, px_abs in enumerate(PICKET_XS):
            px = side * px_abs
            tmp = bmesh.new()
            bmesh.ops.create_cube(tmp, size=1.0)
            bmesh.ops.subdivide_edges(tmp, edges=tmp.edges, cuts=2, use_grid_fill=True)
            for v in tmp.verts:
                v.co = v.co.normalized()
            vmap = {}
            for v in tmp.verts:
                ux, uy, uz = v.co.x, v.co.y, v.co.z
                # Overhang picket edges slightly (picket half-w=0.075, half-d=0.0575)
                wx = px + ux * 0.094
                wy = uy * 0.078
                if uz >= 0.0:
                    # Plump rounded snow dome rising cleanly above picket top (0.96 -> 1.045 m)
                    wz = 0.945 + (uz ** 0.82) * 0.102
                else:
                    # Soft scalloped overhang cuff hugging the picket shoulder
                    scallop = 0.012 * math.sin((ux * 4.0 + uy * 5.0) + idx_p * 1.5)
                    wz = 0.945 + uz * 0.058 + scallop
                vmap[v] = bm.verts.new(Vector((wx, wy, wz)))
            for f in tmp.faces:
                nf = bm.faces.new([vmap[v] for v in f.verts])
                nf.material_index = 0
            tmp.free()

    # --- C. Soft Sculpted Snow Mounds at Base of Both Main Arch Posts (strictly flat at Z = 0.000) ---
    for side in (-1, 1):
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.subdivide_edges(tmp, edges=tmp.edges, cuts=3, use_grid_fill=True)
        for v in tmp.verts:
            v.co = v.co.normalized()

        vmap = {}
        x_center = side * 2.06
        rx_mound = 0.70  # Spans |x| from 1.36 m (inward doorway edge) to 2.76 m (under outer picket)
        for v in tmp.verts:
            ux, uy, uz = v.co.x, v.co.y, v.co.z
            # Keep right-handed coordinates (never mirror single axis) so winding stays outward!
            wx = x_center + ux * rx_mound
            ax = abs(wx)

            # Deeper around main arch post, tapering gently under the picket fence wing
            t_wing = max(0.0, min(1.0, (ax - R_ARCH_X) / 0.88))
            t_in = max(0.0, min(1.0, (R_ARCH_X - ax) / 0.48))
            ry_local = 0.42 * (1.0 - 0.36 * t_wing - 0.25 * t_in)
            wy = uy * ry_local

            if uz > 1e-5:
                # Multi-lobe organic drift height: tallest hugging main post, softer under pickets
                lobe_post = 0.265 * math.exp(-(((ax - R_ARCH_X) / 0.34) ** 2))
                lobe_p1 = 0.145 * math.exp(-(((ax - PICKET_XS[0]) / 0.28) ** 2))
                lobe_p2 = 0.105 * math.exp(-(((ax - PICKET_XS[1]) / 0.25) ** 2))
                lobe_in = 0.095 * math.exp(-(((ax - 1.54) / 0.20) ** 2))
                h_local = max(0.105, lobe_post + 0.65 * lobe_p1 + 0.62 * lobe_p2 + 0.45 * lobe_in)
                puff = 1.0 + 0.045 * math.sin(ax * 8.5 + wy * 6.5)
                wz = (uz ** 0.78) * h_local * puff
            else:
                # Lower hemisphere projects 1-to-1 onto flat ground disk at Z = 0.000!
                wz = 0.0

            vmap[v] = bm.verts.new(Vector((wx, wy, wz)))

        for f in tmp.faces:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.material_index = 0
        tmp.free()

    return finalize_mesh(
        bm,
        "ChristmasFarmArch_Snow",
        col,
        [mats["M_Arch_Snow"]],
        smooth=True,
        auto_uv=True,
    )


# ============================================================
# 5. BRIGHT CHRISTMAS-RED BOW (KNOT + 2 PLUMP LOOPS + 2 NOTCHED TAILS)
# ============================================================
def _add_notched_ribbon_tail(bm, side: int, knot_center: Vector, mat_idx: int = 0):
    """
    Build one watertight all-quad hanging ribbon tail with a crisp V-shaped swallowtail notch.
    """
    n_along = 7
    n_across = 5  # 4 quads across -> center column j=2 forms the crisp V-notch!

    front_grid = []
    back_grid = []

    for i in range(n_along):
        t = i / (n_along - 1)
        # Sweeps cleanly downward & outward from bottom of knot, curving slightly forward (-Y)
        cx = side * (0.062 + 0.185 * (t ** 1.05))
        cy = knot_center.y - 0.015 - 0.048 * math.sin(t * math.pi * 0.75)
        cz = knot_center.z - 0.055 - 0.490 * t
        center = Vector((cx, cy, cz))

        # Ribbon width flares gracefully toward the notched tip
        half_w = 0.046 + 0.048 * t
        half_th = 0.019 * (1.0 - 0.15 * t)

        # Tilt ribbon plane slightly outward so it fans naturally from the knot
        tilt_angle = side * (0.34 + 0.12 * t)
        right_v = Vector((math.cos(tilt_angle), 0.0, math.sin(tilt_angle))).normalized()
        down_v = Vector((side * 0.34, -0.05, -0.94)).normalized()
        fwd_v = Vector((0.0, -1.0, 0.0))  # Toward front (-Y)

        f_row = []
        b_row = []
        for j in range(n_across):
            u = -1.0 + 2.0 * j / (n_across - 1)  # -1.0, -0.5, 0.0, +0.5, +1.0
            # Pillowed thickness across ribbon width (rounded edges, plump middle)
            th_prof = half_th * (0.62 + 0.38 * math.cos(u * math.pi * 0.5))

            # Crisp V-shaped swallowtail notch recessed upward at bottom rows
            notch_up = 0.0
            if i == n_along - 1:
                notch_up = (1.0 - abs(u)) * 0.105
            elif i == n_along - 2:
                notch_up = (1.0 - abs(u)) * 0.038

            # Subtle gentle cloth curl across ribbon width
            curl_y = -0.012 * (u * u) * t

            base_p = center + right_v * (u * half_w) - down_v * notch_up + fwd_v * curl_y
            f_row.append(bm.verts.new(base_p + fwd_v * th_prof))
            b_row.append(bm.verts.new(base_p - fwd_v * th_prof))

        front_grid.append(f_row)
        back_grid.append(b_row)

    # Front & Back faces
    for i in range(n_along - 1):
        for j in range(n_across - 1):
            # Front face (normal toward -Y)
            ff = bm.faces.new((
                front_grid[i][j],
                front_grid[i + 1][j],
                front_grid[i + 1][j + 1],
                front_grid[i][j + 1],
            ))
            ff.material_index = mat_idx
            # Back face (normal toward +Y)
            bf = bm.faces.new((
                back_grid[i][j + 1],
                back_grid[i + 1][j + 1],
                back_grid[i + 1][j],
                back_grid[i][j],
            ))
            bf.material_index = mat_idx

    # Left & Right side walls
    for i in range(n_along - 1):
        lf = bm.faces.new((
            back_grid[i][0],
            back_grid[i + 1][0],
            front_grid[i + 1][0],
            front_grid[i][0],
        ))
        lf.material_index = mat_idx
        rf = bm.faces.new((
            front_grid[i][-1],
            front_grid[i + 1][-1],
            back_grid[i + 1][-1],
            back_grid[i][-1],
        ))
        rf.material_index = mat_idx

    # Top cap (embedded cleanly inside center knot) & Bottom V-notch edge cap
    for j in range(n_across - 1):
        tf = bm.faces.new((
            back_grid[0][j],
            front_grid[0][j],
            front_grid[0][j + 1],
            back_grid[0][j + 1],
        ))
        tf.material_index = mat_idx
        botf = bm.faces.new((
            front_grid[-1][j],
            back_grid[-1][j],
            back_grid[-1][j + 1],
            front_grid[-1][j + 1],
        ))
        botf.material_index = mat_idx


def build_red_bow(col, mats):
    """
    Build the iconic bright Christmas-red bow mounted at the front-top center of the arch:
      - Plump center knot + mounting core embedded cleanly into arch crown/garland
      - 2 plump 3D ribbon loops (left & right) with authentic shadowed inner loop hollows
      - 2 flared, V-notched swallowtail hanging tails
    """
    bm = bmesh.new()

    knot_c = Vector((0.0, -0.345, Z_SPRING + R_ARCH_Z - 0.01))  # (0.0, -0.345, 3.45)

    # --- A. Plump Center Knot + Rear Mounting Core ---
    add_quad_sphere(bm, knot_c, (0.112, 0.088, 0.108), subdiv=2, mat_idx=0)
    # Solid rear mounting stem anchoring bow into the crown garland & wooden arch (zero floating!)
    stem_rings = [
        [Vector((math.cos(2 * math.pi * k / 12) * 0.075, knot_c.y + 0.02, knot_c.z + math.sin(2 * math.pi * k / 12) * 0.075)) for k in range(12)],
        [Vector((math.cos(2 * math.pi * k / 12) * 0.085, knot_c.y + 0.18, knot_c.z + math.sin(2 * math.pi * k / 12) * 0.085)) for k in range(12)],
    ]
    add_lofted_tube(bm, stem_rings, closed_caps=(True, True), mat_indices=[0])

    # --- B. 2 Plump Solid Pillowy Bow Loops (Left & Right, with soft cloth fold crease!) ---
    for side in (-1, 1):
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.subdivide_edges(tmp, edges=tmp.edges, cuts=3, use_grid_fill=True)
        for v in tmp.verts:
            v.co = v.co.normalized()

        vmap = {}
        for v in tmp.verts:
            ux, uy, uz = v.co.x, v.co.y, v.co.z
            # Map t_out in [0, 1] from inner knot edge (0) to plump outer bow cheek (1)
            # Keep right-handed coordinates (never negate single axis) so winding stays outward!
            t_out = 0.5 * (1.0 + side * ux)  # 0 at knot side, 1 at outer ear tip

            # Fan height flares wide toward outer edge, pinched tightly into the center knot!
            z_flare = 0.24 + 0.76 * (t_out ** 0.65)
            # Cute slightly upward-lifted outer ear silhouette matching reference card
            z_lift = 0.045 * (t_out ** 1.2)
            # Soft pleated horizontal ribbon fold crease on the front face (-Y) near center
            pleat = 0.042 * math.exp(-((uz / 0.34) ** 2)) * math.sin(math.pi * t_out)
            front_mask = max(0.0, -uy)
            # Subtle backward wrap curve so bow ears hug the rounded arch crown naturally
            y_wrap = 0.055 * (t_out ** 1.8)

            wx = knot_c.x + side * (0.045 + 0.435 * t_out)
            # Thick plump cushion depth (0.11 m half-depth at outer wing, pinched to 0.06 m at knot)
            y_thick = 0.062 + 0.052 * (math.sin(math.pi * t_out) ** 0.7)
            wy = knot_c.y + uy * y_thick + y_wrap + pleat * front_mask
            wz = knot_c.z + uz * 0.255 * z_flare + z_lift

            vmap[v] = bm.verts.new(Vector((wx, wy, wz)))

        for f in tmp.faces:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.material_index = 0
        tmp.free()

    # --- C. 2 Flared V-Notched Hanging Ribbon Tails ---
    for side in (-1, 1):
        _add_notched_ribbon_tail(bm, side=side, knot_center=knot_c, mat_idx=0)

    return finalize_mesh(
        bm,
        "ChristmasFarmArch_Bow",
        col,
        [mats["M_Arch_Bow_Red"]],
        smooth=True,
        auto_uv=True,
    )


# ============================================================
# OPTIONAL SAVE & FBX EXPORT HELPERS
# ============================================================
def export_assets(objects, out_dir: Path = OUT_DIR, save_blend: bool = True, export_fbx: bool = True):
    """Save .blend and/or Roblox-ready .fbx for ChristmasFarmArch_Skin."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    exported = {}

    if save_blend:
        blend_path = out_dir / "ChristmasFarmArch.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        exported["blend"] = str(blend_path)

    if export_fbx:
        fbx_path = out_dir / "ChristmasFarmArch.fbx"
        if bpy.context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.object.select_all(action="DESELECT")
        for ob in objects:
            ob.select_set(True)
        if objects:
            bpy.context.view_layer.objects.active = objects[0]
        bpy.ops.export_scene.fbx(
            filepath=str(fbx_path),
            use_selection=True,
            object_types={"MESH"},
            use_mesh_modifiers=True,
            add_leaf_bones=False,
            bake_anim=False,
            apply_scale_options="FBX_SCALE_ALL",
            axis_forward="-Z",
            axis_up="Y",
            path_mode="COPY",
            embed_textures=True,
        )
        bpy.ops.object.select_all(action="DESELECT")
        exported["fbx"] = str(fbx_path)

    return exported


# ============================================================
# MAIN BUILD ENTRYPOINT
# ============================================================
def run(
    save_blend: bool = False,
    export_fbx: bool = False,
    out_dir: Path = OUT_DIR,
    clear_other_collections: bool = False,
    merge_single: bool = False,
):
    """
    Build the ChristmasFarmArch skin in the active Blender scene under 'ChristmasFarmArch_Skin'.
    Safe to call in an open Blender session (preserves MerryTheElf_* unless clear_other_collections=True).
    """
    cleanup_previous(clear_other_collections=clear_other_collections)
    mats = get_or_create_materials()
    col = ensure_collection(COLLECTION_NAME)
    spine = ArchSpine(z_start=0.030, n_leg=40, n_arc=120)

    ob_wood = build_wood_arch_and_fences(col, mats, spine)
    ob_garland, bulb_anchors = build_garland(col, mats, spine)
    ob_lights = build_fairy_lights(col, mats, bulb_anchors)
    ob_snow = build_snow(col, mats)
    ob_bow = build_red_bow(col, mats)

    objs = [ob_wood, ob_garland, ob_lights, ob_snow, ob_bow]

    if merge_single:
        if bpy.context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.object.select_all(action="DESELECT")
        for ob in objs:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = ob_wood
        bpy.ops.object.join()
        merged = bpy.context.view_layer.objects.active
        merged.name = "ChristmasFarmArch"
        merged.data.name = "ChristmasFarmArch"
        merged.location = (0.0, 0.0, 0.0)
        merged.rotation_euler = (0.0, 0.0, 0.0)
        merged.scale = (1.0, 1.0, 1.0)
        bpy.ops.object.select_all(action="DESELECT")
        objs = [merged]

    # Collect scene stats & world bounding box
    deps = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    stats = {}
    bb_min = Vector((math.inf, math.inf, math.inf))
    bb_max = Vector((-math.inf, -math.inf, -math.inf))

    for ob in objs:
        ev = ob.evaluated_get(deps)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        t = len(me.loop_triangles)
        for v in me.vertices:
            wp = ob.matrix_world @ v.co
            bb_min.x = min(bb_min.x, wp.x)
            bb_min.y = min(bb_min.y, wp.y)
            bb_min.z = min(bb_min.z, wp.z)
            bb_max.x = max(bb_max.x, wp.x)
            bb_max.y = max(bb_max.y, wp.y)
            bb_max.z = max(bb_max.z, wp.z)
        ev.to_mesh_clear()
        total_tris += t
        stats[ob.name] = {
            "tris": t,
            "dims": [round(d, 3) for d in ob.dimensions],
        }

    dims = [round(bb_max.x - bb_min.x, 3), round(bb_max.y - bb_min.y, 3), round(bb_max.z - bb_min.z, 3)]
    exported = {}
    if save_blend or export_fbx:
        exported = export_assets(objs, out_dir=out_dir, save_blend=save_blend, export_fbx=export_fbx)

    print(
        f"BUILT ChristmasFarmArch_Skin! total_tris={total_tris}, "
        f"dims(X,Y,Z)={dims}, min_z={round(bb_min.z, 4)}"
    )
    for k, v in stats.items():
        print(f"  {k}: {v['tris']} tris, dims={v['dims']}")

    return {
        "collection": COLLECTION_NAME,
        "objects": [o.name for o in objs],
        "total_tris": total_tris,
        "dims": dims,
        "bbox_min": [round(bb_min.x, 4), round(bb_min.y, 4), round(bb_min.z, 4)],
        "bbox_max": [round(bb_max.x, 4), round(bb_max.y, 4), round(bb_max.z, 4)],
        "stats": stats,
        "exported": exported,
    }


def _parse_cli_args():
    argv = sys.argv
    if "--" not in argv:
        return {}
    args = argv[argv.index("--") + 1:]
    return {
        "save_blend": "--save-blend" in args,
        "export_fbx": "--export-fbx" in args,
        "clear_other_collections": "--clear-scene" in args,
        "merge_single": "--merge" in args,
    }


if __name__ == "__main__":
    cli = _parse_cli_args()
    run(**cli)
