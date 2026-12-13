"""
Build 'Merry the Elf' (Event Merchant - Candy Cane Shop) in Blender 5.3+
for Roblox ('Raise a Piggy!').

- Cozy Animal Crossing-inspired chibi proportions (~1:2.2 head-to-body)
- Symmetric neutral A-pose (~35 deg arms down, straight legs)
- Facing -Y (Blender Front View), +Z Up -> exports to Roblox as -Z Forward, +Y Up
- Origin/Pivot at (0, 0, 0) strictly at bottom center between the feet
- Watertight quad-dominant topology (~6,000-9,500 tris for character)
- Organized into 'MerryTheElf_Character' and 'MerryTheElf_Props' collections
"""

import math
import os
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

# ============================================================
# PALETTE & CONFIG
# ============================================================
OUT_DIR = Path(r"D:\ModelPigHappyPigFarm\happy-pig-farm\assets\characters\merry_the_elf")
TEX_DIR = OUT_DIR / "textures"
TEX_DIR.mkdir(parents=True, exist_ok=True)


def hex_to_linear(h: str):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4))
    def s2l(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (s2l(r), s2l(g), s2l(b), 1.0)


PALETTE = {
    "M_Elf_Green":      ("#3E7B46", 0.58, 0.0),
    "M_Christmas_Red":  ("#C83737", 0.56, 0.0),
    "M_Pearl_White":    ("#F5F3EE", 0.68, 0.0),
    "M_Fluffy_White":   ("#F7F5F0", 0.82, 0.0),
    "M_Golden_Yellow":  ("#E8B938", 0.28, 0.72),
    "M_Warm_Brown":     ("#6B442A", 0.54, 0.0),
    "M_Dark_Brown":     ("#472C1B", 0.60, 0.0),
    "M_Hair_Brown":     ("#724729", 0.52, 0.0),
    "M_Skin":           ("#F7CBB2", 0.58, 0.0),
    "M_Nose_Peach":     ("#F2AE96", 0.55, 0.0),
    "M_Rosy_Pink":      ("#E89595", 0.62, 0.0),
    "M_Eye_Dark":       ("#281710", 0.14, 0.0),
    "M_Eye_Highlight":  ("#FFFFFF", 0.08, 0.0),
    "M_Bell_Slit":      ("#3B2814", 0.70, 0.0),
    "M_Burlap":         ("#B68F62", 0.86, 0.0),
    "M_Rope":           ("#926B41", 0.84, 0.0),
    "M_Gift_Blue":      ("#4B9CD3", 0.48, 0.0),
}


def generate_face_texture() -> Path:
    """Generate a crisp 1024x1024 stylized hand-painted face texture with soft rosy blush & smile."""
    tex_path = TEX_DIR / "T_MerryTheElf_Face.png"
    try:
        from PIL import Image, ImageDraw, ImageFilter
        W, H = 1024, 1024
        # Base warm cozy skin (#F7CBB2)
        img = Image.new("RGBA", (W, H), (247, 203, 178, 255))

        # Subtle warm forehead/chin shading
        shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shade)
        # Soft rosy cheeks (cylindrical front UV: center U=0.5, cheek U=0.5 +/- 0.115, V_img=0.56)
        for cx in (int(W * 0.375), int(W * 0.625)):
            cy = int(H * 0.565)
            rx, ry = int(W * 0.056), int(H * 0.042)
            sd.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(232, 149, 149, 175))
        # Subtle warm peach bridge tint at nose center
        nx, ny = int(W * 0.50), int(H * 0.535)
        sd.ellipse((nx - 32, ny - 22, nx + 32, ny + 22), fill=(242, 168, 146, 85))
        shade = shade.filter(ImageFilter.GaussianBlur(radius=18))
        img = Image.alpha_composite(img, shade)

        # Warm friendly smile curve (U=0.455..0.545, V_img=0.618..0.648)
        draw = ImageDraw.Draw(img)
        arc_box = (int(W * 0.445), int(H * 0.585), int(W * 0.555), int(H * 0.645))
        draw.arc(arc_box, start=20, end=160, fill=(138, 72, 54, 255), width=8)
        # Tiny corner dimples
        for dx in (int(W * 0.450), int(W * 0.550)):
            dy = int(H * 0.625)
            draw.ellipse((dx - 4, dy - 4, dx + 4, dy + 4), fill=(138, 72, 54, 220))

        img.convert("RGB").save(tex_path, "PNG")
    except Exception as e:
        print("PIL face texture warning:", e)
    return tex_path


def get_or_create_materials(face_tex_path: Path):
    mats = {}
    for name, (hex_col, rough, metal) in PALETTE.items():
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            nt.nodes.clear()
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        bsdf.inputs["Base Color"].default_value = hex_to_linear(hex_col)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if name == "M_Eye_Dark":
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.85
                bsdf.inputs["Coat Roughness"].default_value = 0.05
        mats[name] = mat

    # Face textured material (uses T_MerryTheElf_Face.png)
    fmat = bpy.data.materials.get("M_Face_Skin") or bpy.data.materials.new("M_Face_Skin")
    nt = fmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.58
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if face_tex_path.exists():
        img = bpy.data.images.load(str(face_tex_path), check_existing=True)
        img.reload()
        img.colorspace_settings.name = "sRGB"
        try:
            img.pack()
        except Exception:
            pass
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.extension = "EXTEND"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = hex_to_linear("#F7CBB2")
    mats["M_Face_Skin"] = fmat
    return mats


# ============================================================
# COLLECTION & OBJECT HELPERS
# ============================================================
def ensure_collection(name: str):
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def cleanup_previous():
    for col_name in ("MerryTheElf_Character", "MerryTheElf_Props"):
        col = bpy.data.collections.get(col_name)
        if col:
            for ob in list(col.objects):
                mesh = ob.data if ob.type == "MESH" else None
                bpy.data.objects.remove(ob, do_unlink=True)
                if mesh and mesh.users == 0:
                    bpy.data.meshes.remove(mesh)
            bpy.data.collections.remove(col)


def finalize_mesh(bm: bmesh.types.BMesh, name: str, collection, mat_list, smooth=True, auto_uv=True):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    for m in mat_list:
        mesh.materials.append(m)

    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))

    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    collection.objects.link(ob)
    ob.location = (0.0, 0.0, 0.0)
    ob.rotation_euler = (0.0, 0.0, 0.0)
    ob.scale = (1.0, 1.0, 1.0)

    # Clean non-overlapping 0-1 UV unwrap via smart_project when auto_uv=True
    if auto_uv:
        if not mesh.uv_layers:
            mesh.uv_layers.new(name="UVMap")
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, correct_aspect=True)
        bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def add_quad_sphere(bm, center, radii, subdiv=2, mat_idx=0, rot_euler=None):
    """Add a clean watertight quad sphere (no poles!) transformed to center/radii."""
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.subdivide_edges(tmp, edges=tmp.edges, cuts=subdiv, use_grid_fill=True)
    for v in tmp.verts:
        v.co = v.co.normalized()
    # Relax slightly for uniform quads
    rx, ry, rz = radii
    rot = Euler(rot_euler, "XYZ").to_matrix() if rot_euler else Matrix.Identity(3)
    c = Vector(center)
    vmap = {}
    for v in tmp.verts:
        p = Vector((v.co.x * rx, v.co.y * ry, v.co.z * rz))
        vmap[v] = bm.verts.new(c + rot @ p)
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = mat_idx
    tmp.free()
    return list(vmap.values())


