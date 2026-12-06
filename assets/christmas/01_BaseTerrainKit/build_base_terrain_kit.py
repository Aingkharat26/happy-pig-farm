"""Base Terrain & Road Curb 3D Kit (Permanent Reusable Foundation Kit)
01_BaseTerrainKit:
  1. SM_CliffWall_A        (~26.0 x 12.0 x 22.0 studs, <= 6,000 tris)
  2. SM_CliffWall_B        (~20.0 x 14.0 x 32.0 studs, <= 6,000 tris)
  3. SM_BoulderCluster_A   (~10.0 x  8.0 x  5.2 studs, <= 3,000 tris)
  4. SM_BoulderCluster_B   ( ~7.5 x  6.5 x  7.5 studs, <= 2,500 tris)
  5. SM_RoadCurb_Straight  (~12.0 x  1.8 x  1.0 studs, <= 1,800 tris)
  6. SM_RoadCurb_Corner    ( ~6.0 x  6.0 x  1.0 studs, <= 2,000 tris)

Headless Blender 5.3 parametric generator + full blender-skills pipeline:
  uv_pack.run (1024px, margin 8px) -> bake_maps.run (GPU OPTIX w/ CPU fallback, 32 samples)
  -> single baked PBR material -> qa_check.run (profile="roblox", 0 errors)
  -> export_asset.run (preset="roblox_gltf") -> clean Cycles studio lineup render.

Scale convention: 1 Roblox stud = 0.28 Blender meters (1 m = 3.5714286 studs).
Orientation: Front faces -Y in Blender (= -Z in Roblox). Base rests cleanly at Z = 0.0.
Neutral warm grey-taupe stone & warm cream-tan curb palette so it looks cohesive
across BOTH Default/Spring and Christmas/Winter themes.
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
KIT_DIR = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\assets\christmas\01_BaseTerrainKit"
SKILLS_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\tools\blender-skills\skills"
BRAIN_DIR = r"C:\Users\mketc\.gemini\antigravity\brain\03d1ee68-82e6-4e6f-93ec-669f370a4b20"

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


def make_stylized_stone_mat(
    name,
    color_srgb,
    color2_srgb=None,
    highlight_srgb=None,
    base_dark_srgb=None,
    roughness=0.80,
    metallic=0.0,
    noise_scale=2.2,
    noise_mix=0.22,
    strata_strength=0.0,
    strata_scale=2.4,
    ao_strength=0.48,
    ao_dist=0.70,
    bump_strength=0.14,
    bump_scale=9.0,
    strata_bump=False,
    z_grad_range=None,
    top_sun_strength=0.40,
    edge_highlight=0.0,
):
    """Create a rich, warm painterly stylized stone/cobble PBR material for Cycles baking."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    c1 = srgb_to_linear(color_srgb)
    c2 = srgb_to_linear(color2_srgb) if color2_srgb else (
        c1[0] * 0.78, c1[1] * 0.76, c1[2] * 0.74, 1.0
    )

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Broad painterly stone variation
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = noise_scale
    tex.inputs["Detail"].default_value = 4.0
    tex.inputs["Roughness"].default_value = 0.56
    nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])

    mix_var = nt.nodes.new("ShaderNodeMix")
    mix_var.data_type = "RGBA"
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.26
    mr.inputs["From Max"].default_value = 0.74
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = min(1.0, noise_mix * 3.4)
    nt.links.new(tex.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix_var.inputs["Factor"])
    mix_var.inputs[6].default_value = c1
    mix_var.inputs[7].default_value = c2
    cur_col = mix_var.outputs[2]

    # Subtle horizontal sedimentary strata banding (gives alpine cliffs authentic layered feel)
    if strata_strength > 0.0:
        mp_st = nt.nodes.new("ShaderNodeMapping")
        mp_st.inputs["Scale"].default_value = (0.24, 0.24, 2.5)
        nt.links.new(tc.outputs["Object"], mp_st.inputs["Vector"])
        st_tex = nt.nodes.new("ShaderNodeTexWave")
        st_tex.wave_type = "BANDS"
        st_tex.bands_direction = "Z"
        st_tex.wave_profile = "SIN"
        st_tex.inputs["Scale"].default_value = strata_scale
        st_tex.inputs["Distortion"].default_value = 3.0
        st_tex.inputs["Detail"].default_value = 2.5
        nt.links.new(mp_st.outputs["Vector"], st_tex.inputs["Vector"])

        mr_st = nt.nodes.new("ShaderNodeMapRange")
        mr_st.clamp = True
        mr_st.inputs["From Min"].default_value = 0.15
        mr_st.inputs["From Max"].default_value = 0.85
        mr_st.inputs["To Min"].default_value = 0.0
        mr_st.inputs["To Max"].default_value = strata_strength
        nt.links.new(st_tex.outputs["Fac"], mr_st.inputs["Value"])

        mix_st = nt.nodes.new("ShaderNodeMix")
        mix_st.data_type = "RGBA"
        nt.links.new(mr_st.outputs["Result"], mix_st.inputs["Factor"])
        nt.links.new(cur_col, mix_st.inputs[6])
        strata_tint = (c2[0] * 0.78, c2[1] * 0.77, c2[2] * 0.76, 1.0)
        mix_st.inputs[7].default_value = strata_tint
        cur_col = mix_st.outputs[2]

    # Vertical grounded earthy darkening near Z = 0
    if z_grad_range is not None and base_dark_srgb is not None:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        mrz = nt.nodes.new("ShaderNodeMapRange")
        mrz.clamp = True
        mrz.inputs["From Min"].default_value = z_grad_range[0]
        mrz.inputs["From Max"].default_value = z_grad_range[1]
        mrz.inputs["To Min"].default_value = 0.58
        mrz.inputs["To Max"].default_value = 0.0
        nt.links.new(sep.outputs["Z"], mrz.inputs["Value"])
        mix_z = nt.nodes.new("ShaderNodeMix")
        mix_z.data_type = "RGBA"
        nt.links.new(mrz.outputs["Result"], mix_z.inputs["Factor"])
        nt.links.new(cur_col, mix_z.inputs[6])
        mix_z.inputs[7].default_value = srgb_to_linear(base_dark_srgb)
        cur_col = mix_z.outputs[2]

    # Sunlit upward-facing rock ledge / stone crown highlight (Normal.Z)
    if top_sun_strength > 0.0 and highlight_srgb is not None:
        sepn = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sepn.inputs["Vector"])
        mrn = nt.nodes.new("ShaderNodeMapRange")
        mrn.clamp = True
        mrn.inputs["From Min"].default_value = 0.30
        mrn.inputs["From Max"].default_value = 0.88
        mrn.inputs["To Min"].default_value = 0.0
        mrn.inputs["To Max"].default_value = top_sun_strength
        nt.links.new(sepn.outputs["Z"], mrn.inputs["Value"])
        mix_hi = nt.nodes.new("ShaderNodeMix")
        mix_hi.data_type = "RGBA"
        nt.links.new(mrn.outputs["Result"], mix_hi.inputs["Factor"])
        nt.links.new(cur_col, mix_hi.inputs[6])
        mix_hi.inputs[7].default_value = srgb_to_linear(highlight_srgb)
        cur_col = mix_hi.outputs[2]

    # Subtle stylized convex ridge highlight via Pointiness
    if edge_highlight > 0.0 and highlight_srgb is not None:
        mrp = nt.nodes.new("ShaderNodeMapRange")
        mrp.clamp = True
        mrp.inputs["From Min"].default_value = 0.515
        mrp.inputs["From Max"].default_value = 0.63
        mrp.inputs["To Min"].default_value = 0.0
        mrp.inputs["To Max"].default_value = edge_highlight
        nt.links.new(geom.outputs["Pointiness"], mrp.inputs["Value"])
        mix_ed = nt.nodes.new("ShaderNodeMix")
        mix_ed.data_type = "RGBA"
        nt.links.new(mrp.outputs["Result"], mix_ed.inputs["Factor"])
        nt.links.new(cur_col, mix_ed.inputs[6])
        mix_ed.inputs[7].default_value = srgb_to_linear(highlight_srgb)
        cur_col = mix_ed.outputs[2]

    # Rich warm-slate crevice AO baked cleanly into BaseColor
    if ao_strength > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = ao_dist
        # Rich cool-warm crevice tone (never muddy black)
        dark_col = (c1[0] * 0.30, c1[1] * 0.31, c1[2] * 0.36, 1.0)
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

    # Tactile matte stone roughness breakup
    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["From Min"].default_value = 0.25
    mr_r.inputs["From Max"].default_value = 0.75
    mr_r.inputs["To Min"].default_value = max(0.10, roughness - 0.06)
    mr_r.inputs["To Max"].default_value = min(0.96, roughness + 0.06)
    nt.links.new(tex.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic

    if bump_strength > 0.0:
        if strata_bump:
            mpb = nt.nodes.new("ShaderNodeMapping")
            mpb.inputs["Scale"].default_value = (0.65, 0.65, 2.8)
            nt.links.new(tc.outputs["Object"], mpb.inputs["Vector"])
            btex = nt.nodes.new("ShaderNodeTexNoise")
            btex.inputs["Scale"].default_value = bump_scale
            btex.inputs["Detail"].default_value = 4.5
            btex.inputs["Roughness"].default_value = 0.58
            nt.links.new(mpb.outputs["Vector"], btex.inputs["Vector"])
        else:
            btex = nt.nodes.new("ShaderNodeTexNoise")
            btex.inputs["Scale"].default_value = bump_scale
            btex.inputs["Detail"].default_value = 3.5
            btex.inputs["Roughness"].default_value = 0.54
            nt.links.new(tc.outputs["Object"], btex.inputs["Vector"])
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump_strength
        bmp.inputs["Distance"].default_value = 0.016
        nt.links.new(btex.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def create_material_library():
    """Rich warm neutral grey-taupe alpine stone & sunny cream-tan cobblestone palette.
    Balanced to look cozy and crisp against BOTH Spring green grass and Christmas snow!
    """
    return {
        # --- Alpine Cliff Materials ---
        "cliff_main": make_stylized_stone_mat(
            "Mat_CliffMain",
            (0.49, 0.46, 0.41),
            (0.37, 0.34, 0.31),
            highlight_srgb=(0.71, 0.67, 0.60),
            base_dark_srgb=(0.31, 0.28, 0.25),
            roughness=0.84,
            noise_scale=1.0,
            noise_mix=0.24,
            strata_strength=0.28,
            strata_scale=1.6,
            ao_strength=0.58,
            ao_dist=1.05,
            bump_strength=0.16,
            bump_scale=4.2,
            strata_bump=True,
            z_grad_range=(0.0, 2.4),
            top_sun_strength=0.48,
            edge_highlight=0.22,
        ),
        "cliff_dark": make_stylized_stone_mat(
            "Mat_CliffDark",
            (0.40, 0.37, 0.34),
            (0.30, 0.28, 0.26),
            highlight_srgb=(0.62, 0.59, 0.53),
            base_dark_srgb=(0.25, 0.23, 0.21),
            roughness=0.86,
            noise_scale=1.1,
            noise_mix=0.24,
            strata_strength=0.30,
            strata_scale=1.8,
            ao_strength=0.60,
            ao_dist=1.05,
            bump_strength=0.16,
            bump_scale=4.5,
            strata_bump=True,
            z_grad_range=(0.0, 2.2),
            top_sun_strength=0.44,
            edge_highlight=0.20,
        ),
        "cliff_warm": make_stylized_stone_mat(
            "Mat_CliffWarm",
            (0.55, 0.50, 0.43),
            (0.42, 0.38, 0.33),
            highlight_srgb=(0.76, 0.71, 0.63),
            base_dark_srgb=(0.36, 0.32, 0.27),
            roughness=0.82,
            noise_scale=1.05,
            noise_mix=0.22,
            strata_strength=0.26,
            strata_scale=1.5,
            ao_strength=0.54,
            ao_dist=0.95,
            bump_strength=0.15,
            bump_scale=4.2,
            strata_bump=True,
            z_grad_range=(0.0, 2.0),
            top_sun_strength=0.50,
            edge_highlight=0.24,
        ),
        # --- Stylized Boulder Materials ---
        "boulder_light": make_stylized_stone_mat(
            "Mat_BoulderLight",
            (0.56, 0.53, 0.48),
            (0.43, 0.40, 0.37),
            highlight_srgb=(0.76, 0.73, 0.66),
            base_dark_srgb=(0.36, 0.33, 0.30),
            roughness=0.78,
            noise_scale=2.2,
            noise_mix=0.24,
            ao_strength=0.54,
            ao_dist=0.65,
            bump_strength=0.13,
            bump_scale=8.0,
            z_grad_range=(0.0, 0.60),
            top_sun_strength=0.44,
            edge_highlight=0.18,
        ),
        "boulder_mid": make_stylized_stone_mat(
            "Mat_BoulderMid",
            (0.46, 0.43, 0.40),
            (0.35, 0.33, 0.30),
            highlight_srgb=(0.66, 0.63, 0.58),
            base_dark_srgb=(0.29, 0.27, 0.25),
            roughness=0.81,
            noise_scale=2.4,
            noise_mix=0.24,
            ao_strength=0.56,
            ao_dist=0.65,
            bump_strength=0.14,
            bump_scale=8.5,
            z_grad_range=(0.0, 0.60),
            top_sun_strength=0.42,
            edge_highlight=0.18,
        ),
        "boulder_warm": make_stylized_stone_mat(
            "Mat_BoulderWarm",
            (0.60, 0.55, 0.47),
            (0.46, 0.42, 0.36),
            highlight_srgb=(0.79, 0.74, 0.65),
            base_dark_srgb=(0.39, 0.35, 0.30),
            roughness=0.77,
            noise_scale=2.3,
            noise_mix=0.22,
            ao_strength=0.52,
            ao_dist=0.62,
            bump_strength=0.13,
            bump_scale=8.0,
            z_grad_range=(0.0, 0.55),
            top_sun_strength=0.46,
            edge_highlight=0.18,
        ),
        # --- Warm Cream-Tan Cobblestone Curb Materials ---
        "curb_cream": make_stylized_stone_mat(
            "Mat_CurbCream",
            (0.86, 0.78, 0.65),
            (0.75, 0.66, 0.53),
            highlight_srgb=(0.95, 0.90, 0.80),
            base_dark_srgb=(0.63, 0.55, 0.44),
            roughness=0.74,
            noise_scale=6.0,
            noise_mix=0.18,
            ao_strength=0.44,
            ao_dist=0.24,
            bump_strength=0.10,
            bump_scale=17.0,
            z_grad_range=(0.0, 0.14),
            top_sun_strength=0.38,
            edge_highlight=0.14,
        ),
        "curb_sand": make_stylized_stone_mat(
            "Mat_CurbSand",
            (0.76, 0.67, 0.53),
            (0.64, 0.55, 0.43),
            highlight_srgb=(0.88, 0.81, 0.68),
            base_dark_srgb=(0.54, 0.46, 0.36),
            roughness=0.76,
            noise_scale=6.4,
            noise_mix=0.18,
            ao_strength=0.46,
            ao_dist=0.24,
            bump_strength=0.11,
            bump_scale=17.0,
            z_grad_range=(0.0, 0.14),
            top_sun_strength=0.36,
            edge_highlight=0.14,
        ),
        "curb_warm": make_stylized_stone_mat(
            "Mat_CurbWarm",
            (0.82, 0.72, 0.57),
            (0.70, 0.60, 0.47),
            highlight_srgb=(0.92, 0.85, 0.72),
            base_dark_srgb=(0.59, 0.50, 0.39),
            roughness=0.75,
            noise_scale=6.2,
            noise_mix=0.18,
            ao_strength=0.44,
            ao_dist=0.24,
            bump_strength=0.10,
            bump_scale=17.0,
            z_grad_range=(0.0, 0.14),
            top_sun_strength=0.38,
            edge_highlight=0.14,
        ),
        "curb_mortar": make_stylized_stone_mat(
            "Mat_CurbMortar",
            (0.60, 0.53, 0.43),
            (0.50, 0.44, 0.36),
            highlight_srgb=(0.70, 0.63, 0.52),
            roughness=0.88,
            noise_scale=9.0,
            noise_mix=0.20,
            ao_strength=0.52,
            ao_dist=0.20,
            bump_strength=0.12,
            bump_scale=22.0,
            top_sun_strength=0.18,
        ),
    }


# ---- Clean Watertight BMesh Terrain & Curb Builder --------------------------
class TerrainBuilder:
    """Accumulates watertight, outward-normal, non-z-fighting sub-meshes."""

    def __init__(self, name, mats_dict):
        self.name = name
        self.mats = mats_dict
        self.mat_list = []
        self.mat_index = {}
        self.bm = bmesh.new()
        self._island_counter = 0

    def _mid(self, mat_key):
        if mat_key not in self.mat_index:
            self.mat_index[mat_key] = len(self.mat_list)
            self.mat_list.append(self.mats[mat_key])
        return self.mat_index[mat_key]

    def _add_subbm(self, sub, mat_key, matrix=None, smooth=False):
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
        self._island_counter += 1

    def add_cliff_slab(
        self,
        loc,
        rx,
        ry,
        height,
        rings_spec,
        segs=8,
        rot_z=0.0,
        seed=0,
        mat="cliff_main",
        facet_amp=0.16,
        ridge_twist=0.14,
        top_tilt=(0.0, 0.0),
        base_z_off=0.0,
        cap_recess=0.12,
    ):
        """Chunky angular faceted alpine cliff slab with stepped rock ledges.

        Each slab's bottom cap recesses gently inward to `base_z_off + cap_recess` while its
        outer silhouette perimeter rests cleanly at `base_z_off` (~0.0), eliminating coplanar
        bottom-face z-fighting across overlapping cliff slabs while staying 100% watertight.
        """
        rng = random.Random(seed)
        # Bold, varied angular rock face widths (7-9 chiseled sides feel blocky, never tubular!)
        raw_weights = [rng.uniform(0.68, 1.38) for _ in range(segs)]
        total_w = sum(raw_weights)
        angles = []
        acc = 0.0
        for w in raw_weights:
            angles.append(math.tau * acc / total_w)
            acc += w

        base_r_mod = [rng.uniform(1.0 - facet_amp, 1.0 + facet_amp) for _ in range(segs)]
        mid_r_mod = [rng.uniform(1.0 - facet_amp * 0.85, 1.0 + facet_amp * 0.85) for _ in range(segs)]
        z_jitter = [rng.uniform(-0.022, 0.022) for _ in range(segs)]

        sub = bmesh.new()
        rings = []
        n_rings = len(rings_spec)

        for ri, (zf, sx, sy, ox, oy) in enumerate(rings_spec):
            z_base = base_z_off + zf * (height - base_z_off)
            ring = []
            tw = ridge_twist * (zf ** 1.15)
            blend = min(1.0, max(0.0, (zf - 0.22) / 0.56))
            for k in range(segs):
                ang = angles[k] + tw
                ca, sa = math.cos(ang), math.sin(ang)
                rm = base_r_mod[k] * (1.0 - blend) + mid_r_mod[k] * blend
                # Blocky chiseled rock squaring along cardinal planes
                sq = 1.0 + 0.11 * math.cos(4.0 * angles[k] + seed * 0.5)
                px = ox + ca * rx * sx * rm * sq
                py = oy + sa * ry * sy * rm * sq
                if ri == 0:
                    pz = base_z_off
                else:
                    tilt_dz = (px * top_tilt[0] + py * top_tilt[1]) * (zf ** 1.25)
                    rip = z_jitter[k] * height * (0.35 if ri == n_rings - 1 else 0.65) * math.sin(ri * 1.5 + k * 0.9)
                    pz = max(base_z_off + 0.08, z_base + tilt_dz + rip)
                ring.append(sub.verts.new((px, py, pz)))
            rings.append(ring)

        for i in range(n_rings - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(segs):
                k2 = (k + 1) % segs
                sub.faces.new([r0[k], r0[k2], r1[k2], r1[k]])

        # Slightly recessed closed bottom cap (outer perimeter rests on ground, interior never coplanar!)
        bx = sum(v.co.x for v in rings[0]) / segs
        by = sum(v.co.y for v in rings[0]) / segs
        c_bot = sub.verts.new((bx, by, base_z_off + cap_recess))
        for k in range(segs):
            k2 = (k + 1) % segs
            sub.faces.new([rings[0][k2], rings[0][k], c_bot])

        # Chiseled closed top plateau/peak cap
        tx = sum(v.co.x for v in rings[-1]) / segs
        ty = sum(v.co.y for v in rings[-1]) / segs
        tz = sum(v.co.z for v in rings[-1]) / segs + height * 0.022
        c_top = sub.verts.new((tx, ty, tz))
        for k in range(segs):
            k2 = (k + 1) % segs
            sub.faces.new([rings[-1][k], rings[-1][k2], c_top])

        mat4 = Matrix.Translation(loc) @ Euler((0.0, 0.0, rot_z), "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=False)

    def add_stylized_boulder(
        self,
        loc,
        radii=(1.0, 0.85, 0.72),
        rot=(0.0, 0.0, 0.0),
        grid_div=6,
        n_planes=11,
        sharpness=17.5,
        seed=0,
        mat="boulder_light",
        smooth=True,
        flat_base_ratio=0.28,
        taper_top=0.0,
        base_z_off=0.0,
    ):
        """Crisply-beveled faceted stylized boulder via soft-min Voronoi rock planes.

        Uses a smooth bottom grounding blend + subtle center dome lift so resting silhouettes
        sit solidly on Z=0 with zero pinched skirt edges and zero coplanar z-fighting.
        """
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=2.0)
        bmesh.ops.subdivide_edges(sub, edges=sub.edges[:], cuts=grid_div - 1, use_grid_fill=True)

        rng = random.Random(seed)
        planes = []
        golden = math.pi * (3.0 - math.sqrt(5.0))
        for i in range(n_planes):
            y_val = 1.0 - (2.0 * (i + 0.5) / n_planes)
            r_xy = math.sqrt(max(0.0, 1.0 - y_val * y_val))
            theta = golden * i + rng.uniform(-0.35, 0.35)
            nrm = Vector((
                math.cos(theta) * r_xy + rng.uniform(-0.16, 0.16),
                math.sin(theta) * r_xy + rng.uniform(-0.16, 0.16),
                y_val + rng.uniform(-0.16, 0.16),
            )).normalized()
            dist = rng.uniform(0.84, 1.05)
            planes.append((nrm, dist))

        # Dedicated broad sunlit top chisel facet
        top_n = Vector((rng.uniform(-0.20, 0.20), rng.uniform(-0.20, 0.20), 1.0)).normalized()
        planes.append((top_n, rng.uniform(0.85, 0.94)))

        rx, ry, rz = radii
        for v in sub.verts:
            u = v.co.normalized()
            terms = []
            for nrm, d in planes:
                dot = u.dot(nrm)
                if dot > 0.18:
                    terms.append(d / dot)
            if not terms:
                r_eval = 1.0
            else:
                t_min = min(terms)
                s_exp = sum(math.exp(-sharpness * (t - t_min)) for t in terms)
                r_eval = t_min - math.log(max(s_exp, 1e-12)) / sharpness
                r_eval = max(0.56, min(1.22, r_eval))

            p = u * r_eval
            if taper_top > 0.0 and p.z > 0.0:
                tf = 1.0 - taper_top * (p.z ** 1.15)
                p.x *= tf
                p.y *= tf
            v.co = Vector((p.x * rx, p.y * ry, p.z * rz))

        rot_m = Euler(rot, "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(sub, matrix=rot_m, verts=sub.verts[:])

        # Smoothly compress lower belly instead of hard-slicing -> clean rounded base lip,
        # zero edge pinching, AND slightly curved underside so overlapping boulders never z-fight!
        min_z = min(v.co.z for v in sub.verts)
        max_z = max(v.co.z for v in sub.verts)
        span_z = max(max_z - min_z, 1e-4)
        cut_z = min_z + span_z * flat_base_ratio

        for v in sub.verts:
            if v.co.z < cut_z:
                depth = (cut_z - v.co.z) / max(cut_z - min_z, 1e-4)
                # Compress below cut_z into a gentle 3.5 cm cushion instead of a flat coplanar plane
                v.co.z = cut_z - 0.035 * (1.0 - (1.0 - depth) ** 2)
                tuck = 1.0 - 0.06 * (depth ** 1.4)
                v.co.x *= tuck
                v.co.y *= tuck

        new_min_z = min(v.co.z for v in sub.verts)
        shift = Vector((loc[0], loc[1], loc[2] + base_z_off - new_min_z))
        bmesh.ops.translate(sub, vec=shift, verts=sub.verts[:])

        self._add_subbm(sub, mat, None, smooth=smooth)

    def add_rounded_cobble_straight(
        self,
        x0,
        x1,
        width,
        height,
        y_off=0.0,
        corner_r=0.075,
        mat="curb_cream",
        seed=0,
        base_z=0.004,
        flush_left=False,
        flush_right=False,
    ):
        """Chunky pillowed rounded cobblestone block along X, cleanly resting on mortar bed."""
        rng = random.Random(seed)
        lx = (x1 - x0) * 0.5
        ly = width * 0.5
        cx = (x0 + x1) * 0.5
        cr = min(corner_r, lx * 0.42, ly * 0.42)

        corners = [
            (lx - cr,  ly - cr, 0.0,           math.pi * 0.5),
            (-lx + cr, ly - cr, math.pi * 0.5, math.pi),
            (-lx + cr, -ly + cr, math.pi,      math.pi * 1.5),
            (lx - cr,  -ly + cr, math.pi * 1.5, math.tau),
        ]
        perim = []
        pts_per_corner = 4
        for ccx, ccy, a0, a1 in corners:
            for j in range(pts_per_corner):
                t = j / (pts_per_corner - 1)
                a = a0 + (a1 - a0) * t
                perim.append((ccx + cr * math.cos(a), ccy + cr * math.sin(a)))

        v_rings = [
            (0.00, 0.012, 0.012, 0.000),
            (0.14, 0.000, 0.000, 0.000),
            (0.66, 0.006, 0.008, 0.000),
            (0.84, 0.032, 0.034, 0.006),
            (0.95, 0.078, 0.082, 0.012),
        ]

        sub = bmesh.new()
        rings = []
        n_p = len(perim)
        wob_phase = rng.uniform(0.0, math.tau)
        h_span = height - base_z

        for ri, (zf, sx, sy, dz) in enumerate(v_rings):
            ring = []
            for k, (px, py) in enumerate(perim):
                ux = px / max(lx, 1e-5)
                uy = py / max(ly, 1e-5)
                in_x = sx
                if flush_left and px < -lx * 0.5:
                    in_x *= 0.65
                if flush_right and px > lx * 0.5:
                    in_x *= 0.65
                nx = px - math.copysign(min(abs(px), in_x), px) * abs(ux)
                ny = py - math.copysign(min(abs(py), sy), py) * abs(uy)
                wob = 0.004 * math.sin(k * 0.9 + wob_phase) if ri in (1, 2, 3) else 0.0
                if ri == 0:
                    nz = base_z
                else:
                    nz = base_z + zf * h_span + dz * (1.0 - 0.5 * (ux * ux + uy * uy)) + wob
                ring.append(sub.verts.new((cx + nx, y_off + ny, nz)))
            rings.append(ring)

        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(n_p):
                k2 = (k + 1) % n_p
                sub.faces.new([r0[k], r0[k2], r1[k2], r1[k]])

        # Slightly recessed bottom cap center -> guarantees zero coplanar z-fighting with mortar!
        c_bot = sub.verts.new((cx, y_off, base_z + 0.018))
        for k in range(n_p):
            k2 = (k + 1) % n_p
            sub.faces.new([rings[0][k2], rings[0][k], c_bot])

        c_top = sub.verts.new((cx, y_off, height))
        for k in range(n_p):
            k2 = (k + 1) % n_p
            sub.faces.new([rings[-1][k], rings[-1][k2], c_top])

        self._add_subbm(sub, mat, None, smooth=True)

    def add_rounded_cobble_arc(
        self,
        center_xy,
        r_inner,
        r_outer,
        theta0,
        theta1,
        height,
        mat="curb_cream",
        seed=0,
        base_z=0.004,
    ):
        """Chunky pillowed curved wedge cobblestone block along polar arc."""
        rng = random.Random(seed)
        cx, cy = center_xy
        r_mid = 0.5 * (r_inner + r_outer)
        t_mid = 0.5 * (theta0 + theta1)
        half_dr = 0.5 * (r_outer - r_inner)
        half_dt = 0.5 * (theta1 - theta0)

        cr_t = 0.24
        cr_r = 0.28
        corners = [
            ( 1.0 - cr_t,  1.0 - cr_r, 0.0,           math.pi * 0.5),
            (-1.0 + cr_t,  1.0 - cr_r, math.pi * 0.5, math.pi),
            (-1.0 + cr_t, -1.0 + cr_r, math.pi,       math.pi * 1.5),
            ( 1.0 - cr_t, -1.0 + cr_r, math.pi * 1.5, math.tau),
        ]
        uv_perim = []
        pts_per_corner = 4
        for uc, vc, a0, a1 in corners:
            for j in range(pts_per_corner):
                t = j / (pts_per_corner - 1)
                a = a0 + (a1 - a0) * t
                uv_perim.append((uc + cr_t * math.cos(a), vc + cr_r * math.sin(a)))

        dense_uv = []
        for idx, pt in enumerate(uv_perim):
            dense_uv.append(pt)
            nxt = uv_perim[(idx + 1) % len(uv_perim)]
            if idx in (3, 11):
                dense_uv.append((0.5 * (pt[0] + nxt[0]), 0.5 * (pt[1] + nxt[1])))

        v_rings = [
            (0.00, 0.04, 0.05, 0.000),
            (0.14, 0.00, 0.00, 0.000),
            (0.66, 0.02, 0.03, 0.000),
            (0.84, 0.11, 0.14, 0.006),
            (0.95, 0.26, 0.32, 0.012),
        ]

        sub = bmesh.new()
        rings = []
        n_p = len(dense_uv)
        wob_phase = rng.uniform(0.0, math.tau)
        h_span = height - base_z

        for ri, (zf, sh_t, sh_r, dz) in enumerate(v_rings):
            ring = []
            for k, (ut, ur) in enumerate(dense_uv):
                ut_s = ut * (1.0 - sh_t)
                ur_s = ur * (1.0 - sh_r)
                th = t_mid + ut_s * half_dt
                rr = r_mid + ur_s * half_dr
                px = cx + rr * math.cos(th)
                py = cy + rr * math.sin(th)
                wob = 0.0035 * math.sin(k * 0.8 + wob_phase) if ri in (1, 2, 3) else 0.0
                if ri == 0:
                    nz = base_z
                else:
                    nz = base_z + zf * h_span + dz * (1.0 - 0.45 * (ut * ut + ur * ur)) + wob
                ring.append(sub.verts.new((px, py, nz)))
            rings.append(ring)

        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(n_p):
                k2 = (k + 1) % n_p
                sub.faces.new([r0[k], r0[k2], r1[k2], r1[k]])

        mx = cx + r_mid * math.cos(t_mid)
        my = cy + r_mid * math.sin(t_mid)
        c_bot = sub.verts.new((mx, my, base_z + 0.018))
        for k in range(n_p):
            k2 = (k + 1) % n_p
            sub.faces.new([rings[0][k2], rings[0][k], c_bot])

        c_top = sub.verts.new((mx, my, height))
        for k in range(n_p):
            k2 = (k + 1) % n_p
            sub.faces.new([rings[-1][k], rings[-1][k2], c_top])

        self._add_subbm(sub, mat, None, smooth=True)

    def add_mortar_strip_straight(self, x0, x1, width, height, mat="curb_mortar"):
        """Continuous mortar bedding base strip strictly at Z=0.0, tucked cleanly under stones."""
        sub = bmesh.new()
        hw = width * 0.5
        hw_top = hw * 0.88
        v0 = [
            sub.verts.new((x0, -hw, 0.0)),
            sub.verts.new((x0,  hw, 0.0)),
            sub.verts.new((x0,  hw_top, height)),
            sub.verts.new((x0, -hw_top, height)),
        ]
        v1 = [
            sub.verts.new((x1, -hw, 0.0)),
            sub.verts.new((x1,  hw, 0.0)),
            sub.verts.new((x1,  hw_top, height)),
            sub.verts.new((x1, -hw_top, height)),
        ]
        for k in range(4):
            k2 = (k + 1) % 4
            sub.faces.new([v0[k], v1[k], v1[k2], v0[k2]])
        sub.faces.new([v0[3], v0[2], v0[1], v0[0]])
        sub.faces.new([v1[0], v1[1], v1[2], v1[3]])
        self._add_subbm(sub, mat, None, smooth=False)

    def add_mortar_strip_arc(self, center_xy, r_inner, r_outer, theta0, theta1, height, segs=18, mat="curb_mortar"):
        """Continuous curved mortar bedding base strip strictly at Z=0.0."""
        sub = bmesh.new()
        cx, cy = center_xy
        inset = (r_outer - r_inner) * 0.06
        ri_top = r_inner + inset
        ro_top = r_outer - inset

        profiles = []
        for i in range(segs + 1):
            t = theta0 + (theta1 - theta0) * (i / segs)
            ct, st = math.cos(t), math.sin(t)
            ring = [
                sub.verts.new((cx + r_inner * ct, cy + r_inner * st, 0.0)),
                sub.verts.new((cx + r_outer * ct, cy + r_outer * st, 0.0)),
                sub.verts.new((cx + ro_top * ct,  cy + ro_top * st,  height)),
                sub.verts.new((cx + ri_top * ct,  cy + ri_top * st,  height)),
            ]
            profiles.append(ring)

        for i in range(segs):
            p0, p1 = profiles[i], profiles[i + 1]
            for k in range(4):
                k2 = (k + 1) % 4
                sub.faces.new([p0[k], p1[k], p1[k2], p0[k2]])

        sub.faces.new([profiles[0][3], profiles[0][2], profiles[0][1], profiles[0][0]])
        sub.faces.new([profiles[-1][0], profiles[-1][1], profiles[-1][2], profiles[-1][3]])
        self._add_subbm(sub, mat, None, smooth=False)

    def finalize(self, ground_to_zero=True, target_dims=None, center_xy=True):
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
                sx = target_dims[0] / cur[0] if target_dims[0] and cur[0] > 1e-5 else 1.0
                sy = target_dims[1] / cur[1] if target_dims[1] and cur[1] > 1e-5 else 1.0
                sz = target_dims[2] / cur[2] if target_dims[2] and cur[2] > 1e-5 else 1.0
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
# ASSET 1: SM_CliffWall_A (~26 x 12 x 22 studs -> 7.28 x 3.36 x 6.16 m)
# Wide chunky faceted stylized alpine cliff wall with dramatic layered stone ledges
# =============================================================================
def build_cliff_wall_a(mats):
    tb = TerrainBuilder("SM_CliffWall_A", mats)

    # Bold terraced horizontal ledge profiles (chunky blocky alpine cliff strata!)
    prof_hero = [
        (0.00, 1.10, 1.10,  0.00,  0.00),  # wide grounded cliff base
        (0.22, 1.02, 1.00,  0.02, -0.04),
        (0.36, 1.06, 1.05,  0.04, -0.08),  # crisp overhanging lower rock shelf lip
        (0.41, 0.84, 0.82,  0.05,  0.08),  # deep stepped horizontal stone ledge!
        (0.64, 0.82, 0.80,  0.03,  0.10),
        (0.73, 0.87, 0.84,  0.02,  0.06),  # second overhanging strata shelf lip
        (0.78, 0.68, 0.66,  0.00,  0.14),  # upper alpine terrace ledge
        (0.95, 0.62, 0.58, -0.02,  0.16),
        (1.00, 0.50, 0.46, -0.02,  0.16),  # broad flat-ish plateau crest
    ]
    prof_wall = [
        (0.00, 1.10, 1.08,  0.00,  0.00),
        (0.28, 1.02, 0.98,  0.00, -0.04),
        (0.47, 1.05, 1.02, -0.03, -0.06),  # dramatic mid cliff overhang
        (0.53, 0.80, 0.78,  0.02,  0.08),  # prominent mid terrace ledge
        (0.80, 0.76, 0.72,  0.03,  0.10),
        (0.94, 0.66, 0.60,  0.02,  0.12),
        (1.00, 0.52, 0.46,  0.02,  0.12),
    ]
    prof_shelf = [
        (0.00, 1.10, 1.08,  0.00,  0.00),
        (0.40, 1.02, 1.00,  0.00, -0.03),
        (0.74, 1.06, 1.04,  0.00, -0.06),  # chunky climbable front shelf lip
        (0.86, 0.86, 0.82,  0.00,  0.02),
        (1.00, 0.70, 0.64,  0.00,  0.04),
    ]
    prof_talus = [
        (0.00, 1.14, 1.12,  0.00,  0.00),
        (0.48, 0.98, 0.96,  0.00,  0.00),
        (0.84, 0.74, 0.70,  0.02,  0.02),
        (1.00, 0.44, 0.40,  0.02,  0.02),
    ]

    # Broad wide blocky slabs (8-9 angular sides, wider in X -> cohesive terraced cliff wall!)
    # Non-coplanar base_z_off + cap_recess eliminates bottom z-fighting while grounding cleanly at Z=0!
    slabs = [
        # (loc, rx, ry, h, prof, segs, rot_z, seed, mat, facet_amp, twist, tilt, base_z, recess)
        (( 0.08,  0.16, 0.0), 2.15, 1.38, 6.16, prof_hero,  9,  0.08, 101, "cliff_main", 0.16,  0.10, ( 0.04,  0.05), 0.000, 0.14),
        ((-1.95,  0.22, 0.0), 1.82, 1.28, 5.25, prof_wall,  8, -0.18, 102, "cliff_dark", 0.17, -0.10, (-0.05,  0.04), 0.004, 0.18),
        (( 2.08,  0.12, 0.0), 1.76, 1.30, 5.52, prof_wall,  8,  0.22, 103, "cliff_warm", 0.16,  0.12, ( 0.05,  0.04), 0.008, 0.22),
        ((-3.10,  0.04, 0.0), 1.05, 1.08, 3.60, prof_shelf, 8,  0.34, 104, "cliff_main", 0.16, -0.08, (-0.06,  0.03), 0.012, 0.26),
        (( 3.14, -0.02, 0.0), 1.02, 1.04, 3.92, prof_shelf, 8, -0.30, 105, "cliff_dark", 0.16,  0.08, ( 0.06,  0.03), 0.016, 0.30),
        ((-1.10, -0.82, 0.0), 1.48, 0.86, 2.72, prof_shelf, 8,  0.14, 106, "cliff_warm", 0.15,  0.06, ( 0.02,  0.06), 0.020, 0.16),
        (( 1.28, -0.86, 0.0), 1.38, 0.82, 2.15, prof_shelf, 8, -0.20, 107, "cliff_main", 0.15, -0.06, (-0.03,  0.05), 0.024, 0.20),
        ((-0.10,  0.86, 0.0), 2.45, 0.88, 4.70, prof_wall,  8,  0.04, 108, "cliff_dark", 0.15,  0.08, ( 0.02, -0.05), 0.028, 0.24),
        # 3 chunky angular basal talus blocks anchoring the front foot cleanly
        (( 0.08, -1.16, 0.0), 0.84, 0.56, 1.18, prof_talus, 7,  0.28, 109, "cliff_dark", 0.18,  0.05, ( 0.00,  0.00), 0.002, 0.10),
        ((-2.42, -0.84, 0.0), 0.78, 0.52, 1.05, prof_talus, 7, -0.38, 110, "cliff_warm", 0.18, -0.05, ( 0.00,  0.00), 0.006, 0.12),
        (( 2.54, -0.78, 0.0), 0.74, 0.50, 0.98, prof_talus, 7,  0.46, 111, "cliff_main", 0.18,  0.05, ( 0.00,  0.00), 0.010, 0.14),
    ]
    for loc, rx, ry, h, prof, segs, rz, sd, mkey, famp, tw, tilt, bz, rec in slabs:
        tb.add_cliff_slab(
            loc=loc, rx=rx, ry=ry, height=h, rings_spec=prof, segs=segs, rot_z=rz,
            seed=sd, mat=mkey, facet_amp=famp, ridge_twist=tw, top_tilt=tilt,
            base_z_off=bz, cap_recess=rec,
        )

    return tb.finalize(
        ground_to_zero=True,
        target_dims=(26.0 * STUD, 12.0 * STUD, 22.0 * STUD),
        center_xy=True,
    )


# =============================================================================
# ASSET 2: SM_CliffWall_B (~20 x 14 x 32 studs -> 5.60 x 3.92 x 8.96 m)
# Taller dramatic angular rocky mountain outcrop/pillar with stepped facets
# =============================================================================
def build_cliff_wall_b(mats):
    tb = TerrainBuilder("SM_CliffWall_B", mats)

    # Dramatic angular stepped mountain spire profile
    prof_spire = [
        (0.00, 1.14, 1.12,  0.00,  0.00),
        (0.18, 1.02, 1.00, -0.03,  0.02),
        (0.33, 1.06, 1.04, -0.06,  0.04),  # bold lower crag overhang
        (0.39, 0.82, 0.80, -0.02,  0.08),  # crisp angular rock shelf step
        (0.58, 0.76, 0.74,  0.06,  0.06),
        (0.66, 0.80, 0.76,  0.10,  0.04),  # upper shoulder overhang
        (0.73, 0.56, 0.54,  0.16,  0.05),  # dramatic spire step
        (0.89, 0.42, 0.38,  0.22,  0.06),
        (0.96, 0.26, 0.22,  0.25,  0.06),  # chiseled rocky alpine summit crest
        (1.00, 0.14, 0.12,  0.26,  0.06),
    ]
    prof_subpeak = [
        (0.00, 1.12, 1.10,  0.00,  0.00),
        (0.24, 1.00, 0.98,  0.02,  0.00),
        (0.46, 0.98, 0.94,  0.06,  0.02),
        (0.53, 0.74, 0.72,  0.04,  0.05),
        (0.80, 0.58, 0.54,  0.00,  0.06),
        (0.94, 0.38, 0.34, -0.02,  0.06),
        (1.00, 0.20, 0.18, -0.02,  0.06),
    ]
    prof_bastion = [
        (0.00, 1.12, 1.10,  0.00,  0.00),
        (0.30, 1.02, 1.00,  0.00, -0.03),
        (0.56, 1.06, 1.02, -0.03, -0.05),
        (0.64, 0.80, 0.78,  0.02,  0.05),
        (0.90, 0.68, 0.64,  0.04,  0.07),
        (1.00, 0.50, 0.46,  0.04,  0.07),
    ]
    prof_talus = [
        (0.00, 1.14, 1.12, 0.0, 0.0),
        (0.48, 0.96, 0.94, 0.0, 0.0),
        (0.84, 0.70, 0.68, 0.0, 0.0),
        (1.00, 0.38, 0.36, 0.0, 0.0),
    ]

    slabs = [
        ((-0.14,  0.08, 0.0), 1.82, 1.56, 8.96, prof_spire,   9,  0.14, 201, "cliff_main", 0.18,  0.18, ( 0.07,  0.05), 0.000, 0.16),
        (( 1.42, -0.14, 0.0), 1.34, 1.24, 6.38, prof_subpeak, 8, -0.26, 202, "cliff_warm", 0.18, -0.14, (-0.06,  0.04), 0.005, 0.22),
        ((-1.56, -0.22, 0.0), 1.28, 1.18, 5.05, prof_bastion, 8,  0.30, 203, "cliff_dark", 0.17,  0.12, (-0.05,  0.05), 0.010, 0.26),
        (( 0.14, -1.12, 0.0), 1.38, 0.96, 3.85, prof_bastion, 8, -0.12, 204, "cliff_warm", 0.17, -0.08, ( 0.03,  0.06), 0.015, 0.18),
        (( 0.06,  1.08, 0.0), 1.84, 1.02, 5.82, prof_subpeak, 8,  0.08, 205, "cliff_dark", 0.16,  0.12, ( 0.03, -0.05), 0.020, 0.28),
        (( 1.98,  0.42, 0.0), 0.96, 0.94, 3.12, prof_bastion, 7,  0.48, 206, "cliff_main", 0.18, -0.08, ( 0.00,  0.00), 0.025, 0.20),
        ((-2.02,  0.46, 0.0), 0.92, 0.90, 2.65, prof_bastion, 7, -0.42, 207, "cliff_warm", 0.18,  0.08, ( 0.00,  0.00), 0.030, 0.24),
        ((-0.96, -1.38, 0.0), 0.76, 0.60, 1.48, prof_talus,   7,  0.22, 208, "cliff_dark", 0.18,  0.05, ( 0.00,  0.00), 0.003, 0.12),
        (( 1.32, -1.26, 0.0), 0.74, 0.58, 1.34, prof_talus,   7, -0.34, 209, "cliff_main", 0.18, -0.05, ( 0.00,  0.00), 0.007, 0.14),
    ]
    for loc, rx, ry, h, prof, segs, rz, sd, mkey, famp, tw, tilt, bz, rec in slabs:
        tb.add_cliff_slab(
            loc=loc, rx=rx, ry=ry, height=h, rings_spec=prof, segs=segs, rot_z=rz,
            seed=sd, mat=mkey, facet_amp=famp, ridge_twist=tw, top_tilt=tilt,
            base_z_off=bz, cap_recess=rec,
        )

    return tb.finalize(
        ground_to_zero=True,
        target_dims=(20.0 * STUD, 14.0 * STUD, 32.0 * STUD),
        center_xy=True,
    )


# =============================================================================
# ASSET 3: SM_BoulderCluster_A (~10.0 x 8.0 x 5.2 studs -> 2.80 x 2.24 x 1.46 m)
# Cluster of 3 smooth chunky stylized boulders nestled together
# =============================================================================
def build_boulder_cluster_a(mats):
    tb = TerrainBuilder("SM_BoulderCluster_A", mats)

    # 1. Hero main chunky shoreline boulder
    tb.add_stylized_boulder(
        loc=(-0.38, 0.16, 0.0),
        radii=(1.08, 0.94, 0.88),
        rot=(0.08, -0.10, 0.35),
        grid_div=6,
        n_planes=11,
        sharpness=17.5,
        seed=301,
        mat="boulder_light",
        smooth=True,
        flat_base_ratio=0.28,
        base_z_off=0.000,
    )
    # 2. Medium companion boulder nestled tightly on front-right
    tb.add_stylized_boulder(
        loc=(0.76, -0.18, 0.0),
        radii=(0.76, 0.68, 0.64),
        rot=(-0.10, 0.12, -0.52),
        grid_div=6,
        n_planes=10,
        sharpness=17.0,
        seed=302,
        mat="boulder_warm",
        smooth=True,
        flat_base_ratio=0.30,
        base_z_off=0.005,
    )
    # 3. Cozy smaller accent boulder tucked into the front-left notch
    tb.add_stylized_boulder(
        loc=(-0.56, -0.68, 0.0),
        radii=(0.54, 0.48, 0.42),
        rot=(0.12, 0.08, 0.95),
        grid_div=5,
        n_planes=9,
        sharpness=16.5,
        seed=303,
        mat="boulder_mid",
        smooth=True,
        flat_base_ratio=0.30,
        base_z_off=0.010,
    )

    return tb.finalize(
        ground_to_zero=True,
        target_dims=(10.0 * STUD, 8.0 * STUD, 5.2 * STUD),
        center_xy=True,
    )


# =============================================================================
# ASSET 4: SM_BoulderCluster_B (~7.5 x 6.5 x 7.5 studs -> 2.10 x 1.82 x 2.10 m)
# Taller 2-rock stylized outcrop cluster
# =============================================================================
def build_boulder_cluster_b(mats):
    tb = TerrainBuilder("SM_BoulderCluster_B", mats)

    # 1. Primary tall monolithic stylized rock (slightly canted heroic balance)
    tb.add_stylized_boulder(
        loc=(-0.22, 0.10, 0.0),
        radii=(0.84, 0.78, 1.32),
        rot=(0.06, -0.14, 0.24),
        grid_div=6,
        n_planes=12,
        sharpness=18.5,
        seed=401,
        mat="boulder_mid",
        smooth=True,
        flat_base_ratio=0.25,
        taper_top=0.26,
        base_z_off=0.000,
    )
    # 2. Secondary chunky companion rock nestled snugly on lower front-right flank
    tb.add_stylized_boulder(
        loc=(0.54, -0.26, 0.0),
        radii=(0.64, 0.58, 0.78),
        rot=(-0.08, 0.16, -0.65),
        grid_div=6,
        n_planes=10,
        sharpness=17.5,
        seed=402,
        mat="boulder_warm",
        smooth=True,
        flat_base_ratio=0.28,
        taper_top=0.14,
        base_z_off=0.006,
    )

    return tb.finalize(
        ground_to_zero=True,
        target_dims=(7.5 * STUD, 6.5 * STUD, 7.5 * STUD),
        center_xy=True,
    )


# =============================================================================
# ASSET 5: SM_RoadCurb_Straight (~12.0 x 1.8 x 1.0 studs -> 3.36 x 0.504 x 0.28 m)
# Segment of chunky rounded warm cream-tan cobblestone curb blocks along X (tileable)
# =============================================================================
def build_road_curb_straight(mats):
    tb = TerrainBuilder("SM_RoadCurb_Straight", mats)

    total_len = 12.0 * STUD   # 3.360 m
    curb_w = 1.8 * STUD       # 0.504 m
    curb_h = 1.0 * STUD       # 0.280 m
    half_len = total_len * 0.5

    # Continuous recessed mortar bedding strip resting cleanly at Z=0.0,
    # tucked slightly inside the end cobblestones so ends look cleanly stone-finished!
    tb.add_mortar_strip_straight(
        x0=-half_len + 0.018,
        x1=half_len - 0.018,
        width=curb_w * 0.72,
        height=curb_h * 0.44,
        mat="curb_mortar",
    )

    # 6 chunky rounded cobblestones lined smoothly along X (seamless tileable ends!)
    n_stones = 6
    step = total_len / n_stones
    gap = 0.012
    stone_mats = ["curb_cream", "curb_sand", "curb_warm", "curb_cream", "curb_warm", "curb_sand"]
    h_scales = [1.00, 0.96, 1.00, 0.97, 0.99, 0.96]
    w_scales = [1.00, 0.97, 0.99, 1.00, 0.97, 0.99]
    y_jits = [0.000, 0.005, -0.004, 0.004, -0.005, 0.000]

    for i in range(n_stones):
        x0 = -half_len + i * step + (0.0 if i == 0 else gap * 0.5)
        x1 = -half_len + (i + 1) * step - (0.0 if i == n_stones - 1 else gap * 0.5)
        tb.add_rounded_cobble_straight(
            x0=x0,
            x1=x1,
            width=curb_w * w_scales[i],
            height=curb_h * h_scales[i],
            y_off=y_jits[i],
            corner_r=0.072,
            mat=stone_mats[i],
            seed=500 + i,
            base_z=0.004,
            flush_left=(i == 0),
            flush_right=(i == n_stones - 1),
        )

    return tb.finalize(
        ground_to_zero=True,
        target_dims=(total_len, curb_w, curb_h),
        center_xy=True,
    )


# =============================================================================
# ASSET 6: SM_RoadCurb_Corner (~6.0 x 6.0 x 1.0 studs -> 1.68 x 1.68 x 0.28 m)
# Smooth 90-degree curved arc of chunky rounded warm cream-tan curb stones
# =============================================================================
def build_road_curb_corner(mats):
    tb = TerrainBuilder("SM_RoadCurb_Corner", mats)

    r_outer = 6.0 * STUD      # 1.680 m -> 90 deg arc spans exact 6.0 x 6.0 studs!
    curb_w = 1.8 * STUD       # 0.504 m (matches SM_RoadCurb_Straight exactly!)
    r_inner = r_outer - curb_w
    curb_h = 1.0 * STUD       # 0.280 m (matches SM_RoadCurb_Straight exactly!)

    center_xy = (-r_outer * 0.5, r_outer * 0.5)
    t_start = -math.pi * 0.5
    t_end = 0.0

    # Continuous curved mortar bedding strip strictly at Z=0.0, tucked cleanly inside stone ends
    margin_r = curb_w * 0.14
    tb.add_mortar_strip_arc(
        center_xy=center_xy,
        r_inner=r_inner + margin_r,
        r_outer=r_outer - margin_r,
        theta0=t_start + 0.015,
        theta1=t_end - 0.015,
        height=curb_h * 0.44,
        segs=18,
        mat="curb_mortar",
    )

    # 5 chunky rounded wedge cobblestones smoothly following the 90-degree arc
    n_stones = 5
    d_theta = (t_end - t_start) / n_stones
    gap_rad = 0.0085
    stone_mats = ["curb_cream", "curb_warm", "curb_sand", "curb_cream", "curb_warm"]
    h_scales = [1.00, 0.97, 1.00, 0.96, 0.99]

    for i in range(n_stones):
        th0 = t_start + i * d_theta + (0.0 if i == 0 else gap_rad * 0.5)
        th1 = t_start + (i + 1) * d_theta - (0.0 if i == n_stones - 1 else gap_rad * 0.5)
        tb.add_rounded_cobble_arc(
            center_xy=center_xy,
            r_inner=r_inner,
            r_outer=r_outer,
            theta0=th0,
            theta1=th1,
            height=curb_h * h_scales[i],
            mat=stone_mats[i],
            seed=600 + i,
            base_z=0.004,
        )

    return tb.finalize(
        ground_to_zero=True,
        target_dims=(r_outer, r_outer, curb_h),
        center_xy=True,
    )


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

    # Isolate object from all others during Cycles bake so AO never cross-occludes
    hidden_prev = []
    for other in bpy.data.objects:
        if other != ob:
            hidden_prev.append((other, other.hide_render, other.hide_viewport))
            other.hide_render = True
            other.hide_viewport = True

    # 2. Bake Maps (OPTIX GPU, fallback to CPU if GPU fails/OOM)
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

    ob.data.calc_loop_triangles()
    tri_count = len(ob.data.loop_triangles)

    dims_m = tuple(round(d, 4) for d in ob.dimensions)
    dims_studs = tuple(round(d / STUD, 2) for d in ob.dimensions)

    return {
        "name": ob.name,
        "glb": glb_path,
        "glb_bytes": os.path.getsize(glb_path) if os.path.exists(glb_path) else 0,
        "tris": tri_count,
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
def setup_cycles_preview(sc, width=1600, height=900, samples=32):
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
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass

    w = bpy.data.worlds.new("PreviewWorld")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = srgb_to_linear((0.74, 0.83, 0.92))
    bg.inputs["Strength"].default_value = 0.78


def add_studio_lights():
    lights = []
    ld1 = bpy.data.lights.new("KeySun", type="SUN")
    ld1.energy = 3.6
    ld1.color = (1.0, 0.95, 0.86)
    ld1.angle = math.radians(4.0)
    lo1 = bpy.data.objects.new("KeySun", ld1)
    lo1.rotation_euler = (math.radians(46), math.radians(16), math.radians(-42))
    bpy.context.collection.objects.link(lo1)
    lights.append(lo1)

    ld2 = bpy.data.lights.new("FillArea", type="AREA")
    ld2.energy = 320.0
    ld2.size = 10.0
    ld2.color = (0.82, 0.91, 1.0)
    lo2 = bpy.data.objects.new("FillArea", ld2)
    lo2.location = (9.5, -9.5, 6.5)
    lo2.rotation_euler = (math.radians(58), 0, math.radians(45))
    bpy.context.collection.objects.link(lo2)
    lights.append(lo2)

    ld3 = bpy.data.lights.new("RimArea", type="AREA")
    ld3.energy = 280.0
    ld3.size = 8.0
    ld3.color = (1.0, 0.93, 0.80)
    lo3 = bpy.data.objects.new("RimArea", ld3)
    lo3.location = (-7.5, 11.0, 8.5)
    lo3.rotation_euler = (math.radians(52), 0, math.radians(150))
    bpy.context.collection.objects.link(lo3)
    lights.append(lo3)
    return lights


def render_turntable_view(obs, out_path, az_deg=-18.0, el_deg=22.0, pad=1.24, width=1600, height=900, ground_plane=True):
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
    # Bias camera aim slightly down toward center of mass so foreground props have plenty of room!
    center.z = mn.z + (mx.z - mn.z) * 0.44
    size = mx - mn
    radius = max(size.length * 0.5, 0.6)

    g_ob = None
    if ground_plane:
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, cap_tris=True, segments=64, radius=max(30.0, radius * 5.0))
        me = bpy.data.meshes.new("_PreviewGround")
        bm.to_mesh(me)
        bm.free()
        gmat = bpy.data.materials.new("_PreviewGroundMat")
        gmat.use_nodes = True
        gbsdf = gmat.node_tree.nodes.get("Principled BSDF")
        gbsdf.inputs["Base Color"].default_value = srgb_to_linear((0.66, 0.74, 0.63))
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
BUILDERS = {
    "cliff_a": ("SM_CliffWall_A", build_cliff_wall_a),
    "cliff_b": ("SM_CliffWall_B", build_cliff_wall_b),
    "boulder_a": ("SM_BoulderCluster_A", build_boulder_cluster_a),
    "boulder_b": ("SM_BoulderCluster_B", build_boulder_cluster_b),
    "curb_straight": ("SM_RoadCurb_Straight", build_road_curb_straight),
    "curb_corner": ("SM_RoadCurb_Corner", build_road_curb_corner),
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

    built_obs = {}
    report = {}

    for key in args.assets:
        _, fn = BUILDERS[key]
        ob = fn(mats)
        report[ob.name] = run_asset_pipeline(ob, res=args.res, margin_px=8, samples=args.samples)
        built_obs[ob.name] = ob

    # Save clean .blend file with all assets cleanly at world origin (0, 0, 0)
    blend_path = os.path.join(KIT_DIR, "BaseTerrainKit.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    # Render clean Cycles studio lineup preview (and foreground detail closeup)
    if not args.skip_previews and built_obs:
        saved_locs = {n: o.location.copy() for n, o in built_obs.items()}
        previews = []

        # Clean two-row showcase lineup with generous breathing room around all 6 assets!
        lineup_pos = {
            "SM_CliffWall_A":       (-3.80,  2.00, 0.0),
            "SM_CliffWall_B":       ( 3.60,  2.20, 0.0),
            "SM_BoulderCluster_A":  (-4.50, -2.35, 0.0),
            "SM_BoulderCluster_B":  (-1.35, -2.30, 0.0),
            "SM_RoadCurb_Straight": ( 2.05, -2.55, 0.0),
            "SM_RoadCurb_Corner":   ( 5.15, -2.10, 0.0),
        }
        for name, ob in built_obs.items():
            if name in lineup_pos:
                ob.location = lineup_pos[name]
        bpy.context.view_layer.update()

        lineup_brain = os.path.join(BRAIN_DIR, "base_terrain_kit_lineup.png")
        lineup_kit = os.path.join(KIT_DIR, "review_lineup.png")
        render_turntable_view(
            list(built_obs.values()),
            lineup_brain,
            az_deg=-15.0,
            el_deg=22.0,
            pad=1.24,
            width=1600,
            height=900,
        )
        shutil.copy2(lineup_brain, lineup_kit)
        previews.extend([lineup_brain, lineup_kit])

        # Dedicated closeup of Boulders + Road Curbs with clean separation
        fg_names = ["SM_BoulderCluster_A", "SM_BoulderCluster_B", "SM_RoadCurb_Straight", "SM_RoadCurb_Corner"]
        fg_obs = [built_obs[n] for n in fg_names if n in built_obs]
        if fg_obs:
            for name, ob in built_obs.items():
                ob.hide_render = name not in fg_names
            fg_pos = {
                "SM_BoulderCluster_A":  (-3.55,  0.15, 0.0),
                "SM_BoulderCluster_B":  (-0.75,  0.20, 0.0),
                "SM_RoadCurb_Straight": ( 2.35, -0.35, 0.0),
                "SM_RoadCurb_Corner":   ( 5.15,  0.25, 0.0),
            }
            for name, ob in built_obs.items():
                if name in fg_pos:
                    ob.location = fg_pos[name]
            bpy.context.view_layer.update()
            fg_brain = os.path.join(BRAIN_DIR, "base_terrain_kit_props_closeup.png")
            render_turntable_view(
                fg_obs,
                fg_brain,
                az_deg=-16.0,
                el_deg=24.0,
                pad=1.18,
                width=1440,
                height=810,
            )
            previews.append(fg_brain)
            for ob in built_obs.values():
                ob.hide_render = False

        for name, ob in built_obs.items():
            ob.location = saved_locs[name]
        bpy.context.view_layer.update()

        report["previews"] = previews

    rep_path = os.path.join(KIT_DIR, "build_report.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("=== BASE TERRAIN & ROAD CURB KIT BUILD REPORT ===")
    summary = {}
    for k, v in report.items():
        if isinstance(v, dict) and "qa" in v:
            errs = v["qa"].get("errors", [])
            warns = v["qa"].get("warnings", [])
            summary[k] = {
                "tris": v["tris"],
                "dims_studs": v["dims_studs"],
                "glb_bytes": v["glb_bytes"],
                "qa_pass": v["qa"].get("pass"),
                "qa_errors": len(errs) if isinstance(errs, list) else errs,
                "qa_warnings": len(warns) if isinstance(warns, list) else warns,
            }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
