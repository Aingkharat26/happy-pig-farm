"""Christmas Overlay Props 3D Kit (03_ChristmasOverlayKit)
Headless Blender 5.3 parametric generator + full blender-skills pipeline:
  uv_pack.py (1024px, margin 8px) -> bake_maps.py (OPTIX GPU, 32 samples, CPU fallback)
  -> single baked PBR material -> qa_check.py --profile roblox
  -> export_asset.py --preset roblox_gltf -> studio Cycles lineup preview render.

Assets (1 Roblox stud = 0.28 m, base resting at Z = 0.0, front facing -Y):
  1. SM_SnowDriftMound   (~16.0 x 9.0 x 3.2 studs, <= 1,800 tris)
  2. SM_ChristmasWreath  (~ 2.6 x 0.9 x 2.8 studs, <= 3,500 tris)
  3. SM_CandyCanePost    (~ 1.8 x 1.8 x 5.2 studs, <= 1,800 tris)
  4. SM_CuteSnowman      (~ 5.0 x 4.6 x 7.2 studs, <= 5,500 tris)
  5. SM_GiftBoxCluster   (~ 5.6 x 4.6 x 3.6 studs, <= 3,500 tris)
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

# ---- Paths & blender-skills imports -----------------------------------------
KIT_DIR = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\assets\christmas\03_ChristmasOverlayKit"
SKILLS_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\tools\blender-skills\skills"
BRAIN_DIR = r"C:\Users\mketc\.gemini\antigravity\brain\7b02579d-d57e-4d90-be82-8c43d13d4309"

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


# ---- Scene & Color Utilities ------------------------------------------------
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
    highlight_srgb=None,
    ao_tint_srgb=None,
    roughness=0.62,
    metallic=0.0,
    noise_scale=8.0,
    noise_mix=0.14,
    ao_strength=0.26,
    ao_dist=0.35,
    bump_strength=0.0,
    bump_scale=22.0,
    bark_grain=False,
    knit_grain=False,
    z_grad_range=None,
    z_grad_top_srgb=None,
    top_sun_strength=0.0,
):
    """Create a vibrant, painterly stylized PBR material that self-bakes cleanly in Cycles."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    c1 = srgb_to_linear(color_srgb)
    c2 = srgb_to_linear(color2_srgb) if color2_srgb else (
        c1[0] * 0.84, c1[1] * 0.82, c1[2] * 0.80, 1.0
    )

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    if bark_grain:
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (4.5, 4.5, 0.85)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 5.0
        tex.inputs["Roughness"].default_value = 0.58
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    elif knit_grain:
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (2.0, 2.0, 5.5)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 4.0
        tex.inputs["Roughness"].default_value = 0.55
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    else:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 3.5
        tex.inputs["Roughness"].default_value = 0.52
        nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])

    # Painterly color breakup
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
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        mrz = nt.nodes.new("ShaderNodeMapRange")
        mrz.clamp = True
        mrz.inputs["From Min"].default_value = z_grad_range[0]
        mrz.inputs["From Max"].default_value = z_grad_range[1]
        mrz.inputs["To Min"].default_value = 0.0
        mrz.inputs["To Max"].default_value = 1.0
        nt.links.new(sep.outputs["Z"], mrz.inputs["Value"])
        mix_z = nt.nodes.new("ShaderNodeMix")
        mix_z.data_type = "RGBA"
        nt.links.new(mrz.outputs["Result"], mix_z.inputs["Factor"])
        nt.links.new(cur_col, mix_z.inputs[6])
        mix_z.inputs[7].default_value = srgb_to_linear(z_grad_top_srgb)
        cur_col = mix_z.outputs[2]

    # Optional sunlit top-facing highlight (world Normal Z)
    if top_sun_strength > 0.0 and highlight_srgb is not None:
        sepn = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sepn.inputs["Vector"])
        mrn = nt.nodes.new("ShaderNodeMapRange")
        mrn.clamp = True
        mrn.inputs["From Min"].default_value = 0.12
        mrn.inputs["From Max"].default_value = 0.90
        mrn.inputs["To Min"].default_value = 0.0
        mrn.inputs["To Max"].default_value = top_sun_strength
        nt.links.new(sepn.outputs["Z"], mrn.inputs["Value"])
        mix_hi = nt.nodes.new("ShaderNodeMix")
        mix_hi.data_type = "RGBA"
        nt.links.new(mrn.outputs["Result"], mix_hi.inputs["Factor"])
        nt.links.new(cur_col, mix_hi.inputs[6])
        mix_hi.inputs[7].default_value = srgb_to_linear(highlight_srgb)
        cur_col = mix_hi.outputs[2]

    # Crevice AO baked right into BaseColor (with optional custom tint for crisp blue snow shadows!)
    if ao_strength > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 12
        ao.inputs["Distance"].default_value = ao_dist
        if ao_tint_srgb is not None:
            dark_col = srgb_to_linear(ao_tint_srgb)
        else:
            dark_col = (c1[0] * 0.42, c1[1] * 0.44, c1[2] * 0.48, 1.0)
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
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(cur_col, bsdf.inputs["Base Color"])

    # Soft roughness breakup
    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.inputs["From Min"].default_value = 0.25
    mr_r.inputs["From Max"].default_value = 0.75
    mr_r.inputs["To Min"].default_value = max(0.06, roughness - 0.05)
    mr_r.inputs["To Max"].default_value = min(0.95, roughness + 0.05)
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
        elif knit_grain:
            mpb = nt.nodes.new("ShaderNodeMapping")
            mpb.inputs["Scale"].default_value = (2.5, 2.5, 7.0)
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
    """Festive, vibrant stylized Christmas PBR palette matching Happy Pig Farm."""
    return {
        # Crisp bright snow with cool ice-blue crevices & pure white sunlit crest
        "snow_drift": make_stylized_mat(
            "Mat_SnowDrift",
            (0.86, 0.93, 1.00),
            (0.74, 0.86, 0.98),
            highlight_srgb=(1.00, 1.00, 1.00),
            ao_tint_srgb=(0.54, 0.72, 0.94),
            roughness=0.50,
            noise_scale=2.8,
            noise_mix=0.16,
            ao_strength=0.48,
            ao_dist=0.65,
            bump_strength=0.035,
            bump_scale=16.0,
            z_grad_range=(0.0, 0.62),
            z_grad_top_srgb=(0.985, 0.995, 1.00),
            top_sun_strength=0.52,
        ),
        "snow_body": make_stylized_mat(
            "Mat_SnowBody",
            (0.94, 0.97, 1.00),
            (0.86, 0.92, 0.99),
            highlight_srgb=(1.00, 1.00, 1.00),
            ao_tint_srgb=(0.66, 0.80, 0.96),
            roughness=0.54,
            noise_scale=6.5,
            noise_mix=0.10,
            ao_strength=0.45,
            ao_dist=0.32,
            bump_strength=0.035,
            bump_scale=24.0,
            top_sun_strength=0.42,
        ),
        # Evergreen wreath pine & holly
        "wreath_pine_deep": make_stylized_mat(
            "Mat_WreathPineDeep",
            (0.07, 0.40, 0.21),
            (0.04, 0.30, 0.16),
            highlight_srgb=(0.18, 0.60, 0.32),
            roughness=0.60,
            noise_scale=12.0,
            noise_mix=0.14,
            ao_strength=0.42,
            ao_dist=0.18,
            bump_strength=0.07,
            bump_scale=28.0,
            top_sun_strength=0.34,
        ),
        "wreath_pine_bright": make_stylized_mat(
            "Mat_WreathPineBright",
            (0.12, 0.54, 0.28),
            (0.08, 0.42, 0.21),
            highlight_srgb=(0.28, 0.74, 0.38),
            roughness=0.56,
            noise_scale=12.0,
            noise_mix=0.14,
            ao_strength=0.36,
            ao_dist=0.18,
            bump_strength=0.06,
            bump_scale=26.0,
            top_sun_strength=0.38,
        ),
        "holly_leaf": make_stylized_mat(
            "Mat_HollyLeaf",
            (0.10, 0.56, 0.22),
            (0.06, 0.42, 0.15),
            highlight_srgb=(0.28, 0.78, 0.32),
            roughness=0.32,
            noise_scale=18.0,
            noise_mix=0.10,
            ao_strength=0.25,
            ao_dist=0.10,
            top_sun_strength=0.32,
        ),
        # Glossy festive red ribbon / berries
        "festive_red_gloss": make_stylized_mat(
            "Mat_FestiveRedGloss",
            (0.90, 0.08, 0.12),
            (0.70, 0.04, 0.08),
            highlight_srgb=(1.00, 0.28, 0.24),
            roughness=0.20,
            noise_scale=14.0,
            noise_mix=0.08,
            ao_strength=0.32,
            ao_dist=0.16,
            top_sun_strength=0.28,
        ),
        # Candy cane glossy peppermint stripes
        "candy_red": make_stylized_mat(
            "Mat_CandyRed",
            (0.94, 0.06, 0.10),
            (0.76, 0.03, 0.07),
            highlight_srgb=(1.00, 0.26, 0.22),
            roughness=0.14,
            noise_scale=16.0,
            noise_mix=0.06,
            ao_strength=0.24,
            ao_dist=0.16,
            top_sun_strength=0.24,
        ),
        "candy_white": make_stylized_mat(
            "Mat_CandyWhite",
            (0.99, 0.985, 0.97),
            (0.94, 0.94, 0.96),
            highlight_srgb=(1.00, 1.00, 1.00),
            ao_tint_srgb=(0.74, 0.80, 0.90),
            roughness=0.15,
            noise_scale=16.0,
            noise_mix=0.05,
            ao_strength=0.26,
            ao_dist=0.16,
            top_sun_strength=0.24,
        ),
        # Metallic holiday gold baubles & trim
        "gold_ornament": make_stylized_mat(
            "Mat_GoldOrnament",
            (0.98, 0.77, 0.22),
            (0.84, 0.58, 0.11),
            highlight_srgb=(1.00, 0.92, 0.48),
            roughness=0.20,
            metallic=0.86,
            noise_scale=16.0,
            noise_mix=0.08,
            ao_strength=0.26,
            ao_dist=0.14,
            top_sun_strength=0.24,
        ),
        # Warm wood for candy cane collar & snowman twig arms
        "wood_warm": make_stylized_mat(
            "Mat_WoodWarm",
            (0.50, 0.29, 0.15),
            (0.35, 0.19, 0.09),
            highlight_srgb=(0.66, 0.42, 0.24),
            roughness=0.74,
            noise_scale=10.0,
            noise_mix=0.18,
            ao_strength=0.38,
            ao_dist=0.24,
            bump_strength=0.14,
            bump_scale=20.0,
            bark_grain=True,
            top_sun_strength=0.18,
        ),
        # Snowman cozy knit red scarf & cream trim
        "scarf_red": make_stylized_mat(
            "Mat_ScarfRed",
            (0.86, 0.11, 0.15),
            (0.66, 0.06, 0.10),
            highlight_srgb=(0.98, 0.28, 0.28),
            roughness=0.82,
            noise_scale=18.0,
            noise_mix=0.14,
            ao_strength=0.38,
            ao_dist=0.20,
            bump_strength=0.14,
            bump_scale=32.0,
            knit_grain=True,
            top_sun_strength=0.22,
        ),
        "scarf_cream": make_stylized_mat(
            "Mat_ScarfCream",
            (0.98, 0.94, 0.84),
            (0.88, 0.82, 0.70),
            highlight_srgb=(1.00, 0.99, 0.94),
            ao_tint_srgb=(0.74, 0.68, 0.58),
            roughness=0.80,
            noise_scale=18.0,
            noise_mix=0.10,
            ao_strength=0.30,
            ao_dist=0.16,
            bump_strength=0.10,
            bump_scale=30.0,
            knit_grain=True,
            top_sun_strength=0.20,
        ),
        # Snowman top hat, carrot, coal, rosy cheeks
        "tophat_black": make_stylized_mat(
            "Mat_TophatBlack",
            (0.12, 0.13, 0.18),
            (0.07, 0.08, 0.12),
            highlight_srgb=(0.26, 0.29, 0.38),
            ao_tint_srgb=(0.04, 0.04, 0.06),
            roughness=0.60,
            noise_scale=14.0,
            noise_mix=0.12,
            ao_strength=0.32,
            ao_dist=0.18,
            top_sun_strength=0.26,
        ),
        "carrot_orange": make_stylized_mat(
            "Mat_CarrotOrange",
            (0.98, 0.44, 0.05),
            (0.82, 0.28, 0.02),
            highlight_srgb=(1.00, 0.66, 0.22),
            roughness=0.46,
            noise_scale=20.0,
            noise_mix=0.14,
            ao_strength=0.26,
            ao_dist=0.10,
            bump_strength=0.07,
            bump_scale=36.0,
            top_sun_strength=0.30,
        ),
        "coal_gloss": make_stylized_mat(
            "Mat_CoalGloss",
            (0.09, 0.10, 0.13),
            (0.05, 0.05, 0.08),
            highlight_srgb=(0.28, 0.30, 0.36),
            ao_tint_srgb=(0.03, 0.03, 0.04),
            roughness=0.24,
            noise_scale=22.0,
            noise_mix=0.10,
            ao_strength=0.20,
            ao_dist=0.08,
            top_sun_strength=0.26,
        ),
        "cheek_pink": make_stylized_mat(
            "Mat_CheekPink",
            (0.99, 0.56, 0.65),
            (0.94, 0.44, 0.54),
            highlight_srgb=(1.00, 0.74, 0.80),
            ao_tint_srgb=(0.82, 0.40, 0.48),
            roughness=0.62,
            noise_scale=20.0,
            noise_mix=0.06,
            ao_strength=0.14,
            ao_dist=0.08,
            top_sun_strength=0.18,
        ),
        # Gift box wraps & ribbons
        "gift_ruby": make_stylized_mat(
            "Mat_GiftRuby",
            (0.88, 0.09, 0.15),
            (0.68, 0.05, 0.09),
            highlight_srgb=(1.00, 0.28, 0.30),
            roughness=0.34,
            noise_scale=10.0,
            noise_mix=0.10,
            ao_strength=0.34,
            ao_dist=0.24,
            top_sun_strength=0.28,
        ),
        "gift_emerald": make_stylized_mat(
            "Mat_GiftEmerald",
            (0.08, 0.58, 0.30),
            (0.05, 0.43, 0.21),
            highlight_srgb=(0.22, 0.78, 0.42),
            roughness=0.34,
            noise_scale=10.0,
            noise_mix=0.10,
            ao_strength=0.34,
            ao_dist=0.24,
            top_sun_strength=0.28,
        ),
        "gift_sky": make_stylized_mat(
            "Mat_GiftSky",
            (0.18, 0.64, 0.95),
            (0.11, 0.48, 0.80),
            highlight_srgb=(0.44, 0.84, 1.00),
            roughness=0.32,
            noise_scale=10.0,
            noise_mix=0.10,
            ao_strength=0.32,
            ao_dist=0.24,
            top_sun_strength=0.30,
        ),
        "ribbon_cream": make_stylized_mat(
            "Mat_RibbonCream",
            (0.99, 0.95, 0.84),
            (0.90, 0.84, 0.70),
            highlight_srgb=(1.00, 0.99, 0.94),
            ao_tint_srgb=(0.74, 0.68, 0.58),
            roughness=0.28,
            noise_scale=14.0,
            noise_mix=0.06,
            ao_strength=0.28,
            ao_dist=0.18,
            top_sun_strength=0.24,
        ),
        "ribbon_gold": make_stylized_mat(
            "Mat_RibbonGold",
            (0.98, 0.78, 0.24),
            (0.84, 0.60, 0.12),
            highlight_srgb=(1.00, 0.92, 0.50),
            roughness=0.22,
            metallic=0.72,
            noise_scale=14.0,
            noise_mix=0.08,
            ao_strength=0.28,
            ao_dist=0.18,
            top_sun_strength=0.24,
        ),
    }


