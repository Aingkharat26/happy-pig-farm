"""
High-craft 3D modeling script for HappyPigFarm_Shopkeeper in Blender 5.3.
Builds every part silhouette-matched to Ref_Front & Ref_Side (height = 1.20m, Z=0..1.20):
- Chibi head with anime custom normals (DATA_TRANSFER), sparkling amber-brown eyes,
  lashes/brows, happy open smile, unified Blink & Smile_Wide shape keys
- Continuous cream beret dome from crown to nape (zero hair poke-through), stitched rim,
  front piggy embroidery, sculpted multi-petal pink roses & leaves
- Layered crescent-profile pink bangs, back nape hair strictly under beret, 3-strand
  intertwined helical twin braids with upper & lower pink bows + curled tail tips
- White puff-sleeve blouse with ruffled elbow cuffs, red neck bow + gold clasp,
  white wrist cuffs, Voxel-smoothed continuous arms & 5-finger hands
- Pink pinafore straps + gold chest buckles + criss-cross back straps + large back waist
  bow with flowing ribbon tails
- Crimson-pink plaid pleated skirt + continuous sinusoidal white ruffled petticoat hem
- Pink scalloped front apron with embroidered piggy + golden laurel wreath
- Brown leather waist belt + gold buckle + two SubD-beveled hip satchel pouches
- Chunky brown fantasy boots with fluffy cream fur cuffs & buckled ankle straps (Z=0.00)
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


def make_stylized_mat(name, base_color=None, tex_file=None, roughness=0.52,
                      metallic=0.0, coat=0.0, rim_color=None, rim_strength=0.14):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.35 if metallic < 0.5 else 0.65

    if tex_file:
        tex = nodes.new("ShaderNodeTexImage")
        tex.location = (-360, 80)
        tex.image = load_tex(tex_file)
        tex.extension = 'REPEAT'
        color_socket = tex.outputs["Color"]
    else:
        rgb = nodes.new("ShaderNodeRGB")
        rgb.location = (-360, 80)
        rgb.outputs[0].default_value = (*base_color, 1.0)
        color_socket = rgb.outputs[0]

    # Subtle stylized anime Fresnel rim warmth (never washes out silhouette)
    if rim_color and rim_strength > 0.0:
        lw = nodes.new("ShaderNodeLayerWeight")
        lw.location = (-360, -180)
        lw.inputs["Blend"].default_value = 0.25
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.location = (-160, -180)
        ramp.color_ramp.elements[0].position = 0.45
        ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
        ramp.color_ramp.elements[1].position = 0.92
        ramp.color_ramp.elements[1].color = (rim_strength, rim_strength, rim_strength, 1)
        links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

        mix = nodes.new("ShaderNodeMix")
        mix.data_type = 'RGBA'
        mix.blend_type = 'SCREEN'
        mix.location = (-10, 60)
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
    mats["skin_face"] = make_stylized_mat("M_Skin_Face", tex_file="T_Shopkeeper_Face.png", roughness=0.48, rim_color=(1.0, 0.80, 0.72), rim_strength=0.06)
    mats["skin_body"] = make_stylized_mat("M_Skin_Body", base_color=(0.98, 0.79, 0.69), roughness=0.48, rim_color=(1.0, 0.80, 0.72), rim_strength=0.06)
    mats["eye"] = make_stylized_mat("M_Eye_Amber", tex_file="T_Shopkeeper_Eye.png", roughness=0.06, coat=0.75, rim_strength=0.0)
    mats["dark_lash"] = make_stylized_mat("M_Dark_Lash", base_color=(0.09, 0.035, 0.025), roughness=0.38, rim_strength=0.0)
    mats["brow"] = make_stylized_mat("M_Brow", base_color=(0.24, 0.10, 0.06), roughness=0.45, rim_strength=0.0)
    mats["mouth_in"] = make_stylized_mat("M_Mouth_Inside", base_color=(0.64, 0.14, 0.18), roughness=0.52, rim_strength=0.0)
    mats["tongue"] = make_stylized_mat("M_Tongue", base_color=(0.95, 0.42, 0.48), roughness=0.45, rim_strength=0.0)
    mats["teeth"] = make_stylized_mat("M_Teeth", base_color=(0.99, 0.98, 0.96), roughness=0.25, rim_strength=0.0)
    mats["hair"] = make_stylized_mat("M_Hair_Pink", tex_file="T_Shopkeeper_Hair.png", roughness=0.28, coat=0.22, rim_color=(1.0, 0.70, 0.84), rim_strength=0.10)
    mats["bow_pink"] = make_stylized_mat("M_Bow_Pink", base_color=(0.92, 0.25, 0.48), roughness=0.46, rim_color=(1.0, 0.65, 0.78), rim_strength=0.08)
    mats["beret_dome"] = make_stylized_mat("M_Beret_Dome", tex_file="T_Shopkeeper_BeretDome.png", roughness=0.72, rim_color=(1.0, 0.94, 0.88), rim_strength=0.04)
    mats["beret_front"] = make_stylized_mat("M_Beret_Front", tex_file="T_Shopkeeper_Beret.png", roughness=0.68, rim_color=(1.0, 0.94, 0.88), rim_strength=0.03)
    mats["beret_ruffle"] = make_stylized_mat("M_Beret_Ruffle", base_color=(0.95, 0.66, 0.76), roughness=0.62, rim_color=(1.0, 0.84, 0.90), rim_strength=0.05)
    mats["rose_pink"] = make_stylized_mat("M_Rose_Pink", base_color=(0.92, 0.30, 0.46), roughness=0.46, rim_color=(1.0, 0.70, 0.78), rim_strength=0.08)
    mats["leaf_green"] = make_stylized_mat("M_Leaf_Green", base_color=(0.38, 0.58, 0.24), roughness=0.52, rim_color=(0.68, 0.82, 0.46), rim_strength=0.05)
    mats["white_cloth"] = make_stylized_mat("M_Blouse_White", base_color=(0.96, 0.94, 0.92), roughness=0.62, rim_color=(1.0, 0.98, 0.98), rim_strength=0.04)
    mats["red_bow"] = make_stylized_mat("M_Bow_Red", base_color=(0.76, 0.07, 0.11), roughness=0.42, rim_color=(1.0, 0.42, 0.42), rim_strength=0.06)
    mats["gold"] = make_stylized_mat("M_Gold_Brass", base_color=(0.90, 0.66, 0.22), roughness=0.22, metallic=0.88, rim_strength=0.0)
    mats["pinafore_pink"] = make_stylized_mat("M_Pinafore_Pink", base_color=(0.94, 0.45, 0.60), roughness=0.56, rim_color=(1.0, 0.74, 0.82), rim_strength=0.06)
    mats["apron"] = make_stylized_mat("M_Apron_Piggy", tex_file="T_Shopkeeper_Apron.png", roughness=0.60, rim_color=(1.0, 0.82, 0.86), rim_strength=0.04)
    mats["plaid_skirt"] = make_stylized_mat("M_Skirt_Plaid", tex_file="T_Shopkeeper_PlaidSkirt.png", roughness=0.62, rim_color=(1.0, 0.68, 0.76), rim_strength=0.05)
    mats["leather"] = make_stylized_mat("M_Leather_Brown", tex_file="T_Shopkeeper_Leather.png", roughness=0.42, coat=0.10, rim_color=(0.78, 0.50, 0.32), rim_strength=0.05)
    mats["boot_sole"] = make_stylized_mat("M_Boot_Sole", base_color=(0.22, 0.11, 0.06), roughness=0.58, rim_strength=0.0)
    mats["cream_fur"] = make_stylized_mat("M_Cream_Fur", tex_file="T_Shopkeeper_CreamFur.png", roughness=0.80, rim_color=(1.0, 0.95, 0.90), rim_strength=0.05)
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
    # Ensure UV layer exists
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    return obj


def smart_uv_fallback(obj):
    """Ensure every mesh has valid non-zero-area UVs."""
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')


# ---------------------------------------------------------------------------
# GEOMETRY HELPERS (high-craft sculpted primitives: ribbons, braids, bows, roses)
# ---------------------------------------------------------------------------
def add_tube_along_curve(bm, points, radii, segs=12, mat_idx=0, cap_start=True, cap_end=True,
                         cross_fn=None, uv_layer=None, closed_loop=False):
    """Loft a smooth tube or custom-profile ribbon along 3D curve points (supports seamless closed loops!)."""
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
            if cross_fn:
                cx, cy = cross_fn(ang, i / max(1, n - 1))
            else:
                cx, cy = math.cos(ang), math.sin(ang)
            if isinstance(r, tuple):
                rx, ry = r
            else:
                rx = ry = r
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
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for loop, uv in zip(f.loops, uvs):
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


def crescent_cross(ang, t):
    """Sculpted anime hair lock cross-section: plump convex front, gently cupped back."""
    x = math.cos(ang)
    y = math.sin(ang)
    # Pinch side edges slightly and cup the back (+y) inward
    if y < 0:
        y *= 0.65
    else:
        y = y * 0.25 - 0.22 * (1.0 - x * x)
    return x, y


def add_sculpted_bow(bm, center, rot_euler, scale=1.0, mat_idx=0, clasp_mat=None,
                     tail_len=0.055, tail_spread=0.025, uv_layer=None):
    """Create a plump sculpted 3D ribbon bow (center knot + 2 curved loops + 2 flared tails)."""
    M = Matrix.Translation(center) @ rot_euler.to_matrix().to_4x4() @ Matrix.Scale(scale, 4)

    # Center knot (pillowy rounded bead)
    knot_bm = bmesh.new()
    bmesh.ops.create_uvsphere(knot_bm, u_segments=12, v_segments=8, radius=1.0)
    for v in knot_bm.verts:
        v.co = M @ Vector((v.co.x * 0.014, v.co.y * 0.011, v.co.z * 0.014))
    _merge_bm(bm, knot_bm, clasp_mat if clasp_mat is not None else mat_idx)

    # Left & Right sculpted ribbon loops (figure-8 pinched ribbon tubes)
    for side in (-1, 1):
        pts = []
        rads = []
        steps = 16
        for i in range(steps + 1):
            u = i / steps * 2.0 * math.pi
            # Teardrop loop lying in XZ plane, curving forward (-Y) softly
            lx = side * (0.008 + 0.044 * (0.5 - 0.5 * math.cos(u)))
            lz = 0.024 * math.sin(u) * (0.45 + 0.55 * (0.5 - 0.5 * math.cos(u)))
            ly = -0.012 * math.sin(u * 0.5) - 0.004 * math.cos(u)
            pts.append(M @ Vector((lx, ly, lz)))
            pinch = 0.35 + 0.65 * math.sin(u * 0.5)
            rads.append((0.0075 * scale * pinch, 0.013 * scale * pinch))
        add_tube_along_curve(bm, pts, rads, segs=10, mat_idx=mat_idx, cap_start=False, cap_end=False, uv_layer=uv_layer)

    # Two flowing ribbon tails
    if tail_len > 0.005:
        for side in (-1, 1):
            pts = []
            rads = []
            steps = 10
            for i in range(steps + 1):
                t = i / steps
                lx = side * (0.009 + tail_spread * (t ** 1.15))
                lz = -0.008 - tail_len * t
                ly = -0.006 * math.sin(t * math.pi) + 0.008 * t * t
                pts.append(M @ Vector((lx, ly, lz)))
                w = (0.009 + 0.009 * t) * scale
                rads.append((0.0035 * scale, w))
            add_tube_along_curve(bm, pts, rads, segs=8, mat_idx=mat_idx, cap_start=True, cap_end=True, uv_layer=uv_layer)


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


def add_sculpted_rose(bm, center, normal_vec, scale=1.0, petal_mat=0, leaf_mat=1):
    """Sculpted multi-petal spiral rose with cupped overlapping petals + 2 tapered leaves."""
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

    # Tight plump sculpted spiral rose bud + 2 fuller overlapping outer rings (12 cupped petals!)
    rings_spec = [
        (3, 0.004, 0.015, 0.016, 0.22, 0.0),
        (4, 0.010, 0.022, 0.020, 0.48, 0.55),
        (5, 0.016, 0.028, 0.022, 0.78, 0.25),
    ]
    for count, rad, pw, ph, tilt, phase in rings_spec:
        for k in range(count):
            ang = phase + 2.0 * math.pi * k / count
            p_bm = bmesh.new()
            # Build cupped curved petal grid 5x4
            rows, cols = 4, 5
            grid = []
            for r in range(rows):
                vr = r / (rows - 1)
                row = []
                for c in range(cols):
                    vc = (c / (cols - 1)) * 2.0 - 1.0  # -1..1
                    # Teardrop width profile
                    w_fac = math.sin(vr * math.pi * 0.85 + 0.15)
                    px = vc * pw * 0.5 * w_fac
                    # Cup inward + gentle outer lip curl at tip
                    py = rad + vr * ph * math.sin(tilt) - 0.005 * (1.0 - vc * vc) * math.sin(vr * math.pi)
                    pz = vr * ph * math.cos(tilt) + 0.003 * (vr ** 2)
                    # Rotate around local Z by ang
                    ca, sa = math.cos(ang), math.sin(ang)
                    rx = px * ca - py * sa
                    ry = px * sa + py * ca
                    row.append(p_bm.verts.new(M @ Vector((rx, ry, pz))))
                grid.append(row)
            for r in range(rows - 1):
                for c in range(cols - 1):
                    p_bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
            # Give slight petal thickness
            bmesh.ops.solidify(p_bm, geom=list(p_bm.faces), thickness=0.0028 * scale)
            _merge_bm(bm, p_bm, petal_mat)

    # 2 sculpted green tapered leaves tucked beneath the rose
    for l_ang in (-2.35, -0.75):
        l_bm = bmesh.new()
        rows, cols = 5, 3
        grid = []
        for r in range(rows):
            vr = r / (rows - 1)
            row = []
            for c in range(cols):
                vc = (c / (cols - 1)) * 2.0 - 1.0
                w = 0.015 * math.sin(vr * math.pi)
                lx = vc * w
                ly = 0.018 + vr * 0.036
                lz = -0.002 + 0.004 * math.sin(vr * math.pi) - 0.002 * abs(vc)
                ca, sa = math.cos(l_ang), math.sin(l_ang)
                rx = lx * ca - ly * sa
                ry = lx * sa + ly * ca
                row.append(l_bm.verts.new(M @ Vector((rx, ry, lz))))
            grid.append(row)
        for r in range(rows - 1):
            for c in range(cols - 1):
                l_bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
        bmesh.ops.solidify(l_bm, geom=list(l_bm.faces), thickness=0.0024 * scale)
        _merge_bm(bm, l_bm, leaf_mat)


# ---------------------------------------------------------------------------
# 1. HEAD, EARS, EYES, LASHES/BROWS, MOUTH + SHAPE KEYS (Blink & Smile_Wide)
# ---------------------------------------------------------------------------
HEAD_CENTER = Vector((0.0, -0.005, 0.888))
HEAD_RX, HEAD_RY, HEAD_RZ = 0.194, 0.172, 0.160


def head_surface_point(nx, ny, nz):
    """
    Authentic chibi anime side-profile head sculpt matching reference Image 4:
    - Smooth curved forehead -> gentle concave nose-bridge sweep -> adorable upturned button nose
    - Soft philtrum & recessed smiling mouth -> cute rounded chin & chubby lower cheeks!
    """
    x = nx * HEAD_RX
    y = ny * HEAD_RY
    z = nz * HEAD_RZ

    cheek_zone = math.exp(-((nz + 0.30) / 0.36) ** 2)
    x *= (1.0 + 0.072 * cheek_zone)

    if ny < 0:
        f_front = (-ny) ** 1.25
        side_cheek = math.exp(-((abs(nx) - 0.42) / 0.34) ** 2) * cheek_zone
        y -= 0.012 * side_cheek * (-ny)

        # Gentle concave anime bridge/eye-line sweep at nz ~ -0.04
        bridge_dip = math.exp(-((nz + 0.04) / 0.24) ** 2) * math.exp(-(nx / 0.45) ** 2)
        y += 0.008 * bridge_dip * f_front

        # Soft baby-doll upturned chibi button nose at nz ~ -0.32 (smooth & round, NOT pointy!)
        nose_d2 = (nx / 0.175) ** 2 + ((nz + 0.32) / 0.145) ** 2
        y -= 0.015 * math.exp(-nose_d2 * 1.35) * f_front
        z += 0.003 * math.exp(-nose_d2 * 1.5) * f_front

        # Soft rounded chibi chin puff below mouth
        chin_puff = math.exp(-((nz + 0.78) / 0.20) ** 2) * math.exp(-(nx / 0.36) ** 2)
        y -= 0.006 * chin_puff * f_front

    if nz < -0.58:
        t = (-nz - 0.58) / 0.42
        x *= (1.0 - 0.14 * t * t)
        y *= (1.0 - 0.08 * t * t)
        z += 0.008 * t * t

    if ny < -0.30:
        for side in (-1, 1):
            ed2 = ((x - side * 0.078) / 0.056) ** 2 + ((z + 0.028) / 0.056) ** 2
            y += 0.017 * math.exp(-ed2 * 1.55) * (-ny)
        md2 = (x / 0.038) ** 2 + ((z + 0.102) / 0.025) ** 2
        y += 0.012 * math.exp(-md2 * 1.65) * (-ny)
    return HEAD_CENTER + Vector((x, y, z))


def head_outer_y_at(wx, wz):
    """Un-indented smooth front face surface Y at world (wx, wz) matching the anime profile!"""
    dz = (wz - HEAD_CENTER.z) / HEAD_RZ
    cheek_zone = math.exp(-((dz + 0.30) / 0.36) ** 2)
    rx_eff = HEAD_RX * (1.0 + 0.072 * cheek_zone)
    ry_eff = HEAD_RY
    if dz < -0.58:
        t = (-dz - 0.58) / 0.42
        rx_eff *= (1.0 - 0.14 * t * t)
        ry_eff *= (1.0 - 0.08 * t * t)
    u2 = (wx / rx_eff) ** 2 + (dz) ** 2
    ny = -math.sqrt(max(0.04, 1.0 - min(0.96, u2)))
    nx = max(-1.0, min(1.0, wx / rx_eff))
    f_front = (-ny) ** 1.25
    y = HEAD_CENTER.y + ny * ry_eff
    side_cheek = math.exp(-((abs(nx) - 0.42) / 0.34) ** 2) * cheek_zone
    y -= 0.012 * side_cheek * (-ny)
    bridge_dip = math.exp(-((dz + 0.04) / 0.22) ** 2) * math.exp(-(nx / 0.42) ** 2)
    y += 0.010 * bridge_dip * f_front
    return y


def build_head_and_face(col, mats):
    """
    Build unified `Mesh_Head_Face` containing:
      - Chibi Head + Ears (mat 0: M_Skin_Face)
      - Sculpted Upper Eyelids for Blink shape key (mat 0: M_Skin_Face)
      - Curved Upper Eyelashes + Outer Wings (mat 1: M_Dark_Lash)
      - Arched Brown Eyebrows (mat 2: M_Brow)
      - Happy Open Chibi Smiling Mouth (mat 3: M_Mouth_Inside, mat 4: M_Tongue, mat 5: M_Teeth)
    Plus separate `Mesh_Eyes` (M_Eye_Amber) so glossy eyeballs stay rigid during Blink!
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # A) Chibi Head Sphere (high-res sculpted)
    u_seg, v_seg = 44, 30
    bmesh.ops.create_uvsphere(bm, u_segments=u_seg, v_segments=v_seg, radius=1.0)
    head_verts = list(bm.verts)
    for v in head_verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        v.co = head_surface_point(nx, ny, nz)
    for f in bm.faces:
        f.material_index = 0
        # Map front face cleanly to T_Shopkeeper_Face.png so cheek blush lands right below eyes!
        for loop in f.loops:
            p = loop.vert.co - HEAD_CENTER
            if p.y < 0.02:
                u = 0.5 + (p.x / (HEAD_RX * 2.15))
                v_uv = 0.52 + (p.z / (HEAD_RZ * 2.15))
                loop[uv_layer].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, v_uv)))
            else:
                loop[uv_layer].uv = (0.06, 0.92)  # clean peach skin sample on back of head

    # Cute Rounded Chibi Ears (left & right)
    for side in (-1, 1):
        ebm = bmesh.new()
        bmesh.ops.create_uvsphere(ebm, u_segments=14, v_segments=10, radius=1.0)
        for v in ebm.verts:
            # Cupped ear shape
            ex = v.co.x * 0.024
            ey = v.co.y * 0.022
            ez = v.co.z * 0.036
            if v.co.y < -0.2:
                ey *= 0.65
            pos = Vector((side * 0.194 + ex * side, 0.015 + ey, 0.822 + ez))
            v.co = pos
        vmap = {}
        for v in ebm.verts:
            vmap[v] = bm.verts.new(v.co)
        for f in ebm.faces:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.material_index = 0
            for loop in nf.loops:
                loop[uv_layer].uv = (0.08, 0.90)
        ebm.free()

    # Track vertex subsets by tagging indices for clean Blink & Smile_Wide shape keys!
    bm.verts.ensure_lookup_table()
    head_base_end = len(bm.verts)

    # B) Flush Curved Eyelid Shells + Big Sparkling Anime Eyes + Plush Lashes + Brows (matching reference close-up!)
    eyelid_vert_meta = []
    EYE_X, EYE_Z = 0.078, 0.858
    EYE_RX, EYE_RZ = 0.049, 0.050

    def eye_surface_pt(side, nx_e, nz_e, y_offset=0.0):
        """Map normalized eye coords (-1..1) directly onto the smooth flush face contour!"""
        wx = side * EYE_X + nx_e * EYE_RX
        wz = EYE_Z + nz_e * EYE_RZ
        r2 = min(1.0, nx_e * nx_e + nz_e * nz_e)
        dome = -0.0022 * math.sqrt(max(0.0, 1.0 - r2))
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
                wp = eye_surface_pt(side, nx_e, nz_e, y_offset=-0.0018)
                v = bm.verts.new(wp)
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

    # C) Plush Dark Espresso Curved Upper Eyelashes + Outer Cat-Wing + 3 Cute Anime Lash Spikes!
    lash_vert_meta = []
    for side in (-1, 1):
        pts = []
        rads = []
        steps = 16
        # Plush thick round innocent chibi anime upper lash arch (high & soft inner corner, cute outer flick!)
        for i in range(steps + 1):
            t = i / steps  # 0 = inner corner, 1 = outer wing tip
            u = (t - 0.5) * 2.0
            arch = math.cos(u * math.pi * 0.44)
            nx_e = side * (-0.96 + t * 2.12)
            wing_lift = 0.20 * max(0.0, (t - 0.75) / 0.25) ** 1.4
            nz_e = (0.38 + 0.66 * arch) + wing_lift
            pts.append(eye_surface_pt(side, nx_e, nz_e, y_offset=-0.0035))
            thick = 0.0058 * (0.40 + 0.90 * math.sin(t * math.pi * 0.88 + 0.12))
            rads.append((thick * 0.58, thick * 1.22))
        start_idx = len(bm.verts)
        add_tube_along_curve(bm, pts, rads, segs=8, mat_idx=1, cap_start=True, cap_end=True, uv_layer=uv_layer)
        for t_sp, sp_ang, sp_len in [(0.60, 0.62, 0.16), (0.76, 0.40, 0.20), (0.90, 0.18, 0.18)]:
            u = (t_sp - 0.5) * 2.0
            arch = math.cos(u * math.pi * 0.44)
            nx0 = side * (-0.96 + t_sp * 2.12)
            nz0 = 0.38 + 0.66 * arch
            nx1 = nx0 + side * sp_len * math.cos(sp_ang)
            nz1 = nz0 + sp_len * math.sin(sp_ang)
            p_sp0 = eye_surface_pt(side, nx0, nz0, y_offset=-0.0036)
            p_sp1 = eye_surface_pt(side, nx1, nz1, y_offset=-0.0038)
            add_tube_along_curve(bm, [p_sp0, p_sp1], [0.0030, 0.0008], segs=6, mat_idx=1, cap_start=True, cap_end=True, uv_layer=uv_layer)
        bm.verts.ensure_lookup_table()
        for vi in range(start_idx, len(bm.verts)):
            lash_vert_meta.append((vi, side))

    # D) Soft Arched Warm Brown Eyebrows sitting cleanly visible right above eyes!
    for side in (-1, 1):
        pts = []
        rads = []
        for i in range(9):
            t = i / 8.0
            u = (t - 0.5) * 2.0
            wx = side * (0.048 + t * 0.056)
            wz = 0.922 + 0.010 * math.cos(u * math.pi * 0.5) - 0.002 * t
            wy = head_outer_y_at(wx, wz) - 0.0022
            pts.append(Vector((wx, wy, wz)))
            r = 0.0056 * (0.50 + 0.60 * math.sin(t * math.pi))
            rads.append((r * 0.55, r))
        add_tube_along_curve(bm, pts, rads, segs=8, mat_idx=2, cap_start=True, cap_end=True, uv_layer=uv_layer)

    # E) Crisp Flush Recessed Happy Open Chibi "D" Smile + White Upper Teeth Crescent + Smooth Pink Tongue (ZERO skin clip!)
    mouth_start_idx = len(bm.verts)
    MOUTH_Z = 0.785
    m_rings = 4
    m_segs = 24
    m_center = bm.verts.new(Vector((0.0, head_outer_y_at(0.0, MOUTH_Z) + 0.0012, MOUTH_Z)))
    ring_verts = []
    for r in range(1, m_rings + 1):
        rf = r / m_rings
        rv = []
        for s in range(m_segs):
            ang = 2.0 * math.pi * s / m_segs
            ca, sa = math.cos(ang), math.sin(ang)
            mx = ca * 0.032 * rf
            if sa > 0:
                mz = sa * 0.007 * rf + 0.0025 * (1.0 - ca * ca) * rf
            else:
                mz = sa * 0.023 * rf
            wz = MOUTH_Z + mz
            # Sits cleanly inside recessed pocket (+0.0012 center -> -0.0014 outer rim, ZERO chin skin poke-through!)
            my = head_outer_y_at(mx, wz) + 0.0012 - 0.0026 * rf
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

    # Crisp cute white upper teeth crescent tucked cleanly under upper lip!
    th_rows, th_cols = 3, 10
    th_grid = []
    for r in range(th_rows):
        vr = r / (th_rows - 1)
        row = []
        for c in range(th_cols):
            vc = (c / (th_cols - 1)) * 2.0 - 1.0
            tx = vc * 0.022
            tz = MOUTH_Z + 0.007 - vr * 0.006 * math.cos(vc * math.pi * 0.45)
            ty = head_outer_y_at(tx, tz) - 0.0018
            row.append(bm.verts.new(Vector((tx, ty, tz))))
        th_grid.append(row)
    for r in range(th_rows - 1):
        for c in range(th_cols - 1):
            f = bm.faces.new((th_grid[r][c], th_grid[r + 1][c], th_grid[r + 1][c + 1], th_grid[r][c + 1]))
            f.material_index = 5

    # Smooth flush pink tongue crescent inside lower half of open mouth (mat 4)
    tg_rows, tg_cols = 4, 12
    tg_grid = []
    for r in range(tg_rows):
        vr = r / (tg_rows - 1)
        row = []
        for c in range(tg_cols):
            vc = (c / (tg_cols - 1)) * 2.0 - 1.0
            tx = vc * 0.022 * math.sqrt(max(0.05, 1.0 - (vr * 0.82) ** 2))
            tz = MOUTH_Z - 0.004 - vr * 0.017 * (0.75 + 0.25 * math.cos(vc * math.pi * 0.5))
            ty = head_outer_y_at(tx, tz) - 0.0016
            row.append(bm.verts.new(Vector((tx, ty, tz))))
        tg_grid.append(row)
    for r in range(tg_rows - 1):
        for c in range(tg_cols - 1):
            f = bm.faces.new((tg_grid[r][c], tg_grid[r + 1][c], tg_grid[r + 1][c + 1], tg_grid[r][c + 1]))
            f.material_index = 4

    # Crisp thin flush upper smile outline arc (mat 1)
    lip_pts = []
    lip_rads = []
    for i in range(15):
        t = i / 14.0
        u = (t - 0.5) * 2.0
        lx = u * 0.033
        lz = MOUTH_Z + 0.0075 + 0.003 * (u * u)
        ly = head_outer_y_at(lx, lz) - 0.0022
        lip_pts.append(Vector((lx, ly, lz)))
        lip_rads.append(0.0018 * (0.65 + 0.45 * math.cos(u * math.pi * 0.5)))
    add_tube_along_curve(bm, lip_pts, lip_rads, segs=6, mat_idx=1, cap_start=True, cap_end=True, uv_layer=uv_layer)
    bm.verts.ensure_lookup_table()
    mouth_end_idx = len(bm.verts)

    head_obj = finalize_mesh(
        "Mesh_Head_Face", bm, col,
        [mats["skin_face"], mats["dark_lash"], mats["brow"], mats["mouth_in"], mats["tongue"], mats["teeth"]],
        smooth=True,
    )

    # Apply Anime Custom Normals via DATA_TRANSFER from smooth ellipsoid proxy
    proxy_bm = bmesh.new()
    bmesh.ops.create_uvsphere(proxy_bm, u_segments=28, v_segments=20, radius=1.0)
    for v in proxy_bm.verts:
        v.co = HEAD_CENTER + Vector((v.co.x * HEAD_RX * 1.05, v.co.y * HEAD_RY * 1.05, v.co.z * HEAD_RZ * 1.05))
    proxy_obj = finalize_mesh("_Temp_FaceNormalProxy", proxy_bm, col, [], smooth=True)
    bpy.context.view_layer.update()
    dt = head_obj.modifiers.new("AnimeFaceNormals", 'DATA_TRANSFER')
    dt.object = proxy_obj
    dt.use_loop_data = True
    dt.data_types_loops = {'CUSTOM_NORMAL'}
    dt.loop_mapping = 'POLYINTERP_NEAREST'
    bpy.ops.object.select_all(action='DESELECT')
    head_obj.select_set(True)
    bpy.context.view_layer.objects.active = head_obj
    bpy.ops.object.modifier_apply(modifier="AnimeFaceNormals")
    bpy.data.objects.remove(proxy_obj, do_unlink=True)

    # --- Add Shape Keys: Basis, Blink, Smile_Wide ---
    sk_basis = head_obj.shape_key_add(name="Basis", from_mix=False)
    sk_blink = head_obj.shape_key_add(name="Blink", from_mix=False)
    sk_smile = head_obj.shape_key_add(name="Smile_Wide", from_mix=False)
    sk_blink.value = 0.0
    sk_smile.value = 0.0
    head_obj.active_shape_key_index = 0

    # 1) Blink: smoothly slide flush eyelid shell across eye + sweep upper lash into cute closed smiling curve!
    for vi, side, rt, ct in eyelid_vert_meta:
        arch = math.cos(ct * math.pi * 0.48)
        nx_e = ct * 1.06
        nz_top = 1.08 * (0.72 + 0.28 * arch)
        nz_bot = -0.92 + 0.22 * arch
        nz_e = nz_top * (1.0 - rt) + nz_bot * rt
        sk_blink.data[vi].co = eye_surface_pt(side, nx_e, nz_e, y_offset=-0.0028)

    for vi, side in lash_vert_meta:
        base_co = sk_basis.data[vi].co
        nx_e = max(-1.12, min(1.12, (base_co.x - side * EYE_X) / EYE_RX))
        u = max(-1.0, min(1.0, nx_e / 1.08))
        closed_nz = -0.45 + 0.30 * math.cos(u * math.pi * 0.5)
        sk_blink.data[vi].co = eye_surface_pt(side, nx_e, closed_nz, y_offset=-0.0042)

    # 2) Smile_Wide: widen mouth flush along face curve + lift mouth corners happily + plump happy cheek lift!
    for vi in range(mouth_start_idx, mouth_end_idx):
        p = sk_basis.data[vi].co.copy()
        dx = p.x
        dz = p.z - MOUTH_Z
        new_x = dx * 1.24
        corner_lift = 0.008 * min(1.0, (abs(dx) / 0.026) ** 1.6)
        new_z = MOUTH_Z + dz * 1.15 + corner_lift
        # Keep mouth strictly flush with head contour when widening!
        delta_y = p.y - head_outer_y_at(dx, p.z)
        new_y = head_outer_y_at(new_x, new_z) + delta_y
        sk_smile.data[vi].co = Vector((new_x, new_y, new_z))
    # Subtle happy cheek lift on head skin during Smile_Wide
    for vi in range(head_base_end):
        p = sk_basis.data[vi].co.copy()
        if p.y < -0.09 and 0.77 < p.z < 0.85 and 0.04 < abs(p.x) < 0.16:
            w = math.exp(-((abs(p.x) - 0.10) / 0.045) ** 2 - ((p.z - 0.81) / 0.03) ** 2)
            p.z += 0.0050 * w
            p.y -= 0.0030 * w
            sk_smile.data[vi].co = p

    # F) Separate Flush Curved Sparkling Amber-Brown Eyes (Mesh_Eyes — conforms to face contour, ZERO bug-eye bulge!)
    ebm = bmesh.new()
    euv = ebm.loops.layers.uv.new("UVMap")
    for side in (-1, 1):
        # Build clean smooth curved anime eye lens (concentric polar disc conforming to head_outer_y_at!)
        rings_e = 6
        segs_e = 28
        c_v = ebm.verts.new(eye_surface_pt(side, 0.0, 0.0, y_offset=0.0005))
        e_rings = []
        for r in range(1, rings_e + 1):
            rf = r / rings_e
            rv = []
            for s in range(segs_e):
                ang = 2.0 * math.pi * s / segs_e
                nx_e = math.cos(ang) * rf
                nz_e = math.sin(ang) * rf
                # Subtle tuck inward at outer perimeter so eye blends seamlessly inside socket!
                tuck = 0.0065 * (rf ** 2.4)
                rv.append(ebm.verts.new(eye_surface_pt(side, nx_e, nz_e, y_offset=0.0005 + tuck)))
            e_rings.append(rv)
        # Center fan
        for s in range(segs_e):
            sn = (s + 1) % segs_e
            f = ebm.faces.new((c_v, e_rings[0][s], e_rings[0][sn]))
            f.material_index = 0
            for loop in f.loops:
                nx = (loop.vert.co.x - side * EYE_X) / (EYE_RX * 2.06) + 0.5
                nz = (loop.vert.co.z - EYE_Z) / (EYE_RZ * 2.06) + 0.5
                loop[euv].uv = (max(0.01, min(0.99, nx)), max(0.01, min(0.99, nz)))
        # Concentric quads
        for r in range(rings_e - 1):
            for s in range(segs_e):
                sn = (s + 1) % segs_e
                f = ebm.faces.new((e_rings[r][s], e_rings[r + 1][s], e_rings[r + 1][sn], e_rings[r][sn]))
                f.material_index = 0
                for loop in f.loops:
                    nx = (loop.vert.co.x - side * EYE_X) / (EYE_RX * 2.06) + 0.5
                    nz = (loop.vert.co.z - EYE_Z) / (EYE_RZ * 2.06) + 0.5
                    loop[euv].uv = (max(0.01, min(0.99, nx)), max(0.01, min(0.99, nz)))
    eyes_obj = finalize_mesh("Mesh_Eyes", ebm, col, [mats["eye"]], smooth=True)
    return head_obj, eyes_obj


