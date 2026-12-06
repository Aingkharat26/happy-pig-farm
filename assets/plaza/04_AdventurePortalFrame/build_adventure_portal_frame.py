"""Build SM_AdventurePortalFrame (Phase 2 Kit 4) in Blender 5.3 headless.

Target Roblox dimensions (1 m = 1 / 0.28 studs):
  - Outer size: 11.8 W x 12.2 H x 4.2 D studs -> 3.304 m W x 1.176 m D x 3.416 m H
  - Stepped threshold base: ~0.91 studs (0.255 m) tall (PortalVortex bottom at 0.95 studs / 0.266 m)
  - Hollow arch opening: 5.0 studs (1.400 m) wide, Z = 0.255 m to 2.220 m (7.93 studs),
    completely open through full Y depth (+/-0.60 m).
  - Front faces -Y (Blender) = -Z (Roblox). Base sits cleanly at Z = 0.0.
"""

import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

SKILLS_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\blender-skills-main\skills"
sys.path.insert(0, os.path.join(SKILLS_ROOT, "blender-retopology-uv", "scripts"))
sys.path.insert(0, os.path.join(SKILLS_ROOT, "blender-texture-baking", "scripts"))
sys.path.insert(0, os.path.join(SKILLS_ROOT, "blender-asset-qa", "scripts"))
sys.path.insert(0, os.path.join(SKILLS_ROOT, "blender-export-pipelines", "scripts"))

import uv_pack
import bake_maps
import qa_check
import export_asset

ASSET_DIR = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\PlazaAssets\04_AdventurePortalFrame"
TEX_DIR = os.path.join(ASSET_DIR, "textures")
EXPORT_DIR = os.path.join(ASSET_DIR, "export")
BLEND_PATH = os.path.join(ASSET_DIR, "04_AdventurePortalFrame.blend")
GLB_PATH = os.path.join(EXPORT_DIR, "SM_AdventurePortalFrame.glb")
PREVIEW_DIR = r"C:\Users\mketc\.gemini\antigravity\brain\6e9f1557-f598-4895-8468-c97d22de60fe"

