r"""
Phase 2 Kit 1: 01_GoldenPigMonument -> SM_GoldenPigMonument
Stylized cute cartoon 3D Golden Pig statue with royal crown atop a tiered circular
carved stone pedestal surrounded by lush pink/yellow/white flower beds
(with optional toggle for a fountain water ring around the base).

Scale convention:
  Roblox GLB import multiplies by 1 / 0.28 (= 3.5714286),
  so Blender meters = target_studs * 0.28.
  Front faces -Y in Blender (= -Z in Roblox).
  Lowest vertex rests cleanly at Z = 0.0, centered on X = 0, Y = 0.

Run headless:
  "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python-exit-code 1 -P build_golden_pig_monument.py
"""

import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

# ---------------------------------------------------------------------------
# CONFIGURABLE PARAMETERS (exact CommunityPlaza spec #9 & #10)
# ---------------------------------------------------------------------------
STUDS_TO_M = 0.28

BASE_DIAMETER_STUDS = 15.65      # Lands at ~15.8 studs (4.42m), right in 15.6-16.0 target (>2 studs to Farmer Ben)
TOTAL_HEIGHT_STUDS = 13.05       # Target 12.5-13.5 studs (3.50-3.78m)
PEDESTAL_HEIGHT_STUDS = 4.55     # ~2.4 studs flower ring + ~2.2 studs carved stone plinth
INCLUDE_WATER_RING = False       # Confirmed by user (#10): pure flower-bed pedestal (no water ring)

# Paths
ASSET_NAME = "SM_GoldenPigMonument"
SHORT_NAME = "GoldenPigMonument"
KIT_DIR = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\PlazaAssets\01_GoldenPigMonument"
TEXTURES_DIR = os.path.join(KIT_DIR, "textures")
EXPORT_DIR = os.path.join(KIT_DIR, "export")
BLEND_PATH = os.path.join(KIT_DIR, "01_GoldenPigMonument.blend")
GLB_PATH = os.path.join(EXPORT_DIR, f"{ASSET_NAME}.glb")
BRAIN_DIR = r"C:\Users\mketc\.gemini\antigravity\brain\e263e46b-6a14-430e-be75-b82cf21160a1"
SKILLS_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\blender-skills-main\skills"

# Bake / UV settings
TEX_RES = 1024
UV_MARGIN_PX = 8
BAKE_SAMPLES = 32
BAKE_MARGIN_PX = 12

for rel in (
    r"blender-retopology-uv\scripts",
    r"blender-texture-baking\scripts",
    r"blender-asset-qa\scripts",
    r"blender-export-pipelines\scripts",
):
    p = os.path.join(SKILLS_ROOT, rel)
    if p not in sys.path:
        sys.path.insert(0, p)

import uv_pack
import bake_maps
import qa_check
import export_asset