# ---- Clean BMesh Primitive & Stylized Builders ------------------------------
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

    def _add_subbm(self, sub, mat_key, matrix=None, smooth=True, face_mat_map=None):
        """Merge a closed watertight BMesh into self.bm.
        If face_mat_map is provided, it maps sub-face index -> mat_key.
        """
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

        sub.verts.ensure_lookup_table()
        sub.faces.ensure_lookup_table()
        default_mid = self._mid(mat_key) if mat_key is not None else 0

        vmap = {}
        for v in sub.verts:
            vmap[v.index] = self.bm.verts.new(v.co)
        for fi, f in enumerate(sub.faces):
            try:
                nf = self.bm.faces.new([vmap[v.index] for v in f.verts])
                if face_mat_map is not None and fi in face_mat_map:
                    nf.material_index = self._mid(face_mat_map[fi])
                else:
                    nf.material_index = default_mid
                nf.smooth = smooth
            except ValueError:
                pass
        sub.free()

    def add_lathe(self, profile_rz, segs=16, loc=(0, 0, 0), rot=(0, 0, 0), mat="wood_warm", smooth=True, r_mod_fn=None):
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
        flat_start_z=None,
        mat="wood_warm",
        smooth=True,
        aspect_uv=(1.0, 1.0),
    ):
        """Watertight curved organic tube with per-point radii and optional elliptical cross-section."""
        pts = [Vector(p) for p in points]
        n = len(pts)
        assert n == len(radii) and n >= 2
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

            r_base = radii[i]
            ring = []
            for k in range(segs):
                ang = math.tau * k / segs
                p = pts[i] + (u * (math.cos(ang) * aspect_uv[0]) + v * (math.sin(ang) * aspect_uv[1])) * r_base
                if i == 0 and flat_start_z is not None:
                    p.z = flat_start_z
                ring.append(sub.verts.new(p))
            rings.append(ring)

        for i in range(n - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([r0[k], r0[k2], r1[k2], r1[k]])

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

    def add_quad_sphere(
        self,
        radius,
        scale=(1.0, 1.0, 1.0),
        loc=(0, 0, 0),
        rot=(0, 0, 0),
        grid_div=6,
        billow_amp=0.0,
        flat_bottom_z=None,
        seed=0,
        mat="snow_body",
        smooth=True,
    ):
        """Smooth quad-sphere (no pole pinching!) with optional subtle organic puffiness and flat ground base."""
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=2.0)
        bmesh.ops.subdivide_edges(sub, edges=sub.edges[:], cuts=grid_div - 1, use_grid_fill=True)

        waves = []
        if billow_amp > 0.0:
            rng = random.Random(seed)
            for _ in range(4):
                d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
                if d.length < 1e-4:
                    d = Vector((1, 0, 0))
                d.normalize()
                waves.append((d, rng.uniform(2.0, 3.4), rng.uniform(0.0, math.tau)))

        for v in sub.verts:
            nrm = v.co.normalized()
            disp = 0.0
            if waves:
                for d, freq, phase in waves:
                    disp += math.sin(nrm.dot(d) * freq + phase)
                disp /= len(waves)
            r = radius * (1.0 + billow_amp * disp)
            p = nrm * r
            v.co = Vector((p.x * scale[0], p.y * scale[1], p.z * scale[2]))

        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(sub, matrix=mat4, verts=sub.verts[:])

        if flat_bottom_z is not None:
            for v in sub.verts:
                if v.co.z < flat_bottom_z:
                    v.co.z = flat_bottom_z

        self._add_subbm(sub, mat, None, smooth=smooth)

    def add_beveled_box(
        self,
        size=(0.5, 0.5, 0.5),
        bevel_width=0.025,
        bevel_segs=2,
        loc=(0, 0, 0),
        rot=(0, 0, 0),
        mat="gift_ruby",
        smooth=True,
    ):
        """Chunky stylized beveled box centered at loc (with bottom at loc.z - size.z/2)."""
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=1.0)
        bmesh.ops.scale(sub, vec=size, verts=sub.verts[:])
        bmesh.ops.bevel(
            sub,
            geom=sub.edges[:],
            offset=bevel_width,
            segments=bevel_segs,
            profile=0.55,
            affect="EDGES",
            clamp_overlap=True,
        )
        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=smooth)

    def add_uv_sphere(self, radius, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), u_segs=10, v_segs=6, mat="gold_ornament", smooth=True):
        sub = bmesh.new()
        bmesh.ops.create_uvsphere(sub, u_segments=u_segs, v_segments=v_segs, radius=radius)
        bmesh.ops.scale(sub, vec=scale, verts=sub.verts[:])
        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=smooth)

    def add_holly_cluster(self, loc, rot, scale=1.0):
        """Cute pair of glossy sculpted holly leaves + 3 plump glossy red berries."""
        base_m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()

        # 2 scalloped stylized holly leaves fanning outward
        for side in (-1.0, 1.0):
            sub = bmesh.new()
            bmesh.ops.create_uvsphere(sub, u_segments=6, v_segments=4, radius=0.052 * scale)
            for v in sub.verts:
                # Pointed leaf silhouette with subtle holly scallop
                p = v.co
                ang = math.atan2(p.y, p.x)
                scallop = 1.0 + 0.14 * math.cos(3.0 * ang)
                v.co = Vector((
                    p.x * 1.48 * scallop,
                    p.y * 0.78 * scallop,
                    p.z * 0.24 + 0.012 * scale * (1.0 - min(1.0, abs(p.y) / (0.05 * scale + 1e-5))),
                ))
            lm = (
                base_m
                @ Matrix.Translation((side * 0.068 * scale, -0.008 * scale, 0.012 * scale))
                @ Euler((0.18, -side * 0.26, side * 0.58), "XYZ").to_matrix().to_4x4()
            )
            self._add_subbm(sub, "holly_leaf", lm, smooth=True)

        # 3 plump glossy red holly berries nestled in the center
        berry_offsets = [
            (0.000, -0.026,  0.016),
            (-0.022, -0.020, -0.014),
            (0.022, -0.020, -0.014),
        ]
        for bx, by, bz in berry_offsets:
            sub_b = bmesh.new()
            bmesh.ops.create_uvsphere(sub_b, u_segments=6, v_segments=4, radius=0.024 * scale)
            bm_m = base_m @ Matrix.Translation((bx * scale, by * scale, bz * scale))
            self._add_subbm(sub_b, "festive_red_gloss", bm_m, smooth=True)

    def add_puffed_bow_loop(self, base_m, side=1.0, length=0.16, width=0.085, thick=0.036, tilt_y=0.0, lift_z=0.04, mat="festive_red_gloss", segs_u=14, segs_v=8):
        """Watertight plump cartoon ribbon loop pinched cleanly at the knot and puffing outward."""
        sub = bmesh.new()
        rings = []
        for i in range(segs_u):
            t = i / (segs_u - 1)  # 0..1 around the teardrop loop
            # Closed smooth teardrop centerline in local XZ, cleanly separated top-to-bottom at knot!
            ang = math.pi * t
            s = math.sin(ang)
            # Separate entry (t=0) and exit (t=1) cleanly in Z and Y so loop never self-overlaps!
            sep_z = -0.022 * math.cos(ang) * (1.0 - 0.5 * s)
            sep_y =  0.012 * math.cos(ang) * (1.0 - 0.5 * s)
            cx = side * length * (s ** 0.78)
            cz = lift_z * math.sin(math.tau * t) * 0.55 + lift_z * 0.55 * s + sep_z
            cy = -thick * 0.45 * s + tilt_y * s + sep_y

            # Local ribbon width & thickness taper tightly near knot (t=0,1) and puff wide at apex (t=0.5)
            puff = 0.28 + 0.72 * (s ** 0.65)
            rw = width * puff
            rt = thick * (0.45 + 0.55 * s)

            # Approximate tangent along centerline
            dt = 1e-3
            t2 = min(1.0, t + dt)
            t1 = max(0.0, t - dt)
            a2, a1 = math.pi * t2, math.pi * t1
            s2, s1 = math.sin(a2), math.sin(a1)
            p2 = Vector((
                side * length * (s2 ** 0.78),
                -thick * 0.45 * s2 + tilt_y * s2 + 0.012 * math.cos(a2) * (1.0 - 0.5 * s2),
                lift_z * math.sin(math.tau * t2) * 0.55 + lift_z * 0.55 * s2 - 0.022 * math.cos(a2) * (1.0 - 0.5 * s2),
            ))
            p1 = Vector((
                side * length * (s1 ** 0.78),
                -thick * 0.45 * s1 + tilt_y * s1 + 0.012 * math.cos(a1) * (1.0 - 0.5 * s1),
                lift_z * math.sin(math.tau * t1) * 0.55 + lift_z * 0.55 * s1 - 0.022 * math.cos(a1) * (1.0 - 0.5 * s1),
            ))
            tang = (p2 - p1).normalized()
            # Keep ribbon broad axis mostly aligned along Y/Z face so bow looks full from front
            ref = Vector((0.0, 1.0, 0.0))
            u_vec = tang.cross(ref)
            if u_vec.length < 1e-4:
                u_vec = Vector((0.0, 0.0, 1.0))
            else:
                u_vec.normalize()
            v_vec = tang.cross(u_vec).normalized()

            center = Vector((cx, cy, cz))
            ring = []
            for k in range(segs_v):
                ka = math.tau * k / segs_v
                # Soft pillowy rounded rectangle ribbon cross-section
                cu, cv = math.cos(ka), math.sin(ka)
                pt = center + u_vec * (cu * rw * 0.5) + v_vec * (cv * rt * 0.5)
                ring.append(sub.verts.new(pt))
            rings.append(ring)

        for i in range(segs_u - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(segs_v):
                k2 = (k + 1) % segs_v
                sub.faces.new([r0[k], r0[k2], r1[k2], r1[k]])

        # Cap both ends cleanly at their separated entry/exit centers inside the knot
        c0 = sub.verts.new((0.0,  0.012, -0.022))
        c1 = sub.verts.new((0.0, -0.012,  0.022))
        for k in range(segs_v):
            k2 = (k + 1) % segs_v
            sub.faces.new([rings[0][k2], rings[0][k], c0])
            sub.faces.new([rings[-1][k], rings[-1][k2], c1])

        self._add_subbm(sub, mat, base_m, smooth=True)

    def add_ribbon_tail(self, base_m, pts, widths, thick=0.022, mat="festive_red_gloss"):
        """Watertight chunky ribbon tail with cute soft-beveled end along a 3D curve."""
        vpts = [Vector(p) for p in pts]
        n = len(vpts)
        sub = bmesh.new()
        rings = []
        segs = 6  # hexagonal soft pillowy ribbon cross-section
        for i in range(n):
            if i == 0:
                t = (vpts[1] - vpts[0]).normalized()
            elif i == n - 1:
                t = (vpts[-1] - vpts[-2]).normalized()
            else:
                t = (vpts[i + 1] - vpts[i - 1]).normalized()
            # Keep ribbon face facing roughly -Y (front) or +Z (top) depending on orientation
            ref = Vector((0.0, -1.0, 0.0))
            if abs(t.dot(ref)) > 0.9:
                ref = Vector((0.0, 0.0, 1.0))
            w_dir = t.cross(ref).normalized()
            th_dir = w_dir.cross(t).normalized()

            w = widths[i] * 0.5
            th = thick * 0.5
            ring = []
            for k in range(segs):
                ka = math.tau * k / segs
                ring.append(sub.verts.new(vpts[i] + w_dir * (math.cos(ka) * w) + th_dir * (math.sin(ka) * th)))
            rings.append(ring)

        for i in range(n - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([r0[k], r0[k2], r1[k2], r1[k]])

        t0 = (vpts[1] - vpts[0]).normalized()
        t1 = (vpts[-1] - vpts[-2]).normalized()
        c0 = sub.verts.new(vpts[0] - t0 * (thick * 0.3))
        c1 = sub.verts.new(vpts[-1] + t1 * (thick * 0.35))
        for k in range(segs):
            k2 = (k + 1) % segs
            sub.faces.new([rings[0][k2], rings[0][k], c0])
            sub.faces.new([rings[-1][k], rings[-1][k2], c1])

        self._add_subbm(sub, mat, base_m, smooth=True)

    def finalize(self, ground_to_zero=True):
        degen = [f for f in self.bm.faces if f.calc_area() < 1e-9]
        if degen:
            bmesh.ops.delete(self.bm, geom=degen, context="FACES")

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
# ASSET 1: SM_SnowDriftMound
# Target: ~16.0 W x 9.0 D x 3.2 H studs -> Blender 4.48 x 2.52 x 0.896 m
# Budget: <= 1,800 tris
# Soft organic multi-lobed sculpted snowdrift pillow tapering smoothly to Z=0.
# =============================================================================
def build_snow_drift_mound(mats):
    pb = PartBuilder("SM_SnowDriftMound", mats)

    sub = bmesh.new()
    n_rings = 10
    n_segs = 38

    rx_base = 2.18
    ry_base = 1.18

    def boundary_xy(ang):
        # Organic 3-lobed snowdrift footprint (wider along X, gentle curves along Y)
        lobe = (
            1.0
            + 0.055 * math.cos(2.0 * ang - 0.35)
            + 0.075 * math.cos(3.0 * ang + 0.55)
            + 0.035 * math.sin(ang - 0.4)
        )
        return rx_base * lobe * math.cos(ang), ry_base * lobe * math.sin(ang)

    def drift_height(x, y, u):
        """Smooth multi-lobed pillowy snow height field tapering cleanly to Z=0 at u=1."""
        # 3 distinct plump overlapping snowdrift pillow peaks with cozy sculpted valleys
        p1 = 0.90 * math.exp(-(((x + 0.42) / 1.25) ** 2 + ((y - 0.05) / 0.80) ** 2))
        p2 = 0.72 * math.exp(-(((x - 1.15) / 0.94) ** 2 + ((y + 0.12) / 0.68) ** 2))
        p3 = 0.54 * math.exp(-(((x + 1.48) / 0.80) ** 2 + ((y + 0.24) / 0.62) ** 2))
        p4 = 0.34 * math.exp(-(((x - 0.18) / 0.85) ** 2 + ((y + 0.44) / 0.52) ** 2))
        raw = max(p1, p2 * 0.94 + p1 * 0.16, p3 * 0.94 + p1 * 0.16) + 0.18 * p4

        # Subtle wind-sculpted snow ripple
        ripple = 0.028 * math.sin(x * 2.1 + y * 1.4) * (1.0 - u)

        # Smooth envelope that keeps crest plush and tapers gracefully to Z=0 at rim
        env = max(0.0, 1.0 - (u ** 2.25)) ** 1.10
        return max(0.0, (raw + ripple) * env)

    # Center apex vertex
    z_center = drift_height(0.0, 0.0, 0.0)
    v_top_center = sub.verts.new((0.0, 0.0, z_center))

    rings = []
    # Smooth radial spacing with tighter loops near outer rim for pillowy edge roll
    u_vals = [0.12, 0.24, 0.37, 0.50, 0.63, 0.75, 0.85, 0.93, 0.985, 1.0]
    for ri, u in enumerate(u_vals):
        ring = []
        for k in range(n_segs):
            ang = math.tau * k / n_segs
            bx, by = boundary_xy(ang)
            x, y = bx * u, by * u
            z = 0.0 if ri == len(u_vals) - 1 else drift_height(x, y, u)
            ring.append(sub.verts.new((x, y, z)))
        rings.append(ring)

    # Normalize exact peak height to 0.896 m (3.2 studs) and exact X/Y span to 4.48 x 2.52 m
    xs = [v.co.x for v in sub.verts]
    ys = [v.co.y for v in sub.verts]
    zs = [v.co.z for v in sub.verts]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    sx = (16.0 * STUD) / max(1e-5, max(xs) - min(xs))
    sy = (9.0 * STUD) / max(1e-5, max(ys) - min(ys))
    sz = (3.2 * STUD) / max(1e-5, max(zs))
    for v in sub.verts:
        v.co.x = (v.co.x - cx) * sx
        v.co.y = (v.co.y - cy) * sy
        v.co.z = v.co.z * sz

    # Top center fan
    for k in range(n_segs):
        k2 = (k + 1) % n_segs
        sub.faces.new([v_top_center, rings[0][k], rings[0][k2]])

    # Radial quad strips
    for ri in range(len(rings) - 1):
        a, b = rings[ri], rings[ri + 1]
        for k in range(n_segs):
            k2 = (k + 1) % n_segs
            sub.faces.new([a[k], b[k], b[k2], a[k2]])

    # Watertight flat bottom cap at Z = 0.0 (inner ring + center keeps triangles clean)
    bot_inner = []
    for v in rings[-1]:
        bot_inner.append(sub.verts.new((v.co.x * 0.5, v.co.y * 0.5, 0.0)))
    v_bot_center = sub.verts.new((0.0, 0.0, 0.0))

    outer = rings[-1]
    for k in range(n_segs):
        k2 = (k + 1) % n_segs
        sub.faces.new([outer[k2], bot_inner[k2], bot_inner[k], outer[k]])
        sub.faces.new([bot_inner[k2], v_bot_center, bot_inner[k]])

    pb._add_subbm(sub, "snow_drift", None, smooth=True)
    return pb.finalize(ground_to_zero=True)


# =============================================================================
# ASSET 2: SM_ChristmasWreath
# Target: ~2.6 W x 0.9 D x 2.8 H studs -> Blender 0.728 x 0.252 x 0.784 m
# Budget: <= 3,500 tris
# Lush evergreen pine wreath ring facing -Y with chunky red ribbon bow on top,
# red holly berries, and small gold baubles.
# =============================================================================
def build_christmas_wreath(mats):
    pb = PartBuilder("SM_ChristmasWreath", mats)

    # Ring center in XZ plane facing -Y
    cz = 0.352
    R_maj = 0.248
    r_min_xz = 0.086
    r_min_y = 0.072

    # ---- 1. Sculpted Lush Evergreen Core Torus Ring (XZ plane) --------------
    sub_ring = bmesh.new()
    u_segs = 24
    v_segs = 8
    rings = []
    for i in range(u_segs):
        phi = math.tau * i / u_segs
        # Organic scalloped bough fullness around the ring
        bough_wave = 1.0 + 0.14 * math.cos(12.0 * phi) + 0.05 * math.sin(6.0 * phi)
        c_pt = Vector((R_maj * math.cos(phi), 0.0, cz + R_maj * math.sin(phi)))
        rad_dir = Vector((math.cos(phi), 0.0, math.sin(phi)))
        y_dir = Vector((0.0, 1.0, 0.0))
        ring = []
        for j in range(v_segs):
            th = math.tau * j / v_segs
            # Slight directional bough ridge twist
            ridge = 1.0 + 0.08 * math.cos(3.0 * th + 12.0 * phi)
            pt = (
                c_pt
                + rad_dir * (r_min_xz * bough_wave * ridge * math.cos(th))
                + y_dir * (r_min_y * bough_wave * ridge * math.sin(th))
            )
            ring.append(sub_ring.verts.new(pt))
        rings.append(ring)

    for i in range(u_segs):
        i2 = (i + 1) % u_segs
        r0, r1 = rings[i], rings[i2]
        for j in range(v_segs):
            j2 = (j + 1) % v_segs
            sub_ring.faces.new([r0[j], r1[j], r1[j2], r0[j2]])

    pb._add_subbm(sub_ring, "wreath_pine_deep", None, smooth=True)

    # ---- 2. 12 Plump Stylized Pine Bough Tufts Around the Ring --------------
    n_tufts = 12
    for i in range(n_tufts):
        phi = math.tau * i / n_tufts + 0.12
        # Alternate slightly outward & forward for lush layered stylized look
        layer = (i % 2)
        rad_off = R_maj + (0.042 if layer == 0 else 0.015)
        y_off = -0.028 if layer == 1 else -0.008
        loc = Vector((rad_off * math.cos(phi), y_off, cz + rad_off * math.sin(phi)))

        sub_t = bmesh.new()
        bmesh.ops.create_uvsphere(sub_t, u_segments=6, v_segments=4, radius=0.078)
        for v in sub_t.verts:
            p = v.co
            ang = math.atan2(p.z, p.x)
            # Soft pine-sprig teardrop cushion
            sc = 1.0 + 0.12 * math.cos(3.0 * ang)
            v.co = Vector((p.x * 1.28 * sc, p.y * 0.72, p.z * 0.88 * sc))

        # Orient tuft tangentially around wreath with slight playful outward splay
        rot_y = -(phi + math.pi * 0.5) + (0.24 if layer == 0 else -0.18)
        rot_x = 0.22 if layer == 1 else -0.10
        tm = Matrix.Translation(loc) @ Euler((rot_x, rot_y, 0.0), "XYZ").to_matrix().to_4x4()
        mat_k = "wreath_pine_bright" if layer == 1 else "wreath_pine_deep"
        pb._add_subbm(sub_t, mat_k, tm, smooth=True)

    # ---- 3. Big Chunky Glossy Red Ribbon Bow at Top -------------------------
    bow_center = Vector((0.0, -0.078, cz + R_maj + 0.048))
    bow_m = Matrix.Translation(bow_center)

    # Chunky center ribbon knot
    pb.add_uv_sphere(
        radius=0.048,
        scale=(1.15, 0.82, 1.05),
        loc=bow_center,
        u_segs=8,
        v_segs=5,
        mat="festive_red_gloss",
    )

    # Left & right puffed chunky bow loops
    for side in (-1.0, 1.0):
        pb.add_puffed_bow_loop(
            bow_m,
            side=side,
            length=0.185,
            width=0.108,
            thick=0.046,
            tilt_y=-0.015,
            lift_z=0.055,
            mat="festive_red_gloss",
            segs_u=11,
            segs_v=6,
        )

    # Two cute fluttering ribbon tails draping down front of upper wreath
    tail_l = [
        (-0.015, -0.004, -0.010),
        (-0.058, -0.022, -0.078),
        (-0.088, -0.026, -0.155),
        (-0.115, -0.014, -0.220),
    ]
    tail_r = [
        (0.015, -0.004, -0.010),
        (0.056, -0.024, -0.072),
        (0.094, -0.028, -0.148),
        (0.122, -0.014, -0.205),
    ]
    pb.add_ribbon_tail(bow_m, tail_l, [0.046, 0.062, 0.072, 0.068], thick=0.020, mat="festive_red_gloss")
    pb.add_ribbon_tail(bow_m, tail_r, [0.046, 0.060, 0.070, 0.066], thick=0.020, mat="festive_red_gloss")

    # ---- 4. Small Glossy Gold Baubles Around the Front Face (6) -------------
    bauble_angles_deg = [-45, -15, -135, -165, 22, 158]
    for deg in bauble_angles_deg:
        phi = math.radians(deg)
        r_b = R_maj + 0.008
        loc = Vector((r_b * math.cos(phi), -0.082, cz + r_b * math.sin(phi)))
        pb.add_uv_sphere(radius=0.038, loc=loc, u_segs=8, v_segs=5, mat="gold_ornament")

    # ---- 5. Red Holly Berry & Leaf Clusters Around the Wreath (5) -----------
    holly_angles_deg = [-90, -120, -60, 12, 168]
    for deg in holly_angles_deg:
        phi = math.radians(deg)
        loc = Vector((R_maj * math.cos(phi), -0.084, cz + R_maj * math.sin(phi)))
        # Rotate slightly to follow ring tangent
        pb.add_holly_cluster(loc=loc, rot=(0.0, -(phi + math.pi * 0.5) * 0.35, 0.0), scale=0.88)

    # Extra festive red berry accents tucked on mid-ring
    for deg in [48, 132]:
        phi = math.radians(deg)
        loc = Vector(((R_maj - 0.015) * math.cos(phi), -0.078, cz + (R_maj - 0.015) * math.sin(phi)))
        pb.add_uv_sphere(radius=0.024, loc=loc, u_segs=6, v_segs=4, mat="festive_red_gloss")

    ob = pb.finalize(ground_to_zero=True)

    # Gently verify and fine-tune exact dimensions to ~2.6 x 0.9 x 2.8 studs
    # (target: 0.728 x 0.252 x 0.784 m) without distorting proportions
    dims = ob.dimensions
    target_w = 2.6 * STUD
    target_h = 2.8 * STUD
    sx = target_w / max(1e-5, dims.x)
    sz = target_h / max(1e-5, dims.z)
    # Uniformly scale X/Z close to target and keep Y right near 0.9 studs (0.252 m)
    sy = min(1.08, max(0.85, (0.9 * STUD) / max(1e-5, dims.y)))
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts[:])
    min_z = min(v.co.z for v in bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, -min_z), verts=bm.verts[:])
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    return ob