# ---------------------------------------------------------------------------
# 2. CREAM BERET (CONTINUOUS DOME CROWN -> NAPE) + ROSES + ZERO HAIR CLIPPING
# ---------------------------------------------------------------------------
# Tilted back ~33 deg (matching Image 4 side profile so plump rounded pink bangs dome shows cleanly in front!)
BERET_CENTER = Vector((0.0, 0.038, 0.996))
BERET_TILT = Euler((math.radians(-33.0), 0.0, 0.0), 'XYZ').to_matrix()
BERET_INV = BERET_TILT.transposed()
BERET_RX, BERET_RY, BERET_RZ = 0.242, 0.244, 0.198


def beret_dome_point(theta, phi, scale_r=1.0):
    """
    Continuous cream beret dome in local tilted frame:
      phi = 0 -> crown top (+Z_local), phi = 1.0 -> lower beret rim band wrapping nape & forehead.
    """
    # Classic plump soft beret silhouette: gently domed top, puffed side shoulder, tucked stitched rim
    ang = phi * math.pi * 0.62  # wraps past equator down to nape!
    puff = 1.0 + 0.095 * math.sin(phi * math.pi * 0.95) ** 1.4
    # Subtle soft radial seam scallops on crown (8 panels)
    dart = 1.0 + 0.008 * math.cos(8.0 * theta) * math.sin(phi * math.pi)
    # Tuck bottom rim snugly around skull
    rim_tuck = 1.0 - 0.10 * max(0.0, (phi - 0.82) / 0.18) ** 1.3
    r_xy = math.sin(ang) * puff * dart * rim_tuck * scale_r
    lx = r_xy * math.cos(theta) * BERET_RX
    ly = r_xy * math.sin(theta) * BERET_RY
    # Slightly fuller crown height (+Z)
    lz = math.cos(ang) * BERET_RZ * scale_r + 0.016 * (1.0 - phi)
    return BERET_CENTER + BERET_TILT @ Vector((lx, ly, lz))


