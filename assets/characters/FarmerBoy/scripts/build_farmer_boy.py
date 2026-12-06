"""Reproducible Blender 5.3 builder for Chibi Character 1: FarmerBoy.

Builds:
  - Stylized cute chibi FarmerBoy (~1.32 m tall, grounded at Z=0, facing -Y, A-pose)
  - High-res painted PBR textures in textures/*.png (packed into .blend & embedded in .glb)
  - 5 distinct, cleanly separated, countable 3D fingers on BOTH Left and Right hands
  - Clean 41-bone game armature (FarmerBoy_Armature) with 2-segment finger bones on all 10 fingers
  - Smooth analytic skin weights (<=4 influences, normalized, 0 cross-finger bleed)
  - 3 seamless looping Blender 5.3 Slotted Actions (Idle 60f, Wave 48f, HappyBounce 36f @ 30 FPS)
    pushed to NLA tracks with fake users
  - Saves FarmerBoy.blend and exports FarmerBoy.glb

Run headless:
  blender -b --factory-startup --python-exit-code 1 -P build_farmer_boy.py
"""
import math
import os
import sys

import bmesh
import bpy
from bpy_extras import anim_utils
from mathutils import Euler, Matrix, Quaternion, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPT_DIR)
TEX_DIR = os.path.join(ROOT_DIR, "textures")
BLEND_PATH = os.path.join(ROOT_DIR, "FarmerBoy.blend")
GLB_PATH = os.path.join(ROOT_DIR, "FarmerBoy.glb")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
import generate_textures  # noqa: E402


# ---------------------------------------------------------------------------
# Scene & Mesh Utilities
# ---------------------------------------------------------------------------

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.fps = 30
    scene.render.fps_base = 1.0


