"""
Animate HappyPigFarm_Shopkeeper at 30 FPS in Blender 5.3:
1. `Idle` (frames 1..121 = 4.0s seamless loop):
   - Warm smiling stance, gentle 2-cycle breathing, 1 natural blink (frames 58..66),
     subtle weight shift on Hips while IK feet stay locked to Z=0, relaxed fingers,
     braids following head with smooth phase lag, exact frame 1 == frame 121 seam!
2. `Greet` (frames 1..73 = 2.4s welcoming shopkeeper wave):
   - Beat 1 (1..14): Head/eyes turn toward player first, followed by wider smile (`Smile_Wide`).
   - Beat 2 (10..24): Shift weight to left leg, bend right knee & lift right heel slightly
     (toes planted at Z=0 via IK_HeelRoll.R), raise right hand beside cheek showing palm
     clearly from front, open left hand gently in a welcoming invite gesture.
   - Beat 3 (24..52): Wave twice (Wave 2 slightly shorter than Wave 1), elbow leading &
     wrist trailing by ~3 frames; braids sway following head with tip lagging root by ~2-3 frames/seg.
   - Beat 4 (52..73): Lower arm with wide clearance from cheek/braid/beret, plant right heel,
     return torso/head to standing by frame 64 while braids settle gradually through frame 73!
Both Actions get `use_fake_user = True` so they remain fully editable in Action Editor.
"""
import math
import bpy
from mathutils import Vector, Euler

RIG_NAME = "Shopkeeper_Rig"


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def ease_in_out(f, f0, f1):
    if f <= f0:
        return 0.0
    if f >= f1:
        return 1.0
    return smoothstep((f - f0) / (f1 - f0))


def reset_pose(arm):
    for b in arm.pose.bones:
        b.location = (0.0, 0.0, 0.0)
        b.rotation_euler = (0.0, 0.0, 0.0)
        b.scale = (1.0, 1.0, 1.0)
    cf = arm.pose.bones["CTRL_Face"]
    cf["Blink"] = 0.0
    cf["Smile_Wide"] = 0.0


def ensure_action(arm, name):
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old, do_unlink=True)
    act = bpy.data.actions.new(name=name)
    act.use_fake_user = True
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = act
    # Ensure Blender 5.3 action slot is bound to armature object
    if hasattr(act, "slots"):
        slot = act.slots.new(id_type='OBJECT', name=arm.name)
        arm.animation_data.action_slot = slot
    return act


def set_bezier_auto(act):
    """Set smooth AUTO_CLAMPED Bezier handles on all F-curves (Blender 5.3 layered channelbag safe)."""
    fcurves = []
    if hasattr(act, "layers"):
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    fcurves.extend(bag.fcurves)
    elif hasattr(act, "fcurves"):
        fcurves = list(act.fcurves)
    for fc in fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = 'AUTO_CLAMPED'
            kp.handle_right_type = 'AUTO_CLAMPED'


def key_pose_bones(arm, frame, bone_names, include_loc=("Hips",)):
    pb = arm.pose.bones
    for bn in bone_names:
        b = pb[bn]
        b.keyframe_insert(data_path="rotation_euler", frame=frame)
        if bn in include_loc:
            b.keyframe_insert(data_path="location", frame=frame)
    # Also key CTRL_Face custom properties
    cf = pb["CTRL_Face"]
    cf.keyframe_insert(data_path='["Blink"]', frame=frame)
    cf.keyframe_insert(data_path='["Smile_Wide"]', frame=frame)


# All animated bones across Idle and Greet (consistent channel set so NLA blends every single bone cleanly!)
ANIM_BONES = [
    "Hips", "Spine", "Chest", "Neck", "Head",
    "Shoulder.L", "UpperArm.L", "Forearm.L", "Hand.L", "Fingers.L", "Thumb.L",
    "Shoulder.R", "UpperArm.R", "Forearm.R", "Hand.R", "Fingers.R", "Thumb.R",
    "IK_Foot.L", "IK_HeelRoll.L", "IK_Foot.R", "IK_HeelRoll.R",
    "Braid_01.L", "Braid_02.L", "Braid_03.L", "Braid_Tip.L",
    "Braid_01.R", "Braid_02.R", "Braid_03.R", "Braid_Tip.R",
    "Skirt_F", "Skirt_B", "Skirt_L", "Skirt_R",
    "BackBow.L", "BackBow.R",
]


