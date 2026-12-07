"""Export the Christmas Farmhouse for Roblox.
Run: blender -b HappyPigFarm_ChristmasFarmhouse.blend --python-exit-code 1 -P scripts/export_roblox.py -- <export_dir>
Writes (into <export_dir>):
  Farmhouse_LV01..05.fbx                      static levels (one MeshPart per component)
  Farmhouse_Upgrade_LV0X_LV0Y.fbx              one armature + rigid-skinned parts + one baked action (60 fps)
  Farmhouse_Idle_Windmill.fbx / _ChristmasBells.fbx
  Farmhouse_LV0N_Collision.fbx                 simplified collision boxes
  textures/T_Farmhouse_Atlas.png               palette atlas (one colour cell per material)
  Farmhouse_UpgradeData.lua                    ModuleScript data for Farmhouse_AnimationController.lua
  export_report.json
The .blend is NOT saved: atlas UVs / vertex colours / material swap only live in this session.
"""
import bpy, bmesh, sys, os, json, math
from mathutils import Vector

STUD = 0.28
a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]
TEX = os.path.join(OUT, "textures")
os.makedirs(TEX, exist_ok=True)
sc = bpy.context.scene
vl = bpy.context.view_layer


def lc(name, node=None):
    node = node or vl.layer_collection
    for ch in node.children:
        if ch.name == name:
            return ch
        r = lc(name, ch)
        if r:
            return r


for c in bpy.data.collections:
    l = lc(c.name)
    if l:
        l.exclude = False
        l.hide_viewport = False
for o in bpy.data.objects:
    o.hide_set(False)
    o.hide_viewport = False
vl.update()

LEVEL_C = {lv: f"1{lv - 1}_Farmhouse_LV0{lv}" for lv in range(1, 6)}
UP_C = {1: "20_Upgrade_LV01_LV02", 2: "21_Upgrade_LV02_LV03", 3: "22_Upgrade_LV03_LV04", 4: "23_Upgrade_LV04_LV05"}
CLIP = {k: f"Farmhouse_Upgrade_LV0{k}_LV0{k + 1}" for k in range(1, 5)}
CLIP_LEN = {1: 252, 2: 288, 3: 312, 4: 360}


# ------------------------------------------------------------------ palette atlas
def base_color(m):
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return tuple(m.diffuse_color)
    c = list(bsdf.inputs["Base Color"].default_value)
    if m.get("fh_glow"):
        c = list(bsdf.inputs["Emission Color"].default_value)
    c[3] = bsdf.inputs["Alpha"].default_value
    return tuple(c)


def lin2srgb(x):
    return x * 12.92 if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055


used = []
for me in bpy.data.meshes:
    if me.users == 0:
        continue
    for m in me.materials:
        if m and m not in used and not m.name.startswith("TMP_"):
            used.append(m)
used.sort(key=lambda m: m.name)
CELL, COLS = 32, 8
ROWS = (len(used) + COLS - 1) // COLS
W, H = CELL * COLS, CELL * max(ROWS, 1)
img = bpy.data.images.new("T_Farmhouse_Atlas", W, H, alpha=True)
px = [0.0] * (W * H * 4)
cell_of = {}
for i, m in enumerate(used):
    cx, cy = i % COLS, i // COLS
    cell_of[m.name] = (cx, cy)
    r, g, b, al = base_color(m)
    rgb = (lin2srgb(r), lin2srgb(g), lin2srgb(b))
    for y in range(cy * CELL, (cy + 1) * CELL):
        row = H - 1 - y  # blender rows start at the bottom; cell (0,0) = top-left in the PNG
        for x in range(cx * CELL, (cx + 1) * CELL):
            k = (row * W + x) * 4
            px[k:k + 4] = [rgb[0], rgb[1], rgb[2], al]
img.pixels[:] = px
atlas_path = os.path.join(TEX, "T_Farmhouse_Atlas.png")
img.filepath_raw = atlas_path
img.file_format = "PNG"
img.save()
img.reload()

atlas = bpy.data.materials.new("M_Farmhouse_Atlas")
nt = atlas.node_tree
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
tx = nt.nodes.new("ShaderNodeTexImage")
tx.image = img
tx.interpolation = "Closest"
nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.6


def cell_uv(m, f, l, mn, size):
    """UV inside the material's cell: small box projection (keeps texel noise-free, safe for mip-maps)."""
    cx, cy = cell_of[m.name]
    n = f.normal
    ax = max(range(3), key=lambda i: abs(n[i]))
    ui, vi = [(1, 2), (0, 2), (0, 1)][ax]
    c = (l.vert.co - mn) / size
    u0 = (cx + 0.5) / COLS
    v0 = 1.0 - (cy + 0.5) / max(ROWS, 1)
    span_u, span_v = 0.5 / COLS, 0.5 / max(ROWS, 1)  # use the middle half of the cell
    return (u0 + (c[ui] - 0.5) * span_u, v0 + (c[vi] - 0.5) * span_v)