# =============================================================================
# ASSET 3: SM_CandyCanePost
# Target: ~1.8 W x 1.8 D x 5.2 H studs -> Blender 0.504 x 0.504 x 1.456 m
# Budget: <= 1,800 tris
# Chunky glossy red-and-white spiral-striped candy cane emerging from a small
# rounded snowy wood base collar.
# =============================================================================
def build_candy_cane_post(mats):
    pb = PartBuilder("SM_CandyCanePost", mats)

    # ---- 1. Warm Rounded Wooden Base Collar (Z = 0.0 to 0.16 m) -------------
    collar_profile = [
        (0.000, 0.000),
        (0.240, 0.000),
        (0.254, 0.028),
        (0.248, 0.105),
        (0.222, 0.145),
        (0.175, 0.165),
        (0.000, 0.165),
    ]
    pb.add_lathe(collar_profile, segs=16, loc=(0.0, 0.0, 0.0), mat="wood_warm", smooth=True)

    # ---- 2. Soft Puffy Rounded Snow Cap Draped Over Top of Wood Collar ------
    snow_profile = [
        (0.000, 0.105),
        (0.228, 0.105),
        (0.242, 0.132),
        (0.220, 0.175),
        (0.168, 0.215),
        (0.105, 0.242),
        (0.055, 0.252),
        (0.000, 0.252),
    ]

    def snow_mod(ang, ri, r, z):
        if ri in (1, 2, 3):
            w = 1.0 + 0.055 * math.cos(5.0 * ang + 0.4) + 0.025 * math.sin(3.0 * ang - 0.8)
            dz = -0.024 * (0.5 + 0.5 * math.cos(5.0 * ang + 0.4)) if ri in (1, 2) else 0.0
            return r * w, max(0.072, z + dz)
        return r, z

    pb.add_lathe(snow_profile, segs=16, loc=(0.0, 0.0, 0.0), mat="snow_body", smooth=True, r_mod_fn=snow_mod)

    # ---- 3. Chunky Spiral-Striped Glossy Candy Cane (J-hook in XZ plane!) ---
    # Centerline: shaft at x = -0.065, curves smoothly right (+X) over top at Z = 1.456 m!
    r_cane = 0.072
    r_hook = 0.145
    x_shaft = -0.072
    z_hook_start = 1.456 - r_hook - r_cane  # = 1.239 m -> exact top at 1.456 m (5.2 studs!)

    pts = []
    # Straight shaft: 14 segments from Z = 0.08 to z_hook_start
    n_straight = 13
    for i in range(n_straight):
        t = i / n_straight
        z = 0.08 + t * (z_hook_start - 0.08)
        pts.append(Vector((x_shaft, 0.0, z)))

    # 180-degree smooth semicircle J-hook
    cx_hook = x_shaft + r_hook  # = +0.073
    n_arc = 14
    for i in range(n_arc + 1):
        ang = math.pi - math.pi * (i / n_arc)  # pi -> 0
        px = cx_hook + r_hook * math.cos(ang)
        pz = z_hook_start + r_hook * math.sin(ang)
        pts.append(Vector((px, 0.0, pz)))

    # Short downward tip tail
    for dz in (0.045, 0.095, 0.145):
        pts.append(Vector((cx_hook + r_hook, 0.0, z_hook_start - dz)))

    # Compute cumulative arc length along centerline for constant-pitch helix spiral!
    arc_s = [0.0]
    for i in range(1, len(pts)):
        arc_s.append(arc_s[-1] + (pts[i] - pts[i - 1]).length)

    sub_cane = bmesh.new()
    segs = 16  # 2-start peppermint spiral: 5 white + 3 red + 5 white + 3 red = 16!
    twist_rate = math.tau / 0.44  # full 360 deg spiral every 0.44 m (chunky bold stripes!)

    rings = []
    # Fixed reference frame since the entire cane lies in XZ plane (Y is constant normal!)
    y_axis = Vector((0.0, 1.0, 0.0))
    for i, p in enumerate(pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        # Local X-Z normal perpendicular to tangent
        n_xz = y_axis.cross(tang).normalized()
        twist = arc_s[i] * twist_rate

        ring = []
        for k in range(segs):
            ang = math.tau * k / segs + twist
            vpos = p + (n_xz * math.cos(ang) + y_axis * math.sin(ang)) * r_cane
            ring.append(sub_cane.verts.new(vpos))
        rings.append(ring)

    # Rounded hemispherical tip cap (2 stepped rings + pole)
    p_end = pts[-1]
    t_end = (pts[-1] - pts[-2]).normalized()
    n_end = y_axis.cross(t_end).normalized()
    twist_end = arc_s[-1] * twist_rate
    for frac_d, frac_r in ((0.48, 0.85), (0.84, 0.50)):
        ring_cap = []
        twist_c = (arc_s[-1] + r_cane * frac_d) * twist_rate
        for k in range(segs):
            ang = math.tau * k / segs + twist_c
            vpos = p_end + t_end * (r_cane * frac_d) + (n_end * math.cos(ang) + y_axis * math.sin(ang)) * (r_cane * frac_r)
            ring_cap.append(sub_cane.verts.new(vpos))
        rings.append(ring_cap)
    v_tip = sub_cane.verts.new(p_end + t_end * (r_cane * 0.98))

    # Build faces & assign crisp spiral red/white material per quad strip!
    def stripe_mat(k):
        m = k % 8
        return "candy_red" if m < 3 else "candy_white"

    face_mat_map = {}
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            k2 = (k + 1) % segs
            f = sub_cane.faces.new([r0[k], r0[k2], r1[k2], r1[k]])
            face_mat_map[len(sub_cane.faces) - 1] = stripe_mat(k)

    # End tip cap triangles
    last_r = rings[-1]
    for k in range(segs):
        k2 = (k + 1) % segs
        f = sub_cane.faces.new([last_r[k], last_r[k2], v_tip])
        face_mat_map[len(sub_cane.faces) - 1] = stripe_mat(k)

    # Bottom cap inside collar
    v_bot = sub_cane.verts.new((x_shaft, 0.0, 0.08))
    for k in range(segs):
        k2 = (k + 1) % segs
        f = sub_cane.faces.new([rings[0][k2], rings[0][k], v_bot])
        face_mat_map[len(sub_cane.faces) - 1] = "candy_white"

    pb._add_subbm(sub_cane, "candy_white", None, smooth=True, face_mat_map=face_mat_map)

    # ---- 4. Cute Festive Holly Accent Tucked Proudly on Front of Snow Cap ---
    pb.add_holly_cluster(loc=(0.075, -0.185, 0.195), rot=(0.45, 0.12, -0.30), scale=0.88)

    return pb.finalize(ground_to_zero=True)


# =============================================================================
# ASSET 4: SM_CuteSnowman
# Target: ~5.0 W x 4.6 D x 7.2 H studs -> Blender 1.40 x 1.288 x 2.016 m
# Budget: <= 5,500 tris
# Adorable chunky 3-tier snowman: cozy knit red scarf with fluttering tail,
# black top hat with holly berry & red band, orange carrot nose, coal eyes/
# smile/buttons, rosy pink cheeks, and warm wooden twig arms!
# =============================================================================
def build_cute_snowman(mats):
    pb = PartBuilder("SM_CuteSnowman", mats)

    # ---- 1. Soft Cozy Snow Mound Cushion Around Base (Z = 0.0 to 0.16 m) ----
    base_snow = [
        (0.000, 0.000),
        (0.585, 0.000),
        (0.605, 0.042),
        (0.562, 0.095),
        (0.478, 0.142),
        (0.340, 0.168),
        (0.000, 0.168),
    ]

    def base_snow_mod(ang, ri, r, z):
        if ri in (1, 2, 3, 4):
            w = 1.0 + 0.025 * math.cos(5.0 * ang + 0.3) + 0.018 * math.sin(3.0 * ang)
            return r * w, z
        return r, z

    pb.add_lathe(base_snow, segs=28, loc=(0.0, 0.0, 0.0), mat="snow_drift", smooth=True, r_mod_fn=base_snow_mod)

    # ---- 2. Three Plump Stylized Quad-Sphere Snowballs ----------------------
    # Bottom tier (plump, tucked slightly above Z=0 inside base snow cushion so zero coplanar z-fighting!)
    pb.add_quad_sphere(
        radius=0.51,
        scale=(1.02, 0.98, 0.86),
        loc=(0.0, 0.0, 0.43),
        grid_div=6,
        billow_amp=0.025,
        flat_bottom_z=0.022,
        seed=41,
        mat="snow_body",
    )
    # Middle torso tier
    pb.add_quad_sphere(
        radius=0.39,
        scale=(1.02, 0.97, 0.88),
        loc=(0.0, 0.0, 0.98),
        grid_div=6,
        billow_amp=0.024,
        seed=42,
        mat="snow_body",
    )
    # Cute chubby head tier
    pb.add_quad_sphere(
        radius=0.295,
        scale=(1.02, 0.98, 0.92),
        loc=(0.0, -0.01, 1.45),
        grid_div=6,
        billow_amp=0.018,
        seed=43,
        mat="snow_body",
    )

    # ---- 3. Cozy Knit Red Scarf with Knot & Fluttering Tail -----------------
    # Sculpted chunky ribbed knit torus collar around the neck (Z = 1.24 m)
    sub_sc = bmesh.new()
    u_s, v_s = 24, 10
    R_sc = 0.258
    r_sc = 0.068
    sc_rings = []
    for i in range(u_s):
        phi = math.tau * i / u_s
        c_pt = Vector((R_sc * math.cos(phi), -0.008 + R_sc * math.sin(phi), 1.245 + 0.012 * math.sin(phi)))
        rad_d = Vector((math.cos(phi), math.sin(phi), 0.0))
        z_d = Vector((0.0, 0.0, 1.0))
        # Subtle ribbed knit undulation
        rib = 1.0 + 0.055 * math.cos(12.0 * phi)
        ring = []
        for j in range(v_s):
            th = math.tau * j / v_s
            pt = c_pt + rad_d * (r_sc * 1.12 * rib * math.cos(th)) + z_d * (r_sc * 0.92 * rib * math.sin(th))
            ring.append(sub_sc.verts.new(pt))
        sc_rings.append(ring)
    for i in range(u_s):
        i2 = (i + 1) % u_s
        for j in range(v_s):
            j2 = (j + 1) % v_s
            sub_sc.faces.new([sc_rings[i][j], sc_rings[i2][j], sc_rings[i2][j2], sc_rings[i][j2]])
    pb._add_subbm(sub_sc, "scarf_red", None, smooth=True)

    # Plump cozy scarf knot on front-left of neck
    knot_loc = Vector((-0.175, -0.235, 1.215))
    pb.add_uv_sphere(radius=0.068, scale=(1.12, 0.92, 0.96), loc=knot_loc, u_segs=10, v_segs=6, mat="scarf_red")

    # Playful fluttering long tail sweeping out to the left-front (-X, -Y)
    scarf_m = Matrix.Identity(4)
    tail_main = [
        (-0.185, -0.245, 1.195),
        (-0.290, -0.320, 1.105),
        (-0.420, -0.345, 1.040),
        (-0.545, -0.315, 1.005),
        (-0.635, -0.275, 1.020),
    ]
    pb.add_ribbon_tail(scarf_m, tail_main, [0.095, 0.118, 0.132, 0.140, 0.145], thick=0.036, mat="scarf_red")
    # Cozy cream knit stripe band near end of fluttering tail (chunky proud cuff -> 0 z-fighting!)
    stripe_main = [
        (-0.555, -0.312, 1.006),
        (-0.602, -0.290, 1.014),
    ]
    pb.add_ribbon_tail(scarf_m, stripe_main, [0.158, 0.162], thick=0.052, mat="scarf_cream")

    # Second shorter cozy tail draping down front-left chest
    tail_short = [
        (-0.155, -0.255, 1.180),
        (-0.195, -0.355, 1.050),
        (-0.220, -0.390, 0.915),
        (-0.232, -0.382, 0.805),
    ]
    pb.add_ribbon_tail(scarf_m, tail_short, [0.092, 0.112, 0.122, 0.126], thick=0.034, mat="scarf_red")
    stripe_short = [
        (-0.222, -0.388, 0.875),
        (-0.229, -0.384, 0.832),
    ]
    pb.add_ribbon_tail(scarf_m, stripe_short, [0.140, 0.142], thick=0.050, mat="scarf_cream")

    # ---- 4. Adorable Face: Carrot Nose, Coal Eyes, Rosy Cheeks, Coal Smile --
    # Plump stylized orange carrot nose pointing forward (-Y) & slightly up
    carrot_profile = [
        (0.000, 0.000),
        (0.056, 0.010),
        (0.052, 0.055),
        (0.044, 0.105),
        (0.034, 0.158),
        (0.023, 0.205),
        (0.011, 0.242),
        (0.000, 0.256),
    ]
    # Rotate +Z lathe axis to point along -Y (and tilted slightly up by +6 deg)
    pb.add_lathe(
        carrot_profile,
        segs=12,
        loc=(0.0, -0.265, 1.462),
        rot=(math.radians(96.0), 0.0, 0.0),
        mat="carrot_orange",
        smooth=True,
    )

    # Shiny cute coal eyes
    for sx in (-1.0, 1.0):
        pb.add_uv_sphere(
            radius=0.036,
            scale=(1.0, 0.78, 1.08),
            loc=(sx * 0.105, -0.266, 1.545),
            u_segs=8,
            v_segs=6,
            mat="coal_gloss",
        )

    # Soft rosy pink cheeks tucked below/outside eyes
    for sx in (-1.0, 1.0):
        pb.add_uv_sphere(
            radius=0.044,
            scale=(1.22, 0.42, 0.82),
            loc=(sx * 0.168, -0.236, 1.462),
            rot=(0.0, 0.0, sx * 0.48),
            u_segs=8,
            v_segs=5,
            mat="cheek_pink",
        )

    # Cheerful U-shaped 5-pebble coal smile
    smile_pts = [
        (-0.108, -0.252, 1.400),
        (-0.058, -0.276, 1.374),
        (0.000, -0.285, 1.365),
        (0.058, -0.276, 1.374),
        (0.108, -0.252, 1.400),
    ]
    for sp in smile_pts:
        pb.add_uv_sphere(radius=0.020, loc=sp, u_segs=7, v_segs=5, mat="coal_gloss")

    # ---- 5. Three Chunky Coal Buttons Embedded Cleanly Into Front Torso -----
    btn_specs = [
        (0.0, -0.356, 1.08, 0.042),
        (0.0, -0.372, 0.95, 0.044),
        (0.0, -0.326, 0.82, 0.042),
    ]
    for bx, by, bz, br in btn_specs:
        pb.add_uv_sphere(radius=br, scale=(1.05, 0.72, 1.05), loc=(bx, by, bz), u_segs=8, v_segs=6, mat="coal_gloss")

    # ---- 6. Jaunty Black Top Hat with Red Band & Holly Berry ----------------
    hat_loc = Vector((0.028, 0.005, 1.655))
    hat_rot = (math.radians(-6.0), math.radians(10.0), 0.0)
    hat_m = Matrix.Translation(hat_loc) @ Euler(hat_rot, "XYZ").to_matrix().to_4x4()

    # Stylized top hat silhouette (wide rolled brim + playfully flared crown!)
    hat_profile = [
        (0.000, 0.000),
        (0.285, 0.000),
        (0.305, 0.018),
        (0.295, 0.040),
        (0.205, 0.046),
        (0.194, 0.110),
        (0.208, 0.235),
        (0.228, 0.335),
        (0.210, 0.358),
        (0.145, 0.365),
        (0.000, 0.368),
    ]
    pb.add_lathe(hat_profile, segs=20, loc=hat_loc, rot=hat_rot, mat="tophat_black", smooth=True)

    # Glossy red hatband wrapped snugly above brim (distinct bottom/top Z vs hat pole!)
    band_profile = [
        (0.000, 0.045),
        (0.212, 0.045),
        (0.215, 0.068),
        (0.212, 0.104),
        (0.198, 0.112),
        (0.000, 0.112),
    ]
    pb.add_lathe(band_profile, segs=20, loc=hat_loc, rot=hat_rot, mat="festive_red_gloss", smooth=True)

    # Festive holly leaves & glossy berries tucked proudly on front-right of hatband
    holly_hat_local = Vector((0.125, -0.175, 0.082))
    holly_hat_world = hat_m @ holly_hat_local
    pb.add_holly_cluster(loc=holly_hat_world, rot=(0.0, 0.20, 0.55), scale=1.05)

    # ---- 7. Warm Wooden Twig Arms with Cute Branched Fingers ----------------
    # Left arm (-X, waving slightly upward)
    l_arm_pts = [
        (-0.28, 0.00, 1.02),
        (-0.46, -0.04, 1.10),
        (-0.62, -0.07, 1.20),
        (-0.71, -0.09, 1.29),
    ]
    pb.add_tube(l_arm_pts, [0.046, 0.036, 0.028, 0.018], segs=8, mat="wood_warm", smooth=True)
    # Left twig fingers
    pb.add_tube(
        [(-0.59, -0.065, 1.18), (-0.66, -0.08, 1.32)],
        [0.022, 0.012],
        segs=6,
        mat="wood_warm",
        smooth=True,
    )
    pb.add_tube(
        [(-0.60, -0.065, 1.19), (-0.72, -0.10, 1.17)],
        [0.020, 0.011],
        segs=6,
        mat="wood_warm",
        smooth=True,
    )

    # Right arm (+X, cheerful welcoming wave!)
    r_arm_pts = [
        (0.28, 0.00, 1.04),
        (0.47, -0.05, 1.14),
        (0.62, -0.09, 1.28),
        (0.69, -0.11, 1.40),
    ]
    pb.add_tube(r_arm_pts, [0.046, 0.036, 0.028, 0.018], segs=8, mat="wood_warm", smooth=True)
    # Right twig fingers
    pb.add_tube(
        [(0.59, -0.08, 1.25), (0.71, -0.11, 1.26)],
        [0.021, 0.011],
        segs=6,
        mat="wood_warm",
        smooth=True,
    )
    pb.add_tube(
        [(0.61, -0.085, 1.27), (0.62, -0.10, 1.42)],
        [0.020, 0.011],
        segs=6,
        mat="wood_warm",
        smooth=True,
    )

    ob = pb.finalize(ground_to_zero=True)
    # Fine-tune uniform height scaling to exact ~7.2 studs (2.016 m) while keeping natural proportions
    target_h = 7.2 * STUD
    scale_h = target_h / max(1e-5, ob.dimensions.z)
    if abs(scale_h - 1.0) > 0.01:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.scale(bm, vec=(scale_h, scale_h, scale_h), verts=bm.verts[:])
        min_z = min(v.co.z for v in bm.verts)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, -min_z), verts=bm.verts[:])
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()
    return ob


