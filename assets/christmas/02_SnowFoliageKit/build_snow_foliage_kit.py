"""Christmas Season Kit 2: 02_SnowFoliageKit
5 distinct stylized winter foliage & Christmas tree meshes for Happy Pig Farm:
  1. SM_SnowPineTree_Tall      (~10.5 x 10.5 x 19.0 studs, <= 7,500 tris)
  2. SM_SnowPineTree_Round     (~12.0 x 12.0 x 14.0 studs, <= 8,500 tris)
  3. SM_ChristmasTree_Ornament (~13.0 x 13.0 x 17.5 studs, <= 11,500 tris)
  4. SM_WinterBerryBush        (~4.8  x  4.4 x  3.0 studs, <= 4,500 tris)
  5. SM_WinterReeds            (~4.2  x  3.8 x  4.5 studs, <= 2,500 tris)

Headless Blender 5.3 parametric generator + full blender-skills pipeline:
  uv_pack.run (1024px, margin 8px) -> bake_maps.run (OPTIX GPU, 32 samples, CPU fallback)
  -> single baked PBR material -> qa_check.run (profile="roblox")
  -> export_asset.run (preset="roblox_gltf") -> Cycles studio preview renders.

Scale convention: 1 Roblox stud = 0.28 Blender meters (1 m = 3.5714286 studs).
Orientation: Front faces -Y in Blender (= -Z in Roblox). Base rests cleanly at Z = 0.0.
"""
import argparse
import json
import math
import os
import random
import shutil
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

# ---- Paths & blender-skills imports -----------------------------------------
KIT_DIR = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\assets\christmas\02_SnowFoliageKit"
SKILLS_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\tools\blender-skills\skills"
BRAIN_DIR = r"C:\Users\mketc\.gemini\antigravity\brain\3f9602e8-6911-4f62-a0e3-f947888f5b33"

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