def add_lofted_tube(bm, rings, closed_caps=(True, True), mat_indices=None, twist_per_ring=0.0, stripe_mode=False):
    """
    Create a clean watertight quad-dominant lofted tube from a list of rings.
    Each ring is a list of Vector points (all rings same length N).
    """
    n_rings = len(rings)
    n_seg = len(rings[0])
    bm_rings = []
    for r_i, ring in enumerate(rings):
        bm_rings.append([bm.verts.new(p) for p in ring])

    for r_i in range(n_rings - 1):
        r0 = bm_rings[r_i]
        r1 = bm_rings[r_i + 1]
        for s in range(n_seg):
            s_next = (s + 1) % n_seg
            f = bm.faces.new((r0[s], r0[s_next], r1[s_next], r1[s]))
            if stripe_mode:
                # Smooth helical stripes (rings are pre-rolled along the spine!)
                f.material_index = 1 if (s % 4) < 2 else 0
            elif mat_indices is not None:
                f.material_index = mat_indices[r_i]

    def cap_ring(ring_verts, flip=False, m_idx=0):
        # Quad cap using center pole fan -> pairs of tris merged into quads if even N
        center = sum((v.co for v in ring_verts), Vector((0, 0, 0))) / len(ring_verts)
        # Keep clean quad cap by bridging opposite edges or making clean quad fan
        if len(ring_verts) % 2 == 0 and len(ring_verts) >= 6:
            # Inset 1 ring + center quad grid for clean all-quad cap!
            inner = [bm.verts.new(center.lerp(v.co, 0.45)) for v in ring_verts]
            for s in range(len(ring_verts)):
                sn = (s + 1) % len(ring_verts)
                verts = (ring_verts[s], ring_verts[sn], inner[sn], inner[s])
                if flip:
                    verts = tuple(reversed(verts))
                f = bm.faces.new(verts)
                f.material_index = m_idx
            # Fill inner loop with clean quads (for even N, connect opposite pairs via center)
            half = len(inner) // 2
            # Use center vert + pair into quads (every 2 steps -> 4-gon!)
            if len(inner) % 4 == 0:
                cv = bm.verts.new(center)
                for s in range(0, len(inner), 2):
                    s1 = (s + 1) % len(inner)
                    s2 = (s + 2) % len(inner)
                    verts = (inner[s], inner[s1], inner[s2], cv)
                    if flip:
                        verts = tuple(reversed(verts))
                    f = bm.faces.new(verts)
                    f.material_index = m_idx
            else:
                cv = bm.verts.new(center)
                for s in range(len(inner)):
                    sn = (s + 1) % len(inner)
                    verts = (inner[s], inner[sn], cv)
                    if flip:
                        verts = tuple(reversed(verts))
                    f = bm.faces.new(verts)
                    f.material_index = m_idx
        else:
            cv = bm.verts.new(center)
            for s in range(len(ring_verts)):
                sn = (s + 1) % len(ring_verts)
                verts = (ring_verts[s], ring_verts[sn], cv)
                if flip:
                    verts = tuple(reversed(verts))
                f = bm.faces.new(verts)
                f.material_index = m_idx

    if closed_caps[0]:
        m0 = mat_indices[0] if mat_indices else 0
        cap_ring(bm_rings[0], flip=True, m_idx=m0)
    if closed_caps[1]:
        m1 = mat_indices[-1] if mat_indices else 0
        cap_ring(bm_rings[-1], flip=False, m_idx=m1)
    return bm_rings


def make_frame_ring(center, tangent, up_hint, rx, ry, n_seg=12, roll=0.0):
    t = tangent.normalized()
    if abs(t.dot(up_hint)) > 0.96:
        up_hint = Vector((1, 0, 0))
    right = t.cross(up_hint).normalized()
    up = right.cross(t).normalized()
    pts = []
    for i in range(n_seg):
        a = (2.0 * math.pi * i / n_seg) + roll
        pts.append(center + right * (math.cos(a) * rx) + up * (math.sin(a) * ry))
    return pts


def add_rounded_box(bm, center, size, rot_euler=(0, 0, 0), bevel_w=0.008, mat_idx=0):
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    sx, sy, sz = size
    for v in tmp.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    if bevel_w > 0:
        bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=bevel_w, segments=2, affect="EDGES", clamp_overlap=True)
    rot = Euler(rot_euler, "XYZ").to_matrix()
    c = Vector(center)
    vmap = {v: bm.verts.new(c + rot @ v.co) for v in tmp.verts}
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = mat_idx
    tmp.free()


# ============================================================
# 1. HEAD, EARS, NOSE & FACE DETAILS
# ============================================================
def build_head(col, mats):
    bm = bmesh.new()
    # Quad sphere subdiv=4 -> clean smooth chibi head
    head_center = Vector((0.0, 0.0, 0.815))
    verts = add_quad_sphere(bm, (0, 0, 0), (1.0, 1.0, 1.0), subdiv=4, mat_idx=0)
    for v in verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Chubby cheeks & warm cozy shape
        cheek_bulge = 1.0 + 0.085 * math.exp(-((z + 0.24) / 0.36) ** 2)
        front_cheek = 1.0 + (0.045 if y < 0 else 0.0) * math.exp(-((z + 0.22) / 0.35) ** 2)
        chin_taper = 1.0 - 0.06 * max(0.0, -z - 0.65)
        px = x * 0.225 * cheek_bulge * chin_taper
        py = y * 0.202 * front_cheek
        pz = z * 0.208
        v.co = head_center + Vector((px, py, pz))

    # Neck (watertight overlap into head & collar)
    neck_rings = []
    for z, r in [(0.545, 0.078), (0.585, 0.072), (0.630, 0.074)]:
        neck_rings.append([Vector((math.cos(2*math.pi*i/12)*r, math.sin(2*math.pi*i/12)*r*0.92, z)) for i in range(12)])
    add_lofted_tube(bm, neck_rings, closed_caps=(True, True), mat_indices=[2, 2])

    # Pointed Elf Ears (both sides, angled outward and slightly up)
    for side in (-1, 1):
        spine = [
            (Vector((side * 0.208, 0.012, 0.795)), 0.036, 0.022),
            (Vector((side * 0.252, 0.018, 0.812)), 0.032, 0.018),
            (Vector((side * 0.295, 0.026, 0.834)), 0.021, 0.012),
            (Vector((side * 0.330, 0.034, 0.855)), 0.008, 0.006),
        ]
        rings = []
        for idx, (pt, rz, ry) in enumerate(spine):
            nxt = spine[min(idx+1, len(spine)-1)][0]
            prv = spine[max(idx-1, 0)][0]
            tang = (nxt - prv).normalized()
            ring = make_frame_ring(pt, tang, Vector((0, 0, 1)), ry, rz, n_seg=8)
            rings.append(ring)
        add_lofted_tube(bm, rings, closed_caps=(True, True), mat_indices=[2]*3)

    # Cute Button Nose
    add_quad_sphere(bm, (0.0, -0.205, 0.778), (0.023, 0.017, 0.017), subdiv=2, mat_idx=1)

    ob = finalize_mesh(bm, "Elf_Head", col, [mats["M_Face_Skin"], mats["M_Nose_Peach"], mats["M_Skin"]], smooth=True, auto_uv=False)

    # Clean front-planar UV for M_Face_Skin (front hemisphere) + skin corner for back/ears/neck -> 0 zero-area UV faces!
    mesh = ob.data
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        if poly.material_index == 0 and poly.normal.y < -0.25:
            for li in poly.loop_indices:
                co = mesh.vertices[mesh.loops[li].vertex_index].co - head_center
                # Smooth planar front projection on front-facing polys only -> 0 zero-area UV faces!
                u = 0.5 + (co.x / 0.44) * 0.92
                v = 0.5 + (co.z / 0.44) * 0.96
                uv_layer.data[li].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, v)))
        else:
            n_l = len(poly.loop_indices)
            for idx_l, li in enumerate(poly.loop_indices):
                a = 2.0 * math.pi * idx_l / max(3, n_l)
                uv_layer.data[li].uv = (0.08 + 0.035 * math.cos(a), 0.08 + 0.035 * math.sin(a))
    mesh.update()
    return ob


