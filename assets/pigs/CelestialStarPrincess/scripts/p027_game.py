"""P027 game version for Roblox: decimated split meshes + baked atlases + FBX export.

blender -b P027_CelestialStarPrincess.blend --python-exit-code 1 -P p027_game.py
Opens the hero blend, builds collection P027_Game, bakes (Cycles, selected-to-active from the hero parts),
saves P027_CelestialStarPrincess_Game.blend (the hero blend is never overwritten) and writes export/*.fbx.
"""
import os
import sys
import json
import math
import bpy
import bmesh
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXP = os.path.join(ROOT, "export")
TEX = os.path.join(ROOT, "textures")
os.makedirs(EXP, exist_ok=True)
os.makedirs(TEX, exist_ok=True)
scn = bpy.context.scene
scn.frame_set(1)
vl = bpy.context.view_layer

# part -> (hero objects, tri budget, texture size)
PARTS = {
    "Body": (["P027_Skin", "P027_Snout", "P027_Nostril_R", "P027_Nostril_L", "P027_Mouth", "P027_Eye_R", "P027_Eye_L",
              "P027_EyeHighlight_R", "P027_EyeHighlight_L", "P027_Lashes_R", "P027_Lashes_L", "P027_Ear_R",
              "P027_Ear_L", "P027_Tail"], 15000, 1024),
    "Glow": (["P027_Constellations", "P027_ForeheadStar"], 8000, 0),
    "Tiara": (["P027_TiaraGold", "P027_TiaraPearls", "P027_TiaraStarGem"], 9000, 1024),
    "Collar": (["P027_CollarLace_Pearl", "P027_CollarLace_Lavender", "P027_CollarPearls", "P027_CollarPendant"],
               14000, 1024),
    "Cuffs": (["P027_HoofCuffs"], 6000, 512),
}
# per-object decimation weight (share of the part budget); small parts stay untouched below their count
KEEP_FULL = {"P027_Eye_R", "P027_Eye_L", "P027_EyeHighlight_R", "P027_EyeHighlight_L", "P027_Nostril_R",
             "P027_Nostril_L", "P027_TiaraStarGem", "P027_ForeheadStar"}

gcol = bpy.data.collections.get("P027_Game") or bpy.data.collections.new("P027_Game")
if gcol.name not in scn.collection.children:
    scn.collection.children.link(gcol)
for ob in list(gcol.objects):
    bpy.data.objects.remove(ob)
dg = bpy.context.evaluated_depsgraph_get()


def tri_count(me):
    me.calc_loop_triangles()
    return len(me.loop_triangles)


def eval_copy(ob):
    """World-space, modifier-applied, triangulated copy of a hero object's mesh."""
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    me.transform(ob.matrix_world)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0002)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    return me


def decimate(me, target):
    n = tri_count(me)
    if n <= target:
        return me
    tmp = bpy.data.objects.new("_dec", me)
    gcol.objects.link(tmp)
    mod = tmp.modifiers.new("dec", "DECIMATE")
    mod.ratio = max(0.02, target / n)
    mod.use_collapse_triangulate = True
    d = bpy.context.evaluated_depsgraph_get()
    out = bpy.data.meshes.new_from_object(tmp.evaluated_get(d))
    bpy.data.objects.remove(tmp)
    bpy.data.meshes.remove(me)
    return out


def build_low(part):
    names, budget, _ = PARTS[part]
    srcs = [bpy.data.objects[n] for n in names]
    mes = [(s.name, eval_copy(s)) for s in srcs]
    fixed = sum(tri_count(m) for n, m in mes if n in KEEP_FULL)
    flex = sum(tri_count(m) for n, m in mes if n not in KEEP_FULL)
    ratio = min(1.0, max(0.05, (budget - fixed) / max(1, flex)))
    bm = bmesh.new()
    for n, m in mes:
        if n not in KEEP_FULL and ratio < 1.0:
            m = decimate(m, int(tri_count(m) * ratio))
        bm.from_mesh(m)
        bpy.data.meshes.remove(m)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(f"P027_Game_{part}")
    bm.to_mesh(me)
    bm.free()
    for uv in list(me.uv_layers):
        me.uv_layers.remove(uv)
    me.materials.clear()
    ob = bpy.data.objects.new(f"P027_Game_{part}", me)
    gcol.objects.link(ob)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return ob, srcs


def smart_uv(ob):
    for o in vl.objects:
        o.select_set(False)
    ob.select_set(True)
    vl.objects.active = ob
    ob.data.uv_layers.new(name="UVMap")
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        r = bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, scale_to_bounds=True)
        bpy.ops.object.mode_set(mode="OBJECT")
    return r


def bake_material(ob, part, size):
    m = bpy.data.materials.new(f"M_P027_Game_{part}")
    ob.data.materials.append(m)
    nt = m.node_tree
    img = bpy.data.images.new(f"_bake_{part}", size, size, alpha=True, float_buffer=True)
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = img
    nt.nodes.active = tn
    return m, img


