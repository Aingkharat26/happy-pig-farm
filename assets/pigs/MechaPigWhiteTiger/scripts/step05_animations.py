"""Step 5: Author all 10 required Blender 5.3 Slotted Animation Actions (30 FPS)
with Fake Users, auto-clamped Bezier F-curves, exact seamless loops, in-place locomotion,
and Scene Timeline Markers for every major transformation phase.

Actions created:
  1. Pig_Idle                 (3.0s, frames 1..91,  loop)
  2. Pig_Walk                 (1.2s, frames 1..37,  loop)
  3. Pig_Run                  (0.8s, frames 1..25,  loop)
  4. Transform_Pig_To_Tiger   (5.0s, frames 1..151, one-shot)
  5. Tiger_Idle               (3.0s, frames 1..91,  loop)
  6. Tiger_Walk               (1.4s, frames 1..43,  loop)
  7. Tiger_Run                (0.8s, frames 1..25,  loop)
  8. Tiger_Roar               (2.0s, frames 1..61,  one-shot)
  9. Transform_Tiger_To_Pig   (5.0s, frames 1..151, one-shot)
 10. Full_Transformation_Loop (16.0s, frames 1..481, seamless loop)
"""
import math
import bpy
from bpy_extras import anim_utils

FPS = 30
RAD = math.radians

# Control bones animated across Actions (never touching driver-controlled MECH_* bones!)
ANIM_BONES = [
    "Root_CTRL", "Body_CTRL",
    "Spine_01", "Spine_02", "Spine_03", "Spine_04", "Spine_05",
    "Head_CTRL", "Jaw_CTRL", "Ear_Left", "Ear_Right", "Eye_Glow_L", "Eye_Glow_R",
    "Shoulder_FL", "Shoulder_FR", "Hip_BL", "Hip_BR",
    "IK_Foot_FL", "IK_Foot_FR", "IK_Foot_BL", "IK_Foot_BR",
    "Paw_FL", "Paw_FR", "Paw_BL", "Paw_BR",
    "Claw_CTRL_FL", "Claw_CTRL_FR", "Claw_CTRL_BL", "Claw_CTRL_BR",
    "Tail_01", "Tail_02", "Tail_03", "Tail_04", "Tail_05",
    "Tail_06", "Tail_07", "Tail_08", "Tail_09", "Tail_10",
]


def _new_action(arm_obj, name: str):
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name=name)
    act.use_fake_user = True
    if not arm_obj.animation_data:
        arm_obj.animation_data_create()
    arm_obj.animation_data.action = act
    # Blender 5.3 Slotted Action API
    slot = act.slots[0] if len(act.slots) > 0 else act.slots.new(id_type="OBJECT", name=arm_obj.name)
    arm_obj.animation_data.action_slot = slot
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)
    return act, slot, cb


def _key_fc(cb, data_path: str, index: int, frame: float, value: float, group: str = ""):
    fc = cb.fcurves.find(data_path, index=index)
    if fc is None:
        fc = cb.fcurves.new(data_path, index=index, group_name=group)
    kp = fc.keyframe_points.insert(frame, value, options={"FAST"})
    kp.interpolation = "BEZIER"
    kp.handle_left_type = "AUTO_CLAMPED"
    kp.handle_right_type = "AUTO_CLAMPED"


def _key_prop(cb, prop_name: str, frame: float, value: float):
    dp = f'pose.bones["Root_CTRL"]["{prop_name}"]'
    fc = cb.fcurves.find(dp)
    if fc is None:
        fc = cb.fcurves.new(dp, group_name="Transform")
    kp = fc.keyframe_points.insert(frame, value, options={"FAST"})
    kp.interpolation = "BEZIER"
    kp.handle_left_type = "AUTO_CLAMPED"
    kp.handle_right_type = "AUTO_CLAMPED"


def _key_bone(cb, bname: str, frame: float, loc=None, rot=None, scl=None):
    if loc is not None:
        for i in range(3):
            _key_fc(cb, f'pose.bones["{bname}"].location', i, frame, loc[i], group=bname)
    if rot is not None:
        for i in range(3):
            _key_fc(cb, f'pose.bones["{bname}"].rotation_euler', i, frame, rot[i], group=bname)
    if scl is not None:
        for i in range(3):
            _key_fc(cb, f'pose.bones["{bname}"].scale', i, frame, scl[i], group=bname)


def _finalize_fcurves(cb):
    for fc in cb.fcurves:
        fc.update()


def _reset_bones(cb, frame: float, bones=None):
    for b in (bones or ANIM_BONES):
        _key_bone(cb, b, frame, loc=(0, 0, 0), rot=(0, 0, 0), scl=(1, 1, 1))


