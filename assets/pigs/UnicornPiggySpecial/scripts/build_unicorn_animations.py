"""Author 8 Special-tier Unicorn Pig animations on UnicornPig_Rig (Blender 5.3, 30 FPS).

Clips (all seamless 0-pop loops, QUATERNION rotation, zero bone scale, Roblox-safe):
  1. 01_Idle                   (90f, 3.00s) - Dreamy Royal Unicorn Idle & Wing Shimmer
  2. 02_Walk                   (30f, 1.00s) - Bouncy Royal Prance Trot
  3. 03_Run                    (24f, 0.80s) - Pegasus Glide-Gallop
  4. 04_Eat                    (60f, 2.00s) - Sweet Munch & Happy Wing Flutter
  5. 05_Sleep                  (90f, 3.00s) - Starlight Cloud Nap
  6. 06_HappyJump              (40f, 1.33s) - Starlight Joy Hop
  7. 07_Special_MagicBlessing  (120f, 4.00s) - Signature Special: Pegasus Levitation & Horn Blessing
  8. 08_Special_HoverFloat     (60f, 2.00s) - Signature Special: Angelic Hover Levitation
"""
import math
import bpy
from mathutils import Euler, Vector

FPS = 30
TAU = 2.0 * math.pi


def smoothstep(e0, e1, x):
    if e1 == e0:
        return 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def bump(t, t0, t1):
    """Smooth 0->1->0 bell curve over [t0, t1] with zero derivative at ends."""
    if t <= t0 or t >= t1:
        return 0.0
    u = (t - t0) / (t1 - t0)
    return 0.5 - 0.5 * math.cos(TAU * u)


def plateau(t, t0, t1, t2, t3):
    """Smooth 0->1 ramp [t0..t1], hold 1 [t1..t2], smooth 1->0 ramp [t2..t3]."""
    if t <= t0 or t >= t3:
        return 0.0
    if t < t1:
        return smoothstep(t0, t1, t)
    if t <= t2:
        return 1.0
    return 1.0 - smoothstep(t2, t3, t)


def set_world_rot(pb, rx=0.0, ry=0.0, rz=0.0):
    """Apply world-space XYZ Euler angles (degrees) converted into bone's rest local frame.
    Conventions (pig facing -Y, up +Z, left -X, right +X):
      rx < 0 : pitch nose UP / swing leg FORWARD (-Y)
      rx > 0 : pitch nose DOWN / swing leg BACKWARD (+Y) / curl hoof under
      ry > 0 : roll crown toward +X / lift Left wing & ear UP / push Right wing & ear DOWN
      ry < 0 : roll crown toward -X / push Left wing & ear DOWN / lift Right wing & ear UP
      rz > 0 : yaw nose toward +X (pig's left)
      rz < 0 : yaw nose toward -X (pig's right)
    """
    q_rest = pb.bone.matrix_local.to_quaternion()
    q_w = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_quaternion()
    pb.rotation_quaternion = q_rest.inverted() @ q_w @ q_rest


def set_world_loc(pb, dx=0.0, dy=0.0, dz=0.0):
    """Apply world-space translation offset converted into bone's rest local frame."""
    pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector((dx, dy, dz))


def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def apply_wings(pb, lift_l, lift_r, tip_l=None, tip_r=None, sweep_l=0.0, sweep_r=0.0, pitch=0.0):
    """Symmetric helper: positive lift = wings UP, positive sweep = wings BACK."""
    if tip_l is None:
        tip_l = lift_l * 0.55
    if tip_r is None:
        tip_r = lift_r * 0.55
    set_world_rot(pb["Wing_L_1"], rx=pitch, ry=lift_l, rz=-sweep_l)
    set_world_rot(pb["Wing_L_2"], rx=pitch * 0.4, ry=tip_l, rz=-sweep_l * 0.35)
    set_world_rot(pb["Wing_R_1"], rx=pitch, ry=-lift_r, rz=sweep_r)
    set_world_rot(pb["Wing_R_2"], rx=pitch * 0.4, ry=-tip_r, rz=sweep_r * 0.35)


def apply_ears(pb, lift_l, lift_r, sweep_l=0.0, sweep_r=0.0):
    """Symmetric helper: positive lift = ears perk UP, negative = flop DOWN."""
    set_world_rot(pb["Ear_L"], rx=0.0, ry=lift_l, rz=-sweep_l)
    set_world_rot(pb["Ear_R"], rx=0.0, ry=-lift_r, rz=sweep_r)


