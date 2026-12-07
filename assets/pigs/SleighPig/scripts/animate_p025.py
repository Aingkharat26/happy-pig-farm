"""Author the 7 P025 clips on P025_Rig (30 FPS, in place, rigid bones, no scale) + markers.

Every bone gets a delta D_b = rotation about its rest head + translation, both in armature
rest coordinates, composed parent-first (pose_b = D_root ... D_parent D_b M_b).
Blender:  matrix_basis = M_b^-1 D_b M_b
Roblox:   Bone.Transform = F_b^-1 (A D_b A^-1) F_b   (F_b = bone rest frame, A = axis map)
so the JSON stores D_b (quat + translation column) and the Studio installer converts.

Run live: python blender_live.py animate_p025.py
"""
import os
import json
import math
import bpy
from mathutils import Vector, Quaternion, Matrix

PROJ = r"D:\ModelPigHappyPigFarm\P025_SleighPig"
FPS = 30
LIFT = 0.50          # flight height (studs) of the Motion bone in sleigh form
PULL_BACK, PULL_FWD, PULL_UP = 1.00, 1.35, 0.12   # sleigh form: sleigh slides back, pig flies in front pulling it (match build_p025.py)
FLY_T = 1.2          # Sleigh_Fly loop length (s); the pulling gallop uses the same period so the loop is seamless
TAU = 2 * math.pi
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def Q(axis, deg):
    return Quaternion(axis, math.radians(deg))


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def seg(x, a, b):
    """0..1 progress of x inside [a, b], smoothed."""
    return smooth((x - a) / (b - a)) if b > a else float(x >= b)


def back_out(x, k=1.7):
    x = min(1.0, max(0.0, x))
    x -= 1
    return 1 + x * x * ((k + 1) * x + k)


def lin(x, a, b):
    return min(1.0, max(0.0, (x - a) / (b - a)))


class Pose(dict):
    """bone -> [Quaternion, Vector]; add() composes rotation and sums translation."""

    def add(self, bone, q=None, t=None, w=1.0):
        if w <= 1e-6:
            return
        cur = self.setdefault(bone, [Quaternion(), Vector()])
        if q is not None:
            qq = Quaternion().slerp(q, w) if w < 1.0 else q
            cur[0] = cur[0] @ qq
        if t is not None:
            cur[1] = cur[1] + Vector(t) * w


EARS = (("Ear_L", 1), ("Ear_R", -1))


# ------------------------------------------------------------------ overlays
def ov_idle(P, t, w):
    a = TAU * t / 2.0
    P.add("BodyCore", Q(X, 1.2 * math.sin(a)), (0, 0, 0.014 * math.sin(a)), w)
    P.add("Head", Q(Z, 5 * math.sin(a)) @ Q(X, 2.5 * math.sin(2 * a)), None, w)
    for e, s in EARS:
        P.add(e, Q(Y, s * (5 * math.sin(a + 0.6))), None, w)
    P.add("Tail1", Q(Z, 16 * math.sin(2 * a)), None, w)
    P.add("Tail2", Q(Z, 12 * math.sin(2 * a - 0.8)), None, w)
    P.add("Hat", Q(Y, 2 * math.sin(a + 0.4)), None, w)
    P.add("HatTip", Q(X, 6 * math.sin(a + 0.9)) @ Q(Z, 5 * math.sin(a + 1.4)), None, w)
    P.add("ScarfTail", Q(X, 6 * math.sin(a + 0.5)), None, w)
    P.add("Backpack", None, (0, 0, 0.006 * math.sin(a + 0.3)), w)
    P.add("Presents", Q(Y, 2 * math.sin(a + 0.8)), None, w)
    P.add("Mouth", Q(X, 5 * (0.5 - 0.5 * math.cos(a))), None, w)
    P.add("Snout", Q(Z, 3 * math.sin(2 * a)), None, w)
    # blink around t = 1.35 s
    b = max(0.0, 1 - abs(((t % 2.0) - 1.35) / 0.09))
    blink(P, smooth(b) * w)


def blink(P, b):
    for s in ("L", "R"):
        P.add(f"Eye_{s}", None, (0, 0.065, 0), b)
        P.add(f"EyeBlink_{s}", None, (0, -0.045, 0), b)