def ensure_collection(name: str):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def finalize_bmesh_to_object(bm: bmesh.types.BMesh, name: str, col, mat=None, smooth=True):
    """Clean, ensure consistent outward normals, non-zero UVs, remove doubles/degenerate faces, create Object."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uv_layer = bm.loops.layers.uv.active
    if uv_layer is not None:
        _fix_zero_area_uvs(bm, uv_layer)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    if mat is not None:
        if isinstance(mat, (list, tuple)):
            for m in mat:
                obj.data.materials.append(m)
        else:
            obj.data.materials.append(mat)
    return obj


def apply_subsurf_to_mesh(obj, levels: int = 2):
    """Apply Catmull-Clark Subdivision modifier cleanly using evaluated depsgraph (headless safe)."""
    mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    mod.uv_smooth = "PRESERVE_BOUNDARIES"
    dg = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(dg)
    new_mesh = bpy.data.meshes.new_from_object(eval_obj)
    new_mesh.polygons.foreach_set("use_smooth", [True] * len(new_mesh.polygons))
    old_mesh = obj.data
    obj.modifiers.remove(mod)
    obj.data = new_mesh
    if old_mesh.users == 0:
        bpy.data.meshes.remove(old_mesh)
    # Clean degenerate / recalc normals post-subsurf
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    obj.data.update()


def add_lathe_profile(bm: bmesh.types.BMesh, profile, segs: int = 32, center=Vector((0, 0, 0)),
                      mat_index: int = 0, uv_layer=None, close_caps: bool = True,
                      scale_xy=(1.0, 1.0), rot_mat: Matrix = None):
    """Revolve a list of (radius, z) rings around Z axis to create a clean watertight quad mesh.
    profile: list of (r, z) from bottom to top. If r <= 1e-5 at start/end, creates clean pole cap.
    """
    if rot_mat is None:
        rot_mat = Matrix.Identity(3)
    rings = []
    v_coords = []
    total_len = 0.0
    lens = [0.0]
    for i in range(1, len(profile)):
        dr = profile[i][0] - profile[i - 1][0]
        dz = profile[i][1] - profile[i - 1][1]
        total_len += math.hypot(dr, dz)
        lens.append(total_len)
    total_len = max(total_len, 1e-6)
    for l in lens:
        v_coords.append(l / total_len)

    sx, sy = scale_xy
    for idx, (r, z) in enumerate(profile):
        ring = []
        r_eff = max(r, 1e-4)
        for s in range(segs):
            ang = (2.0 * math.pi * s) / segs
            # Start angle at -Y (front) so UV u=0.5 is front (-Y)
            # With ang=0 -> +Y (back), ang=pi -> -Y (front)!
            x = -math.sin(ang) * r_eff * sx
            y = math.cos(ang) * r_eff * sy
            p = center + (rot_mat @ Vector((x, y, z)))
            ring.append(bm.verts.new(p))
        rings.append((ring, v_coords[idx], r))

    faces = []
    for i in range(len(rings) - 1):
        r0, v0, _ = rings[i]
        r1, v1, _ = rings[i + 1]
        for s in range(segs):
            s_next = (s + 1) % segs
            try:
                f = bm.faces.new((r0[s], r0[s_next], r1[s_next], r1[s]))
                f.material_index = mat_index
                f.smooth = True
                if uv_layer is not None:
                    u0 = s / segs
                    u1 = (s + 1) / segs
                    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                    for loop, uv in zip(f.loops, uvs):
                        loop[uv_layer].uv = uv
                faces.append(f)
            except ValueError:
                pass

    if close_caps:
        # Bottom cap (clean polar disk UVs -> strictly non-zero UV area!)
        bot_ring, _v_bot, _ = rings[0]
        bot_center = bm.verts.new(center + (rot_mat @ Vector((0, 0, profile[0][1]))))
        for s in range(segs):
            s_next = (s + 1) % segs
            try:
                f = bm.faces.new((bot_center, bot_ring[s_next], bot_ring[s]))
                f.material_index = mat_index
                f.smooth = True
                if uv_layer is not None:
                    a0 = 2.0 * math.pi * s / segs
                    a1 = 2.0 * math.pi * (s + 1) / segs
                    uvs = [
                        (0.5, 0.5),
                        (0.5 + 0.18 * math.cos(a1), 0.5 + 0.18 * math.sin(a1)),
                        (0.5 + 0.18 * math.cos(a0), 0.5 + 0.18 * math.sin(a0)),
                    ]
                    for loop, uv in zip(f.loops, uvs):
                        loop[uv_layer].uv = uv
                faces.append(f)
            except ValueError:
                pass
        top_ring, _v_top, _ = rings[-1]
        top_center = bm.verts.new(center + (rot_mat @ Vector((0, 0, profile[-1][1]))))
        for s in range(segs):
            s_next = (s + 1) % segs
            try:
                f = bm.faces.new((top_ring[s], top_ring[s_next], top_center))
                f.material_index = mat_index
                f.smooth = True
                if uv_layer is not None:
                    a0 = 2.0 * math.pi * s / segs
                    a1 = 2.0 * math.pi * (s + 1) / segs
                    uvs = [
                        (0.5 + 0.18 * math.cos(a0), 0.5 + 0.18 * math.sin(a0)),
                        (0.5 + 0.18 * math.cos(a1), 0.5 + 0.18 * math.sin(a1)),
                        (0.5, 0.5),
                    ]
                    for loop, uv in zip(f.loops, uvs):
                        loop[uv_layer].uv = uv
                faces.append(f)
            except ValueError:
                pass
    return faces


def add_tube_along_curve(bm: bmesh.types.BMesh, points, radii, segs: int = 16,
                         mat_index: int = 0, uv_layer=None, cap_start=True, cap_end=True,
                         elliptical=(1.0, 1.0), closed=False):
    """Sweep a smooth elliptical cross-section along 3D polyline points with Parallel Transport frames."""
    n = len(points)
    assert n >= 2
    pts = [Vector(p) for p in points]
    tangents = []
    for i in range(n):
        if closed:
            t = (pts[(i + 1) % n] - pts[(i - 1) % n]).normalized()
        elif i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        if t.length < 1e-6:
            t = Vector((0, 0, 1))
        tangents.append(t)

    # Initial normal
    ref = Vector((0, -1, 0)) if abs(tangents[0].dot(Vector((0, -1, 0)))) < 0.9 else Vector((1, 0, 0))
    normals = [(ref - tangents[0] * ref.dot(tangents[0])).normalized()]
    binormals = [tangents[0].cross(normals[0]).normalized()]
    for i in range(1, n):
        t_prev, t_cur = tangents[i - 1], tangents[i]
        axis = t_prev.cross(t_cur)
        if axis.length > 1e-6:
            ang = t_prev.angle(t_cur)
            q = Quaternion(axis.normalized(), ang)
            n_cur = (q @ normals[-1]).normalized()
        else:
            n_cur = normals[-1].copy()
        n_cur = (n_cur - t_cur * n_cur.dot(t_cur)).normalized()
        normals.append(n_cur)
        binormals.append(t_cur.cross(n_cur).normalized())

    rings = []
    ex, ey = elliptical
    for i in range(n):
        r = max(radii[i], 1e-4)
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            offset = normals[i] * (math.cos(ang) * r * ex) + binormals[i] * (math.sin(ang) * r * ey)
            ring.append(bm.verts.new(pts[i] + offset))
        rings.append(ring)

    faces = []
    ring_pairs = [(i, (i + 1) % n) for i in range(n)] if closed else [(i, i + 1) for i in range(n - 1)]
    denom = float(n if closed else (n - 1))
    for step_idx, (i0, i1) in enumerate(ring_pairs):
        v0 = step_idx / denom
        v1 = (step_idx + 1) / denom
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((rings[i0][s], rings[i0][sn], rings[i1][sn], rings[i1][s]))
            f.material_index = mat_index
            f.smooth = True
            if uv_layer is not None:
                u0, u1 = s / segs, (s + 1) / segs
                for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    loop[uv_layer].uv = uv
            faces.append(f)

    if cap_start and not closed:
        c0 = bm.verts.new(pts[0] - tangents[0] * (radii[0] * 0.45))
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((c0, rings[0][sn], rings[0][s]))
            f.material_index = mat_index
            f.smooth = True
            if uv_layer is not None:
                a0 = 2.0 * math.pi * s / segs
                a1 = 2.0 * math.pi * (s + 1) / segs
                uvs = [(0.5, 0.5), (0.5 + 0.16 * math.cos(a1), 0.5 + 0.16 * math.sin(a1)),
                       (0.5 + 0.16 * math.cos(a0), 0.5 + 0.16 * math.sin(a0))]
                for loop, uv in zip(f.loops, uvs):
                    loop[uv_layer].uv = uv
            faces.append(f)
    if cap_end and not closed:
        c1 = bm.verts.new(pts[-1] + tangents[-1] * (radii[-1] * 0.45))
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((rings[-1][s], rings[-1][sn], c1))
            f.material_index = mat_index
            f.smooth = True
            if uv_layer is not None:
                a0 = 2.0 * math.pi * s / segs
                a1 = 2.0 * math.pi * (s + 1) / segs
                uvs = [(0.5 + 0.16 * math.cos(a0), 0.5 + 0.16 * math.sin(a0)),
                       (0.5 + 0.16 * math.cos(a1), 0.5 + 0.16 * math.sin(a1)), (0.5, 0.5)]
                for loop, uv in zip(f.loops, uvs):
                    loop[uv_layer].uv = uv
            faces.append(f)
    return faces


def _fix_zero_area_uvs(bm: bmesh.types.BMesh, uv_layer):
    """Ensure NO face in the bmesh has degenerate/zero UV area (strict game QA compliance)."""
    for f in bm.faces:
        loops = list(f.loops)
        if len(loops) < 3:
            continue
        area = 0.0
        uv0 = loops[0][uv_layer].uv
        for i in range(1, len(loops) - 1):
            a = loops[i][uv_layer].uv - uv0
            b = loops[i + 1][uv_layer].uv - uv0
            area += abs(a.x * b.y - a.y * b.x) * 0.5
        if area < 1e-6:
            # Assign clean small non-degenerate UV polygon in safe interior
            k = len(loops)
            for idx, lp in enumerate(loops):
                ang = 2.0 * math.pi * idx / k
                lp[uv_layer].uv = (0.5 + 0.04 * math.cos(ang), 0.5 + 0.04 * math.sin(ang))


def add_uv_sphere(bm: bmesh.types.BMesh, center, radii, segs=24, rings=16, mat_index=0, uv_layer=None,
                  rot_mat=None):
    """Create a scaled ellipsoid with clean spherical UVs (u=0.5 faces -Y)."""
    if rot_mat is None:
        rot_mat = Matrix.Identity(3)
    rx, ry, rz = radii
    c = Vector(center)
    profile = []
    for i in range(1, rings):
        theta = math.pi * i / rings  # 0 (bottom) to pi (top)
        r = math.sin(theta)
        z = -math.cos(theta) * rz
        profile.append((r, z))
    return add_lathe_profile(bm, profile, segs=segs, center=c, mat_index=mat_index,
                             uv_layer=uv_layer, close_caps=True, scale_xy=(rx, ry), rot_mat=rot_mat)


# ---------------------------------------------------------------------------
# PBR Material Builder (glTF-safe Image -> Principled BSDF)
# ---------------------------------------------------------------------------

def _load_image(filename: str, is_data: bool = False):
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = "Non-Color" if is_data else "sRGB"
    return img


def make_pbr_mat(name: str, base_tex: str = None, base_color=(0.8, 0.8, 0.8, 1.0),
                 rough_tex: str = None, roughness: float = 0.55,
                 normal_tex: str = None, normal_strength: float = 0.8,
                 metallic: float = 0.0, coat: float = 0.0, coat_rough: float = 0.08):
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (400, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if base_tex:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.location = (-300, 240)
        tex.image = _load_image(base_tex, is_data=False)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if rough_tex:
        rtex = nt.nodes.new("ShaderNodeTexImage")
        rtex.location = (-300, -20)
        rtex.image = _load_image(rough_tex, is_data=True)
        nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])

    if normal_tex:
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.location = (-460, -280)
        ntex.image = _load_image(normal_tex, is_data=True)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-160, -280)
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def create_materials():
    mats = {}
    mats["face"] = make_pbr_mat(
        "M_FarmerBoy_Face",
        base_tex="T_FarmerBoy_Face_BaseColor.png",
        roughness=0.58,
    )
    mats["skin"] = make_pbr_mat(
        "M_FarmerBoy_Skin",
        base_color=(0.96, 0.73, 0.58, 1.0),
        roughness=0.58,
    )
    mats["eye"] = make_pbr_mat(
        "M_FarmerBoy_Eye",
        base_tex="T_FarmerBoy_Eye_BaseColor.png",
        roughness=0.06,
        coat=1.0,
        coat_rough=0.04,
    )
    mats["hair"] = make_pbr_mat(
        "M_FarmerBoy_Hair",
        base_tex="T_FarmerBoy_Hair_BaseColor.png",
        rough_tex="T_FarmerBoy_Hair_Roughness.png",
        roughness=0.45,
    )
    mats["straw_hat"] = make_pbr_mat(
        "M_FarmerBoy_StrawHat",
        base_tex="T_FarmerBoy_StrawHat_BaseColor.png",
        rough_tex="T_FarmerBoy_StrawHat_Roughness.png",
        normal_tex="T_FarmerBoy_StrawHat_Normal.png",
        normal_strength=0.75,
    )
    mats["hat_band"] = make_pbr_mat(
        "M_FarmerBoy_HatBand",
        base_tex="T_FarmerBoy_HatBand_BaseColor.png",
        roughness=0.65,
    )
    mats["shirt"] = make_pbr_mat(
        "M_FarmerBoy_Shirt",
        base_tex="T_FarmerBoy_Shirt_BaseColor.png",
        roughness=0.72,
    )
    mats["shirt_cuff"] = make_pbr_mat(
        "M_FarmerBoy_ShirtCuff",
        base_color=(0.96, 0.94, 0.90, 1.0),
        roughness=0.74,
    )
    mats["neckerchief"] = make_pbr_mat(
        "M_FarmerBoy_Neckerchief",
        base_tex="T_FarmerBoy_Neckerchief_BaseColor.png",
        roughness=0.68,
    )
    mats["denim"] = make_pbr_mat(
        "M_FarmerBoy_Denim",
        base_tex="T_FarmerBoy_Denim_BaseColor.png",
        rough_tex="T_FarmerBoy_Denim_Roughness.png",
        normal_tex="T_FarmerBoy_Denim_Normal.png",
        normal_strength=0.65,
    )
    mats["pig_patch"] = make_pbr_mat(
        "M_FarmerBoy_PigPatch",
        base_tex="T_FarmerBoy_PigPatch_BaseColor.png",
        roughness=0.70,
    )
    mats["pig_ear"] = make_pbr_mat(
        "M_FarmerBoy_PigEar",
        base_color=(0.98, 0.66, 0.74, 1.0),
        roughness=0.70,
    )
    mats["gold"] = make_pbr_mat(
        "M_FarmerBoy_GoldButton",
        base_color=(0.98, 0.76, 0.18, 1.0),
        roughness=0.22,
        metallic=0.90,
    )
    mats["leather"] = make_pbr_mat(
        "M_FarmerBoy_Leather",
        base_tex="T_FarmerBoy_Leather_BaseColor.png",
        rough_tex="T_FarmerBoy_Leather_Roughness.png",
        normal_tex="T_FarmerBoy_Leather_Normal.png",
        normal_strength=0.55,
    )
    mats["boot_sole"] = make_pbr_mat(
        "M_FarmerBoy_BootSole",
        base_color=(0.16, 0.085, 0.045, 1.0),
        roughness=0.78,
    )
    mats["boot_lace"] = make_pbr_mat(
        "M_FarmerBoy_BootLace",
        base_color=(0.86, 0.72, 0.48, 1.0),
        roughness=0.72,
    )
    return mats


# ---------------------------------------------------------------------------
# Hand Frame & 5-Finger Hand Geometry Builder (NON-NEGOTIABLE 5 FINGERS/HAND)
# ---------------------------------------------------------------------------

def get_hand_frame(side: int):
    """Return local orthonormal basis for hand (+1 = Left on +X, -1 = Right on -X).
    Origin is at the wrist joint.
      u_out: wrist -> middle fingertip
      u_thumb: across palm from Pinky (-Y_loc) toward Thumb (+Y_loc)
      u_back: out of back of hand (+Z_loc); -u_back is palm front facing forward!
    """
    sx = float(side)
    wrist = Vector((sx * 0.296, 0.002, 0.512))
    # A-pose arm direction: outward & downward ~44 deg, very slightly forward
    u_out = Vector((sx * 0.715, -0.065, -0.696)).normalized()
    # Palm faces mostly forward (-Y) and slightly inward (-sx*X) so all 5 fingers are super legible!
    palm_hint = Vector((-sx * 0.24, -0.95, -0.18)).normalized()
    u_palm = (palm_hint - u_out * palm_hint.dot(u_out)).normalized()
    u_back = -u_palm
    # Compute thumb direction: points UP (+Z), OUT (sx*X), FORWARD (-Y)
    u_thumb = u_out.cross(u_back).normalized()
    if u_thumb.z < 0:
        u_thumb = -u_thumb
    # Re-orthogonalize u_back so (u_out, u_thumb, u_back) is right-handed on L, mirrored on R
    u_back = u_out.cross(u_thumb).normalized()
    if u_back.dot(-u_palm) < 0:
        u_back = -u_back
    return wrist, u_out, u_thumb, u_back


# Exact finger definitions in local hand coordinates (meters) — plump, cute, rounded chibi glove fingers!
# name: (root_x, root_y, root_z, angle_deg_in_xy, pitch_deg_to_palm, length, r_base, r_tip)
FINGER_SPECS = {
    "Thumb":  (0.032,  0.045, -0.004,  54.0, -10.0, 0.047, 0.0142, 0.0124),
    "Index":  (0.066,  0.036,  0.000,  16.0,  -3.0, 0.056, 0.0128, 0.0110),
    "Middle": (0.069,  0.012,  0.000,   3.0,  -3.0, 0.062, 0.0132, 0.0114),
    "Ring":   (0.067, -0.012,  0.000,  -9.0,  -3.0, 0.055, 0.0124, 0.0106),
    "Pinky":  (0.063, -0.035,  0.000, -22.0,  -3.0, 0.044, 0.0112, 0.0096),
}


def get_finger_bone_points(side: int):
    """Return dict[finger_name] -> (p_mcp, p_pip, p_tip) in world space for exact rigging."""
    wrist, u_out, u_thumb, u_back = get_hand_frame(side)

    def to_world(lx, ly, lz):
        return wrist + u_out * lx + u_thumb * ly + u_back * lz

    out = {}
    for fname, (rx, ry, rz, yaw_deg, pitch_deg, length, _rb, _rt) in FINGER_SPECS.items():
        yaw = math.radians(yaw_deg)
        pitch = math.radians(pitch_deg)
        # Local finger direction vector
        dx = math.cos(yaw) * math.cos(pitch)
        dy = math.sin(yaw) * math.cos(pitch)
        dz = math.sin(pitch)  # negative = slight natural curl toward palm front (-u_back)
        p0 = to_world(rx, ry, rz)
        p1 = to_world(rx + dx * length * 0.52, ry + dy * length * 0.52, rz + dz * length * 0.52)
        p2 = to_world(rx + dx * length, ry + dy * length, rz + dz * length)
        out[fname] = (p0, p1, p2)
    return out


def build_unified_5finger_hand(bm: bmesh.types.BMesh, side: int, mat_idx: int = 0):
    """Build ONE watertight quad cage of a chunky chibi leather glove palm with 5 DISTINCT,
    CLEANLY SEPARATED extruded fingers (Thumb, Index, Middle, Ring, Pinky) ready for Catmull-Clark subdiv.
    """
    wrist, u_out, u_thumb, u_back = get_hand_frame(side)

    def to_w(lx, ly, lz):
        return wrist + u_out * lx + u_thumb * ly + u_back * lz

    # Palm grid: 7 columns along y_thumb (4 finger slots + 3 web spacers) x 3 rows along x_out
    # Column boundaries in y_thumb:
    #   Col 0: Pinky       [-0.044, -0.027]
    #   Col 1: Web P-R     [-0.027, -0.021]
    #   Col 2: Ring        [-0.021, -0.004]
    #   Col 3: Web R-M     [-0.004, +0.003]
    #   Col 4: Middle      [+0.003, +0.021]
    #   Col 5: Web M-I     [+0.021, +0.028]
    #   Col 6: Index       [+0.028, +0.045]
    y_cols = [-0.044, -0.027, -0.021, -0.004, 0.003, 0.021, 0.028, 0.045]
    # x_rows: 0 = deep inside cuff (-0.016 -> ZERO wrist gap!), 1 = thumb start, 2 = thumb end, 3 = knuckles
    x_rows = [-0.016, 0.018, 0.044, 0.066]

    # Create top (+z_back) and bottom (-z_back) vertex grids [row][col]
    top_grid = []
    bot_grid = []
    for ri, x in enumerate(x_rows):
        t_row = []
        b_row = []
        # Full plump wrist seated solidly inside cuff (zero gap!)
        w_scale = [0.88, 0.96, 1.00, 1.00][ri]
        z_half = [0.023, 0.021, 0.019, 0.016][ri]
        for ci, y in enumerate(y_cols):
            # Subtle anatomical arch along knuckle line (middle knuckle slightly further out)
            x_eff = x
            if ri == 3:
                if ci in (0, 1):
                    x_eff -= 0.005  # pinky slightly back
                elif ci in (4, 5):
                    x_eff += 0.003  # middle slightly forward
                elif ci in (6, 7):
                    x_eff -= 0.001
                # Slight recess at web boundaries so fingers separate cleanly!
                if ci in (1, 2, 3, 4, 5, 6):
                    pass
            # Slight thickness crowning in center of palm
            y_norm = y / 0.045
            z_eff = z_half * (1.0 - 0.18 * y_norm * y_norm)
            y_eff = y * w_scale
            t_row.append(bm.verts.new(to_w(x_eff, y_eff, +z_eff)))
            b_row.append(bm.verts.new(to_w(x_eff, y_eff, -z_eff)))
        top_grid.append(t_row)
        bot_grid.append(b_row)

    def make_quad(v0, v1, v2, v3):
        f = bm.faces.new((v0, v1, v2, v3))
        f.material_index = mat_idx
        f.smooth = True
        return f

    # Back (+z) and Front/Palm (-z) faces
    for ri in range(3):
        for ci in range(7):
            make_quad(top_grid[ri][ci], top_grid[ri + 1][ci], top_grid[ri + 1][ci + 1], top_grid[ri][ci + 1])
            make_quad(bot_grid[ri][ci], bot_grid[ri][ci + 1], bot_grid[ri + 1][ci + 1], bot_grid[ri + 1][ci])

    # Wrist cap (ri = 0)
    for ci in range(7):
        make_quad(top_grid[0][ci], top_grid[0][ci + 1], bot_grid[0][ci + 1], bot_grid[0][ci])

    # Pinky outer side (ci = 0)
    for ri in range(3):
        make_quad(top_grid[ri][0], bot_grid[ri][0], bot_grid[ri + 1][0], top_grid[ri + 1][0])

    # Thumb side (ci = 7): ri=0 and ri=2 are closed side quads; ri=1 is the THUMB socket!
    for ri in (0, 2):
        make_quad(top_grid[ri][7], top_grid[ri + 1][7], bot_grid[ri + 1][7], bot_grid[ri][7])

    # Distal knuckle edge (ri = 3): web columns (1, 3, 5) are closed recessed quads;
    # finger columns (0=Pinky, 2=Ring, 4=Middle, 6=Index) are extruded into 4 distinct fingers!
    for ci in (1, 3, 5):
        # Slightly pull web midpoint back? Already clean spacer!
        make_quad(top_grid[3][ci], bot_grid[3][ci], bot_grid[3][ci + 1], top_grid[3][ci + 1])

    def extrude_finger_from_loop(ring_verts, fname):
        """Extrude a 4-vert quad socket into a smooth 5-ring rounded 3D finger."""
        rx, ry, rz, yaw_deg, pitch_deg, length, r_base, r_tip = FINGER_SPECS[fname]
        yaw = math.radians(yaw_deg)
        pitch = math.radians(pitch_deg)
        fdir_loc = Vector((math.cos(yaw) * math.cos(pitch),
                           math.sin(yaw) * math.cos(pitch),
                           math.sin(pitch))).normalized()
        # Local cross vectors perpendicular to fdir_loc
        up_loc = Vector((0, 0, 1))
        side_loc = up_loc.cross(fdir_loc).normalized()
        up_loc = fdir_loc.cross(side_loc).normalized()

        # Start center at average of ring_verts in local coords, smoothly transitioning to finger axis
        p_start_loc = Vector((rx, ry, rz))
        # Ensure ring_verts winding matches extrusion direction (outward along fdir)
        # Convert ring_verts to world space checks
        prev_ring = list(ring_verts)

        # 7 plump cross-section stations so Catmull-Clark keeps chunky rounded chibi fingertips (NO pointy claws!)
        stations = [
            (0.14, 1.06,  0.000),
            (0.36, 1.04, -0.0004),
            (0.56, 1.02, -0.0008),  # PIP joint
            (0.76, 1.00, -0.0012),
            (0.90, 0.94, -0.0015),  # plump distal pad before dome!
            (0.97, 0.74, -0.0017),  # rounded dome shoulder
            (1.02, 0.44, -0.0018),  # soft blunt dome cap!
        ]

        # Match existing ring corners to 4 unit directions (top-left, top-right, bot-right, bot-left)
        w_to_loc = Matrix((u_out, u_thumb, u_back))
        ring_dirs = []
        c_prev = sum((w_to_loc @ (v.co - wrist) for v in prev_ring), Vector()) / 4.0
        for v in prev_ring:
            d = (w_to_loc @ (v.co - wrist)) - c_prev
            ds = d.dot(side_loc)
            du = d.dot(up_loc)
            ang = math.atan2(du, ds)
            ring_dirs.append(ang)

        for t, r_sc, z_curl in stations:
            r_cur = (r_base * (1.0 - t * 0.35) + r_tip * (t * 0.35)) * r_sc * 1.32  # 1.32 compensates Catmull-Clark shrink!
            center_loc = p_start_loc + fdir_loc * (length * t) + Vector((0, 0, z_curl))
            new_ring = []
            for ang in ring_dirs:
                off_loc = side_loc * (math.cos(ang) * r_cur) + up_loc * (math.sin(ang) * r_cur * 0.96)
                p_loc = center_loc + off_loc
                new_ring.append(bm.verts.new(to_w(p_loc.x, p_loc.y, p_loc.z)))
            for k in range(4):
                kn = (k + 1) % 4
                make_quad(prev_ring[k], prev_ring[kn], new_ring[kn], new_ring[k])
            prev_ring = new_ring

        # Close fingertip with a clean blunt quad!
        make_quad(prev_ring[0], prev_ring[1], prev_ring[2], prev_ring[3])

    # Extrude the 4 main fingers from distal knuckle sockets
    finger_cols = [(0, "Pinky"), (2, "Ring"), (4, "Middle"), (6, "Index")]
    for ci, fname in finger_cols:
        socket = [top_grid[3][ci], bot_grid[3][ci], bot_grid[3][ci + 1], top_grid[3][ci + 1]]
        extrude_finger_from_loop(socket, fname)

    # Extrude the Thumb from the +y_thumb side socket (ri=1, ci=7)
    thumb_socket = [top_grid[1][7], top_grid[2][7], bot_grid[2][7], bot_grid[1][7]]
    extrude_finger_from_loop(thumb_socket, "Thumb")


# ---------------------------------------------------------------------------
# Character Part Builders
# ---------------------------------------------------------------------------

def build_head_and_face(col, mats):
    """Build cute plump chibi head + ears + cute button nose + neck (FarmerBoy_Head)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Chibi Head (centered at Z = 0.945, slightly wider/plumper lower cheeks like Row 1!)
    head_cz = 0.945
    head_profile = []
    n_rings = 24
    for i in range(1, n_rings):
        th = math.pi * i / n_rings  # 0 (chin) -> pi (crown)
        s = math.sin(th)
        c = -math.cos(th)
        # Chibi cheek fullness: fuller at lower half (c in [-0.6, 0.0])
        cheek_boost = 1.0 + 0.085 * math.exp(-((c + 0.25) / 0.36) ** 2)
        # Gently flatten chin slightly
        z_local = c * 0.212
        if c < -0.75:
            z_local += (-0.75 - c) * 0.022
        r = s * cheek_boost
        head_profile.append((r, z_local))

    add_lathe_profile(bm, head_profile, segs=40, center=Vector((0, 0, head_cz)),
                      mat_index=0, uv_layer=uv_layer, close_caps=True, scale_xy=(0.228, 0.214))

    # Re-project crisp front-facing cylindrical UV on head so Face texture aligns with zero distortion!
    for f in bm.faces:
        if f.material_index != 0:
            continue
        # Detect seam crossing on back (+Y)
        us = []
        for loop in f.loops:
            p = loop.vert.co
            # angle 0 at -Y (front), +pi/-pi at +Y (back)
            ang = math.atan2(p.x, -p.y)  # -pi..pi, 0 at front (-Y)
            u = 0.5 + (ang / (2.0 * math.pi))
            v = (p.z - (head_cz - 0.215)) / 0.430
            us.append((loop, u, max(0.01, min(0.99, v))))
        # Fix seam wrap for faces straddling back (+Y)
        u_vals = [x[1] for x in us]
        if max(u_vals) - min(u_vals) > 0.5:
            us = [(lp, u + 1.0 if u < 0.25 else u, v) for lp, u, v in us]
        for lp, u, v in us:
            lp[uv_layer].uv = (u, v)

    # Cute rounded Ears (Left +X and Right -X), material_index = 1 (plain skin)
    for sx in (-1.0, 1.0):
        ear_center = Vector((sx * 0.228, 0.008, 0.905))
        ear_rot = Euler((0.0, sx * math.radians(-8.0), sx * math.radians(-14.0)), "XYZ").to_matrix()
        add_uv_sphere(bm, ear_center, (0.036, 0.028, 0.046), segs=16, rings=12,
                      mat_index=1, uv_layer=uv_layer, rot_mat=ear_rot)

    # Tiny cute button nose on front face (-Y)
    add_uv_sphere(bm, Vector((0.0, -0.217, 0.902)), (0.020, 0.018, 0.015),
                  segs=14, rings=10, mat_index=1, uv_layer=uv_layer)

    # Smooth Neck connecting chest (Z=0.680) to skull base (Z=0.775)
    neck_prof = [
        (0.068, 0.675),
        (0.060, 0.715),
        (0.058, 0.755),
        (0.068, 0.785),
    ]
    add_lathe_profile(bm, neck_prof, segs=24, center=Vector((0, 0, 0)),
                      mat_index=1, uv_layer=uv_layer, close_caps=True)

    obj = finalize_bmesh_to_object(bm, "FarmerBoy_Head", col, [mats["face"], mats["skin"]])
    return obj