def pose_idle(pb, u):
    """01_Idle (90f): Dreamy Royal Unicorn Idle with breathing, gentle glances, wing shimmers."""
    s1 = math.sin(TAU * u)
    c1 = math.cos(TAU * u)
    s2 = math.sin(2.0 * TAU * u)
    s3 = math.sin(3.0 * TAU * u)
    # Double soft flutter around u=0.55..0.85
    shimmer = bump(u, 0.50, 0.86) * math.sin(6.0 * TAU * u)

    set_world_loc(pb["Body"], dx=0.004 * s1, dy=0.0, dz=0.011 * (0.5 - 0.5 * c1) + 0.004 * s2)
    set_world_rot(pb["Body"], rx=1.8 * s2, ry=1.6 * s1, rz=1.2 * s1)
    set_world_rot(pb["Spine"], rx=-2.2 * s2, ry=1.4 * math.sin(TAU * u - 0.4), rz=1.5 * s1)
    set_world_rot(
        pb["Head"],
        rx=-2.8 * math.sin(2.0 * TAU * u - 0.35) - 2.0 * bump(u, 0.45, 0.85),
        ry=5.5 * math.sin(TAU * u - 0.25),
        rz=7.5 * math.sin(TAU * u - 0.2),
    )
    set_world_rot(pb["Horn"], rx=-1.5 * bump(u, 0.50, 0.85), ry=0.0, rz=0.0)

    ear_l = 4.5 * math.sin(2.0 * TAU * u - 0.6) + 9.0 * bump(u, 0.18, 0.36) + 5.0 * shimmer
    ear_r = 4.5 * math.sin(2.0 * TAU * u - 0.8) + 8.0 * bump(u, 0.55, 0.74) - 4.0 * shimmer
    apply_ears(pb, ear_l, ear_r, sweep_l=3.0 * s1, sweep_r=-3.0 * s1)

    set_world_rot(pb["Mane_1"], rx=2.5 * s2, ry=2.5 * s1, rz=3.0 * math.sin(TAU * u - 0.5))
    set_world_rot(pb["Mane_2"], rx=3.5 * math.sin(2.0 * TAU * u - 0.7), ry=3.5 * math.sin(TAU * u - 0.6), rz=4.0 * math.sin(TAU * u - 0.9))

    w_base = 6.0 * math.sin(2.0 * TAU * u - 0.2) + 14.0 * shimmer
    w_tip = 8.0 * math.sin(2.0 * TAU * u - 0.75) + 12.0 * bump(u, 0.50, 0.86) * math.sin(6.0 * TAU * u - 0.8)
    apply_wings(pb, w_base, w_base, w_tip, w_tip, sweep_l=3.0 * s2, sweep_r=3.0 * s2)

    # Tiny subtle hoof relief matching body sway
    set_world_rot(pb["Leg_FL"], rx=1.2 * s2)
    set_world_rot(pb["Leg_FR"], rx=1.2 * s2)
    set_world_rot(pb["Leg_BL"], rx=-1.0 * s2)
    set_world_rot(pb["Leg_BR"], rx=-1.0 * s2)

    set_world_rot(pb["Tail_1"], rx=4.0 * s2, ry=4.0 * s1, rz=14.0 * math.sin(2.0 * TAU * u - 0.2))
    set_world_rot(pb["Tail_2"], rx=6.0 * math.sin(2.0 * TAU * u - 0.8), ry=5.0 * s1, rz=16.0 * math.sin(2.0 * TAU * u - 0.9))