# ---------------------------------------------------------------------------
# COLOR & MATERIAL HELPERS (proper sRGB -> Linear conversion for rich colors!)
# ---------------------------------------------------------------------------
def srgb_to_linear(rgb):
    """Convert intuitive sRGB 0..1 color tuple to Blender shader linear RGB."""
    def conv(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (conv(rgb[0]), conv(rgb[1]), conv(rgb[2]), 1.0)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if not bpy.context.scene.world:
        bpy.context.scene.world = bpy.data.worlds.new("World")


def make_stylized_material(
    name,
    base_srgb,
    dark_srgb=None,
    metallic=0.0,
    roughness=0.5,
    noise_scale=10.0,
    rough_var=0.05,
    bump_strength=0.025,
    bump_scale=22.0,
    ao_strength=0.22,
    ao_dist=0.35,
):
    """Create a rich procedural stylized cartoon PBR material that bakes cleanly."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (700, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-600, 0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-360, 120)
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 3.5
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    c_main = srgb_to_linear(base_srgb)
    if dark_srgb is None:
        c_dark = srgb_to_linear((base_srgb[0] * 0.82, base_srgb[1] * 0.78, base_srgb[2] * 0.74))
    else:
        c_dark = srgb_to_linear(dark_srgb)

    mix_noise = nt.nodes.new("ShaderNodeMix")
    mix_noise.data_type = "RGBA"
    mix_noise.location = (-100, 180)
    mix_noise.inputs["A"].default_value = c_dark
    mix_noise.inputs["B"].default_value = c_main

    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.location = (-230, 140)
    ramp.inputs["From Min"].default_value = 0.25
    ramp.inputs["From Max"].default_value = 0.75
    ramp.inputs["To Min"].default_value = 0.30
    ramp.inputs["To Max"].default_value = 1.0
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], mix_noise.inputs["Factor"])

    if ao_strength > 0.001:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.location = (-100, 380)
        ao.samples = 8
        ao.inputs["Distance"].default_value = ao_dist

        ao_mix = nt.nodes.new("ShaderNodeMix")
        ao_mix.data_type = "RGBA"
        ao_mix.blend_type = "MULTIPLY"
        ao_mix.location = (160, 220)
        ao_mix.inputs["Factor"].default_value = ao_strength
        nt.links.new(mix_noise.outputs["Result"], ao_mix.inputs["A"])
        nt.links.new(ao.outputs["AO"], ao_mix.inputs["B"])
        nt.links.new(ao_mix.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        nt.links.new(mix_noise.outputs["Result"], bsdf.inputs["Base Color"])

    if rough_var > 0.001:
        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.location = (120, -40)
        r_map.inputs["From Min"].default_value = 0.2
        r_map.inputs["From Max"].default_value = 0.8
        r_map.inputs["To Min"].default_value = max(0.04, roughness - rough_var)
        r_map.inputs["To Max"].default_value = min(0.98, roughness + rough_var)
        nt.links.new(noise.outputs["Fac"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = roughness

    if bump_strength > 0.001:
        b_noise = nt.nodes.new("ShaderNodeTexNoise")
        b_noise.location = (-140, -240)
        b_noise.inputs["Scale"].default_value = bump_scale
        b_noise.inputs["Detail"].default_value = 4.0
        b_noise.inputs["Roughness"].default_value = 0.6
        nt.links.new(tex_coord.outputs["Object"], b_noise.inputs["Vector"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (160, -240)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(b_noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def build_materials():
    """Vibrant, warm Happy Pig Farm stylized palette (sRGB values converted to Linear)."""
    m = {}
    # Radiant royal cartoon gold (warm rich golden-amber, shines cleanly in Roblox & Cycles)
    m["gold_body"] = make_stylized_material(
        "Gold_Body",
        base_srgb=(1.00, 0.80, 0.22),
        dark_srgb=(0.88, 0.58, 0.09),
        metallic=0.84,
        roughness=0.22,
        noise_scale=8.0,
        rough_var=0.04,
        bump_strength=0.012,
        bump_scale=28.0,
        ao_strength=0.25,
        ao_dist=0.45,
    )
    m["gold_snout"] = make_stylized_material(
        "Gold_Snout",
        base_srgb=(1.00, 0.84, 0.28),
        dark_srgb=(0.90, 0.64, 0.14),
        metallic=0.80,
        roughness=0.20,
        noise_scale=10.0,
        rough_var=0.03,
        bump_strength=0.008,
        ao_strength=0.18,
    )
    m["gold_blush"] = make_stylized_material(
        "Gold_Blush",
        base_srgb=(0.98, 0.56, 0.34),
        dark_srgb=(0.88, 0.42, 0.20),
        metallic=0.58,
        roughness=0.28,
        noise_scale=12.0,
        rough_var=0.03,
        bump_strength=0.008,
        ao_strength=0.10,
    )
    m["gold_hoof"] = make_stylized_material(
        "Gold_Hoof",
        base_srgb=(0.80, 0.52, 0.10),
        dark_srgb=(0.60, 0.34, 0.05),
        metallic=0.86,
        roughness=0.28,
        noise_scale=14.0,
        rough_var=0.04,
        bump_strength=0.015,
        ao_strength=0.20,
    )
    m["gold_bronze"] = make_stylized_material(
        "Gold_Bronze",
        base_srgb=(0.44, 0.23, 0.06),
        dark_srgb=(0.30, 0.14, 0.03),
        metallic=0.55,
        roughness=0.36,
        noise_scale=16.0,
        rough_var=0.03,
        bump_strength=0.008,
        ao_strength=0.10,
    )
    m["gold_crown"] = make_stylized_material(
        "Gold_Crown",
        base_srgb=(1.00, 0.86, 0.30),
        dark_srgb=(0.92, 0.68, 0.14),
        metallic=0.90,
        roughness=0.16,
        noise_scale=14.0,
        rough_var=0.03,
        bump_strength=0.008,
        ao_strength=0.18,
    )
    m["crown_cushion"] = make_stylized_material(
        "Crown_Cushion",
        base_srgb=(0.90, 0.18, 0.38),
        dark_srgb=(0.65, 0.08, 0.22),
        metallic=0.05,
        roughness=0.56,
        noise_scale=20.0,
        rough_var=0.05,
        bump_strength=0.02,
        ao_strength=0.22,
    )
    m["eye_dark"] = make_stylized_material(
        "Eye_Dark",
        base_srgb=(0.10, 0.08, 0.12),
        dark_srgb=(0.06, 0.05, 0.08),
        metallic=0.04,
        roughness=0.08,
        rough_var=0.01,
        bump_strength=0.0,
        ao_strength=0.0,
    )
    m["eye_white"] = make_stylized_material(
        "Eye_White",
        base_srgb=(1.00, 1.00, 1.00),
        dark_srgb=(0.96, 0.97, 1.00),
        metallic=0.0,
        roughness=0.08,
        rough_var=0.0,
        bump_strength=0.0,
        ao_strength=0.0,
    )
    m["gem_ruby"] = make_stylized_material(
        "Gem_Ruby",
        base_srgb=(0.98, 0.18, 0.42),
        dark_srgb=(0.74, 0.08, 0.24),
        metallic=0.12,
        roughness=0.12,
        rough_var=0.02,
        bump_strength=0.0,
        ao_strength=0.08,
    )
    m["gem_aqua"] = make_stylized_material(
        "Gem_Aqua",
        base_srgb=(0.18, 0.84, 0.98),
        dark_srgb=(0.08, 0.58, 0.80),
        metallic=0.12,
        roughness=0.12,
        rough_var=0.02,
        bump_strength=0.0,
        ao_strength=0.08,
    )
    m["gem_emerald"] = make_stylized_material(
        "Gem_Emerald",
        base_srgb=(0.24, 0.88, 0.46),
        dark_srgb=(0.10, 0.62, 0.28),
        metallic=0.12,
        roughness=0.12,
        rough_var=0.02,
        bump_strength=0.0,
        ao_strength=0.08,
    )

    # Warm cream/limestone pedestal stonework (matches 02_EntranceGate & 08_PigShower!)
    m["stone_cap"] = make_stylized_material(
        "Stone_Cap",
        base_srgb=(0.92, 0.90, 0.86),
        dark_srgb=(0.82, 0.78, 0.72),
        metallic=0.0,
        roughness=0.68,
        noise_scale=9.0,
        rough_var=0.07,
        bump_strength=0.032,
        bump_scale=22.0,
        ao_strength=0.22,
    )
    m["stone_cream"] = make_stylized_material(
        "Stone_Cream",
        base_srgb=(0.85, 0.81, 0.75),
        dark_srgb=(0.72, 0.67, 0.60),
        metallic=0.0,
        roughness=0.76,
        noise_scale=8.0,
        rough_var=0.08,
        bump_strength=0.042,
        bump_scale=20.0,
        ao_strength=0.26,
    )
    m["stone_warm"] = make_stylized_material(
        "Stone_Warm",
        base_srgb=(0.76, 0.71, 0.64),
        dark_srgb=(0.64, 0.59, 0.52),
        metallic=0.0,
        roughness=0.80,
        noise_scale=7.5,
        rough_var=0.08,
        bump_strength=0.048,
        bump_scale=18.0,
        ao_strength=0.28,
    )
    m["stone_accent"] = make_stylized_material(
        "Stone_Accent",
        base_srgb=(0.88, 0.84, 0.77),
        dark_srgb=(0.75, 0.70, 0.62),
        metallic=0.0,
        roughness=0.74,
        noise_scale=10.0,
        rough_var=0.07,
        bump_strength=0.038,
        bump_scale=24.0,
        ao_strength=0.24,
    )
    m["gold_trim"] = make_stylized_material(
        "Gold_Trim",
        base_srgb=(0.98, 0.78, 0.22),
        dark_srgb=(0.82, 0.56, 0.10),
        metallic=0.84,
        roughness=0.24,
        noise_scale=12.0,
        rough_var=0.04,
        bump_strength=0.012,
        ao_strength=0.22,
    )

    # Lush cheerful grass bushes & vibrant pink/yellow/white blossoms (matches 01_FenceKit!)
    m["soil"] = make_stylized_material(
        "Soil_Bed",
        base_srgb=(0.45, 0.31, 0.19),
        dark_srgb=(0.32, 0.21, 0.12),
        metallic=0.0,
        roughness=0.90,
        noise_scale=14.0,
        rough_var=0.06,
        bump_strength=0.055,
        bump_scale=26.0,
        ao_strength=0.28,
    )
    m["grass_bright"] = make_stylized_material(
        "Grass_Bright",
        base_srgb=(0.35, 0.74, 0.26),
        dark_srgb=(0.22, 0.56, 0.16),
        metallic=0.0,
        roughness=0.66,
        noise_scale=11.0,
        rough_var=0.08,
        bump_strength=0.032,
        bump_scale=24.0,
        ao_strength=0.24,
    )
    m["grass_deep"] = make_stylized_material(
        "Grass_Deep",
        base_srgb=(0.26, 0.64, 0.22),
        dark_srgb=(0.16, 0.46, 0.14),
        metallic=0.0,
        roughness=0.70,
        noise_scale=10.0,
        rough_var=0.08,
        bump_strength=0.038,
        bump_scale=22.0,
        ao_strength=0.26,
    )
    m["flower_pink"] = make_stylized_material(
        "Flower_Pink",
        base_srgb=(0.99, 0.46, 0.68),
        dark_srgb=(0.88, 0.28, 0.50),
        metallic=0.0,
        roughness=0.46,
        noise_scale=16.0,
        rough_var=0.04,
        bump_strength=0.012,
        ao_strength=0.14,
    )
    m["flower_yellow"] = make_stylized_material(
        "Flower_Yellow",
        base_srgb=(1.00, 0.84, 0.20),
        dark_srgb=(0.94, 0.64, 0.08),
        metallic=0.0,
        roughness=0.44,
        noise_scale=16.0,
        rough_var=0.04,
        bump_strength=0.012,
        ao_strength=0.14,
    )
    m["flower_white"] = make_stylized_material(
        "Flower_White",
        base_srgb=(0.99, 0.98, 0.95),
        dark_srgb=(0.88, 0.85, 0.80),
        metallic=0.0,
        roughness=0.46,
        noise_scale=16.0,
        rough_var=0.04,
        bump_strength=0.012,
        ao_strength=0.14,
    )
    m["flower_center_gold"] = make_stylized_material(
        "Flower_CenterGold",
        base_srgb=(1.00, 0.78, 0.14),
        dark_srgb=(0.90, 0.54, 0.06),
        metallic=0.0,
        roughness=0.42,
        noise_scale=20.0,
        rough_var=0.04,
        bump_strength=0.018,
        ao_strength=0.10,
    )
    m["flower_center_coral"] = make_stylized_material(
        "Flower_CenterCoral",
        base_srgb=(0.98, 0.46, 0.18),
        dark_srgb=(0.84, 0.28, 0.08),
        metallic=0.0,
        roughness=0.42,
        noise_scale=20.0,
        rough_var=0.04,
        bump_strength=0.018,
        ao_strength=0.10,
    )
    m["water_ring"] = make_stylized_material(
        "Water_Ring",
        base_srgb=(0.24, 0.80, 0.95),
        dark_srgb=(0.12, 0.62, 0.84),
        metallic=0.05,
        roughness=0.10,
        noise_scale=18.0,
        rough_var=0.03,
        bump_strength=0.03,
        bump_scale=30.0,
        ao_strength=0.10,
    )
    return m


# ---------------------------------------------------------------------------
# BMESH GEOMETRY BUILDER (watertight, zero n-gons, verified outward normals)
# ---------------------------------------------------------------------------
class MeshCollector:
    """Collects watertight sub-parts into one clean master bmesh with per-face material indices."""

    def __init__(self, mat_dict):
        self.mats = list(mat_dict.values())
        self.mat_idx = {k: i for i, k in enumerate(mat_dict.keys())}
        self.master = bmesh.new()

    def _add_sub(self, sub_bm, mat_key, smooth=True, per_face_mats=None):
        """Ensure sub_bm has no n-gons, outward normals, clean verts, then merge into master."""
        bmesh.ops.remove_doubles(sub_bm, verts=sub_bm.verts[:], dist=1e-5)
        bmesh.ops.dissolve_degenerate(sub_bm, edges=sub_bm.edges[:], dist=1e-5)

        ngons = [f for f in sub_bm.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(sub_bm, faces=ngons)

        bmesh.ops.recalc_face_normals(sub_bm, faces=sub_bm.faces[:])
        is_closed = all(len(e.link_faces) == 2 for e in sub_bm.edges)
        if is_closed and len(sub_bm.verts) >= 4:
            sub_bm.verts.ensure_lookup_table()
            ref = sub_bm.verts[0].co.copy()
            tmp = sub_bm.copy()
            bmesh.ops.triangulate(tmp, faces=tmp.faces[:])
            vol = 0.0
            for f in tmp.faces:
                a, b, c = (v.co - ref for v in f.verts)
                vol += a.dot(b.cross(c)) / 6.0
            tmp.free()
            if vol < 0.0:
                bmesh.ops.reverse_faces(sub_bm, faces=sub_bm.faces[:])

        default_mi = self.mat_idx[mat_key]
        vmap = {}
        for v in sub_bm.verts:
            vmap[v.index] = self.master.verts.new(v.co)
        for f in sub_bm.faces:
            try:
                nf = self.master.faces.new([vmap[v.index] for v in f.verts])
                if per_face_mats is not None and f.material_index in per_face_mats:
                    nf.material_index = self.mat_idx[per_face_mats[f.material_index]]
                else:
                    nf.material_index = default_mi
                nf.smooth = smooth
            except ValueError:
                pass
        sub_bm.free()

    def add_lathe(self, profile_rz, segments, mat_key, center=(0, 0, 0), rot_z=0.0, smooth=True):
        """Watertight lathed solid with clean triangle-fan caps (0 n-gons)."""
        bm = bmesh.new()
        cx, cy, cz = center
        rings = []
        for r, z in profile_rz:
            ring = []
            for i in range(segments):
                ang = rot_z + 2.0 * math.pi * i / segments
                ring.append(bm.verts.new((cx + r * math.cos(ang), cy + r * math.sin(ang), cz + z)))
            rings.append(ring)

        for k in range(len(rings) - 1):
            r0, r1 = rings[k], rings[k + 1]
            for i in range(segments):
                j = (i + 1) % segments
                bm.faces.new((r0[i], r0[j], r1[j], r1[i]))

        z_bot = cz + profile_rz[0][1]
        v_bot = bm.verts.new((cx, cy, z_bot))
        r_bot = rings[0]
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((v_bot, r_bot[j], r_bot[i]))

        z_top = cz + profile_rz[-1][1]
        v_top = bm.verts.new((cx, cy, z_top))
        r_top = rings[-1]
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((v_top, r_top[i], r_top[j]))

        self._add_sub(bm, mat_key, smooth=smooth)

    def add_ellipsoid(
        self,
        center,
        radii,
        mat_key,
        rot_euler=(0, 0, 0),
        u_segs=16,
        v_segs=10,
        deform_fn=None,
        smooth=True,
    ):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0)
        rx, ry, rz = radii
        rot_m = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        c_vec = Vector(center)
        for v in bm.verts:
            p = Vector((v.co.x * rx, v.co.y * ry, v.co.z * rz))
            if deform_fn is not None:
                p = deform_fn(p, v.co)
            v.co = (rot_m @ p) + c_vec
        self._add_sub(bm, mat_key, smooth=smooth)

    def add_icobush(self, center, radii, mat_key, subdiv=2, jitter=0.07, seed=0, rot_euler=(0, 0, 0)):
        """Organic plump stylized bush mound or pebble."""
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
        rng = random.Random(seed)
        rx, ry, rz = radii
        rot_m = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        c_vec = Vector(center)
        for v in bm.verts:
            z_mod = v.co.z if v.co.z >= 0 else v.co.z * 0.60
            bump = 1.0 + rng.uniform(-jitter, jitter)
            p = Vector((v.co.x * rx * bump, v.co.y * ry * bump, z_mod * rz * bump))
            v.co = (rot_m @ p) + c_vec
        self._add_sub(bm, mat_key, smooth=True)

    def add_beveled_box(
        self,
        center,
        size,
        mat_key,
        rot_euler=(0, 0, 0),
        bevel_width=0.025,
        bevel_segs=1,
        taper_top=1.0,
        smooth=True,
    ):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        sx, sy, sz = size
        for v in bm.verts:
            t = taper_top if v.co.z > 0 else 1.0
            v.co.x *= sx * t
            v.co.y *= sy * t
            v.co.z *= sz
        if bevel_width > 0:
            max_w = min(sx, sy, sz) * 0.35
            bmesh.ops.bevel(
                bm,
                geom=bm.edges[:],
                offset=min(bevel_width, max_w),
                segments=bevel_segs,
                affect="EDGES",
                clamp_overlap=True,
            )
        rot_m = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        c_vec = Vector(center)
        for v in bm.verts:
            v.co = (rot_m @ v.co) + c_vec
        self._add_sub(bm, mat_key, smooth=smooth)

    def add_tube(self, points, radii, sides, mat_key, cap_ends=True, smooth=True):
        bm = bmesh.new()
        n = len(points)
        pts = [Vector(p) for p in points]
        rings = []

        t0 = (pts[1] - pts[0]).normalized()
        up = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
        norm = t0.cross(up).normalized()
        binorm = t0.cross(norm).normalized()

        for i in range(n):
            if i == 0:
                tang = (pts[1] - pts[0]).normalized()
            elif i == n - 1:
                tang = (pts[-1] - pts[-2]).normalized()
            else:
                tang = (pts[i + 1] - pts[i - 1]).normalized()
            norm = norm - tang * norm.dot(tang)
            if norm.length < 1e-5:
                up = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
                norm = tang.cross(up).normalized()
            else:
                norm.normalize()
            binorm = tang.cross(norm).normalized()

            r = radii[i] if isinstance(radii, (list, tuple)) else radii
            ring = []
            for s in range(sides):
                ang = 2.0 * math.pi * s / sides
                offset = (norm * math.cos(ang) + binorm * math.sin(ang)) * r
                ring.append(bm.verts.new(pts[i] + offset))
            rings.append(ring)

        for i in range(n - 1):
            r0, r1 = rings[i], rings[i + 1]
            for s in range(sides):
                s2 = (s + 1) % sides
                bm.faces.new((r0[s], r0[s2], r1[s2], r1[s]))

        if cap_ends:
            t_start = (pts[0] - pts[1]).normalized()
            r_start = radii[0] if isinstance(radii, (list, tuple)) else radii
            v_start = bm.verts.new(pts[0] + t_start * (r_start * 0.65))
            for s in range(sides):
                s2 = (s + 1) % sides
                bm.faces.new((v_start, rings[0][s2], rings[0][s]))

            t_end = (pts[-1] - pts[-2]).normalized()
            r_end = radii[-1] if isinstance(radii, (list, tuple)) else radii
            v_end = bm.verts.new(pts[-1] + t_end * (r_end * 0.65))
            for s in range(sides):
                s2 = (s + 1) % sides
                bm.faces.new((v_end, rings[-1][s], rings[-1][s2]))

        self._add_sub(bm, mat_key, smooth=smooth)

    def add_unified_flower(self, center, normal_dir, scale, petal_mat, center_mat, roll=0.0):
        """
        Single watertight 5-petal cartoon blossom (1 UV island, ~90 tris!)
        with plump center dome (slot 1) + 5 scalloped puffy petals (slot 0)
        and a short stem plug underneath that embeds cleanly into the bush!
        """
        c_vec = Vector(center)
        n_vec = Vector(normal_dir).normalized()
        q = Vector((0, 0, 1)).rotation_difference(n_vec)
        rot_m = q.to_matrix().to_4x4() @ Euler((0, 0, roll), "XYZ").to_matrix().to_4x4()

        bm = bmesh.new()
        segs = 15  # 5 petals * 3 verts per lobe -> plump rounded cartoon petals!

        def petal_r(i):
            # Lobe shape: peak at i%3==0, wide shoulder at i%3==1,2, notch between petals
            phase = (i % 3)
            if phase == 0:
                return 0.165 * scale  # petal tip
            elif phase == 1:
                return 0.132 * scale  # right cheek of petal
            else:
                return 0.088 * scale  # cleft between petals

        # Rings from top center -> center dome rim -> petal top rim -> petal outer edge -> underside -> stem plug
        v_top = bm.verts.new((0.0, 0.0, 0.068 * scale))
        r_center = []
        r_mid = []
        r_outer = []
        r_under = []
        r_stem = []

        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            ca, sa = math.cos(ang), math.sin(ang)
            pr = petal_r(i)
            cup_z = 0.028 * scale if (i % 3 != 2) else 0.012 * scale

            r_center.append(bm.verts.new((0.058 * scale * ca, 0.058 * scale * sa, 0.048 * scale)))
            r_mid.append(bm.verts.new((pr * 0.72 * ca, pr * 0.72 * sa, cup_z + 0.012 * scale)))
            r_outer.append(bm.verts.new((pr * ca, pr * sa, cup_z - 0.008 * scale)))
            r_under.append(bm.verts.new((pr * 0.65 * ca, pr * 0.65 * sa, -0.016 * scale)))
            r_stem.append(bm.verts.new((0.036 * scale * ca, 0.036 * scale * sa, -0.055 * scale)))

        v_bot = bm.verts.new((0.0, 0.0, -0.065 * scale))

        # Face slot 1 = center_mat, Face slot 0 = petal_mat
        for i in range(segs):
            j = (i + 1) % segs
            f0 = bm.faces.new((v_top, r_center[i], r_center[j]))
            f0.material_index = 1
            f1 = bm.faces.new((r_center[i], r_mid[i], r_mid[j], r_center[j]))
            f1.material_index = 0
            f2 = bm.faces.new((r_mid[i], r_outer[i], r_outer[j], r_mid[j]))
            f2.material_index = 0
            f3 = bm.faces.new((r_outer[i], r_under[i], r_under[j], r_outer[j]))
            f3.material_index = 0
            f4 = bm.faces.new((r_under[i], r_stem[i], r_stem[j], r_under[j]))
            f4.material_index = 0
            f5 = bm.faces.new((v_bot, r_stem[j], r_stem[i]))
            f5.material_index = 0

        for v in bm.verts:
            v.co = (rot_m @ v.co) + c_vec

        self._add_sub(bm, petal_mat, smooth=True, per_face_mats={0: petal_mat, 1: center_mat})

    def to_object(self, name):
        me = bpy.data.meshes.new(name)
        self.master.to_mesh(me)
        self.master.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        for mat in self.mats:
            ob.data.materials.append(mat)
        return ob


# ---------------------------------------------------------------------------
# MONUMENT ARCHITECTURE: PEDESTAL + LUSH FLOWER BED + GOLDEN PIG STATUE
# ---------------------------------------------------------------------------
def build_pedestal_and_garden(mc, outer_r, pedestal_top_z, include_water_ring=False):
    """
    Build the tiered circular carved stone pedestal and surrounding lush flower bed
    (or fountain water ring + flower pockets if include_water_ring=True).
    """
    s = outer_r / 2.52

    # 1. Unified bottom foundation disc resting strictly on Z = 0.0
    foundation_r = outer_r * 0.96
    mc.add_lathe(
        profile_rz=[
            (foundation_r, 0.0),
            (foundation_r, 0.14 * s),
            (foundation_r * 0.94, 0.22 * s),
        ],
        segments=28,
        mat_key="stone_warm",
    )

    # 2. Outer circular carved stone curb (18 chunky rounded cobblestone blocks)
    n_curb = 18
    curb_mid_r = outer_r * 0.945
    arc_len = (2.0 * math.pi * curb_mid_r) / n_curb
    curb_h = 0.34 * s if include_water_ring else 0.31 * s
    curb_thick = 0.31 * s
    stone_keys = ("stone_cream", "stone_accent", "stone_warm", "stone_cream")
    for i in range(n_curb):
        ang = (2.0 * math.pi * i / n_curb) + (math.pi / n_curb)
        cx = curb_mid_r * math.cos(ang)
        cy = curb_mid_r * math.sin(ang)
        h_var = 1.0 + 0.04 * math.sin(i * 2.3)
        bh = curb_h * h_var
        mc.add_beveled_box(
            center=(cx, cy, 0.014 + bh * 0.5),
            size=(curb_thick, arc_len * 0.96, bh),
            mat_key=stone_keys[i % len(stone_keys)],
            rot_euler=(0.0, 0.0, ang),
            bevel_width=0.042 * s,
            bevel_segs=1,
            taper_top=0.93,
        )

    # 3. Inner garden bed OR optional water ring
    inner_drum_base_r = outer_r * 0.53
    if include_water_ring:
        water_z = 0.24 * s
        mc.add_lathe(
            profile_rz=[
                (outer_r * 0.88, 0.15 * s),
                (outer_r * 0.88, water_z),
                (outer_r * 0.78, water_z + 0.012 * s),
                (outer_r * 0.68, water_z - 0.006 * s),
                (inner_drum_base_r * 0.96, water_z + 0.010 * s),
            ],
            segments=28,
            mat_key="water_ring",
        )
        for idx in range(4):
            ang = math.radians(45 + 90 * idx)
            pr = outer_r * 0.85
            bx, by, bz = pr * math.cos(ang), pr * math.sin(ang), 0.34 * s
            rx, ry, rz = 0.38 * s, 0.38 * s, 0.26 * s
            mc.add_icobush(
                center=(bx, by, bz),
                radii=(rx, ry, rz),
                mat_key="grass_bright" if idx % 2 == 0 else "grass_deep",
                subdiv=2,
                jitter=0.07,
                seed=100 + idx,
            )
            for fk, (u_ang, polar, fmat, cmat) in enumerate([
                (ang, 0.15, "flower_pink", "flower_center_gold"),
                (ang - 0.8, 0.55, "flower_yellow", "flower_center_coral"),
                (ang + 0.8, 0.55, "flower_white", "flower_center_gold"),
            ]):
                nx = math.sin(polar) * math.cos(u_ang)
                ny = math.sin(polar) * math.sin(u_ang)
                nz = math.cos(polar)
                mc.add_unified_flower(
                    center=(bx + nx * rx * 0.96, by + ny * ry * 0.96, bz + nz * rz * 0.96),
                    normal_dir=(nx, ny, nz),
                    scale=1.12 * s,
                    petal_mat=fmat,
                    center_mat=cmat,
                    roll=fk * 1.1,
                )
    else:
        # Domed garden soil mound inside the outer stone curb
        mc.add_lathe(
            profile_rz=[
                (outer_r * 0.89, 0.16 * s),
                (outer_r * 0.89, 0.27 * s),
                (outer_r * 0.72, 0.35 * s),
                (inner_drum_base_r * 0.95, 0.37 * s),
            ],
            segments=24,
            mat_key="soil",
        )

        # Ring of 16 plump overlapping green bush cushions hugging the pedestal
        flower_palette = [
            ("flower_pink", "flower_center_gold"),
            ("flower_yellow", "flower_center_coral"),
            ("flower_white", "flower_center_gold"),
            ("flower_pink", "flower_center_gold"),
            ("flower_yellow", "flower_center_gold"),
            ("flower_white", "flower_center_coral"),
        ]
        n_bushes = 16
        bush_r = outer_r * 0.725
        flower_idx = 0
        for i in range(n_bushes):
            ang = 2.0 * math.pi * i / n_bushes
            r_off = bush_r * (1.0 + 0.035 * math.sin(i * 3.1))
            bx = r_off * math.cos(ang)
            by = r_off * math.sin(ang)
            # Fuller overlapping rounded bushes so the wreath reads lush & continuous
            rx = (0.43 + 0.04 * math.cos(i * 2.1)) * s
            ry = (0.40 + 0.04 * math.sin(i * 1.7)) * s
            rz = (0.29 + 0.04 * math.sin(i * 2.7)) * s
            bz = 0.27 * s + rz * 0.45
            mc.add_icobush(
                center=(bx, by, bz),
                radii=(rx, ry, rz),
                mat_key="grass_bright" if i % 2 == 0 else "grass_deep",
                subdiv=2,
                jitter=0.06,
                seed=20 + i,
                rot_euler=(0.0, 0.0, ang),
            )

            # Mount 2 vibrant flowers directly ON THIS BUSH'S UPPER SURFACE (zero burying, zero floating!)
            spots = [
                # (local_azimuth_offset, polar_tilt_rad, scale_mult)
                (0.28 if i % 2 == 0 else -0.28, 0.32, 1.18),
                (-0.85 if i % 2 == 0 else 0.85, 0.62, 1.00),
            ]
            for local_az, polar, sc_mult in spots:
                world_az = ang + local_az
                nx = math.sin(polar) * math.cos(world_az)
                ny = math.sin(polar) * math.sin(world_az)
                nz = math.cos(polar)
                # Point on bush surface (0.95 factor embeds flower stem snugly while keeping petals proud!)
                fx = bx + nx * rx * 0.94
                fy = by + ny * ry * 0.94
                fz = bz + nz * rz * 0.96
                fmat, cmat = flower_palette[flower_idx % len(flower_palette)]
                flower_idx += 1
                mc.add_unified_flower(
                    center=(fx, fy, fz),
                    normal_dir=(nx, ny, nz),
                    scale=sc_mult * s,
                    petal_mat=fmat,
                    center_mat=cmat,
                    roll=flower_idx * 0.85,
                )

        # Secondary inner collar of 8 smaller bright leaf tufts hugging the pedestal base
        for i in range(8):
            ang = (2.0 * math.pi * i / 8.0) + 0.20
            ir = outer_r * 0.585
            bx, by, bz = ir * math.cos(ang), ir * math.sin(ang), 0.41 * s
            rx, ry, rz = 0.26 * s, 0.25 * s, 0.19 * s
            mc.add_icobush(
                center=(bx, by, bz),
                radii=(rx, ry, rz),
                mat_key="grass_bright",
                subdiv=1,
                jitter=0.06,
                seed=80 + i,
                rot_euler=(0.0, 0.0, ang),
            )
            # Crown each inner bush tuft with 1 bright flower!
            fmat, cmat = flower_palette[(flower_idx + 1) % len(flower_palette)]
            flower_idx += 1
            nx = math.cos(ang) * 0.22
            ny = math.sin(ang) * 0.22
            nz = 0.97
            mc.add_unified_flower(
                center=(bx + nx * rx * 0.90, by + ny * ry * 0.90, bz + nz * rz * 0.95),
                normal_dir=(nx, ny, nz),
                scale=0.95 * s,
                petal_mat=fmat,
                center_mat=cmat,
                roll=i * 1.3,
            )

    # 4. Tiered Central Carved Stone Pedestal (z0 well above foundation Z=0.0)
    z0 = 0.07 * s
    h = pedestal_top_z - z0
    r_base = inner_drum_base_r
    r_drum = outer_r * 0.435
    r_cap = outer_r * 0.520

    mc.add_lathe(
        profile_rz=[
            (r_base * 1.03, z0),
            (r_base * 1.03, z0 + h * 0.22),
            (r_base * 0.96, z0 + h * 0.29),
            (r_base * 0.91, z0 + h * 0.37),
            (r_drum * 1.04, z0 + h * 0.43),
            (r_drum * 0.99, z0 + h * 0.49),
            (r_drum * 0.98, z0 + h * 0.76),
            (r_drum * 1.04, z0 + h * 0.82),
        ],
        segments=24,
        mat_key="stone_cream",
    )

    # Overhanging cream-white rounded cornice cap ledge (offset bottom Z from drum top so 0 back-to-back!)
    mc.add_lathe(
        profile_rz=[
            (r_drum * 0.99, z0 + h * 0.775),
            (r_cap * 0.98, z0 + h * 0.83),
            (r_cap * 1.02, z0 + h * 0.88),
            (r_cap * 1.02, z0 + h * 0.94),
            (r_cap * 0.97, z0 + h * 0.98),
            (r_cap * 0.90, pedestal_top_z),
        ],
        segments=24,
        mat_key="stone_cap",
    )

    # 8 chunky decorative carved stone pilaster ribs around the central drum
    n_ribs = 8
    rib_z_mid = z0 + h * 0.625
    rib_h = h * 0.33
    for i in range(n_ribs):
        ang = (2.0 * math.pi * i / n_ribs) + (math.pi / n_ribs)
        rx = (r_drum * 1.00) * math.cos(ang)
        ry = (r_drum * 1.00) * math.sin(ang)
        mc.add_beveled_box(
            center=(rx, ry, rib_z_mid),
            size=(0.13 * s, 0.20 * s, rib_h),
            mat_key="stone_accent",
            rot_euler=(0.0, 0.0, ang),
            bevel_width=0.024 * s,
            bevel_segs=1,
        )

    # Royal golden molding trim bands around the pedestal waist & upper collar
    for band_frac, band_r, band_h in (
        (0.42, r_drum * 1.06, 0.062 * s),
        (0.79, r_drum * 1.06, 0.062 * s),
    ):
        bz = z0 + h * band_frac
        mc.add_lathe(
            profile_rz=[
                (band_r * 0.93, bz - band_h * 0.5),
                (band_r, bz - band_h * 0.24),
                (band_r, bz + band_h * 0.24),
                (band_r * 0.93, bz + band_h * 0.5),
            ],
            segments=24,
            mat_key="gold_trim",
        )

    # 4 cardinal golden emblem medallions on the pedestal drum (including front -Y!)
    for k in range(4):
        ang = -math.pi * 0.5 + k * (math.pi * 0.5)
        mx = (r_drum * 1.02) * math.cos(ang)
        my = (r_drum * 1.02) * math.sin(ang)
        mc.add_ellipsoid(
            center=(mx, my, rib_z_mid),
            radii=(0.065 * s, 0.16 * s, 0.16 * s),
            mat_key="gold_trim",
            rot_euler=(0.0, 0.0, ang),
            u_segs=12,
            v_segs=8,
        )

    # Raised royal golden-rimmed trophy plinth pad right under the pig statue
    pad_top_z = pedestal_top_z + 0.12 * s
    mc.add_lathe(
        profile_rz=[
            (r_cap * 0.78, pedestal_top_z - 0.05 * s),
            (r_cap * 0.81, pedestal_top_z + 0.05 * s),
            (r_cap * 0.76, pad_top_z),
        ],
        segments=24,
        mat_key="gold_trim",
    )
    return pad_top_z


def build_golden_pig_statue(mc, base_z, pig_height):
    """
    Build an adorable, plump, joyful stylized 3D Golden Pig statue wearing a royal crown!
    Faces -Y (front in Blender = -Z in Roblox).
    """
    p = pig_height / 3.10

    # --- 1. PLUMP SITTING CHUBBY BODY ---
    body_cz = base_z + 0.86 * p

    def deform_body(pt, unit):
        x, y, z = pt.x, pt.y, pt.z
        belly = 1.0 + 0.16 * max(0.0, -unit.z) - 0.10 * max(0.0, unit.z)
        x *= belly
        y *= belly
        if unit.y < 0:
            y -= 0.10 * p * (-unit.y) * max(0.0, 1.0 - abs(unit.z + 0.2))
        if z < -0.78 * p:
            z = -0.78 * p + (z + 0.78 * p) * 0.45
        return Vector((x, y, z))

    mc.add_ellipsoid(
        center=(0.0, 0.06 * p, body_cz),
        radii=(0.86 * p, 0.80 * p, 0.90 * p),
        mat_key="gold_body",
        u_segs=20,
        v_segs=14,
        deform_fn=deform_body,
    )

    # --- 2. BIG ADORABLE ROUND PIG HEAD ---
    head_cz = base_z + 1.98 * p
    head_cy = -0.06 * p

    def deform_head(pt, unit):
        x, y, z = pt.x, pt.y, pt.z
        cheek_w = 1.0 + 0.10 * max(0.0, -unit.z) * (1.0 - 0.3 * abs(unit.y))
        x *= cheek_w
        return Vector((x, y, z))

    mc.add_ellipsoid(
        center=(0.0, head_cy, head_cz),
        radii=(0.82 * p, 0.74 * p, 0.73 * p),
        mat_key="gold_body",
        u_segs=20,
        v_segs=14,
        deform_fn=deform_head,
    )

    # --- 3. CUTE OVAL PIG SNOUT (facing -Y) ---
    snout_cy = head_cy - 0.70 * p
    snout_cz = head_cz - 0.10 * p

    def deform_snout(pt, unit):
        x, y, z = pt.x, pt.y, pt.z
        if unit.y < -0.5:
            y = -0.22 * p + (y + 0.22 * p) * 0.35
        return Vector((x, y, z))

    mc.add_ellipsoid(
        center=(0.0, snout_cy, snout_cz),
        radii=(0.35 * p, 0.26 * p, 0.24 * p),
        mat_key="gold_snout",
        u_segs=16,
        v_segs=10,
        deform_fn=deform_snout,
    )

    for sx in (-1.0, 1.0):
        mc.add_ellipsoid(
            center=(sx * 0.125 * p, snout_cy - 0.215 * p, snout_cz + 0.015 * p),
            radii=(0.058 * p, 0.042 * p, 0.088 * p),
            mat_key="gold_bronze",
            rot_euler=(0.0, sx * 0.12, 0.0),
            u_segs=10,
            v_segs=7,
        )

    # --- 4. JOYFUL HAPPY SMILE & SOFT TUCKED ROSY-GOLD CHEEKS ---
    smile_pts = []
    n_sm = 9
    for i in range(n_sm):
        t = (i / (n_sm - 1)) * 2.0 - 1.0
        x = t * 0.26 * p
        z = snout_cz - 0.24 * p + (t * t) * 0.095 * p
        y = head_cy - 0.67 * p + (t * t) * 0.11 * p
        smile_pts.append((x, y, z))
    mc.add_tube(smile_pts, radii=0.032 * p, sides=6, mat_key="gold_bronze", cap_ends=True)

    # Softly nestled rosy-gold blush cheeks (tucked cleanly into lower face contour)
    for sx in (-1.0, 1.0):
        mc.add_ellipsoid(
            center=(sx * 0.50 * p, head_cy - 0.52 * p, head_cz - 0.17 * p),
            radii=(0.18 * p, 0.11 * p, 0.14 * p),
            mat_key="gold_blush",
            rot_euler=(0.0, 0.0, -sx * 0.48),
            u_segs=12,
            v_segs=8,
        )

    # --- 5. SPARKLING CUTE EYES WITH WHITE CATCHLIGHT BEADS ---
    for sx in (-1.0, 1.0):
        ex = sx * 0.31 * p
        ey = head_cy - 0.63 * p
        ez = head_cz + 0.16 * p
        mc.add_ellipsoid(
            center=(ex, ey, ez),
            radii=(0.115 * p, 0.095 * p, 0.132 * p),
            mat_key="eye_dark",
            rot_euler=(0.0, 0.0, -sx * 0.22),
            u_segs=12,
            v_segs=8,
        )
        mc.add_ellipsoid(
            center=(ex - 0.035 * p, ey - 0.075 * p, ez + 0.048 * p),
            radii=(0.040 * p, 0.032 * p, 0.044 * p),
            mat_key="eye_white",
            u_segs=8,
            v_segs=6,
        )
        mc.add_ellipsoid(
            center=(ex + 0.032 * p, ey - 0.078 * p, ez - 0.040 * p),
            radii=(0.020 * p, 0.018 * p, 0.020 * p),
            mat_key="eye_white",
            u_segs=6,
            v_segs=5,
        )

    # --- 6. CUTE FLOPPY-TIPPED PIG EARS ---
    for sx in (-1.0, 1.0):
        def deform_ear(pt, unit):
            x, y, z = pt.x, pt.y, pt.z
            tip_t = max(0.0, unit.z)
            y -= (tip_t ** 1.7) * 0.18 * p
            x *= (1.0 - 0.25 * tip_t)
            return Vector((x, y, z))

        mc.add_ellipsoid(
            center=(sx * 0.68 * p, head_cy - 0.06 * p, head_cz + 0.56 * p),
            radii=(0.24 * p, 0.14 * p, 0.30 * p),
            mat_key="gold_body",
            rot_euler=(0.25, -sx * 0.52, -sx * 0.32),
            u_segs=12,
            v_segs=8,
            deform_fn=deform_ear,
        )
        mc.add_ellipsoid(
            center=(sx * 0.65 * p, head_cy - 0.13 * p, head_cz + 0.53 * p),
            radii=(0.15 * p, 0.09 * p, 0.19 * p),
            mat_key="gold_blush",
            rot_euler=(0.28, -sx * 0.52, -sx * 0.32),
            u_segs=10,
            v_segs=6,
        )

    # --- 7. CHEERFUL POSE: SEAMLESS RAISED WAVING ARMS + SITTING BACK LEGS ---
    for sx in (-1.0, 1.0):
        # Start deep inside upper torso with wide smooth shoulder taper so zero crease!
        arm_pts = [
            (sx * 0.44 * p, 0.02 * p, body_cz + 0.22 * p),
            (sx * 0.72 * p, -0.10 * p, body_cz + 0.38 * p),
            (sx * 0.94 * p, -0.28 * p, body_cz + 0.55 * p),
            (sx * 1.06 * p, -0.42 * p, body_cz + 0.70 * p),
        ]
        arm_r = [0.30 * p, 0.24 * p, 0.19 * p, 0.16 * p]
        mc.add_tube(arm_pts, arm_r, sides=10, mat_key="gold_body", cap_ends=True)

        hx, hy, hz = sx * 1.11 * p, -0.47 * p, body_cz + 0.75 * p
        mc.add_ellipsoid(
            center=(hx, hy, hz),
            radii=(0.155 * p, 0.145 * p, 0.145 * p),
            mat_key="gold_hoof",
            rot_euler=(0.5, -sx * 0.5, 0.0),
            u_segs=10,
            v_segs=7,
        )

    for sx in (-1.0, 1.0):
        mc.add_ellipsoid(
            center=(sx * 0.52 * p, -0.44 * p, base_z + 0.25 * p),
            radii=(0.27 * p, 0.42 * p, 0.25 * p),
            mat_key="gold_body",
            rot_euler=(0.08, 0.0, sx * 0.42),
            u_segs=12,
            v_segs=8,
        )
        mc.add_ellipsoid(
            center=(sx * 0.67 * p, -0.78 * p, base_z + 0.23 * p),
            radii=(0.20 * p, 0.17 * p, 0.22 * p),
            mat_key="gold_hoof",
            rot_euler=(0.0, 0.0, sx * 0.42),
            u_segs=10,
            v_segs=7,
        )

    # --- 8. BOLD ADORABLE SPIRAL CURLY PIG TAIL ON THE BACK (+Y) ---
    tail_pts = []
    tail_r = []
    n_tail = 16
    for i in range(n_tail):
        t = i / (n_tail - 1)
        ang = t * 2.35 * math.pi
        loop_r = (0.19 - 0.05 * t) * p
        tx = math.sin(ang) * loop_r * (0.65 + 0.55 * t)
        ty = 0.72 * p + t * 0.36 * p - math.cos(ang) * loop_r * 0.65
        tz = base_z + 0.52 * p + t * 0.34 * p + math.sin(ang) * loop_r * 0.45
        tail_pts.append((tx, ty, tz))
        tail_r.append((0.105 - 0.048 * t) * p)
    mc.add_tube(tail_pts, tail_r, sides=8, mat_key="gold_body", cap_ends=True)

    # --- 9. ROYAL GOLDEN CROWN WITH 5 PRONGS, PEARLS & COLORFUL GEMS ---
    crown_z = head_cz + 0.62 * p
    crown_y = head_cy - 0.02 * p
    crown_r_bot = 0.31 * p
    crown_r_top = 0.40 * p
    crown_h = 0.42 * p

    mc.add_ellipsoid(
        center=(0.0, crown_y, crown_z + crown_h * 0.36),
        radii=(crown_r_bot * 0.88, crown_r_bot * 0.88, crown_h * 0.50),
        mat_key="crown_cushion",
        u_segs=12,
        v_segs=7,
    )

    mc.add_lathe(
        profile_rz=[
            (crown_r_bot * 0.90, crown_z - 0.04 * p),
            (crown_r_bot * 1.05, crown_z + 0.01 * p),
            (crown_r_bot * 1.07, crown_z + 0.08 * p),
            (crown_r_bot * 1.01, crown_z + 0.13 * p),
        ],
        segments=20,
        mat_key="gold_crown",
        center=(0.0, crown_y, 0.0),
    )

    # Scalloped 5-point crown wall (z_bot offset cleanly inside band so zero coplanar faces!)
    n_pts = 5
    segs = n_pts * 6
    bm_cr = bmesh.new()
    thick = 0.055 * p
    bot_out, bot_in, top_out, top_in = [], [], [], []
    for i in range(segs):
        ang = -math.pi * 0.5 + 2.0 * math.pi * i / segs
        phase = (i % 6) / 6.0
        wave = max(0.0, math.cos(phase * 2.0 * math.pi)) ** 1.4
        z_bot = crown_z + 0.04 * p
        z_top = crown_z + 0.19 * p + wave * (crown_h - 0.17 * p)
        r_b = crown_r_bot * 0.99
        r_t = crown_r_bot + (crown_r_top - crown_r_bot) * (0.45 + 0.55 * wave)

        ca, sa = math.cos(ang), math.sin(ang)
        bot_out.append(bm_cr.verts.new((r_b * ca, crown_y + r_b * sa, z_bot)))
        bot_in.append(bm_cr.verts.new(((r_b - thick) * ca, crown_y + (r_b - thick) * sa, z_bot)))
        top_out.append(bm_cr.verts.new((r_t * ca, crown_y + r_t * sa, z_top)))
        top_in.append(bm_cr.verts.new(((r_t - thick) * ca, crown_y + (r_t - thick) * sa, z_top)))

    for i in range(segs):
        j = (i + 1) % segs
        bm_cr.faces.new((bot_out[i], bot_out[j], top_out[j], top_out[i]))
        bm_cr.faces.new((bot_in[j], bot_in[i], top_in[i], top_in[j]))
        bm_cr.faces.new((top_out[i], top_out[j], top_in[j], top_in[i]))
        bm_cr.faces.new((bot_in[i], bot_in[j], bot_out[j], bot_out[i]))
    mc._add_sub(bm_cr, "gold_crown", smooth=True)

    gem_cycle = ("gem_ruby", "gem_aqua", "gem_emerald", "gem_emerald", "gem_aqua")
    for k in range(n_pts):
        ang = -math.pi * 0.5 + 2.0 * math.pi * k / n_pts
        ca, sa = math.cos(ang), math.sin(ang)
        pr = crown_r_top - thick * 0.45
        mc.add_ellipsoid(
            center=(pr * ca, crown_y + pr * sa, crown_z + crown_h + 0.045 * p),
            radii=(0.068 * p, 0.068 * p, 0.068 * p),
            mat_key="gold_crown",
            u_segs=8,
            v_segs=6,
        )
        gr = crown_r_bot * 1.055
        mc.add_ellipsoid(
            center=(gr * ca, crown_y + gr * sa, crown_z + 0.065 * p),
            radii=(0.045 * p, 0.068 * p, 0.056 * p),
            mat_key=gem_cycle[k],
            rot_euler=(0.0, 0.0, ang),
            u_segs=8,
            v_segs=6,
        )


# ---------------------------------------------------------------------------
# BAKED MATERIAL REWIRING & PREVIEW RENDERING
# ---------------------------------------------------------------------------
def apply_baked_pbr_material(ob, textures_dir, short_name):
    """Replace procedural slots with one clean baked PBR material matching FarmAssets."""
    mat = bpy.data.materials.new(f"M_{short_name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def load_tex(suffix, colorspace, y_loc):
        path = os.path.join(textures_dir, f"T_{short_name}_{suffix}.png")
        img = bpy.data.images.load(path, check_existing=True)
        img.colorspace_settings.name = colorspace
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.location = (-360, y_loc)
        return tex

    t_bc = load_tex("BC", "sRGB", 280)
    t_r = load_tex("R", "Non-Color", 40)
    t_m = load_tex("M", "Non-Color", -200)
    t_n = load_tex("N", "Non-Color", -440)

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (-60, -440)

    nt.links.new(t_bc.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t_r.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(t_m.outputs["Color"], bsdf.inputs["Metallic"])
    nt.links.new(t_n.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    ob.data.materials.clear()
    ob.data.materials.append(mat)
    for poly in ob.data.polygons:
        poly.material_index = 0
    return mat


def render_previews(ob, out_dir):
    """Render clean Cycles studio previews of the FINAL baked asset for visual inspection."""
    os.makedirs(out_dir, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        used_gpu = False
        for backend in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = backend
                prefs.refresh_devices()
                if any(d.type != "CPU" for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = d.type != "CPU"
                    sc.cycles.device = "GPU"
                    used_gpu = True
                    break
            except Exception:
                pass
        if not used_gpu:
            sc.cycles.device = "CPU"
    except Exception:
        sc.cycles.device = "CPU"

    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 1024
    sc.render.resolution_y = 768
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass

    # Balanced cheerful daytime sky so gold sparkles richly without washing out
    world = sc.world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    w_out = wnt.nodes.new("ShaderNodeOutputWorld")
    w_bg = wnt.nodes.new("ShaderNodeBackground")
    w_bg.inputs["Color"].default_value = srgb_to_linear((0.68, 0.80, 0.94))
    w_bg.inputs["Strength"].default_value = 0.85
    wnt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

    # Warm plaza stone-tone studio ground plane (temporary)
    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0, 0, -0.002))
    floor = bpy.context.active_object
    floor.name = "_PreviewFloor"
    fmat = bpy.data.materials.new("_FloorMat")
    fmat.use_nodes = True
    fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = srgb_to_linear((0.76, 0.74, 0.69))
    fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88
    floor.data.materials.append(fmat)

    created_objs = [floor]

    def add_light(name, ltype, energy, color, loc, rot_deg, size=2.0):
        ldata = bpy.data.lights.new(name, type=ltype)
        ldata.energy = energy
        ldata.color = color
        if ltype == "AREA":
            ldata.size = size
        elif ltype == "SUN":
            ldata.angle = math.radians(3.5)
        lo = bpy.data.objects.new(name, ldata)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        sc.collection.objects.link(lo)
        created_objs.append(lo)
        return lo

    add_light("_KeySun", "SUN", 2.8, (1.0, 0.96, 0.88), (6, -8, 10), (48, 0, 32))
    add_light("_FillArea", "AREA", 220.0, (0.86, 0.94, 1.0), (-7, -5, 6), (60, 0, -52), size=6.0)
    add_light("_RimArea", "AREA", 320.0, (1.0, 0.90, 0.70), (3, 7, 7), (58, 0, 155), size=5.0)

    cam_data = bpy.data.cameras.new("_PreviewCam")
    cam_data.lens = 42.0
    cam = bpy.data.objects.new("_PreviewCam", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    created_objs.append(cam)

    bbox = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    min_z = min(v.z for v in bbox)
    max_z = max(v.z for v in bbox)
    mid_z = (min_z + max_z) * 0.5
    rad = max(ob.dimensions.x, ob.dimensions.y, ob.dimensions.z) * 0.5

    def aim_and_render(cam_pos, target_pos, filename):
        cam.location = Vector(cam_pos)
        direction = Vector(target_pos) - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        out_path = os.path.join(out_dir, filename)
        sc.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        return out_path

    d = rad * 3.55
    views = {}
    views["hero"] = aim_and_render(
        (d * 0.50, -d * 0.90, mid_z + rad * 0.50),
        (0.0, 0.0, mid_z + rad * 0.02),
        "preview_golden_pig_hero.png",
    )
    views["back"] = aim_and_render(
        (-d * 0.58, d * 0.86, mid_z + rad * 0.62),
        (0.0, 0.0, mid_z),
        "preview_golden_pig_back.png",
    )
    views["closeup"] = aim_and_render(
        (rad * 0.52, -rad * 1.65, max_z - rad * 0.34),
        (0.0, -rad * 0.04, max_z - rad * 0.46),
        "preview_golden_pig_closeup.png",
    )

    for o in created_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    return views


# ---------------------------------------------------------------------------
# MAIN BUILD + FULL REAL PIPELINE
# ---------------------------------------------------------------------------
def main():
    os.makedirs(KIT_DIR, exist_ok=True)
    os.makedirs(TEXTURES_DIR, exist_ok=True)
    os.makedirs(EXPORT_DIR, exist_ok=True)

    clear_scene()
    mats = build_materials()
    mc = MeshCollector(mats)

    outer_r = (BASE_DIAMETER_STUDS * STUDS_TO_M) * 0.5
    total_h = TOTAL_HEIGHT_STUDS * STUDS_TO_M
    pedestal_top_z = PEDESTAL_HEIGHT_STUDS * STUDS_TO_M
    pig_h = total_h - pedestal_top_z - 0.06

    pad_top_z = build_pedestal_and_garden(
        mc,
        outer_r=outer_r,
        pedestal_top_z=pedestal_top_z,
        include_water_ring=INCLUDE_WATER_RING,
    )
    build_golden_pig_statue(mc, base_z=pad_top_z - 0.06, pig_height=pig_h)

    ob = mc.to_object(ASSET_NAME)

    bpy.context.view_layer.update()
    bbox = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    min_z = min(v.z for v in bbox)
    for v in ob.data.vertices:
        v.co.z -= min_z
    ob.data.update()
    ob.location = (0.0, 0.0, 0.0)
    ob.rotation_euler = (0.0, 0.0, 0.0)
    ob.scale = (1.0, 1.0, 1.0)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    # 1. UV Pack (real blender-skills pipeline: 1024px, margin 8px)
    uv_res = uv_pack.run(
        objects=[ASSET_NAME],
        method="smart",
        angle=66.0,
        res=TEX_RES,
        margin_px=UV_MARGIN_PX,
        shape="AABB",
    )
    print("UV_PACK:", json.dumps(uv_res))

    # 2. Bake PBR Maps (OPTIX GPU, 32 samples, CPU fallback if GPU fails)
    try:
        bake_res = bake_maps.run(
            low=ASSET_NAME,
            maps=["basecolor", "roughness", "metallic", "normal"],
            res=TEX_RES,
            samples=BAKE_SAMPLES,
            margin_px=BAKE_MARGIN_PX,
            out=TEXTURES_DIR,
            name=SHORT_NAME,
            device="GPU",
        )
    except Exception as exc:
        print(f"GPU bake failed ({exc}), falling back to CPU...")
        bake_res = bake_maps.run(
            low=ASSET_NAME,
            maps=["basecolor", "roughness", "metallic", "normal"],
            res=TEX_RES,
            samples=BAKE_SAMPLES,
            margin_px=BAKE_MARGIN_PX,
            out=TEXTURES_DIR,
            name=SHORT_NAME,
            device="CPU",
        )
    print("BAKE_MAPS:", json.dumps(bake_res))

    # 3. Rewire asset to single clean baked PBR material
    apply_baked_pbr_material(ob, TEXTURES_DIR, SHORT_NAME)

    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    # 4. Run real qa_check.py --profile roblox
    qa_res = qa_check.run(objects=[ASSET_NAME], profile="roblox")
    print("QA_CHECK:", json.dumps(qa_res, indent=2))

    # 5. Export GLB via export_asset.py --preset roblox_gltf
    exp_res = export_asset.run(
        preset="roblox_gltf",
        objects=[ASSET_NAME],
        out=GLB_PATH,
        no_anim=True,
    )
    print("EXPORT_ASSET:", json.dumps(exp_res, indent=2))

    # 6. Render clean preview PNGs to our brain folder
    views = render_previews(ob, BRAIN_DIR)
    print("PREVIEWS:", json.dumps(views, indent=2))

    dims_m = tuple(round(d, 4) for d in ob.dimensions)
    dims_studs = tuple(round(d / STUDS_TO_M, 2) for d in ob.dimensions)
    print("SUMMARY:", json.dumps({
        "asset": ASSET_NAME,
        "glb_path": GLB_PATH,
        "include_water_ring": INCLUDE_WATER_RING,
        "dims_meters_xyz": dims_m,
        "dims_roblox_studs_xyz": dims_studs,
        "tris": qa_res["objects"][ASSET_NAME]["tris"],
        "qa_pass": qa_res["pass"],
        "qa_errors": qa_res["errors"],
        "qa_warnings": qa_res["warnings"],
        "ground_z": qa_res["ground_z"],
    }, indent=2))

    if not qa_res["pass"]:
        raise SystemExit("QA check failed with errors!")


if __name__ == "__main__":
    main()
