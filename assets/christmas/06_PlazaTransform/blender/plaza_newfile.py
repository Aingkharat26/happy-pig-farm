"""Switch the live Blender to a fresh PlazaTransform.blend without losing anything:
1) the current (unsaved) state is written as a dated copy next to its file,
2) the session is saved as PlazaTransform.blend, other scenes' objects are dropped from that new file only."""
import os, json, time
import bpy

ROOT = r"D:/ModelPigHappyPigFarm/PlazaTransform"
src = bpy.data.filepath
rep = {"src": src}
if src and bpy.data.is_dirty:
    stem, ext = os.path.splitext(src)
    bak = "%s_autosave_%s%s" % (stem, time.strftime("%Y%m%d_%H%M%S"), ext)
    bpy.ops.wm.save_as_mainfile(filepath=bak, copy=True)
    rep["unsaved_state_copy"] = bak
dst = os.path.join(ROOT, "PlazaTransform.blend")
bpy.ops.wm.save_as_mainfile(filepath=dst)
scn = bpy.data.scenes.get("PlazaTransform") or bpy.data.scenes.new("PlazaTransform")
bpy.context.window_manager.windows[0].scene = scn
for s in [s for s in bpy.data.scenes if s != scn]:
    bpy.data.scenes.remove(s)
for o in [o for o in bpy.data.objects if not o.users_scene]:
    bpy.data.objects.remove(o)
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
bpy.ops.wm.save_mainfile()
rep.update(dst=dst, scenes=[s.name for s in bpy.data.scenes], objects=len(bpy.data.objects))
print(json.dumps(rep))
