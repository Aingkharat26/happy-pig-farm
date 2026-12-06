"""Build, UV-pack, Cycles-bake, QA-check, export, and render SM_ValleyWindmill.

Phase 3 Kit 2A (02_IslandLandmarks: SM_ValleyWindmill)
Target Roblox dimensions:
  Width  (X, sail span): ~24.0 studs (6.72 m)
  Depth  (Y):            ~18.0 studs (5.04 m)
  Height (Z):            ~30.0 studs (8.40 m)
  Scale: 1 m = 1 / 0.28 = 3.5714286 studs.
  Front (sail-facing side): -Y in Blender (= -Z in Roblox).
  Base sits cleanly at Z = 0.0.
"""
import json
import math
import os
import shutil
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

KIT_DIR = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\IslandAssets\02_IslandLandmarks\Windmill"
BRAIN_DIR = r"C:\Users\mketc\.gemini\antigravity\brain\f91045e9-0a9f-4e49-a5e8-796815c6bdd8"
TEX_DIR = os.path.join(KIT_DIR, "textures")
EXPORT_DIR = os.path.join(KIT_DIR, "export")
BLEND_PATH = os.path.join(KIT_DIR, "SM_ValleyWindmill.blend")
GLB_PATH = os.path.join(EXPORT_DIR, "SM_ValleyWindmill.glb")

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

    math_mul = nt.nodes.new("ShaderNodeMath")
    math_mul.operation = "MULTIPLY"
    math_mul.inputs[1].default_value = mix_amt * 2.2
    nt.links.new(noise.outputs["Fac"], math_mul.inputs[0])
    nt.links.new(math_mul.outputs["Value"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    if bump_strength > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.012
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def create_materials():
    """Cozy palette matching 06_Farmhouse (barn red roof, warm timber, cream plaster, chunky stone)."""
    return {
        # Barn-red roof shingles (rich cozy red matching SM_Farmhouse red roof!)
        "roof_red": make_stylized_mat(
            "Mat_RoofRed", "#BC2A24", "#921D19", rough=0.58,
            noise_scale=9.0, bump_strength=0.05, mix_amt=0.22
        ),
        "roof_red_dark": make_stylized_mat(
            "Mat_RoofRedDark", "#A1211D", "#7A1613", rough=0.62,
            noise_scale=10.0, bump_strength=0.05, mix_amt=0.20
        ),
        # Warm cream plaster tower walls
        "plaster_cream": make_stylized_mat(
            "Mat_PlasterCream", "#F4E8D4", "#DFCEB4", rough=0.78,
            noise_scale=8.0, bump_strength=0.06, mix_amt=0.18
        ),
        # Crisp warm-white farmhouse fascia & window trim
        "trim_white": make_stylized_mat(
            "Mat_TrimWhite", "#F2EEE6", "#DCD6CA", rough=0.60,
            noise_scale=12.0, bump_strength=0.03, mix_amt=0.12
        ),
        # Chunky stone masonry (warm light grey + slight tan/cool stone variation)
        "stone_light": make_stylized_mat(
            "Mat_StoneLight", "#CFC9BE", "#ABA498", rough=0.82,
            noise_scale=14.0, bump_strength=0.08, mix_amt=0.24
        ),
        "stone_mid": make_stylized_mat(
            "Mat_StoneMid", "#B7B1A6", "#948D82", rough=0.84,
            noise_scale=15.0, bump_strength=0.08, mix_amt=0.24
        ),
        "stone_mortar": make_stylized_mat(
            "Mat_StoneMortar", "#938C82", "#787268", rough=0.90,
            noise_scale=22.0, bump_strength=0.07, mix_amt=0.20
        ),
        # Warm honey / oak timber framing, door, balcony & sail lattice
        "wood_main": make_stylized_mat(
            "Mat_WoodMain", "#B87842", "#915B2E", rough=0.68,
            noise_scale=10.0, noise_stretch=(1.0, 1.0, 4.5), bump_strength=0.06, mix_amt=0.24
        ),
        "wood_light": make_stylized_mat(
            "Mat_WoodLight", "#D79E64", "#B37A43", rough=0.64,
            noise_scale=11.0, noise_stretch=(4.0, 1.0, 1.0), bump_strength=0.05, mix_amt=0.20
        ),
        "wood_dark": make_stylized_mat(
            "Mat_WoodDark", "#6D462E", "#4F311E", rough=0.70,
            noise_scale=12.0, noise_stretch=(1.0, 1.0, 4.0), bump_strength=0.05, mix_amt=0.22
        ),
        # Warm cream canvas sails
        "sail_canvas": make_stylized_mat(
            "Mat_SailCanvas", "#F6ECD5", "#E2D2B2", rough=0.80,
            noise_scale=24.0, noise_stretch=(2.0, 2.0, 1.0), bump_strength=0.04, mix_amt=0.16
        ),
        # Bronze hub cap, iron hinges & lantern hardware
        "bronze": make_stylized_mat(
            "Mat_Bronze", "#684B36", "#463122", rough=0.38, metal=0.78,
            noise_scale=18.0, bump_strength=0.025, mix_amt=0.16
        ),
        "iron_dark": make_stylized_mat(
            "Mat_IronDark", "#3B3736", "#262322", rough=0.48, metal=0.72,
            noise_scale=20.0, bump_strength=0.03, mix_amt=0.14
        ),
        # Golden weathervane / pig-crest finial & rivets
        "gold": make_stylized_mat(
            "Mat_Gold", "#F0C342", "#C99622", rough=0.26, metal=0.88,
            noise_scale=16.0, bump_strength=0.015, mix_amt=0.12
        ),
        # Warm cozy glowing window & lantern glass
        "window_glow": make_stylized_mat(
            "Mat_WindowGlow", "#FFEFA8", "#FFD86B", rough=0.22, metal=0.0,
            noise_scale=8.0, bump_strength=0.0, mix_amt=0.12
        ),
        # Foliage, soil & cheerful flowers
        "soil": make_stylized_mat(
            "Mat_Soil", "#5A3D2B", "#402A1C", rough=0.92,
            noise_scale=28.0, bump_strength=0.08, mix_amt=0.22
        ),
        "leaf_green": make_stylized_mat(
            "Mat_LeafGreen", "#56AD42", "#3C842C", rough=0.68,
            noise_scale=14.0, bump_strength=0.04, mix_amt=0.22
        ),
        "flower_pink": make_stylized_mat(
            "Mat_FlowerPink", "#F493B6", "#DB6E95", rough=0.62,
            noise_scale=16.0, bump_strength=0.02, mix_amt=0.14
        ),
        "flower_yellow": make_stylized_mat(
            "Mat_FlowerYellow", "#FBD954", "#E3B62C", rough=0.60,
            noise_scale=16.0, bump_strength=0.02, mix_amt=0.14
        ),
        "sack_cloth": make_stylized_mat(
            "Mat_SackCloth", "#DEC89E", "#BEA67A", rough=0.86,
            noise_scale=22.0, bump_strength=0.06, mix_amt=0.20
        ),
    }


class MeshBuilder:
    """Builds clean closed manifold, zero-ngon sub-parts into one mesh with material indices."""

    def __init__(self, mats):
        self.mat_names = list(mats.keys())
        self.mat_index = {k: i for i, k in enumerate(self.mat_names)}
        self.mats = mats
        self.bm = bmesh.new()

    def _add_sub(self, sub_bm, mat_key, smooth=False):
        bmesh.ops.remove_doubles(sub_bm, verts=sub_bm.verts[:], dist=1e-5)
        bmesh.ops.recalc_face_normals(sub_bm, faces=sub_bm.faces[:])
        ngons = [f for f in sub_bm.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(sub_bm, faces=ngons)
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

    def add_box(self, center, size, mat_key, bevel=0.0, rot=(0.0, 0.0, 0.0), smooth=False):
        sub = bmesh.new()
        sx, sy, sz = size
        bmesh.ops.create_cube(sub, size=1.0)
        bmesh.ops.scale(sub, vec=(sx, sy, sz), verts=sub.verts[:])
        if bevel > 0.0:
            bw = min(bevel, min(sx, sy, sz) * 0.32)
            if bw > 1e-4:
                bmesh.ops.bevel(
                    sub, geom=list(sub.edges), offset=bw, offset_type="OFFSET",
                    segments=1, profile=0.5, affect="EDGES", clamp_overlap=True
                )
        tf = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(sub, matrix=tf, verts=sub.verts[:])
        self._add_sub(sub, mat_key, smooth=smooth)

    def add_box_matrix(self, mat_tf, size, mat_key, bevel=0.0, smooth=False):
        sub = bmesh.new()
        sx, sy, sz = size
        bmesh.ops.create_cube(sub, size=1.0)
        bmesh.ops.scale(sub, vec=(sx, sy, sz), verts=sub.verts[:])
        if bevel > 0.0:
            bw = min(bevel, min(sx, sy, sz) * 0.32)
            if bw > 1e-4:
                bmesh.ops.bevel(
                    sub, geom=list(sub.edges), offset=bw, offset_type="OFFSET",
                    segments=1, profile=0.5, affect="EDGES", clamp_overlap=True
                )
        bmesh.ops.transform(sub, matrix=mat_tf, verts=sub.verts[:])
        self._add_sub(sub, mat_key, smooth=smooth)

    def add_pillowed_stone(self, mat_tf, sx, sy, sz, mat_key, inset=0.16, smooth=False):
        """Low-poly chunky stylized masonry block (only 20 tris!) with puffed outer face (-Y local)."""
        sub = bmesh.new()
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        ix, iz = hx * (1.0 - inset), hz * (1.0 - inset)
        # Back face (+Y local)
        b0 = sub.verts.new((-hx, hy, -hz))
        b1 = sub.verts.new((hx, hy, -hz))
        b2 = sub.verts.new((hx, hy, hz))
        b3 = sub.verts.new((-hx, hy, hz))
        # Mid shoulder (-Y * 0.35 local)
        m0 = sub.verts.new((-hx, -hy * 0.35, -hz))
        m1 = sub.verts.new((hx, -hy * 0.35, -hz))
        m2 = sub.verts.new((hx, -hy * 0.35, hz))
        m3 = sub.verts.new((-hx, -hy * 0.35, hz))
        # Front puffed chamfered face (-Y local)
        f0 = sub.verts.new((-ix, -hy, -iz))
        f1 = sub.verts.new((ix, -hy, -iz))
        f2 = sub.verts.new((ix, -hy, iz))
        f3 = sub.verts.new((-ix, -hy, iz))

        sub.faces.new((b0, b3, b2, b1))  # back
        sub.faces.new((f0, f1, f2, f3))  # front
        for a0, a1, c1, c0 in ((b0, b1, m1, m0), (b1, b2, m2, m1), (b2, b3, m3, m2), (b3, b0, m0, m3)):
            sub.faces.new((a0, a1, c1, c0))
        for a0, a1, c1, c0 in ((m0, m1, f1, f0), (m1, m2, f2, f1), (m2, m3, f3, f2), (m3, m0, f0, f3)):
            sub.faces.new((a0, a1, c1, c0))

        bmesh.ops.transform(sub, matrix=mat_tf, verts=sub.verts[:])
        self._add_sub(sub, mat_key, smooth=smooth)

    def add_cone(self, center, r1, r2, height, mat_key, segs=8, rot=(0.0, 0.0, 0.0),
                 bevel=0.0, smooth=False):
        sub = bmesh.new()
        bmesh.ops.create_cone(
            sub, cap_ends=True, cap_tris=True, segments=segs,
            radius1=r1, radius2=r2, depth=height
        )
        if bevel > 0.0:
            rim_edges = [
                e for e in sub.edges
                if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4
                and abs(e.verts[0].co.z) > height * 0.4
            ]
            bw = min(bevel, min(max(r1, 0.02), max(r2, 0.02), height) * 0.25)
            if rim_edges and bw > 1e-4:
                bmesh.ops.bevel(
                    sub, geom=rim_edges, offset=bw, offset_type="OFFSET",
                    segments=1, profile=0.5, affect="EDGES", clamp_overlap=True
                )
        tf = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(sub, matrix=tf, verts=sub.verts[:])
        self._add_sub(sub, mat_key, smooth=smooth)

    def add_cone_matrix(self, mat_tf, r1, r2, height, mat_key, segs=8, smooth=False):
        sub = bmesh.new()
        bmesh.ops.create_cone(
            sub, cap_ends=True, cap_tris=True, segments=segs,
            radius1=r1, radius2=r2, depth=height
        )
        bmesh.ops.transform(sub, matrix=mat_tf, verts=sub.verts[:])
        self._add_sub(sub, mat_key, smooth=smooth)

    def add_sphere(self, center, radius, mat_key, scale=(1.0, 1.0, 1.0),
                   u_segs=10, v_segs=6, rot=(0.0, 0.0, 0.0), smooth=True):
        sub = bmesh.new()
        bmesh.ops.create_uvsphere(sub, u_segments=u_segs, v_segments=v_segs, radius=radius)
        bmesh.ops.scale(sub, vec=scale, verts=sub.verts[:])
        tf = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(sub, matrix=tf, verts=sub.verts[:])
        self._add_sub(sub, mat_key, smooth=smooth)

    def add_sphere_matrix(self, mat_tf, radius, mat_key, scale=(1.0, 1.0, 1.0),
                          u_segs=10, v_segs=6, smooth=True):
        sub = bmesh.new()
        bmesh.ops.create_uvsphere(sub, u_segments=u_segs, v_segments=v_segs, radius=radius)
        bmesh.ops.scale(sub, vec=scale, verts=sub.verts[:])
        bmesh.ops.transform(sub, matrix=mat_tf, verts=sub.verts[:])
        self._add_sub(sub, mat_key, smooth=smooth)

    def add_beam_between(self, p0, p1, wx, wy, mat_key, bevel=0.0, extend=0.0, smooth=False):
        """Closed manifold timber beam connecting 3D point p0 to p1."""
        v0 = Vector(p0)
        v1 = Vector(p1)
        diff = v1 - v0
        length = diff.length
        if length < 1e-5:
            return
        mid = (v0 + v1) * 0.5
        z_axis = diff.normalized()
        up_ref = Vector((0.0, 0.0, 1.0))
        if abs(z_axis.dot(up_ref)) > 0.98:
            up_ref = Vector((0.0, 1.0, 0.0))
        x_axis = up_ref.cross(z_axis).normalized()
        y_axis = z_axis.cross(x_axis).normalized()
        rot_m = Matrix((
            (x_axis.x, y_axis.x, z_axis.x, 0.0),
            (x_axis.y, y_axis.y, z_axis.y, 0.0),
            (x_axis.z, y_axis.z, z_axis.z, 0.0),
            (0.0, 0.0, 0.0, 1.0),
        ))
        tf = Matrix.Translation(mid) @ rot_m
        self.add_box_matrix(tf, (wx, wy, length + extend * 2.0), mat_key, bevel=bevel, smooth=smooth)

    def add_scallop_shingle(self, mat_tf, width, length, thickness, mat_key):
        """Chunky stylized rounded-tip barn-red roof shingle tab (only ~24 tris!).
        Local coordinates: X = width, Z = +length/2 (top) to -length/2 (rounded bottom tip), Y = thickness.
        """
        sub = bmesh.new()
        hw = width * 0.5
        hl = length * 0.5
        ht = thickness * 0.5
        # Rounded bottom profile in XZ
        pts = [
            (-hw * 0.88, hl),
            (-hw, -hl * 0.15),
            (-hw * 0.72, -hl * 0.78),
            (0.0, -hl),
            (hw * 0.72, -hl * 0.78),
            (hw, -hl * 0.15),
            (hw * 0.88, hl),
        ]
        v_out = [sub.verts.new((x, -ht, z)) for (x, z) in pts]
        v_in = [sub.verts.new((x, ht, z)) for (x, z) in pts]
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            sub.faces.new((v_out[i], v_out[j], v_in[j], v_in[i]))
        sub.faces.new(v_out)
        sub.faces.new(list(reversed(v_in)))
        bmesh.ops.transform(sub, matrix=mat_tf, verts=sub.verts[:])
        self._add_sub(sub, mat_key, smooth=False)

    def add_arched_slab(self, mat_tf, width, straight_h, arch_r, thickness, mat_key, arc_segs=8):
        """Closed manifold arched door/frame slab in XZ extruded along Y."""
        sub = bmesh.new()
        hw = width * 0.5
        ht = thickness * 0.5
        pts = [(-hw, 0.0), (hw, 0.0), (hw, straight_h)]
        for k in range(1, arc_segs):
            ang = math.pi * k / arc_segs
            px = math.cos(ang) * hw
            pz = straight_h + math.sin(ang) * arch_r
            pts.append((px, pz))
        pts.append((-hw, straight_h))

        v_f = [sub.verts.new((x, -ht, z)) for (x, z) in pts]
        v_b = [sub.verts.new((x, ht, z)) for (x, z) in pts]
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            sub.faces.new((v_f[i], v_f[j], v_b[j], v_b[i]))
        sub.faces.new(v_f)
        sub.faces.new(list(reversed(v_b)))
        bmesh.ops.transform(sub, matrix=mat_tf, verts=sub.verts[:])
        self._add_sub(sub, mat_key, smooth=False)

    def add_billowed_sail(self, mat_tf, r_start, r_end, u_start, u_end, thickness, billow, mat_key, segs_r=6):
        """Closed manifold gently billowed canvas sail panel along local +Z (radial) and +X (width), billow in -Y."""
        sub = bmesh.new()
        ht = thickness * 0.5
        rings_f = []
        rings_b = []
        for i in range(segs_r + 1):
            t = i / segs_r
            rz = r_start + (r_end - r_start) * t
            # Slight convex wind billow across width (u_start -> mid -> u_end)
            u_mid = 0.5 * (u_start + u_end)
            # Subtle graceful bow along length too
            bow = math.sin(t * math.pi) * billow * 0.25
            b_mid = -billow - bow
            pts_u = [
                (u_start, -bow * 0.3, rz),
                (u_mid, b_mid, rz),
                (u_end, -bow * 0.3, rz),
            ]
            rf = [sub.verts.new((x, y - ht, z)) for (x, y, z) in pts_u]
            rb = [sub.verts.new((x, y + ht, z)) for (x, y, z) in pts_u]
            rings_f.append(rf)
            rings_b.append(rb)

        for i in range(segs_r):
            for j in range(2):
                # Front surface
                sub.faces.new((rings_f[i][j], rings_f[i][j + 1], rings_f[i + 1][j + 1], rings_f[i + 1][j]))
                # Back surface
                sub.faces.new((rings_b[i][j], rings_b[i + 1][j], rings_b[i + 1][j + 1], rings_b[i][j + 1]))
            # Side borders (j=0 and j=2)
            sub.faces.new((rings_f[i][0], rings_f[i + 1][0], rings_b[i + 1][0], rings_b[i][0]))
            sub.faces.new((rings_f[i][2], rings_b[i][2], rings_b[i + 1][2], rings_f[i + 1][2]))

        # Start and end caps
        for j in range(2):
            sub.faces.new((rings_f[0][j], rings_b[0][j], rings_b[0][j + 1], rings_f[0][j + 1]))
            sub.faces.new((rings_f[-1][j], rings_f[-1][j + 1], rings_b[-1][j + 1], rings_b[-1][j]))

        bmesh.ops.transform(sub, matrix=mat_tf, verts=sub.verts[:])
        self._add_sub(sub, mat_key, smooth=True)

    def finalize(self, name="SM_ValleyWindmill"):
        ngons = [f for f in self.bm.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(self.bm, faces=ngons)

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


def add_cute_flower(mb, pos, normal_dir, petal_mat, scale=1.0):
    """Low-poly 5-petal stylized flower matching FarmAssets & PlazaAssets."""
    z_ax = Vector(normal_dir).normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(z_ax.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    x_ax = ref.cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    rot_m = Matrix((
        (x_ax.x, y_ax.x, z_ax.x, 0.0),
        (x_ax.y, y_ax.y, z_ax.y, 0.0),
        (x_ax.z, y_ax.z, z_ax.z, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))
    c = Vector(pos)
    mb.add_sphere_matrix(Matrix.Translation(c) @ rot_m, 0.036 * scale, "flower_yellow",
                         scale=(1.0, 1.0, 0.7), u_segs=5, v_segs=3)
    for k in range(5):
        ang = k * (2.0 * math.pi / 5.0)
        lp = Vector((math.cos(ang) * 0.052 * scale, math.sin(ang) * 0.052 * scale, -0.006 * scale))
        wp = c + (rot_m.to_3x3() @ lp)
        p_rot = rot_m @ Euler((0.0, 0.0, ang), "XYZ").to_matrix().to_4x4()
        mb.add_sphere_matrix(Matrix.Translation(wp) @ p_rot, 0.034 * scale, petal_mat,
                             scale=(1.15, 0.85, 0.55), u_segs=5, v_segs=3)


def face_frame(angle_rad, radius, z, tilt_rad=0.0):
    """Build world transform on an octagon face at polar angle_rad where local -Y points outward!
    angle_rad = -pi/2 corresponds to front (-Y) face (outward = (0, -1, 0), local +X = (+1, 0, 0)).
    """
    out = Vector((math.cos(angle_rad), math.sin(angle_rad), 0.0))
    pos = Vector((out.x * radius, out.y * radius, z))
    # Rotate around Z so local -Y aligns with outward direction `out`:
    # When rot_z = 0, local -Y = (0, -1, 0) => angle = -pi/2
    rot_z = angle_rad + math.pi * 0.5
    tf = (
        Matrix.Translation(pos)
        @ Euler((0.0, 0.0, rot_z), "XYZ").to_matrix().to_4x4()
        @ Euler((tilt_rad, 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    )
    return tf


def add_shuttered_window(mb, face_ang, r_wall, z_center, wall_tilt, has_flowers=True):
    """Adorable Farmhouse-style shuttered window with muntins, warm glow pane & flower box."""
    tf = face_frame(face_ang, r_wall, z_center, tilt_rad=wall_tilt)
    win_w = 0.58
    win_h = 0.68

    # Recessed outer white frame (penetrates wall slightly so zero gap)
    mb.add_box_matrix(tf @ Matrix.Translation((0.0, 0.02, 0.0)), (win_w + 0.14, 0.16, win_h + 0.14),
                      "trim_white", bevel=0.014)
    # Glowing warm yellow glass pane (proud of inner box to avoid z-fighting)
    mb.add_box_matrix(tf @ Matrix.Translation((0.0, -0.055, 0.0)), (win_w - 0.04, 0.04, win_h - 0.04),
                      "window_glow")
    # Crisp white cross muntins (staggered depth so crossing bars never z-fight!)
    mb.add_box_matrix(tf @ Matrix.Translation((0.0, -0.078, 0.0)), (0.045, 0.046, win_h - 0.02),
                      "trim_white")
    mb.add_box_matrix(tf @ Matrix.Translation((0.0, -0.078, 0.0)), (win_w - 0.02, 0.034, 0.045),
                      "trim_white")
    # Chunky header cornice cap & window sill
    mb.add_box_matrix(tf @ Matrix.Translation((0.0, -0.08, win_h * 0.5 + 0.085)), (win_w + 0.24, 0.17, 0.08),
                      "wood_main", bevel=0.012)
    mb.add_box_matrix(tf @ Matrix.Translation((0.0, -0.095, -win_h * 0.5 - 0.075)), (win_w + 0.26, 0.22, 0.075),
                      "trim_white", bevel=0.012)

    # Open Barn-Red Shutters on left and right sides with crisp white cross-batten strips
    sh_w = 0.24
    sh_h = win_h + 0.04
    for sx in (-1, 1):
        sh_x = sx * (win_w * 0.5 + sh_w * 0.5 + 0.055)
        sh_tf = tf @ Matrix.Translation((sh_x, -0.065, 0.0)) @ Euler((0.0, 0.0, sx * math.radians(-14.0)), "XYZ").to_matrix().to_4x4()
        mb.add_box_matrix(sh_tf, (sh_w, 0.045, sh_h), "roof_red", bevel=0.008)
        mb.add_box_matrix(sh_tf @ Matrix.Translation((0.0, -0.026, sh_h * 0.28)), (sh_w - 0.05, 0.020, 0.036), "trim_white")
        mb.add_box_matrix(sh_tf @ Matrix.Translation((0.0, -0.026, -sh_h * 0.28)), (sh_w - 0.05, 0.020, 0.036), "trim_white")
        # Tiny dark iron hinge straps bridging shutter to frame
        for hz in (-0.18, 0.18):
            mb.add_box_matrix(tf @ Matrix.Translation((sx * (win_w * 0.5 + 0.05), -0.085, hz)),
                              (0.08, 0.025, 0.032), "iron_dark")

    # Cute Wooden Flower Box with Lush Green Foliage & Pink/Yellow Flowers
    if has_flowers:
        fb_z = -win_h * 0.5 - 0.195
        fb_y = -0.145
        fb_w = win_w + 0.18
        mb.add_box_matrix(tf @ Matrix.Translation((0.0, fb_y, fb_z)), (fb_w, 0.21, 0.18),
                          "wood_light", bevel=0.012)
        mb.add_box_matrix(tf @ Matrix.Translation((0.0, fb_y, fb_z + 0.095)), (fb_w + 0.04, 0.24, 0.042),
                          "wood_main")
        mb.add_box_matrix(tf @ Matrix.Translation((0.0, fb_y, fb_z + 0.082)), (fb_w - 0.07, 0.15, 0.042),
                          "soil")
        # Two wooden support brackets beneath box
        for sx in (-1, 1):
            mb.add_box_matrix(tf @ Matrix.Translation((sx * 0.24, fb_y + 0.055, fb_z - 0.11)),
                              (0.06, 0.16, 0.11), "wood_dark")
        # Bouncy green bush puffs
        for bx, by, bz, br in [
            (-0.22, -0.01, 0.15, 0.11),
            (-0.07, -0.02, 0.17, 0.12),
            (0.08, -0.01, 0.165, 0.115),
            (0.22, -0.01, 0.145, 0.105),
        ]:
            mb.add_sphere_matrix(tf @ Matrix.Translation((bx, fb_y + by, fb_z + bz)), br,
                                 "leaf_green", scale=(1.1, 0.95, 0.85), u_segs=6, v_segs=4)
        # 3 cheerful blossoms on the front of the flower box
        out_n = (tf.to_3x3() @ Vector((0.0, -0.82, 0.57))).normalized()
        for fx, fz, fmat in [
            (-0.19, 0.21, "flower_pink"),
            (0.01, 0.245, "flower_yellow"),
            (0.19, 0.205, "flower_pink"),
        ]:
            wpos = tf @ Vector((fx, fb_y - 0.095, fb_z + fz))
            add_cute_flower(mb, wpos, out_n, fmat, scale=0.88)


def build_windmill_geometry(mats):
    mb = MeshBuilder(mats)

    # =========================================================================
    # COORDINATE & DIMENSION BUDGET (Meters; 1 stud = 0.28 m)
    # Target: Width 6.72 m (24.0 studs) x Depth 5.04 m (18.0 studs) x Height 8.40 m (30.0 studs)
    # Front (sail & mill door side) = -Y ; Rear = +Y ; Base at Z = 0.0
    # Octagon faces aligned cleanly with cardinal axes (rot_z = pi/8 = 22.5 deg so flat face faces -Y!)
    # =========================================================================
    oct_rot_z = math.pi / 8.0
    cos_oct = math.cos(oct_rot_z)  # apothem = circumradius * cos(22.5 deg) = 0.92388

    # Tower vertical milestones
    z_stone_top = 2.52        # ~9.0 studs tall chunky stone masonry base
    z_plaster_top = 5.66      # warm cream-plaster upper tower
    z_roof_eave = 5.56        # barn-red scalloped conical roof eave overhang
    z_roof_tip = 7.50         # roof cap apex
    # Golden weathervane / pig-crest finial reaches Z = 8.40 m (30.0 studs!)

    # Octagon circumradii (apothem = R * 0.92388)
    r_plinth_bot = 2.26       # apothem = 2.09 m
    r_stone_bot = 2.12        # apothem = 1.96 m
    r_stone_top = 1.74        # apothem = 1.61 m
    r_plaster_bot = 1.68      # apothem = 1.55 m
    r_plaster_top = 1.32      # apothem = 1.22 m

    # Helper to compute apothem at any Z along stone or plaster section
    def stone_apothem(z):
        t = max(0.0, min(1.0, (z - 0.20) / (z_stone_top - 0.20)))
        return (r_stone_bot * (1.0 - t) + r_stone_top * t) * cos_oct

    def plaster_apothem(z):
        t = max(0.0, min(1.0, (z - z_stone_top) / (z_plaster_top - z_stone_top)))
        return (r_plaster_bot * (1.0 - t) + r_plaster_top * t) * cos_oct

    stone_tilt = math.atan2((r_stone_bot - r_stone_top) * cos_oct, z_stone_top - 0.20)
    plaster_tilt = math.atan2((r_plaster_bot - r_plaster_top) * cos_oct, z_plaster_top - z_stone_top)

    # -------------------------------------------------------------------------
    # 1. TAPERED OCTAGONAL STONE MASONRY BASE (Z = 0.0 .. 2.52 m, ~9 studs tall)
    # -------------------------------------------------------------------------
    # Grounded heavy chamfered stone plinth footing (Z = 0.0 .. 0.28 m)
    mb.add_cone((0.0, 0.0, 0.14), r_plinth_bot, r_plinth_bot - 0.07, 0.28, "stone_mid",
                segs=8, rot=(0.0, 0.0, oct_rot_z), bevel=0.025, smooth=False)
    # Mortar core of tapered stone tower (Z = 0.22 .. 2.54 m)
    mb.add_cone((0.0, 0.0, 1.38), r_stone_bot, r_stone_top, 2.32, "stone_mortar",
                segs=8, rot=(0.0, 0.0, oct_rot_z), smooth=False)
    # Chunky stone belt-course cornice ring capping stone base (Z = 2.44 .. 2.60 m)
    mb.add_cone((0.0, 0.0, 2.52), r_stone_top + 0.14, r_stone_top + 0.11, 0.16, "stone_light",
                segs=8, rot=(0.0, 0.0, oct_rot_z), bevel=0.020, smooth=False)

    # Chunky stylized 3D masonry stone blocks wrapping all 8 faces (4 bold staggered courses)
    # Skip front doorway opening on face 0 (angle = -pi/2)
    n_courses = 4
    z_c0, z_c1 = 0.30, 2.38
    course_h = (z_c1 - z_c0) / n_courses
    for ci in range(n_courses):
        zc = z_c0 + (ci + 0.5) * course_h
        ap = stone_apothem(zc)
        face_w = 2.0 * ap * math.tan(math.pi / 8.0)
        for fi in range(8):
            fang = -math.pi * 0.5 + fi * (math.pi / 4.0)
            n_st = 3 if ci % 2 == 0 else 2
            usable_w = face_w * 0.84
            st_w = usable_w / n_st
            for si in range(n_st):
                ox = -usable_w * 0.5 + (si + 0.5) * st_w
                # Leave room for front arched mill door on fi == 0
                if fi == 0 and abs(ox) < 0.62 and zc < 2.20:
                    continue
                mat_s = "stone_light" if (ci + fi + si) % 2 == 0 else "stone_mid"
                # Negative tilt leans top INWARD to match tapered stone wall!
                tf = face_frame(fang, ap + 0.032, zc, tilt_rad=-stone_tilt)
                dy = -0.010 * ((ci + si) % 3)
                mb.add_pillowed_stone(
                    tf @ Matrix.Translation((ox, dy, 0.0)),
                    st_w * 0.88, 0.14, course_h * 0.84, mat_s, inset=0.18
                )

    # Chunky alternating corner quoin stones along all 8 vertical corners (leaning inward with taper!)
    for ci in range(4):
        zc = 0.48 + ci * 0.50
        t = max(0.0, min(1.0, (zc - 0.20) / (z_stone_top - 0.20)))
        rc = (r_stone_bot * (1.0 - t) + r_stone_top * t) + 0.025
        for ki in range(8):
            kang = -math.pi * 0.5 + oct_rot_z + ki * (math.pi / 4.0)
            tf = face_frame(kang, rc, zc, tilt_rad=-stone_tilt * 0.92)
            qw = 0.28 if ci % 2 == 0 else 0.21
            mat_q = "stone_light" if (ci + ki) % 2 == 0 else "stone_mid"
            mb.add_pillowed_stone(tf, qw, 0.22, 0.39, mat_q, inset=0.18)

    # -------------------------------------------------------------------------
    # 2. FRONT ARCHED WOODEN MILL DOOR, STONE STEPS & FLOWER PLANTERS (-Y FACE)
    # -------------------------------------------------------------------------
    door_ap_bot = stone_apothem(0.28)  # ~1.95 m
    door_y = -door_ap_bot - 0.06       # ~ -2.01 m (cleanly proud of tapered stone wall)
    door_w = 0.92
    door_straight_h = 1.18
    door_arch_r = 0.46
    door_z0 = 0.28                     # threshold atop 2 stone steps

    # Solid stone porch collar framing the doorway back into the tapered wall (bottom at Z=0.18 -> zero z-fight!)
    mb.add_box((0.0, door_y + 0.285, door_z0 + 0.85), (door_w + 0.48, 0.54, 1.90),
               "stone_mortar", bevel=0.020)

    # Chunky Stone Arch Voussoirs + Keystone framing the arched mill door
    arch_center_z = door_z0 + door_straight_h
    # Left & Right vertical door jamb stones
    for sx in (-1, 1):
        for ji, jz in enumerate((0.48, 0.86, 1.24)):
            jtf = Matrix.Translation((sx * (door_w * 0.5 + 0.14), door_y - 0.04 - (ji % 2) * 0.008, jz))
            mb.add_pillowed_stone(jtf, 0.24, 0.28, 0.34,
                                  "stone_light" if ji % 2 == 0 else "stone_mid", inset=0.16)
    # 7 arched voussoir blocks (center one is proud oversized keystone!)
    for vi in range(7):
        ang = math.pi * (0.10 + 0.80 * vi / 6.0)
        is_key = (vi == 3)
        rv = door_arch_r + (0.15 if is_key else 0.13)
        vx = math.cos(ang) * rv
        vz = arch_center_z + math.sin(ang) * rv
        v_tf = (
            Matrix.Translation((vx, door_y - (0.082 if is_key else 0.045 + (vi % 2) * 0.010), vz))
            @ Euler((0.0, ang - math.pi * 0.5, 0.0), "XYZ").to_matrix().to_4x4()
        )
        mb.add_pillowed_stone(
            v_tf,
            0.22 if is_key else 0.19, 0.31 if is_key else 0.26, 0.30 if is_key else 0.24,
            "stone_light" if is_key or vi % 2 == 0 else "stone_mid",
            inset=0.15
        )

    # Recessed Arched Wooden Mill Door (dark oak backing + warm vertical planks + iron straps)
    door_tf = Matrix.Translation((0.0, door_y + 0.02, door_z0))
    mb.add_arched_slab(door_tf, door_w + 0.06, door_straight_h, door_arch_r + 0.02, 0.12, "wood_dark", arc_segs=8)
    # 5 chunky vertical oak planks proud on the door front
    for pi in range(5):
        px = -0.34 + pi * 0.17
        dx = abs(px) + 0.065
        extra_h = math.sqrt(max(0.0, door_arch_r * door_arch_r - min(dx, door_arch_r) ** 2))
        ph = door_straight_h + extra_h - 0.06
        mat_p = "wood_main" if pi % 2 == 0 else "wood_light"
        mb.add_box((px, door_y - 0.055, door_z0 + 0.03 + ph * 0.5), (0.145, 0.045, ph), mat_p, bevel=0.006)

    # Horizontal dark iron strap hinges + golden studs + iron pull ring
    for hz in (door_z0 + 0.32, door_z0 + 0.98):
        mb.add_box((-0.14, door_y - 0.090, hz), (0.64, 0.030, 0.075), "iron_dark")
        for rx in (-0.38, -0.14, 0.10):
            mb.add_sphere((rx, door_y - 0.108, hz), 0.020, "gold", u_segs=5, v_segs=3)
    # Door handle plate & bronze ring on right side
    mb.add_box((0.30, door_y - 0.090, door_z0 + 0.72), (0.09, 0.034, 0.19), "bronze")
    mb.add_sphere((0.30, door_y - 0.125, door_z0 + 0.69), 0.048, "gold", scale=(1.0, 0.65, 1.0), u_segs=7, v_segs=5)

    # Cute arched glowing peek-window near top of mill door (staggered crossbars -> zero z-fight!)
    mb.add_cone((0.0, door_y - 0.075, door_z0 + 1.32), 0.17, 0.17, 0.05, "wood_dark",
                segs=10, rot=(math.pi * 0.5, 0.0, 0.0))
    mb.add_cone((0.0, door_y - 0.094, door_z0 + 1.32), 0.13, 0.13, 0.03, "window_glow",
                segs=10, rot=(math.pi * 0.5, 0.0, 0.0))
    mb.add_box((0.0, door_y - 0.108, door_z0 + 1.32), (0.26, 0.024, 0.028), "iron_dark")
    mb.add_box((0.0, door_y - 0.108, door_z0 + 1.32), (0.028, 0.034, 0.26), "iron_dark")

    # Warm Hanging Iron Mill Lantern mounted to the right of the door arch
    lan_x, lan_y, lan_z = 0.78, door_y - 0.22, 1.82
    mb.add_box((0.68, door_y - 0.04, 2.02), (0.12, 0.10, 0.18), "iron_dark")
    mb.add_beam_between((0.68, door_y - 0.05, 2.06), (lan_x, lan_y, 2.06), 0.042, 0.042, "iron_dark")
    mb.add_beam_between((0.68, door_y - 0.05, 1.94), (lan_x - 0.02, lan_y + 0.03, 2.05), 0.032, 0.032, "iron_dark")
    mb.add_cone((lan_x, lan_y, 1.99), 0.018, 0.018, 0.14, "gold", segs=6)
    mb.add_cone((lan_x, lan_y, 1.90), 0.14, 0.035, 0.10, "iron_dark", segs=6)
    mb.add_cone((lan_x, lan_y, 1.77), 0.085, 0.105, 0.17, "window_glow", segs=6)
    mb.add_cone((lan_x, lan_y, 1.67), 0.075, 0.10, 0.045, "bronze", segs=6)

    # 2 Wide Chunky Stone Steps leading up to the mill door (bottom raised 4mm above Z=0 -> zero coplanar overlap with plinth!)
    mb.add_box((0.0, -2.24, 0.079), (1.68, 0.54, 0.15), "stone_light", bevel=0.022)
    mb.add_box((0.0, -2.12, 0.210), (1.36, 0.44, 0.15), "stone_mid", bevel=0.020)

    # 2 Chunky Stone & Wood Flower Planters flanking the front steps (bottom raised 5mm -> zero coplanar overlap!)
    for sx in (-1, 1):
        px, py = sx * 1.16, -2.04
        p_rot = (0.0, 0.0, sx * math.radians(18.0))
        mb.add_box((px, py, 0.225), (0.58, 0.46, 0.44), "stone_light", bevel=0.022, rot=p_rot)
        mb.add_box((px, py, 0.455), (0.64, 0.52, 0.08), "wood_light", bevel=0.012, rot=p_rot)
        mb.add_box((px, py, 0.440), (0.50, 0.38, 0.07), "soil", rot=p_rot)
        # Lush rounded green bush puffs + colorful pink & yellow flowers
        for ox, oy, oz, r in [
            (-0.14, -0.02, 0.58, 0.17),
            (0.02, -0.04, 0.62, 0.19),
            (0.16, 0.0, 0.57, 0.16),
            (0.0, 0.08, 0.60, 0.16),
        ]:
            mb.add_sphere((px + ox, py + oy, oz), r, "leaf_green",
                          scale=(1.05, 1.0, 0.85), u_segs=6, v_segs=4)
        add_cute_flower(mb, (px - 0.14, py - 0.15, 0.67), (-0.2, -0.8, 0.55), "flower_pink", scale=1.15)
        add_cute_flower(mb, (px + 0.04, py - 0.17, 0.72), (0.0, -0.75, 0.65), "flower_yellow", scale=1.20)
        add_cute_flower(mb, (px + 0.17, py - 0.12, 0.65), (0.25, -0.8, 0.52), "flower_pink", scale=1.08)

    # -------------------------------------------------------------------------
    # 3. REAR CHARMING STONE LOADING STOOP + BARREL & FLOUR SACKS (+Y FACE)
    #    Balances depth to ~5.04 m (~18.0 studs) and makes back/side views super rich!
    # -------------------------------------------------------------------------
    # Chunky stone stoop platform on +Y (bottom raised 5mm above Z=0 -> zero coplanar overlap with plinth!)
    mb.add_box((0.0, 2.08, 0.115), (1.50, 0.54, 0.22), "stone_mid", bevel=0.022)
    # Small rear wooden storage hatch door on +Y stone wall
    mb.add_box((0.0, 1.94, 0.92), (0.86, 0.22, 1.38), "wood_dark", bevel=0.016)
    for pi in range(4):
        px = -0.27 + pi * 0.18
        mb.add_box((px, 2.04, 0.92), (0.15, 0.045, 1.24), "wood_main" if pi % 2 == 0 else "wood_light")
    mb.add_box((0.0, 2.078, 0.60), (0.76, 0.032, 0.07), "iron_dark")
    mb.add_box((0.0, 2.078, 1.22), (0.76, 0.032, 0.07), "iron_dark")
    mb.add_box((0.0, 2.02, 1.66), (1.06, 0.28, 0.12), "stone_light", bevel=0.016)

    # Cute oak mill barrel resting on rear stone stoop (left side)
    bx, by, bz = -0.44, 2.15, 0.21
    mb.add_cone((bx, by, bz + 0.17), 0.18, 0.22, 0.34, "wood_main", segs=10, smooth=True)
    mb.add_cone((bx, by, bz + 0.48), 0.22, 0.18, 0.30, "wood_main", segs=10, smooth=True)
    for hz in (bz + 0.14, bz + 0.33, bz + 0.52):
        mb.add_cone((bx, by, hz), 0.226, 0.226, 0.045, "iron_dark", segs=10)

    # Two plump tied flour sacks resting on rear stoop (right side)
    mb.add_sphere((0.36, 2.16, 0.41), 0.21, "sack_cloth", scale=(1.05, 0.85, 1.15), u_segs=8, v_segs=5,
                  rot=(0.1, 0.15, -0.3))
    mb.add_cone((0.38, 2.16, 0.64), 0.07, 0.11, 0.09, "sack_cloth", segs=8)
    mb.add_cone((0.38, 2.16, 0.60), 0.085, 0.085, 0.035, "wood_dark", segs=8)
    mb.add_sphere((0.57, 2.12, 0.36), 0.17, "sack_cloth", scale=(1.1, 0.85, 0.95), u_segs=7, v_segs=4,
                  rot=(-0.15, -0.25, 0.4))

    # -------------------------------------------------------------------------
    # 4. WARM CREAM-PLASTER UPPER TOWER & TIMBER FRAMING (Z = 2.52 .. 5.66 m)
    # -------------------------------------------------------------------------
    mb.add_cone((0.0, 0.0, 0.5 * (z_stone_top + z_plaster_top)), r_plaster_bot, r_plaster_top,
                z_plaster_top - z_stone_top, "plaster_cream",
                segs=8, rot=(0.0, 0.0, oct_rot_z), smooth=False)

    # 8 Tapered Vertical Corner Timber Posts following the octagon corners
    for ki in range(8):
        kang = -math.pi * 0.5 + oct_rot_z + ki * (math.pi / 4.0)
        p_bot = (math.cos(kang) * (r_plaster_bot + 0.02), math.sin(kang) * (r_plaster_bot + 0.02), z_stone_top + 0.02)
        p_top = (math.cos(kang) * (r_plaster_top + 0.02), math.sin(kang) * (r_plaster_top + 0.02), z_plaster_top - 0.04)
        mb.add_beam_between(p_bot, p_top, 0.15, 0.15, "wood_dark", bevel=0.012)

    # Horizontal Mid-Tower Timber Collar Ring (Z = 4.14 m) & Upper Eave Collar Ring (Z = 5.52 m)
    for z_ring, h_ring, r_extra, mat_r in [
        (4.14, 0.14, 0.07, "wood_main"),
        (5.52, 0.16, 0.09, "wood_dark"),
    ]:
        t = (z_ring - z_stone_top) / (z_plaster_top - z_stone_top)
        rr = r_plaster_bot * (1.0 - t) + r_plaster_top * t + r_extra
        mb.add_cone((0.0, 0.0, z_ring), rr, rr - 0.01, h_ring, mat_r,
                    segs=8, rot=(0.0, 0.0, oct_rot_z), bevel=0.014, smooth=False)

    # Diagonal Tudor/Storybook Timber Cross-Braces (staggered depth -> zero z-fight at X-cross!)
    for fi in range(8):
        fang = -math.pi * 0.5 + fi * (math.pi / 4.0)
        if fi in (1, 3, 5, 7):
            for z_lo, z_hi in ((2.64, 4.06), (4.22, 5.44)):
                ap_lo = plaster_apothem(z_lo) + 0.028
                ap_hi = plaster_apothem(z_hi) + 0.028
                w_lo = ap_lo * math.tan(math.pi / 8.0) * 0.85
                w_hi = ap_hi * math.tan(math.pi / 8.0) * 0.85
                tf_lo = face_frame(fang, ap_lo, z_lo)
                tf_hi = face_frame(fang, ap_hi, z_hi)
                # Beam A slightly prouder, Beam B slightly thinner -> zero coplanar intersection!
                mb.add_beam_between(tf_lo @ Vector((-w_lo, 0.0, 0.0)), tf_hi @ Vector((w_hi, 0.0, 0.0)),
                                    0.085, 0.088, "wood_main")
                mb.add_beam_between(tf_lo @ Vector((w_lo, 0.008, 0.0)), tf_hi @ Vector((-w_hi, 0.008, 0.0)),
                                    0.080, 0.072, "wood_main")
        if fi in (2, 4, 6):
            z_lo, z_hi = 4.22, 5.44
            ap_lo = plaster_apothem(z_lo) + 0.028
            ap_hi = plaster_apothem(z_hi) + 0.028
            w_lo = ap_lo * math.tan(math.pi / 8.0) * 0.84
            tf_lo = face_frame(fang, ap_lo, z_lo)
            tf_hi = face_frame(fang, ap_hi, z_hi)
            # Left & right V-brace meeting near apex with clean depth stagger
            mb.add_beam_between(tf_lo @ Vector((-w_lo, 0.0, 0.0)), tf_hi @ Vector((-0.03, 0.0, 0.0)),
                                0.082, 0.085, "wood_main")
            mb.add_beam_between(tf_lo @ Vector((w_lo, 0.008, 0.0)), tf_hi @ Vector((0.03, 0.008, 0.0)),
                                0.080, 0.072, "wood_main")

    # -------------------------------------------------------------------------
    # 5. DECORATIVE WOOD BALCONY AROUND WAIST (Z = 2.58 .. 3.24 m)
    # -------------------------------------------------------------------------
    z_deck = 2.63
    z_rail_top = 3.20
    r_balc = 2.10  # apothem = 1.94 m -> front edge Y = -1.94 m (clean clearance behind sails!)

    mb.add_cone((0.0, 0.0, z_deck), r_balc, r_balc, 0.11, "wood_light",
                segs=8, rot=(0.0, 0.0, oct_rot_z), bevel=0.014, smooth=False)
    mb.add_cone((0.0, 0.0, z_deck - 0.022), r_balc + 0.03, r_balc + 0.03, 0.06, "wood_dark",
                segs=8, rot=(0.0, 0.0, oct_rot_z), smooth=False)

    balc_corners = []
    for ki in range(8):
        kang = -math.pi * 0.5 + oct_rot_z + ki * (math.pi / 4.0)
        cx = math.cos(kang) * (r_balc - 0.09)
        cy = math.sin(kang) * (r_balc - 0.09)
        balc_corners.append(Vector((cx, cy, 0.0)))

        mb.add_box((cx, cy, (z_deck + z_rail_top) * 0.5 + 0.02), (0.11, 0.11, z_rail_top - z_deck + 0.08),
                   "wood_dark", bevel=0.010, rot=(0.0, 0.0, kang))
        mb.add_sphere((cx, cy, z_rail_top + 0.085), 0.055, "gold", u_segs=6, v_segs=4)

        p_wall = Vector((math.cos(kang) * (r_stone_top - 0.05), math.sin(kang) * (r_stone_top - 0.05), 2.16))
        p_out = Vector((math.cos(kang) * (r_balc - 0.08), math.sin(kang) * (r_balc - 0.08), z_deck - 0.04))
        mb.add_beam_between(p_wall, p_out, 0.095, 0.105, "wood_dark")

    # Top handrail, bottom rail & 3 balusters per octagon side (trimmed cleanly inside posts -> zero coplanar!)
    for i in range(8):
        c0 = balc_corners[i]
        c1 = balc_corners[(i + 1) % 8]
        p0 = c0.lerp(c1, 0.04)
        p1 = c0.lerp(c1, 0.96)
        mb.add_beam_between(Vector((p0.x, p0.y, z_rail_top)), Vector((p1.x, p1.y, z_rail_top)),
                            0.095, 0.075, "wood_main", bevel=0.008)
        mb.add_beam_between(Vector((p0.x, p0.y, z_deck + 0.14)), Vector((p1.x, p1.y, z_deck + 0.14)),
                            0.065, 0.055, "wood_main")
        for bi in (1, 2, 3):
            u = bi / 4.0
            bp = c0.lerp(c1, u)
            mb.add_box((bp.x, bp.y, (z_deck + 0.14 + z_rail_top) * 0.5),
                       (0.052, 0.052, z_rail_top - z_deck - 0.10), "wood_light")

    # -------------------------------------------------------------------------
    # 6. CUTE SHUTTERED WINDOWS WITH FLOWER BOXES (4 FACES!)
    # -------------------------------------------------------------------------
    for fi, wz, has_fl in [
        (0, 3.58, False),
        (2, 3.58, True),
        (4, 3.58, True),
        (6, 3.58, True),
    ]:
        fang = -math.pi * 0.5 + fi * (math.pi / 4.0)
        ap = plaster_apothem(wz)
        # Negative plaster_tilt matches tapered upper plaster wall cleanly!
        add_shuttered_window(mb, fang, ap, wz, -plaster_tilt, has_flowers=has_fl)

    # Cute round attic oculus window on Left & Right upper bay (Z = 4.86 m, staggered muntins!)
    for fi in (2, 6):
        fang = -math.pi * 0.5 + fi * (math.pi / 4.0)
        ap = plaster_apothem(4.86)
        wtf = face_frame(fang, ap, 4.86, tilt_rad=-plaster_tilt)
        mb.add_cone_matrix(wtf @ Euler((math.pi * 0.5, 0.0, 0.0), "XYZ").to_matrix().to_4x4(),
                           0.28, 0.28, 0.14, "trim_white", segs=12)
        mb.add_cone_matrix(wtf @ Matrix.Translation((0.0, -0.065, 0.0)) @ Euler((math.pi * 0.5, 0.0, 0.0), "XYZ").to_matrix().to_4x4(),
                           0.21, 0.21, 0.04, "window_glow", segs=12)
        mb.add_box_matrix(wtf @ Matrix.Translation((0.0, -0.088, 0.0)), (0.42, 0.024, 0.038), "trim_white")
        mb.add_box_matrix(wtf @ Matrix.Translation((0.0, -0.088, 0.0)), (0.038, 0.034, 0.42), "trim_white")

    # -------------------------------------------------------------------------
    # 7. CHARMING SCALLOPED BARN-RED CONICAL ROOF CAP (Z = 5.56 .. 7.50 m)
    # -------------------------------------------------------------------------
    r_roof_base = 1.98
    mb.add_cone((0.0, 0.0, z_roof_eave + 0.05), r_roof_base + 0.04, r_roof_base - 0.06, 0.14,
                "trim_white", segs=16, bevel=0.014, smooth=False)

    z_roof_mid = 6.46
    r_roof_mid = 1.14
    mb.add_cone((0.0, 0.0, 0.5 * (z_roof_eave + 0.10 + z_roof_mid)), r_roof_base - 0.02, r_roof_mid,
                z_roof_mid - (z_roof_eave + 0.10), "roof_red_dark", segs=16, smooth=False)
    mb.add_cone((0.0, 0.0, 0.5 * (z_roof_mid - 0.04 + z_roof_tip)), r_roof_mid + 0.04, 0.20,
                z_roof_tip - (z_roof_mid - 0.04), "roof_red_dark", segs=16, smooth=False)

    # 5 Overlapping Tiers of Smoothly Draped Scalloped Barn-Red Roof Shingles!
    # NEGATIVE tilt_rad tilts each shingle's top INWARD toward apex & rounded scallop bottom DOWN/OUTWARD!
    shingle_tiers = [
        # (z_center, radius_mid, n_tabs, tab_w, tab_len, slope_deg, phase)
        (5.86, 1.76, 16, 0.72, 0.62, 43.0, 0.0),
        (6.24, 1.38, 14, 0.66, 0.60, 41.0, 0.5),
        (6.62, 1.02, 12, 0.58, 0.56, 39.0, 0.0),
        (7.00, 0.68, 10, 0.48, 0.52, 37.0, 0.5),
        (7.32, 0.38, 8,  0.34, 0.42, 34.0, 0.0),
    ]
    for ti, (tz, tr, n_tabs, tw, tl, slope_deg, phase) in enumerate(shingle_tiers):
        for si in range(n_tabs):
            ang = (si + phase) * (2.0 * math.pi / n_tabs)
            # Slight per-tier and alternating radial offset prevents any coplanar z-fighting
            rad_off = tr + 0.032 + ti * 0.008 + (si % 2) * 0.012
            stf = face_frame(ang, rad_off, tz, tilt_rad=-math.radians(slope_deg))
            mat_sh = "roof_red" if (ti + si) % 2 == 0 else "roof_red_dark"
            mb.add_scallop_shingle(stf, tw, tl, 0.064, mat_sh)

    # Front mini gable dormer hood over the windshaft exit (-Y side, tucked neatly under eave)
    hood_y = -1.62
    hood_z = 5.44
    mb.add_box((0.0, hood_y + 0.28, hood_z - 0.16), (0.86, 0.80, 0.72), "plaster_cream", bevel=0.012)
    for sx in (-1, 1):
        gtf = (
            Matrix.Translation((sx * 0.35, hood_y + 0.16, hood_z + 0.23))
            @ Euler((0.0, sx * math.radians(36.0), 0.0), "XYZ").to_matrix().to_4x4()
        )
        slab_len = 1.06 if sx < 0 else 1.04
        mb.add_box_matrix(gtf, (0.70, slab_len, 0.09), "roof_red", bevel=0.012)
        mb.add_box_matrix(gtf @ Matrix.Translation((0.0, -slab_len * 0.5 + 0.03, -0.02)),
                          (0.73, 0.085, 0.10), "trim_white")
    mb.add_box((0.0, hood_y + 0.16, hood_z + 0.44), (0.15, 1.10, 0.12), "trim_white", bevel=0.012)

    # -------------------------------------------------------------------------
    # 8. GOLDEN WEATHERVANE & 3D PIG-CREST FINIAL (Z = 7.42 .. 8.39 m -> ~30.0 studs!)
    # -------------------------------------------------------------------------
    mb.add_cone((0.0, 0.0, 7.50), 0.34, 0.12, 0.20, "bronze", segs=10, smooth=False)
    mb.add_sphere((0.0, 0.0, 7.65), 0.14, "gold", u_segs=9, v_segs=6)
    mb.add_cone((0.0, 0.0, 7.90), 0.032, 0.024, 0.56, "gold", segs=8)
    # Compass cardinal crossbars (staggered Z height -> zero coplanar intersection!)
    mb.add_box((0.0, 0.0, 7.86), (0.58, 0.034, 0.036), "bronze")
    mb.add_box((0.0, 0.0, 7.86), (0.028, 0.58, 0.026), "bronze")
    for ax, ay in ((-0.30, 0.0), (0.30, 0.0), (0.0, -0.30), (0.0, 0.30)):
        mb.add_sphere((ax, ay, 7.86), 0.036, "gold", u_segs=6, v_segs=4)

    # Weathervane directional arrow bar at Z = 8.03 m
    mb.add_box((0.0, 0.0, 8.03), (0.84, 0.034, 0.038), "gold")
    mb.add_cone((0.46, 0.0, 8.03), 0.075, 0.008, 0.16, "gold", segs=4,
                rot=(0.0, math.pi * 0.5, 0.0))
    mb.add_box((-0.42, 0.0, 8.03), (0.14, 0.026, 0.14), "gold",
               rot=(0.0, math.radians(45.0), 0.0))

    # Adorable Golden Piglet Crest perched right atop the weathervane arrow (peak Z ~ 8.39 m!)
    pig_z = 8.16
    mb.add_sphere((0.0, 0.0, pig_z), 0.115, "gold", scale=(1.32, 0.88, 0.92), u_segs=9, v_segs=6)
    mb.add_sphere((0.14, 0.0, pig_z + 0.035), 0.082, "gold", scale=(1.05, 0.92, 0.95), u_segs=8, v_segs=5)
    mb.add_cone((0.225, 0.0, pig_z + 0.025), 0.045, 0.038, 0.055, "gold", segs=8,
                rot=(0.0, math.pi * 0.5, 0.0))
    for sy in (-1, 1):
        mb.add_cone((0.12, sy * 0.052, pig_z + 0.105), 0.038, 0.008, 0.075, "gold", segs=5,
                    rot=(sy * math.radians(-22.0), math.radians(-12.0), 0.0))
    for lx in (-0.07, 0.07):
        for ly in (-0.042, 0.042):
            mb.add_cone((lx, ly, pig_z - 0.095), 0.022, 0.026, 0.085, "gold", segs=6)
    mb.add_sphere((-0.165, 0.0, pig_z + 0.025), 0.034, "gold", scale=(1.1, 0.8, 1.1), u_segs=6, v_segs=4)

    # -------------------------------------------------------------------------
    # 9. GRAND 4-BLADE TIMBER-LATTICE & CREAM-CANVAS SAIL ROTOR (-Y FRONT HUB)
    # -------------------------------------------------------------------------
    hub_center = Vector((0.0, -2.22, 5.10))
    shaft_tilt = math.radians(-5.0)
    hub_tf = Matrix.Translation(hub_center) @ Euler((shaft_tilt, 0.0, 0.0), "XYZ").to_matrix().to_4x4()

    mb.add_cone_matrix(
        hub_tf @ Matrix.Translation((0.0, 0.58, 0.0)) @ Euler((math.pi * 0.5, 0.0, 0.0), "XYZ").to_matrix().to_4x4(),
        0.24, 0.27, 1.32, "wood_dark", segs=8
    )
    mb.add_cone_matrix(
        hub_tf @ Matrix.Translation((0.0, 0.08, 0.0)) @ Euler((math.pi * 0.5, 0.0, 0.0), "XYZ").to_matrix().to_4x4(),
        0.31, 0.34, 0.34, "bronze", segs=12
    )
    mb.add_cone_matrix(
        hub_tf @ Matrix.Translation((0.0, -0.15, 0.0)) @ Euler((math.pi * 0.5, 0.0, 0.0), "XYZ").to_matrix().to_4x4(),
        0.22, 0.31, 0.22, "bronze", segs=12, smooth=True
    )
    mb.add_sphere_matrix(hub_tf @ Matrix.Translation((0.0, -0.24, 0.0)), 0.20, "bronze",
                         scale=(1.0, 0.72, 1.0), u_segs=10, v_segs=6)
    mb.add_sphere_matrix(hub_tf @ Matrix.Translation((0.0, -0.37, 0.0)), 0.075, "gold", u_segs=7, v_segs=5)
    for ri in range(8):
        rang = ri * math.pi / 4.0
        mb.add_sphere_matrix(
            hub_tf @ Matrix.Translation((math.cos(rang) * 0.27, -0.18, math.sin(rang) * 0.27)),
            0.030, "gold", u_segs=5, v_segs=3
        )

    blade_len = 4.16
    sail_r0 = 0.88
    sail_r1 = 4.10
    u_lead = -0.14
    u_trail = 0.58

    for bi in range(4):
        theta = math.radians(45.0 + bi * 90.0)
        btf = hub_tf @ Euler((0.0, theta, 0.0), "XYZ").to_matrix().to_4x4()

        # 1. Main tapered heavy oak stock/spar (stays cleanly forward of rear lattice rungs)
        mb.add_cone_matrix(
            btf @ Matrix.Translation((0.0, -0.005, blade_len * 0.5 + 0.04)) @ Euler((0.0, 0.0, math.pi / 4.0), "XYZ").to_matrix().to_4x4(),
            0.135, 0.072, blade_len, "wood_dark", segs=4
        )
        mb.add_box_matrix(btf @ Matrix.Translation((0.0, 0.0, 0.42)), (0.21, 0.21, 0.12), "bronze", bevel=0.012)

        # 2. Outer trailing rail + mid longitudinal lattice rail + narrow leading trim rail
        #    Positioned at Y = +0.032, depth 0.044 (Y in [0.010, 0.054])
        rail_len = sail_r1 - sail_r0 + 0.09
        rail_zc = 0.5 * (sail_r0 + sail_r1)
        mb.add_box_matrix(btf @ Matrix.Translation((u_trail, 0.032, rail_zc)), (0.052, 0.044, rail_len), "wood_main")
        mb.add_box_matrix(btf @ Matrix.Translation((u_trail * 0.50, 0.032, rail_zc)), (0.042, 0.040, rail_len), "wood_main")
        mb.add_box_matrix(btf @ Matrix.Translation((u_lead, 0.032, rail_zc)), (0.046, 0.044, rail_len), "wood_light")

        # 3. 7 Transverse timber lattice rungs (proud slightly past rails in X & offset in Y -> zero coplanar!)
        #    Positioned at Y = +0.068, depth 0.038 (Y in [0.049, 0.087])
        n_rungs = 7
        for ri in range(n_rungs):
            rz = sail_r0 + (sail_r1 - sail_r0) * (ri / (n_rungs - 1))
            mb.add_box_matrix(
                btf @ Matrix.Translation((0.5 * (u_lead + u_trail), 0.068, rz)),
                (u_trail - u_lead + 0.095, 0.038, 0.054),
                "wood_light" if ri in (0, n_rungs - 1) else "wood_main"
            )

        # 4. Warm-Cream Billowed Canvas Sail Panel + Barn-Red tip band
        mb.add_billowed_sail(
            btf @ Matrix.Translation((0.0, -0.025, 0.0)),
            r_start=sail_r0 + 0.06,
            r_end=sail_r1 - 0.52,
            u_start=0.04,
            u_end=u_trail - 0.02,
            thickness=0.036,
            billow=0.065,
            mat_key="sail_canvas",
            segs_r=5,
        )
        mb.add_billowed_sail(
            btf @ Matrix.Translation((0.0, -0.028, 0.0)),
            r_start=sail_r1 - 0.55,
            r_end=sail_r1 - 0.06,
            u_start=0.035,
            u_end=u_trail - 0.015,
            thickness=0.048,
            billow=0.058,
            mat_key="roof_red",
            segs_r=2,
        )
        for rz in (sail_r0 + 0.14, 0.5 * (sail_r0 + sail_r1), sail_r1 - 0.14):
            mb.add_box_matrix(btf @ Matrix.Translation((0.055, -0.032, rz)), (0.12, 0.065, 0.055), "bronze")

    return mb.finalize("SM_ValleyWindmill")


def assign_baked_material(ob, baked_maps):
    mat = bpy.data.materials.new("M_ValleyWindmill")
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


def render_previews(ob, out_front, out_back, out_kit_copy):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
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
    sc.render.resolution_y = 960
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass

    # Bright cheerful storybook sky backdrop
    world = bpy.data.worlds.new("PreviewWorld")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.36, 0.50, 0.66, 1.0)
        bg.inputs["Strength"].default_value = 0.90

    # Soft grassy-neutral ground disc for clean contact shadow
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=10.0, depth=0.04, location=(0.0, 0.0, -0.021))
    ground = bpy.context.active_object
    g_mat = bpy.data.materials.new("PreviewGround")
    g_mat.use_nodes = True
    g_bsdf = g_mat.node_tree.nodes.get("Principled BSDF")
    g_bsdf.inputs["Base Color"].default_value = (0.34, 0.44, 0.30, 1.0)
    g_bsdf.inputs["Roughness"].default_value = 0.88
    ground.data.materials.append(g_mat)

    # 3-point warm sunlit daylight rig
    lights = []
    for lname, ltype, loc, rot_deg, energy, col, size in [
        ("KeySun", "SUN", (8.0, -10.0, 12.0), (46, 10, 34), 3.0, (1.0, 0.96, 0.88), 0.1),
        ("FillArea", "AREA", (-9.0, -7.0, 6.5), (62, 0, -52), 450.0, (0.85, 0.93, 1.0), 5.0),
        ("RimArea", "AREA", (6.0, 10.0, 8.5), (56, 0, 148), 550.0, (1.0, 0.94, 0.84), 4.5),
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
    cam_d.lens = 45.0
    cam = bpy.data.objects.new("PreviewCam", cam_d)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    def aim_and_render(cam_loc, target, out_path):
        cam.location = Vector(cam_loc)
        direction = Vector(target) - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = out_path
        bpy.ops.render.render(write_still=True)

    # View 1: Front 3/4 Hero View (-Y front sails, door, balcony, scalloped red roof & golden pig finial)
    aim_and_render((9.2, -16.2, 5.4), (0.0, -0.1, 4.25), out_front)
    shutil.copy2(out_front, out_kit_copy)

    # View 2: Back/Side 3/4 View (+Y rear stoop, barrels, sacks, shuttered windows & full profile)
    aim_and_render((-10.6, 13.8, 5.6), (0.0, 0.0, 4.25), out_back)

    for tmp in [ground, cam] + lights:
        bpy.data.objects.remove(tmp, do_unlink=True)


def main():
    os.makedirs(KIT_DIR, exist_ok=True)
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(EXPORT_DIR, exist_ok=True)
    os.makedirs(BRAIN_DIR, exist_ok=True)

    reset_scene()
    mats = create_materials()
    ob = build_windmill_geometry(mats)

    dims = ob.dimensions
    print(f"[BUILD] {ob.name} dims (m): {dims.x:.3f} W x {dims.y:.3f} D x {dims.z:.3f} H")
    print(f"[BUILD] {ob.name} dims (studs): {dims.x/STUDS_TO_M:.2f} W x {dims.y/STUDS_TO_M:.2f} D x {dims.z/STUDS_TO_M:.2f} H")

    # Fast pre-bake geometry QA gate
    pre_qa = qa_check.run(objects=[ob.name], profile="roblox", uv=False)
    print("[PRE_QA] tris:", pre_qa["objects"][ob.name]["tris"],
          "errors:", len(pre_qa["errors"]), "warnings:", len(pre_qa["warnings"]),
          "ground_z:", pre_qa["ground_z"])
    if not pre_qa["pass"]:
        print("[PRE_QA] FAILED:", json.dumps(pre_qa["errors"], indent=2))
        sys.exit(2)

    # Save pre-bake blend
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    # 1. UV Pack (1024px, margin 8px, angle=88 keeps beveled/pillowed parts cohesive with zero fallback)
    uv_res = uv_pack.run(objects=[ob.name], method="smart", angle=88.0, res=1024, margin_px=8, shape="CONVEX")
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
            name="ValleyWindmill",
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
            name="ValleyWindmill",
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

    # 6. Render Front 3/4 Hero and Back/Side 3/4 Previews
    front_png = os.path.join(BRAIN_DIR, "preview_windmill_front_34.png")
    back_png = os.path.join(BRAIN_DIR, "preview_windmill_back_side.png")
    kit_png = os.path.join(KIT_DIR, "preview_colored.png")
    render_previews(ob, front_png, back_png, kit_png)
    print(f"[PREVIEWS] {front_png} | {back_png}")

    # Re-save clean blend without temp lights/cam & write build_report.json
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    report = {
        "asset": ob.name,
        "glb_path": GLB_PATH,
        "glb_bytes": os.path.getsize(GLB_PATH),
        "blend_path": BLEND_PATH,
        "dims_m": [round(dims.x, 4), round(dims.y, 4), round(dims.z, 4)],
        "dims_studs": [round(dims.x / STUDS_TO_M, 2), round(dims.y / STUDS_TO_M, 2), round(dims.z / STUDS_TO_M, 2)],
        "uv_pack": uv_res,
        "bake": bake_res,
        "qa": qa_res,
        "export": exp_res,
        "previews": [front_png, back_png, kit_png],
    }
    report_path = os.path.join(KIT_DIR, "build_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"[REPORT] {report_path} | GLB bytes: {report['glb_bytes']}")


if __name__ == "__main__":
    main()
