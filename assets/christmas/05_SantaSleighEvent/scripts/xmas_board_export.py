"""Export the event board to exports/EventBoard.fbx (board at origin, clock hands at rest = 12 o'clock), verify by
re-import, save the .blend. Same FBX settings as xmas_export.py."""
import os, sys, json
import bpy

HERE = os.path.dirname(os.path.abspath(globals().get("__file__") or sys.argv[0]))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "exports")
scn = bpy.data.scenes["ChristmasSleighEvent"]
win = bpy.context.window_manager.windows[0]
win.scene = scn
VL = scn.view_layers[0]
O = bpy.data.objects
names = ["EventBoard", "EventBoard_Screen", "EventBoard_Header", "EventBoard_ClockHandHour",
         "EventBoard_ClockHandMinute"]
objs = [O[n] for n in names]
board = O["EventBoard"]
keep = {o.name: (o.location.copy(), o.rotation_euler.copy()) for o in objs}
board.location = (0, 0, 0)
for o in objs[3:]:
    o.rotation_euler = (0, 0, 0)
for o in scn.objects:
    o.select_set(False)
for o in objs:
    o.select_set(True)
VL.objects.active = board
path = os.path.join(OUT, "EventBoard.fbx")
try:
    with bpy.context.temp_override(window=win, scene=scn, view_layer=VL, active_object=board, selected_objects=objs):
        r = bpy.ops.export_scene.fbx(
            filepath=path, use_selection=True, object_types={"MESH", "EMPTY"}, use_mesh_modifiers=True,
            mesh_smooth_type="FACE", use_triangles=True, use_tspace=False, use_custom_props=False,
            apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y", colors_type="SRGB",
            prioritize_active_color=True, bake_anim=False, add_leaf_bones=False)
finally:
    for o in objs:
        o.location, o.rotation_euler = keep[o.name]

chk = bpy.data.scenes.new("_fbx_check")
win.scene = chk
before = set(bpy.data.objects)
with bpy.context.temp_override(window=win, scene=chk, view_layer=chk.view_layers[0]):
    bpy.ops.import_scene.fbx(filepath=path)
new = [o for o in bpy.data.objects if o not in before]
info = {o.name: [a.name for a in o.data.color_attributes] for o in new if o.type == "MESH"}
for o in new:
    d = o.data
    bpy.data.objects.remove(o)
    if d is not None and d.users == 0:
        bpy.data.meshes.remove(d)
win.scene = scn
bpy.data.scenes.remove(chk)
for m in [m for m in bpy.data.materials if m.users == 0 and not (m.get("xmas") or m.get("xmas_board"))]:
    bpy.data.materials.remove(m)
bpy.ops.wm.save_mainfile()
rep = {"file": path, "ok": "FINISHED" in r, "bytes": os.path.getsize(path), "reimport": info}
print(json.dumps(rep, indent=1))
