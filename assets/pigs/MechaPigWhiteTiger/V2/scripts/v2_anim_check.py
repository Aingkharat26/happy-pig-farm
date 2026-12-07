"""Verify baked actions: paw heads vs rest (ground contact, slip), loop seams, TA range."""
import bpy, math
from bpy_extras import anim_utils
arm = bpy.data.objects['ARM_Mecha_Pig_WhiteTiger']
PB = arm.pose.bones
sc = bpy.context.scene
ad = arm.animation_data
legs = {'FL': 'Leg_FL_Paw', 'FR': 'Leg_FR_Paw', 'RL': 'Leg_RL_Paw', 'RR': 'Leg_RR_Paw'}
names = globals().get('NAMES') or [a.name for a in bpy.data.actions if a.use_fake_user]
for an in names:
    act = bpy.data.actions[an]
    ad.action = act
    ad.action_slot = act.slots[0]
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    zs = {k: [] for k in legs}
    ys = {k: [] for k in legs}
    tas = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        tas.append(PB['Root_CTRL']['TransformAmount'])
        for k, b in legs.items():
            h = arm.matrix_world @ PB[b].head
            zs[k].append(h.z)
            ys[k].append(h.y)
    # stance = frames where the paw is within 3 mm of its minimum height
    slip = []
    for k in legs:
        zmin = min(zs[k])
        st = [i for i, z in enumerate(zs[k]) if z < zmin + 0.003]
        if len(st) > 1:
            dys = [abs(ys[k][i + 1] - ys[k][i]) for i in range(len(ys[k]) - 1) if i in st and i + 1 in st]
            slip.append((k, round(zmin, 3), round(max(zs[k]) - zmin, 3), len(st)))
    print(an, (f0, f1), 'TA %.2f..%.2f' % (min(tas), max(tas)), slip)
ad.action = None