def ov_run(P, t, w):
    a = TAU * t / 0.8
    for leg, ph in (("FL", 0), ("BR", 0), ("FR", math.pi), ("BL", math.pi)):
        s = math.sin(a + ph)
        P.add(f"Leg_{leg}", Q(X, 34 * s), (0, 0, 0.045 * max(0.0, math.cos(a + ph))), w)
        P.add(f"Hoof_{leg}", Q(X, -28 * max(0.0, math.cos(a + ph))), None, w)
    P.add("BodyCore", Q(X, 4 + 2.5 * math.sin(2 * a)) @ Q(Y, 3 * math.sin(a)), (0, 0, 0.045 * (0.5 - 0.5 * math.cos(2 * a))), w)
    P.add("Head", Q(X, -5 * math.sin(2 * a + 0.7)) @ Q(Z, 3 * math.sin(a)), None, w)
    for e, s in EARS:
        P.add(e, Q(Y, s * (12 + 14 * math.sin(2 * a + 1.0))) @ Q(Z, -s * 12), None, w)
    P.add("Tail1", Q(Z, 26 * math.sin(2 * a)), None, w)
    P.add("Tail2", Q(Z, 18 * math.sin(2 * a - 0.9)), None, w)
    P.add("Backpack", Q(X, 3 * math.sin(2 * a - 0.8)), (0, 0, 0.025 * math.sin(2 * a - 0.8)), w)
    P.add("Presents", Q(Y, 5 * math.sin(a)), (0, 0, 0.035 * max(0.0, math.sin(2 * a - 1.2))), w)
    P.add("Hat", Q(X, -3 * math.sin(2 * a - 0.5)), None, w)
    P.add("HatTip", Q(X, 10 + 9 * math.sin(2 * a - 1.0)), None, w)
    P.add("ScarfTail", Q(X, 38 + 12 * math.sin(2 * a)) @ Q(Z, 6 * math.sin(a)), None, w)
    P.add("Mouth", Q(X, 9), None, w)


def ov_air(P, t, w, period=1.0):
    a = TAU * t / period
    b = 2 * a                       # two strides per second
    for leg, ph in (("FL", 0.0), ("FR", 0.45), ("BL", math.pi), ("BR", math.pi + 0.45)):
        s = math.sin(b + ph)
        P.add(f"Leg_{leg}", Q(X, 42 * s), None, w)
        P.add(f"Hoof_{leg}", Q(X, -35 * max(0.0, math.cos(b + ph))), None, w)
    P.add("BodyCore", Q(X, 4 * math.sin(b)), (0, 0, 0.03 * math.sin(b)), w)
    P.add("Head", Q(X, -3 * math.sin(b + 0.8)) @ Q(Z, 4 * math.sin(a)), None, w)
    for e, s in EARS:
        P.add(e, Q(Y, s * (26 + 14 * math.sin(b + 1.0))) @ Q(Z, -s * 18), None, w)
    P.add("Tail1", Q(Z, 30 * math.sin(b)), None, w)
    P.add("Tail2", Q(Z, 20 * math.sin(b - 0.9)), None, w)
    P.add("Backpack", None, (0, 0, 0.02 * math.sin(b - 0.8)), w)
    P.add("Presents", Q(Y, 6 * math.sin(a)), (0, 0, 0.03 * max(0.0, math.sin(b - 1.2))), w)
    P.add("HatTip", Q(X, 22 + 10 * math.sin(b - 1.0)), None, w)
    P.add("ScarfTail", Q(X, 60 + 14 * math.sin(3 * a)) @ Q(Z, 8 * math.sin(a)), None, w)
    P.add("Mouth", Q(X, 12), None, w)


def ov_fly(P, t, w):
    a = TAU * t / 1.2
    """sleigh-side flight motion (the pig in front runs ov_air with period FLY_T)."""
    P.add("Motion", Q(X, -2 + 2 * math.sin(a + 0.9)) @ Q(Y, 2.5 * math.sin(a)) @ Q(Z, 1.5 * math.sin(a + 0.3)),
          (0, 0, 0.08 * math.sin(a)), w)
    P.add("SleighForm", Q(X, 2.5 * math.sin(a - 0.6)) @ Q(Y, 2 * math.sin(a - 0.5)), (0, 0, 0.03 * math.sin(a - 0.8)), w)
    for s in ("L", "R"):
        P.add(f"Lantern_{s}", Q(X, 10 + 7 * math.sin(a + 0.7)) @ Q(Y, 4 * math.sin(a)), None, w)
    P.add("Presents", Q(Y, 4 * math.sin(2 * a)), (0, 0, 0.045 * max(0.0, math.sin(2 * a))), w)
    P.add("SleighPresents", Q(Y, 3 * math.sin(2 * a + 1.0)), (0, 0, 0.03 * max(0.0, math.sin(2 * a + 1.0))), w)
    P.add("Seat", None, (0, 0, 0.01 * math.sin(2 * a)), w)


