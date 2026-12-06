"""Reproducible Blender 5.3 builder for Chibi Character 1: FarmerBoy (v2 Polish).

Builds:
  - Stylized cute chibi FarmerBoy (~1.29 m tall, grounded at Z=0, facing -Y, A-pose)
    closely matching Reference Sheet Row 1 (Front, 3/4 Front, Left Side, 3/4 Back, Top)
  - High-res painted PBR textures in textures/*.png (packed into .blend & embedded in .glb)
  - Soft chubby chibi face, HUGE round glossy brown eyes with amber lower glow & catchlights,
    visible curved dark-brown eyebrows, cheerful open D-shaped smiling mouth + pink tongue,
    warm peach-pink radial cheek blush, velvety soft matte chibi skin
  - Fluffy layered organically tapered anime hair (tousled parted bangs, cheek-tucked sideburns,
    compact rounded short layered back crown — ZERO tube/sausage look, ZERO hat clipping!)
  - Snug, slightly back-tilted (-7.5 deg) rounded golden straw hat with gently downturned brim,
    crisp red band + yellow/orange accent & left side ribbon detail
  - High-tied sunny yellow neckerchief above the denim bib (ZERO overlap with pink piggy patch!),
    folded red collar, puffier short red sleeves with thick white rolled cuffs, blue denim overalls
    with 2 gold buttons, centered pink piggy emblem patch, and thick rolled denim ankle cuffs
  - 5 distinct, cleanly separated, plump countable 3D fingers on BOTH Left and Right gloved hands
  - Clean 41-bone game armature (FarmerBoy_Armature) with 20 finger bones (10 chains x 2 segments)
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

# Shared straw hat transform (used by both hat builder AND hair-clearance clamp!)
HAT_CENTER = Vector((0.0, 0.022, 1.056))
HAT_TILT_DEG = -7.5  # gentle backward tilt hugs back crown & frames bangs cleanly!
HAT_ROT = Euler((math.radians(HAT_TILT_DEG), 0.0, 0.0), "XYZ").to_matrix()
HAT_INV_ROT = HAT_ROT.inverted()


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


def _smoothstep_scalar(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0 + 1e-8)))
    return t * t * (3.0 - 2.0 * t)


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
                      scale_xy=(1.0, 1.0), rot_mat: Matrix = None, ring_mat_indices=None):
    """Revolve a list of (radius, z) rings around Z axis to create a clean watertight quad mesh.
    ring_mat_indices: optional list of material_index per quad band (len = len(profile) - 1).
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
            x = -math.sin(ang) * r_eff * sx
            y = math.cos(ang) * r_eff * sy
            p = center + (rot_mat @ Vector((x, y, z)))
            ring.append(bm.verts.new(p))
        rings.append((ring, v_coords[idx], r))

    faces = []
    for i in range(len(rings) - 1):
        r0, v0, _ = rings[i]
        r1, v1, _ = rings[i + 1]
        m_idx = ring_mat_indices[i] if ring_mat_indices is not None else mat_index
        for s in range(segs):
            s_next = (s + 1) % segs
            try:
                f = bm.faces.new((r0[s], r0[s_next], r1[s_next], r1[s]))
                f.material_index = m_idx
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
        bot_m = ring_mat_indices[0] if ring_mat_indices is not None else mat_index
        top_m = ring_mat_indices[-1] if ring_mat_indices is not None else mat_index
        bot_ring, _v_bot, _ = rings[0]
        bot_center = bm.verts.new(center + (rot_mat @ Vector((0, 0, profile[0][1]))))
        for s in range(segs):
            s_next = (s + 1) % segs
            try:
                f = bm.faces.new((bot_center, bot_ring[s_next], bot_ring[s]))
                f.material_index = bot_m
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
                f.material_index = top_m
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
                         elliptical=(1.0, 1.0), closed=False, seg_mat_indices=None):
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
        m_idx = seg_mat_indices[step_idx] if seg_mat_indices is not None else mat_index
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((rings[i0][s], rings[i0][sn], rings[i1][sn], rings[i1][s]))
            f.material_index = m_idx
            f.smooth = True
            if uv_layer is not None:
                u0, u1 = s / segs, (s + 1) / segs
                for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    loop[uv_layer].uv = uv
            faces.append(f)

    if cap_start and not closed:
        m0 = seg_mat_indices[0] if seg_mat_indices is not None else mat_index
        c0 = bm.verts.new(pts[0] - tangents[0] * (radii[0] * 0.45))
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((c0, rings[0][sn], rings[0][s]))
            f.material_index = m0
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
        m1 = seg_mat_indices[-1] if seg_mat_indices is not None else mat_index
        c1 = bm.verts.new(pts[-1] + tangents[-1] * (radii[-1] * 0.45))
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((rings[-1][s], rings[-1][sn], c1))
            f.material_index = m1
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


