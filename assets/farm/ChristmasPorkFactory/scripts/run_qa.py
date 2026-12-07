import bpy, sys, json, os
sys.path.insert(0, os.path.expanduser(r"~/.claude/skills/blender-asset-qa/scripts"))
import qa_check
sc = bpy.context.scene
sc.frame_set(1200)
out = {}
for lv in range(1, 6):
    c = bpy.data.collections[f"Factory_LV0{lv}"]
    names = [o.name for o in c.all_objects if o.type == "MESH" and not o.name.startswith("FX_")]
    r = qa_check.run(objects=names, profile="render", uv=False)
    out[lv] = {"n": len(names), "errors": r.get("errors", [])[:25], "warnings": r.get("warnings", [])[:15],
               "summary": {k: v for k, v in r.items() if k not in ("errors", "warnings", "objects", "per_object")}}
print("@@JSON@@" + json.dumps(out, default=str))