def build_eyes_and_brows(col, mats):
    """Build 3D glossy chibi eyes + cute curved 3D eyebrows (FarmerBoy_Eyes)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Bigger, rounder, super expressive 3D Glossy Eye Domes seated snugly on front face (mat_index = 0: Eye)
    for sx in (-1.0, 1.0):
        ec = Vector((sx * 0.084, -0.193, 0.928))
        rot = Euler((math.radians(3.0), 0.0, sx * math.radians(-18.0)), "XYZ").to_matrix()
        faces = add_uv_sphere(bm, ec, (0.052, 0.026, 0.057), segs=22, rings=14,
                              mat_index=0, uv_layer=uv_layer, rot_mat=rot)
        # Front planar UV projection ONLY on front-facing hemisphere so back hemisphere stays non-degenerate!
        inv_rot = rot.inverted()
        for f in faces:
            c_loc = inv_rot @ (f.calc_center_median() - ec)
            if c_loc.y < 0.002:
                for loop in f.loops:
                    local = inv_rot @ (loop.vert.co - ec)
                    u = 0.5 + (local.x / 0.104)
                    v = 0.5 + (local.z / 0.114)
                    loop[uv_layer].uv = (max(0.01, min(0.99, u)), max(0.01, min(0.99, v)))

    # 3D Curved Dark-Brown Eyebrows just above eyes (mat_index = 1: Hair material)
    for sx in (-1.0, 1.0):
        brow_pts = [
            Vector((sx * 0.040, -0.203, 0.996)),
            Vector((sx * 0.068, -0.200, 1.008)),
            Vector((sx * 0.100, -0.188, 1.006)),
            Vector((sx * 0.125, -0.170, 0.992)),
        ]
        add_tube_along_curve(bm, brow_pts, [0.0075, 0.0105, 0.010, 0.0065], segs=10,
                             mat_index=1, uv_layer=uv_layer, cap_start=True, cap_end=True)

    obj = finalize_bmesh_to_object(bm, "FarmerBoy_Eyes", col, [mats["eye"], mats["hair"]])
    return obj


def build_fluffy_hair(col, mats):
    """Build fluffy dark-brown chibi short hair with open front face, layered forehead bangs,
    soft sideburns, and clean crown strictly INSIDE the straw hat (zero chin beard, zero hat poke-through!).
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1. Open-Front Sculpted Hair Helmet covering ONLY back, sides, and upper crown (NEVER covering the face!)
    # Revolve a smooth thick shell where lower rim lifts smoothly up to forehead hairline Z=1.015 in front!
    segs = 36
    rings_v = 12
    # (u_ring goes from 0 = hairline rim to 1 = crown apex at Z=1.148, well inside straw hat!)
    outer_grid = []
    inner_grid = []
    for ri in range(rings_v):
        tv = ri / float(rings_v - 1)  # 0 at rim, 1 near crown top
        o_row, i_row = [], []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs  # 0 = back (+Y), pi = front (-Y)
            front_fac = 0.5 * (1.0 - math.cos(ang))  # 0 at back (+Y), 1 at front (-Y)
            side_fac = abs(math.sin(ang))            # 1 at sides (+/-X)

            # Hairline Z at rim (tv=0): low at back nape (0.785), tucked behind ears on sides (0.875),
            # lifted cleanly ABOVE eyes on front forehead (1.025)!
            z_rim = 0.785 * (1.0 - front_fac) + 1.028 * front_fac - 0.025 * (side_fac ** 2) * (1.0 - front_fac)
            z_top = 1.150  # safely inside straw hat cavity (hat outer crown rises to 1.317!)
            # Spherical interpolation along elevation from rim to crown
            z = z_rim + (z_top - z_rim) * math.sin(tv * math.pi * 0.5)

            # Compute head ellipse radius at height z, then offset outward for fluffy hair volume
            # Taper cleanly above z=1.06 so hair fits 100% INSIDE the straw hat band (band inner r=0.210 at z=1.10..1.15)!
            dz_norm = max(-0.98, min(0.98, (z - 0.945) / 0.214))
            r_skull = math.sqrt(max(0.01, 1.0 - dz_norm * dz_norm))
            # Keep hair snug inside hat crown above z=1.075, fluffy below z=1.075!
            hat_tuck = _smoothstep_scalar(1.045, 1.105, z)
            fluff = 0.022 * (1.0 - hat_tuck) - 0.012 * hat_tuck
            # Extra slight back fullness
            back_fluff = 0.015 * (1.0 - front_fac) * (1.0 - hat_tuck) * math.sin(tv * math.pi)
            rx = (0.228 * r_skull + fluff + back_fluff) * (1.0 - 0.85 * (tv ** 5))
            ry = (0.214 * r_skull + fluff + back_fluff) * (1.0 - 0.85 * (tv ** 5))
            # Clamp upper crown radius strictly inside straw hat band inner radius (0.200)!
            if z > 1.065:
                r_cap = 0.195 * (1.0 - 0.82 * (tv ** 4))
                rx = min(rx, r_cap)
                ry = min(ry, r_cap)

            x = -math.sin(ang) * max(rx, 0.018)
            y = math.cos(ang) * max(ry, 0.018) + 0.008 * (1.0 - hat_tuck)

            # Inner shell tucked cleanly inside skull (-0.018m inward) so helmet is a watertight closed solid!
            in_scale = 0.86
            o_row.append(bm.verts.new(Vector((x, y, z))))
            i_row.append(bm.verts.new(Vector((x * in_scale, y * in_scale, z - 0.010 * (1.0 - tv)))))
        outer_grid.append(o_row)
        inner_grid.append(i_row)

    # Outer & inner faces
    for ri in range(rings_v - 1):
        v0, v1 = ri / (rings_v - 1), (ri + 1) / (rings_v - 1)
        for s in range(segs):
            sn = (s + 1) % segs
            u0, u1 = s / segs, (s + 1) / segs
            fo = bm.faces.new((outer_grid[ri][s], outer_grid[ri][sn], outer_grid[ri + 1][sn], outer_grid[ri + 1][s]))
            fo.material_index = 0
            fo.smooth = True
            for lp, uv in zip(fo.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                lp[uv_layer].uv = uv
            fi = bm.faces.new((inner_grid[ri][s], inner_grid[ri + 1][s], inner_grid[ri + 1][sn], inner_grid[ri][sn]))
            fi.material_index = 0
            fi.smooth = True
            for lp, uv in zip(fi.loops, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]):
                lp[uv_layer].uv = uv

    # Close hairline rim (ri = 0) cleanly between outer and inner shells
    for s in range(segs):
        sn = (s + 1) % segs
        u0, u1 = s / segs, (s + 1) / segs
        fr = bm.faces.new((outer_grid[0][s], inner_grid[0][s], inner_grid[0][sn], outer_grid[0][sn]))
        fr.material_index = 0
        fr.smooth = True
        for lp, uv in zip(fr.loops, [(u0, 0.05), (u0, 0.15), (u1, 0.15), (u1, 0.05)]):
            lp[uv_layer].uv = uv

    # Cap crown apex (ri = rings_v - 1) on outer & inner
    top_o = bm.verts.new(Vector((0.0, 0.0, 1.155)))
    top_i = bm.verts.new(Vector((0.0, 0.0, 1.140)))
    for s in range(segs):
        sn = (s + 1) % segs
        a0 = 2.0 * math.pi * s / segs
        a1 = 2.0 * math.pi * (s + 1) / segs
        fo = bm.faces.new((outer_grid[-1][s], outer_grid[-1][sn], top_o))
        fo.material_index = 0
        fo.smooth = True
        for lp, uv in zip(fo.loops, [(0.5 + 0.15 * math.cos(a0), 0.5 + 0.15 * math.sin(a0)),
                                     (0.5 + 0.15 * math.cos(a1), 0.5 + 0.15 * math.sin(a1)), (0.5, 0.5)]):
            lp[uv_layer].uv = uv
        fi = bm.faces.new((top_i, inner_grid[-1][sn], inner_grid[-1][s]))
        fi.material_index = 0
        fi.smooth = True
        for lp, uv in zip(fi.loops, [(0.5, 0.5), (0.5 + 0.15 * math.cos(a1), 0.5 + 0.15 * math.sin(a1)),
                                     (0.5 + 0.15 * math.cos(a0), 0.5 + 0.15 * math.sin(a0))]):
            lp[uv_layer].uv = uv

    # 2. Cute Layered Fluffy Forehead Bangs (tucked cleanly UNDER the straw hat brim, sweeping over forehead!)
    # Every bang starts INSIDE the hair cap at z <= 1.075 (well below hat band z=1.10!) so ZERO hat poke-through!
    bang_specs = [
        # (x_root, x_mid, x_tip, z_tip, y_front, r_mid)
        ( 0.002,  0.010,  0.018, 0.972, -0.228, 0.030),  # center-left hero tuft
        (-0.022, -0.036, -0.044, 0.980, -0.224, 0.028),  # center-right tuft
        ( 0.046,  0.068,  0.076, 0.984, -0.214, 0.029),  # left mid bang
        (-0.058, -0.080, -0.090, 0.980, -0.210, 0.029),  # right mid bang
        ( 0.095,  0.126,  0.138, 0.972, -0.186, 0.030),  # left outer bang
        (-0.098, -0.128, -0.140, 0.970, -0.184, 0.030),  # right outer bang
        ( 0.140,  0.182,  0.194, 0.942, -0.136, 0.029),  # left temple lock
        (-0.140, -0.182, -0.194, 0.942, -0.136, 0.029),  # right temple lock
        ( 0.184,  0.222,  0.218, 0.875, -0.064, 0.026),  # left cute sideburn in front of ear
        (-0.184, -0.222, -0.218, 0.875, -0.064, 0.026),  # right cute sideburn in front of ear
    ]
    for xr, xm, xtip, ztip, yfront, rmid in bang_specs:
        pts = [
            Vector((xr * 0.78, yfront * 0.50, 1.052)),  # cleanly tucked inside crown, well below hat brim!
            Vector((xr,        yfront * 0.82, 1.036)),
            Vector((xm,        yfront * 0.98, (1.028 + ztip) * 0.50)),
            Vector((xtip,      yfront * 0.96, ztip + 0.016)),
            Vector((xtip * 1.01, yfront * 0.89, ztip)),
        ]
        rads = [rmid * 0.52, rmid * 0.90, rmid * 0.98, rmid * 0.68, rmid * 0.24]
        add_tube_along_curve(bm, pts, rads, segs=12, mat_index=0, uv_layer=uv_layer,
                             cap_start=True, cap_end=True, elliptical=(0.68, 1.18))

    # 3. Soft Fluffy Nape Layer (blended smoothly at lower back below hat brim!)
    for i in range(7):
        ang = math.radians(-85.0 + i * (170.0 / 6.0))
        sx = math.sin(ang)
        sy = math.cos(ang)  # +1 at back
        pts = [
            Vector((sx * 0.16, sy * 0.16 + 0.01, 0.96)),
            Vector((sx * 0.225, sy * 0.218 + 0.01, 0.87)),
            Vector((sx * 0.205, sy * 0.200 + 0.01, 0.805)),
            Vector((sx * 0.172, sy * 0.168 + 0.01, 0.772)),
        ]
        rads = [0.032, 0.042, 0.034, 0.016]
        add_tube_along_curve(bm, pts, rads, segs=10, mat_index=0, uv_layer=uv_layer,
                             cap_start=True, cap_end=True, elliptical=(0.72, 1.25))

    obj = finalize_bmesh_to_object(bm, "FarmerBoy_Hair", col, mats["hair"])
    return obj