def clamp_inside_beret(pos, margin=0.022):
    """Mathematically guarantee NO hair vertex can ever poke through the cream beret dome OR rim piping!"""
    loc = BERET_INV @ (pos - BERET_CENTER)
    # Beret rim sits around loc.z = -0.068; clamp everything above loc.z > -0.072 strictly inside inner shell!
    if loc.z > -0.072:
        nx = loc.x / (BERET_RX - margin)
        ny = loc.y / (BERET_RY - margin)
        nz = max(0.0, loc.z) / (BERET_RZ - margin)
        d = math.sqrt(nx * nx + ny * ny + nz * nz)
        if d > 0.90:
            # Allow only front forehead bangs below the beret rim plane to sweep out freely!
            if not (loc.y < -0.155 and loc.z < -0.030):
                s = 0.88 / d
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
    # Outer dome shell + folded-under inner rim thickness (so beret has real plush fabric thickness)
    rings = []
    # Top center pole
    top_v = bm.verts.new(beret_dome_point(0.0, 0.0, 1.0))
    for iv in range(1, v_segs + 1):
        phi = iv / v_segs
        ring = []
        for iu in range(u_segs):
            theta = 2.0 * math.pi * iu / u_segs
            ring.append(bm.verts.new(beret_dome_point(theta, phi, 1.0)))
        rings.append(ring)

    # Fold rim smoothly inward (3 inner rim rings) to create plush tailored edge & solid interior
    for k, (phi_in, sc_in) in enumerate([(1.01, 0.955), (0.96, 0.90), (0.85, 0.86)]):
        ring = []
        for iu in range(u_segs):
            theta = 2.0 * math.pi * iu / u_segs
            ring.append(bm.verts.new(beret_dome_point(theta, phi_in, sc_in)))
        rings.append(ring)

    # Cap top fan
    for iu in range(u_segs):
        iun = (iu + 1) % u_segs
        f = bm.faces.new((top_v, rings[0][iu], rings[0][iun]))
        f.material_index = 0
        for loop in f.loops:
            loop[uv_layer].uv = (0.5, 0.05)

    # Connect rings
    for ir in range(len(rings) - 1):
        r0, r1 = rings[ir], rings[ir + 1]
        v0 = min(1.0, (ir + 1) / v_segs)
        v1 = min(1.0, (ir + 2) / v_segs)
        for iu in range(u_segs):
            iun = (iu + 1) % u_segs
            f = bm.faces.new((r0[iu], r1[iu], r1[iun], r0[iun]))
            f.material_index = 0
            u0, u1 = iu / u_segs, (iu + 1) / u_segs
            for loop, uv in zip(f.loops, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]):
                loop[uv_layer].uv = uv

    # Front cream stitched forehead band + Piggy Embroidery Crest seamlessly hugging front of beret!
    # Map front center patch (theta around -pi/2 = -Y front, phi in 0.42..0.95) to mat 1 (M_Beret_Front)
    front_center_theta = -math.pi * 0.5
    for f in bm.faces:
        c = f.calc_center_median()
        loc = BERET_INV @ (c - BERET_CENTER)
        ang = math.atan2(loc.y, loc.x)
        # Angular distance from front (-pi/2)
        da = math.atan2(math.sin(ang - front_center_theta), math.cos(ang - front_center_theta))
        if abs(da) < 0.52 and loc.z > -0.02 and loc.z < 0.175:
            f.material_index = 1
            for loop in f.loops:
                lp = BERET_INV @ (loop.vert.co - BERET_CENTER)
                la = math.atan2(lp.y, lp.x)
                lda = math.atan2(math.sin(la - front_center_theta), math.cos(la - front_center_theta))
                u = 0.5 + lda / 0.82
                # Right-side-up V mapping (top of beret = higher V = top of piggy ears!)
                v_uv = 0.18 + (lp.z + 0.01) / 0.185 * 0.68
                loop[uv_layer].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, v_uv)))

    # Sculpted rolled stitched rim piping around beret front & sides (seamless closed loop!)
    rim_pts = []
    rim_rads = []
    for iu in range(u_segs):
        theta = 2.0 * math.pi * iu / u_segs
        p = beret_dome_point(theta, 0.95, 1.008)
        rim_pts.append(p)
        rim_rads.append(0.0155)
    add_tube_along_curve(bm, rim_pts, rim_rads, segs=10, mat_idx=0, uv_layer=uv_layer, closed_loop=True)

    beret_obj = finalize_mesh("Mesh_Beret_Dome", bm, col, [mats["beret_dome"], mats["beret_front"]], smooth=True)

    # Sculpted Pink Multi-Petal Roses + Green Leaves seated cleanly PROUD on beret rim (ZERO sunken petals!)
    rbm = bmesh.new()
    for side in (-1, 1):
        theta = -math.pi * 0.5 + side * math.radians(52.0)
        p_rose = beret_dome_point(theta, 0.72, 1.045)
        p_out = beret_dome_point(theta, 0.72, 1.18)
        norm = (p_out - p_rose).normalized()
        # Solid plump rose cushion cup underneath petals so rose never looks hollow/patchy
        cup = bmesh.new()
        bmesh.ops.create_uvsphere(cup, u_segments=14, v_segments=10, radius=0.022)
        for v in cup.verts:
            v.co = p_rose + v.co - norm * 0.004
        _merge_bm(rbm, cup, 0)
        add_sculpted_rose(rbm, p_rose, norm, scale=1.42, petal_mat=0, leaf_mat=1)

        theta2 = -math.pi * 0.5 + side * math.radians(38.0)
        p_bud = beret_dome_point(theta2, 0.80, 1.038)
        norm2 = (beret_dome_point(theta2, 0.80, 1.16) - p_bud).normalized()
        add_sculpted_rose(rbm, p_bud, norm2, scale=0.78, petal_mat=0, leaf_mat=1)

    roses_obj = finalize_mesh("Mesh_Beret_Roses", rbm, col, [mats["rose_pink"], mats["leaf_green"]], smooth=True)
    smart_uv_fallback(roses_obj)

    # Soft pink pleated inner lining ruffle tucked subtly at left/right sides (visible in Front/3-4 Front, NEVER protruding in Side view)
    fbm = bmesh.new()
    for side in (-1, 1):
        # Arc along the side temples only (from 55 deg to 105 deg from front)
        steps = 20
        r_in_ring, r_out_ring = [], []
        for i in range(steps + 1):
            t = i / steps
            theta = -math.pi * 0.5 + side * math.radians(52.0 + t * 55.0)
            p_inner = beret_dome_point(theta, 0.96, 0.92)
            p_outer = beret_dome_point(theta, 0.97, 0.985)
            # Soft sinusoidal ruffle wave along the edge
            wave = 0.008 * math.sin(t * math.pi * 7.0) * math.sin(t * math.pi)
            p_outer.z -= 0.016 * math.sin(t * math.pi) + wave
            r_in_ring.append(fbm.verts.new(p_inner))
            r_out_ring.append(fbm.verts.new(p_outer))
        for i in range(steps):
            f = fbm.faces.new((r_in_ring[i], r_out_ring[i], r_out_ring[i + 1], r_in_ring[i + 1]))
            f.material_index = 0
    bmesh.ops.solidify(fbm, geom=list(fbm.faces), thickness=0.006)
    ruffle_obj = finalize_mesh("Mesh_Beret_InnerRuffle", fbm, col, [mats["beret_ruffle"]], smooth=True)
    smart_uv_fallback(ruffle_obj)
    return beret_obj, roses_obj, ruffle_obj