# ---------------------------------------------------------------------------
# PROCEDURAL POSE EVALUATORS (reusable both standalone and inside Full_Transformation_Loop!)
# ---------------------------------------------------------------------------
def sample_pig_idle(cb, f_start: int, n_frames: int, step: int = 3):
    """3.0s (90 frames -> f_start .. f_start+90) seamless Pig Idle loop."""
    for k in range(0, n_frames + 1, step):
        f = f_start + k
        u = k / n_frames  # 0.0 -> 1.0 exact periodic
        ang = u * math.tau
        _key_prop(cb, "TransformAmount", f, 0.0)
        _key_prop(cb, "RunTrailAlpha", f, 0.0)
        _key_prop(cb, "EnergyPulse", f, 0.06 + 0.08 * (0.5 - 0.5 * math.cos(ang * 2)))

        # Subtle mechanical breathing & hydraulic pulse
        bob = math.sin(ang) * 0.014
        _key_bone(cb, "Body_CTRL", f, loc=(0.0, 0.0, bob), rot=(math.sin(ang) * RAD(1.5), 0.0, math.sin(ang) * RAD(1.0)))
        _key_bone(cb, "Spine_02", f, rot=(math.sin(ang - 0.4) * RAD(1.5), 0, 0))
        _key_bone(cb, "Spine_04", f, rot=(-math.sin(ang - 0.4) * RAD(1.5), 0, 0))

        # Cute gentle head & ear motion
        _key_bone(cb, "Head_CTRL", f, rot=(math.sin(ang - 0.5) * RAD(3.0), math.sin(ang) * RAD(4.0), 0.0))
        ear_t = math.sin(ang * 2) * RAD(6.0) + math.sin(ang * 3) * RAD(2.5)
        _key_bone(cb, "Ear_Left", f, rot=(ear_t, 0.0, ear_t * 0.4))
        _key_bone(cb, "Ear_Right", f, rot=(ear_t * 0.9, 0.0, -ear_t * 0.4))
        _key_bone(cb, "Jaw_CTRL", f, rot=(0.0, 0.0, 0.0))

        # Crisp robotic eye blink around u = 0.40 and u = 0.82
        blink = 1.0
        for bc in (0.40, 0.82):
            d = abs(u - bc)
            if d < 0.035:
                blink = min(blink, 0.12 + 0.88 * (d / 0.035))
        _key_bone(cb, "Eye_Glow_L", f, scl=(1.0, 1.0, blink))
        _key_bone(cb, "Eye_Glow_R", f, scl=(1.0, 1.0, blink))

        # Small rotating curly tail wag
        for ti in range(1, 11):
            tw = math.sin(ang * 2 - ti * 0.25) * RAD(5.0 if ti <= 6 else 2.0)
            _key_bone(cb, f"Tail_{ti:02d}", f, rot=(tw * 0.4, 0.0, tw))

        # Feet solidly planted at Z = 0
        for tag in ("FL", "FR", "BL", "BR"):
            _key_bone(cb, f"IK_Foot_{tag}", f, loc=(0, 0, 0), rot=(0, 0, 0))
            _key_bone(cb, f"Paw_{tag}", f, rot=(0, 0, 0))
            _key_bone(cb, f"Claw_CTRL_{tag}", f, rot=(0, 0, 0))


