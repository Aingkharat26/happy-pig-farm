"""Export the Christmas Sleigh Event models to FBX for Roblox and save the .blend (live Blender).

python scripts/blender_live.py D:/.../scripts/xmas_export.py
FBX: metres + FBX unit scale, -Z forward / Y up, no leaf bones, deform bones only, vertex colours sRGB.
Each export temporarily puts its root at the world origin; the assembly's ASM_ copies are temporarily
renamed to the real names (Santa, Sleigh_Body, ...) so both FBX sets use the same object names.
Afterwards every FBX is re-imported into a scratch scene to check object/bone/action names.
"""
import os, sys, json
import bpy

HERE = os.path.dirname(os.path.abspath(globals().get("__file__") or sys.argv[0]))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "exports")
os.makedirs(OUT, exist_ok=True)
scn = bpy.data.scenes["ChristmasSleighEvent"]
win = bpy.context.window_manager.windows[0]
win.scene = scn
VL = scn.view_layers[0]
O = bpy.data.objects

FBX = dict(use_selection=True, object_types={"MESH", "ARMATURE", "EMPTY"}, use_mesh_modifiers=True,
           mesh_smooth_type="FACE", add_leaf_bones=False, use_armature_deform_only=True, armature_nodetype="NULL",
           use_triangles=True, use_tspace=False, use_custom_props=False, apply_scale_options="FBX_SCALE_UNITS",
           axis_forward="-Z", axis_up="Y", path_mode="AUTO", colors_type="SRGB", prioritize_active_color=True,
           bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True,
           bake_anim_simplify_factor=0.0, bake_anim_step=1.0)


def export(fname, objs, anim=None):
    for o in scn.objects:
        o.select_set(False)
    for o in objs:
        o.hide_set(False)
        o.select_set(True)
    VL.objects.active = objs[0]
    kw = dict(FBX)
    kw["bake_anim"] = anim is not None
    if anim:
        rig, act = anim
        rig.animation_data.action = bpy.data.actions[act]
        a, b = bpy.data.actions[act].frame_range
        scn.frame_start, scn.frame_end = int(a), int(b)
    path = os.path.join(OUT, fname)
    with bpy.context.temp_override(window=win, scene=scn, view_layer=VL, active_object=objs[0],
                                   selected_objects=objs):
        r = bpy.ops.export_scene.fbx(filepath=path, **kw)
    return {"file": fname, "ok": "FINISHED" in r, "bytes": os.path.getsize(path)}


def at_origin(ob):
    keep = (ob.location.copy(), ob.rotation_euler.copy())
    ob.location = (0, 0, 0)
    ob.rotation_euler = (0, 0, 0)
    return lambda: (setattr(ob, "location", keep[0]), setattr(ob, "rotation_euler", keep[1]))


res = []
scn.frame_set(1)
srig, drig = O["SantaRig"], O["ReindeerRig"]
for rig, mesh, act, fname in ((srig, O["Santa"], "Santa_SitWave", "Santa_Rigged.fbx"),
                              (drig, O["Reindeer"], "Reindeer_FlyRun", "Reindeer_Rigged.fbx")):
    back = at_origin(rig)
    res.append(export(fname, [rig, mesh], (rig, act)))
    back()
SL = ["Sleigh_Body", "Sleigh_GiftSack", "Sleigh_Lantern", "Sleigh_LanternGlass", "Sleigh_Reins", "Sleigh_Shafts"]
back = at_origin(O["Sleigh_Body"])
res.append(export("Sleigh.fbx", [O[n] for n in SL]))
back()
for n in ("DropItem_GiftBox", "DropItem_CandyCane"):
    back = at_origin(O[n])
    res.append(export(n + ".fbx", [O[n]]))
    back()

# assembly: swap names ASM_x <-> x for the export
asm = O["SantaSleigh_Assembly"]
asm_objs = [o for o in scn.objects if o.name.startswith("ASM_")]
swaps = []
for o in asm_objs:
    real = o.name[4:]
    if real in O:
        O[real].name = real + "__master"
    o.name = real
    swaps.append((o, real))
back = at_origin(asm)
try:
    res.append(export("SantaSleigh_Assembly.fbx", [asm] + [o for o, _ in swaps]))
finally:
    back()
    for o, real in swaps:
        o.name = "ASM_" + real
        if real + "__master" in O:
            O[real + "__master"].name = real

srig.animation_data.action = bpy.data.actions["Santa_SitWave"]
drig.animation_data.action = bpy.data.actions["Reindeer_FlyRun"]
scn.frame_start, scn.frame_end = 1, 49
scn.frame_set(1)

# ------------------------------------------------------------------ verify by re-import into a scratch scene
chk = bpy.data.scenes.new("_fbx_check")
win.scene = chk
verify = {}
for r in res:
    before_o, before_a = set(bpy.data.objects), set(bpy.data.actions)
    with bpy.context.temp_override(window=win, scene=chk, view_layer=chk.view_layers[0]):
        bpy.ops.import_scene.fbx(filepath=os.path.join(OUT, r["file"]))
    new_o = [o for o in bpy.data.objects if o not in before_o]
    new_a = [a for a in bpy.data.actions if a not in before_a]
    info = {"objects": sorted(o.name for o in new_o)}
    for o in new_o:
        if o.type == "ARMATURE":
            info["bones"] = [b.name for b in o.data.bones]
        if o.type == "MESH":
            info.setdefault("col_attrs", {})[o.name] = [a.name for a in o.data.color_attributes]
    info["actions"] = {a.name: list(a.frame_range) for a in new_a}
    verify[r["file"]] = info
    for o in new_o:
        d = o.data
        bpy.data.objects.remove(o)
        if d is not None and d.users == 0:
            (bpy.data.meshes if isinstance(d, bpy.types.Mesh) else bpy.data.armatures).remove(d)
    for a in new_a:
        bpy.data.actions.remove(a)
win.scene = scn
bpy.data.scenes.remove(chk)
for m in [m for m in bpy.data.materials if m.users == 0 and not m.get("xmas")]:
    bpy.data.materials.remove(m)

blend = os.path.join(ROOT, "ChristmasSleighEvent.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend)
rep = {"exports": res, "verify": verify, "blend": blend}
json.dump(rep, open(os.path.join(OUT, "export_report.json"), "w"), indent=1)
print(json.dumps(rep, indent=1))