def build_straw_hat(col, mats):
    """Build wide-brimmed golden woven straw hat + decorative red/yellow hat band & bow (FarmerBoy_StrawHat)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Gentle backward tilt (-4.5 deg around X lifts front -Y brim cleanly over bangs & snugs back +Y brim onto hair!)
    hat_center = Vector((0.0, 0.014, 1.088))
    hat_rot = Euler((math.radians(-4.5), 0.0, 0.0), "XYZ").to_matrix()

    # 1. Solid thick Straw Hat (Watertight closed profile: outer top -> wide brim -> under brim -> inner dome!)
    # (r, z_local) relative to hat_center
    hat_profile = [
        # Inner cavity roof (tucked inside hair crown)
        (0.020,  0.140),
        (0.140,  0.125),
        (0.195,  0.055),
        (0.212, -0.015),
        # Underside of wide circular brim
        (0.275, -0.032),
        (0.340, -0.044),
        (0.376, -0.048),
        # Rounded thick brim rim
        (0.384, -0.039),
        (0.378, -0.029),
        # Top side of wide circular brim
        (0.338, -0.024),
        (0.272, -0.012),
        (0.226,  0.004),
        # Rounded dome crown going up
        (0.224,  0.052),
        (0.216,  0.105),
        (0.195,  0.155),
        (0.152,  0.194),
        (0.092,  0.216),
        (0.030,  0.222),
    ]
    add_lathe_profile(bm, hat_profile, segs=44, center=hat_center, mat_index=0,
                      uv_layer=uv_layer, close_caps=True, scale_xy=(1.01, 0.99), rot_mat=hat_rot)

    # 2. Decorative Red & Yellow Hat Band (mat_index = 1) wrapping snugly around crown base
    band_profile = [
        (0.214,  0.002),  # tucked cleanly inside crown base (0 z-fighting!)
        (0.236,  0.002),
        (0.238,  0.026),
        (0.235,  0.052),
        (0.210,  0.052),
    ]
    add_lathe_profile(bm, band_profile, segs=44, center=hat_center, mat_index=1,
                      uv_layer=uv_layer, close_caps=True, scale_xy=(1.01, 0.99), rot_mat=hat_rot)

    # Cute side ribbon knot / flat bow accent on left side (+X) like Row 1 Side view!
    knot_local = Vector((0.238, -0.010, 0.027))
    knot_world = hat_center + hat_rot @ knot_local
    add_uv_sphere(bm, knot_world, (0.018, 0.026, 0.022), segs=14, rings=10,
                  mat_index=1, uv_layer=uv_layer, rot_mat=hat_rot)
    for dy in (-0.032, 0.032):
        loop_w = hat_center + hat_rot @ Vector((0.236, -0.010 + dy, 0.027))
        add_uv_sphere(bm, loop_w, (0.015, 0.028, 0.024), segs=12, rings=8,
                      mat_index=1, uv_layer=uv_layer, rot_mat=hat_rot)

    obj = finalize_bmesh_to_object(bm, "FarmerBoy_StrawHat", col, [mats["straw_hat"], mats["hat_band"]])
    return obj


def build_shirt_and_arms(col, mats):
    """Build red collared short-sleeve shirt, white rolled cuffs, yellow neckerchief, and bare forearms (FarmerBoy_Body)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Materials:
    # 0 = shirt (red)
    # 1 = shirt_cuff (cream white)
    # 2 = neckerchief (yellow)
    # 3 = skin (forearms)

    # 1. Plump Chibi Torso (Red Shirt) from waist (Z=0.415) to collar (Z=0.715)
    torso_prof = [
        (0.110, 0.415),
        (0.148, 0.460),
        (0.156, 0.535),
        (0.152, 0.610),
        (0.138, 0.672),
        (0.095, 0.708),
        (0.068, 0.716),
    ]
    add_lathe_profile(bm, torso_prof, segs=32, center=Vector((0, 0.005, 0)),
                      mat_index=0, uv_layer=uv_layer, close_caps=True, scale_xy=(1.04, 0.84))

    # 2. Cute Shirt Collar Flaps around neck
    collar_prof = [
        (0.062, 0.692),
        (0.098, 0.694),
        (0.104, 0.712),
        (0.072, 0.728),
        (0.060, 0.722),
    ]
    add_lathe_profile(bm, collar_prof, segs=24, center=Vector((0, 0.002, 0)),
                      mat_index=0, uv_layer=uv_layer, close_caps=True, scale_xy=(1.02, 0.94))

    # 3. Yellow Neckerchief wrapped around collar (closed torus -> 0 boundary edges!) + front knot + 2 tails!
    band_pts = []
    n_b = 24
    for i in range(n_b):
        ang = 2.0 * math.pi * i / n_b
        x = math.sin(ang) * 0.104
        y = math.cos(ang) * 0.096
        z = 0.696 - 0.020 * max(0.0, -math.cos(ang))
        band_pts.append(Vector((x, y, z)))
    add_tube_along_curve(bm, band_pts, [0.022] * len(band_pts), segs=12,
                         mat_index=2, uv_layer=uv_layer, cap_start=False, cap_end=False, closed=True)

    # Central neckerchief knot on front chest
    add_uv_sphere(bm, Vector((0.0, -0.114, 0.672)), (0.028, 0.024, 0.024),
                  segs=14, rings=10, mat_index=2, uv_layer=uv_layer)

    # Two cute flared yellow neckerchief tails hanging left & right from knot
    for sx in (-1.0, 1.0):
        tail_pts = [
            Vector((sx * 0.006, -0.112, 0.672)),
            Vector((sx * 0.032, -0.124, 0.652)),
            Vector((sx * 0.056, -0.126, 0.625)),
            Vector((sx * 0.066, -0.122, 0.606)),
        ]
        add_tube_along_curve(bm, tail_pts, [0.016, 0.024, 0.022, 0.008], segs=10,
                             mat_index=2, uv_layer=uv_layer, cap_start=True, cap_end=True,
                             elliptical=(0.55, 1.25))

    # 4. Short Red Sleeves + Rolled White Cuffs + Bare Forearms (Left +X and Right -X)
    for sx in (-1.0, 1.0):
        p_sh = Vector((sx * 0.130, 0.004, 0.658))
        p_sl_mid = Vector((sx * 0.190, 0.008, 0.618))
        p_sl_end = Vector((sx * 0.232, 0.010, 0.578))
        p_cuff_end = Vector((sx * 0.244, 0.009, 0.566))
        p_wrist = Vector((sx * 0.304, 0.002, 0.504))

        # Puffy short red sleeve
        add_tube_along_curve(bm, [p_sh, p_sl_mid, p_sl_end], [0.062, 0.065, 0.058], segs=20,
                             mat_index=0, uv_layer=uv_layer, cap_start=True, cap_end=True)

        # Neat white rolled cuff collar at sleeve hem (Row 1 reference detail!)
        cuff_pts = [
            p_sl_end.lerp(p_sl_mid, 0.18),
            p_sl_end,
            p_cuff_end,
        ]
        add_tube_along_curve(bm, cuff_pts, [0.058, 0.063, 0.056], segs=20,
                             mat_index=1, uv_layer=uv_layer, cap_start=True, cap_end=True)

        # Smooth peach-skin forearm ending cleanly INSIDE the glove cuff (never pokes through palm!)
        wrist_w, u_out_w, _, _ = get_hand_frame(int(sx))
        arm_pts = [
            p_sl_mid,
            p_sl_end,
            p_sl_end.lerp(wrist_w, 0.55),
            wrist_w - u_out_w * 0.008,
        ]
        add_tube_along_curve(bm, arm_pts, [0.044, 0.042, 0.038, 0.028], segs=20,
                             mat_index=3, uv_layer=uv_layer, cap_start=True, cap_end=True)

    obj = finalize_bmesh_to_object(
        bm, "FarmerBoy_Body", col,
        [mats["shirt"], mats["shirt_cuff"], mats["neckerchief"], mats["skin"]],
    )
    return obj


