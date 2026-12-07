import bpy, json
from mathutils import Vector
sc = bpy.context.scene
frame = int(__import__("sys").argv[-1]) if __import__("sys").argv[-1].isdigit() else 1200
sc.frame_set(frame)
bad = []
for c in bpy.data.collections:
    if not c.name.startswith("Factory_LV"):
        continue
    for ob in c.all_objects:
        if ob.type != "MESH" or ob.name.startswith("FX_"):
            continue
        dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); me = ev.to_mesh(); ws = [ob.matrix_world @ v.co for v in me.vertices]; ev.to_mesh_clear()
        mn = [min(w[i] for w in ws) for i in range(3)]
        mx = [max(w[i] for w in ws) for i in range(3)]
        if mn[0] < -4.2 or mx[0] > 4.2 or mn[1] < -3.64 or mx[1] > 3.64 or mx[2] > 7.28 or (mn[2] < -0.02 and "GroundSnow" not in ob.name):
            bad.append((ob.name, [round(x, 2) for x in mn], [round(x, 2) for x in mx], [round(x, 2) for x in ob.location]))
print("@@JSON@@" + json.dumps(bad))