def sample_quad_walk(cb, f_start: int, n_frames: int, is_tiger: bool):
    """Natural 4-beat quadrupedal in-place walk loop (exact frame[0] == frame[end])."""
    t_val = 1.0 if is_tiger else 0.0
    stride = 0.26 if is_tiger else 0.14
    lift = 0.105 if is_tiger else 0.065
    bob_amp = 0.032 if is_tiger else 0.018
    sway_amp = 0.025 if is_tiger else 0.016
    # Standard quadrupedal lateral sequence phase offsets
    phases = {"FL": 0.0, "BR": 0.25, "FR": 0.50, "BL": 0.75}
    step = 2

    for k in range(0, n_frames + 1, step):
        f = f_start + k
        u = k / n_frames
        ang = u * math.tau
        _key_prop(cb, "TransformAmount", f, t_val)
        _key_prop(cb, "RunTrailAlpha", f, 0.0)
        _key_prop(cb, "EnergyPulse", f, 0.08 if is_tiger else 0.05)

        # Body double-bounce + subtle weight-shift sway
        bz = math.sin(ang * 2) * bob_amp
        bx = math.sin(ang) * sway_amp
        bpitch = math.cos(ang * 2) * RAD(3.0 if is_tiger else 2.0)
        broll = math.sin(ang) * RAD(3.5 if is_tiger else 2.2)
        _key_bone(cb, "Body_CTRL", f, loc=(bx, 0.0, bz), rot=(bpitch, broll, math.sin(ang) * RAD(2.5)))

        # Articulated spine counter-flex & prowling feline shoulder roll
        s_flex = RAD(5.0 if is_tiger else 2.0)
        _key_bone(cb, "Spine_01", f, rot=(math.sin(ang * 2) * RAD(2.5), 0, math.sin(ang) * s_flex))
        _key_bone(cb, "Spine_02", f, rot=(math.cos(ang * 2) * RAD(2.0), 0, math.sin(ang + 0.5) * s_flex * 0.7))
        _key_bone(cb, "Spine_04", f, rot=(-math.cos(ang * 2) * RAD(2.0), 0, -math.sin(ang) * s_flex * 0.7))
        _key_bone(cb, "Spine_05", f, rot=(-math.sin(ang * 2) * RAD(2.5), 0, -math.sin(ang + 0.4) * s_flex))
        _key_bone(cb, "Shoulder_FL", f, rot=(math.sin(ang) * RAD(6.0 if is_tiger else 3.0), 0, 0))
        _key_bone(cb, "Shoulder_FR", f, rot=(-math.sin(ang) * RAD(6.0 if is_tiger else 3.0), 0, 0))

        # Stabilized head counter-bob + subtle ear/jaw bounce
        _key_bone(cb, "Head_CTRL", f, rot=(-bpitch * 0.8 + math.sin(ang * 2) * RAD(2.0), -math.sin(ang) * RAD(3.0), 0.0))
        _key_bone(cb, "Ear_Left", f, rot=(math.sin(ang * 2) * RAD(4.0), 0, 0))
        _key_bone(cb, "Ear_Right", f, rot=(math.sin(ang * 2 + 0.2) * RAD(4.0), 0, 0))
        _key_bone(cb, "Jaw_CTRL", f, rot=(0.0, 0.0, 0.0))
        _key_bone(cb, "Eye_Glow_L", f, scl=(1, 1, 1))
        _key_bone(cb, "Eye_Glow_R", f, scl=(1, 1, 1))

        # Tail balancing S-wave
        for ti in range(1, 11):
            amp = RAD(7.5 if is_tiger else 3.5) * (0.6 + 0.06 * ti)
            tw = math.sin(ang - ti * 0.42) * amp
            _key_bone(cb, f"Tail_{ti:02d}", f, rot=(math.cos(ang * 2 - ti * 0.35) * RAD(2.5), 0.0, tw))

        # IK Feet (NOTE: IK_Foot bone points along -Y, so local +Y = forward (-world Y), local +Z = up (+world Z)!)
        for tag, ph in phases.items():
            pu = (u + ph) % 1.0
            if pu < 0.65:
                # Ground stance phase: linear push-back from +stride/2 -> -stride/2 with Z = 0.0!
                su = pu / 0.65
                fwd = (0.5 - su) * stride
                up = 0.0
                paw_p = 0.0
            else:
                # Swing recovery phase: smooth forward arc with crisp toe clearance!
                su = (pu - 0.65) / 0.35
                fwd = (-0.5 + su) * stride
                up = math.sin(su * math.pi) * lift
                paw_p = math.sin(su * math.pi) * RAD(18.0 if is_tiger else 12.0)
            _key_bone(cb, f"IK_Foot_{tag}", f, loc=(0.0, fwd, up), rot=(0.0, 0.0, 0.0))
            _key_bone(cb, f"Paw_{tag}", f, rot=(paw_p, 0.0, 0.0))
            _key_bone(cb, f"Claw_CTRL_{tag}", f, rot=(paw_p * 0.4, 0.0, 0.0))


