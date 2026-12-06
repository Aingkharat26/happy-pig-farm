"""Brand-new from-scratch 3D Chibi Shopkeeper NPC (PinkPigGirl Vendor) + Vendor_Wave_Loop."""
import os
import math
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

OUT_DIR = r"D:\ModelPigHappyPigFarm\VendorNPC_PinkPigGirl"
TEX_DIR = os.path.join(OUT_DIR, "textures")
RENDER_DIR = os.path.join(OUT_DIR, "renders")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.fps = 30
    return scene


def make_mat(name, tex_file, roughness=0.72, metallic=0.0, specular=0.25):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if tex_file:
        img = bpy.data.images.load(os.path.join(TEX_DIR, tex_file), check_existing=True)
        img.pack()
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def finalize_mesh(bm, name, mat, collection, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, mesh)
    collection.objects.link(ob)
    if mat is not None:
        if isinstance(mat, list):
            for m in mat:
                ob.data.materials.append(m)
        else:
            ob.data.materials.append(mat)
    if not ob.data.uv_layers:
        ob.data.uv_layers.new(name="UVMap")
    return ob


def smart_uv_box(ob):
    """Reliable zero-error UV unwrap using Blender's Smart UV Project."""
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")


def add_uv_sphere(bm, center, rx, ry, rz, segs=24, rings=16, mat_idx=0):
    ret = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    verts = ret["verts"]
    for v in verts:
        v.co.x = v.co.x * rx + center[0]
        v.co.y = v.co.y * ry + center[1]
        v.co.z = v.co.z * rz + center[2]
    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
    return verts


def add_tapered_tube(bm, pts_radii, segs=12, mat_idx=0, cap_ends=True):
    rings = []
    n_pts = len(pts_radii)
    for i, (pos, rx, ry) in enumerate(pts_radii):
        if i == 0:
            tang = (pts_radii[1][0] - pos).normalized()
        elif i == n_pts - 1:
            tang = (pos - pts_radii[i - 1][0]).normalized()
        else:
            tang = (pts_radii[i + 1][0] - pts_radii[i - 1][0]).normalized()
        up = Vector((0, 1, 0)) if abs(tang.y) < 0.9 else Vector((1, 0, 0))
        side = tang.cross(up).normalized()
        ortho = side.cross(tang).normalized()
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            p = pos + side * (math.cos(ang) * rx) + ortho * (math.sin(ang) * ry)
            ring.append(bm.verts.new(p))
        rings.append(ring)

    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx

    if cap_ends:
        for end_idx, ring, sign in ((0, rings[0], -1), (n_pts - 1, rings[-1], 1)):
            pos, rx, ry = pts_radii[end_idx]
            tang = (pts_radii[1][0] - pos).normalized() if end_idx == 0 else (pos - pts_radii[end_idx - 1][0]).normalized()
            tip = bm.verts.new(pos + tang * (sign * min(rx, ry) * 0.65))
            for s in range(segs):
                sn = (s + 1) % segs
                verts = (ring[sn], ring[s], tip) if sign < 0 else (ring[s], ring[sn], tip)
                f = bm.faces.new(verts)
                f.material_index = mat_idx


