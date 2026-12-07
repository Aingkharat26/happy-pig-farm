"""Export LV1..LV5 FBX for Roblox + tween data (JSON + Luau ModuleScript).
Run: blender -b Christmas_Pork_Factory.blend -P export_roblox.py -- <export_dir>
Does NOT save the .blend (UV/vertex-colour prep is applied to the in-memory copy only).
"""
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
STUD = 0.28
a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
sc.frame_set(1200)

KEEP_FX = ("FX_LV05_Fan", "FX_LV04_BeltCleat")


def exportable(ob):
    if ob.type not in ("MESH", "EMPTY"):
        return False
    if ob.name.startswith("FX_") and not ob.name.startswith(KEEP_FX):
        return False
    return True


def level_objects(lv):
    obs = []
    for k in range(1, lv + 1):
        obs += [o for o in bpy.data.collections[f"Factory_LV0{k}"].all_objects if exportable(o)]
    return obs


def base_color(m):
    if m is None:
        return (0.8, 0.8, 0.8, 1.0)
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    return tuple(bsdf.inputs["Base Color"].default_value) if bsdf else tuple(m.diffuse_color)


def prep_mesh(ob):
    """One UV map (box projection normalised to 0-1) + per-corner vertex colour from material base colour."""
    me = ob.data
    if me.users > 1:
        ob.data = me = me.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    uv = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    if bm.verts:
        mn = Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
        mx = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
        size = max(max(mx - mn), 1e-4)
        for f in bm.faces:
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            u_i, v_i = [(1, 2), (0, 2), (0, 1)][ax]
            for l in f.loops:
                c = (l.vert.co - mn) / size
                l[uv].uv = (min(max(c[u_i], 0.0), 1.0), min(max(c[v_i], 0.0), 1.0))
    bm.to_mesh(me)
    bm.free()
    if "Color" in me.color_attributes:
        me.color_attributes.remove(me.color_attributes["Color"])
    ca = me.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
    cols = [base_color(me.materials[i] if i < len(me.materials) else None) for i in range(max(1, len(me.materials)))]
    for poly in me.polygons:
        c = cols[poly.material_index] if poly.material_index < len(cols) else cols[0]
        for li in poly.loop_indices:
            ca.data[li].color = c
    me.color_attributes.active_color = ca
    me.uv_layers.active = me.uv_layers["UVMap"]


def to_rbx(v):
    """Blender metres (x, y, z) -> Roblox studs (x, z, -y)."""
    return [round(v[0] / STUD, 4), round(v[2] / STUD, 4), round(-v[1] / STUD, 4)]


def rot_to_rbx(r):
    return [r[0], r[2], -r[1]]


dg = bpy.context.evaluated_depsgraph_get()
info = {}
tris_total = {}
for c in bpy.data.collections:
    if not c.name.startswith("Factory_LV"):
        continue
    lv = int(c.name[-1])
    for ob in c.all_objects:
        if not exportable(ob):
            continue
        rec = dict(level=lv, pivot=to_rbx(ob.matrix_world.translation), type=ob.type)
        if ob.type == "MESH":
            prep_mesh(ob)
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            ws = [ob.matrix_world @ v.co for v in me.vertices]
            tri = sum(len(p.vertices) - 2 for p in me.polygons)
            ev.to_mesh_clear()
            mn = Vector([min(w[i] for w in ws) for i in range(3)])
            mx = Vector([max(w[i] for w in ws) for i in range(3)])
            rec.update(center=to_rbx((mn + mx) / 2), size=[round((mx - mn)[i] / STUD, 4) for i in (0, 2, 1)], tris=tri,
                       role=ob.get("anim_role", "static"))
            tris_total[lv] = tris_total.get(lv, 0) + tri
        info[ob.name] = rec