# ---------------------------------------------------------------------------
# 3. PINK HAIR: LAYERED CRESCENT BANGS, BACK NAPE HAIR & 3-STRAND WOVEN BRAIDS
# ---------------------------------------------------------------------------
def build_hair_and_braids(col, mats):
    # A) Head Hair: ZERO jagged cap cutouts! Clean back-nape dome + silky curved front bangs + plush sweeping side cheek locks!
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1) Back-only lush pink hair dome (strictly behind ears Y > +0.035 & strictly inside beret dome -> ZERO stair-steps!)
    cap_bm = bmesh.new()
    bmesh.ops.create_uvsphere(cap_bm, u_segments=40, v_segments=26, radius=1.0)
    for v in cap_bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        p = head_surface_point(nx, ny, nz)
        rel = p - HEAD_CENTER
        puff = 1.095 if ny <= 0.1 else 1.145
        p = HEAD_CENTER + rel * puff
        p = clamp_inside_beret(p, margin=0.016)
        v.co = p
    # Keep only smooth back crown & nape behind ears (Y > +0.035) so front/sides are 100% silky sculpted hair locks!
    del_faces = [f for f in cap_bm.faces if f.calc_center_median().y < 0.035 or f.calc_center_median().z < 0.745]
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

    # 2) Signature Parted Heart-Shaped Anime Bangs (EXACT match to close-up reference:
    #    plush central bangs curving down between brows, parting softly above both arched eyebrows,
    #    framing outer brows seamlessly with NO gaps and NO spiky carrots!)
    # Helper to loft a sculpted hair ribbon from crown under beret -> curving over forehead -> tapered tip!
    # Helper: sculpted curved hair lock clamped strictly inside beret dome & rim along ENTIRE length!
    def add_curved_hair_lock(p0, p1, p2, p3, wt, wb, segs=12, steps=16):
        pts, rads = [], []
        for i in range(steps + 1):
            t = i / steps
            mt = 1.0 - t
            p = (p0 * (mt ** 3)
                 + p1 * (3.0 * mt * mt * t)
                 + p2 * (3.0 * mt * t * t)
                 + p3 * (t ** 3))
            # Clamp EVERY point along entire hair lock so ZERO hair EVER pokes through cream beret rim!
            p = clamp_inside_beret(p, margin=0.028)
            pts.append(p)
            w_prof = math.sin(min(1.0, t * 0.72 + 0.28) * math.pi * 0.90)
            if t > 0.65:
                w_prof *= max(0.06, (1.0 - t) / 0.35)
            rads.append((wt * w_prof, wb * w_prof))
        add_tube_along_curve(bm, pts, rads, segs=segs, mat_idx=0, cap_start=True, cap_end=True, uv_layer=uv_layer)

    # Center main plush bang clump dipping gently right between eyes & curving softly left (reference close-up!)
    add_curved_hair_lock(
        Vector(( 0.000, -0.055, 1.045)),
        Vector(( 0.004, -0.175, 1.028)),
        Vector(( 0.008, -0.195, 0.962)),
        Vector((-0.020, -0.176, 0.902)),
        wt=0.022, wb=0.052
    )
    add_curved_hair_lock(
        Vector((-0.032, -0.055, 1.042)),
        Vector((-0.044, -0.170, 1.024)),
        Vector((-0.050, -0.188, 0.965)),
        Vector((-0.034, -0.172, 0.916)),
        wt=0.020, wb=0.044
    )
    add_curved_hair_lock(
        Vector(( 0.032, -0.055, 1.042)),
        Vector(( 0.046, -0.170, 1.024)),
        Vector(( 0.052, -0.188, 0.965)),
        Vector(( 0.036, -0.172, 0.918)),
        wt=0.020, wb=0.044
    )

    # 3) Lush Continuous Overlapping Side-Temple & Cheek-Sweep Hair Curtain (ZERO bare skin gaps, ZERO beret poke-through!)
    for side in (-1, 1):
        # 4 tightly overlapping curved locks forming ONE seamless plush side sweep from forehead -> temple -> front of ear!
        add_curved_hair_lock(
            Vector((side * 0.060, -0.050, 1.038)),
            Vector((side * 0.132, -0.145, 0.995)),
            Vector((side * 0.176, -0.105, 0.908)),
            Vector((side * 0.172, -0.095, 0.805)),
            wt=0.024, wb=0.056
        )
        add_curved_hair_lock(
            Vector((side * 0.088, -0.030, 1.025)),
            Vector((side * 0.178, -0.102, 0.965)),
            Vector((side * 0.204, -0.068, 0.878)),
            Vector((side * 0.182, -0.082, 0.778)),
            wt=0.026, wb=0.062
        )
        add_curved_hair_lock(
            Vector((side * 0.110,  0.000, 1.005)),
            Vector((side * 0.195, -0.052, 0.942)),
            Vector((side * 0.208, -0.026, 0.858)),
            Vector((side * 0.185, -0.055, 0.768)),
            wt=0.028, wb=0.064
        )
        add_curved_hair_lock(
            Vector((side * 0.125,  0.032, 0.980)),
            Vector((side * 0.205,  0.005, 0.915)),
            Vector((side * 0.208,  0.025, 0.842)),
            Vector((side * 0.186,  0.032, 0.770)),
            wt=0.028, wb=0.062
        )

    for k in range(-3, 4):
        ang = math.pi + k * 0.24
        pts, rads = [], []
        for i in range(8):
            t = i / 7.0
            z_cur = 0.855 - t * 0.125
            px = math.sin(ang) * (0.165 - 0.03 * t)
            py = -math.cos(ang) * (0.175 - 0.02 * t) + 0.012 * math.sin(t * math.pi)
            p = clamp_inside_beret(Vector((px, py, z_cur)), margin=0.015)
            pts.append(p)
            w = 0.034 * (1.0 - 0.78 * (t ** 1.6))
            rads.append((w, w * 0.65))
        add_tube_along_curve(bm, pts, rads, segs=8, mat_idx=0, cap_start=True, cap_end=True, uv_layer=uv_layer)

    hair_head_obj = finalize_mesh("Mesh_Hair_Head", bm, col, [mats["hair"]], smooth=True)

    # B) Twin 3-Strand Intertwined Helical Braids (Mesh_Hair_Braids) + Curled Tail Tips!
    # Emerge cleanly from UNDER the beret rim behind ears -> sweep softly outward & down!
    bbm = bmesh.new()
    buv = bbm.loops.layers.uv.new("UVMap")
    bow_bm = bmesh.new()
    bow_uv = bow_bm.loops.layers.uv.new("UVMap")

    def braid_centerline(side, t):
        """Smooth S-curve from under beret rim (t=0) down to lower bow tie (t=1)."""
        x = side * (0.162 + 0.088 * (t ** 0.92) + 0.012 * math.sin(t * math.pi))
        y = 0.052 + 0.014 * math.sin(t * math.pi) - 0.014 * t
        z = 0.848 - 0.305 * t
        return Vector((x, y, z))

    for side in (-1, 1):
        # 3 intertwined helical strands forming authentic plump woven plait!
        steps = 44
        twists = 4.6
        for strand_k in range(3):
            phase = strand_k * (2.0 * math.pi / 3.0)
            pts = []
            rads = []
            for i in range(steps + 1):
                t = i / steps
                c = braid_centerline(side, t)
                # Tangent frame
                c_next = braid_centerline(side, min(1.0, t + 0.02))
                c_prev = braid_centerline(side, max(0.0, t - 0.02))
                tang = (c_next - c_prev).normalized()
                n_vec = Vector((side, 0.0, 0.0))
                n_vec = (n_vec - tang * n_vec.dot(tang)).normalized()
                b_vec = tang.cross(n_vec).normalized()

                ang = phase + side * t * twists * 2.0 * math.pi
                # Plait weave: wider side-to-side (n_vec), slightly flatter front-to-back (b_vec)
                weave_amp = 0.024 * (1.0 - 0.22 * t)
                # Pinch cleanly right at lower bow tie (t ~ 0.98)
                pinch = 1.0 - 0.42 * math.exp(-((t - 0.98) / 0.06) ** 2)
                off = n_vec * (math.cos(ang) * weave_amp * 1.15 * pinch) + b_vec * (math.sin(ang) * weave_amp * 0.72 * pinch)
                p = c + off
                if t < 0.12:
                    p = clamp_inside_beret(p, margin=0.012)
                pts.append(p)
                sr = 0.022 * (1.0 - 0.18 * t) * (0.72 + 0.28 * pinch)
                rads.append((sr * 1.08, sr * 0.88))
            add_tube_along_curve(bbm, pts, rads, segs=10, mat_idx=0, cap_start=True, cap_end=True, uv_layer=buv)

        # 3 sculpted curled pink tail locks flaring gracefully BELOW the lower bow (Z = 0.54 -> 0.468)
        tie_pt = braid_centerline(side, 1.0)
        for k, (dx_dir, dy_dir, dz_len) in enumerate([(side * 0.032, -0.012, 0.072), (side * 0.008, 0.018, 0.078), (-side * 0.016, -0.008, 0.068)]):
            pts, rads = [], []
            for i in range(10):
                t = i / 9.0
                # Soft outward flare then cute inward curl at very tip
                curl = math.sin(t * math.pi * 1.15)
                p = tie_pt + Vector((
                    dx_dir * (t ** 0.85) + side * 0.010 * curl,
                    dy_dir * t,
                    -dz_len * (t ** 0.95),
                ))
                pts.append(p)
                r = 0.020 * math.sin(min(0.95, t * 0.75 + 0.22) * math.pi)
                r = max(0.003, r * (1.0 - 0.55 * (t ** 2.0)))
                rads.append((r, r * 0.85))
            add_tube_along_curve(bbm, pts, rads, segs=8, mat_idx=0, cap_start=True, cap_end=True, uv_layer=buv)

        # Upper Pink Ribbon Bow tucked cleanly at braid root under beret rim!
        root_pt = braid_centerline(side, 0.03) + Vector((side * 0.024, 0.004, 0.005))
        add_sculpted_bow(
            bow_bm, root_pt,
            Euler((math.radians(8.0), math.radians(-side * 18.0), math.radians(side * 42.0)), 'XYZ'),
            scale=1.08, mat_idx=0, tail_len=0.052, tail_spread=0.022, uv_layer=bow_uv
        )
        # Lower Pink Ribbon Bow tied snugly around the braid at Z ~ 0.543!
        lower_pt = tie_pt + Vector((side * 0.012, -0.016, 0.004))
        add_sculpted_bow(
            bow_bm, lower_pt,
            Euler((math.radians(4.0), math.radians(-side * 12.0), math.radians(side * 22.0)), 'XYZ'),
            scale=1.18, mat_idx=0, tail_len=0.048, tail_spread=0.020, uv_layer=bow_uv
        )

    braids_obj = finalize_mesh("Mesh_Hair_Braids", bbm, col, [mats["hair"]], smooth=True)
    hair_bows_obj = finalize_mesh("Mesh_Hair_Bows", bow_bm, col, [mats["bow_pink"]], smooth=True)
    smart_uv_fallback(hair_bows_obj)
    return hair_head_obj, braids_obj, hair_bows_obj


