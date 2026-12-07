"""Permanent 3-Tier Classical Stylized Stone Plaza Fountain (SM_PlazaFountain_Base)
Headless Blender 5.3 parametric generator + full blender-skills pipeline:
  uv_pack.py (1024px, margin 8px) -> bake_maps.py (OPTIX GPU, 32 samples, CPU fallback)
  -> single baked PBR material -> qa_check.py --profile roblox
  -> export_asset.py --preset roblox_gltf -> 3-view Cycles studio preview (3/4 + Front + Top).

Scale convention: 1 Roblox stud = 0.28 m (Roblox imports GLB scaled by 3.5714286x).
Origin at (0, 0, 0), lowest vertex cleanly at Z = 0.0, front faces -Y.

Shared Geometry Contract (matching SM_PlazaFountain_XmasOverlay & Roblox WaterFX):
  1. Stepped base plinth:       Z = 0.00..0.55 studs (0.000..0.154 m), outer R = 7.80 studs (2.184 m)
  2. Lower carved basin wall:   waist R = 7.35 studs at Z = 0.55..2.10 studs + 8 relief panels/gold medallions
     Coping rim:                Z = 2.10..2.45 studs, outer R = 7.80, inner lip R = 6.65 studs
     Inner pool floor:          Z = 0.65 studs (0.182 m), aqua radial stone tile (water at Z = 2.05)
  3. Center fluted pedestal:    flared base R = 2.20, fluted shaft R = 1.65, Z = 0.65..6.35 studs
                                + 2 golden trim rings + 4 scrolled stone corbels
  4. Tier 2 scalloped bowl:     bottom Z = 6.35, outer rim R = 3.40 at Z = 7.90, inner floor Z = 6.95
                                (water at Z = 7.55, R = 3.10) + 8 golden spout lips at 0,45..315 deg,
                                tip R = 3.45..3.50, Z = 7.75 studs
  5. Tier 3 column & crown:     fluted column R = 0.90 from Z = 6.95..10.40, upper bowl rim R = 1.65
                                at Z = 11.15 (water at Z = 10.95, R = 1.45) + 4 golden nozzles at
                                0, 90, 180, 270 deg
  6. Classical finial orb/acorn: Z = 11.15..12.25 studs (3.122..3.430 m), max R = 0.62 studs
"""
import argparse
import json
import math
import os
import shutil
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

# ---- Paths & blender-skills imports -----------------------------------------
ASSET_DIR = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\assets\christmas\04_ChristmasFountain"
SKILLS_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\tools\blender-skills\skills"
BRAIN_DIR = r"C:\Users\mketc\.gemini\antigravity\brain\e3fb670a-cc05-48cc-b0d2-9e18896eb1eb"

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


def s(studs_val):
    """Convert Roblox studs to Blender meters."""
    return studs_val * STUD