def add_sculpted_hair_lock(bm: bmesh.types.BMesh, points, widths, thicknesses,
                           head_center: Vector, segs: int = 12, mat_index: int = 0,
                           uv_layer=None, curl_tip: float = 0.0):
    """Build a soft, organically tapered, crescent/lens-shaped anime hair lock (NEVER a stiff cone/tube!).
    Cross-section is softly flattened & slightly cupped around the head with a gentle central ridge
    so overlapping locks blend into plush fluffy stylized anime hair.
    """
    n = len(points)
    pts = [Vector(p) for p in points]
    rings = []

    for i in range(n):
        t_param = i / float(max(n - 1, 1))
        if i == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[i + 1] - pts[i - 1]).normalized()
        if tan.length < 1e-6:
            tan = Vector((0, 0, -1))

        # Outward radial direction pointing away from skull center
        out_raw = pts[i] - head_center
        if out_raw.length < 1e-5:
            out_raw = Vector((0, -1, 0))
        out_dir = (out_raw - tan * out_raw.dot(tan))
        if out_dir.length < 1e-5:
            out_dir = Vector((0, -1, 0))
        out_dir.normalize()
        side_dir = tan.cross(out_dir).normalized()

        w = max(widths[i], 0.002)
        th = max(thicknesses[i], 0.002)

        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            cs = math.cos(ang)  # -1..1 across lock width
            sn = math.sin(ang)  # +1 outer face, -1 inner skull-facing side
            # Soft almond/lens silhouette with gentle outward crest & subtle skull cupping
            u_w = cs * w
            # Slight ridge crest on outer face, softly flatter on inner face
            if sn >= 0.0:
                u_t = (sn ** 0.85) * th * 1.15
            else:
                u_t = -((-sn) ** 0.90) * th * 0.72
            # Cup edges gently inward toward skull for organic snug layering
            cup = -0.22 * (cs * cs) * th
            p_v = pts[i] + side_dir * u_w + out_dir * (u_t + cup)
            ring.append(bm.verts.new(p_v))
        rings.append((ring, t_param))

    faces = []
    for i in range(n - 1):
        r0, t0 = rings[i]
        r1, t1 = rings[i + 1]
        # Map v=1 at root -> v=0.12 at tip so hair highlight halo falls nicely on upper-mid bangs!
        v0 = 0.96 - 0.84 * t0
        v1 = 0.96 - 0.84 * t1
        for s in range(segs):
            sn = (s + 1) % segs
            u0, u1 = s / segs, (s + 1) / segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_index
            f.smooth = True
            if uv_layer is not None:
                for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    lp[uv_layer].uv = uv
            faces.append(f)

    # Cap root & tapered soft tip cleanly (watertight!)
    tan0 = (pts[1] - pts[0]).normalized()
    tan1 = (pts[-1] - pts[-2]).normalized()
    out1 = (pts[-1] - head_center).normalized()
    c0 = bm.verts.new(pts[0] - tan0 * (thicknesses[0] * 0.40))
    c1 = bm.verts.new(pts[-1] + tan1 * (widths[-1] * 0.65) + out1 * curl_tip)
    for s in range(segs):
        sn = (s + 1) % segs
        a0 = 2.0 * math.pi * s / segs
        a1 = 2.0 * math.pi * (s + 1) / segs
        f0 = bm.faces.new((c0, rings[0][0][sn], rings[0][0][s]))
        f0.material_index = mat_index
        f0.smooth = True
        if uv_layer is not None:
            for lp, uv in zip(f0.loops, [(0.5, 0.90), (0.5 + 0.12 * math.cos(a1), 0.90 + 0.06 * math.sin(a1)),
                                         (0.5 + 0.12 * math.cos(a0), 0.90 + 0.06 * math.sin(a0))]):
                lp[uv_layer].uv = uv
        f1 = bm.faces.new((rings[-1][0][s], rings[-1][0][sn], c1))
        f1.material_index = mat_index
        f1.smooth = True
        if uv_layer is not None:
            for lp, uv in zip(f1.loops, [(0.5 + 0.12 * math.cos(a0), 0.14 + 0.06 * math.sin(a0)),
                                         (0.5 + 0.12 * math.cos(a1), 0.14 + 0.06 * math.sin(a1)), (0.5, 0.08)]):
                lp[uv_layer].uv = uv
        faces.extend([f0, f1])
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
        theta = math.pi * i / rings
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
                 metallic: float = 0.0, coat: float = 0.0, coat_rough: float = 0.08,
                 spec_ior: float = 0.5):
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
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec_ior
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
    # Soft velvety chibi skin (roughness 0.72, low specular -> ZERO plastic forehead shine!)
    mats["face"] = make_pbr_mat(
        "M_FarmerBoy_Face",
        base_tex="T_FarmerBoy_Face_BaseColor.png",
        roughness=0.72,
        spec_ior=0.18,
    )
    # Match sRGB [0.955, 0.695, 0.545] converted to linear for solid skin parts (ears, nose, neck, forearms)!
    mats["skin"] = make_pbr_mat(
        "M_FarmerBoy_Skin",
        base_color=(0.902, 0.440, 0.258, 1.0),
        roughness=0.72,
        spec_ior=0.18,
    )
    # Lush glossy sparkling anime eyes (subtle coat so painted rich dark iris & catchlights NEVER wash out!)
    mats["eye"] = make_pbr_mat(
        "M_FarmerBoy_Eye",
        base_tex="T_FarmerBoy_Eye_BaseColor.png",
        roughness=0.18,
        coat=0.22,
        coat_rough=0.10,
        spec_ior=0.25,
    )
    mats["hair"] = make_pbr_mat(
        "M_FarmerBoy_Hair",
        base_tex="T_FarmerBoy_Hair_BaseColor.png",
        rough_tex="T_FarmerBoy_Hair_Roughness.png",
        roughness=0.52,
        spec_ior=0.34,
    )
    mats["straw_hat"] = make_pbr_mat(
        "M_FarmerBoy_StrawHat",
        base_tex="T_FarmerBoy_StrawHat_BaseColor.png",
        rough_tex="T_FarmerBoy_StrawHat_Roughness.png",
        normal_tex="T_FarmerBoy_StrawHat_Normal.png",
        normal_strength=0.62,
        spec_ior=0.28,
    )
    mats["hat_band"] = make_pbr_mat(
        "M_FarmerBoy_HatBand",
        base_tex="T_FarmerBoy_HatBand_BaseColor.png",
        roughness=0.68,
        spec_ior=0.25,
    )
    mats["shirt"] = make_pbr_mat(
        "M_FarmerBoy_Shirt",
        base_tex="T_FarmerBoy_Shirt_BaseColor.png",
        roughness=0.74,
        spec_ior=0.25,
    )
    mats["shirt_cuff"] = make_pbr_mat(
        "M_FarmerBoy_ShirtCuff",
        base_color=(0.97, 0.95, 0.92, 1.0),
        roughness=0.76,
        spec_ior=0.22,
    )
    mats["neckerchief"] = make_pbr_mat(
        "M_FarmerBoy_Neckerchief",
        base_tex="T_FarmerBoy_Neckerchief_BaseColor.png",
        roughness=0.70,
        spec_ior=0.25,
    )
    mats["denim"] = make_pbr_mat(
        "M_FarmerBoy_Denim",
        base_tex="T_FarmerBoy_Denim_BaseColor.png",
        rough_tex="T_FarmerBoy_Denim_Roughness.png",
        normal_tex="T_FarmerBoy_Denim_Normal.png",
        normal_strength=0.55,
        spec_ior=0.26,
    )
    # Richer deeper cuffed indigo denim texture for thick rolled ankle cuffs (proper sRGB texture!)
    mats["denim_cuff"] = make_pbr_mat(
        "M_FarmerBoy_DenimCuff",
        base_tex="T_FarmerBoy_DenimCuff_BaseColor.png",
        rough_tex="T_FarmerBoy_Denim_Roughness.png",
        normal_tex="T_FarmerBoy_Denim_Normal.png",
        normal_strength=0.62,
        roughness=0.82,
        spec_ior=0.24,
    )
    mats["pig_patch"] = make_pbr_mat(
        "M_FarmerBoy_PigPatch",
        base_tex="T_FarmerBoy_PigPatch_BaseColor.png",
        roughness=0.72,
        spec_ior=0.24,
    )
    mats["pig_ear"] = make_pbr_mat(
        "M_FarmerBoy_PigEar",
        base_color=(0.98, 0.67, 0.75, 1.0),
        roughness=0.72,
        spec_ior=0.24,
    )
    mats["gold"] = make_pbr_mat(
        "M_FarmerBoy_GoldButton",
        base_color=(0.98, 0.77, 0.20, 1.0),
        roughness=0.22,
        metallic=0.92,
    )
    # Soft matte-satin warm brown leather (no harsh plastic shine!)
    mats["leather"] = make_pbr_mat(
        "M_FarmerBoy_Leather",
        base_tex="T_FarmerBoy_Leather_BaseColor.png",
        rough_tex="T_FarmerBoy_Leather_Roughness.png",
        normal_tex="T_FarmerBoy_Leather_Normal.png",
        normal_strength=0.45,
        spec_ior=0.32,
    )
    mats["boot_sole"] = make_pbr_mat(
        "M_FarmerBoy_BootSole",
        base_color=(0.15, 0.080, 0.042, 1.0),
        roughness=0.80,
        spec_ior=0.24,
    )
    mats["boot_lace"] = make_pbr_mat(
        "M_FarmerBoy_BootLace",
        base_color=(0.88, 0.74, 0.50, 1.0),
        roughness=0.74,
        spec_ior=0.24,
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
    wrist = Vector((sx * 0.294, 0.002, 0.508))
    u_out = Vector((sx * 0.710, -0.065, -0.701)).normalized()
    palm_hint = Vector((-sx * 0.24, -0.95, -0.18)).normalized()
    u_palm = (palm_hint - u_out * palm_hint.dot(u_out)).normalized()
    u_back = -u_palm
    u_thumb = u_out.cross(u_back).normalized()
    if u_thumb.z < 0:
        u_thumb = -u_thumb
    u_back = u_out.cross(u_thumb).normalized()
    if u_back.dot(-u_palm) < 0:
        u_back = -u_back
    return wrist, u_out, u_thumb, u_back


# Soft, chubbier cute chibi 5-finger specs (clearly separated & countable, NOT spindly!)
# name: (root_x, root_y, root_z, angle_deg_in_xy, pitch_deg_to_palm, length, r_base, r_tip)
FINGER_SPECS = {
    "Thumb":  (0.031,  0.044, -0.004,  54.0, -10.0, 0.044, 0.0156, 0.0138),
    "Index":  (0.064,  0.036,  0.000,  17.0,  -3.0, 0.051, 0.0142, 0.0124),
    "Middle": (0.067,  0.012,  0.000,   3.0,  -3.0, 0.056, 0.0146, 0.0128),
    "Ring":   (0.065, -0.012,  0.000, -10.0,  -3.0, 0.050, 0.0138, 0.0120),
    "Pinky":  (0.061, -0.035,  0.000, -23.0,  -3.0, 0.041, 0.0126, 0.0110),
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
        dx = math.cos(yaw) * math.cos(pitch)
        dy = math.sin(yaw) * math.cos(pitch)
        dz = math.sin(pitch)
        p0 = to_world(rx, ry, rz)
        p1 = to_world(rx + dx * length * 0.52, ry + dy * length * 0.52, rz + dz * length * 0.52)
        p2 = to_world(rx + dx * length, ry + dy * length, rz + dz * length)
        out[fname] = (p0, p1, p2)
    return out


def build_unified_5finger_hand(bm: bmesh.types.BMesh, side: int, mat_idx: int = 0):
    """Build ONE watertight quad cage of a chunky chibi leather glove palm with 5 DISTINCT,
    PLUMP, CLEANLY SEPARATED extruded fingers (Thumb, Index, Middle, Ring, Pinky) ready for Catmull-Clark subdiv.
    """
    wrist, u_out, u_thumb, u_back = get_hand_frame(side)

    def to_w(lx, ly, lz):
        return wrist + u_out * lx + u_thumb * ly + u_back * lz

    y_cols = [-0.045, -0.027, -0.021, -0.004, 0.003, 0.021, 0.028, 0.046]
    x_rows = [-0.016, 0.018, 0.043, 0.064]

    top_grid = []
    bot_grid = []
    for ri, x in enumerate(x_rows):
        t_row = []
        b_row = []
        w_scale = [0.88, 0.96, 1.00, 1.00][ri]
        z_half = [0.024, 0.022, 0.020, 0.017][ri]
        for ci, y in enumerate(y_cols):
            x_eff = x
            if ri == 3:
                if ci in (0, 1):
                    x_eff -= 0.005
                elif ci in (4, 5):
                    x_eff += 0.003
                elif ci in (6, 7):
                    x_eff -= 0.001
            y_norm = y / 0.046
            z_eff = z_half * (1.0 - 0.16 * y_norm * y_norm)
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

    for ri in range(3):
        for ci in range(7):
            make_quad(top_grid[ri][ci], top_grid[ri + 1][ci], top_grid[ri + 1][ci + 1], top_grid[ri][ci + 1])
            make_quad(bot_grid[ri][ci], bot_grid[ri][ci + 1], bot_grid[ri + 1][ci + 1], bot_grid[ri + 1][ci])

    for ci in range(7):
        make_quad(top_grid[0][ci], top_grid[0][ci + 1], bot_grid[0][ci + 1], bot_grid[0][ci])

    for ri in range(3):
        make_quad(top_grid[ri][0], bot_grid[ri][0], bot_grid[ri + 1][0], top_grid[ri + 1][0])

    for ri in (0, 2):
        make_quad(top_grid[ri][7], top_grid[ri + 1][7], bot_grid[ri + 1][7], bot_grid[ri][7])

    for ci in (1, 3, 5):
        make_quad(top_grid[3][ci], bot_grid[3][ci], bot_grid[3][ci + 1], top_grid[3][ci + 1])

    def extrude_finger_from_loop(ring_verts, fname):
        rx, ry, rz, yaw_deg, pitch_deg, length, r_base, r_tip = FINGER_SPECS[fname]
        yaw = math.radians(yaw_deg)
        pitch = math.radians(pitch_deg)
        fdir_loc = Vector((math.cos(yaw) * math.cos(pitch),
                           math.sin(yaw) * math.cos(pitch),
                           math.sin(pitch))).normalized()
        up_loc = Vector((0, 0, 1))
        side_loc = up_loc.cross(fdir_loc).normalized()
        up_loc = fdir_loc.cross(side_loc).normalized()

        p_start_loc = Vector((rx, ry, rz))
        prev_ring = list(ring_verts)

        # 7 plump cross-section stations -> adorable soft chibi glove fingertips!
        stations = [
            (0.14, 1.07,  0.000),
            (0.36, 1.05, -0.0004),
            (0.56, 1.03, -0.0008),
            (0.76, 1.01, -0.0012),
            (0.90, 0.95, -0.0015),
            (0.97, 0.76, -0.0017),
            (1.02, 0.46, -0.0018),
        ]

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
            r_cur = (r_base * (1.0 - t * 0.30) + r_tip * (t * 0.30)) * r_sc * 1.32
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

        make_quad(prev_ring[0], prev_ring[1], prev_ring[2], prev_ring[3])

    finger_cols = [(0, "Pinky"), (2, "Ring"), (4, "Middle"), (6, "Index")]
    for ci, fname in finger_cols:
        socket = [top_grid[3][ci], bot_grid[3][ci], bot_grid[3][ci + 1], top_grid[3][ci + 1]]
        extrude_finger_from_loop(socket, fname)

    thumb_socket = [top_grid[1][7], top_grid[2][7], bot_grid[2][7], bot_grid[1][7]]
    extrude_finger_from_loop(thumb_socket, "Thumb")


# ---------------------------------------------------------------------------
# Character Part Builders
# ---------------------------------------------------------------------------

def build_head_and_face(col, mats):
    """Build soft chubby chibi head (fuller lower cheeks, cute jaw/chin) + subtle ears + button nose + neck."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Plump chubby chibi head centered at Z = 0.942 (wider softer cheeks matching Ref Row 1!)
    head_cz = 0.942
    head_profile = []
    n_rings = 28
    for i in range(1, n_rings):
        th = math.pi * i / n_rings  # 0 (chin) -> pi (crown)
        s = math.sin(th)
        c = -math.cos(th)
        # Chubby soft lower chibi cheeks (peak around c = -0.28) + gently tucked upper scalp inside hair/hat (ZERO hair z-fighting!)
        scalp_tuck = 0.14 * _smoothstep_scalar(0.35, 0.82, c)
        cheek_boost = 1.0 + 0.115 * math.exp(-((c + 0.28) / 0.34) ** 2) - 0.035 * max(0.0, c) - scalp_tuck
        # Keep hidden upper crown softly lower (<= 1.115) well below hair cap (1.175) -> ZERO crown z-fighting!
        z_local = c * (0.205 if c <= 0.0 else 0.178)
        # Softly rounded cute chin curve
        if c < -0.72:
            z_local += (-0.72 - c) * 0.020
        r = s * cheek_boost
        head_profile.append((r, z_local))

    add_lathe_profile(bm, head_profile, segs=44, center=Vector((0, 0, head_cz)),
                      mat_index=0, uv_layer=uv_layer, close_caps=True, scale_xy=(0.242, 0.220))

    # Front-facing cylindrical UV on head so Face texture (blush, D-mouth) aligns cleanly!
    for f in bm.faces:
        if f.material_index != 0:
            continue
        us = []
        for loop in f.loops:
            p = loop.vert.co
            ang = math.atan2(p.x, -p.y)
            u = 0.5 + (ang / (2.0 * math.pi))
            v = (p.z - (head_cz - 0.208)) / 0.416
            us.append((loop, u, max(0.01, min(0.99, v))))
        u_vals = [x[1] for x in us]
        if max(u_vals) - min(u_vals) > 0.5:
            us = [(lp, u + 1.0 if u < 0.25 else u, v) for lp, u, v in us]
        for lp, u, v in us:
            lp[uv_layer].uv = (u, v)

    # Subtle cute rounded ears sitting cleanly at sides (mat_index = 1: skin)
    for sx in (-1.0, 1.0):
        ear_center = Vector((sx * 0.240, 0.008, 0.900))
        ear_rot = Euler((0.0, sx * math.radians(-8.0), sx * math.radians(-14.0)), "XYZ").to_matrix()
        add_uv_sphere(bm, ear_center, (0.036, 0.026, 0.044), segs=18, rings=12,
                      mat_index=1, uv_layer=uv_layer, rot_mat=ear_rot)

    # Cute tiny rounded chibi button nose (gives adorable Ref Left Side profile!)
    add_uv_sphere(bm, Vector((0.0, -0.226, 0.898)), (0.017, 0.020, 0.014),
                  segs=16, rings=10, mat_index=1, uv_layer=uv_layer)

    # Smooth neck connecting chest (Z=0.675) to skull base (Z=0.775)
    neck_prof = [
        (0.068, 0.675),
        (0.060, 0.715),
        (0.058, 0.750),
        (0.068, 0.778),
    ]
    add_lathe_profile(bm, neck_prof, segs=24, center=Vector((0, 0, 0)),
                      mat_index=1, uv_layer=uv_layer, close_caps=True)

    obj = finalize_bmesh_to_object(bm, "FarmerBoy_Head", col, [mats["face"], mats["skin"]])
    return obj


def build_eyes_and_brows(col, mats):
    """Build HUGE, round, glossy anime-chibi eyes + visible soft dark-brown curved eyebrows (FarmerBoy_Eyes)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # HUGE round/slightly-wide 3D glossy eye domes seated naturally into the chubby chibi face!
    for sx in (-1.0, 1.0):
        ec = Vector((sx * 0.082, -0.207, 0.922))
        rot = Euler((math.radians(1.5), 0.0, sx * math.radians(-13.0)), "XYZ").to_matrix()
        # Wide round anime eye proportions (rx=0.062 >= rz=0.060 -> big round cute, NEVER narrow tall oval!)
        faces = add_uv_sphere(bm, ec, (0.062, 0.021, 0.060), segs=26, rings=16,
                              mat_index=0, uv_layer=uv_layer, rot_mat=rot)
        inv_rot = rot.inverted()
        for f in faces:
            c_loc = inv_rot @ (f.calc_center_median() - ec)
            if c_loc.y < 0.002:
                for loop in f.loops:
                    local = inv_rot @ (loop.vert.co - ec)
                    u = 0.5 + (local.x / 0.124)
                    v = 0.5 + (local.z / 0.120)
                    loop[uv_layer].uv = (max(0.01, min(0.99, u)), max(0.01, min(0.99, v)))

    # Soft dark-brown curved eyebrows CLEARLY VISIBLE just above the eyes & below the parted bangs!
    for sx in (-1.0, 1.0):
        brow_pts = [
            Vector((sx * 0.042, -0.220, 0.986)),
            Vector((sx * 0.074, -0.214, 0.998)),
            Vector((sx * 0.108, -0.200, 0.996)),
            Vector((sx * 0.136, -0.181, 0.983)),
        ]
        add_tube_along_curve(bm, brow_pts, [0.0068, 0.0102, 0.0098, 0.0060], segs=10,
                             mat_index=1, uv_layer=uv_layer, cap_start=True, cap_end=True,
                             elliptical=(0.72, 1.18))

    obj = finalize_bmesh_to_object(bm, "FarmerBoy_Eyes", col, [mats["eye"], mats["hair"]])
    return obj


def _clamp_hair_point_inside_hat(p: Vector, margin: float = 0.012) -> Vector:
    """Guarantee ZERO hair vertices poke through the tilted straw hat crown or brim!
    Transforms p into HAT_CENTER/HAT_ROT local space and softly pulls any vertex above the
    brim entry plane cleanly inside the hat's inner crown cavity.
    """
    loc = HAT_INV_ROT @ (p - HAT_CENTER)
    if loc.z > -0.025:
        # Compute hat inner cavity max radius at height loc.z (matching build_straw_hat inner profile)
        if loc.z < 0.055:
            t = max(0.0, (loc.z + 0.025) / 0.080)
            r_max = 0.230 * (1.0 - t) + 0.218 * t - margin
        elif loc.z < 0.130:
            t = (loc.z - 0.055) / 0.075
            r_max = 0.218 * (1.0 - t) + 0.160 * t - margin
        else:
            r_max = 0.060
        r_xy = math.hypot(loc.x, loc.y)
        if r_xy > r_max and r_xy > 1e-6:
            scale = r_max / r_xy
            loc.x *= scale
            loc.y *= scale
        if loc.z > 0.145:
            loc.z = 0.145
        return HAT_CENTER + (HAT_ROT @ loc)
    return p


def build_fluffy_hair(col, mats):
    """Build soft, organically tapered, overlapping fluffy anime hair matching Ref Row 1:
      1. Compact, rounded, subtly scalloped short hair volume hugging the back crown & nape
      2. Tousled central bangs parting gently above the eyes (leaving eyebrows clearly visible!)
      3. Cute cheek-tucking sideburns framing the face cleanly in front of the ears
      4. Short, neat layered nape feathers hugging the back skull (NO dangling v1 sausages!)
      5. Strict mathematical hat-cavity clamp -> ZERO hair clipping through straw hat!
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    head_c = Vector((0.0, 0.0, 0.942))

    # 1. Compact Rounded Hair Cap & Short Back Crown (neat nape at Z~0.810, tucked cleanly under hat!)
    segs = 44
    rings_v = 14
    outer_grid = []
    inner_grid = []
    for ri in range(rings_v):
        tv = ri / float(rings_v - 1)  # 0 at lower hairline rim -> 1 near top crown
        o_row, i_row = [], []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs  # 0 = back (+Y), pi = front (-Y)
            front_fac = 0.5 * (1.0 - math.cos(ang))  # 0 at back, 1 at front
            side_fac = abs(math.sin(ang))

            # Neat short nape at back (0.812), tucked neatly behind/above ears (0.885), lifted cleanly
            # above forehead eyebrows in front (1.028)!
            z_rim = (
                0.812 * (1.0 - front_fac)
                + 1.030 * front_fac
                + 0.018 * (side_fac ** 2) * (1.0 - front_fac)
            )
            # Gentle scalloped wave along lower back hairline so nape reads as soft layered hair
            nape_scallop = 0.008 * math.sin(ang * 9.0) * (1.0 - front_fac) * (1.0 - tv)
            z_rim += nape_scallop

            z_top = 1.176
            z = z_rim + (z_top - z_rim) * math.sin(tv * math.pi * 0.5)

            dz_norm = max(-0.96, min(0.96, (z - 0.942) / 0.212))
            r_skull = math.sqrt(max(0.02, 1.0 - dz_norm * dz_norm))

            # Subtle organic soft fluff below hat brim, hugging skull smoothly at nape (NO flared sausages!)
            hat_tuck = _smoothstep_scalar(1.030, 1.095, z)
            nape_taper = _smoothstep_scalar(0.805, 0.875, z)  # hugs closely at nape!
            # Gentle organic hair wave ridges around back & sides
            fluff_wave = 0.006 * math.sin(ang * 7.0 + tv * 1.4) * (1.0 - hat_tuck) * (1.0 - front_fac)
            base_fluff = (0.018 + 0.014 * nape_taper) * (1.0 - hat_tuck) + 0.016 * hat_tuck
            side_fluff = 0.010 * (side_fac ** 1.5) * nape_taper * (1.0 - hat_tuck)

            rx = (0.242 * r_skull + base_fluff + side_fluff + fluff_wave) * (1.0 - 0.82 * (tv ** 5))
            ry = (0.220 * r_skull + base_fluff + 0.010 * (1.0 - front_fac) * nape_taper * (1.0 - hat_tuck) + fluff_wave) * (1.0 - 0.82 * (tv ** 5))

            x = -math.sin(ang) * max(rx, 0.018)
            y = math.cos(ang) * max(ry, 0.018) + 0.006 * (1.0 - hat_tuck)

            p_out = _clamp_hair_point_inside_hat(Vector((x, y, z)), margin=0.010)
            # Inner shell tucked deeply inside skull (in_scale=0.72 -> ZERO head<->hair z-fighting!)
            in_scale = 0.72
            p_in = Vector((p_out.x * in_scale, p_out.y * in_scale, p_out.z - 0.022 * (1.0 - tv) - 0.028 * tv))
            o_row.append(bm.verts.new(p_out))
            i_row.append(bm.verts.new(p_in))
        outer_grid.append(o_row)
        inner_grid.append(i_row)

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

    # Close hairline rim cleanly between outer and inner shells
    for s in range(segs):
        sn = (s + 1) % segs
        u0, u1 = s / segs, (s + 1) / segs
        fr = bm.faces.new((outer_grid[0][s], inner_grid[0][s], inner_grid[0][sn], outer_grid[0][sn]))
        fr.material_index = 0
        fr.smooth = True
        for lp, uv in zip(fr.loops, [(u0, 0.05), (u0, 0.15), (u1, 0.15), (u1, 0.05)]):
            lp[uv_layer].uv = uv

    # Cap crown apex cleanly inside hat (well above hidden head crown!)
    top_o = bm.verts.new(_clamp_hair_point_inside_hat(Vector((0.0, 0.006, 1.182)), margin=0.012))
    top_i = bm.verts.new(_clamp_hair_point_inside_hat(Vector((0.0, 0.006, 1.150)), margin=0.016))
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

    # 2. Soft Organically Tapered Overlapping Tousled Bangs & Sideburns (matching Ref Row 1!)
    # Sculpted curved ribbon-locks parting gently above the eyes so eyebrows & big round eyes shine!
    def add_clamped_lock(pts_raw, widths, thicknesses, curl_tip=0.0):
        pts_clamped = [_clamp_hair_point_inside_hat(Vector(p), margin=0.014) for p in pts_raw]
        add_sculpted_hair_lock(bm, pts_clamped, widths, thicknesses, head_center=head_c,
                               segs=12, mat_index=0, uv_layer=uv_layer, curl_tip=curl_tip)

    # Central tousled bangs (parting cleanly above brows so cute arched eyebrows show clearly!)
    # Hero center-left sweeping lock dipping softly between the two brows (Z=0.986)
    add_clamped_lock(
        [( 0.012, -0.155, 1.064), ( 0.008, -0.214, 1.046), ( 0.000, -0.238, 1.018), (-0.008, -0.234, 0.996), (-0.014, -0.226, 0.984)],
        [0.026, 0.040, 0.036, 0.024, 0.007],
        [0.015, 0.021, 0.020, 0.013, 0.005],
        curl_tip=0.003,
    )
    # Soft center-right arched bang lifting slightly ABOVE right eyebrow (Z=1.008 -> brow clearly visible!)
    add_clamped_lock(
        [(-0.024, -0.155, 1.064), (-0.044, -0.212, 1.048), (-0.066, -0.228, 1.028), (-0.078, -0.222, 1.014), (-0.084, -0.214, 1.006)],
        [0.024, 0.038, 0.036, 0.024, 0.007],
        [0.014, 0.019, 0.018, 0.012, 0.005],
    )
    # Mid-left soft fluffy clump arching cleanly ABOVE left eyebrow (Z=1.006 -> brow clearly visible!)
    add_clamped_lock(
        [( 0.042, -0.150, 1.062), ( 0.066, -0.206, 1.046), ( 0.088, -0.220, 1.026), ( 0.104, -0.212, 1.012), ( 0.112, -0.200, 1.004)],
        [0.026, 0.040, 0.038, 0.024, 0.007],
        [0.014, 0.019, 0.018, 0.012, 0.005],
    )
    # Cute shorter layered wisp tucked slightly forward near center-left parting (staggered 5mm proud -> 0 z-fighting!)
    add_clamped_lock(
        [( 0.028, -0.162, 1.058), ( 0.038, -0.220, 1.042), ( 0.046, -0.236, 1.022), ( 0.050, -0.230, 1.008)],
        [0.016, 0.025, 0.022, 0.006],
        [0.012, 0.016, 0.014, 0.005],
        curl_tip=0.004,
    )
    # Mid-right outer sweeping bang curving softly outside right brow
    add_clamped_lock(
        [(-0.072, -0.145, 1.058), (-0.102, -0.194, 1.040), (-0.132, -0.204, 1.014), (-0.148, -0.192, 0.992), (-0.154, -0.178, 0.978)],
        [0.026, 0.040, 0.038, 0.025, 0.007],
        [0.014, 0.019, 0.018, 0.012, 0.005],
    )
    # Outer left & right fuller temple locks framing the outer eye corners softly
    for sx in (-1.0, 1.0):
        add_clamped_lock(
            [(sx * 0.108, -0.132, 1.052), (sx * 0.152, -0.172, 1.028), (sx * 0.188, -0.168, 0.990),
             (sx * 0.202, -0.152, 0.952), (sx * 0.200, -0.136, 0.930)],
            [0.026, 0.042, 0.040, 0.026, 0.007],
            [0.015, 0.021, 0.019, 0.013, 0.005],
        )
        # Cute soft sideburns curving gently INWARD toward the chubby cheeks cleanly IN FRONT of the ears!
        add_clamped_lock(
            [(sx * 0.168, -0.088, 1.034), (sx * 0.218, -0.104, 0.990), (sx * 0.238, -0.100, 0.940),
             (sx * 0.234, -0.094, 0.896), (sx * 0.220, -0.090, 0.866)],
            [0.024, 0.036, 0.034, 0.022, 0.007],
            [0.014, 0.019, 0.017, 0.012, 0.005],
        )
        # Fluffy behind-ear tuft sitting cleanly BEHIND the ear (so cute ear peeks cleanly in Side view!)
        add_clamped_lock(
            [(sx * 0.182, 0.042, 1.020), (sx * 0.236, 0.068, 0.968), (sx * 0.242, 0.078, 0.910),
             (sx * 0.226, 0.076, 0.860), (sx * 0.204, 0.070, 0.834)],
            [0.026, 0.040, 0.038, 0.024, 0.007],
            [0.014, 0.019, 0.017, 0.012, 0.005],
        )

    # 3. Compact, Short, Closely Layered Back-of-Head Feather Locks (NO long dangling sausages, staggered radii -> 0 z-fighting!)
    for i in range(9):
        ang = math.radians(-74.0 + i * (148.0 / 8.0))
        sx_a = math.sin(ang)
        sy_a = math.cos(ang)
        z_end = 0.822 + 0.012 * ((i % 2) * 0.6 + abs(sx_a) * 0.5)
        r_stagger = 0.006 * (i % 2)  # 6mm radial stagger between alternating locks -> ZERO coplanar z-fighting!
        pts_back = [
            Vector((sx_a * (0.200 + r_stagger), sy_a * (0.190 + r_stagger) + 0.006, 0.990)),
            Vector((sx_a * (0.244 + r_stagger), sy_a * (0.226 + r_stagger) + 0.008, 0.935)),
            Vector((sx_a * (0.238 + r_stagger), sy_a * (0.218 + r_stagger) + 0.008, 0.882)),
            Vector((sx_a * (0.216 + r_stagger), sy_a * (0.196 + r_stagger) + 0.006, z_end + 0.018)),
            Vector((sx_a * (0.194 + r_stagger), sy_a * (0.176 + r_stagger) + 0.005, z_end)),
        ]
        add_clamped_lock(
            pts_back,
            [0.030, 0.042, 0.038, 0.025, 0.007],
            [0.013, 0.017, 0.014, 0.010, 0.004],
        )

    obj = finalize_bmesh_to_object(bm, "FarmerBoy_Hair", col, mats["hair"])
    return obj


def build_straw_hat(col, mats):
    """Build cozy snugly-fitted golden straw hat tilted slightly back (-7.5 deg) matching Ref Row 1:
      - Fuller rounded dome crown
      - Gently downturned curved brim hugging head naturally (NO flat floating saucer!)
      - Crisp red band with yellow/orange accent stripe + neat side ribbon detail on Left (+X)
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1. Solid thick Straw Hat (Watertight profile: inner dome -> under brim -> rounded lip -> gently downturned top brim -> fuller dome crown!)
    hat_profile = [
        # Inner cavity roof (ample clearance over clamped hair crown)
        (0.024,  0.162),
        (0.155,  0.145),
        (0.218,  0.068),
        (0.234, -0.014),
        # Underside of gently downturned curved brim
        (0.278, -0.028),
        (0.326, -0.052),
        (0.358, -0.072),
        # Soft rounded thick brim rim
        (0.366, -0.064),
        (0.360, -0.053),
        # Top side of gently downturned curved brim (graceful S-curve from crown!)
        (0.328, -0.036),
        (0.284, -0.012),
        (0.244,  0.008),
        # Fuller rounded dome crown going up
        (0.242,  0.056),
        (0.232,  0.106),
        (0.208,  0.154),
        (0.164,  0.192),
        (0.102,  0.214),
        (0.032,  0.222),
    ]
    add_lathe_profile(bm, hat_profile, segs=48, center=HAT_CENTER, mat_index=0,
                      uv_layer=uv_layer, close_caps=True, scale_xy=(1.01, 0.99), rot_mat=HAT_ROT)

    # 2. Crisp Red Hat Band with yellow/orange accent stripe wrapping snugly around crown base
    band_profile = [
        (0.226,  0.006),  # tucked cleanly inside crown base (0 z-fighting!)
        (0.251,  0.006),
        (0.252,  0.030),
        (0.248,  0.054),
        (0.224,  0.054),
    ]
    add_lathe_profile(bm, band_profile, segs=48, center=HAT_CENTER, mat_index=1,
                      uv_layer=uv_layer, close_caps=True, scale_xy=(1.01, 0.99), rot_mat=HAT_ROT)

    # 3. Neat Side Ribbon Knot / Folded Accent on Left Side (+X, matching Ref Row 1 Left Side view!)
    knot_world = HAT_CENTER + HAT_ROT @ Vector((0.252, -0.008, 0.030))
    add_uv_sphere(bm, knot_world, (0.016, 0.024, 0.022), segs=14, rings=10,
                  mat_index=1, uv_layer=uv_layer, rot_mat=HAT_ROT)
    for dy in (-0.034, 0.034):
        loop_w = HAT_CENTER + HAT_ROT @ Vector((0.250, -0.008 + dy, 0.030))
        add_uv_sphere(bm, loop_w, (0.014, 0.030, 0.024), segs=12, rings=8,
                      mat_index=1, uv_layer=uv_layer, rot_mat=HAT_ROT)

    obj = finalize_bmesh_to_object(bm, "FarmerBoy_StrawHat", col, [mats["straw_hat"], mats["hat_band"]])
    return obj


def build_shirt_and_arms(col, mats):
    """Build vibrant red collared short-sleeve shirt, thick white rolled cuffs, HIGH-TIED yellow neckerchief
    (completely above the denim bib & pig patch!), and smooth bare forearms (FarmerBoy_Body).
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Materials:
    # 0 = shirt (red)
    # 1 = shirt_cuff (cream white)
    # 2 = neckerchief (sunny yellow)
    # 3 = skin (forearms)

    # 1. Fuller Chubby Chibi Torso (Red Shirt) from waist (Z=0.410) to collar (Z=0.720)
    torso_prof = [
        (0.114, 0.410),
        (0.154, 0.458),
        (0.162, 0.535),
        (0.158, 0.610),
        (0.142, 0.672),
        (0.098, 0.708),
        (0.068, 0.720),
    ]
    add_lathe_profile(bm, torso_prof, segs=32, center=Vector((0, 0.005, 0)),
                      mat_index=0, uv_layer=uv_layer, close_caps=True, scale_xy=(1.04, 0.85))

    # 2. Neat Folded Red Shirt Collar around throat under the yellow neckerchief
    collar_prof = [
        (0.062, 0.692),
        (0.106, 0.694),
        (0.112, 0.714),
        (0.076, 0.734),
        (0.060, 0.726),
    ]
    add_lathe_profile(bm, collar_prof, segs=26, center=Vector((0, 0.002, 0)),
                      mat_index=0, uv_layer=uv_layer, close_caps=True, scale_xy=(1.04, 0.94))

    # 3. HIGH-TIED Sunny Yellow Neckerchief snugly around the throat collar ABOVE the denim bib!
    # Band sits high at Z=0.708..0.692; knot at Z=0.692; cute short tails end at Z=0.648 (> bib top 0.630)!
    band_pts = []
    n_b = 28
    for i in range(n_b):
        ang = 2.0 * math.pi * i / n_b
        x = math.sin(ang) * 0.102
        y = math.cos(ang) * 0.094
        z = 0.710 - 0.016 * max(0.0, -math.cos(ang))
        band_pts.append(Vector((x, y, z)))
    add_tube_along_curve(bm, band_pts, [0.020] * len(band_pts), segs=12,
                         mat_index=2, uv_layer=uv_layer, cap_start=False, cap_end=False, closed=True)

    # Compact cute front neckerchief knot resting high at throat collar
    add_uv_sphere(bm, Vector((0.0, -0.104, 0.692)), (0.024, 0.020, 0.020),
                  segs=14, rings=10, mat_index=2, uv_layer=uv_layer)

    # Two short cute flared yellow neckerchief tails resting cleanly on red collar ABOVE the denim bib!
    for sx in (-1.0, 1.0):
        tail_pts = [
            Vector((sx * 0.006, -0.104, 0.692)),
            Vector((sx * 0.028, -0.116, 0.676)),
            Vector((sx * 0.048, -0.120, 0.660)),
            Vector((sx * 0.058, -0.118, 0.648)),
        ]
        add_tube_along_curve(bm, tail_pts, [0.014, 0.021, 0.020, 0.007], segs=10,
                             mat_index=2, uv_layer=uv_layer, cap_start=True, cap_end=True,
                             elliptical=(0.52, 1.25))

    # 4. Puffier Short Red Sleeves + Crisp Thick White Rolled Cuffs + Smooth Forearms
    for sx in (-1.0, 1.0):
        p_sh = Vector((sx * 0.130, 0.004, 0.658))
        p_sl_mid = Vector((sx * 0.188, 0.008, 0.618))
        p_sl_end = Vector((sx * 0.228, 0.010, 0.578))
        p_cuff_end = Vector((sx * 0.244, 0.009, 0.562))

        # Puffier cute short red sleeve
        add_tube_along_curve(bm, [p_sh, p_sl_mid, p_sl_end], [0.064, 0.072, 0.062], segs=22,
                             mat_index=0, uv_layer=uv_layer, cap_start=True, cap_end=True)

        # Crisp prominent thick white rolled sleeve cuff (matching Ref Row 1!)
        cuff_pts = [
            p_sl_end.lerp(p_sl_mid, 0.20),
            p_sl_end,
            p_sl_end.lerp(p_cuff_end, 0.55),
            p_cuff_end,
        ]
        add_tube_along_curve(bm, cuff_pts, [0.060, 0.068, 0.068, 0.058], segs=22,
                             mat_index=1, uv_layer=uv_layer, cap_start=True, cap_end=True)

        # Smooth peach-skin forearm ending cleanly INSIDE the glove cuff
        wrist_w, u_out_w, _, _ = get_hand_frame(int(sx))
        arm_pts = [
            p_sl_mid,
            p_sl_end,
            p_sl_end.lerp(wrist_w, 0.55),
            wrist_w - u_out_w * 0.008,
        ]
        add_tube_along_curve(bm, arm_pts, [0.045, 0.043, 0.039, 0.029], segs=20,
                             mat_index=3, uv_layer=uv_layer, cap_start=True, cap_end=True)

    obj = finalize_bmesh_to_object(
        bm, "FarmerBoy_Body", col,
        [mats["shirt"], mats["shirt_cuff"], mats["neckerchief"], mats["skin"]],
    )
    return obj


def build_denim_overalls(col, mats):
    """Build blue denim overalls with fuller chubby chibi legs, THICK ROLLED DENIM ANKLE CUFFS,
    clean front chest bib, 2 shiny gold buttons, shoulder straps, and centered pink piggy emblem patch!
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Materials:
    # 0 = denim (indigo blue)
    # 1 = gold (buttons)
    # 2 = pig_patch (piggy face front)
    # 3 = pig_ear (pink piggy ears)
    # 4 = denim_cuff (deeper cuffed indigo accent for thick rolled ankle cuffs)

    # 1. Fuller Chubby Pelvis / Overall Waistband & Hips (Z = 0.315 to 0.502)
    hip_prof = [
        (0.122, 0.315),
        (0.164, 0.365),
        (0.174, 0.425),
        (0.171, 0.480),
        (0.161, 0.502),
    ]
    add_lathe_profile(bm, hip_prof, segs=34, center=Vector((0, 0.005, 0)),
                      mat_index=0, uv_layer=uv_layer, close_caps=True, scale_xy=(1.08, 0.89))

    # 2. Fuller Chubby Denim Pant Legs + THICK ROLLED DENIM ANKLE CUFFS right above chunky boots!
    # Single continuous watertight tube per leg (0 z-fighting, crisp folded cuff ridge & contrasting cuff material!)
    for sx in (-1.0, 1.0):
        leg_pts = [
            Vector((sx * 0.098, 0.005, 0.405)),  # 0: hip join
            Vector((sx * 0.100, 0.002, 0.315)),  # 1: mid thigh
            Vector((sx * 0.103, 0.000, 0.235)),  # 2: knee / calf
            Vector((sx * 0.104, 0.000, 0.194)),  # 3: tuck crease just above rolled cuff
            Vector((sx * 0.104, 0.000, 0.188)),  # 4: rolled cuff top shoulder
            Vector((sx * 0.104, 0.000, 0.170)),  # 5: rolled cuff plump belly
            Vector((sx * 0.104, 0.000, 0.154)),  # 6: rolled cuff lower roll
            Vector((sx * 0.104, 0.000, 0.148)),  # 7: cuff bottom tuck onto boot collar
        ]
        leg_rads = [0.092, 0.086, 0.079, 0.074, 0.088, 0.091, 0.086, 0.066]
        # Bands 0..2 = denim (0), bands 3..6 = rolled denim cuff (4)
        seg_mats = [0, 0, 0, 4, 4, 4, 4]
        add_tube_along_curve(bm, leg_pts, leg_rads, segs=24,
                             mat_index=0, uv_layer=uv_layer, cap_start=True, cap_end=True,
                             elliptical=(1.02, 0.96), seg_mat_indices=seg_mats)

    # 3. Front Denim Chest Bib (Z = 0.465..0.630 -> cleanly BELOW high-tied yellow neckerchief!)
    bib_u = [-0.096, -0.068, -0.034, 0.0, 0.034, 0.068, 0.096]
    bib_z = [0.465, 0.506, 0.548, 0.590, 0.630]
    outer_g, inner_g = [], []
    for zi, z in enumerate(bib_z):
        w_sc = 1.06 - 0.14 * (zi / (len(bib_z) - 1))
        y_shirt = -0.134 + 0.012 * ((z - 0.54) / 0.12) ** 2
        row_o, row_i = [], []
        for x0 in bib_u:
            x = x0 * w_sc
            curve = 0.022 * ((x / 0.096) ** 2)
            y_out = y_shirt - 0.016 + curve
            y_in = y_shirt + 0.030 + curve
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

    # 4. Shoulder Straps (over shoulders cleanly to rear overall waistband!)
    for sx in (-1.0, 1.0):
        strap_pts = [
            Vector((sx * 0.072, -0.128, 0.618)),  # front bib top corner
            Vector((sx * 0.078, -0.104, 0.688)),  # front upper shoulder
            Vector((sx * 0.080, -0.015, 0.720)),  # top of shoulder
            Vector((sx * 0.076,  0.092, 0.685)),  # upper back
            Vector((sx * 0.070,  0.134, 0.585)),  # mid back
            Vector((sx * 0.068,  0.138, 0.468)),  # rear overall waistband
        ]
        add_tube_along_curve(bm, strap_pts, [0.022, 0.022, 0.023, 0.023, 0.023, 0.024], segs=12,
                             mat_index=0, uv_layer=uv_layer, cap_start=True, cap_end=True,
                             elliptical=(0.45, 1.15))

    # 5. Two Crisp Shiny Gold Buttons riveted onto front bib strap corners (100% unobstructed!)
    for sx in (-1.0, 1.0):
        btn_pos = Vector((sx * 0.072, -0.141, 0.617))
        add_uv_sphere(bm, btn_pos, (0.0155, 0.0105, 0.0155), segs=16, rings=10,
                      mat_index=1, uv_layer=uv_layer)

    # 6. Cute Pink Piggy-Face Emblem Patch centered cleanly on front denim bib pocket!
    pig_c = Vector((0.0, -0.151, 0.546))
    pig_faces = add_uv_sphere(bm, pig_c, (0.056, 0.014, 0.050), segs=24, rings=14,
                              mat_index=2, uv_layer=uv_layer)
    for f in pig_faces:
        if (f.calc_center_median() - pig_c).y < 0.002:
            for lp in f.loops:
                p = lp.vert.co - pig_c
                u = 0.5 + (p.x / 0.112)
                v = 0.5 + (p.z / 0.100)
                lp[uv_layer].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, v)))

    # Two adorable rounded pink piggy ears perched on top-left & top-right of patch!
    for sx in (-1.0, 1.0):
        ear_rot = Euler((0.0, sx * math.radians(28.0), 0.0), "XYZ").to_matrix()
        add_uv_sphere(bm, Vector((sx * 0.043, -0.150, 0.586)), (0.017, 0.011, 0.020),
                      segs=12, rings=8, mat_index=3, uv_layer=uv_layer, rot_mat=ear_rot)

    obj = finalize_bmesh_to_object(
        bm, "FarmerBoy_Overalls", col,
        [mats["denim"], mats["gold"], mats["pig_patch"], mats["pig_ear"], mats["denim_cuff"]],
    )
    return obj


