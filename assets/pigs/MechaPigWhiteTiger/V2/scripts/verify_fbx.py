"""Headless check of the exported FBX: blender -b --factory-startup -P verify_fbx.py"""
import bpy, json
p = r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\export\MechaPigWhiteTiger_Game.fbx"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=p)
arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
mes = [o for o in bpy.data.objects if o.type == 'MESH']
tris = sum(sum(len(f.vertices) - 2 for f in o.data.polygons) for o in mes)
acts = sorted((a.name, round(a.frame_range[1] - a.frame_range[0] + 1)) for a in bpy.data.actions)
mats = sorted({s.material.name for o in mes for s in o.material_slots if s.material})
imgs = sorted(i.name for i in bpy.data.images)
print('@@' + json.dumps(dict(armatures=len(arms), bones=len(arms[0].data.bones) if arms else 0, meshes=len(mes), tris=tris,
                             vgroups=len(mes[0].vertex_groups) if mes else 0, uv=len(mes[0].data.uv_layers) if mes else 0,
                             actions=acts, materials=mats, images=imgs)))