# ---------------------------------------------------------------------------
# 4. BODY SKIN: NECK, BARE LEGS & VOXEL-SMOOTHED 5-FINGER ARMS/HANDS
# ---------------------------------------------------------------------------
def build_body_skin(col, mats):
    # A) Neck + Upper Torso Core + Cute Chibi Lower Legs (Mesh_Body_Skin)
    bm = bmesh.new()
    # Neck + Upper chest base
    neck_pts = [
        Vector((0, 0.0, 0.52)),
        Vector((0, 0.0, 0.62)),
        Vector((0, 0.0, 0.695)),
        Vector((0, 0.0, 0.745)),
        Vector((0, 0.0, 0.790)),
    ]
    neck_rads = [(0.088, 0.072), (0.084, 0.068), (0.052, 0.048), (0.046, 0.044), (0.046, 0.044)]
    add_tube_along_curve(bm, neck_pts, neck_rads, segs=16, mat_idx=0)

    # Left & Right Chibi Legs (thigh under skirt -> cute bare knee/calf down into boots!)
    for side in (-1, 1):
        leg_pts = [
            Vector((side * 0.070, 0.002, 0.440)),
            Vector((side * 0.072, 0.000, 0.340)),
            Vector((side * 0.072, -0.002, 0.255)),  # bare knee
            Vector((side * 0.072, 0.004, 0.170)),   # enters fur cuff
            Vector((side * 0.072, 0.006, 0.100)),
        ]
        leg_rads = [(0.055, 0.054), (0.050, 0.050), (0.045, 0.045), (0.042, 0.043), (0.038, 0.040)]
        add_tube_along_curve(bm, leg_pts, leg_rads, segs=16, mat_idx=0)

    body_obj = finalize_mesh("Mesh_Body_Skin", bm, col, [mats["skin_body"]], smooth=True)
    smart_uv_fallback(body_obj)

    # B) Adorable Seamless Chibi Arms + Plump Naturally-Curved 5-Finger Hands (EXACT Hand Reference Match!)
    abm = bmesh.new()
    for side in (-1, 1):
        shoulder = Vector((side * 0.120, 0.002, 0.655))
        elbow    = Vector((side * 0.188, 0.006, 0.545))
        wrist    = Vector((side * 0.236, -0.006, 0.452))
        palm_c   = Vector((side * 0.254, -0.012, 0.418))

        # Explicit anatomical Hand Frame (z_down = along fingers, y_thumb = front-inner thumb edge, x_back = back of hand!)
        z_down = (palm_c - wrist).normalized()
        y_raw = Vector((-side * 0.26, -0.96, 0.0)).normalized()
        y_thumb = (y_raw - z_down * y_raw.dot(z_down)).normalized()
        x_back = (y_thumb.cross(z_down)).normalized()
        if x_back.x * side < 0:
            x_back = -x_back
        # Palm inward direction = -x_back!

        # 1) Smooth continuous arm loft tapering seamlessly into palm center (ZERO wrist box step!)
        arm_pts = [
            shoulder,
            shoulder.lerp(elbow, 0.5),
            elbow,
            elbow.lerp(wrist, 0.5),
            wrist,
            wrist.lerp(palm_c, 0.55),
            palm_c,
        ]
        arm_rads = [
            0.035, 0.032, 0.030, 0.028, 0.024, 0.022, 0.018,
        ]
        add_tube_along_curve(abm, arm_pts, arm_rads, segs=16, mat_idx=0)

        # 2) Velvety rounded chibi metacarpal palm + soft thumb mound (no crease at wrist!)
        p_bm = bmesh.new()
        bmesh.ops.create_uvsphere(p_bm, u_segments=18, v_segments=14, radius=1.0)
        for v in p_bm.verts:
            # Slightly narrower at wrist (-z_down), plumper across knuckles (+z_down), gently cupped on palm side (-x_back)!
            lx = v.co.x * 0.0175
            ly = v.co.y * 0.0275 * (1.0 + 0.14 * max(0.0, v.co.z))
            lz = v.co.z * 0.0270
            # Subtle soft inward curve of palm
            lx -= 0.003 * (v.co.y * v.co.y)
            v.co = palm_c + x_back * lx + y_thumb * ly + z_down * lz
        _merge_bm(abm, p_bm, 0)

        # Soft thenar thumb-base pad blending thumb naturally into palm!
        th_pad = bmesh.new()
        bmesh.ops.create_uvsphere(th_pad, u_segments=12, v_segments=10, radius=1.0)
        pad_c = palm_c + x_back * (-0.005) + y_thumb * 0.020 + z_down * 0.002
        for v in th_pad.verts:
            v.co = pad_c + x_back * (v.co.x * 0.012) + y_thumb * (v.co.y * 0.014) + z_down * (v.co.z * 0.015)
        _merge_bm(abm, th_pad, 0)

        # 3) 5 Plump, Cute, Softly Curled Chibi Fingers nestled naturally (NO starfish rake!)
        # Each finger defined by 4 points in (x_back, y_thumb, z_down) for silky organic C-curl inward toward palm (-x_back)!
        def hpt(xb, yt, zd):
            return palm_c + x_back * xb + y_thumb * yt + z_down * zd

        fingers_4pt = [
            # Thumb: plump cute thumb emerging from front-inner palm pad, curving softly down & inward!
            ([hpt(-0.006,  0.022,  0.002), hpt(-0.012,  0.032,  0.014), hpt(-0.018,  0.036,  0.028), hpt(-0.022,  0.034,  0.040)],
             [0.0095, 0.0086, 0.0076, 0.0064]),
            # Index: plump cute finger curving gently inward toward palm
            ([hpt( 0.002,  0.020,  0.018), hpt( 0.001,  0.022,  0.031), hpt(-0.004,  0.022,  0.043), hpt(-0.011,  0.020,  0.052)],
             [0.0080, 0.0074, 0.0067, 0.0058]),
            # Middle: slightly longer plump center finger, gentle relaxed curl
            ([hpt( 0.004,  0.006,  0.020), hpt( 0.002,  0.007,  0.035), hpt(-0.004,  0.007,  0.048), hpt(-0.012,  0.006,  0.058)],
             [0.0082, 0.0076, 0.0069, 0.0060]),
            # Ring: cute soft finger nestled cleanly beside middle
            ([hpt( 0.003, -0.008,  0.019), hpt( 0.001, -0.009,  0.033), hpt(-0.005, -0.009,  0.045), hpt(-0.013, -0.008,  0.054)],
             [0.0078, 0.0072, 0.0065, 0.0056]),
            # Pinky: shorter cute pinky tucked gently at outer edge
            ([hpt( 0.001, -0.021,  0.015), hpt(-0.001, -0.023,  0.027), hpt(-0.007, -0.023,  0.037), hpt(-0.014, -0.021,  0.045)],
             [0.0070, 0.0065, 0.0059, 0.0050]),
        ]
        for pts_f, rads_f in fingers_4pt:
            add_tube_along_curve(abm, pts_f, rads_f, segs=12, mat_idx=0)

    arms_obj = finalize_mesh("Mesh_Arms_Hands", abm, col, [mats["skin_body"]], smooth=True)
    # Fine Voxel Remesh (0.0017m) + velvety Smooth (6 iters) -> seamless wrist-to-palm + crisp cute 5 fingers!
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
# 5. WHITE BLOUSE, PUFF SLEEVES, RUFFLED CUFFS, WRIST CUFFS & RED NECK BOW
# ---------------------------------------------------------------------------
def build_blouse_and_bow(col, mats):
    bm = bmesh.new()
    # 1) Smooth Tailored White Blouse Bodice with Broad Sloping Shoulder Yoke (EXACT Image 2!)
    bodice_pts = [
        Vector((0, 0.0, 0.525)),
        Vector((0, 0.0, 0.575)),
        Vector((0, 0.0, 0.635)),
        Vector((0, 0.0, 0.678)),
        Vector((0, 0.0, 0.706)),
        Vector((0, 0.0, 0.722)),
    ]
    # NOTE: add_tube_along_curve maps radii=(r_front_back_Y, r_left_right_X)!
    # So r_Y = 0.088..0.094 (sleek chest depth!) and r_X = 0.112..0.132 (broad smooth shoulder yoke!)
    bodice_rads = [
        (0.092, 0.112),
        (0.094, 0.115),
        (0.094, 0.124),
        (0.088, 0.130),
        (0.074, 0.098),
        (0.050, 0.056),
    ]
    add_tube_along_curve(bm, bodice_pts, bodice_rads, segs=28, mat_idx=0)

    # 2) Flat Two-Flap Scalloped Peter-Pan Collar hugging shoulders cleanly (EXACT Image 2!)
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
                z_c = 0.722 - 0.022 * (vr ** 1.15) - 0.008 * math.cos(ang) * vr
                row.append(bm.verts.new(Vector((math.sin(ang) * rx_c, -math.cos(ang) * ry_c, z_c))))
            cgrid.append(row)
        for r in range(c_rows - 1):
            for c in range(c_cols - 1):
                if side > 0:
                    f = bm.faces.new((cgrid[r][c], cgrid[r + 1][c], cgrid[r + 1][c + 1], cgrid[r][c + 1]))
                else:
                    f = bm.faces.new((cgrid[r][c], cgrid[r][c + 1], cgrid[r + 1][c + 1], cgrid[r + 1][c]))
                f.material_index = 0

    # 3) Left & Right Smoothly Integrated Sloping Puff Sleeves + Ruffled Elbow Cuffs + Plush Scalloped Wrist Cuffs!
    for side in (-1, 1):
        sh_in = Vector((side * 0.072, 0.002, 0.692))
        sh    = Vector((side * 0.118, 0.002, 0.674))
        el    = Vector((side * 0.188, 0.006, 0.552))
        wr    = Vector((side * 0.236, -0.006, 0.452))
        arm_dir = (el - sh).normalized()
        arm_rot = arm_dir.to_track_quat('-Z', 'Y').to_matrix()

        s_rings = []
        v_steps = 16
        u_segs = 28
        cap_pole = bm.verts.new(sh_in)
        for t_cap, r_cap, z_lift in [(0.35, 0.036, 0.006), (0.72, 0.056, 0.005)]:
            c_cap = sh_in.lerp(sh, t_cap) + Vector((0, 0, z_lift))
            ring = []
            for iu in range(u_segs):
                ang = 2.0 * math.pi * iu / u_segs
                lv = Vector((math.cos(ang) * r_cap, math.sin(ang) * r_cap * 0.92, 0.0))
                ring.append(bm.verts.new(c_cap + arm_rot @ lv))
            s_rings.append(ring)

        for iv in range(v_steps + 1):
            t = iv / v_steps
            center = sh.lerp(el, t * 0.92)
            r_base = 0.060 + 0.028 * math.sin((t ** 0.85) * math.pi)
            if t > 0.78:
                r_base *= (1.0 - 0.38 * (t - 0.78) / 0.22)
            ring = []
            for iu in range(u_segs):
                ang = 2.0 * math.pi * iu / u_segs
                gather = 1.0 + 0.055 * math.cos(ang * 9.0) * math.sin(t * math.pi)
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

        # Continuous sinusoidal ruffled elbow cuff flaring below sleeve cinch!
        cuff_c = sh.lerp(el, 0.94)
        cuff_rings = []
        for iv, (dz, rad_m, wave_a) in enumerate([(0.004, 0.042, 0.002), (-0.012, 0.053, 0.007), (-0.025, 0.060, 0.011)]):
            ring = []
            for iu in range(u_segs):
                ang = 2.0 * math.pi * iu / u_segs
                w_rad = rad_m + wave_a * math.sin(ang * 10.0)
                w_z = dz + 0.004 * math.cos(ang * 10.0) * (iv / 2.0)
                ring.append(bm.verts.new(cuff_c + arm_rot @ Vector((math.cos(ang) * w_rad, math.sin(ang) * w_rad, w_z))))
            cuff_rings.append(ring)
        for iv in range(len(cuff_rings) - 1):
            for iu in range(u_segs):
                iun = (iu + 1) % u_segs
                f = bm.faces.new((cuff_rings[iv][iu], cuff_rings[iv][iun], cuff_rings[iv + 1][iun], cuff_rings[iv + 1][iu]))
                f.material_index = 0

        # Soft plush scalloped wrist cuff sitting snugly AT the wrist right above hand (EXACT Hand Image 1!)
        f_dir = (wr - el).normalized()
        f_rot = f_dir.to_track_quat('-Z', 'Y').to_matrix()
        wc_center = wr + f_dir * 0.006  # right at wrist joint above plump hand!
        wc_u, wc_v = 32, 12
        wc_grid = []
        for iu in range(wc_u):
            u = 2.0 * math.pi * iu / wc_u
            scallop = 1.0 + 0.14 * abs(math.sin(u * 4.0))  # 8 cute soft scalloped billows!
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
    sol.thickness = 0.0035
    bpy.ops.object.select_all(action='DESELECT')
    blouse_obj.select_set(True)
    bpy.context.view_layer.objects.active = blouse_obj
    bpy.ops.object.modifier_apply(modifier="CuffThick")
    smart_uv_fallback(blouse_obj)

    # 4) Tailored Red Collar Ribbon Bow + Large Round Gold Center Brooch + Crisp Ribbon Tails PROUD of blouse!
    rbm = bmesh.new()
    bow_c = Vector((0.0, -0.102, 0.684))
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
            t_rads.append((0.0035, 0.0095 + 0.006 * t))
        add_tube_along_curve(rbm, t_pts, t_rads, segs=8, mat_idx=0, cap_start=True, cap_end=True)

    neck_bow_obj = finalize_mesh("Mesh_Neck_Bow", rbm, col, [mats["red_bow"], mats["gold"]], smooth=True)
    smart_uv_fallback(neck_bow_obj)
    return blouse_obj, neck_bow_obj