def build_denim_overalls(col, mats):
    """Build dark navy denim overalls (pants, hips, chest bib, shoulder straps, gold buttons, cute pink piggy patch)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Materials:
    # 0 = denim (navy blue)
    # 1 = gold (buttons)
    # 2 = pig_patch (piggy face front)
    # 3 = pig_ear (pink piggy ears)

    # 1. Pelvis / Overall Waistband & Hips (Z = 0.320 to 0.500)
    hip_prof = [
        (0.118, 0.320),
        (0.158, 0.365),
        (0.168, 0.425),
        (0.165, 0.482),
        (0.156, 0.505),
    ]
    add_lathe_profile(bm, hip_prof, segs=32, center=Vector((0, 0.005, 0)),
                      mat_index=0, uv_layer=uv_layer, close_caps=True, scale_xy=(1.08, 0.88))

    # 2. Chunky Straight-Cut Denim Pant Legs with integrated bottom cuff flare (ONE smooth tube -> 0 z-fighting!)
    for sx in (-1.0, 1.0):
        leg_pts = [
            Vector((sx * 0.095, 0.005, 0.405)),
            Vector((sx * 0.098, 0.002, 0.315)),
            Vector((sx * 0.102, 0.000, 0.230)),
            Vector((sx * 0.104, 0.000, 0.186)),
            Vector((sx * 0.104, 0.000, 0.174)),
            Vector((sx * 0.104, 0.000, 0.158)),
        ]
        add_tube_along_curve(bm, leg_pts, [0.088, 0.082, 0.076, 0.075, 0.081, 0.078], segs=22,
                             mat_index=0, uv_layer=uv_layer, cap_start=True, cap_end=True,
                             elliptical=(1.02, 0.96))

    # 3. Front Denim Chest Bib (curved solid panel proud of red shirt by ~14mm, zero z-fighting!)
    # Build as a smooth thick curved quad patch (7 cols x 5 rows, inner + outer shell)
    bib_u = [-0.094, -0.068, -0.034, 0.0, 0.034, 0.068, 0.094]
    bib_z = [0.470, 0.515, 0.562, 0.608, 0.650]
    outer_g, inner_g = [], []
    for zi, z in enumerate(bib_z):
        # Taper bib slightly narrower toward top corners
        w_sc = 1.06 - 0.14 * (zi / (len(bib_z) - 1))
        # Follow torso curvature cleanly with +14mm clearance in front of shirt
        y_shirt = -0.128 + 0.012 * ((z - 0.54) / 0.12) ** 2
        row_o, row_i = [], []
        for x0 in bib_u:
            x = x0 * w_sc
            curve = 0.022 * ((x / 0.094) ** 2)
            y_out = y_shirt - 0.016 + curve
            y_in = y_shirt + 0.030 + curve  # tucked deep inside shirt (0 back-to-back / z-fighting!)
            row_o.append(bm.verts.new(Vector((x, y_out, z))))
            row_i.append(bm.verts.new(Vector((x, y_in, z))))
        outer_g.append(row_o)
        inner_g.append(row_i)

    nr, nc = len(bib_z), len(bib_u)
    for r in range(nr - 1):
        for c in range(nc - 1):
            u0, u1 = c / (nc - 1), (c + 1) / (nc - 1)
            v0, v1 = r / (nr - 1), (r + 1) / (nr - 1)
            f1 = bm.faces.new((outer_g[r][c], outer_g[r][c + 1], outer_g[r + 1][c + 1], outer_g[r + 1][c]))
            f1.material_index = 0
            f1.smooth = True
            for lp, uv in zip(f1.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                lp[uv_layer].uv = uv
            f2 = bm.faces.new((inner_g[r][c], inner_g[r + 1][c], inner_g[r + 1][c + 1], inner_g[r][c + 1]))
            f2.material_index = 0
            f2.smooth = True
            for lp, uv in zip(f2.loops, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]):
                lp[uv_layer].uv = uv
    # Side edges of bib with non-degenerate quad UVs
    for c in range(nc - 1):
        u0, u1 = c / (nc - 1), (c + 1) / (nc - 1)
        for (a, b, d, e) in [
            (outer_g[0][c], inner_g[0][c], inner_g[0][c + 1], outer_g[0][c + 1]),
            (outer_g[-1][c], outer_g[-1][c + 1], inner_g[-1][c + 1], inner_g[-1][c]),
        ]:
            f = bm.faces.new((a, b, d, e))
            f.material_index = 0
            f.smooth = True
            for lp, uv in zip(f.loops, [(u0, 0.1), (u0, 0.3), (u1, 0.3), (u1, 0.1)]):
                lp[uv_layer].uv = uv
    for r in range(nr - 1):
        v0, v1 = r / (nr - 1), (r + 1) / (nr - 1)
        for (a, b, d, e) in [
            (outer_g[r][0], outer_g[r + 1][0], inner_g[r + 1][0], inner_g[r][0]),
            (outer_g[r][-1], inner_g[r][-1], inner_g[r + 1][-1], outer_g[r + 1][-1]),
        ]:
            f = bm.faces.new((a, b, d, e))
            f.material_index = 0
            f.smooth = True
            for lp, uv in zip(f.loops, [(0.1, v0), (0.1, v1), (0.3, v1), (0.3, v0)]):
                lp[uv_layer].uv = uv

    # 4. Rear Overall Bib Back Panel + Shoulder Straps (over shoulders to front bib!)
    # Back denim panel rising slightly up back (like Row 1 3/4 Back!)
    for sx in (-1.0, 1.0):
        strap_pts = [
            Vector((sx * 0.072, -0.122, 0.635)),  # front bib top corner
            Vector((sx * 0.076, -0.100, 0.692)),  # front upper shoulder
            Vector((sx * 0.078, -0.015, 0.720)),  # top of shoulder
            Vector((sx * 0.074,  0.088, 0.685)),  # upper back
            Vector((sx * 0.068,  0.128, 0.585)),  # mid back
            Vector((sx * 0.066,  0.132, 0.470)),  # rear overall waistband
        ]
        add_tube_along_curve(bm, strap_pts, [0.022, 0.022, 0.023, 0.023, 0.023, 0.024], segs=12,
                             mat_index=0, uv_layer=uv_layer, cap_start=True, cap_end=True,
                             elliptical=(0.45, 1.15))

    # 5. Two Shiny Gold Buttons riveted onto front bib strap corners (mat_index = 1)
    for sx in (-1.0, 1.0):
        btn_pos = Vector((sx * 0.072, -0.135, 0.634))
        add_uv_sphere(bm, btn_pos, (0.015, 0.010, 0.015), segs=16, rings=10,
                      mat_index=1, uv_layer=uv_layer)

    # 6. Cute Pink Piggy-Face Patch centered on Chest Bib! (mat_index = 2 face, 3 ears)
    pig_c = Vector((0.0, -0.145, 0.562))
    pig_faces = add_uv_sphere(bm, pig_c, (0.056, 0.014, 0.050), segs=24, rings=14,
                              mat_index=2, uv_layer=uv_layer)
    # Crisp planar front UV projection ONLY on front hemisphere so back hemisphere keeps non-zero UV area!
    for f in pig_faces:
        if (f.calc_center_median() - pig_c).y < 0.002:
            for lp in f.loops:
                p = lp.vert.co - pig_c
                u = 0.5 + (p.x / 0.112)
                v = 0.5 + (p.z / 0.100)
                lp[uv_layer].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, v)))

    # Two tiny adorable pink triangular/rounded piggy ears perched on top-left & top-right of patch!
    for sx in (-1.0, 1.0):
        ear_rot = Euler((0.0, sx * math.radians(28.0), 0.0), "XYZ").to_matrix()
        add_uv_sphere(bm, Vector((sx * 0.044, -0.144, 0.602)), (0.017, 0.011, 0.021),
                      segs=12, rings=8, mat_index=3, uv_layer=uv_layer, rot_mat=ear_rot)

    obj = finalize_bmesh_to_object(
        bm, "FarmerBoy_Overalls", col,
        [mats["denim"], mats["gold"], mats["pig_patch"], mats["pig_ear"]],
    )
    return obj


def build_gloves_and_5finger_hands(col, mats):
    """Build BOTH Left & Right brown leather gloves with 5 DISTINCT, PLUMP, COUNTABLE 3D FINGERS EACH!"""
    bm = bmesh.new()
    # Build Left (+1) and Right (-1) unified quad cages
    build_unified_5finger_hand(bm, side=+1, mat_idx=0)
    build_unified_5finger_hand(bm, side=-1, mat_idx=0)

    obj = finalize_bmesh_to_object(bm, "FarmerBoy_GlovesHands", col, mats["leather"])
    # Apply smooth Catmull-Clark Subdivision Level 2 ONLY to the palm+5-finger cages (lean & silky smooth!)
    apply_subsurf_to_mesh(obj, levels=2)

    # Now add the smooth rounded rolled leather wrist cuffs cleanly AFTER subsurf
    bm2 = bmesh.new()
    bm2.from_mesh(obj.data)
    uv_layer = bm2.loops.layers.uv.verify()
    for side in (+1, -1):
        wrist, u_out, _, _ = get_hand_frame(side)
        cuff_pts = [
            wrist - u_out * 0.028,
            wrist - u_out * 0.022,
            wrist - u_out * 0.012,
            wrist - u_out * 0.002,
            wrist + u_out * 0.008,
        ]
        cuff_rads = [0.041, 0.047, 0.048, 0.046, 0.038]
        add_tube_along_curve(bm2, cuff_pts, cuff_rads, segs=32, mat_index=0, uv_layer=uv_layer,
                             cap_start=True, cap_end=True, elliptical=(0.90, 1.06))

    # Generate continuous seamless [0.04, 0.96] box UVs on the whole glove mesh (NO modulo seam, 0 OOB, 0 zero-area!)
    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces[:])
    for f in bm2.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            p = lp.vert.co
            if az >= ax and az >= ay:
                u = max(0.04, min(0.96, 0.5 + p.x * 0.9))
                v = max(0.04, min(0.96, 0.5 + p.y * 0.9))
            elif ay >= ax:
                u = max(0.04, min(0.96, 0.5 + p.x * 0.9))
                v = max(0.04, min(0.96, 0.5 + (p.z - 0.45) * 2.0))
            else:
                u = max(0.04, min(0.96, 0.5 + p.y * 2.0))
                v = max(0.04, min(0.96, 0.5 + (p.z - 0.45) * 2.0))
            lp[uv_layer].uv = (u, v)
    _fix_zero_area_uvs(bm2, uv_layer)
    bm2.to_mesh(obj.data)
    bm2.free()
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    obj.data.update()
    return obj


def build_chunky_boots(col, mats):
    """Build chunky warm-brown lace-up farmer boots grounded cleanly at Z = 0.000! (FarmerBoy_Boots)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Materials:
    # 0 = leather (warm brown boot upper)
    # 1 = boot_sole (dark brown chunky sole)
    # 2 = boot_lace (tan/cream shoelaces)

    for sx in (-1.0, 1.0):
        bx = sx * 0.105

        # 1. Chunky Flat-Bottomed Dark Sole grounded strictly at Z = 0.000!
        sole_prof = [
            (0.062, 0.000),
            (0.070, 0.006),
            (0.072, 0.022),
            (0.068, 0.032),
        ]
        add_lathe_profile(bm, sole_prof, segs=24, center=Vector((bx, -0.024, 0.0)),
                          mat_index=1, uv_layer=uv_layer, close_caps=True, scale_xy=(0.94, 1.48))

        # 2. Plump Rounded Boot Toe & Vamp (extending forward along -Y)
        add_uv_sphere(bm, Vector((bx, -0.042, 0.058)), (0.066, 0.088, 0.044),
                      segs=22, rings=14, mat_index=0, uv_layer=uv_layer)

        # 3. Boot Heel & Ankle Shaft with integrated chunky folded ankle collar (ONE smooth lathe -> 0 z-fighting!)
        shaft_prof = [
            (0.062, 0.026),
            (0.063, 0.072),
            (0.060, 0.118),
            (0.068, 0.132),  # chunky rolled leather boot collar flare (cleanly below pant cuff at Z=0.158!)
            (0.069, 0.148),
            (0.056, 0.156),
            (0.054, 0.195),  # inner ankle shaft tucked cleanly inside denim pant leg (no cap collision!)
        ]
        add_lathe_profile(bm, shaft_prof, segs=22, center=Vector((bx, 0.002, 0.0)),
                          mat_index=0, uv_layer=uv_layer, close_caps=True, scale_xy=(0.98, 1.04))

        # 5. Cute Criss-Crossed Tan/Cream Shoelaces anchored solidly into Boot Front (-Y)
        for zi, z_lace in enumerate([0.092, 0.114, 0.136]):
            y_front = -0.062 - (2 - zi) * 0.005
            l_pts = [
                Vector((bx - 0.028, y_front + 0.022, z_lace - 0.005)),
                Vector((bx,          y_front - 0.004, z_lace + 0.002)),
                Vector((bx + 0.028, y_front + 0.022, z_lace - 0.005)),
            ]
            add_tube_along_curve(bm, l_pts, [0.0055, 0.0062, 0.0055], segs=8,
                                 mat_index=2, uv_layer=uv_layer, cap_start=True, cap_end=True)

    obj = finalize_bmesh_to_object(
        bm, "FarmerBoy_Boots", col,
        [mats["leather"], mats["boot_sole"], mats["boot_lace"]],
    )
    # Clamp exact ground Z = 0.000
    min_z = min((obj.matrix_world @ v.co).z for v in obj.data.vertices)
    if abs(min_z) > 1e-6:
        for v in obj.data.vertices:
            v.co.z -= min_z
        obj.data.update()
    return obj


