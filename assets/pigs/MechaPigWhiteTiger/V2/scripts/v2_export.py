"""Export the game model: armature (deform bones only) + SM_MechaPigWhiteTiger_Game, every action baked (FBX).
Drivers and Geometry Nodes do not export: the transformation is baked into bone keys per action."""
import bpy, os
V2 = r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2"
OUT = V2 + r"\export"
os.makedirs(OUT, exist_ok=True)
arm = bpy.data.objects['ARM_Mecha_Pig_WhiteTiger']
go = bpy.data.objects['SM_MechaPigWhiteTiger_Game']
sc = bpy.context.scene
lc = bpy.context.view_layer.layer_collection.children['16_Optimized_Game_Model']
lc.exclude = False
lc.hide_viewport = False
for o in bpy.context.selected_objects:
    o.select_set(False)
arm.hide_set(False)
go.hide_set(False)
arm.select_set(True)
go.select_set(True)
bpy.context.view_layer.objects.active = arm
arm.animation_data.action = None
arm.data.pose_position = 'POSE'
f0, f1 = sc.frame_start, sc.frame_end
path = OUT + r"\MechaPigWhiteTiger_Game.fbx"
for w in bpy.context.window_manager.windows:
    a = [a for a in w.screen.areas if a.type == 'VIEW_3D']
    if a:
        ov = dict(window=w, area=a[0], region=[r for r in a[0].regions if r.type == 'WINDOW'][0])
        break
with bpy.context.temp_override(**ov, active_object=arm, selected_objects=[arm, go]):
    r = bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'ARMATURE', 'MESH'},
                                 use_armature_deform_only=True, add_leaf_bones=False, bake_anim=True,
                                 bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
                                 bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
                                 mesh_smooth_type='FACE', use_tspace=True, apply_unit_scale=True,
                                 path_mode='COPY', embed_textures=False)
sc.frame_start, sc.frame_end = f0, f1
arm.animation_data.action = None
lc.hide_viewport = True            # the game mesh overlaps the render parts: keep it hidden in the viewport
print('fbx', r, os.path.getsize(path))