def pose_walk(pb, u):
    """02_Walk (30f): Cheerful bouncy royal prance trot (diagonal pairs FL+BR / FR+BL)."""
    a = TAU * u
    s1 = math.sin(a)
    c1 = math.cos(a)
    # Vertical bounce happens twice per stride (peaks at mid-swing)
    bounce = abs(math.sin(a))

    set_world_loc(pb["Body"], dx=0.008 * c1, dy=0.0, dz=0.026 * bounce - 0.006)
    set_world_rot(pb["Body"], rx=3.5 * math.cos(2.0 * a), ry=4.5 * s1, rz=-4.5 * s1)
    set_world_rot(pb["Spine"], rx=-3.0 * math.cos(2.0 * a - 0.4), ry=-3.0 * s1, rz=3.5 * s1)
    set_world_rot(pb["Head"], rx=-5.5 - 4.0 * math.sin(2.0 * a - 0.5), ry=-3.5 * s1, rz=5.0 * s1)

    # Diagonal trot legs: FL & BR in phase, FR & BL opposite
    def leg_cycle(phase_offset):
        p = a + phase_offset
        swing = math.sin(p)            # >0 = swinging forward, <0 = pushing back
        lift = max(0.0, math.cos(p))   # peaks mid-forward swing
        hip_rx = -26.0 * swing - 6.0 * lift
        hoof_rx = 26.0 * lift
        return hip_rx, hoof_rx

    fl_h, fl_f = leg_cycle(0.0)
    br_h, br_f = leg_cycle(0.15)
    fr_h, fr_f = leg_cycle(math.pi)
    bl_h, bl_f = leg_cycle(math.pi + 0.15)

    set_world_rot(pb["Leg_FL"], rx=fl_h); set_world_rot(pb["Hoof_FL"], rx=fl_f)
    set_world_rot(pb["Leg_FR"], rx=fr_h); set_world_rot(pb["Hoof_FR"], rx=fr_f)
    set_world_rot(pb["Leg_BL"], rx=bl_h); set_world_rot(pb["Hoof_BL"], rx=bl_f)
    set_world_rot(pb["Leg_BR"], rx=br_h); set_world_rot(pb["Hoof_BR"], rx=br_f)

    # Ears bounce with step rhythm
    e_bob = 11.0 * math.sin(2.0 * a - 0.7)
    apply_ears(pb, e_bob + 3.0 * s1, e_bob - 3.0 * s1)

    # Happy rhythmic wing bounce
    w_l = 8.0 + 13.0 * math.sin(2.0 * a - 0.45)
    w_t = 6.0 + 12.0 * math.sin(2.0 * a - 1.0)
    apply_wings(pb, w_l, w_l, w_t, w_t, sweep_l=6.0, sweep_r=6.0)

    set_world_rot(pb["Mane_1"], rx=4.0 * math.sin(2.0 * a - 0.6), rz=-4.0 * s1)
    set_world_rot(pb["Mane_2"], rx=6.0 * math.sin(2.0 * a - 1.1), rz=-6.0 * s1)
    set_world_rot(pb["Tail_1"], rx=8.0 + 5.0 * math.sin(2.0 * a - 0.4), rz=18.0 * s1)
    set_world_rot(pb["Tail_2"], rx=6.0 * math.sin(2.0 * a - 1.0), rz=20.0 * math.sin(a - 0.65))


def pose_run(pb, u):
    """03_Run (24f): Energetic Pegasus Glide-Gallop with wing-assisted airborne bounds."""
    a = TAU * u
    s1 = math.sin(a)
    c1 = math.cos(a)
    air = 0.5 - 0.5 * c1  # 0 at push-off, 1 at airborne crest

    set_world_loc(pb["Body"], dx=0.0, dy=-0.015 * s1, dz=0.082 * air - 0.008)
    # Pitch up during launch, pitch forward during descent
    set_world_rot(pb["Body"], rx=-13.0 * s1 + 3.0, ry=2.5 * s1, rz=0.0)
    set_world_rot(pb["Spine"], rx=-8.0 * math.sin(a - 0.35), ry=0.0, rz=0.0)
    set_world_rot(pb["Head"], rx=-6.0 + 9.0 * math.sin(a - 0.3), ry=0.0, rz=0.0)

    # Bounding gallop pairs (front pair staggered by 0.35 rad, hind pair opposite)
    def gallop_leg(phase, amp=36.0):
        sw = math.sin(a + phase)
        curl = max(0.0, -math.cos(a + phase))
        return -amp * sw, 32.0 * curl

    fl_h, fl_f = gallop_leg(0.0, 38.0)
    fr_h, fr_f = gallop_leg(0.38, 36.0)
    bl_h, bl_f = gallop_leg(math.pi - 0.15, 36.0)
    br_h, br_f = gallop_leg(math.pi + 0.22, 38.0)

    set_world_rot(pb["Leg_FL"], rx=fl_h); set_world_rot(pb["Hoof_FL"], rx=fl_f)
    set_world_rot(pb["Leg_FR"], rx=fr_h); set_world_rot(pb["Hoof_FR"], rx=fr_f)
    set_world_rot(pb["Leg_BL"], rx=bl_h); set_world_rot(pb["Hoof_BL"], rx=bl_f)
    set_world_rot(pb["Leg_BR"], rx=br_h); set_world_rot(pb["Hoof_BR"], rx=br_f)

    # Powerful pegasus wingbeats powering the gallop!
    w1 = 8.0 + 34.0 * math.sin(a + 0.45)
    w2 = 6.0 + 26.0 * math.sin(a - 0.35)
    apply_wings(pb, w1, w1, w2, w2, sweep_l=12.0 + 8.0 * c1, sweep_r=12.0 + 8.0 * c1)

    ear_fl = -6.0 + 16.0 * math.sin(a - 0.7)
    apply_ears(pb, ear_fl, ear_fl, sweep_l=12.0, sweep_r=12.0)

    set_world_rot(pb["Mane_1"], rx=8.0 + 6.0 * math.sin(a - 0.5))
    set_world_rot(pb["Mane_2"], rx=12.0 + 8.0 * math.sin(a - 1.0))
    set_world_rot(pb["Tail_1"], rx=16.0 + 10.0 * math.sin(a - 0.5), rz=12.0 * s1)
    set_world_rot(pb["Tail_2"], rx=14.0 * math.sin(a - 1.1), rz=16.0 * math.sin(a - 0.8))