os.makedirs(ASSET_DIR, exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(PREVIEW_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# Scale constants (Blender meters = Roblox studs * 0.28)
# ---------------------------------------------------------------------------
STUD = 0.28
TARGET_W = 11.8 * STUD   # 3.304 m
TARGET_D = 4.2 * STUD    # 1.176 m
TARGET_H = 12.2 * STUD   # 3.416 m

OPEN_HALF_W = 2.50 * STUD  # 0.700 m -> 1.400 m (5.0 studs) inner opening width
THRESH_TOP_Z = 0.255       # 0.91 studs (just below PortalVortex bottom 0.266 m)
SPRING_Z = 1.650           # Arch springline height
ARCH_B = 0.570             # Elliptical vertical semi-axis -> apex = 1.650 + 0.570 = 2.220 m (7.93 studs)

RNG = random.Random(4207)


# ---------------------------------------------------------------------------
# Procedural Stylized Material Helpers
# ---------------------------------------------------------------------------
def make_stylized_mat(name, col_a, col_b, rough=0.72, metal=0.0, bump_strength=0.12,
                      noise_scale=6.0, ao_strength=0.35, ao_tint=(0.32, 0.26, 0.36, 1.0),
                      emission_strength=0.0, top_tint=None):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = (*col_a, 1.0)
    mix_col.inputs["B"].default_value = (*col_b, 1.0)
    nt.links.new(noise.outputs["Fac"], mix_col.inputs["Factor"])

    base_sock = mix_col.outputs["Result"]

    if top_tint is not None:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
        ramp.color_ramp.elements[1].position = 0.85
        ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])

        mix_top = nt.nodes.new("ShaderNodeMix")
        mix_top.data_type = "RGBA"
        mix_top.inputs["B"].default_value = (*top_tint, 1.0)
        nt.links.new(ramp.outputs["Color"], mix_top.inputs["Factor"])
        nt.links.new(base_sock, mix_top.inputs["A"])
        base_sock = mix_top.outputs["Result"]

    if ao_strength > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 0.28

        ao_mult = nt.nodes.new("ShaderNodeMix")
        ao_mult.data_type = "RGBA"
        ao_mult.blend_type = "MULTIPLY"
        ao_mult.inputs["Factor"].default_value = 1.0
        ao_mult.inputs["B"].default_value = ao_tint
        nt.links.new(base_sock, ao_mult.inputs["A"])

        ao_inv = nt.nodes.new("ShaderNodeMath")
        ao_inv.operation = "SUBTRACT"
        ao_inv.inputs[0].default_value = 1.0
        nt.links.new(ao.outputs["AO"], ao_inv.inputs[1])

        ao_fac = nt.nodes.new("ShaderNodeMath")
        ao_fac.operation = "MULTIPLY"
        ao_fac.inputs[1].default_value = ao_strength
        nt.links.new(ao_inv.outputs["Value"], ao_fac.inputs[0])

        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        nt.links.new(ao_fac.outputs["Value"], mix_ao.inputs["Factor"])
        nt.links.new(base_sock, mix_ao.inputs["A"])
        nt.links.new(ao_mult.outputs["Result"], mix_ao.inputs["B"])
        base_sock = mix_ao.outputs["Result"]

    nt.links.new(base_sock, bsdf.inputs["Base Color"])

    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["From Min"].default_value = 0.2
    r_map.inputs["From Max"].default_value = 0.8
    r_map.inputs["To Min"].default_value = max(0.05, rough - 0.08)
    r_map.inputs["To Max"].default_value = min(0.98, rough + 0.08)
    nt.links.new(noise.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metal

    if emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*col_a, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    if bump_strength > 0.0:
        noise_b = nt.nodes.new("ShaderNodeTexNoise")
        noise_b.inputs["Scale"].default_value = noise_scale * 2.2
        noise_b.inputs["Detail"].default_value = 6.0
        noise_b.inputs["Roughness"].default_value = 0.65
        nt.links.new(tex_coord.outputs["Object"], noise_b.inputs["Vector"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.015
        nt.links.new(noise_b.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def create_materials():
    # NOTE: Blender Principled BSDF Base Color inputs are LINEAR RGB!
    # Tuned to match Happy Pig Valley (02_EntranceGate / 04_YardGroundKit) warm cozy stone & lush foliage
    # so bright cyan/violet runes & golden crown pop with crisp magical contrast!
    mats = {}
    mats["stone_light"] = make_stylized_mat(
        "M_StoneLight",
        col_a=(0.44, 0.41, 0.40), col_b=(0.35, 0.32, 0.34),
        rough=0.80, metal=0.0, bump_strength=0.16, noise_scale=7.5,
        ao_strength=0.48, ao_tint=(0.24, 0.20, 0.32, 1.0),
        top_tint=(0.56, 0.53, 0.50)
    )
    mats["stone_mid"] = make_stylized_mat(
        "M_StoneMid",
        col_a=(0.32, 0.30, 0.35), col_b=(0.25, 0.23, 0.29),
        rough=0.82, metal=0.0, bump_strength=0.18, noise_scale=6.5,
        ao_strength=0.50, ao_tint=(0.18, 0.15, 0.26, 1.0),
        top_tint=(0.42, 0.40, 0.45)
    )
    mats["stone_dark"] = make_stylized_mat(
        "M_StoneDark",
        col_a=(0.17, 0.15, 0.23), col_b=(0.12, 0.11, 0.18),
        rough=0.78, metal=0.04, bump_strength=0.14, noise_scale=8.0,
        ao_strength=0.50, ao_tint=(0.09, 0.08, 0.15, 1.0),
        top_tint=(0.24, 0.22, 0.31)
    )
    mats["stone_cream"] = make_stylized_mat(
        "M_StoneCream",
        col_a=(0.54, 0.49, 0.44), col_b=(0.44, 0.40, 0.38),
        rough=0.75, metal=0.0, bump_strength=0.12, noise_scale=7.0,
        ao_strength=0.44, ao_tint=(0.28, 0.23, 0.30, 1.0),
        top_tint=(0.64, 0.60, 0.54)
    )
    mats["rune_cyan"] = make_stylized_mat(
        "M_RuneCyan",
        col_a=(0.04, 0.85, 1.00), col_b=(0.18, 0.96, 1.00),
        rough=0.14, metal=0.08, bump_strength=0.02, noise_scale=12.0,
        ao_strength=0.04, emission_strength=0.5
    )
    mats["rune_violet"] = make_stylized_mat(
        "M_RuneViolet",
        col_a=(0.55, 0.14, 1.00), col_b=(0.74, 0.32, 1.00),
        rough=0.16, metal=0.08, bump_strength=0.02, noise_scale=12.0,
        ao_strength=0.04, emission_strength=0.5
    )
    mats["gold"] = make_stylized_mat(
        "M_Gold",
        col_a=(0.94, 0.64, 0.10), col_b=(0.82, 0.48, 0.06),
        rough=0.24, metal=0.88, bump_strength=0.03, noise_scale=10.0,
        ao_strength=0.22, ao_tint=(0.40, 0.22, 0.04, 1.0)
    )
    mats["vine"] = make_stylized_mat(
        "M_Vine",
        col_a=(0.09, 0.32, 0.08), col_b=(0.06, 0.22, 0.05),
        rough=0.68, metal=0.0, bump_strength=0.08, noise_scale=14.0,
        ao_strength=0.35, ao_tint=(0.04, 0.12, 0.04, 1.0),
        top_tint=(0.18, 0.46, 0.11)
    )
    mats["leaf"] = make_stylized_mat(
        "M_Leaf",
        col_a=(0.14, 0.48, 0.10), col_b=(0.09, 0.34, 0.07),
        rough=0.56, metal=0.0, bump_strength=0.05, noise_scale=12.0,
        ao_strength=0.32, ao_tint=(0.06, 0.18, 0.05, 1.0),
        top_tint=(0.28, 0.66, 0.14)
    )
    mats["flower_pink"] = make_stylized_mat(
        "M_FlowerPink",
        col_a=(0.96, 0.24, 0.48), col_b=(0.88, 0.16, 0.38),
        rough=0.45, metal=0.0, bump_strength=0.02, noise_scale=16.0,
        ao_strength=0.16, ao_tint=(0.42, 0.08, 0.20, 1.0)
    )
    mats["flower_yellow"] = make_stylized_mat(
        "M_FlowerYellow",
        col_a=(1.00, 0.72, 0.08), col_b=(0.95, 0.56, 0.04),
        rough=0.44, metal=0.0, bump_strength=0.02, noise_scale=16.0,
        ao_strength=0.16, ao_tint=(0.50, 0.28, 0.02, 1.0)
    )
    mats["flower_white"] = make_stylized_mat(
        "M_FlowerWhite",
        col_a=(0.96, 0.92, 0.86), col_b=(0.86, 0.82, 0.92),
        rough=0.46, metal=0.0, bump_strength=0.02, noise_scale=16.0,
        ao_strength=0.16, ao_tint=(0.42, 0.38, 0.50, 1.0)
    )
    return mats


# ---------------------------------------------------------------------------
# Clean Low-Poly Manifold BMesh Primitives (All Quads/Tris, Outward Normals)
# ---------------------------------------------------------------------------
def add_beveled_box(bm, center, size, rot=(0.0, 0.0, 0.0), bevel=0.032, segments=1,
                    mat_idx=0, taper_top=1.0, jitter=0.0):
    """Create a chunky chamfered/beveled stone block (manifold, quads/tris only)."""
    sx, sy, sz = size
    sub = bmesh.new()
    bmesh.ops.create_cube(sub, size=1.0)

    for v in sub.verts:
        t = taper_top if v.co.z > 0 else 1.0
        v.co.x *= sx * t
        v.co.y *= sy * t
        v.co.z *= sz

    max_b = min(sx, sy, sz) * 0.34
    b_amt = min(bevel, max_b)
    if b_amt > 1e-4 and segments > 0:
        bmesh.ops.bevel(
            sub, geom=list(sub.edges), offset=b_amt,
            segments=segments, profile=0.55, affect="EDGES", clamp_overlap=True
        )

    if jitter > 0.0:
        for v in sub.verts:
            v.co.x += RNG.uniform(-jitter, jitter)
            v.co.y += RNG.uniform(-jitter, jitter)
            v.co.z += RNG.uniform(-jitter * 0.5, jitter * 0.5)

    ngons = [f for f in sub.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(sub, faces=ngons)

    mat_xf = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(sub, matrix=mat_xf, verts=sub.verts)
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_sub(bm, sub, mat_idx)


def add_simple_bar(bm, center, size, rot=(0.0, 0.0, 0.0), front_taper=0.82, mat_idx=0):
    """Lightweight 12-tri tapered prism bar for crisp inlaid rune strokes."""
    sx, sy, sz = size
    sub = bmesh.new()
    bmesh.ops.create_cube(sub, size=1.0)
    for v in sub.verts:
        # Subtle bevel taper on front/back protruding faces so edges catch highlights
        t = front_taper if abs(v.co.y) > 0.0 else 1.0
        v.co.x *= sx * (0.90 if v.co.y < 0 else 0.90) if False else sx
        v.co.y *= sy
        v.co.z *= sz
    mat_xf = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(sub, matrix=mat_xf, verts=sub.verts)
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_sub(bm, sub, mat_idx)


def add_beveled_wedge(bm, p0, p1, inner_r, outer_r, depth, bevel=0.028, segments=1,
                      steps=3, mat_idx=0, center_z=SPRING_Z, a_scale=1.0, b_scale=1.0):
    """Create a curved arch voussoir or full arch collar between p0 and p1."""
    sub = bmesh.new()
    angles = [p0 + (p1 - p0) * (i / steps) for i in range(steps + 1)]
    hy = depth * 0.5

    rings = []
    for y in (-hy, hy):
        in_pts, out_pts = [], []
        for ang in angles:
            ca, sa = math.cos(ang), math.sin(ang)
            in_pts.append(sub.verts.new((inner_r * a_scale * ca, y, center_z + inner_r * b_scale * sa)))
            out_pts.append(sub.verts.new((outer_r * a_scale * ca, y, center_z + outer_r * b_scale * sa)))
        rings.append((in_pts, out_pts))

    f_in, f_out = rings[0]
    b_in, b_out = rings[1]

    for i in range(steps):
        sub.faces.new((f_in[i], f_out[i], f_out[i + 1], f_in[i + 1]))
        sub.faces.new((b_in[i + 1], b_out[i + 1], b_out[i], b_in[i]))
        sub.faces.new((f_in[i], f_in[i + 1], b_in[i + 1], b_in[i]))
        sub.faces.new((f_out[i + 1], f_out[i], b_out[i], b_out[i + 1]))

    sub.faces.new((f_in[0], b_in[0], b_out[0], f_out[0]))
    sub.faces.new((f_out[-1], b_out[-1], b_in[-1], f_in[-1]))

    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)

    sharp_edges = [e for e in sub.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(32)]
    if sharp_edges and bevel > 1e-4 and segments > 0:
        bmesh.ops.bevel(
            sub, geom=sharp_edges, offset=bevel,
            segments=segments, profile=0.55, affect="EDGES", clamp_overlap=True
        )

    ngons = [f for f in sub.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(sub, faces=ngons)
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_sub(bm, sub, mat_idx)


def add_ellipsoid(bm, center, radii, rot=(0.0, 0.0, 0.0), u_seg=8, v_seg=5, mat_idx=0):
    """Create a plump stylized rounded sphere/ellipsoid (zero n-gons)."""
    sub = bmesh.new()
    bmesh.ops.create_uvsphere(sub, u_segments=u_seg, v_segments=v_seg, radius=1.0)
    rx, ry, rz = radii
    for v in sub.verts:
        v.co.x *= rx
        v.co.y *= ry
        v.co.z *= rz
    mat_xf = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(sub, matrix=mat_xf, verts=sub.verts)
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_sub(bm, sub, mat_idx)


def add_crystal(bm, center, rx, ry, h_bot, h_top, sides=6, rot=(0.0, 0.0, 0.0), mat_idx=0):
    """Create a stylized faceted crystal diamond (bipyramid, all triangles)."""
    sub = bmesh.new()
    v_top = sub.verts.new((0.0, 0.0, h_top))
    v_bot = sub.verts.new((0.0, 0.0, -h_bot))
    ring = []
    for i in range(sides):
        ang = 2.0 * math.pi * i / sides
        ring.append(sub.verts.new((rx * math.cos(ang), ry * math.sin(ang), 0.0)))
    for i in range(sides):
        j = (i + 1) % sides
        sub.faces.new((ring[i], ring[j], v_top))
        sub.faces.new((ring[j], ring[i], v_bot))
    mat_xf = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(sub, matrix=mat_xf, verts=sub.verts)
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_sub(bm, sub, mat_idx)


def add_tube(bm, points, radii, sides=6, mat_idx=0):
    """Build a closed manifold stylized tube along 3D polyline points."""
    if len(points) < 2:
        return
    sub = bmesh.new()
    rings = []
    pts = [Vector(p) for p in points]

    prev_n = Vector((0.0, 0.0, 1.0))
    for idx, p in enumerate(pts):
        if idx == 0:
            t = (pts[1] - pts[0]).normalized()
        elif idx == len(pts) - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[idx + 1] - pts[idx - 1]).normalized()
        if t.length < 1e-6:
            t = Vector((0.0, 0.0, 1.0))

        if abs(t.dot(prev_n)) > 0.95:
            ref = Vector((1.0, 0.0, 0.0)) if abs(t.x) < 0.8 else Vector((0.0, 1.0, 0.0))
            n = (ref - t * ref.dot(t)).normalized()
        else:
            n = (prev_n - t * prev_n.dot(t)).normalized()
        b = t.cross(n).normalized()
        prev_n = n

        r = radii[idx] if isinstance(radii, (list, tuple)) else radii
        ring = []
        for s in range(sides):
            ang = 2.0 * math.pi * s / sides
            offset = (n * math.cos(ang) + b * math.sin(ang)) * r
            ring.append(sub.verts.new(p + offset))
        rings.append((ring, p, t, r))

    for i in range(len(rings) - 1):
        r0, r1 = rings[i][0], rings[i + 1][0]
        for s in range(sides):
            sn = (s + 1) % sides
            sub.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

    r_start, p_start, t_start, rad_start = rings[0]
    v_cap0 = sub.verts.new(p_start - t_start * (rad_start * 0.6))
    for s in range(sides):
        sn = (s + 1) % sides
        sub.faces.new((r_start[sn], r_start[s], v_cap0))

    r_end, p_end, t_end, rad_end = rings[-1]
    v_cap1 = sub.verts.new(p_end + t_end * (rad_end * 0.6))
    for s in range(sides):
        sn = (s + 1) % sides
        sub.faces.new((r_end[s], r_end[sn], v_cap1))

    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_sub(bm, sub, mat_idx)


def add_cylinder_capped(bm, center, radius_bot, radius_top, height, sides=10, rot=(0.0, 0.0, 0.0), mat_idx=0):
    """Create a manifold frustum/cylinder with triangle-fan caps (no n-gons)."""
    sub = bmesh.new()
    hz = height * 0.5
    v_bc = sub.verts.new((0.0, 0.0, -hz))
    v_tc = sub.verts.new((0.0, 0.0, hz))
    rb, rt = [], []
    for i in range(sides):
        ang = 2.0 * math.pi * i / sides
        ca, sa = math.cos(ang), math.sin(ang)
        rb.append(sub.verts.new((radius_bot * ca, radius_bot * sa, -hz)))
        rt.append(sub.verts.new((radius_top * ca, radius_top * sa, hz)))
    for i in range(sides):
        j = (i + 1) % sides
        sub.faces.new((rb[i], rb[j], rt[j], rt[i]))
        sub.faces.new((rb[j], rb[i], v_bc))
        sub.faces.new((rt[i], rt[j], v_tc))
    mat_xf = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(sub, matrix=mat_xf, verts=sub.verts)
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_sub(bm, sub, mat_idx)


def add_stylized_leaf(bm, pos, normal_dir, along_dir, length=0.14, width=0.075, thick=0.024, mat_idx=0):
    """Create a plump closed 3D stylized teardrop leaf (12 tris, zero n-gons)."""
    sub = bmesh.new()
    pts = [
        (0.0, 0.0, 0.0),
        (length * 0.35, -width * 0.5, 0.0),
        (length * 0.72, -width * 0.32, 0.0),
        (length, 0.0, -thick * 0.25),
        (length * 0.72, width * 0.32, 0.0),
        (length * 0.35, width * 0.5, 0.0),
        (length * 0.45, 0.0, thick * 0.75),
        (length * 0.45, 0.0, -thick * 0.55),
    ]
    vs = [sub.verts.new(p) for p in pts]
    rim = [0, 1, 2, 3, 4, 5]
    for i in range(6):
        j = (i + 1) % 6
        sub.faces.new((vs[rim[i]], vs[rim[j]], vs[6]))
        sub.faces.new((vs[rim[j]], vs[rim[i]], vs[7]))

    x_ax = Vector(along_dir).normalized()
    z_ax = Vector(normal_dir).normalized()
    if abs(x_ax.dot(z_ax)) > 0.95:
        z_ax = Vector((0.0, 0.0, 1.0)) if abs(x_ax.z) < 0.8 else Vector((0.0, -1.0, 0.0))
    y_ax = z_ax.cross(x_ax).normalized()
    z_ax = x_ax.cross(y_ax).normalized()

    rot_m = Matrix((
        (x_ax.x, y_ax.x, z_ax.x, pos[0]),
        (x_ax.y, y_ax.y, z_ax.y, pos[1]),
        (x_ax.z, y_ax.z, z_ax.z, pos[2]),
        (0.0, 0.0, 0.0, 1.0),
    ))
    bmesh.ops.transform(sub, matrix=rot_m, verts=sub.verts)
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_sub(bm, sub, mat_idx)


def add_cute_flower(bm, pos, normal_dir, scale=1.0, petal_mat=0, center_mat=0, petals=5):
    """Create a cute low-poly sculpted 5-petal blossom (single unified petal star + golden bud = ~88 tris)."""
    n = Vector(normal_dir).normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(n.z) < 0.85 else Vector((1.0, 0.0, 0.0))
    t1 = ref.cross(n).normalized()
    t2 = n.cross(t1).normalized()

    base = Vector(pos) - n * (0.016 * scale)  # seated firmly into host surface

    # Single unified 5-petal star blossom mesh (1 island instead of 5!)
    sub = bmesh.new()
    rot_off = RNG.uniform(0, 2.0 * math.pi)
    v_top = sub.verts.new((0.0, 0.0, 0.022 * scale))
    v_bot = sub.verts.new((0.0, 0.0, -0.012 * scale))
    rim_verts = []
    n_ring = petals * 4
    for i in range(n_ring):
        ang = rot_off + 2.0 * math.pi * i / n_ring
        phase = (i % 4)
        # Sculpted rounded petal lobe profile: notch -> shoulder -> tip -> shoulder
        if phase == 0:
            r = 0.026 * scale
            z = 0.004 * scale
        elif phase == 2:
            r = 0.080 * scale
            z = 0.014 * scale
        else:
            r = 0.068 * scale
            z = 0.012 * scale
        rim_verts.append(sub.verts.new((r * math.cos(ang), r * math.sin(ang), z)))

    for i in range(n_ring):
        j = (i + 1) % n_ring
        sub.faces.new((rim_verts[i], rim_verts[j], v_top))
        sub.faces.new((rim_verts[j], rim_verts[i], v_bot))

    xf = Matrix((
        (t1.x, t2.x, n.x, base.x),
        (t1.y, t2.y, n.y, base.y),
        (t1.z, t2.z, n.z, base.z),
        (0.0, 0.0, 0.0, 1.0),
    ))
    bmesh.ops.transform(sub, matrix=xf, verts=sub.verts)
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_sub(bm, sub, petal_mat)

    # Golden center bud
    c_pos = base + n * (0.024 * scale)
    add_ellipsoid(bm, c_pos, (0.028 * scale, 0.028 * scale, 0.020 * scale),
                  u_seg=6, v_seg=4, mat_idx=center_mat)


def add_rune_glyph(bm, center, face_normal_y, style="diamond", scale=1.0,
                   rune_mat=0, bezel_mat=0, tilt_z=0.0):
    """Add a crisp 3D inlaid glowing rune glyph with a subtle dark carved stone border.
    Every overlapping bar has distinct Y depth/offset (>= 0.004 m) -> ZERO z-fighting!
    """
    cx, cy, cz = center
    ny = face_normal_y  # -1 or +1
    s = scale

    def bar(ox, oz, w, h, d=0.050, ang=0.0, mat=rune_mat, y_off=0.0):
        ct, st = math.cos(tilt_z), math.sin(tilt_z)
        rx = ox * ct - oz * st
        rz = ox * st + oz * ct
        p = (cx + rx, cy + ny * y_off, cz + rz)
        add_simple_bar(bm, p, (w, d, h), rot=(0.0, -(ang + tilt_z), 0.0), mat_idx=mat)

    # Recessed dark backing tablet embedded deep into the stone block, protruding slightly
    bar(0.0, 0.0, 0.24 * s, 0.26 * s, d=0.064, ang=0.0, mat=bezel_mat, y_off=-0.014)

    if style == "diamond":
        # True crisp hollow diamond outline + glowing center jewel
        bar(-0.044 * s,  0.044 * s, 0.028 * s, 0.112 * s, d=0.046, ang=math.radians(-45), y_off=0.006)
        bar( 0.044 * s,  0.044 * s, 0.028 * s, 0.112 * s, d=0.050, ang=math.radians(45),  y_off=0.010)
        bar(-0.044 * s, -0.044 * s, 0.028 * s, 0.112 * s, d=0.050, ang=math.radians(45),  y_off=0.010)
        bar( 0.044 * s, -0.044 * s, 0.028 * s, 0.112 * s, d=0.046, ang=math.radians(-45), y_off=0.006)
        bar( 0.0,        0.0,       0.046 * s, 0.046 * s, d=0.054, ang=math.radians(45),  y_off=0.014)
    elif style == "chevron":
        bar( 0.0,        0.0,       0.030 * s, 0.195 * s, d=0.046, ang=0.0,               y_off=0.006)
        bar(-0.046 * s,  0.045 * s, 0.028 * s, 0.112 * s, d=0.050, ang=math.radians(45),  y_off=0.010)
        bar( 0.046 * s,  0.045 * s, 0.028 * s, 0.112 * s, d=0.054, ang=math.radians(-45), y_off=0.014)
        bar(-0.046 * s, -0.042 * s, 0.028 * s, 0.112 * s, d=0.050, ang=math.radians(45),  y_off=0.010)
        bar( 0.046 * s, -0.042 * s, 0.028 * s, 0.112 * s, d=0.054, ang=math.radians(-45), y_off=0.014)
    elif style == "star":
        bar(0.0, 0.0, 0.034 * s, 0.205 * s, d=0.046, ang=0.0,               y_off=0.006)
        bar(0.0, 0.0, 0.185 * s, 0.034 * s, d=0.050, ang=0.0,               y_off=0.010)
        bar(0.0, 0.0, 0.026 * s, 0.145 * s, d=0.054, ang=math.radians(45),  y_off=0.014)
        bar(0.0, 0.0, 0.026 * s, 0.145 * s, d=0.058, ang=math.radians(-45), y_off=0.018)
    elif style == "portal":
        bar(-0.064 * s, -0.015 * s, 0.030 * s, 0.155 * s, d=0.046, ang=0.0,               y_off=0.006)
        bar( 0.064 * s, -0.015 * s, 0.030 * s, 0.155 * s, d=0.046, ang=0.0,               y_off=0.006)
        bar(-0.034 * s,  0.066 * s, 0.030 * s, 0.095 * s, d=0.050, ang=math.radians(48),  y_off=0.010)
        bar( 0.034 * s,  0.066 * s, 0.030 * s, 0.095 * s, d=0.054, ang=math.radians(-48), y_off=0.014)
        bar( 0.0,       -0.012 * s, 0.048 * s, 0.070 * s, d=0.056, ang=0.0,               y_off=0.012)
    else:  # "trident"
        bar( 0.0,        0.0,       0.030 * s, 0.195 * s, d=0.046, ang=0.0, y_off=0.006)
        bar( 0.0,        0.045 * s, 0.155 * s, 0.030 * s, d=0.050, ang=0.0, y_off=0.010)
        bar(-0.066 * s,  0.072 * s, 0.028 * s, 0.076 * s, d=0.054, ang=0.0, y_off=0.014)
        bar( 0.066 * s,  0.072 * s, 0.028 * s, 0.076 * s, d=0.054, ang=0.0, y_off=0.014)
        bar( 0.0,       -0.055 * s, 0.115 * s, 0.028 * s, d=0.050, ang=0.0, y_off=0.010)


def _merge_sub(dst_bm, src_bm, mat_idx):
    vmap = {}
    for v in src_bm.verts:
        vmap[v.index] = dst_bm.verts.new(v.co)
    for f in src_bm.faces:
        try:
            nf = dst_bm.faces.new([vmap[v.index] for v in f.verts])
            nf.material_index = mat_idx
            nf.smooth = True
        except ValueError:
            pass
    src_bm.free()


# ---------------------------------------------------------------------------
# Main Asset Builder
# ---------------------------------------------------------------------------
def build_portal_frame():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mats = create_materials()
    mat_names = list(mats.keys())
    M = {name: i for i, name in enumerate(mat_names)}

    bm = bmesh.new()

    # =========================================================================
    # 1. STEPPED STONE PLINTH & THRESHOLD BASE (Z = 0.000 to Z = 0.255 m)
    #    Single solid dark foundation pad at Z=0.000..0.060 prevents any
    #    coplanar bottom faces between individual stylized masonry blocks!
    # =========================================================================
    add_beveled_box(
        bm, (0.0, 0.0, 0.030), (3.24, 1.12, 0.060),
        bevel=0.018, segments=1, mat_idx=M["stone_dark"], taper_top=0.99
    )

    # Lower tier: 7 distinct chunky stylized stone blocks with clean 1.5 cm mortar spacing
    lower_blocks = [
        (-1.38, 0.44, 1.10, 0.125, "stone_mid"),
        (-0.92, 0.44, 1.12, 0.128, "stone_light"),
        (-0.46, 0.44, 1.08, 0.122, "stone_cream"),
        ( 0.00, 0.44, 1.10, 0.124, "stone_light"),
        ( 0.46, 0.44, 1.08, 0.122, "stone_cream"),
        ( 0.92, 0.44, 1.12, 0.128, "stone_light"),
        ( 1.38, 0.44, 1.10, 0.125, "stone_mid"),
    ]
    for bx_c, bw, bd, bh, mkey in lower_blocks:
        add_beveled_box(
            bm, (bx_c, 0.0, 0.020 + bh * 0.5), (bw, bd, bh),
            bevel=0.030, segments=1, mat_idx=M[mkey], taper_top=0.96
        )

    # Solid inner mortar core for upper threshold step (Z = 0.07 to 0.235 -> clears upper_blocks z_bot=0.123!)
    add_beveled_box(
        bm, (0.0, 0.0, 0.152), (2.78, 0.82, 0.165),
        bevel=0.016, segments=1, mat_idx=M["stone_dark"]
    )

    # Upper threshold step: 5 distinct chunky blocks topping cleanly at Z = 0.255 m (0.91 studs)
    upper_blocks = [
        (-1.14, 0.54, 0.92, 0.132, "stone_light"),
        (-0.57, 0.54, 0.88, 0.128, "stone_cream"),
        ( 0.00, 0.54, 0.90, 0.130, "stone_light"),
        ( 0.57, 0.54, 0.88, 0.128, "stone_cream"),
        ( 1.14, 0.54, 0.92, 0.132, "stone_light"),
    ]
    for bx_c, bw, bd, bh, mkey in upper_blocks:
        z_bot = THRESH_TOP_Z - bh
        add_beveled_box(
            bm, (bx_c, 0.0, z_bot + bh * 0.5), (bw, bd, bh),
            bevel=0.026, segments=1, mat_idx=M[mkey], taper_top=0.97
        )

    # Carved golden & cyan threshold accent bars on front/back of upper step
    for sx in (-0.36, 0.0, 0.36):
        m_acc = M["rune_cyan"] if sx == 0.0 else M["gold"]
        add_simple_bar(bm, (sx, -0.450, 0.195), (0.20, 0.055, 0.052), mat_idx=m_acc)
        add_simple_bar(bm, (sx,  0.450, 0.195), (0.20, 0.055, 0.052), mat_idx=m_acc)

    # =========================================================================
    # 2. LEFT & RIGHT CHUNKY PILLARS + SIDE BUTTRESSES (Z = 0.24 to 1.72 m)
    #    Inner edge strictly >= OPEN_HALF_W = 0.700 m (5.0 studs opening)
    # =========================================================================
    for side in (-1.0, 1.0):
        # Plinth base under main pillar
        add_beveled_box(
            bm, (side * 1.09, 0.0, 0.355), (0.76, 0.92, 0.22),
            bevel=0.032, segments=1, mat_idx=M["stone_dark"], taper_top=0.96
        )
        # Collar molding above plinth
        add_beveled_box(
            bm, (side * 1.06, 0.0, 0.468), (0.68, 0.83, 0.092),
            bevel=0.024, segments=1, mat_idx=M["stone_cream"]
        )

        # Inner dark-stone jamb lining framing the exact 1.400 m opening cleanly
        # Inner face at |X| = 0.702 m (zero intrusion!), outer face at |X| = 0.822 m
        add_beveled_box(
            bm, (side * 0.762, 0.0, 1.05), (0.12, 0.54, 1.24),
            bevel=0.020, segments=1, mat_idx=M["stone_dark"]
        )
        # Subtle gold trim fillets along inner jamb (front & back, |X| = 0.740..0.776, centered on jamb face!)
        for fy in (-0.278, 0.278):
            add_simple_bar(bm, (side * 0.758, fy, 1.05), (0.036, 0.044, 1.14), mat_idx=M["gold"])

        # 4 stacked chunky carved stone courses per pillar (inner X at 0.775 -> clears gold fillet & jamb cleanly!)
        courses = [
            (0.640, 0.58, 0.78, 0.290, "stone_light", "chevron", "rune_cyan"),
            (0.935, 0.55, 0.73, 0.280, "stone_mid",   "diamond", "rune_violet"),
            (1.225, 0.59, 0.77, 0.290, "stone_cream", "portal",  "rune_cyan"),
            (1.505, 0.56, 0.74, 0.265, "stone_light", "trident", "rune_violet"),
        ]
        # Internal pillar core connecting all courses solidly (Z = 0.42 to 1.62 -> clears capital & top course)
        add_beveled_box(
            bm, (side * 1.06, 0.0, 1.02), (0.46, 0.60, 1.20),
            bevel=0.015, segments=1, mat_idx=M["stone_dark"]
        )
        for idx_c, (cz, cw, cd, ch, mkey, r_style, r_col) in enumerate(courses):
            cx = side * (0.775 + cw * 0.5)
            add_beveled_box(
                bm, (cx, 0.0, cz), (cw, cd, ch),
                rot=(0.0, side * RNG.uniform(-0.010, 0.010), RNG.uniform(-0.012, 0.012)),
                bevel=0.034, segments=1, mat_idx=M[mkey], jitter=0.002
            )
            front_y = -cd * 0.5 + 0.004
            back_y = cd * 0.5 - 0.004
            add_rune_glyph(bm, (cx + side * 0.01, front_y, cz), -1.0, style=r_style,
                           scale=0.92, rune_mat=M[r_col], bezel_mat=M["stone_dark"])
            # Put hero runes on alternating back pillar courses for clean UV density
            if idx_c in (0, 2):
                add_rune_glyph(bm, (cx + side * 0.01, back_y, cz), +1.0, style=r_style,
                               scale=0.86, rune_mat=M[r_col], bezel_mat=M["stone_dark"])

        # Pillar capital / impost stone at springline (Z = 1.655 to 1.790)
        add_beveled_box(
            bm, (side * 1.06, 0.0, 1.722), (0.69, 0.85, 0.135),
            bevel=0.028, segments=1, mat_idx=M["stone_cream"]
        )
        # Gold accent band tucked below capital (Z = 1.630 to 1.672 -> distinct from courses[3] top 1.6375!)
        add_beveled_box(
            bm, (side * 1.06, 0.0, 1.662), (0.65, 0.80, 0.044),
            bevel=0.010, segments=1, mat_idx=M["gold"]
        )

        # Outer shoulder buttress pedestals + glowing magic crystal finials
        # Brings outer width right to ~3.30 m (11.8 studs -> X = +/-1.65 m)
        add_beveled_box(
            bm, (side * 1.46, 0.0, 0.37), (0.34, 0.66, 0.48),
            bevel=0.030, segments=1, mat_idx=M["stone_mid"], taper_top=0.92
        )
        add_beveled_box(
            bm, (side * 1.42, 0.0, 0.72), (0.30, 0.55, 0.28),
            bevel=0.028, segments=1, mat_idx=M["stone_light"], taper_top=0.88
        )
        add_beveled_box(
            bm, (side * 1.42, 0.0, 0.89), (0.36, 0.61, 0.088),
            bevel=0.022, segments=1, mat_idx=M["stone_cream"]
        )
        # Golden crystal cradle & faceted glowing rune crystal perched on outer ledge
        add_cylinder_capped(
            bm, (side * 1.42, 0.0, 0.96), 0.11, 0.085, 0.08, sides=8, mat_idx=M["gold"]
        )
        c_mat = M["rune_cyan"] if side < 0 else M["rune_violet"]
        c_sub = M["rune_violet"] if side < 0 else M["rune_cyan"]
        add_crystal(
            bm, (side * 1.42, 0.0, 1.12), rx=0.085, ry=0.085, h_bot=0.16, h_top=0.22,
            sides=6, rot=(0.0, side * 0.06, 0.3), mat_idx=c_mat
        )
        add_crystal(
            bm, (side * 1.48, -0.05, 1.05), rx=0.048, ry=0.048, h_bot=0.10, h_top=0.14,
            sides=6, rot=(0.22, side * 0.28, 0.1), mat_idx=c_sub
        )
        add_crystal(
            bm, (side * 1.36, 0.05, 1.04), rx=0.045, ry=0.045, h_bot=0.10, h_top=0.12,
            sides=6, rot=(-0.20, -side * 0.22, 0.5), mat_idx=c_sub
        )

    # =========================================================================
    # 3. CONTINUOUS INNER ARCH COLLAR + 8 STYLIZED VOUSSOIRS
    #    Inner radius scale 1.015 with 16 smooth steps -> ZERO chord intrusion!
    # =========================================================================
    add_beveled_wedge(
        bm, 0.0, math.pi,
        inner_r=1.015, outer_r=1.22, depth=0.58,
        bevel=0.016, segments=1, steps=16, mat_idx=M["stone_dark"],
        center_z=SPRING_Z, a_scale=OPEN_HALF_W, b_scale=ARCH_B
    )

    # 8 non-overlapping radiating voussoirs starting cleanly above pillar capital (a0=0.14 -> no rune clipped!)
    voussoir_specs = [
        # Right side (bottom to top)
        (0.14, 0.42, 1.90, 0.72, "stone_light", "rune_cyan",   "diamond"),
        (0.45, 0.73, 1.98, 0.79, "stone_mid",   "rune_violet", "star"),
        (0.76, 1.03, 1.92, 0.74, "stone_cream", "rune_cyan",   "chevron"),
        (1.06, 1.31, 2.00, 0.80, "stone_light", "rune_violet", "diamond"),
        # Left side (top to bottom)
        (math.pi - 1.31, math.pi - 1.06, 2.00, 0.80, "stone_light", "rune_cyan",   "diamond"),
        (math.pi - 1.03, math.pi - 0.76, 1.92, 0.74, "stone_cream", "rune_violet", "chevron"),
        (math.pi - 0.73, math.pi - 0.45, 1.98, 0.79, "stone_mid",   "rune_cyan",   "star"),
        (math.pi - 0.42, math.pi - 0.14, 1.90, 0.72, "stone_light", "rune_violet", "diamond"),
    ]
    for idx_v, (a0, a1, out_mult, v_depth, mkey, r_col, r_style) in enumerate(voussoir_specs):
        add_beveled_wedge(
            bm, a0, a1,
            inner_r=1.08, outer_r=out_mult, depth=v_depth,
            bevel=0.030, segments=1, steps=3, mat_idx=M[mkey],
            center_z=SPRING_Z, a_scale=OPEN_HALF_W, b_scale=ARCH_B
        )
        amid = 0.5 * (a0 + a1)
        rmid = 0.5 * (1.08 + out_mult)
        rx = OPEN_HALF_W * rmid * math.cos(amid)
        rz = SPRING_Z + ARCH_B * rmid * math.sin(amid)
        tilt = amid - math.pi * 0.5
        add_rune_glyph(
            bm, (rx, -v_depth * 0.5 + 0.004, rz), -1.0, style=r_style,
            scale=0.76, rune_mat=M[r_col], bezel_mat=M["stone_dark"], tilt_z=tilt
        )
        if idx_v in (1, 3, 4, 6):
            add_rune_glyph(
                bm, (rx, v_depth * 0.5 - 0.004, rz), +1.0, style=r_style,
                scale=0.72, rune_mat=M[r_col], bezel_mat=M["stone_dark"], tilt_z=tilt
            )

    # Outer golden decorative accent studs along arch shoulders (aligned cleanly to voussoir joints)
    for ang in (0.435, 0.745, 1.045, math.pi - 1.045, math.pi - 0.745, math.pi - 0.435):
        gx = OPEN_HALF_W * 1.84 * math.cos(ang)
        gz = SPRING_Z + ARCH_B * 1.84 * math.sin(ang)
        for fy in (-0.33, 0.33):
            add_ellipsoid(bm, (gx, fy, gz), (0.044, 0.044, 0.044), u_seg=6, v_seg=4, mat_idx=M["gold"])

    # =========================================================================
    # 4. HERO TOP KEYSTONE & ENCHANTED CROWN CREST (Z = 2.22 m to 3.416 m)
    # =========================================================================
    add_beveled_wedge(
        bm, math.pi * 0.5 - 0.25, math.pi * 0.5 + 0.25,
        inner_r=1.03, outer_r=2.36, depth=0.92,
        bevel=0.036, segments=1, steps=4, mat_idx=M["stone_cream"],
        center_z=SPRING_Z, a_scale=OPEN_HALF_W, b_scale=ARCH_B
    )
    add_beveled_box(
        bm, (0.0, 0.0, 2.985), (0.74, 0.84, 0.135),
        bevel=0.030, segments=1, mat_idx=M["stone_light"], taper_top=0.88
    )

    # Enchanted Medallion Crest on Front (-Y) and Back (+Y) of Keystone (strictly symmetric!)
    for ny in (-1.0, 1.0):
        my = ny * 0.455
        # Golden octagonal shield frame: rot=(90°, 22.5°, 0°) spins flat in XZ plane (zero sideways tilt!)
        add_cylinder_capped(
            bm, (0.0, my, 2.63), 0.24, 0.22, 0.11, sides=8,
            rot=(math.radians(90), math.radians(22.5), 0.0), mat_idx=M["gold"]
        )
        # Inner dark violet-slate backing disc
        add_cylinder_capped(
            bm, (0.0, my + ny * 0.028, 2.63), 0.180, 0.170, 0.08, sides=8,
            rot=(math.radians(90), math.radians(22.5), 0.0), mat_idx=M["stone_dark"]
        )
        # Hero glowing cyan faceted crystal gem in center of medallion
        add_crystal(
            bm, (0.0, my + ny * 0.068, 2.63), rx=0.105, ry=0.072, h_bot=0.150, h_top=0.150,
            sides=6, mat_idx=M["rune_cyan"]
        )
        # 4 tiny violet corner accent gems embedded symmetrically around the golden medallion rim
        for deg in (0, 90, 180, 270):
            rad = math.radians(deg)
            add_ellipsoid(
                bm, (0.182 * math.cos(rad), my + ny * 0.042, 2.63 + 0.182 * math.sin(rad)),
                (0.032, 0.032, 0.032), u_seg=6, v_seg=4, mat_idx=M["rune_violet"]
            )

    # Cute Golden Royal Adventure Crest / Crown Finial topping the keystone (reaches Z = 3.416 m)
    add_cylinder_capped(bm, (0.0, 0.0, 3.095), 0.22, 0.24, 0.11, sides=10, mat_idx=M["gold"])
    crown_prongs = [
        ( 0.00,  0.00, 0.28, 0.055,  0.00,  0.00, "rune_cyan"),
        (-0.15, -0.04, 0.19, 0.042,  0.06, -0.22, "gold"),
        ( 0.15, -0.04, 0.19, 0.042,  0.06,  0.22, "gold"),
        (-0.14,  0.06, 0.17, 0.040, -0.08, -0.20, "gold"),
        ( 0.14,  0.06, 0.17, 0.040, -0.08,  0.20, "gold"),
    ]
    for px, py, ph, prad, tx, ty, o_mat in crown_prongs:
        add_cylinder_capped(
            bm, (px, py, 3.10 + ph * 0.45), prad, prad * 0.42, ph, sides=8,
            rot=(tx, ty, 0.0), mat_idx=M["gold"]
        )
        tip_z = 3.10 + ph * 0.90
        if o_mat == "rune_cyan":
            add_crystal(
                bm, (px, py, 3.29), rx=0.072, ry=0.072, h_bot=0.10, h_top=0.126,
                sides=6, mat_idx=M["rune_cyan"]
            )
        else:
            add_ellipsoid(
                bm, (px * 1.15, py * 1.15, tip_z),
                (0.042, 0.042, 0.042), u_seg=6, v_seg=4, mat_idx=M["gold"]
            )

    for deg in (-60, -25, 25, 60, 155, 205):
        rad = math.radians(deg)
        g_mat = M["rune_violet"] if abs(deg) < 40 else M["rune_cyan"]
        add_ellipsoid(
            bm, (0.215 * math.sin(rad), -0.215 * math.cos(rad), 3.10),
            (0.032, 0.032, 0.032), u_seg=6, v_seg=4, mat_idx=g_mat
        )

    # =========================================================================
    # 5. CASCADING GREEN VINES, LEAVES, CORNER SHRUBS & CUTE FLOWERS
    # =========================================================================
    flower_mats = [M["flower_pink"], M["flower_yellow"], M["flower_white"]]

    def build_vine(pts, r_start=0.036, r_end=0.017, leaf_every=1, flower_indices=()):
        radii = [r_start + (r_end - r_start) * (i / max(1, len(pts) - 1)) for i in range(len(pts))]
        add_tube(bm, pts, radii, sides=6, mat_idx=M["vine"])
        for i in range(1, len(pts) - 1, leaf_every):
            p = Vector(pts[i])
            t = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
            out_n = Vector((p.x * 0.3, -1.0 if p.y <= 0 else 1.0, 0.25)).normalized()
            side_v = t.cross(out_n).normalized()
            for sgn in (-1.0, 1.0):
                ldir = (t * 0.45 + side_v * sgn * 0.85 + out_n * 0.25).normalized()
                l_pos = p + side_v * sgn * 0.006
                add_stylized_leaf(
                    bm, l_pos, out_n, ldir,
                    length=RNG.uniform(0.115, 0.155),
                    width=RNG.uniform(0.065, 0.090),
                    thick=0.025, mat_idx=M["leaf"]
                )
            if i in flower_indices:
                f_mat = flower_mats[i % len(flower_mats)]
                add_cute_flower(
                    bm, p + out_n * 0.022, out_n,
                    scale=RNG.uniform(1.10, 1.38),
                    petal_mat=f_mat, center_mat=M["gold"]
                )

    vine_left_front = [
        (-0.42, -0.34, 2.75),
        (-0.74, -0.40, 2.62),
        (-1.05, -0.40, 2.38),
        (-1.26, -0.38, 2.04),
        (-1.33, -0.39, 1.68),
        (-1.31, -0.38, 1.32),
        (-1.25, -0.38, 0.96),
        (-1.35, -0.37, 0.60),
        (-1.31, -0.40, 0.30),
    ]
    build_vine(vine_left_front, r_start=0.038, r_end=0.018, leaf_every=1, flower_indices=(1, 3, 5, 7))

    vine_right_front = [
        (0.46, -0.34, 2.74),
        (0.80, -0.39, 2.58),
        (1.12, -0.39, 2.30),
        (1.31, -0.37, 1.94),
        (1.35, -0.38, 1.56),
        (1.31, -0.36, 1.24),
    ]
    build_vine(vine_right_front, r_start=0.035, r_end=0.017, leaf_every=1, flower_indices=(1, 3, 4))

    vine_right_back = [
        (0.45, 0.34, 2.72),
        (0.84, 0.39, 2.52),
        (1.18, 0.39, 2.18),
        (1.33, 0.38, 1.76),
        (1.31, 0.38, 1.32),
        (1.26, 0.39, 0.88),
        (1.34, 0.40, 0.42),
    ]
    build_vine(vine_right_back, r_start=0.036, r_end=0.018, leaf_every=1, flower_indices=(1, 3, 5))

    vine_left_back = [
        (-0.50, 0.34, 2.72),
        (-0.88, 0.39, 2.48),
        (-1.20, 0.39, 2.10),
        (-1.31, 0.37, 1.66),
    ]
    build_vine(vine_left_back, r_start=0.034, r_end=0.018, leaf_every=1, flower_indices=(1, 2))

    # Plump stylized green bushes nestled tightly at corners (kept cleanly within TARGET_W/D!)
    bush_specs = [
        ((-1.43, -0.41, 0.14), (0.19, 0.16, 0.145)),
        ((-1.21, -0.46, 0.12), (0.15, 0.12, 0.125)),
        ((-1.48, -0.20, 0.16), (0.16, 0.15, 0.145)),
        (( 1.43, -0.41, 0.14), (0.19, 0.16, 0.145)),
        (( 1.21, -0.46, 0.12), (0.15, 0.12, 0.125)),
        (( 1.48, -0.20, 0.16), (0.16, 0.15, 0.145)),
        ((-1.40,  0.41, 0.13), (0.17, 0.15, 0.135)),
        (( 1.40,  0.41, 0.13), (0.17, 0.15, 0.135)),
        ((-1.20, -0.28, 2.34), (0.13, 0.12, 0.10)),
        (( 1.20, -0.28, 2.34), (0.12, 0.11, 0.09)),
    ]
    for bpos, brad in bush_specs:
        add_ellipsoid(bm, bpos, brad, u_seg=8, v_seg=6, mat_idx=M["leaf"])

    bush_flowers = [
        # Seated proudly on the outer top/front surface of each corner bush (clearly visible 5 petals!)
        ((-1.48, -0.52, 0.24), (-0.25, -0.65, 0.72), 1.40, "flower_pink"),
        ((-1.34, -0.46, 0.28), ( 0.05, -0.45, 0.89), 1.25, "flower_yellow"),
        ((-1.19, -0.55, 0.21), ( 0.10, -0.75, 0.65), 1.25, "flower_white"),
        ((-1.58, -0.26, 0.28), (-0.55, -0.35, 0.75), 1.30, "flower_pink"),
        (( 1.48, -0.52, 0.24), ( 0.25, -0.65, 0.72), 1.40, "flower_yellow"),
        (( 1.34, -0.46, 0.28), (-0.05, -0.45, 0.89), 1.30, "flower_pink"),
        (( 1.19, -0.55, 0.21), (-0.10, -0.75, 0.65), 1.25, "flower_white"),
        (( 1.58, -0.26, 0.28), ( 0.55, -0.35, 0.75), 1.30, "flower_yellow"),
        ((-1.44,  0.52, 0.23), (-0.20,  0.65, 0.73), 1.35, "flower_pink"),
        ((-1.31,  0.46, 0.26), ( 0.10,  0.45, 0.89), 1.20, "flower_white"),
        (( 1.44,  0.52, 0.23), ( 0.20,  0.65, 0.73), 1.35, "flower_yellow"),
        (( 1.31,  0.46, 0.26), (-0.10,  0.45, 0.89), 1.20, "flower_pink"),
        ((-1.24, -0.36, 2.43), (-0.30, -0.55, 0.78), 1.35, "flower_pink"),
        ((-1.12, -0.34, 2.44), (-0.10, -0.45, 0.89), 1.20, "flower_yellow"),
        (( 1.24, -0.36, 2.43), ( 0.30, -0.55, 0.78), 1.30, "flower_white"),
        (( 1.12, -0.34, 2.44), ( 0.10, -0.45, 0.89), 1.20, "flower_pink"),
    ]
    for fpos, fnrm, fsc, fmkey in bush_flowers:
        add_cute_flower(bm, fpos, fnrm, scale=fsc, petal_mat=M[fmkey], center_mat=M["gold"])

    # =========================================================================
    # 6. FINALIZE MESH, EXACT GROUNDING (Z = 0.0), SCALE & OPENING VERIFICATION
    # =========================================================================
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    min_z = min(zs)
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    for v in bm.verts:
        v.co.x -= cx
        v.co.y -= cy
        v.co.z -= min_z

    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    w_m = max(xs) - min(xs)
    d_m = max(ys) - min(ys)
    h_m = max(zs) - min(zs)
    print(f"[BUILD] Dimensions: W={w_m:.4f}m ({w_m/STUD:.2f} st), "
          f"D={d_m:.4f}m ({d_m/STUD:.2f} st), H={h_m:.4f}m ({h_m/STUD:.2f} st), "
          f"minZ={min(zs):.5f}")

    # Verify hollow center opening clearance (|x| < 0.700, z in (0.260, 2.220) ellipse)
    intruding = 0
    for v in bm.verts:
        if v.co.z > 0.262 and v.co.z < 2.218:
            if v.co.z <= SPRING_Z:
                if abs(v.co.x) < OPEN_HALF_W - 0.005:
                    intruding += 1
            else:
                nx = v.co.x / (OPEN_HALF_W - 0.005)
                nz = (v.co.z - SPRING_Z) / (ARCH_B - 0.005)
                if nx * nx + nz * nz < 1.0:
                    intruding += 1
    print(f"[BUILD] Verts intruding into hollow PortalVortex opening: {intruding}")

    mesh = bpy.data.meshes.new("SM_AdventurePortalFrame")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("SM_AdventurePortalFrame", mesh)
    bpy.context.collection.objects.link(obj)
    for mname in mat_names:
        obj.data.materials.append(mats[mname])

    for p in obj.data.polygons:
        p.use_smooth = True

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    # =========================================================================
    # 7. PIPELINE: UV PACK -> BAKE MAPS -> SINGLE BAKED MATERIAL -> QA -> EXPORT
    # =========================================================================
    print("[PIPELINE] Running uv_pack.py (1024px, margin 8px)...")
    uv_res = uv_pack.run(
        objects=["SM_AdventurePortalFrame"],
        method="smart", angle=70.0, res=1024, margin_px=8, shape="AABB"
    )
    print("[UV_PACK]", json.dumps(uv_res, indent=2))

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    print("[PIPELINE] Running bake_maps.py (OPTIX GPU, 1024px, 32 samples)...")
    try:
        bake_res = bake_maps.run(
            low="SM_AdventurePortalFrame",
            maps=["basecolor", "roughness", "metallic", "normal"],
            res=1024, samples=32, margin_px=8,
            out=TEX_DIR, name="AdventurePortalFrame", device="GPU"
        )
    except Exception as exc:
        print(f"[BAKE WARNING] GPU bake failed ({exc}), falling back to CPU...")
        bake_res = bake_maps.run(
            low="SM_AdventurePortalFrame",
            maps=["basecolor", "roughness", "metallic", "normal"],
            res=1024, samples=32, margin_px=8,
            out=TEX_DIR, name="AdventurePortalFrame", device="CPU"
        )
    print("[BAKE_MAPS]", json.dumps(bake_res, indent=2))

    baked_mat = bpy.data.materials.new(name="M_AdventurePortalFrame")
    baked_mat.use_nodes = True
    nt = baked_mat.node_tree
    nt.nodes.clear()

    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

    def load_tex(filename, is_data):
        fpath = os.path.join(TEX_DIR, filename)
        img = bpy.data.images.load(fpath, check_existing=True)
        img.colorspace_settings.name = "Non-Color" if is_data else "sRGB"
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = img
        return node

    n_bc = load_tex("T_AdventurePortalFrame_BC.png", False)
    n_r  = load_tex("T_AdventurePortalFrame_R.png", True)
    n_m  = load_tex("T_AdventurePortalFrame_M.png", True)
    n_n  = load_tex("T_AdventurePortalFrame_N.png", True)

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(n_bc.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(n_r.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(n_m.outputs["Color"], bsdf.inputs["Metallic"])
    nt.links.new(n_n.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    obj.data.materials.clear()
    obj.data.materials.append(baked_mat)
    for p in obj.data.polygons:
        p.material_index = 0

    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    print("[PIPELINE] Running qa_check.py --profile roblox...")
    qa_res = qa_check.run(objects=["SM_AdventurePortalFrame"], profile="roblox")
    print("[QA_CHECK]", json.dumps(qa_res, indent=2))

    if not qa_res["pass"]:
        print("[ERROR] QA check failed! Stopping before export.")
        sys.exit(2)

    print("[PIPELINE] Running export_asset.py --preset roblox_gltf...")
    exp_res = export_asset.run(
        preset="roblox_gltf",
        objects=["SM_AdventurePortalFrame"],
        out=GLB_PATH,
        no_anim=True
    )
    print("[EXPORT_ASSET]", json.dumps(exp_res, indent=2))

    render_previews(obj)
    print("[ALL DONE]")


def render_previews(obj):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.refresh_devices()
        gpus = [d for d in prefs.devices if d.type != "CPU"]
        if gpus:
            for d in prefs.devices:
                d.use = d.type != "CPU"
            sc.cycles.device = "GPU"
        else:
            sc.cycles.device = "CPU"
    except Exception:
        sc.cycles.device = "CPU"

    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 1024
    sc.render.resolution_y = 1024
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("PreviewWorld")
    sc.world = world
    world.use_nodes = True
    wnt = world.node_tree
    bg = wnt.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.50, 0.66, 0.82, 1.0)
        bg.inputs["Strength"].default_value = 0.75

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=5.0, depth=0.04, location=(0.0, 0.0, -0.02))
    gnd = bpy.context.active_object
    gmat = bpy.data.materials.new("M_PreviewGround")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.40, 0.36, 1.0)
    gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88
    gnd.data.materials.append(gmat)

    sun_data = bpy.data.lights.new("SunKey", type="SUN")
    sun_data.energy = 2.4
    sun_data.color = (1.0, 0.96, 0.88)
    sun_data.angle = math.radians(4.0)
    sun = bpy.data.objects.new("SunKey", sun_data)
    sun.rotation_euler = (math.radians(48), math.radians(15), math.radians(-32))
    bpy.context.collection.objects.link(sun)

    fill_data = bpy.data.lights.new("FillArea", type="AREA")
    fill_data.energy = 80.0
    fill_data.size = 4.0
    fill_data.color = (0.85, 0.92, 1.0)
    fill = bpy.data.objects.new("FillArea", fill_data)
    fill.location = (-3.5, -3.0, 3.2)
    bpy.context.collection.objects.link(fill)
    fill.rotation_euler = (Vector((0, 0, 1.6)) - fill.location).to_track_quat("-Z", "Y").to_euler()

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 45.0
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    views = [
        ("preview_front_34.png", Vector((2.3, -5.0, 2.35)), Vector((0.0, 0.0, 1.60))),
        ("preview_front_straight.png", Vector((0.0, -5.4, 1.75)), Vector((0.0, 0.0, 1.60))),
        ("preview_back_side.png", Vector((-2.9, 4.4, 2.25)), Vector((0.0, 0.0, 1.55))),
    ]
    for fname, pos, target in views:
        cam.location = pos
        cam.rotation_euler = (target - pos).to_track_quat("-Z", "Y").to_euler()
        out_p = os.path.join(PREVIEW_DIR, fname)
        sc.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[PREVIEW] Rendered {out_p}")


if __name__ == "__main__":
    build_portal_frame()
