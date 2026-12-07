"""P025 Christmas Magic Sleigh Pig - model + rig, built live in the open Blender (via blender_live.py).

Front = -Y, up = +Z, ground Z = 0, 1 m = 1 Roblox stud (same as P023).
Meshes: P025_PigForm (pig + hat, goggles, scarf, backpack, presents)
        P025_SleighForm (sleigh body, panels, runners, lanterns, seat, presents)
        P025_FX_Rings  (two golden magic rings, shown only while transforming)
One armature P025_Rig, shared Root -> Motion -> PigForm / SleighForm / FX, plus VFX attachment bones.
"""
import os
import sys
import math
import json
import importlib
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

PROJ = r"D:\ModelPigHappyPigFarm\P025_SleighPig"
sys.path.insert(0, os.path.join(PROJ, "scripts"))
import p025_lib as L
importlib.reload(L)
from p025_lib import (SuperEllipsoid, ellipsoid, box, loft, ring_xy, ring_xz, tube, torus, crystal,
                      prism_profile, shell, bvh_of, hit, smoothstep, finalize)

NAME = "P025_SleighPig"
D = math.radians
PULL_BACK, PULL_FWD, PULL_UP = 1.00, 1.35, 0.12   # sleigh-form layout: sleigh back, pig forward/up (see animate_p025.py)
BONES = {}      # name -> (head, tail, parent, deform)


def bone(name, h, t, parent=None, deform=True):
    BONES[name] = (Vector(h), Vector(t), parent, deform)


def clear_previous():
    col = bpy.data.collections.get(NAME)
    if col:
        for ob in list(col.all_objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        for ch in list(col.children_recursive):
            bpy.data.collections.remove(ch)
        bpy.data.collections.remove(col)
    for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.actions):
        for d in list(coll):
            if d.name.startswith("P025") and d.users == 0:
                coll.remove(d)


def flake(prefix, center, u, v, arm, rad, form, bone_name):
    """Six-point flat snowflake in the plane spanned by u, v (3 crossing prisms)."""
    for k in range(3):
        a = math.pi * k / 3
        d = (u * math.cos(a) + v * math.sin(a)).normalized()
        finalize(crystal(f"{prefix}_{k}", center - d * arm, d, 2 * arm, rad, sides=4, tip=0.18, under=0.0), "FUR", bone_name, form, smooth=False, band="top")


def present(prefix, center, s, rotz, box_tile, ribbon_tile, bone_name, form):
    R = Euler((0, 0, D(rotz))).to_quaternion()
    c = Vector(center)
    finalize(box(f"{prefix}_Box", c, (s, s, s), R), box_tile, bone_name, form, bevel=0.014)
    finalize(box(f"{prefix}_RibA", c, (s + 0.012, 0.05, s + 0.012), R), ribbon_tile, bone_name, form, bevel=0.006)
    finalize(box(f"{prefix}_RibB", c, (0.05, s + 0.012, s + 0.012), R), ribbon_tile, bone_name, form, bevel=0.006)
    top = c + Vector((0, 0, s / 2 + 0.02))
    for j, sx in enumerate((-1, 1)):
        bow_c = top + R @ Vector((sx * 0.045, 0, 0.012))
        finalize(ellipsoid(f"{prefix}_Bow{j}", bow_c, (0.05, 0.022, 0.032), 12, 6, R @ Euler((0, D(sx * 25), 0)).to_quaternion()), ribbon_tile, bone_name, form)