def build_face_details(col, mats):
    bm = bmesh.new()
    for side in (-1, 1):
        # Glossy dark brown eye oval (large adorable cozy eyes)
        eye_pos = Vector((side * 0.079, -0.188, 0.814))
        eye_rot = (0.06, 0.0, -side * 0.30)
        add_quad_sphere(bm, eye_pos, (0.031, 0.021, 0.036), subdiv=2, mat_idx=0, rot_euler=eye_rot)

        # Two crisp white specular highlight dots (cleanly proud of eye surface, no z-fighting)
        rot_m = Euler(eye_rot, "XYZ").to_matrix()
        hl1 = eye_pos + rot_m @ Vector((-0.009, -0.0195, 0.012))
        hl2 = eye_pos + rot_m @ Vector((0.010, -0.0190, -0.011))
        add_quad_sphere(bm, hl1, (0.0095, 0.006, 0.0095), subdiv=1, mat_idx=1)
        add_quad_sphere(bm, hl2, (0.0050, 0.004, 0.0050), subdiv=1, mat_idx=1)

        # Warm curved eyebrow arch
        brow_pts = [
            Vector((side * 0.044, -0.194, 0.874)),
            Vector((side * 0.074, -0.189, 0.885)),
            Vector((side * 0.106, -0.174, 0.879)),
            Vector((side * 0.124, -0.158, 0.868)),
        ]
        if side < 0:
            brow_pts = list(reversed(brow_pts))
        brow_rings = []
        for idx, pt in enumerate(brow_pts):
            nxt = brow_pts[min(idx+1, len(brow_pts)-1)]
            prv = brow_pts[max(idx-1, 0)]
            r = 0.0075 if idx in (0, 3) else 0.0105
            brow_rings.append(make_frame_ring(pt, nxt - prv, Vector((0, 0, 1)), r * 0.85, r, n_seg=8))
        add_lofted_tube(bm, brow_rings, closed_caps=(True, True), mat_indices=[2]*3)

    return finalize_mesh(bm, "Elf_FaceDetails", col, [mats["M_Eye_Dark"], mats["M_Eye_Highlight"], mats["M_Dark_Brown"]], smooth=True)


# ============================================================
# 2. HAIR (BACK CAP + LAYERED FRONT BANGS + SIDEBURNS)
# ============================================================
def build_hair(col, mats):
    bm = bmesh.new()
    # Back/side hair shell (watertight lofted dome covering back & sides below hat brim)
    # Use a sculpted quad sphere positioned slightly behind head center so it hugs the back & sides cleanly
    hc = Vector((0.0, 0.028, 0.838))
    verts = add_quad_sphere(bm, (0, 0, 0), (1.0, 1.0, 1.0), subdiv=3, mat_idx=0)
    for v in verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Pull front face back so hair doesn't cover the face, keeping full volume in back/sides/top!
        if y < -0.10 and z < 0.35:
            y = -0.10 + (y + 0.10) * 0.20
        # Soft scalloped fullness at back-bottom nape
        nape_wave = 1.0 + (0.06 * math.sin(6.0 * math.atan2(x, y)) if (y > 0.2 and z < -0.35) else 0.0)
        px = x * 0.242 * nape_wave
        py = y * 0.220 * nape_wave
        pz = z * 0.210
        if pz < -0.15:
            pz = -0.15 + (pz + 0.15) * 0.55
        v.co = hc + Vector((px, py, pz))

    # 5 Layered Front Bangs sweeping neatly across the forehead under the hat brim
    bang_specs = [
        # (start, mid, tip, width, thick)
        (Vector((-0.145, -0.155, 0.945)), Vector((-0.125, -0.195, 0.905)), Vector((-0.095, -0.202, 0.875)), 0.044, 0.022),
        (Vector((-0.075, -0.175, 0.960)), Vector((-0.055, -0.214, 0.918)), Vector((-0.020, -0.212, 0.880)), 0.048, 0.024),
        (Vector(( 0.005, -0.180, 0.962)), Vector(( 0.032, -0.215, 0.922)), Vector(( 0.062, -0.206, 0.885)), 0.046, 0.024),
        (Vector(( 0.088, -0.168, 0.955)), Vector(( 0.115, -0.200, 0.914)), Vector(( 0.135, -0.185, 0.880)), 0.044, 0.022),
        (Vector(( 0.152, -0.135, 0.938)), Vector(( 0.178, -0.158, 0.898)), Vector(( 0.185, -0.145, 0.868)), 0.038, 0.020),
    ]
    for p0, p1, p2, w, th in bang_specs:
        pts = [
            (p0, w * 0.85, th * 0.85),
            (p0.lerp(p1, 0.55), w, th),
            (p1, w * 0.82, th * 0.82),
            (p2, w * 0.22, th * 0.28),
        ]
        rings = []
        for i, (pt, rx, ry) in enumerate(pts):
            nxt = pts[min(i+1, len(pts)-1)][0]
            prv = pts[max(i-1, 0)][0]
            rings.append(make_frame_ring(pt, nxt - prv, Vector((0, -1, 0)), rx, ry, n_seg=8))
        add_lofted_tube(bm, rings, closed_caps=(True, True), mat_indices=[0]*3)

    # Sideburn locks in front of ears
    for side in (-1, 1):
        pts = [
            (Vector((side * 0.198, -0.065, 0.905)), 0.028, 0.020),
            (Vector((side * 0.215, -0.068, 0.845)), 0.026, 0.018),
            (Vector((side * 0.210, -0.058, 0.785)), 0.014, 0.012),
        ]
        rings = []
        for i, (pt, rx, ry) in enumerate(pts):
            nxt = pts[min(i+1, len(pts)-1)][0]
            prv = pts[max(i-1, 0)][0]
            rings.append(make_frame_ring(pt, nxt - prv, Vector((0, -1, 0)), rx, ry, n_seg=8))
        add_lofted_tube(bm, rings, closed_caps=(True, True), mat_indices=[0]*2)

    return finalize_mesh(bm, "Elf_Hair", col, [mats["M_Hair_Brown"]], smooth=True)