def build_head_and_face(col, mats):
    bm = bmesh.new()
    verts = add_uv_sphere(bm, (0, 0, 0.88), 0.215, 0.198, 0.202, segs=32, rings=24)
    for v in verts:
        dz = v.co.z - 0.88
        if dz < 0:
            t = min(1.0, abs(dz) / 0.20)
            v.co.x *= 1.0 + 0.06 * math.sin(t * math.pi)
            if v.co.y < -0.05:
                v.co.y -= 0.012 * math.sin(t * math.pi)
    for sx in (-1, 1):
        add_uv_sphere(bm, (sx * 0.215, 0.01, 0.865), 0.032, 0.024, 0.040, segs=14, rings=10)
    add_uv_sphere(bm, (0, -0.198, 0.848), 0.014, 0.014, 0.011, segs=12, rings=8)

    head_ob = finalize_mesh(bm, "Head_Face", mats["face"], col)
    smart_uv_box(head_ob)
    # Front-project UV onto T_Vendor_Face.png for front-facing cheeks & face (keeps non-zero area everywhere)
    me = head_ob.data
    uv_layer = me.uv_layers.active.data
    for poly in me.polygons:
        if poly.normal.y < -0.15:
            for li in poly.loop_indices:
                v = me.vertices[me.loops[li].vertex_index].co
                u = 0.5 + (v.x / 0.44)
                w = 0.5 + ((v.z - 0.88) / 0.42)
                uv_layer[li].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, w)))
        else:
            for li in poly.loop_indices:
                uv_layer[li].uv = (0.04 + 0.04 * ((li % 3) == 1), 0.04 + 0.04 * ((li % 3) == 2))

    bm_e = bmesh.new()
    for sx in (-1, 1):
        ex = sx * 0.074
        add_uv_sphere(bm_e, (ex, -0.186, 0.878), 0.046, 0.018, 0.048, segs=24, rings=16, mat_idx=0)
        # Soft happy rounded upper lash arch (NOT angry slanted!)
        lash_pts = [
            (Vector((ex - 0.044 * sx, -0.194, 0.896)), 0.006, 0.006),
            (Vector((ex - 0.022 * sx, -0.199, 0.922)), 0.009, 0.007),
            (Vector((ex, -0.201, 0.928)), 0.010, 0.007),
            (Vector((ex + 0.026 * sx, -0.197, 0.920)), 0.009, 0.007),
            (Vector((ex + 0.046 * sx, -0.190, 0.898)), 0.006, 0.006),
        ]
        add_tapered_tube(bm_e, lash_pts, segs=8, mat_idx=1)
        # Gentle cheerful curved eyebrows
        brow_pts = [
            (Vector((ex - 0.028 * sx, -0.188, 0.950)), 0.0055, 0.0045),
            (Vector((ex, -0.192, 0.957)), 0.0065, 0.0050),
            (Vector((ex + 0.028 * sx, -0.188, 0.950)), 0.0055, 0.0045),
        ]
        add_tapered_tube(bm_e, brow_pts, segs=8, mat_idx=2)

    # Cheerful happy D-shaped open smile (flat top lip, smiling curve below)
    mv = add_uv_sphere(bm_e, (0, -0.193, 0.796), 0.036, 0.014, 0.022, segs=18, rings=12, mat_idx=3)
    for v in mv:
        if v.co.z > 0.802:
            v.co.z = 0.802 + (v.co.z - 0.802) * 0.15
    tv = add_uv_sphere(bm_e, (0, -0.200, 0.788), 0.022, 0.010, 0.010, segs=14, rings=10, mat_idx=4)
    for v in tv:
        if v.co.z > 0.793:
            v.co.z = 0.793 + (v.co.z - 0.793) * 0.20

    eyes_ob = finalize_mesh(bm_e, "Eyes_And_Features", [mats["eye"], mats["dark"], mats["hair"], mats["mouth"], mats["tongue"]], col)
    smart_uv_box(eyes_ob)
    me_e = eyes_ob.data
    uv_e = me_e.uv_layers.active.data
    for poly in me_e.polygons:
        if poly.material_index == 0 and poly.normal.y < -0.1:
            cx_eye = 0.074 if me_e.vertices[poly.vertices[0]].co.x > 0 else -0.074
            for li in poly.loop_indices:
                v = me_e.vertices[me_e.loops[li].vertex_index].co
                u = 0.5 + (v.x - cx_eye) / 0.095
                w = 0.5 + (v.z - 0.878) / 0.102
                uv_e[li].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, w)))

    eyes_ob.shape_key_add(name="Basis", from_mix=False)
    sk_blink = eyes_ob.shape_key_add(name="Blink", from_mix=False)
    basis_kb = eyes_ob.data.shape_keys.key_blocks["Basis"]
    eye_vs, lash_vs = set(), set()
    for poly in me_e.polygons:
        if poly.material_index == 0:
            eye_vs.update(poly.vertices)
        elif poly.material_index == 1:
            lash_vs.update(poly.vertices)
    for vi in eye_vs:
        co = basis_kb.data[vi].co.copy()
        co.z = 0.865 + (co.z - 0.865) * 0.10
        sk_blink.data[vi].co = co
    for vi in lash_vs:
        co = basis_kb.data[vi].co.copy()
        co.z = 0.868 + (co.z - 0.925) * 0.25
        sk_blink.data[vi].co = co
    sk_blink.value = 0.0
    return head_ob, eyes_ob