def st_pull(P, k, hop=0.0):
    """k: 0 pig and sleigh share the centre .. 1 flight layout (sleigh slid back, pig in front pulling the reins)."""
    if k <= 0 and hop <= 0:
        return
    P.add("SleighForm", None, (0, PULL_BACK * k, 0))
    P.add("PigForm", None, (0, -PULL_FWD * k, PULL_UP * k + 0.35 * hop))


# ------------------------------------------------------------------ structure
def st_seat(P, p, hop=0.0):
    """p: 0 standing pig .. 1 pig seated in the sleigh (legs tucked, presents moved to the back)."""
    if p <= 0 and hop <= 0:
        return
    P.add("PigForm", None, (0, 0, 0.24 * p + 0.35 * hop))
    for leg, s in (("FL", 1), ("FR", 1), ("BL", -1), ("BR", -1)):
        P.add(f"Leg_{leg}", Q(X, s * 78 * p), (0, 0, 0.05 * p))
        P.add(f"Hoof_{leg}", Q(X, -s * 25 * p))
    P.add("Tail1", Q(X, 25 * p))


def st_presents(P, m, arc=True):
    """m: 0 presents on the backpack .. 1 presents on top of the sleigh's gift stack."""
    if m <= 0:
        return
    P.add("Presents", Q(Y, 12 * math.sin(math.pi * m)) @ Q(X, 25 * math.sin(math.pi * m)),
          (0, 0.74 * m, -0.50 * m + (0.40 * math.sin(math.pi * m) if arc else 0.0)))


def st_sleigh(P, u):
    """u: 0 collapsed (sleigh parts folded flat around the pig) .. 1 fully assembled, staggered."""
    if u >= 1.0:
        return
    k = lambda a, b: 1.0 - back_out(lin(u, a, b), 1.4)
    r = k(0.00, 0.55)
    P.add("Runner_L", Q(Y, -40 * r), (0.30 * r, 0, 0.28 * r))
    P.add("Runner_R", Q(Y, 40 * r), (-0.30 * r, 0, 0.28 * r))
    pn = k(0.08, 0.68)
    P.add("Panel_L", Q(Y, 86 * pn), (0, 0, -0.05 * pn))
    P.add("Panel_R", Q(Y, -86 * pn), (0, 0, -0.05 * pn))
    fb = k(0.22, 0.80)
    P.add("SleighFront", Q(X, -88 * fb))
    P.add("SleighBack", Q(X, 88 * fb), (0, -0.25 * fb, 0))
    body = k(0.0, 0.6)
    P.add("SleighBody", None, (0, 0, -0.08 * body))
    P.add("Seat", None, (0, 0, -0.22 * k(0.32, 0.86)))
    P.add("SleighPresents", Q(Z, -40 * k(0.45, 1.0)), (0, 0, -0.42 * k(0.45, 1.0)))
    ln = k(0.55, 1.0)
    for s in ("L", "R"):
        P.add(f"Lantern_{s}", Q(X, -70 * ln), (0, 0.10 * ln, -0.10 * ln))


def st_rings(P, r, spin):
    """r: 0..1 path of the two magic rings (crossing at 0.5); spin in turns."""
    c = 1.0 - 2.0 * r                       # +1 .. -1
    n1 = Vector((0.22, 0.12, 1.0)).normalized()
    n2 = Vector((-0.28, -0.18, 1.0)).normalized()
    P.add("Ring_1", Quaternion(n1, TAU * spin) @ Q(X, 12 * math.sin(TAU * spin * 0.5)), (0, 0, -0.62 * c + 0.12))
    P.add("Ring_2", Quaternion(n2, -TAU * spin) @ Q(Y, 10 * math.sin(TAU * spin * 0.5)), (0, 0, 0.62 * c - 0.12))


def ring_rest(P):
    """pig-form clips keep the hidden sleigh folded and the hidden rings parked (matches Transform_ToSleigh f0)."""
    st_rings(P, 0.0, 0.0)
    st_sleigh(P, 0.0)


# ------------------------------------------------------------------ clips
def clip_idle(f, n):
    P = Pose()
    ov_idle(P, f / FPS, 1.0)
    ring_rest(P)
    return P


def clip_run(f, n):
    P = Pose()
    ov_run(P, f / FPS, 1.0)
    ring_rest(P)
    return P