def sample_quad_run(cb, f_start: int, n_frames: int, is_tiger: bool):
    """0.8s (24 frames -> f_start .. f_start+24) dynamic in-place quadrupedal gallop/run loop."""
    t_val = 1.0 if is_tiger else 0.0
    stride = 0.40 if is_tiger else 0.22
    lift = 0.165 if is_tiger else 0.105
    bob_amp = 0.068 if is_tiger else 0.036
    # Rotary gallop phases: front pair leads together (slight offset), rear pair drives together
    phases = {"FL": 0.00, "FR": 0.12, "BL": 0.50, "BR": 0.62}
    step = 2

    for k in range(0, n_frames + 1, step):
        f = f_start + k
        u = k / n_frames
        ang = u * math.tau
        _key_prop(cb, "TransformAmount", f, t_val)
        _key_prop(cb, "RunTrailAlpha", f, 0.92 if is_tiger else 0.35)
        _key_prop(cb, "EnergyPulse", f, (0.28 + 0.18 * math.sin(ang) ** 2) if is_tiger else 0.14)

        # Powerful bounding vertical surge + gallop pitch rock
        bz = math.sin(ang) * bob_amp + (0.035 if is_tiger else 0.015)
        bpitch = math.cos(ang) * RAD(11.0 if is_tiger else 6.5)
        _key_bone(cb, "Body_CTRL", f, loc=(0.0, math.sin(ang) * (0.04 if is_tiger else 0.02), bz), rot=(bpitch, 0.0, 0.0))

        # Dynamic feline spine compression & extension!
        sp_flex = math.cos(ang) * RAD(10.0 if is_tiger else 4.5)
        _key_bone(cb, "Spine_01", f, rot=(sp_flex, 0, 0))
        _key_bone(cb, "Spine_02", f, rot=(sp_flex * 0.8, 0, 0))
        _key_bone(cb, "Spine_04", f, rot=(-sp_flex * 0.8, 0, 0))
        _key_bone(cb, "Spine_05", f, rot=(-sp_flex, 0, 0))

        # Focused prowling head stabilized forward, ears swept back, slight open-jaw panting in Tiger
        _key_bone(cb, "Head_CTRL", f, rot=(-bpitch * 0.72, 0.0, 0.0))
        _key_bone(cb, "Jaw_CTRL", f, rot=(RAD(8.0) if is_tiger else 0.0, 0.0, 0.0))
        _key_bone(cb, "Ear_Left", f, rot=(RAD(-10.0) + math.sin(ang) * RAD(6.0), 0, 0))
        _key_bone(cb, "Ear_Right", f, rot=(RAD(-10.0) + math.sin(ang) * RAD(6.0), 0, 0))
        _key_bone(cb, "Eye_Glow_L", f, scl=(1, 1, 1))
        _key_bone(cb, "Eye_Glow_R", f, scl=(1, 1, 1))

        # Whipping balancing tail
        for ti in range(1, 11):
            t_p = math.sin(ang - ti * 0.35) * RAD(9.0 if is_tiger else 5.0)
            _key_bone(cb, f"Tail_{ti:02d}", f, rot=(t_p, 0.0, math.cos(ang - ti * 0.3) * RAD(3.0)))

        for tag, ph in phases.items():
            pu = (u + ph) % 1.0
            if pu < 0.46:
                su = pu / 0.46
                fwd = (0.5 - su) * stride
                up = 0.0
                paw_p = RAD(-8.0) * math.sin(su * math.pi)
                claw_p = RAD(14.0 if is_tiger else 0.0)
            else:
                su = (pu - 0.46) / 0.54
                fwd = (-0.5 + su) * stride
                up = math.sin(su * math.pi) * lift
                paw_p = math.sin(su * math.pi) * RAD(26.0 if is_tiger else 16.0)
                claw_p = RAD(-8.0 if is_tiger else 0.0)
            _key_bone(cb, f"IK_Foot_{tag}", f, loc=(0.0, fwd, up), rot=(0.0, 0.0, 0.0))
            _key_bone(cb, f"Paw_{tag}", f, rot=(paw_p, 0.0, 0.0))
            _key_bone(cb, f"Claw_CTRL_{tag}", f, rot=(claw_p, 0.0, 0.0))


def sample_tiger_idle(cb, f_start: int, n_frames: int, step: int = 3):
    """3.0s (90 frames -> f_start .. f_start+90) seamless Tiger Idle loop."""
    for k in range(0, n_frames + 1, step):
        f = f_start + k
        u = k / n_frames
        ang = u * math.tau
        _key_prop(cb, "TransformAmount", f, 1.0)
        _key_prop(cb, "RunTrailAlpha", f, 0.0)
        _key_prop(cb, "EnergyPulse", f, 0.06 + 0.12 * (0.5 - 0.5 * math.cos(ang * 2)))

        # Deep athletic feline breathing
        bob = math.sin(ang) * 0.018
        _key_bone(cb, "Body_CTRL", f, loc=(0, 0, bob), rot=(math.sin(ang) * RAD(1.8), 0, 0))
        _key_bone(cb, "Spine_01", f, rot=(math.sin(ang - 0.3) * RAD(2.0), 0, 0))
        _key_bone(cb, "Spine_02", f, rot=(math.sin(ang - 0.5) * RAD(1.5), 0, 0))
        _key_bone(cb, "Spine_05", f, rot=(-math.sin(ang - 0.3) * RAD(1.5), 0, 0))

        # Predatory subtle head scan & small jaw/ear movements
        _key_bone(cb, "Head_CTRL", f, rot=(math.sin(ang) * RAD(2.5), math.sin(ang) * RAD(6.0), 0.0))
        _key_bone(cb, "Jaw_CTRL", f, rot=(RAD(3.0) * (0.5 + 0.5 * math.sin(ang)), 0, 0))
        _key_bone(cb, "Ear_Left", f, rot=(math.sin(ang * 2) * RAD(4.5), 0, 0))
        _key_bone(cb, "Ear_Right", f, rot=(math.cos(ang * 2) * RAD(4.5), 0, 0))

        blink = 1.0
        if abs(u - 0.55) < 0.032:
            blink = 0.12 + 0.88 * (abs(u - 0.55) / 0.032)
        _key_bone(cb, "Eye_Glow_L", f, scl=(1, 1, blink))
        _key_bone(cb, "Eye_Glow_R", f, scl=(1, 1, blink))

        # Sinuous prowling tiger tail wave
        for ti in range(1, 11):
            amp = RAD(5.5) * (0.4 + 0.09 * ti)
            _key_bone(cb, f"Tail_{ti:02d}", f, rot=(math.sin(ang - ti * 0.4) * amp * 0.45, 0.0, math.cos(ang - ti * 0.45) * amp))

        for tag in ("FL", "FR", "BL", "BR"):
            _key_bone(cb, f"IK_Foot_{tag}", f, loc=(0, 0, 0), rot=(0, 0, 0))
            _key_bone(cb, f"Paw_{tag}", f, rot=(0, 0, 0))
            _key_bone(cb, f"Claw_CTRL_{tag}", f, rot=(0, 0, 0))


