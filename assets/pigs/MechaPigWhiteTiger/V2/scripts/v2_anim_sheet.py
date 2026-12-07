"""Quick EEVEE frames of baked actions for review. Globals: SHEETS = [(action, [frames], cam_target, dist)]."""
import sys, importlib
sys.path.insert(0, r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts")
import bpy
from mathutils import Vector
import v2_render as RD
importlib.reload(RD)
out = RD.V2 + r"\renders\checks"
arm = bpy.data.objects['ARM_Mecha_Pig_WhiteTiger']
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 8
cam = bpy.data.objects['CAM_Check']
cam.data.type = 'PERSP'
cam.data.lens = 50
d = Vector(globals().get('VIEW', (1.0, -0.35, 0.18))).normalized()
for an, frames, target, dist in globals().get('SHEETS', []):
    act = bpy.data.actions[an]
    arm.animation_data.action = act
    arm.animation_data.action_slot = act.slots[0]
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    for f in frames:
        sc.frame_set(f)
        RD.render_cam('CAM_Check', out + r"\anim_%s_%03d.png" % (an, f), res=(480, 360))
arm.animation_data.action = None
print('ok')