def run():
    clear_previous()
    BONES.clear()
    L.S["cell"].clear()
    sc = bpy.context.scene
    sc.render.fps = 30
    root = bpy.data.collections.new(NAME)
    sc.collection.children.link(root)
    L.S["col"] = bpy.data.collections.new("P025_Parts")
    root.children.link(L.S["col"])
    L.build_material(os.path.join(PROJ, "textures"))

    # =========================================================== PIG FORM
    BODY = SuperEllipsoid((0, 0.12, 0.60), (0.50, 0.60, 0.42), 2.2)
    HEAD = SuperEllipsoid((0, -0.42, 1.12), (0.62, 0.55, 0.56), 2.0,
                          lambda q, n: Vector((q.x * (1 + 0.07 * max(0.0, -n.z)), q.y, q.z)))
    body = BODY.mesh("P025_Body", 32, 16)
    head = HEAD.mesh("P025_Head", 36, 20)
    bh, bb = bvh_of(head), bvh_of(body)
    hs = lambda t, f, o: HEAD.point(t, f, o)
    bs = lambda t, f, o: BODY.point(t, f, o)

    # snout / nostrils / mouth
    sl, _ = hit(bh, (0, -3, 1.0), (0, 1, 0))
    ys = sl.y
    finalize(loft("P025_Snout", [ring_xz((0, ys + 0.08, 1.0), 0.20, 0.155, 18), ring_xz((0, ys - 0.09, 1.0), 0.225, 0.17, 18),
                                 ring_xz((0, ys - 0.17, 1.0), 0.21, 0.16, 18), ring_xz((0, ys - 0.205, 1.0), 0.17, 0.13, 18),
                                 ring_xz((0, ys - 0.22, 1.0), 0.10, 0.075, 18)]), "SKIN", "Snout")
    sf = ys - 0.22
    for side, s in (("L", -1), ("R", 1)):
        finalize(ellipsoid(f"P025_Nostril_{side}", (s * 0.065, sf + 0.006, 1.005), (0.032, 0.014, 0.05), 12, 6), "DARK", "Snout")
    ml, mn = hit(bh, (0, -3, 0.75), (0, 1, 0))
    mq = Vector((0, -1, 0)).rotation_difference(mn)
    finalize(ellipsoid("P025_Mouth", ml - mn * 0.012, (0.12, 0.035, 0.07), 18, 8, mq), "RED", "Mouth", band="bottom")
    finalize(ellipsoid("P025_Tongue", ml - mn * 0.004 + Vector((0, 0, -0.03)), (0.065, 0.025, 0.032), 12, 6, mq), "SKIN", "Mouth", band="bottom")
    bone("Mouth", ml + mn * -0.05, ml + mn * 0.1, "Head")

    # eyes (open eye + hidden happy-closed arc for blinks), highlights, blush
    for side, s in (("L", -1), ("R", 1)):
        el, en = hit(bh, (s * 0.26, -3, 1.20), (0, 1, 0))
        q = Vector((0, -1, 0)).rotation_difference(en)
        R = q.to_matrix()
        ec = el - en * 0.012
        finalize(ellipsoid(f"P025_Eye_{side}", ec, (0.10, 0.05, 0.12), 20, 10, q), "DARK", f"Eye_{side}")
        for j, (hx, hz, hr) in enumerate(((-0.032, 0.045, 0.030), (0.038, -0.030, 0.014))):
            hy = -0.05 * math.sqrt(max(0.0, 1 - (hx / 0.10) ** 2 - (hz / 0.12) ** 2))
            finalize(ellipsoid(f"P025_EyeShine_{side}{j}", ec + R @ Vector((hx, hy, hz)), (hr, hr * 0.6, hr), 10, 6, q), "FUR", f"Eye_{side}", band="top")
        arc = [ec + R @ Vector((x, 0.04, -0.015 + (0.075 ** 2 - x * x) * 5.0)) for x in [-0.075 + 0.15 * i / 8 for i in range(9)]]
        finalize(tube(f"P025_EyeClosed_{side}", arc, 0.016, 8), "DARK", f"EyeBlink_{side}")
        bone(f"Eye_{side}", ec, ec - en * 0.12, "Head")
        bone(f"EyeBlink_{side}", ec + en * 0.02, ec - en * 0.10, "Head")
        bl, bn = hit(bh, (s * 0.42, -3, 0.98), (0, 1, 0))
        finalize(ellipsoid(f"P025_Blush_{side}", bl - bn * 0.004, (0.09, 0.016, 0.058), 14, 6, Vector((0, -1, 0)).rotation_difference(bn)), "SKIN", "Head", band="bottom")

    # floppy pink ears coming out of the cap
    for side, s in (("L", -1), ("R", 1)):
        base = hs(-0.05, D(90 - s * 52), -0.04)
        M = Matrix.Translation(base) @ Euler((D(-10), D(s * 78), D(s * -12)), "XYZ").to_matrix().to_4x4()
        prof = [(0.00, 0.13, 0.06), (0.12, 0.15, 0.055), (0.24, 0.12, 0.045), (0.33, 0.06, 0.03), (0.38, 0.012, 0.01)]
        rings = []
        for z, rx, ry in prof:
            droop = Matrix.Rotation(D(-28) * (z / 0.38), 4, "X")
            rings.append([M @ (droop @ p) for p in ring_xy((0, 0, z), rx, ry, 14)])
        finalize(loft(f"P025_Ear_{side}", rings), "SKIN", f"Ear_{side}")
        tip = M @ (Matrix.Rotation(D(-28), 4, "X") @ Vector((0, 0, 0.38)))
        bone(f"Ear_{side}", base, tip, "Head")

    # brown aviator cap + white fur trim + earflaps
    cap, rim = shell("P025_Cap", hs, -0.50, 0.95, D(12), D(168), 11, 15, 0.010, 0.05)
    finalize(cap, "LEATHER", "Head", bevel=0.01)
    finalize(tube("P025_CapFur", rim, 0.052, 8, closed=True), "FUR", "Head")
    for side, (f0, f1) in (("R", (-38, 7)), ("L", (173, 218))):
        flap, frim = L.oval_patch(f"P025_Flap_{side}", hs, -0.02, D((f0 + f1) / 2 + (4 if side == "R" else -4)), 0.22, D(27), 4, 22, 0.013, 0.04)
        finalize(flap, "LEATHER", "Head", bevel=0.008)
        finalize(tube(f"P025_FlapFur_{side}", frim, 0.028, 8, closed=True), "FUR", "Head")

    # goggles: gold frames, blue lenses, bridge, strap
    gcs = []
    for side, s in (("L", -1), ("R", 1)):
        gc = hs(-0.40, D(90 - s * 21), 0.085)
        gn = (gc - HEAD.c).normalized()
        gcs.append(gc)
        finalize(torus(f"P025_GoggleRim_{side}", gc, 0.115, 0.034, gn, 24, 8), "GOLD", "Goggles")
        finalize(ellipsoid(f"P025_GoggleLens_{side}", gc - gn * 0.01, (0.105, 0.105, 0.03), 18, 8, Vector((0, 0, 1)).rotation_difference(gn)), "GLOW", "Goggles", band="bottom")
    finalize(tube("P025_GoggleBridge", [gcs[0] + Vector((0.11, 0, 0)), (gcs[0] + gcs[1]) / 2 + Vector((0, 0, 0.03)), gcs[1] - Vector((0.11, 0, 0))], 0.022, 8), "GOLD", "Goggles")
    strap = [hs(-0.30, D(f), 0.062) for f in range(16, 60, 4)]
    finalize(tube("P025_GoggleStrap_R", strap, 0.03, 8, aspect=1.0), "LEATHER", "Goggles", band="bottom")
    strap = [hs(-0.30, D(f), 0.062) for f in range(120, 166, 4)]
    finalize(tube("P025_GoggleStrap_L", strap, 0.03, 8), "LEATHER", "Goggles", band="bottom")
    gmid = (gcs[0] + gcs[1]) / 2
    bone("Goggles", gmid - Vector((0, -0.05, 0.05)), gmid + Vector((0, 0, 0.2)), "Head")

    # red Santa hat on top (two bones), fur band, pompom
    hp = [Vector(p) for p in ((0, -0.34, 1.60), (0, -0.29, 1.86), (0, -0.13, 2.05), (0, 0.12, 2.10), (0, 0.33, 1.99))]
    hr = [0.31, 0.24, 0.15, 0.075, 0.03]
    dense = L.catmull(hp, per=6)
    rad = []
    for i in range(len(hp) - 1):
        for k in range(6):
            u = k / 6
            rad.append(hr[i] * (1 - u) + hr[i + 1] * u)
    rad.append(hr[-1])
    finalize(tube("P025_SantaHat", dense, rad, 20, axis_fn=lambda i, t: Vector((1, 0, 0)), aspect=1.18), "RED", None,
             weights=lambda co: {"HatTip": smoothstep(1.90, 2.04, co.z) if co.y < 0.0 else 1.0, "Hat": 1 - (smoothstep(1.90, 2.04, co.z) if co.y < 0.0 else 1.0)})
    t0 = (hp[1] - hp[0]).normalized()
    a = Vector((1, 0, 0)); b = t0.cross(a).normalized()
    band_pts = [hp[0] + Vector((0, 0, 0.02)) + a * (0.37 * math.cos(2 * math.pi * k / 28)) + b * (0.31 * math.sin(2 * math.pi * k / 28)) for k in range(28)]
    finalize(tube("P025_HatFur", band_pts, 0.075, 10, closed=True), "FUR", "Hat")
    finalize(ellipsoid("P025_Pompom", hp[-1] + Vector((0, 0.02, -0.04)), (0.11, 0.11, 0.11), 16, 8), "FUR", "HatTip")
    bone("Hat", hp[0], hp[2], "Head")
    bone("HatTip", hp[2], hp[-1], "Hat")

    # red scarf (conforms to the neck) with white snowflakes and gold bells + hanging tail
    sc_c = Vector((0, -0.18, 0.84))
    nrm = Vector((0, -0.72, 0.69)).normalized()
    su = Vector((1, 0, 0)); sv = nrm.cross(su).normalized()
    ring_pts, NS = [], 40
    for k in range(NS):
        ang = 2 * math.pi * k / NS
        d = (su * math.cos(ang) + sv * math.sin(ang)).normalized()
        ds = [bv.ray_cast(sc_c, d)[3] for bv in (bh, bb)]
        ds = [x for x in ds if x is not None]
        ring_pts.append(sc_c + d * (max(ds) + 0.035))
    finalize(tube("P025_Scarf", ring_pts, 0.07, 12, closed=True, axis_fn=lambda i, t: nrm, aspect=1.45), "RED", "Scarf")
    for k, ang in enumerate((20, 55, 125, 160, 200, 340)):
        i = int(round(ang / 360 * NS)) % NS
        p = ring_pts[i]
        radial = (p - sc_c).normalized()
        tan = (ring_pts[(i + 1) % NS] - ring_pts[i - 1]).normalized()
        flake(f"P025_ScarfFlake{k}", p + radial * 0.066, tan, nrm, 0.045, 0.011, "Pig", "Scarf")
    low = min(range(NS), key=lambda i: (ring_pts[i] - sc_c).normalized().dot(sv))   # lowest-front point
    for j, off in enumerate((-4, 0, 4)):
        p = ring_pts[(low + off) % NS]
        bc = p + Vector((0, -0.05, -0.085))
        finalize(ellipsoid(f"P025_Bell{j}", bc, (0.052, 0.05, 0.056), 14, 8), "GOLD", "Scarf")
        finalize(ellipsoid(f"P025_BellSlit{j}", bc + Vector((0, -0.045, -0.02)), (0.028, 0.012, 0.009), 10, 6), "DARK", "Scarf")
    knot = ring_pts[(low + 7) % NS] + Vector((0, -0.04, 0))
    tail_pts = [knot + Vector((0.01 * i, -0.025 * i, -0.09 * i)) for i in range(5)]
    for i, p in enumerate(tail_pts):
        try:
            loc, _ = hit(bb, (p.x, -3, p.z), (0, 1, 0))
            if p.y > loc.y - 0.06:
                p.y = loc.y - 0.06
        except RuntimeError:
            pass
    tr = L.tube_rings(tail_pts, [0.06, 0.065, 0.068, 0.07, 0.072], 10, axis_fn=lambda i, t: Vector((1, 0, 0)), aspect=1.5)
    for r in tr:
        cc = sum(r, Vector()) / len(r)
        for p in r:
            p.y = cc.y + (p.y - cc.y) * 0.35
    finalize(loft("P025_ScarfTail", tr), "RED", "ScarfTail")
    flake("P025_ScarfTailFlake", tail_pts[3] + Vector((0, -0.032, 0)), Vector((1, 0, 0)), Vector((0, 0, 1)), 0.04, 0.01, "Pig", "ScarfTail")
    bone("Scarf", sc_c, sc_c + nrm * 0.25, "BodyCore")
    bone("ScarfTail", knot, tail_pts[-1], "Scarf")

    # backpack, flap, buckle, straps, presents
    finalize(ellipsoid("P025_Backpack", (0, 0.40, 1.04), (0.30, 0.21, 0.25), 20, 10, p=3.5), "LEATHER", "Backpack")
    finalize(ellipsoid("P025_BackpackFlap", (0, 0.585, 1.13), (0.25, 0.045, 0.15), 16, 8, p=3.5), "LEATHER", "Backpack", band="bottom")
    finalize(box("P025_Buckle", (0, 0.632, 1.06), (0.07, 0.02, 0.06)), "GOLD", "Backpack", bevel=0.008)
    for side, s in (("L", -1), ("R", 1)):
        pts = [bs(t, D(90 - s * 38), 0.018) for t in (0.30, 0.10, -0.10, -0.30, -0.48)]
        finalize(tube(f"P025_Strap_{side}", pts, 0.026, 8), "LEATHER", "Backpack", band="bottom")
        finalize(ellipsoid(f"P025_PackPocket_{side}", (s * 0.29, 0.42, 0.98), (0.05, 0.12, 0.12), 12, 6, p=3.0), "LEATHER", "Backpack")
    present("P025_PackGift0", (-0.09, 0.38, 1.36), 0.24, 10, "GREEN", "GOLD", "Presents", "Pig")
    present("P025_PackGift1", (0.15, 0.44, 1.31), 0.20, -16, "RED", "GOLD", "Presents", "Pig")
    bone("Backpack", (0, 0.40, 0.92), (0, 0.40, 1.25), "BodyCore")
    bone("Presents", (0, 0.40, 1.25), (0, 0.40, 1.50), "Backpack")

    # legs + hooves
    LEGS = {"FL": (-0.27, -0.16), "FR": (0.27, -0.16), "BL": (-0.27, 0.40), "BR": (0.27, 0.40)}
    for tag, (lx, ly) in LEGS.items():
        prof = [(0.46, 0.12), (0.26, 0.118), (0.13, 0.115), (0.085, 0.11)]
        finalize(loft(f"P025_Leg_{tag}", [ring_xy((lx, ly, z), r, r, 14) for z, r in prof]), "SKIN", f"Leg_{tag}")
        hoof = [ring_xy((lx, ly, 0.10), 0.10, 0.10, 12), ring_xy((lx, ly, 0.06), 0.118, 0.115, 12),
                ring_xy((lx, ly, 0.012), 0.122, 0.118, 12), ring_xy((lx, ly, 0.0), 0.108, 0.104, 12)]
        finalize(loft(f"P025_Hoof_{tag}", hoof), "DARK", f"Hoof_{tag}", bevel=0.006)
        bone(f"Leg_{tag}", (lx, ly, 0.42), (lx, ly, 0.10), "BodyCore")
        bone(f"Hoof_{tag}", (lx, ly, 0.10), (lx, ly - 0.12, 0.0), f"Leg_{tag}")

    # curly tail
    rl, _ = hit(bb, (0, 3, 0.74), (0, -1, 0))
    P0 = rl - Vector((0, 0.05, 0))
    St = rl + Vector((0, 0.06, 0.0))
    C = St + Vector((0, 0.04, 0.09))
    r0, th0 = (St - C).length, math.atan2(St.z - C.z, St.y - C.y)
    tail = [P0] + [C + Vector((0.05 * (i / 15), r0 * (1 - 0.5 * i / 15) * math.cos(th0 + 2 * math.pi * 1.3 * i / 15),
                               r0 * (1 - 0.5 * i / 15) * math.sin(th0 + 2 * math.pi * 1.3 * i / 15))) for i in range(16)]
    split = tail[5]
    finalize(tube("P025_Tail", tail, [0.045] + [0.043 - 0.02 * i / 15 for i in range(16)], 10), "SKIN", None,
             weights=lambda co: {"Tail1": 1 - smoothstep(0, 0.06, (co - P0).length - (split - P0).length + 0.03),
                                 "Tail2": smoothstep(0, 0.06, (co - P0).length - (split - P0).length + 0.03)})
    bone("Tail1", P0, split, "BodyCore")
    bone("Tail2", split, tail[-1], "Tail1")

    finalize(body, "SKIN", "BodyCore")
    finalize(head, "SKIN", "Head")
    bone("BodyCore", (0, 0.35, 0.62), (0, -0.25, 0.66), "PigForm")
    bone("Head", (0, -0.25, 0.95), (0, -0.70, 1.10), "BodyCore")
    bone("Snout", (0, ys + 0.04, 1.0), (0, sf, 1.0), "Head")

    # =========================================================== SLEIGH FORM
    F = "Sleigh"
    prof = [(-1.02, 0.30), (1.52, 0.30), (1.56, 0.40), (1.58, 0.80), (1.56, 1.12), (1.50, 1.24), (1.36, 1.22), (1.15, 1.05),
            (0.90, 0.92), (0.55, 0.86), (0.15, 0.84), (-0.25, 0.86), (-0.55, 0.92), (-0.80, 1.02), (-0.98, 1.14),
            (-1.12, 1.26), (-1.22, 1.32), (-1.30, 1.30), (-1.33, 1.22), (-1.28, 1.15), (-1.20, 1.13), (-1.14, 1.05),
            (-1.10, 0.85), (-1.07, 0.60), (-1.04, 0.42)]
    top_edge = prof[5:17]
    for side, s in (("L", -1), ("R", 1)):
        x0, x1 = sorted((s * 0.58, s * 0.66))
        finalize(prism_profile(f"P025_SleighPanel_{side}", prof, x0, x1), "RED", f"Panel_{side}", F, bevel=0.012)
        finalize(tube(f"P025_PanelTopRim_{side}", [Vector((s * 0.62, y, z + 0.005)) for y, z in top_edge], 0.032, 10), "GOLD", f"Panel_{side}", F)
        finalize(tube(f"P025_PanelBotRim_{side}", [Vector((s * 0.67, y, 0.31)) for y in (-1.02, -0.4, 0.3, 1.0, 1.52)], 0.024, 8), "GOLD", f"Panel_{side}", F)
        for k, (fy, fz) in enumerate(((0.30, 0.58), (1.02, 0.70))):
            flake(f"P025_SleighFlake_{side}{k}", Vector((s * 0.667, fy, fz)), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.10, 0.018, F, f"Panel_{side}")
        # lantern (bracket, glass, cap, base) hanging outside the front of the panel
        lc = Vector((s * 0.80, -0.92, 0.88))
        finalize(tube(f"P025_LanternArm_{side}", [Vector((s * 0.64, -0.92, 1.06)), Vector((s * 0.76, -0.92, 1.08)), Vector((s * 0.80, -0.92, 1.02))], 0.016, 6), "GOLD", f"Lantern_{side}", F)
        finalize(ellipsoid(f"P025_LanternGlass_{side}", lc, (0.075, 0.075, 0.095), 12, 8, p=3.2), "GLOW", f"Lantern_{side}", F, band="top")
        finalize(crystal(f"P025_LanternCap_{side}", lc + Vector((0, 0, 0.085)), (0, 0, 1), 0.07, 0.085, sides=6, tip=0.7, under=0.0), "GOLD", f"Lantern_{side}", F)
        finalize(box(f"P025_LanternBase_{side}", lc - Vector((0, 0, 0.10)), (0.13, 0.13, 0.03)), "GOLD", f"Lantern_{side}", F, bevel=0.008)
        for cx, cy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            finalize(tube(f"P025_LanternBar_{side}{cx}{cy}", [lc + Vector((cx * 0.066, cy * 0.066, -0.09)), lc + Vector((cx * 0.066, cy * 0.066, 0.085))], 0.009, 5), "GOLD", f"Lantern_{side}", F)
        bone(f"Panel_{side}", (s * 0.62, 0.25, 0.30), (s * 0.62, -0.35, 0.30), "SleighBody")
        bone(f"Lantern_{side}", Vector((s * 0.64, -0.92, 1.06)), lc, f"Panel_{side}")
        bone("Lantern_Left" if s < 0 else "Lantern_Right", lc, lc + Vector((0, 0, 0.15)), f"Lantern_{side}", False)
        # runner + struts
        rp = [(1.78, 0.16), (1.70, 0.08), (1.55, 0.05), (0.8, 0.05), (0.0, 0.05), (-0.8, 0.05), (-1.0, 0.055), (-1.18, 0.09),
              (-1.30, 0.22), (-1.34, 0.40), (-1.28, 0.54), (-1.18, 0.56), (-1.12, 0.48), (-1.15, 0.41)]
        finalize(tube(f"P025_Runner_{side}", L.catmull([Vector((s * 0.50, y, z)) for y, z in rp], per=3), 0.042, 8), "GOLD", f"Runner_{side}", F)
        for yy in (-0.65, 0.35, 1.25):
            finalize(tube(f"P025_Strut_{side}{int(yy*100)}", [Vector((s * 0.50, yy, 0.06)), Vector((s * 0.53, yy, 0.31))], 0.03, 8), "GOLD", f"Runner_{side}", F)
        bone(f"Runner_{side}", (s * 0.50, 0.30, 0.06), (s * 0.50, -0.30, 0.06), "SleighForm")
    finalize(box("P025_SleighFloor", (0, 0.25, 0.32), (1.16, 2.56, 0.05)), "RED", "SleighBody", F, band="bottom")
    finalize(box("P025_SleighFront", (0, -1.05, 0.46), (1.16, 0.06, 0.32)), "RED", "SleighFront", F, bevel=0.01)
    finalize(tube("P025_FrontRim", [Vector((x, -1.05, 0.625)) for x in (-0.6, 0, 0.6)], 0.028, 8), "GOLD", "SleighFront", F)
    finalize(box("P025_SleighBack", (0, 1.53, 0.74), (1.16, 0.06, 0.88)), "RED", "SleighBack", F, bevel=0.01)
    finalize(tube("P025_BackRim", [Vector((x, 1.53, 1.185)) for x in (-0.6, 0, 0.6)], 0.03, 8), "GOLD", "SleighBack", F)
    flake("P025_BackFlake", Vector((0, 1.565, 0.78)), Vector((1, 0, 0)), Vector((0, 0, 1)), 0.12, 0.02, F, "SleighBack")
    finalize(ellipsoid("P025_SeatCushion", (0, 1.12, 0.43), (0.54, 0.36, 0.10), 18, 8, p=3.0), "GREEN", "Seat", F)
    finalize(ellipsoid("P025_BackCushion", (0, 1.44, 0.84), (0.52, 0.07, 0.30), 18, 8, p=3.0), "GREEN", "Seat", F)
    present("P025_SleighGift0", (-0.24, 1.10, 0.70), 0.34, 8, "RED", "GOLD", "SleighPresents", F)
    present("P025_SleighGift1", (0.23, 1.17, 0.68), 0.31, -12, "GREEN", "GOLD", "SleighPresents", F)
    present("P025_SleighGift2", (0.0, 1.16, 1.01), 0.26, 20, "FUR", "RED", "SleighPresents", F)

    # ---- harness + reins: in sleigh form the pig flies in FRONT of the sleigh and pulls it.
    # Flight offsets (must match animate_p025.py): sleigh +PULL_BACK on Y, pig -PULL_FWD on Y and +PULL_UP on Z.
    # Belt + rings ride the pig (BodyCore); rein ends ride SleighFront (t=0) and BodyCore (t=1) with a linear
    # weight blend, so the rein stretches from its rest layout into the flight layout.
    yb = -0.02
    belt = []
    for k in range(28):
        a = 2 * math.pi * k / 28
        d = Vector((math.cos(a), 0, math.sin(a)))
        loc, nrm = hit(bb, Vector((0, yb, 0.60)) + d * 3, -d)
        belt.append(loc + nrm * 0.02)
    finalize(tube("P025_HarnessBelt", belt, 0.03, 6, closed=True), "GOLD", "BodyCore", F)
    pull_dir = Vector((0, -PULL_BACK - PULL_FWD, PULL_UP))      # pig minus sleigh in flight
    for side, s in (("L", -1), ("R", 1)):
        bl, bn = hit(bb, Vector((s * 3, yb, 0.66)), Vector((-s, 0, 0)))
        B = bl + bn * 0.06
        finalize(torus(f"P025_HarnessRing_{side}", B, 0.055, 0.016, (0, 1, 0), 14, 5), "GOLD", "BodyCore", F)
        A = Vector((s * 0.40, -1.10, 0.56))
        finalize(torus(f"P025_FrontRing_{side}", A, 0.05, 0.015, (1, 0, 0), 14, 5), "GOLD", "SleighFront", F)
        # rest layout A -> B (backwards); flight layout A' -> B' (forwards) with a little sag
        Af = A + Vector((0, PULL_BACK, 0))
        Bf = B + Vector((0, -PULL_FWD, PULL_UP))
        span = (Bf - Af).length
        pts = [A + (B - A) * (i / 11) + Vector((0, 0, -0.10 * span / 1.3 * math.sin(math.pi * i / 11))) for i in range(12)]
        ab = B - A
        rein = finalize(tube(f"P025_Rein_{side}", pts, 0.02, 6), "RED", None, F, band="top",
                        weights=lambda co, A=A, ab=ab: (lambda t: {"SleighFront": 1 - t, "BodyCore": t})(
                            min(1.0, max(0.0, (co - A).dot(ab) / ab.length_squared))))
        # the rest->flight blend mirrors the rein along its length: pre-flip so it is outward in flight
        bmr = bmesh.new()
        bmr.from_mesh(rein.data)
        bmesh.ops.reverse_faces(bmr, faces=bmr.faces[:])
        bmr.to_mesh(rein.data)
        bmr.free()
    bone("SleighBody", (0, 0.25, 0.30), (0, -0.35, 0.30), "SleighForm")
    bone("SleighFront", (0, -1.05, 0.30), (0, -1.05, 0.62), "SleighBody")
    bone("SleighBack", (0, 1.53, 0.30), (0, 1.53, 0.70), "SleighBody")
    bone("Seat", (0, 1.12, 0.34), (0, 1.12, 0.60), "SleighBody")
    bone("SleighPresents", (0, 1.15, 0.52), (0, 1.15, 0.90), "SleighBody")

    # =========================================================== FX rings
    for i, (cz, R, nrm_) in enumerate(((0.72, 0.98, (0.22, 0.12, 1.0)), (0.98, 0.84, (-0.28, -0.18, 1.0)))):
        cen = Vector((0, -0.05, cz))
        n = Vector(nrm_).normalized()
        finalize(torus(f"P025_Ring{i}", cen, R, 0.028, n, 40, 6), "GLOW", f"Ring_{i + 1}", "FX", band="top")
        q = Vector((0, 0, 1)).rotation_difference(n)
        for k in range(6):
            a = 2 * math.pi * k / 6 + i * 0.5
            d = q @ Vector((math.cos(a), math.sin(a), 0))
            finalize(crystal(f"P025_RingStar{i}{k}", cen + d * R, d, 0.10, 0.03, sides=4, tip=0.5, under=0.6), "GLOW", f"Ring_{i + 1}", "FX", smooth=False, band="top")
        bone(f"Ring_{i + 1}", cen, cen + n * 0.3, "FX")

    # structure + VFX attachment bones
    bone("Root", (0, 0, 0), (0, -0.4, 0), None, False)
    bone("Motion", (0, 0.1, 0.6), (0, -0.4, 0.6), "Root", False)
    bone("PigForm", (0, 0.12, 0.40), (0, -0.30, 0.40), "Motion", False)
    bone("SleighForm", (0, 0.30, 0.20), (0, -0.30, 0.20), "Motion", False)
    bone("FX", (0, 0, 0.75), (0, -0.3, 0.75), "Motion", False)
    bone("Transform_Center", (0, -0.05, 0.85), (0, -0.05, 1.05), "FX", False)
    bone("Snow_Emitter", (0, 1.0, 0.05), (0, 1.0, 0.25), "SleighForm", False)
    bone("Trail_Left", (-0.50, 1.80, 0.10), (-0.50, 1.80, 0.30), "SleighForm", False)
    bone("Trail_Right", (0.50, 1.80, 0.10), (0.50, 1.80, 0.30), "SleighForm", False)

    # =========================================================== armature
    win = bpy.context.window_manager.windows[0]
    arm = bpy.data.armatures.new("P025_Rig")
    rig = bpy.data.objects.new("P025_Rig", arm)
    root.objects.link(rig)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    order = []
    def visit(n):
        if n in order:
            return
        p = BONES[n][2]
        if p:
            visit(p)
        order.append(n)
    for n in BONES:
        visit(n)
    with bpy.context.temp_override(window=win, object=rig, active_object=rig, selected_objects=[rig]):
        bpy.ops.object.mode_set(mode="EDIT")
        for n in order:
            h, t, p, d = BONES[n]
            b = arm.edit_bones.new(n)
            b.head, b.tail, b.use_deform = h, t, d
            if p:
                b.parent = arm.edit_bones[p]
        bpy.ops.object.mode_set(mode="OBJECT")
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"

    def join(objs, name):
        targ = objs[0]
        with bpy.context.temp_override(window=win, object=targ, active_object=targ, selected_objects=objs, selected_editable_objects=objs):
            bpy.ops.object.join()
        targ.name = targ.data.name = name
        targ.parent = rig
        targ.modifiers.new("Armature", "ARMATURE").object = rig
        root.objects.link(targ)
        L.S["col"].objects.unlink(targ)
        return targ
    parts = list(L.S["col"].objects)
    if "--nojoin" in sys.argv:
        top = sorted(((len(o.data.polygons), o.name) for o in parts), reverse=True)[:25]
        return {"parts": len(parts), "top": top}
    meshes = {}
    groups = {f: [o for o in parts if o.get("form") == f] for f in ("Pig", "Sleigh", "FX")}
    for form, objs in groups.items():
        meshes[form] = join(objs, {"Pig": "P025_PigForm", "Sleigh": "P025_SleighForm", "FX": "P025_FX_Rings"}[form])
    bpy.data.collections.remove(L.S["col"])

    for area in win.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.shading.type = "MATERIAL"
            region = next(r for r in area.regions if r.type == "WINDOW")
            for o in bpy.context.view_layer.objects:
                o.select_set(o.name.startswith("P025_") and o.type == "MESH")
            with bpy.context.temp_override(window=win, area=area, region=region):
                bpy.ops.view3d.view_selected()
            break
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    with open(os.path.join(PROJ, "P025_bones.json"), "w") as fp:
        json.dump({n: {"parent": BONES[n][2], "deform": BONES[n][3]} for n in order}, fp, indent=1)
    return {"ok": True, "bones": len(arm.bones),
            "tris": {m.name: len(m.data.polygons) for m in meshes.values()},
            "total": sum(len(m.data.polygons) for m in meshes.values())}


if __name__ == "__main__":
    print(json.dumps(run()))