# ============================================================
# 3. DROOPING ELF HAT & GOLDEN JINGLE BELL
# ============================================================
def build_hat(col, mats):
    bm = bmesh.new()
    # 1. Thick White Fluffy Trim Band (wavy pillowy torus around brow, tilted slightly back)
    n_major = 28
    n_minor = 10
    tilt = Euler((-0.16, 0.0, 0.0), "XYZ").to_matrix()
    band_center = Vector((0.0, 0.010, 0.922))
    rings = []
    for i in range(n_major):
        a = 2.0 * math.pi * i / n_major
        # Elliptical head rim + subtle fluffy cloud bumps
        puff = 1.0 + 0.075 * math.sin(14.0 * a) + 0.035 * math.cos(7.0 * a)
        rx_m, ry_m = 0.244, 0.224
        local_c = Vector((math.cos(a) * rx_m, math.sin(a) * ry_m, 0.0))
        local_t = Vector((-math.sin(a) * rx_m, math.cos(a) * ry_m, 0.0)).normalized()
        c = band_center + tilt @ local_c
        t = (tilt @ local_t).normalized()
        r_tube = 0.045 * puff
        rings.append(make_frame_ring(c, t, tilt @ Vector((0, 0, 1)), r_tube * 0.95, r_tube * 1.10, n_seg=n_minor))

    # Stitch closed torus
    bm_rings = [[bm.verts.new(p) for p in ring] for ring in rings]
    for i in range(n_major):
        r0 = bm_rings[i]
        r1 = bm_rings[(i + 1) % n_major]
        for s in range(n_minor):
            sn = (s + 1) % n_minor
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = 0  # Fluffy White

    # 2. Crimson Stripe (parallel to brim!) + Rounder Forest-Green Drooping Cap (+X left, +Y back-left)
    hat_up = (tilt @ Vector((0, 0, 1))).normalized()
    hat_spine = [
        (band_center + hat_up * 0.018, 0.232, 0.212, 1),  # Red stripe base (even 360 deg!)
        (band_center + hat_up * 0.068, 0.226, 0.206, 1),  # Red stripe top (crisp even band!)
        (band_center + hat_up * 0.118, 0.214, 0.194, 2),  # Green lower dome
        (Vector((0.022, 0.042, 1.100)), 0.194, 0.176, 2),
        (Vector((0.062, 0.064, 1.158)), 0.156, 0.144, 2),
        (Vector((0.132, 0.088, 1.182)), 0.116, 0.110, 2),  # Cozy rounded dome crest
        (Vector((0.206, 0.112, 1.158)), 0.084, 0.082, 2),
        (Vector((0.268, 0.136, 1.095)), 0.058, 0.056, 2),
        (Vector((0.308, 0.154, 1.018)), 0.036, 0.036, 2),
        (Vector((0.326, 0.164, 0.960)), 0.017, 0.017, 2),  # Drooping tip (left + slightly back)
    ]
    cone_rings = []
    cone_mats = []
    for idx, (pt, rx, ry, m_idx) in enumerate(hat_spine):
        if idx < 3:
            t_vec = hat_up
            ring = make_frame_ring(pt, t_vec, Vector((0, -1, 0)), rx, ry, n_seg=16)
        else:
            nxt = hat_spine[min(idx+1, len(hat_spine)-1)][0]
            prv = hat_spine[max(idx-1, 0)][0]
            t_vec = (nxt - prv).normalized()
            ring = make_frame_ring(pt, t_vec, Vector((0, -1, 0)), rx, ry, n_seg=16)
        cone_rings.append(ring)
        if idx < len(hat_spine) - 1:
            cone_mats.append(m_idx)
    add_lofted_tube(bm, cone_rings, closed_caps=(True, True), mat_indices=cone_mats)

    # 3. Round Metallic Gold Jingle Bell at the drooping tip (+X left, +Y back-left)
    bell_c = Vector((0.334, 0.168, 0.922))
    add_quad_sphere(bm, bell_c, (0.048, 0.048, 0.046), subdiv=2, mat_idx=3)
    # Equatorial ridge ring on bell
    ridge_rings = []
    for dz, r in [(-0.008, 0.051), (0.0, 0.053), (0.008, 0.051)]:
        ridge_rings.append([bell_c + Vector((math.cos(2*math.pi*i/12)*r, math.sin(2*math.pi*i/12)*r, dz)) for i in range(12)])
    add_lofted_tube(bm, ridge_rings, closed_caps=(True, True), mat_indices=[3, 3])
    # Top connector stud attaching bell solidly to hat tip
    add_quad_sphere(bm, Vector((0.330, 0.166, 0.964)), (0.016, 0.016, 0.016), subdiv=1, mat_idx=3)
    # Small dark bell keyhole slit on bottom-front
    add_quad_sphere(bm, bell_c + Vector((0.0, -0.040, -0.022)), (0.010, 0.009, 0.010), subdiv=1, mat_idx=4)

    return finalize_mesh(
        bm, "Elf_Hat", col,
        [mats["M_Fluffy_White"], mats["M_Christmas_Red"], mats["M_Elf_Green"], mats["M_Golden_Yellow"], mats["M_Bell_Slit"]],
        smooth=True,
    )