# ---------------------------------------------------------------------------
# 6. PLAID PLEATED SKIRT, CONTINUOUS RUFFLED PETTICOAT, PIGGY APRON & PINAFORE
# ---------------------------------------------------------------------------
def build_skirt_apron_pinafore(col, mats):
    # A) Crimson-Pink Plaid Pleated Flared Skirt (Z = 0.334..0.542 so white ruffled petticoat frames bottom cleanly!)
    sbm = bmesh.new()
    suv = sbm.loops.layers.uv.new("UVMap")
    u_segs = 72  # 18 crisp accordion pleats x 4 verts per pleat!
    v_steps = 12
    rings = []
    for iv in range(v_steps + 1):
        t = iv / v_steps  # 0 = waist (0.542), 1 = hem (0.334)
        z = 0.542 - t * 0.208
        # Bell flare matching View 1 & View 3 silhouette (span ~0.41m at bottom!)
        rx = 0.118 + 0.095 * (t ** 0.85)
        ry = 0.102 + 0.088 * (t ** 0.85)
        pleat_amp = 0.013 * (t ** 0.75)
        ring = []
        for iu in range(u_segs):
            ang = 2.0 * math.pi * iu / u_segs
            pleat = math.cos(18.0 * ang) * pleat_amp
            px = math.sin(ang) * (rx + pleat)
            py = -math.cos(ang) * (ry + pleat)
            ring.append(sbm.verts.new(Vector((px, py, z))))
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
    sol.thickness = 0.008
    bpy.ops.object.select_all(action='DESELECT')
    skirt_obj.select_set(True)
    bpy.context.view_layer.objects.active = skirt_obj
    bpy.ops.object.modifier_apply(modifier="SkirtThick")

    # B) Continuous Sinusoidal White Scalloped Petticoat Hem (Z = 0.296..0.348, plush rounded cloud scallops!)
    pbm = bmesh.new()
    u_segs = 120
    rings = []
    for iv, (z, rx, ry, wave_r, wave_z) in enumerate([
        (0.352, 0.188, 0.168, 0.000, 0.000),
        (0.328, 0.212, 0.192, 0.009, 0.004),
        (0.305, 0.220, 0.200, 0.014, 0.010),
        (0.298, 0.206, 0.188, 0.008, 0.006),
    ]):
        ring = []
        for iu in range(u_segs):
            ang = 2.0 * math.pi * iu / u_segs
            # Smooth plush rounded scallops (20 lobes)
            sc = (abs(math.sin(ang * 10.0))) ** 0.65
            r_x = rx + wave_r * sc
            r_y = ry + wave_r * sc
            zz = z - wave_z * sc
            ring.append(pbm.verts.new(Vector((math.sin(ang) * r_x, -math.cos(ang) * r_y, zz))))
        rings.append(ring)
    for iv in range(len(rings) - 1):
        for iu in range(u_segs):
            iun = (iu + 1) % u_segs
            f = pbm.faces.new((rings[iv][iu], rings[iv + 1][iu], rings[iv + 1][iun], rings[iv][iun]))
            f.material_index = 0
    petti_obj = finalize_mesh("Mesh_Skirt_Petticoat", pbm, col, [mats["white_cloth"]], smooth=True)
    sol = petti_obj.modifiers.new("PettiThick", 'SOLIDIFY')
    sol.thickness = 0.007
    bpy.ops.object.select_all(action='DESELECT')
    petti_obj.select_set(True)
    bpy.context.view_layer.objects.active = petti_obj
    bpy.ops.object.modifier_apply(modifier="PettiThick")
    smart_uv_fallback(petti_obj)

    # C) Front Pink Scalloped Apron with Embroidered Piggy + Golden Laurel Wreath!
    abm = bmesh.new()
    auv = abm.loops.layers.uv.new("UVMap")
    rows, cols = 14, 18
    grid = []
    for r in range(rows):
        vr = r / (rows - 1)  # 0 = waist (Z=0.530), 1 = bottom apron curve (Z=0.338)
        row = []
        for c in range(cols):
            vc = (c / (cols - 1)) * 2.0 - 1.0  # -1..1
            # Rounded apron shield silhouette tapering nicely at bottom corners
            corner_round = math.sqrt(max(0.18, 1.0 - max(0.0, (vr - 0.55) / 0.45) ** 2 * (vc * vc) * 0.48))
            ang = vc * 0.68 * corner_round
            z = 0.530 - vr * 0.185 * (0.86 + 0.14 * math.cos(vc * math.pi * 0.5))
            # Cleanly clear plaid skirt pleats (pleat_amp = 0.013 -> use +0.020 clearance so ZERO pleat poke-through!)
            t_sk = (0.542 - z) / 0.208
            rx = 0.118 + 0.095 * (t_sk ** 0.85) + 0.020
            ry = 0.102 + 0.088 * (t_sk ** 0.85) + 0.020
            px = math.sin(ang) * rx
            py = -math.cos(ang) * ry
            row.append(abm.verts.new(Vector((px, py, z))))
        grid.append(row)
    for r in range(rows - 1):
        for c in range(cols - 1):
            f = abm.faces.new((grid[r][c], grid[r + 1][c], grid[r + 1][c + 1], grid[r][c + 1]))
            f.material_index = 0
            u0, u1 = c / (cols - 1), (c + 1) / (cols - 1)
            v0, v1 = 1.0 - r / (rows - 1), 1.0 - (r + 1) / (rows - 1)
            for loop, uv in zip(f.loops, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]):
                loop[auv].uv = uv

    # White scalloped lace ruffle edging along left, bottom, and right border of the apron!
    border_pts = []
    for r in range(rows):
        border_pts.append(grid[r][0].co.copy())
    for c in range(1, cols):
        border_pts.append(grid[rows - 1][c].co.copy())
    for r in range(rows - 2, -1, -1):
        border_pts.append(grid[r][cols - 1].co.copy())
    lace_pts = []
    lace_rads = []
    for idx, p in enumerate(border_pts):
        sc = abs(math.sin(idx * 1.15))
        out_dir = Vector((p.x, p.y, -0.05)).normalized()
        lace_pts.append(p + out_dir * (0.008 + 0.005 * sc))
        lace_rads.append((0.007 + 0.004 * sc, 0.009 + 0.004 * sc))
    add_tube_along_curve(abm, lace_pts, lace_rads, segs=8, mat_idx=1, cap_start=True, cap_end=True, uv_layer=auv)

    apron_obj = finalize_mesh("Mesh_Apron", abm, col, [mats["apron"], mats["white_cloth"]], smooth=True)
    sol = apron_obj.modifiers.new("ApronThick", 'SOLIDIFY')
    sol.thickness = 0.006
    bpy.ops.object.select_all(action='DESELECT')
    apron_obj.select_set(True)
    bpy.context.view_layer.objects.active = apron_obj
    bpy.ops.object.modifier_apply(modifier="ApronThick")

    # D) Pink Pinafore Bib, Front Shoulder Straps + Gold Buckles + Back Criss-Cross Straps + Big Back Waist Bow!
    pbm = bmesh.new()
    # Front pink bib panel between suspender straps (Z = 0.54..0.645)
    bib_rows, bib_cols = 6, 8
    bgrid = []
    for r in range(bib_rows):
        vr = r / (bib_rows - 1)
        row = []
        for c in range(bib_cols):
            vc = (c / (bib_cols - 1)) * 2.0 - 1.0
            ang = vc * 0.44
            z = 0.645 - vr * 0.110
            rx = 0.120
            ry = 0.105
            row.append(pbm.verts.new(Vector((math.sin(ang) * rx, -math.cos(ang) * ry, z))))
        bgrid.append(row)
    for r in range(bib_rows - 1):
        for c in range(bib_cols - 1):
            f = pbm.faces.new((bgrid[r][c], bgrid[r + 1][c], bgrid[r + 1][c + 1], bgrid[r][c + 1]))
            f.material_index = 0
    bmesh.ops.solidify(pbm, geom=list(pbm.faces), thickness=0.006)

    # 2 cute golden buttons centered on front bib
    for bz in (0.625, 0.585):
        btn = bmesh.new()
        bmesh.ops.create_uvsphere(btn, u_segments=10, v_segments=8, radius=1.0)
        for v in btn.verts:
            v.co = Vector((v.co.x * 0.010, -0.109 + v.co.y * 0.005, bz + v.co.z * 0.010))
        _merge_bm(pbm, btn, 1)

    # Front suspender straps curving smoothly OVER the broad shoulder yoke -> CRISS-CROSSING ("X") across back!
    for side in (-1, 1):
        strap_pts = [
            Vector((side * 0.062, -0.104, 0.540)),
            Vector((side * 0.064, -0.103, 0.630)),
            Vector((side * 0.078, -0.078, 0.692)),
            Vector((side * 0.084,  0.000, 0.710)),
            Vector((side * 0.072,  0.082, 0.690)),
            Vector((side * 0.025,  0.106 + (0.005 if side > 0 else 0.0), 0.638)),
            Vector((-side * 0.025, 0.107 + (0.005 if side > 0 else 0.0), 0.592)),
            Vector((-side * 0.064, 0.104, 0.540)),
        ]
        add_tube_along_curve(pbm, strap_pts, (0.0055, 0.0135), segs=8, mat_idx=0)

        # Gold suspender buckle + round button cleanly BELOW red bow loops (Z = 0.636, Image 2!)
        bk = bmesh.new()
        bmesh.ops.create_cube(bk, size=1.0)
        for v in bk.verts:
            v.co = Vector((side * 0.064 + v.co.x * 0.024, -0.108 + v.co.y * 0.008, 0.638 + v.co.z * 0.020))
        bmesh.ops.bevel(bk, geom=list(bk.edges), offset=0.0025, segments=2, affect='EDGES')
        _merge_bm(pbm, bk, 1)
        b_dot = bmesh.new()
        bmesh.ops.create_uvsphere(b_dot, u_segments=10, v_segments=8, radius=1.0)
        for v in b_dot.verts:
            v.co = Vector((side * 0.064 + v.co.x * 0.0085, -0.112 + v.co.y * 0.005, 0.629 + v.co.z * 0.0085))
        _merge_bm(pbm, b_dot, 1)

    pinafore_obj = finalize_mesh("Mesh_Pinafore_Straps", pbm, col, [mats["pinafore_pink"], mats["gold"]], smooth=True)
    smart_uv_fallback(pinafore_obj)

    # E) Large Sculpted Pink Back Waist Bow + Long Flowing Ribbon Tails (View 3 & View 4 signature!)
    bbow_bm = bmesh.new()
    add_sculpted_bow(
        bbow_bm, Vector((0.0, 0.130, 0.525)),
        Euler((math.radians(-14.0), 0.0, math.radians(180.0)), 'XYZ'),
        scale=1.95, mat_idx=0, tail_len=0.0, uv_layer=None
    )
    # Two long graceful flowing pink ribbon tails draping over back of skirt down to Z = 0.345!
    for side in (-1, 1):
        pts, rads = [], []
        for i in range(12):
            t = i / 11.0
            px = side * (0.022 + 0.055 * (t ** 1.05))
            pz = 0.515 - 0.172 * t
            t_sk = (0.542 - pz) / 0.224
            py = 0.102 + 0.088 * (t_sk ** 0.85) + 0.028 + 0.008 * math.sin(t * math.pi)
            pts.append(Vector((px, py, pz)))
            rads.append((0.006, 0.020 + 0.016 * t))
        add_tube_along_curve(bbow_bm, pts, rads, segs=8, mat_idx=0, cap_start=True, cap_end=True)

    back_bow_obj = finalize_mesh("Mesh_Back_Bow", bbow_bm, col, [mats["pinafore_pink"]], smooth=True)
    smart_uv_fallback(back_bow_obj)
    return skirt_obj, petti_obj, apron_obj, pinafore_obj, back_bow_obj