def sample_tiger_roar(cb, f_start: int):
    """2.0s (60 frames -> f_start .. f_start+60) powerful mechanical Tiger Roar + blue energy pulse."""
    # (rel_frame, body_z, body_pitch, head_pitch, jaw_deg, ear_pin, claw_deg, pulse, tail_whip)
    beats = [
        (0,   0.00,  0.0,   0.0,   0.0,   0.0,   0.0, 0.06,  0.0),
        (10, -0.075, 8.0,  -8.0,   4.0, -14.0,  16.0, 0.35, -8.0),  # Crouch & coil shoulders
        (18, -0.045, 3.0,  16.0,  36.0, -24.0,  22.0, 0.95, 14.0),  # Head rises, jaw snaps open!
        (28, -0.030, 1.0,  22.0,  42.0, -26.0,  24.0, 1.00, 18.0),  # Peak mechanical roar + shockwave!
        (38, -0.038, 2.0,  18.0,  34.0, -20.0,  18.0, 0.72, 10.0),  # Roar sustain vibrato
        (48, -0.015, 1.0,   6.0,  10.0,  -6.0,   6.0, 0.25, -4.0),  # Recover
        (60,  0.00,  0.0,   0.0,   0.0,   0.0,   0.0, 0.06,  0.0),  # Back to Tiger Idle cleanly
    ]
    for rf, bz, bp, hp, jw, ep, cl, pu, tw in beats:
        f = f_start + rf
        _key_prop(cb, "TransformAmount", f, 1.0)
        _key_prop(cb, "RunTrailAlpha", f, 0.0)
        _key_prop(cb, "EnergyPulse", f, pu)
        _key_bone(cb, "Body_CTRL", f, loc=(0, 0, bz), rot=(RAD(bp), 0, 0))
        _key_bone(cb, "Spine_01", f, rot=(RAD(-bp * 0.5), 0, 0))
        _key_bone(cb, "Head_CTRL", f, rot=(RAD(hp), 0, 0))
        _key_bone(cb, "Jaw_CTRL", f, rot=(RAD(jw), 0, 0))
        _key_bone(cb, "Ear_Left", f, rot=(RAD(ep), 0, 0))
        _key_bone(cb, "Ear_Right", f, rot=(RAD(ep), 0, 0))
        _key_bone(cb, "Eye_Glow_L", f, scl=(1, 1, 1))
        _key_bone(cb, "Eye_Glow_R", f, scl=(1, 1, 1))
        for tag in ("FL", "FR", "BL", "BR"):
            _key_bone(cb, f"IK_Foot_{tag}", f, loc=(0, 0, 0), rot=(0, 0, 0))
            _key_bone(cb, f"Paw_{tag}", f, rot=(0, 0, 0))
            _key_bone(cb, f"Claw_CTRL_{tag}", f, rot=(RAD(cl), 0, 0))
        for ti in range(1, 11):
            _key_bone(cb, f"Tail_{ti:02d}", f, rot=(RAD(tw * 0.25), 0, RAD(tw * (0.4 + 0.06 * ti))))