# ============================================================
# 4. TUNIC, COLLAR SHAWL, BELT, ARMS & HANDS
# ============================================================
def build_tunic_and_arms(col, mats):
    bm = bmesh.new()

    # 1. Forest-Green Tunic (bell-shaped cozy torso) + Pearl White bottom trim
    tunic_profile = [
        # (z, rx, ry, mat_above)
        (0.288, 0.214, 0.162, 1),  # White trim bottom
        (0.320, 0.212, 0.160, 0),  # Green starts
        (0.375, 0.194, 0.148, 0),  # Waist (under belt)
        (0.445, 0.178, 0.140, 0),  # Mid chest
        (0.515, 0.168, 0.132, 0),  # Upper chest
        (0.575, 0.142, 0.112, 0),  # Shoulders
        (0.600, 0.088, 0.078, 0),  # Neckline
    ]
    t_rings = []
    t_mats = []
    n_t = 20
    for idx, (z, rx, ry, m_idx) in enumerate(tunic_profile):
        ring = []
        for s in range(n_t):
            a = 2.0 * math.pi * s / n_t
            # Slight plump belly curve in front
            front_boost = 1.04 if math.sin(a) < 0 else 1.0
            ring.append(Vector((math.cos(a) * rx, math.sin(a) * ry * front_boost, z)))
        t_rings.append(ring)
        if idx < len(tunic_profile) - 1:
            t_mats.append(m_idx)
    add_lofted_tube(bm, t_rings, closed_caps=(True, True), mat_indices=t_mats)

    # Two small metallic gold chest buttons
    for bz, by in ((0.495, -0.143), (0.442, -0.150)):
        add_quad_sphere(bm, (0.0, by, bz), (0.016, 0.011, 0.016), subdiv=2, mat_idx=3)

    # 2. Symmetric A-Pose Arms (~35 degrees down from horizontal)
    for side in (-1, 1):
        sh = Vector((side * 0.136, 0.0, 0.538))
        el = Vector((side * 0.258, 0.0, 0.452))
        wr = Vector((side * 0.362, 0.0, 0.379))
        arm_dir = (wr - sh).normalized()

        # Upper Green Sleeve (shoulder -> elbow)
        up_specs = [
            (sh + arm_dir * (-0.01), 0.062, 0.060),
            (sh + arm_dir * 0.035, 0.068, 0.064),
            (sh + arm_dir * 0.095, 0.062, 0.058),
            (el + arm_dir * 0.005, 0.056, 0.054),
        ]
        up_rings = [make_frame_ring(p, arm_dir, Vector((0, 0, 1)), rx, ry, n_seg=12) for p, rx, ry in up_specs]
        add_lofted_tube(bm, up_rings, closed_caps=(True, True), mat_indices=[0]*3)

        # Jagged Red Cuff around elbow (flared collar ring with zigzag edge)
        cuff_rings = []
        for off, r_base, zig in [(-0.016, 0.062, 0.0), (0.005, 0.066, 0.0), (0.028, 0.060, 0.014)]:
            c = el + arm_dir * off
            right = arm_dir.cross(Vector((0, 0, 1))).normalized()
            up_v = right.cross(arm_dir).normalized()
            ring = []
            for s in range(12):
                a = 2.0 * math.pi * s / 12
                z_push = zig if (s % 2 == 0) else -zig * 0.35
                ring.append(c + arm_dir * z_push + right * (math.cos(a) * r_base) + up_v * (math.sin(a) * r_base))
            cuff_rings.append(ring)
        add_lofted_tube(bm, cuff_rings, closed_caps=(True, True), mat_indices=[2, 2])

        # Red-and-White Striped Forearm Sleeve (elbow -> wrist)
        n_stripes = 6
        f_rings = []
        f_mats = []
        for i in range(n_stripes + 1):
            t = i / n_stripes
            pt = el.lerp(wr, t)
            r = 0.048 * (1 - t) + 0.039 * t
            f_rings.append(make_frame_ring(pt, arm_dir, Vector((0, 0, 1)), r, r, n_seg=12))
            if i < n_stripes:
                # Alternating White (1) & Red (2), ending with White wrist band
                f_mats.append(1 if (i % 2 == 0 or i == n_stripes - 1) else 2)
        add_lofted_tube(bm, f_rings, closed_caps=(True, True), mat_indices=f_mats)

        # Cute Smooth Chibi Hand (rounded palm + thumb + 4 stubby fingers in neutral A-pose)
        palm_c = wr + arm_dir * 0.036
        # Align hand orientation along arm_dir
        right_h = arm_dir.cross(Vector((0, 0, 1))).normalized()
        up_h = right_h.cross(arm_dir).normalized()
        # Palm
        hand_rot = (0.0, side * 0.62, 0.0)
        add_quad_sphere(bm, palm_c, (0.042, 0.034, 0.028), subdiv=2, mat_idx=4, rot_euler=hand_rot)

        # Thumb (pointing forward-inward & slightly down)
        thumb_base = palm_c + arm_dir * (-0.005) + Vector((0, -0.024, -0.010))
        thumb_tip = thumb_base + arm_dir * 0.026 + Vector((0, -0.026, -0.012))
        t_dir = (thumb_tip - thumb_base).normalized()
        t_rings = [
            make_frame_ring(thumb_base, t_dir, Vector((0, 0, 1)), 0.013, 0.013, n_seg=8),
            make_frame_ring(thumb_base.lerp(thumb_tip, 0.55), t_dir, Vector((0, 0, 1)), 0.012, 0.012, n_seg=8),
            make_frame_ring(thumb_tip, t_dir, Vector((0, 0, 1)), 0.009, 0.009, n_seg=8),
        ]
        add_lofted_tube(bm, t_rings, closed_caps=(True, True), mat_indices=[4, 4])

        # 4 relaxed chibi fingers fanned gently
        for fi, (fy, f_len, f_rad) in enumerate([(-0.020, 0.036, 0.011), (-0.006, 0.041, 0.011), (0.008, 0.039, 0.0105), (0.021, 0.032, 0.010)]):
            f_base = palm_c + arm_dir * 0.026 + Vector((0, fy, 0))
            f_tip = f_base + arm_dir * f_len + Vector((0, fy * 0.25, -0.006))
            f_dir = (f_tip - f_base).normalized()
            fr = [
                make_frame_ring(f_base, f_dir, Vector((0, 0, 1)), f_rad, f_rad, n_seg=8),
                make_frame_ring(f_base.lerp(f_tip, 0.55), f_dir, Vector((0, 0, 1)), f_rad * 0.92, f_rad * 0.92, n_seg=8),
                make_frame_ring(f_tip, f_dir, Vector((0, 0, 1)), f_rad * 0.68, f_rad * 0.68, n_seg=8),
            ]
            add_lofted_tube(bm, fr, closed_caps=(True, True), mat_indices=[4, 4])

    return finalize_mesh(
        bm, "Elf_Tunic_Arms", col,
        [mats["M_Elf_Green"], mats["M_Pearl_White"], mats["M_Christmas_Red"], mats["M_Golden_Yellow"], mats["M_Skin"]],
        smooth=True,
    )