def swap_emission(mats, attr):
    """Temporarily route a Principled input (Metallic/Roughness/Alpha) into emission for baking. Returns undo."""
    undo = []
    for m in mats:
        if m is None or not m.node_tree:
            continue
        nt = m.node_tree
        for b in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
            ec, es = b.inputs["Emission Color"], b.inputs["Emission Strength"]
            old_links = [(l.from_socket, l.to_socket) for l in nt.links if l.to_socket in (ec, es)]
            undo.append((nt, b, tuple(ec.default_value), es.default_value, old_links))
            for l in [l for l in nt.links if l.to_socket in (ec, es)]:
                nt.links.remove(l)
            src = b.inputs[attr]
            if src.is_linked:
                nt.links.new(src.links[0].from_socket, ec)
            else:
                v = src.default_value
                ec.default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
            es.default_value = 1.0
        # glow mix-shader materials (VFX style): emission only, leave as is
    return undo


def restore(undo):
    for nt, b, ec, es, links in undo:
        e1, e2 = b.inputs["Emission Color"], b.inputs["Emission Strength"]
        for l in [l for l in nt.links if l.to_socket in (e1, e2)]:
            nt.links.remove(l)
        e1.default_value, e2.default_value = ec, es
        for fs, ts in links:
            nt.links.new(fs, ts)


def do_bake(low, srcs, btype, pass_filter=None):
    for o in vl.objects:
        o.select_set(False)
    for s in srcs:
        s.hide_render = False
        s.select_set(True)
    low.select_set(True)
    vl.objects.active = low
    kw = dict(type=btype, use_selected_to_active=True, cage_extrusion=0.012, max_ray_distance=0.04, margin=6,
              margin_type="EXTEND", use_clear=True)
    if pass_filter:
        kw["pass_filter"] = pass_filter
    r = bpy.ops.object.bake(**kw)
    return r


def img_np(img):
    a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)


