"""Single larger VFX review frame. Globals: AN, FR, TARGET, DIST, VIEW, OUT."""
import sys, importlib
sys.path.insert(0, r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts")
import bpy
from mathutils import Vector
import v2_render as RD
importlib.reload(RD)
g = globals()
arm = bpy.data.objects['ARM_Mecha_Pig_WhiteTiger']
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 16
cam = bpy.data.objects['CAM_Check']
cam.data.type = 'PERSP'
cam.data.lens = 50
d = Vector(g.get('VIEW', (0.85, -0.6, 0.3))).normalized()
act = bpy.data.actions[g.get('AN', 'TRANSFORM_PIG_TO_TIGER')]
arm.animation_data.action = act
arm.animation_data.action_slot = act.slots[0]
tgt = Vector(g.get('TARGET', (0, 0.0, 0.45)))
cam.location = tgt + d * g.get('DIST', 3.0)
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.frame_set(g.get('FR', 80))
RD.look(g.get('LOOK', 'dark'))
RD.render_cam('CAM_Check', RD.V2 + r"\renders\checks\%s.png" % g.get('OUT', 'vfx_one'), res=(960, 720))
arm.animation_data.action = None
print('ok')