def build_collar(col, mats):
    """Jagged crimson-red elf collar shawl + snug neck wrap + short back scarf tail."""
    bm = bmesh.new()

    # 1. Cozy neck collar ring (wraps around neck cleanly)
    n_c = 24
    neck_rings = []
    for z, rx, ry in [(0.568, 0.132, 0.112), (0.592, 0.122, 0.104), (0.616, 0.102, 0.088)]:
        neck_rings.append([Vector((math.cos(2*math.pi*i/n_c)*rx, math.sin(2*math.pi*i/n_c)*ry, z)) for i in range(n_c)])
    add_lofted_tube(bm, neck_rings, closed_caps=(True, True), mat_indices=[0, 0])

    # 2. 7 Pointed Jagged Elf Collar Petals draping smoothly over shoulders & chest (cleanly proud of tunic)
    n_petals = 7
    for p in range(n_petals):
        # Center petals nicely: one pointing down front-center (-Y), symmetrical left/right, and back
        ang = -math.pi / 2.0 + (2.0 * math.pi * p / n_petals)
        ca, sa = math.cos(ang), math.sin(ang)
        # Direction outward from neck
        out_xy = Vector((ca * 1.15, sa * 0.96, 0.0))
        tang_xy = Vector((-sa, ca, 0.0)).normalized()

        # Petal spine from neck down over tunic (proud by ~12mm to avoid any z-fighting)
        p0 = Vector((ca * 0.105, sa * 0.092, 0.596))
        p1 = Vector((ca * 0.168, sa * 0.138, 0.556))
        p2 = Vector((ca * 0.188, sa * 0.156, 0.502))
        petal_specs = [
            (p0, 0.056, 0.015),
            (p1, 0.062, 0.014),
            (p2, 0.008, 0.008),
        ]
        rings = []
        for idx, (pt, w, th) in enumerate(petal_specs):
            nxt = petal_specs[min(idx+1, 2)][0]
            prv = petal_specs[max(idx-1, 0)][0]
            dir_v = (nxt - prv).normalized()
            nrm = dir_v.cross(tang_xy).normalized()
            ring = []
            for s in range(8):
                a = 2.0 * math.pi * s / 8
                ring.append(pt + tang_xy * (math.cos(a) * w) + nrm * (math.sin(a) * th))
            rings.append(ring)
        add_lofted_tube(bm, rings, closed_caps=(True, True), mat_indices=[0, 0])

    # 3. Neat short back scarf tail (matches Back View!)
    tail_pts = [
        (Vector((-0.075, 0.108, 0.585)), 0.036, 0.012),
        (Vector((-0.088, 0.145, 0.525)), 0.040, 0.012),
        (Vector((-0.096, 0.162, 0.445)), 0.044, 0.011),
    ]
    t_rings = []
    for i, (pt, w, th) in enumerate(tail_pts):
        nxt = tail_pts[min(i+1, 2)][0]
        prv = tail_pts[max(i-1, 0)][0]
        t_rings.append(make_frame_ring(pt, nxt - prv, Vector((0, 1, 0)), w, th, n_seg=8))
    add_lofted_tube(bm, t_rings, closed_caps=(True, True), mat_indices=[0, 0])

    return finalize_mesh(bm, "Elf_Collar", col, [mats["M_Christmas_Red"]], smooth=True)


def build_belt(col, mats):
    """Dark brown waist belt + chunky rounded-square golden buckle with hollow center."""
    bm = bmesh.new()

    # 1. Leather belt strap wrapping cleanly around tunic waist (offset proud by ~10mm)
    n_b = 24
    belt_rings = []
    for z, scale_r in [(0.358, 1.00), (0.386, 1.015), (0.414, 1.00)]:
        ring = []
        for s in range(n_b):
            a = 2.0 * math.pi * s / n_b
            front_boost = 1.045 if math.sin(a) < 0 else 1.0
            rx = 0.205 * scale_r
            ry = 0.160 * scale_r * front_boost
            ring.append(Vector((math.cos(a) * rx, math.sin(a) * ry, z)))
        belt_rings.append(ring)
    add_lofted_tube(bm, belt_rings, closed_caps=(True, True), mat_indices=[0, 0])

    # 2. Chunky Rounded-Square Golden Buckle (single watertight hollow frame — zero overlapping bars!)
    bc = Vector((0.0, -0.174, 0.386))
    ow, oh = 0.044, 0.036  # outer half-width/height
    iw, ih = 0.028, 0.021  # inner hole half-width/height
    y_front, y_back = bc.y - 0.012, bc.y + 0.010

    def rect_loop(hw, hh, y_val):
        # 8-point chamfered rounded rectangle
        ch = 0.008
        pts = [
            Vector((-hw + ch, y_val,  hh)), Vector(( hw - ch, y_val,  hh)),
            Vector(( hw,      y_val,  hh - ch)), Vector(( hw,      y_val, -hh + ch)),
            Vector(( hw - ch, y_val, -hh)), Vector((-hw + ch, y_val, -hh)),
            Vector((-hw,      y_val, -hh + ch)), Vector((-hw,      y_val,  hh - ch)),
        ]
        return [bm.verts.new(Vector((p.x, p.y, bc.z + p.z))) for p in pts]

    of = rect_loop(ow, oh, y_front)
    ob_l = rect_loop(ow, oh, y_back)
    inf = rect_loop(iw, ih, y_front)
    inb = rect_loop(iw, ih, y_back)
    n_k = len(of)
    for i in range(n_k):
        j = (i + 1) % n_k
        for quad in (
            (of[i], of[j], inf[j], inf[i]),      # Front face
            (ob_l[j], ob_l[i], inb[i], inb[j]),  # Back face
            (of[j], of[i], ob_l[i], ob_l[j]),    # Outer rim
            (inf[i], inf[j], inb[j], inb[i]),    # Inner hole rim
        ):
            f = bm.faces.new(quad)
            f.material_index = 1

    # Small gold prong pin solidly anchored into the left inner rim of the buckle (zero floating parts!)
    add_rounded_box(bm, bc + Vector((-0.016, -0.002, 0.0)), (0.044, 0.010, 0.010), bevel_w=0.002, mat_idx=1)

    return finalize_mesh(bm, "Elf_Belt", col, [mats["M_Dark_Brown"], mats["M_Golden_Yellow"]], smooth=True)


