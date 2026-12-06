"""Phase 3 Kit 1A: 01_StylizedTreesKit (SM_StylizedPineTree & SM_StylizedAppleTree)
Headless Blender 5.3 parametric generator + full blender-skills pipeline:
  uv_pack.py (1024px, margin 8px) -> bake_maps.py (OPTIX GPU, 32 samples)
  -> qa_check.py --profile roblox -> export_asset.py --preset roblox_gltf
  -> clean studio preview renders.

Scale convention: 1 Roblox stud = 0.28 Blender meters (1 m = 3.5714286 studs).
Orientation: Front faces -Y in Blender (= -Z in Roblox). Base rests cleanly at Z = 0.0.
Triangle budget: <= 12,000 tris per tree.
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
KIT_DIR = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\IslandAssets\01_StylizedTreesKit\PineAndRound"
SKILLS_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\blender-skills-main\skills"
BRAIN_DIR = r"C:\Users\mketc\.gemini\antigravity\brain\e0b3b041-5610-40f4-aa57-3f21f69fac83"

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
    roughness=0.68,
    metallic=0.0,
    noise_scale=8.0,
    noise_mix=0.14,
    ao_strength=0.26,
    ao_dist=0.35,
    bump_strength=0.0,
    bump_scale=22.0,
    bark_grain=False,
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

    # Optional vertical Z height gradient (e.g., emerald -> sunlit mint on pine/apple canopy)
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

    # Optional sunlit top-facing highlight (uses world Normal Z)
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

    # Warm crevice AO baked right into BaseColor
    if ao_strength > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 12
        ao.inputs["Distance"].default_value = ao_dist
        # Rich cool-warm shaded tone rather than muddy grey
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
    mr_r.inputs["To Min"].default_value = max(0.06, roughness - 0.06)
    mr_r.inputs["To Max"].default_value = min(0.96, roughness + 0.06)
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
        bmp.inputs["Distance"].default_value = 0.012
        nt.links.new(btex.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def create_material_library():
    """Cozy, vibrant stylized cartoon tree palette matching Happy Pig Farm."""
    return {
        # --- Pine Tree Materials ---
        "pine_bark": make_stylized_mat(
            "Mat_PineBark",
            (0.49, 0.29, 0.16),
            (0.35, 0.19, 0.10),
            highlight_srgb=(0.62, 0.39, 0.23),
            roughness=0.78,
            noise_scale=7.5,
            noise_mix=0.20,
            ao_strength=0.36,
            ao_dist=0.45,
            bump_strength=0.16,
            bump_scale=16.0,
            bark_grain=True,
            top_sun_strength=0.16,
        ),
        "pine_foliage_bot": make_stylized_mat(
            "Mat_PineFoliageBot",
            (0.08, 0.44, 0.24),
            (0.05, 0.34, 0.19),
            highlight_srgb=(0.20, 0.65, 0.35),
            roughness=0.66,
            noise_scale=6.0,
            noise_mix=0.15,
            ao_strength=0.36,
            ao_dist=0.55,
            bump_strength=0.07,
            bump_scale=18.0,
            z_grad_range=(0.9, 2.3),
            z_grad_top_srgb=(0.13, 0.56, 0.30),
            top_sun_strength=0.36,
        ),
        "pine_foliage_mid": make_stylized_mat(
            "Mat_PineFoliageMid",
            (0.11, 0.54, 0.29),
            (0.08, 0.43, 0.23),
            highlight_srgb=(0.28, 0.76, 0.40),
            roughness=0.64,
            noise_scale=6.5,
            noise_mix=0.15,
            ao_strength=0.34,
            ao_dist=0.50,
            bump_strength=0.06,
            bump_scale=18.0,
            z_grad_range=(2.0, 3.8),
            z_grad_top_srgb=(0.18, 0.67, 0.36),
            top_sun_strength=0.40,
        ),
        "pine_foliage_top": make_stylized_mat(
            "Mat_PineFoliageTop",
            (0.16, 0.64, 0.34),
            (0.11, 0.52, 0.27),
            highlight_srgb=(0.38, 0.84, 0.46),
            roughness=0.62,
            noise_scale=7.0,
            noise_mix=0.14,
            ao_strength=0.30,
            ao_dist=0.45,
            bump_strength=0.06,
            bump_scale=18.0,
            z_grad_range=(3.4, 5.05),
            z_grad_top_srgb=(0.28, 0.78, 0.42),
            top_sun_strength=0.42,
        ),
        "pinecone": make_stylized_mat(
            "Mat_Pinecone",
            (0.76, 0.46, 0.16),
            (0.50, 0.27, 0.09),
            highlight_srgb=(0.94, 0.68, 0.28),
            roughness=0.48,
            noise_scale=16.0,
            noise_mix=0.20,
            ao_strength=0.28,
            ao_dist=0.18,
            bump_strength=0.12,
            bump_scale=30.0,
            top_sun_strength=0.32,
        ),
        # --- Apple Tree Materials ---
        "oak_bark": make_stylized_mat(
            "Mat_OakBark",
            (0.54, 0.33, 0.18),
            (0.39, 0.22, 0.11),
            highlight_srgb=(0.68, 0.46, 0.27),
            roughness=0.76,
            noise_scale=6.5,
            noise_mix=0.20,
            ao_strength=0.36,
            ao_dist=0.48,
            bump_strength=0.16,
            bump_scale=15.0,
            bark_grain=True,
            top_sun_strength=0.18,
        ),
        "apple_leaf_deep": make_stylized_mat(
            "Mat_AppleLeafDeep",
            (0.15, 0.54, 0.19),
            (0.10, 0.42, 0.14),
            highlight_srgb=(0.36, 0.76, 0.23),
            roughness=0.66,
            noise_scale=5.5,
            noise_mix=0.15,
            ao_strength=0.36,
            ao_dist=0.65,
            bump_strength=0.07,
            bump_scale=16.0,
            z_grad_range=(2.0, 4.4),
            z_grad_top_srgb=(0.24, 0.68, 0.22),
            top_sun_strength=0.40,
        ),
        "apple_leaf_mid": make_stylized_mat(
            "Mat_AppleLeafMid",
            (0.22, 0.65, 0.20),
            (0.15, 0.52, 0.16),
            highlight_srgb=(0.46, 0.84, 0.24),
            roughness=0.64,
            noise_scale=5.8,
            noise_mix=0.15,
            ao_strength=0.34,
            ao_dist=0.60,
            bump_strength=0.06,
            bump_scale=16.0,
            z_grad_range=(2.2, 4.6),
            z_grad_top_srgb=(0.34, 0.76, 0.23),
            top_sun_strength=0.44,
        ),
        "apple_leaf_sunlit": make_stylized_mat(
            "Mat_AppleLeafSunlit",
            (0.30, 0.73, 0.21),
            (0.21, 0.60, 0.17),
            highlight_srgb=(0.56, 0.89, 0.27),
            roughness=0.62,
            noise_scale=6.0,
            noise_mix=0.14,
            ao_strength=0.30,
            ao_dist=0.55,
            bump_strength=0.06,
            bump_scale=16.0,
            z_grad_range=(2.6, 4.8),
            z_grad_top_srgb=(0.46, 0.84, 0.25),
            top_sun_strength=0.46,
        ),
        "apple_red": make_stylized_mat(
            "Mat_AppleRed",
            (0.90, 0.10, 0.12),
            (0.72, 0.06, 0.08),
            highlight_srgb=(1.00, 0.28, 0.16),
            roughness=0.18,
            noise_scale=14.0,
            noise_mix=0.10,
            ao_strength=0.22,
            ao_dist=0.16,
            bump_strength=0.0,
            top_sun_strength=0.30,
        ),
        "apple_stem": make_stylized_mat(
            "Mat_AppleStem",
            (0.42, 0.25, 0.12),
            (0.30, 0.17, 0.08),
            roughness=0.72,
            noise_scale=18.0,
            noise_mix=0.10,
            ao_strength=0.18,
            ao_dist=0.08,
        ),
        "apple_small_leaf": make_stylized_mat(
            "Mat_AppleSmallLeaf",
            (0.38, 0.80, 0.19),
            (0.26, 0.66, 0.15),
            roughness=0.54,
            noise_scale=16.0,
            noise_mix=0.10,
            ao_strength=0.16,
            ao_dist=0.10,
        ),
        "blossom_white": make_stylized_mat(
            "Mat_BlossomWhite",
            (1.00, 0.98, 0.93),
            (0.95, 0.91, 0.84),
            roughness=0.50,
            noise_scale=18.0,
            noise_mix=0.05,
            ao_strength=0.14,
            ao_dist=0.10,
        ),
        "blossom_yellow": make_stylized_mat(
            "Mat_BlossomYellow",
            (1.00, 0.85, 0.22),
            (0.96, 0.72, 0.12),
            roughness=0.48,
            noise_scale=18.0,
            noise_mix=0.08,
            ao_strength=0.14,
            ao_dist=0.10,
        ),
        "blossom_center": make_stylized_mat(
            "Mat_BlossomCenter",
            (1.00, 0.60, 0.10),
            (0.90, 0.46, 0.06),
            roughness=0.42,
            noise_scale=20.0,
            noise_mix=0.06,
            ao_strength=0.12,
            ao_dist=0.08,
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

    def add_lathe(self, profile_rz, segs=16, loc=(0, 0, 0), rot=(0, 0, 0), mat="pine_bark", smooth=True, r_mod_fn=None):
        """Revolve (radius, z) profile around local Z with optional r_mod_fn(angle, ring_idx, r, z) -> (r', z')."""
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
        mat="oak_bark",
        smooth=True,
        flute_amp=0.0,
        flute_lobes=5,
    ):
        """Watertight curved organic trunk/branch/root tube with per-point radii and optional base fluting."""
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

            frac = i / max(1, n - 1)
            r_base = radii[i]
            ring = []
            for k in range(segs):
                ang = math.tau * k / segs
                flute = 1.0 + flute_amp * (1.0 - frac) ** 2 * math.cos(flute_lobes * ang)
                p = pts[i] + (u * math.cos(ang) + v * math.sin(ang)) * (r_base * flute)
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

    def add_cloud_puff(
        self,
        radius,
        scale=(1.0, 1.0, 0.82),
        loc=(0, 0, 0),
        rot=(0, 0, 0),
        grid_div=6,
        billow_amp=0.085,
        seed=0,
        mat="apple_leaf_mid",
        smooth=True,
    ):
        """Smooth quad-sphere (no pole pinching!) with organic cartoon cloud-billow lobes."""
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=2.0)
        bmesh.ops.subdivide_edges(sub, edges=sub.edges[:], cuts=grid_div - 1, use_grid_fill=True)

        rng = random.Random(seed)
        # Generate 4 random harmonic wave directions for organic puffy lobes
        waves = []
        for _ in range(4):
            d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
            if d.length < 1e-4:
                d = Vector((1, 0, 0))
            d.normalize()
            freq = rng.uniform(2.2, 3.8)
            phase = rng.uniform(0.0, math.tau)
            waves.append((d, freq, phase))

        for v in sub.verts:
            nrm = v.co.normalized()
            # Smooth billowing lobes (stronger around equator/top, slightly flatter pillow underside)
            disp = 0.0
            for d, freq, phase in waves:
                disp += math.sin(nrm.dot(d) * freq + phase)
            disp /= len(waves)
            r = radius * (1.0 + billow_amp * disp)
            # Gentle pillow squash on the lower hemisphere for bouncy cartoon cloud feel
            p = nrm * r
            if p.z < 0.0:
                p.z *= 0.84
            v.co = Vector((p.x * scale[0], p.y * scale[1], p.z * scale[2]))

        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=smooth)

    def add_pinecone(self, loc, rot, scale=1.0, mat="pinecone"):
        """Cute sculpted plump stylized pinecone (tiered scale ridges, low-poly watertight)."""
        profile = [
            (0.000, -0.105 * scale),
            (0.032 * scale, -0.090 * scale),
            (0.056 * scale, -0.058 * scale),
            (0.044 * scale, -0.038 * scale),
            (0.066 * scale, -0.008 * scale),
            (0.050 * scale,  0.015 * scale),
            (0.062 * scale,  0.045 * scale),
            (0.042 * scale,  0.068 * scale),
            (0.040 * scale,  0.090 * scale),
            (0.022 * scale,  0.108 * scale),
            (0.000,  0.118 * scale),
        ]
        self.add_lathe(profile, segs=8, loc=loc, rot=rot, mat=mat, smooth=True)

    def add_apple(self, loc, rot, scale=1.0):
        """Cute glossy dimpled cartoon red apple with tiny stem and bright green leaf."""
        base_m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()

        # Plump dimpled apple body (10 segs -> 100 tris)
        r = 0.148 * scale
        profile = [
            (0.000, -0.78 * r),   # bottom dimple
            (0.45 * r, -0.92 * r),
            (0.84 * r, -0.58 * r),
            (1.02 * r,  0.04 * r),
            (0.95 * r,  0.58 * r),
            (0.62 * r,  0.90 * r),
            (0.24 * r,  0.84 * r),
            (0.000,  0.66 * r),   # top stem dimple
        ]
        sub = bmesh.new()
        rings = []
        segs = 10
        for rad, z in profile:
            if rad <= 1e-5:
                rings.append([sub.verts.new((0.0, 0.0, z))])
            else:
                ring = []
                for k in range(segs):
                    ang = math.tau * k / segs
                    ring.append(sub.verts.new((rad * math.cos(ang), rad * math.sin(ang), z)))
                rings.append(ring)
        for i in range(len(rings) - 1):
            a, b = rings[i], rings[i + 1]
            if len(a) == 1:
                for k in range(segs):
                    sub.faces.new([a[0], b[(k + 1) % segs], b[k]])
            elif len(b) == 1:
                for k in range(segs):
                    sub.faces.new([a[k], a[(k + 1) % segs], b[0]])
            else:
                for k in range(segs):
                    k2 = (k + 1) % segs
                    sub.faces.new([a[k], a[k2], b[k2], b[k]])
        self._add_subbm(sub, "apple_red", base_m, smooth=True)

        # Tiny curved brown stem rooted deep inside apple top dimple
        stem_pts = [
            base_m @ Vector((0.0, 0.0, 0.50 * r)),
            base_m @ Vector((0.06 * r, 0.0, 0.96 * r)),
            base_m @ Vector((0.18 * r, 0.04 * r, 1.32 * r)),
        ]
        self.add_tube(stem_pts, [0.10 * r, 0.09 * r, 0.07 * r], segs=5, mat="apple_stem", smooth=True)

        # Tiny cheerful bright green leaf tucked at stem base
        sub_l = bmesh.new()
        bmesh.ops.create_uvsphere(sub_l, u_segments=6, v_segments=4, radius=0.42 * r)
        bmesh.ops.scale(sub_l, vec=(1.45, 0.72, 0.28), verts=sub_l.verts[:])
        lm = base_m @ Matrix.Translation((0.46 * r, 0.0, 1.02 * r)) @ Euler((0.2, -0.35, 0.3), "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub_l, "apple_small_leaf", lm, smooth=True)

    def add_blossom(self, loc, normal_dir, scale=1.0, petal_mat="blossom_white", center_mat="blossom_center", seed=0):
        """Compact, plump 5-petal cartoon tree blossom (~104 tris total!) anchored cleanly in foliage."""
        up = Vector((0, 0, 1))
        nd = Vector(normal_dir).normalized()
        q = up.rotation_difference(nd)
        rng = random.Random(seed)
        twist = Euler((0, 0, rng.uniform(0, math.tau)), "XYZ").to_quaternion()
        base_m = Matrix.Translation(loc) @ (q @ twist).to_matrix().to_4x4()

        # Center pollen button (bold cheerful golden center!)
        sub_c = bmesh.new()
        bmesh.ops.create_uvsphere(sub_c, u_segments=6, v_segments=4, radius=0.044 * scale)
        bmesh.ops.scale(sub_c, vec=(1.0, 1.0, 0.72), verts=sub_c.verts[:])
        self._add_subbm(sub_c, center_mat, base_m @ Matrix.Translation((0, 0, 0.022 * scale)), smooth=True)

        # Single continuous 5-petal scalloped cushion mesh (crisp 5-petal daisy/apple-blossom shape!)
        sub_p = bmesh.new()
        segs = 25  # 5 segs per petal -> crisp plump 5-petal silhouette!
        r_mid = 0.095 * scale
        rings_spec = [
            (0.000, -0.030 * scale, 0.0),
            (0.55 * r_mid, -0.016 * scale, 0.35),
            (1.00 * r_mid,  0.004 * scale, 0.62),
            (0.86 * r_mid,  0.024 * scale, 0.52),
            (0.35 * r_mid,  0.020 * scale, 0.16),
            (0.000,  0.010 * scale, 0.0),
        ]
        rings = []
        for rad, z, lobe_amp in rings_spec:
            if rad <= 1e-5:
                rings.append([sub_p.verts.new((0.0, 0.0, z))])
            else:
                ring = []
                for k in range(segs):
                    ang = math.tau * k / segs
                    lobe = 0.5 + 0.5 * math.cos(5.0 * ang)
                    rk = rad * (1.0 - lobe_amp * 0.52 + lobe_amp * 0.76 * (lobe ** 0.68))
                    zk = z + 0.010 * scale * lobe
                    ring.append(sub_p.verts.new((rk * math.cos(ang), rk * math.sin(ang), zk)))
                rings.append(ring)
        for i in range(len(rings) - 1):
            a, b = rings[i], rings[i + 1]
            if len(a) == 1:
                for k in range(segs):
                    sub_p.faces.new([a[0], b[(k + 1) % segs], b[k]])
            elif len(b) == 1:
                for k in range(segs):
                    sub_p.faces.new([a[k], a[(k + 1) % segs], b[0]])
            else:
                for k in range(segs):
                    k2 = (k + 1) % segs
                    sub_p.faces.new([a[k], a[k2], b[k2], b[k]])
        self._add_subbm(sub_p, petal_mat, base_m, smooth=True)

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
# ASSET 1: SM_StylizedPineTree
# Target: ~10.0 W x 10.0 D x 18.0 H studs -> Blender 2.80 x 2.80 x 5.04 m
# Warm flared brown trunk + 4 plump scalloped/lobed cartoon foliage tiers
# tapering to a cute rounded tip + emerald-to-mint gradient + golden pinecones.
# =============================================================================
def build_stylized_pine_tree(mats):
    pb = PartBuilder("SM_StylizedPineTree", mats)

    # ---- 1. Warm Flared Brown Trunk + 5 Root Buttresses (Z = 0.0 to 3.25 m) -
    # Subtle playful storybook curve along the trunk
    trunk_pts = [
        (0.00,  0.00, 0.00),
        (0.01, -0.01, 0.25),
        (0.02, -0.01, 0.65),
        (0.01,  0.01, 1.15),
        (0.00,  0.01, 1.85),
        (-0.01, 0.00, 2.65),
        (0.00,  0.00, 3.30),
    ]
    trunk_r = [0.44, 0.34, 0.26, 0.23, 0.20, 0.16, 0.11]
    pb.add_tube(
        trunk_pts,
        trunk_r,
        segs=14,
        flat_start_z=0.0,
        mat="pine_bark",
        smooth=True,
        flute_amp=0.14,
        flute_lobes=5,
    )

    # 5 plump stylized flared root toes hugging the trunk base cleanly at Z = 0.0
    rng_r = random.Random(101)
    for i in range(5):
        ang = math.tau * i / 5.0 + 0.22 + rng_r.uniform(-0.10, 0.10)
        ca, sa = math.cos(ang), math.sin(ang)
        reach = rng_r.uniform(0.56, 0.66)
        r_pts = [
            (ca * 0.12, sa * 0.12, 0.42),
            (ca * 0.28, sa * 0.28, 0.22),
            (ca * (reach * 0.72), sa * (reach * 0.72), 0.10),
            (ca * reach, sa * reach, 0.055),
        ]
        r_rad = [0.145, 0.135, 0.105, 0.052]
        pb.add_tube(r_pts, r_rad, segs=8, cap_start=True, cap_end=True, mat="pine_bark", smooth=True)

    # ---- 2. Four Plump Scalloped/Lobed Cartoon Foliage Tiers ----------------
    # Target width: 2.80 m (outer lobe peak radius ≈ 1.40 m), height: 5.04 m!
    # Each tier is a closed smooth scalloped bell with plump rolled bottom cushion edge.
    def add_pine_tier(
        z_bot,
        z_top,
        r_max,
        r_top,
        n_lobes,
        lobe_amp,
        lobe_dip,
        phase,
        segs,
        mat_key,
        is_crown_tip=False,
        lean=(0.0, 0.0),
    ):
        h = z_top - z_bot
        # Vertical cross-section profile (r_frac, z_frac, lobe_weight, dip_weight)
        if is_crown_tip:
            # Cute plump tapered cone ending in a cozy rounded cartoon tip!
            spec = [
                (0.00, 0.08, 0.00, 0.00),   # closed underside center tucked up inside
                (0.45, 0.05, 0.25, 0.25),
                (0.86, 0.01, 0.85, 0.85),   # plump rolled cushion bottom rim
                (1.00, 0.10, 1.00, 1.00),   # widest scalloped skirt edge
                (0.95, 0.22, 0.90, 0.65),
                (0.80, 0.42, 0.68, 0.30),
                (0.60, 0.63, 0.42, 0.10),
                (0.44, 0.78, 0.18, 0.00),
                (0.30, 0.89, 0.05, 0.00),   # cozy rounded dome tip shoulder
                (0.18, 0.962, 0.00, 0.00),
                (0.08, 0.992, 0.00, 0.00),
                (0.00, 1.00, 0.00, 0.00),   # soft rounded apex
            ]
        else:
            spec = [
                (0.00, 0.12, 0.00, 0.00),   # closed underside center tucked up inside
                (0.46, 0.07, 0.25, 0.25),
                (0.87, 0.01, 0.85, 0.85),   # plump rolled cushion bottom rim
                (1.00, 0.11, 1.00, 1.00),   # widest scalloped skirt edge
                (0.94, 0.24, 0.88, 0.60),
                (0.79, 0.44, 0.66, 0.25),
                (0.62, 0.65, 0.42, 0.08),
                (0.44, 0.84, 0.18, 0.00),
                (max(0.18, r_top / r_max), 0.97, 0.05, 0.00),
                (0.00, 1.00, 0.00, 0.00),
            ]

        sub = bmesh.new()
        rings = []
        for rf, zf, lw, dw in spec:
            z0 = z_bot + zf * h
            ox = lean[0] * (zf ** 1.4)
            oy = lean[1] * (zf ** 1.4)
            if rf <= 1e-5:
                rings.append([sub.verts.new((ox, oy, z0))])
            else:
                ring = []
                for k in range(segs):
                    ang = math.tau * k / segs
                    c = math.cos(n_lobes * ang + phase)
                    lobe_wave = 0.55 * c + 0.25 * (c * abs(c)) + 0.12 * math.cos(2.0 * n_lobes * ang + 2.0 * phase)
                    asym = 1.0 + 0.022 * math.sin(ang * 2.0 + phase * 1.7) + 0.014 * math.cos(ang * 3.0 - phase)
                    rk = r_max * rf * asym * (1.0 + lobe_amp * lw * lobe_wave)
                    zk = z0 - lobe_dip * dw * lobe_wave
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

        pb._add_subbm(sub, mat_key, None, smooth=True)

    # 4 plump overlapping tiers -> total width ≈ 2.80 m (10.0 studs), height ≈ 5.04 m (18.0 studs)!
    tiers = [
        # (z_bot, z_top, r_max, r_top, n_lobes, lobe_amp, lobe_dip, phase, segs, mat_key, is_tip, lean)
        (0.88, 2.38, 1.28, 0.58, 10, 0.115, 0.075, 0.15, 60, "pine_foliage_bot", False, (0.01, -0.01)),
        (1.88, 3.36, 1.05, 0.45,  9, 0.120, 0.068, 0.52, 54, "pine_foliage_mid", False, (-0.01, 0.02)),
        (2.84, 4.22, 0.80, 0.30,  8, 0.120, 0.058, 0.88, 48, "pine_foliage_mid", False, (0.02, 0.01)),
        (3.72, 5.04, 0.55, 0.00,  7, 0.110, 0.045, 1.28, 42, "pine_foliage_top", True,  (0.03, -0.02)),
    ]
    for cfg in tiers:
        add_pine_tier(*cfg)

    # ---- 3. Tiny Golden-Brown Pinecones Proudly Nestled on Outer Tier Slopes -
    # Use BVHTree raycast onto the foliage tiers so EVERY pinecone sits proudly on the
    # visible outer surface (base embedded ~28% -> 0 floating, 0 enclosed!).
    pb.bm.verts.ensure_lookup_table()
    pb.bm.faces.ensure_lookup_table()
    bvh_pine = BVHTree.FromBMesh(pb.bm)

    pinecone_rings = [
        # (n_cones, z_target, cone_scale, phase_off)
        (6, 1.32, 1.28, 0.20),
        (5, 2.32, 1.18, 0.62),
        (4, 3.28, 1.06, 0.15),
    ]
    rng_pc = random.Random(202)
    for n_cones, z_target, c_scale, p_off in pinecone_rings:
        for k in range(n_cones):
            ang = math.tau * k / n_cones + p_off + rng_pc.uniform(-0.10, 0.10)
            ca, sa = math.cos(ang), math.sin(ang)
            z_ray = z_target + rng_pc.uniform(-0.04, 0.04)
            ray_orig = Vector((ca * 3.0, sa * 3.0, z_ray))
            ray_dir = Vector((-ca, -sa, 0.0)).normalized()
            hit_loc, hit_nrm, _, _ = bvh_pine.ray_cast(ray_orig, ray_dir)
            if hit_loc is None:
                continue
            sc = c_scale * rng_pc.uniform(0.94, 1.06)
            # Push pinecone center outward along hit_nrm so ~70% pops out visibly & ~30% anchors cleanly inside
            pc_loc = hit_loc + hit_nrm.normalized() * (0.042 * sc)
            hang_dir = (hit_nrm.normalized() * 0.55 + Vector((0, 0, -0.84))).normalized()
            q = Vector((0, 0, -1)).rotation_difference(hang_dir)
            pb.add_pinecone(
                loc=pc_loc,
                rot=q.to_euler("XYZ"),
                scale=sc,
                mat="pinecone",
            )

    return pb.finalize(ground_to_zero=True)


# =============================================================================
# ASSET 2: SM_StylizedAppleTree
# Target: ~13.0 W x 13.0 D x 17.0 H studs -> Blender 3.64 x 3.64 x 4.76 m
# Chunky gently-curved warm oak trunk + 3 sturdy fork branches & flared roots
# + 9 bouncy overlapping cloud-like vibrant leaf puffs + glossy red apples
# + tiny yellow/white blossoms nestled on the outer canopy.
# =============================================================================
def build_stylized_apple_tree(mats):
    pb = PartBuilder("SM_StylizedAppleTree", mats)

    # ---- 1. Chunky Gently-Curved Warm Oak Trunk (Z = 0.0 to 2.25 m) ---------
    trunk_pts = [
        (0.00,  0.00, 0.00),
        (0.02, -0.02, 0.30),
        (0.07, -0.04, 0.78),
        (0.09, -0.02, 1.28),
        (0.05,  0.02, 1.78),
        (0.01,  0.03, 2.25),
    ]
    trunk_r = [0.54, 0.42, 0.34, 0.31, 0.33, 0.30]
    pb.add_tube(
        trunk_pts,
        trunk_r,
        segs=14,
        flat_start_z=0.0,
        mat="oak_bark",
        smooth=True,
        flute_amp=0.14,
        flute_lobes=5,
    )

    # 5 sturdy flared roots spreading naturally onto Z = 0.0
    rng_rt = random.Random(303)
    for i in range(5):
        ang = math.tau * i / 5.0 + 0.35 + rng_rt.uniform(-0.12, 0.12)
        ca, sa = math.cos(ang), math.sin(ang)
        reach = rng_rt.uniform(0.72, 0.86)
        r_pts = [
            (ca * 0.16, sa * 0.16, 0.50),
            (ca * 0.36, sa * 0.36, 0.25),
            (ca * (reach * 0.72), sa * (reach * 0.72), 0.11),
            (ca * reach, sa * reach, 0.058),
        ]
        r_rad = [0.185, 0.165, 0.125, 0.058]
        pb.add_tube(r_pts, r_rad, segs=8, cap_start=True, cap_end=True, mat="oak_bark", smooth=True)

    # 3 sturdy spreading oak fork branches clearly visible under the lush canopy!
    # Start deep inside trunk top (Z=1.78) and end deep inside outer leaf puffs (Z=3.05..3.22).
    branch_specs = [
        # Branch 1: Front-Left (-X, -Y)
        (
            [(0.04, 0.00, 1.76), (-0.24, -0.18, 2.18), (-0.64, -0.44, 2.66), (-0.92, -0.58, 3.05)],
            [0.24, 0.19, 0.15, 0.11],
        ),
        # Branch 2: Front-Right (+X, -Y slightly)
        (
            [(0.04, 0.01, 1.82), (0.34, -0.10, 2.24), (0.76, -0.22, 2.74), (1.02, -0.24, 3.12)],
            [0.23, 0.18, 0.14, 0.10],
        ),
        # Branch 3: Back-Center-Left/Right (+Y)
        (
            [(0.02, 0.04, 1.80), (-0.06, 0.36, 2.26), (-0.12, 0.76, 2.78), (-0.10, 0.98, 3.18)],
            [0.23, 0.18, 0.14, 0.10],
        ),
        # Central crown continuation anchoring the middle/top cloud puffs solidly
        (
            [(0.02, 0.02, 1.95), (0.00, 0.02, 2.55), (0.00, 0.00, 3.25)],
            [0.22, 0.17, 0.13],
        ),
    ]
    for b_pts, b_rad in branch_specs:
        pb.add_tube(b_pts, b_rad, segs=10, cap_start=True, cap_end=True, mat="oak_bark", smooth=True)

    # Cute tiny storybook side knot/twig stub on right trunk (adds silhouette charm!)
    twig_pts = [
        (0.18, -0.08, 1.18),
        (0.42, -0.18, 1.32),
        (0.56, -0.24, 1.44),
    ]
    pb.add_tube(twig_pts, [0.10, 0.065, 0.038], segs=7, mat="oak_bark", smooth=True)
    # Two tiny buoyant leaves at the twig tip
    for li, (dx, dy, dz, rot_e) in enumerate([
        (0.05, -0.02, 0.05, (0.3, -0.4, -0.4)),
        (-0.02, -0.05, 0.06, (0.5, 0.2, -1.1)),
    ]):
        sub_tl = bmesh.new()
        bmesh.ops.create_uvsphere(sub_tl, u_segments=6, v_segments=4, radius=0.09)
        bmesh.ops.scale(sub_tl, vec=(1.45, 0.72, 0.30), verts=sub_tl.verts[:])
        m_tl = Matrix.Translation((0.56 + dx, -0.24 + dy, 1.44 + dz)) @ Euler(rot_e, "XYZ").to_matrix().to_4x4()
        pb._add_subbm(sub_tl, "apple_small_leaf", m_tl, smooth=True)

    # ---- 2. Nine Bouncy Overlapping Cloud-Like Leaf Puffs -------------------
    # Target overall size: ~3.64 W x 3.64 D x 4.76 H m (13.0 x 13.0 x 17.0 studs!)
    # Puff layout: 5 lower-mid ring puffs + 3 upper-shoulder puffs + 1 big sunlit top dome = 9 puffs!
    # Tuned so overall footprint WITH apples hits right at ~3.64 x 3.64 x 4.76 m (13.0 x 13.0 x 17.0 studs)!
    puffs = [
        # (loc, radius, scale_xyz, mat_key, seed)
        # -- 5 Lower-Mid Perimeter Cloud Puffs --
        ((-0.78, -0.62, 2.98), 0.90, (1.05, 1.00, 0.80), "apple_leaf_deep",   11),  # Front-left
        (( 0.80, -0.56, 3.04), 0.89, (1.04, 1.00, 0.82), "apple_leaf_mid",    12),  # Front-right
        (( 0.85,  0.52, 3.00), 0.88, (1.02, 1.04, 0.80), "apple_leaf_deep",   13),  # Back-right
        ((-0.07,  0.88, 3.08), 0.90, (1.05, 0.98, 0.82), "apple_leaf_mid",    14),  # Back-center
        ((-0.85,  0.42, 2.94), 0.87, (1.02, 1.02, 0.80), "apple_leaf_deep",   15),  # Back-left
        # -- 3 Upper-Shoulder Puffs --
        ((-0.48, -0.39, 3.62), 0.82, (1.04, 1.02, 0.84), "apple_leaf_mid",    21),  # Upper front-left
        (( 0.52, -0.24, 3.68), 0.81, (1.02, 1.04, 0.84), "apple_leaf_sunlit", 22),  # Upper front-right
        (( 0.02,  0.50, 3.66), 0.82, (1.05, 1.00, 0.84), "apple_leaf_mid",    23),  # Upper back
        # -- 1 Hero Sunlit Crown Dome Puff (peaks cleanly at ~4.76 m!) --
        (( 0.00, -0.02, 4.00), 0.88, (1.05, 1.04, 0.84), "apple_leaf_sunlit", 31),
    ]

    for loc, rad, scl, mkey, sd in puffs:
        pb.add_cloud_puff(
            radius=rad,
            scale=scl,
            loc=loc,
            rot=(0.0, 0.0, sd * 0.41),
            grid_div=6,          # 6x6 quads per face = 432 tris per puff -> 9 puffs = 3,888 tris!
            billow_amp=0.10,
            seed=sd,
            mat=mkey,
            smooth=True,
        )

    # Build BVHTree of the canopy so EVERY apple & blossom is raycast directly onto the
    # TRUE outermost visible foliage surface (100% visible, 0 buried, 0 floating!).
    pb.bm.verts.ensure_lookup_table()
    pb.bm.faces.ensure_lookup_table()
    bvh_canopy = BVHTree.FromBMesh(pb.bm)
    canopy_center = Vector((0.0, 0.0, 3.35))

    def cast_canopy_surface(az_deg, el_deg):
        az = math.radians(az_deg)
        el = math.radians(el_deg)
        # az=0 -> -Y (front), +az -> +X (right)
        out_dir = Vector((
            math.sin(az) * math.cos(el),
            -math.cos(az) * math.cos(el),
            math.sin(el),
        )).normalized()
        orig = canopy_center + out_dir * 4.5
        hit_loc, hit_nrm, _, _ = bvh_canopy.ray_cast(orig, -out_dir)
        return hit_loc, hit_nrm, out_dir

    # ---- 3. Cute Glossy Red Apples Proudly Nestled on Outer Canopy (14!) ----
    # Distributed evenly around all 360 deg (front, sides, back, lower & upper tiers)
    apple_specs = [
        # (az_deg, el_deg, scale)
        (-38, -10, 1.08),   # Front-left low hero
        ( 22,  -8, 1.10),   # Front-right low hero
        ( -8,  22, 1.04),   # Front-center mid
        (-68,  14, 1.00),   # Left-front mid
        ( 64,  10, 1.02),   # Right-front mid
        (-108, -6, 1.00),   # Left side
        ( 106, -4, 1.02),   # Right side
        (-146, 14, 1.00),   # Back-left mid
        ( 142, 16, 1.00),   # Back-right mid
        ( 182, -6, 1.06),   # Back-center low
        (-42,  44, 0.96),   # Upper front-left
        ( 46,  42, 0.98),   # Upper front-right
        ( 168, 42, 0.96),   # Upper back
        ( -10, 56, 0.94),   # Crown front highlight
    ]
    for ai, (az_d, el_d, ascale) in enumerate(apple_specs):
        hit_loc, hit_nrm, out_dir = cast_canopy_surface(az_d, el_d)
        if hit_loc is None:
            continue
        r_app = 0.148 * ascale
        # Push apple outward by 0.56*r so ~75% of glossy red apple + stem + leaf pops out proudly
        # while the back ~25% embeds solidly into the foliage puff (0 floating!).
        app_loc = hit_loc + hit_nrm.normalized() * (0.48 * r_app)
        # Slight charming outward nod while keeping stem roughly upward
        tilt_axis = Vector((0, 0, 1)).cross(out_dir)
        if tilt_axis.length > 1e-4:
            q_tilt = Matrix.Rotation(0.18, 3, tilt_axis.normalized()).to_euler("XYZ")
        else:
            q_tilt = Euler((0, 0, 0), "XYZ")
        rot_e = (q_tilt.x, q_tilt.y, math.radians(az_d) + ai * 0.5)
        pb.add_apple(loc=app_loc, rot=rot_e, scale=ascale)

    # ---- 4. Cheerful Yellow & White 5-Petal Blossoms on Outer Canopy (16!) --
    # Placed on outward-facing slopes & gently tilted toward player eye-level so every 5-petal bloom shines!
    blossom_specs = [
        # (az_deg, el_deg, scale, petal_mat)
        (-16, -12, 1.48, "blossom_white"),
        (-56,  -4, 1.44, "blossom_yellow"),
        ( 46,   2, 1.48, "blossom_white"),
        (  8,  26, 1.45, "blossom_yellow"),
        (-30,  28, 1.46, "blossom_white"),
        ( 82,  16, 1.42, "blossom_yellow"),
        (-86,  18, 1.42, "blossom_white"),
        ( 124,  2, 1.45, "blossom_white"),
        (-128,  0, 1.42, "blossom_yellow"),
        ( 162,  2, 1.48, "blossom_yellow"),
        (-168, 18, 1.45, "blossom_white"),
        ( 126, 28, 1.42, "blossom_yellow"),
        (-118, 30, 1.42, "blossom_white"),
        ( 22,  46, 1.44, "blossom_white"),
        (-54,  44, 1.42, "blossom_yellow"),
        ( 186, 44, 1.42, "blossom_white"),
    ]
    for bi, (az_d, el_d, bscale, pmat) in enumerate(blossom_specs):
        hit_loc, hit_nrm, out_dir = cast_canopy_surface(az_d, el_d)
        if hit_loc is None:
            continue
        nrm = hit_nrm.normalized()
        # Blend surface normal with outward direction so 5-petal flowers face viewers clearly!
        face_dir = (nrm * 0.55 + Vector((out_dir.x, out_dir.y, out_dir.z * 0.35)).normalized() * 0.45).normalized()
        bl_loc = hit_loc + nrm * (0.012 * bscale)
        pb.add_blossom(
            loc=bl_loc,
            normal_dir=face_dir,
            scale=bscale,
            petal_mat=pmat,
            center_mat="blossom_center",
            seed=700 + bi,
        )

    return pb.finalize(ground_to_zero=True)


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

    return {
        "name": ob.name,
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
    ld1 = bpy.data.lights.new("KeySun", type="SUN")
    ld1.energy = 3.4
    ld1.color = (1.0, 0.96, 0.88)
    ld1.angle = math.radians(5.0)
    lo1 = bpy.data.objects.new("KeySun", ld1)
    lo1.rotation_euler = (math.radians(46), math.radians(12), math.radians(-35))
    bpy.context.collection.objects.link(lo1)
    lights.append(lo1)

    ld2 = bpy.data.lights.new("FillArea", type="AREA")
    ld2.energy = 240.0
    ld2.size = 7.0
    ld2.color = (0.85, 0.93, 1.0)
    lo2 = bpy.data.objects.new("FillArea", ld2)
    lo2.location = (6.5, -6.5, 4.5)
    lo2.rotation_euler = (math.radians(60), 0, math.radians(45))
    bpy.context.collection.objects.link(lo2)
    lights.append(lo2)

    ld3 = bpy.data.lights.new("RimArea", type="AREA")
    ld3.energy = 180.0
    ld3.size = 6.0
    ld3.color = (1.0, 0.94, 0.82)
    lo3 = bpy.data.objects.new("RimArea", ld3)
    lo3.location = (-4.0, 7.0, 5.5)
    lo3.rotation_euler = (math.radians(56), 0, math.radians(150))
    bpy.context.collection.objects.link(lo3)
    lights.append(lo3)
    return lights


def render_turntable_view(obs, out_path, az_deg=-26.0, el_deg=18.0, pad=1.22, width=1280, height=720, ground_plane=True):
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
        bmesh.ops.create_circle(bm, cap_ends=True, cap_tris=True, segments=48, radius=max(12.0, radius * 4.5))
        me = bpy.data.meshes.new("_PreviewGround")
        bm.to_mesh(me)
        bm.free()
        gmat = bpy.data.materials.new("_PreviewGroundMat")
        gmat.use_nodes = True
        gbsdf = gmat.node_tree.nodes.get("Principled BSDF")
        gbsdf.inputs["Base Color"].default_value = srgb_to_linear((0.68, 0.77, 0.64))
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
    p.add_argument("--assets", nargs="+", default=["pine", "apple"], choices=["pine", "apple"])
    p.add_argument("--res", type=int, default=1024)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--preview-prefix", default="trees_pine_apple")
    p.add_argument("--skip-previews", action="store_true")
    args = p.parse_args(argv)

    os.makedirs(KIT_DIR, exist_ok=True)
    os.makedirs(BRAIN_DIR, exist_ok=True)
    clear_scene()
    mats = create_material_library()

    built_obs = []
    report = {}

    if "pine" in args.assets:
        ob = build_stylized_pine_tree(mats)
        report[ob.name] = run_asset_pipeline(ob, res=args.res, margin_px=8, samples=args.samples)
        built_obs.append(ob)

    if "apple" in args.assets:
        ob = build_stylized_apple_tree(mats)
        report[ob.name] = run_asset_pipeline(ob, res=args.res, margin_px=8, samples=args.samples)
        built_obs.append(ob)

    # Save clean .blend file with all assets at world origin
    blend_path = os.path.join(KIT_DIR, "PineAndRound.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    # Render clean studio previews (lineup front/back + individual hero closeups)
    if not args.skip_previews:
        saved_locs = {o.name: o.location.copy() for o in built_obs}
        previews = []
        if len(built_obs) > 1:
            x_cursor = 0.0
            for i, ob in enumerate(built_obs):
                if i > 0:
                    x_cursor += built_obs[i - 1].dimensions.x * 0.5 + ob.dimensions.x * 0.5 + 1.0
                ob.location.x = x_cursor
            mid_x = 0.5 * (built_obs[0].location.x + built_obs[-1].location.x)
            for ob in built_obs:
                ob.location.x -= mid_x
            bpy.context.view_layer.update()

            lineup_front = os.path.join(BRAIN_DIR, f"{args.preview_prefix}_lineup_front.png")
            lineup_back = os.path.join(BRAIN_DIR, f"{args.preview_prefix}_lineup_back.png")
            render_turntable_view(built_obs, lineup_front, az_deg=-24.0, el_deg=16.0, pad=1.18, width=1400, height=780)
            render_turntable_view(built_obs, lineup_back, az_deg=156.0, el_deg=18.0, pad=1.18, width=1400, height=780)
            previews.extend([lineup_front, lineup_back])

        for ob in built_obs:
            ob.location = saved_locs[ob.name]
        bpy.context.view_layer.update()

        for ob in built_obs:
            for other in built_obs:
                other.hide_render = (other != ob)
            out_png = os.path.join(BRAIN_DIR, f"{args.preview_prefix}_{ob.name}.png")
            az = -28.0 if ob.name == "SM_StylizedPineTree" else -22.0
            el = 16.0
            render_turntable_view([ob], out_png, az_deg=az, el_deg=el, pad=1.22, width=1024, height=840)
            previews.append(out_png)

        for ob in built_obs:
            ob.hide_render = False
        report["previews"] = previews

    rep_path = os.path.join(KIT_DIR, "build_report.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("=== PINE & APPLE TREES BUILD REPORT ===")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
