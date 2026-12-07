"""
Master v2 High-Craft 3D Sculpt for HappyPigFarm_Shopkeeper in Blender 5.3.
Art-directed directly against the 4-view reference sheet (`media_1796580245152_b3dc7c70.png`):
- Dimensional Voxel-fused Head + Seamlessly Attached Ears + Chubby Cheeks + Upturned Chibi Nose +
  Recessed 3D Smile Cavity + Soulful Amber-Brown Eyes + Thick Sculpted Upper Eyelashes + Blink/Smile_Wide
- Lower, softer 35°-tilted Cream Beret dome from crown to nape (ZERO hair poke-through), blush inner
  pleated lining, 4-tier layered spiral roses with green leaves & stitched rim
- Layered sweeping heart-parted pink bangs + face-framing cheek locks revealing attached ears +
  TRUE INTERLOCKING WOVEN PLAIT-LOBE BRAIDS (thick pillowy alternating lobes tapering root -> waist bow)
- Downward-sloping gathered puff sleeves (NOT smooth balls!) with radial cloth folds & scalloped cuffs,
  flat scalloped Peter-Pan collar, red bow + gold brooch, exact white placket + lower pink bib + buckles,
  delicate thin scalloped lace apron, deeply pleated subtle-plaid skirt, tailored leather pouches,
  criss-cross back straps, voluminous pinched back waist bow, velvety 5-finger chibi hands, fur boots.
- Harmonized AO-crevice stylized PBR materials & luminous warm cream studio backdrop.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

TEX_DIR = r"D:\ModelPigHappyPigFarm\HappyPigFarm_Shopkeeper\textures"


def get_or_create_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def clear_character_objects():
    col = bpy.data.collections.get("01_Shopkeeper_Character")
    if col:
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)


def load_tex(filename):
    path = os.path.join(TEX_DIR, filename)
    for img in bpy.data.images:
        if os.path.normcase(img.filepath) == os.path.normcase(path):
            img.reload()
            return img
    img = bpy.data.images.load(path)
    img.pack()
    return img


def make_stylized_mat(name, base_color=None, tex_file=None, roughness=0.62,
                      metallic=0.0, coat=0.0, sss=0.0,
                      ao_tint=None, ao_strength=0.0, ao_dist=0.075,
                      rim_color=None, rim_strength=0.06):
    """Stylized anime-figure PBR shader with warm AO crevice depth + soft Fresnel warmth."""
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (660, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.28 if metallic < 0.5 else 0.72
    if sss > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.012

    if tex_file:
        tex = nodes.new("ShaderNodeTexImage")
        tex.location = (-520, 120)
        tex.image = load_tex(tex_file)
        tex.extension = 'REPEAT'
        color_socket = tex.outputs["Color"]
    else:
        rgb = nodes.new("ShaderNodeRGB")
        rgb.location = (-520, 120)
        rgb.outputs[0].default_value = (*base_color, 1.0)
        color_socket = rgb.outputs[0]

    # Harmonized warm Ambient Occlusion crevice shading (brings out braids, sleeve gathers, skirt pleats!)
    if ao_tint and ao_strength > 0.0:
        ao = nodes.new("ShaderNodeAmbientOcclusion")
        ao.location = (-520, -140)
        ao.samples = 16
        ao.inputs["Distance"].default_value = ao_dist
        links.new(color_socket, ao.inputs["Color"])

        # Invert AO (1 in crevice, 0 on open surface) * ao_strength -> blend toward ao_tint
        ramp_ao = nodes.new("ShaderNodeValToRGB")
        ramp_ao.location = (-280, -140)
        ramp_ao.color_ramp.elements[0].position = 0.22
        ramp_ao.color_ramp.elements[0].color = (ao_strength, ao_strength, ao_strength, 1.0)
        ramp_ao.color_ramp.elements[1].position = 0.96
        ramp_ao.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        links.new(ao.outputs["AO"], ramp_ao.inputs["Fac"])

        mix_ao = nodes.new("ShaderNodeMix")
        mix_ao.data_type = 'RGBA'
        mix_ao.blend_type = 'MULTIPLY'
        mix_ao.location = (-40, 100)
        links.new(ramp_ao.outputs["Color"], mix_ao.inputs["Factor"])
        links.new(color_socket, mix_ao.inputs["A"])
        mix_ao.inputs["B"].default_value = (*ao_tint, 1.0)
        color_socket = mix_ao.outputs["Result"]

    # Subtle stylized Fresnel rim warmth
    if rim_color and rim_strength > 0.0:
        lw = nodes.new("ShaderNodeLayerWeight")
        lw.location = (-280, -340)
        lw.inputs["Blend"].default_value = 0.22
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.location = (-80, -340)
        ramp.color_ramp.elements[0].position = 0.52
        ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
        ramp.color_ramp.elements[1].position = 0.94
        ramp.color_ramp.elements[1].color = (rim_strength, rim_strength, rim_strength, 1)
        links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

        mix = nodes.new("ShaderNodeMix")
        mix.data_type = 'RGBA'
        mix.blend_type = 'SCREEN'
        mix.location = (130, 80)
        links.new(ramp.outputs["Color"], mix.inputs["Factor"])
        links.new(color_socket, mix.inputs["A"])
        mix.inputs["B"].default_value = (*rim_color, 1.0)
        links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        links.new(color_socket, bsdf.inputs["Base Color"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_materials():
    mats = {}
    mats["skin_face"] = make_stylized_mat(
        "M_Skin_Face", tex_file="T_Shopkeeper_Face.png", roughness=0.52, sss=0.10,
        ao_tint=(0.94, 0.66, 0.58), ao_strength=0.22, ao_dist=0.05,
        rim_color=(1.0, 0.86, 0.78), rim_strength=0.06
    )
    mats["skin_body"] = make_stylized_mat(
        "M_Skin_Body", base_color=(0.985, 0.815, 0.720), roughness=0.52, sss=0.10,
        ao_tint=(0.92, 0.62, 0.54), ao_strength=0.26, ao_dist=0.06,
        rim_color=(1.0, 0.85, 0.78), rim_strength=0.05
    )
    mats["eye"] = make_stylized_mat("M_Eye_Amber", tex_file="T_Shopkeeper_Eye.png", roughness=0.05, coat=0.80, rim_strength=0.0)
    mats["dark_lash"] = make_stylized_mat("M_Dark_Lash", base_color=(0.11, 0.04, 0.025), roughness=0.42, rim_strength=0.0)
    mats["brow"] = make_stylized_mat("M_Brow", base_color=(0.28, 0.11, 0.06), roughness=0.50, rim_strength=0.0)
    mats["mouth_in"] = make_stylized_mat(
        "M_Mouth_Inside", base_color=(0.54, 0.11, 0.16), roughness=0.52, coat=0.06,
        ao_tint=(0.18, 0.03, 0.05), ao_strength=0.55, ao_dist=0.04, rim_strength=0.0
    )
    mats["tongue"] = make_stylized_mat(
        "M_Tongue", base_color=(0.98, 0.48, 0.50), roughness=0.48, coat=0.06, sss=0.14,
        ao_tint=(0.74, 0.20, 0.26), ao_strength=0.35, ao_dist=0.035, rim_strength=0.0
    )
    mats["teeth"] = make_stylized_mat("M_Teeth", base_color=(0.995, 0.990, 0.980), roughness=0.25, rim_strength=0.0)

    mats["hair"] = make_stylized_mat(
        "M_Hair_Pink", tex_file="T_Shopkeeper_Hair.png", roughness=0.30, coat=0.28,
        ao_tint=(0.68, 0.15, 0.36), ao_strength=0.46, ao_dist=0.065,
        rim_color=(1.0, 0.72, 0.86), rim_strength=0.10
    )
    mats["bow_pink"] = make_stylized_mat(
        "M_Bow_Pink", base_color=(0.93, 0.28, 0.50), roughness=0.52,
        ao_tint=(0.62, 0.12, 0.32), ao_strength=0.42, ao_dist=0.055,
        rim_color=(1.0, 0.68, 0.80), rim_strength=0.06
    )
    mats["beret_dome"] = make_stylized_mat(
        "M_Beret_Dome", tex_file="T_Shopkeeper_BeretDome.png", roughness=0.76,
        ao_tint=(0.86, 0.74, 0.68), ao_strength=0.34, ao_dist=0.08,
        rim_color=(1.0, 0.96, 0.92), rim_strength=0.04
    )
    mats["beret_front"] = make_stylized_mat(
        "M_Beret_Front", tex_file="T_Shopkeeper_Beret.png", roughness=0.74,
        ao_tint=(0.88, 0.76, 0.70), ao_strength=0.26, ao_dist=0.07,
        rim_color=(1.0, 0.96, 0.92), rim_strength=0.03
    )
    mats["beret_ruffle"] = make_stylized_mat(
        "M_Beret_Ruffle", base_color=(0.96, 0.66, 0.76), roughness=0.66,
        ao_tint=(0.76, 0.36, 0.50), ao_strength=0.38, ao_dist=0.06,
        rim_color=(1.0, 0.84, 0.90), rim_strength=0.05
    )
    mats["rose_pink"] = make_stylized_mat(
        "M_Rose_Pink", base_color=(0.95, 0.34, 0.50), roughness=0.52,
        ao_tint=(0.64, 0.14, 0.28), ao_strength=0.48, ao_dist=0.04,
        rim_color=(1.0, 0.72, 0.80), rim_strength=0.08
    )
    mats["leaf_green"] = make_stylized_mat(
        "M_Leaf_Green", base_color=(0.44, 0.62, 0.26), roughness=0.58,
        ao_tint=(0.24, 0.40, 0.12), ao_strength=0.36, ao_dist=0.04,
        rim_color=(0.72, 0.86, 0.48), rim_strength=0.05
    )
    mats["white_cloth"] = make_stylized_mat(
        "M_Blouse_White", base_color=(0.975, 0.955, 0.942), roughness=0.72,
        ao_tint=(0.90, 0.75, 0.76), ao_strength=0.38, ao_dist=0.065,
        rim_color=(1.0, 0.98, 0.98), rim_strength=0.04
    )
    mats["red_bow"] = make_stylized_mat(
        "M_Bow_Red", base_color=(0.80, 0.08, 0.12), roughness=0.48,
        ao_tint=(0.48, 0.03, 0.06), ao_strength=0.44, ao_dist=0.045,
        rim_color=(1.0, 0.42, 0.42), rim_strength=0.06
    )
    mats["gold"] = make_stylized_mat(
        "M_Gold_Brass", base_color=(0.94, 0.70, 0.22), roughness=0.19, metallic=0.90,
        ao_tint=(0.62, 0.38, 0.10), ao_strength=0.25, ao_dist=0.035, rim_strength=0.0
    )
    mats["strap_berry"] = make_stylized_mat(
        "M_Strap_Berry", base_color=(0.84, 0.24, 0.40), roughness=0.64,
        ao_tint=(0.56, 0.10, 0.24), ao_strength=0.36, ao_dist=0.05,
        rim_color=(1.0, 0.60, 0.70), rim_strength=0.05
    )
    mats["pinafore_pink"] = make_stylized_mat(
        "M_Pinafore_Pink", base_color=(0.96, 0.50, 0.64), roughness=0.66,
        ao_tint=(0.74, 0.28, 0.44), ao_strength=0.38, ao_dist=0.06,
        rim_color=(1.0, 0.76, 0.84), rim_strength=0.05
    )
    mats["apron"] = make_stylized_mat(
        "M_Apron_Piggy", tex_file="T_Shopkeeper_Apron.png", roughness=0.68,
        ao_tint=(0.82, 0.48, 0.58), ao_strength=0.28, ao_dist=0.055,
        rim_color=(1.0, 0.84, 0.88), rim_strength=0.04
    )
    mats["plaid_skirt"] = make_stylized_mat(
        "M_Skirt_Plaid", tex_file="T_Shopkeeper_PlaidSkirt.png", roughness=0.70,
        ao_tint=(0.54, 0.12, 0.26), ao_strength=0.46, ao_dist=0.07,
        rim_color=(1.0, 0.66, 0.76), rim_strength=0.05
    )
    mats["leather"] = make_stylized_mat(
        "M_Leather_Brown", tex_file="T_Shopkeeper_Leather.png", roughness=0.34, coat=0.18,
        ao_tint=(0.42, 0.18, 0.08), ao_strength=0.42, ao_dist=0.055,
        rim_color=(0.82, 0.54, 0.34), rim_strength=0.06
    )
    mats["boot_sole"] = make_stylized_mat("M_Boot_Sole", base_color=(0.24, 0.12, 0.07), roughness=0.56, rim_strength=0.0)
    mats["cream_fur"] = make_stylized_mat(
        "M_Cream_Fur", tex_file="T_Shopkeeper_CreamFur.png", roughness=0.82,
        ao_tint=(0.84, 0.72, 0.68), ao_strength=0.36, ao_dist=0.045,
        rim_color=(1.0, 0.96, 0.92), rim_strength=0.05
    )
    return mats


def finalize_mesh(name, bm, col, mat_list, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    for m in mat_list:
        obj.data.materials.append(m)
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    return obj


def smart_uv_fallback(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')


# ---------------------------------------------------------------------------
# GEOMETRY HELPERS
# ---------------------------------------------------------------------------
def _merge_bm(dst_bm, src_bm, mat_idx=0):
    vmap = {}
    for v in src_bm.verts:
        vmap[v] = dst_bm.verts.new(v.co)
    for f in src_bm.faces:
        try:
            nf = dst_bm.faces.new([vmap[v] for v in f.verts])
            nf.material_index = mat_idx
        except ValueError:
            pass
    src_bm.free()


def add_tube_along_curve(bm, points, radii, segs=12, mat_idx=0, cap_start=True, cap_end=True,
                         cross_fn=None, uv_layer=None, closed_loop=False):
    pts_use = points[:-1] if (closed_loop and len(points) > 2 and (points[0] - points[-1]).length < 1e-4) else list(points)
    n = len(pts_use)
    rings = []
    prev_n = Vector((0, -1, 0))
    for i, p in enumerate(pts_use):
        if closed_loop:
            t = (pts_use[(i + 1) % n] - pts_use[(i - 1) % n]).normalized()
        elif i == 0:
            t = (pts_use[1] - pts_use[0]).normalized()
        elif i == n - 1:
            t = (pts_use[-1] - pts_use[-2]).normalized()
        else:
            t = (pts_use[i + 1] - pts_use[i - 1]).normalized()
        n_vec = prev_n - t * prev_n.dot(t)
        if n_vec.length < 1e-5:
            ref = Vector((1, 0, 0)) if abs(t.x) < 0.8 else Vector((0, 0, 1))
            n_vec = ref - t * ref.dot(t)
        n_vec.normalize()
        b_vec = t.cross(n_vec).normalized()
        prev_n = n_vec

        r = radii[i] if isinstance(radii, list) else radii
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            cx, cy = cross_fn(ang, i / max(1, n - 1)) if cross_fn else (math.cos(ang), math.sin(ang))
            rx, ry = r if isinstance(r, tuple) else (r, r)
            pos = p + n_vec * (cx * rx) + b_vec * (cy * ry)
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    seg_count = n if closed_loop else (n - 1)
    for i in range(seg_count):
        r0 = rings[i]
        r1 = rings[(i + 1) % n]
        v0 = i / max(1, seg_count)
        v1 = (i + 1) / max(1, seg_count)
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx
            if uv_layer:
                u0, u1 = s / segs, (s + 1) / segs
                for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    loop[uv_layer].uv = uv

    if not closed_loop:
        if cap_start and len(rings[0]) >= 3:
            c = bm.verts.new(pts_use[0])
            for s in range(segs):
                sn = (s + 1) % segs
                f = bm.faces.new((rings[0][sn], rings[0][s], c))
                f.material_index = mat_idx
        if cap_end and len(rings[-1]) >= 3:
            c = bm.verts.new(pts_use[-1])
            for s in range(segs):
                sn = (s + 1) % segs
                f = bm.faces.new((rings[-1][s], rings[-1][sn], c))
                f.material_index = mat_idx
    return rings


def add_voluminous_bow(bm, center, rot_euler, scale=1.0, mat_idx=0, clasp_mat=None,
                       tail_len=0.055, tail_spread=0.025, uv_layer=None):
    """Plush sculpted ribbon bow with pinched center knot, pleated wide loops & flowing ribbon tails."""
    M = Matrix.Translation(center) @ rot_euler.to_matrix().to_4x4() @ Matrix.Scale(scale, 4)

    # Pinched pillowy center knot (wrapped ribbon band!)
    knot_bm = bmesh.new()
    bmesh.ops.create_uvsphere(knot_bm, u_segments=14, v_segments=10, radius=1.0)
    for v in knot_bm.verts:
        v.co = M @ Vector((v.co.x * 0.015, v.co.y * 0.012, v.co.z * 0.016))
    _merge_bm(bm, knot_bm, clasp_mat if clasp_mat is not None else mat_idx)

    # Left & Right voluminous cupped ribbon loops with center pinch fold!
    for side in (-1, 1):
        pts, rads = [], []
        steps = 20
        for i in range(steps + 1):
            u = i / steps * 2.0 * math.pi
            open_f = 0.5 - 0.5 * math.cos(u)
            lx = side * (0.008 + 0.048 * open_f)
            lz = 0.028 * math.sin(u) * (0.40 + 0.60 * open_f)
            ly = -0.014 * math.sin(u * 0.5) - 0.006 * math.cos(u)
            pts.append(M @ Vector((lx, ly, lz)))
            pinch = 0.34 + 0.66 * math.sin(u * 0.5)
            rads.append((0.0085 * scale * pinch, 0.0165 * scale * pinch))
        add_tube_along_curve(bm, pts, rads, segs=12, mat_idx=mat_idx, cap_start=False, cap_end=False, uv_layer=uv_layer)

    if tail_len > 0.005:
        for side in (-1, 1):
            pts, rads = [], []
            for i in range(11):
                t = i / 10.0
                lx = side * (0.009 + tail_spread * (t ** 1.10))
                lz = -0.008 - tail_len * t
                ly = -0.007 * math.sin(t * math.pi) + 0.006 * t * t
                pts.append(M @ Vector((lx, ly, lz)))
                w = (0.010 + 0.010 * t) * scale
                rads.append((0.0035 * scale, w))
            add_tube_along_curve(bm, pts, rads, segs=8, mat_idx=mat_idx, cap_start=True, cap_end=True, uv_layer=uv_layer)


def add_sculpted_rose(bm, center, normal_vec, scale=1.0, petal_mat=0, leaf_mat=1):
    """Lush 4-tier layered spiral rose (16 thick cupped overlapping petals) + 2 sculpted green leaves."""
    z_ax = normal_vec.normalized()
    ref = Vector((0, 0, 1)) if abs(z_ax.z) < 0.9 else Vector((1, 0, 0))
    x_ax = ref.cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    M = Matrix.Translation(center) @ Matrix((
        (x_ax.x, y_ax.x, z_ax.x, 0),
        (x_ax.y, y_ax.y, z_ax.y, 0),
        (x_ax.z, y_ax.z, z_ax.z, 0),
        (0, 0, 0, 1),
    )) @ Matrix.Scale(scale, 4)

    # Plump tight inner bud core so center of rose reads like a sculpted clay bloom!
    bud = bmesh.new()
    bmesh.ops.create_uvsphere(bud, u_segments=12, v_segments=8, radius=0.009)
    for v in bud.verts:
        v.co = M @ Vector((v.co.x, v.co.y, v.co.z * 0.9 + 0.009))
    _merge_bm(bm, bud, petal_mat)

    rings_spec = [
        (3, 0.004, 0.015, 0.016, 0.18, 0.0),
        (4, 0.010, 0.022, 0.020, 0.42, 0.55),
        (5, 0.016, 0.026, 0.022, 0.68, 0.18),
        (5, 0.021, 0.029, 0.023, 0.94, 0.62),
    ]
    for count, rad, pw, ph, tilt, phase in rings_spec:
        for k in range(count):
            ang = phase + 2.0 * math.pi * k / count
            p_bm = bmesh.new()
            # High-res silky curled velvety rose petals (6x7 grid with gentle recurved upper lip!)
            rows, cols = 6, 7
            grid = []
            for r in range(rows):
                vr = r / (rows - 1)
                row = []
                for c in range(cols):
                    vc = (c / (cols - 1)) * 2.0 - 1.0
                    w_fac = math.sin(vr * math.pi * 0.86 + 0.14) ** 0.85
                    px = vc * pw * 0.5 * w_fac
                    lip_curl = 0.0045 * max(0.0, (vr - 0.65) / 0.35) ** 1.6
                    py = rad + vr * ph * math.sin(tilt) - 0.0065 * (1.0 - vc * vc) * math.sin(vr * math.pi) + lip_curl
                    pz = vr * ph * math.cos(tilt) + 0.002 * (vr ** 2) - lip_curl * 0.5
                    ca, sa = math.cos(ang), math.sin(ang)
                    row.append(p_bm.verts.new(M @ Vector((px * ca - py * sa, px * sa + py * ca, pz))))
                grid.append(row)
            for r in range(rows - 1):
                for c in range(cols - 1):
                    p_bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
            bmesh.ops.solidify(p_bm, geom=list(p_bm.faces), thickness=0.0030 * scale)
            _merge_bm(bm, p_bm, petal_mat)

    for l_ang in (-2.40, -0.70):
        l_bm = bmesh.new()
        rows, cols = 5, 3
        grid = []
        for r in range(rows):
            vr = r / (rows - 1)
            row = []
            for c in range(cols):
                vc = (c / (cols - 1)) * 2.0 - 1.0
                w = 0.016 * math.sin(vr * math.pi)
                lx = vc * w
                ly = 0.020 + vr * 0.038
                lz = -0.001 + 0.004 * math.sin(vr * math.pi) - 0.002 * abs(vc)
                ca, sa = math.cos(l_ang), math.sin(l_ang)
                row.append(l_bm.verts.new(M @ Vector((lx * ca - ly * sa, lx * sa + ly * ca, lz))))
            grid.append(row)
        for r in range(rows - 1):
            for c in range(cols - 1):
                l_bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
        bmesh.ops.solidify(l_bm, geom=list(l_bm.faces), thickness=0.0028 * scale)
        _merge_bm(bm, l_bm, leaf_mat)


# ---------------------------------------------------------------------------
# 1. DIMENSIONAL CHIBI HEAD + SEAMLESSLY FUSED EARS + EXPRESSIVE 3D FACE
# ---------------------------------------------------------------------------
HEAD_CENTER = Vector((0.0, -0.005, 0.882))
HEAD_RX, HEAD_RY, HEAD_RZ = 0.198, 0.172, 0.156


def head_surface_point(nx, ny, nz):
    """
    Dimensional Nendoroid-style chibi head sculpt:
    - Plump wide apple cheeks (clearly puffy in Front & 3/4 Front!)
    - Short soft rounded chin, gentle brow/bridge curve, cute upturned chibi button nose
    - Real recessed eye sockets & sculpted 3D smile cavity with soft upper/lower lip borders!
    """
    x = nx * HEAD_RX
    y = ny * HEAD_RY
    z = nz * HEAD_RZ

    # Full chubby lower apple cheeks (flares softly horizontally & forward at cheek zone!)
    cheek_zone = math.exp(-((nz + 0.34) / 0.36) ** 2)
    x *= (1.0 + 0.088 * cheek_zone)

    if ny < 0:
        f_front = (-ny) ** 1.20
        # Plump rounded front-side cheek apples (gives gorgeous 3/4 view cheek volume!)
        apple = math.exp(-((abs(nx) - 0.45) / 0.32) ** 2) * cheek_zone
        y -= 0.018 * apple * (-ny)

        # Gentle orbital bridge sweep between eyes
        bridge_dip = math.exp(-((nz + 0.04) / 0.24) ** 2) * math.exp(-(nx / 0.42) ** 2)
        y += 0.009 * bridge_dip * f_front

        # Cute soft upturned chibi button nose (clearly visible in Side & 3/4 Front!)
        nose_d2 = (nx / 0.165) ** 2 + ((nz + 0.33) / 0.130) ** 2
        y -= 0.017 * math.exp(-nose_d2 * 1.40) * f_front
        z += 0.0035 * math.exp(-nose_d2 * 1.6) * f_front

        # Soft upper-lip & lower-chin cushion framing the open smile in 3D!
        lower_lip = math.exp(-((nz + 0.78) / 0.16) ** 2) * math.exp(-(nx / 0.32) ** 2)
        y -= 0.008 * lower_lip * f_front

    # Short adorable rounded chin (nz < -0.60)
    if nz < -0.60:
        t = (-nz - 0.60) / 0.40
        x *= (1.0 - 0.15 * t * t)
        y *= (1.0 - 0.08 * t * t)
        z += 0.010 * t * t

    # Recessed eye sockets + recessed 3D mouth cavity
    if ny < -0.28:
        for side in (-1, 1):
            ed2 = ((x - side * 0.082) / 0.056) ** 2 + ((z + 0.028) / 0.052) ** 2
            y += 0.020 * math.exp(-ed2 * 1.50) * (-ny)
        md2 = (x / 0.044) ** 2 + ((z + 0.098) / 0.026) ** 2
        y += 0.018 * math.exp(-md2 * 1.60) * (-ny)
    return HEAD_CENTER + Vector((x, y, z))


def head_outer_y_at(wx, wz):
    """Smooth un-indented front face surface Y at world (wx, wz) matching dimensional head sculpt."""
    dz = (wz - HEAD_CENTER.z) / HEAD_RZ
    cheek_zone = math.exp(-((dz + 0.34) / 0.36) ** 2)
    rx_eff = HEAD_RX * (1.0 + 0.088 * cheek_zone)
    ry_eff = HEAD_RY
    if dz < -0.60:
        t = (-dz - 0.60) / 0.40
        rx_eff *= (1.0 - 0.15 * t * t)
        ry_eff *= (1.0 - 0.08 * t * t)
    u2 = (wx / rx_eff) ** 2 + (dz) ** 2
    ny = -math.sqrt(max(0.04, 1.0 - min(0.96, u2)))
    nx = max(-1.0, min(1.0, wx / rx_eff))
    f_front = (-ny) ** 1.20
    y = HEAD_CENTER.y + ny * ry_eff
    apple = math.exp(-((abs(nx) - 0.45) / 0.32) ** 2) * cheek_zone
    y -= 0.018 * apple * (-ny)
    bridge_dip = math.exp(-((dz + 0.04) / 0.24) ** 2) * math.exp(-(nx / 0.42) ** 2)
    y += 0.009 * bridge_dip * f_front
    return y


def build_head_and_face(col, mats):
    """
    Build `Mesh_Head_Face` with:
      1) Voxel-fused Head + Seamlessly Attached Ears (cute cupped ear rim + inner hollow concha, ZERO seam!)
      2) Flush sculpted eyelids + thick arched dark-chocolate 3D eyelashes + cute outer wing & spikes
      3) Soft arched brown eyebrows
      4) Wider joyful 3D open "D" smile (dark coral throat + white upper teeth crescent + coral tongue)
      5) Shape Keys: Basis, Blink, Smile_Wide
    Plus separate `Mesh_Eyes` (soulful warm amber-brown glossy anime eyes).
    """
    # --- STEP A: Build Head + Attached Cupped Ears & Voxel-Fuse into ONE seamless organic sculpt! ---
    hbm = bmesh.new()
    bmesh.ops.create_uvsphere(hbm, u_segments=48, v_segments=32, radius=1.0)
    for v in hbm.verts:
        v.co = head_surface_point(v.co.x, v.co.y, v.co.z)

    # Sculpted rounded chibi ears with genuine hollowed inner concha + ear rim, fused seamlessly into cheeks!
    for side in (-1, 1):
        ebm = bmesh.new()
        bmesh.ops.create_uvsphere(ebm, u_segments=24, v_segments=16, radius=1.0)
        e_rot = Euler((math.radians(-5.0), math.radians(-side * 8.0), math.radians(side * 14.0)), 'XYZ').to_matrix()
        for v in ebm.verts:
            ex = v.co.x * 0.030
            ey = v.co.y * 0.022
            ez = v.co.z * 0.040
            # Deeper sculpted front inner ear concha bowl (-Y side) with crisp outer helix rim!
            if v.co.y < -0.05:
                r_concha = ((v.co.x - side * 0.10) / 0.56) ** 2 + ((v.co.z + 0.04) / 0.58) ** 2
                concha = math.exp(-r_concha * 1.45)
                ey += 0.017 * concha * (-v.co.y)
            pos = Vector((side * 0.192, -0.002, 0.806)) + e_rot @ Vector((ex, ey, ez))
            v.co = pos
        _merge_bm(hbm, ebm, 0)

    tmp_head = finalize_mesh("_Temp_HeadFused", hbm, col, [mats["skin_face"]], smooth=True)
    bpy.ops.object.select_all(action='DESELECT')
    tmp_head.select_set(True)
    bpy.context.view_layer.objects.active = tmp_head
    # Fine voxel sculpt (0.0030m) preserves crisp ear concha, upturned button nose, cheek apples & mouth cavity!
    rem = tmp_head.modifiers.new("FuseHeadEars", 'REMESH')
    rem.mode = 'VOXEL'
    rem.voxel_size = 0.0030
    rem.use_smooth_shade = True
    sm = tmp_head.modifiers.new("SmoothHeadEars", 'SMOOTH')
    sm.factor = 0.45
    sm.iterations = 4
    bpy.ops.object.modifier_apply(modifier="FuseHeadEars")
    bpy.ops.object.modifier_apply(modifier="SmoothHeadEars")

    # Convert fused Head+Ears back into BMesh so we can cleanly add Eyelids, Lashes, Brows & 3D Smile!
    bm = bmesh.new()
    bm.from_mesh(tmp_head.data)
    bpy.data.objects.remove(tmp_head, do_unlink=True)
    uv_layer = bm.loops.layers.uv.verify()

    for f in bm.faces:
        f.material_index = 0
        for loop in f.loops:
            p = loop.vert.co - HEAD_CENTER
            if p.y < 0.03:
                u = 0.5 + (p.x / (HEAD_RX * 2.10))
                v_uv = 0.53 + (p.z / (HEAD_RZ * 2.15))
                loop[uv_layer].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, v_uv)))
            else:
                loop[uv_layer].uv = (0.06, 0.92)

    bm.verts.ensure_lookup_table()
    head_base_end = len(bm.verts)

    # --- STEP B: Flush Curved Eyelid Shells (for Blink) ---
    eyelid_vert_meta = []
    EYE_X, EYE_Z = 0.082, 0.854
    EYE_RX, EYE_RZ = 0.048, 0.045

    def eye_surface_pt(side, nx_e, nz_e, y_offset=0.0):
        wx = side * EYE_X + nx_e * EYE_RX
        wz = EYE_Z + nz_e * EYE_RZ
        r2 = min(1.0, nx_e * nx_e + nz_e * nz_e)
        dome = -0.0025 * math.sqrt(max(0.0, 1.0 - r2))
        wy = head_outer_y_at(wx, wz) + dome + y_offset
        return Vector((wx, wy, wz))

    for side in (-1, 1):
        rows, cols = 6, 12
        grid = []
        for r in range(rows):
            rt = r / (rows - 1)
            row = []
            for c in range(cols):
                ct = (c / (cols - 1)) * 2.0 - 1.0
                arch = math.cos(ct * math.pi * 0.48)
                nx_e = ct * 1.04
                nz_e = (1.06 - rt * 0.14) * (0.72 + 0.28 * arch)
                v = bm.verts.new(eye_surface_pt(side, nx_e, nz_e, y_offset=-0.0018))
                bm.verts.ensure_lookup_table()
                eyelid_vert_meta.append((len(bm.verts) - 1, side, rt, ct))
                row.append(v)
            grid.append(row)
        for r in range(rows - 1):
            for c in range(cols - 1):
                f = bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
                f.material_index = 0
                for loop in f.loops:
                    loop[uv_layer].uv = (0.08, 0.90)

    # --- STEP C: Sleek Tapered Crescent 3D Dark-Chocolate Eyelashes + Crisp Cat-Wing + 4 Visible Lash Spikes! ---
    lash_vert_meta = []
    for side in (-1, 1):
        pts, rads = [], []
        steps = 20
        for i in range(steps + 1):
            t = i / steps  # 0 = inner corner, 1 = outer cat-wing tip
            u = (t - 0.5) * 2.0
            arch = math.cos(u * math.pi * 0.45)
            nx_e = side * (-0.98 + t * 2.22)
            wing_lift = 0.24 * max(0.0, (t - 0.78) / 0.22) ** 1.4
            nz_e = (0.28 + 0.76 * arch) + wing_lift
            pts.append(eye_surface_pt(side, nx_e, nz_e, y_offset=-0.0032))
            # Sleek thin front-back depth (0.0024) x crisp lash height (0.0052) -> sharp anime eyelash, NOT fat bar!
            prof = 0.28 + 0.85 * math.sin(t * math.pi * 0.88 + 0.12)
            if t > 0.82:
                prof *= max(0.18, (1.0 - t) / 0.18)
            rads.append((0.0024 * prof, 0.0052 * prof))
        start_idx = len(bm.verts)
        add_tube_along_curve(bm, pts, rads, segs=8, mat_idx=1, cap_start=True, cap_end=True, uv_layer=uv_layer)

        # 4 crisp protruding anime upper lash flicks clearly readable in Front & 3/4 Front!
        for t_sp, sp_ang, sp_len in [(0.42, 0.95, 0.22), (0.58, 0.68, 0.26), (0.74, 0.42, 0.30), (0.88, 0.18, 0.28)]:
            u = (t_sp - 0.5) * 2.0
            arch = math.cos(u * math.pi * 0.45)
            nx0 = side * (-0.98 + t_sp * 2.22)
            nz0 = 0.28 + 0.76 * arch
            nx1 = nx0 + side * sp_len * math.cos(sp_ang)
            nz1 = nz0 + sp_len * math.sin(sp_ang)
            p0_s = eye_surface_pt(side, nx0, nz0, y_offset=-0.0034)
            p1_s = eye_surface_pt(side, nx1, nz1, y_offset=-0.0038)
            add_tube_along_curve(bm, [p0_s, p1_s], [0.0026, 0.0005], segs=6, mat_idx=1, cap_start=True, cap_end=True, uv_layer=uv_layer)

        # Subtle delicate lower-outer lash accent framing bottom eye curve cleanly!
        l_pts, l_rads = [], []
        for i in range(9):
            t = i / 8.0
            nx_l = side * (0.10 + t * 0.92)
            nz_l = -0.94 + 0.46 * (t ** 1.6)
            l_pts.append(eye_surface_pt(side, nx_l, nz_l, y_offset=-0.0018))
            l_rads.append(0.0014 * math.sin(t * math.pi * 0.85 + 0.15))
        add_tube_along_curve(bm, l_pts, l_rads, segs=6, mat_idx=1, cap_start=True, cap_end=True, uv_layer=uv_layer)

        bm.verts.ensure_lookup_table()
        for vi in range(start_idx, len(bm.verts)):
            lash_vert_meta.append((vi, side))

    # --- STEP D: Soft Warm Brown Arched Eyebrows ---
    for side in (-1, 1):
        pts, rads = [], []
        for i in range(9):
            t = i / 8.0
            u = (t - 0.5) * 2.0
            wx = side * (0.052 + t * 0.058)
            wz = 0.916 + 0.011 * math.cos(u * math.pi * 0.5) - 0.002 * t
            wy = head_outer_y_at(wx, wz) - 0.0026
            pts.append(Vector((wx, wy, wz)))
            r = 0.0058 * (0.50 + 0.60 * math.sin(t * math.pi))
            rads.append((r * 0.58, r))
        add_tube_along_curve(bm, pts, rads, segs=8, mat_idx=2, cap_start=True, cap_end=True, uv_layer=uv_layer)

    # --- STEP E: Wider Joyful Open 3D Chibi Smile (D-shape, lifted corners, teeth crescent & plush tongue!) ---
    mouth_start_idx = len(bm.verts)
    MOUTH_Z = 0.786
    m_rings = 4
    m_segs = 26
    m_center = bm.verts.new(Vector((0.0, head_outer_y_at(0.0, MOUTH_Z) + 0.0020, MOUTH_Z)))
    ring_verts = []
    for r in range(1, m_rings + 1):
        rf = r / m_rings
        rv = []
        for s in range(m_segs):
            ang = 2.0 * math.pi * s / m_segs
            ca, sa = math.cos(ang), math.sin(ang)
            mx = ca * 0.041 * rf  # wider cheerful smile matching target reference!
            if sa > 0:
                mz = sa * 0.008 * rf + 0.004 * (ca * ca) * rf  # subtly upturned cheerful corners!
            else:
                mz = sa * 0.028 * rf
            wz = MOUTH_Z + mz
            my = head_outer_y_at(mx, wz) + 0.0020 - 0.0034 * rf
            rv.append(bm.verts.new(Vector((mx, my, wz))))
        ring_verts.append(rv)
    for s in range(m_segs):
        sn = (s + 1) % m_segs
        f = bm.faces.new((m_center, ring_verts[0][s], ring_verts[0][sn]))
        f.material_index = 3
    for r in range(m_rings - 1):
        for s in range(m_segs):
            sn = (s + 1) % m_segs
            f = bm.faces.new((ring_verts[r][s], ring_verts[r + 1][s], ring_verts[r + 1][sn], ring_verts[r][sn]))
            f.material_index = 3

    # Crisp cute white upper teeth crescent
    th_rows, th_cols = 3, 12
    th_grid = []
    for r in range(th_rows):
        vr = r / (th_rows - 1)
        row = []
        for c in range(th_cols):
            vc = (c / (th_cols - 1)) * 2.0 - 1.0
            tx = vc * 0.029
            tz = MOUTH_Z + 0.009 - vr * 0.0068 * math.cos(vc * math.pi * 0.45)
            ty = head_outer_y_at(tx, tz) - 0.0020
            row.append(bm.verts.new(Vector((tx, ty, tz))))
        th_grid.append(row)
    for r in range(th_rows - 1):
        for c in range(th_cols - 1):
            f = bm.faces.new((th_grid[r][c], th_grid[r + 1][c], th_grid[r + 1][c + 1], th_grid[r][c + 1]))
            f.material_index = 5

    # Plump coral-pink smiling tongue filling lower 2/3 of mouth
    tg_rows, tg_cols = 4, 14
    tg_grid = []
    for r in range(tg_rows):
        vr = r / (tg_rows - 1)
        row = []
        for c in range(tg_cols):
            vc = (c / (tg_cols - 1)) * 2.0 - 1.0
            tx = vc * 0.030 * math.sqrt(max(0.05, 1.0 - (vr * 0.80) ** 2))
            tz = MOUTH_Z - 0.003 - vr * 0.022 * (0.76 + 0.24 * math.cos(vc * math.pi * 0.5))
            ty = head_outer_y_at(tx, tz) - 0.0018
            row.append(bm.verts.new(Vector((tx, ty, tz))))
        tg_grid.append(row)
    for r in range(tg_rows - 1):
        for c in range(tg_cols - 1):
            f = bm.faces.new((tg_grid[r][c], tg_grid[r + 1][c], tg_grid[r + 1][c + 1], tg_grid[r][c + 1]))
            f.material_index = 4

    # Crisp thin flush upper smile crease strictly hugging the mouth opening (NO protruding wire ends in 3/4 view!)
    lip_pts, lip_rads = [], []
    for i in range(17):
        t = i / 16.0
        u = (t - 0.5) * 2.0
        lx = u * 0.041
        lz = MOUTH_Z + 0.0085 + 0.0040 * (u * u)
        ly = head_outer_y_at(lx, lz) - 0.0014
        lip_pts.append(Vector((lx, ly, lz)))
        lip_rads.append(0.0016 * math.sin(t * math.pi * 0.90 + 0.05))
    add_tube_along_curve(bm, lip_pts, lip_rads, segs=6, mat_idx=1, cap_start=True, cap_end=True, uv_layer=uv_layer)
    bm.verts.ensure_lookup_table()
    mouth_end_idx = len(bm.verts)

    head_obj = finalize_mesh(
        "Mesh_Head_Face", bm, col,
        [mats["skin_face"], mats["dark_lash"], mats["brow"], mats["mouth_in"], mats["tongue"], mats["teeth"]],
        smooth=True,
    )
    # Guarantee open mouth/tongue/teeth sheets always have normals pointing strictly FORWARD (-Y)!
    # (prevents recalc_face_normals from flipping thin open sheets inward and making tongue look gray!)
    h_bm_fix = bmesh.new()
    h_bm_fix.from_mesh(head_obj.data)
    for f in h_bm_fix.faces:
        if f.material_index in (3, 4, 5) and f.normal.y > 0.0:
            f.normal_flip()
    h_bm_fix.to_mesh(head_obj.data)
    h_bm_fix.free()
    for p in head_obj.data.polygons:
        p.use_smooth = True

    # Gentle anime normal blend (0.42 mix -> silky shading WHILE keeping 3D cheek, nose, lip & ear concha depth!)
    proxy_bm = bmesh.new()
    bmesh.ops.create_uvsphere(proxy_bm, u_segments=28, v_segments=20, radius=1.0)
    for v in proxy_bm.verts:
        v.co = HEAD_CENTER + Vector((v.co.x * HEAD_RX * 1.08, v.co.y * HEAD_RY * 1.08, v.co.z * HEAD_RZ * 1.08))
    proxy_obj = finalize_mesh("_Temp_FaceNormalProxy", proxy_bm, col, [], smooth=True)
    bpy.context.view_layer.update()
    dt = head_obj.modifiers.new("AnimeFaceNormals", 'DATA_TRANSFER')
    dt.object = proxy_obj
    dt.use_loop_data = True
    dt.data_types_loops = {'CUSTOM_NORMAL'}
    dt.loop_mapping = 'POLYINTERP_NEAREST'
    dt.mix_factor = 0.42
    bpy.ops.object.select_all(action='DESELECT')
    head_obj.select_set(True)
    bpy.context.view_layer.objects.active = head_obj
    bpy.ops.object.modifier_apply(modifier="AnimeFaceNormals")
    bpy.data.objects.remove(proxy_obj, do_unlink=True)

    # --- Shape Keys per /blender-facial-shapekeys & FACE.md: Basis, Blink, eyeBlinkLeft, eyeBlinkRight, Smile_Wide, lips_closed ---
    sk_basis  = head_obj.shape_key_add(name="Basis", from_mix=False)
    sk_blink  = head_obj.shape_key_add(name="Blink", from_mix=False)
    sk_blinkL = head_obj.shape_key_add(name="eyeBlinkLeft", from_mix=False)
    sk_blinkR = head_obj.shape_key_add(name="eyeBlinkRight", from_mix=False)
    sk_smile  = head_obj.shape_key_add(name="Smile_Wide", from_mix=False)
    sk_closed = head_obj.shape_key_add(name="lips_closed", from_mix=False)
    for k in (sk_blink, sk_blinkL, sk_blinkR, sk_smile, sk_closed):
        k.value = 0.0
    head_obj.active_shape_key_index = 0

    for vi, side, rt, ct in eyelid_vert_meta:
        arch = math.cos(ct * math.pi * 0.48)
        nx_e = ct * 1.06
        nz_top = 1.08 * (0.72 + 0.28 * arch)
        nz_bot = -0.92 + 0.22 * arch
        nz_e = nz_top * (1.0 - rt) + nz_bot * rt
        closed_p = eye_surface_pt(side, nx_e, nz_e, y_offset=-0.0028)
        sk_blink.data[vi].co = closed_p
        if side > 0:
            sk_blinkL.data[vi].co = closed_p
        else:
            sk_blinkR.data[vi].co = closed_p

    for vi, side in lash_vert_meta:
        base_co = sk_basis.data[vi].co
        nx_e = max(-1.14, min(1.14, (base_co.x - side * EYE_X) / EYE_RX))
        u = max(-1.0, min(1.0, nx_e / 1.10))
        closed_nz = -0.45 + 0.30 * math.cos(u * math.pi * 0.5)
        closed_p = eye_surface_pt(side, nx_e, closed_nz, y_offset=-0.0040)
        sk_blink.data[vi].co = closed_p
        if side > 0:
            sk_blinkL.data[vi].co = closed_p
        else:
            sk_blinkR.data[vi].co = closed_p

    for vi in range(mouth_start_idx, mouth_end_idx):
        p = sk_basis.data[vi].co.copy()
        dx = p.x
        dz = p.z - MOUTH_Z
        # Smile_Wide: wider happy open smile + lifted corners
        new_x = dx * 1.22
        corner_lift = 0.008 * min(1.0, (abs(dx) / 0.032) ** 1.6)
        new_z = MOUTH_Z + dz * 1.15 + corner_lift
        delta_y = p.y - head_outer_y_at(dx, p.z)
        new_y = head_outer_y_at(new_x, new_z) + delta_y
        sk_smile.data[vi].co = Vector((new_x, new_y, new_z))
        # lips_closed (FACE.md § Mouth): seals open D-smile cleanly into a cute closed curved smile line!
        c_z = MOUTH_Z + 0.007 + 0.0045 * ((dx / 0.042) ** 2) + dz * 0.06
        c_y = head_outer_y_at(dx, c_z) + 0.0015
        sk_closed.data[vi].co = Vector((dx * 0.92, c_y, c_z))

    for vi in range(head_base_end):
        p = sk_basis.data[vi].co.copy()
        if p.y < -0.09 and 0.77 < p.z < 0.85 and 0.04 < abs(p.x) < 0.16:
            w = math.exp(-((abs(p.x) - 0.10) / 0.045) ** 2 - ((p.z - 0.81) / 0.03) ** 2)
            p.z += 0.0050 * w
            p.y -= 0.0030 * w
            sk_smile.data[vi].co = p

    # --- STEP F: Separate Flush Soulful Amber-Brown Eyes (Mesh_Eyes) ---
    ebm = bmesh.new()
    euv = ebm.loops.layers.uv.new("UVMap")
    for side in (-1, 1):
        rings_e, segs_e = 6, 28
        c_v = ebm.verts.new(eye_surface_pt(side, 0.0, 0.0, y_offset=0.0005))
        e_rings = []
        for r in range(1, rings_e + 1):
            rf = r / rings_e
            rv = []
            for s in range(segs_e):
                ang = 2.0 * math.pi * s / segs_e
                nx_e = math.cos(ang) * rf
                nz_e = math.sin(ang) * rf
                tuck = 0.0068 * (rf ** 2.3)
                rv.append(ebm.verts.new(eye_surface_pt(side, nx_e, nz_e, y_offset=0.0005 + tuck)))
            e_rings.append(rv)
        for s in range(segs_e):
            sn = (s + 1) % segs_e
            f = ebm.faces.new((c_v, e_rings[0][s], e_rings[0][sn]))
            f.material_index = 0
            for loop in f.loops:
                nx = (loop.vert.co.x - side * EYE_X) / (EYE_RX * 2.04) + 0.5
                nz = (loop.vert.co.z - EYE_Z) / (EYE_RZ * 2.04) + 0.5
                loop[euv].uv = (max(0.01, min(0.99, nx)), max(0.01, min(0.99, nz)))
        for r in range(rings_e - 1):
            for s in range(segs_e):
                sn = (s + 1) % segs_e
                f = ebm.faces.new((e_rings[r][s], e_rings[r + 1][s], e_rings[r + 1][sn], e_rings[r][sn]))
                f.material_index = 0
                for loop in f.loops:
                    nx = (loop.vert.co.x - side * EYE_X) / (EYE_RX * 2.04) + 0.5
                    nz = (loop.vert.co.z - EYE_Z) / (EYE_RZ * 2.04) + 0.5
                    loop[euv].uv = (max(0.01, min(0.99, nx)), max(0.01, min(0.99, nz)))
    eyes_obj = finalize_mesh("Mesh_Eyes", ebm, col, [mats["eye"]], smooth=True)
    return head_obj, eyes_obj


# ---------------------------------------------------------------------------
# 2. LOWER SOFT SLOUCHY CREAM BERET (CROWN -> NAPE, ZERO HAIR POKE-THROUGH) + ROSES
# ---------------------------------------------------------------------------
# Lower crown height (RZ = 0.146 -> Z_max ~ 1.18m!) & steeper 35° slouch back matching Target!
BERET_CENTER = Vector((0.0, 0.048, 0.975))
BERET_TILT = Euler((math.radians(-35.0), 0.0, 0.0), 'XYZ').to_matrix()
BERET_INV = BERET_TILT.transposed()
BERET_RX, BERET_RY, BERET_RZ = 0.244, 0.246, 0.146


def beret_dome_point(theta, phi, scale_r=1.0):
    """Soft slouchy low-profile cream beret hugging the skull down to the nape."""
    ang = phi * math.pi * 0.64
    # Soft wide beret puff around mid-crown, flatter & gentler on top (NOT a tall balloon!)
    puff = 1.0 + 0.125 * math.sin(phi * math.pi * 0.92) ** 1.25
    dart = 1.0 + 0.011 * math.cos(8.0 * theta) * math.sin(phi * math.pi)
    rim_tuck = 1.0 - 0.12 * max(0.0, (phi - 0.80) / 0.20) ** 1.3
    r_xy = math.sin(ang) * puff * dart * rim_tuck * scale_r
    lx = r_xy * math.cos(theta) * BERET_RX
    ly = r_xy * math.sin(theta) * BERET_RY
    lz = math.cos(ang) * BERET_RZ * scale_r + 0.008 * (1.0 - phi)
    return BERET_CENTER + BERET_TILT @ Vector((lx, ly, lz))


def clamp_inside_beret(pos, margin=0.026):
    """Mathematically guarantee ZERO hair ever pokes through beret dome OR rim piping!"""
    loc = BERET_INV @ (pos - BERET_CENTER)
    if loc.z > -0.068:
        nx = loc.x / (BERET_RX - margin)
        ny = loc.y / (BERET_RY - margin)
        nz = max(0.0, loc.z) / (BERET_RZ - margin * 0.65)
        d = math.sqrt(nx * nx + ny * ny + nz * nz)
        if d > 0.88:
            if not (loc.y < -0.155 and loc.z < -0.025):
                s = 0.86 / d
                loc.x *= s
                loc.y *= s
                if loc.z > 0:
                    loc.z *= s
                return BERET_CENTER + BERET_TILT @ loc
    return pos


def build_beret_and_roses(col, mats):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    u_segs = 48
    v_segs = 22
    rings = []
    top_v = bm.verts.new(beret_dome_point(0.0, 0.0, 1.0))
    for iv in range(1, v_segs + 1):
        phi = iv / v_segs
        rings.append([bm.verts.new(beret_dome_point(2.0 * math.pi * iu / u_segs, phi, 1.0)) for iu in range(u_segs)])
    for phi_in, sc_in in [(1.01, 0.955), (0.96, 0.90), (0.85, 0.86)]:
        rings.append([bm.verts.new(beret_dome_point(2.0 * math.pi * iu / u_segs, phi_in, sc_in)) for iu in range(u_segs)])

    for iu in range(u_segs):
        iun = (iu + 1) % u_segs
        f = bm.faces.new((top_v, rings[0][iu], rings[0][iun]))
        f.material_index = 0
        for loop in f.loops:
            loop[uv_layer].uv = (0.5, 0.05)

    for ir in range(len(rings) - 1):
        r0, r1 = rings[ir], rings[ir + 1]
        v0, v1 = min(1.0, (ir + 1) / v_segs), min(1.0, (ir + 2) / v_segs)
        for iu in range(u_segs):
            iun = (iu + 1) % u_segs
            f = bm.faces.new((r0[iu], r1[iu], r1[iun], r0[iun]))
            f.material_index = 0
            u0, u1 = iu / u_segs, (iu + 1) / u_segs
            for loop, uv in zip(f.loops, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]):
                loop[uv_layer].uv = uv

    # Front Piggy Embroidery + Laurel Sprigs centered cleanly on front beret band!
    front_center_theta = -math.pi * 0.5
    for f in bm.faces:
        c = f.calc_center_median()
        loc = BERET_INV @ (c - BERET_CENTER)
        ang = math.atan2(loc.y, loc.x)
        da = math.atan2(math.sin(ang - front_center_theta), math.cos(ang - front_center_theta))
        if abs(da) < 0.50 and loc.z > -0.04 and loc.z < 0.140:
            f.material_index = 1
            for loop in f.loops:
                lp = BERET_INV @ (loop.vert.co - BERET_CENTER)
                la = math.atan2(lp.y, lp.x)
                lda = math.atan2(math.sin(la - front_center_theta), math.cos(la - front_center_theta))
                u = 0.5 + lda / 0.80
                v_uv = 0.16 + (lp.z + 0.03) / 0.165 * 0.72
                loop[uv_layer].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, v_uv)))

    # Crisp stitched rolled cream headband rim around beret edge (seamless closed loop!)
    rim_pts = [beret_dome_point(2.0 * math.pi * iu / u_segs, 0.96, 1.012) for iu in range(u_segs)]
    add_tube_along_curve(bm, rim_pts, 0.0165, segs=12, mat_idx=0, uv_layer=uv_layer, closed_loop=True)

    beret_obj = finalize_mesh("Mesh_Beret_Dome", bm, col, [mats["beret_dome"], mats["beret_front"]], smooth=True)

    # Plump 4-Tier Sculpted Roses + Green Leaves on both sides of the beret!
    rbm = bmesh.new()
    for side in (-1, 1):
        theta = -math.pi * 0.5 + side * math.radians(50.0)
        p_rose = beret_dome_point(theta, 0.72, 1.045)
        norm = (beret_dome_point(theta, 0.72, 1.18) - p_rose).normalized()
        cup = bmesh.new()
        bmesh.ops.create_uvsphere(cup, u_segments=14, v_segments=10, radius=0.023)
        for v in cup.verts:
            v.co = p_rose + v.co - norm * 0.004
        _merge_bm(rbm, cup, 0)
        add_sculpted_rose(rbm, p_rose, norm, scale=1.48, petal_mat=0, leaf_mat=1)

        # Secondary dainty side rosebud tucked right beside main rose
        theta2 = -math.pi * 0.5 + side * math.radians(36.0)
        p_bud = beret_dome_point(theta2, 0.82, 1.036)
        norm2 = (beret_dome_point(theta2, 0.82, 1.16) - p_bud).normalized()
        add_sculpted_rose(rbm, p_bud, norm2, scale=0.76, petal_mat=0, leaf_mat=1)

    roses_obj = finalize_mesh("Mesh_Beret_Roses", rbm, col, [mats["rose_pink"], mats["leaf_green"]], smooth=True)
    smart_uv_fallback(roses_obj)

    # Soft blush-pink scalloped inner beret lining framing both temples cleanly in Front & 3/4 Front (Image 3!)
    fbm = bmesh.new()
    for side in (-1, 1):
        steps = 24
        r_in, r_out = [], []
        for i in range(steps + 1):
            t = i / steps
            theta = -math.pi * 0.5 + side * math.radians(46.0 + t * 52.0)
            p_inner = beret_dome_point(theta, 0.94, 0.91)
            p_outer = beret_dome_point(theta, 0.96, 1.015)
            wave = 0.008 * abs(math.sin(t * math.pi * 5.0)) * math.sin(t * math.pi)
            p_outer.x += side * (0.018 * math.sin(t * math.pi) + wave)
            p_outer.z -= 0.014 * math.sin(t * math.pi)
            r_in.append(fbm.verts.new(p_inner))
            r_out.append(fbm.verts.new(p_outer))
        for i in range(steps):
            f = fbm.faces.new((r_in[i], r_out[i], r_out[i + 1], r_in[i + 1]))
            f.material_index = 0
    bmesh.ops.solidify(fbm, geom=list(fbm.faces), thickness=0.014)
    ruffle_obj = finalize_mesh("Mesh_Beret_InnerRuffle", fbm, col, [mats["beret_ruffle"]], smooth=True)
    smart_uv_fallback(ruffle_obj)
    return beret_obj, roses_obj, ruffle_obj


# ---------------------------------------------------------------------------
# 3. LAYERED BANGS + TRUE INTERLOCKING WOVEN PLAIT-LOBE BRAIDS (NOT TWISTED ROPE!)
# ---------------------------------------------------------------------------
def build_hair_and_braids(col, mats):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1) Smooth Back-Only Nape Hair Dome (strictly behind ears Y > +0.035 & strictly inside beret!)
    cap_bm = bmesh.new()
    bmesh.ops.create_uvsphere(cap_bm, u_segments=40, v_segments=26, radius=1.0)
    for v in cap_bm.verts:
        p = head_surface_point(v.co.x, v.co.y, v.co.z)
        rel = p - HEAD_CENTER
        p = HEAD_CENTER + rel * (1.10 if v.co.y <= 0.1 else 1.15)
        p = clamp_inside_beret(p, margin=0.020)
        v.co = p
    del_faces = [f for f in cap_bm.faces if f.calc_center_median().y < 0.035 or f.calc_center_median().z < 0.740]
    bmesh.ops.delete(cap_bm, geom=del_faces, context='FACES')
    bmesh.ops.solidify(cap_bm, geom=list(cap_bm.faces), thickness=0.012)
    vmap = {v: bm.verts.new(v.co) for v in cap_bm.verts}
    for f in cap_bm.faces:
        try:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.material_index = 0
            for loop in nf.loops:
                p = loop.vert.co - HEAD_CENTER
                u = (math.atan2(p.x, p.y) / (2.0 * math.pi)) % 1.0
                v_uv = max(0.02, min(0.98, 0.5 - p.z / 0.38))
                loop[uv_layer].uv = (u, v_uv)
        except ValueError:
            pass
    cap_bm.free()

    # 2) Dimensional Multi-Layered Curved Anime Bangs & Cheek Frame
    # ALL hair roots start cleanly DEEP INSIDE the beret crown so ZERO blunt cut ends EVER show below the beret rim!
    def add_curved_hair_lock(p0, p1, p2, p3, wt, wb, segs=12, steps=18, strand_grooves=True):
        pts, rads = [], []
        for i in range(steps + 1):
            t = i / steps
            mt = 1.0 - t
            p = (p0 * (mt ** 3) + p1 * (3.0 * mt * mt * t) + p2 * (3.0 * mt * t * t) + p3 * (t ** 3))
            p = clamp_inside_beret(p, margin=0.025)
            pts.append(p)
            # Smooth taper at root (t=0 tucked inside beret) -> full plush mid -> sleek pointed anime tip!
            w_prof = math.sin(min(1.0, t * 0.76 + 0.16) * math.pi * 0.92)
            if t > 0.64:
                w_prof *= max(0.05, (1.0 - t) / 0.36)
            rads.append((wt * w_prof, wb * w_prof))

        def grooved_cross(ang, t):
            # Subtle sculpted longitudinal strand flutes (/blender-hair-grooming stylized clump look!)
            g = 1.0 + (0.075 * math.cos(ang * 4.0) * math.sin(t * math.pi) if strand_grooves else 0.0)
            return math.cos(ang) * g, math.sin(ang) * g

        add_tube_along_curve(bm, pts, rads, segs=segs, mat_idx=0, cap_start=True, cap_end=True,
                             cross_fn=grooved_cross, uv_layer=uv_layer)

    # Center lush sweeping heart-shaped bangs dipping gently between brows!
    add_curved_hair_lock(
        Vector(( 0.000, -0.015, 1.070)), Vector(( 0.004, -0.172, 1.035)),
        Vector(( 0.012, -0.204, 0.962)), Vector((-0.018, -0.180, 0.896)),
        wt=0.025, wb=0.060
    )
    add_curved_hair_lock(
        Vector((-0.032, -0.015, 1.068)), Vector((-0.048, -0.168, 1.028)),
        Vector((-0.056, -0.194, 0.960)), Vector((-0.036, -0.175, 0.912)),
        wt=0.022, wb=0.050
    )
    add_curved_hair_lock(
        Vector(( 0.032, -0.015, 1.068)), Vector(( 0.050, -0.168, 1.028)),
        Vector(( 0.058, -0.194, 0.960)), Vector(( 0.038, -0.175, 0.914)),
        wt=0.022, wb=0.050
    )

    # Smooth continuous layered forehead-to-temple hair curtain (ALL tucked deeply under beret rim — ZERO rim poke!)
    for side in (-1, 1):
        # Soft arched outer-brow feather lock (tucked cleanly under front beret rim!)
        add_curved_hair_lock(
            Vector((side * 0.042, -0.010, 1.040)), Vector((side * 0.104, -0.145, 0.996)),
            Vector((side * 0.152, -0.130, 0.922)), Vector((side * 0.156, -0.120, 0.848)),
            wt=0.020, wb=0.046
        )
        # Upper-inner temple sweep curving smoothly down from UNDER the cream beret rim!
        add_curved_hair_lock(
            Vector((side * 0.062,  0.005, 1.030)), Vector((side * 0.136, -0.115, 0.968)),
            Vector((side * 0.182, -0.092, 0.892)), Vector((side * 0.172, -0.095, 0.798)),
            wt=0.022, wb=0.050
        )
        # Main plush curved cheek-frame sweep curving softly toward jaw right in front of attached ear!
        add_curved_hair_lock(
            Vector((side * 0.082,  0.020, 1.018)), Vector((side * 0.162, -0.075, 0.938)),
            Vector((side * 0.200, -0.056, 0.866)), Vector((side * 0.172, -0.084, 0.776)),
            wt=0.024, wb=0.054
        )
        # Temple sweep tucking neatly UNDER beret rim & ABOVE attached ear!
        add_curved_hair_lock(
            Vector((side * 0.098,  0.035, 1.005)), Vector((side * 0.175, -0.024, 0.916)),
            Vector((side * 0.200, -0.012, 0.862)), Vector((side * 0.184, -0.010, 0.826)),
            wt=0.024, wb=0.052
        )
        # Back-of-ear bridge connecting temple smoothly to back nape behind ear!
        add_curved_hair_lock(
            Vector((side * 0.108,  0.052, 0.990)), Vector((side * 0.180,  0.024, 0.896)),
            Vector((side * 0.196,  0.042, 0.836)), Vector((side * 0.178,  0.048, 0.768)),
            wt=0.025, wb=0.054
        )
        # Dainty little S-curved cheek curl tucking smoothly under ear/jaw!
        add_curved_hair_lock(
            Vector((side * 0.164, -0.045, 0.810)), Vector((side * 0.172, -0.052, 0.772)),
            Vector((side * 0.156, -0.054, 0.742)), Vector((side * 0.142, -0.048, 0.750)),
            wt=0.011, wb=0.015, segs=8, steps=12, strand_grooves=False
        )

    # Nape locks under back beret rim
    for k in range(-3, 4):
        ang = math.pi + k * 0.24
        pts, rads = [], []
        for i in range(8):
            t = i / 7.0
            z_cur = 0.850 - t * 0.125
            px = math.sin(ang) * (0.168 - 0.03 * t)
            py = -math.cos(ang) * (0.178 - 0.02 * t) + 0.012 * math.sin(t * math.pi)
            pts.append(clamp_inside_beret(Vector((px, py, z_cur)), margin=0.018))
            w = 0.036 * (1.0 - 0.75 * (t ** 1.6))
            rads.append((w, w * 0.65))
        add_tube_along_curve(bm, pts, rads, segs=8, mat_idx=0, cap_start=True, cap_end=True, uv_layer=uv_layer)

    hair_head_obj = finalize_mesh("Mesh_Hair_Head", bm, col, [mats["hair"]], smooth=True)

    # --- STEP B: TRUE INTERLOCKING WOVEN PLAIT-LOBE BRAIDS (thick pillowy lobes tapering to waist bow!) ---
    bbm = bmesh.new()
    buv = bbm.loops.layers.uv.new("UVMap")
    bow_bm = bmesh.new()
    bow_uv = bow_bm.loops.layers.uv.new("UVMap")

    def braid_centerline(side, t):
        # Emerges under beret rim behind ear -> swings smoothly down to waist-belt level (Z=0.558)!
        x = side * (0.172 + 0.088 * (t ** 0.90) + 0.014 * math.sin(t * math.pi))
        y = 0.048 + 0.012 * math.sin(t * math.pi) - 0.014 * t
        z = 0.840 - 0.282 * t
        return Vector((x, y, z))

    for side in (-1, 1):
        # 13 alternating interlocking pillowy teardrop plait lobes (Left-over-Right chevron weave — NO twisted rope!)
        num_lobes = 13
        for idx in range(num_lobes):
            t = (idx + 0.35) / num_lobes
            c = braid_centerline(side, t)
            c_next = braid_centerline(side, min(1.0, t + 0.04))
            c_prev = braid_centerline(side, max(0.0, t - 0.04))
            tang = (c_next - c_prev).normalized()
            n_lat = Vector((side, 0.0, 0.0))
            n_lat = (n_lat - tang * n_lat.dot(tang)).normalized()
            b_fb = tang.cross(n_lat).normalized()

            # Alternate inner (-1) and outer (+1) chevron plait lobes!
            alt = 1.0 if (idx % 2 == 0) else -1.0
            # THICK & PLUMP at root (1.28x), gracefully tapering downward to waist tie (0.76x)!
            taper = 1.26 - 0.50 * (t ** 0.95)
            # Pinch slightly right at waist bow tie
            if idx == num_lobes - 1:
                taper *= 0.82

            lobe_bm = bmesh.new()
            bmesh.ops.create_uvsphere(lobe_bm, u_segments=16, v_segments=12, radius=1.0)
            # Plump almond/teardrop pillow lobe angled diagonally inward-downward like real braided hair!
            lobe_center = c + n_lat * (alt * 0.017 * taper) + b_fb * (0.004 * alt)
            # Diagonal chevron weave axis pointing inward-downward across braid centerline!
            u_ax = (tang * 0.78 - n_lat * (alt * 0.62)).normalized()
            w_ax = b_fb
            v_ax = w_ax.cross(u_ax).normalized()

            for v in lobe_bm.verts:
                # Plump rounded pillow tapering slightly at upper/lower tuck ends + subtle hair strand ridges!
                a_ang = math.atan2(v.co.y, v.co.x)
                ridge = 1.0 + 0.045 * math.cos(a_ang * 6.0)
                pu = v.co.z * 0.034 * taper * ridge
                pv = v.co.x * 0.023 * taper * ridge
                pw = v.co.y * 0.020 * taper * ridge
                wp = lobe_center + u_ax * pu + v_ax * pv + w_ax * pw
                if t < 0.16:
                    wp = clamp_inside_beret(wp, margin=0.015)
                v.co = wp

            vmap = {v: bbm.verts.new(v.co) for v in lobe_bm.verts}
            for f in lobe_bm.faces:
                try:
                    nf = bbm.faces.new([vmap[v] for v in f.verts])
                    nf.material_index = 0
                    for loop in nf.loops:
                        # Clean UVs along lobe flow so glossy hair highlight wraps every plait pillow!
                        rel = loop.vert.co - lobe_center
                        uu = (rel.dot(v_ax) / (0.05 * taper) + 0.5) % 1.0
                        vv = max(0.05, min(0.95, 0.5 - rel.dot(u_ax) / (0.08 * taper)))
                        loop[buv].uv = (uu, vv)
                except ValueError:
                    pass
            lobe_bm.free()

        # 3 plush curled glossy pink tail tufts below the waist-level bow (Z = 0.558 -> 0.478)!
        tie_pt = braid_centerline(side, 1.0)
        for dx_dir, dy_dir, dz_len, curl_s in [
            (side * 0.038, -0.012, 0.078,  1.0),
            (side * 0.010,  0.018, 0.084,  0.6),
            (-side * 0.022, -0.008, 0.072, -0.8),
        ]:
            pts, rads = [], []
            for i in range(11):
                t = i / 10.0
                curl = math.sin(t * math.pi * 1.15)
                p = tie_pt + Vector((
                    dx_dir * (t ** 0.85) + side * 0.014 * curl * curl_s,
                    dy_dir * t,
                    -dz_len * (t ** 0.92),
                ))
                pts.append(p)
                r = 0.023 * math.sin(min(0.94, t * 0.72 + 0.24) * math.pi)
                r = max(0.003, r * (1.0 - 0.52 * (t ** 2.0)))
                rads.append((r, r * 0.88))
            add_tube_along_curve(bbm, pts, rads, segs=10, mat_idx=0, cap_start=True, cap_end=True, uv_layer=buv)

        # Upper Pink Ribbon Bow tucked cleanly right above the attached ear / under beret rim!
        root_pt = braid_centerline(side, 0.02) + Vector((side * 0.032, 0.002, 0.004))
        add_voluminous_bow(
            bow_bm, root_pt,
            Euler((math.radians(8.0), math.radians(-side * 16.0), math.radians(side * 38.0)), 'XYZ'),
            scale=1.12, mat_idx=0, tail_len=0.058, tail_spread=0.024, uv_layer=bow_uv
        )
        # Lower Pink Ribbon Bow tied snugly at waist/elbow height (Z = 0.558, exact match to Target View 1!)
        lower_pt = tie_pt + Vector((side * 0.014, -0.018, 0.004))
        add_voluminous_bow(
            bow_bm, lower_pt,
            Euler((math.radians(4.0), math.radians(-side * 10.0), math.radians(side * 18.0)), 'XYZ'),
            scale=1.22, mat_idx=0, tail_len=0.052, tail_spread=0.022, uv_layer=bow_uv
        )

    braids_obj = finalize_mesh("Mesh_Hair_Braids", bbm, col, [mats["hair"]], smooth=True)
    hair_bows_obj = finalize_mesh("Mesh_Hair_Bows", bow_bm, col, [mats["bow_pink"]], smooth=True)
    smart_uv_fallback(hair_bows_obj)
    return hair_head_obj, braids_obj, hair_bows_obj


# ---------------------------------------------------------------------------
# 4. BODY SKIN: NECK, BARE LEGS & VELVETY PLUMP 5-FINGER CHIBI HANDS
# ---------------------------------------------------------------------------
def build_body_skin(col, mats):
    bm = bmesh.new()
    neck_pts = [Vector((0, 0, z)) for z in (0.52, 0.62, 0.695, 0.745, 0.790)]
    neck_rads = [(0.072, 0.088), (0.068, 0.084), (0.048, 0.052), (0.044, 0.046), (0.044, 0.046)]
    add_tube_along_curve(bm, neck_pts, neck_rads, segs=16, mat_idx=0)

    for side in (-1, 1):
        leg_pts = [
            Vector((side * 0.070, 0.002, 0.440)),
            Vector((side * 0.072, 0.000, 0.340)),
            Vector((side * 0.072, -0.002, 0.255)),
            Vector((side * 0.072, 0.004, 0.170)),
            Vector((side * 0.072, 0.006, 0.100)),
        ]
        leg_rads = [0.054, 0.050, 0.045, 0.042, 0.039]
        add_tube_along_curve(bm, leg_pts, leg_rads, segs=16, mat_idx=0)

    body_obj = finalize_mesh("Mesh_Body_Skin", bm, col, [mats["skin_body"]], smooth=True)
    smart_uv_fallback(body_obj)

    # Velvety plump chibi arms + seamless soft naturally-curled 5-finger hands (clear thumb!)
    abm = bmesh.new()
    for side in (-1, 1):
        shoulder = Vector((side * 0.120, 0.002, 0.655))
        elbow    = Vector((side * 0.188, 0.006, 0.545))
        wrist    = Vector((side * 0.236, -0.006, 0.452))
        palm_c   = Vector((side * 0.254, -0.012, 0.418))

        z_down = (palm_c - wrist).normalized()
        y_raw = Vector((-side * 0.26, -0.96, 0.0)).normalized()
        y_thumb = (y_raw - z_down * y_raw.dot(z_down)).normalized()
        x_back = (y_thumb.cross(z_down)).normalized()
        if x_back.x * side < 0:
            x_back = -x_back

        arm_pts = [shoulder, shoulder.lerp(elbow, 0.5), elbow, elbow.lerp(wrist, 0.5), wrist, wrist.lerp(palm_c, 0.55), palm_c]
        arm_rads = [0.035, 0.032, 0.031, 0.029, 0.025, 0.023, 0.018]
        add_tube_along_curve(abm, arm_pts, arm_rads, segs=16, mat_idx=0)

        p_bm = bmesh.new()
        bmesh.ops.create_uvsphere(p_bm, u_segments=18, v_segments=14, radius=1.0)
        for v in p_bm.verts:
            lx = v.co.x * 0.0185
            ly = v.co.y * 0.0285 * (1.0 + 0.14 * max(0.0, v.co.z))
            lz = v.co.z * 0.0275
            lx -= 0.003 * (v.co.y * v.co.y)
            v.co = palm_c + x_back * lx + y_thumb * ly + z_down * lz
        _merge_bm(abm, p_bm, 0)

        th_pad = bmesh.new()
        bmesh.ops.create_uvsphere(th_pad, u_segments=12, v_segments=10, radius=1.0)
        pad_c = palm_c + x_back * (-0.005) + y_thumb * 0.021 + z_down * 0.002
        for v in th_pad.verts:
            v.co = pad_c + x_back * (v.co.x * 0.013) + y_thumb * (v.co.y * 0.015) + z_down * (v.co.z * 0.016)
        _merge_bm(abm, th_pad, 0)

        def hpt(xb, yt, zd):
            return palm_c + x_back * xb + y_thumb * yt + z_down * zd

        fingers_4pt = [
            ([hpt(-0.006,  0.023,  0.002), hpt(-0.013,  0.034,  0.014), hpt(-0.019,  0.038,  0.028), hpt(-0.023,  0.035,  0.041)],
             [0.0098, 0.0089, 0.0079, 0.0066]),
            ([hpt( 0.002,  0.020,  0.018), hpt( 0.001,  0.022,  0.031), hpt(-0.004,  0.022,  0.043), hpt(-0.011,  0.020,  0.052)],
             [0.0082, 0.0076, 0.0069, 0.0059]),
            ([hpt( 0.004,  0.006,  0.020), hpt( 0.002,  0.007,  0.035), hpt(-0.004,  0.007,  0.048), hpt(-0.012,  0.006,  0.058)],
             [0.0084, 0.0078, 0.0071, 0.0061]),
            ([hpt( 0.003, -0.008,  0.019), hpt( 0.001, -0.009,  0.033), hpt(-0.005, -0.009,  0.045), hpt(-0.013, -0.008,  0.054)],
             [0.0080, 0.0074, 0.0067, 0.0057]),
            ([hpt( 0.001, -0.021,  0.015), hpt(-0.001, -0.023,  0.027), hpt(-0.007, -0.023,  0.037), hpt(-0.014, -0.021,  0.045)],
             [0.0072, 0.0067, 0.0060, 0.0051]),
        ]
        for pts_f, rads_f in fingers_4pt:
            add_tube_along_curve(abm, pts_f, rads_f, segs=12, mat_idx=0)

    arms_obj = finalize_mesh("Mesh_Arms_Hands", abm, col, [mats["skin_body"]], smooth=True)
    bpy.ops.object.select_all(action='DESELECT')
    arms_obj.select_set(True)
    bpy.context.view_layer.objects.active = arms_obj
    rem = arms_obj.modifiers.new("VoxelFuse", 'REMESH')
    rem.mode = 'VOXEL'
    rem.voxel_size = 0.0017
    rem.use_smooth_shade = True
    sm = arms_obj.modifiers.new("OrganicSmooth", 'SMOOTH')
    sm.factor = 0.50
    sm.iterations = 6
    bpy.ops.object.modifier_apply(modifier="VoxelFuse")
    bpy.ops.object.modifier_apply(modifier="OrganicSmooth")
    for p in arms_obj.data.polygons:
        p.use_smooth = True
    smart_uv_fallback(arms_obj)
    return body_obj, arms_obj


# ---------------------------------------------------------------------------
# 5. WHITE BLOUSE, SLOPED GATHERED PUFF SLEEVES (NOT BALLS!), COLLAR & RED BOW
# ---------------------------------------------------------------------------
def build_blouse_and_bow(col, mats):
    bm = bmesh.new()
    # 1) Sleek tailored white blouse bodice (radii=(r_Y_depth, r_X_width)!)
    bodice_pts = [Vector((0, 0, z)) for z in (0.525, 0.575, 0.635, 0.678, 0.706, 0.722)]
    bodice_rads = [(0.092, 0.108), (0.094, 0.112), (0.094, 0.118), (0.086, 0.116), (0.072, 0.092), (0.050, 0.056)]
    add_tube_along_curve(bm, bodice_pts, bodice_rads, segs=28, mat_idx=0)

    # 2) Flat Two-Flap Scalloped Peter-Pan Collar hugging shoulders cleanly!
    for side in (-1, 1):
        c_rows, c_cols = 5, 11
        cgrid = []
        for r in range(c_rows):
            vr = r / (c_rows - 1)
            row = []
            for c in range(c_cols):
                vc = c / (c_cols - 1)
                ang = side * (0.14 + vc * (math.pi - 0.24))
                scallop = 0.004 * abs(math.sin(vc * math.pi * 5.0)) * vr
                rx_c = 0.054 + (0.044 + scallop) * vr * (0.78 + 0.22 * math.sin(vc * math.pi))
                ry_c = 0.050 + (0.042 + scallop) * vr
                z_c = 0.726 - 0.020 * (vr ** 1.15) - 0.008 * math.cos(ang) * vr
                row.append(bm.verts.new(Vector((math.sin(ang) * rx_c, -math.cos(ang) * ry_c, z_c))))
            cgrid.append(row)
        for r in range(c_rows - 1):
            for c in range(c_cols - 1):
                if side > 0:
                    f = bm.faces.new((cgrid[r][c], cgrid[r + 1][c], cgrid[r + 1][c + 1], cgrid[r][c + 1]))
                else:
                    f = bm.faces.new((cgrid[r][c], cgrid[r][c + 1], cgrid[r + 1][c + 1], cgrid[r + 1][c]))
                f.material_index = 0

    # 3) SLOPED GATHERED TEARDROP PUFF SLEEVES (NOT giant smooth balls! — exact Image 2 reference!)
    # Sleek sloping shoulder seam -> softly pleated expanding lower puff -> cinched tight with gathers into ruffled cuff!
    for side in (-1, 1):
        sh_in = Vector((side * 0.080, 0.002, 0.692))
        sh    = Vector((side * 0.114, 0.002, 0.674))
        el    = Vector((side * 0.188, 0.006, 0.552))
        wr    = Vector((side * 0.236, -0.006, 0.452))
        arm_dir = (el - sh).normalized()
        arm_rot = arm_dir.to_track_quat('-Z', 'Y').to_matrix()

        s_rings = []
        v_steps = 18
        u_segs = 36
        cap_pole = bm.verts.new(sh_in)
        # Smooth downward-sloping shoulder transition (slim & natural, ZERO giant horizontal bulge!)
        for t_cap, r_cap, z_off in [(0.35, 0.026, 0.004), (0.72, 0.042, 0.002)]:
            c_cap = sh_in.lerp(sh, t_cap) + Vector((0, 0, z_off))
            ring = []
            for iu in range(u_segs):
                ang = 2.0 * math.pi * iu / u_segs
                fold = 1.0 + 0.045 * math.cos(ang * 8.0) * t_cap
                ring.append(bm.verts.new(c_cap + arm_rot @ Vector((math.cos(ang) * r_cap * fold, math.sin(ang) * r_cap * 0.92 * fold, 0.0))))
            s_rings.append(ring)

        for iv in range(v_steps + 1):
            t = iv / v_steps
            center = sh.lerp(el, t * 0.90)
            # Teardrop puff silhouette: slim at top shoulder (0.046), fullest at LOWER half t~0.62 (0.068), sharply cinched at elbow (0.036)!
            bell = math.sin((t ** 1.25) * math.pi)
            r_base = 0.045 + 0.025 * bell
            if t > 0.72:
                r_base *= (1.0 - 0.38 * ((t - 0.72) / 0.28) ** 1.1)
            # Pronounced sculpted radial cloth gathers near BOTH shoulder cap AND lower elbow cinch!
            gather_amp = 0.075 * (0.55 + 0.65 * math.exp(-((t - 0.15) / 0.20) ** 2) + 0.85 * math.exp(-((t - 0.82) / 0.16) ** 2))
            ring = []
            for iu in range(u_segs):
                ang = 2.0 * math.pi * iu / u_segs
                # Organic asymmetric cloth folds (8 main gathers + 16 fine ripples)
                gather = 1.0 + gather_amp * (0.72 * math.cos(ang * 8.0 + 0.3 * t) + 0.28 * math.sin(ang * 13.0))
                lv = Vector((math.cos(ang) * r_base * gather, math.sin(ang) * r_base * gather, 0.0))
                ring.append(bm.verts.new(center + arm_rot @ lv))
            s_rings.append(ring)

        for iu in range(u_segs):
            iun = (iu + 1) % u_segs
            f = bm.faces.new((cap_pole, s_rings[0][iun], s_rings[0][iu]))
            f.material_index = 0
        for iv in range(len(s_rings) - 1):
            for iu in range(u_segs):
                iun = (iu + 1) % u_segs
                f = bm.faces.new((s_rings[iv][iu], s_rings[iv][iun], s_rings[iv + 1][iun], s_rings[iv + 1][iu]))
                f.material_index = 0

        # Delicate scalloped white ruffled elbow cuff hugging upper arm cleanly!
        cuff_c = sh.lerp(el, 0.92)
        cuff_rings = []
        for iv, (dz, rad_m, wave_a) in enumerate([(0.004, 0.038, 0.002), (-0.011, 0.049, 0.007), (-0.023, 0.056, 0.011)]):
            ring = []
            for iu in range(u_segs):
                ang = 2.0 * math.pi * iu / u_segs
                sc = (abs(math.sin(ang * 5.0))) ** 0.7
                w_rad = rad_m + wave_a * sc
                w_z = dz - 0.004 * sc * (iv / 2.0)
                ring.append(bm.verts.new(cuff_c + arm_rot @ Vector((math.cos(ang) * w_rad, math.sin(ang) * w_rad, w_z))))
            cuff_rings.append(ring)
        for iv in range(len(cuff_rings) - 1):
            for iu in range(u_segs):
                iun = (iu + 1) % u_segs
                f = bm.faces.new((cuff_rings[iv][iu], cuff_rings[iv][iun], cuff_rings[iv + 1][iun], cuff_rings[iv + 1][iu]))
                f.material_index = 0

        # Soft plush 8-scallop wrist cuff sitting snugly AT the wrist right above hand!
        f_dir = (wr - el).normalized()
        f_rot = f_dir.to_track_quat('-Z', 'Y').to_matrix()
        wc_center = wr + f_dir * 0.006
        wc_u, wc_v = 32, 12
        wc_grid = []
        for iu in range(wc_u):
            u = 2.0 * math.pi * iu / wc_u
            scallop = 1.0 + 0.14 * abs(math.sin(u * 4.0))
            row = []
            for iv in range(wc_v):
                v = 2.0 * math.pi * iv / wc_v
                rr = 0.0295 + math.cos(v) * 0.0095 * scallop
                zz = math.sin(v) * 0.0145 * (0.90 + 0.10 * scallop)
                row.append(bm.verts.new(wc_center + f_rot @ Vector((math.cos(u) * rr, math.sin(u) * rr, zz))))
            wc_grid.append(row)
        for iu in range(wc_u):
            iun = (iu + 1) % wc_u
            for iv in range(wc_v):
                ivn = (iv + 1) % wc_v
                f = bm.faces.new((wc_grid[iu][iv], wc_grid[iun][iv], wc_grid[iun][ivn], wc_grid[iu][ivn]))
                f.material_index = 0

    blouse_obj = finalize_mesh("Mesh_Blouse", bm, col, [mats["white_cloth"]], smooth=True)
    sol = blouse_obj.modifiers.new("CuffThick", 'SOLIDIFY')
    sol.thickness = 0.0032
    bpy.ops.object.select_all(action='DESELECT')
    blouse_obj.select_set(True)
    bpy.context.view_layer.objects.active = blouse_obj
    bpy.ops.object.modifier_apply(modifier="CuffThick")
    smart_uv_fallback(blouse_obj)

    # 4) Tailored Red Collar Ribbon Bow + Circular Gold Center Brooch + Crisp Flat Ribbon Tails!
    rbm = bmesh.new()
    bow_c = Vector((0.0, -0.100, 0.684))
    br = bmesh.new()
    bmesh.ops.create_uvsphere(br, u_segments=16, v_segments=12, radius=1.0)
    for v in br.verts:
        v.co = bow_c + Vector((v.co.x * 0.0155, -0.008 + v.co.y * 0.0075, v.co.z * 0.0155))
    _merge_bm(rbm, br, 1)

    for side in (-1, 1):
        pts, rads = [], []
        for i in range(17):
            u = i / 16.0 * 2.0 * math.pi
            lx = side * (0.006 + 0.039 * (0.5 - 0.5 * math.cos(u)))
            lz = 0.019 * math.sin(u) * (0.45 + 0.55 * (0.5 - 0.5 * math.cos(u)))
            ly = -0.010 * math.sin(u * 0.5) - 0.002 * math.cos(u)
            pts.append(bow_c + Vector((lx, ly, lz)))
            pinch = 0.42 + 0.58 * math.sin(u * 0.5)
            rads.append((0.0065 * pinch, 0.0135 * pinch))
        add_tube_along_curve(rbm, pts, rads, segs=10, mat_idx=0, cap_start=False, cap_end=False)
        t_pts, t_rads = [], []
        for i in range(9):
            t = i / 8.0
            tx = side * (0.008 + 0.024 * t)
            tz = -0.008 - 0.052 * t
            ty = -0.006 - 0.003 * t
            t_pts.append(bow_c + Vector((tx, ty, tz)))
            t_rads.append((0.0032, 0.0095 + 0.0055 * t))
        add_tube_along_curve(rbm, t_pts, t_rads, segs=8, mat_idx=0, cap_start=True, cap_end=True)

    neck_bow_obj = finalize_mesh("Mesh_Neck_Bow", rbm, col, [mats["red_bow"], mats["gold"]], smooth=True)
    smart_uv_fallback(neck_bow_obj)
    return blouse_obj, neck_bow_obj


# ---------------------------------------------------------------------------
# 6. DEEPLY PLEATED SKIRT, PETTICOAT, DELICATE LACE APRON, EXACT BODICE & VOLUME BACK BOW
# ---------------------------------------------------------------------------
def build_skirt_apron_pinafore(col, mats):
    # A) Crimson-Pink Subtle-Plaid DEEPLY Pleated Flared Skirt (18 crisp 3D pleats!)
    sbm = bmesh.new()
    suv = sbm.loops.layers.uv.new("UVMap")
    u_segs = 90  # 18 crisp pleats x 5 verts/pleat!
    v_steps = 14
    rings = []
    for iv in range(v_steps + 1):
        t = iv / v_steps
        z = 0.542 - t * 0.208
        rx = 0.118 + 0.096 * (t ** 0.84)
        ry = 0.102 + 0.088 * (t ** 0.84)
        # Deeper crisp 3D pleats so folds read unmistakably in both clay & rendered view!
        pleat_amp = 0.0165 * (t ** 0.70)
        ring = []
        for iu in range(u_segs):
            ang = 2.0 * math.pi * iu / u_segs
            pleat = math.cos(18.0 * ang) * pleat_amp
            ring.append(sbm.verts.new(Vector((math.sin(ang) * (rx + pleat), -math.cos(ang) * (ry + pleat), z))))
        rings.append(ring)
    for iv in range(v_steps):
        v0, v1 = iv / v_steps, (iv + 1) / v_steps
        for iu in range(u_segs):
            iun = (iu + 1) % u_segs
            f = sbm.faces.new((rings[iv][iu], rings[iv + 1][iu], rings[iv + 1][iun], rings[iv][iun]))
            f.material_index = 0
            u0, u1 = iu / u_segs, (iu + 1) / u_segs
            for loop, uv in zip(f.loops, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]):
                loop[suv].uv = uv
    skirt_obj = finalize_mesh("Mesh_Skirt_Plaid", sbm, col, [mats["plaid_skirt"]], smooth=True)
    sol = skirt_obj.modifiers.new("SkirtThick", 'SOLIDIFY')
    sol.thickness = 0.007
    bpy.ops.object.select_all(action='DESELECT')
    skirt_obj.select_set(True)
    bpy.context.view_layer.objects.active = skirt_obj
    bpy.ops.object.modifier_apply(modifier="SkirtThick")

    # B) Plush Rounded Scalloped White Petticoat Hem (Z = 0.296..0.348)
    pbm = bmesh.new()
    u_segs = 120
    rings = []
    for z, rx, ry, wave_r, wave_z in [
        (0.352, 0.188, 0.168, 0.000, 0.000),
        (0.328, 0.214, 0.194, 0.009, 0.004),
        (0.305, 0.222, 0.202, 0.015, 0.010),
        (0.298, 0.206, 0.188, 0.008, 0.006),
    ]:
        ring = []
        for iu in range(u_segs):
            ang = 2.0 * math.pi * iu / u_segs
            sc = (abs(math.sin(ang * 10.0))) ** 0.65
            ring.append(pbm.verts.new(Vector((math.sin(ang) * (rx + wave_r * sc), -math.cos(ang) * (ry + wave_r * sc), z - wave_z * sc))))
        rings.append(ring)
    for iv in range(len(rings) - 1):
        for iu in range(u_segs):
            iun = (iu + 1) % u_segs
            f = pbm.faces.new((rings[iv][iu], rings[iv + 1][iu], rings[iv + 1][iun], rings[iv][iun]))
            f.material_index = 0
    petti_obj = finalize_mesh("Mesh_Skirt_Petticoat", pbm, col, [mats["white_cloth"]], smooth=True)
    sol = petti_obj.modifiers.new("PettiThick", 'SOLIDIFY')
    sol.thickness = 0.006
    bpy.ops.object.select_all(action='DESELECT')
    petti_obj.select_set(True)
    bpy.context.view_layer.objects.active = petti_obj
    bpy.ops.object.modifier_apply(modifier="PettiThick")
    smart_uv_fallback(petti_obj)

    # C) Curved Front Pink Apron hugging skirt + DELICATE THIN SCALLOPED WHITE LACE RUFFLE (NOT chunky tube!)
    abm = bmesh.new()
    auv = abm.loops.layers.uv.new("UVMap")
    rows, cols = 14, 18
    grid = []
    for r in range(rows):
        vr = r / (rows - 1)
        row = []
        for c in range(cols):
            vc = (c / (cols - 1)) * 2.0 - 1.0
            corner_round = math.sqrt(max(0.18, 1.0 - max(0.0, (vr - 0.55) / 0.45) ** 2 * (vc * vc) * 0.48))
            ang = vc * 0.66 * corner_round
            z = 0.530 - vr * 0.185 * (0.86 + 0.14 * math.cos(vc * math.pi * 0.5))
            t_sk = (0.542 - z) / 0.208
            rx = 0.118 + 0.096 * (t_sk ** 0.84) + 0.021
            ry = 0.102 + 0.088 * (t_sk ** 0.84) + 0.021
            row.append(abm.verts.new(Vector((math.sin(ang) * rx, -math.cos(ang) * ry, z))))
        grid.append(row)
    for r in range(rows - 1):
        for c in range(cols - 1):
            f = abm.faces.new((grid[r][c], grid[r + 1][c], grid[r + 1][c + 1], grid[r][c + 1]))
            f.material_index = 0
            u0, u1 = c / (cols - 1), (c + 1) / (cols - 1)
            v0, v1 = 1.0 - r / (rows - 1), 1.0 - (r + 1) / (rows - 1)
            for loop, uv in zip(f.loops, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]):
                loop[auv].uv = uv

    # Delicate flat scalloped lace skirt edging around apron perimeter (22 crisp dainty white scallops!)
    border_pts = [grid[r][0].co.copy() for r in range(rows)]
    border_pts += [grid[rows - 1][c].co.copy() for c in range(1, cols)]
    border_pts += [grid[r][cols - 1].co.copy() for r in range(rows - 2, -1, -1)]
    # Subdivide border densely so lace scallops are crisp & silky!
    dense_b = []
    for i in range(len(border_pts) - 1):
        for k in range(3):
            dense_b.append(border_pts[i].lerp(border_pts[i + 1], k / 3.0))
    dense_b.append(border_pts[-1])

    in_ring, out_ring = [], []
    n_b = len(dense_b)
    for idx, p in enumerate(dense_b):
        t = idx / max(1, n_b - 1)
        # Tangent along apron border + outward skirt-plane normal
        p_prev = dense_b[max(0, idx - 1)]
        p_next = dense_b[min(n_b - 1, idx + 1)]
        tang = (p_next - p_prev).normalized()
        surf_n = Vector((p.x, p.y, -0.02)).normalized()
        out_edge = tang.cross(surf_n).normalized()
        if out_edge.dot(Vector((p.x, 0.0, p.z - 0.48))) < 0:
            out_edge = -out_edge
        sc = (abs(math.sin(t * math.pi * 17.0))) ** 0.60
        flute = 0.003 * math.sin(t * math.pi * 34.0)
        p_in = p - out_edge * 0.002 + surf_n * 0.001
        p_out = p + out_edge * (0.009 + 0.010 * sc) + surf_n * (0.002 + flute)
        in_ring.append(abm.verts.new(p_in))
        out_ring.append(abm.verts.new(p_out))
    for i in range(n_b - 1):
        f = abm.faces.new((in_ring[i], out_ring[i], out_ring[i + 1], in_ring[i + 1]))
        f.material_index = 1
        for loop in f.loops:
            loop[auv].uv = (0.05, 0.05)

    apron_obj = finalize_mesh("Mesh_Apron", abm, col, [mats["apron"], mats["white_cloth"]], smooth=True)
    sol = apron_obj.modifiers.new("ApronThick", 'SOLIDIFY')
    sol.thickness = 0.0035
    bpy.ops.object.select_all(action='DESELECT')
    apron_obj.select_set(True)
    bpy.context.view_layer.objects.active = apron_obj
    bpy.ops.object.modifier_apply(modifier="ApronThick")

    # D) EXACT TARGET BODICE LAYOUT (`7f6c2762.jpg`):
    #    Lower pink bib (Z=0.54..0.595) + 1st gold button on white chest (Z=0.625) + 2nd gold button on bib (Z=0.590)
    #    + Berry-pink upper straps -> Gold rectangular buckles (Z=0.642) -> Soft-pink lower straps + Back X-straps!
    pbm = bmesh.new()
    bib_rows, bib_cols = 5, 8
    bgrid = []
    for r in range(bib_rows):
        vr = r / (bib_rows - 1)
        row = []
        for c in range(bib_cols):
            vc = (c / (bib_cols - 1)) * 2.0 - 1.0
            ang = vc * 0.48
            z = 0.598 - vr * 0.062  # matches exact lower pink bib height in target reference!
            rx = 0.118
            ry = 0.098
            row.append(pbm.verts.new(Vector((math.sin(ang) * rx, -math.cos(ang) * ry, z))))
        bgrid.append(row)
    for r in range(bib_rows - 1):
        for c in range(bib_cols - 1):
            f = pbm.faces.new((bgrid[r][c], bgrid[r + 1][c], bgrid[r + 1][c + 1], bgrid[r][c + 1]))
            f.material_index = 0
    bmesh.ops.solidify(pbm, geom=list(pbm.faces), thickness=0.005)

    # 2 cute golden buttons: top one on white blouse placket (Z=0.628), bottom one on pink bib edge (Z=0.592)!
    for bz, by in [(0.628, -0.097), (0.592, -0.104)]:
        btn = bmesh.new()
        bmesh.ops.create_uvsphere(btn, u_segments=12, v_segments=8, radius=1.0)
        for v in btn.verts:
            v.co = Vector((v.co.x * 0.0105, by + v.co.y * 0.0055, bz + v.co.z * 0.0105))
        _merge_bm(pbm, btn, 1)

    for side in (-1, 1):
        # Upper richer berry-pink shoulder strap (front chest buckle -> over shoulder -> back criss-cross!)
        upper_pts = [
            Vector((side * 0.064, -0.099, 0.640)),
            Vector((side * 0.074, -0.078, 0.692)),
            Vector((side * 0.080,  0.000, 0.708)),
            Vector((side * 0.070,  0.078, 0.688)),
            Vector((side * 0.025,  0.100 + (0.005 if side > 0 else 0.0), 0.635)),
            Vector((-side * 0.025, 0.101 + (0.005 if side > 0 else 0.0), 0.590)),
            Vector((-side * 0.064, 0.099, 0.538)),
        ]
        add_tube_along_curve(pbm, upper_pts, (0.005, 0.013), segs=8, mat_idx=2)

        # Lower soft-pink front strap from gold buckle down to waist belt!
        lower_pts = [
            Vector((side * 0.062, -0.101, 0.538)),
            Vector((side * 0.063, -0.101, 0.590)),
            Vector((side * 0.064, -0.100, 0.640)),
        ]
        add_tube_along_curve(pbm, lower_pts, (0.0055, 0.0135), segs=8, mat_idx=0)

        # Crisp hollow-frame golden buckle + rounded gold stud at Z=0.640!
        bk = bmesh.new()
        bmesh.ops.create_cube(bk, size=1.0)
        for v in bk.verts:
            v.co = Vector((side * 0.064 + v.co.x * 0.025, -0.105 + v.co.y * 0.008, 0.642 + v.co.z * 0.022))
        bmesh.ops.bevel(bk, geom=list(bk.edges), offset=0.003, segments=2, affect='EDGES')
        _merge_bm(pbm, bk, 1)
        b_dot = bmesh.new()
        bmesh.ops.create_uvsphere(b_dot, u_segments=10, v_segments=8, radius=1.0)
        for v in b_dot.verts:
            v.co = Vector((side * 0.064 + v.co.x * 0.009, -0.110 + v.co.y * 0.0055, 0.633 + v.co.z * 0.009))
        _merge_bm(pbm, b_dot, 1)

    pinafore_obj = finalize_mesh("Mesh_Pinafore_Straps", pbm, col, [mats["pinafore_pink"], mats["gold"], mats["strap_berry"]], smooth=True)
    smart_uv_fallback(pinafore_obj)

    # E) VOLUMINOUS SCULPTED BACK WAIST BOW (pinched center knot + pleated plush loops + rippling silk tails!)
    bbow_bm = bmesh.new()
    add_voluminous_bow(
        bbow_bm, Vector((0.0, 0.128, 0.526)),
        Euler((math.radians(-14.0), 0.0, math.radians(180.0)), 'XYZ'),
        scale=2.05, mat_idx=0, tail_len=0.0
    )
    # Two wide, gently rippling silk ribbon tails draping over back of plaid skirt down to Z=0.340!
    for side in (-1, 1):
        rows_t, cols_t = 14, 7
        tgrid = []
        for r in range(rows_t):
            vr = r / (rows_t - 1)
            pz = 0.516 - 0.175 * vr
            t_sk = (0.542 - pz) / 0.208
            base_y = 0.102 + 0.088 * (t_sk ** 0.84) + 0.032 + 0.010 * math.sin(vr * math.pi)
            cx = side * (0.024 + 0.056 * (vr ** 1.05))
            half_w = 0.014 + 0.022 * vr
            row = []
            for c in range(cols_t):
                vc = (c / (cols_t - 1)) * 2.0 - 1.0
                ripple = 0.005 * math.cos(vc * math.pi) + 0.004 * math.sin(vr * math.pi * 2.0 + vc * 2.0)
                px = cx + vc * half_w
                py = base_y + ripple
                # V-notch swallowtail cut at bottom of ribbon? Target has clean diagonal tail end!
                z_end = pz - (0.008 * vc * side if vr > 0.85 else 0.0)
                row.append(bbow_bm.verts.new(Vector((px, py, z_end))))
            tgrid.append(row)
        for r in range(rows_t - 1):
            for c in range(cols_t - 1):
                f = bbow_bm.faces.new((tgrid[r][c], tgrid[r + 1][c], tgrid[r + 1][c + 1], tgrid[r][c + 1]))
                f.material_index = 0
    bmesh.ops.solidify(bbow_bm, geom=[f for f in bbow_bm.faces if len(f.verts) == 4], thickness=0.0055)
    back_bow_obj = finalize_mesh("Mesh_Back_Bow", bbow_bm, col, [mats["pinafore_pink"]], smooth=True)
    smart_uv_fallback(back_bow_obj)
    return skirt_obj, petti_obj, apron_obj, pinafore_obj, back_bow_obj


# ---------------------------------------------------------------------------
# 7. BROWN LEATHER WAIST BELT + TAILORED BEVELED HIP SATCHEL POUCHES
# ---------------------------------------------------------------------------
def build_belt_and_pouches(col, mats):
    bm = bmesh.new()
    u_segs = 44
    belt_pts = [Vector((math.sin(2.0 * math.pi * iu / u_segs) * 0.136, -math.cos(2.0 * math.pi * iu / u_segs) * 0.120, 0.536)) for iu in range(u_segs)]
    add_tube_along_curve(bm, belt_pts, (0.012, 0.017), segs=12, mat_idx=0, closed_loop=True)

    # Neat rounded brass belt buckles/studs (sleeker proportions matching target!)
    for ang_deg, r_s in [(-26, 0.013), (0, 0.012), (26, 0.013)]:
        ang = math.radians(ang_deg)
        stud = bmesh.new()
        bmesh.ops.create_uvsphere(stud, u_segments=14, v_segments=10, radius=1.0)
        for v in stud.verts:
            v.co = Vector((
                math.sin(ang) * 0.141 + v.co.x * r_s,
                -math.cos(ang) * 0.126 + v.co.y * (r_s * 0.60),
                0.536 + v.co.z * r_s,
            ))
        _merge_bm(bm, stud, 1)

    for side in (-1, 1):
        p_center = Vector((side * 0.156, -0.024, 0.476))
        p_rot = Euler((math.radians(8.0), math.radians(-side * 16.0), math.radians(side * 66.0)), 'XYZ').to_matrix()

        pb = bmesh.new()
        bmesh.ops.create_cube(pb, size=1.0)
        for v in pb.verts:
            bot_w = 1.10 if v.co.z < 0 else 0.94
            v.co = Vector((v.co.x * 0.068 * bot_w, v.co.y * 0.042 * bot_w, v.co.z * 0.074))
        bmesh.ops.bevel(pb, geom=list(pb.edges), offset=0.011, segments=3, affect='EDGES')
        for v in pb.verts:
            v.co = p_center + p_rot @ v.co
        _merge_bm(bm, pb, 0)

        fl = bmesh.new()
        bmesh.ops.create_cube(fl, size=1.0)
        for v in fl.verts:
            v.co = Vector((v.co.x * 0.072, -0.012 + v.co.y * 0.032, 0.020 + v.co.z * 0.040))
        bmesh.ops.bevel(fl, geom=list(fl.edges), offset=0.008, segments=2, affect='EDGES')
        for v in fl.verts:
            v.co = p_center + p_rot @ v.co
        _merge_bm(bm, fl, 0)

        # Gold clasp tab on satchel front
        cl = bmesh.new()
        bmesh.ops.create_cube(cl, size=1.0)
        for v in cl.verts:
            v.co = Vector((v.co.x * 0.016, -0.029 + v.co.y * 0.008, 0.006 + v.co.z * 0.023))
        bmesh.ops.bevel(cl, geom=list(cl.edges), offset=0.0025, segments=2, affect='EDGES')
        for v in cl.verts:
            v.co = p_center + p_rot @ v.co
        _merge_bm(bm, cl, 1)

        st = bmesh.new()
        bmesh.ops.create_cube(st, size=1.0)
        for v in st.verts:
            v.co = p_center + p_rot @ Vector((v.co.x * 0.022, 0.006 + v.co.y * 0.015, 0.048 + v.co.z * 0.032))
        _merge_bm(bm, st, 0)

    belt_obj = finalize_mesh("Mesh_Belt_Pouches", bm, col, [mats["leather"], mats["gold"]], smooth=True)
    smart_uv_fallback(belt_obj)
    return belt_obj


# ---------------------------------------------------------------------------
# 8. CHUNKY BROWN FANTASY BOOTS + FLUFFY CREAM FUR CUFFS + BUCKLED ANKLE STRAPS
# ---------------------------------------------------------------------------
def build_boots(col, mats):
    bm = bmesh.new()
    for side in (-1, 1):
        cx = side * 0.072

        sole = bmesh.new()
        bmesh.ops.create_uvsphere(sole, u_segments=24, v_segments=14, radius=1.0)
        for v in sole.verts:
            sx = v.co.x * 0.056
            sy = v.co.y * 0.086 - 0.020
            sz = (v.co.z + 1.0) * 0.016
            if v.co.z < -0.55:
                sz = 0.0
            v.co = Vector((cx + sx, sy, sz))
        _merge_bm(bm, sole, 1)

        vamp = bmesh.new()
        bmesh.ops.create_uvsphere(vamp, u_segments=24, v_segments=16, radius=1.0)
        for v in vamp.verts:
            sx = v.co.x * 0.054
            sy = v.co.y * 0.082 - 0.020
            sz = 0.024 + (v.co.z + 1.0) * 0.032
            if v.co.y < 0:
                sz *= (1.0 - 0.10 * (-v.co.y))
            if v.co.z < -0.6:
                sz = 0.020
            v.co = Vector((cx + sx, sy, sz))
        _merge_bm(bm, vamp, 0)

        shaft_pts = [Vector((cx, 0.006, z)) for z in (0.055, 0.100, 0.145, 0.180)]
        shaft_rads = [(0.054, 0.050), (0.052, 0.049), (0.056, 0.054), (0.059, 0.058)]
        add_tube_along_curve(bm, shaft_pts, shaft_rads, segs=20, mat_idx=0)

        strap_pts = [Vector((cx + math.sin(2.0 * math.pi * iu / 24) * 0.054, 0.006 - math.cos(2.0 * math.pi * iu / 24) * 0.056, 0.116)) for iu in range(24)]
        add_tube_along_curve(bm, strap_pts, (0.008, 0.011), segs=8, mat_idx=0, closed_loop=True)

        bk = bmesh.new()
        bmesh.ops.create_cube(bk, size=1.0)
        ang_b = side * math.radians(38.0)
        b_rot = Euler((0.0, 0.0, -ang_b), 'XYZ').to_matrix()
        b_pos = Vector((cx + math.sin(ang_b) * 0.059, 0.006 - math.cos(ang_b) * 0.061, 0.116))
        for v in bk.verts:
            v.co = b_pos + b_rot @ Vector((v.co.x * 0.025, v.co.y * 0.010, v.co.z * 0.024))
        bmesh.ops.bevel(bk, geom=list(bk.edges), offset=0.0025, segments=2, affect='EDGES')
        _merge_bm(bm, bk, 2)

        u_segs, v_segs = 36, 14
        R_maj, R_min = 0.058, 0.022
        fur_grid = []
        for iu in range(u_segs):
            u = 2.0 * math.pi * iu / u_segs
            fluff = 1.0 + 0.18 * math.sin(u * 10.0) + 0.08 * math.cos(u * 17.0)
            row = []
            for iv in range(v_segs):
                v = 2.0 * math.pi * iv / v_segs
                r_local = R_min * fluff * (1.0 + 0.10 * math.sin(v * 3.0 + u * 5.0))
                rr = R_maj + math.cos(v) * r_local
                row.append(bm.verts.new(Vector((cx + math.sin(u) * rr, 0.006 - math.cos(u) * rr, 0.192 + math.sin(v) * r_local * 0.95 + 0.004 * math.cos(u * 10.0)))))
            fur_grid.append(row)
        for iu in range(u_segs):
            iun = (iu + 1) % u_segs
            for iv in range(v_segs):
                ivn = (iv + 1) % v_segs
                f = bm.faces.new((fur_grid[iu][iv], fur_grid[iun][iv], fur_grid[iun][ivn], fur_grid[iu][ivn]))
                f.material_index = 3

    boots_obj = finalize_mesh("Mesh_Boots", bm, col, [mats["leather"], mats["boot_sole"], mats["gold"], mats["cream_fur"]], smooth=True)
    smart_uv_fallback(boots_obj)
    return boots_obj


def build_all():
    col = get_or_create_collection("01_Shopkeeper_Character")
    clear_character_objects()
    mats = build_materials()

    head_obj, eyes_obj = build_head_and_face(col, mats)
    beret_obj, roses_obj, ruffle_obj = build_beret_and_roses(col, mats)
    hair_head_obj, braids_obj, hair_bows_obj = build_hair_and_braids(col, mats)
    body_obj, arms_obj = build_body_skin(col, mats)
    blouse_obj, neck_bow_obj = build_blouse_and_bow(col, mats)
    skirt_obj, petti_obj, apron_obj, pinafore_obj, back_bow_obj = build_skirt_apron_pinafore(col, mats)
    belt_obj = build_belt_and_pouches(col, mats)
    boots_obj = build_boots(col, mats)

    all_objs = [
        head_obj, eyes_obj, beret_obj, roses_obj, ruffle_obj,
        hair_head_obj, braids_obj, hair_bows_obj,
        body_obj, arms_obj, blouse_obj, neck_bow_obj,
        skirt_obj, petti_obj, apron_obj, pinafore_obj, back_bow_obj,
        belt_obj, boots_obj,
    ]
    for o in all_objs:
        o.data.calc_loop_triangles()
    total_tris = sum(len(o.data.loop_triangles) for o in all_objs)
    min_z = min((o.matrix_world @ Vector(b)).z for o in all_objs for b in o.bound_box)
    max_z = max((o.matrix_world @ Vector(b)).z for o in all_objs for b in o.bound_box)
    print(f"BUILT MASTER v2 ({len(all_objs)} meshes) | Total tris: {total_tris:,} | Z=[{min_z:.4f}, {max_z:.4f}] (height={max_z - min_z:.4f}m)")
    return all_objs


if __name__ == "__main__":
    build_all()