# ---------------------------------------------------------------------------
# 1. IDLE ACTION (4.0 seconds = frames 1..121 @ 30 FPS, seamless loop!)
# ---------------------------------------------------------------------------
def build_idle_action(arm):
    act = ensure_action(arm, "Idle")
    pb = arm.pose.bones
    T = 120.0  # 4.0s at 30 FPS -> frame 121 == frame 1 identically!

    # Key every 2 frames for silky harmonic motion + exact blink frames!
    sample_frames = sorted(set(list(range(1, 122, 2)) + [58, 59, 60, 61, 62, 63, 64, 65, 66, 121]))
    for f in sample_frames:
        reset_pose(arm)
        t_norm = ((f - 1) % 120) / T  # exact 0.0 at both f=1 and f=121!
        ph1 = 2.0 * math.pi * t_norm          # 1 cycle / 4s (weight shift & head)
        ph2 = 4.0 * math.pi * t_norm          # 2 cycles / 4s (gentle breathing)

        # Gentle figure-8 weight shift on Hips while IK feet stay locked on floor!
        hip_x = 0.011 * math.sin(ph1)
        hip_z = -0.006 - 0.004 * (0.5 - 0.5 * math.cos(ph2))
        pb["Hips"].location = (hip_x, 0.0, hip_z)
        pb["Hips"].rotation_euler = (
            math.radians(0.8 * math.sin(ph2)),
            math.radians(1.8 * math.sin(ph1)),
            math.radians(-1.5 * math.sin(ph1)),
        )

        # Calm 2-cycle breathing on Spine, Chest & Shoulders
        breath = math.sin(ph2)
        pb["Spine"].rotation_euler = (math.radians(-1.2 * breath), math.radians(-0.8 * math.sin(ph1)), 0.0)
        pb["Chest"].rotation_euler = (math.radians(-1.8 * breath), math.radians(-1.0 * math.sin(ph1)), math.radians(1.2 * math.sin(ph1)))
        pb["Shoulder.L"].rotation_euler = (0.0, 0.0, math.radians(1.6 * breath))
        pb["Shoulder.R"].rotation_euler = (0.0, 0.0, math.radians(-1.6 * breath))

        # Soft welcoming head & neck motion
        head_pitch = 1.6 * math.sin(ph2 - 0.4)
        head_roll  = -3.2 * math.sin(ph1 - 0.25)
        head_yaw   = 3.6 * math.sin(ph1 - 0.15)
        pb["Neck"].rotation_euler = (math.radians(head_pitch * 0.35), math.radians(head_roll * 0.3), math.radians(head_yaw * 0.3))
        pb["Head"].rotation_euler = (math.radians(head_pitch), math.radians(head_roll), math.radians(head_yaw))

        # Relaxed arms & softly curled fingertips
        for side, sfx in [(1, ".L"), (-1, ".R")]:
            arm_sway = math.sin(ph1 - 0.35)
            pb[f"UpperArm{sfx}"].rotation_euler = (
                math.radians(1.8 * breath),
                math.radians(side * 1.4 * arm_sway),
                math.radians(side * (-2.2 - 1.5 * breath)),
            )
            pb[f"Forearm{sfx}"].rotation_euler = (
                math.radians(4.5 + 1.5 * math.sin(ph2 - 0.5)),
                0.0,
                math.radians(side * 2.5),
            )
            pb[f"Hand{sfx}"].rotation_euler = (
                math.radians(3.0 * math.sin(ph2 - 0.8)),
                0.0,
                math.radians(side * -3.0),
            )
            # Relaxed curled chibi fingers
            pb[f"Fingers{sfx}"].rotation_euler = (math.radians(14.0 + 2.0 * breath), 0.0, 0.0)
            pb[f"Thumb{sfx}"].rotation_euler   = (math.radians(8.0), 0.0, math.radians(side * -6.0))

        # Braids follow head gently with progressive phase lag (~2.5-3 frames per segment!)
        for side, sfx in [(1, ".L"), (-1, ".R")]:
            for seg_i, seg_name in enumerate(["01", "02", "03", "Tip"]):
                lag_rad = 2.0 * math.pi * ((seg_i + 1) * 2.8) / T
                sway_z = 2.6 * (1.0 + 0.35 * seg_i) * math.sin(ph1 - 0.25 - lag_rad)
                sway_x = 1.6 * (1.0 + 0.30 * seg_i) * math.sin(ph2 - 0.40 - lag_rad * 1.5)
                pb[f"Braid_{seg_name}{sfx}"].rotation_euler = (
                    math.radians(sway_x),
                    0.0,
                    math.radians(sway_z),
                )

        # Subtle skirt & back bow ribbon breathing sway
        pb["Skirt_F"].rotation_euler = (math.radians(1.5 * breath), 0.0, 0.0)
        pb["Skirt_B"].rotation_euler = (math.radians(-1.5 * breath), 0.0, 0.0)
        pb["Skirt_L"].rotation_euler = (0.0, math.radians(2.0 * math.sin(ph1 - 0.4)), 0.0)
        pb["Skirt_R"].rotation_euler = (0.0, math.radians(2.0 * math.sin(ph1 - 0.4)), 0.0)
        pb["BackBow.L"].rotation_euler = (math.radians(-2.2 * breath), math.radians(2.0 * math.sin(ph1 - 0.6)), 0.0)
        pb["BackBow.R"].rotation_euler = (math.radians(-2.2 * breath), math.radians(2.0 * math.sin(ph1 - 0.6)), 0.0)

        # Natural 1 blink during 4s loop (frames 58..66)
        blink_val = 0.0
        if 58 < f < 66:
            if f <= 61:
                blink_val = smoothstep((f - 58) / 3.0)
            elif f <= 63:
                blink_val = 1.0
            else:
                blink_val = 1.0 - smoothstep((f - 63) / 3.0)
        pb["CTRL_Face"]["Blink"] = blink_val
        pb["CTRL_Face"]["Smile_Wide"] = 0.0

        key_pose_bones(arm, f, ANIM_BONES, include_loc=("Hips", "IK_Foot.L", "IK_Foot.R"))

    set_bezier_auto(act)
    # Mark frame range cleanly on Action
    act.use_frame_range = True
    act.frame_start = 1.0
    act.frame_end = 121.0
    return act