def build_hair_and_bonnet(col, mats):
    bm = bmesh.new()
    verts = add_uv_sphere(bm, (0, 0.022, 0.90), 0.232, 0.218, 0.218, segs=32, rings=22)
    for v in verts:
        if v.co.y < -0.06 and v.co.z < 0.98:
            v.co.y = -0.06 + (v.co.y + 0.06) * 0.20

    bang_specs = [
        (-0.11, -0.175, 1.02, -0.145, -0.190, 0.935, 0.042),
        (-0.045, -0.195, 1.04, -0.055, -0.206, 0.945, 0.045),
        (0.015, -0.198, 1.04, 0.025, -0.208, 0.942, 0.046),
        (0.075, -0.190, 1.03, 0.085, -0.202, 0.945, 0.044),
        (0.13, -0.165, 1.01, 0.155, -0.180, 0.930, 0.040),
    ]
    for x0, y0, z0, x1, y1, z1, r in bang_specs:
        pts = [
            (Vector((x0, y0, z0)), r * 0.85, r * 0.55),
            (Vector(((x0 + x1) * 0.5, (y0 + y1) * 0.5 - 0.012, (z0 + z1) * 0.5)), r, r * 0.58),
            (Vector((x1, y1, z1)), r * 0.45, r * 0.35),
        ]
        add_tapered_tube(bm, pts, segs=12)

    for sx in (-1, 1):
        pts = [
            (Vector((sx * 0.19, -0.06, 0.96)), 0.042, 0.036),
            (Vector((sx * 0.21, -0.10, 0.84)), 0.038, 0.034),
            (Vector((sx * 0.18, -0.11, 0.74)), 0.022, 0.022),
        ]
        add_tapered_tube(bm, pts, segs=12)

    hair_main = finalize_mesh(bm, "Hair_Main", mats["hair"], col)
    smart_uv_box(hair_main)

    bm_b = bmesh.new()
    for sx in (-1, 1):
        # 13 plump overlapping braid plaits for thick, lush continuous braids
        for k in range(13):
            t = k / 12.0
            bx = sx * (0.205 + 0.055 * math.sin(t * math.pi * 0.85))
            by = 0.045 - 0.035 * t + 0.008 * ((-1) ** k)
            bz = 0.81 - 0.34 * t
            rx = 0.038 * (1.0 - 0.26 * t)
            ry = 0.032 * (1.0 - 0.26 * t)
            rz = 0.034 * (1.0 - 0.20 * t)
            add_uv_sphere(bm_b, (bx + sx * 0.011 * ((-1) ** k), by, bz), rx, ry, rz, segs=12, rings=10, mat_idx=0)
        rz_tie = 0.49
        rx_tie = sx * 0.242
        add_uv_sphere(bm_b, (rx_tie, 0.015, rz_tie), 0.024, 0.022, 0.018, segs=12, rings=8, mat_idx=1)
        for bs in (-1, 1):
            add_uv_sphere(bm_b, (rx_tie + bs * 0.024, 0.010, rz_tie + 0.006), 0.022, 0.010, 0.016, segs=10, rings=8, mat_idx=1)

    hair_braids = finalize_mesh(bm_b, "Hair_Braids", [mats["hair"], mats["red"]], col)
    smart_uv_box(hair_braids)

    bm_h = bmesh.new()
    tilt = Euler((math.radians(-14.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    bonnet_verts = add_uv_sphere(bm_h, (0, 0, 0), 0.245, 0.228, 0.145, segs=32, rings=18, mat_idx=0)
    for v in bonnet_verts:
        if v.co.z < -0.02:
            v.co.z = -0.02 + (v.co.z + 0.02) * 0.35
        v.co = (tilt @ v.co) + Vector((0.0, 0.035, 1.035))

    for i in range(17):
        ang = math.radians(-115 + i * (230 / 16))
        px = math.sin(ang) * 0.238
        py = -math.cos(ang) * 0.222
        p = (tilt @ Vector((px, py, -0.018))) + Vector((0.0, 0.035, 1.035))
        add_uv_sphere(bm_h, p, 0.036, 0.036, 0.026, segs=12, rings=8, mat_idx=0)

    flower_specs = [
        (0.0, -0.215, 0.075, 1),
        (-0.145, -0.165, 0.055, 2),
        (0.145, -0.165, 0.055, 2),
        (-0.205, -0.040, 0.045, 1),
        (0.205, -0.040, 0.045, 1),
    ]
    for fx, fy, fz, m_petal in flower_specs:
        base = (tilt @ Vector((fx, fy, fz))) + Vector((0.0, 0.035, 1.035))
        for p_i in range(5):
            a = 2.0 * math.pi * p_i / 5.0
            po = Vector((math.cos(a) * 0.020, math.sin(a) * 0.008, math.sin(a) * 0.018))
            add_uv_sphere(bm_h, base + po, 0.015, 0.012, 0.015, segs=10, rings=8, mat_idx=m_petal)
        add_uv_sphere(bm_h, base + Vector((0, -0.008, 0)), 0.011, 0.010, 0.011, segs=10, rings=8, mat_idx=3)

    hat_ob = finalize_mesh(bm_h, "Hat_Bonnet", [mats["white"], mats["pink"], mats["red"], mats["gold"]], col)
    smart_uv_box(hat_ob)
    return hair_main, hair_braids, hat_ob


def build_body_hands_and_outfit(col, mats):
    bm_s = bmesh.new()
    add_tapered_tube(bm_s, [(Vector((0, 0, 0.62)), 0.048, 0.046), (Vector((0, 0, 0.72)), 0.044, 0.042)], segs=14)
    for sx in (-1, 1):
        add_tapered_tube(bm_s, [
            (Vector((sx * 0.068, 0, 0.30)), 0.042, 0.042),
            (Vector((sx * 0.068, 0, 0.16)), 0.036, 0.036),
        ], segs=14)
    body_skin = finalize_mesh(bm_s, "Body_Skin", mats["skin"], col)
    smart_uv_box(body_skin)

    bm_a = bmesh.new()
    for sx in (-1, 1):
        p_sh = Vector((sx * 0.135, 0.0, 0.595))
        p_el = Vector((sx * 0.215, 0.0, 0.495))
        p_wr = Vector((sx * 0.280, -0.010, 0.395))
        add_tapered_tube(bm_a, [(p_sh, 0.034, 0.034), (p_el, 0.028, 0.028), (p_wr, 0.023, 0.022)], segs=14)

        arm_dir = (p_wr - p_el).normalized()
        palm_c = p_wr + arm_dir * 0.030
        pv = add_uv_sphere(bm_a, palm_c, 0.028, 0.017, 0.030, segs=16, rings=12)
        rot_m = Matrix.Rotation(math.radians(-42 * sx), 3, "Y")
        for v in pv:
            v.co = palm_c + rot_m @ (v.co - palm_c)

        finger_specs = [
            (-0.024, -0.014, 0.032, 0.0085, 36.0),
            (-0.016, -0.002, 0.038, 0.0072, 12.0),
            (-0.004, -0.002, 0.041, 0.0074, 2.0),
            (0.009,  -0.001, 0.038, 0.0070, -8.0),
            (0.021,   0.002, 0.032, 0.0064, -18.0),
        ]
        for idx, (lat, f_off, flen, frad, spr_deg) in enumerate(finger_specs):
            f_start = palm_c + rot_m @ Vector((lat * sx * 0.85, f_off, -0.016 if idx == 0 else -0.026))
            f_dir = (rot_m @ Euler((0, math.radians(spr_deg * sx), 0), "XYZ").to_matrix() @ Vector((0, 0, -1))).normalized()
            f_mid = f_start + f_dir * (flen * 0.55)
            f_tip = f_start + f_dir * flen
            add_tapered_tube(bm_a, [
                (f_start, frad, frad * 0.95),
                (f_mid, frad * 0.92, frad * 0.90),
                (f_tip, frad * 0.72, frad * 0.72),
            ], segs=10)

    arms_ob = finalize_mesh(bm_a, "Arms_Hands_5Fingers", mats["skin"], col)
    smart_uv_box(arms_ob)

    bm_bl = bmesh.new()
    add_tapered_tube(bm_bl, [
        (Vector((0, 0, 0.44)), 0.115, 0.095),
        (Vector((0, 0, 0.56)), 0.118, 0.098),
        (Vector((0, 0, 0.64)), 0.088, 0.075),
    ], segs=24, mat_idx=0)
    for sx in (-1, 1):
        add_uv_sphere(bm_bl, (sx * 0.155, 0.0, 0.565), 0.062, 0.058, 0.062, segs=18, rings=14, mat_idx=0)
    add_uv_sphere(bm_bl, (0, -0.088, 0.618), 0.020, 0.016, 0.016, segs=12, rings=8, mat_idx=1)
    for sx in (-1, 1):
        add_uv_sphere(bm_bl, (sx * 0.032, -0.088, 0.620), 0.026, 0.012, 0.020, segs=12, rings=8, mat_idx=1)
        add_tapered_tube(bm_bl, [
            (Vector((sx * 0.012, -0.088, 0.612)), 0.010, 0.005),
            (Vector((sx * 0.024, -0.095, 0.570)), 0.014, 0.005),
        ], segs=8, mat_idx=1)

    blouse_ob = finalize_mesh(bm_bl, "Outfit_Blouse", [mats["white"], mats["red"]], col)
    smart_uv_box(blouse_ob)

    bm_sk = bmesh.new()
    # Flat-bottomed bell skirt (no downward cone cap sticking between legs!)
    add_tapered_tube(bm_sk, [
        (Vector((0, 0, 0.46)), 0.122, 0.104),
        (Vector((0, 0, 0.36)), 0.168, 0.148),
        (Vector((0, 0, 0.25)), 0.210, 0.188),
        (Vector((0, 0, 0.252)), 0.020, 0.020),
    ], segs=32, mat_idx=0, cap_ends=False)
    # Close top and bottom cleanly with flat fans
    bmesh.ops.contextual_create(bm_sk, geom=[e for e in bm_sk.edges if e.is_boundary])
    for i in range(24):
        ang = 2.0 * math.pi * i / 24.0
        add_uv_sphere(bm_sk, (math.cos(ang) * 0.205, math.sin(ang) * 0.184, 0.245), 0.032, 0.032, 0.026, segs=10, rings=8, mat_idx=1)
    bmesh.ops.recalc_face_normals(bm_sk, faces=bm_sk.faces)
    skirt_ob = finalize_mesh(bm_sk, "Outfit_PinkDress", [mats["pink"], mats["white"]], col)
    smart_uv_box(skirt_ob)

    # Clean thick decorative apron box-shell (zero degenerate/duplicate verts!)
    bm_ap = bmesh.new()
    rows, cols_ap = 10, 14
    thick = 0.010
    outer_g, inner_g = [], []
    for r in range(rows):
        v_t = r / (rows - 1)
        z = 0.448 - v_t * 0.192
        rad_x = 0.132 + v_t * 0.088
        rad_y = 0.118 + v_t * 0.082
        ro, ri = [], []
        for c in range(cols_ap):
            u_t = c / (cols_ap - 1)
            ang = math.radians(-140 + u_t * 100)
            ca, sa = math.cos(ang), math.sin(ang)
            ro.append(bm_ap.verts.new((ca * (rad_x + thick), sa * (rad_y + thick), z)))
            ri.append(bm_ap.verts.new((ca * rad_x, sa * rad_y, z)))
        outer_g.append(ro)
        inner_g.append(ri)
    for r in range(rows - 1):
        for c in range(cols_ap - 1):
            bm_ap.faces.new((outer_g[r][c], outer_g[r][c + 1], outer_g[r + 1][c + 1], outer_g[r + 1][c]))
            bm_ap.faces.new((inner_g[r][c + 1], inner_g[r][c], inner_g[r + 1][c], inner_g[r + 1][c + 1]))
    # Stitch all 4 perimeter borders
    for c in range(cols_ap - 1):
        bm_ap.faces.new((inner_g[0][c], inner_g[0][c + 1], outer_g[0][c + 1], outer_g[0][c]))
        bm_ap.faces.new((outer_g[-1][c], outer_g[-1][c + 1], inner_g[-1][c + 1], inner_g[-1][c]))
    for r in range(rows - 1):
        bm_ap.faces.new((outer_g[r][0], outer_g[r + 1][0], inner_g[r + 1][0], inner_g[r][0]))
        bm_ap.faces.new((inner_g[r][-1], inner_g[r + 1][-1], outer_g[r + 1][-1], outer_g[r][-1]))
    apron_ob = finalize_mesh(bm_ap, "Outfit_Apron", mats["apron"], col)
    smart_uv_box(apron_ob)
    me_ap = apron_ob.data
    uv_ap = me_ap.uv_layers.active.data
    for poly in me_ap.polygons:
        if poly.normal.y < -0.25:
            for li in poly.loop_indices:
                v = me_ap.vertices[me_ap.loops[li].vertex_index].co
                u = 0.5 + (v.x / 0.24)
                w = 1.0 - (0.45 - v.z) / 0.20
                uv_ap[li].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, w)))

    bm_bt = bmesh.new()
    # Closed waist belt ring (avoid z-fighting with itself)
    add_tapered_tube(bm_bt, [
        (Vector((0, 0, 0.440)), 0.130, 0.112),
        (Vector((0, 0, 0.468)), 0.130, 0.112),
    ], segs=28, mat_idx=0, cap_ends=True)
    add_uv_sphere(bm_bt, (0, -0.118, 0.454), 0.022, 0.012, 0.022, segs=12, rings=8, mat_idx=1)
    for sx in (-1, 1):
        add_uv_sphere(bm_bt, (sx * 0.148, -0.015, 0.418), 0.034, 0.038, 0.042, segs=14, rings=10, mat_idx=0)
        add_uv_sphere(bm_bt, (sx * 0.160, -0.015, 0.446), 0.032, 0.034, 0.016, segs=12, rings=8, mat_idx=0)
        add_uv_sphere(bm_bt, (sx * 0.184, -0.015, 0.422), 0.008, 0.008, 0.008, segs=8, rings=6, mat_idx=1)
    belt_ob = finalize_mesh(bm_bt, "Outfit_BeltPouches", [mats["leather"], mats["gold"]], col)
    smart_uv_box(belt_ob)

    bm_bo = bmesh.new()
    for sx in (-1, 1):
        bx = sx * 0.068
        add_uv_sphere(bm_bo, (bx, 0.0, 0.175), 0.044, 0.044, 0.024, segs=14, rings=10, mat_idx=1)
        add_tapered_tube(bm_bo, [
            (Vector((bx, 0.0, 0.055)), 0.048, 0.052),
            (Vector((bx, 0.0, 0.165)), 0.042, 0.044),
        ], segs=16, mat_idx=0)
        fv = add_uv_sphere(bm_bo, (bx, -0.030, 0.042), 0.050, 0.076, 0.042, segs=18, rings=12, mat_idx=0)
        for v in fv:
            if v.co.z < 0.0:
                v.co.z = 0.0
    boots_ob = finalize_mesh(bm_bo, "Outfit_Boots", [mats["leather"], mats["white"]], col)
    smart_uv_box(boots_ob)
    return [body_skin, arms_ob, blouse_ob, skirt_ob, apron_ob, belt_ob, boots_ob]


