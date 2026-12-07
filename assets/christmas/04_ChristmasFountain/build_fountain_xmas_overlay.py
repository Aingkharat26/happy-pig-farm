"""Plaza Fountain Christmas Overlay (04_ChristmasFountain / SM_PlazaFountain_XmasOverlay)
Headless Blender 5.3 parametric generator + full blender-skills pipeline:
  uv_pack.py (1024px, margin 8px) -> bake_maps.py (OPTIX GPU, 32 samples, CPU fallback)
  -> single baked PBR material -> qa_check.py --profile roblox
  -> export_asset.py --preset roblox_gltf -> studio Cycles preview render
  (+ optional combined preview if export/SM_PlazaFountain_Base.glb exists).

Scale convention: 1 Roblox stud = 0.28 m, origin (0,0,0), lowest vertex at Z = 0.0, front faces -Y.
Snaps flush onto SM_PlazaFountain_Base at exact shared origin (0,0,0) with >= +0.015 m clearance
and strictly <= 7.95 studs outer radius so FarmerBen at 8.79 studs stays completely clear.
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
ASSET_DIR = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\assets\christmas\04_ChristmasFountain"
SKILLS_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\tools\blender-skills\skills"
BRAIN_DIR = r"C:\Users\mketc\.gemini\antigravity\brain\6a86a7a6-b0a5-4d59-bf74-d57f092d1181"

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
MAX_SAFE_RADIUS_STUDS = 7.945  # Strictly < 7.95 studs (FarmerBen at 8.79 studs)


# ---- Scene & Color Utilities ------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def srgb_to_linear(c):
    def ch(v):
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (ch(c[0]), ch(c[1]), ch(c[2]), c[3] if len(c) > 3 else 1.0)


def hex_srgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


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
    ao_strength=0.28,
    ao_dist=0.35,
    bump_strength=0.0,
    bump_scale=22.0,
    z_grad_range=None,
    z_grad_top_srgb=None,
    top_sun_strength=0.0,
    specular_ior=0.5,
):
    """Create a vibrant, painterly stylized PBR material that self-bakes cleanly in Cycles."""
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

    # Crevice AO baked into BaseColor (cool ice-blue tint for snow & ice!)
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
    mr_r.inputs["To Min"].default_value = max(0.06, roughness - 0.04)
    mr_r.inputs["To Max"].default_value = min(0.95, roughness + 0.04)
    nt.links.new(tex.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular_ior

    if bump_strength > 0.0:
        btex = nt.nodes.new("ShaderNodeTexNoise")
        btex.inputs["Scale"].default_value = bump_scale
        btex.inputs["Detail"].default_value = 3.5
        nt.links.new(tc.outputs["Object"], btex.inputs["Vector"])
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump_strength
        bmp.inputs["Distance"].default_value = 0.010
        nt.links.new(btex.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def create_material_library():
    """Stylized Christmas Fountain Overlay PBR palette matching 03_ChristmasOverlayKit."""
    return {
        # Fresh Puffy Snow (#F0F6FC, blue-tinted crevice AO #B8D2EC, rough 0.72)
        "snow_puffy": make_stylized_mat(
            "Mat_FountainSnow",
            hex_srgb("#F0F6FC"),
            hex_srgb("#DCEBF8"),
            highlight_srgb=(1.00, 1.00, 1.00),
            ao_tint_srgb=hex_srgb("#A4C6EA"),
            roughness=0.72,
            noise_scale=4.2,
            noise_mix=0.13,
            ao_strength=0.46,
            ao_dist=0.45,
            bump_strength=0.032,
            bump_scale=18.0,
            top_sun_strength=0.45,
        ),
        # Evergreen Holly/Pine (#1F7A3E -> #124E27, rough 0.62)
        "pine_deep": make_stylized_mat(
            "Mat_FountainPineDeep",
            hex_srgb("#186432"),
            hex_srgb("#124E27"),
            highlight_srgb=hex_srgb("#288F4B"),
            ao_tint_srgb=hex_srgb("#092A15"),
            roughness=0.64,
            noise_scale=11.0,
            noise_mix=0.14,
            ao_strength=0.42,
            ao_dist=0.24,
            bump_strength=0.075,
            bump_scale=26.0,
            top_sun_strength=0.34,
        ),
        "pine_bright": make_stylized_mat(
            "Mat_FountainPineBright",
            hex_srgb("#1F7A3E"),
            hex_srgb("#155A2D"),
            highlight_srgb=hex_srgb("#37A85B"),
            ao_tint_srgb=hex_srgb("#0D3B1D"),
            roughness=0.60,
            noise_scale=11.0,
            noise_mix=0.14,
            ao_strength=0.36,
            ao_dist=0.22,
            bump_strength=0.065,
            bump_scale=24.0,
            top_sun_strength=0.38,
        ),
        "holly_leaf": make_stylized_mat(
            "Mat_FountainHollyLeaf",
            hex_srgb("#228B44"),
            hex_srgb("#14592A"),
            highlight_srgb=hex_srgb("#3BB85F"),
            ao_tint_srgb=hex_srgb("#0C3519"),
            roughness=0.36,
            noise_scale=16.0,
            noise_mix=0.10,
            ao_strength=0.28,
            ao_dist=0.14,
            top_sun_strength=0.32,
        ),
        # Festive Crimson Velvet Bows (#D92632 -> #9E141E, rough 0.36)
        "velvet_red": make_stylized_mat(
            "Mat_FountainVelvetRed",
            hex_srgb("#D92632"),
            hex_srgb("#9E141E"),
            highlight_srgb=hex_srgb("#F74D56"),
            ao_tint_srgb=hex_srgb("#5E0910"),
            roughness=0.36,
            noise_scale=14.0,
            noise_mix=0.10,
            ao_strength=0.34,
            ao_dist=0.20,
            bump_strength=0.025,
            bump_scale=30.0,
            top_sun_strength=0.26,
        ),
        # Glossy Red Holly Berries
        "berry_red": make_stylized_mat(
            "Mat_FountainBerryRed",
            hex_srgb("#E6222E"),
            hex_srgb("#A4121D"),
            highlight_srgb=hex_srgb("#FF545A"),
            ao_tint_srgb=hex_srgb("#600A10"),
            roughness=0.20,
            noise_scale=18.0,
            noise_mix=0.06,
            ao_strength=0.26,
            ao_dist=0.12,
            top_sun_strength=0.30,
        ),
        # Royal Warm Gold Star, Bells & Baubles (#FFCC38 -> #E09417, metallic 0.85, rough 0.20)
        "gold_royal": make_stylized_mat(
            "Mat_FountainGoldRoyal",
            hex_srgb("#FFCC38"),
            hex_srgb("#E09417"),
            highlight_srgb=hex_srgb("#FFF28C"),
            ao_tint_srgb=hex_srgb("#8C5508"),
            roughness=0.20,
            metallic=0.85,
            noise_scale=12.0,
            noise_mix=0.08,
            ao_strength=0.26,
            ao_dist=0.22,
            top_sun_strength=0.26,
        ),
        # Frosted Ice Icicles (#B6EEFF -> #78D6F5, rough 0.14, specular crisp)
        "ice_frosted": make_stylized_mat(
            "Mat_FountainIcicles",
            hex_srgb("#B6EEFF"),
            hex_srgb("#78D6F5"),
            highlight_srgb=hex_srgb("#F2FDFF"),
            ao_tint_srgb=hex_srgb("#4AB5E0"),
            roughness=0.14,
            noise_scale=14.0,
            noise_mix=0.14,
            ao_strength=0.30,
            ao_dist=0.18,
            bump_strength=0.030,
            bump_scale=28.0,
            top_sun_strength=0.35,
            specular_ior=0.72,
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

    def _add_subbm(self, sub, mat_key, matrix=None, smooth=True):
        """Merge a closed watertight BMesh into self.bm with verified outward normals."""
        if matrix is not None:
            bmesh.ops.transform(sub, matrix=matrix, verts=sub.verts[:])
        bmesh.ops.remove_doubles(sub, verts=sub.verts[:], dist=2e-4)
        bmesh.ops.dissolve_degenerate(sub, dist=2e-4, edges=sub.edges[:])
        ngons = [f for f in sub.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(sub, faces=ngons)
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        vol = sub.calc_volume(signed=True)
        if vol < -1e-9:
            bmesh.ops.reverse_faces(sub, faces=sub.faces[:])

        sub.verts.ensure_lookup_table()
        sub.faces.ensure_lookup_table()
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

    def add_lathe(self, profile_rz, segs=12, loc=(0, 0, 0), rot=(0, 0, 0), mat="gold_royal", smooth=True, r_mod_fn=None):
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

    def add_uv_sphere(self, radius, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), u_segs=8, v_segs=5, mat="gold_royal", smooth=True):
        sub = bmesh.new()
        bmesh.ops.create_uvsphere(sub, u_segments=u_segs, v_segments=v_segs, radius=radius)
        bmesh.ops.scale(sub, vec=scale, verts=sub.verts[:])
        mat4 = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, mat, mat4, smooth=smooth)

    def add_swept_ring(self, u_segs, profile_fn, mat="snow_puffy", smooth=True):
        """Build a closed toroidal/annular sculpted ring by evaluating a closed (r, z) loop at each angle phi."""
        sub = bmesh.new()
        rings = []
        for i in range(u_segs):
            phi = math.tau * i / u_segs
            cp, sp = math.cos(phi), math.sin(phi)
            prof = profile_fn(phi)
            ring = []
            for r, z in prof:
                ring.append(sub.verts.new((r * cp, r * sp, z)))
            rings.append(ring)

        n_p = len(rings[0])
        for i in range(u_segs):
            i2 = (i + 1) % u_segs
            r0, r1 = rings[i], rings[i2]
            for j in range(n_p):
                j2 = (j + 1) % n_p
                sub.faces.new([r0[j], r1[j], r1[j2], r0[j2]])

        self._add_subbm(sub, mat, None, smooth=smooth)

    def add_holly_cluster(self, loc, rot, scale=1.0):
        """Pair of glossy sculpted holly leaves + 3 plump glossy red berries (local -Y faces outward)."""
        base_m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()

        # 2 scalloped stylized holly leaves fanning outward
        for side in (-1.0, 1.0):
            sub = bmesh.new()
            bmesh.ops.create_uvsphere(sub, u_segments=5, v_segments=3, radius=0.058 * scale)
            for v in sub.verts:
                p = v.co
                ang = math.atan2(p.y, p.x)
                scallop = 1.0 + 0.16 * math.cos(3.0 * ang)
                v.co = Vector((
                    p.x * 1.54 * scallop,
                    p.y * 0.80 * scallop,
                    p.z * 0.30 + 0.012 * scale * (1.0 - min(1.0, abs(p.y) / (0.055 * scale + 1e-5))),
                ))
            lm = (
                base_m
                @ Matrix.Translation((side * 0.070 * scale, -0.008 * scale, 0.010 * scale))
                @ Euler((0.20, -side * 0.25, side * 0.56), "XYZ").to_matrix().to_4x4()
            )
            self._add_subbm(sub, "holly_leaf", lm, smooth=True)

        # 3 plump glossy red holly berries nestled in the center (overlapping leaves slightly!)
        berry_offsets = [
            (0.000, -0.024,  0.018),
            (-0.022, -0.018, -0.014),
            (0.022, -0.018, -0.014),
        ]
        for bx, by, bz in berry_offsets:
            sub_b = bmesh.new()
            bmesh.ops.create_uvsphere(sub_b, u_segments=5, v_segments=3, radius=0.027 * scale)
            bm_m = base_m @ Matrix.Translation((bx * scale, by * scale, bz * scale))
            self._add_subbm(sub_b, "berry_red", bm_m, smooth=True)

    def add_puffed_bow_loop(
        self,
        base_m,
        side=1.0,
        length=0.18,
        width=0.105,
        thick=0.044,
        tilt_y=0.018,
        lift_z=0.058,
        mat="velvet_red",
        segs_u=10,
        segs_v=6,
    ):
        """Watertight plump cartoon velvet ribbon loop pinched cleanly at the knot and puffing outward."""
        sub = bmesh.new()
        rings = []
        for i in range(segs_u):
            t = i / (segs_u - 1)
            ang = math.pi * t
            s = math.sin(ang)
            sep_z = -0.020 * math.cos(ang) * (1.0 - 0.5 * s)
            sep_y = 0.012 * math.cos(ang) * (1.0 - 0.5 * s)
            cx = side * length * (s ** 0.78)
            cz = lift_z * math.sin(math.tau * t) * 0.55 + lift_z * 0.55 * s + sep_z
            cy = -thick * 0.35 * s + tilt_y * (s ** 1.3) + sep_y

            puff = 0.28 + 0.72 * (s ** 0.65)
            rw = width * puff
            rt = thick * (0.45 + 0.55 * s)

            dt = 1e-3
            t2, t1 = min(1.0, t + dt), max(0.0, t - dt)
            a2, a1 = math.pi * t2, math.pi * t1
            s2, s1 = math.sin(a2), math.sin(a1)
            p2 = Vector((
                side * length * (s2 ** 0.78),
                -thick * 0.35 * s2 + tilt_y * (s2 ** 1.3) + 0.012 * math.cos(a2) * (1.0 - 0.5 * s2),
                lift_z * math.sin(math.tau * t2) * 0.55 + lift_z * 0.55 * s2 - 0.020 * math.cos(a2) * (1.0 - 0.5 * s2),
            ))
            p1 = Vector((
                side * length * (s1 ** 0.78),
                -thick * 0.35 * s1 + tilt_y * (s1 ** 1.3) + 0.012 * math.cos(a1) * (1.0 - 0.5 * s1),
                lift_z * math.sin(math.tau * t1) * 0.55 + lift_z * 0.55 * s1 - 0.020 * math.cos(a1) * (1.0 - 0.5 * s1),
            ))
            tang = (p2 - p1).normalized()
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
                pt = center + u_vec * (math.cos(ka) * rw * 0.5) + v_vec * (math.sin(ka) * rt * 0.5)
                ring.append(sub.verts.new(pt))
            rings.append(ring)

        for i in range(segs_u - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(segs_v):
                k2 = (k + 1) % segs_v
                sub.faces.new([r0[k], r0[k2], r1[k2], r1[k]])

        c0 = sub.verts.new((0.0, 0.012, -0.020))
        c1 = sub.verts.new((0.0, -0.012, 0.020))
        for k in range(segs_v):
            k2 = (k + 1) % segs_v
            sub.faces.new([rings[0][k2], rings[0][k], c0])
            sub.faces.new([rings[-1][k], rings[-1][k2], c1])

        self._add_subbm(sub, mat, base_m, smooth=True)

    def add_ribbon_tail(self, base_m, pts, widths, thick=0.022, mat="velvet_red"):
        """Watertight chunky ribbon tail with soft pillowy cross-section."""
        vpts = [Vector(p) for p in pts]
        n = len(vpts)
        sub = bmesh.new()
        rings = []
        segs = 6
        for i in range(n):
            if i == 0:
                t = (vpts[1] - vpts[0]).normalized()
            elif i == n - 1:
                t = (vpts[-1] - vpts[-2]).normalized()
            else:
                t = (vpts[i + 1] - vpts[i - 1]).normalized()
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
        c0 = sub.verts.new(vpts[0] - t0 * (thick * 0.30))
        c1 = sub.verts.new(vpts[-1] + t1 * (thick * 0.35))
        for k in range(segs):
            k2 = (k + 1) % segs
            sub.faces.new([rings[0][k2], rings[0][k], c0])
            sub.faces.new([rings[-1][k], rings[-1][k2], c1])

        self._add_subbm(sub, mat, base_m, smooth=True)

    def add_jingle_bell(self, base_m, loc, rot, scale=1.0):
        """Cute chunky golden holiday jingle bell with flared rim and clapper bead."""
        s = scale
        profile = [
            (0.000,  0.036 * s),
            (0.020 * s, 0.026 * s),
            (0.032 * s, -0.010 * s),
            (0.048 * s, -0.036 * s),
            (0.036 * s, -0.044 * s),
            (0.017 * s, -0.044 * s),
            (0.016 * s, -0.058 * s),
            (0.000, -0.062 * s),
        ]
        sub = bmesh.new()
        segs = 7
        rings = []
        for r, z in profile:
            if r <= 1e-5:
                rings.append([sub.verts.new((0.0, 0.0, z))])
            else:
                rings.append([
                    sub.verts.new((r * math.cos(math.tau * k / segs), r * math.sin(math.tau * k / segs), z))
                    for k in range(segs)
                ])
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

        m = base_m @ Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        self._add_subbm(sub, "gold_royal", m, smooth=True)

    def add_icicle(self, loc, length_m, root_r_m, segs=5, twist=0.22, rot_z=0.0):
        """Chunky stylized faceted frosted ice-blue icicle hanging downward along -Z."""
        # Profile goes top (embedded inside snow overhang) down to rounded crystalline tip
        profile = [
            (0.000,            0.030),
            (root_r_m * 0.96,  0.015),
            (root_r_m * 0.72, -length_m * 0.36),
            (root_r_m * 0.34, -length_m * 0.76),
            (0.000,           -length_m),
        ]
        sub = bmesh.new()
        rings = []
        for ri, (r, z) in enumerate(profile):
            if r <= 1e-5:
                rings.append([sub.verts.new((0.0, 0.0, z))])
            else:
                ring = []
                phase = rot_z + twist * (ri / max(1, len(profile) - 1))
                for k in range(segs):
                    ang = math.tau * k / segs + phase
                    # Subtle organic crystal asymmetry
                    rk = r * (1.0 + 0.08 * math.cos(2.0 * ang + ri))
                    ring.append(sub.verts.new((rk * math.cos(ang), rk * math.sin(ang), z)))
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

        # Crisp crystalline faceted shading catches icy specular highlights cleanly!
        self._add_subbm(sub, "ice_frosted", Matrix.Translation(loc), smooth=False)

    def add_3d_christmas_star(self, center_z, r_out_x, r_out_z, r_in, half_depth_y, bevel_edge=0.016):
        """Sculptural, chunky, faceted 3D 5-pointed royal golden Christmas star facing -Y/+Y."""
        sub = bmesh.new()
        n_pts = 5
        # Build 10 star perimeter points in XZ plane (starting with top apex at +Z!)
        # For a thicker, chunkier 3D star that reads boldly from every angle, we build
        # a front/back double-beveled star profile:
        #   Front peak (0, -half_depth_y, cz)
        #   Mid-front star ring (at 0.52 scale, Y = -half_depth_y * 0.56)
        #   Front edge rim (at 1.0 scale, Y = -edge_y)
        #   Back edge rim (at 1.0 scale, Y = +edge_y)
        #   Mid-back star ring (at 0.52 scale, Y = +half_depth_y * 0.56)
        #   Back peak (0, +half_depth_y, cz)
        edge_y = half_depth_y * 0.22  # Chunky solid rim thickness (~0.056 m) so star never looks paper-thin!

        rim_xz = []
        for k in range(2 * n_pts):
            ang = math.pi * 0.5 + k * (math.pi / n_pts)
            is_outer = (k % 2 == 0)
            if is_outer:
                # Top tip hits exact r_out_z; side tips hit r_out_x for bold ~3.1 stud width!
                rx = r_out_x
                rz = r_out_z
            else:
                rx = r_in
                rz = r_in
            x = rx * math.cos(ang)
            z = center_z + rz * math.sin(ang)
            rim_xz.append((x, z))

        v_front_apex = sub.verts.new((0.0, -half_depth_y, center_z))
        v_back_apex = sub.verts.new((0.0, half_depth_y, center_z))

        ring_front = []
        ring_back = []
        for x, z in rim_xz:
            ring_front.append(sub.verts.new((x, -edge_y, z)))
            ring_back.append(sub.verts.new((x, edge_y, z)))

        m = len(rim_xz)
        for k in range(m):
            k2 = (k + 1) % m
            # Front faceted star triangles
            sub.faces.new([v_front_apex, ring_front[k], ring_front[k2]])
            # Chunky perimeter band quads
            sub.faces.new([ring_front[k], ring_back[k], ring_back[k2], ring_front[k2]])
            # Back faceted star triangles
            sub.faces.new([v_back_apex, ring_back[k2], ring_back[k]])

        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        # Crisp 1-segment chamfer bevel on star edges catches gleaming warm gold highlights cleanly!
        bmesh.ops.bevel(
            sub,
            geom=sub.edges[:],
            offset=bevel_edge,
            segments=1,
            profile=0.55,
            affect="EDGES",
            clamp_overlap=True,
        )
        # Keep faceted crispness while bevels catch bright specular edges!
        self._add_subbm(sub, "gold_royal", None, smooth=True)

        # Add a raised decorative golden filigree central boss / medallion on both front & back
        for side_y in (-1.0, 1.0):
            boss = bmesh.new()
            bmesh.ops.create_uvsphere(boss, u_segments=8, v_segments=4, radius=r_in * 0.44)
            bmesh.ops.scale(boss, vec=(1.0, 0.45, 1.0), verts=boss.verts[:])
            bm_m = Matrix.Translation((0.0, side_y * (half_depth_y * 0.72), center_z))
            self._add_subbm(boss, "gold_royal", bm_m, smooth=True)

    def finalize(self, ground_to_zero=True):
        degen = [f for f in self.bm.faces if f.calc_area() < 1e-9]
        if degen:
            bmesh.ops.delete(self.bm, geom=degen, context="FACES")

        if ground_to_zero and self.bm.verts:
            min_z = min(v.co.z for v in self.bm.verts)
            if abs(min_z) > 1e-7:
                bmesh.ops.translate(self.bm, vec=(0.0, 0.0, -min_z), verts=self.bm.verts[:])

        # Enforce strict FarmerBen safety radius ceiling (<= 7.94 studs = 2.2232 m)
        max_r_m = 7.94 * STUD
        for v in self.bm.verts:
            r = math.hypot(v.co.x, v.co.y)
            if r > max_r_m:
                s = max_r_m / r
                v.co.x *= s
                v.co.y *= s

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
# GARLAND CURVE HELPER (Shared with fairy-light anchor export)
# =============================================================================
def garland_point_studs(phi):
    """Return (r_studs, z_studs, tube_r_studs) along the 8-swag lower basin garland."""
    sector = math.pi * 0.25  # 45 deg per swag
    u = (phi % sector) / sector  # 0 at peaks (0,45,90...), 0.5 at dips (22.5,67.5...)
    sag = 4.0 * u * (1.0 - u)  # 0..1 parabolic catenary
    z_s = 2.18 - 1.03 * (sag ** 0.85)  # peaks 2.18, dips 1.15 studs
    r_s = 7.55 - 0.04 * sag  # hugs 7.35 stone wall cleanly, projects to ~7.73..7.76 outer
    tube_r = (0.175 + 0.055 * sag) * (1.0 + 0.12 * math.cos(32.0 * phi))
    return r_s, z_s, tube_r


# =============================================================================
# MAIN BUILDER: SM_PlazaFountain_XmasOverlay
# =============================================================================
def build_fountain_xmas_overlay(mats):
    pb = PartBuilder("SM_PlazaFountain_XmasOverlay", mats)

    # -------------------------------------------------------------------------
    # 1. GROUNDED SOFT SNOW SKIRT (Z = 0.00..0.58 studs, r_out = 7.85..7.94 studs)
    #    Wraps softly around the base plinth (r = 7.80, Z = 0.00..0.55) with
    #    +0.015m+ outer clearance and exact ground_z = 0.0!
    # -------------------------------------------------------------------------
    def skirt_profile(phi):
        # 8 plush snow drift lobes peaking at 22.5, 67.5, ... deg (under swag bellies)
        lobe = 0.5 + 0.5 * math.cos(8.0 * (phi - math.pi / 8.0))
        asym = 0.020 * math.sin(3.0 * phi + 0.6)
        r_out_s = min(MAX_SAFE_RADIUS_STUDS - 0.015, 7.855 + 0.068 * lobe + asym)
        r_in_s = 7.42  # Tucked safely inside plinth outer edge (7.80) so zero gap
        # Keep drift peaks at ~0.59 studs (above 0.55 plinth top), dipping softly to 0.34 in valleys
        h_s = 0.34 + 0.25 * lobe + 0.015 * math.sin(5.0 * phi)
        return [
            (r_in_s * STUD,                    0.000),
            (r_out_s * STUD,                   0.000),
            (min(MAX_SAFE_RADIUS_STUDS - 0.005, r_out_s + 0.008) * STUD, (h_s * 0.36) * STUD),
            ((r_out_s - 0.055) * STUD,         (h_s * 0.78) * STUD),
            ((r_out_s - 0.165) * STUD,         (h_s * 1.00) * STUD),
            ((r_in_s + 0.140) * STUD,          (h_s * 0.92) * STUD),
            (r_in_s * STUD,                    (h_s * 0.55) * STUD),
        ]

    pb.add_swept_ring(u_segs=40, profile_fn=skirt_profile, mat="snow_puffy", smooth=True)

    # 8 chunky sculpted secondary snow drift cushions nestled on the outer drift shoulders
    # Raised cleanly above Z = 0.0 (bottom at Z = 0.11 studs) so zero coplanar Z=0 z-fighting,
    # while deeply seated into the snow skirt ring so both touch cleanly!
    for i in range(8):
        phi = math.radians(22.5 + 45.0 * i)
        puff_r_s = 7.70
        puff_z_s = 0.35
        rad_thick_s = 0.21  # Reaches out to 7.70 + 0.21 = 7.91 studs (strictly < 7.95!)
        tang_len_s = 0.72
        height_s = 0.24     # Spans Z = 0.11..0.59 studs
        sub_p = bmesh.new()
        bmesh.ops.create_uvsphere(sub_p, u_segments=6, v_segments=4, radius=1.0)
        for v in sub_p.verts:
            p = v.co
            wob = 1.0 + 0.08 * math.sin(p.x * 3.1 + i * 1.3) * math.cos(p.z * 2.5)
            v.co = Vector((
                p.x * tang_len_s * STUD * wob,
                p.y * rad_thick_s * STUD,
                p.z * height_s * STUD * wob,
            ))
        rot_z = phi + math.pi * 0.5
        loc = (puff_r_s * STUD * math.cos(phi), puff_r_s * STUD * math.sin(phi), puff_z_s * STUD)
        mat4 = Matrix.Translation(loc) @ Euler((0.0, 0.0, rot_z), "XYZ").to_matrix().to_4x4()
        pb._add_subbm(sub_p, "snow_puffy", mat4, smooth=True)

    # -------------------------------------------------------------------------
    # 2. LOWER BASIN RIM PUFFY SNOW CAP (Z = 2.20..2.88 studs, r = 6.66..7.90 studs)
    #    Hugs base coping rim (Z = 2.10..2.45, r_in = 6.65, r_out = 7.80) cleanly.
    # -------------------------------------------------------------------------
    def lower_rim_snow_profile(phi):
        billow = 0.055 * math.cos(8.0 * phi + 0.35) + 0.025 * math.sin(5.0 * phi - 0.6)
        top_z = 2.81 + billow
        lobe_drip = 0.5 + 0.5 * math.cos(8.0 * (phi - math.pi / 8.0))
        drip_z = 2.33 - 0.13 * lobe_drip - 0.02 * math.sin(16.0 * phi)
        r_out = min(MAX_SAFE_RADIUS_STUDS - 0.04, 7.865 + 0.03 * lobe_drip)
        r_in = 6.64
        return [
            (r_in * STUD,              2.46 * STUD),
            ((r_in + 0.14) * STUD,     (top_z - 0.08) * STUD),
            (7.24 * STUD,              (top_z + 0.01) * STUD),
            (7.70 * STUD,              (top_z - 0.03) * STUD),
            (r_out * STUD,             (0.5 * (top_z - 0.08 + drip_z)) * STUD),
            ((r_out - 0.045) * STUD,   drip_z * STUD),
            (7.72 * STUD,              2.39 * STUD),
            (6.74 * STUD,              2.39 * STUD),
        ]

    pb.add_swept_ring(u_segs=40, profile_fn=lower_rim_snow_profile, mat="snow_puffy", smooth=True)

    # -------------------------------------------------------------------------
    # 3. FESTIVE EVERGREEN PINE & HOLLY GARLAND + BERRIES + BAUBLES + 4 RED BOWS
    # -------------------------------------------------------------------------
    # 3A. Continuous 8-swag sculpted pine garland ring
    sub_gar = bmesh.new()
    u_segs_gar = 64
    v_segs_gar = 6
    gar_rings = []
    for i in range(u_segs_gar):
        phi = math.tau * i / u_segs_gar
        r_s, z_s, tr_s = garland_point_studs(phi)
        c_pt = Vector((r_s * STUD * math.cos(phi), r_s * STUD * math.sin(phi), z_s * STUD))

        # Local tangent along the wavy 3D catenary garland
        phi_p = phi + 0.01
        phi_m = phi - 0.01
        rp, zp, _ = garland_point_studs(phi_p)
        rm, zm, _ = garland_point_studs(phi_m)
        p_plus = Vector((rp * STUD * math.cos(phi_p), rp * STUD * math.sin(phi_p), zp * STUD))
        p_minus = Vector((rm * STUD * math.cos(phi_m), rm * STUD * math.sin(phi_m), zm * STUD))
        tang = (p_plus - p_minus).normalized()

        rad_out = Vector((math.cos(phi), math.sin(phi), 0.0))
        # Orthogonal cross-section frame (rad_vec points mostly radially outward, up_vec perpendicular)
        up_vec = tang.cross(rad_out).normalized()
        rad_vec = up_vec.cross(tang).normalized()

        ring = []
        for j in range(v_segs_gar):
            th = math.tau * j / v_segs_gar
            # Subtle spiraled pine bough ridge modulation
            ridge = 1.0 + 0.11 * math.cos(3.0 * th + 24.0 * phi)
            pt = c_pt + (rad_vec * math.cos(th) * 0.92 + up_vec * math.sin(th) * 1.08) * (tr_s * STUD * ridge)
            ring.append(sub_gar.verts.new(pt))
        gar_rings.append(ring)

    for i in range(u_segs_gar):
        i2 = (i + 1) % u_segs_gar
        r0, r1 = gar_rings[i], gar_rings[i2]
        for j in range(v_segs_gar):
            j2 = (j + 1) % v_segs_gar
            sub_gar.faces.new([r0[j], r1[j], r1[j2], r0[j2]])

    pb._add_subbm(sub_gar, "pine_deep", None, smooth=True)

    # 3B. 16 Lush Two-Tone Stylized Pine Bough Tufts along the 8 swags
    for swag_i in range(8):
        for local_u, layer in ((0.28, 0), (0.72, 1)):
            phi = math.radians(45.0 * (swag_i + local_u))
            r_s, z_s, _ = garland_point_studs(phi)
            loc = Vector(((r_s + 0.07) * STUD * math.cos(phi), (r_s + 0.07) * STUD * math.sin(phi), z_s * STUD))
            sub_t = bmesh.new()
            bmesh.ops.create_uvsphere(sub_t, u_segments=5, v_segments=3, radius=0.075)
            for v in sub_t.verts:
                p = v.co
                ang = math.atan2(p.z, p.x)
                sc = 1.0 + 0.15 * math.cos(3.0 * ang)
                v.co = Vector((p.x * 1.45 * sc, p.y * 0.72, p.z * 0.92 * sc))
            rot_z = phi + math.pi * 0.5
            tilt_y = 0.25 if layer == 0 else -0.25
            tm = Matrix.Translation(loc) @ Euler((0.12, tilt_y, rot_z), "XYZ").to_matrix().to_4x4()
            pb._add_subbm(sub_t, "pine_bright", tm, smooth=True)

    # 3C. Holly Clusters (Leaves + 3 Berries) & Mini Golden Baubles
    # - 4 Intercardinal peak clusters (45, 135, 225, 315 deg) + 4 hanging gold baubles
    for deg in (45.0, 135.0, 225.0, 315.0):
        phi = math.radians(deg)
        r_s, z_s, _ = garland_point_studs(phi)
        rot_z = phi + math.pi * 0.5
        loc_h = ((r_s + 0.14) * STUD * math.cos(phi), (r_s + 0.14) * STUD * math.sin(phi), z_s * STUD)
        pb.add_holly_cluster(loc_h, (0.0, 0.0, rot_z), scale=1.32)

        # Shiny golden bauble nestled right below the intercardinal holly cluster
        loc_b = ((r_s + 0.14) * STUD * math.cos(phi), (r_s + 0.14) * STUD * math.sin(phi), (z_s - 0.21) * STUD)
        pb.add_uv_sphere(radius=0.125 * STUD, loc=loc_b, u_segs=6, v_segs=3, mat="gold_royal")

    # - 8 Swag-belly holly clusters + 16 flanking golden ornament baubles
    for swag_i in range(8):
        phi_mid = math.radians(45.0 * swag_i + 22.5)
        r_s, z_s, _ = garland_point_studs(phi_mid)
        rot_z = phi_mid + math.pi * 0.5
        loc_h = ((r_s + 0.17) * STUD * math.cos(phi_mid), (r_s + 0.17) * STUD * math.sin(phi_mid), z_s * STUD)
        pb.add_holly_cluster(loc_h, (0.0, 0.0, rot_z), scale=1.18)

        # Flanking mini golden baubles on each side of the swag belly (leaving room for fairy lights at u=0.20, 0.80!)
        for delta_deg in (-7.2, 7.2):
            phi_b = math.radians(45.0 * swag_i + 22.5 + delta_deg)
            rb, zb, _ = garland_point_studs(phi_b)
            loc_b = ((rb + 0.16) * STUD * math.cos(phi_b), (rb + 0.16) * STUD * math.sin(phi_b), (zb - 0.02) * STUD)
            pb.add_uv_sphere(radius=0.108 * STUD, loc=loc_b, u_segs=6, v_segs=3, mat="gold_royal")

    # 3D. 4 Big Plump Stylized Red Velvet Christmas Bows + Twin Golden Jingle Bells
    #     Pinned at cardinal points (0, 90, 180, 270 deg), Z = 2.05 studs, strictly <= 7.94 studs radius!
    for deg in (0.0, 90.0, 180.0, 270.0):
        phi = math.radians(deg)
        rot_z = phi + math.pi * 0.5  # Local -Y points radially outward!
        bow_r_s = 7.68
        bow_z_s = 2.05
        bow_loc = Vector((bow_r_s * STUD * math.cos(phi), bow_r_s * STUD * math.sin(phi), bow_z_s * STUD))
        bow_m = Matrix.Translation(bow_loc) @ Euler((0.0, 0.0, rot_z), "XYZ").to_matrix().to_4x4()

        # Plump velvet center knot (max radial protrusion: 7.68 + 0.15 = 7.83 studs < 7.95!)
        sub_k = bmesh.new()
        bmesh.ops.create_uvsphere(sub_k, u_segments=7, v_segments=4, radius=0.170 * STUD)
        bmesh.ops.scale(sub_k, vec=(1.15, 0.82, 1.05), verts=sub_k.verts[:])
        pb._add_subbm(sub_k, "velvet_red", bow_m, smooth=True)

        # 2 big bold plump cartoon velvet loops curving gently along the basin arc (~25% bolder!)
        for side in (-1.0, 1.0):
            pb.add_puffed_bow_loop(
                bow_m,
                side=side,
                length=0.74 * STUD,
                width=0.44 * STUD,
                thick=0.160 * STUD,
                tilt_y=0.090 * STUD,  # Curves smoothly back around basin wall -> stays <= 7.91 studs!
                lift_z=0.22 * STUD,
                mat="velvet_red",
                segs_u=9,
                segs_v=6,
            )

        # 2 graceful flowing velvet ribbon tails draping down the lower wall
        for side in (-1.0, 1.0):
            t_pts = [
                (side * 0.07 * STUD, -0.02 * STUD, -0.05 * STUD),
                (side * 0.22 * STUD, -0.05 * STUD, -0.32 * STUD),
                (side * 0.34 * STUD, -0.02 * STUD, -0.64 * STUD),
                (side * 0.43 * STUD,  0.04 * STUD, -0.92 * STUD),
            ]
            t_widths = [0.18 * STUD, 0.24 * STUD, 0.27 * STUD, 0.25 * STUD]
            pb.add_ribbon_tail(bow_m, t_pts, t_widths, thick=0.062 * STUD, mat="velvet_red")

        # Twin Royal Golden Jingle Bells nestled right beneath the velvet knot
        for side in (-1.0, 1.0):
            pb.add_jingle_bell(
                bow_m,
                loc=(side * 0.135 * STUD, -0.065 * STUD, -0.205 * STUD),
                rot=(0.14, side * 0.36, 0.0),
                scale=1.32,
            )

    # -------------------------------------------------------------------------
    # 4. TIER 2 MID-BOWL SNOW TRIM & 24 FROSTED ICE-BLUE ICICLES
    #    Base Tier 2 rim: Z = 7.90, r_out = 3.40, 8 spouts at 0,45,...,315 (Z=7.75, r=3.45).
    #    Overlay: Z = 7.91..8.22 studs, r = 3.18..3.48 studs, notched cleanly at 8 spouts!
    # -------------------------------------------------------------------------
    def tier2_snow_profile(phi):
        # Smooth spout notch at 0, 45, 90, 135, 180, 225, 270, 315 deg
        spout_prox = (0.5 + 0.5 * math.cos(8.0 * phi)) ** 4
        bay_puff = 1.0 - spout_prox
        top_z = 8.08 + 0.15 * bay_puff + 0.02 * math.sin(3.0 * phi)
        r_out = 3.38 + 0.095 * bay_puff  # Pulls back slightly at spouts, puffs to 3.475 in bays
        r_in = 3.18
        # Outer overhang dips smoothly down to Z = 7.64 in bays (cradling icicles!),
        # and lifts cleanly up to Z = 7.92 above the spout lips (Z = 7.75)!
        # Strictly monotonic Z from top -> mid -> overhang so zero fold/z-fighting at notches!
        overhang_z = 7.92 - 0.28 * bay_puff
        mid_z = 0.5 * ((top_z - 0.04) + overhang_z)
        return [
            (r_in * STUD,               7.89 * STUD),
            ((r_in + 0.06) * STUD,      (top_z - 0.04) * STUD),
            (3.31 * STUD,               top_z * STUD),
            ((r_out - 0.02) * STUD,     (top_z - 0.04) * STUD),
            (r_out * STUD,              mid_z * STUD),
            ((r_out - 0.05) * STUD,     overhang_z * STUD),
            (3.30 * STUD,               (7.86 - 0.05 * bay_puff) * STUD),
            (3.21 * STUD,               7.87 * STUD),
        ]

    pb.add_swept_ring(u_segs=36, profile_fn=tier2_snow_profile, mat="snow_puffy", smooth=True)

    # 24 Chunky Stylized Frosted Ice-Blue Icicles (3 per bay between the 8 spouts!)
    # Offset from the 8 spout angles (0, 45, ...) at +13.5, +22.5, +31.5 deg per bay!
    for bay in range(8):
        base_deg = 45.0 * bay
        # Alternating subtle variety between even/odd bays for natural silhouette
        flank_a = 0.86 if (bay % 2 == 0) else 0.72
        flank_b = 0.70 if (bay % 2 == 0) else 0.88
        center_len = 1.18 if (bay % 2 == 0) else 1.08  # Hangs from 7.76 down to ~6.58..6.68 studs!
        specs = [
            (13.5, flank_a,    0.105, 3.34),
            (22.5, center_len, 0.132, 3.35),
            (31.5, flank_b,    0.102, 3.34),
        ]
        for off_deg, len_s, rad_s, r_pos_s in specs:
            phi = math.radians(base_deg + off_deg)
            # Root sits embedded at Z = 7.76 studs right inside the Tier 2 snow overhang!
            loc = (r_pos_s * STUD * math.cos(phi), r_pos_s * STUD * math.sin(phi), 7.76 * STUD)
            pb.add_icicle(
                loc=loc,
                length_m=len_s * STUD,
                root_r_m=rad_s * STUD,
                segs=5,
                twist=0.28,
                rot_z=phi + bay * 0.7,
            )

    # -------------------------------------------------------------------------
    # 5. TIER 3 UPPER HOLLY WREATH COLLAR + RADIANT GOLDEN CHRISTMAS STAR FINIAL
    #    Base Tier 3 rim: Z = 11.15, r = 1.65, 4 nozzles at 0, 90, 180, 270 deg.
    #    Base classical finial orb: Z = 11.15..12.25, max r = 0.62 studs.
    # -------------------------------------------------------------------------
    # 5A. Tier 3 Snow Collar (Z = 11.16..11.58 studs, r = 1.45..1.73 studs, notched at 4 nozzles!)
    def tier3_snow_profile(phi):
        nozzle_prox = (0.5 + 0.5 * math.cos(4.0 * phi)) ** 4
        bay_puff = 1.0 - nozzle_prox
        top_z = 11.40 + 0.18 * bay_puff
        r_out = 1.66 + 0.075 * bay_puff  # Clear at 4 nozzles, plush 1.735 in bays
        r_in = 1.45
        overhang_z = 11.20 - 0.16 * bay_puff
        mid_z = 0.5 * ((top_z - 0.05) + overhang_z)
        return [
            (r_in * STUD,               11.17 * STUD),
            ((r_in + 0.05) * STUD,      (top_z - 0.05) * STUD),
            (1.58 * STUD,               top_z * STUD),
            ((r_out - 0.02) * STUD,     (top_z - 0.05) * STUD),
            (r_out * STUD,              mid_z * STUD),
            ((r_out - 0.05) * STUD,     overhang_z * STUD),
            (1.58 * STUD,               11.13 * STUD),
            (1.48 * STUD,               11.14 * STUD),
        ]

    pb.add_swept_ring(u_segs=24, profile_fn=tier3_snow_profile, mat="snow_puffy", smooth=True)

    # 4 Festive Mini Holly Clusters + 4 Tiny Gold Baubles tucked into Tier 3 snow bays (45, 135, 225, 315)
    for deg in (45.0, 135.0, 225.0, 315.0):
        phi = math.radians(deg)
        rot_z = phi + math.pi * 0.5
        loc_h = (1.72 * STUD * math.cos(phi), 1.72 * STUD * math.sin(phi), 11.42 * STUD)
        pb.add_holly_cluster(loc_h, (-0.18, 0.0, rot_z), scale=0.92)
        loc_b = (1.68 * STUD * math.cos(phi), 1.68 * STUD * math.sin(phi), 11.56 * STUD)
        pb.add_uv_sphere(radius=0.088 * STUD, loc=loc_b, u_segs=5, v_segs=3, mat="gold_royal")

    # 8 Delicate Mini Frosted Icicles beneath Tier 3 overhang (2 per inter-nozzle bay)
    for bay in range(4):
        base_deg = 90.0 * bay
        for off_deg, len_s in ((32.0, 0.52), (58.0, 0.44)):
            phi = math.radians(base_deg + off_deg)
            loc = (1.63 * STUD * math.cos(phi), 1.63 * STUD * math.sin(phi), 11.16 * STUD)
            pb.add_icicle(
                loc=loc,
                length_m=len_s * STUD,
                root_r_m=0.075 * STUD,
                segs=4,
                twist=0.24,
                rot_z=phi,
            )

    # 5B. Holly-and-Snow Crown encasing the Classical Finial (Z = 12.00..12.76 studs)
    # Lush evergreen mini wreath ring hugging finial cap (r <= 0.62 -> ring r_maj = 0.66, r_tube = 0.22)
    def crown_wreath_profile(phi):
        w = 1.0 + 0.14 * math.cos(8.0 * phi)
        r_c, z_c = 0.64, 12.24
        rx, rz = 0.23 * w, 0.21 * w
        pts = []
        for k in range(6):
            th = math.tau * k / 6
            pts.append(((r_c + rx * math.cos(th)) * STUD, (z_c + rz * math.sin(th)) * STUD))
        return pts

    pb.add_swept_ring(u_segs=16, profile_fn=crown_wreath_profile, mat="pine_deep", smooth=True)

    # Snow frost pillow cap draping gently atop the crown wreath
    def crown_snow_profile(phi):
        w = 0.035 * math.cos(4.0 * phi)
        r_c, z_c = 0.64, 12.40 + w
        rx, rz = 0.22, 0.115
        pts = []
        for k in range(6):
            th = math.tau * k / 6
            pts.append(((r_c + rx * math.cos(th)) * STUD, (z_c + rz * math.sin(th)) * STUD))
        return pts

    pb.add_swept_ring(u_segs=16, profile_fn=crown_snow_profile, mat="snow_puffy", smooth=True)

    # 4 Holly + Berry accents framing the crown base around the golden star
    for deg in (45.0, 135.0, 225.0, 315.0):
        phi = math.radians(deg)
        rot_z = phi + math.pi * 0.5
        loc_h = (0.85 * STUD * math.cos(phi), 0.85 * STUD * math.sin(phi), 12.28 * STUD)
        pb.add_holly_cluster(loc_h, (-0.15, 0.0, rot_z), scale=0.84)

    # Royal Warm Gold Fluted Pedestal Socket Cup + Stem uniting crown to the 5-pointed Star
    cup_profile = [
        (0.000,       12.16 * STUD),
        (0.56 * STUD, 12.18 * STUD),
        (0.50 * STUD, 12.34 * STUD),
        (0.34 * STUD, 12.50 * STUD),
        (0.42 * STUD, 12.64 * STUD),
        (0.32 * STUD, 12.76 * STUD),
        (0.22 * STUD, 12.82 * STUD),
        (0.19 * STUD, 13.45 * STUD),  # Sturdy golden stem plugging cleanly into star center!
        (0.000,       13.52 * STUD),
    ]
    pb.add_lathe(cup_profile, segs=12, mat="gold_royal", smooth=True)

    # 5C. RADIANT OVERSIZED 3D 5-POINTED GOLDEN CHRISTMAS STAR (Z = 12.55..15.55 studs)
    #     Center at Z = 13.98 studs, top tip hits exact Z = 15.55 studs (4.354 m)!
    #     Horizontal span ~3.10 studs wide, 3D sculpted depth ~0.92 studs!
    star_center_z_studs = 13.98
    pb.add_3d_christmas_star(
        center_z=star_center_z_studs * STUD,
        r_out_x=1.62 * STUD,       # 2 * 1.62 * cos(18 deg) = 3.08 studs wide!
        r_out_z=1.57 * STUD,       # Top tip at 13.98 + 1.57 = 15.55 studs (4.354 m)!
        r_in=0.68 * STUD,          # Chunky storybook golden star proportions!
        half_depth_y=0.46 * STUD,  # Full 3D depth = 0.92 studs (~0.258 m)!
        bevel_edge=0.015,
    )

    ob = pb.finalize(ground_to_zero=True)
    return ob, star_center_z_studs


# =============================================================================
# COMPUTE ANCHOR HINTS FOR ROBLOX INTEGRATOR (16 Fairy Lights + Star Center)
# =============================================================================
def compute_anchor_hints(star_center_z_studs):
    """Exact coordinates (in studs, relative to fountain pivot) for fairy lights & star glow."""
    fairy_lights = []
    for swag_i in range(8):
        for local_u in (0.20, 0.80):
            deg = 45.0 * (swag_i + local_u)
            phi = math.radians(deg)
            r_s, z_s, tr_s = garland_point_studs(phi)
            # Sit right on the outer front face of the evergreen garland at r ~ 7.75 studs!
            r_anchor = 7.75
            # Note: Blender (X, Y, Z) -> Roblox (X_r, Y_r, Z_r) = (X, Z, -Y)
            bx = r_anchor * math.cos(phi)
            by = r_anchor * math.sin(phi)
            bz = z_s
            fairy_lights.append({
                "index": len(fairy_lights) + 1,
                "angle_deg": round(deg, 2),
                "radius_studs": r_anchor,
                "height_studs": round(bz, 3),
                "blender_studs_xyz": [round(bx, 3), round(by, 3), round(bz, 3)],
                "roblox_studs_xyz": [round(bx, 3), round(bz, 3), round(-by, 3)],
            })

    return {
        "star_center_height_studs": round(star_center_z_studs, 3),
        "star_center_roblox_studs_xyz": [0.0, round(star_center_z_studs, 3), 0.0],
        "star_top_tip_height_studs": 15.55,
        "garland_fairy_lights_count": len(fairy_lights),
        "garland_fairy_lights": fairy_lights,
    }


# =============================================================================
# PIPELINE: UV Pack -> Bake Maps -> Single Baked Mat -> QA -> Export
# =============================================================================
def assign_baked_material(ob, bake_res):
    """Replace multi-slot procedural materials with 1 clean baked PBR material."""
    name = ob.name.removeprefix("SM_")
    mat = bpy.data.materials.new(f"M_{name}")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    maps = bake_res["maps"]
    tex_dir = os.path.join(ASSET_DIR, "textures")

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


def max_xy_radius_studs(ob):
    return max(math.hypot(v.co.x, v.co.y) for v in ob.data.vertices) / STUD


def run_asset_pipeline(ob, res=1024, margin_px=8, samples=32):
    tex_dir = os.path.join(ASSET_DIR, "textures")
    exp_dir = os.path.join(ASSET_DIR, "export")
    os.makedirs(tex_dir, exist_ok=True)
    os.makedirs(exp_dir, exist_ok=True)

    # 1. UV Pack (1024px, margin 8px)
    uv_res = uv_pack.run(objects=[ob.name], method="smart", angle=66.0, res=res, margin_px=margin_px, shape="AABB")

    # 2. Bake Maps (OPTIX GPU, 32 samples, CPU fallback)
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
    tris = count_tris(ob)
    max_r_s = round(max_xy_radius_studs(ob), 3)

    return {
        "name": ob.name,
        "tris": tris,
        "max_outer_radius_studs": max_r_s,
        "max_outer_radius_m": round(max_r_s * STUD, 4),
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
# STUDIO CYCLES PREVIEW RENDERER
# =============================================================================
def setup_cycles_preview(sc, width=1280, height=1120, samples=32):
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
    bg.inputs["Color"].default_value = srgb_to_linear((0.52, 0.66, 0.82))
    bg.inputs["Strength"].default_value = 0.85


def add_studio_lights():
    lights = []
    ld1 = bpy.data.lights.new("KeySun", type="SUN")
    ld1.energy = 3.4
    ld1.color = (1.0, 0.96, 0.88)
    ld1.angle = math.radians(4.5)
    lo1 = bpy.data.objects.new("KeySun", ld1)
    lo1.rotation_euler = (math.radians(44), math.radians(14), math.radians(-32))
    bpy.context.collection.objects.link(lo1)
    lights.append(lo1)

    ld2 = bpy.data.lights.new("FillArea", type="AREA")
    ld2.energy = 340.0
    ld2.size = 9.0
    ld2.color = (0.82, 0.92, 1.0)
    lo2 = bpy.data.objects.new("FillArea", ld2)
    lo2.location = (8.0, -8.0, 6.0)
    lo2.rotation_euler = (math.radians(58), 0, math.radians(45))
    bpy.context.collection.objects.link(lo2)
    lights.append(lo2)

    ld3 = bpy.data.lights.new("RimArea", type="AREA")
    ld3.energy = 260.0
    ld3.size = 8.0
    ld3.color = (1.0, 0.94, 0.84)
    lo3 = bpy.data.objects.new("RimArea", ld3)
    lo3.location = (-6.0, 8.5, 7.0)
    lo3.rotation_euler = (math.radians(54), 0, math.radians(148))
    bpy.context.collection.objects.link(lo3)
    lights.append(lo3)
    return lights


def render_view(obs, out_path, az_deg=-24.0, el_deg=18.0, pad=1.14, width=1280, height=1120):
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
    radius = max(size.length * 0.5, 1.0)

    # Cool winter slate floor so white snow & red/gold accents pop crisply
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, cap_tris=True, segments=48, radius=max(16.0, radius * 5.0))
    me = bpy.data.meshes.new("_PreviewGround")
    bm.to_mesh(me)
    bm.free()
    gmat = bpy.data.materials.new("_PreviewGroundMat")
    gbsdf = next(n for n in gmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    gbsdf.inputs["Base Color"].default_value = srgb_to_linear((0.36, 0.48, 0.60))
    gbsdf.inputs["Roughness"].default_value = 0.84
    me.materials.append(gmat)
    g_ob = bpy.data.objects.new("_PreviewGround", me)
    g_ob.location = (center.x, center.y, -0.002)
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

    for obj in lights + [cam_ob, g_ob]:
        bpy.data.objects.remove(obj, do_unlink=True)


def render_combined_if_base_exists(overlay_ob):
    """If export/SM_PlazaFountain_Base.glb already exists, import it temporarily and render combined preview."""
    base_glb = os.path.join(ASSET_DIR, "export", "SM_PlazaFountain_Base.glb")
    if not os.path.exists(base_glb) or os.path.getsize(base_glb) == 0:
        return None

    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=base_glb)
    imported = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in before]
    mesh_imported = [o for o in imported if o.type == "MESH"]
    if not mesh_imported:
        return None

    bpy.context.view_layer.update()
    brain_comb = os.path.join(BRAIN_DIR, "review_combined.png")
    asset_comb = os.path.join(ASSET_DIR, "review_combined.png")
    render_view([overlay_ob] + mesh_imported, brain_comb, az_deg=-22.0, el_deg=17.0, pad=1.10, width=1280, height=1120)
    shutil.copy2(brain_comb, asset_comb)

    for obj in imported:
        bpy.data.objects.remove(obj, do_unlink=True)
    return [brain_comb, asset_comb]


# =============================================================================
# CLI ENTRYPOINT
# =============================================================================
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--res", type=int, default=1024)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--skip-previews", action="store_true")
    args = p.parse_args(argv)

    os.makedirs(ASSET_DIR, exist_ok=True)
    os.makedirs(BRAIN_DIR, exist_ok=True)
    clear_scene()
    mats = create_material_library()

    ob, star_cz_studs = build_fountain_xmas_overlay(mats)
    report = run_asset_pipeline(ob, res=args.res, margin_px=8, samples=args.samples)
    report["anchors"] = compute_anchor_hints(star_cz_studs)

    # Save clean .blend file with baked PBR material at world origin
    blend_path = os.path.join(ASSET_DIR, "SM_PlazaFountain_XmasOverlay.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    report["blend"] = blend_path

    if not args.skip_previews:
        brain_prev = os.path.join(BRAIN_DIR, "review_xmas_overlay.png")
        asset_prev = os.path.join(ASSET_DIR, "review_xmas_overlay.png")
        render_view([ob], brain_prev, az_deg=-22.0, el_deg=18.0, pad=1.12, width=1280, height=1120)
        shutil.copy2(brain_prev, asset_prev)
        report["previews"] = [brain_prev, asset_prev]

        comb = render_combined_if_base_exists(ob)
        if comb:
            report["combined_previews"] = comb

    rep_path = os.path.join(ASSET_DIR, "build_xmas_overlay_report.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("=== SM_PlazaFountain_XmasOverlay BUILD REPORT ===")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
