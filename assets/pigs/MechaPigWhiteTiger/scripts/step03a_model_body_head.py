"""Step 3A (Sculpted Target-Matched Edition):
Smooth continuous curved mecha armor matching the exact Pig (Image 2) and White Tiger (Image 1)
side profiles, with M_Armor_TigerStriped dynamic shader stripes + physical hinged mechanical panels,
recessed icy-blue internal energy seams, spinning gears, hydraulic spine pistons, and sculpted head.
"""
import math
import bpy
import bmesh
from mathutils import Matrix, Vector, Euler

from step01_scene_materials import link_exclusively


def get_mat(name: str):
    return bpy.data.materials[name]


def _box_project_uvs(bm, scale: float = 1.0):
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co * scale
            if az >= ax and az >= ay:
                u, v = co.x, co.y
            elif ax >= ay and ax >= az:
                u, v = co.y, co.z
            else:
                u, v = co.x, co.z
            loop[uv_layer].uv = (u * 0.5 + 0.5, v * 0.5 + 0.5)


def finalize_part(
    name: str,
    bm: bmesh.types.BMesh,
    collection: str,
    mat_names,
    arm_obj,
    bone_name: str,
    bevel_width: float = 0.005,
    bevel_segs: int = 2,
    smooth: bool = True,
):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=8e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=8e-4, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Verify every closed connected island has positive signed volume (outward normals!)
    visited = set()
    for start_f in bm.faces:
        if start_f in visited:
            continue
        island_faces = []
        stack = [start_f]
        visited.add(start_f)
        while stack:
            cf = stack.pop()
            island_faces.append(cf)
            for e in cf.edges:
                for nf in e.link_faces:
                    if nf not in visited:
                        visited.add(nf)
                        stack.append(nf)
        # Signed volume of closed island
        is_closed = all(len(e.link_faces) == 2 for f in island_faces for e in f.edges)
        if is_closed:
            vol = 0.0
            for f in island_faces:
                vs = [v.co for v in f.verts]
                v0 = vs[0]
                for j in range(1, len(vs) - 1):
                    vol += v0.dot(vs[j].cross(vs[j + 1])) / 6.0
            if vol < 0.0:
                bmesh.ops.reverse_faces(bm, faces=island_faces)
    _box_project_uvs(bm, scale=1.0)

    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    old_m = bpy.data.meshes.get(name + "_Mesh")
    if old_m:
        bpy.data.meshes.remove(old_m)

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    if isinstance(mat_names, str):
        mat_names = [mat_names]
    for mn in mat_names:
        mesh.materials.append(get_mat(mn))

    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    link_exclusively(obj, collection)

    bone = arm_obj.data.bones[bone_name]
    bone_world = arm_obj.matrix_world @ bone.matrix_local
    tail_mat = bone_world @ Matrix.Translation((0.0, bone.length, 0.0))
    mesh.transform(tail_mat.inverted())
    mesh.update()

    obj.parent = arm_obj
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)

    if bevel_width > 0.0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_width
        bev.segments = bevel_segs
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(32.0)
        bev.use_clamp_overlap = True
        bev.miter_outer = "MITER_ARC"
        bev.harden_normals = False

    wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.mode = "FACE_AREA"
    wn.weight = 50
    wn.keep_sharp = True

    return obj