def pose_eat(pb, u):
    """04_Eat (60f): Cute dipping nibble with excited ear bounces, happy tail wag & mini wing flutters."""
    a = TAU * u
    munch = math.sin(4.0 * a)  # 4 cute chomps per 2s cycle
    dip = 0.5 + 0.5 * math.sin(a - math.pi / 2.0)  # gentle deeper nibble pulse

    set_world_loc(pb["Body"], dx=0.0, dy=-0.012, dz=-0.018 - 0.008 * dip + 0.005 * munch)
    set_world_rot(pb["Body"], rx=11.0 + 3.0 * dip, ry=1.5 * math.sin(2.0 * a), rz=0.0)
    set_world_rot(pb["Spine"], rx=12.0 + 4.0 * dip + 2.5 * munch)
    set_world_rot(pb["Head"], rx=14.0 + 6.0 * dip + 7.5 * munch, ry=3.0 * math.sin(2.0 * a), rz=4.0 * math.sin(a))

    # Front legs planted slightly wider/bent, back legs steady
    set_world_rot(pb["Leg_FL"], rx=-12.0, ry=-4.0); set_world_rot(pb["Hoof_FL"], rx=10.0)
    set_world_rot(pb["Leg_FR"], rx=-12.0, ry=4.0);  set_world_rot(pb["Hoof_FR"], rx=10.0)
    set_world_rot(pb["Leg_BL"], rx=8.0);  set_world_rot(pb["Hoof_BL"], rx=-6.0)
    set_world_rot(pb["Leg_BR"], rx=8.0);  set_world_rot(pb["Hoof_BR"], rx=-6.0)

    # Excited ear bounces + happy wing flutters + fast tail wag!
    e_b = -8.0 + 11.0 * math.sin(4.0 * a - 0.65)
    apply_ears(pb, e_b, e_b + 3.0 * math.sin(2.0 * a))

    w_fl = 8.0 + 11.0 * math.sin(4.0 * a - 0.4)
    w_tp = 6.0 + 9.0 * math.sin(4.0 * a - 0.9)
    apply_wings(pb, w_fl, w_fl, w_tp, w_tp)

    set_world_rot(pb["Mane_1"], rx=4.0 * math.sin(4.0 * a - 0.5))
    set_world_rot(pb["Mane_2"], rx=5.0 * math.sin(4.0 * a - 1.0))
    set_world_rot(pb["Tail_1"], rx=10.0, rz=24.0 * math.sin(3.0 * a))
    set_world_rot(pb["Tail_2"], rx=6.0, rz=22.0 * math.sin(3.0 * a - 0.65))