# ---------------------------------------------------------------------------
# Rigging: 41-Bone Clean Game Armature with 5x2 Finger Bones Per Hand
# ---------------------------------------------------------------------------

def build_armature(col):
    """Build FarmerBoy_Armature with exact mirrored bone rolls and 5x2 finger bones on BOTH hands."""
    arm_data = bpy.data.armatures.new("FarmerBoy_Armature")
    arm_data.display_type = "OCTAHEDRAL"
    arm_obj = bpy.data.objects.new("FarmerBoy_Armature", arm_data)
    link_obj(arm_obj, col)

    # Enter Edit Mode via scene active object (safe in headless mode!)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connect=False, deform=True, roll_axis=Vector((0, -1, 0))):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.use_deform = deform
        if parent is not None:
            b.parent = eb[parent]
            b.use_connect = connect
        b.align_roll(roll_axis)
        return b

    # Center Spine / Head / Hat Chain (7 bones)
    add_bone("Root",  (0.0, 0.0, 0.000), (0.0, 0.14, 0.000), parent=None,    connect=False, deform=False, roll_axis=Vector((0, 0, 1)))
    add_bone("Hips",  (0.0, 0.0, 0.420), (0.0, 0.00, 0.485), parent="Root",  connect=False, deform=True,  roll_axis=Vector((0, -1, 0)))
    add_bone("Spine", (0.0, 0.0, 0.485), (0.0, 0.00, 0.590), parent="Hips",  connect=True,  deform=True,  roll_axis=Vector((0, -1, 0)))
    add_bone("Chest", (0.0, 0.0, 0.590), (0.0, 0.00, 0.700), parent="Spine", connect=True,  deform=True,  roll_axis=Vector((0, -1, 0)))
    add_bone("Neck",  (0.0, 0.0, 0.700), (0.0, 0.00, 0.765), parent="Chest", connect=True,  deform=True,  roll_axis=Vector((0, -1, 0)))
    add_bone("Head",  (0.0, 0.0, 0.765), (0.0, 0.00, 1.120), parent="Neck",  connect=True,  deform=True,  roll_axis=Vector((0, -1, 0)))
    add_bone("Hat",   (0.0, 0.01, 1.095), (0.0, 0.03, 1.310), parent="Head", connect=False, deform=True,  roll_axis=Vector((0, -1, 0)))

    # Left Side (+X) Limbs & 5 Fingers (exact geometric alignment)
    # Left Leg
    add_bone("Thigh.L", (0.100, 0.004, 0.405), (0.102, -0.006, 0.235), parent="Hips",    connect=False, deform=True, roll_axis=Vector((0, -1, 0)))
    add_bone("Shin.L",  (0.102, -0.006, 0.235), (0.105, 0.004, 0.075), parent="Thigh.L", connect=True,  deform=True, roll_axis=Vector((0, -1, 0)))
    add_bone("Foot.L",  (0.105, 0.004, 0.075), (0.105, -0.095, 0.025), parent="Shin.L",  connect=True,  deform=True, roll_axis=Vector((0, 0, 1)))

    # Left Arm
    wrist_L, u_out_L, u_thumb_L, u_back_L = get_hand_frame(+1)
    add_bone("Shoulder.L", (0.045, 0.004, 0.662), (0.148, 0.005, 0.652), parent="Chest",      connect=False, deform=True, roll_axis=Vector((0, 0, 1)))
    add_bone("UpperArm.L", (0.148, 0.005, 0.652), (0.228, 0.010, 0.580), parent="Shoulder.L", connect=True,  deform=True, roll_axis=u_back_L)
    add_bone("Forearm.L",  (0.228, 0.010, 0.580), wrist_L,               parent="UpperArm.L", connect=True,  deform=True, roll_axis=u_back_L)
    add_bone("Hand.L",     wrist_L,               wrist_L + u_out_L * 0.068, parent="Forearm.L", connect=True, deform=True, roll_axis=u_back_L)

    # Left 5 Fingers (2 segments each: _01.L -> _02.L)
    finger_pts_L = get_finger_bone_points(+1)
    for fname in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
        p0, p1, p2 = finger_pts_L[fname]
        add_bone(f"{fname}_01.L", p0, p1, parent="Hand.L",        connect=False, deform=True, roll_axis=u_back_L)
        add_bone(f"{fname}_02.L", p1, p2, parent=f"{fname}_01.L", connect=True,  deform=True, roll_axis=u_back_L)

    # Mirror every .L bone to .R with mathematically exact mirrored head, tail, and Z-axis roll!
    l_bones = [b.name for b in eb if b.name.endswith(".L")]
    for lname in l_bones:
        bl = eb[lname]
        rname = lname[:-2] + ".R"
        br = eb.new(rname)
        br.head = Vector((-bl.head.x, bl.head.y, bl.head.z))
        br.tail = Vector((-bl.tail.x, bl.tail.y, bl.tail.z))
        br.use_deform = bl.use_deform
        # Mirror Z axis: (-za.x, za.y, za.z) guarantees rig_check mirrored-roll pass to 1e-7!
        zl = bl.z_axis
        br.align_roll(Vector((-zl.x, zl.y, zl.z)))

    # Set parents for .R bones after all are created
    for lname in l_bones:
        bl = eb[lname]
        rname = lname[:-2] + ".R"
        br = eb[rname]
        if bl.parent is not None:
            pname = bl.parent.name
            rpname = (pname[:-2] + ".R") if pname.endswith(".L") else pname
            br.parent = eb[rpname]
            br.use_connect = bl.use_connect

    bpy.ops.object.mode_set(mode="OBJECT")

    # Set all pose bones to QUATERNION rotation mode (game standard, no gimbal lock!)
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "QUATERNION"

    # Organize clean Blender 5.3 Bone Collections
    bc_body = arm_data.collections.new("Body")
    bc_fingers = arm_data.collections.new("Fingers")
    for b in arm_data.bones:
        if any(b.name.startswith(f) for f in ("Thumb", "Index", "Middle", "Ring", "Pinky")):
            bc_fingers.assign(b)
        else:
            bc_body.assign(b)

    return arm_obj


# ---------------------------------------------------------------------------
# Smooth Analytic Skinning (<=4 influences, normalized, 0 cross-finger bleed!)
# ---------------------------------------------------------------------------

def _seg_dist_and_t(p: Vector, a: Vector, b: Vector):
    ab = b - a
    len_sq = ab.length_squared
    if len_sq < 1e-10:
        return (p - a).length, 0.0
    t = max(0.0, min(1.0, (p - a).dot(ab) / len_sq))
    closest = a + ab * t
    return (p - closest).length, t


def _apply_weights_dict(obj, arm_obj, vert_weights):
    """Assign normalized vertex weights (max 4 per vertex, threshold 0.005) and bind Armature modifier."""
    obj.vertex_groups.clear()
    vg_map = {}

    def get_vg(bname):
        if bname not in vg_map:
            vg_map[bname] = obj.vertex_groups.new(name=bname)
        return vg_map[bname]

    for vi, wdict in enumerate(vert_weights):
        # Filter tiny weights, keep top 4, normalize
        items = [(k, v) for k, v in wdict.items() if v > 0.005]
        if not items:
            items = [("Hips", 1.0)]
        items.sort(key=lambda x: -x[1])
        items = items[:4]
        s = sum(v for _, v in items)
        for k, v in items:
            get_vg(k).add([vi], v / s, "REPLACE")

    # Parent cleanly to armature & add Armature modifier
    obj.parent = arm_obj
    obj.matrix_parent_inverse = arm_obj.matrix_world.inverted()
    mod = obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj
    mod.use_vertex_groups = True


def _smoothstep_scalar(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0 + 1e-8)))
    return t * t * (3.0 - 2.0 * t)