def build_rig_and_weights(col, meshes):
    arm_data = bpy.data.armatures.new("VendorNPC_Armature")
    rig = bpy.data.objects.new("VendorNPC_Rig", arm_data)
    col.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, deform=True):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.use_deform = deform
        b.use_connect = False
        if parent:
            b.parent = eb[parent]
        return b

    add_bone("Root", (0, 0, 0), (0, 0.15, 0), None, deform=False)
    add_bone("Hips", (0, 0, 0.42), (0, 0, 0.48), "Root")
    add_bone("Spine", (0, 0, 0.48), (0, 0, 0.56), "Hips")
    add_bone("Chest", (0, 0, 0.56), (0, 0, 0.65), "Spine")
    add_bone("Neck", (0, 0, 0.65), (0, 0, 0.71), "Chest")
    add_bone("Head", (0, 0, 0.71), (0, 0, 0.96), "Neck")

    for sx, side in ((-1, "L"), (1, "R")):
        add_bone(f"Braid_01.{side}", (sx * 0.21, 0.04, 0.80), (sx * 0.24, 0.03, 0.69), "Head")
        add_bone(f"Braid_02.{side}", (sx * 0.24, 0.03, 0.69), (sx * 0.25, 0.02, 0.58), f"Braid_01.{side}")
        add_bone(f"Braid_03.{side}", (sx * 0.25, 0.02, 0.58), (sx * 0.24, 0.01, 0.46), f"Braid_02.{side}")

    add_bone("Skirt_F", (0, -0.10, 0.44), (0, -0.18, 0.24), "Hips")
    add_bone("Skirt_B", (0, 0.10, 0.44), (0, 0.18, 0.24), "Hips")
    add_bone("Skirt_L", (-0.11, 0, 0.44), (-0.19, 0, 0.24), "Hips")
    add_bone("Skirt_R", (0.11, 0, 0.44), (0.19, 0, 0.24), "Hips")

    for sx, side in ((-1, "L"), (1, "R")):
        add_bone(f"Shoulder.{side}", (sx * 0.05, 0, 0.60), (sx * 0.135, 0, 0.595), "Chest")
        add_bone(f"UpperArm.{side}", (sx * 0.135, 0, 0.595), (sx * 0.215, 0, 0.495), f"Shoulder.{side}")
        add_bone(f"Forearm.{side}", (sx * 0.215, 0, 0.495), (sx * 0.280, -0.010, 0.395), f"UpperArm.{side}")
        add_bone(f"Hand.{side}", (sx * 0.280, -0.010, 0.395), (sx * 0.310, -0.012, 0.355), f"Forearm.{side}")

        palm_c = Vector((sx * 0.302, -0.010, 0.372))
        rot_m = Matrix.Rotation(math.radians(-42 * sx), 3, "Y")
        f_specs = [
            ("Thumb",  -0.024, -0.014, 0.032, 36.0),
            ("Index",  -0.016, -0.002, 0.038, 12.0),
            ("Middle", -0.004, -0.002, 0.041, 2.0),
            ("Ring",    0.009, -0.001, 0.038, -8.0),
            ("Pinky",   0.021,  0.002, 0.032, -18.0),
        ]
        for idx, (fn, lat, f_off, flen, spr) in enumerate(f_specs):
            f_start = palm_c + rot_m @ Vector((lat * sx * 0.85, f_off, -0.016 if idx == 0 else -0.026))
            f_dir = (rot_m @ Euler((0, math.radians(spr * sx), 0), "XYZ").to_matrix() @ Vector((0, 0, -1))).normalized()
            f_mid = f_start + f_dir * (flen * 0.52)
            f_tip = f_start + f_dir * flen
            add_bone(f"{fn}_01.{side}", f_start, f_mid, f"Hand.{side}")
            add_bone(f"{fn}_02.{side}", f_mid, f_tip, f"{fn}_01.{side}")

    for sx, side in ((-1, "L"), (1, "R")):
        add_bone(f"Thigh.{side}", (sx * 0.068, 0, 0.42), (sx * 0.068, 0, 0.24), "Hips")
        add_bone(f"Shin.{side}", (sx * 0.068, 0, 0.24), (sx * 0.068, 0, 0.06), f"Thigh.{side}")
        add_bone(f"Foot.{side}", (sx * 0.068, 0, 0.06), (sx * 0.068, -0.07, 0.015), f"Shin.{side}")
        add_bone(f"Toe.{side}", (sx * 0.068, -0.07, 0.015), (sx * 0.068, -0.11, 0.015), f"Foot.{side}")

    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"

    deform_bones = [(b.name, b.head_local.copy(), b.tail_local.copy()) for b in rig.data.bones if b.use_deform]

    def seg_dist(p, a, b):
        ab = b - a
        l2 = ab.length_squared
        if l2 < 1e-8:
            return (p - a).length
        t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
        return (p - (a + ab * t)).length

    head_locked = {"Head_Face", "Eyes_And_Features", "Hair_Main", "Hat_Bonnet"}
    arm_prefixes = ("Shoulder.", "UpperArm.", "Forearm.", "Hand.", "Thumb_", "Index_", "Middle_", "Ring_", "Pinky_")
    for ob in meshes:
        ob.parent = rig
        mod = ob.modifiers.new("Armature", "ARMATURE")
        mod.object = rig
        vgs = {bname: ob.vertex_groups.new(name=bname) for bname, _, _ in deform_bones}
        if ob.name in head_locked:
            for v in ob.data.vertices:
                vgs["Head"].add([v.index], 1.0, "REPLACE")
            continue
        for v in ob.data.vertices:
            p = v.co
            scores = []
            for bname, a, b in deform_bones:
                if "Braid_" in bname and ob.name != "Hair_Braids":
                    continue
                if ob.name == "Hair_Braids" and ("Braid_" not in bname and bname != "Head"):
                    continue
                if "Skirt_" in bname and ob.name not in ("Outfit_PinkDress", "Outfit_Apron"):
                    continue
                # Prevent arm/hand bones from ever pulling skirt, apron, belt, or boots!
                if ob.name in ("Outfit_PinkDress", "Outfit_Apron", "Outfit_BeltPouches", "Outfit_Boots"):
                    if bname.startswith(arm_prefixes) or bname in ("Head", "Neck"):
                        continue
                if ob.name in ("Outfit_PinkDress", "Outfit_Apron") and bname.startswith(("Thigh.", "Shin.", "Foot.", "Toe.")):
                    continue
                if ob.name == "Outfit_BeltPouches" and bname not in ("Hips", "Spine"):
                    continue
                if ob.name == "Outfit_Boots" and not bname.startswith(("Shin.", "Foot.", "Toe.")):
                    continue
                if ob.name == "Arms_Hands_5Fingers" and not bname.startswith(arm_prefixes):
                    continue
                if ob.name == "Outfit_Blouse":
                    # Keep central torso blouse attached to Chest/Spine, puff sleeves attached to Shoulder/UpperArm
                    if abs(p.x) < 0.125 and bname.startswith(arm_prefixes):
                        continue
                    if abs(p.x) >= 0.125 and not bname.startswith(("Shoulder.", "UpperArm.", "Chest")):
                        continue
                d = seg_dist(p, a, b)
                scores.append((d, bname))
            scores.sort(key=lambda x: x[0])
            top = scores[:4]
            inv = [1.0 / (d + 0.008) ** 2 for d, _ in top]
            tot = sum(inv)
            for w_val, (_, bname) in zip(inv, top):
                w_norm = w_val / tot
                if w_norm > 0.001:
                    vgs[bname].add([v.index], w_norm, "REPLACE")
    return rig


