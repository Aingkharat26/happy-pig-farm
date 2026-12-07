import sys, importlib
sys.path.insert(0, r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts")
import bpy
import v2_render as RD
importlib.reload(RD)
out = RD.V2 + r"\renders\checks"
RD.clay_mode('clay')
for ta in (0.0, 0.5, 1.0):
    RD.set_ta(ta)
    RD.render_cam('CAM_Ortho_Side', out + r"\blk_side_%02d.png" % int(ta * 10), res=(1100, 700))
    RD.render_cam('CAM_Ortho_Front', out + r"\blk_front_%02d.png" % int(ta * 10), res=(700, 700))
RD.set_ta(0.0)
print('done')