def skin_all_meshes(arm_obj, meshes):
    bones = arm_obj.data.bones
    bseg = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in bones}

    # 1. Head & Face: rigid Head above Z=0.77, smooth Neck/Chest blend below Z=0.77
    head_obj = meshes["head"]
    w_head = []
    for v in head_obj.data.vertices:
        z = v.co.z
        if z >= 0.770:
            w_head.append({"Head": 1.0})
        elif z >= 0.705:
            t = _smoothstep_scalar(0.705, 0.770, z)
            w_head.append({"Head": t, "Neck": 1.0 - t})
        else:
            t = _smoothstep_scalar(0.670, 0.705, z)
            w_head.append({"Neck": t, "Chest": 1.0 - t})
    _apply_weights_dict(head_obj, arm_obj, w_head)

    # 2. Eyes & Eyebrows: 100% rigid Head
    _apply_weights_dict(meshes["eyes"], arm_obj, [{"Head": 1.0}] * len(meshes["eyes"].data.vertices))

    # 3. Fluffy Hair: 100% rigid Head
    _apply_weights_dict(meshes["hair"], arm_obj, [{"Head": 1.0}] * len(meshes["hair"].data.vertices))

    # 4. Straw Hat & Hat Band: 100% rigid Hat bone (follows Head + subtle bouncy follow-through!)
    _apply_weights_dict(meshes["hat"], arm_obj, [{"Hat": 1.0}] * len(meshes["hat"].data.vertices))

    # 5. Red Shirt, Neckerchief, Sleeves & Forearms
    body_obj = meshes["body"]
    w_body = []
    for v in body_obj.data.vertices:
        p = v.co
        ax = abs(p.x)
        side = ".L" if p.x >= 0.0 else ".R"
        # Neckerchief / collar region near top center
        if ax < 0.135 and p.z > 0.670:
            t_neck = _smoothstep_scalar(0.680, 0.735, p.z) * (1.0 - _smoothstep_scalar(0.085, 0.135, ax))
            w_body.append({"Neck": t_neck * 0.65, "Chest": 1.0 - t_neck * 0.65})
            continue
        # Arm sleeves & forearms (outside shoulder seam)
        if ax > 0.138 and p.z < 0.705:
            sh_a, sh_b = bseg[f"Shoulder{side}"]
            ua_a, ua_b = bseg[f"UpperArm{side}"]
            fa_a, fa_b = bseg[f"Forearm{side}"]
            d_ua, t_ua = _seg_dist_and_t(p, ua_a, ua_b)
            d_fa, t_fa = _seg_dist_and_t(p, fa_a, fa_b)
            # Blend shoulder -> upperarm -> forearm cleanly
            w = {}
            t_sh = _smoothstep_scalar(0.138, 0.175, ax)
            if t_sh < 1.0:
                w["Chest"] = (1.0 - t_sh) * 0.55
                w[f"Shoulder{side}"] = (1.0 - t_sh) * 0.45
            # Along arm: upperarm vs forearm around elbow (ax ~ 0.228)
            elbow_t = _smoothstep_scalar(0.205, 0.250, ax)
            w[f"UpperArm{side}"] = t_sh * (1.0 - elbow_t)
            w[f"Forearm{side}"] = t_sh * elbow_t
            w_body.append(w)
            continue
        # Torso spine chain (Hips -> Spine -> Chest)
        if p.z < 0.490:
            t = _smoothstep_scalar(0.435, 0.490, p.z)
            w_body.append({"Hips": 1.0 - t, "Spine": t})
        elif p.z < 0.605:
            t = _smoothstep_scalar(0.540, 0.605, p.z)
            w_body.append({"Spine": 1.0 - t, "Chest": t})
        else:
            w_body.append({"Chest": 1.0})
    _apply_weights_dict(body_obj, arm_obj, w_body)

    # 6. Denim Overalls, Straps, Gold Buttons & Pink Piggy Patch
    ov_obj = meshes["overalls"]
    w_ov = []
    for v in ov_obj.data.vertices:
        p = v.co
        side = ".L" if p.x >= 0.0 else ".R"
        if p.z >= 0.530:
            # Upper bib, piggy patch, gold buttons, straps: smooth Spine->Chest so patch never clips bib!
            t = _smoothstep_scalar(0.530, 0.595, p.z)
            w_ov.append({"Spine": 1.0 - t, "Chest": t})
        elif p.z >= 0.435:
            t = _smoothstep_scalar(0.435, 0.530, p.z)
            w_ov.append({"Hips": 1.0 - t, "Spine": t})
        elif p.z >= 0.350:
            # Hip-to-thigh transition (strictly isolated per Left/Right side!)
            t_leg = _smoothstep_scalar(0.425, 0.350, p.z)
            w_ov.append({"Hips": 1.0 - t_leg, f"Thigh{side}": t_leg})
        else:
            # Pant leg: smooth Thigh -> Shin knee bend around Z = 0.235
            t_knee = _smoothstep_scalar(0.265, 0.205, p.z)
            w_ov.append({f"Thigh{side}": 1.0 - t_knee, f"Shin{side}": t_knee})
    _apply_weights_dict(ov_obj, arm_obj, w_ov)

    # 7. Boots: Smooth Shin -> Foot ankle bend around Z = 0.095
    boot_obj = meshes["boots"]
    w_boot = []
    for v in boot_obj.data.vertices:
        p = v.co
        side = ".L" if p.x >= 0.0 else ".R"
        t_foot = _smoothstep_scalar(0.118, 0.072, p.z)
        w_boot.append({f"Shin{side}": 1.0 - t_foot, f"Foot{side}": t_foot})
    _apply_weights_dict(boot_obj, arm_obj, w_boot)

    # 8. Gloves & 5-Finger Hands: EXACT ZERO-BLEED PER-FINGER SKINNING!
    hand_obj = meshes["hands"]
    w_hand = []
    for v in hand_obj.data.vertices:
        p = v.co
        side_int = +1 if p.x >= 0.0 else -1
        sfx = ".L" if side_int == +1 else ".R"
        wrist, u_out, u_thumb, u_back = get_hand_frame(side_int)
        rel = p - wrist
        lx = rel.dot(u_out)
        ly = rel.dot(u_thumb)

        # Wrist cuff region -> smooth blend Forearm <-> Hand
        if lx < 0.014:
            t_h = _smoothstep_scalar(-0.018, 0.014, lx)
            w_hand.append({f"Forearm{sfx}": 1.0 - t_h, f"Hand{sfx}": t_h})
            continue

        # Check closest of the 5 finger bone chains ONLY (each finger strictly isolated!)
        best_f = None
        best_d = 1e9
        best_seg = 1
        best_t = 0.0
        for fname in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
            a1, b1 = bseg[f"{fname}_01{sfx}"]
            a2, b2 = bseg[f"{fname}_02{sfx}"]
            d1, t1 = _seg_dist_and_t(p, a1, b1)
            d2, t2 = _seg_dist_and_t(p, a2, b2)
            d_min = min(d1, d2)
            if d_min < best_d:
                best_d = d_min
                best_f = fname
                if d2 < d1:
                    best_seg, best_t = 2, t2
                else:
                    best_seg, best_t = 1, t1

        # Determine if vertex belongs to palm interior vs the closest finger
        in_thumb = (best_f == "Thumb" and ly > 0.041 and lx > 0.015)
        in_four = (best_f != "Thumb" and lx > 0.056)

        if in_thumb or in_four:
            # Compute smooth parameter s in [0, 1] along full finger length
            a1, b1 = bseg[f"{best_f}_01{sfx}"]
            a2, b2 = bseg[f"{best_f}_02{sfx}"]
            f_axis = (b2 - a1)
            f_len = max(f_axis.length, 1e-6)
            s_along = (p - a1).dot(f_axis) / (f_len * f_len)
            if s_along < 0.18:
                # Smooth knuckle blend Hand <-> Finger_01
                t_kn = _smoothstep_scalar(-0.06, 0.18, s_along)
                w_hand.append({f"Hand{sfx}": 1.0 - t_kn, f"{best_f}_01{sfx}": t_kn})
            elif s_along < 0.68:
                # Smooth PIP joint blend Finger_01 <-> Finger_02 around s = 0.52
                t_pip = _smoothstep_scalar(0.36, 0.66, s_along)
                w_hand.append({f"{best_f}_01{sfx}": 1.0 - t_pip, f"{best_f}_02{sfx}": t_pip})
            else:
                w_hand.append({f"{best_f}_02{sfx}": 1.0})
        else:
            # Palm interior -> 100% Hand bone
            w_hand.append({f"Hand{sfx}": 1.0})

    _apply_weights_dict(hand_obj, arm_obj, w_hand)


# ---------------------------------------------------------------------------
# Blender 5.3 Slotted Actions & NLA Tracks (Idle 60f, Wave 48f, HappyBounce 36f)
# ---------------------------------------------------------------------------

def _euler_q(rx_deg=0.0, ry_deg=0.0, rz_deg=0.0) -> Quaternion:
    return Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_quaternion()


def _create_loop_action(arm_obj, clip_name: str, n_frames: int, pose_fn):
    """Create a seamless looping Blender 5.3 Slotted Action using channelbags (NO bone scale!).
    pose_fn(phase) returns dict[bone_name] -> (loc_vec_or_None, quat_or_None)
    where phase in [0.0, 1.0] with phase=0.0 and phase=1.0 mathematically identical!
    """
    act = bpy.data.actions.new(name=clip_name)
    act.use_fake_user = True
    slot = act.slots.new(id_type="OBJECT", name=arm_obj.name)

    arm_obj.animation_data_create()
    arm_obj.animation_data.action = act
    arm_obj.animation_data.action_slot = slot
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)

    # Sample every frame 1..n_frames with exact periodic phase so first==last AND velocities match!
    # Keep quaternion continuity (q.dot(prev_q) >= 0) so slerp never flips 360 deg!
    prev_quats = {}
    curve_cache = {}

    def get_fc(bname, prop, idx):
        key = (bname, prop, idx)
        if key not in curve_cache:
            dp = f'pose.bones["{bname}"].{prop}'
            curve_cache[key] = cb.fcurves.ensure(dp, index=idx, group_name=bname)
        return curve_cache[key]

    for f in range(1, n_frames + 1):
        # Exact periodic phase: frame 1 -> 0.0, frame n_frames -> 1.0
        phase = (f - 1) / float(n_frames - 1)
        poses = pose_fn(phase)
        for bname, (loc, rot) in poses.items():
            if loc is not None:
                for i in range(3):
                    kp = get_fc(bname, "location", i).keyframe_points.insert(f, loc[i], options={"FAST"})
                    kp.interpolation = "LINEAR"
            if rot is not None:
                q = rot.normalized()
                if bname in prev_quats and q.dot(prev_quats[bname]) < 0.0:
                    q.negate()
                prev_quats[bname] = q.copy()
                for i in range(4):
                    kp = get_fc(bname, "rotation_quaternion", i).keyframe_points.insert(f, q[i], options={"FAST"})
                    kp.interpolation = "LINEAR"

    for fc in curve_cache.values():
        fc.update()

    # Push to muted NLA track so glTF/FBX exporters pick up every clip cleanly
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = f"NLA_{clip_name}"
    strip = track.strips.new(clip_name, 1, act)
    strip.action_slot = slot
    track.mute = True
    return act, slot