def add_rounded_box(bm, center, size, rot=(0, 0, 0), bevel=0.02, segs=3, mat_idx=0):
    sx, sy, sz = size
    m = Matrix.Translation(center) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((sx, sy, sz, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    verts = ret["verts"]
    edges = list({e for v in verts for e in v.link_edges})
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
    if bevel > 0.0:
        b = min(bevel, min(sx, sy, sz) * 0.42)
        res = bmesh.ops.bevel(
            bm, geom=edges, offset=b, offset_type="OFFSET", segments=segs,
            profile=0.55, affect="EDGES", clamp_overlap=True,
        )
        for f in res.get("faces", []):
            f.material_index = mat_idx


def add_ellipsoid(bm, center, radii, rot=(0, 0, 0), u_segs=22, v_segs=14, mat_idx=0, half_x=0):
    rx, ry, rz = radii
    ret = bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0)
    verts = ret["verts"]
    rot_m = Euler(rot, "XYZ").to_matrix().to_4x4()
    xform = Matrix.Translation(center) @ rot_m @ Matrix.Diagonal((rx, ry, rz, 1.0))
    for v in verts:
        v.co = xform @ v.co
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx

    if half_x != 0:
        plane_co = Vector(center)
        plane_no = rot_m.to_3x3() @ Vector((float(half_x), 0.0, 0.0))
        geom = verts + list({e for v in verts for e in v.link_edges}) + faces
        res = bmesh.ops.bisect_plane(
            bm, geom=geom, plane_co=plane_co, plane_no=plane_no,
            clear_inner=True, clear_outer=False,
        )
        cut_edges = [g for g in res["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
        if cut_edges:
            cap = bmesh.ops.contextual_create(bm, geom=cut_edges)
            for f in cap.get("faces", []):
                f.material_index = mat_idx


def add_cylinder(bm, p0, p1, r0, r1=None, segs=18, mat_idx=0, cap_ends=True):
    if r1 is None:
        r1 = r0
    v0, v1 = Vector(p0), Vector(p1)
    vec = v1 - v0
    length = vec.length
    if length < 1e-5:
        return
    mid = (v0 + v1) * 0.5
    q = Vector((0, 0, 1)).rotation_difference(vec.normalized())
    m = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
    ret = bmesh.ops.create_cone(
        bm, cap_ends=cap_ends, cap_tris=False, segments=segs,
        radius1=r0, radius2=r1, depth=length, matrix=m,
    )
    verts = ret["verts"]
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat_idx


def add_curved_armor_shell(
    bm,
    center,
    rx,
    ry,
    rz,
    thickness=0.030,
    theta_range=(-1.1, 1.1),
    phi_range=(-0.85, 0.85),
    u_segs=12,
    v_segs=8,
    rot=(0, 0, 0),
    mat_idx=0,
):
    rot_m = Euler(rot, "XYZ").to_matrix().to_4x4()
    ctr = Vector(center)
    outer_grid, inner_grid = [], []

    for iv in range(v_segs + 1):
        vf = iv / v_segs
        phi = phi_range[0] + (phi_range[1] - phi_range[0]) * vf
        cp, sp = math.cos(phi), math.sin(phi)
        o_row, i_row = [], []
        for iu in range(u_segs + 1):
            uf = iu / u_segs
            th = theta_range[0] + (theta_range[1] - theta_range[0]) * uf
            st, ct = math.sin(th), math.cos(th)
            nx, ny, nz = st * cp, sp, ct * cp
            p_out = Vector((nx * rx, ny * ry, nz * rz))
            norm_v = Vector((nx / max(rx, 1e-4), ny / max(ry, 1e-4), nz / max(rz, 1e-4))).normalized()
            p_in = p_out - norm_v * thickness
            o_row.append(bm.verts.new(ctr + (rot_m @ p_out)))
            i_row.append(bm.verts.new(ctr + (rot_m @ p_in)))
        outer_grid.append(o_row)
        inner_grid.append(i_row)

    def mk_face(verts):
        try:
            f = bm.faces.new(verts)
            f.material_index = mat_idx
        except ValueError:
            pass

    for iv in range(v_segs):
        for iu in range(u_segs):
            mk_face((outer_grid[iv][iu], outer_grid[iv][iu + 1], outer_grid[iv + 1][iu + 1], outer_grid[iv + 1][iu]))
            mk_face((inner_grid[iv][iu], inner_grid[iv + 1][iu], inner_grid[iv + 1][iu + 1], inner_grid[iv][iu + 1]))
    for iu in range(u_segs):
        mk_face((outer_grid[0][iu], inner_grid[0][iu], inner_grid[0][iu + 1], outer_grid[0][iu + 1]))
        mk_face((outer_grid[v_segs][iu], outer_grid[v_segs][iu + 1], inner_grid[v_segs][iu + 1], inner_grid[v_segs][iu]))
    for iv in range(v_segs):
        mk_face((outer_grid[iv][0], outer_grid[iv + 1][0], inner_grid[iv + 1][0], inner_grid[iv][0]))
        mk_face((outer_grid[iv][u_segs], inner_grid[iv][u_segs], inner_grid[iv + 1][u_segs], outer_grid[iv + 1][u_segs]))


def add_gear(bm, center, axis="X", radius=0.09, thickness=0.028, teeth=12, mat_idx=0):
    ctr = Vector(center)
    if axis == "X":
        rot_m = Euler((0, math.radians(90), 0), "XYZ").to_matrix().to_4x4()
    elif axis == "Y":
        rot_m = Euler((math.radians(90), 0, 0), "XYZ").to_matrix().to_4x4()
    else:
        rot_m = Matrix.Identity(4)

    n = teeth * 4
    r_in, r_out, half_t = radius * 0.78, radius, thickness * 0.5
    top_ring, bot_ring = [], []
    for i in range(n):
        ang = (i / n) * math.tau
        rad = r_out if (i % 4 in (1, 2)) else r_in
        x, y = math.cos(ang) * rad, math.sin(ang) * rad
        top_ring.append(bm.verts.new(ctr + (rot_m @ Vector((x, y, half_t)))))
        bot_ring.append(bm.verts.new(ctr + (rot_m @ Vector((x, y, -half_t)))))
    c_top = bm.verts.new(ctr + (rot_m @ Vector((0, 0, half_t))))
    c_bot = bm.verts.new(ctr + (rot_m @ Vector((0, 0, -half_t))))

    for i in range(n):
        j = (i + 1) % n
        for verts in [
            (top_ring[i], top_ring[j], bot_ring[j], bot_ring[i]),
            (c_top, top_ring[i], top_ring[j]),
            (c_bot, bot_ring[j], bot_ring[i]),
        ]:
            try:
                f = bm.faces.new(verts)
                f.material_index = mat_idx
            except ValueError:
                pass


# ---------------------------------------------------------------------------
# 1. INTERNAL MECHANISMS (`02_Internal_Mechanisms`)
# ---------------------------------------------------------------------------
def build_internal_mechanisms(arm_obj):
    objs = []
    # Smooth, continuous overlapping telescopic vertebral spine + rib sleeves (staggered widths = ZERO z-fighting!)
    spine_specs = [
        ("Spine_01", (0, -0.31, 0.51), (0.244, 0.24, 0.236), True),
        ("Spine_02", (0, -0.15, 0.50), (0.274, 0.23, 0.256), False),
        ("Spine_03", (0,  0.00, 0.49), (0.306, 0.24, 0.274), False),
        ("Spine_04", (0,  0.16, 0.49), (0.270, 0.23, 0.248), False),
        ("Spine_05", (0,  0.32, 0.48), (0.240, 0.23, 0.228), False),
    ]
    for s_idx, (bname, ctr, sz, is_neck) in enumerate(spine_specs):
        bm = bmesh.new()
        alt = (s_idx % 2)
        # Dark titanium mechanical chassis core (crisp 8mm articulation gaps between blocks = ZERO coplanar end caps!)
        add_rounded_box(bm, ctr, (sz[0] * 0.86, sz[1] * 0.64, sz[2] * 0.80), bevel=0.022, segs=2, mat_idx=0)
        # Sculpted overlapping tiger-striped rib sleeve wrapping around spine seamlessly (clean dorsal clearance!)
        add_curved_armor_shell(
            bm, center=(ctr[0], ctr[1], ctr[2] - 0.010),
            rx=sz[0] * 0.84 + alt * 0.005, ry=sz[1] * 0.44, rz=sz[2] * 0.72 + alt * 0.005,
            thickness=0.018, theta_range=(-1.65, 1.65), phi_range=(-0.78, 0.78),
            u_segs=14, v_segs=6, mat_idx=3,
        )
        # Staggered internal recessed silver/cyan telescoping spine rails (distinct X/Z/radius per segment!)
        rx_rail = 0.064 + alt * 0.016
        rz_rail = ctr[2] + sz[2] * 0.34 + alt * 0.008
        r_rail = 0.012 + alt * 0.003
        add_cylinder(bm, (ctr[0] - rx_rail, ctr[1] - 0.10, rz_rail),
                     (ctr[0] - rx_rail, ctr[1] + 0.10, rz_rail), r_rail, r_rail, 12, mat_idx=1)
        add_cylinder(bm, (ctr[0] + rx_rail, ctr[1] - 0.10, rz_rail),
                     (ctr[0] + rx_rail, ctr[1] + 0.10, rz_rail), r_rail, r_rail, 12, mat_idx=1)
        add_cylinder(bm, (ctr[0], ctr[1] - 0.09, ctr[2] + sz[2] * 0.39 + alt * 0.007),
                     (ctr[0], ctr[1] + 0.09, ctr[2] + sz[2] * 0.39 + alt * 0.007), 0.012 + alt * 0.002, 0.012 + alt * 0.002, 12, mat_idx=2)
        if is_neck:
            # Muscular arched neck & sculpted feline chest/throat armor (connects head smoothly in BOTH forms!)
            add_ellipsoid(bm, (0.0, ctr[1] - 0.10, ctr[2] - 0.03), (0.21, 0.18, 0.19), u_segs=20, v_segs=14, mat_idx=3)
            add_ellipsoid(bm, (0.0, ctr[1] - 0.07, ctr[2] + 0.08), (0.19, 0.16, 0.15), u_segs=18, v_segs=12, mat_idx=4)
            sp_mats = ["M_Mech_Titanium", "M_Mech_Silver", "M_Energy_Core", "M_Armor_TigerStriped", "M_Armor_Black"]
        else:
            # Sleek tapered under-belly keel (deep chest -> athletic tucked feline waist in Tiger!)
            belly_rz = 0.062 if s_idx <= 2 else 0.046
            belly_dz = sz[2] * (0.34 if s_idx <= 2 else 0.31)
            add_ellipsoid(bm, (ctr[0], ctr[1], ctr[2] - belly_dz), (sz[0] * 0.58, sz[1] * 0.56, belly_rz), u_segs=16, v_segs=10, mat_idx=0)
            sp_mats = ["M_Mech_Titanium", "M_Mech_Silver", "M_Energy_Core", "M_Armor_TigerStriped"]
        objs.append(finalize_part(
            f"Mech_{bname}", bm, "02_Internal_Mechanisms",
            sp_mats, arm_obj, bname, bevel_width=0.003,
        ))

    # Central Glowing Energy Core (inside chest on Core_Housing, clean clearance inside Spine_03)
    bm = bmesh.new()
    add_ellipsoid(bm, (0.0, 0.0, 0.50), (0.092, 0.105, 0.092), u_segs=20, v_segs=14, mat_idx=0)
    for dy in (-0.052, 0.0, 0.052):
        add_cylinder(bm, (0.0, dy - 0.012, 0.50), (0.0, dy + 0.012, 0.50), 0.106, 0.106, 20, mat_idx=1)
    objs.append(finalize_part(
        "Mech_Energy_Core", bm, "02_Internal_Mechanisms",
        ["M_Energy_Core", "M_Mech_Silver"], arm_obj, "Core_Housing", bevel_width=0.002,
    ))

    # Dual Spine Hydraulic Pistons & Spinning Core Gears
    for side, sx in [("L", 0.14), ("R", -0.14)]:
        bm_cyl = bmesh.new()
        add_cylinder(bm_cyl, (sx, 0.27, 0.47), (sx, -0.02, 0.47), 0.030, 0.030, 16, mat_idx=0)
        add_cylinder(bm_cyl, (sx, 0.28, 0.47), (sx, 0.23, 0.47), 0.040, 0.040, 16, mat_idx=1)
        add_cylinder(bm_cyl, (sx, 0.00, 0.47), (sx, -0.03, 0.47), 0.036, 0.036, 16, mat_idx=1)
        objs.append(finalize_part(
            f"Mech_Piston_Spine_{side}_Cyl", bm_cyl, "02_Internal_Mechanisms",
            ["M_Mech_Titanium", "M_Mech_Silver"], arm_obj, f"Piston_Spine_{side}_Base", bevel_width=0.003,
        ))

        bm_rod = bmesh.new()
        add_cylinder(bm_rod, (sx, -0.27, 0.47), (sx, 0.12, 0.47), 0.018, 0.018, 14, mat_idx=0)
        add_cylinder(bm_rod, (sx, -0.28, 0.47), (sx, -0.22, 0.47), 0.034, 0.034, 14, mat_idx=1)
        objs.append(finalize_part(
            f"Mech_Piston_Spine_{side}_Rod", bm_rod, "02_Internal_Mechanisms",
            ["M_Mech_Chrome", "M_Mech_Titanium"], arm_obj, f"Piston_Spine_{side}_Rod", bevel_width=0.002,
        ))

        bm_g = bmesh.new()
        add_gear(bm_g, (sx * 1.15, 0.0, 0.49), axis="X", radius=0.09, thickness=0.026, teeth=12, mat_idx=0)
        add_cylinder(bm_g, (sx * 1.15 - 0.02, 0.0, 0.49), (sx * 1.15 + 0.02, 0.0, 0.49), 0.036, 0.036, 16, mat_idx=1)
        objs.append(finalize_part(
            f"Mech_Gear_Core_{side}", bm_g, "02_Internal_Mechanisms",
            ["M_Mech_Silver", "M_Mech_Titanium"], arm_obj, f"Gear_Core_{side}", bevel_width=0.002,
        ))

    # 4 Circular Rotary Joint Drums & Spur Gears at Shoulders & Hips
    drum_specs = [
        ("Shoulder_FL", "Gear_Shoulder_FL", ( 0.24, -0.24, 0.42),  1.0),
        ("Shoulder_FR", "Gear_Shoulder_FR", (-0.24, -0.24, 0.42), -1.0),
        ("Hip_BL",      "Gear_Hip_BL",      ( 0.23,  0.31, 0.42),  1.0),
        ("Hip_BR",      "Gear_Hip_BR",      (-0.23,  0.31, 0.42), -1.0),
    ]
    for sh_bone, g_bone, pos, sx in drum_specs:
        bm_d = bmesh.new()
        add_cylinder(bm_d, (pos[0] - sx * 0.042, pos[1], pos[2]), (pos[0] + sx * 0.042, pos[1], pos[2]), 0.102, 0.102, 24, mat_idx=0)
        add_cylinder(bm_d, (pos[0] + sx * 0.036, pos[1], pos[2]), (pos[0] + sx * 0.056, pos[1], pos[2]), 0.076, 0.076, 24, mat_idx=1)
        add_cylinder(bm_d, (pos[0] + sx * 0.052, pos[1], pos[2]), (pos[0] + sx * 0.064, pos[1], pos[2]), 0.028, 0.028, 16, mat_idx=2)
        objs.append(finalize_part(
            f"Mech_JointDrum_{sh_bone}", bm_d, "02_Internal_Mechanisms",
            ["M_Mech_Titanium", "M_Mech_Silver", "M_Energy_Core"], arm_obj, sh_bone, bevel_width=0.003,
        ))

        bm_g = bmesh.new()
        add_gear(bm_g, (pos[0] + sx * 0.02, pos[1], pos[2]), axis="X", radius=0.092, thickness=0.020, teeth=12, mat_idx=0)
        objs.append(finalize_part(
            f"Mech_{g_bone}", bm_g, "02_Internal_Mechanisms",
            ["M_Mech_Silver"], arm_obj, g_bone, bevel_width=0.002,
        ))

    return objs


# ---------------------------------------------------------------------------
# 2. SCULPTED CONTINUOUS BODY ARMOR & TIGER STRIPES (`01_Mechanical_Armor`)
# ---------------------------------------------------------------------------
def build_body_armor(arm_obj):
    objs = []

    # Smooth continuous glossy white-and-black dorsal clamshell (clean material slots, zero unused slots!)
    # 1. Front Dorsal / Arched Shoulder-Neck Shell (`Armor_Back_Front`)
    bm = bmesh.new()
    add_curved_armor_shell(
        bm, center=(0.0, -0.22, 0.50), rx=0.31, ry=0.28, rz=0.25, thickness=0.030,
        theta_range=(-1.20, 1.20), phi_range=(-0.92, 0.78), u_segs=14, v_segs=8, mat_idx=0,
    )
    add_rounded_box(bm, (0.0, -0.21, 0.675), (0.072, 0.082, 0.105), rot=(math.radians(4), 0, 0), bevel=0.01, mat_idx=1)
    objs.append(finalize_part(
        "Armor_Back_Front_Shell", bm, "01_Mechanical_Armor",
        ["M_Armor_TigerStriped", "M_Mech_Titanium"],
        arm_obj, "Armor_Back_Front", bevel_width=0.004,
    ))

    # 2. Mid Dorsal Saddle Shell (`Armor_Back_Mid`)
    bm = bmesh.new()
    add_curved_armor_shell(
        bm, center=(0.0, 0.01, 0.50), rx=0.318, ry=0.29, rz=0.26, thickness=0.032,
        theta_range=(-1.22, 1.22), phi_range=(-0.86, 0.86), u_segs=14, v_segs=8, mat_idx=0,
    )
    add_rounded_box(bm, (0.0, 0.01, 0.700), (0.074, 0.082, 0.082), rot=(math.radians(3), 0, 0), bevel=0.01, mat_idx=1)
    objs.append(finalize_part(
        "Armor_Back_Mid_Shell", bm, "01_Mechanical_Armor",
        ["M_Armor_TigerStriped", "M_Mech_Titanium"],
        arm_obj, "Armor_Back_Mid", bevel_width=0.004,
    ))

    # 3. Rear Rump / Pelvis Dorsal Shell (`Armor_Back_Rear`)
    bm = bmesh.new()
    add_curved_armor_shell(
        bm, center=(0.0, 0.25, 0.49), rx=0.31, ry=0.29, rz=0.25, thickness=0.030,
        theta_range=(-1.20, 1.20), phi_range=(-0.74, 1.02), u_segs=14, v_segs=8, mat_idx=0,
    )
    add_rounded_box(bm, (0.0, 0.25, 0.665), (0.072, 0.082, 0.105), rot=(math.radians(-4), 0, 0), bevel=0.01, mat_idx=1)
    objs.append(finalize_part(
        "Armor_Back_Rear_Shell", bm, "01_Mechanical_Armor",
        ["M_Armor_TigerStriped", "M_Mech_Titanium"],
        arm_obj, "Armor_Back_Rear", bevel_width=0.004,
    ))

    # 4. Left & Right Mid-Flank Panels (`Armor_Flank_L`, `Armor_Flank_R`, clean 14mm clearance from dorsal shells!)
    for side, sx in [("L", 1.0), ("R", -1.0)]:
        bm = bmesh.new()
        th_top = (0.90, 1.85) if sx > 0 else (-1.85, -0.90)
        th_bot = (1.88, 2.55) if sx > 0 else (-2.55, -1.88)
        add_curved_armor_shell(
            bm, center=(0.0, 0.02, 0.49), rx=0.336, ry=0.34, rz=0.264, thickness=0.024,
            theta_range=th_top, phi_range=(-0.78, 0.78), u_segs=10, v_segs=8, mat_idx=1,
        )
        add_curved_armor_shell(
            bm, center=(0.0, 0.02, 0.49), rx=0.332, ry=0.33, rz=0.260, thickness=0.022,
            theta_range=th_bot, phi_range=(-0.76, 0.76), u_segs=8, v_segs=6, mat_idx=0,
        )
        objs.append(finalize_part(
            f"Armor_Flank_{side}_Shell", bm, "01_Mechanical_Armor",
            ["M_Armor_TigerStriped", "M_Armor_Black"],
            arm_obj, f"Armor_Flank_{side}", bevel_width=0.004,
        ))

    # 5. Huge Sculpted Teardrop Shoulder & Haunch Domes (`Armor_Shoulder_FL/FR`, `Armor_Hip_BL/BR`)
    # Matches Image 2 (big dark glossy upper shoulder/hip dome + crisp white lower half-moon cap + silver hub)
    # AND rotates/expands into Image 1's massive muscular white-and-black striped Tiger shoulders & thighs!
    sh_hip_specs = [
        ("Armor_Shoulder_FL", ( 0.25, -0.24, 0.44),  1.0, True),
        ("Armor_Shoulder_FR", (-0.25, -0.24, 0.44), -1.0, True),
        ("Armor_Hip_BL",      ( 0.24,  0.31, 0.44),  1.0, False),
        ("Armor_Hip_BR",      (-0.24,  0.31, 0.44), -1.0, False),
    ]
    for bname, ctr, sx, is_front in sh_hip_specs:
        bm = bmesh.new()
        th_upper = (0.28, 1.38) if sx > 0 else (-1.38, -0.28)
        th_lower = (1.28, 2.28) if sx > 0 else (-2.28, -1.28)
        # Upper dark graphite muscular dome cap (Image 2 signature black shoulder/thigh top!)
        add_curved_armor_shell(
            bm, center=(ctr[0] - sx * 0.06, ctr[1], ctr[2] + 0.01),
            rx=0.165, ry=0.215 if is_front else 0.235, rz=0.215, thickness=0.026,
            theta_range=th_upper, phi_range=(-0.86, 0.86), u_segs=10, v_segs=7, mat_idx=1,
        )
        # Lower sculpted white-striped teardrop shoulder/thigh fairing (Image 1 & 2!)
        add_curved_armor_shell(
            bm, center=(ctr[0] - sx * 0.06, ctr[1], ctr[2] - 0.01),
            rx=0.172, ry=0.205 if is_front else 0.225, rz=0.215, thickness=0.028,
            theta_range=th_lower, phi_range=(-0.82, 0.82), u_segs=10, v_segs=7, mat_idx=0,
        )
        # Circular brushed-silver mechanical rotary hub cap in center (signature detail in BOTH Image 1 & 2!)
        add_cylinder(
            bm, (ctr[0] + sx * 0.065, ctr[1], ctr[2] - 0.01),
            (ctr[0] + sx * 0.112, ctr[1], ctr[2] - 0.01), 0.056, 0.052, 20, mat_idx=2,
        )
        add_cylinder(
            bm, (ctr[0] + sx * 0.105, ctr[1], ctr[2] - 0.01),
            (ctr[0] + sx * 0.120, ctr[1], ctr[2] - 0.01), 0.036, 0.036, 18, mat_idx=3,
        )
        objs.append(finalize_part(
            f"{bname}_Plate", bm, "01_Mechanical_Armor",
            ["M_Armor_TigerStriped", "M_Armor_Black", "M_Mech_Silver", "M_Mech_Titanium"],
            arm_obj, bname, bevel_width=0.004,
        ))

    # 6. Physical Emerging Black Tiger Dorsal/Flank Rib Strips (smooth thin contoured arcs, zero boxy fins!)
    for idx, y_pos in enumerate([-0.17, 0.01, 0.20], start=1):
        bm = bmesh.new()
        add_curved_armor_shell(
            bm, center=(0.0, y_pos, 0.495), rx=0.315, ry=0.042, rz=0.255, thickness=0.012,
            theta_range=(-1.15, 1.15), phi_range=(-0.55, 0.55), u_segs=12, v_segs=3, mat_idx=0,
        )
        objs.append(finalize_part(
            f"Armor_Stripe_Back_0{idx}", bm, "01_Mechanical_Armor",
            ["M_Armor_Black"], arm_obj, f"MECH_Stripe_Back_0{idx}", bevel_width=0.0,
        ))

    for side, sx in [("L", 1.0), ("R", -1.0)]:
        bm = bmesh.new()
        th_rng = (0.78, 2.02) if sx > 0 else (-2.02, -0.78)
        for dy in (-0.11, 0.08):
            add_curved_armor_shell(
                bm, center=(0.0, dy, 0.495), rx=0.339, ry=0.038, rz=0.266, thickness=0.024,
                theta_range=th_rng, phi_range=(-0.48, 0.48), u_segs=8, v_segs=3, mat_idx=0,
            )
        # Internal titanium actuator rail uniting both flank stripes & anchoring firmly into flank shell!
        add_cylinder(bm, (sx * 0.290, -0.12, 0.50), (sx * 0.290, 0.09, 0.50), 0.018, 0.018, 10, mat_idx=1)
        objs.append(finalize_part(
            f"Armor_Stripe_Flank_{side}", bm, "01_Mechanical_Armor",
            ["M_Armor_Black", "M_Mech_Titanium"], arm_obj, f"MECH_Stripe_Flank_{side}", bevel_width=0.0,
        ))

    return objs


# ---------------------------------------------------------------------------
# 3. SCULPTED TRANSFORMING HEAD (`03_Head_Components`)
#    Matches Image 2 (cute smooth dark eye-mask + flat round snout + wide curved ears)
#    and Image 1 (fierce prowling tiger head + roaring fanged jaw + striped cheeks)!
# ---------------------------------------------------------------------------
def build_head_components(arm_obj):
    objs = []

    # 1. Main Mechanical Cranium (sleek glossy white upper/lower dome + bold satin-black panda-pig eye mask!)
    bm = bmesh.new()
    # Smooth white sculpted skull
    add_ellipsoid(bm, (0.0, -0.52, 0.56), (0.21, 0.22, 0.195), u_segs=26, v_segs=18, mat_idx=0)
    # Sleek flush satin-black face visor mask wrapping smoothly over forehead & around eyes (Image 2!)
    add_curved_armor_shell(
        bm, center=(0.0, -0.535, 0.575), rx=0.214, ry=0.222, rz=0.145, thickness=0.012,
        theta_range=(-1.32, 1.32), phi_range=(-1.48, -0.20), u_segs=16, v_segs=8, mat_idx=1,
    )
    # Crisp white bridge stripe down forehead center (Image 2 & Image 1!)
    add_curved_armor_shell(
        bm, center=(0.0, -0.535, 0.585), rx=0.068, ry=0.226, rz=0.188, thickness=0.010,
        theta_range=(-0.65, 0.65), phi_range=(-1.30, -0.10), u_segs=8, v_segs=6, mat_idx=0,
    )
    # Dark titanium inner neck/jaw housing & mouth recess
    add_cylinder(bm, (0.0, -0.38, 0.53), (0.0, -0.48, 0.54), 0.155, 0.165, 20, mat_idx=2)
    add_rounded_box(bm, (0.0, -0.62, 0.45), (0.135, 0.14, 0.070), bevel=0.016, mat_idx=3)
    objs.append(finalize_part(
        "Head_Cranium", bm, "03_Head_Components",
        ["M_Armor_TigerStriped", "M_Armor_Black", "M_Mech_Titanium", "M_Mech_VisorDark"],
        arm_obj, "Head_CTRL", bevel_width=0.003,
    ))

    # 2. Forehead Crown Shell (`MECH_Head_Crown`) — smooth white in Pig, reveals flowing tiger stripes in Tiger!
    bm = bmesh.new()
    add_curved_armor_shell(
        bm, center=(0.0, -0.515, 0.575), rx=0.212, ry=0.22, rz=0.195, thickness=0.020,
        theta_range=(-0.92, 0.92), phi_range=(-0.92, 0.35), u_segs=12, v_segs=7, mat_idx=0,
    )
    objs.append(finalize_part(
        "Head_Crown_Armor", bm, "03_Head_Components",
        ["M_Armor_TigerStriped"], arm_obj, "MECH_Head_Crown", bevel_width=0.003,
    ))

    # 3. Flat-Fronted Cylindrical Split Metallic Pig Snout (`Snout_Left`, `Snout_Right`) -> Tiger Whisker Pads!
    for side, sx, bname in [("L", 1.0, "Snout_Left"), ("R", -1.0, "Snout_Right")]:
        bm = bmesh.new()
        # Iconic flat-fronted oval/cylindrical pig snout (Image 2 left side!) split cleanly at X=0
        add_ellipsoid(
            bm, (0.0, -0.725, 0.495), (0.118, 0.082, 0.088),
            u_segs=22, v_segs=14, mat_idx=0, half_x=int(sx),
        )
        # Flatten the front face cleanly like Image 2's flat-faced robotic snout & add crisp 5mm center panel seam!
        for v in bm.verts:
            if v.co.y < -0.785:
                v.co.y = -0.785 + (v.co.y + 0.785) * 0.22
            v.co.x += sx * 0.0025
        # Recessed glossy dark oval nostrils + subtle silver bezel
        add_ellipsoid(
            bm, (sx * 0.046, -0.795, 0.502), (0.019, 0.016, 0.032),
            u_segs=14, v_segs=10, mat_idx=1,
        )
        add_rounded_box(bm, (sx * 0.014, -0.71, 0.495), (0.016, 0.095, 0.095), bevel=0.004, mat_idx=2)
        objs.append(finalize_part(
            f"Head_{bname}_Plate", bm, "03_Head_Components",
            ["M_Armor_White", "M_Mech_VisorDark", "M_Mech_Silver"],
            arm_obj, bname, bevel_width=0.003,
        ))

    # 4. Emerging Tiger Muzzle Bridge & Faceted Black Nose (`MECH_Tiger_Muzzle`)
    bm = bmesh.new()
    add_rounded_box(bm, (0.0, -0.60, 0.525), (0.118, 0.165, 0.092), rot=(math.radians(10), 0, 0), bevel=0.028, segs=3, mat_idx=0)
    add_rounded_box(bm, (0.0, -0.688, 0.530), (0.068, 0.048, 0.048), rot=(math.radians(16), 0, 0), bevel=0.014, segs=2, mat_idx=1)
    objs.append(finalize_part(
        "Head_Tiger_Muzzle", bm, "03_Head_Components",
        ["M_Armor_TigerStriped", "M_Armor_Black"], arm_obj, "MECH_Tiger_Muzzle", bevel_width=0.003,
    ))

    # 5. Articulated Mechanical Jaw (`Jaw_CTRL`) & Retractable Chrome Fangs
    bm = bmesh.new()
    add_rounded_box(bm, (0.0, -0.62, 0.408), (0.132, 0.17, 0.056), bevel=0.020, segs=3, mat_idx=0)
    add_rounded_box(bm, (0.0, -0.61, 0.432), (0.105, 0.135, 0.026), bevel=0.008, mat_idx=1)
    for sx in (-1.0, 1.0):
        add_cylinder(bm, (sx * 0.078, -0.53, 0.415), (sx * 0.095, -0.53, 0.415), 0.022, 0.022, 14, mat_idx=2)
    objs.append(finalize_part(
        "Head_Jaw_Armor", bm, "03_Head_Components",
        ["M_Armor_White", "M_Mech_Titanium", "M_Mech_Silver"], arm_obj, "Jaw_CTRL", bevel_width=0.003,
    ))

    bm_fu = bmesh.new()
    # Recessed dark-titanium upper fang actuator rail (tilted slightly to avoid any coplanar faces!)
    add_rounded_box(bm_fu, (0.0, -0.665, 0.534), (0.088, 0.044, 0.024), rot=(math.radians(-4), 0, 0), bevel=0.006, segs=2, mat_idx=1)
    for sx in (-1.0, 1.0):
        add_cylinder(bm_fu, (sx * 0.040, -0.675, 0.526), (sx * 0.042, -0.682, 0.440), 0.013, 0.0045, 12, mat_idx=0)
        add_cylinder(bm_fu, (sx * 0.016, -0.682, 0.526), (sx * 0.016, -0.686, 0.482), 0.008, 0.0040, 10, mat_idx=0)
    objs.append(finalize_part(
        "Head_Fangs_Upper", bm_fu, "03_Head_Components",
        ["M_Mech_Chrome", "M_Mech_Titanium"], arm_obj, "MECH_Fangs_Upper", bevel_width=0.0,
    ))

    bm_fl = bmesh.new()
    # Recessed dark-titanium lower fang actuator rail (recessed cleanly inside Head_Jaw_Armor!)
    add_rounded_box(bm_fl, (0.0, -0.655, 0.398), (0.080, 0.042, 0.020), rot=(math.radians(4), 0, 0), bevel=0.005, segs=2, mat_idx=1)
    for sx in (-1.0, 1.0):
        add_cylinder(bm_fl, (sx * 0.034, -0.668, 0.402), (sx * 0.036, -0.674, 0.474), 0.011, 0.0045, 12, mat_idx=0)
        add_cylinder(bm_fl, (sx * 0.014, -0.674, 0.402), (sx * 0.014, -0.676, 0.444), 0.007, 0.0040, 10, mat_idx=0)
    objs.append(finalize_part(
        "Head_Fangs_Lower", bm_fl, "03_Head_Components",
        ["M_Mech_Chrome", "M_Mech_Titanium"], arm_obj, "MECH_Fangs_Lower", bevel_width=0.0,
    ))

    # 6. Rounded Lower Cheek Armor (Image 2 smooth white cheek -> expands into Image 1 Tiger cheek ruff!),
    #    Glowing Almond Icy-Blue Eyes, Rotating Eye Brows, and Wide Curved Mechanical Ears!
    for side, sx, ename in [("L", 1.0, "Left"), ("R", -1.0, "Right")]:
        bm_c = bmesh.new()
        # Smooth rounded glossy white cheek shell (Image 2 signature lower white cheek!)
        add_ellipsoid(
            bm_c, (sx * 0.145, -0.555, 0.488), (0.075, 0.135, 0.082),
            rot=(math.radians(8), math.radians(sx * -10), math.radians(sx * 16)),
            u_segs=18, v_segs=12, mat_idx=0,
        )
        # Sleek sculpted rear cheek mane fin (emerges cleanly as Cheek rotates out in Tiger!)
        add_ellipsoid(
            bm_c, (sx * 0.165, -0.485, 0.495), (0.045, 0.105, 0.068),
            rot=(math.radians(-8), 0, math.radians(sx * 24)),
            u_segs=14, v_segs=10, mat_idx=0,
        )
        objs.append(finalize_part(
            f"Head_Cheek_{side}", bm_c, "03_Head_Components",
            ["M_Armor_TigerStriped"], arm_obj, f"Cheek_{side}", bevel_width=0.003,
        ))

        # Luminous Glowing Almond Icy-Blue Eye
        bm_e = bmesh.new()
        add_ellipsoid(
            bm_e, (sx * 0.114, -0.702, 0.580), (0.044, 0.022, 0.028),
            rot=(0, math.radians(sx * -12), math.radians(sx * -28)),
            u_segs=18, v_segs=12, mat_idx=0,
        )
        objs.append(finalize_part(
            f"Head_Eye_Glow_{side}", bm_e, "03_Head_Components",
            ["M_Energy_Eyes"], arm_obj, f"Eye_Glow_{side}", bevel_width=0.0,
        ))

        # Sleek Curved Eye Brow Shield (flush with skull in Pig, angles fierce inward in Tiger!)
        bm_b = bmesh.new()
        add_ellipsoid(
            bm_b, (sx * 0.112, -0.692, 0.625), (0.058, 0.042, 0.022),
            rot=(math.radians(16), math.radians(sx * -12), math.radians(sx * -26)),
            u_segs=14, v_segs=10, mat_idx=0,
        )
        objs.append(finalize_part(
            f"Head_Eye_Brow_{side}", bm_b, "03_Head_Components",
            ["M_Armor_Black"], arm_obj, f"MECH_Eye_Brow_{side}", bevel_width=0.002,
        ))

        # Wide Curved Rounded-Tip Mecha-Pig Ear (Image 2 iconic cupped white outer / dark inner ear!)
        bm_ear = bmesh.new()
        add_cylinder(
            bm_ear, (sx * 0.155, -0.47, 0.695), (sx * 0.190, -0.47, 0.695),
            0.036, 0.036, 16, mat_idx=2,
        )
        # Cupped rounded-leaf white outer shell
        add_ellipsoid(
            bm_ear, (sx * 0.205, -0.475, 0.795), (0.068, 0.046, 0.115),
            rot=(math.radians(12), math.radians(sx * -22), math.radians(sx * -18)),
            u_segs=18, v_segs=14, mat_idx=0,
        )
        # Recessed satin-black inner ear dish
        add_ellipsoid(
            bm_ear, (sx * 0.208, -0.502, 0.795), (0.048, 0.032, 0.088),
            rot=(math.radians(12), math.radians(sx * -22), math.radians(sx * -18)),
            u_segs=16, v_segs=12, mat_idx=1,
        )
        objs.append(finalize_part(
            f"Head_Ear_{ename}", bm_ear, "03_Head_Components",
            ["M_Armor_White", "M_Armor_Black", "M_Mech_Silver"],
            arm_obj, f"Ear_{ename}", bevel_width=0.002,
        ))

    return objs


def run():
    arm_obj = bpy.data.objects["ARM_MechaPigTiger"]
    arm_obj.pose.bones["Root_CTRL"]["TransformAmount"] = 0.0
    arm_obj.update_tag()
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    o1 = build_internal_mechanisms(arm_obj)
    o2 = build_body_armor(arm_obj)
    o3 = build_head_components(arm_obj)
    bpy.context.view_layer.update()
    return {"ok": True, "internals": len(o1), "body_armor": len(o2), "head_parts": len(o3)}


if __name__ == "__main__":
    print(run())
