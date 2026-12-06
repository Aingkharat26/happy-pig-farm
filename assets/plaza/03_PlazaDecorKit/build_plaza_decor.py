"""Phase 2 Kit 3: 03_PlazaDecorKit (SM_PlazaBench, SM_PlazaBannerLamp, SM_PlazaPlanterArc)
Headless Blender 5.3 parametric generator + full blender-skills pipeline:
  uv_pack.py (1024px, margin 8px) -> bake_maps.py (OPTIX GPU, 32 samples)
  -> qa_check.py --profile roblox -> export_asset.py --preset roblox_gltf
  -> clean studio preview renders.

Scale convention: 1 Roblox stud = 0.28 Blender meters.
Orientation: Front faces -Y in Blender (= -Z in Roblox). Base rests at Z = 0.0.
"""
import argparse
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# ---- Paths & blender-skills imports -----------------------------------------
KIT_DIR = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\PlazaAssets\03_PlazaDecorKit"
SKILLS_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\blender-skills-main\skills"
BRAIN_DIR = r"C:\Users\mketc\.gemini\antigravity\brain\e28ca894-b9a6-4f22-9d40-f7761992de93"

for sub in (
    "blender-retopology-uv/scripts",
    "blender-texture-baking/scripts",
    "blender-asset-qa/scripts",
    "blender-export-pipelines/scripts",
):
    p = os.path.join(SKILLS_ROOT, sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import uv_pack  # noqa: E402
import bake_maps  # noqa: E402
import qa_check  # noqa: E402
import export_asset  # noqa: E402

STUD = 0.28  # 1 Roblox stud = 0.28 m


# ---- Scene & Mesh Utilities -------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def srgb_to_linear(c):
    def ch(v):
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (ch(c[0]), ch(c[1]), ch(c[2]), c[3] if len(c) > 3 else 1.0)


def make_stylized_mat(
    name,
    color_srgb,
    color2_srgb=None,
    roughness=0.65,
    metallic=0.0,
    noise_scale=12.0,
    noise_mix=0.08,
    ao_strength=0.22,
    ao_dist=0.18,
    bump_strength=0.0,
    bump_scale=24.0,
    wood_grain=False,
    emission_strength=0.0,
):
    """Create a rich procedural cartoon PBR material that self-bakes cleanly via Cycles."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    c1 = srgb_to_linear(color_srgb)
    c2 = srgb_to_linear(color2_srgb) if color2_srgb else (
        c1[0] * 0.86, c1[1] * 0.84, c1[2] * 0.82, 1.0
    )

    tc = nt.nodes.new("ShaderNodeTexCoord")
    if wood_grain:
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.5, 9.0, 9.0)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 4.0
        tex.inputs["Roughness"].default_value = 0.55
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    else:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 3.0
        tex.inputs["Roughness"].default_value = 0.55
        nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])

    # Base color variation
    mix_var = nt.nodes.new("ShaderNodeMix")
    mix_var.data_type = "RGBA"
    mix_var.inputs["Factor"].default_value = noise_mix
    mix_var.inputs[6].default_value = c1
    mix_var.inputs[7].default_value = c2

    # Remap noise into mix factor
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.30
    mr.inputs["From Max"].default_value = 0.70
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = min(1.0, noise_mix * 4.0)
    nt.links.new(tex.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix_var.inputs["Factor"])

    # Stylized crevice AO warmth baked right into BaseColor
    if ao_strength > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = ao_dist
        # Dark warm tint for crevices
        dark_col = (c1[0] * 0.52, c1[1] * 0.48, c1[2] * 0.45, 1.0)
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        # invert ao: factor = (1 - AO) * ao_strength
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        nt.links.new(ao.outputs["AO"], inv.inputs[1])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = ao_strength
        nt.links.new(inv.outputs["Value"], mul.inputs[0])
        nt.links.new(mul.outputs["Value"], mix_ao.inputs["Factor"])
        nt.links.new(mix_var.outputs[2], mix_ao.inputs[6])
        mix_ao.inputs[7].default_value = dark_col
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(mix_var.outputs[2], bsdf.inputs["Base Color"])

    # Slight roughness breakup
    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.inputs["From Min"].default_value = 0.25
    mr_r.inputs["From Max"].default_value = 0.75
    mr_r.inputs["To Min"].default_value = max(0.05, roughness - 0.05)
    mr_r.inputs["To Max"].default_value = min(0.98, roughness + 0.05)
    nt.links.new(tex.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic

    if emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = c1
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    if bump_strength > 0.0:
        btex = nt.nodes.new("ShaderNodeTexNoise")
        btex.inputs["Scale"].default_value = bump_scale
        btex.inputs["Detail"].default_value = 3.0
        nt.links.new(tc.outputs["Object"], btex.inputs["Vector"])
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump_strength
        bmp.inputs["Distance"].default_value = 0.006
        nt.links.new(btex.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def create_material_library():
    """Cohesive palette matching FarmAssets 01_FenceKit, 02_EntranceGate & 07_ProcessingFactory."""
    return {
        "wood_honey": make_stylized_mat(
            "Mat_WoodHoney", (0.83, 0.61, 0.39), (0.71, 0.48, 0.28),
            roughness=0.58, noise_scale=10.0, noise_mix=0.14, ao_strength=0.25,
            bump_strength=0.06, bump_scale=28.0, wood_grain=True
        ),
        "wood_light": make_stylized_mat(
            "Mat_WoodLight", (0.88, 0.68, 0.46), (0.77, 0.56, 0.35),
            roughness=0.56, noise_scale=11.0, noise_mix=0.13, ao_strength=0.24,
            bump_strength=0.05, bump_scale=28.0, wood_grain=True
        ),
        "wood_warm": make_stylized_mat(
            "Mat_WoodWarm", (0.76, 0.53, 0.33), (0.64, 0.42, 0.24),
            roughness=0.60, noise_scale=9.5, noise_mix=0.14, ao_strength=0.26,
            bump_strength=0.06, bump_scale=26.0, wood_grain=True
        ),
        "iron": make_stylized_mat(
            "Mat_WroughtIron", (0.25, 0.20, 0.18), (0.19, 0.15, 0.13),
            roughness=0.38, metallic=0.72, noise_scale=18.0, noise_mix=0.08,
            ao_strength=0.22, bump_strength=0.04, bump_scale=35.0
        ),
        "gold": make_stylized_mat(
            "Mat_Gold", (0.94, 0.75, 0.27), (0.84, 0.61, 0.18),
            roughness=0.26, metallic=0.86, noise_scale=16.0, noise_mix=0.07,
            ao_strength=0.20, bump_strength=0.02, bump_scale=30.0
        ),
        "stone_light": make_stylized_mat(
            "Mat_StoneLight", (0.84, 0.82, 0.78), (0.76, 0.73, 0.69),
            roughness=0.80, noise_scale=14.0, noise_mix=0.10, ao_strength=0.26,
            bump_strength=0.07, bump_scale=26.0
        ),
        "stone_mid": make_stylized_mat(
            "Mat_StoneMid", (0.75, 0.72, 0.68), (0.66, 0.63, 0.59),
            roughness=0.82, noise_scale=15.0, noise_mix=0.11, ao_strength=0.26,
            bump_strength=0.08, bump_scale=28.0
        ),
        "stone_cap": make_stylized_mat(
            "Mat_StoneCap", (0.93, 0.91, 0.87), (0.86, 0.84, 0.79),
            roughness=0.74, noise_scale=12.0, noise_mix=0.07, ao_strength=0.20,
            bump_strength=0.04, bump_scale=24.0
        ),
        "lantern_glow": make_stylized_mat(
            "Mat_LanternGlow", (1.00, 0.91, 0.54), (1.00, 0.82, 0.38),
            roughness=0.16, metallic=0.0, noise_scale=8.0, noise_mix=0.10,
            ao_strength=0.0, bump_strength=0.0, emission_strength=0.42
        ),
        "banner_pink": make_stylized_mat(
            "Mat_BannerPink", (0.95, 0.49, 0.68), (0.87, 0.39, 0.59),
            roughness=0.72, noise_scale=22.0, noise_mix=0.08, ao_strength=0.18,
            bump_strength=0.04, bump_scale=45.0
        ),
        "banner_cream": make_stylized_mat(
            "Mat_BannerCream", (0.98, 0.95, 0.90), (0.92, 0.88, 0.82),
            roughness=0.74, noise_scale=22.0, noise_mix=0.06, ao_strength=0.18,
            bump_strength=0.03, bump_scale=45.0
        ),
        "soil": make_stylized_mat(
            "Mat_Soil", (0.37, 0.25, 0.18), (0.28, 0.18, 0.13),
            roughness=0.92, noise_scale=20.0, noise_mix=0.16, ao_strength=0.25,
            bump_strength=0.10, bump_scale=35.0
        ),
        "foliage_main": make_stylized_mat(
            "Mat_FoliageMain", (0.34, 0.69, 0.30), (0.26, 0.58, 0.23),
            roughness=0.74, noise_scale=12.0, noise_mix=0.12, ao_strength=0.28,
            bump_strength=0.06, bump_scale=24.0
        ),
        "foliage_bright": make_stylized_mat(
            "Mat_FoliageBright", (0.43, 0.77, 0.34), (0.33, 0.66, 0.27),
            roughness=0.72, noise_scale=12.0, noise_mix=0.12, ao_strength=0.26,
            bump_strength=0.06, bump_scale=24.0
        ),
        "foliage_deep": make_stylized_mat(
            "Mat_FoliageDeep", (0.26, 0.58, 0.25), (0.19, 0.47, 0.19),
            roughness=0.76, noise_scale=12.0, noise_mix=0.12, ao_strength=0.28,
            bump_strength=0.06, bump_scale=24.0
        ),
        "flower_pink": make_stylized_mat(
            "Mat_FlowerPink", (0.96, 0.55, 0.72), (0.90, 0.45, 0.64),
            roughness=0.62, noise_scale=16.0, noise_mix=0.08, ao_strength=0.18
        ),
        "flower_yellow": make_stylized_mat(
            "Mat_FlowerYellow", (0.99, 0.84, 0.32), (0.94, 0.73, 0.20),
            roughness=0.60, noise_scale=16.0, noise_mix=0.08, ao_strength=0.18
        ),
        "flower_white": make_stylized_mat(
            "Mat_FlowerWhite", (0.98, 0.96, 0.92), (0.92, 0.89, 0.84),
            roughness=0.62, noise_scale=16.0, noise_mix=0.06, ao_strength=0.18
        ),
        "flower_center_gold": make_stylized_mat(
            "Mat_FlowerCenterGold", (0.99, 0.72, 0.18), (0.92, 0.58, 0.12),
            roughness=0.52, noise_scale=18.0, noise_mix=0.06, ao_strength=0.15
        ),
        "flower_center_pink": make_stylized_mat(
            "Mat_FlowerCenterPink", (0.92, 0.36, 0.56), (0.82, 0.28, 0.46),
            roughness=0.55, noise_scale=18.0, noise_mix=0.06, ao_strength=0.15
        ),
    }


# ---- Clean BMesh Primitive Builders -----------------------------------------
class PartBuilder:
    """Accumulates cleanly beveled, manifold, quad/tri sub-meshes with per-part materials."""

    def __init__(self, name, mats_dict):
        self.name = name
        self.mats = mats_dict
        self.mat_list = []
        self.mat_index = {}
        self.bm = bmesh.new()

    def _mid(self, mat_key):
        if mat_key not in self.mat_index:
            self.mat_index[mat_key] = len(self.mat_list)
            self.mat_list.append(self.mats[mat_key])
        return self.mat_index[mat_key]

    def _add_subbm(self, sub, mat_key, matrix=None, smooth=True):
        if matrix is not None:
            bmesh.ops.transform(sub, matrix=matrix, verts=sub.verts[:])
        # Clean tiny duplicate verts / degenerate edges before triangulation
        bmesh.ops.remove_doubles(sub, verts=sub.verts[:], dist=1e-5)
        bmesh.ops.dissolve_degenerate(sub, dist=1e-5, edges=sub.edges[:])
        # Guarantee zero n-gons (Roblox QA treats ngons as ERROR)
        ngons = [f for f in sub.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(sub, faces=ngons)
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        # Verify outward volume for closed piece
        vol = sub.calc_volume(signed=True)
        if vol < -1e-9:
            bmesh.ops.reverse_faces(sub, faces=sub.faces[:])

        mid = self._mid(mat_key)
        vmap = {}
        for v in sub.verts:
            vmap[v.index] = self.bm.verts.new(v.co)
        for f in sub.faces:
            try:
                nf = self.bm.faces.new([vmap[v.index] for v in f.verts])
                nf.material_index = mid
                nf.smooth = smooth
            except ValueError:
                pass
        sub.free()

    def add_box(self, size, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.015, segments=2, mat="wood_honey", smooth=True):
        sx, sy, sz = size
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=1.0)
        bmesh.ops.scale(sub, vec=(sx, sy, sz), verts=sub.verts[:])
        if bevel > 0.0:
            max_b = min(sx, sy, sz) * 0.42
            b = min(bevel, max_b)
            if b > 1e-4:
                bmesh.ops.bevel(
                    sub,
                    geom=list(sub.edges),
                    offset=b,
                    offset_type="OFFSET",
                    segments=segments,
                    profile=0.5,
                    affect="EDGES",
                    clamp_overlap=True,
                )
        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=smooth)

    def add_cylinder(self, r_bot, r_top, height, segs=12, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, mat="iron", smooth=True):
        """Watertight cylinder (uses clean chamfered lathe when bevel > 0 to avoid cap seam artifacts)."""
        b = min(bevel, height * 0.25, min(r_bot, r_top) * 0.35) if bevel > 0.0 else 0.0
        if b > 1e-4:
            hh = height * 0.5
            profile = [
                (max(1e-4, r_bot - b), -hh),
                (r_bot, -hh + b),
                (r_top, hh - b),
                (max(1e-4, r_top - b), hh),
            ]
            self.add_lathe(profile, segs=segs, loc=loc, rot=rot, mat=mat, smooth=smooth)
            return
        sub = bmesh.new()
        bmesh.ops.create_cone(
            sub,
            cap_ends=True,
            cap_tris=True,
            segments=segs,
            radius1=r_bot,
            radius2=r_top,
            depth=height,
        )
        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=smooth)

    def add_sphere(self, radius, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), u_segs=14, v_segs=10, mat="gold", smooth=True):
        sub = bmesh.new()
        bmesh.ops.create_uvsphere(sub, u_segments=u_segs, v_segments=v_segs, radius=radius)
        bmesh.ops.scale(sub, vec=scale, verts=sub.verts[:])
        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=smooth)

    def add_icosphere(self, radius, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), subdiv=2, wobble=0.0, seed=0, mat="foliage_main", smooth=True):
        sub = bmesh.new()
        bmesh.ops.create_icosphere(sub, subdivisions=subdiv, radius=radius)
        if wobble > 0.0:
            rng = random.Random(seed)
            for v in sub.verts:
                f = 1.0 + rng.uniform(-wobble, wobble)
                v.co *= f
        bmesh.ops.scale(sub, vec=scale, verts=sub.verts[:])
        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=smooth)

    def add_tube_along_points(self, points, radius, segs=8, closed_loop=False, cap_ends=True, mat="iron", smooth=True, radius_fn=None):
        """Build a clean watertight round tube swept along 3D polyline points."""
        pts = [Vector(p) for p in points]
        n = len(pts)
        if n < 2:
            return
        sub = bmesh.new()
        rings = []

        # Compute stable parallel-transport frames
        prev_t = None
        prev_u = None
        for i in range(n):
            if closed_loop:
                t = (pts[(i + 1) % n] - pts[(i - 1) % n]).normalized()
            elif i == 0:
                t = (pts[1] - pts[0]).normalized()
            elif i == n - 1:
                t = (pts[-1] - pts[-2]).normalized()
            else:
                t = (pts[i + 1] - pts[i - 1]).normalized()
            if t.length < 1e-6:
                t = Vector((0, 0, 1))

            if prev_u is None:
                up = Vector((1, 0, 0)) if abs(t.x) < 0.8 else Vector((0, 0, 1))
                u = t.cross(up).normalized()
            else:
                # Parallel transport prev_u onto plane perpendicular to t
                u = (prev_u - t * prev_u.dot(t))
                if u.length < 1e-5:
                    up = Vector((1, 0, 0)) if abs(t.x) < 0.8 else Vector((0, 0, 1))
                    u = t.cross(up).normalized()
                else:
                    u.normalize()
            v = t.cross(u).normalized()
            prev_t, prev_u = t, u

            r = radius_fn(i / max(1, n - 1)) if radius_fn else radius
            ring = []
            for k in range(segs):
                ang = 2.0 * math.pi * k / segs
                p = pts[i] + (u * math.cos(ang) + v * math.sin(ang)) * r
                ring.append(sub.verts.new(p))
            rings.append(ring)

        num_links = n if closed_loop else n - 1
        for i in range(num_links):
            r0 = rings[i]
            r1 = rings[(i + 1) % n]
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([r0[k], r0[k2], r1[k2], r1[k]])

        if not closed_loop and cap_ends:
            # Rounded cap center vertex (triangle fan, zero n-gons)
            t0 = (pts[1] - pts[0]).normalized()
            r0_val = radius_fn(0.0) if radius_fn else radius
            c0 = sub.verts.new(pts[0] - t0 * (r0_val * 0.45))
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([rings[0][k2], rings[0][k], c0])

            t1 = (pts[-1] - pts[-2]).normalized()
            r1_val = radius_fn(1.0) if radius_fn else radius
            c1 = sub.verts.new(pts[-1] + t1 * (r1_val * 0.45))
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([rings[-1][k], rings[-1][k2], c1])

        self._add_subbm(sub, mat, None, smooth=smooth)

    def add_lathe(self, profile_rz, segs=16, loc=(0, 0, 0), rot=(0, 0, 0), mat="gold", smooth=True):
        """Revolve a list of (radius, z) points around local Z axis into a closed solid."""
        sub = bmesh.new()
        rings = []
        pts = [(max(r, 0.0), z) for r, z in profile_rz]
        for r, z in pts:
            if r <= 1e-5:
                rings.append([sub.verts.new((0.0, 0.0, z))])
            else:
                ring = []
                for k in range(segs):
                    ang = 2.0 * math.pi * k / segs
                    ring.append(sub.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
                rings.append(ring)

        for i in range(len(rings) - 1):
            a, b = rings[i], rings[i + 1]
            if len(a) == 1 and len(b) == 1:
                continue
            elif len(a) == 1:
                for k in range(segs):
                    k2 = (k + 1) % segs
                    sub.faces.new([a[0], b[k2], b[k]])
            elif len(b) == 1:
                for k in range(segs):
                    k2 = (k + 1) % segs
                    sub.faces.new([a[k], a[k2], b[0]])
            else:
                for k in range(segs):
                    k2 = (k + 1) % segs
                    sub.faces.new([a[k], a[k2], b[k2], b[k]])

        # Cap bottom/top if open
        if len(rings[0]) > 1:
            c0 = sub.verts.new((0.0, 0.0, pts[0][1]))
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([rings[0][k2], rings[0][k], c0])
        if len(rings[-1]) > 1:
            c1 = sub.verts.new((0.0, 0.0, pts[-1][1]))
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([rings[-1][k], rings[-1][k2], c1])

        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=smooth)

    def add_stylized_flower(self, loc, normal_dir, scale=1.0, petal_mat="flower_pink", center_mat="flower_center_gold", seed=0, low_poly=False):
        """Chunky 5-petal sakura/daisy blossom matching 01_FenceKit style."""
        up = Vector((0, 0, 1))
        nd = Vector(normal_dir).normalized()
        q = up.rotation_difference(nd)
        rng = random.Random(seed)
        twist = Euler((0, 0, rng.uniform(0, math.tau)), "XYZ").to_quaternion()
        rot_m = (q @ twist).to_matrix().to_4x4()
        base_m = Matrix.Translation(loc) @ rot_m

        us, vs = (6, 4) if low_poly else (8, 6)
        # Center button
        sub_c = bmesh.new()
        bmesh.ops.create_uvsphere(sub_c, u_segments=us, v_segments=vs, radius=0.026 * scale)
        bmesh.ops.scale(sub_c, vec=(1.0, 1.0, 0.65), verts=sub_c.verts[:])
        self._add_subbm(sub_c, center_mat, base_m @ Matrix.Translation((0, 0, 0.010 * scale)), smooth=True)

        # 5 plump petals overlapping the center cleanly
        for i in range(5):
            ang = math.tau * i / 5.0
            px = math.cos(ang) * 0.041 * scale
            py = math.sin(ang) * 0.041 * scale
            sub_p = bmesh.new()
            bmesh.ops.create_uvsphere(sub_p, u_segments=us, v_segments=vs, radius=0.028 * scale)
            bmesh.ops.scale(sub_p, vec=(1.22, 0.88, 0.44), verts=sub_p.verts[:])
            pm = base_m @ Matrix.Translation((px, py, 0.004 * scale)) @ Euler((0.12, 0.0, ang), "XYZ").to_matrix().to_4x4()
            self._add_subbm(sub_p, petal_mat, pm, smooth=True)

    def finalize(self, ground_to_zero=True):
        """Create the Blender mesh object, snap lowest Z to exact 0.0, zero transforms."""
        # Remove tiny degenerate faces if any
        degen = [f for f in self.bm.faces if f.calc_area() < 1e-9]
        if degen:
            bmesh.ops.delete(self.bm, geom=degen, context="FACES")

        # Snap min Z to exact 0.0
        if ground_to_zero and self.bm.verts:
            min_z = min(v.co.z for v in self.bm.verts)
            if abs(min_z) > 1e-7:
                bmesh.ops.translate(self.bm, vec=(0.0, 0.0, -min_z), verts=self.bm.verts[:])

        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()

        for m in self.mat_list:
            me.materials.append(m)

        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        ob.location = (0.0, 0.0, 0.0)
        ob.rotation_euler = (0.0, 0.0, 0.0)
        ob.scale = (1.0, 1.0, 1.0)
        return ob


# =============================================================================
# ASSET 1: SM_PlazaBench (Cute Rounded Wooden Park Bench)
# Exact Target (#9): 6.2 (W) x 3.2 (H) x 2.5 (D) studs (1.736m W x 0.700m D x 0.896m H)
#                    seat height ~1.5 studs (0.420m). Front faces -Y.
# =============================================================================
def build_plaza_bench(mats):
    pb = PartBuilder("SM_PlazaBench", mats)

    bench_w = 6.2 * STUD          # 1.736 m overall width
    frame_x = 0.73                # X position of left & right side frames
    seat_z = 1.50 * STUD          # 0.420 m seat top height (1.50 studs!)

    # ---- 1. Two Ornate Wrought-Iron Side Frames with Gold Accents -----------
    for side in (-1, 1):
        fx = side * frame_x

        # Front leg curving smoothly up into armrest front & curving back to backrest
        arm_z = seat_z + 0.168    # ~0.588 m
        front_leg_arm = [
            (fx, -0.265, 0.022),
            (fx, -0.260, 0.12),
            (fx, -0.252, 0.25),
            (fx, -0.256, seat_z - 0.015),
            (fx, -0.268, seat_z + 0.070),
            (fx, -0.262, arm_z - 0.008),
            (fx, -0.185, arm_z + 0.010),
            (fx, -0.020, arm_z + 0.006),
            (fx,  0.140, arm_z - 0.004),
            (fx,  0.228, arm_z - 0.014),
        ]
        pb.add_tube_along_points(front_leg_arm, radius=0.024, segs=10, mat="iron")

        # Rear leg curving up into gently reclined backrest upright
        rear_leg_back = [
            (fx,  0.255, 0.022),
            (fx,  0.242, 0.12),
            (fx,  0.222, 0.25),
            (fx,  0.214, seat_z - 0.015),
            (fx,  0.234, seat_z + 0.110),
            (fx,  0.262, seat_z + 0.235),
            (fx,  0.292, seat_z + 0.352),
            (fx,  0.310, seat_z + 0.414),
        ]
        pb.add_tube_along_points(rear_leg_back, radius=0.024, segs=10, mat="iron")

        # Contoured seat rail connecting front leg to rear leg
        seat_rail = [
            (fx, -0.258, seat_z - 0.032),
            (fx, -0.140, seat_z - 0.038),
            (fx,  0.000, seat_z - 0.044),
            (fx,  0.120, seat_z - 0.040),
            (fx,  0.220, seat_z - 0.028),
        ]
        pb.add_tube_along_points(seat_rail, radius=0.022, segs=10, mat="iron")

        # Graceful lower arch stretcher connecting front & rear legs
        lower_arch = [
            (fx, -0.255, 0.155),
            (fx, -0.140, 0.190),
            (fx,  0.000, 0.212),
            (fx,  0.130, 0.190),
            (fx,  0.238, 0.155),
        ]
        pb.add_tube_along_points(lower_arch, radius=0.019, segs=8, mat="iron")

        # Cute S-scroll curl ornament anchored firmly into lower arch, seat rail, AND center rosette!
        sx_off = fx + side * 0.0025  # 2.5mm offset from frame centerline -> mathematically zero coplanar facets!
        scroll_pts = [(sx_off, -0.088, 0.205)]
        for i in range(13):
            t = i / 12.0
            ang = -math.pi * 0.68 + t * math.pi * 2.06
            rad = 0.088 * (1.0 - 0.65 * t)
            sy = -0.01 + math.cos(ang) * rad * 1.25
            sz = 0.296 + math.sin(ang) * rad * 0.86
            scroll_pts.append((sx_off, sy, sz))
        scroll_pts.append((sx_off, -0.01, 0.296))  # terminates inside gold rosette -> 0 floating!
        pb.add_tube_along_points(scroll_pts, radius=0.012, segs=9, mat="iron")
        # Short vertical tie connecting top of rosette to seat rail
        pb.add_tube_along_points([(fx - side * 0.002, -0.01, 0.296), (fx - side * 0.002, -0.01, seat_z - 0.038)], radius=0.013, segs=7, mat="iron")

        # Decorative gold medallion rosette nestled in the scroll center + arm front finial
        pb.add_cylinder(0.030, 0.030, 0.036, segs=12, loc=(fx, -0.01, 0.296), rot=(0, math.pi / 2, 0), bevel=0.006, mat="gold")
        pb.add_sphere(0.030, scale=(0.95, 1.0, 1.0), loc=(fx, -0.282, arm_z - 0.004), u_segs=12, v_segs=8, mat="gold")
        # Gold ball finial capping backrest upright
        pb.add_sphere(0.028, loc=(fx, 0.314, seat_z + 0.428), u_segs=12, v_segs=8, mat="gold")

        # Chunky rounded foot pads resting flat at Z = 0.0 + gold ankle collars
        for fy in (-0.265, 0.255):
            pb.add_cylinder(0.040, 0.033, 0.032, segs=12, loc=(fx, fy, 0.016), bevel=0.005, mat="iron")
            pb.add_cylinder(0.030, 0.030, 0.025, segs=12, loc=(fx, fy, 0.046), bevel=0.005, mat="gold")

        # Plush rounded honey-wood top armrest pad resting snugly on top of the iron arm
        pb.add_box(
            (0.082, 0.44, 0.038),
            loc=(fx, -0.032, arm_z + 0.020),
            rot=(-0.03, 0, 0),
            bevel=0.015,
            segments=3,
            mat="wood_warm",
        )
        # Gold rivet studs on wooden armrest pad
        for ay in (-0.185, 0.120):
            pb.add_sphere(0.012, scale=(1, 1, 0.55), loc=(fx, ay, arm_z + 0.039), u_segs=8, v_segs=6, mat="gold")

    # ---- 2. Under-Seat Structural Crossbeam & Center Support Bracket --------
    pb.add_cylinder(0.019, 0.019, frame_x * 2.02, segs=10, loc=(0, 0.0, 0.212), rot=(0, math.pi / 2, 0), mat="iron")
    pb.add_cylinder(0.017, 0.017, frame_x * 2.02, segs=10, loc=(0, 0.216, seat_z - 0.030), rot=(0, math.pi / 2, 0), mat="iron")
    # Center support rib tying crossbeam to seat & backrest
    center_rib = [
        (0.0,  0.000, 0.212),
        (0.0, -0.050, 0.295),
        (0.0, -0.205, seat_z - 0.034),
        (0.0,  0.000, seat_z - 0.042),
        (0.0,  0.212, seat_z - 0.030),
        (0.0,  0.262, seat_z + 0.235),
        (0.0,  0.300, seat_z + 0.375),
    ]
    pb.add_tube_along_points(center_rib, radius=0.018, segs=8, mat="iron")

    # ---- 3. Soft Curved Wooden Seat Slats (4 chunky beveled planks) ---------
    slat_w = bench_w  # 1.736 m = 6.2 studs
    seat_specs = [
        # (y, z_offset, depth, tilt_x_rad, mat)
        (-0.228, -0.004, 0.106,  0.14, "wood_light"),   # rounded waterfall front lip
        (-0.102, -0.010, 0.108,  0.03, "wood_honey"),
        ( 0.028, -0.014, 0.108, -0.03, "wood_light"),
        ( 0.154, -0.007, 0.106, -0.08, "wood_honey"),
    ]
    for sy, dz, sd, tilt, mkey in seat_specs:
        pb.add_box(
            (slat_w, sd, 0.040),
            loc=(0.0, sy, seat_z + dz),
            rot=(tilt, 0.0, 0.0),
            bevel=0.015,
            segments=3,
            mat=mkey,
        )
        # Cute brass/gold bolts on left, right, and center frames
        for bx in (-frame_x, 0.0, frame_x):
            pb.add_sphere(0.011, scale=(1, 1, 0.52), loc=(bx, sy, seat_z + dz + 0.020), u_segs=8, v_segs=6, mat="gold")

    # ---- 4. Soft Curved Wooden Backrest Slats (3 chunky planks + arched crest)
    back_specs = [
        # (y, z_above_seat, height, tilt_x, mat)
        (0.246, 0.132, 0.092, -0.22, "wood_honey"),
        (0.273, 0.244, 0.095, -0.22, "wood_light"),
        (0.300, 0.358, 0.100, -0.22, "wood_honey"),
    ]
    for by, bz, bh, tilt, mkey in back_specs:
        pb.add_box(
            (slat_w, 0.040, bh),
            loc=(0.0, by, seat_z + bz),
            rot=(tilt, 0.0, 0.0),
            bevel=0.015,
            segments=3,
            mat=mkey,
        )
        for bx in (-frame_x, 0.0, frame_x):
            pb.add_sphere(0.011, scale=(1, 0.52, 1), loc=(bx, by - 0.019, seat_z + bz), u_segs=8, v_segs=6, mat="gold")

    # Cute arched top crest + gold-rimmed sakura pink medallion in backrest center
    # Total top Z ≈ 0.90 m (3.21 studs!)
    crest_z = seat_z + 0.398
    crest_y = 0.310
    pb.add_cylinder(0.108, 0.108, 0.036, segs=16, loc=(0.0, crest_y + 0.004, crest_z - 0.016),
                    rot=(math.pi / 2 - 0.22, 0, 0), bevel=0.009, mat="wood_warm")
    # Gold medallion ring + cute blossom emblem on front & back of crest (proud of wood -> 0 back-to-back!)
    pb.add_cylinder(0.058, 0.058, 0.054, segs=14, loc=(0.0, crest_y + 0.004, crest_z + 0.008),
                    rot=(math.pi / 2 - 0.22, 0, 0), bevel=0.008, mat="gold")
    pb.add_stylized_flower(
        loc=(0.0, crest_y - 0.022, crest_z + 0.014),
        normal_dir=(0.0, -0.976, 0.218),
        scale=0.80,
        petal_mat="flower_pink",
        center_mat="flower_center_gold",
        seed=11,
    )
    pb.add_stylized_flower(
        loc=(0.0, crest_y + 0.030, crest_z + 0.002),
        normal_dir=(0.0, 0.976, -0.218),
        scale=0.80,
        petal_mat="flower_pink",
        center_mat="flower_center_gold",
        seed=12,
    )

    return pb.finalize(ground_to_zero=True)


# =============================================================================
# ASSET 2: SM_PlazaBannerLamp (Ornate Stone-and-Gold Lamp Post + Fluttering Banner)
# Exact Target (#9): 2.8 (W) x 11.0 (H) x 2.8 (D) studs (0.784m W x 0.784m D x 3.080m H)
# Stone base + gold/bronze post + warm glowing lantern + pink-and-gold banner flag.
# Front faces -Y. Base sits cleanly at Z = 0.0.
# =============================================================================
def build_plaza_banner_lamp(mats):
    pb = PartBuilder("SM_PlazaBannerLamp", mats)

    # ---- 1. Chunky Stylized Stone Plinth Base (Z = 0.0 to 0.72 m) -----------
    # Wide stepped base slab (0.58m x 0.58m = 2.07 studs)
    pb.add_box((0.58, 0.58, 0.095), loc=(0, 0, 0.0475), bevel=0.020, segments=2, mat="stone_mid")
    # Solid inner stone core (firmly anchored from Z=0.06 inside base slab up to Z=0.62 inside coping cap!)
    pb.add_box((0.42, 0.42, 0.56), loc=(0, 0, 0.34), bevel=0.016, segments=2, mat="stone_mid")

    # Alternating chunky beveled masonry blocks wrapping all 4 faces (clean mortar gaps -> 0 back-to-back!)
    brick_rows = [
        (0.172, 0.130, True),
        (0.320, 0.130, False),
        (0.468, 0.130, True),
    ]
    for r_i, (bz, bh, alt) in enumerate(brick_rows):
        for face_ang in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
            ca, sa = math.cos(face_ang), math.sin(face_ang)
            offsets = [(-0.110, 0.198, "stone_light"), (0.110, 0.198, "stone_mid")] if alt else [
                (-0.120, 0.180, "stone_mid"), (0.098, 0.208, "stone_light")
            ]
            for ox, bw, mkey in offsets:
                dist = 0.222
                px = ca * dist - sa * ox
                py = sa * dist + ca * ox
                pb.add_box(
                    (0.088, bw, bh),
                    loc=(px, py, bz),
                    rot=(0, 0, face_ang),
                    bevel=0.020,
                    segments=2,
                    mat=mkey,
                )

    # Rounded cream-white coping cap slab (0.56m x 0.56m)
    pb.add_box((0.56, 0.56, 0.095), loc=(0, 0, 0.600), bevel=0.028, segments=3, mat="stone_cap")
    # Upper stepped stone collar
    pb.add_box((0.39, 0.39, 0.058), loc=(0, 0, 0.665), bevel=0.020, segments=2, mat="stone_light")

    # ---- 2. Ornate Turned Bronze-Iron & Gold Column (Z = 0.68 to 2.34 m) ----
    pb.add_lathe(
        [(0.165, 0.68), (0.165, 0.715), (0.135, 0.745), (0.145, 0.770), (0.110, 0.805), (0.095, 0.825)],
        segs=16, mat="gold"
    )
    # Lower tapered dark bronze-iron shaft
    pb.add_cylinder(0.092, 0.078, 0.74, segs=12, loc=(0, 0, 1.18), mat="iron")
    # Decorative mid-shaft gold molded band
    pb.add_lathe(
        [(0.076, 1.52), (0.104, 1.55), (0.110, 1.575), (0.104, 1.60), (0.074, 1.63)],
        segs=16, mat="gold"
    )
    # Upper slender tapered shaft
    pb.add_cylinder(0.076, 0.064, 0.72, segs=12, loc=(0, 0, 1.97), mat="iron")
    # Upper gold banner collar
    pb.add_lathe(
        [(0.066, 2.02), (0.095, 2.05), (0.098, 2.085), (0.092, 2.11), (0.064, 2.14)],
        segs=16, mat="gold"
    )

    # ---- 3. Ornate Crossbar, Scroll Brackets & Fluttering Pink-Gold Banner --
    # Total X span: from X = -0.29 (plinth edge) to X = +0.52 (gold tip) -> 0.81m (~2.89 studs)!
    # Keep within ~0.78m (2.8 studs): crossbar from -0.20 to +0.47 (finial orb outer at +0.495 -> total X = 0.29 + 0.495 = 0.785m = 2.80 studs!)
    bar_z = 2.080
    pb.add_cylinder(0.020, 0.018, 0.67, segs=10, loc=(0.135, 0.0, bar_z), rot=(0, math.pi / 2, 0), mat="iron")
    # Shiny gold finial orbs on both ends of crossbar
    pb.add_sphere(0.036, loc=(0.475, 0.0, bar_z), u_segs=12, v_segs=8, mat="gold")
    pb.add_cylinder(0.026, 0.026, 0.026, segs=12, loc=(0.435, 0.0, bar_z), rot=(0, math.pi / 2, 0), bevel=0.005, mat="gold")
    pb.add_sphere(0.030, loc=(-0.205, 0.0, bar_z), u_segs=12, v_segs=8, mat="gold")

    # Sweeping decorative scroll bracket underneath crossbar on +X side
    bracket_pts = [
        (0.055, 0.0, 1.76),
        (0.095, 0.0, 1.87),
        (0.165, 0.0, 1.96),
        (0.265, 0.0, 2.03),
        (0.375, 0.0, 2.07),
    ]
    pb.add_tube_along_points(bracket_pts, radius=0.015, segs=8, mat="iron")
    # Inner gold curl scroll accent
    curl_pts = []
    for i in range(11):
        t = i / 10.0
        ang = -math.pi * 0.2 + t * math.pi * 1.85
        r = 0.054 * (1.0 - 0.30 * t)
        curl_pts.append((0.145 + math.cos(ang) * r, 0.0, 1.995 + math.sin(ang) * r))
    pb.add_tube_along_points(curl_pts, radius=0.011, segs=8, mat="gold")

    # Small balancing decorative scroll on -X side
    left_scroll = [
        (-0.055, 0.0, 1.90),
        (-0.105, 0.0, 1.97),
        (-0.155, 0.0, 2.04),
        (-0.145, 0.0, 2.075),
    ]
    pb.add_tube_along_points(left_scroll, radius=0.013, segs=8, mat="iron")

    # Gold banner hanging rings gripping the crossbar
    for rx in (0.14, 0.23, 0.32, 0.40):
        pb.add_cylinder(0.027, 0.027, 0.020, segs=12, loc=(rx, 0.0, bar_z - 0.007), rot=(0, math.pi / 2, 0), bevel=0.004, mat="gold")

    # Solid 3D fluttering banner cloth (swallowtail V-notch, wave curve, watertight thickness!)
    def build_fluttering_banner():
        x0, x1 = 0.115, 0.425   # 0.31 m wide (~1.11 studs)
        z_top = bar_z - 0.018
        z_bot = bar_z - 0.76    # 0.74 m long (~2.65 studs)
        nx, nz = 10, 14
        thick = 0.022

        def wave_y(u, v):
            amp = 0.052 * (v ** 1.25)
            return math.sin(v * math.pi * 1.45 + u * 1.1) * amp

        def z_at(u, v):
            notch = 0.125 * (1.0 - abs(2.0 * u - 1.0))
            return z_top - v * ((z_top - z_bot) - notch)

        sub = bmesh.new()
        front_grid = []
        back_grid = []
        for j in range(nz + 1):
            v = j / nz
            row_f, row_b = [], []
            for i in range(nx + 1):
                u = i / nx
                x = x0 + (x1 - x0) * u
                z = z_at(u, v)
                wy = wave_y(u, v)
                row_f.append(sub.verts.new((x, wy - thick * 0.5, z)))
                row_b.append(sub.verts.new((x, wy + thick * 0.5, z)))
            front_grid.append(row_f)
            back_grid.append(row_b)

        mid_pink = pb._mid("banner_pink")
        mid_cream = pb._mid("banner_cream")
        mid_gold = pb._mid("gold")

        def face_mat(i, j):
            if i == 0 or i == nx - 1 or j == nz - 1 or j == 0:
                return mid_gold
            if i in (2, nx - 3):
                return mid_cream
            return mid_pink

        for j in range(nz):
            for i in range(nx):
                m = face_mat(i, j)
                f1 = sub.faces.new([front_grid[j][i], front_grid[j][i + 1], front_grid[j + 1][i + 1], front_grid[j + 1][i]])
                f1.material_index = m
                f1.smooth = True
                f2 = sub.faces.new([back_grid[j][i + 1], back_grid[j][i], back_grid[j + 1][i], back_grid[j + 1][i + 1]])
                f2.material_index = m
                f2.smooth = True

        for i in range(nx):
            ft = sub.faces.new([back_grid[0][i], back_grid[0][i + 1], front_grid[0][i + 1], front_grid[0][i]])
            ft.material_index = mid_gold
            fb = sub.faces.new([front_grid[nz][i], front_grid[nz][i + 1], back_grid[nz][i + 1], back_grid[nz][i]])
            fb.material_index = mid_gold
        for j in range(nz):
            fl = sub.faces.new([back_grid[j][0], front_grid[j][0], front_grid[j + 1][0], back_grid[j + 1][0]])
            fl.material_index = mid_gold
            fr = sub.faces.new([front_grid[j][nx], back_grid[j][nx], back_grid[j + 1][nx], front_grid[j + 1][nx]])
            fr.material_index = mid_gold

        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        if sub.calc_volume(signed=True) < -1e-9:
            bmesh.ops.reverse_faces(sub, faces=sub.faces[:])

        vmap = {v.index: pb.bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            nf = pb.bm.faces.new([vmap[v.index] for v in f.verts])
            nf.material_index = f.material_index
            nf.smooth = f.smooth
        sub.free()

        # Cute raised gold emblem crest + sakura blossom on both faces of banner
        cx = 0.5 * (x0 + x1)
        cz = z_at(0.5, 0.42)
        cy = wave_y(0.5, 0.42)
        pb.add_cylinder(0.068, 0.068, thick + 0.018, segs=16, loc=(cx, cy, cz), rot=(math.pi / 2, 0, 0), bevel=0.007, mat="gold")
        pb.add_stylized_flower(
            loc=(cx, cy - thick * 0.5 - 0.010, cz), normal_dir=(0, -1, 0),
            scale=0.84, petal_mat="flower_pink", center_mat="flower_center_gold", seed=21
        )
        pb.add_stylized_flower(
            loc=(cx, cy + thick * 0.5 + 0.010, cz), normal_dir=(0, 1, 0),
            scale=0.84, petal_mat="flower_pink", center_mat="flower_center_gold", seed=22
        )

        # Two cute hanging gold tassels on bottom swallowtail tips
        for u_tip in (0.05, 0.95):
            tx = x0 + (x1 - x0) * u_tip
            ty = wave_y(u_tip, 1.0)
            tz = z_at(u_tip, 1.0)
            pb.add_sphere(0.020, loc=(tx, ty, tz - 0.006), u_segs=10, v_segs=8, mat="gold")
            pb.add_cylinder(0.022, 0.010, 0.056, segs=10, loc=(tx, ty, tz - 0.042), bevel=0.004, mat="gold")

    build_fluttering_banner()

    # ---- 4. Glowing Warm Lantern Housing (Z = 2.28 to 3.08 m, exact 11.0 studs!)
    pb.add_lathe(
        [
            (0.064, 2.28),
            (0.105, 2.315),
            (0.145, 2.35),
            (0.165, 2.385),
            (0.155, 2.415),
        ],
        segs=16, mat="gold"
    )
    pb.add_box((0.32, 0.32, 0.048), loc=(0, 0, 2.425), bevel=0.014, segments=2, mat="iron")

    # Tapered warm glowing lantern glass chamber
    pb.add_cylinder(0.122, 0.155, 0.34, segs=8, loc=(0, 0, 2.60), rot=(0, 0, math.pi / 8), bevel=0.010, mat="lantern_glow")

    # 4 sculpted dark bronze-iron corner ribs framing the glass
    for k in range(4):
        ang = math.pi / 4.0 + k * math.pi / 2.0
        ca, sa = math.cos(ang), math.sin(ang)
        rib_pts = [
            (ca * 0.150, sa * 0.150, 2.42),
            (ca * 0.165, sa * 0.165, 2.595),
            (ca * 0.186, sa * 0.186, 2.77),
        ]
        pb.add_tube_along_points(rib_pts, radius=0.019, segs=8, mat="iron")

    # Gold lantern collar bands (bottom & top of glass)
    pb.add_cylinder(0.158, 0.165, 0.028, segs=8, loc=(0, 0, 2.455), rot=(0, 0, math.pi / 8), bevel=0.005, mat="gold")
    pb.add_cylinder(0.192, 0.200, 0.032, segs=8, loc=(0, 0, 2.76), rot=(0, 0, math.pi / 8), bevel=0.006, mat="gold")

    # Sweeping pagoda-curved dark espresso roof cap
    pb.add_lathe(
        [
            (0.190, 2.760),
            (0.295, 2.785),
            (0.282, 2.822),
            (0.215, 2.885),
            (0.132, 2.948),
            (0.066, 2.982),
            (0.0,   2.988),
        ],
        segs=16, mat="iron"
    )
    # Shiny gold orb + spire finial crowning the lantern (total Z = 3.080 m = 11.00 studs!)
    pb.add_lathe(
        [
            (0.068, 2.965),
            (0.074, 2.984),
            (0.038, 3.002),
            (0.052, 3.030),
            (0.048, 3.054),
            (0.018, 3.074),
            (0.0,   3.080),
        ],
        segs=14, mat="gold"
    )

    return pb.finalize(ground_to_zero=True)


# =============================================================================
# ASSET 3: SM_PlazaPlanterArc (Curved Low Stone-Bordered Flower Planter Arc)
# Exact Target (#9):
#   - Arc radius:       36.5 studs (10.22 m)
#   - Angular span:     22 deg (chord ~14.0 studs, 3.92 m)
#   - Radial thickness: 3.2 studs (0.896 m)
#   - Total height:     2.6 studs (0.728 m)
#   - Origin (0,0,0) at midpoint of arc's base (Z=0), CONCAVE side facing -Y (toward plaza center)!
#     -> Circle center sits at (0, -R_mid, 0).
#     -> At theta=0: centerline is at (0, 0), inner (plaza) wall is at -W/2 (-Y), outer wall at +W/2 (+Y).
#     -> At theta=±11 deg: tips curve toward -Y, hugging the circular plaza rim cleanly!
# =============================================================================
def build_plaza_planter_arc(
    mats,
    center_radius_studs=36.5,
    width_studs=3.2,
    arc_deg=22.0,
    wall_height_studs=1.50,
):
    pb = PartBuilder("SM_PlazaPlanterArc", mats)

    R_mid = center_radius_studs * STUD
    W = width_studs * STUD             # 0.896 m overall radial thickness (including coping!)
    R_in = R_mid - (W - 0.08) * 0.5    # core inner wall slightly inset so coping hits exact W
    R_out = R_mid + (W - 0.08) * 0.5   # core outer wall
    H_wall = wall_height_studs * STUD  # 0.420 m (~1.50 studs stone wall, foliage tops out at ~0.73m = 2.6 studs!)
    half_ang = math.radians(arc_deg) * 0.5

    # Circle center sits at (0, -R_mid, 0) -> CONCAVE side faces -Y!
    # At theta=0: (0, 0, z). Radial outward = (sin(th), cos(th)), tangent = (cos(th), -sin(th)).
    def arc_pt(r, theta, z):
        return Vector((r * math.sin(theta), -R_mid + r * math.cos(theta), z))

    # ---- Helper: curved extruded wall/band along arc ------------------------
    def add_arc_band(r0, r1, z0, z1, segs_ang=18, ang_pad=0.0, mat="stone_mid", bevel_top=0.022):
        a0 = -half_ang - ang_pad
        a1 = half_ang + ang_pad
        sub = bmesh.new()
        bt = min(bevel_top, (z1 - z0) * 0.35, (r1 - r0) * 0.25)
        prof = [
            (r0, z0),
            (r1, z0),
            (r1, z1 - bt),
            (r1 - bt, z1),
            (r0 + bt, z1),
            (r0, z1 - bt),
        ]
        m = len(prof)
        rings = []
        for s in range(segs_ang + 1):
            t = s / segs_ang
            th = a0 + (a1 - a0) * t
            ring = [sub.verts.new(arc_pt(r, th, z)) for (r, z) in prof]
            rings.append(ring)

        for s in range(segs_ang):
            ra, rb = rings[s], rings[s + 1]
            for k in range(m):
                k2 = (k + 1) % m
                sub.faces.new([ra[k], ra[k2], rb[k2], rb[k]])

        for end_ring, flip in ((rings[0], True), (rings[-1], False)):
            c = sum((v.co for v in end_ring), Vector()) / m
            cv = sub.verts.new(c)
            for k in range(m):
                k2 = (k + 1) % m
                if flip:
                    sub.faces.new([end_ring[k2], end_ring[k], cv])
                else:
                    sub.faces.new([end_ring[k], end_ring[k2], cv])

        pb._add_subbm(sub, mat, None, smooth=True)

    # ---- 1. Curved Stone Base Plinth, Core Wall, Coping Rim & End Caps ------
    # Pull end-posts slightly inside ±half_ang so ENTIRE planter including end caps fits cleanly inside 22 deg!
    end_inset = 0.011  # ~0.63 deg inset per end so outer edges of end-posts sit right at ±11 deg
    half_body = half_ang - end_inset

    # Low flared base plinth sitting at Z = 0.0 (radial width = exact W = 0.896m)
    add_arc_band(R_in - 0.04, R_out + 0.04, 0.0, 0.095, segs_ang=18, ang_pad=0.0, mat="stone_mid", bevel_top=0.020)
    # Main inner structural stone trough body (distinct ang_pad so end-caps are never coplanar with coping!)
    add_arc_band(R_in + 0.02, R_out - 0.02, 0.07, H_wall - 0.03, segs_ang=18, ang_pad=-end_inset + 0.002, mat="stone_mid", bevel_top=0.015)

    # Chunky beveled alternating masonry blocks along BOTH outer and inner curved walls (segments=1 -> crisp & low-poly!)
    arc_len_out = R_out * (2.0 * half_body)
    n_blocks = max(9, int(round(arc_len_out / 0.36)))
    wall_rows = [
        (0.098 + (H_wall - 0.17) * 0.25, (H_wall - 0.17) * 0.46, 0.0),
        (0.098 + (H_wall - 0.17) * 0.75, (H_wall - 0.17) * 0.46, 0.5),
    ]
    for r_idx, (bz, bh, stagger) in enumerate(wall_rows):
        for r_face, side_sign in ((R_out, 1.0), (R_in, -1.0)):
            nb = n_blocks if side_sign > 0 else max(8, int(round(R_in * (2.0 * half_body) / 0.36)))
            d_ang = (2.0 * half_body) / nb
            for bi in range(nb):
                t0 = -half_body + (bi + stagger * 0.45) * d_ang
                th = t0 + d_ang * 0.5
                if abs(th) > half_body - d_ang * 0.35:
                    continue
                bw = r_face * d_ang * 0.88
                p = arc_pt(r_face - side_sign * 0.008, th, bz)
                mkey = "stone_light" if (bi + r_idx) % 2 == 0 else "stone_mid"
                pb.add_box(
                    (bw, 0.096, bh),
                    loc=p,
                    rot=(0.0, 0.0, -th),
                    bevel=0.018,
                    segments=1,
                    mat=mkey,
                )

    # Smooth cream-white curved coping ledges along outer & inner top edges (distinct ang_pads -> 0 coplanar end caps!)
    ledge_w = 0.175
    add_arc_band(R_out - ledge_w, R_out + 0.04, H_wall - 0.065, H_wall + 0.018, segs_ang=18, ang_pad=-end_inset - 0.002, mat="stone_cap", bevel_top=0.022)
    add_arc_band(R_in - 0.04, R_in + ledge_w, H_wall - 0.065, H_wall + 0.018, segs_ang=18, ang_pad=-end_inset - 0.004, mat="stone_cap", bevel_top=0.022)

    # Chunky square stone end-posts capping both ends cleanly (start at Z=0.045 inside plinth -> ZERO z-fighting!)
    for end_sign in (-1.0, 1.0):
        th = end_sign * half_body
        post_h = H_wall - 0.045
        p_mid = arc_pt(R_mid, th, 0.045 + post_h * 0.5)
        pb.add_box(
            (0.20, W - 0.03, post_h),
            loc=p_mid,
            rot=(0.0, 0.0, -th),
            bevel=0.022,
            segments=1,
            mat="stone_light",
        )
        # Raised cream coping cap atop end-post (proud by +22mm above curved coping -> zero coplanar faces!)
        p_cap = arc_pt(R_mid, th, H_wall + 0.024)
        pb.add_box(
            (0.24, W + 0.03, 0.082),
            loc=p_cap,
            rot=(0.0, 0.0, -th),
            bevel=0.022,
            segments=2,
            mat="stone_cap",
        )

    # ---- 2. Rich Domed Garden Soil Bed Inside the Trough --------------------
    add_arc_band(R_in + 0.10, R_out - 0.10, H_wall - 0.14, H_wall - 0.005, segs_ang=16, ang_pad=-end_inset - 0.008, mat="soil", bevel_top=0.04)

    # ---- 3. Lush Stylized Green Foliage Puffs & Abundant Blossoms -----------
    # Target total Z ≈ 0.728 m (2.6 studs) and total tris ~12,000-14,000 (well under 20,000!)
    rng = random.Random(4023)
    arc_len_mid = R_mid * (2.0 * half_body)
    n_clusters = max(9, int(round(arc_len_mid / 0.39)))

    foliage_mats = ["foliage_main", "foliage_bright", "foliage_deep"]
    flower_palette = [
        ("flower_pink", "flower_center_gold"),
        ("flower_yellow", "flower_center_pink"),
        ("flower_white", "flower_center_gold"),
    ]

    bush_centers = []
    for ci in range(n_clusters):
        u = (ci + 0.5) / n_clusters
        th = -half_body * 0.87 + (2.0 * half_body * 0.87) * u

        # Main plump center bush puff
        r_off = rng.uniform(-W * 0.07, W * 0.07)
        rad_main = rng.uniform(0.23, 0.28)
        sz_main = rng.uniform(0.72, 0.84)
        p_main = arc_pt(R_mid + r_off, th, H_wall + rad_main * sz_main * 0.38)
        pb.add_icosphere(
            rad_main,
            scale=(1.12, 1.00, sz_main),
            loc=p_main,
            rot=(0, 0, -th + rng.uniform(-0.4, 0.4)),
            subdiv=2,
            wobble=0.05,
            seed=100 + ci,
            mat=foliage_mats[ci % 3],
        )
        bush_centers.append((p_main, rad_main, sz_main, th, 0))

        # Two smaller flanking puffs hugging inner & outer stone coping rims
        for flank in (-1, 1):
            r_fl = R_mid + flank * (W * 0.24 + rng.uniform(-0.03, 0.03))
            th_fl = max(-half_body * 0.87, min(half_body * 0.87, th + rng.uniform(-0.015, 0.015)))
            rad_fl = rng.uniform(0.16, 0.20)
            sz_fl = rng.uniform(0.62, 0.76)
            p_fl = arc_pt(r_fl, th_fl, H_wall + rad_fl * sz_fl * 0.30)
            pb.add_icosphere(
                rad_fl,
                scale=(1.08, 0.96, sz_fl),
                loc=p_fl,
                rot=(0, 0, -th_fl),
                subdiv=2,
                wobble=0.04,
                seed=300 + ci * 2 + (0 if flank < 0 else 1),
                mat=foliage_mats[(ci + (1 if flank > 0 else 2)) % 3],
            )
            bush_centers.append((p_fl, rad_fl, sz_fl, th_fl, flank))

    # Scatter 32 lush, readable 5-petal pink, yellow, and white blossoms evenly across top, inner & outer faces!
    flower_count = 0
    for idx, (bc, brad, bsz, bth, flank_tag) in enumerate(bush_centers):
        # Center mounds get 1-2 top/tilted blooms; flank mounds get 1 bloom angled outward toward viewer
        n_fl = 2 if (flank_tag == 0 and idx % 2 == 0) else 1
        for k in range(n_fl):
            if flank_tag == -1:
                # Inner (concave, -Y) flank: aim flower toward plaza center (-Y) and up
                az = -math.pi * 0.5 + rng.uniform(-0.55, 0.55)
                elev = rng.uniform(0.50, 0.78)
            elif flank_tag == 1:
                # Outer (convex, +Y) flank: aim flower outward (+Y) and up
                az = math.pi * 0.5 + rng.uniform(-0.55, 0.55)
                elev = rng.uniform(0.50, 0.78)
            else:
                # Center mound: aim up and gently toward front/back alternately
                az = (-math.pi * 0.5 if (flower_count % 2 == 0) else math.pi * 0.5) + rng.uniform(-0.85, 0.85)
                elev = rng.uniform(0.68, 0.94)
            horiz = math.sqrt(max(0.0, 1.0 - elev * elev))
            nx = math.cos(az) * horiz
            ny = math.sin(az) * horiz
            nz = elev
            floc = bc + Vector((nx * brad * 0.94, ny * brad * 0.88, nz * brad * bsz * 0.90))
            pmat, cmat = flower_palette[flower_count % len(flower_palette)]
            fscale = rng.uniform(1.25, 1.55)
            pb.add_stylized_flower(
                loc=floc,
                normal_dir=(nx, ny, nz * 1.15),
                scale=fscale,
                petal_mat=pmat,
                center_mat=cmat,
                seed=500 + flower_count,
                low_poly=True,
            )
            flower_count += 1

    return pb.finalize(ground_to_zero=True)


# =============================================================================
# PIPELINE: UV Pack -> Bake Maps -> Assign Single Baked Material -> QA -> Export
# =============================================================================
def assign_baked_material(ob, bake_res):
    """Replace multi-slot procedural materials with 1 clean baked PBR material."""
    name = ob.name.removeprefix("SM_")
    mat = bpy.data.materials.new(f"M_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    maps = bake_res["maps"]
    tex_dir = os.path.join(KIT_DIR, "textures")

    def load_img(key, is_data):
        p = maps.get(key)
        if not p:
            return None
        abs_p = bpy.path.abspath(p) if p.startswith("//") else p
        if not os.path.isabs(abs_p):
            abs_p = os.path.join(tex_dir, os.path.basename(abs_p))
        img = bpy.data.images.load(abs_p, check_existing=True)
        img.colorspace_settings.name = "Non-Color" if is_data else "sRGB"
        return img

    if "basecolor" in maps:
        n_bc = nt.nodes.new("ShaderNodeTexImage")
        n_bc.image = load_img("basecolor", is_data=False)
        nt.links.new(n_bc.outputs["Color"], bsdf.inputs["Base Color"])

    if "roughness" in maps:
        n_r = nt.nodes.new("ShaderNodeTexImage")
        n_r.image = load_img("roughness", is_data=True)
        nt.links.new(n_r.outputs["Color"], bsdf.inputs["Roughness"])

    if "metallic" in maps:
        n_m = nt.nodes.new("ShaderNodeTexImage")
        n_m.image = load_img("metallic", is_data=True)
        nt.links.new(n_m.outputs["Color"], bsdf.inputs["Metallic"])

    if "normal" in maps:
        n_n = nt.nodes.new("ShaderNodeTexImage")
        n_n.image = load_img("normal", is_data=True)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 1.0
        nt.links.new(n_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    # Clear old slots and assign single baked material
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    for poly in ob.data.polygons:
        poly.material_index = 0


def run_asset_pipeline(ob, res=1024, margin_px=8, samples=32):
    """Run exact blender-skills pipeline on a single mesh object."""
    tex_dir = os.path.join(KIT_DIR, "textures")
    exp_dir = os.path.join(KIT_DIR, "export")
    os.makedirs(tex_dir, exist_ok=True)
    os.makedirs(exp_dir, exist_ok=True)

    # 1. UV Pack (1024px, margin 8px)
    uv_res = uv_pack.run(objects=[ob.name], method="smart", angle=66.0, res=res, margin_px=margin_px, shape="AABB")

    # 2. Bake Maps (OPTIX GPU, fall back to CPU only on GPU OOM/failure)
    maps_list = ["basecolor", "roughness", "metallic", "normal"]
    short_name = ob.name.removeprefix("SM_")
    try:
        bake_res = bake_maps.run(
            low=ob.name,
            maps=maps_list,
            res=res,
            samples=samples,
            margin_px=margin_px,
            out=tex_dir,
            name=short_name,
            device="GPU",
        )
    except Exception as e:
        print(f"[WARN] GPU bake failed for {ob.name} ({e}); falling back to CPU")
        bake_res = bake_maps.run(
            low=ob.name,
            maps=maps_list,
            res=res,
            samples=samples,
            margin_px=margin_px,
            out=tex_dir,
            name=short_name,
            device="CPU",
        )

    # 3. Swap to single baked PBR material
    assign_baked_material(ob, bake_res)

    # 4. QA Check (--profile roblox)
    qa_res = qa_check.run(objects=[ob.name], profile="roblox")

    # 5. Export GLB (--preset roblox_gltf)
    glb_path = os.path.join(exp_dir, f"{ob.name}.glb")
    exp_res = export_asset.run(preset="roblox_gltf", objects=[ob.name], out=glb_path, no_anim=True)

    dims_m = tuple(round(d, 4) for d in ob.dimensions)
    dims_studs = tuple(round(d / STUD, 2) for d in ob.dimensions)

    return {
        "name": ob.name,
        "glb": glb_path,
        "dims_m": dims_m,
        "dims_studs": dims_studs,
        "uv": uv_res,
        "bake": bake_res,
        "qa": qa_res,
        "export": exp_res,
    }


# =============================================================================
# STUDIO PREVIEW RENDERER
# =============================================================================
def setup_cycles_preview(sc, width=1280, height=720, samples=32):
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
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

    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Base Contrast"
    except Exception:
        pass

    # Soft pastel sky studio backdrop matching FarmAssets previews
    w = bpy.data.worlds.new("PreviewWorld")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = srgb_to_linear((0.71, 0.76, 0.82))
    bg.inputs["Strength"].default_value = 0.85


def add_studio_lights():
    lights = []
    # Warm sun key light from front-left-top
    ld1 = bpy.data.lights.new("KeySun", type="SUN")
    ld1.energy = 3.2
    ld1.color = (1.0, 0.96, 0.88)
    ld1.angle = math.radians(6.0)
    lo1 = bpy.data.objects.new("KeySun", ld1)
    lo1.rotation_euler = (math.radians(48), math.radians(10), math.radians(-35))
    bpy.context.collection.objects.link(lo1)
    lights.append(lo1)

    # Soft cool fill from right
    ld2 = bpy.data.lights.new("FillArea", type="AREA")
    ld2.energy = 120.0
    ld2.size = 5.0
    ld2.color = (0.85, 0.92, 1.0)
    lo2 = bpy.data.objects.new("FillArea", ld2)
    lo2.location = (4.5, -4.5, 3.0)
    lo2.rotation_euler = (math.radians(62), 0, math.radians(45))
    bpy.context.collection.objects.link(lo2)
    lights.append(lo2)

    # Warm rim from behind
    ld3 = bpy.data.lights.new("RimArea", type="AREA")
    ld3.energy = 90.0
    ld3.size = 4.0
    ld3.color = (1.0, 0.93, 0.82)
    lo3 = bpy.data.objects.new("RimArea", ld3)
    lo3.location = (-2.5, 5.0, 3.5)
    lo3.rotation_euler = (math.radians(58), 0, math.radians(155))
    bpy.context.collection.objects.link(lo3)
    lights.append(lo3)
    return lights


def render_turntable_view(obs, out_path, az_deg=-28.0, el_deg=22.0, pad=1.35, width=1280, height=720, ground_plane=True):
    sc = bpy.context.scene
    setup_cycles_preview(sc, width=width, height=height, samples=32)
    lights = add_studio_lights()

    # Compute combined world bbox
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for ob in obs:
        for corner in ob.bound_box:
            wc = ob.matrix_world @ Vector(corner)
            mn.x = min(mn.x, wc.x)
            mn.y = min(mn.y, wc.y)
            mn.z = min(mn.z, wc.z)
            mx.x = max(mx.x, wc.x)
            mx.y = max(mx.y, wc.y)
            mx.z = max(mx.z, wc.z)

    center = (mn + mx) * 0.5
    size = mx - mn
    radius = max(size.length * 0.5, 0.4)

    # Subtle neutral studio ground disc so contact shadows read clearly
    g_ob = None
    if ground_plane:
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, cap_tris=True, segments=48, radius=max(8.0, radius * 4.0))
        me = bpy.data.meshes.new("_PreviewGround")
        bm.to_mesh(me)
        bm.free()
        gmat = bpy.data.materials.new("_PreviewGroundMat")
        gmat.use_nodes = True
        gbsdf = gmat.node_tree.nodes.get("Principled BSDF")
        gbsdf.inputs["Base Color"].default_value = srgb_to_linear((0.68, 0.73, 0.78))
        gbsdf.inputs["Roughness"].default_value = 0.88
        me.materials.append(gmat)
        g_ob = bpy.data.objects.new("_PreviewGround", me)
        g_ob.location = (center.x, center.y, -0.001)
        bpy.context.collection.objects.link(g_ob)

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 50.0
    cam_ob = bpy.data.objects.new("PreviewCam", cam_data)
    bpy.context.collection.objects.link(cam_ob)
    sc.camera = cam_ob

    fov = cam_data.angle
    dist = (radius / math.sin(fov * 0.5)) * pad
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    # Front faces -Y -> az=0 places camera at -Y looking toward +Y
    offset = Vector((
        math.sin(az) * math.cos(el),
        -math.cos(az) * math.cos(el),
        math.sin(el),
    )) * dist
    cam_ob.location = center + offset
    direction = center - cam_ob.location
    cam_ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)

    # Cleanup preview helpers so .blend stays clean
    for obj in lights + [cam_ob] + ([g_ob] if g_ob else []):
        bpy.data.objects.remove(obj, do_unlink=True)


# =============================================================================
# CLI ENTRYPOINT
# =============================================================================
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--assets", nargs="+", default=["bench", "lamp", "planter"],
                   choices=["bench", "lamp", "planter"])
    p.add_argument("--arc-radius-studs", type=float, default=36.5)
    p.add_argument("--arc-width-studs", type=float, default=3.2)
    p.add_argument("--arc-deg", type=float, default=22.0)
    p.add_argument("--arc-wall-h-studs", type=float, default=1.50)
    p.add_argument("--res", type=int, default=1024)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--preview-prefix", default="plaza_decor")
    p.add_argument("--skip-previews", action="store_true")
    args = p.parse_args(argv)

    os.makedirs(KIT_DIR, exist_ok=True)
    os.makedirs(BRAIN_DIR, exist_ok=True)
    clear_scene()
    mats = create_material_library()

    built_obs = []
    report = {}

    if "bench" in args.assets:
        ob = build_plaza_bench(mats)
        report[ob.name] = run_asset_pipeline(ob, res=args.res, margin_px=8, samples=args.samples)
        built_obs.append(ob)

    if "lamp" in args.assets:
        ob = build_plaza_banner_lamp(mats)
        report[ob.name] = run_asset_pipeline(ob, res=args.res, margin_px=8, samples=args.samples)
        built_obs.append(ob)

    if "planter" in args.assets:
        ob = build_plaza_planter_arc(
            mats,
            center_radius_studs=args.arc_radius_studs,
            width_studs=args.arc_width_studs,
            arc_deg=args.arc_deg,
            wall_height_studs=args.arc_wall_h_studs,
        )
        rep = run_asset_pipeline(ob, res=args.res, margin_px=8, samples=args.samples)
        # Record geometric curvature info for Studio placement
        r_mid_m = args.arc_radius_studs * STUD
        r_in_s = args.arc_radius_studs - args.arc_width_studs * 0.5
        r_out_s = args.arc_radius_studs + args.arc_width_studs * 0.5
        # Compute mesh bbox center in local space (where arc midpoint is (0,0,0) and circle center is (0, -r_mid_m, 0))
        ys = [v.co.y for v in ob.data.vertices]
        bbox_cy_m = 0.5 * (min(ys) + max(ys))
        circle_center_from_bbox_y_studs = round((-r_mid_m - bbox_cy_m) / STUD, 3)
        rep["planter_spec"] = {
            "center_radius_studs": args.arc_radius_studs,
            "inner_radius_studs": round(r_in_s, 3),
            "outer_radius_studs": round(r_out_s, 3),
            "width_studs": args.arc_width_studs,
            "arc_angle_deg": args.arc_deg,
            "chord_studs": round(2.0 * args.arc_radius_studs * math.sin(math.radians(args.arc_deg) * 0.5), 2),
            "wall_height_studs": args.arc_wall_h_studs,
            "concave_faces": "-Y (Blender) / -Z (Roblox, toward plaza center)",
            "origin": "(0, 0, 0) at midpoint of arc base Z=0",
            "circle_center_offset_from_bbox_center_blender_y_studs": circle_center_from_bbox_y_studs,
        }
        report[ob.name] = rep
        built_obs.append(ob)

    # Save clean .blend file (all assets at world origin)
    blend_path = os.path.join(KIT_DIR, "03_PlazaDecorKit.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    # Render clean studio previews!
    if not args.skip_previews:
        saved_locs = {o.name: o.location.copy() for o in built_obs}
        if len(built_obs) > 1:
            x_cursor = 0.0
            for i, ob in enumerate(built_obs):
                if i > 0:
                    x_cursor += built_obs[i - 1].dimensions.x * 0.5 + ob.dimensions.x * 0.5 + 0.65
                ob.location.x = x_cursor
            mid_x = 0.5 * (built_obs[0].location.x + built_obs[-1].location.x)
            for ob in built_obs:
                ob.location.x -= mid_x
            bpy.context.view_layer.update()

            lineup_front = os.path.join(BRAIN_DIR, f"{args.preview_prefix}_lineup_front.png")
            lineup_back = os.path.join(BRAIN_DIR, f"{args.preview_prefix}_lineup_back.png")
            render_turntable_view(built_obs, lineup_front, az_deg=-26.0, el_deg=20.0, pad=1.22, width=1400, height=780)
            render_turntable_view(built_obs, lineup_back, az_deg=152.0, el_deg=24.0, pad=1.22, width=1400, height=780)
            report["previews"] = [lineup_front, lineup_back]

        indiv_previews = []
        for ob in built_obs:
            ob.location = saved_locs[ob.name]
        bpy.context.view_layer.update()
        for ob in built_obs:
            for other in built_obs:
                other.hide_render = (other != ob)
            out_png = os.path.join(BRAIN_DIR, f"{args.preview_prefix}_{ob.name}.png")
            el = 26.0 if ob.name == "SM_PlazaPlanterArc" else 18.0
            az = -32.0 if ob.name != "SM_PlazaBannerLamp" else -22.0
            render_turntable_view([ob], out_png, az_deg=az, el_deg=el, pad=1.28, width=1024, height=768)
            indiv_previews.append(out_png)
        for ob in built_obs:
            ob.hide_render = False
        report.setdefault("previews", []).extend(indiv_previews)

    # Save report JSON
    rep_path = os.path.join(KIT_DIR, "build_report.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("=== PLAZA DECOR BUILD REPORT ===")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