# =============================================================================
# ASSET 5: SM_GiftBoxCluster
# Target: ~5.6 W x 4.6 D x 3.6 H studs -> Blender 1.568 x 1.288 x 1.008 m
# Budget: <= 3,500 tris
# Festive cluster of 3 chunky stylized wrapped Christmas gift boxes:
#   1) Ruby-red with gold ribbon (tall hero)
#   2) Emerald-green with cream ribbon (wide cozy right)
#   3) Sky-blue with red & gold ribbon (cute front-left)
# =============================================================================
def build_gift_box_cluster(mats):
    pb = PartBuilder("SM_GiftBoxCluster", mats)

    def add_gift_box(loc_xy, yaw_deg, size_xyz, box_mat, ribbon_mat, knot_mat=None):
        """Build a chunky beveled stylized present with overhanging lid, crossed ribbons, & 4-loop puffed bow."""
        if knot_mat is None:
            knot_mat = ribbon_mat
        w, d, h = size_xyz
        yaw = math.radians(yaw_deg)
        base_m = Matrix.Translation((loc_xy[0], loc_xy[1], 0.0)) @ Euler((0.0, 0.0, yaw), "XYZ").to_matrix().to_4x4()

        lid_h = min(0.145, h * 0.24)
        body_h = h - lid_h * 0.72
        bev_body = min(0.032, min(w, d) * 0.06)

        # 1. Chunky beveled box body resting cleanly on Z = 0.0
        sub_b = bmesh.new()
        bmesh.ops.create_cube(sub_b, size=1.0)
        bmesh.ops.scale(sub_b, vec=(w, d, body_h), verts=sub_b.verts[:])
        bmesh.ops.bevel(sub_b, geom=sub_b.edges[:], offset=bev_body, segments=2, profile=0.55, affect="EDGES", clamp_overlap=True)
        bmesh.ops.translate(sub_b, vec=(0.0, 0.0, body_h * 0.5), verts=sub_b.verts[:])
        pb._add_subbm(sub_b, box_mat, base_m, smooth=True)

        # 2. Overhanging chunky beveled lid
        lid_w = w + 0.056
        lid_d = d + 0.056
        lid_z_center = h - lid_h * 0.5
        sub_l = bmesh.new()
        bmesh.ops.create_cube(sub_l, size=1.0)
        bmesh.ops.scale(sub_l, vec=(lid_w, lid_d, lid_h), verts=sub_l.verts[:])
        bmesh.ops.bevel(sub_l, geom=sub_l.edges[:], offset=min(0.026, lid_h * 0.22), segments=2, profile=0.55, affect="EDGES", clamp_overlap=True)
        bmesh.ops.translate(sub_l, vec=(0.0, 0.0, lid_z_center), verts=sub_l.verts[:])
        pb._add_subbm(sub_l, box_mat, base_m, smooth=True)

        # 3. Crossed wrapping ribbon bands over body & lid (Y-strap slightly proud of X-strap -> 0 z-fighting!)
        rib_w = min(0.115, min(w, d) * 0.21)
        rib_pad_body = 0.022
        rib_pad_lid = 0.024

        # Ribbon straps along X and Y (body + lid) with clean vertical stagger so zero coplanar faces
        for rx, ry, rz, zc in (
            # Around body along X & Y (bottom raised >= 0.006 above Z=0 so no floor z-fighting either)
            (w + rib_pad_body, rib_w, body_h - 0.024, body_h * 0.5 + 0.004),
            (rib_w, d + rib_pad_body, body_h - 0.016, body_h * 0.5 + 0.006),
            # Around lid along X & Y (Y-strap sits 4mm proud over X-strap!)
            (lid_w + rib_pad_lid, rib_w * 1.04, lid_h + 0.016, lid_z_center + 0.004),
            (rib_w * 1.04, lid_d + rib_pad_lid, lid_h + 0.024, lid_z_center + 0.006),
        ):
            sub_r = bmesh.new()
            bmesh.ops.create_cube(sub_r, size=1.0)
            bmesh.ops.scale(sub_r, vec=(rx, ry, rz), verts=sub_r.verts[:])
            bmesh.ops.bevel(sub_r, geom=sub_r.edges[:], offset=0.009, segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
            bmesh.ops.translate(sub_r, vec=(0.0, 0.0, zc), verts=sub_r.verts[:])
            pb._add_subbm(sub_r, ribbon_mat, base_m, smooth=True)

        # 4. Puffed 4-Loop Stylized Bow on Top of Lid
        bow_z = h + 0.028
        bow_scale = min(w, d) / 0.58
        bow_m = base_m @ Matrix.Translation((0.0, 0.0, bow_z))

        # Plump center knot
        sub_k = bmesh.new()
        bmesh.ops.create_uvsphere(sub_k, u_segments=9, v_segments=5, radius=0.050 * bow_scale)
        bmesh.ops.scale(sub_k, vec=(1.05, 1.05, 0.85), verts=sub_k.verts[:])
        pb._add_subbm(sub_k, knot_mat, bow_m, smooth=True)

        # 4 puffed loops arranged in a joyful X pattern on top of the lid
        loop_angles = [32, 148, -32, -148]
        for li, la in enumerate(loop_angles):
            lm = bow_m @ Euler((0.0, 0.0, math.radians(la)), "XYZ").to_matrix().to_4x4()
            pb.add_puffed_bow_loop(
                lm,
                side=1.0,
                length=0.175 * bow_scale,
                width=0.095 * bow_scale,
                thick=0.048 * bow_scale,
                tilt_y=0.0,
                lift_z=0.115 * bow_scale if li < 2 else 0.095 * bow_scale,
                mat=ribbon_mat,
                segs_u=11,
                segs_v=6,
            )

        # 2 short cute ribbon tails resting playfully across the front of the lid
        for side in (-1.0, 1.0):
            t_pts = [
                (side * 0.02 * bow_scale, -0.01 * bow_scale, 0.01 * bow_scale),
                (side * 0.08 * bow_scale, -0.10 * bow_scale, 0.008 * bow_scale),
                (side * 0.13 * bow_scale, -0.18 * bow_scale, -0.012 * bow_scale),
            ]
            pb.add_ribbon_tail(
                bow_m,
                t_pts,
                [0.044 * bow_scale, 0.062 * bow_scale, 0.066 * bow_scale],
                thick=0.016 * bow_scale,
                mat=ribbon_mat,
            )

    # 1. Tall Hero Ruby-Red Box with Metallic Gold Ribbon (back-left-center)
    add_gift_box(
        loc_xy=(-0.24, 0.23),
        yaw_deg=11.0,
        size_xyz=(0.68, 0.64, 0.80),
        box_mat="gift_ruby",
        ribbon_mat="ribbon_gold",
    )

    # 2. Wide Cozy Emerald-Green Box with Warm Cream Ribbon (right-mid)
    add_gift_box(
        loc_xy=(0.44, 0.02),
        yaw_deg=-15.0,
        size_xyz=(0.66, 0.58, 0.50),
        box_mat="gift_emerald",
        ribbon_mat="ribbon_cream",
    )

    # 3. Cute Plump Sky-Blue Box with Red Ribbon & Gold Center Knot (front-left)
    add_gift_box(
        loc_xy=(-0.36, -0.35),
        yaw_deg=-8.0,
        size_xyz=(0.52, 0.50, 0.43),
        box_mat="gift_sky",
        ribbon_mat="festive_red_gloss",
        knot_mat="ribbon_gold",
    )

    ob = pb.finalize(ground_to_zero=True)

    # Re-center cleanly in X/Y around world origin while keeping bottom at Z = 0.0
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    bmesh.ops.translate(bm, vec=(-cx, -cy, 0.0), verts=bm.verts[:])
    min_z = min(v.co.z for v in bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, -min_z), verts=bm.verts[:])
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    return ob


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