def prep_mesh(me):
    mats = list(me.materials)
    cols = [base_color(m) if m else (0.8, 0.8, 0.8, 1) for m in mats] or [(0.8, 0.8, 0.8, 1)]
    bm = bmesh.new()
    bm.from_mesh(me)
    for layer in list(bm.loops.layers.uv.values()):
        bm.loops.layers.uv.remove(layer)
    uv = bm.loops.layers.uv.new("UVMap")
    if bm.verts:
        mn = Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
        mx = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
        size = max(max(mx - mn), 1e-4)
        for f in bm.faces:
            m = mats[f.material_index] if f.material_index < len(mats) else None
            for l in f.loops:
                l[uv].uv = cell_uv(m, f, l, mn, size) if m and m.name in cell_of else (0.0, 0.0)
    mat_idx = [f.material_index for f in bm.faces]
    for f in bm.faces:
        f.material_index = 0
    bm.to_mesh(me)
    bm.free()
    for nme in [c.name for c in me.color_attributes]:
        me.color_attributes.remove(me.color_attributes[nme])
    ca = me.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
    for poly, mi in zip(me.polygons, mat_idx):
        c = cols[mi] if mi < len(cols) else cols[0]
        for li in poly.loop_indices:
            ca.data[li].color = c
    me.color_attributes.active_color = ca
    me["fh_src_materials"] = ",".join(m.name for m in mats if m)
    me.materials.clear()
    me.materials.append(atlas)


done = set()
for c in list(LEVEL_C.values()) + list(UP_C.values()) + ["30_Idle_Animations"]:
    for o in bpy.data.collections[c].objects:
        if o.type == "MESH" and o.data.name not in done:
            prep_mesh(o.data)
            done.add(o.data.name)
# collision meshes: plain grey, no texture needed
for o in bpy.data.collections["40_Collision"].objects:
    o.display_type = "TEXTURED"


# ------------------------------------------------------------------ helpers
def rbx(v):
    return [round(v[0] / STUD, 4), round(v[2] / STUD, 4), round(-v[1] / STUD, 4)]


def select_only(obs):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    vl.objects.active = obs[0]


FBX_COMMON = dict(apply_scale_options="FBX_SCALE_UNITS", apply_unit_scale=True, global_scale=1.0,
                  axis_forward="-Z", axis_up="Y", use_mesh_modifiers=True, mesh_smooth_type="FACE",
                  use_tspace=False, add_leaf_bones=False, path_mode="COPY", embed_textures=True,
                  colors_type="SRGB", use_selection=True)
files = []


def export(path, obs, types, anim=None):
    select_only(obs)
    kw = dict(FBX_COMMON, filepath=path, object_types=types)
    if anim:
        f0, f1 = anim
        sc.name = os.path.splitext(os.path.basename(path))[0]  # FBX take name = clip name
        sc.frame_start, sc.frame_end = f0, f1
        sc.frame_set(f0)
        kw.update(bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
                  bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True, bake_anim_step=1.0,
                  bake_anim_simplify_factor=0.0, use_armature_deform_only=False, armature_nodetype="NULL",
                  primary_bone_axis="Y", secondary_bone_axis="X")
    else:
        kw.update(bake_anim=False)
    r = bpy.ops.export_scene.fbx(**kw)
    tris = 0
    for o in obs:
        if o.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
    files.append(dict(file=os.path.basename(path), ok="FINISHED" in r, bytes=os.path.getsize(path),
                      objects=len(obs), meshes=len([o for o in obs if o.type == "MESH"]), tris=tris,
                      frames=list(anim) if anim else None))


# ------------------------------------------------------------------ union mode (one model for Studio)
def lua(v, ind=0):
    pad = "\t" * ind
    if isinstance(v, dict):
        if not v:
            return "{}"
        items = []
        for k, x in v.items():
            k = str(k)
            key = k if k.isidentifier() else f'["{k}"]'
            items.append(f"{pad}\t{key} = {lua(x, ind + 1)},")
        return "{\n" + "\n".join(items) + f"\n{pad}}}"
    if isinstance(v, (list, tuple)):
        if not v:
            return "{}"
        if all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v):
            return "{" + ", ".join(lua(x) for x in v) + "}"
        return "{\n" + "\n".join(f"{pad}\t{lua(x, ind + 1)}," for x in v) + f"\n{pad}}}"
    if isinstance(v, bool):
        return "true" if v else "false"
    if v is None:
        return "nil"
    if isinstance(v, float):
        return repr(round(v, 5))
    if isinstance(v, int):
        return str(v)
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