def sample_transform_pig_to_tiger(cb, f_start: int):
    """5.0s (150 frames -> f_start .. f_start+150) exact phased Pig -> White Tiger transformation!
    0.0-0.5s (0..15):   Stop, crouch dip, blue energy glows in armor seams
    0.5-1.2s (15..36):  Head opens, snout splits/retracts, ears rotate, tiger face assembles
    1.2-2.2s (36..66):  Spine extends, torso expands, armor lifts/rotates exposing core/gears/pistons
    2.2-3.2s (66..96):  4 legs extend, hooves unfold into paws, claws slide & lock
    3.2-4.0s (96..120): Spiral tail uncoils & extends, stripes lock into final positions
    4.0-4.6s (120..138): Armor snaps tight, pistons lock, eyes blaze bright
    4.6-5.0s (138..150): Tiger drops into powerful stance, short mechanical roar + shockwave pulse!
    """
    # (rel_frame, t_amt, pulse, body_z, body_pitch, head_pitch, jaw_deg, foot_lift, tail_whip)
    beats = [
        (0,   0.00, 0.05,  0.000,  0.0,   0.0,   0.0, 0.00,  0.0),
        (15,  0.10, 0.42, -0.045,  5.0,  -6.0,   0.0, 0.00,  0.0),  # 0.5s: Charge dip
        (36,  0.28, 0.55, -0.020,  2.0,  10.0,  12.0, 0.00,  0.0),  # 1.2s: Head assembly open
        (52,  0.42, 0.72,  0.035, -3.0,   6.0,   6.0, 0.04,  4.0),  # 1.7s: Mid armor lift peak
        (66,  0.52, 0.78,  0.045, -4.0,   4.0,   4.0, 0.06,  6.0),  # 2.2s: Spine/torso expanded
        (82,  0.62, 0.68,  0.025,  1.0,   0.0,   2.0, 0.07, -4.0),  # 2.7s: Legs step out & paws unfold
        (96,  0.72, 0.62,  0.000,  3.0,  -2.0,   2.0, 0.00, -6.0),  # 3.2s: Claws locked on ground
        (120, 0.86, 0.58,  0.010,  1.0,   2.0,   4.0, 0.00, 14.0),  # 4.0s: Tail whip uncoil & stripes lock
        (132, 0.96, 0.75, -0.025,  4.0,  -4.0,   6.0, 0.00,  8.0),  # 4.4s: Final armor snap lock
        (138, 1.00, 0.92, -0.055,  6.0,   6.0,  18.0, 0.00, -4.0),  # 4.6s: Crouch & shockwave!
        (144, 1.00, 1.00, -0.040,  2.0,  18.0,  38.0, 0.00, 10.0),  # 4.8s: Mechanical Roar peak!
        (150, 1.00, 0.12,  0.000,  0.0,   0.0,   0.0, 0.00,  0.0),  # 5.0s: Settle in Tiger stance
    ]
    for rf, t_amt, pu, bz, bp, hp, jw, fl, tw in beats:
        f = f_start + rf
        _key_prop(cb, "TransformAmount", f, t_amt)
        _key_prop(cb, "RunTrailAlpha", f, 0.0)
        _key_prop(cb, "EnergyPulse", f, pu)
        _key_bone(cb, "Body_CTRL", f, loc=(0, 0, bz), rot=(RAD(bp), 0, 0))
        _key_bone(cb, "Spine_01", f, rot=(RAD(-bp * 0.4), 0, 0))
        _key_bone(cb, "Spine_05", f, rot=(RAD(bp * 0.3), 0, 0))
        _key_bone(cb, "Head_CTRL", f, rot=(RAD(hp), 0, 0))
        _key_bone(cb, "Jaw_CTRL", f, rot=(RAD(jw), 0, 0))
        _key_bone(cb, "Ear_Left", f, rot=(RAD(-12.0 if rf >= 138 else 0.0), 0, 0))
        _key_bone(cb, "Ear_Right", f, rot=(RAD(-12.0 if rf >= 138 else 0.0), 0, 0))
        _key_bone(cb, "Eye_Glow_L", f, scl=(1, 1, 1))
        _key_bone(cb, "Eye_Glow_R", f, scl=(1, 1, 1))

        # Alternating mechanical step-out during leg extension phase (frames 52..96)
        for tag in ("FL", "FR", "BL", "BR"):
            lift_val = fl if ((tag in ("FL", "BR") and rf == 66) or (tag in ("FR", "BL") and rf == 82)) else 0.0
            _key_bone(cb, f"IK_Foot_{tag}", f, loc=(0, 0, lift_val), rot=(0, 0, 0))
            _key_bone(cb, f"Paw_{tag}", f, rot=(RAD(12.0) if lift_val > 0 else 0.0, 0, 0))
            _key_bone(cb, f"Claw_CTRL_{tag}", f, rot=(RAD(16.0 if rf >= 138 else 0.0), 0, 0))
        for ti in range(1, 11):
            _key_bone(cb, f"Tail_{ti:02d}", f, rot=(RAD(tw * 0.2), 0, RAD(tw * (0.3 + 0.06 * ti))))