def clip_air(f, n):
    P = Pose()
    t = f / FPS
    P.add("Motion", Q(X, 5), (0, 0, 0.40 + 0.06 * math.sin(TAU * t)))
    ov_air(P, t, 1.0)
    ring_rest(P)
    return P


def clip_to_sleigh(f, n=36, t_idle=0.0):
    """0-12 charge, 12 swap (glow peak), 12-30 assemble, 30-36 complete (settle into Sleigh_Fly f0)."""
    P = Pose()
    t = f / FPS
    ov_idle(P, t_idle + t, 1.0 - seg(f, 0, 12))
    c = math.sin(math.pi * lin(f, 0, 13)) * (1.0 - lin(f, 11, 13))      # crouch, released at the swap
    P.add("BodyCore", Q(X, -6 * c), (0, 0.03 * c, -0.07 * c))
    P.add("Head", Q(X, -8 * c))
    for e, s in EARS:
        P.add(e, Q(Y, s * 22 * seg(f, 2, 12)))
    hop = math.sin(math.pi * lin(f, 12, 26)) if f > 12 else 0.0
    st_pull(P, seg(f, 12, 28), 0.6 * hop)     # pig leaps to the front, the sleigh assembles behind it
    st_sleigh(P, lin(f, 12, 30))
    lift = LIFT * seg(f, 16, 36)
    P.add("Motion", None, (0, 0, lift))
    ov_air(P, (f - 36) / FPS, seg(f, 16, 30), FLY_T)
    ov_fly(P, (f - 36) / FPS, seg(f, 24, 36))
    # magic rings: rise/fall and cross at the swap, spin hard, slow down
    r = 0.5 * lin(f, 0, 12) + 0.5 * lin(f, 12, 36)
    spin = 1.6 * smooth(lin(f, 0, 36) ** 0.7)
    st_rings(P, r, spin)
    return P


def clip_fly(f, n=36):
    P = Pose()
    t = f / FPS
    st_pull(P, 1.0)
    P.add("Motion", None, (0, 0, LIFT))
    ov_air(P, t, 1.0, FLY_T)
    ov_fly(P, t, 1.0)
    st_rings(P, 1.0, 1.6)
    return P


def clip_to_pig(f, n=18):
    """0-6 reverse (sleigh folds away, glow), 6 swap, 6-12 pig unfolds, 12-18 air-run landing into Pig_Idle f0."""
    P = Pose()
    t = f / FPS
    ov_fly(P, t, 1.0 - seg(f, 0, 8))
    st_sleigh(P, 1.0 - seg(f, 0, 6))
    st_pull(P, 1.0 - seg(f, 0, 10))            # pig and sleigh slide back to the centre while the sleigh folds
    lift = LIFT * (1.0 - seg(f, 4, 18))
    P.add("Motion", None, (0, 0, lift))
    ov_air(P, t, 1.0 - seg(f, 14, 18), FLY_T)  # keeps galloping, lands into Pig_Idle
    ov_idle(P, (f - n) / FPS, seg(f, 14, 18))
    land = math.sin(math.pi * lin(f, 15, 18)) if f > 15 else 0.0
    P.add("BodyCore", None, (0, 0, -0.04 * land))
    r = 1.0 - (0.5 * lin(f, 0, 6) + 0.5 * lin(f, 6, 12))
    spin = 1.6 + 1.4 * smooth(lin(f, 0, 12))
    st_rings(P, r, spin)
    return P


def clip_full(f, n=96):
    if f < 6:
        return clip_idle(f, 60)
    if f < 42:
        return clip_to_sleigh(f - 6, 36, t_idle=6 / FPS)
    if f < 78:
        return clip_fly(f - 42, 36)
    return clip_to_pig(f - 78, 18)


CLIPS = [
    # name, last frame, loop, fn, markers(frame)
    ("Pig_Idle", 60, True, clip_idle, []),
    ("Pig_Run", 24, True, clip_run, []),
    ("Pig_AirRun", 30, True, clip_air, []),
    ("Transform_ToSleigh", 36, False, clip_to_sleigh, [("TransformStart", 0), ("SwapToSleigh", 12), ("FlightStart", 36), ("TransformEnd", 36)]),
    ("Sleigh_Fly", 36, True, clip_fly, []),
    ("Transform_ToPig", 18, False, clip_to_pig, [("TransformBack", 0), ("SwapToPig", 6), ("TransformEnd", 12)]),
    ("Full_Transform_Loop", 96, True, clip_full, [("TransformStart", 6), ("SwapToSleigh", 18), ("FlightStart", 42),
                                                 ("TransformBack", 78), ("SwapToPig", 84), ("TransformEnd", 90)]),
]
# which form is visible per clip (form state at frame 0) -- the runtime swaps on markers
START_FORM = {"Pig_Idle": "Pig", "Pig_Run": "Pig", "Pig_AirRun": "Pig", "Transform_ToSleigh": "Pig",
              "Sleigh_Fly": "Sleigh", "Transform_ToPig": "Sleigh", "Full_Transform_Loop": "Pig"}