if "--union" in a:
    """One copy of every component (from the highest level that has it) + per-level deltas.
    Delta convention: partCF(level) = origin * CFrame(p, q) * origin:Inverse() * importedCF."""
    from mathutils import Matrix
    C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))

    def rdelta(D):
        Dr = C @ D @ C.inverted()
        loc, rot, _ = Dr.decompose()
        return dict(p=[round(loc.x / STUD, 4), round(loc.y / STUD, 4), round(loc.z / STUD, 4)],
                    q=[round(rot.x, 6), round(rot.y, 6), round(rot.z, 6), round(rot.w, 6)])

    UC = bpy.data.collections.new("99_Roblox_Union")
    sc.collection.children.link(UC)
    src = {}
    for lv in range(5, 0, -1):
        for o in bpy.data.collections[LEVEL_C[lv]].objects:
            if o.type == "MESH" and o.name.startswith("LV0"):
                src.setdefault(o.name[5:], (lv, o))
    uparts, union_obs = {}, []
    for rest, (lv, o) in sorted(src.items()):
        u = bpy.data.objects.new(rest, o.data)
        u.matrix_world = o.matrix_world.copy()
        UC.objects.link(u)
        union_obs.append(u)
        levels = {}
        for l2 in range(1, 6):
            t = bpy.data.objects.get(f"LV0{l2}_{rest}")
            if t is not None:
                levels[str(l2)] = rdelta(t.matrix_world @ o.matrix_world.inverted())
        uparts[rest] = dict(comp=rest[:-5] if rest.endswith("_Glow") else rest, src=lv, levels=levels)
    # origin marker (0.2 m cube centred on the Blender origin)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=0.2)
    mme = bpy.data.meshes.new("FarmhouseOrigin")
    bm.to_mesh(mme)
    bm.free()
    mme.materials.append(atlas)
    marker = bpy.data.objects.new("FarmhouseOrigin", mme)
    UC.objects.link(marker)
    # collision boxes per level
    cols = {}
    for o in bpy.data.collections["40_Collision"].objects:
        lv = int(o.name[7])
        ws = [o.matrix_world @ v.co for v in o.data.vertices]
        mn = Vector([min(w[i] for w in ws) for i in range(3)])
        mx = Vector([max(w[i] for w in ws) for i in range(3)])
        cols.setdefault(str(lv), []).append(dict(name=o.name[9:], center=rbx((mn + mx) / 2),
                                                 size=[round((mx.x - mn.x) / STUD, 3), round((mx.z - mn.z) / STUD, 3), round((mx.y - mn.y) / STUD, 3)],
                                                 cylinder=len(o.data.vertices) > 8))
    up = json.load(open(os.path.join(OUT, "Farmhouse_UpgradeData.json"), encoding="utf-8"))
    rt = json.load(open(os.path.join(OUT, "Farmhouse_RuntimeEffects.json"), encoding="utf-8"))
    glass = sorted({n[5:] for lv in rt["glassParts"].values() for n in lv})
    neon = sorted(r for r in uparts if r.endswith("_Glow"))
    lights = {}
    for lv, arr in rt["pointLights"].items():
        lights[lv] = [dict(comp=L["comp"], part=(L["part"][5:] if L["part"] else None), pos=L["pos"],
                           brightness=L["brightness"], range=L["range"], color=L["color"]) for L in arr]
    data = dict(fps=60, maxLevel=5, origin="FarmhouseOrigin", parts=uparts, clips=up["clips"], idle=up["idle"],
                neon=neon, glass=glass, glassTransparency=rt["glassTransparency"], lights=lights, smoke=rt["smoke"],
                collision=cols)
    UOUT = os.path.join(OUT, "roblox_import")
    os.makedirs(UOUT, exist_ok=True)
    with open(os.path.join(UOUT, "FarmhouseData.lua"), "w", encoding="utf-8") as fh:
        fh.write("-- Generated by scripts/export_roblox.py --union. Studs, model space (front = +Z). Do not edit.\nreturn " + lua(data) + "\n")
    json.dump(data, open(os.path.join(UOUT, "FarmhouseData.json"), "w", encoding="utf-8"), separators=(",", ":"))
    select_only(union_obs + [marker])
    p = os.path.join(UOUT, "Farmhouse_AllParts.fbx")
    r = bpy.ops.export_scene.fbx(**dict(FBX_COMMON, filepath=p, object_types={"MESH"}, bake_anim=False))
    print("@@JSON@@" + json.dumps(dict(ok="FINISHED" in r, parts=len(union_obs), bytes=os.path.getsize(p),
                                       tris=sum(sum(len(q.vertices) - 2 for q in o.data.polygons) for o in union_obs))))
    sys.exit(0)

