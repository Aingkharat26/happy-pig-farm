"""Legs: telescopic armoured segments, joint drums, damped-track pistons, hoof -> paw mechanism."""
import math
from mathutils import Vector, Matrix
import v2_lib as L
import v2_parts_core as PC

TAU = math.tau
FRONT = -math.pi / 2          # in limb-local coords (bone Y down the leg) -Z faces forward


def seg_len(S, n):
    """(pig, tiger) distance from segment head to the next joint head."""
    b = S.bones[n]
    nxt = {'Shoulder': 'Upper', 'Hip': 'Upper', 'Upper': 'Lower', 'Lower': None, 'Wrist': 'Paw', 'Hock': 'Paw'}
    leg, seg = n.rsplit('_', 1)
    if seg == 'Lower':
        c = leg + ('_Wrist' if '_F' in leg else '_Hock')
    elif seg == 'Paw':
        return 0.06, 0.09
    else:
        c = leg + '_' + nxt[seg]
    cb = S.bones[c]
    return (cb.P.translation - b.P.translation).length, (cb.T.translation - b.T.translation).length


def bones(S):
    A = S.add
    for side, sx in (('L', 1), ('R', -1)):
        for lg, front in (('F' + side, True), ('R' + side, False)):
            paw = 'Leg_%s_Paw' % lg
            # hoof halves: enclose the pig foot, swing up to become ankle guards
            for hk, hx in (('Outer', 1), ('Inner', -1)):
                A('Hoof_%s_%s' % (lg, hk), paw, Prel=Matrix.Translation((0.0, -0.01, 0.0)),
                  Trel=Matrix.Translation((0.03 * hx * sx, -0.045, -0.045)) @ Matrix.Rotation(math.radians(-118), 4, 'X')
                  @ Matrix.Rotation(math.radians(14 * hx * sx), 4, 'Y'),
                  length=0.03, win=(0.58, 0.86), coll='Paw', shape='diamond', shape_scale=0.06)
            # toes: folded up and gathered in the pig form, spread and planted in the tiger form
            psc = 1.24 if front else 1.14
            for k in range(4):
                spread = (-1.5 + k) * 0.033 * psc
                ang = (-1.5 + k) * 9.0
                A('Leg_%s_Toe_%d' % (lg, k + 1), paw,
                  Prel=Matrix.Translation((spread * 0.35, 0.005, -0.012)) @ Matrix.Rotation(math.radians(-105), 4, 'X'),
                  Trel=Matrix.Translation((spread, 0.05 * psc, 0.004)) @ Matrix.Rotation(math.radians(ang * sx), 4, 'Z'),
                  length=0.03, win=(0.66 + 0.015 * k, 0.88 + 0.01 * k), coll='Paw', shape='circle', shape_scale=0.05)
                A('Leg_%s_Claw_%d' % (lg, k + 1), 'Leg_%s_Toe_%d' % (lg, k + 1),
                  Prel=Matrix.Translation((0, 0.005, 0.0)), Trel=Matrix.Translation((0, 0.034 * psc, 0.0)),
                  length=0.02, win=(0.84, 0.97), coll='Paw', shape='diamond', shape_scale=0.04)
            # IK target + pole (FK by default; IK influence exposed as a property)
            pb = S.bones[paw]
            A('IK_Leg_%s' % lg, 'Root_CTRL', P=pb.P.copy(), T=pb.T.copy(), length=0.06, win=(0.62, 0.88),
              coll='IK', shape='box', shape_scale=1.2)
            mid = S.bones['Leg_%s_Lower' % lg]
            off = Vector((0, -0.35 if not front else 0.35, 0))   # elbow points back, knee points forward
            if not front:
                off = Vector((0, -0.35, 0))
            pP = mid.P.translation + off
            pT = mid.T.translation + off
            A('Pole_Leg_%s' % lg, 'Root_CTRL', P=(tuple(pP), tuple(pP + Vector((0, 0, 0.05)))),
              T=(tuple(pT), tuple(pT + Vector((0, 0, 0.05)))), win=(0.4, 0.75), coll='IK', shape='diamond',
              shape_scale=0.5)
            # damped-track piston across the elbow / knee
            up = 'Leg_%s_Upper' % lg
            lo = 'Leg_%s_Lower' % lg
            ub, lb = S.bones[up], S.bones[lo]
            la = Vector((0, 0.035, 0.100 if front else -0.118))      # front: behind the elbow; rear: in front of the knee        # back side of upper segment
            lb_ = Vector((0, 0.07, 0.082 if front else -0.080))          # back side of lower segment
            aP, aT = ub.P @ la, ub.T @ la
            bP, bT = lb.P @ lb_, lb.T @ lb_
            A('Piston_%s_Cyl' % lg, up, P=(tuple(aP), tuple(bP)), T=(tuple(aT), tuple(bT)), mch=False,
              coll='Piston', length=0.03)
            A('Piston_%s_Rod' % lg, lo, P=(tuple(bP), tuple(aP)), T=(tuple(bT), tuple(aT)), mch=False,
              coll='Piston', length=0.03)


