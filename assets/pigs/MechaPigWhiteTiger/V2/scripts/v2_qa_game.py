"""QA of the game mesh in the pig (TA 0) and tiger (TA 1) poses with blender-asset-qa; writes V2/qa_game_model.json.
Each pose is checked on an applied copy (armature evaluated), so the result is what the game shows."""
import bpy, sys, json, importlib
sys.path.insert(0, r"C:\Users\DarkRecon\.claude\skills\blender-asset-qa\scripts")
import qa_check
importlib.reload(qa_check)
V2 = r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2"
STEP = 'none'
exec(open(V2 + r"\scripts\v2_game.py", encoding='utf-8').read())
go = bpy.data.objects[NAME]
lc = bpy.context.view_layer.layer_collection.children['16_Optimized_Game_Model']
lc.exclude = False
lc.hide_viewport = False
out = {}
for ta in (0.0, 1.0):
    pose_form(ta)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(go.evaluated_get(dg))
    tmp = bpy.data.objects.new('QA_TMP_GAME', me)
    bpy.context.scene.collection.objects.link(tmp)
    tmp.matrix_world = go.matrix_world.copy()
    try:
        r = qa_check.run(objects=[tmp.name], profile='game')
        zmin = min((tmp.matrix_world @ v.co).z for v in me.vertices)
        out[str(ta)] = dict(errors=r.get('errors', []), warnings=r.get('warnings', []),
                            floating=len(r.get('floating', []) if isinstance(r.get('floating'), list) else []),
                            ground=round(zmin, 4), tris=sum(len(p.vertices) - 2 for p in me.polygons))
    finally:
        bpy.data.objects.remove(tmp, do_unlink=True)
        bpy.data.meshes.remove(me)
rest(False)
lc.hide_viewport = True
json.dump(out, open(V2 + r"\qa_game_model.json", 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(json.dumps(out, ensure_ascii=False)[:1500])