# ---------------------------------------------------------------------------
# 2. GREET ACTION (~2.4 seconds = frames 1..73 @ 30 FPS)
# ---------------------------------------------------------------------------
def build_greet_action(arm):
    act = ensure_action(arm, "Greet")
    pb = arm.pose.bones

    # Calibrated zero-clipping peak wave angles (verified visually in greet_test_front_v2.png!)
    UA_R_PEAK = Vector((0.1, -15.1, 79.5))
    FA_R_PEAK = Vector((25.3, 1.9, 54.5))
    HD_R_PEAK = Vector((4.4, -0.2, 4.6))

    UA_L_INV  = Vector((-14.8, 14.1, -30.2))
    FA_L_INV  = Vector((-2.7, -40.3, -16.3))
    HD_L_INV  = Vector((-6.8, -19.8, 2.7))

    # Helper to compute head roll/yaw at any continuous frame t (so braids can sample t - lag!)
    def head_motion_at(t):
        # Beat 1 (1..12): head turns briskly & perks up toward player FIRST!
        turn_in = ease_in_out(t, 1.0, 12.0)
        turn_out = 1.0 - ease_in_out(t, 52.0, 64.0)
        env = turn_in * turn_out

        # Cheerful rhythmic head tilt matching the 2 waves (Wave 1: 24..40, Wave 2: 40..52)
        wave_tilt = 0.0
        if 20.0 < t < 56.0:
            if t <= 40.0:
                u = (t - 24.0) / 16.0
                if 0.0 <= u <= 1.0:
                    wave_tilt = 5.5 * math.sin(u * 2.0 * math.pi)
            else:
                u = (t - 40.0) / 12.0
                if 0.0 <= u <= 1.0:
                    wave_tilt = 3.8 * math.sin(u * 2.0 * math.pi)

        pitch = 3.5 * env + 1.8 * math.sin(ease_in_out(t, 1.0, 24.0) * math.pi)
        roll  = (-6.5 * env) + wave_tilt
        yaw   = 6.5 * env - 0.45 * wave_tilt
        return pitch, roll, yaw

    # Key every frame 1..73 for razor-sharp timing, overlap & zero clipping!
    for f in range(1, 74):
        reset_pose(arm)
        t = float(f)

        # --- BEAT 1 (1..14): Head/eyes turn first, THEN wider smile rises (5..18)! ---
        h_pitch, h_roll, h_yaw = head_motion_at(t)
        pb["Neck"].rotation_euler = (math.radians(h_pitch * 0.35), math.radians(h_roll * 0.30), math.radians(h_yaw * 0.35))
        pb["Head"].rotation_euler = (math.radians(h_pitch), math.radians(h_roll), math.radians(h_yaw))

        smile_in  = ease_in_out(t, 5.0, 17.0)   # starts 4 frames AFTER head begins turning!
        smile_out = 1.0 - ease_in_out(t, 56.0, 68.0)
        pb["CTRL_Face"]["Smile_Wide"] = smile_in * smile_out

        # Quick happy natural blink while settling back (frames 56..63)
        blink_v = 0.0
        if 56.0 < t < 63.0:
            if t <= 59.0:
                blink_v = smoothstep((t - 56.0) / 3.0)
            elif t <= 60.5:
                blink_v = 1.0
            else:
                blink_v = 1.0 - smoothstep((t - 60.5) / 2.5)
        pb["CTRL_Face"]["Blink"] = blink_v

        # --- BEAT 2 (10..24) & BEAT 4 (52..64): Weight shift to LEFT leg + RIGHT heel lift! ---
        shift_in  = ease_in_out(t, 9.0, 23.0)
        shift_out = 1.0 - ease_in_out(t, 52.0, 64.0)
        stance_w = shift_in * shift_out

        # Weight onto left leg (+X), subtle cozy bounce!
        bounce = 0.004 * math.sin(ease_in_out(t, 24.0, 52.0) * 2.0 * math.pi) * stance_w
        pb["Hips"].location = (0.021 * stance_w, 0.0, -0.011 * stance_w - bounce)
        pb["Hips"].rotation_euler = (
            math.radians(-1.5 * stance_w),
            math.radians(3.4 * stance_w),
            math.radians(-3.2 * stance_w),
        )
        pb["Spine"].rotation_euler = (math.radians(-2.5 * stance_w), math.radians(-2.2 * stance_w), math.radians(2.0 * stance_w))
        pb["Chest"].rotation_euler = (math.radians(-3.0 * stance_w), math.radians(-1.8 * stance_w), math.radians(2.8 * stance_w))

        # Right heel lifts slightly (+19 deg around toe ball!) -> right knee bends forward, toes glued to Z=0!
        heel_in  = ease_in_out(t, 11.0, 24.0)
        heel_out = 1.0 - ease_in_out(t, 52.0, 63.0)
        pb["IK_HeelRoll.R"].rotation_euler = (math.radians(19.0 * heel_in * heel_out), 0.0, 0.0)
        # Left foot stays 100% planted flat!
        pb["IK_HeelRoll.L"].rotation_euler = (0.0, 0.0, 0.0)

        # --- RIGHT ARM RAISE, DOUBLE WAVE (ELBOW LEADING, WRIST TRAILING), & WIDE-CLEARANCE LOWER ---
        raise_in  = ease_in_out(t, 10.0, 24.0)
        raise_out = 1.0 - ease_in_out(t, 52.0, 64.0)
        arm_r_w = raise_in * raise_out

        # Outward clearance arc during raise (10..24) & lower (52..64) so hand NEVER brushes cheek/braid/beret!
        arc_out = 0.0
        if 10.0 < t < 24.0:
            arc_out = math.sin(((t - 10.0) / 14.0) * math.pi)
        elif 52.0 < t < 64.0:
            arc_out = math.sin(((t - 52.0) / 12.0) * math.pi)

        # Two-wave generator with ELBOW leading and WRIST trailing by 3 frames!
        # Wave 1: frames 24..40 (16 frames, full amplitude 1.0)
        # Wave 2: frames 40..52 (12 frames — 25% shorter! amplitude 0.76)
        def wave_signal(tf):
            if 24.0 <= tf <= 40.0:
                u = (tf - 24.0) / 16.0
                return 1.00 * math.sin(u * 2.0 * math.pi)
            elif 40.0 < tf <= 52.0:
                u = (tf - 40.0) / 12.0
                return 0.76 * math.sin(u * 2.0 * math.pi)
            return 0.0

        # Elbow leads (sampled at t), Wrist trails by 3.0 frames (sampled at t - 3.0)!
        elbow_wave = wave_signal(t)
        wrist_wave = wave_signal(t - 3.0)

        pb["Shoulder.R"].rotation_euler = (0.0, 0.0, math.radians(-12.0 * arm_r_w))
        pb["UpperArm.R"].rotation_euler = (
            math.radians(UA_R_PEAK.x * arm_r_w + 8.0 * arc_out),
            math.radians(UA_R_PEAK.y * arm_r_w - 5.0 * elbow_wave),
            math.radians(UA_R_PEAK.z * arm_r_w - 14.0 * arc_out + 6.0 * elbow_wave),
        )
        pb["Forearm.R"].rotation_euler = (
            math.radians(FA_R_PEAK.x * arm_r_w + 15.0 * elbow_wave),
            math.radians(FA_R_PEAK.y * arm_r_w + 6.0 * elbow_wave),
            math.radians(FA_R_PEAK.z * arm_r_w + 12.0 * elbow_wave),
        )
        pb["Hand.R"].rotation_euler = (
            math.radians(HD_R_PEAK.x * arm_r_w + 14.0 * wrist_wave),
            math.radians(HD_R_PEAK.y * arm_r_w + 6.0 * wrist_wave),
            math.radians(HD_R_PEAK.z * arm_r_w + 22.0 * wrist_wave),
        )
        # Fingers open cheerfully during wave, softly relaxed at rest
        f_curl_r = 14.0 * (1.0 - arm_r_w) - 6.0 * arm_r_w
        pb["Fingers.R"].rotation_euler = (math.radians(f_curl_r), 0.0, 0.0)
        pb["Thumb.R"].rotation_euler   = (math.radians(8.0 * (1.0 - arm_r_w) - 5.0 * arm_r_w), 0.0, math.radians(6.0 * (1.0 - arm_r_w)))

        # --- LEFT ARM: WELCOMING "INVITE INTO SHOP" GESTURE ---
        inv_in  = ease_in_out(t, 12.0, 26.0)
        inv_out = 1.0 - ease_in_out(t, 50.0, 64.0)
        inv_w = inv_in * inv_out
        pb["Shoulder.L"].rotation_euler = (0.0, 0.0, math.radians(4.0 * inv_w))
        pb["UpperArm.L"].rotation_euler = (
            math.radians(UA_L_INV.x * inv_w),
            math.radians(UA_L_INV.y * inv_w),
            math.radians(UA_L_INV.z * inv_w),
        )
        pb["Forearm.L"].rotation_euler = (
            math.radians(FA_L_INV.x * inv_w),
            math.radians(FA_L_INV.y * inv_w),
            math.radians(FA_L_INV.z * inv_w),
        )
        pb["Hand.L"].rotation_euler = (
            math.radians(HD_L_INV.x * inv_w + 4.0 * math.sin(inv_w * math.pi)),
            math.radians(HD_L_INV.y * inv_w),
            math.radians(HD_L_INV.z * inv_w),
        )
        f_curl_l = 14.0 * (1.0 - inv_w) - 7.0 * inv_w
        pb["Fingers.L"].rotation_euler = (math.radians(f_curl_l), 0.0, 0.0)
        pb["Thumb.L"].rotation_euler   = (math.radians(8.0 * (1.0 - inv_w) - 4.0 * inv_w), 0.0, math.radians(-6.0 * (1.0 - inv_w)))

        # --- BRAIDS: FOLLOW HEAD WITH 2-3 FRAME PROGRESSIVE DELAY + GRADUAL SETTLE AFTER TORSO STOPS (64..73)! ---
        for side, sfx in [(1, ".L"), (-1, ".R")]:
            for seg_i, seg_name in enumerate(["01", "02", "03", "Tip"]):
                # 2.5 frames progressive lag per braid segment (tip lags root by ~7.5 frames total, ~2.5/seg!)
                lag = (seg_i + 1) * 2.5
                t_lag = max(1.0, t - lag)
                hp_l, hr_l, hy_l = head_motion_at(t_lag)
                # Velocity impulse from head swing + damped pendulum settle after torso stops at frame 64!
                _, hr_prev, _ = head_motion_at(max(1.0, t_lag - 2.0))
                vel_roll = hr_l - hr_prev
                settle = 0.0
                if t > 62.0:
                    dt_s = (t - 62.0) / 11.0
                    # Smooth damped overshoot settling to exact 0.0 at frame 73!
                    damp = (1.0 - smoothstep(dt_s))
                    settle = 4.2 * (1.0 + 0.35 * seg_i) * math.sin(dt_s * math.pi * 1.5 - seg_i * 0.45) * damp
                # Keep frame 1 and frame 73 exact 0.0 for seamless blend-in/out!
                end_fade = (1.0 - ease_in_out(t, 69.0, 73.0)) if t >= 69.0 else ease_in_out(t, 1.0, 4.0)
                amp = 0.45 + 0.25 * seg_i
                sway_z = (hr_l * -0.55 * amp - vel_roll * 0.9 * amp + settle) * end_fade
                sway_x = (hp_l * 0.40 * amp + abs(vel_roll) * 0.35 * amp) * end_fade
                # Keep right braid slightly tucked gently back during right-arm raise for extra clearance!
                clear_back = (6.0 * arm_r_w * (0.6 + 0.2 * seg_i)) if side == -1 else 0.0
                pb[f"Braid_{seg_name}{sfx}"].rotation_euler = (
                    math.radians(sway_x + clear_back),
                    0.0,
                    math.radians(sway_z),
                )

        # Secondary Skirt & Back Bow follow-through
        pb["Skirt_L"].rotation_euler = (0.0, math.radians(3.5 * stance_w), 0.0)
        pb["Skirt_R"].rotation_euler = (0.0, math.radians(4.5 * stance_w), 0.0)
        pb["Skirt_F"].rotation_euler = (math.radians(-3.0 * stance_w), 0.0, 0.0)
        pb["Skirt_B"].rotation_euler = (math.radians(2.5 * stance_w), 0.0, 0.0)
        pb["BackBow.L"].rotation_euler = (math.radians(3.5 * stance_w), math.radians(4.0 * stance_w), 0.0)
        pb["BackBow.R"].rotation_euler = (math.radians(3.5 * stance_w), math.radians(4.0 * stance_w), 0.0)

        key_pose_bones(arm, f, ANIM_BONES, include_loc=("Hips", "IK_Foot.L", "IK_Foot.R"))

    set_bezier_auto(act)
    act.use_frame_range = True
    act.frame_start = 1.0
    act.frame_end = 73.0
    return act