def author_vendor_wave_loop(scene, rig, eyes_ob):
    scene.frame_start = 1
    scene.frame_end = 90
    act = bpy.data.actions.new(name="Vendor_Wave_Loop")
    act.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = act

    def key_bone(bname, frame, rx=0.0, ry=0.0, rz=0.0):
        pb = rig.pose.bones.get(bname)
        if not pb:
            return
        pb.rotation_quaternion = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_quaternion()
        pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)

    # Sample every single frame (1..91) so sine/cosine speeds across the seam have 0 hitches and 0 pops!
    for f in range(1, 92):
        scene.frame_set(f)
        u = (f - 1) / 90.0
        tw = 2.0 * math.pi * u
        breath = math.sin(tw * 2.0)
        sway = math.sin(tw)

        key_bone("Hips", f, rx=1.0 * breath, ry=1.2 * sway, rz=1.2 * sway)
        key_bone("Spine", f, rx=1.4 * breath, ry=1.5 * sway, rz=1.0 * sway)
        key_bone("Chest", f, rx=-1.8 * breath, ry=1.8 * sway, rz=1.2 * sway)
        key_bone("Neck", f, rx=1.5 + 1.2 * math.sin(tw * 2.0 - 0.3), ry=2.0 * sway, rz=2.0)
        key_bone("Head", f, rx=-2.5 + 2.0 * math.sin(tw * 2.0 - 0.5), ry=3.5 + 2.2 * math.sin(tw - 0.4), rz=-4.5 + 1.8 * sway)

        # Left arm relaxed naturally near body (slight downward rest)
        key_bone("Shoulder.L", f, rx=0.0, ry=0.0, rz=0.0)
        key_bone("UpperArm.L", f, rx=-10.0 + 1.5 * breath, ry=0.0, rz=4.0 + 1.5 * sway)
        key_bone("Forearm.L", f, rx=0.0, ry=0.0, rz=-12.0 - 2.0 * breath)
        key_bone("Hand.L", f, rx=2.0, ry=0.0, rz=-6.0 + 1.5 * sway)
        for fn in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
            key_bone(f"{fn}_01.L", f, rx=8.0 + 1.5 * breath)
            key_bone(f"{fn}_02.L", f, rx=10.0 + 1.5 * breath)

        # Right arm RAISED UP & OUT in cheerful shopkeeper wave (verified bone local axes!)
        wave = math.sin(tw * 3.0)
        wave_lag = math.sin(tw * 3.0 - 0.55)
        key_bone("Shoulder.R", f, rx=0.0, ry=0.0, rz=-10.0 - 2.0 * wave)
        key_bone("UpperArm.R", f, rx=24.0, ry=-12.0, rz=-72.0 - 6.0 * wave)
        key_bone("Forearm.R", f, rx=20.0, ry=0.0, rz=-48.0 - 22.0 * wave)
        key_bone("Hand.R", f, rx=4.0, ry=6.0 * wave_lag, rz=-14.0 * wave_lag)
        for idx, fn in enumerate(("Thumb", "Index", "Middle", "Ring", "Pinky")):
            spr = (idx - 2) * 2.0
            key_bone(f"{fn}_01.R", f, rx=4.0 + 4.0 * (0.5 + 0.5 * wave_lag), rz=spr)
            key_bone(f"{fn}_02.R", f, rx=6.0 + 5.0 * (0.5 + 0.5 * wave_lag))

        b1, b2, b3 = math.sin(tw - 0.45), math.sin(tw - 0.85), math.sin(tw - 1.25)
        for side, w_bias in (("L", 0.0), ("R", 2.0 * wave)):
            key_bone(f"Braid_01.{side}", f, rx=2.5 + 1.8 * breath, ry=2.0 * b1, rz=-2.5 * b1 + w_bias)
            key_bone(f"Braid_02.{side}", f, rx=2.0 + 2.2 * breath, ry=2.5 * b2, rz=-3.5 * b2 + w_bias * 1.2)
            key_bone(f"Braid_03.{side}", f, rx=1.8 + 2.5 * breath, ry=3.0 * b3, rz=-4.5 * b3 + w_bias * 1.4)
        key_bone("Skirt_F", f, rx=-2.0 * breath, rz=1.2 * b1)
        key_bone("Skirt_B", f, rx=2.0 * breath, rz=1.2 * b1)
        key_bone("Skirt_L", f, rz=-1.8 * b1 - 1.0 * breath)
        key_bone("Skirt_R", f, rz=1.8 * b1 + 1.0 * breath)

    sk_blink = eyes_ob.data.shape_keys.key_blocks["Blink"]
    for f, val in {1: 0.0, 21: 0.0, 24: 1.0, 26: 1.0, 29: 0.0, 67: 0.0, 70: 1.0, 72: 1.0, 75: 0.0, 91: 0.0}.items():
        scene.frame_set(f)
        sk_blink.value = val
        sk_blink.keyframe_insert(data_path="value", frame=f)

    nla_tr = rig.animation_data.nla_tracks.new()
    nla_tr.name = "NLA_Vendor_Wave_Loop"
    strip = nla_tr.strips.new("Vendor_Wave_Loop", 1, act)
    strip.action_slot = rig.animation_data.action_slot
    nla_tr.mute = True
    scene.frame_set(15)