def U(x, y, zup):
    """Paw-local helper: paw bones point forward, so local -Z is up."""
    return Vector((x, y, -zup))


def leg_stripes(y0, y1, r, count, hw=0.020, around=(FRONT - 1.5, FRONT + 1.7)):
    curves = []
    for k in range(count):
        yy = y0 + (y1 - y0) * (k + 0.6) / (count + 0.2)
        pts = []
        n = 9
        for i in range(n):
            t = i / (n - 1)
            a = around[0] + (around[1] - around[0]) * t
            pts.append(Vector((math.cos(a) * r * 1.02, yy + 0.018 * math.sin(math.pi * t) - 0.01 * t,
                               math.sin(a) * r * 1.02)))
        curves.append((pts, PC.taper(n, hw, start=0.45, tip=0.0)))
    return curves


def armour_segment(cx, name, bone, y0, y1, r0, r1, coll, stripes=2, cover=(FRONT - 2.0, FRONT + 2.0),
                   bulge=0.006, inner=True, mirror=False, cuff=True):
    g, Sf = PC.sleeve(y0, y1, r0, r1, cover[0], cover[1], thick=0.010, nu=10, nv=30, bulge=bulge)
    if stripes:
        PC.apply_stripes(g, leg_stripes(y0, y1, (r0 + r1) / 2 + bulge, stripes))
    else:
        g.vattr['StripeField'] = [-1.0] * len(g.v)
    if inner:
        v, f = L.tube((0, y0 + 0.005, 0.004), (0, y1 - 0.004, 0.004), min(r0, r1) * 0.72, n=18)
        g.add(v, f, 1)
    if cuff:
        v, f = L.tube((0, y1 - 0.014, 0), (0, y1 - 0.002, 0), min(r0, r1) * 0.86, n=24)
        g.add(v, f, 2)
    if mirror:
        g = PC.mirror_geo(g)
    return cx.part(name, bone, g, coll, ['stripe', 'titanium', 'silver'])


def drum(cx, name, bone, r, w, coll, mirror=False, light=True, y=0.0):
    g = L.Geo()
    PC.hub(r, w, 'X', at=(0, y, 0), g=g, mat=0, ring_r=r * 0.62, ring_mat=1)
    PC.hub(r * 0.62, w + 0.012, 'X', at=(0, y, 0), g=g, mat=1)
    if light:
        v, f = L.tube((w / 2 + 0.004, y, 0), (w / 2 + 0.009, y, 0), r * 0.32, n=20)
        g.add(v, f, 2)
    if mirror:
        g = PC.mirror_geo(g)
    return cx.part(name, bone, g, coll, ['titanium', 'silver', 'glow'])


