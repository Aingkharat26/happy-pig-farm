"""Tail: 14 nested telescopic segments. Pig: segments 1-10 retracted inside the rump, 11-14 coiled into a
small curl. Tiger: all 14 extended into a long rising tail that hooks forward at the tip."""
import math
from mathutils import Vector, Matrix
import v2_lib as L
import v2_parts_core as PC

N = 14


def seg_len(k):
    return 0.082 - 0.0016 * k          # k = 0..13


def seg_rad(k):
    return (0.043 - 0.0011 * k) * (0.72 if k >= 10 else 1.0)


def tiger_path():
    pts = [Vector((0, 0.655, 0.715))]
    # rises from the rump at ~35 deg, then sweeps up in a tall S with the tip hooking forward (Ref03 side view)
    elev = [20, 26, 34, 44, 54, 64, 74, 82, 90, 100, 114, 132, 152, 172]
    for k in range(N):
        a = math.radians(elev[k])
        d = Vector((0, math.cos(a), math.sin(a)))
        pts.append(pts[-1] + d * seg_len(k) * 0.97)
    return pts


NEST = 10          # segments 1..10 telescope inside the rump; 11..14 form the pig's curl


def pig_path():
    pts = []
    base = Vector((0, 0.335, 0.47))
    d0 = Vector((0, 0.94, 0.34)).normalized()
    for k in range(NEST):                   # nested inside the rump housing
        pts.append(base + d0 * 0.004 * k)
    p = base + d0 * 0.085                   # tip of the nested stack, at the barrel surface
    pts.append(p)
    ang = math.radians(10)
    for k in range(NEST, N):
        ang += math.radians(72)
        d = Vector((0, math.cos(ang), math.sin(ang)))
        p = p + d * seg_len(k) * 1.05
        pts.append(p)
    return pts


def bones(S):
    tp, pp = tiger_path(), pig_path()
    prev = 'Pelvis_CTRL'
    for k in range(N):
        n = 'Tail_%02d' % (k + 1)
        ph, pt_ = pp[k], pp[k + 1] if k + 1 < len(pp) else pp[k] + (pp[k] - pp[k - 1])
        if (pt_ - ph).length < 1e-4:
            pt_ = ph + Vector((0, 0.94, 0.34)) * 0.01
        th, tt = tp[k], tp[k + 1]
        # in the pig, the nested segments point along the housing axis
        if k < NEST - 1:
            pt_ = ph + Vector((0, 0.94, 0.34)).normalized() * 0.05
        S.add(n, prev, P=(tuple(ph), tuple(pt_)), T=(tuple(th), tuple(tt)), length=seg_len(k) * 0.8,
              win=(0.58 + 0.012 * k, 0.80 + 0.011 * k), coll='Tail', shape='circle', shape_scale=0.5)
        prev = n


def geometry(cx):
    for k in range(N):
        n = 'Tail_%02d' % (k + 1)
        ln, r = seg_len(k), seg_rad(k)
        g = L.Geo()
        # segment shell: white or graphite band, slightly bulged, with a titanium joint collar at its head
        dark = (k % 2 == 1 and k < 9) or k >= 9
        path = [Vector((0, y, 0)) for y in (0.006, ln * 0.35, ln * 0.7, ln)]
        rad = [(r * 0.94,) * 2, (r,) * 2, (r * 0.99,) * 2, (r * 0.9,) * 2]
        v, f = L.sweep(path, rad, n=24, p=2.0, up=Vector((0, 0, 1)), cap0='flat', cap1='round', round_k=2)
        g.add(v, f, 1 if dark else 0)
        v, f = L.tube((0, -0.004, 0), (0, 0.012, 0), r * 0.84, n=20)
        g.add(v, f, 2)
        if k >= 9 and k < N - 1:
            # thin white ring on the dark tip segments
            v, f = L.tube((0, ln * 0.45, 0), (0, ln * 0.58, 0), r * 1.01, n=24)
            g.add(v, f, 0)
        if k == N - 1:
            # tip cone with an ice-blue light
            path = [Vector((0, y, 0)) for y in (ln * 0.85, ln * 1.15, ln * 1.45)]
            v, f = L.sweep(path, [(r * 0.9,) * 2, (r * 0.7,) * 2, (r * 0.25,) * 2], n=20, p=2.0,
                           up=Vector((0, 0, 1)), cap0=None, cap1='round', round_k=2)
            g.add(v, f, 1)
            v, f = L.tube((0, ln * 1.44, 0), (0, ln * 1.50, 0), r * 0.18, n=12, cap1='round')
            g.add(v, f, 3)
        g.vattr['StripeField'] = [-1.0] * len(g.v)
        cx.part('Tail_Segment_%02d' % (k + 1), n, g, 'tail', ['white', 'black', 'titanium', 'glow'])
    # tail housing socket on the pelvis (where the nested segments retract)
    g = L.Geo()
    b = cx.S.bones['Tail_01']
    v, f = L.tube((0, -0.03, 0), (0, 0.02, 0), seg_rad(0) * 1.18, n=28, cap0='flat', cap1='flat')
    g.add(v, f, 0)
    v, f = L.tube((0, 0.018, 0), (0, 0.024, 0), seg_rad(0) * 1.25, n=28)
    g.add(v, f, 1)
    # geometry is in Tail_01 local axes; parent to the pelvis using the Tail_01 pig/tiger relation
    cx.part('Mech_Tail_Housing', 'Tail_01', g, 'tail', ['titanium', 'glow'])