def count_tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def run_asset_pipeline(ob, res=1024, margin_px=8, samples=32):
    """Run exact blender-skills pipeline on a single mesh object (isolated during bake)."""
    tex_dir = os.path.join(KIT_DIR, "textures")
    exp_dir = os.path.join(KIT_DIR, "export")
    os.makedirs(tex_dir, exist_ok=True)
    os.makedirs(exp_dir, exist_ok=True)

    # 1. UV Pack (1024px, margin 8px)
    uv_res = uv_pack.run(objects=[ob.name], method="smart", angle=66.0, res=res, margin_px=margin_px, shape="AABB")

    # Isolate object from all others during Cycles bake so AO never cross-occludes
    hidden_prev = []
    for other in bpy.data.objects:
        if other != ob:
            hidden_prev.append((other, other.hide_render, other.hide_viewport))
            other.hide_render = True
            other.hide_viewport = True

    # 2. Bake Maps (OPTIX GPU, fallback to CPU only if GPU fails/OOM)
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

    # 3. Swap to single baked PBR material
    assign_baked_material(ob, bake_res)

    # 4. QA Check (--profile roblox)
    qa_res = qa_check.run(objects=[ob.name], profile="roblox")

    # 5. Export GLB (--preset roblox_gltf)
    glb_path = os.path.join(exp_dir, f"{ob.name}.glb")
    exp_res = export_asset.run(preset="roblox_gltf", objects=[ob.name], out=glb_path, no_anim=True)

    dims_m = tuple(round(d, 4) for d in ob.dimensions)
    dims_studs = tuple(round(d / STUD, 2) for d in ob.dimensions)
    tris = count_tris(ob)

    return {
        "name": ob.name,
        "tris": tris,
        "glb": glb_path,
        "glb_bytes": os.path.getsize(glb_path) if os.path.exists(glb_path) else 0,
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

    w = bpy.data.worlds.new("PreviewWorld")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = srgb_to_linear((0.64, 0.76, 0.88))
    bg.inputs["Strength"].default_value = 0.85


def add_studio_lights():
    lights = []
    ld1 = bpy.data.lights.new("KeySun", type="SUN")
    ld1.energy = 3.2
    ld1.color = (1.0, 0.96, 0.89)
    ld1.angle = math.radians(5.0)
    lo1 = bpy.data.objects.new("KeySun", ld1)
    lo1.rotation_euler = (math.radians(46), math.radians(12), math.radians(-35))
    bpy.context.collection.objects.link(lo1)
    lights.append(lo1)

    ld2 = bpy.data.lights.new("FillArea", type="AREA")
    ld2.energy = 260.0
    ld2.size = 8.0
    ld2.color = (0.82, 0.92, 1.0)
    lo2 = bpy.data.objects.new("FillArea", ld2)
    lo2.location = (7.5, -7.5, 5.0)
    lo2.rotation_euler = (math.radians(60), 0, math.radians(45))
    bpy.context.collection.objects.link(lo2)
    lights.append(lo2)

    ld3 = bpy.data.lights.new("RimArea", type="AREA")
    ld3.energy = 200.0
    ld3.size = 7.0
    ld3.color = (1.0, 0.94, 0.84)
    lo3 = bpy.data.objects.new("RimArea", ld3)
    lo3.location = (-5.0, 8.0, 6.0)
    lo3.rotation_euler = (math.radians(56), 0, math.radians(150))
    bpy.context.collection.objects.link(lo3)
    lights.append(lo3)
    return lights


def render_turntable_view(obs, out_path, az_deg=-16.0, el_deg=18.0, pad=1.12, width=1600, height=840, ground_plane=True):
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
    radius = max(size.length * 0.5, 0.6)

    g_ob = None
    if ground_plane:
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, cap_tris=True, segments=48, radius=max(16.0, radius * 5.0))
        me = bpy.data.meshes.new("_PreviewGround")
        bm.to_mesh(me)
        bm.free()
        gmat = bpy.data.materials.new("_PreviewGroundMat")
        gmat.use_nodes = True
        gbsdf = gmat.node_tree.nodes.get("Principled BSDF")
        # Cool slate-blue winter floor so bright white snowdrifts & snowman silhouette pop crisply!
        gbsdf.inputs["Base Color"].default_value = srgb_to_linear((0.46, 0.57, 0.68))
        gbsdf.inputs["Roughness"].default_value = 0.86
        me.materials.append(gmat)
        g_ob = bpy.data.objects.new("_PreviewGround", me)
        g_ob.location = (center.x, center.y, -0.001)
        bpy.context.collection.objects.link(g_ob)

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 52.0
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
BUILDERS = {
    "snowdrift": build_snow_drift_mound,
    "wreath": build_christmas_wreath,
    "candycane": build_candy_cane_post,
    "snowman": build_cute_snowman,
    "gifts": build_gift_box_cluster,
}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--assets", nargs="+", default=list(BUILDERS.keys()), choices=list(BUILDERS.keys()))
    p.add_argument("--res", type=int, default=1024)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--skip-previews", action="store_true")
    args = p.parse_args(argv)

    os.makedirs(KIT_DIR, exist_ok=True)
    os.makedirs(BRAIN_DIR, exist_ok=True)
    clear_scene()
    mats = create_material_library()

    built_obs = []
    report = {}

    for key in args.assets:
        ob = BUILDERS[key](mats)
        report[ob.name] = run_asset_pipeline(ob, res=args.res, margin_px=8, samples=args.samples)
        built_obs.append(ob)

    # Save clean .blend file with all assets at world origin
    blend_path = os.path.join(KIT_DIR, "ChristmasOverlayKit.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    # Render clean studio lineup preview (and copy to KIT_DIR/review_lineup.png)
    if not args.skip_previews and built_obs:
        saved_locs = {o.name: o.location.copy() for o in built_obs}

        # Arrange nicely in a two-tier or clean compact showcase so all 5 props read large & crisp!
        # Put the wide SM_SnowDriftMound slightly behind/left or arrange in a clean horizontal row
        # with generous framing: [Snowman, GiftBoxCluster, CandyCanePost, ChristmasWreath, SnowDriftMound]
        by_name = {o.name: o for o in built_obs}
        if len(built_obs) == 5:
            # 2-row compact showcase:
            # Back row: SM_SnowDriftMound (wide snow pillow on left-back) + SM_CuteSnowman (center-back)
            # Front row: SM_ChristmasWreath (elevated slightly on visual pedestal? No, keep Z=0.0!)
            # Actually a clean single showcase arc (all at Z = 0.0) avoids any occlusion!
            # Order left-to-right: SnowDriftMound (angled nicely), GiftBoxCluster, CuteSnowman, CandyCanePost, ChristmasWreath
            order = [
                ("SM_SnowDriftMound",  (-3.85,  0.40, 0.0)),
                ("SM_GiftBoxCluster",  (-0.55, -0.32, 0.0)),
                ("SM_CuteSnowman",     ( 1.15,  0.05, 0.0)),
                ("SM_CandyCanePost",   ( 2.30, -0.22, 0.0)),
                ("SM_ChristmasWreath", ( 3.25, -0.28, 0.0)),
            ]
            for nm, pos in order:
                if nm in by_name:
                    by_name[nm].location = Vector(pos)
        else:
            x_cursor = 0.0
            for i, ob in enumerate(built_obs):
                if i > 0:
                    x_cursor += built_obs[i - 1].dimensions.x * 0.5 + ob.dimensions.x * 0.5 + 0.6
                ob.location.x = x_cursor
            mid_x = 0.5 * (built_obs[0].location.x + built_obs[-1].location.x)
            for ob in built_obs:
                ob.location.x -= mid_x

        bpy.context.view_layer.update()

        brain_lineup = os.path.join(BRAIN_DIR, "christmas_overlay_kit_lineup.png")
        kit_lineup = os.path.join(KIT_DIR, "review_lineup.png")
        render_turntable_view(built_obs, brain_lineup, az_deg=-10.0, el_deg=17.0, pad=1.08, width=1600, height=840)
        shutil.copy2(brain_lineup, kit_lineup)

        # Also render a closer hero shot of the 4 festive props (Gifts, Snowman, CandyCane, Wreath) in brain for our own visual inspection!
        hero_obs = [by_name[n] for n in ("SM_GiftBoxCluster", "SM_CuteSnowman", "SM_CandyCanePost", "SM_ChristmasWreath") if n in by_name]
        brain_hero = os.path.join(BRAIN_DIR, "christmas_overlay_kit_closeup.png")
        if hero_obs:
            for ob in built_obs:
                ob.hide_render = ob not in hero_obs
            render_turntable_view(hero_obs, brain_hero, az_deg=-14.0, el_deg=16.0, pad=1.10, width=1400, height=780)
            for ob in built_obs:
                ob.hide_render = False

        for ob in built_obs:
            ob.location = saved_locs[ob.name]
        bpy.context.view_layer.update()

        report["previews"] = [brain_lineup, kit_lineup, brain_hero]

    rep_path = os.path.join(KIT_DIR, "build_report.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("=== CHRISTMAS OVERLAY KIT BUILD REPORT ===")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