# ============================================================
# 5. LEGS, STRIPED SOCKS & CURLED-TOE ELF BOOTS
# ============================================================
def build_legs_and_boots(col, mats):
    bm = bmesh.new()

    for side in (-1, 1):
        lx = side * 0.098

        # 1. Dark Brown Fitted Trousers (hip inside tunic -> knee)
        pant_specs = [
            (0.335, 0.076, 0.074),
            (0.285, 0.070, 0.068),
            (0.235, 0.062, 0.060),
            (0.198, 0.056, 0.055),
        ]
        p_rings = [[Vector((lx + math.cos(2*math.pi*i/12)*rx, math.sin(2*math.pi*i/12)*ry, z)) for i in range(12)] for z, rx, ry in pant_specs]
        add_lofted_tube(bm, p_rings, closed_caps=(True, True), mat_indices=[0]*3)

        # 2. Red-and-White Striped Socks peeking above boots (Z = 0.210 -> 0.125)
        sock_z = [0.210, 0.188, 0.166, 0.144, 0.122]
        s_rings = [[Vector((lx + math.cos(2*math.pi*i/12)*0.048, math.sin(2*math.pi*i/12)*0.048, z)) for i in range(12)] for z in sock_z]
        add_lofted_tube(bm, s_rings, closed_caps=(True, True), mat_indices=[2, 1, 2, 1])

        # 3. Red Folded Boot Cuff around ankle (Z = 0.105 -> 0.152, flared at top)
        cuff_specs = [
            (0.098, 0.056, 0.060),
            (0.126, 0.062, 0.066),
            (0.150, 0.068, 0.072),
        ]
        c_rings = [[Vector((lx + math.cos(2*math.pi*i/12)*rx, math.sin(2*math.pi*i/12)*ry, z)) for i in range(12)] for z, rx, ry in cuff_specs]
        add_lofted_tube(bm, c_rings, closed_caps=(True, True), mat_indices=[1, 1])

        # 4. Warm-Brown Curled-Toe Elf Boot (flat sole strictly at Z = 0.000, toes curled slightly outward!)
        boot_spine = [
            (Vector((lx,  0.058, 0.044)), 0.054, 0.044),
            (Vector((lx,  0.015, 0.046)), 0.058, 0.046),
            (Vector((lx + side * 0.006, -0.042, 0.044)), 0.056, 0.044),
            (Vector((lx + side * 0.020, -0.096, 0.040)), 0.045, 0.035),
            (Vector((lx + side * 0.038, -0.138, 0.054)), 0.029, 0.025),
            (Vector((lx + side * 0.052, -0.158, 0.084)), 0.016, 0.016),
            (Vector((lx + side * 0.054, -0.146, 0.108)), 0.008, 0.008),
        ]
        b_rings = []
        for idx, (pt, rx, rz) in enumerate(boot_spine):
            nxt = boot_spine[min(idx+1, len(boot_spine)-1)][0]
            prv = boot_spine[max(idx-1, 0)][0]
            t_vec = (nxt - prv).normalized()
            ring = make_frame_ring(pt, t_vec, Vector((0, 0, 1)), rx, rz, n_seg=12)
            clamped = []
            for p in ring:
                clamped.append(Vector((p.x, p.y, max(0.0, p.z))))
            b_rings.append(clamped)
        add_lofted_tube(bm, b_rings, closed_caps=(True, True), mat_indices=[3]*(len(boot_spine)-1))

        # Ankle shaft connecting boot into red cuff
        shaft_rings = [
            [Vector((lx + math.cos(2*math.pi*i/12)*0.054, math.sin(2*math.pi*i/12)*0.056, 0.050)) for i in range(12)],
            [Vector((lx + math.cos(2*math.pi*i/12)*0.052, math.sin(2*math.pi*i/12)*0.054, 0.112)) for i in range(12)],
        ]
        add_lofted_tube(bm, shaft_rings, closed_caps=(True, True), mat_indices=[3])

        # Small Golden Bell on the curled toe tip!
        bell_pt = Vector((lx + side * 0.055, -0.150, 0.118))
        add_quad_sphere(bm, bell_pt, (0.020, 0.020, 0.020), subdiv=2, mat_idx=4)

    return finalize_mesh(
        bm, "Elf_Legs_Boots", col,
        [mats["M_Dark_Brown"], mats["M_Christmas_Red"], mats["M_Pearl_White"], mats["M_Warm_Brown"], mats["M_Golden_Yellow"]],
        smooth=True,
    )


# ============================================================
# 6. SEPARATE PROPS (MerryTheElf_Props collection, origin at 0,0,0)
# ============================================================
def build_candy_cane_mesh(bm, origin, height=0.72, radius=0.036, hook_r=0.105, rot_euler=(0, 0, 0)):
    """Add a watertight, diagonally red-and-white striped candy cane into bm."""
    rot = Euler(rot_euler, "XYZ").to_matrix()
    orig = Vector(origin)
    pts = []
    # Straight shaft from z=radius*0.85 (so dome tip touches Z=0.000!) to z = height - hook_r - radius
    shaft_top = height - hook_r - radius
    n_shaft = 14
    for i in range(n_shaft + 1):
        z = radius * 0.85 + (shaft_top - radius * 0.85) * (i / n_shaft)
        pts.append(Vector((0.0, 0.0, z)))
    # 180-degree shepherd hook curving toward +X
    n_hook = 12
    for i in range(1, n_hook + 1):
        a = math.pi * (i / n_hook)
        x = hook_r * (1.0 - math.cos(a))
        z = shaft_top + hook_r * math.sin(a)
        pts.append(Vector((x, 0.0, z)))
    # Short downward tip
    pts.append(Vector((2.0 * hook_r, 0.0, shaft_top - 0.045)))

    rings = []
    n_seg = 12
    # Add rounded start & end tip rings so ends are smooth hemispherical caps (zero overlapping spheres!)
    t_start = (pts[1] - pts[0]).normalized()
    t_end = (pts[-1] - pts[-2]).normalized()
    ext_pts = [
        (pts[0] - t_start * (radius * 0.85), radius * 0.35),
        (pts[0] - t_start * (radius * 0.45), radius * 0.82),
    ] + [(p, radius) for p in pts] + [
        (pts[-1] + t_end * (radius * 0.45), radius * 0.82),
        (pts[-1] + t_end * (radius * 0.85), radius * 0.35),
    ]
    for idx, (p, r) in enumerate(ext_pts):
        nxt = ext_pts[min(idx+1, len(ext_pts)-1)][0]
        prv = ext_pts[max(idx-1, 0)][0]
        t_vec = (nxt - prv).normalized()
        roll = idx * (2.0 * math.pi / n_seg) * 1.15
        ring = make_frame_ring(p, t_vec, Vector((0, 1, 0)), r, r, n_seg=n_seg, roll=roll)
        rings.append([orig + rot @ q for q in ring])

    add_lofted_tube(bm, rings, closed_caps=(True, True), stripe_mode=True)


def build_prop_candy_cane(col, mats):
    bm = bmesh.new()
    build_candy_cane_mesh(bm, (0.0, 0.0, 0.0), height=0.72, radius=0.036, hook_r=0.105)
    return finalize_mesh(bm, "Prop_CandyCane", col, [mats["M_Pearl_White"], mats["M_Christmas_Red"]], smooth=True)


def add_mini_gift_box(bm, center, size, rot_euler, box_mat, rib_mat):
    add_rounded_box(bm, center, size, rot_euler=rot_euler, bevel_w=0.006, mat_idx=box_mat)
    sx, sy, sz = size
    # Two cross ribbon bands layered cleanly (distinct X/Y/Z offsets -> zero coplanar z-fighting!)
    add_rounded_box(bm, center, (sx * 0.24, sy + 0.009, sz + 0.009), rot_euler=rot_euler, bevel_w=0.002, mat_idx=rib_mat)
    add_rounded_box(bm, center, (sx + 0.015, sy * 0.24, sz + 0.015), rot_euler=rot_euler, bevel_w=0.002, mat_idx=rib_mat)
    # Cute bow loops on top (spaced cleanly around a center knot -> zero coplanar overlap!)
    rot = Euler(rot_euler, "XYZ").to_matrix()
    top = Vector(center) + rot @ Vector((0, 0, sz * 0.5 + 0.016))
    add_quad_sphere(bm, top, (0.010, 0.010, 0.010), subdiv=1, mat_idx=rib_mat, rot_euler=rot_euler)
    for s in (-1, 1):
        bp = top + rot @ Vector((s * 0.021, 0, 0.005))
        add_quad_sphere(bm, bp, (0.018, 0.011, 0.012), subdiv=1, mat_idx=rib_mat, rot_euler=rot_euler)


