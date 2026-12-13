"""Export each asset group (collection) to exports/<Group>.fbx; origin = bottom centre (0,0,0), scale 1,
+Y up / -Z forward in Roblox (same FBX settings as the sleigh event). Saves the .blend."""
import os, json
import bpy

ROOT = r"D:/ModelPigHappyPigFarm/PlazaTransform"
OUT = os.path.join(ROOT, "exports")
os.makedirs(OUT, exist_ok=True)
scn = bpy.data.scenes["PlazaTransform"]
win = bpy.context.window_manager.windows[0]
win.scene = scn
VL = scn.view_layers[0]
rep = {}
for gname in ("ChristmasTreeModel", "TrapdoorRing", "EventProps"):
    col = bpy.data.collections[gname]
    objs = [o for o in col.objects if o.type == "MESH"]
    for o in scn.objects:
        o.select_set(False)
    for o in objs:
        assert tuple(o.location) == (0, 0, 0) and tuple(o.scale) == (1, 1, 1), o.name
        o.select_set(True)
    VL.objects.active = objs[0]
    path = os.path.join(OUT, gname + ".fbx")
    with bpy.context.temp_override(window=win, scene=scn, view_layer=VL, active_object=objs[0], selected_objects=objs):
        r = bpy.ops.export_scene.fbx(
            filepath=path, use_selection=True, object_types={"MESH"}, use_mesh_modifiers=True,
            mesh_smooth_type="FACE", use_triangles=True, use_tspace=False, use_custom_props=False,
            apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y", colors_type="SRGB",
            prioritize_active_color=True, bake_anim=False, add_leaf_bones=False)
    rep[gname] = {"ok": "FINISHED" in r, "bytes": os.path.getsize(path), "meshes": len(objs),
                  "tris": sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)}
bpy.ops.wm.save_mainfile()
print(json.dumps(rep, indent=1))