def delta_matrix(head, q, t):
    return Matrix.Translation(head + t) @ q.to_matrix().to_4x4() @ Matrix.Translation(-head)


def run():
    rig = bpy.data.objects["P025_Rig"]
    bones = [b.name for b in rig.data.bones]
    rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    heads = {b.name: b.head_local.copy() for b in rig.data.bones}
    rig.animation_data_create()
    rig.animation_data.action = None
    for tr in list(rig.animation_data.nla_tracks):
        rig.animation_data.nla_tracks.remove(tr)
    for name, *_ in CLIPS:
        if name in bpy.data.actions:
            bpy.data.actions.remove(bpy.data.actions[name])
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.render.fps_base = 1.0

    out = {"fps": FPS, "lift": LIFT, "bones": {}, "clips": {}}
    for b in rig.data.bones:
        out["bones"][b.name] = {"parent": b.parent.name if b.parent else None, "head": [round(v, 5) for v in b.head_local],
                                "tail": [round(v, 5) for v in b.tail_local], "deform": b.use_deform}
    summary = []
    for name, last, loop, fn, markers in CLIPS:
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        act.use_frame_range = True
        act.frame_range = (0.0, float(last))
        act.use_cyclic = loop
        slot = act.slots.new(id_type="OBJECT", name=rig.name)
        rig.animation_data.action = act
        rig.animation_data.action_slot = slot
        for mname, mf in markers:
            act.pose_markers.new(mname).frame = mf
        frames = []
        prev = {}
        for f in range(last + 1):
            P = fn(0 if (loop and f == last) else f, last)
            row = {}
            for bn in bones:
                q, t = P.get(bn, [Quaternion(), Vector()])
                q = q.normalized()
                if bn in prev and prev[bn].dot(q) < 0:
                    q = -q
                prev[bn] = q
                D = delta_matrix(heads[bn], q, t)
                pb = rig.pose.bones[bn]
                pb.rotation_mode = "QUATERNION"
                pb.matrix_basis = rest[bn].inverted() @ D @ rest[bn]
                pb.scale = (1, 1, 1)
                pb.keyframe_insert("location", frame=f)
                pb.keyframe_insert("rotation_quaternion", frame=f)
                tc = D.to_translation()
                row[bn] = [round(q.w, 5), round(q.x, 5), round(q.y, 5), round(q.z, 5), round(tc.x, 5), round(tc.y, 5), round(tc.z, 5)]
            frames.append(row)
        # linear interpolation keeps baked 30 FPS motion exact
        try:
            fcs = [fc for bag in (cb for lay in act.layers for st in lay.strips for cb in st.channelbags) for fc in bag.fcurves]
        except AttributeError:
            fcs = list(getattr(act, "fcurves", []))
        for fc in fcs:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
        moving = [bn for bn in bones if any(abs(fr[bn][0] - 1) > 1e-5 or any(abs(v) > 1e-5 for v in fr[bn][1:4]) or
                                                 Vector(fr[bn][4:]).length > 1e-5 for fr in frames)]
        out["clips"][name] = {
            "length": last / FPS, "loop": loop, "start_form": START_FORM[name],
            "markers": [[m, round(mf / FPS, 4)] for m, mf in markers],
            "bones": moving,
            "frames": [[round(i / FPS, 4), [fr[bn] for bn in moving]] for i, fr in enumerate(frames)],
        }
        tr = rig.animation_data.nla_tracks.new()
        tr.name = name
        st = tr.strips.new(name, 0, act)
        st.action_slot = slot
        tr.mute = True
        summary.append({"clip": name, "frames": last + 1, "sec": round(last / FPS, 2), "loop": loop, "moving_bones": len(moving)})

    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    sc.frame_start, sc.frame_end = 0, 96
    sc.frame_set(0)
    with open(os.path.join(PROJ, "P025_Clips.json"), "w", encoding="utf-8") as fp:
        json.dump(out, fp, separators=(",", ":"))
    return {"ok": True, "clips": summary}


if __name__ == "__main__":
    print(json.dumps(run()))