def setup_lighting_export_and_render(scene, rig, all_meshes):
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.85, 0.86, 0.90, 1.0)
        bg.inputs["Strength"].default_value = 0.95

    for name, loc, rot, energy, size in (
        ("KeyLight", (1.6, -2.0, 2.0), (55, 0, 35), 95, 1.6),
        ("FillLight", (-1.8, -1.5, 1.3), (65, 0, -45), 50, 2.2),
        ("RimLight", (0.2, 2.0, 1.8), (-60, 0, 180), 65, 1.4),
    ):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = [math.radians(a) for a in rot]
        scene.collection.objects.link(lo)

    bpy.ops.object.select_all(action="DESELECT")
    blend_path = os.path.join(OUT_DIR, "PinkPigGirl_Vendor.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    glb_path = os.path.join(OUT_DIR, "PinkPigGirl_Vendor.glb")
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    for m in all_meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_animations=True,
        export_animation_mode="ACTIONS",
        export_nla_strips=False,
        export_force_sampling=True,
        export_morph=True,
        export_morph_animation=True,
        export_def_bones=True,
    )

    fbx_path = os.path.join(OUT_DIR, "PinkPigGirl_Vendor.fbx")
    bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=True,
        apply_scale_options="FBX_SCALE_UNITS",
        path_mode="COPY",
        embed_textures=True,
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        use_triangles=True,
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_actions=False,
        bake_anim_use_nla_strips=False,
        bake_anim_step=1.0,
    )

    anim_fbx_path = os.path.join(OUT_DIR, "Vendor_Wave_Loop.fbx")
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.fbx(
        filepath=anim_fbx_path,
        use_selection=True,
        object_types={"ARMATURE"},
        apply_scale_options="FBX_SCALE_UNITS",
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_actions=False,
        bake_anim_use_nla_strips=False,
        bake_anim_step=1.0,
    )

    # Render fast Cycles preview (Front rest + Wave pose + Back)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.image_settings.file_format = "PNG"
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 55
    cam = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def aim_cam(loc, target):
        cam.location = Vector(loc)
        d = Vector(target) - Vector(loc)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

    # Wave pose Front
    scene.frame_set(15)
    aim_cam((0.0, -2.2, 0.65), (0.0, 0.0, 0.60))
    scene.render.filepath = os.path.join(RENDER_DIR, "Vendor_Wave_Front.png")
    bpy.ops.render.render(write_still=True)

    # Wave pose 3/4 Back
    aim_cam((1.6, 1.6, 0.72), (0.0, 0.0, 0.60))
    scene.render.filepath = os.path.join(RENDER_DIR, "Vendor_Wave_Back.png")
    bpy.ops.render.render(write_still=True)

    print("BUILD, EXPORT & RENDER COMPLETE:", blend_path, glb_path, fbx_path, anim_fbx_path)