def pose_sleep(pb, u):
    """05_Sleep (90f): Cozy tucked cloud nap with slow dreamy breathing & tiny dream twitch."""
    a = TAU * u
    breath = 0.5 - 0.5 * math.cos(a)  # slow deep 3s breath cycle
    dream_twitch = bump(u, 0.58, 0.72) * math.sin(10.0 * TAU * u)

    # Settle cleanly onto ground (belly z ~0.046 -> drop ~0.048 so belly kisses ground softly!)
    set_world_loc(pb["Body"], dx=0.0, dy=0.0, dz=-0.048 + 0.010 * breath)
    set_world_rot(pb["Body"], rx=2.0 - 1.8 * breath, ry=4.0, rz=0.0)
    set_world_rot(pb["Spine"], rx=5.0 - 2.0 * breath, ry=3.0)
    set_world_rot(pb["Head"], rx=15.0 - 2.5 * breath, ry=13.0, rz=9.0)

    # Tucked loaf legs
    set_world_rot(pb["Leg_FL"], rx=-52.0, ry=-8.0); set_world_rot(pb["Hoof_FL"], rx=44.0)
    set_world_rot(pb["Leg_FR"], rx=-50.0, ry=8.0);  set_world_rot(pb["Hoof_FR"], rx=42.0)
    set_world_rot(pb["Leg_BL"], rx=46.0, ry=-8.0);  set_world_rot(pb["Hoof_BL"], rx=-32.0)
    set_world_rot(pb["Leg_BR"], rx=46.0, ry=8.0);   set_world_rot(pb["Hoof_BR"], rx=-32.0)

    # Relaxed droopy ears + tiny dream ear twitch
    apply_ears(pb, -14.0 + 8.0 * dream_twitch, -16.0 - 3.0 * breath)

    # Wings folded softly over back, rising gently on inhale
    w_f = -18.0 + 4.5 * breath + 5.0 * dream_twitch
    apply_wings(pb, w_f, w_f, -10.0 + 3.0 * breath, -10.0 + 3.0 * breath, sweep_l=10.0, sweep_r=10.0)

    set_world_rot(pb["Mane_1"], rx=3.0 * breath)
    set_world_rot(pb["Mane_2"], rx=4.0 * breath)
    set_world_rot(pb["Tail_1"], rx=-8.0, rz=-10.0 + 5.0 * breath + 6.0 * dream_twitch)
    set_world_rot(pb["Tail_2"], rx=-6.0, rz=-8.0 + 4.0 * math.sin(a - 0.5))


def pose_happy_jump(pb, u):
    """06_HappyJump (40f): Squash anticipation -> joyful wing-flapping starlight hop -> bouncy land."""
    antic = bump(u, 0.0, 0.22)
    air = bump(u, 0.18, 0.78)
    land = bump(u, 0.72, 0.96)
    wiggle = air * math.sin(2.0 * TAU * (u - 0.18) / 0.60) if 0.18 < u < 0.78 else 0.0
    flap = air * math.sin(3.0 * TAU * (u - 0.18) / 0.60) if 0.18 < u < 0.78 else 0.0

    dz = -0.042 * antic + 0.21 * (air ** 0.85) - 0.026 * land
    set_world_loc(pb["Body"], dx=0.014 * wiggle, dy=0.0, dz=dz)
    set_world_rot(pb["Body"], rx=10.0 * antic - 14.0 * air + 6.0 * land, ry=10.0 * wiggle, rz=14.0 * wiggle)
    set_world_rot(pb["Spine"], rx=6.0 * antic - 8.0 * air + 4.0 * land)
    set_world_rot(pb["Head"], rx=8.0 * antic - 16.0 * air + 6.0 * land, ry=-8.0 * wiggle, rz=-10.0 * wiggle)

    # Legs crouch on antic/land, kick cutely outward in mid-air!
    kick = air * math.sin(3.0 * TAU * u)
    set_world_rot(pb["Leg_FL"], rx=-24.0 * antic - 32.0 * air + 16.0 * kick - 12.0 * land, ry=-8.0 * air)
    set_world_rot(pb["Hoof_FL"], rx=22.0 * antic + 36.0 * air + 10.0 * land)
    set_world_rot(pb["Leg_FR"], rx=-24.0 * antic - 32.0 * air - 16.0 * kick - 12.0 * land, ry=8.0 * air)
    set_world_rot(pb["Hoof_FR"], rx=22.0 * antic + 36.0 * air + 10.0 * land)
    set_world_rot(pb["Leg_BL"], rx=22.0 * antic + 28.0 * air - 14.0 * kick + 10.0 * land, ry=-6.0 * air)
    set_world_rot(pb["Hoof_BL"], rx=-16.0 * antic + 20.0 * air)
    set_world_rot(pb["Leg_BR"], rx=22.0 * antic + 28.0 * air + 14.0 * kick + 10.0 * land, ry=6.0 * air)
    set_world_rot(pb["Hoof_BR"], rx=-16.0 * antic + 20.0 * air)

    # Double joyful wing flap in air!
    w1 = -16.0 * antic + 18.0 * air + 34.0 * flap - 8.0 * land
    w2 = -10.0 * antic + 14.0 * air + 26.0 * (air * math.sin(3.0 * TAU * (u - 0.22) / 0.60) if 0.18 < u < 0.78 else 0.0)
    apply_wings(pb, w1, w1, w2, w2, sweep_l=-10.0 * air, sweep_r=-10.0 * air)

    ear_v = -12.0 * antic + 22.0 * air - 14.0 * land
    apply_ears(pb, ear_v + 6.0 * wiggle, ear_v - 6.0 * wiggle)

    set_world_rot(pb["Mane_1"], rx=12.0 * air - 6.0 * land)
    set_world_rot(pb["Mane_2"], rx=16.0 * air - 8.0 * land)
    set_world_rot(pb["Tail_1"], rx=18.0 * air, rz=26.0 * wiggle)
    set_world_rot(pb["Tail_2"], rx=14.0 * air, rz=24.0 * wiggle)