def sample_transform_tiger_to_pig(cb, f_start: int):
    """5.0s (150 frames -> f_start .. f_start+150) complete reverse Tiger -> Pig mechanical transformation!
    Ends on exact Pig Form (TransformAmount = 0.0, all bones zeroed to match Pig_Idle frame 1!).
    """
    beats = [
        (0,   1.00, 0.08,  0.000,  0.0,   0.0,  0.0, 0.00,  0.0),
        (16,  0.90, 0.45, -0.035,  4.0,  -4.0,  0.0, 0.00, -6.0),  # Claws retract, energy charges
        (36,  0.74, 0.62,  0.015,  2.0,  -2.0,  0.0, 0.00, -10.0), # Tail retracts & curls, paws fold into hooves
        (60,  0.56, 0.72,  0.035, -2.0,   2.0,  2.0, 0.06, -4.0),  # Legs shorten & step inward
        (84,  0.42, 0.75,  0.030, -3.0,   4.0,  4.0, 0.05,  2.0),  # Spine compresses, armor lifts & folds inward
        (108, 0.24, 0.58, -0.015,  2.0,   8.0,  4.0, 0.00,  4.0),  # Tiger face retracts, pig snout reconstructs
        (132, 0.06, 0.35, -0.030,  3.0,  -3.0,  0.0, 0.00,  2.0),  # Ears return, panels snap into compact pig
        (144, 0.00, 0.18, -0.015,  1.0,  -1.0,  0.0, 0.00,  0.0),  # Lock shock settle
        (150, 0.00, 0.06,  0.000,  0.0,   0.0,  0.0, 0.00,  0.0),  # Exact Pig Form rest!
    ]
    for rf, t_amt, pu, bz, bp, hp, jw, fl, tw in beats:
        f = f_start + rf
        _key_prop(cb, "TransformAmount", f, t_amt)
        _key_prop(cb, "RunTrailAlpha", f, 0.0)
        _key_prop(cb, "EnergyPulse", f, pu)
        _key_bone(cb, "Body_CTRL", f, loc=(0, 0, bz), rot=(RAD(bp), 0, 0))
        _key_bone(cb, "Spine_01", f, rot=(RAD(-bp * 0.3), 0, 0))
        _key_bone(cb, "Spine_05", f, rot=(RAD(bp * 0.2), 0, 0))
        _key_bone(cb, "Head_CTRL", f, rot=(RAD(hp), 0, 0))
        _key_bone(cb, "Jaw_CTRL", f, rot=(RAD(jw), 0, 0))
        _key_bone(cb, "Ear_Left", f, rot=(0, 0, 0))
        _key_bone(cb, "Ear_Right", f, rot=(0, 0, 0))
        _key_bone(cb, "Eye_Glow_L", f, scl=(1, 1, 1))
        _key_bone(cb, "Eye_Glow_R", f, scl=(1, 1, 1))
        for tag in ("FL", "FR", "BL", "BR"):
            lift_val = fl if ((tag in ("FL", "BR") and rf == 60) or (tag in ("FR", "BL") and rf == 84)) else 0.0
            _key_bone(cb, f"IK_Foot_{tag}", f, loc=(0, 0, lift_val), rot=(0, 0, 0))
            _key_bone(cb, f"Paw_{tag}", f, rot=(RAD(10.0) if lift_val > 0 else 0.0, 0, 0))
            _key_bone(cb, f"Claw_CTRL_{tag}", f, rot=(0, 0, 0))
        for ti in range(1, 11):
            _key_bone(cb, f"Tail_{ti:02d}", f, rot=(RAD(tw * 0.2), 0, RAD(tw * 0.35)))