# ------------------------------------------------------------------ static levels
parts = {}
for lv, cn in LEVEL_C.items():
    obs = [o for o in bpy.data.collections[cn].objects if o.type == "MESH"]
    for o in obs:
        ws = [o.matrix_world @ Vector(v) for v in o.bound_box]
        mn = Vector([min(w[i] for w in ws) for i in range(3)])
        mx = Vector([max(w[i] for w in ws) for i in range(3)])
        parts[o.name] = dict(center=rbx((mn + mx) / 2), pivot=rbx(o.matrix_world.translation))
    export(os.path.join(OUT, f"Farmhouse_LV0{lv}.fbx"), obs, {"MESH"})

# ------------------------------------------------------------------ collision
for lv in range(1, 6):
    obs = [o for o in bpy.data.collections["40_Collision"].objects if o.name.startswith(f"COL_LV0{lv}_")]
    export(os.path.join(OUT, f"Farmhouse_LV0{lv}_Collision.fbx"), obs, {"MESH"})

# ------------------------------------------------------------------ upgrade rigs
for k, cn in UP_C.items():
    col = bpy.data.collections[cn]
    rig = next(o for o in col.objects if o.type == "ARMATURE")
    act = bpy.data.actions[CLIP[k]]
    rig.animation_data.action = act
    obs = [rig] + [o for o in col.objects if o.type == "MESH"]
    export(os.path.join(OUT, CLIP[k] + ".fbx"), obs, {"ARMATURE", "MESH"}, anim=(0, CLIP_LEN[k]))

# ------------------------------------------------------------------ idle
IC = bpy.data.collections["30_Idle_Animations"]
for rig_name, act_name, out_name, rng in (("Farmhouse_Idle_Windmill_Rig", "Farmhouse_Idle_Windmill", "Farmhouse_Idle_Windmill", (0, 360)),
                                          ("Farmhouse_Idle_ChristmasBells_Rig", "Farmhouse_Idle_ChristmasBells", "Farmhouse_Idle_ChristmasBells", (0, 120))):
    rig = bpy.data.objects[rig_name]
    rig.animation_data.action = bpy.data.actions[act_name]
    meshes = [o for o in IC.objects if o.type == "MESH" and o.parent == rig]
    export(os.path.join(OUT, out_name + ".fbx"), [rig] + meshes, {"ARMATURE", "MESH"}, anim=rng)
sc.frame_start, sc.frame_end = 0, 360
sc.frame_set(0)


# ------------------------------------------------------------------ Luau data module
def lua(v, ind=0):
    pad = "\t" * ind
    if isinstance(v, dict):
        if not v:
            return "{}"
        items = []
        for k, x in v.items():
            k = str(k)
            key = k if k.isidentifier() else f'["{k}"]'
            items.append(f"{pad}\t{key} = {lua(x, ind + 1)},")
        return "{\n" + "\n".join(items) + f"\n{pad}}}"
    if isinstance(v, (list, tuple)):
        if not v:
            return "{}"
        if all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v):
            return "{" + ", ".join(lua(x) for x in v) + "}"
        return "{\n" + "\n".join(f"{pad}\t{lua(x, ind + 1)}," for x in v) + f"\n{pad}}}"
    if isinstance(v, bool):
        return "true" if v else "false"
    if v is None:
        return "nil"
    if isinstance(v, float):
        return repr(round(v, 5))
    if isinstance(v, int):
        return str(v)
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


up = json.load(open(os.path.join(OUT, "Farmhouse_UpgradeData.json"), encoding="utf-8"))
rt = json.load(open(os.path.join(OUT, "Farmhouse_RuntimeEffects.json"), encoding="utf-8"))
mod = dict(fps=up["fps"], units=up["units"], footprint=up["footprint"]["studs"],
           reference=dict(part="Main_Foundation", note="model origin is recovered from this part's centre"),
           staticParts=parts, levels=up["levels"], clips=up["clips"], idle=up["idle"],
           runtime=dict(neonParts=rt["neonParts"], glassParts=rt["glassParts"], glassTransparency=rt["glassTransparency"],
                        pointLights=rt["pointLights"], smoke=rt["smoke"]))
with open(os.path.join(OUT, "Farmhouse_UpgradeData.lua"), "w", encoding="utf-8") as fh:
    fh.write("-- Generated by scripts/export_roblox.py from HappyPigFarm_ChristmasFarmhouse.blend\n"
             "-- Studs, Roblox axes (X right, Y up, Z toward the viewer). Do not edit by hand.\nreturn " + lua(mod) + "\n")

atlas_map = {m: list(c) for m, c in cell_of.items()}
rep = dict(files=files, atlas=dict(file="textures/T_Farmhouse_Atlas.png", size=[W, H], cell=CELL, cells=atlas_map),
           static_parts=len(parts))
json.dump(rep, open(os.path.join(OUT, "export_report.json"), "w"), indent=1)
print("@@JSON@@" + json.dumps(dict(files=[(f["file"], f["ok"], f["bytes"], f["tris"]) for f in files], materials=len(used))))
