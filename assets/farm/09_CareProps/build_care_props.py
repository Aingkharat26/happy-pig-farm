"""
Happy Pig Farm - Stylized 3D Care Props & Water Stream Texture (Blender 5.3 + blender-skills)

Generates:
  1. SM_FeedScoopBucket.glb  - Stylized wooden feed bucket with metal hoops, handle, and grain mound
  2. SM_WateringCan.glb      - Stylized sky-blue enamel watering can with curved spout, brass rose & handle
  3. T_WaterStream_Beam.png  - Tileable stylized glossy water-streak alpha texture for 60fps Roblox Beams
  4. T_WaterBubble_Soft.png  - Crisp glossy soap bubble PNG for Roblox ParticleEmitters

Run headless:
  "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python-exit-code 1 -P build_care_props.py
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(HERE, "textures")
EXP_DIR = os.path.join(HERE, "export")
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(EXP_DIR, exist_ok=True)

SKILLS = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\tools\blender-skills\skills"
for sub in (
    "blender-retopology-uv/scripts",
    "blender-texture-baking/scripts",
    "blender-asset-qa/scripts",
    "blender-export-pipelines/scripts",
):
    p = os.path.join(SKILLS, sub)
    if p not in sys.path:
        sys.path.insert(0, p)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        scn.cycles.device = "GPU"
    except Exception:
        scn.cycles.device = "CPU"


def make_mat(name, base_rgba, rough=0.45, metal=0.0, noise_scale=12.0, noise_var=0.08):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal

    tex = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.55

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["Factor"].default_value = noise_var
    r, g, b, a = base_rgba
    mix.inputs["A"].default_value = (r, g, b, a)
    mix.inputs["B"].default_value = (max(0, r * 0.72), max(0, g * 0.72), max(0, b * 0.72), a)

    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], mix.inputs["Factor"])
    # Subtle stylized color variation using multiply factor
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["To Min"].default_value = 0.0
    ramp.inputs["To Max"].default_value = noise_var * 2.5
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_lathe(bm, profile_rz, segs=24, mat_idx=0, cap_bottom=True, cap_top=True, offset=Vector()):
    rings = []
    for r, z in profile_rz:
        ring = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            ring.append(bm.verts.new(offset + Vector((r * math.cos(a), r * math.sin(a), z))))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(segs):
            f = bm.faces.new((rings[k][i], rings[k][(i + 1) % segs], rings[k + 1][(i + 1) % segs], rings[k + 1][i]))
            f.material_index = mat_idx
    if cap_bottom and profile_rz[0][0] > 1e-4:
        c = bm.verts.new(offset + Vector((0, 0, profile_rz[0][1])))
        for i in range(segs):
            f = bm.faces.new((c, rings[0][(i + 1) % segs], rings[0][i]))
            f.material_index = mat_idx
    if cap_top and profile_rz[-1][0] > 1e-4:
        c = bm.verts.new(offset + Vector((0, 0, profile_rz[-1][1])))
        for i in range(segs):
            f = bm.faces.new((c, rings[-1][i], rings[-1][(i + 1) % segs]))
            f.material_index = mat_idx


def add_tube(bm, points_r, sides=12, mat_idx=0, cap_start=True, cap_end=True):
    rings = []
    n = len(points_r)
    for idx, (pt, rad) in enumerate(points_r):
        if idx == 0:
            t = (points_r[1][0] - pt).normalized()
        elif idx == n - 1:
            t = (pt - points_r[-2][0]).normalized()
        else:
            t = (points_r[idx + 1][0] - points_r[idx - 1][0]).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
        x = t.cross(up).normalized()
        y = t.cross(x).normalized()
        ring = []
        for j in range(sides):
            a = 2 * math.pi * j / sides
            ring.append(bm.verts.new(pt + (x * math.cos(a) + y * math.sin(a)) * rad))
        rings.append(ring)
    for k in range(n - 1):
        for j in range(sides):
            f = bm.faces.new((rings[k][j], rings[k][(j + 1) % sides], rings[k + 1][(j + 1) % sides], rings[k + 1][j]))
            f.material_index = mat_idx
    if cap_start:
        c = bm.verts.new(points_r[0][0])
        for j in range(sides):
            f = bm.faces.new((c, rings[0][(j + 1) % sides], rings[0][j]))
            f.material_index = mat_idx
    if cap_end:
        c = bm.verts.new(points_r[-1][0])
        for j in range(sides):
            f = bm.faces.new((c, rings[-1][j], rings[-1][(j + 1) % sides]))
            f.material_index = mat_idx


def bake_and_export(obj, name):
    # Ensure outward normals and smooth shading
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True

    # Smart UV unwrap
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Bake 1024px BaseColor + Roughness + Metallic via Cycles OPTIX
    scn = bpy.context.scene
    scn.cycles.samples = 16
    scn.cycles.use_denoising = False
    scn.render.bake.margin = 8
    scn.render.bake.use_pass_direct = False
    scn.render.bake.use_pass_indirect = False
    scn.render.bake.use_pass_color = True

    baked_paths = {}
    for ch, btype, cspace in (
        ("BC", "DIFFUSE", "sRGB"),
        ("R", "ROUGHNESS", "Non-Color"),
    ):
        img = bpy.data.images.new(f"T_{name}_{ch}", 1024, 1024, alpha=False)
        img.colorspace_settings.name = cspace
        # Place active image texture node in every material on obj
        tmp_nodes = []
        for mat in obj.data.materials:
            nt = mat.node_tree
            node = nt.nodes.new("ShaderNodeTexImage")
            node.image = img
            nt.nodes.active = node
            tmp_nodes.append((nt, node))
        bpy.ops.object.bake(type=btype)
        out_path = os.path.join(TEX_DIR, f"T_{name}_{ch}.png")
        img.filepath_raw = out_path
        img.file_format = "PNG"
        img.save()
        baked_paths[ch] = (out_path, img)
        for nt, node in tmp_nodes:
            nt.nodes.remove(node)

    # Replace multi-material with single clean baked PBR material for Roblox GLB
    clean_mat = bpy.data.materials.new(f"M_{name}")
    clean_mat.use_nodes = True
    nt = clean_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.08
    t_bc = nt.nodes.new("ShaderNodeTexImage")
    t_bc.image = baked_paths["BC"][1]
    t_r = nt.nodes.new("ShaderNodeTexImage")
    t_r.image = baked_paths["R"][1]
    nt.links.new(t_bc.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t_r.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    obj.data.materials.clear()
    obj.data.materials.append(clean_mat)

    # Export GLB
    glb_path = os.path.join(EXP_DIR, f"{name}.glb")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
    )
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    print(f"EXPORTED {name}: tris={tris}, dims={tuple(round(d, 3) for d in obj.dimensions)}, path={glb_path}")
    return glb_path


def build_feed_bucket():
    clear_scene()
    bm = bmesh.new()
    # 0: warm oak wood, 1: dark bronze iron bands, 2: golden grain mound, 3: warm rope handle
    # Tapered wooden bucket body (~0.58m tall, bottom r=0.22, top r=0.31)
    add_lathe(bm, [
        (0.215, 0.00), (0.225, 0.03), (0.245, 0.16), (0.275, 0.34),
        (0.305, 0.50), (0.315, 0.55), (0.295, 0.57), (0.268, 0.54),
        (0.255, 0.44),
    ], segs=24, mat_idx=0, cap_bottom=True, cap_top=False)

    # Slight vertical stave ribs around the bucket for stylized farm look
    for i in range(12):
        a = 2 * math.pi * i / 12
        ca, sa = math.cos(a), math.sin(a)
        pts = [
            (Vector((0.228 * ca, 0.228 * sa, 0.03)), 0.016),
            (Vector((0.268 * ca, 0.268 * sa, 0.28)), 0.018),
            (Vector((0.308 * ca, 0.308 * sa, 0.54)), 0.018),
        ]
        add_tube(bm, pts, sides=6, mat_idx=0, cap_start=True, cap_end=True)

    # Lower & upper dark bronze metal bands
    for r_band, z_band in ((0.246, 0.13), (0.304, 0.46)):
        add_lathe(bm, [
            (r_band - 0.004, z_band - 0.025),
            (r_band + 0.014, z_band - 0.022),
            (r_band + 0.016, z_band),
            (r_band + 0.014, z_band + 0.022),
            (r_band - 0.004, z_band + 0.025),
        ], segs=28, mat_idx=1, cap_bottom=False, cap_top=False)

    # Handle lugs on left/right sides (X = +/-0.315)
    for sx in (-1, 1):
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.032, matrix=Matrix.Translation((sx * 0.315, 0, 0.51)))
        for f in bm.faces[-80:]:
            f.material_index = 1

    # Curved arched bail handle with wooden grip at the top
    arch_pts = []
    for i in range(15):
        u = i / 14
        ang = math.pi * u
        x = -math.cos(ang) * 0.32
        z = 0.51 + math.sin(ang) * 0.27
        y = -math.sin(ang) * 0.06  # leans slightly back so it doesn't block pouring front (+Y)
        rad = 0.024 if 0.38 <= u <= 0.62 else 0.013
        arch_pts.append((Vector((x, y, z)), rad))
    add_tube(bm, arch_pts, sides=10, mat_idx=3, cap_start=True, cap_end=True)

    # Sculpted golden feed/corn mound peeking over the rim!
    add_lathe(bm, [
        (0.275, 0.45), (0.285, 0.52), (0.245, 0.585), (0.175, 0.63), (0.09, 0.655), (0.01, 0.665)
    ], segs=22, mat_idx=2, cap_bottom=False, cap_top=True)
    # Chunky feed pellets nestled on top of the mound
    for i in range(11):
        a = i * 2.39996
        rr = 0.06 + 0.14 * ((i % 4) / 3.0)
        z = 0.64 - rr * 0.38
        ret = bmesh.ops.create_icosphere(
            bm, subdivisions=1, radius=0.034 + (i % 3) * 0.007,
            matrix=Matrix.Translation((rr * math.cos(a), rr * math.sin(a), z)) @ Matrix.Scale(0.75, 4, (0, 0, 1))
        )
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = 2

    me = bpy.data.meshes.new("SM_FeedScoopBucket_mesh")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("SM_FeedScoopBucket", me)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(make_mat("Wood", (0.58, 0.33, 0.16, 1.0), rough=0.68, noise_scale=16, noise_var=0.12))
    obj.data.materials.append(make_mat("Iron", (0.22, 0.18, 0.15, 1.0), rough=0.42, metal=0.65, noise_scale=10, noise_var=0.06))
    obj.data.materials.append(make_mat("Grain", (0.95, 0.74, 0.22, 1.0), rough=0.55, noise_scale=24, noise_var=0.14))
    obj.data.materials.append(make_mat("Handle", (0.76, 0.56, 0.30, 1.0), rough=0.60, noise_scale=14, noise_var=0.10))
    bake_and_export(obj, "SM_FeedScoopBucket")


def build_watering_can():
    clear_scene()
    bm = bmesh.new()
    # 0: sky-blue enamel body, 1: glossy cream trim, 2: golden brass rose & nozzle
    # Plump stylized watering can tank (center at 0,0, base z=0, height=0.50m)
    add_lathe(bm, [
        (0.24, 0.00), (0.265, 0.03), (0.285, 0.14), (0.275, 0.30),
        (0.250, 0.44), (0.262, 0.48), (0.245, 0.50), (0.215, 0.48), (0.205, 0.40),
    ], segs=26, mat_idx=0, cap_bottom=True, cap_top=False)

    # Cream decorative belly stripe & top rim collar
    add_lathe(bm, [
        (0.283, 0.19), (0.292, 0.21), (0.292, 0.25), (0.281, 0.27),
    ], segs=26, mat_idx=1, cap_bottom=False, cap_top=False)

    # Half-lid splash guard over the front top of the tank (+Y is spout front!)
    lid_r = 0.245
    lid_z = 0.475
    lid_segs = 12
    c_top = bm.verts.new(Vector((0, 0.02, lid_z + 0.02)))
    arc = []
    for i in range(lid_segs + 1):
        a = -math.pi * 0.05 + math.pi * 1.10 * (i / lid_segs)
        arc.append(bm.verts.new(Vector((math.cos(a) * lid_r, math.sin(a) * lid_r, lid_z))))
    for i in range(lid_segs):
        f = bm.faces.new((c_top, arc[i], arc[i + 1]))
        f.material_index = 1

    # Graceful curved gooseneck spout pointing forward (+Y) and upward (+Z)
    spout_pts = [
        (Vector((0, 0.23, 0.12)), 0.072),
        (Vector((0, 0.36, 0.18)), 0.056),
        (Vector((0, 0.49, 0.30)), 0.044),
        (Vector((0, 0.60, 0.44)), 0.038),
        (Vector((0, 0.67, 0.51)), 0.042),
    ]
    add_tube(bm, spout_pts, sides=14, mat_idx=0, cap_start=False, cap_end=False)

    # Golden brass sprinkler rose (flared head at spout tip, facing +Y/+Z)
    tip = Vector((0, 0.67, 0.51))
    dir_v = Vector((0, 0.72, 0.68)).normalized()
    quat = dir_v.to_track_quat("Z", "X")
    m_rose = Matrix.Translation(tip) @ quat.to_matrix().to_4x4()
    rose_prof = [(0.040, 0.0), (0.068, 0.04), (0.115, 0.095), (0.118, 0.115), (0.102, 0.125)]
    rose_rings = []
    segs = 20
    for r, z in rose_prof:
        ring = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            p = m_rose @ Vector((r * math.cos(a), r * math.sin(a), z))
            ring.append(bm.verts.new(p))
        rose_rings.append(ring)
    for k in range(len(rose_rings) - 1):
        for i in range(segs):
            f = bm.faces.new((rose_rings[k][i], rose_rings[k][(i + 1) % segs], rose_rings[k + 1][(i + 1) % segs], rose_rings[k + 1][i]))
            f.material_index = 2
    c_face = bm.verts.new(m_rose @ Vector((0, 0, 0.132)))
    for i in range(segs):
        f = bm.faces.new((c_face, rose_rings[-1][i], rose_rings[-1][(i + 1) % segs]))
        f.material_index = 2

    # Big cute looped top + rear handle (-Y side curving over top)
    handle_pts = [
        (Vector((0, 0.14, 0.49)), 0.026),
        (Vector((0, 0.02, 0.65)), 0.028),
        (Vector((0, -0.18, 0.66)), 0.028),
        (Vector((0, -0.36, 0.56)), 0.028),
        (Vector((0, -0.44, 0.37)), 0.028),
        (Vector((0, -0.40, 0.18)), 0.026),
        (Vector((0, -0.24, 0.10)), 0.026),
    ]
    add_tube(bm, handle_pts, sides=12, mat_idx=1, cap_start=True, cap_end=True)

    me = bpy.data.meshes.new("SM_WateringCan_mesh")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("SM_WateringCan", me)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(make_mat("EnamelBlue", (0.16, 0.68, 0.96, 1.0), rough=0.26, metal=0.10, noise_scale=8, noise_var=0.04))
    obj.data.materials.append(make_mat("CreamTrim", (0.94, 0.96, 0.98, 1.0), rough=0.30, metal=0.05, noise_scale=8, noise_var=0.03))
    obj.data.materials.append(make_mat("BrassRose", (0.96, 0.76, 0.22, 1.0), rough=0.25, metal=0.80, noise_scale=12, noise_var=0.05))
    bake_and_export(obj, "SM_WateringCan")


def generate_water_textures():
    """Generate tileable glossy water-stream texture & soft soap-bubble texture (256x256 RGBA)."""
    # 1) Tileable vertical flowing water streaks (U = along beam length in Roblox, V = across beam width!)
    # Note: In Roblox Beam, U runs from Attachment0 -> Attachment1, and TextureSpeed scrolls along U!
    W, H = 256, 256
    img = bpy.data.images.new("T_WaterStream_Beam", W, H, alpha=True)
    px = [0.0] * (W * H * 4)
    for y in range(H):
        v = y / (H - 1)  # across width (0..1)
        # Soft edge fade across beam width
        edge = math.sin(v * math.pi) ** 0.75
        for x in range(W):
            u = x / W  # along flow direction (seamless tile 0..1)
            # Multiple overlapping smooth animated ripples + specular streaks
            s1 = 0.5 + 0.5 * math.sin(2 * math.pi * (u * 2.0) + math.sin(v * math.pi * 3.0) * 0.8)
            s2 = 0.5 + 0.5 * math.sin(2 * math.pi * (u * 3.0 + 0.35) - v * math.pi * 2.0)
            center_glow = math.exp(-((v - 0.5) * 3.4) ** 2)
            # Crisp glossy highlight stripe offset slightly off-center
            spec_line = math.exp(-((v - 0.36) * 10.0) ** 2) * (0.45 + 0.55 * s1)
            spec_line2 = math.exp(-((v - 0.66) * 12.0) ** 2) * (0.35 + 0.65 * s2)
            # Droplet breakup modulation along U
            pulse = 0.42 + 0.35 * s1 + 0.23 * s2
            alpha = min(1.0, edge * (0.42 * pulse + 0.55 * spec_line + 0.35 * spec_line2))
            # Bright sparkling sky-blue core with pure white specular gleams
            whiteness = min(1.0, 0.30 * center_glow + 0.85 * spec_line + 0.65 * spec_line2)
            r = 0.45 + 0.55 * whiteness
            g = 0.85 + 0.15 * whiteness
            b = 1.0
            i = (y * W + x) * 4
            px[i], px[i + 1], px[i + 2], px[i + 3] = r, g, b, alpha
    img.pixels.foreach_set(px)
    p_stream = os.path.join(TEX_DIR, "T_WaterStream_Beam.png")
    img.filepath_raw = p_stream
    img.file_format = "PNG"
    img.save()
    print("SAVED", p_stream)

    # 2) Glossy pastel iridescent soap bubble (256x256 RGBA)
    img2 = bpy.data.images.new("T_WaterBubble_Soft", W, H, alpha=True)
    px2 = [0.0] * (W * H * 4)
    for y in range(H):
        ny = (y / (H - 1)) * 2.0 - 1.0
        for x in range(W):
            nx = (x / (W - 1)) * 2.0 - 1.0
            rr = math.hypot(nx, ny)
            if rr >= 0.96:
                a = 0.0
                r = g = b = 1.0
            else:
                # Thin transparent middle, crisp glowing fresnel rim
                rim = (rr / 0.92) ** 3.2
                rim_fade = max(0.0, 1.0 - max(0.0, rr - 0.86) / 0.10)
                # Two glossy specular highlights (top-left big crescent, bottom-right dot)
                hl1 = math.exp(-(((nx + 0.36) * 4.2) ** 2 + ((ny - 0.36) * 4.2) ** 2))
                hl2 = math.exp(-(((nx - 0.38) * 7.5) ** 2 + ((ny + 0.38) * 7.5) ** 2)) * 0.65
                a = min(1.0, (0.12 + 0.72 * rim + 0.95 * hl1 + 0.70 * hl2) * rim_fade)
                # Subtle rainbow tint around the rim
                ang = math.atan2(ny, nx)
                r = min(1.0, 0.78 + 0.18 * math.sin(ang + 0.5) * rim + hl1)
                g = min(1.0, 0.92 + 0.08 * math.sin(ang + 2.5) * rim + hl1)
                b = min(1.0, 0.98 + 0.02 * math.sin(ang + 4.5) * rim + hl1)
            i = (y * W + x) * 4
            px2[i], px2[i + 1], px2[i + 2], px2[i + 3] = r, g, b, a
    img2.pixels.foreach_set(px2)
    p_bub = os.path.join(TEX_DIR, "T_WaterBubble_Soft.png")
    img2.filepath_raw = p_bub
    img2.file_format = "PNG"
    img2.save()
    print("SAVED", p_bub)


if __name__ == "__main__":
    build_feed_bucket()
    build_watering_can()
    generate_water_textures()
    print("ALL CARE PROPS & WATER TEXTURES DONE")