def build_gloves_and_5finger_hands(col, mats):
    """Build BOTH Left & Right brown leather gloves with 5 DISTINCT, PLUMP, COUNTABLE 3D FINGERS EACH!"""
    bm = bmesh.new()
    build_unified_5finger_hand(bm, side=+1, mat_idx=0)
    build_unified_5finger_hand(bm, side=-1, mat_idx=0)

    obj = finalize_bmesh_to_object(bm, "FarmerBoy_GlovesHands", col, mats["leather"])
    apply_subsurf_to_mesh(obj, levels=2)

    # Add silky-smooth rounded rolled leather wrist cuffs (keeping their clean continuous cylindrical UVs!)
    bm2 = bmesh.new()
    bm2.from_mesh(obj.data)
    uv_layer = bm2.loops.layers.uv.verify()
    palm_faces = set(bm2.faces[:])

    # Apply continuous box UVs ONLY to the subdivided palm+5-fingers faces (NOT the cylindrical wrist cuffs!)
    bmesh.ops.recalc_face_normals(bm2, faces=list(palm_faces))
    for f in palm_faces:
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

    for side in (+1, -1):
        wrist, u_out, _, _ = get_hand_frame(side)
        cuff_offsets = [-0.030, -0.026, -0.021, -0.015, -0.009, -0.003, 0.003, 0.008]
        cuff_rads    = [ 0.039,  0.045,  0.048,  0.049,  0.049,  0.047, 0.043, 0.037]
        cuff_pts = [wrist + u_out * off for off in cuff_offsets]
        add_tube_along_curve(bm2, cuff_pts, cuff_rads, segs=32, mat_index=0, uv_layer=uv_layer,
                             cap_start=True, cap_end=True, elliptical=(0.90, 1.06))

    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces[:])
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
            (0.064, 0.000),
            (0.072, 0.006),
            (0.074, 0.022),
            (0.070, 0.032),
        ]
        add_lathe_profile(bm, sole_prof, segs=24, center=Vector((bx, -0.024, 0.0)),
                          mat_index=1, uv_layer=uv_layer, close_caps=True, scale_xy=(0.95, 1.48))

        # 2. Plump Rounded Boot Toe & Vamp
        add_uv_sphere(bm, Vector((bx, -0.042, 0.058)), (0.068, 0.088, 0.045),
                      segs=22, rings=14, mat_index=0, uv_layer=uv_layer)

        # 3. Boot Heel & Ankle Shaft tucking cleanly beneath rolled denim cuff (cuff starts at Z=0.148!)
        shaft_prof = [
            (0.064, 0.026),
            (0.065, 0.072),
            (0.062, 0.114),
            (0.070, 0.128),  # chunky leather boot collar cleanly below rolled denim cuff (Z=0.148!)
            (0.071, 0.142),
            (0.058, 0.150),
            (0.055, 0.195),  # tucked cleanly inside denim pant leg
        ]
        add_lathe_profile(bm, shaft_prof, segs=22, center=Vector((bx, 0.002, 0.0)),
                          mat_index=0, uv_layer=uv_layer, close_caps=True, scale_xy=(0.98, 1.04))

        # 4. Crisp Criss-Crossed Tan/Cream Shoelaces anchored solidly into Boot Front (-Y)
        for zi, z_lace in enumerate([0.090, 0.110, 0.130]):
            y_front = -0.064 - (2 - zi) * 0.005
            l_pts = [
                Vector((bx - 0.029, y_front + 0.022, z_lace - 0.005)),
                Vector((bx,          y_front - 0.004, z_lace + 0.002)),
                Vector((bx + 0.029, y_front + 0.022, z_lace - 0.005)),
            ]
            add_tube_along_curve(bm, l_pts, [0.0055, 0.0062, 0.0055], segs=8,
                                 mat_index=2, uv_layer=uv_layer, cap_start=True, cap_end=True)

    obj = finalize_bmesh_to_object(
        bm, "FarmerBoy_Boots", col,
        [mats["leather"], mats["boot_sole"], mats["boot_lace"]],
    )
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
    add_bone("Hat",   HAT_CENTER,        HAT_CENTER + HAT_ROT @ Vector((0.0, 0.0, 0.220)), parent="Head", connect=False, deform=True, roll_axis=Vector((0, -1, 0)))

    # Left Side (+X) Limbs & 5 Fingers
    add_bone("Thigh.L", (0.100, 0.004, 0.405), (0.103, -0.006, 0.235), parent="Hips",    connect=False, deform=True, roll_axis=Vector((0, -1, 0)))
    add_bone("Shin.L",  (0.103, -0.006, 0.235), (0.105, 0.004, 0.075), parent="Thigh.L", connect=True,  deform=True, roll_axis=Vector((0, -1, 0)))
    add_bone("Foot.L",  (0.105, 0.004, 0.075), (0.105, -0.095, 0.025), parent="Shin.L",  connect=True,  deform=True, roll_axis=Vector((0, 0, 1)))

    wrist_L, u_out_L, u_thumb_L, u_back_L = get_hand_frame(+1)
    add_bone("Shoulder.L", (0.045, 0.004, 0.662), (0.148, 0.005, 0.652), parent="Chest",      connect=False, deform=True, roll_axis=Vector((0, 0, 1)))
    add_bone("UpperArm.L", (0.148, 0.005, 0.652), (0.226, 0.010, 0.578), parent="Shoulder.L", connect=True,  deform=True, roll_axis=u_back_L)
    add_bone("Forearm.L",  (0.226, 0.010, 0.578), wrist_L,               parent="UpperArm.L", connect=True,  deform=True, roll_axis=u_back_L)
    add_bone("Hand.L",     wrist_L,               wrist_L + u_out_L * 0.066, parent="Forearm.L", connect=True, deform=True, roll_axis=u_back_L)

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
        zl = bl.z_axis
        br.align_roll(Vector((-zl.x, zl.y, zl.z)))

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

    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "QUATERNION"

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
        items = [(k, v) for k, v in wdict.items() if v > 0.005]
        if not items:
            items = [("Hips", 1.0)]
        items.sort(key=lambda x: -x[1])
        items = items[:4]
        s = sum(v for _, v in items)
        for k, v in items:
            get_vg(k).add([vi], v / s, "REPLACE")

    obj.parent = arm_obj
    obj.matrix_parent_inverse = arm_obj.matrix_world.inverted()
    mod = obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj
    mod.use_vertex_groups = True