def main():
    scene = clear_scene()
    col = bpy.data.collections.new("PinkPigGirl_Vendor")
    scene.collection.children.link(col)

    mats = {
        "skin": make_mat("M_Vendor_Skin", "T_Vendor_Skin.png", roughness=0.72),
        "face": make_mat("M_Vendor_Face", "T_Vendor_Face.png", roughness=0.70),
        "eye": make_mat("M_Vendor_Eye", "T_Vendor_Eye.png", roughness=0.08, specular=0.65),
        "dark": make_mat("M_Vendor_Dark", "T_Vendor_Dark.png", roughness=0.35),
        "hair": make_mat("M_Vendor_Hair", "T_Vendor_Hair.png", roughness=0.45, specular=0.45),
        "white": make_mat("M_Vendor_White", "T_Vendor_White.png", roughness=0.68),
        "pink": make_mat("M_Vendor_Pink", "T_Vendor_PinkDress.png", roughness=0.68),
        "red": make_mat("M_Vendor_Red", "T_Vendor_RedRibbon.png", roughness=0.55),
        "apron": make_mat("M_Vendor_Apron", "T_Vendor_Apron.png", roughness=0.72),
        "leather": make_mat("M_Vendor_Leather", "T_Vendor_Leather.png", roughness=0.55),
        "gold": make_mat("M_Vendor_Gold", "T_Vendor_Gold.png", roughness=0.25, metallic=0.85),
        "mouth": make_mat("M_Vendor_MouthIn", None, roughness=0.80),
        "tongue": make_mat("M_Vendor_Tongue", None, roughness=0.65),
    }
    mats["mouth"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.38, 0.06, 0.09, 1.0)
    mats["tongue"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.95, 0.48, 0.56, 1.0)

    head_ob, eyes_ob = build_head_and_face(col, mats)
    hair_main, hair_braids, hat_ob = build_hair_and_bonnet(col, mats)
    body_obs = build_body_hands_and_outfit(col, mats)
    all_meshes = [head_ob, eyes_ob, hair_main, hair_braids, hat_ob] + body_obs

    rig = build_rig_and_weights(col, all_meshes)
    author_vendor_wave_loop(scene, rig, eyes_ob)
    setup_lighting_export_and_render(scene, rig, all_meshes)


if __name__ == "__main__":
    main()
