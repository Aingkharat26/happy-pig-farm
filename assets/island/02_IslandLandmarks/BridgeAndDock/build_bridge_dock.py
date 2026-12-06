"""Phase 3 Kit 2B: 02_IslandLandmarks (SM_WoodenBridge, SM_WoodenDock, SM_RowBoat)
Headless Blender 5.3 parametric generator + full blender-skills pipeline:
  uv_pack.py (1024px, margin 8px) -> bake_maps.py (OPTIX GPU, 32 samples)
  -> qa_check.py --profile roblox -> export_asset.py --preset roblox_gltf
  -> clean studio preview renders.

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

# ---- Paths & blender-skills imports -----------------------------------------
KIT_DIR = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\IslandAssets\02_IslandLandmarks\BridgeAndDock"
SKILLS_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\blender-skills-main\skills"
BRAIN_DIR = r"C:\Users\mketc\.gemini\antigravity\brain\23cefcd3-40f0-4a20-a9c7-03631f01b2bb"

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
    roughness=0.65,
    metallic=0.0,
    noise_scale=12.0,
    noise_mix=0.08,
    ao_strength=0.22,
    ao_dist=0.18,
    bump_strength=0.0,
    bump_scale=24.0,
    wood_grain=False,
    wood_axis="X",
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
        if wood_axis == "Y":
            mp.inputs["Scale"].default_value = (9.0, 1.6, 9.0)
        elif wood_axis == "Z":
            mp.inputs["Scale"].default_value = (9.0, 9.0, 1.6)
        else:
            mp.inputs["Scale"].default_value = (1.6, 9.0, 9.0)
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

    mix_var = nt.nodes.new("ShaderNodeMix")
    mix_var.data_type = "RGBA"
    mix_var.inputs[6].default_value = c1
    mix_var.inputs[7].default_value = c2

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.30
    mr.inputs["From Max"].default_value = 0.70
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = min(1.0, noise_mix * 4.0)
    nt.links.new(tex.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mix_var.inputs["Factor"])

    if ao_strength > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = ao_dist
        dark_col = (c1[0] * 0.52, c1[1] * 0.48, c1[2] * 0.45, 1.0)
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
        nt.links.new(mix_var.outputs[2], mix_ao.inputs[6])
        mix_ao.inputs[7].default_value = dark_col
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(mix_var.outputs[2], bsdf.inputs["Base Color"])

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
    """Cohesive warm honey-oak, stone masonry, gold lantern & pastel palette matching 03_PlazaDecorKit."""
    return {
        "wood_honey": make_stylized_mat(
            "Mat_WoodHoney", (0.83, 0.61, 0.39), (0.71, 0.48, 0.28),
            roughness=0.58, noise_scale=10.0, noise_mix=0.14, ao_strength=0.25,
            bump_strength=0.06, bump_scale=28.0, wood_grain=True, wood_axis="X"
        ),
        "wood_honey_y": make_stylized_mat(
            "Mat_WoodHoneyY", (0.83, 0.61, 0.39), (0.71, 0.48, 0.28),
            roughness=0.58, noise_scale=10.0, noise_mix=0.14, ao_strength=0.25,
            bump_strength=0.06, bump_scale=28.0, wood_grain=True, wood_axis="Y"
        ),
        "wood_light": make_stylized_mat(
            "Mat_WoodLight", (0.88, 0.68, 0.46), (0.77, 0.56, 0.35),
            roughness=0.56, noise_scale=11.0, noise_mix=0.13, ao_strength=0.24,
            bump_strength=0.05, bump_scale=28.0, wood_grain=True, wood_axis="X"
        ),
        "wood_light_y": make_stylized_mat(
            "Mat_WoodLightY", (0.88, 0.68, 0.46), (0.77, 0.56, 0.35),
            roughness=0.56, noise_scale=11.0, noise_mix=0.13, ao_strength=0.24,
            bump_strength=0.05, bump_scale=28.0, wood_grain=True, wood_axis="Y"
        ),
        "wood_warm": make_stylized_mat(
            "Mat_WoodWarm", (0.76, 0.53, 0.33), (0.64, 0.42, 0.24),
            roughness=0.60, noise_scale=9.5, noise_mix=0.14, ao_strength=0.26,
            bump_strength=0.06, bump_scale=26.0, wood_grain=True, wood_axis="Y"
        ),
        "wood_dark": make_stylized_mat(
            "Mat_WoodDark", (0.58, 0.39, 0.24), (0.46, 0.30, 0.17),
            roughness=0.66, noise_scale=9.0, noise_mix=0.15, ao_strength=0.28,
            bump_strength=0.07, bump_scale=24.0, wood_grain=True, wood_axis="Z"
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
        "lantern_glow": make_stylized_mat(
            "Mat_LanternGlow", (1.00, 0.91, 0.54), (1.00, 0.82, 0.38),
            roughness=0.16, metallic=0.0, noise_scale=8.0, noise_mix=0.10,
            ao_strength=0.0, bump_strength=0.0, emission_strength=0.45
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
        "rope": make_stylized_mat(
            "Mat_Rope", (0.86, 0.76, 0.55), (0.72, 0.61, 0.41),
            roughness=0.85, noise_scale=24.0, noise_mix=0.16, ao_strength=0.25,
            bump_strength=0.09, bump_scale=44.0
        ),
        "boat_blue": make_stylized_mat(
            "Mat_BoatBlue", (0.52, 0.79, 0.94), (0.41, 0.69, 0.86),
            roughness=0.46, noise_scale=14.0, noise_mix=0.08, ao_strength=0.22,
            bump_strength=0.03, bump_scale=28.0
        ),
        "boat_cream": make_stylized_mat(
            "Mat_BoatCream", (0.98, 0.95, 0.89), (0.91, 0.87, 0.80),
            roughness=0.50, noise_scale=14.0, noise_mix=0.07, ao_strength=0.20,
            bump_strength=0.03, bump_scale=28.0
        ),
        "apple_red": make_stylized_mat(
            "Mat_AppleRed", (0.90, 0.28, 0.26), (0.78, 0.19, 0.18),
            roughness=0.42, noise_scale=16.0, noise_mix=0.10, ao_strength=0.20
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

    def _add_subbm(self, sub, mat_key, matrix=None, smooth=True, preserve_mat_idx=False):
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

        default_mid = None if preserve_mat_idx else self._mid(mat_key)
        vmap = {}
        for v in sub.verts:
            vmap[v.index] = self.bm.verts.new(v.co)
        for f in sub.faces:
            try:
                nf = self.bm.faces.new([vmap[v.index] for v in f.verts])
                nf.material_index = f.material_index if preserve_mat_idx else default_mid
                nf.smooth = f.smooth if preserve_mat_idx else smooth
            except ValueError:
                pass
        sub.free()

    def add_box(self, size, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.015, segments=1, mat="wood_honey", smooth=True):
        sx, sy, sz = size
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=1.0)
        bmesh.ops.scale(sub, vec=(sx, sy, sz), verts=sub.verts[:])
        if bevel > 0.0:
            max_b = min(sx, sy, sz) * 0.40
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

    def add_sphere(self, radius, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), u_segs=12, v_segs=8, mat="gold", smooth=True):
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
                v.co *= 1.0 + rng.uniform(-wobble, wobble)
        bmesh.ops.scale(sub, vec=scale, verts=sub.verts[:])
        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=smooth)

    def add_lathe(self, profile_rz, segs=14, loc=(0, 0, 0), rot=(0, 0, 0), mat="gold", smooth=True):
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

    def add_tube_along_points(self, points, radius, segs=8, closed_loop=False, cap_ends=True, mat="iron", smooth=True, radius_fn=None):
        """Build a clean watertight round tube swept along 3D polyline points."""
        pts = [Vector(p) for p in points]
        n = len(pts)
        if n < 2:
            return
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
                up = Vector((1, 0, 0)) if abs(t.x) < 0.8 else Vector((0, 0, 1))
                u = t.cross(up).normalized()
            else:
                u = prev_u - t * prev_u.dot(t)
                if u.length < 1e-5:
                    up = Vector((1, 0, 0)) if abs(t.x) < 0.8 else Vector((0, 0, 1))
                    u = t.cross(up).normalized()
                else:
                    u.normalize()
            v = t.cross(u).normalized()
            prev_u = u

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

    def add_extruded_arch_beam(self, x_center, y_points, z_top_fn, z_bot_fn, width, bevel=0.015, mat="wood_warm", smooth=True):
        """Swept watertight chamfered-rectangle arch beam running along Y with exact top & bottom Z curves."""
        sub = bmesh.new()
        hw = width * 0.5
        b = min(bevel, hw * 0.45)
        rings = []
        for y in y_points:
            zt = z_top_fn(y)
            zb = z_bot_fn(y)
            bz = min(b, (zt - zb) * 0.30)
            prof = [
                (x_center - hw + b, y, zb),
                (x_center + hw - b, y, zb),
                (x_center + hw,     y, zb + bz),
                (x_center + hw,     y, zt - bz),
                (x_center + hw - b, y, zt),
                (x_center - hw + b, y, zt),
                (x_center - hw,     y, zt - bz),
                (x_center - hw,     y, zb + bz),
            ]
            rings.append([sub.verts.new(p) for p in prof])

        m = len(rings[0])
        for i in range(len(rings) - 1):
            ra, rb = rings[i], rings[i + 1]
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

        self._add_subbm(sub, mat, None, smooth=smooth)

    def add_stylized_flower(self, loc, normal_dir, scale=1.0, petal_mat="flower_pink", center_mat="flower_center_gold", seed=0):
        """Compact 5-petal sakura blossom matching 03_PlazaDecorKit style."""
        up = Vector((0, 0, 1))
        nd = Vector(normal_dir).normalized()
        q = up.rotation_difference(nd)
        rng = random.Random(seed)
        twist = Euler((0, 0, rng.uniform(0, math.tau)), "XYZ").to_quaternion()
        base_m = Matrix.Translation(loc) @ (q @ twist).to_matrix().to_4x4()

        us, vs = 5, 3
        sub_c = bmesh.new()
        bmesh.ops.create_uvsphere(sub_c, u_segments=us, v_segments=vs, radius=0.024 * scale)
        bmesh.ops.scale(sub_c, vec=(1.0, 1.0, 0.65), verts=sub_c.verts[:])
        self._add_subbm(sub_c, center_mat, base_m @ Matrix.Translation((0, 0, 0.009 * scale)), smooth=True)

        for i in range(5):
            ang = math.tau * i / 5.0
            px = math.cos(ang) * 0.038 * scale
            py = math.sin(ang) * 0.038 * scale
            sub_p = bmesh.new()
            bmesh.ops.create_uvsphere(sub_p, u_segments=us, v_segments=vs, radius=0.026 * scale)
            bmesh.ops.scale(sub_p, vec=(1.22, 0.88, 0.44), verts=sub_p.verts[:])
            pm = base_m @ Matrix.Translation((px, py, 0.004 * scale)) @ Euler((0.12, 0.0, ang), "XYZ").to_matrix().to_4x4()
            self._add_subbm(sub_p, petal_mat, pm, smooth=True)

    def add_gold_lantern(self, base_loc, scale=1.0, hanging=False):
        """Cohesive warm glowing gold-capped lantern matching 03_PlazaDecorKit."""
        bx, by, bz = base_loc
        s = scale

        if not hanging:
            self.add_lathe(
                [
                    (0.068 * s, bz - 0.015 * s),
                    (0.095 * s, bz + 0.012 * s),
                    (0.112 * s, bz + 0.040 * s),
                    (0.104 * s, bz + 0.062 * s),
                ],
                segs=10, loc=(bx, by, 0.0), mat="gold"
            )
            glass_z0 = bz + 0.060 * s
        else:
            self.add_lathe(
                [
                    (0.0,       bz - 0.036 * s),
                    (0.024 * s, bz - 0.020 * s),
                    (0.048 * s, bz + 0.005 * s),
                    (0.096 * s, bz + 0.026 * s),
                    (0.106 * s, bz + 0.052 * s),
                ],
                segs=10, loc=(bx, by, 0.0), mat="gold"
            )
            glass_z0 = bz + 0.050 * s

        # Iron base plate under glass (slightly offset Z from collar so zero coplanar faces)
        self.add_cylinder(0.108 * s, 0.114 * s, 0.026 * s, segs=8, loc=(bx, by, glass_z0 + 0.009 * s),
                          rot=(0, 0, math.pi / 8), bevel=0.004 * s, mat="iron")

        # Tapered warm glowing lantern glass chamber
        glass_h = 0.245 * s
        glass_zc = glass_z0 + 0.015 * s + glass_h * 0.5
        self.add_cylinder(0.088 * s, 0.116 * s, glass_h, segs=8, loc=(bx, by, glass_zc),
                          rot=(0, 0, math.pi / 8), bevel=0.008 * s, mat="lantern_glow")

        # 4 sculpted dark bronze-iron corner ribs framing the glass
        glass_z1 = glass_z0 + 0.015 * s + glass_h
        for k in range(4):
            ang = math.pi / 4.0 + k * math.pi / 2.0
            ca, sa = math.cos(ang), math.sin(ang)
            rib_pts = [
                (bx + ca * 0.104 * s, by + sa * 0.104 * s, glass_z0 + 0.012 * s),
                (bx + ca * 0.118 * s, by + sa * 0.118 * s, glass_zc),
                (bx + ca * 0.132 * s, by + sa * 0.132 * s, glass_z1 + 0.005 * s),
            ]
            self.add_tube_along_points(rib_pts, radius=0.014 * s, segs=6, mat="iron")

        # Dark iron upper collar band framing the glass top cleanly
        self.add_cylinder(0.136 * s, 0.144 * s, 0.026 * s, segs=8, loc=(bx, by, glass_z1 + 0.002 * s),
                          rot=(0, 0, math.pi / 8), bevel=0.005 * s, mat="iron")

        # Sweeping pagoda-curved golden roof cap (cleanly above iron collar, zero enclosed collar!)
        cap_z0 = glass_z1 + 0.010 * s
        self.add_lathe(
            [
                (0.136 * s, cap_z0),
                (0.214 * s, cap_z0 + 0.024 * s),
                (0.200 * s, cap_z0 + 0.054 * s),
                (0.142 * s, cap_z0 + 0.105 * s),
                (0.072 * s, cap_z0 + 0.150 * s),
                (0.0,       cap_z0 + 0.165 * s),
            ],
            segs=10, loc=(bx, by, 0.0), mat="gold"
        )

        # Gleaming gold orb finial (or hanging bail ring)
        fin_z0 = cap_z0 + 0.155 * s
        if not hanging:
            self.add_lathe(
                [
                    (0.044 * s, fin_z0),
                    (0.026 * s, fin_z0 + 0.016 * s),
                    (0.040 * s, fin_z0 + 0.042 * s),
                    (0.036 * s, fin_z0 + 0.064 * s),
                    (0.014 * s, fin_z0 + 0.080 * s),
                    (0.0,       fin_z0 + 0.086 * s),
                ],
                segs=8, loc=(bx, by, 0.0), mat="gold"
            )
            return fin_z0 + 0.086 * s
        else:
            ring_pts = []
            rc_z = fin_z0 + 0.034 * s
            for i in range(10):
                ang = math.tau * i / 10.0
                ring_pts.append((bx + math.cos(ang) * 0.030 * s, by, rc_z + math.sin(ang) * 0.034 * s))
            self.add_tube_along_points(ring_pts, radius=0.011 * s, segs=6, closed_loop=True, mat="iron")
            return rc_z + 0.034 * s

    def finalize(self, ground_to_zero=True):
        """Create the Blender mesh object, snap lowest Z to exact 0.0, zero transforms."""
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
# ASSET 1: SM_WoodenBridge
# Target: ~16.0 L (Y) x 12.0 W (X) x 6.5 H (Z) studs
#         = 3.36 W (X) x 4.48 L (Y) x 1.82 H (Z) m
# Walkable gentle arched plank deck (~10 studs = 2.80 m clear width between railings),
# ends touching Z = 0.0 smoothly, sturdy arched side beams, stone end abutments,
# carved wooden balusters & railings, 4 glowing warm gold-capped lantern posts!
# =============================================================================
def build_wooden_bridge(mats):
    pb = PartBuilder("SM_WoodenBridge", mats)

    half_l = 2.22      # Total Y ≈ 4.46 m (15.93 studs)
    rail_x = 1.46      # Rail centerline -> inner clear width = 2*(1.46 - 0.065) = 2.79 m (9.96 studs!)
    post_y = 1.98      # 4 corner stone abutments & lantern posts at (±1.46, ±1.98)

    # Smooth gentle walkable arch curve:
    # At y = ±2.22 (ends): z = 0.00 -> players walk straight on smoothly!
    # At y = 0.0 (center): z = 0.42 m (~1.50 studs rise, gentle ~16 deg max slope!)
    arch_rise = 0.42

    def deck_top_z(y):
        u = min(1.0, abs(y) / half_l)
        return arch_rise * ((1.0 - u * u) ** 1.12)

    def deck_slope_x(y):
        dy = 0.02
        dz = deck_top_z(y + dy) - deck_top_z(y - dy)
        return math.atan2(dz, 2.0 * dy)

    # ---- 1. Stone End Abutments & Grounded Threshold Sills (Z = 0.0) --------
    for end_sign in (-1.0, 1.0):
        # Recessed under-deck masonry tie-beam cleanly between ±1.79..±1.95 (zero coplanar overlap with ±1.76 plinth or ±1.99 ramp!)
        pb.add_box((rail_x * 2.0 - 0.14, 0.16, 0.056), loc=(0.0, end_sign * 1.87, 0.035),
                   bevel=0.012, segments=1, mat="stone_mid")

        # Left & right corner stone abutment piers at (±1.46, ±1.98)
        # Outer edge of stone plinth at X = ±(1.46 + 0.21) = ±1.67 -> total W ≈ 3.36 m = 12.00 studs!
        for side in (-1.0, 1.0):
            px = side * rail_x
            py = end_sign * post_y
            # Wide flared stone plinth base sitting flat at Z = 0.0
            pb.add_box((0.42, 0.44, 0.095), loc=(px, py, 0.0475), bevel=0.020, segments=1, mat="stone_mid")
            # Solid stone pier core (from Z=0.075 inside plinth to Z=0.505 inside coping cap)
            pb.add_box((0.32, 0.34, 0.43), loc=(px, py, 0.29), bevel=0.014, segments=1, mat="stone_mid")

            # Two chunky stylized beveled masonry courses (Y-blocks & X-blocks never intersect at corners -> 0 z-fighting!)
            for r_i, bz in enumerate((0.185, 0.375)):
                bh = 0.142
                # Front/back faces along Y (narrower than pier core width so X-blocks never touch them!)
                for fy_s in (-1.0, 1.0):
                    mkey = "stone_light" if (r_i + (1 if fy_s > 0 else 0)) % 2 == 0 else "stone_mid"
                    pb.add_box((0.26, 0.064, bh), loc=(px, py + fy_s * 0.160, bz), bevel=0.016, segments=1, mat=mkey)
                # Outer/inner faces along X (staggered slightly in Z & clear of Y-blocks -> 0 coplanar faces!)
                for fx_s in (-1.0, 1.0):
                    mkey = "stone_mid" if (r_i + (1 if fx_s > 0 else 0)) % 2 == 0 else "stone_light"
                    pb.add_box((0.064, 0.24, bh - 0.008), loc=(px + fx_s * 0.150, py, bz + 0.003), bevel=0.016, segments=1, mat=mkey)

            # Smooth cream-white coping cap slab atop stone pier
            pb.add_box((0.41, 0.43, 0.078), loc=(px, py, 0.528), bevel=0.022, segments=1, mat="stone_cap")

            # Charming compact pastel sakura bush & blossom tucked cleanly within the pier corner footprint!
            fx_bush = px + side * 0.115
            fy_bush = py + end_sign * 0.150
            pb.add_icosphere(0.082, scale=(1.05, 1.05, 0.80), loc=(fx_bush, fy_bush, 0.082),
                             subdiv=1, wobble=0.06, seed=int(10 + side * 3 + end_sign * 5), mat="foliage_main")
            pb.add_stylized_flower(
                loc=(fx_bush + side * 0.042, fy_bush + end_sign * 0.048, 0.132),
                normal_dir=(side * 0.55, end_sign * 0.65, 0.72),
                scale=0.96,
                petal_mat="flower_pink" if (side * end_sign > 0) else "flower_yellow",
                center_mat="flower_center_gold",
                seed=int(40 + side * 4 + end_sign * 9),
            )

    # ---- 2. Sturdy Arched Side Beams & Under-Deck Joists --------------------
    n_arch = 16
    y_beam = [-2.02 + (4.04 * i / n_arch) for i in range(n_arch + 1)]

    # Main heavy outer arched stringer beams on left & right (x = ±1.46)
    for side in (-1.0, 1.0):
        bx = side * rail_x
        pb.add_extruded_arch_beam(
            x_center=bx,
            y_points=y_beam,
            z_top_fn=lambda y: deck_top_z(y) + 0.025,
            z_bot_fn=lambda y: max(0.015, deck_top_z(y) - 0.185),
            width=0.145,
            bevel=0.018,
            mat="wood_warm",
        )
        # Decorative lower curved arch fascia molding hugging outer side of stringer (embeds cleanly into ±1.76 plinths!)
        pb.add_extruded_arch_beam(
            x_center=bx + side * 0.068,
            y_points=[-1.84 + (3.68 * i / 12) for i in range(13)],
            z_top_fn=lambda y: deck_top_z(y) - 0.030,
            z_bot_fn=lambda y: max(0.025, deck_top_z(y) - 0.135),
            width=0.044,
            bevel=0.010,
            mat="wood_dark",
        )
        # Wrought-iron decorative arch strap bands + gold rivets along outer stringer
        for iy in (-1.18, -0.44, 0.44, 1.18):
            zt = deck_top_z(iy)
            slope = deck_slope_x(iy)
            pb.add_box(
                (0.168, 0.062, 0.185),
                loc=(bx, iy, max(0.11, zt - 0.075)),
                rot=(slope, 0.0, 0.0),
                bevel=0.008,
                segments=1,
                mat="iron",
            )
            pb.add_sphere(0.016, scale=(0.6, 1.0, 1.0),
                          loc=(bx + side * 0.088, iy, max(0.11, zt - 0.075)),
                          u_segs=6, v_segs=4, mat="gold")

    # 2 sturdy inner under-deck arched timber joists at x = ±0.66
    for jx in (-0.66, 0.66):
        pb.add_extruded_arch_beam(
            x_center=jx,
            y_points=[-1.96 + (3.92 * i / 12) for i in range(13)],
            z_top_fn=lambda y: max(0.040, deck_top_z(y) - 0.028),
            z_bot_fn=lambda y: max(0.010, deck_top_z(y) - 0.145),
            width=0.115,
            bevel=0.012,
            mat="wood_dark",
        )

    # ---- 3. Gentle Walkable Arched Timber Plank Deck ------------------------
    plank_w = rail_x * 2.0 - 0.06  # 2.86 m wide (tucks cleanly into x=±1.46 side beams)

    # Smooth beveled wooden entry/exit ramp threshold planks at exact ends (y = ±1.99..±2.22)
    # Bottom at Z=0.003 avoids coplanar Z=0.0 overlap with ±1.25 stone plinths while sitting flush on ground!
    for end_sign in (-1.0, 1.0):
        sub_r = bmesh.new()
        y_outer = end_sign * half_l          # ±2.22 m
        y_inner = end_sign * (half_l - 0.23) # ±1.99 m
        z_in = deck_top_z(y_inner) + 0.008   # meets first plank top smoothly
        hw = (rail_x - 0.18)                 # 1.28 m -> embeds cleanly 3cm into ±1.25 stone plinths
        y0, y1 = (y_outer, y_inner) if end_sign < 0 else (y_inner, y_outer)
        z0_t, z1_t = (0.018, z_in) if end_sign < 0 else (z_in, 0.018)
        z_bot = 0.003
        b_x = 0.016
        prof_yz = [
            (y0, z_bot),
            (y1, z_bot),
            (y1, z1_t),
            (y0, z0_t),
        ]
        rings = []
        for xv in (-hw, -hw + b_x, hw - b_x, hw):
            shrink = 0.005 if abs(xv) == hw else 0.0
            rings.append([sub_r.verts.new((xv, py, max(z_bot, pz - (shrink if pz > 0.008 else 0.0)))) for py, pz in prof_yz])
        m = len(prof_yz)
        for i in range(len(rings) - 1):
            ra, rb = rings[i], rings[i + 1]
            for k in range(m):
                k2 = (k + 1) % m
                sub_r.faces.new([ra[k], ra[k2], rb[k2], rb[k]])
        for end_ring, flip in ((rings[0], True), (rings[-1], False)):
            c = sum((v.co for v in end_ring), Vector()) / m
            cv = sub_r.verts.new(c)
            for k in range(m):
                k2 = (k + 1) % m
                if flip:
                    sub_r.faces.new([end_ring[k2], end_ring[k], cv])
                else:
                    sub_r.faces.new([end_ring[k], end_ring[k2], cv])
        pb._add_subbm(sub_r, "wood_warm", None, smooth=True)

    # 15 main walkable arched planks between y = -1.90 and +1.90
    n_planks = 15
    y_span_start = -1.90
    y_span_end = 1.90
    step_y = (y_span_end - y_span_start) / (n_planks - 1)
    plank_mats = ["wood_honey", "wood_light", "wood_honey", "wood_warm"]
    for i in range(n_planks):
        py = y_span_start + i * step_y
        zt = deck_top_z(py)
        slope = deck_slope_x(py)
        p_thick = 0.056
        p_depth = step_y * 0.91
        pw = plank_w - (0.16 if abs(py) > 1.72 else 0.0)
        cz = zt - p_thick * 0.5 * math.cos(slope)
        pb.add_box(
            (pw, p_depth, p_thick),
            loc=(0.0, py, cz),
            rot=(slope, 0.0, 0.0),
            bevel=0.014,
            segments=1,
            mat=plank_mats[i % len(plank_mats)],
        )
        if i % 2 == 0 and abs(py) < 1.72:
            for bx in (-1.27, 1.27):
                pb.add_sphere(0.013, scale=(1.0, 1.0, 0.55),
                              loc=(bx, py, zt + 0.002), u_segs=6, v_segs=4, mat="gold")

    # ---- 4. Carved Wooden Balusters, Mid-Posts & Arched Railings ------------
    def top_rail_z(y):
        return deck_top_z(y) + 0.82

    def bot_rail_z(y):
        return deck_top_z(y) + 0.165

    y_rail = [-post_y + (2.0 * post_y * i / 14) for i in range(15)]

    for side in (-1.0, 1.0):
        rx = side * rail_x

        pb.add_extruded_arch_beam(
            x_center=rx,
            y_points=y_rail,
            z_top_fn=lambda y: top_rail_z(y) + 0.048,
            z_bot_fn=lambda y: top_rail_z(y) - 0.036,
            width=0.132,
            bevel=0.024,
            mat="wood_honey_y",
        )
        pb.add_extruded_arch_beam(
            x_center=rx,
            y_points=y_rail,
            z_top_fn=lambda y: bot_rail_z(y) + 0.032,
            z_bot_fn=lambda y: bot_rail_z(y) - 0.030,
            width=0.095,
            bevel=0.015,
            mat="wood_warm",
        )

        # 2 sturdy mid-span decorative timber posts at y = ±0.70 m
        for my in (-0.70, 0.70):
            zb = deck_top_z(my) - 0.04
            zt = top_rail_z(my) + 0.075
            pb.add_box((0.128, 0.128, zt - zb), loc=(rx, my, 0.5 * (zb + zt)),
                       bevel=0.016, segments=1, mat="wood_warm")
            pb.add_lathe(
                [(0.068, zt - 0.006), (0.056, zt + 0.022), (0.028, zt + 0.042), (0.0, zt + 0.050)],
                segs=8, loc=(rx, my, 0.0), mat="gold"
            )

        # 8 turned/carved wooden balusters per side (16 total — smooth 8-seg turned vase profile)
        baluster_ys = [-1.54, -1.12, -0.36, -0.12, 0.12, 0.36, 1.12, 1.54]
        for by in baluster_ys:
            z0 = bot_rail_z(by) - 0.018
            z1 = top_rail_z(by) - 0.010
            h = z1 - z0
            profile = [
                (0.034, z0),
                (0.026, z0 + h * 0.20),
                (0.045, z0 + h * 0.44),
                (0.045, z0 + h * 0.58),
                (0.028, z0 + h * 0.78),
                (0.036, z1),
            ]
            pb.add_lathe(profile, segs=8, loc=(rx, by, 0.0), mat="wood_light")

    # ---- 5. Four Corner Glowing Warm Gold-Capped Lantern Posts --------------
    for end_sign in (-1.0, 1.0):
        for side in (-1.0, 1.0):
            px = side * rail_x
            py = end_sign * post_y

            pb.add_box((0.205, 0.205, 0.055), loc=(px, py, 0.568), bevel=0.012, segments=1, mat="iron")
            pb.add_box((0.156, 0.156, 0.64), loc=(px, py, 0.90), bevel=0.020, segments=1, mat="wood_warm")
            pb.add_box((0.174, 0.174, 0.036), loc=(px, py, 1.08), bevel=0.008, segments=1, mat="gold")
            pb.add_box((0.195, 0.195, 0.055), loc=(px, py, 1.215), bevel=0.014, segments=1, mat="wood_honey")
            pb.add_gold_lantern(base_loc=(px, py, 1.245), scale=1.01, hanging=False)

    return pb.finalize(ground_to_zero=True)


# =============================================================================
# ASSET 2: SM_WoodenDock
# Target: ~14.0 L (Y) x 8.5 W (X) x 4.2 H (Z) studs
#         = 2.38 W (X) x 3.92 L (Y) x 1.18 H (Z) m
# Chunky wood plank deck (Z ~ 1.6 studs / 0.45 m above Z = 0.0 pilings),
# sturdy round support pilings reaching Z = 0.0, wooden mooring bollards with
# coiled rope, hanging corner lantern post, and small barrel/crate accent.
# Front (water tip with hanging lantern) faces -Y.
# =============================================================================
def build_wooden_dock(mats):
    pb = PartBuilder("SM_WoodenDock", mats)

    deck_z = 0.45      # exact 1.61 studs above Z = 0.0!
    half_l = 1.96      # Total Y = 3.92 m (14.0 studs)
    piling_x = 1.05    # Outer edge of piling/bollard = 1.05 + 0.115 = 1.165 m -> total W ≈ 2.36 m (8.43 studs!)
    piling_ys = [-1.72, -0.58, 0.58, 1.72]

    # ---- 1. Sturdy Round Support Pilings & Mooring Bollards (Z = 0.0) -------
    # Corner & side pilings reaching cleanly down to Z = 0.0
    for py in piling_ys:
        for side in (-1.0, 1.0):
            px = side * piling_x
            is_lantern_post = (side < 0 and py < -1.5)
            is_bollard = (not is_lantern_post) and (abs(py) > 1.5 or (side > 0 and py < 0))

            if is_lantern_post:
                # Tall sturdy corner lantern post rising from Z = 0.0 up to Z = 1.14 m
                pb.add_cylinder(0.112, 0.092, 1.13, segs=12, loc=(px, py, 0.565), bevel=0.012, mat="wood_dark")
                # Wrought-iron reinforcement bands at deck level & upper post
                pb.add_cylinder(0.106, 0.104, 0.044, segs=12, loc=(px, py, deck_z + 0.04), bevel=0.006, mat="iron")
                pb.add_cylinder(0.098, 0.098, 0.040, segs=12, loc=(px, py, 1.00), bevel=0.006, mat="iron")
                # Chunky gold post cap finial reaching exact Z = 1.18 m (4.21 studs!)
                pb.add_lathe(
                    [(0.094, 1.115), (0.108, 1.135), (0.088, 1.158), (0.044, 1.174), (0.0, 1.180)],
                    segs=12, loc=(px, py, 0.0), mat="gold"
                )
            elif is_bollard:
                # Sturdy round piling rising cleanly above deck as a chunky mooring bollard (Z = 0.0 to 0.72 m)
                bol_h = 0.72 if abs(py) > 1.5 else 0.67
                pb.add_cylinder(0.112, 0.096, bol_h, segs=12, loc=(px, py, bol_h * 0.5), bevel=0.014, mat="wood_dark")
                # Iron collar ring + domed honey-wood bollard cap
                pb.add_cylinder(0.104, 0.104, 0.036, segs=12, loc=(px, py, bol_h - 0.075), bevel=0.006, mat="iron")
                pb.add_cylinder(0.108, 0.100, 0.044, segs=12, loc=(px, py, bol_h - 0.012), bevel=0.012, mat="wood_warm")
                # Cute gold bolt in center of bollard cap
                pb.add_sphere(0.018, scale=(1, 1, 0.55), loc=(px, py, bol_h + 0.010), u_segs=8, v_segs=6, mat="gold")
            else:
                # Under-deck structural support piling terminating cleanly under the cross-bearer
                pb.add_cylinder(0.110, 0.098, deck_z - 0.03, segs=12, loc=(px, py, (deck_z - 0.03) * 0.5),
                                bevel=0.010, mat="wood_dark")

    # ---- 2. Under-Deck Structural Frame (Stringers, Cross-Bearers, X-Braces)
    # 2 main longitudinal side stringers + 1 center stringer
    for sx in (-0.90, 0.0, 0.90):
        pb.add_box((0.12, 3.68, 0.11), loc=(sx, 0.0, deck_z - 0.105), bevel=0.012, segments=1, mat="wood_warm")

    # 4 transverse cross-bearers tying left & right pilings together
    for py in piling_ys:
        pb.add_box((2.16, 0.115, 0.105), loc=(0.0, py, deck_z - 0.145), bevel=0.012, segments=1, mat="wood_dark")

    # Diagonal sway braces between front & rear piling pairs (gives rich water-level silhouette!)
    for py in (-1.72, 1.72):
        for s_dir in (-1.0, 1.0):
            pts = [
                (-piling_x + 0.04, py + s_dir * 0.025, 0.10 if s_dir < 0 else 0.32),
                ( piling_x - 0.04, py + s_dir * 0.025, 0.32 if s_dir < 0 else 0.10),
            ]
            pb.add_tube_along_points(pts, radius=0.032, segs=8, mat="wood_dark")

    # ---- 3. Chunky Wood Plank Deck (Z top = 0.45 m) -------------------------
    n_planks = 15
    y0, y1 = -1.83, 1.83
    step_y = (y1 - y0) / (n_planks - 1)
    rng = random.Random(2026)
    plank_mats = ["wood_honey", "wood_light", "wood_honey", "wood_warm"]

    for i in range(n_planks):
        py = y0 + i * step_y
        pw = 2.34 + rng.uniform(-0.018, 0.018)
        p_thick = 0.064 + rng.uniform(-0.002, 0.002)
        p_depth = step_y * 0.89
        tilt_z = rng.uniform(-0.004, 0.004)
        pb.add_box(
            (pw, p_depth, p_thick),
            loc=(0.0, py, deck_z - p_thick * 0.5),
            rot=(0.0, 0.0, tilt_z),
            bevel=0.015,
            segments=1,
            mat=plank_mats[i % len(plank_mats)],
        )
        for nx in (-0.88, 0.88):
            pb.add_sphere(0.012, scale=(1, 1, 0.5), loc=(nx, py, deck_z + 0.001), u_segs=6, v_segs=4, mat="iron")

    # Rustic timber edge curb rails along sides between bollards (tucked neatly at X = ±1.02!)
    for side in (-1.0, 1.0):
        for seg_y0, seg_y1 in ((-1.56, -0.72), (-0.42, 0.42), (0.72, 1.56)):
            pb.add_box(
                (0.088, seg_y1 - seg_y0, 0.062),
                loc=(side * 1.02, 0.5 * (seg_y0 + seg_y1), deck_z + 0.025),
                bevel=0.014,
                segments=1,
                mat="wood_warm",
            )

    # ---- 4. Mooring Bollards Coiled Rope (Helical Wraps + Deck Coil) --------
    def add_bollard_rope_wrap(cx, cy, z_start, turns=3.5, rad=0.114, tube_r=0.021):
        pts = []
        n_pts = int(turns * 14)
        for i in range(n_pts + 1):
            t = i / n_pts
            ang = t * turns * math.tau
            z = z_start + t * turns * (tube_r * 1.82)
            pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad, z))
        pb.add_tube_along_points(pts, radius=tube_r, segs=7, mat="rope")

    add_bollard_rope_wrap(piling_x, -1.72, z_start=deck_z + 0.022, turns=3.5, rad=0.114, tube_r=0.021)
    coil_pts = [(piling_x - 0.08, -1.66, deck_z + 0.032)]
    c_cx, c_cy = 0.72, -1.44
    n_coil = 36
    for i in range(n_coil + 1):
        t = i / n_coil
        ang = t * 2.85 * math.tau
        rad = 0.175 - t * 0.125
        coil_pts.append((c_cx + math.cos(ang) * rad, c_cy + math.sin(ang) * rad, deck_z + 0.020))
    pb.add_tube_along_points(coil_pts, radius=0.020, segs=7, mat="rope")

    add_bollard_rope_wrap(-piling_x, 1.72, z_start=deck_z + 0.024, turns=3.0, rad=0.114, tube_r=0.020)

    # ---- 5. Hanging Corner Lantern Post Bracket & Glowing Lantern -----------
    # Post at (-1.05, -1.72). Arm sweeps prominently inward (+X) and slightly forward (-Y) so lantern is 100% visible!
    lp_x, lp_y = -piling_x, -1.72
    arm_pts = [
        (lp_x,        lp_y,        1.00),
        (lp_x + 0.14, lp_y - 0.04, 1.08),
        (lp_x + 0.28, lp_y - 0.08, 1.13),
        (lp_x + 0.39, lp_y - 0.10, 1.11),
        (lp_x + 0.41, lp_y - 0.10, 1.06),
    ]
    pb.add_tube_along_points(arm_pts, radius=0.017, segs=8, mat="iron")
    brace_pts = [
        (lp_x + 0.06, lp_y - 0.015, 0.80),
        (lp_x + 0.15, lp_y - 0.040, 0.91),
        (lp_x + 0.26, lp_y - 0.070, 1.03),
        (lp_x + 0.33, lp_y - 0.088, 1.10),
    ]
    pb.add_tube_along_points(brace_pts, radius=0.013, segs=6, mat="iron")

    lan_x, lan_y = lp_x + 0.41, lp_y - 0.10
    pb.add_tube_along_points([(lan_x, lan_y, 1.07), (lan_x, lan_y, 0.99)], radius=0.011, segs=6, mat="iron")
    pb.add_gold_lantern(base_loc=(lan_x, lan_y, 0.665), scale=0.68, hanging=True)

    # ---- 6. Small Barrel & Crate Accent (on right-rear corner of deck) ------
    # Plump oak barrel at (+0.64, +0.92, sunk 5mm into deck -> zero back-to-back!)
    bar_x, bar_y = 0.64, 0.92
    bar_h = 0.445
    bar_z0 = deck_z - 0.006
    bar_prof = [
        (0.155, bar_z0),
        (0.180, bar_z0 + bar_h * 0.14),
        (0.205, bar_z0 + bar_h * 0.50),
        (0.180, bar_z0 + bar_h * 0.86),
        (0.155, bar_z0 + bar_h),
        (0.136, bar_z0 + bar_h),
        (0.136, bar_z0 + bar_h - 0.025),
        (0.0,   bar_z0 + bar_h - 0.025),
    ]
    pb.add_lathe(bar_prof, segs=14, loc=(bar_x, bar_y, 0.0), mat="wood_warm")
    for hz, hr in ((0.18, 0.196), (0.82, 0.196)):
        pb.add_cylinder(hr, hr, 0.032, segs=14, loc=(bar_x, bar_y, bar_z0 + bar_h * hz), bevel=0.005, mat="iron")

    # Cozy rustic wooden supply crate beside barrel (clean non-overlapping frame battens -> ZERO z-fighting!)
    cr_x, cr_y = 0.62, 1.42
    cr_w, cr_d, cr_h = 0.40, 0.36, 0.295
    cr_rot = (0.0, 0.0, -0.22)
    cr_zc = deck_z - 0.006 + cr_h * 0.5
    cr_m = Matrix.Translation((cr_x, cr_y, cr_zc)) @ Euler(cr_rot, "XYZ").to_matrix().to_4x4()

    # Recessed inner wooden crate box
    pb.add_box((cr_w - 0.044, cr_d - 0.044, cr_h - 0.032),
               loc=(cr_x, cr_y, cr_zc), rot=cr_rot, bevel=0.010, segments=1, mat="wood_honey")
    # 4 sturdy vertical corner posts (slightly taller & prouder than horizontal rails -> zero coplanar faces!)
    post_t = 0.048
    for sx in (-1, 1):
        for sy in (-1, 1):
            p_local = Vector((sx * (cr_w * 0.5 - post_t * 0.5), sy * (cr_d * 0.5 - post_t * 0.5), 0.0))
            pb.add_box((post_t, post_t, cr_h + 0.006), loc=cr_m @ p_local, rot=cr_rot, bevel=0.008, segments=1, mat="wood_warm")
    # Horizontal top/bottom rails running CLEANLY BETWEEN the corner posts (never overlapping post outer faces!)
    for sz in (-1, 1):
        zz = sz * (cr_h * 0.5 - 0.026)
        for sy in (-1, 1):
            p_local = Vector((0.0, sy * (cr_d * 0.5 - 0.022), zz))
            pb.add_box((cr_w - post_t * 1.85, 0.028, 0.044), loc=cr_m @ p_local, rot=cr_rot, bevel=0.006, segments=1, mat="wood_light")
        for sx in (-1, 1):
            p_local = Vector((sx * (cr_w * 0.5 - 0.022), 0.0, zz))
            pb.add_box((0.028, cr_d - post_t * 1.85, 0.044), loc=cr_m @ p_local, rot=cr_rot, bevel=0.006, segments=1, mat="wood_light")

    # 3 plump cartoon red farm apples nestled on top of the crate!
    for ax, ay, az, ar in (
        (-0.07, -0.04, cr_h * 0.5 + 0.022, 0.058),
        ( 0.07, -0.02, cr_h * 0.5 + 0.019, 0.054),
        ( 0.00,  0.06, cr_h * 0.5 + 0.023, 0.056),
    ):
        p_ap = cr_m @ Vector((ax, ay, az))
        pb.add_sphere(ar, scale=(1.04, 1.04, 0.90), loc=p_ap, u_segs=10, v_segs=7, mat="apple_red")
        pb.add_sphere(0.020, scale=(1.4, 0.7, 0.4), loc=p_ap + Vector((0.015, 0.0, ar * 0.85)),
                      rot=(0.2, -0.3, 0.4), u_segs=6, v_segs=4, mat="foliage_bright")

    return pb.finalize(ground_to_zero=True)


# =============================================================================
# ASSET 3: SM_RowBoat
# Target: ~4.4 W (X) x 9.0 L (Y) x 2.4 H (Z) studs
#         = 1.23 W (X) x 2.52 L (Y) x 0.67 H (Z) m
# Adorable plump cartoon wooden rowboat: curved lapstrake honey-oak hull with
# pastel-blue & cream trim stripe, 2 interior bench planks, coiled bow rope,
# and 2 tucked wooden oars resting neatly on the gunwales/seats.
# Pointed bow faces -Y! Base sits cleanly at Z = 0.0.
# =============================================================================
def build_row_boat(mats):
    pb = PartBuilder("SM_RowBoat", mats)

    L = 2.43           # Hull shell length along Y (-1.215 bow to +1.215 stern); bow stem brings total L to ~2.52 m (9.0 studs)!
    max_hw = 0.585     # Half-width at midship (with gunwale rub-rail -> total W ≈ 1.23 m = 4.39 studs!)

    def half_beam(t):
        """Plump cartoon boat planform: t=0 is bow (-Y), t=1 is stern (+Y)."""
        if t <= 0.0:
            return 0.018
        if t >= 1.0:
            return 0.345
        bow_curve = math.sin(min(1.0, t / 0.52) * math.pi * 0.5) ** 0.78
        stern_taper = 1.0 - 0.410 * (max(0.0, (t - 0.48) / 0.52) ** 1.75)
        return max(0.018, max_hw * bow_curve * stern_taper)

    def keel_z(t):
        """Rocker curve: flat-ish stable keel bottom at Z=0.042, curving up at bow & stern."""
        return 0.042 + 0.185 * (max(0.0, (0.30 - t) / 0.30) ** 2.0) + 0.090 * (max(0.0, (t - 0.72) / 0.28) ** 2.0)

    def sheer_z(t):
        """Jaunty storybook sheer line: higher curving bow (-Y), cozy midship, gently raised stern (+Y)."""
        return 0.440 + 0.155 * ((1.0 - t) ** 2.1) + 0.080 * (t ** 2.1)

    def hull_outer_pt(t, s):
        y = -L * 0.5 + t * L
        hb = half_beam(t)
        zk = keel_z(t)
        zs = sheer_z(t)
        ang = s * math.pi * 0.5
        rx = hb * (math.sin(ang) ** 0.68)
        rz = zk + (zs - zk) * (1.0 - (math.cos(ang) ** 1.18))
        strake_bump = 0.008 * ((s * 5.0) % 1.0) * math.sin(t * math.pi)
        return Vector((rx + strake_bump, y, rz))

    def hull_inner_pt(t, s, wall=0.052):
        p = hull_outer_pt(t, s)
        in_x = max(0.005, p.x - wall * (0.55 + 0.45 * s))
        in_z = p.z + wall * (1.0 - s) * 0.85
        y_clamped = max(-L * 0.5 + 0.085, min(L * 0.5 - 0.055, p.y))
        return Vector((in_x, y_clamped, in_z))

    # ---- 1. Watertight Thick Lapstrake Hull with Pastel-Blue & Cream Trim ---
    s_vals = [0.0, 0.20, 0.40, 0.60, 0.76, 0.89, 1.0]
    n_t = 28
    t_vals = [i / n_t for i in range(n_t + 1)]

    sub = bmesh.new()
    mid_honey = pb._mid("wood_honey_y")
    mid_warm = pb._mid("wood_warm")
    mid_light = pb._mid("wood_light_y")
    mid_blue = pb._mid("boat_blue")
    mid_cream = pb._mid("boat_cream")

    def build_loop_coords(t):
        pts = []
        for s in reversed(s_vals[1:]):
            p = hull_outer_pt(t, s)
            pts.append(Vector((-p.x, p.y, p.z)))
        pk = hull_outer_pt(t, 0.0)
        pts.append(Vector((0.0, pk.y, pk.z)))
        for s in s_vals[1:]:
            pts.append(hull_outer_pt(t, s))
        for s in reversed(s_vals[1:]):
            pts.append(hull_inner_pt(t, s))
        pik = hull_inner_pt(t, 0.0)
        pts.append(Vector((0.0, pik.y, pik.z)))
        for s in s_vals[1:]:
            p = hull_inner_pt(t, s)
            pts.append(Vector((-p.x, p.y, p.z)))
        return pts

    rings = []
    for t in t_vals:
        rings.append([sub.verts.new(p) for p in build_loop_coords(t)])

    m_loop = len(rings[0])

    def hull_face_mat(k):
        if k in (0, 11):
            return mid_cream
        if k in (1, 10):
            return mid_blue
        if k in (2, 4, 7, 9):
            return mid_honey
        if k in (3, 5, 6, 8, 12, 25):
            return mid_warm
        return mid_light

    for i in range(len(rings) - 1):
        ra, rb = rings[i], rings[i + 1]
        for k in range(m_loop):
            k2 = (k + 1) % m_loop
            f = sub.faces.new([ra[k], ra[k2], rb[k2], rb[k]])
            f.material_index = hull_face_mat(k)
            f.smooth = True

    for end_ring, is_bow in ((rings[0], True), (rings[-1], False)):
        c = sum((v.co for v in end_ring), Vector()) / m_loop
        cv = sub.verts.new(c)
        for k in range(m_loop):
            k2 = (k + 1) % m_loop
            f = sub.faces.new([end_ring[k2], end_ring[k], cv] if is_bow else [end_ring[k], end_ring[k2], cv])
            f.material_index = mid_warm if is_bow else hull_face_mat(k)
            f.smooth = True

    pb._add_subbm(sub, "wood_honey_y", None, smooth=True, preserve_mat_idx=True)

    # Solid sculpted wooden stern transom board closing the ENTIRE back wall flush up to the stern gunwale rail!
    sub_tr = bmesh.new()
    y_tr_in = L * 0.5 - 0.068
    y_tr_out = L * 0.5 + 0.008
    # Build matching U-shaped transom profile from port sheer down around stern keel up to starboard sheer
    tr_prof_2d = []
    for s in reversed(s_vals[1:]):
        p = hull_outer_pt(1.0, s)
        tr_prof_2d.append((-p.x * 0.97, p.z))
    pk_st = hull_outer_pt(1.0, 0.0)
    tr_prof_2d.append((0.0, pk_st.z + 0.005))
    for s in s_vals[1:]:
        p = hull_outer_pt(1.0, s)
        tr_prof_2d.append((p.x * 0.97, p.z))
    v_in = [sub_tr.verts.new((x, y_tr_in, z)) for x, z in tr_prof_2d]
    v_out = [sub_tr.verts.new((x, y_tr_out, z)) for x, z in tr_prof_2d]
    n_tp = len(tr_prof_2d)
    # Connect perimeter rim between inner and outer stern faces
    for k in range(n_tp):
        k2 = (k + 1) % n_tp
        f = sub_tr.faces.new([v_in[k], v_in[k2], v_out[k2], v_out[k]])
        f.material_index = mid_warm
        f.smooth = True
    # Triangulated solid inner & outer stern transom faces (clean top-midpoint fan -> ZERO concave V-dip!)
    c_top_x = 0.0
    c_top_z = sheer_z(1.0) - 0.025
    ci = sub_tr.verts.new((c_top_x, y_tr_in, c_top_z))
    co = sub_tr.verts.new((c_top_x, y_tr_out, c_top_z))
    for k in range(n_tp):
        k2 = (k + 1) % n_tp
        fi = sub_tr.faces.new([v_in[k2], v_in[k], ci])
        fi.material_index = mid_light
        fi.smooth = True
        fo = sub_tr.faces.new([v_out[k], v_out[k2], co])
        # Paint top stern strip pastel-blue & lower transom honey-oak!
        fo.material_index = mid_blue if (k in (0, 1, n_tp - 2, n_tp - 3)) else mid_honey
        fo.smooth = True
    pb._add_subbm(sub_tr, "wood_honey", None, smooth=True, preserve_mat_idx=True)

    # External wooden keel & curved bow stem resting cleanly at Z = 0.0
    keel_pts = []
    for i in range(17):
        t = i / 16.0
        y = -L * 0.5 + t * L
        z = max(0.024, keel_z(t) - 0.016)
        keel_pts.append((0.0, y, z))
    bow_stem_pts = [
        (0.0, -L * 0.5 - 0.008, keel_z(0.0) - 0.012),
        (0.0, -L * 0.5 - 0.022, 0.34),
        (0.0, -L * 0.5 - 0.024, 0.50),
        (0.0, -L * 0.5 - 0.014, 0.635),
    ]
    pb.add_tube_along_points(keel_pts, radius=0.032, segs=8, mat="wood_dark")
    pb.add_tube_along_points(bow_stem_pts, radius=0.034, segs=8, mat="wood_dark")
    # Cute gold nose cap bead on bow stem head (top Z ≈ 0.67 m = 2.39 studs!)
    pb.add_sphere(0.035, scale=(0.95, 1.0, 0.85), loc=(0.0, -L * 0.5 - 0.014, 0.642), u_segs=10, v_segs=7, mat="gold")

    # ---- 2. Chunky Rounded Gunwale Rub-Rail Wrapping Entire Boat Rim --------
    gunwale_pts = []
    for i in range(21):
        t = i / 20.0
        p = hull_outer_pt(t, 1.0)
        gunwale_pts.append((p.x - 0.012, p.y, p.z + 0.005))
    p_st_r = hull_outer_pt(1.0, 1.0)
    gunwale_pts.append((0.0, p_st_r.y + 0.004, p_st_r.z + 0.005))
    for i in range(20, -1, -1):
        t = i / 20.0
        p = hull_outer_pt(t, 1.0)
        gunwale_pts.append((-p.x + 0.012, p.y, p.z + 0.005))
    pb.add_tube_along_points(gunwale_pts, radius=0.034, segs=8, closed_loop=True, mat="wood_warm")

    # ---- 3. Interior Hull Ribs & Floorboard Duckboards ----------------------
    for fi, fx in enumerate((-0.19, -0.095, 0.0, 0.095, 0.19)):
        flen = 1.42 - abs(fx) * 1.45
        pb.add_box(
            (0.078, flen, 0.025),
            loc=(fx, 0.08, 0.108),
            bevel=0.007,
            segments=1,
            mat="wood_light_y" if fi % 2 == 0 else "wood_honey_y",
        )

    for rt in (0.28, 0.42, 0.56, 0.70, 0.84):
        rib_pts = []
        for s in (0.94, 0.72, 0.46, 0.22, 0.0):
            p = hull_inner_pt(rt, s)
            rib_pts.append((-p.x + 0.006, p.y, p.z + 0.006))
        for s in (0.22, 0.46, 0.72, 0.94):
            p = hull_inner_pt(rt, s)
            rib_pts.append((p.x - 0.006, p.y, p.z + 0.006))
        pb.add_tube_along_points(rib_pts, radius=0.018, segs=6, mat="wood_warm")

    # ---- 4. Triangular Bow Foredeck + Coiled Bow Rope + Brass Cleat ---------
    sub_fd = bmesh.new()
    y_fd0 = -L * 0.5 + 0.09
    y_fd1 = -L * 0.5 + 0.52
    hw_fd = hull_inner_pt(0.21, 0.72).x + 0.010
    z_fd_b, z_fd_t = 0.410, 0.448
    v_b = [
        sub_fd.verts.new((0.0, y_fd0, z_fd_b)),
        sub_fd.verts.new(( hw_fd, y_fd1, z_fd_b)),
        sub_fd.verts.new((-hw_fd, y_fd1, z_fd_b)),
    ]
    v_t = [
        sub_fd.verts.new((0.0, y_fd0, z_fd_t)),
        sub_fd.verts.new(( hw_fd, y_fd1, z_fd_t)),
        sub_fd.verts.new((-hw_fd, y_fd1, z_fd_t)),
    ]
    sub_fd.faces.new([v_b[0], v_b[2], v_b[1]])
    sub_fd.faces.new([v_t[0], v_t[1], v_t[2]])
    for k in range(3):
        k2 = (k + 1) % 3
        sub_fd.faces.new([v_b[k], v_b[k2], v_t[k2], v_t[k]])
    pb._add_subbm(sub_fd, "wood_honey", None, smooth=True)

    pb.add_cylinder(0.022, 0.020, 0.045, segs=10, loc=(0.0, y_fd0 + 0.08, z_fd_t + 0.016), bevel=0.005, mat="gold")
    pb.add_cylinder(0.014, 0.014, 0.115, segs=8, loc=(0.0, y_fd0 + 0.08, z_fd_t + 0.040),
                    rot=(0, math.pi / 2, 0), bevel=0.004, mat="gold")

    bow_rope_pts = [(0.0, y_fd0 + 0.08, z_fd_t + 0.026)]
    rc_x, rc_y = 0.0, y_fd0 + 0.28
    n_rc = 36
    for i in range(n_rc + 1):
        t = i / n_rc
        ang = t * 2.75 * math.tau
        rad = 0.130 - t * 0.090
        z_r = z_fd_t + 0.017 + (0.020 if t > 0.65 else 0.0) * ((t - 0.65) / 0.35)
        bow_rope_pts.append((rc_x + math.cos(ang) * rad, rc_y + math.sin(ang) * rad, z_r))
    pb.add_tube_along_points(bow_rope_pts, radius=0.018, segs=7, mat="rope")

    # ---- 5. Two Chunky Interior Wooden Bench Planks + Cozy Stern Seat -------
    # Compute exact inner hull width at bench height (s=0.64) -> embeds 12mm into inner wall, ZERO poke-through outside!
    bench_specs = [
        (-0.20, 0.42, 0.235, 0.345),
        ( 0.52, 0.71, 0.235, 0.355),
        ( 1.00, 0.91, 0.200, 0.380),
    ]
    for by, bt, bdepth, bz in bench_specs:
        # Check narrowest inner width across front & back edges of the bench!
        t_f = max(0.08, bt - (bdepth * 0.5) / L)
        t_b = min(0.96, bt + (bdepth * 0.5) / L)
        inner_hw = min(hull_inner_pt(t_f, 0.62).x, hull_inner_pt(t_b, 0.62).x)
        bw = inner_hw * 2.0 + 0.022  # cleanly tucked inside the 52mm hull wall!
        pb.add_box((bw, bdepth, 0.042), loc=(0.0, by, bz), bevel=0.013, segments=1, mat="wood_light")
        for side in (-1.0, 1.0):
            # Support cleat safely inside inner hull wall (s=0.50)
            cl_x = min(hull_inner_pt(t_f, 0.48).x, hull_inner_pt(t_b, 0.48).x) - 0.018
            pb.add_box((0.052, bdepth * 0.76, 0.050), loc=(side * cl_x, by, bz - 0.036),
                       bevel=0.008, segments=1, mat="wood_warm")
            pb.add_sphere(0.011, scale=(1, 1, 0.5), loc=(side * (bw * 0.38), by, bz + 0.021),
                          u_segs=6, v_segs=4, mat="gold")

    # ---- 6. Two Brass/Iron Oarlocks + Two Tucked Wooden Oars ----------------
    ol_t = 0.49
    ol_p = hull_outer_pt(ol_t, 1.0)
    for side in (-1.0, 1.0):
        ox = side * (ol_p.x - 0.012)
        oy = ol_p.y
        oz = ol_p.z + 0.018
        # Socketed gold oarlock sleeve firmly embedded into gunwale rub-rail!
        pb.add_cylinder(0.022, 0.019, 0.064, segs=8, loc=(ox, oy, oz), bevel=0.004, mat="gold")
        u_pts = [
            (ox, oy - 0.032, oz + 0.072),
            (ox, oy - 0.028, oz + 0.036),
            (ox, oy,         oz + 0.024),
            (ox, oy + 0.028, oz + 0.036),
            (ox, oy + 0.032, oz + 0.072),
        ]
        pb.add_tube_along_points(u_pts, radius=0.010, segs=6, mat="iron")

    def add_tucked_oar(side):
        p_grip = Vector((side * 0.29, -0.58, 0.420))
        p_blade_end = Vector((side * 0.24,  0.94, 0.425))
        axis = (p_blade_end - p_grip).normalized()
        mid = (p_grip + p_blade_end) * 0.5

        up = Vector((0, 0, 1))
        right = axis.cross(up).normalized()
        up_ortho = right.cross(axis).normalized()
        rot_m = Matrix((
            (right.x, axis.x, up_ortho.x, 0),
            (right.y, axis.y, up_ortho.y, 0),
            (right.z, axis.z, up_ortho.z, 0),
            (0,       0,      0,          1),
        ))
        roll_m = Euler((0.0, side * 0.16, 0.0), "XYZ").to_matrix().to_4x4()
        base_m = Matrix.Translation(mid) @ rot_m @ roll_m

        def oar_pt(lx, ly, lz):
            return base_m @ Vector((lx, ly, lz))

        shaft_pts = [oar_pt(0.0, -0.76 + 1.10 * (i / 10.0), 0.0) for i in range(11)]

        def oar_rad(u):
            if u < 0.16:
                return 0.017 + 0.004 * math.sin(u / 0.16 * math.pi)
            if u < 0.22:
                return 0.025
            return 0.023 - 0.005 * ((u - 0.22) / 0.78)

        pb.add_tube_along_points(shaft_pts, radius=0.022, segs=8, mat="wood_light_y", radius_fn=oar_rad)

        col_pts = [oar_pt(0.0, -0.18 + 0.10 * (i / 4.0), 0.0) for i in range(5)]
        pb.add_tube_along_points(col_pts, radius=0.027, segs=8, mat="rope")

        blade_stations = [
            (0.28, 0.026, 0.018),
            (0.38, 0.056, 0.014),
            (0.51, 0.074, 0.012),
            (0.62, 0.076, 0.011),
            (0.71, 0.064, 0.010),
            (0.77, 0.026, 0.008),
        ]
        sub_b = bmesh.new()
        b_rings = []
        for by_l, bw_l, bt_l in blade_stations:
            prof = [
                oar_pt(-bw_l,       by_l,  0.0),
                oar_pt(-bw_l * 0.7, by_l,  bt_l),
                oar_pt( bw_l * 0.7, by_l,  bt_l),
                oar_pt( bw_l,       by_l,  0.0),
                oar_pt( bw_l * 0.7, by_l, -bt_l),
                oar_pt(-bw_l * 0.7, by_l, -bt_l),
            ]
            b_rings.append([sub_b.verts.new(p) for p in prof])

        m_b = 6
        for i in range(len(b_rings) - 1):
            ra, rb = b_rings[i], b_rings[i + 1]
            m_face = mid_blue if i == 3 else (mid_cream if i == 4 else mid_honey)
            for k in range(m_b):
                k2 = (k + 1) % m_b
                f = sub_b.faces.new([ra[k], ra[k2], rb[k2], rb[k]])
                f.material_index = m_face
                f.smooth = True

        for end_ring, flip, m_cap in ((b_rings[0], True, mid_honey), (b_rings[-1], False, mid_cream)):
            c = sum((v.co for v in end_ring), Vector()) / m_b
            cv = sub_b.verts.new(c)
            for k in range(m_b):
                k2 = (k + 1) % m_b
                f = sub_b.faces.new([end_ring[k2], end_ring[k], cv] if flip else [end_ring[k], end_ring[k2], cv])
                f.material_index = m_cap
                f.smooth = True

        pb._add_subbm(sub_b, "wood_honey_y", None, smooth=True, preserve_mat_idx=True)

    add_tucked_oar(-1.0)
    add_tucked_oar(1.0)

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

    # 1. UV Pack (1024px, margin 8px, AABB keeps 0.0% overlap cleanly!)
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

    w = bpy.data.worlds.new("PreviewWorld")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = srgb_to_linear((0.71, 0.78, 0.85))
    bg.inputs["Strength"].default_value = 0.88


def add_studio_lights():
    lights = []
    ld1 = bpy.data.lights.new("KeySun", type="SUN")
    ld1.energy = 3.2
    ld1.color = (1.0, 0.96, 0.88)
    ld1.angle = math.radians(6.0)
    lo1 = bpy.data.objects.new("KeySun", ld1)
    lo1.rotation_euler = (math.radians(48), math.radians(10), math.radians(-35))
    bpy.context.collection.objects.link(lo1)
    lights.append(lo1)

    ld2 = bpy.data.lights.new("FillArea", type="AREA")
    ld2.energy = 140.0
    ld2.size = 6.0
    ld2.color = (0.85, 0.93, 1.0)
    lo2 = bpy.data.objects.new("FillArea", ld2)
    lo2.location = (5.5, -5.5, 3.8)
    lo2.rotation_euler = (math.radians(60), 0, math.radians(45))
    bpy.context.collection.objects.link(lo2)
    lights.append(lo2)

    ld3 = bpy.data.lights.new("RimArea", type="AREA")
    ld3.energy = 110.0
    ld3.size = 5.0
    ld3.color = (1.0, 0.93, 0.82)
    lo3 = bpy.data.objects.new("RimArea", ld3)
    lo3.location = (-3.5, 6.0, 4.2)
    lo3.rotation_euler = (math.radians(56), 0, math.radians(152))
    bpy.context.collection.objects.link(lo3)
    lights.append(lo3)
    return lights


def render_turntable_view(obs, out_path, az_deg=-32.0, el_deg=24.0, pad=1.32, width=1280, height=720, ground_plane=True):
    sc = bpy.context.scene
    bpy.context.view_layer.update()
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
    radius = max(size.length * 0.5, 0.4)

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
        gbsdf.inputs["Base Color"].default_value = srgb_to_linear((0.68, 0.74, 0.80))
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
    p.add_argument("--assets", nargs="+", default=["bridge", "dock", "boat"],
                   choices=["bridge", "dock", "boat"])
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

    if "bridge" in args.assets:
        ob = build_wooden_bridge(mats)
        report[ob.name] = run_asset_pipeline(ob, res=args.res, margin_px=8, samples=args.samples)
        built_obs["bridge"] = ob

    if "dock" in args.assets:
        ob = build_wooden_dock(mats)
        report[ob.name] = run_asset_pipeline(ob, res=args.res, margin_px=8, samples=args.samples)
        built_obs["dock"] = ob

    if "boat" in args.assets:
        ob = build_row_boat(mats)
        report[ob.name] = run_asset_pipeline(ob, res=args.res, margin_px=8, samples=args.samples)
        built_obs["boat"] = ob

    # Save clean .blend file (all assets at world origin)
    blend_path = os.path.join(KIT_DIR, "02_BridgeAndDock.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    # Render clean studio previews
    if not args.skip_previews:
        all_obs = list(built_obs.values())
        saved_locs = {o.name: o.location.copy() for o in all_obs}

        # 1. Combined lineup render
        if len(all_obs) > 1:
            x_cursor = 0.0
            for i, ob in enumerate(all_obs):
                if i > 0:
                    x_cursor += all_obs[i - 1].dimensions.x * 0.5 + ob.dimensions.x * 0.5 + 0.90
                ob.location.x = x_cursor
            mid_x = 0.5 * (all_obs[0].location.x + all_obs[-1].location.x)
            for ob in all_obs:
                ob.location.x -= mid_x
            render_turntable_view(
                all_obs,
                os.path.join(BRAIN_DIR, "bridge_dock_lineup.png"),
                az_deg=-22.0, el_deg=24.0, pad=1.34, width=1440, height=760,
            )
            for ob in all_obs:
                ob.location = saved_locs[ob.name].copy()
            bpy.context.view_layer.update()

        # 2. Individual hero closeups (hide others during each solo render)
        def solo_render(key, fname, az, el, pad=1.28):
            if key not in built_obs:
                return
            target = built_obs[key]
            for k, o in built_obs.items():
                o.hide_render = (k != key)
            render_turntable_view(
                [target],
                os.path.join(BRAIN_DIR, fname),
                az_deg=az, el_deg=el, pad=pad, width=1280, height=720,
            )
            for o in all_obs:
                o.hide_render = False

        solo_render("bridge", "bridge_hero.png", az=-34.0, el=20.0, pad=1.24)
        solo_render("bridge", "bridge_side.png", az=62.0, el=16.0, pad=1.24)
        solo_render("dock", "dock_hero.png", az=-36.0, el=24.0, pad=1.24)
        solo_render("boat", "rowboat_hero.png", az=-40.0, el=28.0, pad=1.24)
        solo_render("boat", "rowboat_stern.png", az=142.0, el=28.0, pad=1.24)

    report_path = os.path.join(KIT_DIR, "build_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("\n=== BUILD SUMMARY ===")
    for k, v in report.items():
        qa = v["qa"]
        obj_m = qa["objects"][k]
        print(
            f"{k}: dims_m={v['dims_m']} | dims_studs={v['dims_studs']} | "
            f"tris={obj_m['tris']} | pass={qa['pass']} | errors={qa['errors']} | "
            f"warnings={qa['warnings']} | ground_z={qa['ground_z']} | "
            f"uv_oob={obj_m['uv_oob_pct']}% | uv_ovlp={obj_m['uv_overlap_pct']}%"
        )


if __name__ == "__main__":
    main()