def setup_nla_tracks(arm, idle_act, greet_act):
    """
    Configure clean NLA tracks on Shopkeeper_Rig so:
    - `Idle_Loop` track runs continuously (cyclic repeat across entire demo timeline)
    - `Greet_Blend` track sits above it (REPLACE mode, animated influence / manual frame control)
    - Both `Idle` and `Greet` Actions remain safely in bpy.data.actions with fake_user=True
      so any animator can open/edit them directly in the Action Editor!
    """
    ad = arm.animation_data
    # Clear old NLA tracks
    for tr in list(ad.nla_tracks):
        ad.nla_tracks.remove(tr)

    # Clear active action so NLA evaluates cleanly (actions stay safe via fake_user=True!)
    ad.action = None

    # Base Track: Idle looping smoothly across frames 1..1200 (10 repeats of 120-frame seamless cycle!)
    tr_idle = ad.nla_tracks.new()
    tr_idle.name = "NLA_Idle_Loop"
    st_idle = tr_idle.strips.new("Idle_Base", 1, idle_act)
    st_idle.action_frame_start = 1.0
    st_idle.action_frame_end = 121.0
    st_idle.repeat = 10.0
    st_idle.extrapolation = 'HOLD'
    if hasattr(st_idle, "action_slot") and hasattr(idle_act, "slots") and len(idle_act.slots) > 0:
        st_idle.action_slot = idle_act.slots[0]

    # Overlay Track: Greet strip controlled dynamically by Proximity_Greeting.py!
    tr_greet = ad.nla_tracks.new()
    tr_greet.name = "NLA_Greet_Trigger"
    st_greet = tr_greet.strips.new("Greet_Once", 1, greet_act)
    st_greet.action_frame_start = 1.0
    st_greet.action_frame_end = 73.0
    st_greet.frame_start = 1.0
    st_greet.frame_end = 73.0
    st_greet.blend_type = 'REPLACE'
    st_greet.extrapolation = 'NOTHING'
    st_greet.blend_in = 6.0
    st_greet.blend_out = 8.0
    st_greet.use_animated_influence = False
    st_greet.use_animated_time = False
    st_greet.influence = 1.0
    st_greet.mute = True
    if hasattr(st_greet, "action_slot") and hasattr(greet_act, "slots") and len(greet_act.slots) > 0:
        st_greet.action_slot = greet_act.slots[0]


def run_animations():
    arm = bpy.data.objects[RIG_NAME]
    bpy.context.scene.render.fps = 30
    idle_act = build_idle_action(arm)
    greet_act = build_greet_action(arm)
    setup_nla_tracks(arm, idle_act, greet_act)
    print(f"ANIMATED '{RIG_NAME}': Idle (1..121, 4.0s @ 30fps) + Greet (1..73, 2.4s @ 30fps) + NLA blend tracks ready!")
    return idle_act, greet_act


if __name__ == "__main__":
    run_animations()