def skin_all_meshes(arm_obj, meshes):
    bones = arm_obj.data.bones
    bseg = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in bones}

    # 1. Head & Face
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

    # 4. Straw Hat & Hat Band: 100% rigid Hat bone
    _apply_weights_dict(meshes["hat"], arm_obj, [{"Hat": 1.0}] * len(meshes["hat"].data.vertices))

    # 5. Red Shirt, High Neckerchief, Sleeves & Forearms
    body_obj = meshes["body"]
    w_body = []
    for v in body_obj.data.vertices:
        p = v.co
        ax = abs(p.x)
        side = ".L" if p.x >= 0.0 else ".R"
        if ax < 0.135 and p.z > 0.675:
            t_neck = _smoothstep_scalar(0.685, 0.735, p.z) * (1.0 - _smoothstep_scalar(0.085, 0.135, ax))
            w_body.append({"Neck": t_neck * 0.60, "Chest": 1.0 - t_neck * 0.60})
            continue
        if ax > 0.138 and p.z < 0.705:
            w = {}
            t_sh = _smoothstep_scalar(0.138, 0.175, ax)
            if t_sh < 1.0:
                w["Chest"] = (1.0 - t_sh) * 0.55
                w[f"Shoulder{side}"] = (1.0 - t_sh) * 0.45
            elbow_t = _smoothstep_scalar(0.205, 0.250, ax)
            w[f"UpperArm{side}"] = t_sh * (1.0 - elbow_t)
            w[f"Forearm{side}"] = t_sh * elbow_t
            w_body.append(w)
            continue
        if p.z < 0.490:
            t = _smoothstep_scalar(0.435, 0.490, p.z)
            w_body.append({"Hips": 1.0 - t, "Spine": t})
        elif p.z < 0.605:
            t = _smoothstep_scalar(0.540, 0.605, p.z)
            w_body.append({"Spine": 1.0 - t, "Chest": t})
        else:
            w_body.append({"Chest": 1.0})
    _apply_weights_dict(body_obj, arm_obj, w_body)

    # 6. Denim Overalls, Rolled Ankle Cuffs, Straps, Gold Buttons & Pink Piggy Patch
    ov_obj = meshes["overalls"]
    w_ov = []
    for v in ov_obj.data.vertices:
        p = v.co
        side = ".L" if p.x >= 0.0 else ".R"
        if p.z >= 0.520:
            t = _smoothstep_scalar(0.520, 0.590, p.z)
            w_ov.append({"Spine": 1.0 - t, "Chest": t})
        elif p.z >= 0.435:
            t = _smoothstep_scalar(0.435, 0.520, p.z)
            w_ov.append({"Hips": 1.0 - t, "Spine": t})
        elif p.z >= 0.350:
            t_leg = _smoothstep_scalar(0.425, 0.350, p.z)
            w_ov.append({"Hips": 1.0 - t_leg, f"Thigh{side}": t_leg})
        else:
            t_knee = _smoothstep_scalar(0.265, 0.205, p.z)
            w_ov.append({f"Thigh{side}": 1.0 - t_knee, f"Shin{side}": t_knee})
    _apply_weights_dict(ov_obj, arm_obj, w_ov)

    # 7. Boots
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

        if lx < 0.014:
            t_h = _smoothstep_scalar(-0.018, 0.014, lx)
            w_hand.append({f"Forearm{sfx}": 1.0 - t_h, f"Hand{sfx}": t_h})
            continue

        best_f = None
        best_d = 1e9
        for fname in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
            a1, b1 = bseg[f"{fname}_01{sfx}"]
            a2, b2 = bseg[f"{fname}_02{sfx}"]
            d1, _ = _seg_dist_and_t(p, a1, b1)
            d2, _ = _seg_dist_and_t(p, a2, b2)
            d_min = min(d1, d2)
            if d_min < best_d:
                best_d = d_min
                best_f = fname

        in_thumb = (best_f == "Thumb" and ly > 0.041 and lx > 0.015)
        in_four = (best_f != "Thumb" and lx > 0.055)

        if in_thumb or in_four:
            a1, b1 = bseg[f"{best_f}_01{sfx}"]
            a2, b2 = bseg[f"{best_f}_02{sfx}"]
            f_axis = (b2 - a1)
            f_len = max(f_axis.length, 1e-6)
            s_along = (p - a1).dot(f_axis) / (f_len * f_len)
            if s_along < 0.18:
                t_kn = _smoothstep_scalar(-0.06, 0.18, s_along)
                w_hand.append({f"Hand{sfx}": 1.0 - t_kn, f"{best_f}_01{sfx}": t_kn})
            elif s_along < 0.68:
                t_pip = _smoothstep_scalar(0.36, 0.66, s_along)
                w_hand.append({f"{best_f}_01{sfx}": 1.0 - t_pip, f"{best_f}_02{sfx}": t_pip})
            else:
                w_hand.append({f"{best_f}_02{sfx}": 1.0})
        else:
            w_hand.append({f"Hand{sfx}": 1.0})

    _apply_weights_dict(hand_obj, arm_obj, w_hand)