def build_prop_gift_sack(col, mats):
    bm = bmesh.new()
    # 1. Plump Burlap Sack body (Z = 0.000 -> 0.40, cinched at Z = 0.31)
    sack_profile = [
        (0.000, 0.140, 0.132),
        (0.040, 0.198, 0.184),
        (0.115, 0.222, 0.205),
        (0.200, 0.202, 0.188),
        (0.275, 0.150, 0.140),
        (0.318, 0.122, 0.115),  # Cinched waist
        (0.365, 0.155, 0.145),  # Ruffled open rim
        (0.398, 0.168, 0.156),
    ]
    n_s = 20
    s_rings = []
    for idx, (z, rx, ry) in enumerate(sack_profile):
        ring = []
        for s in range(n_s):
            a = 2.0 * math.pi * s / n_s
            ruffle = 1.0 + (0.075 * math.sin(7.0 * a) if idx >= 6 else 0.025 * math.cos(5.0 * a))
            ring.append(Vector((math.cos(a) * rx * ruffle, math.sin(a) * ry * ruffle, z)))
        s_rings.append(ring)
    add_lofted_tube(bm, s_rings, closed_caps=(True, True), mat_indices=[0]*(len(sack_profile)-1))

    # 2. Tied Rope Cord around cinched neck (closed 20x8 torus -> zero flat caps / zero z-fighting!)
    n_rm, n_rn = 20, 8
    r_rings = []
    for i in range(n_rm):
        a = 2.0 * math.pi * i / n_rm
        c = Vector((math.cos(a) * 0.130, math.sin(a) * 0.123, 0.318))
        t = Vector((-math.sin(a) * 0.130, math.cos(a) * 0.123, 0.0)).normalized()
        r_rings.append(make_frame_ring(c, t, Vector((0, 0, 1)), 0.014, 0.014, n_seg=n_rn))
    bm_rr = [[bm.verts.new(p) for p in ring] for ring in r_rings]
    for i in range(n_rm):
        r0 = bm_rr[i]
        r1 = bm_rr[(i + 1) % n_rm]
        for s in range(n_rn):
            sn = (s + 1) % n_rn
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = 1
    # Knot + hanging rope tails cleanly separated below the knot
    add_quad_sphere(bm, (0.0, -0.142, 0.318), (0.022, 0.018, 0.020), subdiv=1, mat_idx=1)
    for side in (-1, 1):
        tp = [
            Vector((side * 0.018, -0.144, 0.300)),
            Vector((side * 0.042, -0.158, 0.264)),
            Vector((side * 0.058, -0.164, 0.228)),
        ]
        tr = [make_frame_ring(pt, tp[min(i+1,2)] - tp[max(i-1,0)], Vector((0, -1, 0)), 0.010, 0.010, n_seg=8) for i, pt in enumerate(tp)]
        add_lofted_tube(bm, tr, closed_caps=(True, True), mat_indices=[1, 1])

    # 3. Wrapped Mini Gift Boxes peeking out of the open top (cleanly spaced -> zero z-fighting!)
    # Material indices: 0=Burlap, 1=Rope, 2=White, 3=Red, 4=Green, 5=Gold, 6=Blue
    add_mini_gift_box(bm, ( 0.002,  0.056, 0.458), (0.108, 0.098, 0.108), ( 0.14, -0.14,  0.18), box_mat=4, rib_mat=3)
    add_mini_gift_box(bm, ( 0.076, -0.048, 0.415), (0.092, 0.086, 0.090), (-0.16,  0.22, -0.32), box_mat=3, rib_mat=5)
    add_mini_gift_box(bm, (-0.076, -0.042, 0.408), (0.088, 0.084, 0.086), ( 0.14,  0.20,  0.42), box_mat=6, rib_mat=5)

    # 4. Two Mini Candy Canes peeking out cleanly on left & right of sack opening (starting above rope ring)
    for cc_orig, cc_rot in [
        (Vector((-0.095, 0.028, 0.335)), (0.10, -0.42, 2.85)),
        (Vector(( 0.096, 0.032, 0.338)), (-0.08, 0.40, 0.35)),
    ]:
        tmp = bmesh.new()
        build_candy_cane_mesh(tmp, (0, 0, 0), height=0.25, radius=0.015, hook_r=0.042)
        rot_m = Euler(cc_rot, "XYZ").to_matrix()
        vmap = {v: bm.verts.new(cc_orig + rot_m @ v.co) for v in tmp.verts}
        for f in tmp.faces:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.material_index = 2 if f.material_index == 0 else 3
        tmp.free()

    return finalize_mesh(
        bm, "Prop_GiftSack", col,
        [mats["M_Burlap"], mats["M_Rope"], mats["M_Pearl_White"], mats["M_Christmas_Red"],
         mats["M_Elf_Green"], mats["M_Golden_Yellow"], mats["M_Gift_Blue"]],
        smooth=True,
    )


# ============================================================
# MAIN BUILD ENTRYPOINT
# ============================================================
def run():
    cleanup_previous()
    face_tex = generate_face_texture()
    mats = get_or_create_materials(face_tex)

    char_col = ensure_collection("MerryTheElf_Character")
    props_col = ensure_collection("MerryTheElf_Props")

    char_objs = [
        build_head(char_col, mats),
        build_face_details(char_col, mats),
        build_hair(char_col, mats),
        build_hat(char_col, mats),
        build_tunic_and_arms(char_col, mats),
        build_collar(char_col, mats),
        build_belt(char_col, mats),
        build_legs_and_boots(char_col, mats),
    ]

    prop_objs = [
        build_prop_candy_cane(props_col, mats),
        build_prop_gift_sack(props_col, mats),
    ]

    # Keep MerryTheElf_Props at (0,0,0) as requested, hidden in viewport by default so it doesn't overlap character at origin
    props_col.hide_viewport = True
    props_col.hide_render = True

    # Setup nice studio lighting & world for inspection
    scene = bpy.context.scene
    if scene.world and scene.world.use_nodes:
        bg = next((n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"), None)
        if bg:
            bg.inputs["Color"].default_value = (0.88, 0.85, 0.80, 1.0)
            bg.inputs["Strength"].default_value = 0.65

    # Report triangle counts
    deps = bpy.context.evaluated_depsgraph_get()
    char_tris = 0
    stats = {}
    for ob in char_objs + prop_objs:
        ev = ob.evaluated_get(deps)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        t = len(me.loop_triangles)
        ev.to_mesh_clear()
        stats[ob.name] = {"tris": t, "dims": [round(d, 3) for d in ob.dimensions]}
        if ob in char_objs:
            char_tris += t

    print(f"BUILT MerryTheElf! Character total tris = {char_tris}")
    for k, v in stats.items():
        print(f"  {k}: {v['tris']} tris, dims={v['dims']}")
    return {"char_tris": char_tris, "stats": stats}


if __name__ == "__main__":
    run()
