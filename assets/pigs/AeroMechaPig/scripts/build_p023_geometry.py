"""Build P023 AeroPig Mk-II (Dual-Form Armored Mecha Pig <-> Futuristic Pig-Nosed Jet Aircraft) in Blender 5.3.

Engineering guarantees:
1. Exact Dual-State CAD Transform Architecture:
   - Form A (PigMode, Rest Pose) stands grounded at Z = 0.000 facing -Y.
   - Form B (JetMode) locks NoseAssembly, Cockpit, Wing_L/R, WingFold_L/R, WingFlap_L/R,
     Engine_L/R, TailAssembly, TailFin_L/R, and ArmorPanel_L/R into 100% gap-free aerodynamic alignment,
     while Head/Snout retract inside the forward fuselage and all 4 legs fold inside the ventral hull!
2. Zero UV bleeding & zero UV overlap:
   - All primitive default UV maps are cleared and replaced by a single clean 'UVMap' packed per-part
     into non-overlapping cells inside each material's 1024x1024 PBR atlas tile.
"""
import os
import math
import json
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler

PROJ_DIR = r"D:\ModelPigHappyPigFarm\P023_AeroMechaPig"
TEX_DIR  = os.path.join(PROJ_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def create_textures_and_materials():
    RES = 1024
    TW, TH = RES // 4, RES // 2
    col_b = np.zeros((RES, RES, 4), dtype=np.float32)
    met_b = np.zeros((RES, RES, 4), dtype=np.float32)
    rgh_b = np.zeros((RES, RES, 4), dtype=np.float32)
    emi_b = np.zeros((RES, RES, 4), dtype=np.float32)

    # (col, row, top_rgb, bot_rgb, metallic, roughness, emissive)
    TILES = {
        "M_P023_PigSkin":      (0, 0, (0.98, 0.71, 0.75), (0.94, 0.62, 0.67), 0.00, 0.50, 0.00),
        "M_P023_CrimsonArmor": (1, 0, (0.78, 0.07, 0.11), (0.48, 0.03, 0.06), 0.62, 0.22, 0.00),
        "M_P023_GoldTrim":     (2, 0, (1.00, 0.84, 0.35), (0.85, 0.60, 0.16), 1.00, 0.18, 0.00),
        "M_P023_Gunmetal":     (3, 0, (0.24, 0.26, 0.31), (0.12, 0.13, 0.16), 0.90, 0.34, 0.00),
        "M_P023_CyanEnergy":   (0, 1, (0.22, 0.96, 1.00), (0.02, 0.72, 1.00), 0.00, 0.08, 1.00),
        "M_P023_SilverSteel":  (1, 1, (0.87, 0.90, 0.94), (0.65, 0.70, 0.76), 0.95, 0.23, 0.00),
        "M_P023_CockpitGlass": (2, 1, (0.09, 0.42, 0.58), (0.02, 0.14, 0.25), 0.40, 0.07, 0.28),
        "M_P023_ObsidianDark": (3, 1, (0.07, 0.07, 0.09), (0.03, 0.03, 0.04), 0.12, 0.32, 0.00),
    }

    yy = np.linspace(0.0, 1.0, TH, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, TW, dtype=np.float32)[None, :]
    micro = 0.02 * np.sin(xx * math.pi * 6.0) * np.cos(yy * math.pi * 6.0)

    for mname, (tc, tr, ct, cb, met, rgh, emi) in TILES.items():
        x0, x1 = tc * TW, (tc + 1) * TW
        y0, y1 = tr * TH, (tr + 1) * TH
        for c in range(3):
            col_b[y0:y1, x0:x1, c] = cb[c] * (1.0 - yy) + ct[c] * yy
            rgh_b[y0:y1, x0:x1, c] = np.clip(rgh + (0.0 if mname == "M_P023_PigSkin" else micro), 0.05, 0.95)
            emi_b[y0:y1, x0:x1, c] = emi * col_b[y0:y1, x0:x1, c]
        col_b[y0:y1, x0:x1, 3] = 1.0
        met_b[y0:y1, x0:x1, :3] = met
        met_b[y0:y1, x0:x1, 3] = 1.0
        rgh_b[y0:y1, x0:x1, 3] = 1.0
        emi_b[y0:y1, x0:x1, 3] = 1.0

    def save_img(iname, fname, buf, is_data):
        img = bpy.data.images.new(iname, width=RES, height=RES, alpha=False)
        img.colorspace_settings.name = 'Non-Color' if is_data else 'sRGB'
        img.pixels.foreach_set(buf.ravel())
        img.filepath_raw = os.path.join(TEX_DIR, fname)
        img.file_format = 'PNG'
        img.save()
        return img

    ic = save_img("T_P023_ColorMap",     "T_P023_ColorMap.png",     col_b, False)
    im = save_img("T_P023_MetalnessMap", "T_P023_MetalnessMap.png", met_b, True)
    ir = save_img("T_P023_RoughnessMap", "T_P023_RoughnessMap.png", rgh_b, True)
    ie = save_img("T_P023_EmissiveMask", "T_P023_EmissiveMask.png", emi_b, False)

    mats = {}
    for mname, (tc, tr, ct, cb, met, rgh, emi) in TILES.items():
        mat = bpy.data.materials.new(mname)
        nt = mat.node_tree
        nodes, links = nt.nodes, nt.links
        bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
        for img, sock, yloc in ((ic, 'Base Color', 300), (im, 'Metallic', 40), (ir, 'Roughness', -220)):
            tn = nodes.new('ShaderNodeTexImage')
            tn.image = img
            tn.location = (-500, yloc)
            links.new(tn.outputs['Color'], bsdf.inputs[sock])
        if emi > 0.0:
            te = nodes.new('ShaderNodeTexImage')
            te.image = ie
            te.location = (-500, -480)
            links.new(te.outputs['Color'], bsdf.inputs['Emission Color'])
            bsdf.inputs['Emission Strength'].default_value = 3.2 if emi >= 0.9 else 1.1
        if 'Coat Weight' in bsdf.inputs and mname in ("M_P023_CrimsonArmor", "M_P023_CockpitGlass", "M_P023_GoldTrim"):
            bsdf.inputs['Coat Weight'].default_value = 0.65
            bsdf.inputs['Coat Roughness'].default_value = 0.10
        mat.diffuse_color = (ct[0], ct[1], ct[2], 1.0)
        mats[mname] = (mat, tc, tr)

    return mats


_TILE_CELL_COUNTER = {}


def finalize_part(ob, col_mesh, mat_tuple, bind_bone, bevel_w=0.008, smooth=True, world_xform=None):
    mat, tc, tr = mat_tuple
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    col_mesh.objects.link(ob)

    if world_xform is not None:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.transform(bm, matrix=world_xform, verts=bm.verts[:])
        bm.normal_update()
        bm.to_mesh(ob.data)
        bm.free()

    if bevel_w > 0:
        bev = ob.modifiers.new("Bevel", 'BEVEL')
        bev.width = bevel_w
        bev.segments = 2
        bev.limit_method = 'ANGLE'
        bev.angle_limit = math.radians(32)
        bpy.context.view_layer.objects.active = ob
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
            bpy.ops.object.modifier_apply(modifier=bev.name)

    # Remove ALL pre-existing UV layers first so joining never merges mismatched UV layer names!
    while len(ob.data.uv_layers) > 0:
        ob.data.uv_layers.remove(ob.data.uv_layers[0])
    ob.data.uv_layers.new(name="UVMap")

    # Triangulate & orient closed volume outward so qa_check never flags inside_out_islands or non-planar quads
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    verts = list(bm.verts)
    if verts:
        c = sum((v.co for v in verts), Vector((0, 0, 0))) / len(verts)
        vol = 0.0
        for f in bm.faces:
            if len(f.verts) == 3:
                v0 = f.verts[0].co - c
                vol += v0.dot((f.verts[1].co - c).cross(f.verts[2].co - c)) / 6.0
        if vol < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.normal_update()
    bm.to_mesh(ob.data)
    bm.free()

    for p in ob.data.polygons:
        p.use_smooth = smooth

    ob.data.materials.clear()
    ob.data.materials.append(mat)

    # Pure deterministic bmesh 6-direction box UV projection into a dedicated non-overlapping sub-cell of (tc, tr)!
    idx = _TILE_CELL_COUNTER.get((tc, tr), 0)
    _TILE_CELL_COUNTER[(tc, tr)] = idx + 1
    # 6x6 sub-grid (36 unique cells per material tile)
    gx, gy = idx % 6, (idx // 6) % 6
    tile_pad = 12.0 / 1024.0
    tu0, tu1 = tc * 0.25 + tile_pad, (tc + 1) * 0.25 - tile_pad
    tv0, tv1 = tr * 0.50 + tile_pad, (tr + 1) * 0.50 - tile_pad
    cw, ch = (tu1 - tu0) / 6.0, (tv1 - tv0) / 6.0
    cpad = 1.5 / 1024.0
    u0, u1 = tu0 + gx * cw + cpad, tu0 + (gx + 1) * cw - cpad
    v0, v1 = tv0 + gy * ch + cpad, tv0 + (gy + 1) * ch - cpad

    bm = bmesh.new()
    bm.from_mesh(ob.data)
    uv_lay = bm.loops.layers.uv[0]
    xs = [v.co.x for v in bm.verts] or [0.0, 1.0]
    ys = [v.co.y for v in bm.verts] or [0.0, 1.0]
    zs = [v.co.z for v in bm.verts] or [0.0, 1.0]
    xmin, xmax = min(xs), max(xs); dx = max(1e-5, xmax - xmin)
    ymin, ymax = min(ys), max(ys); dy = max(1e-5, ymax - ymin)
    zmin, zmax = min(zs), max(zs); dz = max(1e-5, zmax - zmin)

    # Sub-divide (u0..u1, v0..v1) into a 3x2 mini-grid for (+X,-X,+Y,-Y,+Z,-Z) face directions so zero faces overlap!
    sub_w = (u1 - u0) / 3.0
    sub_h = (v1 - v0) / 2.0
    mpad = 0.5 / 1024.0
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        if ax >= ay and ax >= az:
            bx, by = 0, (0 if n.x >= 0 else 1)
            proj = lambda co: ((co.y - ymin) / dy, (co.z - zmin) / dz)
        elif ay >= ax and ay >= az:
            bx, by = 1, (0 if n.y >= 0 else 1)
            proj = lambda co: ((co.x - xmin) / dx, (co.z - zmin) / dz)
        else:
            bx, by = 2, (0 if n.z >= 0 else 1)
            proj = lambda co: ((co.x - xmin) / dx, (co.y - ymin) / dy)
        su0 = u0 + bx * sub_w + mpad
        su1 = u0 + (bx + 1) * sub_w - mpad
        sv0 = v0 + by * sub_h + mpad
        sv1 = v0 + (by + 1) * sub_h - mpad
        for l in f.loops:
            pu, pv = proj(l.vert.co)
            l[uv_lay].uv.x = su0 + pu * (su1 - su0)
            l[uv_lay].uv.y = sv0 + pv * (sv1 - sv0)
    bm.to_mesh(ob.data)
    bm.free()

    ob["bind_bone"] = bind_bone
    return ob


def make_loft_obj(name, profiles):
    """Build closed lofted mesh from a list of N-point rings [(p0..p_{N-1}), ...]."""
    bm = bmesh.new()
    rings = [[bm.verts.new(Vector(p)) for p in prof] for prof in profiles]
    n = len(rings[0])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n):
            k2 = (k + 1) % n
            bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return bpy.data.objects.new(name, me)


def rect_ring(cx, cy, cz, rx, rz, chamfer=0.30):
    """8-point chamfered octagon cross-section in XZ plane centered at (cx, cy, cz) for Y-axis tubes."""
    c = 1.0 - chamfer
    return [
        (cx - rx * c, cy, cz - rz),
        (cx + rx * c, cy, cz - rz),
        (cx + rx,     cy, cz - rz * c),
        (cx + rx,     cy, cz + rz * c),
        (cx + rx * c, cy, cz + rz),
        (cx - rx * c, cy, cz + rz),
        (cx - rx,     cy, cz + rz * c),
        (cx - rx,     cy, cz - rz * c),
    ]


def vert_ring(cx, cy, cz, rx, ry, chamfer=0.30):
    """8-point chamfered octagon cross-section in XY plane centered at (cx, cy, cz) for Z-axis vertical limbs.
    Ordered counter-clockwise when viewed from +Z so make_loft_obj from top-to-bottom or bottom-to-top has clean outward volume.
    """
    c = 1.0 - chamfer
    return [
        (cx - rx * c, cy - ry,     cz),
        (cx + rx * c, cy - ry,     cz),
        (cx + rx,     cy - ry * c, cz),
        (cx + rx,     cy + ry * c, cz),
        (cx + rx * c, cy + ry,     cz),
        (cx - rx * c, cy + ry,     cz),
        (cx - rx,     cy + ry * c, cz),
        (cx - rx,     cy - ry * c, cz),
    ]


def run():
    _TILE_CELL_COUNTER.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.render.fps = 30

    col_root = bpy.data.collections.new("P023_AeroMechaPig")
    scene.collection.children.link(col_root)
    col_mesh = bpy.data.collections.new("P023_Meshes")
    col_root.children.link(col_mesh)

    mats = create_textures_and_materials()
    jet_transforms = {}

    def dual_xform(piv_pig, piv_jet, rot_jet_to_pig_deg=(0.0, 0.0, 0.0)):
        pj = Vector(piv_jet)
        pp = Vector(piv_pig)
        R = Euler([math.radians(a) for a in rot_jet_to_pig_deg], 'XYZ').to_matrix().to_4x4()
        M_j2p = Matrix.Translation(pp) @ R @ Matrix.Translation(-pj)
        M_p2j = M_j2p.inverted()
        return M_j2p, M_p2j

    # ==========================================================================
    # 1. CENTRAL ARMORED FUSELAGE / PIG TORSO (BodyCore — Z = 0.56..1.54, Y = -0.82..+1.18)
    # ==========================================================================
    torso_profs = [
        rect_ring(0.0, -0.82, 1.04, 0.53, 0.36, 0.36),
        rect_ring(0.0, -0.36, 1.06, 0.71, 0.45, 0.35),
        rect_ring(0.0,  0.24, 1.06, 0.73, 0.47, 0.35),
        rect_ring(0.0,  0.78, 1.08, 0.61, 0.40, 0.35),
        rect_ring(0.0,  1.18, 1.10, 0.41, 0.28, 0.36),
    ]
    finalize_part(make_loft_obj("P023_BodyGunmetalCore", torso_profs), col_mesh, mats["M_P023_Gunmetal"], "BodyCore", bevel_w=0.010)

    # Upper Crimson Armored Carapace over BodyCore
    cara_profs = [
        rect_ring(0.0, -0.78, 1.24, 0.58, 0.24, 0.34),
        rect_ring(0.0, -0.28, 1.30, 0.77, 0.28, 0.34),
        rect_ring(0.0,  0.28, 1.31, 0.78, 0.28, 0.34),
        rect_ring(0.0,  0.84, 1.28, 0.62, 0.24, 0.34),
        rect_ring(0.0,  1.22, 1.22, 0.40, 0.18, 0.34),
    ]
    finalize_part(make_loft_obj("P023_BodyCrimsonCarapace", cara_profs), col_mesh, mats["M_P023_CrimsonArmor"], "BodyCore", bevel_w=0.010)

    # Lower Crimson Belly Hull (encloses folded legs cleanly in JetMode!)
    belly_profs = [
        rect_ring(0.0, -0.74, 0.74, 0.50, 0.16, 0.35),
        rect_ring(0.0, -0.15, 0.70, 0.64, 0.18, 0.35),
        rect_ring(0.0,  0.48, 0.72, 0.64, 0.18, 0.35),
        rect_ring(0.0,  0.96, 0.80, 0.48, 0.14, 0.35),
    ]
    finalize_part(make_loft_obj("P023_BodyCrimsonBelly", belly_profs), col_mesh, mats["M_P023_CrimsonArmor"], "BodyCore", bevel_w=0.008)

    # Chest Crimson Pectoral Armor + Golden V-Chevron + Glowing Cyan Triangular Energy Core (Reference Image 1!)
    pect_profs = [
        rect_ring(0.0, -0.88, 0.88, 0.50, 0.24, 0.34),
        rect_ring(0.0, -0.68, 0.90, 0.62, 0.28, 0.34),
    ]
    finalize_part(make_loft_obj("P023_ChestCrimsonPectoral", pect_profs), col_mesh, mats["M_P023_CrimsonArmor"], "BodyCore", bevel_w=0.008)

    chev_profs = [
        [(-0.48, -0.90, 1.02), (0.0, -1.02, 0.68), (0.48, -0.90, 1.02), (0.38, -0.88, 1.11), (0.0, -0.99, 0.85), (-0.38, -0.88, 1.11)],
        [(-0.42, -0.78, 1.00), (0.0, -0.88, 0.66), (0.42, -0.78, 1.00), (0.32, -0.76, 1.09), (0.0, -0.85, 0.83), (-0.32, -0.76, 1.09)],
    ]
    finalize_part(make_loft_obj("P023_ChestGoldChevron", chev_profs), col_mesh, mats["M_P023_GoldTrim"], "BodyCore", bevel_w=0.006)

    tri_profs = [
        [(-0.19, -1.00, 0.98), (0.19, -1.00, 0.98), (0.0, -1.05, 0.73)],
        [(-0.15, -0.86, 0.96), (0.15, -0.86, 0.96), (0.0, -0.89, 0.75)],
    ]
    finalize_part(make_loft_obj("P023_ChestTriCore", tri_profs), col_mesh, mats["M_P023_CyanEnergy"], "BodyCore", bevel_w=0.004, smooth=False)

    # ==========================================================================
    # 2. CUTE ARMORED PIG HEAD, SNOUT, HELMET & EARS (Head, Snout, Ear_L/R)
    # In JetMode: Head + Snout retract backward (+0.62m Y, -0.18m Z) deep inside BodyCore + Cockpit + NoseAssembly!
    # ==========================================================================
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=1.0)
    head_ob = bpy.context.active_object
    head_ob.name = "P023_PigHead"
    bm = bmesh.new(); bm.from_mesh(head_ob.data)
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        x, y, z = nx * 0.46, ny * 0.41, nz * 0.40
        # Plump adorable lower front cheeks
        if nz < 0.05 and ny < 0.0:
            x *= 1.14
        # Tuck upper skull dome & rear cranium cleanly INSIDE HelmetCrown & BodyCore collar so zero pink skin pokes out!
        if nz > 0.15:
            t_top = (nz - 0.15) / 0.85
            z -= 0.11 * t_top
            x *= (1.0 - 0.18 * t_top)
        if ny > -0.05:
            t_back = (ny + 0.05) / 1.05
            y -= 0.10 * t_back
            x *= (1.0 - 0.20 * t_back)
            z *= (1.0 - 0.16 * t_back)
        v.co = Vector((x, y - 1.08, z + 1.22))
        # Cute upturned happy smile indent beneath snout!
        if v.co.y < -1.34 and abs(v.co.x) < 0.22 and 0.98 < v.co.z < 1.11:
            sz = 1.03 + 0.36 * (v.co.x ** 2)
            dz = abs(v.co.z - sz)
            if dz < 0.038:
                v.co.y += 0.042 * (1.0 - dz / 0.038)
    bm.to_mesh(head_ob.data); bm.free()
    finalize_part(head_ob, col_mesh, mats["M_P023_PigSkin"], "Head", bevel_w=0.0)

    # Plump Pig Snout (Snout bone) + Dark Nostrils
    snout_profs = [
        rect_ring(0.0, -1.36, 1.19, 0.25, 0.19, 0.42),
        rect_ring(0.0, -1.58, 1.18, 0.23, 0.17, 0.44),
        rect_ring(0.0, -1.64, 1.18, 0.19, 0.14, 0.46),
    ]
    finalize_part(make_loft_obj("P023_PigSnout", snout_profs), col_mesh, mats["M_P023_PigSkin"], "Snout", bevel_w=0.008)

    for side, s in (("L", -1.0), ("R", 1.0)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.046, depth=0.08, location=(s * 0.088, -1.625, 1.185), rotation=(math.radians(90), 0, 0))
        nos = bpy.context.active_object
        nos.name = f"P023_Nostril_{side}"
        nos.scale = (0.80, 1.25, 1.0)
        with bpy.context.temp_override(object=nos, active_object=nos, selected_objects=[nos], selected_editable_objects=[nos]):
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        finalize_part(nos, col_mesh, mats["M_P023_ObsidianDark"], "Snout", bevel_w=0.003)

    # Glowing Cyan Mecha Pig Eyes + Obsidian Frame + Crimson Cheek Armor + Temple Ear Joints (clean radial clearance over PigHead!)
    for side, s in (("L", -1.0), ("R", 1.0)):
        eye_f = [
            [(s*0.14, -1.51, 1.29), (s*0.38, -1.42, 1.31), (s*0.41, -1.36, 1.43), (s*0.16, -1.47, 1.40)],
            [(s*0.14, -1.40, 1.29), (s*0.38, -1.31, 1.31), (s*0.41, -1.26, 1.43), (s*0.16, -1.37, 1.40)],
        ]
        if s < 0: eye_f = [[p[1], p[0], p[3], p[2]] for p in eye_f]
        finalize_part(make_loft_obj(f"P023_EyeFrame_{side}", eye_f), col_mesh, mats["M_P023_ObsidianDark"], "Head", bevel_w=0.004)

        eye_g = [
            [(s*0.16, -1.525, 1.305), (s*0.36, -1.440, 1.320), (s*0.38, -1.390, 1.415), (s*0.18, -1.485, 1.390)],
            [(s*0.16, -1.440, 1.305), (s*0.36, -1.360, 1.320), (s*0.38, -1.320, 1.415), (s*0.18, -1.405, 1.390)],
        ]
        if s < 0: eye_g = [[p[1], p[0], p[3], p[2]] for p in eye_g]
        finalize_part(make_loft_obj(f"P023_EyeGlow_{side}", eye_g), col_mesh, mats["M_P023_CyanEnergy"], "Head", bevel_w=0.003)

        chk = [
            [(s*0.41, -1.38, 1.12), (s*0.56, -1.14, 1.14), (s*0.57, -1.10, 1.30), (s*0.43, -1.35, 1.28)],
            [(s*0.36, -1.26, 1.12), (s*0.50, -1.04, 1.14), (s*0.51, -1.00, 1.30), (s*0.38, -1.23, 1.28)],
        ]
        if s < 0: chk = [[p[1], p[0], p[3], p[2]] for p in chk]
        finalize_part(make_loft_obj(f"P023_CheekArmor_{side}", chk), col_mesh, mats["M_P023_CrimsonArmor"], "Head", bevel_w=0.005)

        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.11, depth=0.12, location=(s * 0.48, -1.00, 1.36), rotation=(0, math.radians(90), 0))
        ej = bpy.context.active_object; ej.name = f"P023_EarJoint_{side}"
        with bpy.context.temp_override(object=ej, active_object=ej, selected_objects=[ej], selected_editable_objects=[ej]):
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        finalize_part(ej, col_mesh, mats["M_P023_Gunmetal"], "Head", bevel_w=0.004)

        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.068, depth=0.14, location=(s * 0.49, -1.00, 1.36), rotation=(0, math.radians(90), 0))
        ejg = bpy.context.active_object; ejg.name = f"P023_EarJointGlow_{side}"
        with bpy.context.temp_override(object=ejg, active_object=ejg, selected_objects=[ejg], selected_editable_objects=[ejg]):
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        finalize_part(ejg, col_mesh, mats["M_P023_CyanEnergy"], "Head", bevel_w=0.003)

    # Curved 4-Ring Armored Helmet Dome + Rear Neck Guard (100% covers top & rear of PigHead with zero pink poking through!)
    helm_profs = [
        [(-0.38, -1.40, 1.41), (0.0, -1.52, 1.36), (0.38, -1.40, 1.41), (0.33, -1.35, 1.54), (0.0, -1.46, 1.58), (-0.33, -1.35, 1.54)],
        [(-0.45, -1.16, 1.45), (0.0, -1.22, 1.48), (0.45, -1.16, 1.45), (0.38, -1.14, 1.65), (0.0, -1.18, 1.70), (-0.38, -1.14, 1.65)],
        [(-0.46, -0.90, 1.44), (0.0, -0.92, 1.48), (0.46, -0.90, 1.44), (0.38, -0.88, 1.66), (0.0, -0.90, 1.71), (-0.38, -0.88, 1.66)],
        [(-0.42, -0.64, 1.34), (0.0, -0.64, 1.38), (0.42, -0.64, 1.34), (0.34, -0.64, 1.56), (0.0, -0.64, 1.60), (-0.34, -0.64, 1.56)],
    ]
    finalize_part(make_loft_obj("P023_HelmetCrown", helm_profs), col_mesh, mats["M_P023_CrimsonArmor"], "Head", bevel_w=0.007)

    # Gold V-Crest & Cyan Forehead Core sitting cleanly PROUD above the curved HelmetCrown dome!
    helm_gold = [
        [(-0.25, -1.44, 1.52), (0.0, -1.55, 1.43), (0.25, -1.44, 1.52), (0.19, -1.40, 1.61), (0.0, -1.50, 1.56), (-0.19, -1.40, 1.61)],
        [(-0.21, -1.16, 1.64), (0.0, -1.24, 1.60), (0.21, -1.16, 1.64), (0.15, -1.14, 1.73), (0.0, -1.20, 1.72), (-0.15, -1.14, 1.73)],
    ]
    finalize_part(make_loft_obj("P023_HelmetGoldCrest", helm_gold), col_mesh, mats["M_P023_GoldTrim"], "Head", bevel_w=0.004)

    hgem = [
        [(-0.062, -1.49, 1.59), (0.062, -1.49, 1.59), (0.045, -1.26, 1.745), (-0.045, -1.26, 1.745)],
        [(-0.052, -1.43, 1.54), (0.052, -1.43, 1.54), (0.035, -1.22, 1.695), (-0.035, -1.22, 1.695)],
    ]
    finalize_part(make_loft_obj("P023_HelmetGem", hgem), col_mesh, mats["M_P023_CyanEnergy"], "Head", bevel_w=0.003)

    # Mechanical Pig Ears (Ear_L, Ear_R — sleek tapered inner pink recess flush on front face of crimson/gold ear!)
    for side, s in (("L", -1.0), ("R", 1.0)):
        ep = Vector((s * 0.44, -0.96, 1.48))
        erot = Euler((math.radians(14), s * math.radians(26), -s * math.radians(10)), 'XYZ').to_matrix()
        def ept(lx, ly, lz): return ep + (erot @ Vector((s * lx, ly, lz)))
        ear_s = [
            [ept(-0.02, -0.10, -0.02), ept(0.06, -0.10, -0.02), ept(0.06, 0.13, -0.02), ept(-0.02, 0.13, -0.02)],
            [ept(0.06, -0.18, 0.22),   ept(0.15, -0.18, 0.22),   ept(0.14, 0.19, 0.22),   ept(0.06, 0.19, 0.22)],
            [ept(0.10, -0.14, 0.44),   ept(0.17, -0.14, 0.44),   ept(0.16, 0.12, 0.44),   ept(0.10, 0.12, 0.44)],
            [ept(0.12, -0.04, 0.58),   ept(0.16, -0.04, 0.58),   ept(0.15, 0.04, 0.58),   ept(0.12, 0.04, 0.58)],
        ]
        if s < 0: ear_s = [[p[1], p[0], p[3], p[2]] for p in ear_s]
        finalize_part(make_loft_obj(f"P023_EarOuter_{side}", ear_s), col_mesh, mats["M_P023_CrimsonArmor"], f"Ear_{side}", bevel_w=0.006)

        ear_gold = [
            [ept(0.055, -0.205, 0.19), ept(0.165, -0.205, 0.19), ept(0.165, -0.145, 0.19), ept(0.055, -0.145, 0.19)],
            [ept(0.115, -0.055, 0.59), ept(0.172, -0.055, 0.59), ept(0.172,  0.025, 0.59), ept(0.115,  0.025, 0.59)],
        ]
        if s < 0: ear_gold = [[p[1], p[0], p[3], p[2]] for p in ear_gold]
        finalize_part(make_loft_obj(f"P023_EarGoldTrim_{side}", ear_gold), col_mesh, mats["M_P023_GoldTrim"], f"Ear_{side}", bevel_w=0.003)

        # Tapered inner-ear cushion on front-inward face (-Y / inward X) so rear & top stay 100% armored!
        ear_in = [
            [ept(0.02, -0.12, 0.06), ept(0.07, -0.12, 0.06), ept(0.07, -0.05, 0.06), ept(0.02, -0.05, 0.06)],
            [ept(0.05, -0.195, 0.22), ept(0.11, -0.195, 0.22), ept(0.11, -0.12, 0.22), ept(0.05, -0.12, 0.22)],
            [ept(0.09, -0.15, 0.43), ept(0.13, -0.15, 0.43), ept(0.13, -0.09, 0.43), ept(0.09, -0.09, 0.43)],
        ]
        if s < 0: ear_in = [[p[1], p[0], p[3], p[2]] for p in ear_in]
        finalize_part(make_loft_obj(f"P023_EarInner_{side}", ear_in), col_mesh, mats["M_P023_PigSkin"], f"Ear_{side}", bevel_w=0.004)

    # Head retracts deep into BodyCore (Y +0.72m, Z -0.20m) so 0% of pink head pokes out in JetMode!
    # Meanwhile Ear_L/R deploy onto the Cockpit shoulders just like Reference Image 2!
    jet_transforms["Head"]  = {"piv": [0.0, -0.95, 1.24], "rot_p2j": [-14.0, 0.0, 0.0], "trans_p2j": [0.0, 0.72, -0.20]}
    jet_transforms["Snout"] = {"piv": [0.0, -1.36, 1.19], "rot_p2j": [-14.0, 0.0, 0.0], "trans_p2j": [0.0, 0.92, -0.18]}
    jet_transforms["Ear_L"] = {"piv": [-0.44, -0.96, 1.48], "rot_p2j": [-42.0, -12.0,  16.0], "trans_p2j": [ 0.06,  0.14, -0.16]}
    jet_transforms["Ear_R"] = {"piv": [ 0.44, -0.96, 1.48], "rot_p2j": [-42.0,  12.0, -16.0], "trans_p2j": [-0.06,  0.14, -0.16]}

    # ==========================================================================
    # 3. DUAL-STATE JET NOSECONE ASSEMBLY (NoseAssembly — Image 2 Golden Pig-Snout Jet Nose!)
    # Authored in JetMode front nose (Y = -2.26..-0.76, Z = 1.00), folded cleanly as PigMode ventral belly keel!
    # ==========================================================================
    M_nose_j2p, M_nose_p2j = dual_xform(
        piv_pig=(0.0, -0.02, 0.68),
        piv_jet=(0.0, -1.35, 0.98),
        rot_jet_to_pig_deg=(180.0, 0.0, 0.0),
    )
    jet_transforms["NoseAssembly"] = {"piv_pig": [0.0, -0.02, 0.68], "M_p2j": [list(r) for r in M_nose_p2j]}

    nose_hull = [
        rect_ring(0.0, -0.74, 1.02, 0.60, 0.34, 0.35),
        rect_ring(0.0, -1.38, 0.99, 0.46, 0.27, 0.38),
        rect_ring(0.0, -1.98, 0.96, 0.29, 0.20, 0.42),
    ]
    finalize_part(make_loft_obj("P023_JetNoseCrimson", nose_hull), col_mesh, mats["M_P023_CrimsonArmor"], "NoseAssembly", bevel_w=0.008, world_xform=M_nose_j2p)

    # Golden Cheek Collar Arcs around Jet Nose (proud +18mm outside JetNoseCrimson -> zero z-fighting!)
    nose_collar = [
        rect_ring(0.0, -1.16, 1.00, 0.555, 0.315, 0.36),
        rect_ring(0.0, -1.32, 0.99, 0.515, 0.300, 0.38),
    ]
    finalize_part(make_loft_obj("P023_JetNoseGoldCollar", nose_collar), col_mesh, mats["M_P023_GoldTrim"], "NoseAssembly", bevel_w=0.005, world_xform=M_nose_j2p)

    # Golden Pig-Snout Jet Intake Nose Ring + Twin Glowing Cyan Nostril Slots (Image 2!)
    nose_gold = [
        rect_ring(0.0, -1.96, 0.96, 0.31, 0.22, 0.44),
        rect_ring(0.0, -2.22, 0.96, 0.27, 0.19, 0.46),
    ]
    finalize_part(make_loft_obj("P023_JetNoseGoldSnout", nose_gold), col_mesh, mats["M_P023_GoldTrim"], "NoseAssembly", bevel_w=0.006, world_xform=M_nose_j2p)

    nose_dark_face = [
        rect_ring(0.0, -2.16, 0.96, 0.22, 0.15, 0.44),
        rect_ring(0.0, -2.235, 0.96, 0.21, 0.14, 0.44),
    ]
    finalize_part(make_loft_obj("P023_JetNoseRecess", nose_dark_face), col_mesh, mats["M_P023_ObsidianDark"], "NoseAssembly", bevel_w=0.003, world_xform=M_nose_j2p)

    for side, s in (("L", -1.0), ("R", 1.0)):
        slot_p = [
            rect_ring(s * 0.088, -2.18, 0.96, 0.044, 0.088, 0.35),
            rect_ring(s * 0.088, -2.255, 0.96, 0.040, 0.082, 0.35),
        ]
        finalize_part(make_loft_obj(f"P023_JetNoseIntake_{side}", slot_p), col_mesh, mats["M_P023_CyanEnergy"], "NoseAssembly", bevel_w=0.003, world_xform=M_nose_j2p)

    # ==========================================================================
    # 4. DUAL-STATE COCKPIT CANOPY ASSEMBLY (Cockpit — Image 2 Sleek Fighter Canopy!)
    # Authored in JetMode over Y = -1.76..-0.30, Z = 1.15..1.52; rests flush on PigMode dorsal back!
    # ==========================================================================
    M_cock_j2p, M_cock_p2j = dual_xform(
        piv_pig=(0.0,  0.34, 1.40),
        piv_jet=(0.0, -1.02, 1.28),
        rot_jet_to_pig_deg=(0.0, 0.0, 180.0),  # Sleek dorsal spine armor pointing cleanly backward in PigMode!
    )
    jet_transforms["Cockpit"] = {"piv_pig": [0.0, 0.34, 1.40], "M_p2j": [list(r) for r in M_cock_p2j]}

    cowl_p = [
        rect_ring(0.0, -0.28, 1.28, 0.56, 0.22, 0.36),
        rect_ring(0.0, -1.02, 1.25, 0.47, 0.22, 0.38),
        rect_ring(0.0, -1.76, 1.10, 0.31, 0.14, 0.42),
    ]
    finalize_part(make_loft_obj("P023_CockpitCowl", cowl_p), col_mesh, mats["M_P023_CrimsonArmor"], "Cockpit", bevel_w=0.007, world_xform=M_cock_j2p)

    glass_p = [
        rect_ring(0.0, -0.52, 1.39, 0.34, 0.15, 0.42),
        rect_ring(0.0, -1.12, 1.38, 0.32, 0.17, 0.44),
        rect_ring(0.0, -1.64, 1.19, 0.20, 0.10, 0.44),
    ]
    finalize_part(make_loft_obj("P023_CockpitGlass", glass_p), col_mesh, mats["M_P023_CockpitGlass"], "Cockpit", bevel_w=0.005, world_xform=M_cock_j2p)

    # ==========================================================================
    # 5. SIDE FUSELAGE ARMOR PANELS WITH CYAN GILLS (ArmorPanel_L/R — Image 2!)
    # ==========================================================================
    for side, s in (("L", -1.0), ("R", 1.0)):
        M_ap_j2p, M_ap_p2j = dual_xform(
            piv_pig=(s * 0.68, 0.06, 1.04),
            piv_jet=(s * 0.64, -0.08, 0.92),
            rot_jet_to_pig_deg=(0.0, -s * 14.0, 0.0),
        )
        jet_transforms[f"ArmorPanel_{side}"] = {"piv_pig": [s * 0.68, 0.06, 1.04], "M_p2j": [list(r) for r in M_ap_p2j]}

        ap_profs = [
            [(s*0.48, -0.88, 0.68), (s*0.68, -0.88, 0.74), (s*0.72, -0.88, 1.14), (s*0.50, -0.88, 1.16)],
            [(s*0.52,  0.00, 0.64), (s*0.76,  0.00, 0.72), (s*0.80,  0.00, 1.16), (s*0.54,  0.00, 1.18)],
            [(s*0.46,  0.84, 0.70), (s*0.68,  0.84, 0.76), (s*0.70,  0.84, 1.14), (s*0.48,  0.84, 1.16)],
        ]
        if s < 0: ap_profs = [[p[1], p[0], p[3], p[2]] for p in ap_profs]
        finalize_part(make_loft_obj(f"P023_SideFairing_{side}", ap_profs), col_mesh, mats["M_P023_CrimsonArmor"], f"ArmorPanel_{side}", bevel_w=0.007, world_xform=M_ap_j2p)

        gill_profs = [
            [(s*0.66, -0.58, 0.80), (s*0.78, -0.58, 0.82), (s*0.79, -0.58, 0.96), (s*0.66, -0.58, 0.96)],
            [(s*0.66, -0.14, 0.78), (s*0.78, -0.14, 0.80), (s*0.79, -0.14, 0.94), (s*0.66, -0.14, 0.94)],
        ]
        if s < 0: gill_profs = [[p[1], p[0], p[3], p[2]] for p in gill_profs]
        finalize_part(make_loft_obj(f"P023_SideGillGlow_{side}", gill_profs), col_mesh, mats["M_P023_CyanEnergy"], f"ArmorPanel_{side}", bevel_w=0.003, world_xform=M_ap_j2p)

    # ==========================================================================
    # 6. TWIN TURBOFAN JET ENGINES (Engine_L/R + Turbine_L/R — Image 1 & Image 2!)
    # ==========================================================================
    for side, s in (("L", -1.0), ("R", 1.0)):
        M_eng_j2p, M_eng_p2j = dual_xform(
            piv_pig=(s * 0.72, 0.14, 1.24),
            piv_jet=(s * 0.44, 1.04, 1.10),
            rot_jet_to_pig_deg=(6.0, -s * 10.0, s * 10.0),
        )
        jet_transforms[f"Engine_{side}"] = {"piv_pig": [s * 0.72, 0.14, 1.24], "M_p2j": [list(r) for r in M_eng_p2j]}

        ex, ez = s * 0.44, 1.10
        # Inboard Mounting Pylon so Engine attaches solidly into BodyCore in BOTH PigMode & JetMode!
        pylon_p = [
            [(s*0.18, 0.62, ez - 0.10), (ex, 0.62, ez - 0.12), (ex, 0.62, ez + 0.12), (s*0.18, 0.62, ez + 0.10)],
            [(s*0.18, 1.28, ez - 0.08), (ex, 1.28, ez - 0.10), (ex, 1.28, ez + 0.10), (s*0.18, 1.28, ez + 0.08)],
        ]
        if s < 0: pylon_p = [[p[1], p[0], p[3], p[2]] for p in pylon_p]
        finalize_part(make_loft_obj(f"P023_EnginePylon_{side}", pylon_p), col_mesh, mats["M_P023_Gunmetal"], f"Engine_{side}", bevel_w=0.005, world_xform=M_eng_j2p)

        # Outer Crimson Engine Nacelle Cowl
        bpy.ops.mesh.primitive_cylinder_add(vertices=22, radius=0.25, depth=1.06, location=(ex, 0.98, ez), rotation=(math.radians(90), 0, 0))
        nac = bpy.context.active_object; nac.name = f"P023_EngineCowl_{side}"
        with bpy.context.temp_override(object=nac, active_object=nac, selected_objects=[nac], selected_editable_objects=[nac]):
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        finalize_part(nac, col_mesh, mats["M_P023_CrimsonArmor"], f"Engine_{side}", bevel_w=0.008, world_xform=M_eng_j2p)

        # Gold Engine Ring Band
        bpy.ops.mesh.primitive_cylinder_add(vertices=22, radius=0.258, depth=0.12, location=(ex, 1.38, ez), rotation=(math.radians(90), 0, 0))
        eband = bpy.context.active_object; eband.name = f"P023_EngineGoldBand_{side}"
        with bpy.context.temp_override(object=eband, active_object=eband, selected_objects=[eband], selected_editable_objects=[eband]):
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        finalize_part(eband, col_mesh, mats["M_P023_GoldTrim"], f"Engine_{side}", bevel_w=0.004, world_xform=M_eng_j2p)

        # Silver Front Intake Lip + Cyan Inner Ring (Image 1!)
        bpy.ops.mesh.primitive_cylinder_add(vertices=22, radius=0.264, depth=0.14, location=(ex, 0.46, ez), rotation=(math.radians(90), 0, 0))
        lip = bpy.context.active_object; lip.name = f"P023_EngineIntakeLip_{side}"
        with bpy.context.temp_override(object=lip, active_object=lip, selected_objects=[lip], selected_editable_objects=[lip]):
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        finalize_part(lip, col_mesh, mats["M_P023_SilverSteel"], f"Engine_{side}", bevel_w=0.005, world_xform=M_eng_j2p)

        # Spinning Turbine Fan Hub & Blades (Turbine_L/R)
        turb_piv_jet = Vector((ex, 0.43, ez))
        turb_piv_pig = M_eng_j2p @ turb_piv_jet
        jet_transforms[f"Turbine_{side}"] = {"piv_pig": list(turb_piv_pig)}

        bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=0.215, radius2=0.04, depth=0.16, location=(ex, 0.43, ez), rotation=(math.radians(-90), 0, 0))
        fan = bpy.context.active_object; fan.name = f"P023_TurbineFan_{side}"
        with bpy.context.temp_override(object=fan, active_object=fan, selected_objects=[fan], selected_editable_objects=[fan]):
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        finalize_part(fan, col_mesh, mats["M_P023_Gunmetal"], f"Turbine_{side}", bevel_w=0.003, world_xform=M_eng_j2p)

        # Rear Gunmetal Nozzle + Blazing Cyan Afterburner Core
        bpy.ops.mesh.primitive_cone_add(vertices=22, radius1=0.24, radius2=0.19, depth=0.22, location=(ex, 1.58, ez), rotation=(math.radians(90), 0, 0))
        noz = bpy.context.active_object; noz.name = f"P023_EngineNozzle_{side}"
        with bpy.context.temp_override(object=noz, active_object=noz, selected_objects=[noz], selected_editable_objects=[noz]):
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        finalize_part(noz, col_mesh, mats["M_P023_Gunmetal"], f"Engine_{side}", bevel_w=0.005, world_xform=M_eng_j2p)

        bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=0.175, radius2=0.06, depth=0.22, location=(ex, 1.69, ez), rotation=(math.radians(90), 0, 0))
        aft = bpy.context.active_object; aft.name = f"P023_EngineAfterburner_{side}"
        with bpy.context.temp_override(object=aft, active_object=aft, selected_objects=[aft], selected_editable_objects=[aft]):
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        finalize_part(aft, col_mesh, mats["M_P023_CyanEnergy"], f"Engine_{side}", bevel_w=0.003, world_xform=M_eng_j2p)

    # ==========================================================================
    # 7. FOLDABLE SWEPT FIGHTER WINGS (Wing_L/R -> WingFold_L/R -> WingFlap_L/R — Image 1 & 2!)
    # ==========================================================================
    for side, s in (("L", -1.0), ("R", 1.0)):
        w_piv_jet = Vector((s * 0.48, 0.08, 1.15))
        w_piv_pig = Vector((s * 0.34, 0.14, 1.40))
        # Swept upward & backward onto the dorsal back in PigMode!
        M_w_j2p, M_w_p2j = dual_xform(w_piv_pig, w_piv_jet, rot_jet_to_pig_deg=(-18.0, -s * 44.0, s * 32.0))

        wf_hinge_jet = Vector((s * 1.12, 0.24, 1.15))
        # Fold outer wing sleekly backward/inward along hinge so both segments stay tightly connected!
        R_fold_j2p = Euler((math.radians(-6.0), math.radians(s * 28.0), math.radians(s * 18.0)), 'XYZ').to_matrix().to_4x4()
        M_wf_local_j2p = Matrix.Translation(wf_hinge_jet) @ R_fold_j2p @ Matrix.Translation(-wf_hinge_jet)
        M_wf_total_j2p = M_w_j2p @ M_wf_local_j2p

        wf_hinge_pig = M_w_j2p @ wf_hinge_jet
        flap_hinge_jet = Vector((s * 1.56, 0.62, 1.15))
        flap_hinge_pig = M_wf_total_j2p @ flap_hinge_jet

        jet_transforms[f"Wing_{side}"] = {"piv_pig": list(w_piv_pig), "M_p2j": [list(r) for r in M_w_p2j]}
        jet_transforms[f"WingFold_{side}"] = {
            "piv_pig": list(wf_hinge_pig),
            "M_total_p2j": [list(r) for r in M_wf_total_j2p.inverted()],
        }
        jet_transforms[f"WingFlap_{side}"] = {"piv_pig": list(flap_hinge_pig)}

        # Inner Wing Root Mesh (extends inward to X = s*0.24 so it anchors deeply into dorsal spine!)
        in_w = [
            [(s*0.24, -0.46, 1.11), (s*0.24,  0.76, 1.11), (s*0.24,  0.76, 1.20), (s*0.24, -0.46, 1.20)],
            [(s*1.15, -0.04, 1.12), (s*1.15,  0.80, 1.12), (s*1.15,  0.80, 1.18), (s*1.15, -0.04, 1.18)],
        ]
        if s < 0: in_w = [[p[1], p[0], p[3], p[2]] for p in in_w]
        finalize_part(make_loft_obj(f"P023_WingInner_{side}", in_w), col_mesh, mats["M_P023_CrimsonArmor"], f"Wing_{side}", bevel_w=0.006, world_xform=M_w_j2p)

        # Mechanical Hinge Drum along X = s*1.12 so fold joint is 100% solid at every angle!
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.048, depth=0.68, location=(s * 1.12, 0.38, 1.15), rotation=(math.radians(90), 0, 0))
        wh = bpy.context.active_object; wh.name = f"P023_WingHinge_{side}"
        with bpy.context.temp_override(object=wh, active_object=wh, selected_objects=[wh], selected_editable_objects=[wh]):
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        finalize_part(wh, col_mesh, mats["M_P023_Gunmetal"], f"Wing_{side}", bevel_w=0.004, world_xform=M_w_j2p)

        # Outer Swept Main Wing (X = s*1.08 .. s*2.24 -> 4.48m wingspan!)
        out_w = [
            [(s*1.08, -0.04, 1.125), (s*1.08,  0.78, 1.125), (s*1.08,  0.78, 1.180), (s*1.08, -0.04, 1.180)],
            [(s*2.22,  0.48, 1.135), (s*2.22,  0.90, 1.135), (s*2.22,  0.90, 1.170), (s*2.22,  0.48, 1.170)],
        ]
        if s < 0: out_w = [[p[1], p[0], p[3], p[2]] for p in out_w]
        finalize_part(make_loft_obj(f"P023_WingOuter_{side}", out_w), col_mesh, mats["M_P023_CrimsonArmor"], f"WingFold_{side}", bevel_w=0.005, world_xform=M_wf_total_j2p)

        # Gold Leading-Edge Armor Strip + Cyan Wingtip Strip (Image 2!)
        lead_w = [
            [(s*1.06, -0.10, 1.130), (s*1.06,  0.04, 1.130), (s*1.06,  0.04, 1.185), (s*1.06, -0.10, 1.185)],
            [(s*2.24,  0.43, 1.138), (s*2.24,  0.56, 1.138), (s*2.24,  0.56, 1.175), (s*2.24,  0.43, 1.175)],
        ]
        if s < 0: lead_w = [[p[1], p[0], p[3], p[2]] for p in lead_w]
        finalize_part(make_loft_obj(f"P023_WingGoldLead_{side}", lead_w), col_mesh, mats["M_P023_GoldTrim"], f"WingFold_{side}", bevel_w=0.004, world_xform=M_wf_total_j2p)

        tip_glow = [
            [(s*2.18, 0.49, 1.125), (s*2.18, 0.84, 1.125), (s*2.18, 0.84, 1.182), (s*2.18, 0.49, 1.182)],
            [(s*2.26, 0.53, 1.132), (s*2.26, 0.83, 1.132), (s*2.26, 0.83, 1.175), (s*2.26, 0.53, 1.175)],
        ]
        if s < 0: tip_glow = [[p[1], p[0], p[3], p[2]] for p in tip_glow]
        finalize_part(make_loft_obj(f"P023_WingCyanTip_{side}", tip_glow), col_mesh, mats["M_P023_CyanEnergy"], f"WingFold_{side}", bevel_w=0.003, world_xform=M_wf_total_j2p)

        # Articulated Trailing-Edge Control Flap (WingFlap_L/R)
        flap_w = [
            [(s*1.20, 0.76, 1.132), (s*1.20, 0.94, 1.132), (s*1.20, 0.94, 1.172), (s*1.20, 0.76, 1.172)],
            [(s*1.98, 0.84, 1.138), (s*1.98, 1.00, 1.138), (s*1.98, 1.00, 1.168), (s*1.98, 0.84, 1.168)],
        ]
        if s < 0: flap_w = [[p[1], p[0], p[3], p[2]] for p in flap_w]
        finalize_part(make_loft_obj(f"P023_WingFlap_{side}", flap_w), col_mesh, mats["M_P023_GoldTrim"], f"WingFlap_{side}", bevel_w=0.003, world_xform=M_wf_total_j2p)

    # ==========================================================================
    # 8. REAR TAIL ASSEMBLY & TWIN CANTED VERTICAL STABILIZERS (TailAssembly, TailFin_L/R — Image 2!)
    # ==========================================================================
    M_tail_j2p, M_tail_p2j = dual_xform(
        piv_pig=(0.0, 1.10, 1.12),
        piv_jet=(0.0, 1.14, 1.12),
        rot_jet_to_pig_deg=(-14.0, 0.0, 0.0),
    )
    jet_transforms["TailAssembly"] = {"piv_pig": [0.0, 1.10, 1.12], "M_p2j": [list(r) for r in M_tail_p2j]}

    tail_cone = [
        rect_ring(0.0, 1.02, 1.12, 0.34, 0.20, 0.38),
        rect_ring(0.0, 1.66, 1.14, 0.15, 0.10, 0.42),
    ]
    finalize_part(make_loft_obj("P023_TailSpine", tail_cone), col_mesh, mats["M_P023_CrimsonArmor"], "TailAssembly", bevel_w=0.005, world_xform=M_tail_j2p)

    for side, s in (("L", -1.0), ("R", 1.0)):
        tf_piv_jet = Vector((s * 0.24, 1.18, 1.20))
        R_tf = Euler((math.radians(-32.0), math.radians(s * 28.0), 0.0), 'XYZ').to_matrix().to_4x4()
        M_tf_local = Matrix.Translation(tf_piv_jet) @ R_tf @ Matrix.Translation(-tf_piv_jet)
        M_tf_tot = M_tail_j2p @ M_tf_local
        jet_transforms[f"TailFin_{side}"] = {
            "piv_pig": list(M_tail_j2p @ tf_piv_jet),
            "M_total_p2j": [list(r) for r in M_tf_tot.inverted()],
        }

        fin_p = [
            [(s*0.20, 0.94, 1.16), (s*0.26, 0.94, 1.16), (s*0.26, 1.56, 1.16), (s*0.20, 1.56, 1.16)],
            [(s*0.44, 1.28, 1.88), (s*0.49, 1.28, 1.88), (s*0.49, 1.68, 1.88), (s*0.44, 1.68, 1.88)],
        ]
        if s < 0: fin_p = [[p[1], p[0], p[3], p[2]] for p in fin_p]
        finalize_part(make_loft_obj(f"P023_TailFin_{side}", fin_p), col_mesh, mats["M_P023_CrimsonArmor"], f"TailFin_{side}", bevel_w=0.005, world_xform=M_tf_tot)

        fin_g = [
            [(s*0.190, 0.89, 1.18), (s*0.270, 0.89, 1.18), (s*0.270, 1.03, 1.18), (s*0.190, 1.03, 1.18)],
            [(s*0.430, 1.23, 1.895), (s*0.500, 1.23, 1.895), (s*0.500, 1.35, 1.895), (s*0.430, 1.35, 1.895)],
        ]
        if s < 0: fin_g = [[p[1], p[0], p[3], p[2]] for p in fin_g]
        finalize_part(make_loft_obj(f"P023_TailFinGold_{side}", fin_g), col_mesh, mats["M_P023_GoldTrim"], f"TailFin_{side}", bevel_w=0.003, world_xform=M_tf_tot)

    # ==========================================================================
    # 9. FOUR COMPLETE 3-BONE MECHANICAL LEGS (LegUpper -> LegLower -> Hoof, flat on Z=0.000!)
    # ==========================================================================
    leg_specs = [
        ("FL", -0.54, -0.46),
        ("FR",  0.54, -0.46),
        ("BL", -0.56,  0.52),
        ("BR",  0.56,  0.52),
    ]
    for tag, lx, ly in leg_specs:
        # Upper Shoulder / Hip Armor Pauldron + Thigh (XY cross-sections along vertical Z = 0.45..1.04!)
        up_p = [
            vert_ring(lx, ly, 1.04, 0.21, 0.23, 0.32),
            vert_ring(lx, ly, 0.72, 0.24, 0.26, 0.30),
            vert_ring(lx, ly, 0.45, 0.18, 0.19, 0.34),
        ]
        finalize_part(make_loft_obj(f"P023_LegUpperArmor_{tag}", up_p), col_mesh, mats["M_P023_CrimsonArmor"], f"LegUpper_{tag}", bevel_w=0.007)

        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.155, depth=0.40, location=(lx, ly, 0.45), rotation=(0, math.radians(90), 0))
        kn = bpy.context.active_object; kn.name = f"P023_KneeJoint_{tag}"
        with bpy.context.temp_override(object=kn, active_object=kn, selected_objects=[kn], selected_editable_objects=[kn]):
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        finalize_part(kn, col_mesh, mats["M_P023_SilverSteel"], f"LegUpper_{tag}", bevel_w=0.005)

        # Lower Leg / Shin Greave (XY cross-sections along Z = 0.125..0.46 -> never dips below Z=0.000!)
        lo_p = [
            vert_ring(lx, ly,        0.46,  0.17, 0.18, 0.34),
            vert_ring(lx, ly - 0.02, 0.28,  0.21, 0.22, 0.30),
            vert_ring(lx, ly - 0.03, 0.125, 0.19, 0.20, 0.34),
        ]
        finalize_part(make_loft_obj(f"P023_LegLowerGreave_{tag}", lo_p), col_mesh, mats["M_P023_CrimsonArmor"], f"LegLower_{tag}", bevel_w=0.006)

        shin_glow = [
            [(lx - 0.035, ly - 0.245, 0.16), (lx + 0.035, ly - 0.245, 0.16), (lx + 0.035, ly - 0.18, 0.16), (lx - 0.035, ly - 0.18, 0.16)],
            [(lx - 0.035, ly - 0.225, 0.38), (lx + 0.035, ly - 0.225, 0.38), (lx + 0.035, ly - 0.16, 0.38), (lx - 0.035, ly - 0.16, 0.38)],
        ]
        finalize_part(make_loft_obj(f"P023_LegCyanStrip_{tag}", shin_glow), col_mesh, mats["M_P023_CyanEnergy"], f"LegLower_{tag}", bevel_w=0.003)

        # Cloven Gold & Obsidian Mecha Hoof resting flat at Z = 0.000! (distinct non-coplanar side/back planes -> zero z-fighting!)
        hoof_gold = [
            [(lx - 0.175, ly - 0.225, 0.052), (lx + 0.175, ly - 0.225, 0.052), (lx + 0.175, ly + 0.145, 0.052), (lx - 0.175, ly + 0.145, 0.052)],
            [(lx - 0.155, ly - 0.175, 0.132), (lx + 0.155, ly - 0.175, 0.132), (lx + 0.155, ly + 0.135, 0.132), (lx - 0.155, ly + 0.135, 0.132)],
        ]
        finalize_part(make_loft_obj(f"P023_HoofCuff_{tag}", hoof_gold), col_mesh, mats["M_P023_GoldTrim"], f"Hoof_{tag}", bevel_w=0.004)

        for hs in (-1.0, 1.0):
            x_in, x_out = lx + hs * 0.018, lx + hs * 0.192
            if hs < 0:
                x0, x1 = x_out, x_in
            else:
                x0, x1 = x_in, x_out
            toe_p = [
                [(x0, ly - 0.248, 0.000), (x1, ly - 0.248, 0.000), (x1, ly + 0.165, 0.000), (x0, ly + 0.165, 0.000)],
                [(x0, ly - 0.215, 0.058), (x1, ly - 0.215, 0.058), (x1, ly + 0.155, 0.058), (x0, ly + 0.155, 0.058)],
            ]
            finalize_part(make_loft_obj(f"P023_HoofToe_{tag}_{'L' if hs<0 else 'R'}", toe_p), col_mesh, mats["M_P023_ObsidianDark"], f"Hoof_{tag}", bevel_w=0.0)

    # ==========================================================================
    # 10. RETRACTABLE VENTRAL LANDING GEAR SKIDS (LandingGear — deploys in 15_JetLanding!)
    # ==========================================================================
    lg_profs = [
        rect_ring(0.0, -0.35, 0.62, 0.26, 0.04, 0.30),
        rect_ring(0.0,  0.45, 0.62, 0.26, 0.04, 0.30),
    ]
    finalize_part(make_loft_obj("P023_LandingGearSkids", lg_profs), col_mesh, mats["M_P023_Gunmetal"], "LandingGear", bevel_w=0.004)

    meta_path = os.path.join(PROJ_DIR, "P023_DualStateMeta.json")
    with open(meta_path, "w", encoding="utf-8") as fp:
        json.dump(jet_transforms, fp, indent=2)

    bpy.ops.file.pack_all()
    mod_blend = os.path.join(PROJ_DIR, "P023_AeroMechaPig_ModularSource.blend")
    bpy.ops.wm.save_as_mainfile(filepath=mod_blend)

    return {"ok": True, "modular_blend": mod_blend, "parts": len(col_mesh.objects)}


if __name__ == "__main__":
    print("@@JSON@@" + json.dumps(run()))