def pose_special_magic_blessing(pb, u):
    """07_Special_MagicBlessing (120f = 4.0s): SIGNATURE SPECIAL SKILL!
    Charge crouch -> heroic Pegasus wingbeat ascent (+0.23m) -> majestic Unicorn Horn starlight
    figure-8 miracle sweep -> feather-soft angelic descent & royal head bow!
    """
    charge = bump(u, 0.02, 0.22)
    hover = plateau(u, 0.16, 0.34, 0.74, 0.92)
    climax = bump(u, 0.32, 0.76)
    land = bump(u, 0.87, 0.99)

    # Continuous graceful wingbeat during flight (5 smooth flaps across hover)
    flap_phase = 5.0 * TAU * u
    wing_wave = hover * math.sin(flap_phase)
    wing_tip_wave = hover * math.sin(flap_phase - 0.75)

    # Buoyant figure-8 drift while hovering
    hover_bob = hover * (0.028 * math.sin(2.0 * TAU * u) - 0.012 * math.cos(flap_phase))
    hover_sway = climax * 0.022 * math.sin(2.0 * TAU * (u - 0.32) / 0.44) if 0.32 < u < 0.76 else 0.0

    dz = -0.036 * charge + 0.225 * hover + hover_bob - 0.018 * land
    set_world_loc(pb["Body"], dx=hover_sway, dy=0.015 * charge - 0.020 * climax, dz=dz)

    # Proud rearing posture in flight
    body_pitch = 9.0 * charge - 15.0 * hover - 5.0 * climax + 4.0 * land
    body_roll = 7.0 * climax * math.sin(2.0 * TAU * (u - 0.32) / 0.44) if 0.32 < u < 0.76 else 0.0
    set_world_rot(pb["Body"], rx=body_pitch, ry=body_roll, rz=5.0 * body_roll / 7.0)
    set_world_rot(pb["Spine"], rx=7.0 * charge - 10.0 * hover - 4.0 * climax)

    # Horn blessing figure-8 arc during climax!
    if 0.32 < u < 0.76:
        uc = (u - 0.32) / 0.44
        horn_yaw = 20.0 * math.sin(TAU * uc) * math.sin(math.pi * uc)
        horn_pitch = -14.0 - 10.0 * math.sin(2.0 * TAU * uc) * math.sin(math.pi * uc)
        horn_roll = -10.0 * math.sin(TAU * uc) * math.sin(math.pi * uc)
    else:
        horn_yaw = 0.0
        horn_pitch = 16.0 * charge - 10.0 * hover + 8.0 * land
        horn_roll = 0.0

    set_world_rot(pb["Head"], rx=horn_pitch, ry=horn_roll, rz=horn_yaw)
    set_world_rot(pb["Horn"], rx=-3.0 * climax, ry=0.0, rz=0.0)

    # Royal prancing tucked hooves during levitation
    prance = hover * math.sin(2.0 * TAU * u)
    set_world_rot(pb["Leg_FL"], rx=-18.0 * charge - 34.0 * hover + 10.0 * prance - 8.0 * land, ry=-5.0 * hover)
    set_world_rot(pb["Hoof_FL"], rx=16.0 * charge + 52.0 * hover)
    set_world_rot(pb["Leg_FR"], rx=-18.0 * charge - 34.0 * hover - 10.0 * prance - 8.0 * land, ry=5.0 * hover)
    set_world_rot(pb["Hoof_FR"], rx=16.0 * charge + 52.0 * hover)
    set_world_rot(pb["Leg_BL"], rx=16.0 * charge + 26.0 * hover - 8.0 * prance + 6.0 * land, ry=-4.0 * hover)
    set_world_rot(pb["Hoof_BL"], rx=-10.0 * charge + 28.0 * hover)
    set_world_rot(pb["Leg_BR"], rx=16.0 * charge + 26.0 * hover + 8.0 * prance + 6.0 * land, ry=4.0 * hover)
    set_world_rot(pb["Hoof_BR"], rx=-10.0 * charge + 28.0 * hover)

    # Majestic wide Pegasus wings!
    w1 = -22.0 * charge + 14.0 * hover + 38.0 * wing_wave - 6.0 * land
    w2 = -14.0 * charge + 12.0 * hover + 28.0 * wing_tip_wave
    w_sweep = 14.0 * charge - 12.0 * climax + 8.0 * hover * math.cos(flap_phase)
    apply_wings(pb, w1, w1, w2, w2, sweep_l=w_sweep, sweep_r=w_sweep)

    # Expressive ears & streaming rainbow mane + tail!
    e_val = 14.0 * charge + 12.0 * hover + 8.0 * wing_wave - 12.0 * land
    apply_ears(pb, e_val + 4.0 * (horn_roll / 10.0), e_val - 4.0 * (horn_roll / 10.0), sweep_l=8.0 * hover, sweep_r=8.0 * hover)

    set_world_rot(pb["Mane_1"], rx=10.0 * hover + 6.0 * wing_wave, rz=-0.35 * horn_yaw)
    set_world_rot(pb["Mane_2"], rx=14.0 * hover + 8.0 * wing_tip_wave, rz=-0.55 * horn_yaw)
    set_world_rot(pb["Tail_1"], rx=16.0 * hover + 8.0 * wing_wave, rz=18.0 * hover * math.sin(2.0 * TAU * u))
    set_world_rot(pb["Tail_2"], rx=12.0 * hover + 10.0 * wing_tip_wave, rz=22.0 * hover * math.sin(2.0 * TAU * u - 0.7))


