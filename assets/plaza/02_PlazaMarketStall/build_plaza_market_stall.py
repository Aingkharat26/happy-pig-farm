"""Build, UV-pack, Cycles-bake, QA-check, export, and render SM_PlazaMarketStall.

Target Roblox dimensions:
  Width (X):  9.0 studs (2.52 m)
  Depth (Y):  4.2 studs (1.18 m)   [strictly <= 4.4 studs = 1.232 m]
  Height (Z): 9.2 studs (2.58 m)
  Front: -Y in Blender (= -Z in Roblox), Base at Z = 0.0.
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

SKILLS_ROOT = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\blender-skills-main\skills"
sys.path.insert(0, os.path.join(SKILLS_ROOT, "blender-retopology-uv", "scripts"))
sys.path.insert(0, os.path.join(SKILLS_ROOT, "blender-texture-baking", "scripts"))
sys.path.insert(0, os.path.join(SKILLS_ROOT, "blender-asset-qa", "scripts"))
sys.path.insert(0, os.path.join(SKILLS_ROOT, "blender-export-pipelines", "scripts"))

import bake_maps  # noqa: E402
import export_asset  # noqa: E402
import qa_check  # noqa: E402
import uv_pack  # noqa: E402

KIT_DIR = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\PlazaAssets\02_PlazaMarketStall"
BRAIN_DIR = r"C:\Users\mketc\.gemini\antigravity\brain\f115dbca-6aa9-4628-8a9b-935ba66c6091"
TEX_DIR = os.path.join(KIT_DIR, "textures")
EXPORT_DIR = os.path.join(KIT_DIR, "export")
BLEND_PATH = os.path.join(KIT_DIR, "02_PlazaMarketStall.blend")
GLB_PATH = os.path.join(EXPORT_DIR, "SM_PlazaMarketStall.glb")

STUDS_TO_M = 0.28


def srgb_to_lin(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_col(h):
    h = h.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    return (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b), 1.0)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0


def make_stylized_mat(name, base_hex, dark_hex=None, rough=0.65, metal=0.0,
                      noise_scale=10.0, noise_stretch=(1.0, 1.0, 1.0),
                      bump_strength=0.04, mix_amt=0.18):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    c1 = hex_col(base_hex)
    if dark_hex is None:
        c2 = (c1[0] * 0.84, c1[1] * 0.84, c1[2] * 0.84, 1.0)
    else:
        c2 = hex_col(dark_hex)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = noise_stretch
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["Factor"].default_value = mix_amt
    mix.inputs["A"].default_value = c1
    mix.inputs["B"].default_value = c2

    # Modulate factor by noise
    math_mul = nt.nodes.new("ShaderNodeMath")
    math_mul.operation = "MULTIPLY"
    math_mul.inputs[1].default_value = mix_amt * 2.2
    nt.links.new(noise.outputs["Fac"], math_mul.inputs[0])
    nt.links.new(math_mul.outputs["Value"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    if bump_strength > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def create_materials():
    return {
        # Match 07_ProcessingFactory & 02_EntranceGate warm cute cartoon palette
        "wood_main": make_stylized_mat(
            "Mat_WoodMain", "#D49B63", "#B57B44", rough=0.66,
            noise_scale=14.0, noise_stretch=(1.0, 1.0, 5.0), bump_strength=0.05, mix_amt=0.22
        ),
        "wood_plank": make_stylized_mat(
            "Mat_WoodPlank", "#C2864E", "#9E6735", rough=0.70,
            noise_scale=16.0, noise_stretch=(1.0, 1.0, 6.0), bump_strength=0.06, mix_amt=0.24
        ),
        "wood_light": make_stylized_mat(
            "Mat_WoodLight", "#E2B27C", "#C7925B", rough=0.62,
            noise_scale=12.0, noise_stretch=(5.0, 1.0, 1.0), bump_strength=0.04, mix_amt=0.18
        ),
        "wood_dark": make_stylized_mat(
            "Mat_WoodDark", "#724E3B", "#593B2B", rough=0.68,
            noise_scale=14.0, noise_stretch=(4.0, 1.0, 1.0), bump_strength=0.04, mix_amt=0.18
        ),
        "stone_base": make_stylized_mat(
            "Mat_StoneBase", "#D8D3CA", "#B7B1A7", rough=0.80,
            noise_scale=18.0, bump_strength=0.07, mix_amt=0.20
        ),
        "awning_pink": make_stylized_mat(
            "Mat_AwningPink", "#EB93B2", "#D8779A", rough=0.78,
            noise_scale=28.0, bump_strength=0.03, mix_amt=0.14
        ),
        "awning_white": make_stylized_mat(
            "Mat_AwningWhite", "#F7F3EC", "#E8E1D5", rough=0.78,
            noise_scale=28.0, bump_strength=0.03, mix_amt=0.12
        ),
        "gold": make_stylized_mat(
            "Mat_Gold", "#EAC04A", "#C89828", rough=0.28, metal=0.85,
            noise_scale=20.0, bump_strength=0.015, mix_amt=0.12
        ),
        "bronze": make_stylized_mat(
            "Mat_Bronze", "#523D32", "#3B2B23", rough=0.45, metal=0.70,
            noise_scale=22.0, bump_strength=0.02, mix_amt=0.14
        ),
        "lantern_glow": make_stylized_mat(
            "Mat_LanternGlow", "#FFF1B5", "#FFE082", rough=0.22, metal=0.0,
            noise_scale=10.0, bump_strength=0.0, mix_amt=0.10
        ),
        "wicker": make_stylized_mat(
            "Mat_Wicker", "#D9AC6C", "#B68648", rough=0.80,
            noise_scale=36.0, noise_stretch=(3.0, 3.0, 1.0), bump_strength=0.08, mix_amt=0.25
        ),
        "terracotta": make_stylized_mat(
            "Mat_Terracotta", "#CF6D4B", "#AD5234", rough=0.76,
            noise_scale=18.0, bump_strength=0.05, mix_amt=0.18
        ),
        "soil": make_stylized_mat(
            "Mat_Soil", "#5C402D", "#422C1E", rough=0.92,
            noise_scale=32.0, bump_strength=0.08, mix_amt=0.22
        ),
        "leaf_green": make_stylized_mat(
            "Mat_LeafGreen", "#5EB047", "#448B32", rough=0.68,
            noise_scale=16.0, bump_strength=0.04, mix_amt=0.22
        ),
        "apple_red": make_stylized_mat(
            "Mat_AppleRed", "#DF3A3A", "#B72628", rough=0.32,
            noise_scale=12.0, bump_strength=0.015, mix_amt=0.16
        ),
        "corn_yellow": make_stylized_mat(
            "Mat_CornYellow", "#F4CA3E", "#D9A822", rough=0.48,
            noise_scale=28.0, bump_strength=0.05, mix_amt=0.18
        ),
        "carrot_orange": make_stylized_mat(
            "Mat_CarrotOrange", "#EE7F2D", "#CC5F18", rough=0.52,
            noise_scale=18.0, bump_strength=0.03, mix_amt=0.16
        ),
        "flower_pink": make_stylized_mat(
            "Mat_FlowerPink", "#F598B8", "#E0759A", rough=0.65,
            noise_scale=16.0, bump_strength=0.02, mix_amt=0.14
        ),
        "flower_yellow": make_stylized_mat(
            "Mat_FlowerYellow", "#FAD859", "#E5B732", rough=0.62,
            noise_scale=16.0, bump_strength=0.02, mix_amt=0.14
        ),
        "jar_ceramic": make_stylized_mat(
            "Mat_JarCeramic", "#F5EFE6", "#DDD4C6", rough=0.28,
            noise_scale=12.0, bump_strength=0.01, mix_amt=0.10
        ),
    }


class MeshBuilder:
    """Builds clean manifold, beveled, zero-ngon sub-parts into one mesh with material indices."""

    def __init__(self, mats):
        self.mat_names = list(mats.keys())
        self.mat_index = {k: i for i, k in enumerate(self.mat_names)}
        self.mats = mats
        self.bm = bmesh.new()

    def _add_sub(self, sub_bm, mat_key, smooth=False):
        # Ensure clean manifold, outward normals, and zero ngons per sub-part
        bmesh.ops.remove_doubles(sub_bm, verts=sub_bm.verts[:], dist=1e-5)
        bmesh.ops.recalc_face_normals(sub_bm, faces=sub_bm.faces[:])
        ngons = [f for f in sub_bm.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(sub_bm, faces=ngons)
        # Verify signed volume > 0 for closed sub-part
        sub_bm.verts.ensure_lookup_table()
        if sub_bm.verts:
            ref = sub_bm.verts[0].co.copy()
            t_bm = sub_bm.copy()
            bmesh.ops.triangulate(t_bm, faces=t_bm.faces[:])
            vol = 0.0
            for f in t_bm.faces:
                a, b, c = (v.co - ref for v in f.verts)
                vol += a.dot(b.cross(c)) / 6.0
            t_bm.free()
            if vol < 0:
                bmesh.ops.reverse_faces(sub_bm, faces=sub_bm.faces[:])

        mi = self.mat_index[mat_key]
        vmap = {}
        for v in sub_bm.verts:
            nv = self.bm.verts.new(v.co)
            vmap[v.index] = nv
        for f in sub_bm.faces:
            try:
                nf = self.bm.faces.new([vmap[v.index] for v in f.verts])
                nf.material_index = mi
                nf.smooth = smooth
            except ValueError:
                pass
        sub_bm.free()

    def add_box(self, center, size, mat_key, bevel=0.012, rot=(0.0, 0.0, 0.0), smooth=False):
        sub = bmesh.new()
        sx, sy, sz = size
        bmesh.ops.create_cube(sub, size=1.0)
        bmesh.ops.scale(sub, vec=(sx, sy, sz), verts=sub.verts[:])
        if bevel > 0.0:
            max_b = min(sx, sy, sz) * 0.35
            bw = min(bevel, max_b)
            if bw > 1e-4:
                bmesh.ops.bevel(
                    sub,
                    geom=list(sub.edges),
                    offset=bw,
                    offset_type="OFFSET",
                    segments=1,
                    profile=0.5,
                    affect="EDGES",
                    clamp_overlap=True,
                )
        mat_tf = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(sub, matrix=mat_tf, verts=sub.verts[:])
        self._add_sub(sub, mat_key, smooth=smooth)

    def add_cylinder(self, center, r1, r2, height, mat_key, segs=12, rot=(0.0, 0.0, 0.0),
                     bevel=0.0, smooth=True):
        sub = bmesh.new()
        bmesh.ops.create_cone(
            sub,
            cap_ends=True,
            cap_tris=True,  # strictly triangles on caps -> zero ngons!
            segments=segs,
            radius1=r1,
            radius2=r2,
            depth=height,
        )
        if bevel > 0.0:
            # Bevel rim edges only (edges connecting cap to side)
            rim_edges = [
                e for e in sub.edges
                if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4
                and abs(e.verts[0].co.z) > height * 0.4
            ]
            bw = min(bevel, min(r1, r2, height) * 0.25)
            if rim_edges and bw > 1e-4:
                bmesh.ops.bevel(
                    sub,
                    geom=rim_edges,
                    offset=bw,
                    offset_type="OFFSET",
                    segments=1,
                    profile=0.5,
                    affect="EDGES",
                    clamp_overlap=True,
                )
        mat_tf = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(sub, matrix=mat_tf, verts=sub.verts[:])
        self._add_sub(sub, mat_key, smooth=smooth)

    def add_sphere(self, center, radius, mat_key, scale=(1.0, 1.0, 1.0),
                   u_segs=10, v_segs=7, rot=(0.0, 0.0, 0.0), smooth=True):
        sub = bmesh.new()
        bmesh.ops.create_uvsphere(sub, u_segments=u_segs, v_segments=v_segs, radius=radius)
        bmesh.ops.scale(sub, vec=scale, verts=sub.verts[:])
        mat_tf = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(sub, matrix=mat_tf, verts=sub.verts[:])
        self._add_sub(sub, mat_key, smooth=smooth)

    def add_prism_extrude(self, profile_yz, x0, x1, mat_key, bevel=0.0, smooth=False):
        """Create a closed manifold solid by extruding a 2D (y, z) polygon along X from x0 to x1."""
        sub = bmesh.new()
        n = len(profile_yz)
        v_left = [sub.verts.new((x0, y, z)) for (y, z) in profile_yz]
        v_right = [sub.verts.new((x1, y, z)) for (y, z) in profile_yz]
        # Side quads
        for i in range(n):
            j = (i + 1) % n
            sub.faces.new((v_left[i], v_left[j], v_right[j], v_right[i]))
        # End caps (will be triangulated in _add_sub to avoid ngons)
        sub.faces.new(list(reversed(v_left)))
        sub.faces.new(v_right)
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        if bevel > 0.0:
            bmesh.ops.bevel(
                sub,
                geom=list(sub.edges),
                offset=bevel,
                offset_type="OFFSET",
                segments=1,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )
        self._add_sub(sub, mat_key, smooth=smooth)

    def add_scallop_tab(self, x_center, width, y_center, thickness, z_top, drop, mat_key):
        """Chunky rounded hanging scalloped valance tab facing -Y."""
        sub = bmesh.new()
        hw = width * 0.5
        ht = thickness * 0.5
        # Rounded bottom U-shape in XZ plane, extruded along Y
        pts_xz = [
            (-hw, z_top),
            (-hw, z_top - drop * 0.45),
        ]
        arc_steps = 6
        r_arc = hw
        z_arc_c = z_top - drop * 0.45
        arc_drop = drop * 0.55
        for k in range(1, arc_steps):
            ang = math.pi * (1.0 - k / arc_steps)
            px = math.cos(ang) * r_arc
            pz = z_arc_c - math.sin(ang) * arc_drop
            pts_xz.append((px, pz))
        pts_xz.append((hw, z_top - drop * 0.45))
        pts_xz.append((hw, z_top))

        v_front = [sub.verts.new((x_center + x, y_center - ht, z)) for (x, z) in pts_xz]
        v_back = [sub.verts.new((x_center + x, y_center + ht, z)) for (x, z) in pts_xz]
        n = len(pts_xz)
        for i in range(n):
            j = (i + 1) % n
            sub.faces.new((v_front[i], v_front[j], v_back[j], v_back[i]))
        sub.faces.new(v_front)
        sub.faces.new(list(reversed(v_back)))
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        bmesh.ops.bevel(
            sub,
            geom=list(sub.edges),
            offset=0.006,
            offset_type="OFFSET",
            segments=1,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
        self._add_sub(sub, mat_key, smooth=False)

    def add_side_scallop_tab(self, x_center, thickness, y_center, width, z_top, drop, mat_key):
        """Chunky rounded hanging scalloped valance tab along left/right side edges (facing ±X)."""
        sub = bmesh.new()
        hw = width * 0.5
        ht = thickness * 0.5
        pts_yz = [
            (-hw, z_top),
            (-hw, z_top - drop * 0.45),
        ]
        arc_steps = 5
        z_arc_c = z_top - drop * 0.45
        arc_drop = drop * 0.55
        for k in range(1, arc_steps):
            ang = math.pi * (1.0 - k / arc_steps)
            py = math.cos(ang) * hw
            pz = z_arc_c - math.sin(ang) * arc_drop
            pts_yz.append((py, pz))
        pts_yz.append((hw, z_top - drop * 0.45))
        pts_yz.append((hw, z_top))

        v_a = [sub.verts.new((x_center - ht, y_center + y, z)) for (y, z) in pts_yz]
        v_b = [sub.verts.new((x_center + ht, y_center + y, z)) for (y, z) in pts_yz]
        n = len(pts_yz)
        for i in range(n):
            j = (i + 1) % n
            sub.faces.new((v_a[i], v_a[j], v_b[j], v_b[i]))
        sub.faces.new(v_a)
        sub.faces.new(list(reversed(v_b)))
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        bmesh.ops.bevel(
            sub,
            geom=list(sub.edges),
            offset=0.005,
            offset_type="OFFSET",
            segments=1,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
        self._add_sub(sub, mat_key, smooth=False)

    def finalize(self, name="SM_PlazaMarketStall"):
        # Never merge vertices across distinct sub-parts (would create non-manifold edges)
        ngons = [f for f in self.bm.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(self.bm, faces=ngons)

        # Ground Z to exact 0.0 and center X/Y symmetrically
        xs = [v.co.x for v in self.bm.verts]
        ys = [v.co.y for v in self.bm.verts]
        zs = [v.co.z for v in self.bm.verts]
        min_z = min(zs)
        cx = 0.5 * (min(xs) + max(xs))
        cy = 0.5 * (min(ys) + max(ys))
        bmesh.ops.translate(self.bm, vec=(-cx, -cy, -min_z), verts=self.bm.verts[:])

        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()

        for k in self.mat_names:
            me.materials.append(self.mats[k])

        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        ob.location = (0.0, 0.0, 0.0)
        ob.rotation_euler = (0.0, 0.0, 0.0)
        ob.scale = (1.0, 1.0, 1.0)
        return ob


def add_sakura_flower(mb, cx, cy, cz, petal_mat, rot=(0.0, 0.0, 0.0), scale=1.0):
    """Cute 5-petal stylized flower matching 01_FenceKit & 02_EntranceGate."""
    r_mat = Euler(rot, "XYZ").to_matrix()
    center = Vector((cx, cy, cz))
    # Yellow center dome
    mb.add_sphere(center, 0.022 * scale, "flower_yellow", scale=(1.0, 1.0, 0.7), u_segs=8, v_segs=5)
    for k in range(5):
        ang = k * (2.0 * math.pi / 5.0)
        local_p = Vector((math.cos(ang) * 0.032 * scale, math.sin(ang) * 0.032 * scale, -0.004 * scale))
        wp = center + r_mat @ local_p
        mb.add_sphere(wp, 0.021 * scale, petal_mat, scale=(1.15, 0.9, 0.55),
                      u_segs=8, v_segs=5, rot=(rot[0], rot[1], rot[2] + ang))


def build_stall_geometry(mats):
    mb = MeshBuilder(mats)

    # =========================================================================
    # COORDINATE LAYOUT (Meters, 1 stud = 0.28 m)
    # Target: Width = 2.52 m (9.0 studs), Depth <= 1.18 m (4.21 studs), Height = 2.58 m (9.2 studs)
    # Front (customer side) = -Y ; Rear (open NPC side) = +Y
    # =========================================================================
    post_x = 1.00          # Front & rear timber post X positions (inner clearance = 1.88 m = 6.71 studs!)
    front_post_y = -0.22   # Front timber posts (integrated into counter corners)
    rear_post_y = 0.42     # Rear timber posts (leaves open standing bay behind counter!)
    counter_h = 0.86       # Countertop surface Z = 0.86 m (~3.07 studs, ideal Roblox waist height)
    front_eave_z = 2.00    # Front awning eave base Z (scallops drop to ~1.86 m = 6.64 studs headroom!)
    rear_eave_z = 2.14     # Rear awning eave Z (~7.64 studs headroom on NPC side!)
    ridge_y = 0.08
    ridge_z = 2.33

    # -------------------------------------------------------------------------
    # 1. STONE FOOTINGS & TIMBER CORNER POSTS (Grounded cleanly at Z = 0.0)
    # -------------------------------------------------------------------------
    for sx in (-1, 1):
        px = sx * post_x
        # Front post stone plinth (Z=0.0..0.11) + wood collar + tall timber post (ends inside capital)
        mb.add_box((px, front_post_y, 0.055), (0.19, 0.19, 0.11), "stone_base", bevel=0.016)
        mb.add_box((px, front_post_y, 0.125), (0.16, 0.16, 0.05), "wood_dark", bevel=0.008)
        mb.add_box((px, front_post_y, 1.07), (0.125, 0.125, 1.91), "wood_main", bevel=0.014)
        mb.add_box((px, front_post_y, 2.02), (0.155, 0.155, 0.06), "wood_light", bevel=0.010)

        # Rear post stone plinth (Z=0.0..0.11) + wood collar + tall timber post (ends inside capital)
        mb.add_box((px, rear_post_y, 0.055), (0.19, 0.19, 0.11), "stone_base", bevel=0.016)
        mb.add_box((px, rear_post_y, 0.125), (0.16, 0.16, 0.05), "wood_dark", bevel=0.008)
        mb.add_box((px, rear_post_y, 1.11), (0.125, 0.125, 1.99), "wood_main", bevel=0.014)
        mb.add_box((px, rear_post_y, 2.10), (0.155, 0.155, 0.06), "wood_light", bevel=0.010)

        # Side upper roof tie beam connecting front & rear post (high up -> clear walk-in on sides!)
        mb.add_box((px, 0.10, 2.04), (0.095, 0.72, 0.095), "wood_main", bevel=0.010,
                   rot=(math.radians(7.0), 0.0, 0.0))

        # Cute diagonal knee braces under the upper frame (facing inward along X)
        mb.add_box((px - sx * 0.17, front_post_y, 1.88), (0.30, 0.075, 0.075), "wood_light",
                   bevel=0.008, rot=(0.0, sx * math.radians(40.0), 0.0))
        mb.add_box((px - sx * 0.17, rear_post_y, 1.95), (0.30, 0.075, 0.075), "wood_light",
                   bevel=0.008, rot=(0.0, sx * math.radians(40.0), 0.0))
        # Side upper knee brace from rear post forward
        mb.add_box((px, rear_post_y - 0.13, 1.94), (0.075, 0.24, 0.075), "wood_light",
                   bevel=0.008, rot=(math.radians(-42.0), 0.0, 0.0))

    # Horizontal header beams connecting Left <-> Right posts (front and rear)
    mb.add_box((0.0, front_post_y, 2.01), (2.18, 0.105, 0.105), "wood_main", bevel=0.012)
    mb.add_box((0.0, rear_post_y, 2.09), (2.18, 0.105, 0.105), "wood_main", bevel=0.012)
    # Center roof ridge beam + decorative end caps (proud of awning ends -> zero coplanar overlap!)
    mb.add_box((0.0, ridge_y, ridge_z - 0.04), (2.44, 0.10, 0.10), "wood_dark", bevel=0.012)
    for sx in (-1, 1):
        mb.add_sphere((sx * 1.225, ridge_y, ridge_z - 0.04), 0.048, "gold", u_segs=10, v_segs=7)
    # 3 roof rafters supporting the canopy cleanly FROM UNDERNEATH (never poking through fabric!)
    for rx in (-0.86, 0.0, 0.86):
        mb.add_box((rx, -0.18, 2.095), (0.068, 0.56, 0.052), "wood_plank", bevel=0.006,
                   rot=(math.radians(28.0), 0.0, 0.0))
        mb.add_box((rx, 0.25, 2.150), (0.058, 0.42, 0.052), "wood_plank", bevel=0.006,
                   rot=(math.radians(-23.0), 0.0, 0.0))

    # -------------------------------------------------------------------------
    # 2. FRONT WOODEN MARKET COUNTER (Warm oak planks, framed trim & corbels)
    #    Depth: Y = -0.39 m (front countertop edge) to Y = +0.02 m (rear edge)
    #    Leaves Y = +0.02 to +0.55 m completely open for NPC standing!
    # -------------------------------------------------------------------------
    # Stone plinth bar under front counter (slightly offset from Z=0.0 to avoid coplanar overlap with post plinths)
    mb.add_box((0.0, -0.21, 0.052), (1.92, 0.25, 0.092), "stone_base", bevel=0.014)
    # Solid inner counter core (slightly recessed so vertical planks stand proud, no z-fighting!)
    mb.add_box((0.0, -0.20, 0.45), (1.90, 0.24, 0.74), "wood_dark", bevel=0.008)

    # Vertical wooden planks across front face (9 planks, slightly staggered relief)
    n_planks = 9
    plank_span = 1.84
    plank_w = plank_span / n_planks - 0.010
    for i in range(n_planks):
        px = -plank_span * 0.5 + (i + 0.5) * (plank_span / n_planks)
        mat_p = "wood_plank" if i % 2 == 0 else "wood_main"
        mb.add_box((px, -0.325, 0.45), (plank_w, 0.042, 0.70), mat_p, bevel=0.008)
        # Rear inner counter slats (so the rear NPC side looks neatly finished too!)
        mb.add_box((px, -0.075, 0.45), (plank_w, 0.032, 0.68), "wood_plank", bevel=0.006)

    # Chunky horizontal bottom & top trim rails on front of counter
    mb.add_box((0.0, -0.34, 0.125), (1.92, 0.065, 0.085), "wood_light", bevel=0.010)
    mb.add_box((0.0, -0.34, 0.775), (1.92, 0.065, 0.075), "wood_light", bevel=0.010)
    # Decorative gold nails on front counter rail ends
    for sx in (-1, 1):
        for nz in (0.125, 0.775):
            mb.add_sphere((sx * 0.86, -0.372, nz), 0.015, "gold", u_segs=8, v_segs=6)

    # Side counter end panels (tucked between front post and counter depth only — rear stays OPEN!)
    for sx in (-1, 1):
        mb.add_box((sx * 0.97, -0.19, 0.45), (0.06, 0.24, 0.72), "wood_plank", bevel=0.008)

    # Thick beveled countertop slab (customer-friendly overhang to Y = -0.41 m, rear to Y = +0.02 m)
    mb.add_box((0.0, -0.195, counter_h - 0.032), (2.24, 0.43, 0.068), "wood_light", bevel=0.014)
    # Subtle inner shelf on NPC side (Z = 0.46 m, narrow so NPC legs never hit it)
    mb.add_box((0.0, -0.045, 0.46), (1.84, 0.10, 0.036), "wood_light", bevel=0.006)

    # 4 cute curved/angled wooden corbel brackets supporting front countertop overhang (offset cleanly below top rail)
    for bx in (-0.72, -0.25, 0.25, 0.72):
        mb.add_box((bx, -0.358, 0.778), (0.058, 0.088, 0.106), "wood_main", bevel=0.009)

    # -------------------------------------------------------------------------
    # 3. SCALLOPED PINK-AND-WHITE STRIPED FABRIC CANOPY / AWNING
    #    9 alternating stripes (P-W-P-W-P-W-P-W-P) matching 07_ProcessingFactory!
    #    Total Y span: Y = -0.585 m (front scallop) to Y = +0.56 m (rear eave) => 1.145 m (~4.09 studs!)
    # -------------------------------------------------------------------------
    n_stripes = 9
    awning_w = 2.40
    stripe_w = awning_w / n_stripes

    # 2D (y, z) roof canopy profile with gentle soft canvas curve
    # Slightly thicker (0.055 m) chunky stylized fabric panels
    y_front = -0.56
    z_front = 1.98
    y_mid_f = -0.24
    z_mid_f = 2.20
    y_top = ridge_y
    z_top = ridge_z + 0.03
    y_mid_b = 0.32
    z_mid_b = 2.24
    y_back = 0.54
    z_back = 2.10
    thk = 0.052

    stripe_profile = [
        (y_front, z_front),
        (y_mid_f, z_mid_f),
        (y_top, z_top),
        (y_mid_b, z_mid_b),
        (y_back, z_back),
        (y_back, z_back - thk),
        (y_mid_b, z_mid_b - thk),
        (y_top, z_top - thk),
        (y_mid_f, z_mid_f - thk),
        (y_front, z_front - thk),
    ]

    for i in range(n_stripes):
        x0 = -awning_w * 0.5 + i * stripe_w + 0.001
        x1 = x0 + stripe_w - 0.002
        xc = 0.5 * (x0 + x1)
        mat_s = "awning_pink" if i % 2 == 0 else "awning_white"

        # Slightly puff odd/even or keep clean bevel seam between stripes so no coplanar z-fighting!
        mb.add_prism_extrude(stripe_profile, x0, x1, mat_s, bevel=0.008, smooth=False)

        # Front hanging scalloped valance tab (overlapping front roof edge cleanly)
        mb.add_scallop_tab(
            x_center=xc,
            width=stripe_w - 0.006,
            y_center=y_front - 0.005,
            thickness=0.044,
            z_top=z_front - 0.005,
            drop=0.145,
            mat_key=mat_s,
        )

        # Cute shorter rear valance trim tab so rear view looks crisp & charming too
        mb.add_scallop_tab(
            x_center=xc,
            width=stripe_w - 0.006,
            y_center=y_back + 0.002,
            thickness=0.038,
            z_top=z_back - 0.006,
            drop=0.085,
            mat_key=mat_s,
        )

    # Clean side gable fascia trim boards tucked neatly beneath the left & right awning eaves
    for sx in (-1, 1):
        gx = sx * (awning_w * 0.5 - 0.045)
        mb.add_box((gx, -0.24, 2.10), (0.048, 0.68, 0.058), "wood_light", bevel=0.008,
                   rot=(math.radians(28.5), 0.0, 0.0))
        mb.add_box((gx, 0.30, 2.17), (0.044, 0.48, 0.054), "wood_light", bevel=0.008,
                   rot=(math.radians(-25.0), 0.0, 0.0))

    # -------------------------------------------------------------------------
    # 4. DECORATIVE WOODEN SIGNBOARD HEADER (Above front awning, matching 07_ProcessingFactory)
    #    Top reaches Z = 2.57 m (~9.18 studs)
    # -------------------------------------------------------------------------
    sign_y = -0.26
    sign_z = 2.345
    sign_w = 1.16
    sign_h = 0.29

    # 2 sturdy vertical timber supports connecting roof rafters up into signboard
    for sx in (-1, 1):
        mb.add_box((sx * 0.42, sign_y + 0.04, 2.21), (0.075, 0.075, 0.24), "wood_main", bevel=0.009)

    # Outer beveled honey-oak signboard frame
    mb.add_box((0.0, sign_y, sign_z), (sign_w, 0.072, sign_h), "wood_light", bevel=0.015)
    # Recessed dark chocolate wood face (slightly proud on front -Y so crisp depth & no z-fighting)
    mb.add_box((0.0, sign_y - 0.026, sign_z), (sign_w - 0.11, 0.034, sign_h - 0.095), "wood_dark", bevel=0.008)
    # Finished rear wooden plaque back
    mb.add_box((0.0, sign_y + 0.026, sign_z), (sign_w - 0.11, 0.026, sign_h - 0.095), "wood_plank", bevel=0.006)
    # Cute decorative arched crest cap & tiny gold finial at top center (Z max ~2.57 m)
    mb.add_box((0.0, sign_y, sign_z + sign_h * 0.5 + 0.015), (0.50, 0.082, 0.048), "wood_main", bevel=0.012)
    mb.add_sphere((0.0, sign_y, sign_z + sign_h * 0.5 + 0.050), 0.032, "gold", u_segs=10, v_segs=7)
    # 4 shiny gold corner rivet studs on signboard front
    for sx in (-1, 1):
        for sz in (-1, 1):
            mb.add_sphere(
                (sx * (sign_w * 0.5 - 0.048), sign_y - 0.036, sign_z + sz * (sign_h * 0.5 - 0.042)),
                0.017, "gold", u_segs=8, v_segs=6
            )

    # -------------------------------------------------------------------------
    # 5. HANGING WARM LANTERN (Front-right post, bronze bracket + glowing glass + gold finial)
    #    Positioned cleanly inside X <= 1.24 m, Y >= -0.52 m, Z >= 1.54 m
    # -------------------------------------------------------------------------
    lan_x = 1.13
    lan_y = -0.37
    # Bronze wall mount collar + horizontal arm + angled brace touching front-right post
    mb.add_box((post_x + 0.045, front_post_y - 0.03, 1.88), (0.07, 0.09, 0.12), "bronze", bevel=0.008)
    mb.add_box((1.07, -0.30, 1.88), (0.18, 0.045, 0.045), "bronze", bevel=0.006,
               rot=(0.0, 0.0, math.radians(-45.0)))
    mb.add_box((1.05, -0.28, 1.80), (0.16, 0.035, 0.035), "bronze", bevel=0.005,
               rot=(math.radians(32.0), math.radians(-32.0), math.radians(-45.0)))
    # Connecting hanging rod/ring (solidly intersecting arm & lantern finial -> zero floating!)
    mb.add_cylinder((lan_x, lan_y, 1.835), 0.013, 0.013, 0.11, "gold", segs=8)
    # Lantern top finial + pitched bronze roof cap
    mb.add_sphere((lan_x, lan_y, 1.785), 0.024, "gold", u_segs=8, v_segs=6)
    mb.add_cylinder((lan_x, lan_y, 1.735), 0.108, 0.030, 0.075, "bronze", segs=6, bevel=0.004, smooth=False)
    # Glowing warm glass lantern body
    mb.add_cylinder((lan_x, lan_y, 1.635), 0.068, 0.082, 0.145, "lantern_glow", segs=6, smooth=False)
    # 4 slim bronze corner ribs around glass + gold bottom rim & finial
    for k in range(6):
        ang = k * math.pi / 3.0
        rx = lan_x + math.cos(ang) * 0.076
        ry = lan_y + math.sin(ang) * 0.076
        mb.add_cylinder((rx, ry, 1.635), 0.009, 0.011, 0.155, "bronze", segs=6)
    mb.add_cylinder((lan_x, lan_y, 1.555), 0.062, 0.084, 0.032, "gold", segs=6, smooth=False)
    mb.add_sphere((lan_x, lan_y, 1.535), 0.020, "bronze", u_segs=8, v_segs=6)

    # -------------------------------------------------------------------------
    # 6. CUTE COUNTERTOP PROPS (Leaving center open for NPC interaction!)
    # -------------------------------------------------------------------------
    # 6A. Left Counter: Woven Wicker Fruit Basket with Red Apples & Golden Corn
    bx, by, bz = -0.68, -0.21, counter_h
    # Tapered woven basket + thick rolled rim (overlapping counter by 0.006 m -> no floating)
    mb.add_cylinder((bx, by, bz + 0.065), 0.145, 0.185, 0.14, "wicker", segs=12, bevel=0.006, smooth=False)
    mb.add_cylinder((bx, by, bz + 0.135), 0.195, 0.195, 0.034, "wood_light", segs=12, bevel=0.007, smooth=False)
    # Basket dark filler bed inside
    mb.add_cylinder((bx, by, bz + 0.105), 0.155, 0.165, 0.05, "wood_dark", segs=10, smooth=False)
    # Plump glossy red apples piled snugly inside basket
    apple_offsets = [
        (-0.065, -0.045, 0.145, 0.052),
        (0.055, -0.055, 0.145, 0.054),
        (-0.055, 0.055, 0.148, 0.050),
        (0.060, 0.050, 0.145, 0.052),
        (0.002, 0.005, 0.175, 0.056),
    ]
    for ax, ay, az, ar in apple_offsets:
        mb.add_sphere((bx + ax, by + ay, bz + az), ar, "apple_red", scale=(1.0, 1.0, 0.90), u_segs=10, v_segs=7)
        mb.add_cylinder((bx + ax, by + ay, bz + az + ar * 0.92), 0.006, 0.005, 0.028, "wood_dark", segs=6)
    # Cute green leaf tucked on top apple
    mb.add_sphere((bx + 0.028, by + 0.005, bz + 0.228), 0.028, "leaf_green",
                  scale=(1.4, 0.7, 0.35), u_segs=8, v_segs=5, rot=(0.2, -0.35, 0.4))

    # 6B. Right Counter: Cute Wooden Display Tray with Carrots & Ceramic Honey Jar
    tx, ty, tz = 0.62, -0.22, counter_h
    mb.add_box((tx, ty, tz + 0.022), (0.320, 0.210, 0.052), "wood_plank", bevel=0.007)
    mb.add_box((tx, ty - 0.108, tz + 0.052), (0.356, 0.032, 0.058), "wood_main", bevel=0.006)
    mb.add_box((tx, ty + 0.108, tz + 0.052), (0.356, 0.032, 0.058), "wood_main", bevel=0.006)
    mb.add_box((tx - 0.158, ty, tz + 0.054), (0.030, 0.194, 0.056), "wood_main", bevel=0.006)
    mb.add_box((tx + 0.158, ty, tz + 0.054), (0.030, 0.194, 0.056), "wood_main", bevel=0.006)

    # 3 plump stylized carrots / golden corn cobs resting snugly in the wooden tray
    for k, dy in enumerate((-0.048, 0.0, 0.048)):
        mat_v = "carrot_orange" if k != 1 else "corn_yellow"
        mb.add_cylinder((tx - 0.015, ty + dy, tz + 0.072), 0.032, 0.018, 0.19, mat_v,
                        segs=10, rot=(0.0, math.radians(86.0), math.radians(-8.0 + k * 6.0)), smooth=True)
        # Leafy green tuft on thick end
        mb.add_sphere((tx - 0.115, ty + dy, tz + 0.078), 0.028, "leaf_green",
                      scale=(1.2, 0.85, 0.85), u_segs=8, v_segs=5)

    # Cute round ceramic honey/jam jar with pink cloth lid next to tray
    jx, jy, jz = 0.90, -0.22, counter_h
    mb.add_cylinder((jx, jy, jz + 0.068), 0.058, 0.050, 0.145, "jar_ceramic", segs=12, bevel=0.008, smooth=True)
    mb.add_cylinder((jx, jy, jz + 0.145), 0.056, 0.052, 0.035, "awning_pink", segs=12, bevel=0.006, smooth=True)
    mb.add_cylinder((jx, jy, jz + 0.128), 0.057, 0.057, 0.016, "gold", segs=12, smooth=False)

    # -------------------------------------------------------------------------
    # 7. FRONT GROUND PROPS (Grounded at Z = 0.0, tucked tightly within Y >= -0.56 m!)
    # -------------------------------------------------------------------------
    # 7A. Front-Left Produce Crate (grounded at Z=0.0, cleanly intersecting front bottom counter rail at Y=-0.3725)
    crx, cry = -0.66, -0.460
    cr_w, cr_d, cr_h = 0.44, 0.20, 0.28
    # Crate base (raised 8mm off ground & inset from corner posts -> zero coplanar overlap!) + inner filler
    mb.add_box((crx, cry, 0.038), (cr_w - 0.028, cr_d - 0.028, 0.06), "wood_dark", bevel=0.007)
    mb.add_box((crx, cry, 0.145), (cr_w - 0.056, cr_d - 0.056, 0.21), "wood_plank", bevel=0.006)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.add_box((crx + sx * (cr_w * 0.5 - 0.025), cry + sy * (cr_d * 0.5 - 0.025), cr_h * 0.5),
                       (0.05, 0.05, cr_h), "wood_light", bevel=0.007)
    for sz in (0.085, 0.205):
        mb.add_box((crx, cry - cr_d * 0.5 + 0.006, sz), (cr_w + 0.012, 0.026, 0.082), "wood_main", bevel=0.007)
        mb.add_box((crx, cry + cr_d * 0.5 - 0.006, sz), (cr_w + 0.012, 0.026, 0.082), "wood_main", bevel=0.007)
    # Pile of golden corn & red apples peeking out of the front crate
    crate_fruits = [
        (-0.13, -0.02, 0.265, "apple_red", 0.055),
        (-0.04, 0.01, 0.275, "corn_yellow", 0.058),
        (0.05, -0.02, 0.270, "apple_red", 0.056),
        (0.13, 0.01, 0.265, "carrot_orange", 0.054),
        (-0.08, 0.02, 0.305, "apple_red", 0.050),
        (0.03, 0.02, 0.308, "corn_yellow", 0.052),
    ]
    for fx, fy, fz, fmat, fr in crate_fruits:
        mb.add_sphere((crx + fx, cry + fy, fz), fr, fmat, scale=(1.05, 0.95, 0.92), u_segs=9, v_segs=6)
    # Tiny green leaves accenting crate produce
    mb.add_sphere((crx - 0.02, cry - 0.04, 0.315), 0.030, "leaf_green",
                  scale=(1.3, 0.8, 0.45), u_segs=8, v_segs=5, rot=(0.3, 0.2, 0.5))

    # 7B. Front-Right Terracotta Flower Pot with Lush Foliage & Pink/Yellow Blossoms
    px, py = 0.72, -0.445
    # Low stone stepping pad (grounded at Z = 0.0, connecting cleanly into counter stone plinth)
    mb.add_box((px, py + 0.05, 0.026), (0.28, 0.30, 0.052), "stone_base", bevel=0.010)
    # Chunky tapered terracotta pot resting snugly on stone pad (zero coplanar Z caps!)
    mb.add_cylinder((px, py, 0.161), 0.105, 0.145, 0.230, "terracotta", segs=12, bevel=0.007, smooth=True)
    mb.add_cylinder((px, py, 0.272), 0.158, 0.162, 0.056, "terracotta", segs=12, bevel=0.008, smooth=True)
    mb.add_cylinder((px, py, 0.276), 0.132, 0.132, 0.032, "soil", segs=10, smooth=False)
    # Lush rounded green bush puffs (matching 01_FenceKit!, varied rotations for organic look & zero coplanar facets)
    bush_puffs = [
        (0.0, 0.0, 0.355, 0.115, (0.05, 0.02, 0.10)),
        (-0.075, -0.02, 0.342, 0.085, (0.12, -0.18, 0.55)),
        (0.075, -0.015, 0.342, 0.085, (-0.15, 0.22, 1.15)),
        (0.0, 0.055, 0.350, 0.082, (0.20, 0.11, 1.75)),
        (0.0, -0.055, 0.335, 0.078, (-0.18, -0.14, 2.35)),
    ]
    for bx_o, by_o, bz_o, br, brot in bush_puffs:
        mb.add_sphere((px + bx_o, py + by_o, bz_o), br, "leaf_green",
                      scale=(1.05, 1.0, 0.88), u_segs=9, v_segs=6, rot=brot)
    # 4 cute stylized 5-petal flowers embedded snugly onto the bush puffs
    add_sakura_flower(mb, px - 0.072, py - 0.068, 0.408, "flower_pink", rot=(0.62, -0.34, 0.25), scale=1.05)
    add_sakura_flower(mb, px + 0.070, py - 0.064, 0.414, "flower_yellow", rot=(0.50, 0.38, -0.32), scale=0.98)
    add_sakura_flower(mb, px + 0.006, py - 0.012, 0.454, "flower_pink", rot=(0.20, 0.08, 0.45), scale=1.10)
    add_sakura_flower(mb, px + 0.012, py + 0.074, 0.415, "flower_pink", rot=(-0.48, 0.14, 0.18), scale=0.92)

    return mb.finalize("SM_PlazaMarketStall")


def assign_baked_material(ob, baked_maps):
    mat = bpy.data.materials.new("M_PlazaMarketStall")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def load_tex(path, is_data):
        abs_p = bpy.path.abspath(path)
        img = bpy.data.images.load(abs_p, check_existing=True)
        img.colorspace_settings.name = "Non-Color" if is_data else "sRGB"
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = img
        return node

    if "basecolor" in baked_maps:
        t_bc = load_tex(baked_maps["basecolor"], is_data=False)
        nt.links.new(t_bc.outputs["Color"], bsdf.inputs["Base Color"])
    if "roughness" in baked_maps:
        t_r = load_tex(baked_maps["roughness"], is_data=True)
        nt.links.new(t_r.outputs["Color"], bsdf.inputs["Roughness"])
    if "metallic" in baked_maps:
        t_m = load_tex(baked_maps["metallic"], is_data=True)
        nt.links.new(t_m.outputs["Color"], bsdf.inputs["Metallic"])
    if "normal" in baked_maps:
        t_n = load_tex(baked_maps["normal"], is_data=True)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 1.0
        nt.links.new(t_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    ob.data.materials.clear()
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.material_index = 0


def render_previews(ob, out_front, out_rear, out_kit_copy):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    # Try GPU, fallback to CPU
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

    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 1280
    sc.render.resolution_y = 900
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass

    # Soft studio sky background matching FarmAssets previews
    world = bpy.data.worlds.new("PreviewWorld")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.36, 0.42, 0.49, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    # Soft ground disc for subtle contact shadow (removed after rendering)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=4.5, depth=0.02, location=(0.0, 0.0, -0.0105))
    ground = bpy.context.active_object
    g_mat = bpy.data.materials.new("PreviewGround")
    g_mat.use_nodes = True
    g_bsdf = g_mat.node_tree.nodes.get("Principled BSDF")
    g_bsdf.inputs["Base Color"].default_value = (0.48, 0.52, 0.56, 1.0)
    g_bsdf.inputs["Roughness"].default_value = 0.85
    ground.data.materials.append(g_mat)

    # 3-point warm daylight lighting
    lights = []
    for lname, ltype, loc, rot_deg, energy, col, size in [
        ("KeySun", "SUN", (4.0, -5.0, 6.0), (48, 12, 32), 2.8, (1.0, 0.96, 0.88), 0.1),
        ("FillArea", "AREA", (-4.5, -3.5, 3.2), (62, 0, -52), 160.0, (0.85, 0.92, 1.0), 3.0),
        ("RimArea", "AREA", (2.5, 4.5, 3.8), (58, 0, 150), 200.0, (1.0, 0.94, 0.85), 2.5),
    ]:
        ld = bpy.data.lights.new(lname, type=ltype)
        ld.energy = energy
        ld.color = col
        if ltype == "AREA":
            ld.size = size
        lo = bpy.data.objects.new(lname, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        lights.append(lo)

    cam_d = bpy.data.cameras.new("PreviewCam")
    cam_d.lens = 48.0
    cam = bpy.data.objects.new("PreviewCam", cam_d)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    def aim_and_render(cam_loc, target, out_path):
        cam.location = Vector(cam_loc)
        direction = Vector(target) - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = out_path
        bpy.ops.render.render(write_still=True)

    # View 1: Front 3/4 view (customer-facing -Y side, full silhouette framed with margin)
    aim_and_render((3.15, -5.05, 2.15), (0.0, -0.05, 1.24), out_front)
    # Copy front preview into kit folder too
    import shutil
    shutil.copy2(out_front, out_kit_copy)
    # View 2: Rear NPC-side 3/4 view (+Y side showing open interior standing space, full silhouette framed)
    aim_and_render((-3.05, 4.95, 2.15), (0.0, 0.0, 1.24), out_rear)

    # Cleanup temporary preview objects so .blend stays pure asset only
    for tmp in [ground, cam] + lights:
        bpy.data.objects.remove(tmp, do_unlink=True)


def main():
    os.makedirs(KIT_DIR, exist_ok=True)
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(EXPORT_DIR, exist_ok=True)
    os.makedirs(BRAIN_DIR, exist_ok=True)

    reset_scene()
    mats = create_materials()
    ob = build_stall_geometry(mats)

    dims = ob.dimensions
    print(f"[BUILD] {ob.name} dims (m): {dims.x:.3f} W x {dims.y:.3f} D x {dims.z:.3f} H")
    print(f"[BUILD] {ob.name} dims (studs): {dims.x/STUDS_TO_M:.2f} W x {dims.y/STUDS_TO_M:.2f} D x {dims.z/STUDS_TO_M:.2f} H")

    # Fast pre-bake geometry QA gate (catches z-fighting/floating in 1s before baking!)
    pre_qa = qa_check.run(objects=[ob.name], profile="roblox", uv=False)
    if not pre_qa["pass"]:
        print("[PRE_QA] FAILED:", json.dumps(pre_qa["errors"]))
        sys.exit(2)
    print("[PRE_QA] PASSED (0 geometry errors, warnings:", len(pre_qa["warnings"]), ")")

    # Save pre-bake blend so // paths resolve cleanly
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    # 1. UV Pack (1024px, margin 8px, CONVEX for crisp tight texel density)
    uv_res = uv_pack.run(objects=[ob.name], method="smart", angle=66.0, res=1024, margin_px=8, shape="CONVEX")
    print("[UV_PACK]", json.dumps(uv_res))

    # 2. Cycles Bake (OPTIX GPU, fallback CPU only on error)
    try:
        bake_res = bake_maps.run(
            low=ob.name,
            maps=["basecolor", "roughness", "metallic", "normal"],
            res=1024,
            samples=32,
            margin_px=8,
            out=TEX_DIR,
            name="PlazaMarketStall",
            device="GPU",
        )
    except Exception as exc:
        print(f"[BAKE] GPU bake failed ({exc}), falling back to CPU...")
        bake_res = bake_maps.run(
            low=ob.name,
            maps=["basecolor", "roughness", "metallic", "normal"],
            res=1024,
            samples=32,
            margin_px=8,
            out=TEX_DIR,
            name="PlazaMarketStall",
            device="CPU",
        )
    print("[BAKE]", json.dumps(bake_res))

    # 3. Assign single baked PBR material & save final .blend
    assign_baked_material(ob, bake_res["maps"])
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    # 4. QA Check (--profile roblox)
    qa_res = qa_check.run(objects=[ob.name], profile="roblox")
    print("[QA_CHECK]", json.dumps(qa_res, indent=2))
    if not qa_res["pass"]:
        print("[QA_CHECK] FAILED! Errors:", qa_res["errors"])
        sys.exit(2)

    # 5. Export Roblox glTF (.glb)
    exp_res = export_asset.run(preset="roblox_gltf", objects=[ob.name], out=GLB_PATH, no_anim=True)
    print("[EXPORT]", json.dumps(exp_res, indent=2))

    # 6. Render Front 3/4 and Rear NPC-side previews
    front_png = os.path.join(BRAIN_DIR, "preview_front_34.png")
    rear_png = os.path.join(BRAIN_DIR, "preview_rear_npc.png")
    kit_png = os.path.join(KIT_DIR, "preview_colored.png")
    render_previews(ob, front_png, rear_png, kit_png)
    print(f"[PREVIEWS] {front_png} | {rear_png}")

    # Re-save clean blend without temp lights/cam
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)


if __name__ == "__main__":
    main()