# ---- FBX per level
files = []
for lv in range(1, 6):
    bpy.ops.object.select_all(action="DESELECT")
    obs = level_objects(lv)
    for o in obs:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    p = os.path.join(OUT, f"Christmas_Pork_Factory_LV0{lv}.fbx")
    bpy.ops.export_scene.fbx(filepath=p, use_selection=True, object_types={"MESH", "EMPTY"},
                             apply_scale_options="FBX_SCALE_UNITS", apply_unit_scale=True, global_scale=1.0,
                             axis_forward="-Z", axis_up="Y", use_mesh_modifiers=True, mesh_smooth_type="FACE",
                             use_tspace=False, add_leaf_bones=False, bake_anim=False, path_mode="COPY",
                             embed_textures=True, colors_type="SRGB")
    files.append(dict(file=p, bytes=os.path.getsize(p), objects=len(obs), tris=sum(tris_total.get(k, 0) for k in range(1, lv + 1))))

# ---- tween data
raw = json.load(open(os.path.join(OUT, "tween_data_raw.json")))
clips = {}
for t in raw:
    if t["kind"] == "lights_on":
        continue
    nm = t["name"]
    if nm not in info:
        continue
    e = dict(name=nm, kind=t["kind"], start=round(t["start_s"], 4), dur=t.get("dur_s", 0.4), pivot=info[nm]["pivot"])
    if "offset_m" in t:
        o = t["offset_m"]
        e["offset"] = [round(o[0] / STUD, 3), round(o[2] / STUD, 3), round(-o[1] / STUD, 3)]
        e["rot"] = rot_to_rbx(t["rot_offset_deg"])
        e["scaleFrom"] = t["scale_from"] and [t["scale_from"][0], t["scale_from"][2], t["scale_from"][1]]
        e["settle"] = round(t["settle_m"] / STUD, 3)
        e["appears"] = t["appears"]
    if t["kind"] == "swing":
        e["axis"] = {"X": "X", "Y": "Z", "Z": "Y"}[t["axis"]]
        e["amp"] = t["amp_deg"]
        e["cycles"] = t["cycles"]
    if t["kind"] == "door_open_then_close":
        e["openDeg"] = t["open_deg"]
        e["closeStart"] = t["close_start_s"]
        e["closeEnd"] = t["close_end_s"]
        e["dur"] = 24 / 60
        e["appears"] = True
        e["offset"] = [round((1.0 if t["open_deg"] > 0 else -1.0) / STUD, 3), round(0.5 / STUD, 3), round(1.5 / STUD, 3)]
    clips.setdefault(t["clip"], []).append(e)
for k in clips:
    clips[k].sort(key=lambda e: e["start"])
data = dict(units="studs, Roblox axes (X right, Y up, Z toward the viewer = Blender -Y)",
            fps=60, clipLength=252 / 60,
            reference=dict(name="LV01_Foundation", center=info["LV01_Foundation"]["center"]),
            levels={str(lv): sorted(n for n, r in info.items() if r["level"] == lv) for lv in range(1, 6)},
            clips=clips, parts=info)
json.dump(data, open(os.path.join(OUT, "Christmas_Pork_Factory_tweens.json"), "w"), indent=1)


def lua(v, ind=0):
    pad = "\t" * ind
    if isinstance(v, dict):
        items = []
        for k, x in v.items():
            key = k if k.isidentifier() else f'["{k}"]'
            items.append(f"{pad}\t{key} = {lua(x, ind + 1)},")
        return "{\n" + "\n".join(items) + f"\n{pad}}}"
    if isinstance(v, (list, tuple)):
        if all(isinstance(x, (int, float)) for x in v):
            return "{" + ", ".join(lua(x) for x in v) + "}"
        return "{\n" + "\n".join(f"{pad}\t{lua(x, ind + 1)}," for x in v) + f"\n{pad}}}"
    if isinstance(v, bool):
        return "true" if v else "false"
    if v is None:
        return "nil"
    if isinstance(v, (int, float)):
        return repr(round(v, 4)) if isinstance(v, float) else str(v)
    return '"' + str(v).replace('"', '\\"') + '"'


lua_data = {k: data[k] for k in ("fps", "clipLength", "reference", "levels", "clips")}
with open(os.path.join(OUT, "FactoryUpgradeData.lua"), "w", encoding="utf-8") as fh:
    fh.write("-- Generated from Christmas_Pork_Factory.blend. Studs, Roblox axes.\nreturn " + lua(lua_data) + "\n")
print("@@JSON@@" + json.dumps(dict(files=files, parts=len(info), clips={k: len(v) for k, v in clips.items()})))