def pose_special_hover_float(pb, u):
    """08_Special_HoverFloat (60f = 2.0s): Signature Special Pegasus Cloud Levitation Loop!"""
    a = TAU * u
    s1 = math.sin(a)
    c1 = math.cos(a)
    s2 = math.sin(2.0 * a)

    # Effortless floating bob synced with 2 angelic wingbeats per 2s
    dz = 0.165 + 0.032 * math.sin(2.0 * a - 0.5)
    set_world_loc(pb["Body"], dx=0.016 * s1, dy=0.010 * c1, dz=dz)
    set_world_rot(pb["Body"], rx=-9.0 + 3.5 * s2, ry=5.5 * s1, rz=4.0 * c1)
    set_world_rot(pb["Spine"], rx=-5.0 + 2.5 * math.sin(2.0 * a - 0.4), ry=-2.5 * s1)
    set_world_rot(pb["Head"], rx=-4.0 - 4.0 * math.sin(2.0 * a - 0.7), ry=6.0 * c1, rz=8.0 * s1)

    # Gracefully dangling & softly kicking hooves in mid-air
    set_world_rot(pb["Leg_FL"], rx=-26.0 + 10.0 * s1, ry=-5.0); set_world_rot(pb["Hoof_FL"], rx=42.0 + 8.0 * c1)
    set_world_rot(pb["Leg_FR"], rx=-26.0 - 10.0 * s1, ry=5.0);  set_world_rot(pb["Hoof_FR"], rx=42.0 - 8.0 * c1)
    set_world_rot(pb["Leg_BL"], rx=22.0 - 8.0 * s1, ry=-4.0);   set_world_rot(pb["Hoof_BL"], rx=22.0)
    set_world_rot(pb["Leg_BR"], rx=22.0 + 8.0 * s1, ry=4.0);    set_world_rot(pb["Hoof_BR"], rx=22.0)

    # Serene wide rhythmic wingbeats (2 beats per cycle)
    w1 = 10.0 + 32.0 * math.sin(2.0 * a)
    w2 = 8.0 + 24.0 * math.sin(2.0 * a - 0.75)
    sw = 6.0 * math.cos(2.0 * a)
    apply_wings(pb, w1, w1, w2, w2, sweep_l=sw, sweep_r=sw)

    # Dreamy ear float & mane/tail starlight breeze
    e_fl = 8.0 + 8.0 * math.sin(2.0 * a - 0.8)
    apply_ears(pb, e_fl + 3.0 * s1, e_fl - 3.0 * s1, sweep_l=5.0, sweep_r=5.0)
    set_world_rot(pb["Mane_1"], rx=8.0 + 5.0 * math.sin(2.0 * a - 0.6), rz=5.0 * s1)
    set_world_rot(pb["Mane_2"], rx=12.0 + 7.0 * math.sin(2.0 * a - 1.1), rz=8.0 * math.sin(a - 0.5))
    set_world_rot(pb["Tail_1"], rx=14.0 + 6.0 * math.sin(2.0 * a - 0.5), rz=18.0 * s1)
    set_world_rot(pb["Tail_2"], rx=10.0 + 8.0 * math.sin(2.0 * a - 1.1), rz=22.0 * math.sin(a - 0.7))


