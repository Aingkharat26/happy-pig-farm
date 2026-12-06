"""Phase 3 Kit 1B: 01_StylizedTreesKit (SM_StylizedSakuraTree, SM_StylizedFlowerBush)
Headless Blender 5.3 parametric generator + full blender-skills pipeline:
  uv_pack.py (1024px, margin 8px) -> bake_maps.py (OPTIX GPU, 32 samples)
  -> qa_check.py --profile roblox -> export_asset.py --preset roblox_gltf
  -> clean studio preview renders (lineup + closeups).

Scale convention: 1 Roblox stud = 0.28 Blender meters (1 m = 3.5714286 studs).
Orientation: Front faces -Y in Blender (= -Z in Roblox). Base rests cleanly at Z = 0.0.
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
from mathutils.bvhtree import BVHTree

# ---- Paths & blender-skills imports -----------------------------------------
KIT_DIR = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\IslandAssets\01_StylizedTreesKit\SakuraAndBush"
SKILLS_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\blender-skills-main\skills"
BRAIN_DIR = r"C:\Users\mketc\.gemini\antigravity\brain\e5c2800b-114c-4f5f-9276-04cfabc9a532"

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


# ---- Scene & Material Utilities ---------------------------------------------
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
    shadow_tint_srgb=None,
    top_tint_srgb=None,
    roughness=0.68,
    metallic=0.0,
    noise_scale=10.0,
    noise_mix=0.12,
    ao_strength=0.22,
    ao_dist=0.28,
    top_shade_strength=0.16,
    bump_strength=0.04,
    bump_scale=22.0,
    bark_grain=False,
):
    """Create a rich pastel-stylized procedural PBR material that bakes cleanly in Cycles."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    c1 = srgb_to_linear(color_srgb)
    c2 = srgb_to_linear(color2_srgb) if color2_srgb else (
        c1[0] * 0.88, c1[1] * 0.86, c1[2] * 0.85, 1.0
    )

    tc = nt.nodes.new("ShaderNodeTexCoord")
    if bark_grain:
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (4.5, 4.5, 1.15)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 5.0
        tex.inputs["Roughness"].default_value = 0.60
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    else:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 3.5
        tex.inputs["Roughness"].default_value = 0.52
        nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])

    # Soft painterly base color variation
    mix_var = nt.nodes.new("ShaderNodeMix")
    mix_var.data_type = "RGBA"
    mix_var.inputs[6].default_value = c1
    mix_var.inputs[7].default_value = c2

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.30
    mr.inputs["From Max"].default_value = 0.72
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = min(1.0, noise_mix * 4.5)
    nt.links.new(tex.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix_var.inputs["Factor"])

    cur_col_out = mix_var.outputs[2]

    # Soft top-vs-underside stylized shading baked into BaseColor (using Normal.Z)
    if top_shade_strength > 0.0:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])

        # Underside warm shadow mix (Normal.Z from -1..0.15)
        mr_bot = nt.nodes.new("ShaderNodeMapRange")
        mr_bot.inputs["From Min"].default_value = -0.85
        mr_bot.inputs["From Max"].default_value = 0.25
        mr_bot.inputs["To Min"].default_value = top_shade_strength
        mr_bot.inputs["To Max"].default_value = 0.0
        nt.links.new(sep.outputs["Z"], mr_bot.inputs["Value"])

        if shadow_tint_srgb:
            s_col = srgb_to_linear(shadow_tint_srgb)
        else:
            s_col = (c1[0] * 0.65, c1[1] * 0.58, c1[2] * 0.62, 1.0)

        mix_bot = nt.nodes.new("ShaderNodeMix")
        mix_bot.data_type = "RGBA"
        nt.links.new(mr_bot.outputs["Result"], mix_bot.inputs["Factor"])
        nt.links.new(cur_col_out, mix_bot.inputs[6])
        mix_bot.inputs[7].default_value = s_col
        cur_col_out = mix_bot.outputs[2]

        # Sunlit top highlight mix (Normal.Z from 0.25..1.0)
        if top_tint_srgb:
            mr_top = nt.nodes.new("ShaderNodeMapRange")
            mr_top.inputs["From Min"].default_value = 0.25
            mr_top.inputs["From Max"].default_value = 0.95
            mr_top.inputs["To Min"].default_value = 0.0
            mr_top.inputs["To Max"].default_value = top_shade_strength * 0.85
            nt.links.new(sep.outputs["Z"], mr_top.inputs["Value"])

            mix_top = nt.nodes.new("ShaderNodeMix")
            mix_top.data_type = "RGBA"
            nt.links.new(mr_top.outputs["Result"], mix_top.inputs["Factor"])
            nt.links.new(cur_col_out, mix_top.inputs[6])
            mix_top.inputs[7].default_value = srgb_to_linear(top_tint_srgb)
            cur_col_out = mix_top.outputs[2]

    # Stylized crevice AO baked cleanly into BaseColor with saturated shadow tint (never muddy grey!)
    if ao_strength > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = ao_dist
        if shadow_tint_srgb:
            dark_col = srgb_to_linear(shadow_tint_srgb)
        else:
            dark_col = (c1[0] * 0.58, c1[1] * 0.52, c1[2] * 0.52, 1.0)

        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        nt.links.new(ao.outputs["AO"], inv.inputs[1])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = ao_strength
        nt.links.new(inv.outputs["Value"], mul.inputs[0])
        nt.links.new(mul.outputs["Value"], mix_ao.inputs["Factor"])
        nt.links.new(cur_col_out, mix_ao.inputs[6])
        mix_ao.inputs[7].default_value = dark_col
        cur_col_out = mix_ao.outputs[2]

    nt.links.new(cur_col_out, bsdf.inputs["Base Color"])

    # Gentle roughness variation
    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.inputs["From Min"].default_value = 0.25
    mr_r.inputs["From Max"].default_value = 0.75
    mr_r.inputs["To Min"].default_value = max(0.10, roughness - 0.05)
    mr_r.inputs["To Max"].default_value = min(0.96, roughness + 0.05)
    nt.links.new(tex.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic

    # Subtle bump for bark / foliage texture baked to normal map
    if bump_strength > 0.0:
        btex = nt.nodes.new("ShaderNodeTexNoise")
        btex.inputs["Scale"].default_value = bump_scale
        btex.inputs["Detail"].default_value = 3.5
        if bark_grain:
            bmp_map = nt.nodes.new("ShaderNodeMapping")
            bmp_map.inputs["Scale"].default_value = (5.0, 5.0, 1.0)
            nt.links.new(tc.outputs["Object"], bmp_map.inputs["Vector"])
            nt.links.new(bmp_map.outputs["Vector"], btex.inputs["Vector"])
        else:
            nt.links.new(tc.outputs["Object"], btex.inputs["Vector"])
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump_strength
        bmp.inputs["Distance"].default_value = 0.008
        nt.links.new(btex.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def create_material_library():
    """Cohesive pastel-sakura & sunlit valley palette matching Happy Pig Farm."""
    return {
        # Warm chestnut bark for sakura trunk & branches
        "bark_chestnut": make_stylized_mat(
            "Mat_BarkChestnut",
            (0.55, 0.34, 0.22),
            (0.44, 0.26, 0.16),
            shadow_tint_srgb=(0.30, 0.17, 0.11),
            top_tint_srgb=(0.66, 0.44, 0.30),
            roughness=0.78,
            noise_scale=6.5,
            noise_mix=0.16,
            ao_strength=0.30,
            ao_dist=0.35,
            top_shade_strength=0.15,
            bump_strength=0.12,
            bump_scale=18.0,
            bark_grain=True,
        ),
        "bark_root": make_stylized_mat(
            "Mat_BarkRoot",
            (0.49, 0.30, 0.19),
            (0.39, 0.23, 0.14),
            shadow_tint_srgb=(0.26, 0.15, 0.10),
            top_tint_srgb=(0.59, 0.39, 0.26),
            roughness=0.82,
            noise_scale=7.0,
            noise_mix=0.16,
            ao_strength=0.32,
            ao_dist=0.32,
            top_shade_strength=0.14,
            bump_strength=0.12,
            bump_scale=18.0,
            bark_grain=True,
        ),
        # Dreamy sakura blossom cloud palette (vibrant pastel harmony under AgX & Roblox)
        "sakura_pink": make_stylized_mat(
            "Mat_SakuraPink",
            (1.00, 0.67, 0.80),
            (0.97, 0.56, 0.73),
            shadow_tint_srgb=(0.80, 0.36, 0.56),
            top_tint_srgb=(1.00, 0.85, 0.91),
            roughness=0.72,
            noise_scale=4.2,
            noise_mix=0.15,
            ao_strength=0.28,
            ao_dist=0.48,
            top_shade_strength=0.24,
            bump_strength=0.05,
            bump_scale=14.0,
        ),
        "sakura_rose": make_stylized_mat(
            "Mat_SakuraRose",
            (0.95, 0.48, 0.67),
            (0.88, 0.39, 0.59),
            shadow_tint_srgb=(0.70, 0.25, 0.45),
            top_tint_srgb=(0.99, 0.70, 0.82),
            roughness=0.74,
            noise_scale=4.5,
            noise_mix=0.15,
            ao_strength=0.30,
            ao_dist=0.48,
            top_shade_strength=0.22,
            bump_strength=0.05,
            bump_scale=14.0,
        ),
        "sakura_cream": make_stylized_mat(
            "Mat_SakuraCream",
            (1.00, 0.86, 0.91),
            (0.99, 0.75, 0.84),
            shadow_tint_srgb=(0.86, 0.54, 0.68),
            top_tint_srgb=(1.00, 0.96, 0.97),
            roughness=0.68,
            noise_scale=4.2,
            noise_mix=0.13,
            ao_strength=0.24,
            ao_dist=0.44,
            top_shade_strength=0.20,
            bump_strength=0.04,
            bump_scale=14.0,
        ),
        # Stylized valley green foliage domes (vibrant sunlit meadow & emerald base)
        "foliage_bright": make_stylized_mat(
            "Mat_FoliageBright",
            (0.47, 0.82, 0.30),
            (0.36, 0.72, 0.24),
            shadow_tint_srgb=(0.18, 0.48, 0.17),
            top_tint_srgb=(0.64, 0.91, 0.40),
            roughness=0.72,
            noise_scale=8.5,
            noise_mix=0.14,
            ao_strength=0.28,
            ao_dist=0.26,
            top_shade_strength=0.22,
            bump_strength=0.05,
            bump_scale=20.0,
        ),
        "foliage_main": make_stylized_mat(
            "Mat_FoliageMain",
            (0.32, 0.71, 0.27),
            (0.24, 0.60, 0.21),
            shadow_tint_srgb=(0.13, 0.41, 0.16),
            top_tint_srgb=(0.48, 0.83, 0.34),
            roughness=0.74,
            noise_scale=9.0,
            noise_mix=0.14,
            ao_strength=0.30,
            ao_dist=0.26,
            top_shade_strength=0.22,
            bump_strength=0.05,
            bump_scale=20.0,
        ),
        "foliage_emerald": make_stylized_mat(
            "Mat_FoliageEmerald",
            (0.20, 0.54, 0.24),
            (0.14, 0.44, 0.19),
            shadow_tint_srgb=(0.09, 0.31, 0.14),
            top_tint_srgb=(0.31, 0.68, 0.29),
            roughness=0.76,
            noise_scale=9.5,
            noise_mix=0.14,
            ao_strength=0.32,
            ao_dist=0.28,
            top_shade_strength=0.20,
            bump_strength=0.06,
            bump_scale=22.0,
        ),
        # Cheerful 5-petal flowers
        "flower_pink": make_stylized_mat(
            "Mat_FlowerPink",
            (0.98, 0.56, 0.74),
            (0.92, 0.45, 0.65),
            shadow_tint_srgb=(0.76, 0.30, 0.50),
            top_tint_srgb=(1.00, 0.76, 0.86),
            roughness=0.58,
            noise_scale=16.0,
            noise_mix=0.08,
            ao_strength=0.18,
            ao_dist=0.12,
            top_shade_strength=0.10,
            bump_strength=0.0,
        ),
        "flower_rose_deep": make_stylized_mat(
            "Mat_FlowerRoseDeep",
            (0.93, 0.39, 0.60),
            (0.84, 0.30, 0.51),
            shadow_tint_srgb=(0.66, 0.20, 0.39),
            top_tint_srgb=(0.98, 0.60, 0.75),
            roughness=0.58,
            noise_scale=16.0,
            noise_mix=0.08,
            ao_strength=0.18,
            ao_dist=0.12,
            top_shade_strength=0.10,
            bump_strength=0.0,
        ),
        "flower_yellow": make_stylized_mat(
            "Mat_FlowerYellow",
            (1.00, 0.85, 0.30),
            (0.96, 0.74, 0.18),
            shadow_tint_srgb=(0.82, 0.55, 0.10),
            top_tint_srgb=(1.00, 0.94, 0.55),
            roughness=0.56,
            noise_scale=16.0,
            noise_mix=0.08,
            ao_strength=0.18,
            ao_dist=0.12,
            top_shade_strength=0.10,
            bump_strength=0.0,
        ),
        "flower_white": make_stylized_mat(
            "Mat_FlowerWhite",
            (0.99, 0.96, 0.94),
            (0.96, 0.90, 0.90),
            shadow_tint_srgb=(0.84, 0.75, 0.77),
            top_tint_srgb=(1.00, 0.99, 0.98),
            roughness=0.58,
            noise_scale=16.0,
            noise_mix=0.06,
            ao_strength=0.16,
            ao_dist=0.12,
            top_shade_strength=0.08,
            bump_strength=0.0,
        ),
        "flower_center_gold": make_stylized_mat(
            "Mat_FlowerCenterGold",
            (1.00, 0.74, 0.18),
            (0.94, 0.60, 0.11),
            shadow_tint_srgb=(0.76, 0.43, 0.07),
            top_tint_srgb=(1.00, 0.88, 0.42),
            roughness=0.48,
            noise_scale=18.0,
            noise_mix=0.06,
            ao_strength=0.15,
            ao_dist=0.08,
            top_shade_strength=0.08,
            bump_strength=0.0,
        ),
        "flower_center_pink": make_stylized_mat(
            "Mat_FlowerCenterPink",
            (0.92, 0.34, 0.54),
            (0.82, 0.25, 0.45),
            shadow_tint_srgb=(0.64, 0.16, 0.33),
            top_tint_srgb=(0.98, 0.55, 0.70),
            roughness=0.50,
            noise_scale=18.0,
            noise_mix=0.06,
            ao_strength=0.15,
            ao_dist=0.08,
            top_shade_strength=0.08,
            bump_strength=0.0,
        ),
        # Cute mossy base pebbles
        "pebble_stone": make_stylized_mat(
            "Mat_PebbleStone",
            (0.76, 0.74, 0.69),
            (0.66, 0.64, 0.59),
            shadow_tint_srgb=(0.48, 0.47, 0.43),
            top_tint_srgb=(0.86, 0.85, 0.80),
            roughness=0.82,
            noise_scale=16.0,
            noise_mix=0.12,
            ao_strength=0.28,
            ao_dist=0.18,
            top_shade_strength=0.15,
            bump_strength=0.08,
            bump_scale=28.0,
        ),
        "pebble_moss": make_stylized_mat(
            "Mat_PebbleMoss",
            (0.56, 0.68, 0.47),
            (0.46, 0.59, 0.39),
            shadow_tint_srgb=(0.30, 0.42, 0.25),
            top_tint_srgb=(0.64, 0.78, 0.50),
            roughness=0.84,
            noise_scale=14.0,
            noise_mix=0.16,
            ao_strength=0.28,
            ao_dist=0.18,
            top_shade_strength=0.22,
            bump_strength=0.09,
            bump_scale=28.0,
        ),
    }


# ---- Clean BMesh Primitive Builders -----------------------------------------
class PartBuilder:
    """Accumulates cleanly formed, manifold, quad/tri sub-meshes with per-part materials."""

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
        bmesh.ops.remove_doubles(sub, verts=sub.verts[:], dist=1e-5)
        bmesh.ops.dissolve_degenerate(sub, dist=1e-5, edges=sub.edges[:])
        ngons = [f for f in sub.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(sub, faces=ngons)
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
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

    def add_cloud_puff(
        self,
        radius,
        scale=(1.0, 1.0, 0.80),
        loc=(0, 0, 0),
        rot=(0, 0, 0),
        subdiv=3,
        lobe_amp=0.085,
        flat_bottom=0.80,
        seed=0,
        mat="sakura_pink",
        smooth=True,
    ):
        """Create a soft, pillowy, gently-lobed cloud puff for stylized sakura / bush foliage."""
        rng = random.Random(seed)
        p1 = rng.uniform(0.0, math.tau)
        p2 = rng.uniform(0.0, math.tau)
        p3 = rng.uniform(0.0, math.tau)
        f1 = rng.choice([2.0, 3.0])
        f2 = rng.choice([3.0, 4.0])

        sub = bmesh.new()
        bmesh.ops.create_icosphere(sub, subdivisions=subdiv, radius=radius)
        for v in sub.verts:
            d = v.co.normalized()
            az = math.atan2(d.y, d.x)
            el = math.asin(max(-1.0, min(1.0, d.z)))
            # Smooth harmonic billowing (no spiky high-freq jitter!)
            w = (
                0.55 * math.cos(f1 * az + p1) * math.cos(el)
                + 0.30 * math.sin(f2 * az + p2) * math.cos(el * 1.4)
                + 0.25 * math.sin(2.5 * el + p3)
            )
            v.co *= 1.0 + lobe_amp * w
            # Gently flatten the bottom so cloud puffs read cozy & pillowy
            if v.co.z < 0.0:
                v.co.z *= flat_bottom

        bmesh.ops.scale(sub, vec=scale, verts=sub.verts[:])
        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=smooth)

    def add_pebble(
        self,
        radius,
        scale=(1.25, 0.95, 0.58),
        loc=(0, 0, 0),
        rot=(0, 0, 0),
        subdiv=2,
        seed=0,
        mat="pebble_moss",
        smooth=True,
    ):
        """Smooth rounded valley pebble with gently flattened base."""
        rng = random.Random(seed)
        p1 = rng.uniform(0.0, math.tau)
        p2 = rng.uniform(0.0, math.tau)
        sub = bmesh.new()
        bmesh.ops.create_icosphere(sub, subdivisions=subdiv, radius=radius)
        for v in sub.verts:
            d = v.co.normalized()
            az = math.atan2(d.y, d.x)
            w = 0.07 * math.sin(2.0 * az + p1) + 0.05 * math.cos(3.0 * az + p2)
            v.co *= 1.0 + w
            if v.co.z < 0.0:
                v.co.z *= 0.65
        bmesh.ops.scale(sub, vec=scale, verts=sub.verts[:])
        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=smooth)

    def add_organic_branch(
        self,
        points,
        radii,
        segs=10,
        flute_amp=0.0,
        flute_freq=5.0,
        cap_start=True,
        cap_end=True,
        mat="bark_chestnut",
        smooth=True,
    ):
        """Sweep a watertight organic tapering trunk/branch tube along 3D polyline points."""
        pts = [Vector(p) for p in points]
        n = len(pts)
        assert n >= 2 and len(radii) == n
        sub = bmesh.new()
        rings = []

        prev_u = None
        for i in range(n):
            if i == 0:
                t = (pts[1] - pts[0]).normalized()
            elif i == n - 1:
                t = (pts[-1] - pts[-2]).normalized()
            else:
                t = (pts[i + 1] - pts[i - 1]).normalized()
            if t.length < 1e-6:
                t = Vector((0, 0, 1))

            if prev_u is None:
                up = Vector((1, 0, 0)) if abs(t.x) < 0.8 else Vector((0, 1, 0))
                u = t.cross(up).normalized()
            else:
                u = prev_u - t * prev_u.dot(t)
                if u.length < 1e-5:
                    up = Vector((1, 0, 0)) if abs(t.x) < 0.8 else Vector((0, 1, 0))
                    u = t.cross(up).normalized()
                else:
                    u.normalize()
            v = t.cross(u).normalized()
            prev_u = u

            u_frac = i / max(1, n - 1)
            r_base = radii[i]
            # Root fluting fades smoothly as we climb up the trunk
            flute_scale = flute_amp * max(0.0, 1.0 - u_frac * 2.4)
            ring = []
            for k in range(segs):
                ang = math.tau * k / segs
                r = r_base * (1.0 + flute_scale * math.cos(flute_freq * ang))
                p = pts[i] + (u * math.cos(ang) + v * math.sin(ang)) * r
                ring.append(sub.verts.new(p))
            rings.append(ring)

        for i in range(n - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([r0[k], r0[k2], r1[k2], r1[k]])

        if cap_start:
            # Flat cap at start if near Z=0, else gently rounded cap
            t0 = (pts[1] - pts[0]).normalized()
            push = 0.0 if abs(pts[0].z) < 0.02 else radii[0] * 0.35
            c0 = sub.verts.new(pts[0] - t0 * push)
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([rings[0][k2], rings[0][k], c0])

        if cap_end:
            t1 = (pts[-1] - pts[-2]).normalized()
            c1 = sub.verts.new(pts[-1] + t1 * (radii[-1] * 0.45))
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([rings[-1][k], rings[-1][k2], c1])

        self._add_subbm(sub, mat, None, smooth=smooth)

    def add_stylized_flower(
        self,
        loc,
        normal_dir,
        scale=1.0,
        petal_mat="flower_pink",
        center_mat="flower_center_gold",
        seed=0,
        low_poly=True,
    ):
        """Chunky 5-petal sakura/daisy blossom sitting proudly on the surface with anchored center."""
        up = Vector((0, 0, 1))
        nd = Vector(normal_dir).normalized()
        q = up.rotation_difference(nd)
        rng = random.Random(seed)
        twist = Euler((0, 0, rng.uniform(0, math.tau)), "XYZ").to_quaternion()
        rot_m = (q @ twist).to_matrix().to_4x4()
        base_m = Matrix.Translation(loc) @ rot_m

        us, vs = (6, 4) if low_poly else (8, 6)

        # Plump center button extending slightly inward along -Z so it anchors solidly inside the foliage (0 floating!)
        sub_c = bmesh.new()
        bmesh.ops.create_uvsphere(sub_c, u_segments=us, v_segments=vs, radius=0.029 * scale)
        bmesh.ops.scale(sub_c, vec=(1.0, 1.0, 1.10), verts=sub_c.verts[:])
        self._add_subbm(sub_c, center_mat, base_m @ Matrix.Translation((0, 0, 0.005 * scale)), smooth=True)

        # 5 plump slightly cupped petals hugging the surface snugly (0 clipping, 0 coplanar z-fighting!)
        for i in range(5):
            ang = math.tau * i / 5.0
            px = math.cos(ang) * 0.042 * scale
            py = math.sin(ang) * 0.042 * scale
            sub_p = bmesh.new()
            bmesh.ops.create_uvsphere(sub_p, u_segments=us, v_segments=vs, radius=0.030 * scale)
            bmesh.ops.scale(sub_p, vec=(1.24, 0.92, 0.46), verts=sub_p.verts[:])
            pm = (
                base_m
                @ Matrix.Translation((px, py, 0.011 * scale))
                @ Euler((0.14, 0.0, ang), "XYZ").to_matrix().to_4x4()
            )
            self._add_subbm(sub_p, petal_mat, pm, smooth=True)

    def place_flower_on_bvh(
        self,
        bvh,
        target_center,
        az_deg,
        el_deg,
        ray_dist=4.0,
        scale=1.0,
        petal_mat="flower_pink",
        center_mat="flower_center_gold",
        seed=0,
    ):
        """Raycast inward toward target_center so the 5-petal bloom hugs the exact outer surface."""
        az = math.radians(az_deg)
        el = math.radians(el_deg)
        out_dir = Vector((
            math.cos(az) * math.cos(el),
            math.sin(az) * math.cos(el),
            math.sin(el),
        )).normalized()
        origin = Vector(target_center) + out_dir * ray_dist
        hit_loc, hit_norm, _, _ = bvh.ray_cast(origin, -out_dir, ray_dist * 1.5)
        if hit_loc is None:
            return False
        face_dir = (hit_norm.normalized() * 0.70 + out_dir * 0.30).normalized()
        # Hug surface snugly while keeping all 5 petals cleanly visible and center embedded
        floc = hit_loc + face_dir * (0.005 * scale)
        self.add_stylized_flower(
            loc=floc,
            normal_dir=face_dir,
            scale=scale,
            petal_mat=petal_mat,
            center_mat=center_mat,
            seed=seed,
            low_poly=True,
        )
        return True

    def finalize(self, ground_to_zero=True, target_dims=None, center_xy=False):
        """Create the Blender mesh object, optionally fit exact target dims, snap Z=0."""
        degen = [f for f in self.bm.faces if f.calc_area() < 1e-9]
        if degen:
            bmesh.ops.delete(self.bm, geom=degen, context="FACES")

        if self.bm.verts:
            if center_xy:
                xs = [v.co.x for v in self.bm.verts]
                ys = [v.co.y for v in self.bm.verts]
                cx = 0.5 * (min(xs) + max(xs))
                cy = 0.5 * (min(ys) + max(ys))
                bmesh.ops.translate(self.bm, vec=(-cx, -cy, 0.0), verts=self.bm.verts[:])

            if ground_to_zero:
                min_z = min(v.co.z for v in self.bm.verts)
                if abs(min_z) > 1e-7:
                    bmesh.ops.translate(self.bm, vec=(0.0, 0.0, -min_z), verts=self.bm.verts[:])

            if target_dims is not None:
                xs = [v.co.x for v in self.bm.verts]
                ys = [v.co.y for v in self.bm.verts]
                zs = [v.co.z for v in self.bm.verts]
                cur = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
                sx = target_dims[0] / cur[0] if cur[0] > 1e-5 else 1.0
                sy = target_dims[1] / cur[1] if cur[1] > 1e-5 else 1.0
                sz = target_dims[2] / cur[2] if cur[2] > 1e-5 else 1.0
                bmesh.ops.scale(self.bm, vec=(sx, sy, sz), verts=self.bm.verts[:])
                if ground_to_zero:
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
# ASSET 1: SM_StylizedSakuraTree
# Target: ~13.5 W x 13.5 D x 14.5 H studs -> 3.78 x 3.78 x 4.06 m
# Budget: <= 12,000 tris
# =============================================================================
def build_stylized_sakura_tree(mats):
    pb = PartBuilder("SM_StylizedSakuraTree", mats)

    # ---- 1. Graceful Gently-Curved Warm Chestnut Trunk ----------------------
    trunk_pts = [
        (0.00,  0.00, 0.00),
        (-0.04, 0.02, 0.30),
        (-0.10, 0.04, 0.68),
        (-0.11, 0.02, 1.08),
        (-0.06, -0.02, 1.48),
        (0.02, -0.04, 1.88),
        (0.08, -0.02, 2.28),
        (0.05,  0.02, 2.68),
        (0.00,  0.02, 3.04),
    ]
    trunk_rads = [0.38, 0.26, 0.21, 0.19, 0.175, 0.155, 0.125, 0.092, 0.065]
    pb.add_organic_branch(
        trunk_pts, trunk_rads, segs=12, flute_amp=0.11, flute_freq=5.0,
        cap_start=True, cap_end=True, mat="bark_chestnut", smooth=True,
    )

    # ---- 2. 5 Smooth Flared Roots Hugging Z = 0.0 ---------------------------
    root_specs = [
        # (azimuth_deg, reach_m, height_start_m, r_start, r_end)
        (-138.0, 0.60, 0.46, 0.165, 0.032),
        (-54.0,  0.56, 0.44, 0.158, 0.030),
        (16.0,   0.58, 0.46, 0.160, 0.032),
        (102.0,  0.60, 0.46, 0.162, 0.032),
        (166.0,  0.54, 0.42, 0.152, 0.030),
    ]
    for az_deg, reach, h0, r0, r1 in root_specs:
        a = math.radians(az_deg)
        ca, sa = math.cos(a), math.sin(a)
        side_a = a + math.radians(12.0)
        cs, ss = math.cos(side_a), math.sin(side_a)
        pts = [
            (-0.02, 0.01, h0),
            (ca * reach * 0.30, sa * reach * 0.30, h0 * 0.64),
            (ca * reach * 0.60, sa * reach * 0.60, h0 * 0.24),
            (cs * reach * 0.84, ss * reach * 0.84, 0.048),
            (cs * reach,        ss * reach,        0.022),
        ]
        rads = [r0, r0 * 0.78, r0 * 0.56, r0 * 0.36, r1]
        pb.add_organic_branch(pts, rads, segs=8, cap_start=True, cap_end=True, mat="bark_root")

    # ---- 3. 3 Clearly Visible Spreading Main Branches + Graceful Forks ------
    # Branch 1: Front-Left spreading limb (-X, -Y)
    br1_pts = [
        (-0.06, -0.02, 1.46),
        (-0.28, -0.22, 1.72),
        (-0.58, -0.44, 1.98),
        (-0.88, -0.62, 2.24),
        (-1.12, -0.74, 2.50),
    ]
    br1_rads = [0.135, 0.112, 0.092, 0.072, 0.052]
    pb.add_organic_branch(br1_pts, br1_rads, segs=10, mat="bark_chestnut")

    # Sub-fork off Branch 1 reaching toward front-center cloud
    br1b_pts = [
        (-0.46, -0.36, 1.88),
        (-0.34, -0.66, 2.18),
        (-0.18, -0.94, 2.55),
    ]
    pb.add_organic_branch(br1b_pts, [0.072, 0.056, 0.042], segs=8, mat="bark_chestnut")

    # Branch 2: Right wide spreading limb (+X, slightly -Y)
    br2_pts = [
        (0.02, -0.04, 1.66),
        (0.30, -0.14, 1.88),
        (0.62, -0.22, 2.12),
        (0.92, -0.16, 2.38),
        (1.14, -0.06, 2.66),
    ]
    br2_rads = [0.132, 0.108, 0.088, 0.070, 0.050]
    pb.add_organic_branch(br2_pts, br2_rads, segs=10, mat="bark_chestnut")

    # Sub-fork off Branch 2 curving toward front-right cloud
    br2b_pts = [
        (0.54, -0.20, 2.06),
        (0.76, -0.50, 2.26),
        (0.96, -0.74, 2.50),
    ]
    pb.add_organic_branch(br2b_pts, [0.070, 0.054, 0.040], segs=8, mat="bark_chestnut")

    # Branch 3: Back spreading limb (+Y, curving gracefully to support rear clouds)
    br3_pts = [
        (-0.02, 0.00, 1.76),
        (-0.18, 0.28, 1.98),
        (-0.34, 0.58, 2.22),
        (-0.48, 0.84, 2.48),
        (-0.62, 1.00, 2.72),
    ]
    br3_rads = [0.128, 0.104, 0.085, 0.068, 0.048]
    pb.add_organic_branch(br3_pts, br3_rads, segs=10, mat="bark_chestnut")

    # Sub-fork off Branch 3 reaching toward back-right cloud
    br3b_pts = [
        (-0.20, 0.36, 2.04),
        (0.24, 0.62, 2.28),
        (0.72, 0.82, 2.56),
    ]
    pb.add_organic_branch(br3b_pts, [0.074, 0.058, 0.042], segs=8, mat="bark_chestnut")

    # ---- 4. 10 Hero Billowy Blossom Clouds + 14 Soft Fluffy Ruffle Puffs ----
    # Format: (loc, radius, scale, rot_z_deg, mat, subdiv, seed)
    hero_clouds = [
        # Lower/Mid spreading tier (4 hero clouds framing the 3 spreading limbs)
        ((-1.08, -0.76, 2.52), 0.74, (1.12, 1.04, 0.78),  18, "sakura_pink",  3, 101),
        (( 1.04, -0.76, 2.58), 0.72, (1.10, 1.02, 0.78), -22, "sakura_rose",  3, 102),
        (( 0.98,  0.84, 2.68), 0.74, (1.10, 1.04, 0.80),  35, "sakura_pink",  3, 103),
        ((-0.96,  0.84, 2.64), 0.72, (1.08, 1.04, 0.80), -40, "sakura_rose",  3, 104),

        # Mid-Upper lush ring (4 hero clouds building dreamy rounded cloud canopy)
        ((-0.06, -1.04, 2.94), 0.76, (1.14, 1.02, 0.80),  10, "sakura_pink",  3, 105),
        (( 1.14,  0.04, 2.98), 0.72, (1.04, 1.12, 0.80),  65, "sakura_pink",  3, 106),
        ((-1.14,  0.06, 2.94), 0.72, (1.04, 1.12, 0.80), -58, "sakura_pink",  3, 107),
        (( 0.06,  1.02, 3.06), 0.74, (1.12, 1.02, 0.82), 145, "sakura_pink",  3, 108),

        # Sunlit Top Crown Clouds (2 hero clouds in dreamy blush-cream & soft pink)
        ((-0.18, -0.08, 3.52), 0.78, (1.14, 1.08, 0.78),  25, "sakura_cream", 3, 109),
        (( 0.48,  0.20, 3.38), 0.68, (1.08, 1.06, 0.78), -30, "sakura_pink",  3, 110),
    ]

    for loc, rad, sc, rz, mkey, sub_d, sd in hero_clouds:
        pb.add_cloud_puff(
            radius=rad,
            scale=sc,
            loc=loc,
            rot=(0.0, 0.0, math.radians(rz)),
            subdiv=sub_d,
            lobe_amp=0.115,
            flat_bottom=0.76,
            seed=sd,
            mat=mkey,
        )

    # 14 fluffy scalloped cloud ruffles (subdiv=2, 80 tris each) for rich cloud-like edges!
    accent_puffs = [
        # Deep rose underside ruffles for warm shadow depth
        ((-0.56, -0.60, 2.34), 0.45, (1.10, 1.00, 0.74),  12, "sakura_rose",  201),
        (( 0.56, -0.54, 2.38), 0.44, (1.08, 1.02, 0.74), -18, "sakura_rose",  202),
        (( 0.52,  0.58, 2.46), 0.45, (1.08, 1.04, 0.74),  40, "sakura_rose",  203),
        ((-0.58,  0.54, 2.42), 0.45, (1.06, 1.04, 0.74), -35, "sakura_rose",  204),
        # Outer scalloped edge puffs breaking up large round silhouettes into cute clouds!
        ((-1.42, -0.34, 2.74), 0.42, (1.06, 1.04, 0.80),  22, "sakura_rose",  205),
        (( 1.40, -0.36, 2.78), 0.42, (1.06, 1.04, 0.80), -28, "sakura_pink",  211),
        ((-0.58, -1.24, 2.66), 0.44, (1.08, 1.02, 0.78),  16, "sakura_rose",  212),
        (( 0.58, -1.16, 2.74), 0.42, (1.08, 1.02, 0.78), -14, "sakura_pink",  213),
        (( 0.54,  1.22, 2.86), 0.42, (1.08, 1.02, 0.78),  44, "sakura_rose",  214),
        # Sunlit blush-cream highlight puffs kissing the upper crown ridges
        ((-0.72, -0.44, 3.24), 0.48, (1.12, 1.04, 0.76),  15, "sakura_cream", 206),
        (( 0.64, -0.46, 3.24), 0.46, (1.10, 1.02, 0.76), -25, "sakura_cream", 207),
        ((-0.44,  0.64, 3.38), 0.48, (1.08, 1.06, 0.76),  50, "sakura_cream", 208),
        (( 0.14, -0.64, 3.46), 0.45, (1.10, 1.02, 0.74),  -8, "sakura_cream", 209),
        (( 0.18,  0.04, 3.74), 0.46, (1.12, 1.08, 0.70),  32, "sakura_cream", 210),
    ]

    for loc, rad, sc, rz, mkey, sd in accent_puffs:
        pb.add_cloud_puff(
            radius=rad,
            scale=sc,
            loc=loc,
            rot=(0.0, 0.0, math.radians(rz)),
            subdiv=2,
            lobe_amp=0.10,
            flat_bottom=0.78,
            seed=sd,
            mat=mkey,
        )

    # ---- 5. 18 Proud Sculpted 5-Petal Sakura Blooms via Exact BVH Raycast ---
    # Build BVH over the entire canopy so EVERY bloom sits crisply on the outer surface (0 buried, 0 floating!)
    canopy_bvh = BVHTree.FromBMesh(pb.bm)
    canopy_center = Vector((0.0, 0.0, 2.86))

    # Format: (target_center, az_deg, el_deg, scale, petal_mat, center_mat)
    bloom_specs = [
        # Front-facing hero blooms (crystal clear from front & 3/4 views!)
        ((-0.90, -0.65, 2.55), -122,  14, 2.70, "flower_white",     "flower_center_pink"),
        ((-0.75, -0.50, 2.85),  -98,  34, 2.45, "flower_rose_deep", "flower_center_gold"),
        ((-0.05, -0.80, 2.90),  -95,  14, 2.85, "flower_white",     "flower_center_pink"),
        (( 0.25, -0.70, 3.05),  -72,  36, 2.50, "flower_rose_deep", "flower_center_gold"),
        (( 0.85, -0.65, 2.60),  -54,  12, 2.70, "flower_white",     "flower_center_pink"),
        (( 0.70, -0.40, 3.05),  -34,  38, 2.45, "flower_pink",      "flower_center_gold"),
        # Left & Right side blooms
        ((-1.00,  0.00, 2.85), -168,  20, 2.65, "flower_white",     "flower_center_pink"),
        ((-0.85,  0.25, 3.10),  152,  40, 2.40, "flower_rose_deep", "flower_center_gold"),
        (( 1.00,  0.00, 2.90),   -6,  22, 2.65, "flower_rose_deep", "flower_center_gold"),
        (( 0.90,  0.25, 3.10),   28,  42, 2.40, "flower_white",     "flower_center_pink"),
        # Back-facing blooms (360-degree beauty!)
        ((-0.80,  0.70, 2.70),  135,  18, 2.65, "flower_white",     "flower_center_pink"),
        (( 0.05,  0.80, 3.00),   92,  18, 2.80, "flower_white",     "flower_center_pink"),
        (( 0.30,  0.70, 3.10),   68,  42, 2.50, "flower_rose_deep", "flower_center_gold"),
        (( 0.85,  0.70, 2.70),   44,  16, 2.65, "flower_white",     "flower_center_pink"),
        # Sunlit top-crown accent blooms
        (canopy_center,        -118,  58, 2.55, "flower_rose_deep", "flower_center_gold"),
        (canopy_center,         -48,  66, 2.45, "flower_pink",      "flower_center_gold"),
        (canopy_center,          32,  58, 2.50, "flower_white",     "flower_center_pink"),
        (canopy_center,         128,  60, 2.45, "flower_rose_deep", "flower_center_gold"),
    ]

    for idx, (tc, az_deg, el_deg, fscale, pmat, cmat) in enumerate(bloom_specs):
        pb.place_flower_on_bvh(
            canopy_bvh,
            target_center=tc,
            az_deg=az_deg,
            el_deg=el_deg,
            ray_dist=3.5,
            scale=fscale,
            petal_mat=pmat,
            center_mat=cmat,
            seed=700 + idx,
        )

    # ---- 6. 4 Cute Mossy Pebbles Tucked Tightly Into the Flared Root Base ---
    # Placed close to trunk flare (r ~ 0.27-0.31m) so every pebble intersects trunk/roots cleanly (0 floating!)
    pebble_specs = [
        ((-0.26, -0.22, 0.058), 0.115, (1.25, 0.96, 0.58),  25, "pebble_moss",  801),
        (( 0.27, -0.18, 0.052), 0.102, (1.20, 0.94, 0.58), -38, "pebble_stone", 802),
        (( 0.20,  0.27, 0.056), 0.110, (1.24, 0.96, 0.56),  62, "pebble_moss",  803),
        ((-0.27,  0.20, 0.050), 0.098, (1.18, 0.94, 0.58), -15, "pebble_stone", 804),
    ]
    for loc, rad, sc, rz, mkey, sd in pebble_specs:
        pb.add_pebble(rad, scale=sc, loc=loc, rot=(0.0, 0.0, math.radians(rz)), subdiv=2, seed=sd, mat=mkey)

    # Exact target: 13.5 W x 13.5 D x 14.5 H studs = 3.78 x 3.78 x 4.06 m
    return pb.finalize(ground_to_zero=True, target_dims=(3.78, 3.78, 4.06), center_xy=True)


# =============================================================================
# ASSET 2: SM_StylizedFlowerBush
# Target: ~4.5 W x 4.0 D x 2.8 H studs -> 1.26 x 1.12 x 0.78 m
# Budget: <= 6,000 tris
# =============================================================================
def build_stylized_flower_bush(mats):
    pb = PartBuilder("SM_StylizedFlowerBush", mats)

    # ---- 1. Overlapping Plump Stylized Green Foliage Domes ------------------
    # Rich multi-mound garden bush resting broadly & snugly at Z = 0.0 (no turtle-shell look!)
    # 4 plump hero domes (subdiv=3 = 1,280 tris) + 8 cozy overlapping skirt/crown puffs (subdiv=2 = 640 tris) = 1,920 tris
    hero_domes = [
        # (loc, radius, scale, rot_z_deg, mat, seed)
        ((-0.12, -0.06, 0.36), 0.36, (1.10, 1.04, 0.90),  15, "foliage_bright",  301),
        (( 0.20, -0.02, 0.34), 0.34, (1.08, 1.04, 0.88), -28, "foliage_bright",  302),
        ((-0.26,  0.14, 0.31), 0.32, (1.08, 1.02, 0.86),  42, "foliage_main",    303),
        (( 0.08,  0.18, 0.33), 0.33, (1.10, 1.02, 0.86), -52, "foliage_main",    304),
    ]
    for loc, rad, sc, rz, mkey, sd in hero_domes:
        pb.add_cloud_puff(
            radius=rad,
            scale=sc,
            loc=loc,
            rot=(0.0, 0.0, math.radians(rz)),
            subdiv=3,
            lobe_amp=0.095,
            flat_bottom=0.62,
            seed=sd,
            mat=mkey,
        )

    skirt_domes = [
        # Cozy broad emerald & valley-green base skirt puffs sitting flat & grounded at Z = 0.0
        ((-0.36, -0.18, 0.19), 0.28, (1.12, 1.04, 0.80),  20, "foliage_emerald", 311),
        (( 0.00, -0.26, 0.20), 0.30, (1.14, 1.00, 0.82), -12, "foliage_main",    312),
        (( 0.36, -0.16, 0.19), 0.28, (1.10, 1.04, 0.80),  35, "foliage_emerald", 313),
        (( 0.38,  0.16, 0.20), 0.28, (1.08, 1.04, 0.80), -45, "foliage_emerald", 314),
        (( 0.08,  0.28, 0.20), 0.29, (1.12, 1.00, 0.82),  18, "foliage_emerald", 315),
        ((-0.26,  0.24, 0.20), 0.28, (1.10, 1.02, 0.80), -30, "foliage_emerald", 316),
        ((-0.40,  0.08, 0.19), 0.27, (1.06, 1.04, 0.80),  55, "foliage_main",    317),
        (( 0.04,  0.02, 0.48), 0.26, (1.12, 1.04, 0.74), -18, "foliage_bright",  318),
    ]
    for loc, rad, sc, rz, mkey, sd in skirt_domes:
        pb.add_cloud_puff(
            radius=rad,
            scale=sc,
            loc=loc,
            rot=(0.0, 0.0, math.radians(rz)),
            subdiv=2,
            lobe_amp=0.085,
            flat_bottom=0.58,
            seed=sd,
            mat=mkey,
        )

    # ---- 2. 15 Cheerful Pink, Yellow, and White 5-Petal Flowers via BVH -----
    # 15 * 216 = 3,240 tris; EVERY flower sits crisply on the exact outer foliage surface (0 buried, 0 z-fight!)
    bush_bvh = BVHTree.FromBMesh(pb.bm)
    bush_center = Vector((0.0, 0.0, 0.28))

    # Format: (target_center, az_deg, el_deg, scale, petal_mat, center_mat)
    bush_flowers = [
        # Front-facing hero blooms
        (bush_center, -104,  24, 1.56, "flower_pink",   "flower_center_gold"),
        (bush_center, -142,  26, 1.44, "flower_yellow", "flower_center_pink"),
        (bush_center,  -56,  24, 1.50, "flower_white",  "flower_center_gold"),
        (bush_center, -120,  52, 1.50, "flower_yellow", "flower_center_pink"),
        (bush_center,  -70,  54, 1.52, "flower_pink",   "flower_center_gold"),
        # Sides
        (bush_center, -172,  32, 1.46, "flower_white",  "flower_center_gold"),
        (bush_center,  156,  28, 1.42, "flower_pink",   "flower_center_gold"),
        (bush_center,  -16,  32, 1.50, "flower_yellow", "flower_center_pink"),
        (bush_center,   24,  26, 1.44, "flower_pink",   "flower_center_gold"),
        # Back-facing blooms (360-degree polish!)
        (bush_center,   76,  28, 1.52, "flower_white",  "flower_center_gold"),
        (bush_center,  118,  26, 1.46, "flower_yellow", "flower_center_pink"),
        (bush_center,  102,  56, 1.44, "flower_pink",   "flower_center_gold"),
        # Sunlit top-crown blooms
        (bush_center,  -25,  72, 1.48, "flower_white",  "flower_center_gold"),
        (bush_center,  155,  66, 1.44, "flower_yellow", "flower_center_pink"),
        (bush_center,   45,  62, 1.44, "flower_white",  "flower_center_gold"),
    ]

    for idx, (tc, az_deg, el_deg, fscale, pmat, cmat) in enumerate(bush_flowers):
        pb.place_flower_on_bvh(
            bush_bvh,
            target_center=tc,
            az_deg=az_deg,
            el_deg=el_deg,
            ray_dist=2.2,
            scale=fscale,
            petal_mat=pmat,
            center_mat=cmat,
            seed=900 + idx,
        )

    # ---- 3. 6 Cute Tiny Mossy Pebbles Nestled Tightly Into Base Skirt Rim ---
    # 6 * 80 = 480 tris; solidly overlapping the emerald base skirt (0 floating!)
    base_pebbles = [
        ((-0.40, -0.28, 0.072), 0.092, (1.28, 0.96, 0.66),  22, "pebble_moss",  951),
        (( 0.21, -0.32, 0.072), 0.090, (1.24, 0.96, 0.66), -24, "pebble_stone", 952),
        (( 0.45, -0.02, 0.070), 0.086, (1.22, 0.96, 0.64),  40, "pebble_moss",  953),
        (( 0.30,  0.30, 0.072), 0.088, (1.25, 0.96, 0.66), -38, "pebble_stone", 954),
        ((-0.11,  0.34, 0.070), 0.086, (1.24, 0.96, 0.64),  18, "pebble_moss",  955),
        ((-0.43,  0.14, 0.068), 0.084, (1.20, 0.94, 0.64), -16, "pebble_stone", 956),
    ]
    for loc, rad, sc, rz, mkey, sd in base_pebbles:
        pb.add_pebble(rad, scale=sc, loc=loc, rot=(0.0, 0.0, math.radians(rz)), subdiv=2, seed=sd, mat=mkey)

    # Exact target: 4.5 W x 4.0 D x 2.8 H studs = 1.26 x 1.12 x 0.78 m
    return pb.finalize(ground_to_zero=True, target_dims=(1.26, 1.12, 0.78), center_xy=True)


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

    # 2. Bake Maps (OPTIX GPU, fall back to CPU only on OOM/failure)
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

    # 3. Assign single baked PBR material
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

    w = bpy.data.worlds.new("PreviewWorld")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = srgb_to_linear((0.72, 0.80, 0.88))
    bg.inputs["Strength"].default_value = 0.85


def add_studio_lights():
    lights = []
    # Warm sun key light from front-left-top
    ld1 = bpy.data.lights.new("KeySun", type="SUN")
    ld1.energy = 3.1
    ld1.color = (1.0, 0.96, 0.89)
    ld1.angle = math.radians(6.0)
    lo1 = bpy.data.objects.new("KeySun", ld1)
    lo1.rotation_euler = (math.radians(46), math.radians(10), math.radians(-32))
    bpy.context.collection.objects.link(lo1)
    lights.append(lo1)

    # Soft cool fill from right
    ld2 = bpy.data.lights.new("FillArea", type="AREA")
    ld2.energy = 150.0
    ld2.size = 6.0
    ld2.color = (0.86, 0.93, 1.0)
    lo2 = bpy.data.objects.new("FillArea", ld2)
    lo2.location = (5.5, -5.0, 3.8)
    lo2.rotation_euler = (math.radians(62), 0, math.radians(45))
    bpy.context.collection.objects.link(lo2)
    lights.append(lo2)

    # Warm rim from behind
    ld3 = bpy.data.lights.new("RimArea", type="AREA")
    ld3.energy = 110.0
    ld3.size = 5.0
    ld3.color = (1.0, 0.93, 0.84)
    lo3 = bpy.data.objects.new("RimArea", ld3)
    lo3.location = (-3.5, 6.0, 4.5)
    lo3.rotation_euler = (math.radians(56), 0, math.radians(150))
    bpy.context.collection.objects.link(lo3)
    lights.append(lo3)
    return lights


def render_turntable_view(obs, out_path, az_deg=-26.0, el_deg=18.0, pad=1.28, width=1280, height=720, ground_plane=True):
    sc = bpy.context.scene
    setup_cycles_preview(sc, width=width, height=height, samples=32)
    lights = add_studio_lights()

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
    radius = max(size.length * 0.5, 0.35)

    g_ob = None
    if ground_plane:
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, cap_tris=True, segments=48, radius=max(10.0, radius * 4.5))
        me = bpy.data.meshes.new("_PreviewGround")
        bm.to_mesh(me)
        bm.free()
        gmat = bpy.data.materials.new("_PreviewGroundMat")
        gmat.use_nodes = True
        gbsdf = gmat.node_tree.nodes.get("Principled BSDF")
        # Soft sunlit valley grass-neutral studio floor so pastel sakura & green bush pop cleanly
        gbsdf.inputs["Base Color"].default_value = srgb_to_linear((0.66, 0.74, 0.65))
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

    for obj in lights + [cam_ob] + ([g_ob] if g_ob else []):
        bpy.data.objects.remove(obj, do_unlink=True)


# =============================================================================
# CLI ENTRYPOINT
# =============================================================================
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--assets", nargs="+", default=["sakura", "bush"], choices=["sakura", "bush"])
    p.add_argument("--res", type=int, default=1024)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--preview-prefix", default="sakura_bush")
    p.add_argument("--skip-previews", action="store_true")
    args = p.parse_args(argv)

    os.makedirs(KIT_DIR, exist_ok=True)
    os.makedirs(BRAIN_DIR, exist_ok=True)
    clear_scene()
    mats = create_material_library()

    built_obs = []
    report = {}

    if "sakura" in args.assets:
        ob = build_stylized_sakura_tree(mats)
        report[ob.name] = run_asset_pipeline(ob, res=args.res, margin_px=8, samples=args.samples)
        built_obs.append(ob)

    if "bush" in args.assets:
        ob = build_stylized_flower_bush(mats)
        report[ob.name] = run_asset_pipeline(ob, res=args.res, margin_px=8, samples=args.samples)
        built_obs.append(ob)

    # Save clean .blend file (all assets at world origin Z=0)
    blend_path = os.path.join(KIT_DIR, "SakuraAndBush.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    # Render clean studio previews (lineup front/back + individual hero closeups)
    if not args.skip_previews:
        saved_locs = {o.name: o.location.copy() for o in built_obs}
        previews = []
        if len(built_obs) == 2:
            # Place FlowerBush comfortably beside SakuraTree for scale comparison
            sakura_ob, bush_ob = built_obs[0], built_obs[1]
            sakura_ob.location = (-0.85, 0.0, 0.0)
            bush_ob.location = (1.95, -0.55, 0.0)
            bpy.context.view_layer.update()

            lineup_front = os.path.join(BRAIN_DIR, f"{args.preview_prefix}_lineup_front.png")
            lineup_back = os.path.join(BRAIN_DIR, f"{args.preview_prefix}_lineup_back.png")
            render_turntable_view(built_obs, lineup_front, az_deg=-22.0, el_deg=15.0, pad=1.18, width=1400, height=820)
            render_turntable_view(built_obs, lineup_back, az_deg=155.0, el_deg=18.0, pad=1.18, width=1400, height=820)
            previews.extend([lineup_front, lineup_back])

        for ob in built_obs:
            ob.location = saved_locs[ob.name]
        bpy.context.view_layer.update()

        for ob in built_obs:
            for other in built_obs:
                other.hide_render = (other != ob)
            if ob.name == "SM_StylizedSakuraTree":
                out_f = os.path.join(BRAIN_DIR, f"{args.preview_prefix}_SM_StylizedSakuraTree_front.png")
                out_b = os.path.join(BRAIN_DIR, f"{args.preview_prefix}_SM_StylizedSakuraTree_back.png")
                render_turntable_view([ob], out_f, az_deg=-25.0, el_deg=14.0, pad=1.22, width=1024, height=960)
                render_turntable_view([ob], out_b, az_deg=148.0, el_deg=18.0, pad=1.22, width=1024, height=960)
                previews.extend([out_f, out_b])
            else:
                out_f = os.path.join(BRAIN_DIR, f"{args.preview_prefix}_SM_StylizedFlowerBush_front.png")
                out_b = os.path.join(BRAIN_DIR, f"{args.preview_prefix}_SM_StylizedFlowerBush_back.png")
                render_turntable_view([ob], out_f, az_deg=-28.0, el_deg=24.0, pad=1.24, width=1024, height=820)
                render_turntable_view([ob], out_b, az_deg=152.0, el_deg=24.0, pad=1.24, width=1024, height=820)
                previews.extend([out_f, out_b])

        for ob in built_obs:
            ob.hide_render = False
        report["previews"] = previews

    rep_path = os.path.join(KIT_DIR, "build_report.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("=== SAKURA & BUSH BUILD REPORT ===")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
