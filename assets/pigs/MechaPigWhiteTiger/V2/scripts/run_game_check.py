"""Render the game mesh (render parts hidden) in pig, mid-transform and tiger poses for review."""
ONLY = [999]
exec(open(r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts\v2_final.py", encoding='utf-8').read())
go = bpy.data.objects['SM_MechaPigWhiteTiger_Game']
ps = char_objs()
GCOL = bpy.data.collections['16_Optimized_Game_Model']
try:
    for o in ps:
        o.hide_render = True
    GCOL.hide_render = False
    go.hide_render = False
    c = cam()
    for tag, setup in (('pig', lambda: pose_rest(0.0)), ('mid', lambda: pose_rest(0.5)), ('tiger', lambda: pose_rest(1.0)),
                       ('run', lambda: pose_action('TIGER_RUN', 9))):
        setup()
        lo, hi = bbox([go])
        lo.z = 0.0
        place(c, TQ, (0, 0, 1), lo, hi, False, 0.95, 60)
        RD.look('dark', 0.2)
        RD.render_cam(c.name, RD.V2 + r"\renders\checks\game_%s.png" % tag, res=(960, 540))
finally:
    for o in ps:
        o.hide_render = False
    GCOL.hide_render = True
    arm.animation_data.action = None
print('ok')