def build_all_actions():
    arm_obj = bpy.data.objects["ARM_MechaPigTiger"]
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.render.fps_base = 1.0

    # 1. Pig_Idle (3.0s, frames 1..91, loop)
    a1, _, cb1 = _new_action(arm_obj, "Pig_Idle")
    sample_pig_idle(cb1, 1, 90, step=3)
    _finalize_fcurves(cb1)

    # 2. Pig_Walk (1.2s, frames 1..37, loop)
    a2, _, cb2 = _new_action(arm_obj, "Pig_Walk")
    sample_quad_walk(cb2, 1, 36, is_tiger=False)
    _finalize_fcurves(cb2)

    # 3. Pig_Run (0.8s, frames 1..25, loop)
    a3, _, cb3 = _new_action(arm_obj, "Pig_Run")
    sample_quad_run(cb3, 1, 24, is_tiger=False)
    _finalize_fcurves(cb3)

    # 4. Transform_Pig_To_Tiger (5.0s, frames 1..151)
    a4, _, cb4 = _new_action(arm_obj, "Transform_Pig_To_Tiger")
    sample_transform_pig_to_tiger(cb4, 1)
    _finalize_fcurves(cb4)

    # 5. Tiger_Idle (3.0s, frames 1..91, loop)
    a5, _, cb5 = _new_action(arm_obj, "Tiger_Idle")
    sample_tiger_idle(cb5, 1, 90, step=3)
    _finalize_fcurves(cb5)

    # 6. Tiger_Walk (1.4s, frames 1..43, loop)
    a6, _, cb6 = _new_action(arm_obj, "Tiger_Walk")
    sample_quad_walk(cb6, 1, 42, is_tiger=True)
    _finalize_fcurves(cb6)

    # 7. Tiger_Run (0.8s, frames 1..25, loop)
    a7, _, cb7 = _new_action(arm_obj, "Tiger_Run")
    sample_quad_run(cb7, 1, 24, is_tiger=True)
    _finalize_fcurves(cb7)

    # 8. Tiger_Roar (2.0s, frames 1..61)
    a8, _, cb8 = _new_action(arm_obj, "Tiger_Roar")
    sample_tiger_roar(cb8, 1)
    _finalize_fcurves(cb8)

    # 9. Transform_Tiger_To_Pig (5.0s, frames 1..151)
    a9, _, cb9 = _new_action(arm_obj, "Transform_Tiger_To_Pig")
    sample_transform_tiger_to_pig(cb9, 1)
    _finalize_fcurves(cb9)

    # 10. Full_Transformation_Loop (16.0s, frames 1..481, seamless loop!)
    #   f   1..61  (2.0s): Pig Idle
    #   f  61..211 (5.0s): Transform Pig -> Tiger
    #   f 211..271 (2.0s): Tiger Roar
    #   f 271..319 (1.6s): Tiger Run (2 full 0.8s cycles with blue trails!)
    #   f 319..469 (5.0s): Transform Tiger -> Pig
    #   f 469..481 (0.4s): Settle smoothly to exact Frame 1 Pig Idle!
    a10, slot10, cb10 = _new_action(arm_obj, "Full_Transformation_Loop")
    sample_pig_idle(cb10, 1, 60, step=3)
    sample_transform_pig_to_tiger(cb10, 61)
    sample_tiger_roar(cb10, 211)
    sample_quad_run(cb10, 271, 24, is_tiger=True)
    sample_quad_run(cb10, 295, 24, is_tiger=True)
    sample_transform_tiger_to_pig(cb10, 319)
    # Copy exact Frame 1 keyframe values onto Frame 481 for mathematical 0-pop seamless loop!
    _key_prop(cb10, "TransformAmount", 481, 0.0)
    _key_prop(cb10, "RunTrailAlpha", 481, 0.0)
    _key_prop(cb10, "EnergyPulse", 481, 0.06)
    for fc in list(cb10.fcurves):
        v1 = fc.evaluate(1.0)
        kp = fc.keyframe_points.insert(481.0, v1, options={"FAST"})
        kp.interpolation = "BEZIER"
        kp.handle_left_type = "AUTO_CLAMPED"
        kp.handle_right_type = "AUTO_CLAMPED"
    _finalize_fcurves(cb10)

    # Ensure mathematically seamless loop parity on all 7 looping actions (0 pops!)
    for lname in ("Pig_Idle", "Pig_Walk", "Pig_Run", "Tiger_Idle", "Tiger_Walk", "Tiger_Run", "Full_Transformation_Loop"):
        la = bpy.data.actions[lname]
        lslot = la.slots[0]
        lcb = anim_utils.action_ensure_channelbag_for_slot(la, lslot)
        f0, f1 = la.frame_range[0], la.frame_range[1]
        for fc in lcb.fcurves:
            if len(fc.keyframe_points) >= 2:
                k0 = fc.keyframe_points[0]
                k1 = fc.keyframe_points[-1]
                k1.co[1] = k0.co[1]
                k0.handle_left_type = "AUTO_CLAMPED"
                k0.handle_right_type = "AUTO_CLAMPED"
                k1.handle_left_type = "AUTO_CLAMPED"
                k1.handle_right_type = "AUTO_CLAMPED"
            fc.update()

    # Set Full_Transformation_Loop active on scene timeline (1..481, 16.0s @ 30 FPS)
    arm_obj.animation_data.action = a10
    arm_obj.animation_data.action_slot = slot10
    scene.frame_start = 1
    scene.frame_end = 481
    scene.frame_set(1)

    # Add Timeline Markers for every major transformation & animation phase!
    scene.timeline_markers.clear()
    markers = [
        (1,   "01_Pig_Idle"),
        (61,  "02_Transform_Charge"),
        (76,  "03_Head_Transform"),
        (97,  "04_Torso_Armor_Open"),
        (127, "05_Legs_Paws_Extend"),
        (157, "06_Tail_Uncoil_Stripes"),
        (181, "07_Armor_Lock"),
        (199, "08_Tiger_Stance_Roar"),
        (211, "09_Tiger_Roar"),
        (271, "10_Tiger_Run"),
        (319, "11_Reverse_To_Pig"),
        (469, "12_Pig_Lock_Settle"),
        (481, "13_Loop_End"),
    ]
    for mf, mname in markers:
        scene.timeline_markers.new(mname, frame=mf)

    bpy.context.view_layer.update()
    return {
        "ok": True,
        "fps": scene.render.fps,
        "actions": [
            {
                "name": a.name,
                "frames": [round(a.frame_range[0], 1), round(a.frame_range[1], 1)],
                "seconds": round((a.frame_range[1] - a.frame_range[0]) / FPS, 2),
                "fake_user": a.use_fake_user,
            }
            for a in bpy.data.actions
        ],
        "markers": len(scene.timeline_markers),
    }


if __name__ == "__main__":
    print(build_all_actions())