# ---- Scene & Color Utilities ------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def hex_to_srgb(hex_str):
    h = hex_str.lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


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
    roughness=0.58,
    metallic=0.0,
    noise_scale=6.0,
    noise_mix=0.14,
    ao_strength=0.32,
    ao_dist=0.35,
    bump_strength=0.0,
    bump_scale=22.0,
    z_grad_range=None,
    z_grad_top_srgb=None,
    top_sun_strength=0.0,
    radial_pool_tiles=False,
):
    """Create a rich stylized PBR material that self-bakes cleanly in Cycles."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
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

    # Macro painterly stone variation
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = noise_scale
    tex.inputs["Detail"].default_value = 4.0
    tex.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])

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

    tile_grout_sock = None
    if radial_pool_tiles:
        # Concentric radial stone tile rings around Z axis for radiant aqua pool floor
        wave_r = nt.nodes.new("ShaderNodeTexWave")
        wave_r.wave_type = "RINGS"
        wave_r.rings_direction = "Z"
        wave_r.wave_profile = "SAW"
        wave_r.inputs["Scale"].default_value = 1.25
        wave_r.inputs["Distortion"].default_value = 0.18
        wave_r.inputs["Detail"].default_value = 1.2
        nt.links.new(tc.outputs["Object"], wave_r.inputs["Vector"])

        # Crisp tile grout line along ring boundaries
        mr_ring = nt.nodes.new("ShaderNodeMapRange")
        mr_ring.clamp = True
        mr_ring.inputs["From Min"].default_value = 0.0
        mr_ring.inputs["From Max"].default_value = 0.095
        mr_ring.inputs["To Min"].default_value = 1.0
        mr_ring.inputs["To Max"].default_value = 0.0
        nt.links.new(wave_r.outputs["Fac"], mr_ring.inputs["Value"])

        # Subtle radial spoke stone divisions (24 pavers around circumference)
        grad = nt.nodes.new("ShaderNodeTexGradient")
        grad.gradient_type = "RADIAL"
        nt.links.new(tc.outputs["Object"], grad.inputs["Vector"])
        mul_sp = nt.nodes.new("ShaderNodeMath")
        mul_sp.operation = "MULTIPLY"
        mul_sp.inputs[1].default_value = 24.0
        nt.links.new(grad.outputs["Fac"], mul_sp.inputs[0])
        frac_sp = nt.nodes.new("ShaderNodeMath")
        frac_sp.operation = "FRACT"
        nt.links.new(mul_sp.outputs["Value"], frac_sp.inputs[0])
        mr_sp = nt.nodes.new("ShaderNodeMapRange")
        mr_sp.clamp = True
        mr_sp.inputs["From Min"].default_value = 0.0
        mr_sp.inputs["From Max"].default_value = 0.085
        mr_sp.inputs["To Min"].default_value = 0.85
        mr_sp.inputs["To Max"].default_value = 0.0
        nt.links.new(frac_sp.outputs["Value"], mr_sp.inputs["Value"])

        grout_max = nt.nodes.new("ShaderNodeMath")
        grout_max.operation = "MAXIMUM"
        nt.links.new(mr_ring.outputs["Result"], grout_max.inputs[0])
        nt.links.new(mr_sp.outputs["Result"], grout_max.inputs[1])
        tile_grout_sock = grout_max.outputs["Value"]

        # Blend subtle cool aqua-teal mortar lines into pale aqua tile stone
        mix_grout = nt.nodes.new("ShaderNodeMix")
        mix_grout.data_type = "RGBA"
        nt.links.new(tile_grout_sock, mix_grout.inputs["Factor"])
        nt.links.new(cur_col, mix_grout.inputs[6])
        mix_grout.inputs[7].default_value = srgb_to_linear((0.46, 0.72, 0.80))
        cur_col = mix_grout.outputs[2]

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

    # Sunlit top-facing bevel highlight (world Normal Z)
    if top_sun_strength > 0.0 and highlight_srgb is not None:
        sepn = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sepn.inputs["Vector"])
        mrn = nt.nodes.new("ShaderNodeMapRange")
        mrn.clamp = True
        mrn.inputs["From Min"].default_value = 0.15
        mrn.inputs["From Max"].default_value = 0.92
        mrn.inputs["To Min"].default_value = 0.0
        mrn.inputs["To Max"].default_value = top_sun_strength
        nt.links.new(sepn.outputs["Z"], mrn.inputs["Value"])
        mix_hi = nt.nodes.new("ShaderNodeMix")
        mix_hi.data_type = "RGBA"
        nt.links.new(mrn.outputs["Result"], mix_hi.inputs["Factor"])
        nt.links.new(cur_col, mix_hi.inputs[6])
        mix_hi.inputs[7].default_value = srgb_to_linear(highlight_srgb)
        cur_col = mix_hi.outputs[2]

    # Warm crevice AO baked cleanly into stylized BaseColor
    if ao_strength > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = ao_dist
        if ao_tint_srgb is not None:
            dark_col = srgb_to_linear(ao_tint_srgb)
        else:
            dark_col = (c1[0] * 0.48, c1[1] * 0.45, c1[2] * 0.42, 1.0)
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
    mr_r.inputs["To Min"].default_value = max(0.08, roughness - 0.07)
    mr_r.inputs["To Max"].default_value = min(0.95, roughness + 0.07)
    nt.links.new(tex.outputs["Fac"], mr_r.inputs["Value"])
    if tile_grout_sock is not None:
        add_r = nt.nodes.new("ShaderNodeMath")
        add_r.operation = "ADD"
        add_r.use_clamp = True
        mul_gr = nt.nodes.new("ShaderNodeMath")
        mul_gr.operation = "MULTIPLY"
        mul_gr.inputs[1].default_value = 0.24
        nt.links.new(tile_grout_sock, mul_gr.inputs[0])
        nt.links.new(mr_r.outputs["Result"], add_r.inputs[0])
        nt.links.new(mul_gr.outputs["Value"], add_r.inputs[1])
        nt.links.new(add_r.outputs["Value"], bsdf.inputs["Roughness"])
    else:
        nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic

    # Subtle carved stone / radial tile grout normal bump
    if bump_strength > 0.0 or tile_grout_sock is not None:
        btex = nt.nodes.new("ShaderNodeTexNoise")
        btex.inputs["Scale"].default_value = bump_scale
        btex.inputs["Detail"].default_value = 3.5
        nt.links.new(tc.outputs["Object"], btex.inputs["Vector"])

        height_sock = btex.outputs["Fac"]
        eff_strength = bump_strength
        if tile_grout_sock is not None:
            sub_h = nt.nodes.new("ShaderNodeMath")
            sub_h.operation = "SUBTRACT"
            mul_g = nt.nodes.new("ShaderNodeMath")
            mul_g.operation = "MULTIPLY"
            mul_g.inputs[1].default_value = 0.65
            nt.links.new(tile_grout_sock, mul_g.inputs[0])
            nt.links.new(btex.outputs["Fac"], sub_h.inputs[0])
            nt.links.new(mul_g.outputs["Value"], sub_h.inputs[1])
            height_sock = sub_h.outputs["Value"]
            eff_strength = max(eff_strength, 0.08)

        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = eff_strength
        bmp.inputs["Distance"].default_value = 0.012
        nt.links.new(height_sock, bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def create_material_library():
    """Cozy chunky stylized classical stone, warm mortar, royal gold & aqua tile palette."""
    return {
        # Warm cream carved limestone (#F4E9D6 -> #DCCBB0, rough ~0.58) with warm contrast for snow overlay
        "stone_cream": make_stylized_mat(
            "Mat_FountainStoneCream",
            hex_to_srgb("#EFE1C8"),
            hex_to_srgb("#D4C0A0"),
            highlight_srgb=hex_to_srgb("#FAF0DC"),
            ao_tint_srgb=hex_to_srgb("#887152"),
            roughness=0.58,
            metallic=0.0,
            noise_scale=3.4,
            noise_mix=0.19,
            ao_strength=0.45,
            ao_dist=0.42,
            bump_strength=0.05,
            bump_scale=22.0,
            z_grad_range=(0.0, s(12.25)),
            z_grad_top_srgb=hex_to_srgb("#F6EAD4"),
            top_sun_strength=0.22,
        ),
        # Slightly brighter carved architectural coping, rims & corbels
        "stone_trim": make_stylized_mat(
            "Mat_FountainStoneTrim",
            hex_to_srgb("#F5E9D4"),
            hex_to_srgb("#DECBA9"),
            highlight_srgb=hex_to_srgb("#FFF6E6"),
            ao_tint_srgb=hex_to_srgb("#947D5D"),
            roughness=0.54,
            metallic=0.0,
            noise_scale=4.2,
            noise_mix=0.14,
            ao_strength=0.38,
            ao_dist=0.35,
            bump_strength=0.04,
            bump_scale=24.0,
            top_sun_strength=0.26,
        ),
        # Darker warm mortar / recessed stone accents (#C9B79C)
        "stone_mortar": make_stylized_mat(
            "Mat_FountainStoneMortar",
            hex_to_srgb("#C4AE8E"),
            hex_to_srgb("#A68E6C"),
            highlight_srgb=hex_to_srgb("#D6C3A8"),
            ao_tint_srgb=hex_to_srgb("#6C583E"),
            roughness=0.66,
            metallic=0.0,
            noise_scale=4.8,
            noise_mix=0.18,
            ao_strength=0.46,
            ao_dist=0.32,
            bump_strength=0.06,
            bump_scale=26.0,
            top_sun_strength=0.14,
        ),
        # Royal warm gold accents (#FFCC38 -> #E09417, metallic 0.84, rough 0.22)
        "gold_royal": make_stylized_mat(
            "Mat_FountainGoldRoyal",
            hex_to_srgb("#FFCC38"),
            hex_to_srgb("#E09417"),
            highlight_srgb=hex_to_srgb("#FFE88A"),
            ao_tint_srgb=hex_to_srgb("#8C5406"),
            roughness=0.22,
            metallic=0.84,
            noise_scale=9.0,
            noise_mix=0.10,
            ao_strength=0.28,
            ao_dist=0.22,
            bump_strength=0.015,
            bump_scale=30.0,
            top_sun_strength=0.22,
        ),
        # Pale aqua-tinted radial stone tile inner basin floor (#C5E5EC)
        "pool_aqua_tile": make_stylized_mat(
            "Mat_FountainPoolAqua",
            hex_to_srgb("#B8E3EE"),
            hex_to_srgb("#8BCDE0"),
            highlight_srgb=hex_to_srgb("#DAF4FA"),
            ao_tint_srgb=hex_to_srgb("#4A8598"),
            roughness=0.38,
            metallic=0.0,
            noise_scale=3.8,
            noise_mix=0.14,
            ao_strength=0.34,
            ao_dist=0.48,
            bump_strength=0.035,
            bump_scale=20.0,
            top_sun_strength=0.18,
            radial_pool_tiles=True,
        ),
    }


# ---- Watertight BMesh Builder -----------------------------------------------
class FountainBuilder:
    """Accumulates watertight, outward-normal quad/tri sub-meshes with per-part materials."""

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
        """Merge a single-material watertight BMesh into self.bm (preserving seams)."""
        if matrix is not None:
            bmesh.ops.transform(sub, matrix=matrix, verts=sub.verts[:])
        bmesh.ops.remove_doubles(sub, verts=sub.verts[:], dist=1e-5)
        bmesh.ops.dissolve_degenerate(sub, dist=1e-5, edges=sub.edges[:])
        ngons = [f for f in sub.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(sub, faces=ngons)
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        if sub.calc_volume(signed=True) < -1e-9:
            bmesh.ops.reverse_faces(sub, faces=sub.faces[:])

        sub.verts.ensure_lookup_table()
        sub.faces.ensure_lookup_table()
        mid = self._mid(mat_key)

        vmap = {v.index: self.bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            try:
                nf = self.bm.faces.new([vmap[v.index] for v in f.verts])
                nf.material_index = mid
                nf.smooth = smooth
            except ValueError:
                pass
        for e in sub.edges:
            if e.seam:
                ne = self.bm.edges.get((vmap[e.verts[0].index], vmap[e.verts[1].index]))
                if ne is not None:
                    ne.seam = True
        sub.free()

    def _add_subbm_multimat(self, sub, matrix=None, smooth=True):
        """Merge a multi-material watertight BMesh preserving native f.material_index & seams."""
        if matrix is not None:
            bmesh.ops.transform(sub, matrix=matrix, verts=sub.verts[:])
        bmesh.ops.remove_doubles(sub, verts=sub.verts[:], dist=1e-5)
        bmesh.ops.dissolve_degenerate(sub, dist=1e-5, edges=sub.edges[:])
        ngons = [f for f in sub.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(sub, faces=ngons)
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        if sub.calc_volume(signed=True) < -1e-9:
            bmesh.ops.reverse_faces(sub, faces=sub.faces[:])

        sub.verts.ensure_lookup_table()
        sub.faces.ensure_lookup_table()
        vmap = {v.index: self.bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            try:
                nf = self.bm.faces.new([vmap[v.index] for v in f.verts])
                nf.material_index = f.material_index
                nf.smooth = smooth
            except ValueError:
                pass
        for e in sub.edges:
            if e.seam:
                ne = self.bm.edges.get((vmap[e.verts[0].index], vmap[e.verts[1].index]))
                if ne is not None:
                    ne.seam = True
        sub.free()

    def add_multi_mat_lathe(self, profile, segs=32):
        """Build a single continuous watertight revolved mesh with per-band materials & optional fluting."""
        sub = bmesh.new()
        rings = []
        for r_st, z_st, _mkey, f_cnt, f_amp in profile:
            r = s(r_st)
            z = s(z_st)
            amp = s(f_amp)
            if r <= 1e-6:
                rings.append([sub.verts.new((0.0, 0.0, z))])
            else:
                ring = []
                for k in range(segs):
                    ang = math.tau * k / segs
                    rk = r
                    if f_cnt > 0 and abs(amp) > 1e-7:
                        if amp < 0.0:
                            rk = r + amp * (0.5 - 0.5 * math.cos(f_cnt * ang))
                        else:
                            rk = r + amp * (0.5 + 0.5 * math.cos(f_cnt * ang))
                    ring.append(sub.verts.new((rk * math.cos(ang), rk * math.sin(ang), z)))
                rings.append(ring)

        for i in range(len(rings) - 1):
            a, b = rings[i], rings[i + 1]
            band_mid = self._mid(profile[i + 1][2])
            if len(a) == 1 and len(b) == 1:
                continue
            elif len(a) == 1:
                for k in range(segs):
                    k2 = (k + 1) % segs
                    f = sub.faces.new([a[0], b[k2], b[k]])
                    f.material_index = band_mid
            elif len(b) == 1:
                for k in range(segs):
                    k2 = (k + 1) % segs
                    f = sub.faces.new([a[k], a[k2], b[0]])
                    f.material_index = band_mid
            else:
                for k in range(segs):
                    k2 = (k + 1) % segs
                    f = sub.faces.new([a[k], a[k2], b[k2], b[k]])
                    f.material_index = band_mid

        # Mark clean UV seams along 4 meridian cuts (0, 90, 180, 270 deg) + material transitions
        seam_ks = {0, segs // 4, segs // 2, (3 * segs) // 4}
        for i in range(len(rings) - 1):
            a, b = rings[i], rings[i + 1]
            if len(a) > 1 and len(b) > 1:
                for k in seam_ks:
                    e = sub.edges.get((a[k], b[k]))
                    if e is not None:
                        e.seam = True
            if i > 0 and profile[i][2] != profile[i + 1][2] and len(a) > 1:
                for k in range(segs):
                    k2 = (k + 1) % segs
                    e = sub.edges.get((a[k], a[k2]))
                    if e is not None:
                        e.seam = True

        self._add_subbm_multimat(sub, smooth=True)

    def add_cylindrical_panel(
        self,
        ang_center_rad,
        ang_half_rad,
        r_inner_st,
        r_outer_st,
        z_bot_st,
        z_top_st,
        bevel_st=0.04,
        arc_segs=2,
        mat="stone_trim",
        inset_mat="stone_mortar",
    ):
        """Curved beveled classical stone wall relief frame concentric with the basin wall."""
        sub = bmesh.new()
        r_in = s(r_inner_st)
        r_out = s(r_outer_st)
        r_mid = r_out - s(bevel_st) * 0.45
        z0 = s(z_bot_st)
        z1 = s(z_top_st)
        zb0 = z0 + s(bevel_st)
        zb1 = z1 - s(bevel_st)
        a_bev = s(bevel_st) / max(r_out, 0.5)

        def pt(a, r, z):
            return sub.verts.new((r * math.cos(a), r * math.sin(a), z))

        a_outer = [ang_center_rad - ang_half_rad + (2.0 * ang_half_rad) * i / arc_segs for i in range(arc_segs + 1)]
        a_inner = [
            (ang_center_rad - ang_half_rad + a_bev)
            + (2.0 * (ang_half_rad - a_bev)) * i / arc_segs
            for i in range(arc_segs + 1)
        ]

        back_bot = [pt(a, r_in, z0) for a in a_outer]
        back_top = [pt(a, r_in, z1) for a in a_outer]
        mid_bot = [pt(a, r_mid, z0) for a in a_outer]
        mid_top = [pt(a, r_mid, z1) for a in a_outer]
        front_bot = [pt(a, r_out, zb0) for a in a_inner]
        front_top = [pt(a, r_out, zb1) for a in a_inner]

        def add_f(verts, mk):
            f = sub.faces.new(verts)
            f.material_index = self._mid(mk)

        for i in range(arc_segs):
            add_f([back_bot[i + 1], back_bot[i], back_top[i], back_top[i + 1]], mat)
            add_f([back_bot[i], back_bot[i + 1], mid_bot[i + 1], mid_bot[i]], mat)
            add_f([back_top[i + 1], back_top[i], mid_top[i], mid_top[i + 1]], mat)
            add_f([mid_bot[i], mid_bot[i + 1], front_bot[i + 1], front_bot[i]], mat)
            add_f([front_top[i], front_top[i + 1], mid_top[i + 1], mid_top[i]], mat)
            add_f([front_bot[i], front_bot[i + 1], front_top[i + 1], front_top[i]], inset_mat)

        add_f([back_bot[0], mid_bot[0], mid_top[0], back_top[0]], mat)
        add_f([mid_bot[0], front_bot[0], front_top[0], mid_top[0]], mat)
        add_f([mid_bot[-1], back_bot[-1], back_top[-1], mid_top[-1]], mat)
        add_f([front_bot[-1], mid_bot[-1], mid_top[-1], front_top[-1]], mat)

        self._add_subbm_multimat(sub, smooth=True)

    def add_gold_medallion(self, ang_rad, r_base_st, z_st, radius_st=0.35, depth_st=0.08):
        """Sculpted circular royal-gold rosette medallion embedded cleanly into a wall panel."""
        sub = bmesh.new()
        segs = 10
        prof = [
            (0.0, -0.05),
            (radius_st * 1.00, -0.05),
            (radius_st * 1.00, 0.02),
            (radius_st * 0.88, depth_st * 0.55),
            (radius_st * 0.58, depth_st * 0.45),
            (radius_st * 0.44, depth_st * 0.90),
            (0.0, depth_st * 1.05),
        ]
        rings = []
        for idx, (r_st, d_st) in enumerate(prof):
            r = s(r_st)
            z = s(d_st)
            if r <= 1e-6:
                rings.append([sub.verts.new((0.0, 0.0, z))])
            else:
                ring = []
                for k in range(segs):
                    ka = math.tau * k / segs
                    mod = 1.0 + (0.045 * math.cos(5 * ka) if idx in (2, 3) else 0.0)
                    ring.append(sub.verts.new((r * mod * math.cos(ka), r * mod * math.sin(ka), z)))
                rings.append(ring)

        for i in range(len(rings) - 1):
            a, b = rings[i], rings[i + 1]
            if len(a) == 1:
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

        # Seam around base perimeter so front disk unwraps cleanly
        for k in range(segs):
            k2 = (k + 1) % segs
            e = sub.edges.get((rings[2][k], rings[2][k2]))
            if e is not None:
                e.seam = True

        radial = Vector((math.cos(ang_rad), math.sin(ang_rad), 0.0))
        rot_q = Vector((0.0, 0.0, 1.0)).rotation_difference(radial)
        pos = Vector((s(r_base_st) * math.cos(ang_rad), s(r_base_st) * math.sin(ang_rad), s(z_st)))
        mat4 = Matrix.Translation(pos) @ rot_q.to_matrix().to_4x4()
        self._add_subbm(sub, "gold_royal", mat4, smooth=True)

    def add_scrolled_corbel(self, ang_rad):
        """Chunky sculptural S-curved stone corbel supporting Tier 2 bowl + twin gold volute bosses."""
        spine_rz = [
            (1.42, 4.32, 0.28, 0.34),
            (1.80, 4.46, 0.32, 0.38),
            (1.98, 4.82, 0.31, 0.38),
            (1.88, 5.28, 0.29, 0.36),
            (2.04, 5.75, 0.33, 0.42),
            (2.44, 6.18, 0.38, 0.46),
            (2.74, 6.54, 0.40, 0.48),
            (2.58, 6.76, 0.34, 0.42),
            (2.10, 6.74, 0.30, 0.38),
        ]

        sub = bmesh.new()
        rings = []
        pts = [Vector((s(r), 0.0, s(z))) for r, z, _, _ in spine_rz]
        n = len(pts)

        # 6-point chamfered hexagonal-rectangle cross section (clean & low-tri!)
        cs_angles = [
            (0.95, 0.45), (0.45, 0.95), (-0.45, 0.95),
            (-0.95, 0.45), (-0.95, -0.45), (-0.45, -0.95),
            (0.45, -0.95), (0.95, -0.45),
        ]
        segs = len(cs_angles)

        for i in range(n):
            if i == 0:
                t = (pts[1] - pts[0]).normalized()
            elif i == n - 1:
                t = (pts[-1] - pts[-2]).normalized()
            else:
                t = (pts[i + 1] - pts[i - 1]).normalized()
            side_y = Vector((0.0, 1.0, 0.0))
            in_plane = side_y.cross(t).normalized()
            half_d = s(spine_rz[i][2]) * 0.5
            half_w = s(spine_rz[i][3]) * 0.5
            rings.append([sub.verts.new(pts[i] + in_plane * (cu * half_d) + side_y * (cv * half_w)) for cu, cv in cs_angles])

        for i in range(n - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([r0[k], r0[k2], r1[k2], r1[k]])

        c0 = sub.verts.new(pts[0])
        c1 = sub.verts.new(pts[-1])
        for k in range(segs):
            k2 = (k + 1) % segs
            sub.faces.new([rings[0][k2], rings[0][k], c0])
            sub.faces.new([rings[-1][k], rings[-1][k2], c1])

        # Longitudinal UV seam along inner spine so corbel tube unwraps cleanly
        for i in range(n - 1):
            e = sub.edges.get((rings[i][3], rings[i + 1][3]))
            if e is not None:
                e.seam = True

        rot_m = Euler((0.0, 0.0, ang_rad), "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, "stone_trim", rot_m, smooth=True)

        # Twin gleaming gold volute bosses on the left & right flanks of the upper scroll
        for side in (-1.0, 1.0):
            boss = bmesh.new()
            bmesh.ops.create_uvsphere(boss, u_segments=8, v_segments=4, radius=s(0.16))
            bmesh.ops.scale(boss, vec=(1.0, 0.52, 1.0), verts=boss.verts[:])
            # Mark equator seam so closed sphere unwraps with zero distortion
            for e in boss.edges:
                if abs(e.verts[0].co.y) < 1e-4 and abs(e.verts[1].co.y) < 1e-4:
                    e.seam = True
            local_m = Matrix.Translation((s(2.48), side * s(0.23), s(6.34)))
            self._add_subbm(boss, "gold_royal", rot_m @ local_m, smooth=True)

    def add_water_spout(
        self,
        ang_rad,
        r_start_st,
        r_tip_st,
        z_center_st,
        width_st=0.38,
        height_st=0.25,
        droop_st=0.05,
    ):
        """Sculpted golden fountain spout lip/nozzle protruding cleanly over a bowl rim."""
        sub = bmesh.new()
        r0 = s(r_start_st)
        r1 = s(r_tip_st)
        zc = s(z_center_st)
        w0 = s(width_st) * 0.55
        h0 = s(height_st) * 0.55

        stations = [
            (r0,                    zc + s(0.015),           w0 * 0.90, h0 * 0.88),
            (r0 + (r1 - r0) * 0.35, zc + s(0.030),           w0 * 1.18, h0 * 1.12),
            (r0 + (r1 - r0) * 0.72, zc + s(0.005),           w0 * 0.94, h0 * 0.86),
            (r1,                    zc - s(droop_st),        w0 * 0.70, h0 * 0.56),
        ]

        # 6-point stylized U-trough cross-section
        cs = [
            ( 1.00,  0.55),
            ( 0.45,  0.22),
            (-0.45,  0.22),
            (-1.00,  0.55),
            (-0.62, -0.92),
            ( 0.62, -0.92),
        ]
        segs = len(cs)
        rings = []
        for rx, rz, hw, hh in stations:
            rings.append([sub.verts.new((rx, cy * hw, rz + cz * hh)) for cy, cz in cs])

        for i in range(len(rings) - 1):
            a, b = rings[i], rings[i + 1]
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([a[k], a[k2], b[k2], b[k]])
            e = sub.edges.get((a[4], b[4]))
            if e is not None:
                e.seam = True

        c0 = sub.verts.new((r0 - s(0.03), 0.0, zc))
        c1 = sub.verts.new((r1 + s(0.015), 0.0, zc - s(droop_st)))
        for k in range(segs):
            k2 = (k + 1) % segs
            sub.faces.new([rings[0][k2], rings[0][k], c0])
            sub.faces.new([rings[-1][k], rings[-1][k2], c1])

        rot_m = Euler((0.0, 0.0, ang_rad), "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, "gold_royal", rot_m, smooth=True)

    def add_finial_petals(self):
        """8 delicate golden calyx petals cupping the classical stone acorn/orb finial (max R <= 0.62)."""
        for i in range(8):
            ang = math.tau * i / 8.0
            sub = bmesh.new()
            spine = [
                (0.46, 11.18, 0.09, 0.14),
                (0.56, 11.34, 0.09, 0.17),
                (0.57, 11.52, 0.06, 0.12),
                (0.52, 11.66, 0.03, 0.06),
            ]
            cs = [(1.0, 0.0), (0.3, 0.90), (-0.8, 0.70), (-0.8, -0.70), (0.3, -0.90)]
            segs = len(cs)
            rings = []
            for r_st, z_st, rad_th, width in spine:
                r = s(r_st)
                z = s(z_st)
                dr = s(rad_th) * 0.5
                dw = s(width) * 0.5
                rings.append([sub.verts.new((r + cu * dr, cv * dw, z)) for cu, cv in cs])

            for j in range(len(rings) - 1):
                a, b = rings[j], rings[j + 1]
                for k in range(segs):
                    k2 = (k + 1) % segs
                    sub.faces.new([a[k], a[k2], b[k2], b[k]])
                e = sub.edges.get((a[2], b[2]))
                if e is not None:
                    e.seam = True

            c0 = sub.verts.new((s(0.42), 0.0, s(11.14)))
            c1 = sub.verts.new((s(0.50), 0.0, s(11.70)))
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([rings[0][k2], rings[0][k], c0])
                sub.faces.new([rings[-1][k], rings[-1][k2], c1])

            rot_m = Euler((0.0, 0.0, ang), "XYZ").to_matrix().to_4x4()
            self._add_subbm(sub, "gold_royal", rot_m, smooth=True)

    def finalize(self, sharp_angle_deg=56.0):
        degen = [f for f in self.bm.faces if f.calc_area() < 1e-9]
        if degen:
            bmesh.ops.delete(self.bm, geom=degen, context="FACES")

        # Guarantee lowest vertex sits cleanly at exact Z = 0.0
        if self.bm.verts:
            min_z = min(v.co.z for v in self.bm.verts)
            if abs(min_z) > 1e-7:
                bmesh.ops.translate(self.bm, vec=(0.0, 0.0, -min_z), verts=self.bm.verts[:])

        # Mark hard architectural edges sharp (> sharp_angle_deg); seam only very sharp corners (> 74 deg)
        # so curved strips stay intact while hard 90-deg stonework corners split cleanly.
        sharp_rad = math.radians(sharp_angle_deg)
        seam_rad = math.radians(74.0)
        for e in self.bm.edges:
            if len(e.link_faces) == 2:
                ang = e.calc_face_angle(0.0)
                if ang > sharp_rad:
                    e.smooth = False
                else:
                    e.smooth = True
                if ang > seam_rad:
                    e.seam = True
            else:
                e.smooth = True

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
# BUILDER: SM_PlazaFountain_Base
# =============================================================================
def build_plaza_fountain_base(mats):
    fb = FountainBuilder("SM_PlazaFountain_Base", mats)

    # 1. Single Continuous Watertight Monolithic Fountain Shell (32 segs around Z)
    #    32 segs aligns cleanly with 8 panels, 8 Tier 2 spouts, 4 corbels, 4 Tier 3 nozzles,
    #    and supports clean 8-flute / 16-scallop stylized stonework within 6,000-9,500 tris!
    #    Format: (radius_studs, z_studs, mat_key_for_incoming_band, flute_count, flute_amp_studs)
    profile = [
        # --- Stepped Base Plinth: Z = 0.00..0.55, outer R = 7.80 ---
        (0.00,  0.00, "stone_mortar",   0,  0.00),
        (7.74,  0.00, "stone_mortar",   0,  0.00),
        (7.80,  0.05, "stone_mortar",   0,  0.00),
        (7.80,  0.27, "stone_cream",    0,  0.00),
        (7.72,  0.31, "stone_trim",     0,  0.00),
        (7.58,  0.32, "stone_mortar",   0,  0.00),
        (7.58,  0.51, "stone_cream",    0,  0.00),
        (7.50,  0.55, "stone_trim",     0,  0.00),

        # --- Lower Carved Stone Basin Wall: Z = 0.55..2.10, waist R = 7.35 ---
        (7.40,  0.63, "stone_mortar",   0,  0.00),
        (7.35,  0.70, "stone_cream",    0,  0.00),
        (7.35,  1.94, "stone_cream",    0,  0.00),
        (7.45,  2.04, "stone_mortar",   0,  0.00),
        (7.54,  2.10, "stone_trim",     0,  0.00),

        # --- Thick Rounded Upper Stone Coping Rim: Z = 2.10..2.45, outer R = 7.80, inner R = 6.65 ---
        (7.74,  2.14, "stone_trim",     0,  0.00),
        (7.80,  2.24, "stone_trim",     0,  0.00),
        (7.80,  2.37, "stone_trim",     0,  0.00),
        (7.70,  2.45, "stone_trim",     0,  0.00),
        (6.78,  2.45, "stone_trim",     0,  0.00),
        (6.65,  2.36, "stone_trim",     0,  0.00),
        (6.65,  2.18, "stone_cream",    0,  0.00),
        (6.72,  2.06, "stone_cream",    0,  0.00),

        # --- Recessed Inner Pool Wall & Aqua Stone Tile Floor: Z = 0.65 (water at Z = 2.05) ---
        (6.68,  1.32, "pool_aqua_tile", 0,  0.00),
        (6.52,  0.72, "pool_aqua_tile", 0,  0.00),
        (6.35,  0.65, "pool_aqua_tile", 0,  0.00),
        (4.40,  0.65, "pool_aqua_tile", 0,  0.00),
        (2.35,  0.65, "pool_aqua_tile", 0,  0.00),

        # --- Center Fluted Carved Pedestal: Z = 0.65..6.35, flared base 2.20, shaft 1.65 ---
        (2.20,  0.74, "stone_mortar",   0,  0.00),
        (2.20,  1.42, "stone_cream",    0,  0.00),
        (2.04,  1.64, "stone_trim",     0,  0.00),
        (1.82,  2.08, "stone_cream",    0,  0.00),

        # Gold Trim Ring #1 (gleaming just above lower water surface at Z = 2.05)
        (1.74,  2.18, "stone_mortar",   0,  0.00),
        (1.88,  2.26, "gold_royal",     0,  0.00),
        (1.88,  2.42, "gold_royal",     0,  0.00),
        (1.70,  2.50, "stone_mortar",   0,  0.00),

        # 8-Flute Chunky Classical Pedestal Shaft (R = 1.65 studs)
        (1.66,  2.72, "stone_cream",    8, -0.055),
        (1.64,  4.08, "stone_cream",    8, -0.085),
        (1.66,  5.30, "stone_cream",    8, -0.055),

        # Gold Trim Ring #2 (below Tier 2 capital & corbels)
        (1.64,  5.46, "stone_mortar",   0,  0.00),
        (1.80,  5.54, "gold_royal",     0,  0.00),
        (1.80,  5.70, "gold_royal",     0,  0.00),
        (1.68,  5.78, "stone_mortar",   0,  0.00),

        # Capital Transition into Tier 2 Bowl
        (1.98,  6.35, "stone_cream",    0,  0.00),

        # --- Tier 2 Middle Scalloped Stone Bowl: Z = 6.35..7.90, outer R = 3.40, inner floor Z = 6.95 ---
        (2.44,  6.52, "stone_cream",    8,  0.055),
        (2.90,  6.88, "stone_cream",    8,  0.095),
        (3.12,  7.28, "stone_cream",    8,  0.065),
        (3.16,  7.54, "stone_mortar",   0,  0.00),
        (3.28,  7.63, "stone_trim",     0,  0.00),  # Icicle overhang ledge at R = 3.28, Z = 7.63
        (3.40,  7.71, "stone_trim",     0,  0.00),
        (3.40,  7.83, "stone_trim",     0,  0.00),
        (3.32,  7.90, "stone_trim",     0,  0.00),  # Rim top Z = 7.90 exact!
        (3.17,  7.90, "stone_trim",     0,  0.00),
        (3.13,  7.82, "stone_trim",     0,  0.00),
        (3.13,  7.52, "pool_aqua_tile", 0,  0.00),  # Water sits at Z = 7.55, R = 3.10
        (2.84,  7.12, "pool_aqua_tile", 0,  0.00),
        (2.25,  6.95, "pool_aqua_tile", 0,  0.00),  # Tier 2 inner floor Z = 6.95 exact!
        (1.30,  6.95, "pool_aqua_tile", 0,  0.00),

        # --- Tier 3 Upper Fluted Column: Z = 6.95..10.40, shaft R = 0.90 ---
        (1.24,  7.06, "stone_cream",    0,  0.00),
        (1.18,  7.56, "stone_cream",    0,  0.00),
        (0.98,  7.78, "stone_trim",     0,  0.00),
        (0.90,  8.18, "stone_cream",    8, -0.042),
        (0.88,  9.10, "stone_cream",    8, -0.048),
        (0.90,  9.84, "stone_cream",    8, -0.036),

        # Gold Neck Collar Ring
        (0.87,  9.94, "stone_mortar",   0,  0.00),
        (0.98, 10.01, "gold_royal",     0,  0.00),
        (0.98, 10.10, "gold_royal",     0,  0.00),
        (0.90, 10.16, "stone_mortar",   0,  0.00),
        (1.06, 10.40, "stone_cream",    0,  0.00),

        # --- Tier 3 Crown Scalloped Bowl: Z = 10.40..11.15, outer R = 1.65 ---
        (1.36, 10.60, "stone_cream",    8,  0.040),
        (1.54, 10.84, "stone_cream",    8,  0.038),
        (1.57, 10.96, "stone_mortar",   0,  0.00),
        (1.65, 11.03, "stone_trim",     0,  0.00),  # Outer rim R = 1.65 exact!
        (1.65, 11.10, "stone_trim",     0,  0.00),
        (1.58, 11.15, "stone_trim",     0,  0.00),  # Rim top Z = 11.15 exact!
        (1.48, 11.15, "stone_trim",     0,  0.00),
        (1.47, 11.07, "stone_trim",     0,  0.00),
        (1.47, 10.92, "pool_aqua_tile", 0,  0.00),  # Water sits at Z = 10.95, R = 1.45
        (1.18, 10.68, "pool_aqua_tile", 0,  0.00),
        (0.66, 10.65, "pool_aqua_tile", 0,  0.00),

        # --- Classical Stone-and-Gold Finial Orb/Acorn Cap: Z = 11.15..12.25, max R = 0.62 ---
        (0.58, 10.76, "stone_cream",    0,  0.00),
        (0.54, 11.08, "stone_trim",     0,  0.00),
        (0.61, 11.19, "gold_royal",     0,  0.00),
        (0.57, 11.31, "gold_royal",     0,  0.00),
        (0.49, 11.37, "stone_mortar",   0,  0.00),
        (0.58, 11.56, "stone_trim",     0,  0.00),
        (0.60, 11.75, "stone_trim",     0,  0.00),
        (0.50, 11.95, "stone_trim",     0,  0.00),
        (0.34, 12.07, "gold_royal",     0,  0.00),
        (0.16, 12.17, "gold_royal",     0,  0.00),
        (0.00, 12.25, "gold_royal",     0,  0.00),
    ]
    fb.add_multi_mat_lathe(profile, segs=32)

    # 2. Eight Carved Stone Relief Panels & Royal Gold Medallions around Lower Basin Wall
    #    Placed at 0, 45, 90, 135, 180, 225, 270, 315 deg; arc_segs=4 ensures chord stays
    #    >= 17 mm outside the 7.35 wall (0 z-fighting!) and max R <= 7.465 (clear of garland at 7.48..7.72!)
    for i in range(8):
        ang = math.radians(i * 45.0)
        fb.add_cylindrical_panel(
            ang_center_rad=ang,
            ang_half_rad=math.radians(15.2),
            r_inner_st=7.20,
            r_outer_st=7.42,
            z_bot_st=0.80,
            z_top_st=1.84,
            bevel_st=0.045,
            arc_segs=4,
            mat="stone_trim",
            inset_mat="stone_mortar",
        )
        fb.add_gold_medallion(
            ang_rad=ang,
            r_base_st=7.40,
            z_st=1.32,
            radius_st=0.35,
            depth_st=0.065,
        )

    # 3. Eight Architectural Pilaster Buttresses dividing the 8 wall bays (at 22.5, 67.5, ... deg)
    for i in range(8):
        ang = math.radians(22.5 + i * 45.0)
        fb.add_cylindrical_panel(
            ang_center_rad=ang,
            ang_half_rad=math.radians(2.8),
            r_inner_st=7.20,
            r_outer_st=7.43,
            z_bot_st=0.56,
            z_top_st=2.09,
            bevel_st=0.038,
            arc_segs=1,
            mat="stone_trim",
            inset_mat="stone_trim",
        )

    # 4. Four Scrolled Stone Corbels Supporting Tier 2 Middle Bowl (at 45, 135, 225, 315 deg)
    for deg in (45.0, 135.0, 225.0, 315.0):
        fb.add_scrolled_corbel(math.radians(deg))

    # 5. Eight Golden-Trimmed Water Spout Lips on Tier 2 Bowl (0, 45, ..., 315 deg; R = 3.45..3.52, Z = 7.75)
    for i in range(8):
        ang = math.radians(i * 45.0)
        fb.add_water_spout(
            ang_rad=ang,
            r_start_st=3.14,
            r_tip_st=3.52,
            z_center_st=7.78,
            width_st=0.42,
            height_st=0.28,
            droop_st=0.05,
        )

    # 6. Four Ornate Golden Nozzle Spouts on Tier 3 Crown Bowl (0, 90, 180, 270 deg; R = 1.70, Z = 11.08)
    for deg in (0.0, 90.0, 180.0, 270.0):
        fb.add_water_spout(
            ang_rad=math.radians(deg),
            r_start_st=1.47,
            r_tip_st=1.70,
            z_center_st=11.10,
            width_st=0.29,
            height_st=0.21,
            droop_st=0.03,
        )

    # 7. Classical Golden Calyx Petals Cupping the Stone Acorn/Orb Finial
    fb.add_finial_petals()

    return fb.finalize(sharp_angle_deg=56.0)


# =============================================================================
# PIPELINE: UV Pack -> OPTIX Bake -> Single Baked Mat -> QA -> Export
# =============================================================================
def assign_baked_material(ob, bake_res, tex_dir):
    """Replace multi-slot procedural materials with 1 clean baked PBR material."""
    name = ob.name.removeprefix("SM_")
    mat = bpy.data.materials.new(f"M_{name}")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    maps = bake_res["maps"]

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
    tex_dir = os.path.join(ASSET_DIR, "textures")
    exp_dir = os.path.join(ASSET_DIR, "export")
    os.makedirs(tex_dir, exist_ok=True)
    os.makedirs(exp_dir, exist_ok=True)

    # 1. UV Pack using smart projection (angle 66 deg, 1024px, margin 8px, zero unwrap warnings)
    uv_res = uv_pack.run(
        objects=[ob.name],
        method="smart",
        angle=66.0,
        res=res,
        margin_px=margin_px,
        shape="AABB",
    )

    # 2. OPTIX GPU Self-Bake (fallback to CPU only if GPU fails)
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
        print(f"[WARN] GPU bake failed ({e}); falling back to CPU")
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

    # 3. Wire single baked PBR material
    assign_baked_material(ob, bake_res, tex_dir)

    # 4. Automated Asset QA (--profile roblox)
    qa_res = qa_check.run(objects=[ob.name], profile="roblox")

    # 5. Export GLB (--preset roblox_gltf)
    glb_path = os.path.join(exp_dir, f"{ob.name}.glb")
    exp_res = export_asset.run(preset="roblox_gltf", objects=[ob.name], out=glb_path, no_anim=True)

    # Exact bounding & geometry contract verification
    zs = [v.co.z for v in ob.data.vertices]
    max_r_m = max(math.hypot(v.co.x, v.co.y) for v in ob.data.vertices)
    dims_m = tuple(round(d, 4) for d in ob.dimensions)
    dims_studs = tuple(round(d / STUD, 3) for d in ob.dimensions)

    return {
        "name": ob.name,
        "tris": count_tris(ob),
        "verts": len(ob.data.vertices),
        "polys": len(ob.data.polygons),
        "dims_m": dims_m,
        "dims_studs": dims_studs,
        "min_z_m": round(min(zs), 6),
        "max_z_m": round(max(zs), 4),
        "max_z_studs": round(max(zs) / STUD, 3),
        "max_radius_m": round(max_r_m, 4),
        "max_radius_studs": round(max_r_m / STUD, 3),
        "glb": glb_path,
        "glb_bytes": os.path.getsize(glb_path) if os.path.exists(glb_path) else 0,
        "uv": uv_res,
        "bake": bake_res,
        "qa": qa_res,
        "export": exp_res,
    }


# =============================================================================
# 3-VIEW CYCLES STUDIO PREVIEW (3/4 Hero + Front -Y + Top-Down)
# =============================================================================
def setup_cycles_preview(sc, width=640, height=640, samples=32):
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
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = srgb_to_linear((0.68, 0.80, 0.92))
    bg.inputs["Strength"].default_value = 0.88


def add_studio_lights():
    lights = []
    ld1 = bpy.data.lights.new("KeySun", type="SUN")
    ld1.energy = 3.5
    ld1.color = (1.0, 0.96, 0.88)
    ld1.angle = math.radians(4.5)
    lo1 = bpy.data.objects.new("KeySun", ld1)
    lo1.rotation_euler = (math.radians(44), math.radians(10), math.radians(-32))
    bpy.context.collection.objects.link(lo1)
    lights.append(lo1)

    ld2 = bpy.data.lights.new("FillArea", type="AREA")
    ld2.energy = 280.0
    ld2.size = 8.0
    ld2.color = (0.84, 0.93, 1.0)
    lo2 = bpy.data.objects.new("FillArea", ld2)
    lo2.location = (7.5, -7.5, 5.5)
    lo2.rotation_euler = (math.radians(58), 0, math.radians(45))
    bpy.context.collection.objects.link(lo2)
    lights.append(lo2)

    ld3 = bpy.data.lights.new("RimArea", type="AREA")
    ld3.energy = 220.0
    ld3.size = 7.0
    ld3.color = (1.0, 0.93, 0.82)
    lo3 = bpy.data.objects.new("RimArea", ld3)
    lo3.location = (-5.5, 8.0, 6.2)
    lo3.rotation_euler = (math.radians(54), 0, math.radians(150))
    bpy.context.collection.objects.link(lo3)
    lights.append(lo3)
    return lights


def render_three_view_sheet(ob, out_asset_path, out_brain_path, samples=32):
    """Render 3/4 Hero + Front (-Y) + Top-Down views and stitch cleanly into one PNG."""
    sc = bpy.context.scene
    panel_w, panel_h = 640, 640
    setup_cycles_preview(sc, width=panel_w, height=panel_h, samples=samples)
    lights = add_studio_lights()

    # Soft slate-blue studio floor so warm cream stone & gold pop with grounded shadows
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, cap_tris=True, segments=48, radius=18.0)
    me = bpy.data.meshes.new("_PreviewGround")
    bm.to_mesh(me)
    bm.free()
    gmat = bpy.data.materials.new("_PreviewGroundMat")
    gbsdf = gmat.node_tree.nodes.get("Principled BSDF")
    gbsdf.inputs["Base Color"].default_value = srgb_to_linear((0.46, 0.56, 0.66))
    gbsdf.inputs["Roughness"].default_value = 0.85
    me.materials.append(gmat)
    g_ob = bpy.data.objects.new("_PreviewGround", me)
    g_ob.location = (0.0, 0.0, -0.001)
    bpy.context.collection.objects.link(g_ob)

    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for corner in ob.bound_box:
        wc = ob.matrix_world @ Vector(corner)
        mn.x, mn.y, mn.z = min(mn.x, wc.x), min(mn.y, wc.y), min(mn.z, wc.z)
        mx.x, mx.y, mx.z = max(mx.x, wc.x), max(mx.y, wc.y), max(mx.z, wc.z)
    center = (mn + mx) * 0.5
    radius = max((mx - mn).length * 0.5, 0.8)

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 50.0
    cam_ob = bpy.data.objects.new("PreviewCam", cam_data)
    bpy.context.collection.objects.link(cam_ob)
    sc.camera = cam_ob

    views = [
        ("hero34", -28.0, 24.0, 0.96),  # 3/4 Hero
        ("front",    0.0,  8.0, 0.98),  # Front (-Y)
        ("top",      0.0, 82.0, 0.88),  # Top-Down (shows radial aqua pool & symmetry)
    ]

    tmp_paths = []
    fov = cam_data.angle
    for tag, az_deg, el_deg, pad in views:
        dist = (radius / math.sin(fov * 0.5)) * pad
        az = math.radians(az_deg)
        el = math.radians(el_deg)
        offset = Vector((
            math.sin(az) * math.cos(el),
            -math.cos(az) * math.cos(el),
            math.sin(el),
        )) * dist
        target = center if tag != "top" else Vector((center.x, center.y, center.z * 0.45))
        cam_ob.location = target + offset
        cam_ob.rotation_euler = (target - cam_ob.location).to_track_quat("-Z", "Y").to_euler()
        tmp_p = os.path.join(ASSET_DIR, f"_tmp_{tag}.png")
        sc.render.filepath = tmp_p
        bpy.ops.render.render(write_still=True)
        tmp_paths.append(tmp_p)

    # Stitch 3 panels horizontally with a crisp 4px divider
    sep_w = 4
    total_w = panel_w * 3 + sep_w * 2
    canvas = np.ones((panel_h, total_w, 4), dtype=np.float32)
    canvas[:, :, 0:3] = 0.14

    x_off = 0
    for tmp_p in tmp_paths:
        img = bpy.data.images.load(tmp_p, check_existing=False)
        arr = np.empty(panel_w * panel_h * 4, dtype=np.float32)
        img.pixels.foreach_get(arr)
        arr = arr.reshape((panel_h, panel_w, 4))
        canvas[:, x_off:x_off + panel_w, :] = arr
        bpy.data.images.remove(img)
        x_off += panel_w + sep_w

    out_img = bpy.data.images.new("_ReviewComposite", width=total_w, height=panel_h, alpha=True)
    out_img.pixels.foreach_set(canvas.ravel())
    out_img.file_format = "PNG"
    os.makedirs(os.path.dirname(out_asset_path), exist_ok=True)
    out_img.filepath_raw = out_asset_path
    out_img.save()
    bpy.data.images.remove(out_img)

    os.makedirs(os.path.dirname(out_brain_path), exist_ok=True)
    shutil.copy2(out_asset_path, out_brain_path)

    for tmp_p in tmp_paths:
        if os.path.exists(tmp_p):
            os.remove(tmp_p)

    for obj in lights + [cam_ob, g_ob]:
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(me)
    bpy.data.materials.remove(gmat)


# =============================================================================
# CLI ENTRYPOINT
# =============================================================================
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--res", type=int, default=1024)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--skip-preview", action="store_true")
    args = p.parse_args(argv)

    os.makedirs(ASSET_DIR, exist_ok=True)
    os.makedirs(BRAIN_DIR, exist_ok=True)
    clear_scene()
    mats = create_material_library()

    ob = build_plaza_fountain_base(mats)
    report = run_asset_pipeline(ob, res=args.res, margin_px=8, samples=args.samples)

    # Save clean .blend with baked SM_PlazaFountain_Base at world origin
    blend_path = os.path.join(ASSET_DIR, "SM_PlazaFountain_Base.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    report["blend"] = blend_path

    if not args.skip_preview:
        asset_preview = os.path.join(ASSET_DIR, "review_base.png")
        brain_preview = os.path.join(BRAIN_DIR, "review_base.png")
        render_three_view_sheet(ob, asset_preview, brain_preview, samples=args.samples)
        report["previews"] = [asset_preview, brain_preview]

    rep_path = os.path.join(ASSET_DIR, "report_base.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("=== SM_PlazaFountain_Base BUILD REPORT ===")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