def save_png(arr, path, gray=False, alpha=False):
    h, w = arr.shape[:2]
    name = os.path.splitext(os.path.basename(path))[0]
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    im = bpy.data.images.new(name, w, h, alpha=alpha)
    im.colorspace_settings.name = "Non-Color" if gray else "sRGB"
    out = np.ones((h, w, 4), np.float32)
    if gray:
        out[..., :3] = arr[..., None] if arr.ndim == 2 else arr[..., :3]
    else:
        out[..., :3] = arr[..., :3]
        if alpha:
            out[..., 3] = arr[..., 3]
    im.pixels.foreach_set(out.ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    return im


def lin2srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


# ------------------------------------------------------------------ bake setup
scn.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    scn.cycles.device = "GPU"
except TypeError:
    pass
scn.cycles.samples = 8
scn.cycles.use_denoising = False
for c in vl.layer_collection.children["P027_CelestialStarPrincess"].children:
    if c.name == "P027_VFX_Aura":
        c.exclude = True

report = {}
for part, (names, budget, size) in PARTS.items():
    low, srcs = build_low(part)
    smart_uv(low)
    tris = tri_count(low.data)
    info = {"tris": tris, "verts": len(low.data.vertices), "texture": size}
    if size:
        mat, img = bake_material(low, part, size)
        src_mats = {s2.material for s in srcs for s2 in s.material_slots}
        # 1) base colour through the emission trick (DIFFUSE colour bakes metals as black)
        u = swap_emission(src_mats, "Base Color")
        r1 = do_bake(low, srcs, "EMIT")
        col = img_np(img).copy()
        restore(u)
        # 2) emission
        do_bake(low, srcs, "EMIT")
        emi = img_np(img).copy()
        # 3) roughness
        do_bake(low, srcs, "ROUGHNESS")
        rough = img_np(img)[..., 0].copy()
        # 4) metalness + alpha through the emission trick
        u = swap_emission(src_mats, "Metallic")
        do_bake(low, srcs, "EMIT")
        metal = img_np(img)[..., 0].copy()
        restore(u)
        u = swap_emission(src_mats, "Alpha")
        do_bake(low, srcs, "EMIT")
        alpha = img_np(img)[..., 0].copy()
        restore(u)
        emi_l = np.clip(emi[..., :3], 0, None)
        e_mask = np.clip(emi_l.max(axis=2) / max(1e-6, np.percentile(emi_l.max(axis=2), 99.7)), 0, 1)
        colour = np.clip(col[..., :3] + emi_l * 0.35, 0, 1)
        rgba = np.dstack([lin2srgb(colour), np.clip(alpha, 0, 1)])
        base = os.path.join(TEX, f"T_P027_{part}")
        cim = save_png(rgba, base + "_Color.png", alpha=(part == "Collar"))
        save_png(rough, base + "_Roughness.png", gray=True)
        save_png(metal, base + "_Metalness.png", gray=True)
        save_png(e_mask, base + "_Emissive.png", gray=True)
        # game material: baked colour (+ emission from mask) for preview & FBX embedding
        nt = mat.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        tn = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
        cim.pack()
        tn.image = cim
        nt.links.new(tn.outputs["Color"], b.inputs["Base Color"])
        if part == "Collar":
            nt.links.new(tn.outputs["Alpha"], b.inputs["Alpha"])
            mat.surface_render_method = "BLENDED"
        for nm, sock in (("Roughness", "Roughness"), ("Metalness", "Metallic")):
            t2 = nt.nodes.new("ShaderNodeTexImage")
            t2.image = bpy.data.images.load(base + f"_{nm}.png", check_existing=True)
            t2.image.colorspace_settings.name = "Non-Color"
            nt.links.new(t2.outputs["Color"], b.inputs[sock])
        t3 = nt.nodes.new("ShaderNodeTexImage")
        t3.image = bpy.data.images.load(base + "_Emissive.png", check_existing=True)
        t3.image.colorspace_settings.name = "Non-Color"
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = 4.0
        nt.links.new(t3.outputs["Color"], mul.inputs[0])
        nt.links.new(tn.outputs["Color"], b.inputs["Emission Color"])
        nt.links.new(mul.outputs[0], b.inputs["Emission Strength"])
        bpy.data.images.remove(img)
        info["bake"] = str(r1)
        info["maps"] = [os.path.basename(base) + s for s in ("_Color.png", "_Roughness.png", "_Metalness.png",
                                                             "_Emissive.png")]
    else:  # Glow: flat neon gold (Roblox Material = Neon, Color = 255,190,90)
        m = bpy.data.materials.get("M_P027_StarGlow")
        low.data.materials.append(m)
        info["roblox"] = "Material Neon, Color (255,190,90)"
    report[part] = info

# ------------------------------------------------------------------ VFX kit (simplified meshes, flat emissive)
VFX_KEEP = ["P027_VFX_Ring_A", "P027_VFX_Ring_B", "P027_VFX_Ring_C", "P027_VFX_MagicCircle",
            "P027_VFX_ShootingStarTrail", "P027_VFX_ShootingStarHead"]
for c in vl.layer_collection.children["P027_CelestialStarPrincess"].children:
    if c.name == "P027_VFX_Aura":
        c.exclude = False
dg = bpy.context.evaluated_depsgraph_get()
vcol = bpy.data.collections.get("P027_Game_VFX") or bpy.data.collections.new("P027_Game_VFX")
if vcol.name not in scn.collection.children:
    scn.collection.children.link(vcol)
vfx_objs = []
for n in VFX_KEEP + [o.name for o in bpy.data.objects if o.name.startswith("P027_VFX_Planet_")
                     or o.name.startswith("P027_VFX_StarPlanet_")]:
    src = bpy.data.objects[n]
    me = eval_copy(src)
    me = decimate(me, 4000)
    me.name = n.replace("P027_VFX_", "P027_GameVFX_")
    ob = bpy.data.objects.new(me.name, me)
    vcol.objects.link(ob)
    vfx_objs.append(ob)
    report.setdefault("VFX", {})[ob.name] = tri_count(me)
for c in vl.layer_collection.children["P027_CelestialStarPrincess"].children:
    if c.name == "P027_VFX_Aura":
        c.exclude = True


# ------------------------------------------------------------------ export
def export(objs, path):
    for o in vl.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    vl.objects.active = objs[0]
    r = bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"},
                                 apply_scale_options="FBX_SCALE_UNITS", path_mode="COPY", embed_textures=True,
                                 use_tspace=False, mesh_smooth_type="FACE", add_leaf_bones=False,
                                 bake_anim=False, axis_forward="-Z", axis_up="Y")
    return r, os.path.getsize(path)


game_objs = [bpy.data.objects[f"P027_Game_{p}"] for p in PARTS]
report["files"] = {}
for o in game_objs:
    p = os.path.join(EXP, o.name + ".fbx")
    report["files"][os.path.basename(p)] = export([o], p)[1]
p = os.path.join(EXP, "P027_CelestialStarPrincess_Game.fbx")
report["files"][os.path.basename(p)] = export(game_objs, p)[1]
p = os.path.join(EXP, "P027_CelestialStarPrincess_VFXKit.fbx")
report["files"][os.path.basename(p)] = export(vfx_objs, p)[1]
try:
    p = os.path.join(EXP, "P027_CelestialStarPrincess_Game.glb")
    for o in vl.objects:
        o.select_set(o in game_objs)
    bpy.ops.export_scene.gltf(filepath=p, use_selection=True, export_format="GLB")
    report["files"][os.path.basename(p)] = os.path.getsize(p)
except Exception as e:
    report["glb_error"] = str(e)

dims = game_objs[0].dimensions
report["body_dims_m"] = [round(dims.x, 3), round(dims.y, 3), round(dims.z, 3)]
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "P027_CelestialStarPrincess_Game.blend"), copy=True)
json.dump(report, open(os.path.join(EXP, "P027_game_report.json"), "w"), indent=1)
print("P027_GAME_OK", json.dumps(report))