CLIPS = [
    ("01_Idle",                  90,  pose_idle),
    ("02_Walk",                  30,  pose_walk),
    ("03_Run",                   24,  pose_run),
    ("04_Eat",                   60,  pose_eat),
    ("05_Sleep",                 90,  pose_sleep),
    ("06_HappyJump",             40,  pose_happy_jump),
    ("07_Special_MagicBlessing", 120, pose_special_magic_blessing),
    ("08_Special_HoverFloat",    60,  pose_special_hover_float),
]


def set_bezier_smooth(act):
    """Set all F-curve keys in Blender 5.x slotted action to AUTO_CLAMPED Bezier."""
    fcs = []
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                fcs.extend(cb.fcurves)
    for fc in fcs:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"
        fc.update()


def build_all():
    scn = bpy.context.scene
    scn.render.fps = FPS
    scn.render.fps_base = 1.0

    arm = bpy.data.objects["UnicornPig_Rig"]
    arm.animation_data_create()

    # Remove old temporary or previous unicorn actions & NLA tracks
    for tr in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(tr)
    arm.animation_data.action = None
    for act in list(bpy.data.actions):
        if act.name == "_StressTest" or act.name in {c[0] for c in CLIPS}:
            bpy.data.actions.remove(act)

    deform_bones = [pb for pb in arm.pose.bones if pb.bone.use_deform]

    for clip_name, n_frames, pose_fn in CLIPS:
        act = bpy.data.actions.new(clip_name)
        act.use_fake_user = True
        arm.animation_data.action = act

        # Ensure slot assigned (Blender 5.x)
        if not arm.animation_data.action_slot:
            slot = act.slots.new(id_type="OBJECT", name=arm.name)
            arm.animation_data.action_slot = slot

        # Key every 2 frames + exact start (1) and end (1 + n_frames) so loops are 100% seamless
        frames = sorted(set(list(range(1, n_frames + 1, 2)) + [1, n_frames + 1]))
        # Guarantee exact first==last evaluation: u=0.0 at both frame 1 and frame (n_frames+1)
        for f in frames:
            scn.frame_set(f)
            u = 0.0 if (f == 1 or f == n_frames + 1) else (f - 1) / float(n_frames)
            reset_pose(arm)
            pose_fn(arm.pose.bones, u)
            for pb in deform_bones:
                pb.keyframe_insert("rotation_quaternion", frame=f)
                if pb.name == "Body":
                    pb.keyframe_insert("location", frame=f)

        set_bezier_smooth(act)

        # Also add a muted NLA track so FBX/glTF exports all 8 clips cleanly & user can browse them
        tr = arm.animation_data.nla_tracks.new()
        tr.name = f"CLIP_{clip_name}"
        strip = tr.strips.new(clip_name, 1, act)
        strip.action_frame_start = 1
        strip.action_frame_end = n_frames + 1
        strip.frame_end = n_frames + 1
        tr.mute = True
        print(f"Built clip {clip_name:26s}: frames 1..{n_frames+1} ({n_frames/FPS:.2f}s @ {FPS}fps)")

    # Set active action to 07_Special_MagicBlessing (frames 1..120) so playback showcases Special right away!
    hero_act = bpy.data.actions["07_Special_MagicBlessing"]
    arm.animation_data.action = hero_act
    if hero_act.slots:
        arm.animation_data.action_slot = hero_act.slots[0]
    scn.frame_start = 1
    scn.frame_end = 120
    scn.frame_set(1)
    print("Active preview action set to: 07_Special_MagicBlessing (1..120 @ 30fps)")


if __name__ == "__main__":
    build_all()