# ---- Scene & Shader Utilities -----------------------------------------------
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
    noise_scale=8.0,
    noise_mix=0.14,
    ao_strength=0.26,
    ao_dist=0.35,
    top_shade_strength=0.18,
    bump_strength=0.05,
    bump_scale=20.0,
    bark_grain=False,
    z_grad_range=None,
    z_grad_top_srgb=None,
):
    """Create a cohesive, vibrant stylized PBR material that bakes cleanly in Cycles."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    c1 = srgb_to_linear(color_srgb)
    c2 = srgb_to_linear(color2_srgb) if color2_srgb else (
        c1[0] * 0.86, c1[1] * 0.85, c1[2] * 0.84, 1.0
    )

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    if bark_grain:
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (4.5, 4.5, 0.90)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 5.0
        tex.inputs["Roughness"].default_value = 0.58
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    else:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 3.5
        tex.inputs["Roughness"].default_value = 0.52
        nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])

    # Painterly color variation
    mix_var = nt.nodes.new("ShaderNodeMix")
    mix_var.data_type = "RGBA"
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.28
    mr.inputs["From Max"].default_value = 0.72
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = min(1.0, noise_mix * 4.0)
    nt.links.new(tex.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix_var.inputs["Factor"])
    mix_var.inputs[6].default_value = c1
    mix_var.inputs[7].default_value = c2
    cur_col = mix_var.outputs[2]

    # Optional vertical Z height gradient
    if z_grad_range is not None and z_grad_top_srgb is not None:
        sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep_z.inputs["Vector"])
        mrz = nt.nodes.new("ShaderNodeMapRange")
        mrz.clamp = True
        mrz.inputs["From Min"].default_value = z_grad_range[0]
        mrz.inputs["From Max"].default_value = z_grad_range[1]
        mrz.inputs["To Min"].default_value = 0.0
        mrz.inputs["To Max"].default_value = 1.0
        nt.links.new(sep_z.outputs["Z"], mrz.inputs["Value"])
        mix_z = nt.nodes.new("ShaderNodeMix")
        mix_z.data_type = "RGBA"
        nt.links.new(mrz.outputs["Result"], mix_z.inputs["Factor"])
        nt.links.new(cur_col, mix_z.inputs[6])
        mix_z.inputs[7].default_value = srgb_to_linear(z_grad_top_srgb)
        cur_col = mix_z.outputs[2]

    # Soft directional top-vs-underside shading baked into BaseColor (uses Normal.Z)
    if top_shade_strength > 0.0:
        sepn = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sepn.inputs["Vector"])

        # Underside cool/warm shadow tint
        mr_bot = nt.nodes.new("ShaderNodeMapRange")
        mr_bot.clamp = True
        mr_bot.inputs["From Min"].default_value = -0.85
        mr_bot.inputs["From Max"].default_value = 0.20
        mr_bot.inputs["To Min"].default_value = top_shade_strength
        mr_bot.inputs["To Max"].default_value = 0.0
        nt.links.new(sepn.outputs["Z"], mr_bot.inputs["Value"])

        if shadow_tint_srgb:
            s_col = srgb_to_linear(shadow_tint_srgb)
        else:
            s_col = (c1[0] * 0.56, c1[1] * 0.58, c1[2] * 0.64, 1.0)

        mix_bot = nt.nodes.new("ShaderNodeMix")
        mix_bot.data_type = "RGBA"
        nt.links.new(mr_bot.outputs["Result"], mix_bot.inputs["Factor"])
        nt.links.new(cur_col, mix_bot.inputs[6])
        mix_bot.inputs[7].default_value = s_col
        cur_col = mix_bot.outputs[2]

        # Sunlit top highlight tint
        if top_tint_srgb is not None:
            mr_top = nt.nodes.new("ShaderNodeMapRange")
            mr_top.clamp = True
            mr_top.inputs["From Min"].default_value = 0.22
            mr_top.inputs["From Max"].default_value = 0.92
            mr_top.inputs["To Min"].default_value = 0.0
            mr_top.inputs["To Max"].default_value = top_shade_strength * 0.95
            nt.links.new(sepn.outputs["Z"], mr_top.inputs["Value"])

            mix_top = nt.nodes.new("ShaderNodeMix")
            mix_top.data_type = "RGBA"
            nt.links.new(mr_top.outputs["Result"], mix_top.inputs["Factor"])
            nt.links.new(cur_col, mix_top.inputs[6])
            mix_top.inputs[7].default_value = srgb_to_linear(top_tint_srgb)
            cur_col = mix_top.outputs[2]

    # Stylized crevice AO baked cleanly with tinted shadow (never muddy grey!)
    if ao_strength > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 12
        ao.inputs["Distance"].default_value = ao_dist
        if shadow_tint_srgb:
            dark_col = srgb_to_linear(shadow_tint_srgb)
        else:
            dark_col = (c1[0] * 0.48, c1[1] * 0.52, c1[2] * 0.60, 1.0)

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
        nt.links.new(cur_col, mix_ao.inputs[6])
        mix_ao.inputs[7].default_value = dark_col
        cur_col = mix_ao.outputs[2]

    nt.links.new(cur_col, bsdf.inputs["Base Color"])

    # Soft roughness breakup
    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["From Min"].default_value = 0.25
    mr_r.inputs["From Max"].default_value = 0.75
    mr_r.inputs["To Min"].default_value = max(0.06, roughness - 0.05)
    mr_r.inputs["To Max"].default_value = min(0.96, roughness + 0.05)
    nt.links.new(tex.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic

    if bump_strength > 0.0:
        if bark_grain:
            mpb = nt.nodes.new("ShaderNodeMapping")
            mpb.inputs["Scale"].default_value = (5.0, 5.0, 0.9)
            nt.links.new(tc.outputs["Object"], mpb.inputs["Vector"])
            btex = nt.nodes.new("ShaderNodeTexNoise")
            btex.inputs["Scale"].default_value = bump_scale
            btex.inputs["Detail"].default_value = 4.0
            nt.links.new(mpb.outputs["Vector"], btex.inputs["Vector"])
        else:
            btex = nt.nodes.new("ShaderNodeTexNoise")
            btex.inputs["Scale"].default_value = bump_scale
            btex.inputs["Detail"].default_value = 3.0
            nt.links.new(tc.outputs["Object"], btex.inputs["Vector"])
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump_strength
        bmp.inputs["Distance"].default_value = 0.010
        nt.links.new(btex.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def create_material_library():
    """Cohesive, cheerful Christmas & winter wonderland stylized palette for Happy Pig Farm."""
    return {
        # --- Warm Cozy Bark ---
        "pine_bark": make_stylized_mat(
            "Mat_WinterPineBark",
            (0.49, 0.29, 0.17),
            (0.37, 0.20, 0.11),
            shadow_tint_srgb=(0.24, 0.13, 0.08),
            top_tint_srgb=(0.64, 0.42, 0.26),
            roughness=0.78,
            noise_scale=7.5,
            noise_mix=0.18,
            ao_strength=0.34,
            ao_dist=0.45,
            top_shade_strength=0.16,
            bump_strength=0.15,
            bump_scale=16.0,
            bark_grain=True,
        ),
        "cedar_bark": make_stylized_mat(
            "Mat_WinterCedarBark",
            (0.54, 0.32, 0.19),
            (0.42, 0.23, 0.13),
            shadow_tint_srgb=(0.27, 0.14, 0.09),
            top_tint_srgb=(0.68, 0.45, 0.29),
            roughness=0.76,
            noise_scale=7.0,
            noise_mix=0.18,
            ao_strength=0.34,
            ao_dist=0.45,
            top_shade_strength=0.16,
            bump_strength=0.15,
            bump_scale=16.0,
            bark_grain=True,
        ),

        # --- Crisp Creamy-White Snow with Soft Glacial Cool-Blue Shadows (never muddy grey!) ---
        "snow_blanket": make_stylized_mat(
            "Mat_SnowBlanket",
            (0.96, 0.98, 1.00),
            (0.90, 0.95, 0.99),
            shadow_tint_srgb=(0.56, 0.74, 0.94),
            top_tint_srgb=(1.00, 1.00, 1.00),
            roughness=0.56,
            noise_scale=5.5,
            noise_mix=0.10,
            ao_strength=0.26,
            ao_dist=0.38,
            top_shade_strength=0.32,
            bump_strength=0.04,
            bump_scale=18.0,
        ),
        "snow_puff": make_stylized_mat(
            "Mat_SnowPuff",
            (0.97, 0.99, 1.00),
            (0.91, 0.96, 1.00),
            shadow_tint_srgb=(0.58, 0.77, 0.96),
            top_tint_srgb=(1.00, 1.00, 1.00),
            roughness=0.54,
            noise_scale=6.0,
            noise_mix=0.10,
            ao_strength=0.25,
            ao_dist=0.34,
            top_shade_strength=0.30,
            bump_strength=0.035,
            bump_scale=18.0,
        ),
        "snow_dust": make_stylized_mat(
            "Mat_SnowDust",
            (0.96, 0.98, 1.00),
            (0.89, 0.94, 0.99),
            shadow_tint_srgb=(0.60, 0.77, 0.94),
            top_tint_srgb=(1.00, 1.00, 1.00),
            roughness=0.58,
            noise_scale=8.0,
            noise_mix=0.12,
            ao_strength=0.22,
            ao_dist=0.26,
            top_shade_strength=0.26,
            bump_strength=0.04,
            bump_scale=22.0,
        ),

        # --- Tall Alpine Spruce Blue-Green Needles ---
        "alpine_spruce_bot": make_stylized_mat(
            "Mat_AlpineSpruceBot",
            (0.08, 0.37, 0.32),
            (0.05, 0.29, 0.26),
            shadow_tint_srgb=(0.03, 0.18, 0.20),
            top_tint_srgb=(0.18, 0.56, 0.46),
            roughness=0.66,
            noise_scale=6.0,
            noise_mix=0.14,
            ao_strength=0.34,
            ao_dist=0.48,
            top_shade_strength=0.26,
            bump_strength=0.06,
            bump_scale=18.0,
            z_grad_range=(0.8, 2.5),
            z_grad_top_srgb=(0.12, 0.47, 0.39),
        ),
        "alpine_spruce_mid": make_stylized_mat(
            "Mat_AlpineSpruceMid",
            (0.11, 0.46, 0.38),
            (0.07, 0.36, 0.31),
            shadow_tint_srgb=(0.04, 0.22, 0.23),
            top_tint_srgb=(0.24, 0.65, 0.53),
            roughness=0.64,
            noise_scale=6.5,
            noise_mix=0.14,
            ao_strength=0.32,
            ao_dist=0.45,
            top_shade_strength=0.28,
            bump_strength=0.06,
            bump_scale=18.0,
            z_grad_range=(2.0, 4.4),
            z_grad_top_srgb=(0.16, 0.55, 0.45),
        ),
        "alpine_spruce_top": make_stylized_mat(
            "Mat_AlpineSpruceTop",
            (0.15, 0.54, 0.44),
            (0.10, 0.43, 0.36),
            shadow_tint_srgb=(0.06, 0.26, 0.26),
            top_tint_srgb=(0.30, 0.72, 0.59),
            roughness=0.62,
            noise_scale=7.0,
            noise_mix=0.14,
            ao_strength=0.28,
            ao_dist=0.40,
            top_shade_strength=0.28,
            bump_strength=0.05,
            bump_scale=18.0,
        ),

        # --- Round Cozy Winter Fir/Cedar Frosty Mint-Pine ---
        "cedar_mint_deep": make_stylized_mat(
            "Mat_CedarMintDeep",
            (0.10, 0.43, 0.38),
            (0.07, 0.35, 0.32),
            shadow_tint_srgb=(0.05, 0.23, 0.26),
            top_tint_srgb=(0.32, 0.69, 0.60),
            roughness=0.66,
            noise_scale=5.5,
            noise_mix=0.14,
            ao_strength=0.32,
            ao_dist=0.48,
            top_shade_strength=0.28,
            bump_strength=0.05,
            bump_scale=16.0,
        ),
        "cedar_mint_mid": make_stylized_mat(
            "Mat_CedarMintMid",
            (0.16, 0.54, 0.47),
            (0.11, 0.44, 0.39),
            shadow_tint_srgb=(0.07, 0.29, 0.31),
            top_tint_srgb=(0.44, 0.78, 0.69),
            roughness=0.64,
            noise_scale=6.0,
            noise_mix=0.14,
            ao_strength=0.30,
            ao_dist=0.44,
            top_shade_strength=0.28,
            bump_strength=0.05,
            bump_scale=16.0,
        ),
        "cedar_mint_top": make_stylized_mat(
            "Mat_CedarMintTop",
            (0.24, 0.63, 0.55),
            (0.17, 0.53, 0.46),
            shadow_tint_srgb=(0.10, 0.35, 0.36),
            top_tint_srgb=(0.56, 0.86, 0.78),
            roughness=0.62,
            noise_scale=6.0,
            noise_mix=0.13,
            ao_strength=0.26,
            ao_dist=0.40,
            top_shade_strength=0.28,
            bump_strength=0.04,
            bump_scale=16.0,
        ),

        # --- Hero Christmas Tree Lush Festive Emerald Spruce ---
        "xmas_spruce_bot": make_stylized_mat(
            "Mat_XmasSpruceBot",
            (0.06, 0.39, 0.22),
            (0.04, 0.30, 0.17),
            shadow_tint_srgb=(0.02, 0.18, 0.12),
            top_tint_srgb=(0.15, 0.57, 0.31),
            roughness=0.64,
            noise_scale=6.0,
            noise_mix=0.15,
            ao_strength=0.34,
            ao_dist=0.50,
            top_shade_strength=0.28,
            bump_strength=0.06,
            bump_scale=18.0,
        ),
        "xmas_spruce_mid": make_stylized_mat(
            "Mat_XmasSpruceMid",
            (0.09, 0.48, 0.26),
            (0.06, 0.38, 0.20),
            shadow_tint_srgb=(0.03, 0.23, 0.14),
            top_tint_srgb=(0.21, 0.68, 0.36),
            roughness=0.62,
            noise_scale=6.5,
            noise_mix=0.14,
            ao_strength=0.32,
            ao_dist=0.46,
            top_shade_strength=0.30,
            bump_strength=0.06,
            bump_scale=18.0,
        ),
        "xmas_spruce_top": make_stylized_mat(
            "Mat_XmasSpruceTop",
            (0.13, 0.56, 0.30),
            (0.09, 0.45, 0.24),
            shadow_tint_srgb=(0.05, 0.28, 0.16),
            top_tint_srgb=(0.28, 0.76, 0.42),
            roughness=0.60,
            noise_scale=7.0,
            noise_mix=0.14,
            ao_strength=0.28,
            ao_dist=0.40,
            top_shade_strength=0.30,
            bump_strength=0.05,
            bump_scale=18.0,
        ),

        # --- Christmas Ornaments, Garland, Bulbs & Star ---
        "ornament_ruby": make_stylized_mat(
            "Mat_OrnamentRuby",
            (0.92, 0.08, 0.13),
            (0.76, 0.05, 0.09),
            shadow_tint_srgb=(0.45, 0.02, 0.06),
            top_tint_srgb=(1.00, 0.34, 0.30),
            roughness=0.14,
            metallic=0.24,
            noise_scale=16.0,
            noise_mix=0.06,
            ao_strength=0.16,
            ao_dist=0.14,
            top_shade_strength=0.18,
            bump_strength=0.0,
        ),
        "ornament_gold": make_stylized_mat(
            "Mat_OrnamentGold",
            (0.98, 0.77, 0.21),
            (0.88, 0.64, 0.12),
            shadow_tint_srgb=(0.62, 0.38, 0.05),
            top_tint_srgb=(1.00, 0.93, 0.54),
            roughness=0.20,
            metallic=0.82,
            noise_scale=16.0,
            noise_mix=0.06,
            ao_strength=0.16,
            ao_dist=0.14,
            top_shade_strength=0.16,
            bump_strength=0.0,
        ),
        "garland_gold": make_stylized_mat(
            "Mat_GarlandGold",
            (0.96, 0.74, 0.18),
            (0.86, 0.60, 0.11),
            shadow_tint_srgb=(0.58, 0.35, 0.04),
            top_tint_srgb=(1.00, 0.90, 0.48),
            roughness=0.26,
            metallic=0.72,
            noise_scale=20.0,
            noise_mix=0.08,
            ao_strength=0.18,
            ao_dist=0.14,
            top_shade_strength=0.16,
            bump_strength=0.04,
            bump_scale=30.0,
        ),
        "bulb_warm": make_stylized_mat(
            "Mat_BulbWarm",
            (1.00, 0.94, 0.60),
            (1.00, 0.86, 0.40),
            shadow_tint_srgb=(0.94, 0.70, 0.20),
            top_tint_srgb=(1.00, 0.99, 0.86),
            roughness=0.16,
            metallic=0.0,
            noise_scale=18.0,
            noise_mix=0.05,
            ao_strength=0.05,
            ao_dist=0.08,
            top_shade_strength=0.10,
            bump_strength=0.0,
        ),
        "star_gold": make_stylized_mat(
            "Mat_StarGold",
            (1.00, 0.83, 0.22),
            (0.92, 0.68, 0.12),
            shadow_tint_srgb=(0.68, 0.42, 0.05),
            top_tint_srgb=(1.00, 0.96, 0.64),
            roughness=0.18,
            metallic=0.86,
            noise_scale=14.0,
            noise_mix=0.06,
            ao_strength=0.14,
            ao_dist=0.16,
            top_shade_strength=0.18,
            bump_strength=0.0,
        ),

        # --- Pinecone Accent ---
        "pinecone": make_stylized_mat(
            "Mat_WinterPinecone",
            (0.72, 0.44, 0.18),
            (0.48, 0.26, 0.10),
            shadow_tint_srgb=(0.30, 0.15, 0.06),
            top_tint_srgb=(0.92, 0.66, 0.34),
            roughness=0.52,
            noise_scale=16.0,
            noise_mix=0.18,
            ao_strength=0.26,
            ao_dist=0.18,
            top_shade_strength=0.22,
            bump_strength=0.10,
            bump_scale=28.0,
        ),

        # --- Winter Berry Bush Holly Evergreen & Glossy Red Berries ---
        "holly_dark": make_stylized_mat(
            "Mat_HollyDark",
            (0.06, 0.33, 0.21),
            (0.04, 0.25, 0.16),
            shadow_tint_srgb=(0.02, 0.14, 0.11),
            top_tint_srgb=(0.14, 0.48, 0.30),
            roughness=0.64,
            noise_scale=8.5,
            noise_mix=0.14,
            ao_strength=0.32,
            ao_dist=0.26,
            top_shade_strength=0.24,
            bump_strength=0.05,
            bump_scale=20.0,
        ),
        "holly_mid": make_stylized_mat(
            "Mat_HollyMid",
            (0.09, 0.42, 0.26),
            (0.06, 0.33, 0.20),
            shadow_tint_srgb=(0.03, 0.19, 0.14),
            top_tint_srgb=(0.19, 0.58, 0.35),
            roughness=0.62,
            noise_scale=8.0,
            noise_mix=0.14,
            ao_strength=0.28,
            ao_dist=0.24,
            top_shade_strength=0.24,
            bump_strength=0.05,
            bump_scale=20.0,
        ),
        "holly_berry": make_stylized_mat(
            "Mat_HollyBerry",
            (0.95, 0.08, 0.12),
            (0.80, 0.05, 0.08),
            shadow_tint_srgb=(0.48, 0.02, 0.05),
            top_tint_srgb=(1.00, 0.36, 0.28),
            roughness=0.15,
            metallic=0.0,
            noise_scale=18.0,
            noise_mix=0.06,
            ao_strength=0.18,
            ao_dist=0.10,
            top_shade_strength=0.16,
            bump_strength=0.0,
        ),

        # --- Winter Reeds: Frosty-Blue Blades, Stalks, Brown Cattails & Frost Pebbles ---
        "reed_blade": make_stylized_mat(
            "Mat_ReedBladeFrosty",
            (0.24, 0.49, 0.60),
            (0.18, 0.41, 0.53),
            shadow_tint_srgb=(0.12, 0.27, 0.38),
            top_tint_srgb=(0.76, 0.90, 0.98),
            roughness=0.58,
            noise_scale=8.0,
            noise_mix=0.12,
            ao_strength=0.22,
            ao_dist=0.20,
            top_shade_strength=0.22,
            bump_strength=0.03,
            bump_scale=20.0,
            z_grad_range=(0.10, 0.98),
            z_grad_top_srgb=(0.78, 0.92, 0.99),
        ),
        "reed_blade_ice": make_stylized_mat(
            "Mat_ReedBladeIce",
            (0.34, 0.60, 0.72),
            (0.26, 0.51, 0.64),
            shadow_tint_srgb=(0.16, 0.34, 0.46),
            top_tint_srgb=(0.86, 0.95, 1.00),
            roughness=0.56,
            noise_scale=8.5,
            noise_mix=0.12,
            ao_strength=0.20,
            ao_dist=0.20,
            top_shade_strength=0.22,
            bump_strength=0.03,
            bump_scale=20.0,
            z_grad_range=(0.12, 1.02),
            z_grad_top_srgb=(0.88, 0.96, 1.00),
        ),
        "reed_stalk": make_stylized_mat(
            "Mat_ReedStalk",
            (0.46, 0.46, 0.34),
            (0.36, 0.36, 0.26),
            shadow_tint_srgb=(0.24, 0.25, 0.19),
            top_tint_srgb=(0.64, 0.66, 0.54),
            roughness=0.72,
            noise_scale=12.0,
            noise_mix=0.14,
            ao_strength=0.24,
            ao_dist=0.18,
            top_shade_strength=0.16,
            bump_strength=0.04,
            bump_scale=22.0,
        ),
        "cattail_brown": make_stylized_mat(
            "Mat_CattailBrown",
            (0.45, 0.23, 0.13),
            (0.34, 0.16, 0.09),
            shadow_tint_srgb=(0.21, 0.09, 0.05),
            top_tint_srgb=(0.62, 0.36, 0.22),
            roughness=0.84,
            noise_scale=18.0,
            noise_mix=0.16,
            ao_strength=0.26,
            ao_dist=0.14,
            top_shade_strength=0.18,
            bump_strength=0.10,
            bump_scale=32.0,
        ),
        "frost_pebble": make_stylized_mat(
            "Mat_FrostPebble",
            (0.62, 0.70, 0.78),
            (0.50, 0.59, 0.68),
            shadow_tint_srgb=(0.34, 0.44, 0.55),
            top_tint_srgb=(0.86, 0.92, 0.97),
            roughness=0.76,
            noise_scale=14.0,
            noise_mix=0.14,
            ao_strength=0.26,
            ao_dist=0.16,
            top_shade_strength=0.24,
            bump_strength=0.08,
            bump_scale=26.0,
        ),
    }


# ---- Clean BMesh Primitive & Organic Builders -------------------------------
class PartBuilder:
    """Accumulates watertight, outward-normal, quad/tri sub-meshes with per-part materials."""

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

    def add_lathe(self, profile_rz, segs=12, loc=(0, 0, 0), rot=(0, 0, 0), mat="pine_bark", smooth=True, r_mod_fn=None):
        """Revolve (radius, z) profile around local Z."""
        sub = bmesh.new()
        rings = []
        pts = [(max(r, 0.0), z) for r, z in profile_rz]
        for ri, (r, z) in enumerate(pts):
            if r <= 1e-5:
                rings.append([sub.verts.new((0.0, 0.0, z))])
            else:
                ring = []
                for k in range(segs):
                    ang = math.tau * k / segs
                    rk, zk = r_mod_fn(ang, ri, r, z) if r_mod_fn else (r, z)
                    ring.append(sub.verts.new((rk * math.cos(ang), rk * math.sin(ang), zk)))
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

        if len(rings[0]) > 1:
            avg_z0 = sum(v.co.z for v in rings[0]) / len(rings[0])
            c0 = sub.verts.new((0.0, 0.0, avg_z0))
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([rings[0][k2], rings[0][k], c0])
        if len(rings[-1]) > 1:
            avg_z1 = sum(v.co.z for v in rings[-1]) / len(rings[-1])
            c1 = sub.verts.new((0.0, 0.0, avg_z1))
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([rings[-1][k], rings[-1][k2], c1])

        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=smooth)

    def add_tube(
        self,
        points,
        radii,
        segs=10,
        cap_start=True,
        cap_end=True,
        closed_loop=False,
        flat_start_z=None,
        mat="pine_bark",
        smooth=True,
        flute_amp=0.0,
        flute_lobes=5,
    ):
        """Watertight curved organic tube (trunk, root, stalk, or closed garland loop)."""
        pts = [Vector(p) for p in points]
        n = len(pts)
        assert n == len(radii) and n >= 2
        sub = bmesh.new()
        rings = []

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

            frac = i / max(1, n - 1)
            r_base = radii[i]
            ring = []
            for k in range(segs):
                ang = math.tau * k / segs
                flute = 1.0 + flute_amp * (1.0 - frac) ** 2 * math.cos(flute_lobes * ang)
                p = pts[i] + (u * math.cos(ang) + v * math.sin(ang)) * (r_base * flute)
                if i == 0 and flat_start_z is not None and not closed_loop:
                    p.z = flat_start_z
                ring.append(sub.verts.new(p))
            rings.append(ring)

        end_range = n if closed_loop else n - 1
        for i in range(end_range):
            r0, r1 = rings[i], rings[(i + 1) % n]
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([r0[k], r0[k2], r1[k2], r1[k]])

        if not closed_loop:
            if cap_start:
                if flat_start_z is not None:
                    c0 = sub.verts.new((pts[0].x, pts[0].y, flat_start_z))
                else:
                    t0 = (pts[1] - pts[0]).normalized()
                    c0 = sub.verts.new(pts[0] - t0 * (radii[0] * 0.35))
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

    def add_cloud_puff(
        self,
        radius,
        scale=(1.0, 1.0, 0.80),
        loc=(0, 0, 0),
        rot=(0, 0, 0),
        grid_div=4,
        billow_amp=0.09,
        flat_bottom=0.80,
        seed=0,
        mat="cedar_mint_mid",
        smooth=True,
    ):
        """Smooth quad-sphere (zero pole pinching!) with organic cartoon cloud-billow lobes."""
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=2.0)
        bmesh.ops.subdivide_edges(sub, edges=sub.edges[:], cuts=grid_div - 1, use_grid_fill=True)

        rng = random.Random(seed)
        waves = []
        for _ in range(4):
            d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
            if d.length < 1e-4:
                d = Vector((1, 0, 0))
            d.normalize()
            freq = rng.uniform(2.2, 3.6)
            phase = rng.uniform(0.0, math.tau)
            waves.append((d, freq, phase))

        for v in sub.verts:
            nrm = v.co.normalized()
            disp = 0.0
            for d, freq, phase in waves:
                disp += math.sin(nrm.dot(d) * freq + phase)
            disp /= len(waves)
            r = radius * (1.0 + billow_amp * disp)
            p = nrm * r
            if p.z < 0.0:
                p.z *= flat_bottom
            v.co = Vector((p.x * scale[0], p.y * scale[1], p.z * scale[2]))

        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=smooth)

    def add_snow_pillow_cap(
        self,
        radius,
        scale=(1.0, 1.0, 0.48),
        loc=(0, 0, 0),
        rot=(0, 0, 0),
        grid_div=4,
        lobe_amp=0.11,
        droop_lobes=5,
        droop_amp=0.14,
        seed=0,
        mat="snow_puff",
        smooth=True,
    ):
        """Thick, pillowy scalloped snow-beret cushion resting atop rounded boughs or bushes."""
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=2.0)
        bmesh.ops.subdivide_edges(sub, edges=sub.edges[:], cuts=grid_div - 1, use_grid_fill=True)

        rng = random.Random(seed)
        p1 = rng.uniform(0.0, math.tau)
        p2 = rng.uniform(0.0, math.tau)
        for v in sub.verts:
            nrm = v.co.normalized()
            az = math.atan2(nrm.y, nrm.x)
            eq = max(0.0, 1.0 - abs(nrm.z))  # strongest near equator rim
            scallop = math.cos(droop_lobes * az + p1) * 0.65 + math.cos((droop_lobes - 2) * az + p2) * 0.35
            r = radius * (1.0 + lobe_amp * eq * scallop)
            p = nrm * r
            # Softly droop the scalloped snow rim downward like thick cozy icing!
            p.z -= radius * droop_amp * (eq ** 1.3) * (0.5 + 0.5 * scallop) * 0.45
            # Flatten bottom gently so pillow hugs the bough/bush snugly
            if p.z < 0.0:
                p.z *= 0.55
            v.co = Vector((p.x * scale[0], p.y * scale[1], p.z * scale[2]))

        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=smooth)

    def add_pine_tier_with_snow(
        self,
        z_bot,
        z_top,
        r_max,
        r_top,
        n_lobes,
        lobe_amp,
        lobe_dip,
        phase,
        segs,
        mat_evergreen,
        mat_snow="snow_blanket",
        is_crown_tip=False,
        lean=(0.0, 0.0),
        snow_edge_zf=0.34,
        snow_thick=0.068,
        snow_drip=0.075,
        add_snow=True,
    ):
        """Build a plump scalloped evergreen spruce tier + matching thick puffy snow blanket on top."""
        h = z_top - z_bot

        def lobe_eval(ang):
            c = math.cos(n_lobes * ang + phase)
            lw = 0.56 * c + 0.24 * (c * abs(c)) + 0.12 * math.cos(2.0 * n_lobes * ang + 2.0 * phase)
            asym = 1.0 + 0.022 * math.sin(ang * 2.0 + phase * 1.7) + 0.014 * math.cos(ang * 3.0 - phase)
            return lw, asym

        def eval_tier_surface(rf, zf, lw_wt, dw_wt, ang):
            lw, asym = lobe_eval(ang)
            z0 = z_bot + zf * h
            ox = lean[0] * (zf ** 1.4)
            oy = lean[1] * (zf ** 1.4)
            rk = r_max * rf * asym * (1.0 + lobe_amp * lw_wt * lw)
            zk = z0 - lobe_dip * dw_wt * lw
            return ox, oy, rk, zk, lw

        # --- 1. Evergreen Needle Tier ---
        if is_crown_tip:
            spec = [
                (0.00, 0.08, 0.00, 0.00),
                (0.46, 0.05, 0.25, 0.25),
                (0.86, 0.01, 0.85, 0.85),
                (1.00, 0.11, 1.00, 1.00),
                (0.94, 0.24, 0.88, 0.62),
                (0.79, 0.44, 0.66, 0.28),
                (0.58, 0.65, 0.40, 0.08),
                (0.40, 0.81, 0.16, 0.00),
                (0.24, 0.92, 0.04, 0.00),
                (0.11, 0.98, 0.00, 0.00),
                (0.00, 1.00, 0.00, 0.00),
            ]
        else:
            spec = [
                (0.00, 0.12, 0.00, 0.00),
                (0.48, 0.07, 0.25, 0.25),
                (0.88, 0.01, 0.85, 0.85),
                (1.00, 0.11, 1.00, 1.00),
                (0.94, 0.25, 0.88, 0.58),
                (0.79, 0.46, 0.65, 0.24),
                (0.61, 0.67, 0.40, 0.08),
                (0.43, 0.85, 0.16, 0.00),
                (max(0.18, r_top / max(r_max, 1e-4)), 0.97, 0.04, 0.00),
                (0.00, 1.00, 0.00, 0.00),
            ]

        sub = bmesh.new()
        rings = []
        for rf, zf, lw_wt, dw_wt in spec:
            ox = lean[0] * (zf ** 1.4)
            oy = lean[1] * (zf ** 1.4)
            z0 = z_bot + zf * h
            if rf <= 1e-5:
                rings.append([sub.verts.new((ox, oy, z0))])
            else:
                ring = []
                for k in range(segs):
                    ang = math.tau * k / segs
                    ox, oy, rk, zk, _ = eval_tier_surface(rf, zf, lw_wt, dw_wt, ang)
                    ring.append(sub.verts.new((ox + rk * math.cos(ang), oy + rk * math.sin(ang), zk)))
                rings.append(ring)

        for i in range(len(rings) - 1):
            a, b = rings[i], rings[i + 1]
            if len(a) == 1 and len(b) == 1:
                continue
            elif len(a) == 1:
                for k in range(segs):
                    sub.faces.new([a[0], b[(k + 1) % segs], b[k]])
            elif len(b) == 1:
                for k in range(segs):
                    sub.faces.new([a[k], a[(k + 1) % segs], b[0]])
            else:
                for k in range(segs):
                    k2 = (k + 1) % segs
                    sub.faces.new([a[k], a[k2], b[k2], b[k]])

        self._add_subbm(sub, mat_evergreen, None, smooth=True)

        if not add_snow:
            return

        # --- 2. Thick, Scalloped, Puffy Snow Blanket Hugging Upper Tier Slope ---
        # Interpolate tier radius at any zf along the outer slope (from spec rows 3..end)
        slope_pts = [(row[1], row[0], row[2], row[3]) for row in spec[3:]]

        def interp_slope(zf_q):
            zf_q = max(slope_pts[0][0], min(slope_pts[-1][0], zf_q))
            for idx in range(len(slope_pts) - 1):
                z0_, r0_, lw0_, dw0_ = slope_pts[idx]
                z1_, r1_, lw1_, dw1_ = slope_pts[idx + 1]
                if z0_ <= zf_q <= z1_:
                    t = (zf_q - z0_) / max(1e-5, z1_ - z0_)
                    return (
                        r0_ + (r1_ - r0_) * t,
                        lw0_ + (lw1_ - lw0_) * t,
                        dw0_ + (dw1_ - dw0_) * t,
                    )
            return slope_pts[-1][1], slope_pts[-1][2], slope_pts[-1][3]

        # Build a watertight thick pillow shell:
        # Starts tucked cleanly INSIDE the evergreen tier, rolls out into a plump puffy
        # scalloped snow lip at snow_edge_zf, climbs up proud of the needles by snow_thick,
        # and closes seamlessly over the top!
        z_e = snow_edge_zf
        # Each snow ring: (zf_base, dr_thick, dz_off, drip_wt, tuck_in_frac)
        if is_crown_tip:
            snow_rings_spec = [
                (z_e + 0.08, -0.09,  0.00, 0.00, 0.35),   # tucked cleanly inside tier
                (z_e + 0.02, -0.02, -0.025, 0.70, 1.00),  # underside of rolled snow lip
                (z_e,         snow_thick * 0.88, -0.015, 1.00, 1.00),  # plump bottom lip crest
                (z_e + 0.05,  snow_thick * 1.12,  0.020, 0.92, 1.00),  # thickest puffy snow shoulder
                (z_e + 0.18,  snow_thick * 1.02,  0.032, 0.55, 1.00),
                (z_e + 0.34,  snow_thick * 0.95,  0.042, 0.25, 1.00),
                (0.84,        snow_thick * 0.88,  0.050, 0.05, 1.00),
                (0.95,        snow_thick * 0.65,  0.060, 0.00, 1.00),
                (1.00,        0.00,               0.068, 0.00, 0.00),  # cozy rounded snowy apex!
            ]
        else:
            snow_rings_spec = [
                (z_e + 0.10, -0.10,  0.00, 0.00, 0.38),   # tucked cleanly inside tier
                (z_e + 0.02, -0.02, -0.026, 0.72, 1.00),  # underside of rolled snow lip
                (z_e,         snow_thick * 0.86, -0.016, 1.00, 1.00),  # plump bottom lip crest
                (z_e + 0.06,  snow_thick * 1.14,  0.022, 0.92, 1.00),  # thickest puffy snow shoulder
                (z_e + 0.20,  snow_thick * 1.04,  0.036, 0.52, 1.00),
                (z_e + 0.38,  snow_thick * 0.94,  0.044, 0.22, 1.00),
                (0.94,        snow_thick * 0.68,  0.048, 0.00, 1.00),
                (1.00,        0.00,               0.040, 0.00, 0.00),  # closed inside next tier above
            ]

        sub_s = bmesh.new()
        s_rings = []
        # Bottom interior center vertex to close underside watertight
        ox0 = lean[0] * ((z_e + 0.10) ** 1.4)
        oy0 = lean[1] * ((z_e + 0.10) ** 1.4)
        s_rings.append([sub_s.verts.new((ox0, oy0, z_bot + (z_e + 0.10) * h))])

        for zf_b, dr, dz_off, drip_wt, tuck in snow_rings_spec:
            zf_clamped = min(1.0, max(0.12, zf_b))
            ox = lean[0] * (zf_clamped ** 1.4)
            oy = lean[1] * (zf_clamped ** 1.4)
            if tuck <= 1e-5:
                s_rings.append([sub_s.verts.new((ox, oy, z_bot + zf_clamped * h + dz_off))])
            else:
                rf, lw_wt, dw_wt = interp_slope(zf_clamped)
                ring = []
                for k in range(segs):
                    ang = math.tau * k / segs
                    ox_k, oy_k, rk_base, zk_base, lw = eval_tier_surface(rf, zf_clamped, lw_wt, dw_wt, ang)
                    # Extra puffy snow pillow drip along the lobe crests (soft wavy scalloped edge!)
                    drip_wave = 0.65 * lw + 0.35 * math.cos((n_lobes * 0.5) * ang + phase * 1.4)
                    rk = max(0.02, rk_base * tuck + dr * (1.0 + 0.18 * drip_wt * lw))
                    zk = zk_base + dz_off - snow_drip * drip_wt * (0.45 + 0.55 * drip_wave)
                    ring.append(sub_s.verts.new((ox_k + rk * math.cos(ang), oy_k + rk * math.sin(ang), zk)))
                s_rings.append(ring)

        for i in range(len(s_rings) - 1):
            a, b = s_rings[i], s_rings[i + 1]
            if len(a) == 1 and len(b) == 1:
                continue
            elif len(a) == 1:
                for k in range(segs):
                    sub_s.faces.new([a[0], b[(k + 1) % segs], b[k]])
            elif len(b) == 1:
                for k in range(segs):
                    sub_s.faces.new([a[k], a[(k + 1) % segs], b[0]])
            else:
                for k in range(segs):
                    k2 = (k + 1) % segs
                    sub_s.faces.new([a[k], a[k2], b[k2], b[k]])

        self._add_subbm(sub_s, mat_snow, None, smooth=True)

    def add_pinecone(self, loc, rot, scale=1.0, mat="pinecone"):
        """Cute sculpted plump stylized pinecone."""
        profile = [
            (0.000, -0.095 * scale),
            (0.036 * scale, -0.075 * scale),
            (0.058 * scale, -0.038 * scale),
            (0.044 * scale, -0.015 * scale),
            (0.062 * scale,  0.018 * scale),
            (0.046 * scale,  0.046 * scale),
            (0.048 * scale,  0.072 * scale),
            (0.022 * scale,  0.096 * scale),
            (0.000,  0.106 * scale),
        ]
        self.add_lathe(profile, segs=7, loc=loc, rot=rot, mat=mat, smooth=True)

    def add_bauble(self, loc, radius=0.125, mat_body="ornament_ruby", mat_cap="ornament_gold"):
        """Glossy plump Christmas bauble ornament with tiny golden crown cap."""
        sub = bmesh.new()
        bmesh.ops.create_uvsphere(sub, u_segments=10, v_segments=6, radius=radius)
        self._add_subbm(sub, mat_body, Matrix.Translation(loc), smooth=True)

        # Tiny golden crown cap + hanging ring nub on top
        cap_prof = [
            (0.000, radius * 0.78),
            (radius * 0.34, radius * 0.82),
            (radius * 0.32, radius * 1.14),
            (radius * 0.16, radius * 1.24),
            (0.000, radius * 1.28),
        ]
        self.add_lathe(cap_prof, segs=7, loc=loc, mat=mat_cap, smooth=True)

    def add_fairy_bulb(self, loc, radius=0.050, mat="bulb_warm"):
        """Tiny bright warm golden holiday fairy bulb."""
        sub = bmesh.new()
        bmesh.ops.create_uvsphere(sub, u_segments=6, v_segments=4, radius=radius)
        bmesh.ops.scale(sub, vec=(1.0, 1.0, 1.18), verts=sub.verts[:])
        self._add_subbm(sub, mat, Matrix.Translation(loc), smooth=True)

    def add_chunky_star(self, loc, outer_r=0.30, inner_r=0.145, thickness=0.115, mat="star_gold"):
        """Chunky 3D faceted/puffed golden 5-pointed Christmas tree star topper + mount collar."""
        # Sturdy golden base stem/collar socketed firmly into spruce tip (0 floating!)
        stem_prof = [
            (0.000, -outer_r * 1.05),
            (0.055, -outer_r * 1.02),
            (0.068, -outer_r * 0.72),
            (0.052, -outer_r * 0.42),
            (0.000, -outer_r * 0.34),
        ]
        self.add_lathe(stem_prof, segs=8, loc=loc, mat=mat, smooth=True)

        # 5-pointed star in X-Z plane (front faces -Y!), thick beveled puff along +/-Y
        sub = bmesh.new()
        v_front = sub.verts.new((0.0, -thickness, 0.0))
        v_back = sub.verts.new((0.0, thickness, 0.0))

        # Mid beveled ring (gives chunky adorable stylized star facets instead of razor-thin edges!)
        rim_f = []
        rim_b = []
        n_pts = 10
        for i in range(n_pts):
            # Top point strictly straight up (+Z) at i=0
            ang = math.pi * 0.5 + math.tau * i / n_pts
            r = outer_r if i % 2 == 0 else inner_r
            x = r * math.cos(ang)
            z = r * math.sin(ang)
            y_rim = thickness * (0.22 if i % 2 == 0 else 0.42)
            rim_f.append(sub.verts.new((x, -y_rim, z)))
            rim_b.append(sub.verts.new((x, y_rim, z)))

        for i in range(n_pts):
            i2 = (i + 1) % n_pts
            # Front fan (facing -Y)
            sub.faces.new([v_front, rim_f[i], rim_f[i2]])
            # Back fan (facing +Y)
            sub.faces.new([v_back, rim_b[i2], rim_b[i]])
            # Thick beveled outer edge quad
            sub.faces.new([rim_f[i], rim_b[i], rim_b[i2], rim_f[i2]])

        self._add_subbm(sub, mat, Matrix.Translation(loc), smooth=False)

    def add_pebble(self, radius, scale=(1.22, 0.96, 0.58), loc=(0, 0, 0), rot=(0, 0, 0), subdiv=2, seed=0, mat="frost_pebble"):
        """Smooth rounded stylized pebble with gently flattened base."""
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
                v.co.z *= 0.62
        bmesh.ops.scale(sub, vec=scale, verts=sub.verts[:])
        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=True)

    def add_grass_blade(self, base_loc, az_deg, height, lean_dist, width=0.052, thick=0.022, segs_len=6, mat="reed_blade"):
        """Watertight curved 4-sided diamond/lenticular stylized reed grass blade (chunky, outward normals)."""
        az = math.radians(az_deg)
        dir_xy = Vector((math.cos(az), math.sin(az), 0.0))
        side_xy = Vector((-math.sin(az), math.cos(az), 0.0))
        p0 = Vector(base_loc)

        # Graceful arching spline (rises steeply, then bows outward near the tip)
        pts = []
        for i in range(segs_len + 1):
            t = i / segs_len
            fwd = lean_dist * (t ** 1.75)
            z = height * (t - 0.14 * (t ** 3))
            pts.append(p0 + dir_xy * fwd + Vector((0.0, 0.0, z)))

        sub = bmesh.new()
        rings = []
        for i in range(segs_len):
            t = i / segs_len
            tangent = (pts[i + 1] - pts[max(0, i - 1)]).normalized()
            # Normal perpendicular to blade face
            face_n = side_xy.cross(tangent).normalized()
            # Width tapers smoothly from sturdy base -> slightly wider mid -> tapered tip
            w = width * (1.0 - 0.72 * (t ** 1.65)) * (1.0 + 0.12 * math.sin(math.pi * t))
            th = thick * (1.0 - 0.65 * (t ** 1.4))
            c = pts[i]
            # 4-vertex diamond cross section: right, front-ridge, left, back-ridge
            r_verts = [
                sub.verts.new(c + side_xy * w),
                sub.verts.new(c + face_n * th),
                sub.verts.new(c - side_xy * w),
                sub.verts.new(c - face_n * th),
            ]
            rings.append(r_verts)

        tip_v = sub.verts.new(pts[-1])

        # Connect rings along blade length
        for i in range(len(rings) - 1):
            a, b = rings[i], rings[i + 1]
            for k in range(4):
                k2 = (k + 1) % 4
                sub.faces.new([a[k], a[k2], b[k2], b[k]])

        # Cap tip cleanly to a soft point
        last_r = rings[-1]
        for k in range(4):
            k2 = (k + 1) % 4
            sub.faces.new([last_r[k], last_r[k2], tip_v])

        # Cap base cleanly
        c0 = sub.verts.new(p0)
        for k in range(4):
            k2 = (k + 1) % 4
            sub.faces.new([rings[0][k2], rings[0][k], c0])

        self._add_subbm(sub, mat, None, smooth=True)

    def add_trunk_and_roots(self, trunk_pts, trunk_r, root_count=5, root_reach=(0.56, 0.66), root_z=0.40, root_rad=(0.145, 0.052), mat="pine_bark", seed=101):
        """Build a cozy stylized fluted trunk with flared roots hugging Z = 0.0."""
        self.add_tube(
            trunk_pts,
            trunk_r,
            segs=12,
            flat_start_z=0.0,
            mat=mat,
            smooth=True,
            flute_amp=0.14,
            flute_lobes=5,
        )
        rng = random.Random(seed)
        for i in range(root_count):
            ang = math.tau * i / root_count + 0.24 + rng.uniform(-0.10, 0.10)
            ca, sa = math.cos(ang), math.sin(ang)
            reach = rng.uniform(root_reach[0], root_reach[1])
            r_pts = [
                (ca * 0.12, sa * 0.12, root_z),
                (ca * 0.28, sa * 0.28, root_z * 0.54),
                (ca * (reach * 0.72), sa * (reach * 0.72), 0.095),
                (ca * reach, sa * reach, 0.052),
            ]
            r0, r1 = root_rad
            r_rad = [r0, r0 * 0.90, r0 * 0.68, r1]
            self.add_tube(r_pts, r_rad, segs=7, cap_start=True, cap_end=True, mat=mat, smooth=True)

    def finalize(self, ground_to_zero=True, target_dims=None, center_xy=True, uniform_scale_xy=False):
        """Create the Blender mesh object, optionally fit dims cleanly, snap Z = 0.0."""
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
                if uniform_scale_xy:
                    sxy = 0.5 * (sx + sy)
                    sx, sy = sxy, sxy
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
# ASSET 1: SM_SnowPineTree_Tall
# Target: ~10.5 x 10.5 x 19.0 studs -> 2.94 x 2.94 x 5.32 m
# Budget: <= 7,500 tris
# Tall 4-tier alpine spruce with rich blue-green needles underneath thick,
# scalloped puffy creamy-white snow blankets on every tier + warm brown trunk/roots.
# =============================================================================
def build_snow_pine_tall(mats):
    pb = PartBuilder("SM_SnowPineTree_Tall", mats)

    # 1. Chunky warm brown trunk & 5 flared roots (Z = 0.0 to 3.45 m)
    trunk_pts = [
        (0.00,  0.00, 0.00),
        (0.01, -0.01, 0.28),
        (0.02, -0.01, 0.72),
        (0.01,  0.01, 1.28),
        (0.00,  0.01, 2.00),
        (-0.01, 0.00, 2.78),
        (0.00,  0.00, 3.45),
    ]
    trunk_r = [0.44, 0.34, 0.26, 0.23, 0.19, 0.15, 0.10]
    pb.add_trunk_and_roots(trunk_pts, trunk_r, root_count=5, root_reach=(0.56, 0.66), root_z=0.42, mat="pine_bark", seed=101)

    # 2. Four tall alpine spruce tiers + thick scalloped puffy snow blankets
    tiers = [
        # (z_bot, z_top, r_max, r_top, n_lobes, lobe_amp, lobe_dip, phase, segs, mat_eg, is_tip, lean, snow_edge_zf, snow_thick, snow_drip)
        (0.92, 2.52, 1.32, 0.60, 10, 0.115, 0.075, 0.15, 40, "alpine_spruce_bot", False, (0.01, -0.01), 0.31, 0.078, 0.088),
        (1.98, 3.55, 1.08, 0.46,  9, 0.120, 0.068, 0.54, 36, "alpine_spruce_mid", False, (-0.01, 0.02), 0.30, 0.074, 0.080),
        (2.98, 4.44, 0.82, 0.30,  8, 0.120, 0.058, 0.92, 32, "alpine_spruce_mid", False, (0.02,  0.01), 0.29, 0.068, 0.072),
        (3.90, 5.25, 0.56, 0.00,  7, 0.110, 0.045, 1.32, 28, "alpine_spruce_top", True,  (0.03, -0.02), 0.27, 0.064, 0.064),
    ]
    for cfg in tiers:
        (
            z_bot, z_top, r_max, r_top, n_lobes, l_amp, l_dip,
            phase, segs, mat_eg, is_tip, lean, s_edge, s_thick, s_drip
        ) = cfg
        pb.add_pine_tier_with_snow(
            z_bot=z_bot,
            z_top=z_top,
            r_max=r_max,
            r_top=r_top,
            n_lobes=n_lobes,
            lobe_amp=l_amp,
            lobe_dip=l_dip,
            phase=phase,
            segs=segs,
            mat_evergreen=mat_eg,
            mat_snow="snow_blanket",
            is_crown_tip=is_tip,
            lean=lean,
            snow_edge_zf=s_edge,
            snow_thick=s_thick,
            snow_drip=s_drip,
            add_snow=True,
        )

    # 3. 9 Cute warm-brown pinecones peeking out beneath the thick snow skirts
    pb.bm.verts.ensure_lookup_table()
    pb.bm.faces.ensure_lookup_table()
    pb.bm.normal_update()
    bvh = BVHTree.FromBMesh(pb.bm)
    rng_pc = random.Random(212)
    for n_cones, z_target, c_scale, p_off in [(5, 1.24, 1.25, 0.25), (4, 2.26, 1.12, 0.68)]:
        for k in range(n_cones):
            ang = math.tau * k / n_cones + p_off + rng_pc.uniform(-0.08, 0.08)
            ca, sa = math.cos(ang), math.sin(ang)
            ray_orig = Vector((ca * 3.2, sa * 3.2, z_target))
            ray_dir = Vector((-ca, -sa, 0.0)).normalized()
            hit_loc, hit_nrm, _, _ = bvh.ray_cast(ray_orig, ray_dir)
            if hit_loc is None:
                continue
            sc = c_scale * rng_pc.uniform(0.95, 1.05)
            pc_loc = hit_loc + hit_nrm.normalized() * (0.040 * sc)
            hang_dir = (hit_nrm.normalized() * 0.55 + Vector((0, 0, -0.84))).normalized()
            q = Vector((0, 0, -1)).rotation_difference(hang_dir)
            pb.add_pinecone(loc=pc_loc, rot=q.to_euler("XYZ"), scale=sc, mat="pinecone")

    # Target: 10.5 x 10.5 x 19.0 studs -> 2.94 x 2.94 x 5.32 m
    return pb.finalize(ground_to_zero=True, target_dims=(2.94, 2.94, 5.32), center_xy=True, uniform_scale_xy=True)


# =============================================================================
# ASSET 2: SM_SnowPineTree_Round
# Target: ~12.0 x 12.0 x 14.0 studs -> 3.36 x 3.36 x 3.92 m
# Budget: <= 8,500 tris
# Plump, broader, rounder cozy winter fir/cedar with layered soft rounded
# snow-puff boughs & frosty mint-pine shadows (unmistakably distinct from Tall!).
# =============================================================================
def build_snow_pine_round(mats):
    pb = PartBuilder("SM_SnowPineTree_Round", mats)

    # 1. Chunky cozy cedar trunk + 5 sturdy flared roots (Z = 0.0 to 2.45 m)
    trunk_pts = [
        (0.00,  0.00, 0.00),
        (0.02, -0.01, 0.30),
        (0.03, -0.02, 0.72),
        (0.01,  0.01, 1.22),
        (-0.01, 0.01, 1.82),
        (0.00,  0.00, 2.45),
    ]
    trunk_r = [0.50, 0.39, 0.32, 0.28, 0.23, 0.16]
    pb.add_trunk_and_roots(trunk_pts, trunk_r, root_count=5, root_reach=(0.64, 0.76), root_z=0.45, root_rad=(0.165, 0.056), mat="cedar_bark", seed=202)

    # 2. Plump Rounded Layered Evergreen Cloud-Bough Cushions + Thick Snow-Puff Berets
    # Build 3 wide soft rounded bough rings + 1 cozy central crown dome!
    def add_snow_bough_cluster(cx, cy, cz, rad, scl, mat_pine, seed, snow_z_off=0.58, snow_r_mult=1.03, snow_z_scl=0.50, droop_lobes=5):
        # Evergreen frosty mint-pine bough cushion
        pb.add_cloud_puff(
            radius=rad,
            scale=scl,
            loc=(cx, cy, cz),
            rot=(0.0, 0.0, seed * 0.37),
            grid_div=4,
            billow_amp=0.09,
            flat_bottom=0.72,
            seed=seed,
            mat=mat_pine,
        )
        # Soft pillowy scalloped snow-puff blanket resting PROUDLY on top of this bough!
        # Lifted cleanly above the mint-pine dome so zero green pokes through and zero z-fighting!
        out_v = Vector((cx, cy, 0.0))
        if out_v.length > 0.05:
            out_v.normalize()
        sx = cx + out_v.x * (rad * 0.08)
        sy = cy + out_v.y * (rad * 0.08)
        sz = cz + rad * scl[2] * snow_z_off
        pb.add_snow_pillow_cap(
            radius=rad * snow_r_mult,
            scale=(scl[0] * 0.98, scl[1] * 0.98, snow_z_scl),
            loc=(sx, sy, sz),
            rot=(0.0, 0.0, seed * 0.71 + 0.4),
            grid_div=4,
            lobe_amp=0.09,
            droop_lobes=droop_lobes,
            droop_amp=0.18,
            seed=seed + 73,
            mat="snow_puff",
        )

    # Central solid core evergreen cushion so there are never see-through gaps between boughs
    pb.add_cloud_puff(
        radius=1.08, scale=(1.05, 1.05, 0.86), loc=(0.0, 0.0, 1.85),
        grid_div=4, billow_amp=0.06, flat_bottom=0.80, seed=300, mat="cedar_mint_deep",
    )

    # Ring 1 (Wide Bottom Skirt): 7 plump cozy rounded boughs (broadest silhouette!)
    rng = random.Random(310)
    n1 = 7
    for i in range(n1):
        ang = math.tau * i / n1 + 0.18 + rng.uniform(-0.06, 0.06)
        dist = 0.96 + rng.uniform(-0.04, 0.04)
        z = 1.28 + rng.uniform(-0.05, 0.05)
        rad = 0.68 + rng.uniform(-0.03, 0.03)
        add_snow_bough_cluster(
            math.cos(ang) * dist, math.sin(ang) * dist, z,
            rad=rad, scl=(1.08, 1.04, 0.72),
            mat_pine="cedar_mint_deep" if i % 2 == 0 else "cedar_mint_mid",
            seed=320 + i, snow_z_off=0.58, snow_r_mult=1.03, snow_z_scl=0.50, droop_lobes=5,
        )

    # Ring 2 (Plump Middle Waist): 6 broad rounded boughs tucked above Ring 1
    n2 = 6
    for i in range(n2):
        ang = math.tau * i / n2 + 0.58 + rng.uniform(-0.07, 0.07)
        dist = 0.68 + rng.uniform(-0.04, 0.04)
        z = 2.08 + rng.uniform(-0.05, 0.05)
        rad = 0.62 + rng.uniform(-0.03, 0.03)
        add_snow_bough_cluster(
            math.cos(ang) * dist, math.sin(ang) * dist, z,
            rad=rad, scl=(1.08, 1.04, 0.76),
            mat_pine="cedar_mint_mid" if i % 2 == 0 else "cedar_mint_top",
            seed=340 + i, snow_z_off=0.58, snow_r_mult=1.03, snow_z_scl=0.50, droop_lobes=5,
        )

    # Ring 3 (Upper Cozy Shoulder): 4 rounded boughs framing the domed crown
    n3 = 4
    for i in range(n3):
        ang = math.tau * i / n3 + 0.35 + rng.uniform(-0.08, 0.08)
        dist = 0.38 + rng.uniform(-0.03, 0.03)
        z = 2.82 + rng.uniform(-0.04, 0.04)
        rad = 0.52 + rng.uniform(-0.02, 0.02)
        add_snow_bough_cluster(
            math.cos(ang) * dist, math.sin(ang) * dist, z,
            rad=rad, scl=(1.06, 1.04, 0.78),
            mat_pine="cedar_mint_top",
            seed=360 + i, snow_z_off=0.60, snow_r_mult=1.03, snow_z_scl=0.50, droop_lobes=4,
        )

    # Crown Hero Dome: Plump cozy rounded mint-pine crown + thick marshmallow snow cap!
    add_snow_bough_cluster(
        0.02, -0.02, 3.24,
        rad=0.58, scl=(1.06, 1.06, 0.80),
        mat_pine="cedar_mint_top",
        seed=380, snow_z_off=0.64, snow_r_mult=1.04, snow_z_scl=0.56, droop_lobes=6,
    )

    # Target: 12.0 x 12.0 x 14.0 studs -> 3.36 x 3.36 x 3.92 m
    return pb.finalize(ground_to_zero=True, target_dims=(3.36, 3.36, 3.92), center_xy=True, uniform_scale_xy=True)


# =============================================================================
# ASSET 3: SM_ChristmasTree_Ornament
# Target: ~13.0 x 13.0 x 17.5 studs -> 3.64 x 3.64 x 4.90 m
# Budget: <= 11,500 tris
# Hero festive snow-dusted Christmas spruce with ruby-red & warm-gold baubles,
# draped golden garland swags, tiny warm golden bulb accents, and chunky gold star!
# =============================================================================
def build_christmas_tree_ornament(mats):
    pb = PartBuilder("SM_ChristmasTree_Ornament", mats)

    # 1. Chunky warm brown trunk & 5 flared roots (Z = 0.0 to 2.95 m)
    trunk_pts = [
        (0.00,  0.00, 0.00),
        (0.01, -0.01, 0.26),
        (0.01, -0.01, 0.68),
        (0.00,  0.00, 1.24),
        (0.00,  0.00, 1.98),
        (0.00,  0.00, 2.95),
    ]
    trunk_r = [0.48, 0.37, 0.29, 0.25, 0.20, 0.12]
    pb.add_trunk_and_roots(trunk_pts, trunk_r, root_count=5, root_reach=(0.64, 0.74), root_z=0.44, root_rad=(0.155, 0.054), mat="pine_bark", seed=401)

    # 2. Lush, Wide 4-Tier Festive Emerald Spruce + Lighter Snow-Dusting Caps
    # Widest tier radius ~1.62 m (+ lobes -> ~1.82 m => ~3.64 m = 13.0 studs!)
    # Foliage tops at Z = 4.44 m so chunky golden star brings total height cleanly to 4.90 m (17.5 studs)!
    tiers = [
        (0.86, 2.30, 1.60, 0.74, 11, 0.105, 0.070, 0.12, 42, "xmas_spruce_bot", False, (0.00, 0.00), 0.48, 0.052, 0.055),
        (1.80, 3.18, 1.28, 0.56,  9, 0.108, 0.062, 0.48, 36, "xmas_spruce_mid", False, (0.00, 0.00), 0.48, 0.048, 0.050),
        (2.68, 3.94, 0.94, 0.36,  8, 0.108, 0.052, 0.84, 32, "xmas_spruce_mid", False, (0.00, 0.00), 0.46, 0.044, 0.046),
        (3.44, 4.44, 0.62, 0.00,  7, 0.102, 0.042, 1.22, 26, "xmas_spruce_top", True,  (0.00, 0.00), 0.44, 0.040, 0.040),
    ]
    for cfg in tiers:
        (
            z_bot, z_top, r_max, r_top, n_lobes, l_amp, l_dip,
            phase, segs, mat_eg, is_tip, lean, s_edge, s_thick, s_drip
        ) = cfg
        pb.add_pine_tier_with_snow(
            z_bot=z_bot,
            z_top=z_top,
            r_max=r_max,
            r_top=r_top,
            n_lobes=n_lobes,
            lobe_amp=l_amp,
            lobe_dip=l_dip,
            phase=phase,
            segs=segs,
            mat_evergreen=mat_eg,
            mat_snow="snow_dust",
            is_crown_tip=is_tip,
            lean=lean,
            snow_edge_zf=s_edge,
            snow_thick=s_thick,
            snow_drip=s_drip,
            add_snow=True,
        )

    # Build BVH of spruce + snow so garlands, baubles, and fairy bulbs hug the outer surface cleanly!
    pb.bm.verts.ensure_lookup_table()
    pb.bm.faces.ensure_lookup_table()
    pb.bm.normal_update()
    bvh = BVHTree.FromBMesh(pb.bm)

    def raycast_ring(ang, z_val):
        ca, sa = math.cos(ang), math.sin(ang)
        orig = Vector((ca * 4.0, sa * 4.0, z_val))
        rdir = Vector((-ca, -sa, 0.0)).normalized()
        return bvh.ray_cast(orig, rdir)

    # 3. Draped Golden Garland Swags Sweeping Smoothly Around Tiers 1, 2, and 3!
    garland_specs = [
        # (z_center, swag_amp, n_swags, n_samples, tube_r, phase)
        (1.30, 0.14, 7, 48, 0.035, 0.20),
        (2.20, 0.12, 6, 42, 0.032, 0.65),
        (3.06, 0.10, 5, 36, 0.029, 0.15),
    ]
    bulb_candidates = []
    for z_mid, s_amp, n_swags, n_samp, t_rad, g_phase in garland_specs:
        raw_pts = []
        for k in range(n_samp):
            ang = math.tau * k / n_samp
            wave = math.cos(n_swags * ang + g_phase)
            z_k = z_mid + s_amp * wave
            hit_loc, hit_nrm, _, _ = raycast_ring(ang, z_k)
            if hit_loc is not None:
                out_p = hit_loc + hit_nrm.normalized() * 0.026
                raw_pts.append(out_p)
            else:
                raw_pts.append(Vector((math.cos(ang) * 0.8, math.sin(ang) * 0.8, z_k)))

        # 3-pass smoothing so garland curves like buttery silk while staying outside foliage
        pts_s = raw_pts[:]
        for _ in range(3):
            nxt = []
            for k in range(n_samp):
                p_prev = pts_s[(k - 1) % n_samp]
                p_curr = pts_s[k]
                p_next = pts_s[(k + 1) % n_samp]
                avg = p_prev * 0.25 + p_curr * 0.50 + p_next * 0.25
                if avg.xy.length < raw_pts[k].xy.length:
                    scale_xy = (raw_pts[k].xy.length + 0.010) / max(1e-5, avg.xy.length)
                    avg.x *= scale_xy
                    avg.y *= scale_xy
                nxt.append(avg)
            pts_s = nxt
        smooth_pts = pts_s

        # Subtle beaded golden garland radius variation
        radii = [t_rad * (1.0 + 0.16 * math.sin(math.tau * k * 2.0 / max(1, n_samp / n_swags))) for k in range(n_samp)]
        pb.add_tube(smooth_pts, radii, segs=6, closed_loop=True, mat="garland_gold", smooth=True)

        # Pick cheerful warm fairy bulb positions along the garland swags!
        step = max(2, n_samp // (n_swags * 2))
        for k in range(0, n_samp, step):
            p = smooth_pts[k]
            out_dir = Vector((p.x, p.y, 0.0)).normalized()
            bulb_candidates.append(p + out_dir * 0.026 + Vector((0.0, 0.0, 0.012)))

    # 4. Glossy Ruby-Red & Warm Gold Bauble Ornaments (24!) All Around 360 deg
    bauble_rings = [
        # (n_baubles, z_val, r_bauble, phase_off)
        (9, 1.20, 0.128, 0.12),
        (7, 2.08, 0.120, 0.45),
        (5, 2.96, 0.110, 0.22),
        (3, 3.70, 0.100, 0.70),
    ]
    b_idx = 0
    for n_b, z_b, r_b, p_off in bauble_rings:
        for k in range(n_b):
            ang = math.tau * k / n_b + p_off
            z_j = z_b + (0.04 if k % 2 == 0 else -0.04)
            hit_loc, hit_nrm, _, _ = raycast_ring(ang, z_j)
            if hit_loc is None:
                continue
            # ~70% protruding proudly, ~30% anchored cleanly in foliage (0 floating!)
            b_loc = hit_loc + hit_nrm.normalized() * (r_b * 0.46)
            mat_body = "ornament_ruby" if (b_idx % 2 == 0) else "ornament_gold"
            pb.add_bauble(loc=b_loc, radius=r_b, mat_body=mat_body, mat_cap="ornament_gold")
            b_idx += 1

    # 5. Tiny Warm Golden Fairy Bulb Accents (capped at 24 evenly spaced along garlands + upper tier)
    if len(bulb_candidates) > 20:
        stride = len(bulb_candidates) / 20.0
        selected_bulbs = [bulb_candidates[int(i * stride)] for i in range(20)]
    else:
        selected_bulbs = bulb_candidates
    for bp in selected_bulbs:
        pb.add_fairy_bulb(loc=bp, radius=0.052, mat="bulb_warm")

    # Add 4 extra fairy bulbs on top spruce tier
    for k in range(4):
        ang = math.tau * k / 4.0 + 0.35
        hit_loc, hit_nrm, _, _ = raycast_ring(ang, 3.92)
        if hit_loc is not None:
            pb.add_fairy_bulb(loc=hit_loc + hit_nrm.normalized() * 0.040, radius=0.048, mat="bulb_warm")

    # 6. Chunky Golden 5-Pointed Star Topper Perched Proudly on Apex!
    pb.add_chunky_star(loc=(0.0, 0.0, 4.66), outer_r=0.31, inner_r=0.145, thickness=0.115, mat="star_gold")

    # Target: 13.0 x 13.0 x 17.5 studs -> 3.64 x 3.64 x 4.90 m
    return pb.finalize(ground_to_zero=True, target_dims=(3.64, 3.64, 4.90), center_xy=True, uniform_scale_xy=True)


# =============================================================================
# ASSET 4: SM_WinterBerryBush
# Target: ~4.8 x 4.4 x 3.0 studs -> 1.344 x 1.232 x 0.84 m
# Budget: <= 4,500 tris
# Plump dark-evergreen winter shrub with a soft rounded snow cap on top and
# cheerful clusters of bright glossy red holly berries!
# =============================================================================
def build_winter_berry_bush(mats):
    pb = PartBuilder("SM_WinterBerryBush", mats)

    # 1. Plump Dark-Evergreen Holly Shrub Domes (resting broadly & cleanly at Z = 0.0)
    hero_domes = [
        ((-0.14, -0.06, 0.38), 0.37, (1.12, 1.04, 0.90),  15, "holly_mid",  501),
        (( 0.22, -0.03, 0.36), 0.35, (1.10, 1.04, 0.88), -26, "holly_mid",  502),
        ((-0.26,  0.14, 0.33), 0.33, (1.08, 1.02, 0.86),  40, "holly_dark", 503),
        (( 0.08,  0.18, 0.35), 0.34, (1.10, 1.02, 0.86), -48, "holly_dark", 504),
    ]
    for loc, rad, sc, rz, mkey, sd in hero_domes:
        pb.add_cloud_puff(
            radius=rad, scale=sc, loc=loc, rot=(0.0, 0.0, math.radians(rz)),
            grid_div=4, billow_amp=0.09, flat_bottom=0.62, seed=sd, mat=mkey,
        )

    skirt_domes = [
        ((-0.38, -0.18, 0.20), 0.29, (1.12, 1.04, 0.78),  20, "holly_dark", 511),
        (( 0.00, -0.27, 0.21), 0.31, (1.14, 1.00, 0.80), -12, "holly_mid",  512),
        (( 0.38, -0.16, 0.20), 0.29, (1.10, 1.04, 0.78),  35, "holly_dark", 513),
        (( 0.40,  0.16, 0.20), 0.28, (1.08, 1.04, 0.78), -45, "holly_dark", 514),
        (( 0.08,  0.29, 0.21), 0.30, (1.12, 1.00, 0.80),  18, "holly_dark", 515),
        ((-0.28,  0.25, 0.20), 0.28, (1.10, 1.02, 0.78), -30, "holly_dark", 516),
        ((-0.42,  0.07, 0.20), 0.28, (1.06, 1.04, 0.78),  52, "holly_mid",  517),
    ]
    for loc, rad, sc, rz, mkey, sd in skirt_domes:
        pb.add_cloud_puff(
            radius=rad, scale=sc, loc=loc, rot=(0.0, 0.0, math.radians(rz)),
            grid_div=3, billow_amp=0.085, flat_bottom=0.56, seed=sd, mat=mkey,
        )

    # Build BVH of evergreen shrub BEFORE snow cap so holly berry clusters sit crisply on evergreen!
    pb.bm.verts.ensure_lookup_table()
    pb.bm.faces.ensure_lookup_table()
    pb.bm.normal_update()
    bush_bvh = BVHTree.FromBMesh(pb.bm)
    bush_center = Vector((0.0, 0.0, 0.30))

    # 2. Soft Rounded Unified Pillowy Snow Cap Resting Snugly on Top of the Bush!
    # One lush primary marshmallow snow blanket + one smaller companion side drift (seamless, 0 crease, 0 z-fight!)
    pb.add_snow_pillow_cap(
        radius=0.49,
        scale=(1.22, 1.12, 0.54),
        loc=(-0.03, 0.02, 0.58),
        rot=(0.0, 0.0, math.radians(14)),
        grid_div=5,
        lobe_amp=0.11,
        droop_lobes=7,
        droop_amp=0.22,
        seed=531,
        mat="snow_puff",
    )
    pb.add_snow_pillow_cap(
        radius=0.28,
        scale=(1.12, 1.04, 0.46),
        loc=(0.24, -0.06, 0.50),
        rot=(0.0, 0.0, math.radians(-26)),
        grid_div=4,
        lobe_amp=0.09,
        droop_lobes=5,
        droop_amp=0.16,
        seed=532,
        mat="snow_puff",
    )

    # 3. 11 Cheerful Triplet Clusters of Bright Glossy Red Holly Berries (33 distinct berries!)
    # Positioned around the visible evergreen flank right below the snow cap edge (el = 6..22 deg)
    cluster_angles = [
        (-112, 10, 1.06),   # Front-left hero
        ( -80, 14, 1.10),   # Front-center hero
        ( -42, 10, 1.05),   # Front-right hero
        (-148, 12, 1.00),   # Left-front
        ( -10, 12, 1.02),   # Right-front
        ( 176, 10, 1.00),   # Left side
        (  26, 12, 1.02),   # Right side
        ( 138, 14, 1.02),   # Back-left
        (  96, 12, 1.06),   # Back-center
        (  60, 14, 1.02),   # Back-right
        ( -96, 26, 1.00),   # Front upper peek right beneath snow lip!
    ]
    for ci, (az_deg, el_deg, bscale) in enumerate(cluster_angles):
        az = math.radians(az_deg)
        el = math.radians(el_deg)
        out_dir = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))).normalized()
        orig = bush_center + out_dir * 2.5
        hit_loc, hit_nrm, _, _ = bush_bvh.ray_cast(orig, -out_dir, 4.0)
        if hit_loc is None:
            continue
        nrm = hit_nrm.normalized() if hit_nrm.length > 1e-4 else out_dir
        # Local tangent frame on bush surface for distinct 3-berry holly triangle cluster
        ref_up = Vector((0, 0, 1)) if abs(nrm.z) < 0.9 else Vector((1, 0, 0))
        t_u = nrm.cross(ref_up).normalized()
        t_v = nrm.cross(t_u).normalized()

        r_berry = 0.038 * bscale
        # 3 distinct, plump berries arranged in a cheerful classic holly triplet!
        offsets = [
            ( 0.000,  0.040 * bscale),
            (-0.040 * bscale, -0.026 * bscale),
            ( 0.040 * bscale, -0.026 * bscale),
        ]
        for oi, (du, dv) in enumerate(offsets):
            br = r_berry * (1.06 if oi == 0 else 0.96)
            bl = hit_loc + t_u * du + t_v * dv + nrm * (br * 0.48)
            sub_b = bmesh.new()
            bmesh.ops.create_uvsphere(sub_b, u_segments=7, v_segments=4, radius=br)
            pb._add_subbm(sub_b, "holly_berry", Matrix.Translation(bl), smooth=True)

    # 4. 4 Cute Frosted Pebbles Tucked Tightly Into Base Rim
    for loc, rad, sc, rz, sd in [
        ((-0.44, -0.26, 0.068), 0.088, (1.26, 0.96, 0.62),  22, 561),
        (( 0.24, -0.34, 0.066), 0.084, (1.22, 0.96, 0.62), -24, 562),
        (( 0.34,  0.28, 0.068), 0.086, (1.24, 0.96, 0.62), -36, 563),
        ((-0.34,  0.28, 0.066), 0.084, (1.22, 0.94, 0.62),  40, 564),
    ]:
        pb.add_pebble(rad, scale=sc, loc=loc, rot=(0.0, 0.0, math.radians(rz)), subdiv=2, seed=sd, mat="frost_pebble")

    # Target: 4.8 x 4.4 x 3.0 studs -> 1.344 x 1.232 x 0.84 m
    return pb.finalize(ground_to_zero=True, target_dims=(1.344, 1.232, 0.84), center_xy=True)


# =============================================================================
# ASSET 5: SM_WinterReeds
# Target: ~4.2 x 3.8 x 4.5 studs -> 1.176 x 1.064 x 1.26 m
# Budget: <= 2,500 tris
# Stylized lakeside cluster of curved frosty-blue grass blades and brown
# cattails dusted with snow (for EastMeadowCove frozen pond shoreline).
# =============================================================================
def build_winter_reeds(mats):
    pb = PartBuilder("SM_WinterReeds", mats)

    # 1. Cozy Frosted Shoreline Snow-Tuft Mounds & River Pebbles Grounding the Cluster at Z = 0.0
    # Distinct Z centers & tilts so bottom surfaces never create coplanar z-fighting!
    mounds = [
        ((-0.12, -0.05, 0.068), 0.27, (1.32, 1.14, 0.44), ( 0.02, -0.02, math.radians(15)), 4, 601, "snow_puff"),
        (( 0.19,  0.08, 0.078), 0.22, (1.22, 1.08, 0.48), (-0.05,  0.04, math.radians(-28)), 3, 602, "snow_puff"),
    ]
    for loc, rad, sc, rot_e, gdiv, sd, mkey in mounds:
        pb.add_cloud_puff(
            radius=rad, scale=sc, loc=loc, rot=rot_e,
            grid_div=gdiv, billow_amp=0.08, flat_bottom=0.45, seed=sd, mat=mkey,
        )

    pebbles = [
        ((-0.34, -0.17, 0.074), 0.090, (1.24, 0.96, 0.68), ( 0.12,  0.08, math.radians(18)), 611),
        (( 0.31, -0.14, 0.070), 0.084, (1.20, 0.94, 0.66), (-0.10,  0.11, math.radians(-32)), 612),
        (( 0.09,  0.26, 0.072), 0.086, (1.22, 0.94, 0.68), ( 0.09, -0.12, math.radians(55)), 613),
    ]
    for loc, rad, sc, rot_e, sd in pebbles:
        pb.add_pebble(rad, scale=sc, loc=loc, rot=rot_e, subdiv=2, seed=sd, mat="frost_pebble")

    # 2. 14 Curved Frosty-Blue Stylized Grass Blades Fanning Gracefully Around Both Clumps
    blade_specs = [
        # Main left-center clump
        (-0.18, -0.10, -135, 0.88, 0.38, 0.054, "reed_blade"),
        (-0.13, -0.14,  -92, 0.98, 0.34, 0.056, "reed_blade_ice"),
        (-0.22, -0.02, -168, 0.82, 0.40, 0.050, "reed_blade_ice"),
        (-0.20,  0.07,  148, 0.92, 0.38, 0.052, "reed_blade"),
        (-0.10,  0.09,  104, 1.04, 0.32, 0.054, "reed_blade_ice"),
        (-0.05, -0.07,  -52, 0.78, 0.30, 0.050, "reed_blade"),
        (-0.15, -0.03, -116, 1.08, 0.28, 0.052, "reed_blade"),
        # Right-back companion clump
        ( 0.14,  0.04,   28, 0.96, 0.36, 0.054, "reed_blade"),
        ( 0.20,  0.10,   66, 0.86, 0.38, 0.050, "reed_blade_ice"),
        ( 0.22, -0.02,  -15, 0.92, 0.38, 0.052, "reed_blade_ice"),
        ( 0.16, -0.10,  -46, 0.80, 0.34, 0.050, "reed_blade"),
        ( 0.08,  0.14,   88, 0.84, 0.36, 0.048, "reed_blade"),
        ( 0.04, -0.12,  -78, 0.68, 0.28, 0.046, "reed_blade_ice"),
        ( 0.12,  0.02,   44, 1.04, 0.26, 0.050, "reed_blade_ice"),
    ]
    for bi, (bx, by, az_d, h, lean, w, mkey) in enumerate(blade_specs):
        # Distinct staggered base Z prevents any two blade base-cap tris from ever being coplanar!
        pb.add_grass_blade(
            base_loc=(bx, by, 0.022 + 0.0035 * bi),
            az_deg=az_d,
            height=h,
            lean_dist=lean,
            width=w,
            thick=w * 0.44,
            segs_len=5,
            mat=mkey,
        )

    # 3. 5 Chunky Brown Cattails Dusted With Crisp Snow Caps! (Budget <= 2,500 tris!)
    cattail_specs = [
        (-0.14, -0.04, -125, 1.24, 0.22, 0.24, 0.046),  # Tall hero front-left
        ( 0.14,  0.06,   36, 1.18, 0.24, 0.23, 0.045),  # Tall hero right-back
        (-0.04,  0.06,  112, 1.08, 0.20, 0.22, 0.042),  # Mid back-left
        ( 0.07, -0.10,  -60, 0.98, 0.22, 0.20, 0.041),  # Mid front-right
        (-0.22,  0.04,  162, 0.90, 0.24, 0.19, 0.040),  # Outer left accent
    ]
    for ci, (bx, by, az_d, th, lean, h_len, h_r) in enumerate(cattail_specs):
        az = math.radians(az_d)
        dir_xy = Vector((math.cos(az), math.sin(az), 0.0))
        p0 = Vector((bx, by, 0.018 + 0.004 * ci))

        # Gently curving sturdy reed stalk tapering cleanly to a cute short spire tip
        stalk_pts = []
        stalk_rads = []
        n_st = 5
        for i in range(n_st):
            t = i / (n_st - 1)
            p = p0 + dir_xy * (lean * (t ** 1.6)) + Vector((0.0, 0.0, th * t))
            stalk_pts.append(p)
            r = 0.021 * (1.0 - 0.78 * (t ** 1.3))
            stalk_rads.append(max(0.0045, r))
        pb.add_tube(stalk_pts, stalk_rads, segs=5, cap_start=True, cap_end=True, mat="reed_stalk", smooth=True)

        # Position plump brown cattail head along upper stalk (short crisp spire peeking above!)
        t_bot = 0.70
        t_top = min(0.92, t_bot + h_len / th)
        p_bot = p0 + dir_xy * (lean * (t_bot ** 1.6)) + Vector((0.0, 0.0, th * t_bot))
        p_top = p0 + dir_xy * (lean * (t_top ** 1.6)) + Vector((0.0, 0.0, th * t_top))
        p_mid = 0.5 * (p_bot + p_top)
        axis = (p_top - p_bot).normalized()
        q_head = Vector((0, 0, 1)).rotation_difference(axis)
        actual_len = (p_top - p_bot).length

        # Plump velvety brown sausage cattail head
        half_l = actual_len * 0.5
        cat_prof = [
            (0.000, -half_l),
            (h_r * 0.78, -half_l * 0.82),
            (h_r * 1.00, -half_l * 0.42),
            (h_r * 1.02,  0.00),
            (h_r * 1.00,  half_l * 0.44),
            (h_r * 0.76,  half_l * 0.84),
            (0.000,  half_l),
        ]
        pb.add_lathe(cat_prof, segs=7, loc=p_mid, rot=q_head.to_euler("XYZ"), mat="cattail_brown", smooth=True)

        # Cute creamy-white snow dust cap hugging the top dome of each cattail head!
        snow_loc = p_top - axis * (actual_len * 0.16) + Vector((0.0, 0.0, h_r * 0.28))
        pb.add_snow_pillow_cap(
            radius=h_r * 1.15,
            scale=(1.04, 1.04, 0.78),
            loc=snow_loc,
            rot=q_head.to_euler("XYZ"),
            grid_div=2,
            lobe_amp=0.10,
            droop_lobes=4,
            droop_amp=0.18,
            seed=650 + ci,
            mat="snow_dust",
        )

    # Target: 4.2 x 3.8 x 4.5 studs -> 1.176 x 1.064 x 1.26 m
    return pb.finalize(ground_to_zero=True, target_dims=(1.176, 1.064, 1.26), center_xy=True)


# =============================================================================
# PIPELINE: UV Pack -> Isolated Bake Maps -> Single Baked Mat -> QA -> Export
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
    """Run exact blender-skills pipeline on a single mesh object (isolated during bake)."""
    tex_dir = os.path.join(KIT_DIR, "textures")
    exp_dir = os.path.join(KIT_DIR, "export")
    os.makedirs(tex_dir, exist_ok=True)
    os.makedirs(exp_dir, exist_ok=True)

    # 1. UV Pack (1024px, margin 8px)
    uv_res = uv_pack.run(objects=[ob.name], method="smart", angle=66.0, res=res, margin_px=margin_px, shape="AABB")

    # Isolate object during Cycles bake so AO never cross-occludes with other assets
    hidden_prev = []
    for other in bpy.data.objects:
        if other != ob:
            hidden_prev.append((other, other.hide_render, other.hide_viewport))
            other.hide_render = True
            other.hide_viewport = True

    # 2. Bake Maps (GPU with automatic CPU fallback)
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
    finally:
        for other, hr, hv in hidden_prev:
            other.hide_render = hr
            other.hide_viewport = hv

    # 3. Assign single baked PBR material
    assign_baked_material(ob, bake_res)

    # 4. QA Check (profile="roblox")
    qa_res = qa_check.run(objects=[ob.name], profile="roblox")

    # 5. Export GLB (preset="roblox_gltf")
    glb_path = os.path.join(exp_dir, f"{ob.name}.glb")
    exp_res = export_asset.run(preset="roblox_gltf", objects=[ob.name], out=glb_path, no_anim=True)

    # Calculate tri count cleanly
    ob.data.calc_loop_triangles()
    tri_count = len(ob.data.loop_triangles)
    dims_m = tuple(round(d, 4) for d in ob.dimensions)
    dims_studs = tuple(round(d / STUD, 2) for d in ob.dimensions)

    return {
        "name": ob.name,
        "glb": glb_path,
        "glb_bytes": os.path.getsize(glb_path) if os.path.exists(glb_path) else 0,
        "triangles": tri_count,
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
def setup_cycles_preview(sc, width=1600, height=840, samples=32):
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

    w = bpy.data.worlds.new("WinterPreviewWorld")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    # Crisp winter periwinkle sky so bright creamy-white snow silhouettes pop cleanly!
    bg.inputs["Color"].default_value = srgb_to_linear((0.56, 0.70, 0.86))
    bg.inputs["Strength"].default_value = 0.88


def add_studio_lights():
    lights = []
    # Crisp warm winter sun key from front-left-top
    ld1 = bpy.data.lights.new("KeySun", type="SUN")
    ld1.energy = 3.2
    ld1.color = (1.0, 0.96, 0.90)
    ld1.angle = math.radians(5.0)
    lo1 = bpy.data.objects.new("KeySun", ld1)
    lo1.rotation_euler = (math.radians(46), math.radians(10), math.radians(-34))
    bpy.context.collection.objects.link(lo1)
    lights.append(lo1)

    # Soft cool sky fill from right
    ld2 = bpy.data.lights.new("FillArea", type="AREA")
    ld2.energy = 260.0
    ld2.size = 8.0
    ld2.color = (0.82, 0.91, 1.0)
    lo2 = bpy.data.objects.new("FillArea", ld2)
    lo2.location = (8.5, -7.5, 5.2)
    lo2.rotation_euler = (math.radians(60), 0, math.radians(45))
    bpy.context.collection.objects.link(lo2)
    lights.append(lo2)

    # Warm festive rim from behind
    ld3 = bpy.data.lights.new("RimArea", type="AREA")
    ld3.energy = 200.0
    ld3.size = 7.0
    ld3.color = (1.0, 0.94, 0.84)
    lo3 = bpy.data.objects.new("RimArea", ld3)
    lo3.location = (-5.5, 8.5, 6.0)
    lo3.rotation_euler = (math.radians(56), 0, math.radians(150))
    bpy.context.collection.objects.link(lo3)
    lights.append(lo3)
    return lights


def render_turntable_view(obs, out_path, az_deg=-18.0, el_deg=15.0, pad=1.12, width=1600, height=840, ground_plane=True):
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
    # Project bbox extents for clean framing on wide lineups!
    half_x = size.x * 0.5
    half_y = size.y * 0.5
    half_z = size.z * 0.5

    g_ob = None
    if ground_plane:
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, cap_tris=True, segments=48, radius=max(18.0, size.length * 3.5))
        me = bpy.data.meshes.new("_PreviewGround")
        bm.to_mesh(me)
        bm.free()
        gmat = bpy.data.materials.new("_PreviewGroundMat")
        gmat.use_nodes = True
        gbsdf = gmat.node_tree.nodes.get("Principled BSDF")
        # Muted winter slate-blue studio floor so white snow & warm brown trunks contrast cleanly!
        gbsdf.inputs["Base Color"].default_value = srgb_to_linear((0.46, 0.55, 0.65))
        gbsdf.inputs["Roughness"].default_value = 0.86
        me.materials.append(gmat)
        g_ob = bpy.data.objects.new("_PreviewGround", me)
        g_ob.location = (center.x, center.y, -0.001)
        bpy.context.collection.objects.link(g_ob)

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 50.0
    cam_ob = bpy.data.objects.new("PreviewCam", cam_data)
    bpy.context.collection.objects.link(cam_ob)
    sc.camera = cam_ob

    # Compute distance fitting both horizontal and vertical FOV cleanly
    aspect = width / float(height)
    hfov = cam_data.angle
    vfov = 2.0 * math.atan(math.tan(hfov * 0.5) / aspect)
    az = math.radians(az_deg)
    el = math.radians(el_deg)

    proj_w = half_x * abs(math.cos(az)) + half_y * abs(math.sin(az))
    proj_h = half_z * abs(math.cos(el)) + (half_x * abs(math.sin(az)) + half_y * abs(math.cos(az))) * abs(math.sin(el))
    depth_pad = half_x * abs(math.sin(az)) + half_y * abs(math.cos(az))

    dist_h = proj_w / max(1e-4, math.tan(hfov * 0.5))
    dist_v = proj_h / max(1e-4, math.tan(vfov * 0.5))
    dist = max(dist_h, dist_v) * pad + depth_pad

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
    p.add_argument(
        "--assets",
        nargs="+",
        default=["tall", "round", "christmas", "bush", "reeds"],
        choices=["tall", "round", "christmas", "bush", "reeds"],
    )
    p.add_argument("--res", type=int, default=1024)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--skip-previews", action="store_true")
    args = p.parse_args(argv)

    os.makedirs(KIT_DIR, exist_ok=True)
    os.makedirs(BRAIN_DIR, exist_ok=True)
    clear_scene()
    mats = create_material_library()

    builders = {
        "tall": build_snow_pine_tall,
        "round": build_snow_pine_round,
        "christmas": build_christmas_tree_ornament,
        "bush": build_winter_berry_bush,
        "reeds": build_winter_reeds,
    }

    built_obs = []
    report = {}

    for key in args.assets:
        ob = builders[key](mats)
        report[ob.name] = run_asset_pipeline(ob, res=args.res, margin_px=8, samples=args.samples)
        built_obs.append(ob)

    # Save clean .blend file with all assets at world origin Z = 0.0
    blend_path = os.path.join(KIT_DIR, "SnowFoliageKit.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    # Render clean Cycles studio previews
    if not args.skip_previews:
        saved_locs = {o.name: o.location.copy() for o in built_obs}
        previews = []

        if len(built_obs) > 1:
            # Arrange 5-asset showcase lineup left-to-right cleanly!
            # Small plants (Bush & Reeds) pulled slightly forward (-Y) so every detail is crystal clear!
            by_name = {o.name: o for o in built_obs}
            lineup_positions = {
                "SM_SnowPineTree_Tall":      (-5.30,  0.10, 0.0),
                "SM_SnowPineTree_Round":     (-1.75,  0.00, 0.0),
                "SM_ChristmasTree_Ornament": ( 2.25,  0.10, 0.0),
                "SM_WinterBerryBush":        ( 5.05, -0.75, 0.0),
                "SM_WinterReeds":            ( 6.65, -0.75, 0.0),
            }
            for ob in built_obs:
                if ob.name in lineup_positions:
                    ob.location = lineup_positions[ob.name]
            bpy.context.view_layer.update()

            lineup_brain = os.path.join(BRAIN_DIR, "snow_foliage_kit_lineup.png")
            lineup_kit = os.path.join(KIT_DIR, "review_lineup.png")
            lineup_back = os.path.join(BRAIN_DIR, "snow_foliage_kit_lineup_back.png")

            render_turntable_view(built_obs, lineup_brain, az_deg=-14.0, el_deg=13.0, pad=1.10, width=1800, height=900)
            shutil.copy2(lineup_brain, lineup_kit)
            render_turntable_view(built_obs, lineup_back, az_deg=166.0, el_deg=15.0, pad=1.10, width=1600, height=820)
            previews.extend([lineup_brain, lineup_kit, lineup_back])

        # Restore world origin for individual hero close-ups
        for ob in built_obs:
            ob.location = saved_locs[ob.name]
        bpy.context.view_layer.update()

        for ob in built_obs:
            for other in built_obs:
                other.hide_render = (other != ob)
            out_png = os.path.join(BRAIN_DIR, f"preview_{ob.name}.png")
            el = 22.0 if ob.name in ("SM_WinterBerryBush", "SM_WinterReeds") else 15.0
            render_turntable_view([ob], out_png, az_deg=-24.0, el_deg=el, pad=1.18, width=1024, height=900)
            previews.append(out_png)

        for ob in built_obs:
            ob.hide_render = False
        report["previews"] = previews

    rep_path = os.path.join(KIT_DIR, "build_report.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("=== SNOW FOLIAGE KIT BUILD REPORT ===")
    for k, v in report.items():
        if isinstance(v, dict) and "triangles" in v:
            qa_err = len(v.get("qa", {}).get("errors", []))
            qa_warn = len(v.get("qa", {}).get("warnings", []))
            print(
                f"  {k}: tris={v['triangles']}, dims_studs={v['dims_studs']}, "
                f"glb_kb={round(v['glb_bytes']/1024, 1)}, qa_errors={qa_err}, qa_warnings={qa_warn}"
            )


if __name__ == "__main__":
    main()