# ---------------------------------------------------------------------------
# Blender 5.3 Slotted Actions & NLA Tracks (Idle 60f, Wave 48f, HappyBounce 36f)
# ---------------------------------------------------------------------------

def _euler_q(rx_deg=0.0, ry_deg=0.0, rz_deg=0.0) -> Quaternion:
    return Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_quaternion()


def _create_loop_action(arm_obj, clip_name: str, n_frames: int, pose_fn):
    """Create a seamless looping Blender 5.3 Slotted Action using channelbags (NO bone scale!)."""
    act = bpy.data.actions.new(name=clip_name)
    act.use_fake_user = True
    slot = act.slots.new(id_type="OBJECT", name=arm_obj.name)

    arm_obj.animation_data_create()
    arm_obj.animation_data.action = act
    arm_obj.animation_data.action_slot = slot
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)

    prev_quats = {}
    curve_cache = {}

    def get_fc(bname, prop, idx):
        key = (bname, prop, idx)
        if key not in curve_cache:
            dp = f'pose.bones["{bname}"].{prop}'
            curve_cache[key] = cb.fcurves.ensure(dp, index=idx, group_name=bname)
        return curve_cache[key]

    for f in range(1, n_frames + 1):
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

    track = arm_obj.animation_data.nla_tracks.new()
    track.name = f"NLA_{clip_name}"
    strip = track.strips.new(clip_name, 1, act)
    strip.action_slot = slot
    track.mute = True
    return act, slot