def geometry(cx):
    S = cx.S
    for side, sx in (('L', 1), ('R', -1)):
        mir = sx < 0
        for lg, front in (('F' + side, True), ('R' + side, False)):
            coll = 'front' if front else 'rear'
            up, lo = 'Leg_%s_Upper' % lg, 'Leg_%s_Lower' % lg
            mid = 'Leg_%s_Wrist' % lg if front else 'Leg_%s_Hock' % lg
            # --- upper segment (2 stages)
            lpU, ltU = seg_len(S, up)
            ru = 0.086 if front else 0.102
            drum(cx, 'Mech_%s_Shoulder_Drum' % lg if front else 'Mech_%s_Hip_Drum' % lg, up, ru * 0.82, 0.11, coll, mir)
            armour_segment(cx, 'Armor_%s_Upper_Sleeve' % lg, up, 0.0, lpU, ru, ru * 0.9, coll, stripes=0, mirror=mir,
                           bulge=0.012 if not front else 0.008)
            armour_segment(cx, 'Armor_%s_Upper_Stage2' % lg, up + '_Stage2', -0.02, lpU, ru * 0.84, ru * 0.76, coll,
                           stripes=2, mirror=mir, bulge=0.004)
            # --- lower segment (3 stages)
            lpL, ltL = seg_len(S, lo)
            rl = 0.072 if front else 0.068
            drum(cx, 'Mech_%s_%s_Drum' % (lg, 'Elbow' if front else 'Knee'), lo, rl * 0.86, 0.10, coll, mir)
            armour_segment(cx, 'Armor_%s_Lower_Sleeve' % lg, lo, 0.0, lpL, rl, rl * 0.96, coll, stripes=0, mirror=mir,
                           bulge=0.008)
            armour_segment(cx, 'Armor_%s_Lower_Stage2' % lg, lo + '_Stage2', -0.008, lpL, rl * 0.9, rl * 0.86, coll,
                           stripes=1, mirror=mir, bulge=0.004)
            armour_segment(cx, 'Armor_%s_Lower_Stage3' % lg, lo + '_Stage3', -0.008, lpL, rl * 0.8, rl * 0.76, coll,
                           stripes=1, mirror=mir, bulge=0.003)
            # --- wrist / hock (2 stages)
            lpW, ltW = seg_len(S, mid)
            rw = 0.056 if front else 0.054
            drum(cx, 'Mech_%s_%s_Drum' % (lg, 'Wrist' if front else 'Hock'), mid, rw * 0.9, 0.09, coll, mir)
            armour_segment(cx, 'Armor_%s_%s_Sleeve' % (lg, 'Wrist' if front else 'Hock'), mid, 0.0, lpW, rw, rw * 0.95,
                           coll, stripes=0, mirror=mir, bulge=0.003, cuff=False)
            armour_segment(cx, 'Armor_%s_%s_Stage2' % (lg, 'Wrist' if front else 'Hock'), mid + '_Stage2', -0.006,
                           lpW, rw * 0.86, rw * 0.82, coll, stripes=1, mirror=mir, bulge=0.002)
            # --- piston across elbow/knee (cylinder + rod, damped track)
            for part, r, ln, mat in (('Cyl', 0.016, 0.14, 'titanium'), ('Rod', 0.009, 0.16, 'silver')):
                g = L.Geo()
                v, f = L.tube((0, 0.0, 0), (0, ln, 0), r, n=14, cap0='flat', cap1='flat')
                g.add(v, f, 0)
                v, f = L.tube((0, -0.008, 0), (0, 0.012, 0), r * 1.35, n=14)
                g.add(v, f, 1)
                cx.part('Mech_%s_Piston_%s' % (lg, part), 'Piston_%s_%s' % (lg, part), g, coll, [mat, 'silver'])
            # --- paw: palm, pads, toes, claws, hooves
            paw = 'Leg_%s_Paw' % lg
            sc = 1.24 if front else 1.14
            g = L.Geo()
            v, f = L.superellipsoid(0.056 * sc, 0.05 * sc, 0.024, 2.6, 2.6, 24, 12)
            g.add(v, f, 0)
            g.transform(Matrix.Translation(U(0, 0.012, -0.004)))
            o = len(g.v)
            v, f = L.superellipsoid(0.034 * sc, 0.026 * sc, 0.012, 2.2, 2.2, 18, 8)
            g.add(v, f, 1)
            g.transform(Matrix.Translation(U(0, 0.0, -0.026)), start=o)
            cx.part('Mech_%s_Paw_Palm' % lg, paw, g, 'paw', ['titanium', 'rubber'])
            for k in range(4):
                tb = 'Leg_%s_Toe_%d' % (lg, k + 1)
                g = L.Geo()
                # toe: armoured white cap over a titanium knuckle, rubber pad underneath
                v, f = L.superellipsoid(0.0165 * sc, 0.03 * sc, 0.016, 2.4, 2.4, 16, 10)
                g.add(v, f, 1)
                g.transform(Matrix.Translation(U(0, 0.02, -0.012)))
                o = len(g.v)
                ol = PC.ol_superellipse(0.036 * sc, 0.05 * sc, 2.5, n=32)
                gg, surf = PC.shield(ol, Rx=0.03, Ry=0.08, thick=0.008, nr=5)
                gg.vattr['StripeField'] = [-1.0] * len(gg.v)
                gg.transform(Matrix.Translation((0, 0.022, 0)) @ Matrix.Rotation(math.pi, 4, 'Y'))
                # shield faces +Z; flip so it faces paw-up (-Z local)
                g.add(gg.v, gg.f, 0)
                v, f = L.superellipsoid(0.012 * sc, 0.016 * sc, 0.007, 2.0, 2.0, 12, 6)
                o2 = len(g.v)
                g.add(v, f, 2)
                g.transform(Matrix.Translation(U(0, 0.022, -0.03)), start=o2)
                cx.part('Mech_%s_Toe_%d' % (lg, k + 1), tb, g, 'paw', ['white', 'titanium', 'rubber'],
                        mods={'bevel': 0.0015})
                cb = 'Leg_%s_Claw_%d' % (lg, k + 1)
                g = L.Geo()
                v, f = PC.claw(length=0.068 * sc, base_r=0.0135 * sc, curl=1.4)
                g.add(v, f, 0)
                # claw local: grows along +Y and curls toward local +Z (= down for paw bones)
                g.transform(Matrix.Translation(U(0, 0.0, -0.006)) @ Matrix.Scale(-1, 4, Vector((0, 0, 1))))
                cx.part('Mech_%s_Claw_%d' % (lg, k + 1), cb, g, 'paw', ['chrome'], mods={'bevel': 0})
            for hk, hx in (('Outer', 1), ('Inner', -1)):
                hb = 'Hoof_%s_%s' % (lg, hk)
                g = L.Geo()
                # half hoof: rounded box split at x = 0, graphite black with a silver rim
                v, f = L.superellipsoid(0.031, 0.060, 0.037, 2.7, 2.7, 18, 12)
                g.add(v, f, 0)
                g.transform(Matrix.Translation(U(0.033 * hx, 0.026, 0.001)))
                o = len(g.v)
                v, f = L.tube(U(0.033 * hx, -0.024, 0.03), U(0.033 * hx, 0.076, 0.03), 0.0065, n=10, cap0='round',
                              cap1='round')
                g.add(v, f, 1)
                if mir:
                    g = PC.mirror_geo(g)
                cx.part('Armor_%s_Hoof_%s' % (lg, hk), hb, g, 'paw', ['black', 'silver'])
