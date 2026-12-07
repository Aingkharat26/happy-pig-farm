"""Check renders: pig + tiger side / front / hero 3/4 (EEVEE) and a 0..1 strip. args via TAG/VIEWS globals."""
import sys, importlib, math
sys.path.insert(0, r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts")
import bpy
from mathutils import Vector, Euler
import v2_render as RD
importlib.reload(RD)
out = RD.V2 + r"\renders\checks"
tag = globals().get('TAG', 'r2')
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 24
# hero camera aims at the body centre for each form
hero = bpy.data.objects['CAM_Hero_34']
for ta, nm, target, dist in ((0.0, 'pig', (0, 0.0, 0.30), 2.3), (1.0, 'tiger', (0, 0.0, 0.55), 3.6)):
    RD.set_ta(ta)
    d = Vector((0.62, -0.78, 0.30)).normalized()
    hero.location = Vector(target) + d * dist
    hero.rotation_euler = (Vector(target) - hero.location).to_track_quat('-Z', 'Y').to_euler()
    hero.data.lens = 55
    RD.render_cam('CAM_Hero_34', out + r"\%s_%s_hero.png" % (tag, nm), res=(960, 720))
    cs = bpy.data.objects['CAM_Ortho_Side']
    cs.data.ortho_scale = 1.25 if ta == 0 else 2.3
    cs.location.z = 0.32 if ta == 0 else 0.62
    RD.render_cam('CAM_Ortho_Side', out + r"\%s_%s_side.png" % (tag, nm), res=(960, 640))
    cf = bpy.data.objects['CAM_Ortho_Front']
    cf.data.ortho_scale = 1.0 if ta == 0 else 1.6
    cf.location.z = 0.32 if ta == 0 else 0.62
    cf.location.y = -3.0          # the cyclorama wall sits at y -5.4
    RD.render_cam('CAM_Ortho_Front', out + r"\%s_%s_front.png" % (tag, nm), res=(640, 640))
RD.set_ta(0.0)
print('done')