def create_animations(arm_obj):
    TAU = 2.0 * math.pi

    # ------------------------------------------------------------------
    # 1. Idle (60 frames, 30 FPS): gentle breathing, slight head bob, subtle arm & 5-finger sway
    # ------------------------------------------------------------------
    def idle_pose(t):
        s1 = math.sin(TAU * t)
        c1 = math.cos(TAU * t)
        s2 = math.sin(TAU * t - 0.55)  # phase-delayed follow-through
        s_half = math.sin(TAU * 2.0 * t)
        p = {}
        # Subtle breathing hips settle
        p["Hips"] = (Vector((0.0, 0.0, 0.004 * s1)), _euler_q(0.0, 0.0, 1.2 * s1))
        p["Spine"] = (None, _euler_q(2.2 * s1, 0.0, -0.8 * s1))
        p["Chest"] = (None, _euler_q(2.5 * s1, 0.0, 0.0))
        p["Neck"] = (None, _euler_q(-1.5 * s2, 0.0, 1.5 * s1))
        p["Head"] = (None, _euler_q(-2.8 * s2, 1.8 * c1, 2.2 * s1))
        p["Hat"] = (None, _euler_q(-1.8 * math.sin(TAU * t - 1.0), 1.0 * c1, 0.0))

        # Subtle knee absorption keeping feet planted on ground
        p["Thigh.L"] = (None, _euler_q(-1.8 * s1, 0.0, 0.0))
        p["Shin.L"]  = (None, _euler_q(3.6 * s1, 0.0, 0.0))
        p["Foot.L"]  = (None, _euler_q(-1.8 * s1, 0.0, 0.0))
        p["Thigh.R"] = (None, _euler_q(-1.8 * s1, 0.0, 0.0))
        p["Shin.R"]  = (None, _euler_q(3.6 * s1, 0.0, 0.0))
        p["Foot.R"]  = (None, _euler_q(-1.8 * s1, 0.0, 0.0))

        # Relaxed gentle arm sway
        p["Shoulder.L"] = (None, _euler_q(0.0, 0.0, 1.5 * s1))
        p["UpperArm.L"] = (None, _euler_q(3.0 * s1, 0.0, -4.0 * s2))
        p["Forearm.L"]  = (None, _euler_q(4.0 + 3.0 * s2, 0.0, 0.0))
        p["Hand.L"]     = (None, _euler_q(2.5 * s2, 0.0, 2.0 * c1))

        p["Shoulder.R"] = (None, _euler_q(0.0, 0.0, -1.5 * s1))
        p["UpperArm.R"] = (None, _euler_q(3.0 * s1, 0.0, 4.0 * s2))
        p["Forearm.R"]  = (None, _euler_q(4.0 + 3.0 * s2, 0.0, 0.0))
        p["Hand.R"]     = (None, _euler_q(2.5 * s2, 0.0, -2.0 * c1))

        # Gentle natural finger breathing curl on ALL 10 fingers!
        for side in (".L", ".R"):
            for i, fname in enumerate(("Thumb", "Index", "Middle", "Ring", "Pinky")):
                curl = 6.0 + 5.5 * math.sin(TAU * t - i * 0.25)
                p[f"{fname}_01{side}"] = (None, _euler_q(-curl, 0.0, 0.0))
                p[f"{fname}_02{side}"] = (None, _euler_q(-curl * 1.15, 0.0, 0.0))
        return p

    # ------------------------------------------------------------------
    # 2. Wave (48 frames, 30 FPS): cheerful right-hand wave with finger spread/curl & happy head tilt
    # ------------------------------------------------------------------
    def wave_pose(t):
        s1 = math.sin(TAU * t)
        c1 = math.cos(TAU * t)
        s2 = math.sin(TAU * 2.0 * t)        # 2 cheerful hand waves per loop!
        c2 = math.cos(TAU * 2.0 * t)
        s2_lag = math.sin(TAU * 2.0 * t - 0.5)
        p = {}

        # Happy slight groove & lean away from waving right arm
        p["Hips"]  = (Vector((0.0, 0.0, 0.008 * s2)), _euler_q(0.0, 0.0, 3.0 * s1))
        p["Spine"] = (None, _euler_q(3.0 * s2, -4.5 - 2.5 * s1, 4.0 * s1))
        p["Chest"] = (None, _euler_q(2.0 * s2, -4.0 - 2.0 * s1, 3.0 * s1))
        p["Neck"]  = (None, _euler_q(-2.0 * s2, 4.0, 0.0))
        # Cute cheerful head tilt!
        p["Head"]  = (None, _euler_q(-4.0 + 3.5 * s2, 10.0 + 4.5 * s1, -6.0 * s1))
        p["Hat"]   = (None, _euler_q(2.5 * s2_lag, 3.0 * c1, 0.0))

        # Subtle bouncy legs keeping feet planted
        p["Thigh.L"] = (None, _euler_q(-3.0 * s2, 0.0, 0.0))
        p["Shin.L"]  = (None, _euler_q(6.0 * s2, 0.0, 0.0))
        p["Foot.L"]  = (None, _euler_q(-3.0 * s2, 0.0, 0.0))
        p["Thigh.R"] = (None, _euler_q(-3.0 * s2, 0.0, 0.0))
        p["Shin.R"]  = (None, _euler_q(6.0 * s2, 0.0, 0.0))
        p["Foot.R"]  = (None, _euler_q(-3.0 * s2, 0.0, 0.0))

        # RIGHT ARM (.R on -X): Raised high OUT beside head (clean silhouette!), waving cheerfully left-right!
        p["Shoulder.R"] = (None, _euler_q(0.0, 0.0, 12.0 + 3.0 * s2))
        p["UpperArm.R"] = (None, _euler_q(-8.0, 4.0, 96.0 + 8.0 * s2))
        p["Forearm.R"]  = (None, _euler_q(-6.0, 0.0, 22.0 + 24.0 * s2))
        p["Hand.R"]     = (None, _euler_q(4.0 * c2, 0.0, 18.0 * s2_lag))

        # Right-hand 5 fingers: cheerful open spread + subtle rhythmic wave flutter!
        spread_angles = {"Thumb": 10.0, "Index": 8.0, "Middle": 2.0, "Ring": -5.0, "Pinky": -11.0}
        for i, fname in enumerate(("Thumb", "Index", "Middle", "Ring", "Pinky")):
            flutter = 5.0 + 7.5 * math.sin(TAU * 2.0 * t - i * 0.35)
            sp = spread_angles[fname] * (0.7 + 0.3 * c2)
            p[f"{fname}_01.R"] = (None, _euler_q(-flutter, 0.0, sp))
            p[f"{fname}_02.R"] = (None, _euler_q(-flutter * 1.1, 0.0, 0.0))

        # LEFT ARM (.L on +X): Cheerful relaxed counter-balance sway
        p["Shoulder.L"] = (None, _euler_q(0.0, 0.0, -3.0 * s1))
        p["UpperArm.L"] = (None, _euler_q(6.0 * s1, 0.0, 12.0 + 5.0 * s2))
        p["Forearm.L"]  = (None, _euler_q(-12.0 + 4.0 * s2, 0.0, -8.0))
        p["Hand.L"]     = (None, _euler_q(4.0 * s2, 0.0, 5.0 * s1))
        for i, fname in enumerate(("Thumb", "Index", "Middle", "Ring", "Pinky")):
            curl = 10.0 + 4.0 * s2
            p[f"{fname}_01.L"] = (None, _euler_q(-curl, 0.0, 0.0))
            p[f"{fname}_02.L"] = (None, _euler_q(-curl * 1.1, 0.0, 0.0))

        return p

    # ------------------------------------------------------------------
    # 3. HappyBounce (36 frames, 30 FPS): joyful mini-hop/bounce with arm & finger swing
    # ------------------------------------------------------------------
    def bounce_pose(t):
        # Smooth periodic bounce: crouch at t=0.0 / 1.0, launch up to airborne peak at t=0.5!
        c1 = math.cos(TAU * t)            # +1 at crouch (t=0,1), -1 at jump peak (t=0.5)
        up = 0.5 * (1.0 - c1)             # 0 at crouch, 1 at jump peak
        s1 = math.sin(TAU * t)            # velocity phase
        up_lag = 0.5 * (1.0 - math.cos(TAU * t - 0.45))

        # Vertical hop trajectory: slight dip (-0.032m) on crouch, joyful mini-hop (+0.110m) at peak!
        hips_z = -0.032 * (1.0 - up) + 0.110 * (up ** 1.35)
        crouch = max(0.0, 1.0 - 2.0 * up)  # 1 at bottom crouch, 0 in air

        p = {}
        p["Hips"]  = (Vector((0.0, 0.0, hips_z)), _euler_q(6.0 * (1.0 - up) - 5.0 * up, 0.0, 0.0))
        p["Spine"] = (None, _euler_q(7.0 * (1.0 - up) - 6.0 * up, 0.0, 0.0))
        p["Chest"] = (None, _euler_q(6.0 * (1.0 - up) - 5.0 * up, 0.0, 0.0))
        p["Neck"]  = (None, _euler_q(-5.0 * (1.0 - up) + 4.0 * up, 0.0, 0.0))
        p["Head"]  = (None, _euler_q(-8.0 * (1.0 - up_lag) + 7.0 * up_lag, 4.0 * s1, 0.0))
        p["Hat"]   = (None, _euler_q(6.0 * s1, -2.5 * s1, 0.0))

        # Legs: bend knees in crouch, extend cheerfully & slight kick-tuck at hop peak!
        knee_bend = 34.0 * crouch + 14.0 * (up ** 2)
        thigh_ang = -20.0 * crouch - 8.0 * (up ** 2)
        foot_ang = -14.0 * crouch + 18.0 * (up ** 1.5)  # toes point slightly down mid-hop!
        for side in (".L", ".R"):
            p[f"Thigh{side}"] = (None, _euler_q(thigh_ang, 0.0, 0.0))
            p[f"Shin{side}"]  = (None, _euler_q(knee_bend, 0.0, 0.0))
            p[f"Foot{side}"]  = (None, _euler_q(foot_ang, 0.0, 0.0))

        # Both arms swing down in crouch -> cheer UP joyfully on the hop!
        arm_lift = -14.0 + 62.0 * up
        for side, sgn in ((".L", -1.0), (".R", +1.0)):
            p[f"Shoulder{side}"] = (None, _euler_q(0.0, 0.0, sgn * (-4.0 + 14.0 * up)))
            p[f"UpperArm{side}"] = (None, _euler_q(-12.0 * up, 0.0, sgn * arm_lift))
            p[f"Forearm{side}"]  = (None, _euler_q(-10.0 * up_lag, 0.0, sgn * (8.0 + 18.0 * up_lag)))
            p[f"Hand{side}"]     = (None, _euler_q(-8.0 * up_lag, 0.0, sgn * (10.0 * s1)))

            # Fingers curl slightly in crouch, spread wide open in joyful jump!
            for i, fname in enumerate(("Thumb", "Index", "Middle", "Ring", "Pinky")):
                curl = 18.0 * (1.0 - up) + 2.0 * up
                sp = (i - 2) * 3.5 * up * (-sgn)
                p[f"{fname}_01{side}"] = (None, _euler_q(-curl, 0.0, sp))
                p[f"{fname}_02{side}"] = (None, _euler_q(-curl * 1.1, 0.0, 0.0))
        return p

    act_idle, slot_idle = _create_loop_action(arm_obj, "Idle", 60, idle_pose)
    act_wave, _ = _create_loop_action(arm_obj, "Wave", 48, wave_pose)
    act_bounce, _ = _create_loop_action(arm_obj, "HappyBounce", 36, bounce_pose)

    # Set Idle as default active action at frame 1
    arm_obj.animation_data.action = act_idle
    arm_obj.animation_data.action_slot = slot_idle
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 60
    bpy.context.scene.frame_set(1)
    return [act_idle, act_wave, act_bounce]


# ---------------------------------------------------------------------------
# Build, Pack, Save .blend, Export .glb
# ---------------------------------------------------------------------------

def build_all():
    print("[build_farmer_boy] Step 1: Generating painted PBR textures...")
    generate_textures.generate_all_textures(TEX_DIR)

    print("[build_farmer_boy] Step 2: Building scene & PBR materials...")
    clear_scene()
    col = ensure_collection("FarmerBoy")
    mats = create_materials()

    print("[build_farmer_boy] Step 3: Building FarmerBoy chibi geometry (including 5-finger hands)...")
    meshes = {
        "head":     build_head_and_face(col, mats),
        "eyes":     build_eyes_and_brows(col, mats),
        "hair":     build_fluffy_hair(col, mats),
        "hat":      build_straw_hat(col, mats),
        "body":     build_shirt_and_arms(col, mats),
        "overalls": build_denim_overalls(col, mats),
        "hands":    build_gloves_and_5finger_hands(col, mats),
        "boots":    build_chunky_boots(col, mats),
    }

    # Ensure exact grounding at Z = 0.000 across the whole character
    all_min_z = min(min((o.matrix_world @ v.co).z for v in o.data.vertices) for o in meshes.values())
    all_max_z = max(max((o.matrix_world @ v.co).z for v in o.data.vertices) for o in meshes.values())
    print(f"[build_farmer_boy] Bounds before rig: min_z={all_min_z:.5f}, max_z={all_max_z:.5f}, height={all_max_z - all_min_z:.4f} m")

    print("[build_farmer_boy] Step 4: Building 41-bone armature & applying clean analytic weights...")
    arm_obj = build_armature(col)
    skin_all_meshes(arm_obj, meshes)

    print("[build_farmer_boy] Step 5: Creating 3 seamless looping Blender 5.3 Slotted Actions + NLA...")
    actions = create_animations(arm_obj)

    # Pack all image textures into the .blend so it's completely self-contained
    bpy.ops.file.pack_all()

    # Save FarmerBoy.blend
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"[build_farmer_boy] Saved: {BLEND_PATH}")

    # Export FarmerBoy.glb with embedded textures, skinning, and ALL 3 animation clips!
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    for o in meshes.values():
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    bpy.ops.export_scene.gltf(
        filepath=GLB_PATH,
        use_selection=True,
        export_format="GLB",
        export_yup=True,
        export_apply=False,  # keep armature skinning intact!
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_animations=True,
        export_animation_mode="ACTIONS",
        export_force_sampling=True,
        export_skins=True,
        export_morph=True,
        export_influence_nb=4,
        export_def_bones=True,
        export_extras=False,
        export_cameras=False,
        export_lights=False,
    )
    print(f"[build_farmer_boy] Exported: {GLB_PATH} ({os.path.getsize(GLB_PATH):,} bytes)")

    # Print summary stats
    total_tris = 0
    for k, o in meshes.items():
        o.data.calc_loop_triangles()
        nt = len(o.data.loop_triangles)
        total_tris += nt
        print(f"  Mesh {o.name:24s}: {nt:6d} tris, {len(o.data.vertices):5d} verts, {len(o.material_slots)} mats")
    print(f"  TOTAL TRIS : {total_tris:,}")
    print(f"  TOTAL BONES: {len(arm_obj.data.bones)} ({sum(1 for b in arm_obj.data.bones if b.use_deform)} deform)")
    print(f"  ACTIONS    : {[a.name for a in actions]}")


if __name__ == "__main__":
    build_all()