# ---------------------------------------------------------------------------
# 7. BROWN LEATHER WAIST BELT + TWO SUBD-BEVELED HIP SATCHEL POUCHES
# ---------------------------------------------------------------------------
def build_belt_and_pouches(col, mats):
    bm = bmesh.new()
    # Seamless closed brown leather waist belt encircling waist cleanly outside apron & pinafore
    u_segs = 44
    belt_pts = []
    for iu in range(u_segs):
        ang = 2.0 * math.pi * iu / u_segs
        px = math.sin(ang) * 0.140
        py = -math.cos(ang) * 0.125
        belt_pts.append(Vector((px, py, 0.536)))
    add_tube_along_curve(bm, belt_pts, (0.014, 0.018), segs=12, mat_idx=0, closed_loop=True)

    # Brass belt buckle rings / rivets along front waist (matching View 1 & View 2!)
    for ang_deg in (-28, 0, 28):
        ang = math.radians(ang_deg)
        stud = bmesh.new()
        bmesh.ops.create_uvsphere(stud, u_segments=12, v_segments=8, radius=1.0)
        for v in stud.verts:
            v.co = Vector((
                math.sin(ang) * 0.145 + v.co.x * 0.015,
                -math.cos(ang) * 0.132 + v.co.y * 0.009,
                0.536 + v.co.z * 0.015,
            ))
        _merge_bm(bm, stud, 1)

    # Two Cute SubD-Beveled Brown Leather Satchel Pouches on Left & Right Hips!
    for side in (-1, 1):
        p_center = Vector((side * 0.160, -0.026, 0.478))
        p_rot = Euler((math.radians(8.0), math.radians(-side * 16.0), math.radians(side * 68.0)), 'XYZ').to_matrix()

        # Pouch body (beveled rounded satchel box)
        pb = bmesh.new()
        bmesh.ops.create_cube(pb, size=1.0)
        for v in pb.verts:
            # Slightly wider & plumper at bottom like real fantasy pouch
            bot_w = 1.12 if v.co.z < 0 else 0.94
            v.co = Vector((v.co.x * 0.068 * bot_w, v.co.y * 0.042 * bot_w, v.co.z * 0.072))
        bmesh.ops.bevel(pb, geom=list(pb.edges), offset=0.011, segments=3, affect='EDGES')
        for v in pb.verts:
            v.co = p_center + p_rot @ v.co
        _merge_bm(bm, pb, 0)

        # Overhanging curved satchel flap
        fl = bmesh.new()
        bmesh.ops.create_cube(fl, size=1.0)
        for v in fl.verts:
            v.co = Vector((v.co.x * 0.072, -0.012 + v.co.y * 0.032, 0.020 + v.co.z * 0.038))
        bmesh.ops.bevel(fl, geom=list(fl.edges), offset=0.008, segments=2, affect='EDGES')
        for v in fl.verts:
            v.co = p_center + p_rot @ v.co
        _merge_bm(bm, fl, 0)

        # Gold clasp tab centered on satchel front flap (offset forward 4mm so zero z-fighting)
        cl = bmesh.new()
        bmesh.ops.create_cube(cl, size=1.0)
        for v in cl.verts:
            v.co = Vector((v.co.x * 0.016, -0.029 + v.co.y * 0.008, 0.006 + v.co.z * 0.022))
        bmesh.ops.bevel(cl, geom=list(cl.edges), offset=0.0025, segments=2, affect='EDGES')
        for v in cl.verts:
            v.co = p_center + p_rot @ v.co
        _merge_bm(bm, cl, 1)

        # Leather hanging strap connecting pouch cleanly to waist belt
        st = bmesh.new()
        bmesh.ops.create_cube(st, size=1.0)
        for v in st.verts:
            v.co = p_center + p_rot @ Vector((v.co.x * 0.024, 0.006 + v.co.y * 0.016, 0.048 + v.co.z * 0.032))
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

        # 1) Grounded Flat Sole + Welt (Z = 0.000..0.028, mat 1: M_Boot_Sole)
        sole = bmesh.new()
        bmesh.ops.create_uvsphere(sole, u_segments=24, v_segments=14, radius=1.0)
        for v in sole.verts:
            # Elongated boot footprint: wider rounded toe (-Y), snug heel (+Y), flat sole bottom Z=0.000!
            sx = v.co.x * 0.056
            sy = v.co.y * 0.086 - 0.020
            sz = (v.co.z + 1.0) * 0.016  # 0.000..0.032
            if v.co.z < -0.55:
                sz = 0.0  # razor-flat ground contact at Z=0.000!
            v.co = Vector((cx + sx, sy, sz))
        _merge_bm(bm, sole, 1)

        # 2) Chunky Rounded Brown Boot Vamp / Toe Box (mat 0: M_Leather_Brown)
        vamp = bmesh.new()
        bmesh.ops.create_uvsphere(vamp, u_segments=24, v_segments=16, radius=1.0)
        for v in vamp.verts:
            sx = v.co.x * 0.054
            sy = v.co.y * 0.082 - 0.020
            sz = 0.024 + (v.co.z + 1.0) * 0.032
            if v.co.y < 0:
                sz *= (1.0 - 0.10 * (-v.co.y))  # cute plump rounded toe dome
            if v.co.z < -0.6:
                sz = 0.020
            v.co = Vector((cx + sx, sy, sz))
        _merge_bm(bm, vamp, 0)

        # 3) Brown Leather Boot Shaft rising from ankle to fur cuff (Z = 0.055..0.178)
        shaft_pts = [
            Vector((cx, 0.006, 0.055)),
            Vector((cx, 0.006, 0.100)),
            Vector((cx, 0.006, 0.145)),
            Vector((cx, 0.006, 0.180)),
        ]
        shaft_rads = [(0.050, 0.054), (0.049, 0.052), (0.054, 0.056), (0.058, 0.059)]
        add_tube_along_curve(bm, shaft_pts, shaft_rads, segs=20, mat_idx=0)

        # 4) Leather Ankle Strap + Gold Outer Buckle (Z = 0.115, matching View 1, 2, 3!)
        strap_pts = []
        for iu in range(25):
            ang = 2.0 * math.pi * (iu % 24) / 24
            strap_pts.append(Vector((cx + math.sin(ang) * 0.054, 0.006 - math.cos(ang) * 0.056, 0.116)))
        add_tube_along_curve(bm, strap_pts, (0.008, 0.011), segs=8, mat_idx=0, cap_start=False, cap_end=False)

        # Gold ankle buckle on front-outer side of each boot
        bk = bmesh.new()
        bmesh.ops.create_cube(bk, size=1.0)
        ang_b = side * math.radians(38.0)
        b_rot = Euler((0.0, 0.0, -ang_b), 'XYZ').to_matrix()
        b_pos = Vector((cx + math.sin(ang_b) * 0.059, 0.006 - math.cos(ang_b) * 0.061, 0.116))
        for v in bk.verts:
            v.co = b_pos + b_rot @ Vector((v.co.x * 0.025, v.co.y * 0.010, v.co.z * 0.024))
        bmesh.ops.bevel(bk, geom=list(bk.edges), offset=0.0025, segments=2, affect='EDGES')
        _merge_bm(bm, bk, 2)

        # 5) Fluffy Sculpted Cream Fur Cuff around boot top (Z = 0.168..0.215, mat 3: M_Cream_Fur)
        # Continuous plush wavy torus with organic cloud-puff lobes (NOT loose spheres!)
        u_segs, v_segs = 36, 14
        R_maj = 0.058
        R_min = 0.022
        fur_grid = []
        for iu in range(u_segs):
            u = 2.0 * math.pi * iu / u_segs
            # 10 soft fluffy fur scallops around cuff
            fluff = 1.0 + 0.18 * math.sin(u * 10.0) + 0.08 * math.cos(u * 17.0)
            row = []
            for iv in range(v_segs):
                v = 2.0 * math.pi * iv / v_segs
                r_local = R_min * fluff * (1.0 + 0.10 * math.sin(v * 3.0 + u * 5.0))
                rr = R_maj + math.cos(v) * r_local
                px = cx + math.sin(u) * rr
                py = 0.006 - math.cos(u) * rr
                pz = 0.192 + math.sin(v) * r_local * 0.95 + 0.004 * math.cos(u * 10.0)
                row.append(bm.verts.new(Vector((px, py, pz))))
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


# ---------------------------------------------------------------------------
# MAIN BUILD ENTRYPOINT
# ---------------------------------------------------------------------------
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
    total_tris = sum(len(o.data.loop_triangles) for o in all_objs)
    for o in all_objs:
        o.data.calc_loop_triangles()
    total_tris = sum(len(o.data.loop_triangles) for o in all_objs)

    # Check exact character height bounds
    min_z = min((o.matrix_world @ Vector(b)).z for o in all_objs for b in o.bound_box)
    max_z = max((o.matrix_world @ Vector(b)).z for o in all_objs for b in o.bound_box)
    print(f"BUILT {len(all_objs)} meshes | Total tris: {total_tris:,} | Z=[{min_z:.4f}, {max_z:.4f}] (height={max_z - min_z:.4f}m)")
    return all_objs


if __name__ == "__main__":
    build_all()