def create_animations(arm_obj):
    TAU = 2.0 * math.pi

    # 1. Idle (60 frames, 30 FPS)
    def idle_pose(t):
        s1 = math.sin(TAU * t)
        c1 = math.cos(TAU * t)
        s2 = math.sin(TAU * t - 0.55)
        p = {}
        p["Hips"] = (Vector((0.0, 0.0, 0.004 * s1)), _euler_q(0.0, 0.0, 1.2 * s1))
        p["Spine"] = (None, _euler_q(2.2 * s1, 0.0, -0.8 * s1))
        p["Chest"] = (None, _euler_q(2.5 * s1, 0.0, 0.0))
        p["Neck"] = (None, _euler_q(-1.5 * s2, 0.0, 1.5 * s1))
        p["Head"] = (None, _euler_q(-2.8 * s2, 1.8 * c1, 2.2 * s1))
        p["Hat"] = (None, _euler_q(-1.5 * math.sin(TAU * t - 1.0), 0.9 * c1, 0.0))

        p["Thigh.L"] = (None, _euler_q(-1.8 * s1, 0.0, 0.0))
        p["Shin.L"]  = (None, _euler_q(3.6 * s1, 0.0, 0.0))
        p["Foot.L"]  = (None, _euler_q(-1.8 * s1, 0.0, 0.0))
        p["Thigh.R"] = (None, _euler_q(-1.8 * s1, 0.0, 0.0))
        p["Shin.R"]  = (None, _euler_q(3.6 * s1, 0.0, 0.0))
        p["Foot.R"]  = (None, _euler_q(-1.8 * s1, 0.0, 0.0))

        p["Shoulder.L"] = (None, _euler_q(0.0, 0.0, 1.5 * s1))
        p["UpperArm.L"] = (None, _euler_q(3.0 * s1, 0.0, -4.0 * s2))
        p["Forearm.L"]  = (None, _euler_q(4.0 + 3.0 * s2, 0.0, 0.0))
        p["Hand.L"]     = (None, _euler_q(2.5 * s2, 0.0, 2.0 * c1))

        p["Shoulder.R"] = (None, _euler_q(0.0, 0.0, -1.5 * s1))
        p["UpperArm.R"] = (None, _euler_q(3.0 * s1, 0.0, 4.0 * s2))
        p["Forearm.R"]  = (None, _euler_q(4.0 + 3.0 * s2, 0.0, 0.0))
        p["Hand.R"]     = (None, _euler_q(2.5 * s2, 0.0, -2.0 * c1))

        for side in (".L", ".R"):
            for i, fname in enumerate(("Thumb", "Index", "Middle", "Ring", "Pinky")):
                curl = 6.0 + 5.5 * math.sin(TAU * t - i * 0.25)
                p[f"{fname}_01{side}"] = (None, _euler_q(-curl, 0.0, 0.0))
                p[f"{fname}_02{side}"] = (None, _euler_q(-curl * 1.15, 0.0, 0.0))
        return p

    # 2. Wave (48 frames, 30 FPS)
    def wave_pose(t):
        s1 = math.sin(TAU * t)
        c1 = math.cos(TAU * t)
        s2 = math.sin(TAU * 2.0 * t)
        c2 = math.cos(TAU * 2.0 * t)
        s2_lag = math.sin(TAU * 2.0 * t - 0.5)
        p = {}

        p["Hips"]  = (Vector((0.0, 0.0, 0.008 * s2)), _euler_q(0.0, 0.0, 3.0 * s1))
        p["Spine"] = (None, _euler_q(3.0 * s2, -4.5 - 2.5 * s1, 4.0 * s1))
        p["Chest"] = (None, _euler_q(2.0 * s2, -4.0 - 2.0 * s1, 3.0 * s1))
        p["Neck"]  = (None, _euler_q(-2.0 * s2, 4.0, 0.0))
        p["Head"]  = (None, _euler_q(-4.0 + 3.5 * s2, 10.0 + 4.5 * s1, -6.0 * s1))
        p["Hat"]   = (None, _euler_q(2.0 * s2_lag, 2.5 * c1, 0.0))

        p["Thigh.L"] = (None, _euler_q(-3.0 * s2, 0.0, 0.0))
        p["Shin.L"]  = (None, _euler_q(6.0 * s2, 0.0, 0.0))
        p["Foot.L"]  = (None, _euler_q(-3.0 * s2, 0.0, 0.0))
        p["Thigh.R"] = (None, _euler_q(-3.0 * s2, 0.0, 0.0))
        p["Shin.R"]  = (None, _euler_q(6.0 * s2, 0.0, 0.0))
        p["Foot.R"]  = (None, _euler_q(-3.0 * s2, 0.0, 0.0))

        p["Shoulder.R"] = (None, _euler_q(0.0, 0.0, 12.0 + 3.0 * s2))
        p["UpperArm.R"] = (None, _euler_q(-8.0, 4.0, 96.0 + 8.0 * s2))
        p["Forearm.R"]  = (None, _euler_q(-6.0, 0.0, 22.0 + 24.0 * s2))
        p["Hand.R"]     = (None, _euler_q(4.0 * c2, 0.0, 18.0 * s2_lag))

        spread_angles = {"Thumb": 10.0, "Index": 8.0, "Middle": 2.0, "Ring": -5.0, "Pinky": -11.0}
        for i, fname in enumerate(("Thumb", "Index", "Middle", "Ring", "Pinky")):
            flutter = 5.0 + 7.5 * math.sin(TAU * 2.0 * t - i * 0.35)
            sp = spread_angles[fname] * (0.7 + 0.3 * c2)
            p[f"{fname}_01.R"] = (None, _euler_q(-flutter, 0.0, sp))
            p[f"{fname}_02.R"] = (None, _euler_q(-flutter * 1.1, 0.0, 0.0))

        p["Shoulder.L"] = (None, _euler_q(0.0, 0.0, -3.0 * s1))
        p["UpperArm.L"] = (None, _euler_q(6.0 * s1, 0.0, 12.0 + 5.0 * s2))
        p["Forearm.L"]  = (None, _euler_q(-12.0 + 4.0 * s2, 0.0, -8.0))
        p["Hand.L"]     = (None, _euler_q(4.0 * s2, 0.0, 5.0 * s1))
        for i, fname in enumerate(("Thumb", "Index", "Middle", "Ring", "Pinky")):
            curl = 10.0 + 4.0 * s2
            p[f"{fname}_01.L"] = (None, _euler_q(-curl, 0.0, 0.0))
            p[f"{fname}_02.L"] = (None, _euler_q(-curl * 1.1, 0.0, 0.0))

        return p

    # 3. HappyBounce (36 frames, 30 FPS)
    def bounce_pose(t):
        c1 = math.cos(TAU * t)
        up = 0.5 * (1.0 - c1)
        s1 = math.sin(TAU * t)
        up_lag = 0.5 * (1.0 - math.cos(TAU * t - 0.45))

        hips_z = -0.032 * (1.0 - up) + 0.110 * (up ** 1.35)
        crouch = max(0.0, 1.0 - 2.0 * up)

        p = {}
        p["Hips"]  = (Vector((0.0, 0.0, hips_z)), _euler_q(6.0 * (1.0 - up) - 5.0 * up, 0.0, 0.0))
        p["Spine"] = (None, _euler_q(7.0 * (1.0 - up) - 6.0 * up, 0.0, 0.0))
        p["Chest"] = (None, _euler_q(6.0 * (1.0 - up) - 5.0 * up, 0.0, 0.0))
        p["Neck"]  = (None, _euler_q(-5.0 * (1.0 - up) + 4.0 * up, 0.0, 0.0))
        p["Head"]  = (None, _euler_q(-8.0 * (1.0 - up_lag) + 7.0 * up_lag, 4.0 * s1, 0.0))
        p["Hat"]   = (None, _euler_q(4.5 * s1, -2.0 * s1, 0.0))

        knee_bend = 34.0 * crouch + 14.0 * (up ** 2)
        thigh_ang = -20.0 * crouch - 8.0 * (up ** 2)
        foot_ang = -14.0 * crouch + 18.0 * (up ** 1.5)
        for side in (".L", ".R"):
            p[f"Thigh{side}"] = (None, _euler_q(thigh_ang, 0.0, 0.0))
            p[f"Shin{side}"]  = (None, _euler_q(knee_bend, 0.0, 0.0))
            p[f"Foot{side}"]  = (None, _euler_q(foot_ang, 0.0, 0.0))

        arm_lift = -14.0 + 62.0 * up
        for side, sgn in ((".L", -1.0), (".R", +1.0)):
            p[f"Shoulder{side}"] = (None, _euler_q(0.0, 0.0, sgn * (-4.0 + 14.0 * up)))
            p[f"UpperArm{side}"] = (None, _euler_q(-12.0 * up, 0.0, sgn * arm_lift))
            p[f"Forearm{side}"]  = (None, _euler_q(-10.0 * up_lag, 0.0, sgn * (8.0 + 18.0 * up_lag)))
            p[f"Hand{side}"]     = (None, _euler_q(-8.0 * up_lag, 0.0, sgn * (10.0 * s1)))

            for i, fname in enumerate(("Thumb", "Index", "Middle", "Ring", "Pinky")):
                curl = 18.0 * (1.0 - up) + 2.0 * up
                sp = (i - 2) * 3.5 * up * (-sgn)
                p[f"{fname}_01{side}"] = (None, _euler_q(-curl, 0.0, sp))
                p[f"{fname}_02{side}"] = (None, _euler_q(-curl * 1.1, 0.0, 0.0))
        return p

    act_idle, slot_idle = _create_loop_action(arm_obj, "Idle", 60, idle_pose)
    act_wave, _ = _create_loop_action(arm_obj, "Wave", 48, wave_pose)
    act_bounce, _ = _create_loop_action(arm_obj, "HappyBounce", 36, bounce_pose)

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
    print("[build_farmer_boy] Step 1: Generating painted v2 PBR textures...")
    generate_textures.generate_all_textures(TEX_DIR)

    print("[build_farmer_boy] Step 2: Building scene & PBR materials...")
    clear_scene()
    col = ensure_collection("FarmerBoy")
    mats = create_materials()

    print("[build_farmer_boy] Step 3: Building FarmerBoy v2 chibi geometry (including 5-finger hands)...")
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

    all_min_z = min(min((o.matrix_world @ v.co).z for v in o.data.vertices) for o in meshes.values())
    all_max_z = max(max((o.matrix_world @ v.co).z for v in o.data.vertices) for o in meshes.values())
    print(f"[build_farmer_boy] Bounds before rig: min_z={all_min_z:.5f}, max_z={all_max_z:.5f}, height={all_max_z - all_min_z:.4f} m")

    print("[build_farmer_boy] Step 4: Building 41-bone armature & applying clean analytic weights...")
    arm_obj = build_armature(col)
    skin_all_meshes(arm_obj, meshes)

    print("[build_farmer_boy] Step 5: Creating 3 seamless looping Blender 5.3 Slotted Actions + NLA...")
    actions = create_animations(arm_obj)

    bpy.ops.file.pack_all()

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"[build_farmer_boy] Saved: {BLEND_PATH}")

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
        export_apply=False,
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
