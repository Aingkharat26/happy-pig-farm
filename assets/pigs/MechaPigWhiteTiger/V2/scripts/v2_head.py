"""Head: shared skull core + pig shell (dome, cheeks, 3-segment snout, tall ears) + tiger face
mechanisms (striped forehead, brows that narrow the eyes, muzzle bridge, whisker pads, cheek ruff
blades, fangs, articulated jaw). Authoring uses head-local Z-UP coords; FLIP converts to bone space
(head bones point forward, so their local Z points down)."""
import math
from mathutils import Vector, Matrix
import v2_lib as L
import v2_parts_core as PC

FLIP = Matrix.Scale(-1, 4, Vector((0, 0, 1)))
PIG_C = Vector((0, 0.05, -0.012))
PIG_R = Vector((0.214, 0.170, 0.198))


def H(x, y, zup):
    return Vector((x, y, -zup))


def T_(x, y, zup):
    return Matrix.Translation(H(x, y, zup))


def RX(deg):
    # rotation about head-local X expressed in bone space (Z down): positive = front tips UP
    return Matrix.Rotation(math.radians(-deg), 4, 'X')


def RZ(deg):
    # rotation about the vertical axis (bone-space -Z); positive = front turns toward +X
    return Matrix.Rotation(math.radians(-deg), 4, 'Z')


def RY(deg):
    return Matrix.Rotation(math.radians(deg), 4, 'Y')


def piv(name_frame):
    return name_frame


def bones(S):
    A = S.add
    hb = 'Head_CTRL'
    A('Head_Forehead_Dome', hb, Prel=T_(0, 0.0, 0.0), Trel=T_(0, -0.03, -0.01), win=(0.55, 0.85),
      coll='Face', shape='diamond', shape_scale=0.1)
    A('Head_Forehead_Tiger', hb, Prel=T_(0, 0.10, 0.125),
      Trel=T_(0, 0.127, 0.151), win=(0.66, 0.9), coll='Face', shape='diamond', shape_scale=0.1)
    for sd, sx in (('L', 1), ('R', -1)):
        A('Head_Brow_' + sd, hb, Prel=T_(0.072 * sx, 0.09, 0.03) @ RX(30),
          Trel=T_(0.072 * sx, 0.165, 0.085), win=(0.80, 0.94), coll='Face', shape='diamond', shape_scale=0.06)
        A('Head_Cheek_' + sd, hb, Prel=T_(0.12 * sx, 0.10, -0.06),
          Trel=T_(0, 0.05, -0.012) @ RZ(-14 * sx) @ T_(0, -0.05, 0.012) @ T_(0.128 * sx, 0.10, -0.06),
          win=(0.62, 0.86), coll='Face', shape='diamond', shape_scale=0.07,
          keys=[(0.55, 0.0, Matrix()), (0.62, 0.0, T_(0.012 * sx, 0, 0)), (0.74, 0.5, T_(0.03 * sx, 0, 0)),
                (0.86, 1.0, Matrix())])
        A('Head_Cheek_Blade_' + sd, hb, Prel=T_(0.09 * sx, 0.06, -0.02) @ RZ(20 * sx),
          Trel=T_(0.225 * sx, 0.085, -0.015) @ RZ(-6 * sx), win=(0.72, 0.92), coll='Face', shape='diamond', shape_scale=0.05)
        A('Head_Whisker_Pad_' + sd, hb, Prel=T_(0.034 * sx, 0.17, -0.065),
          Trel=T_(0.052 * sx, 0.272, -0.068), win=(0.70, 0.88), coll='Face', shape='circle', shape_scale=0.05)
        A('Head_Ear_' + sd, hb, Prel=T_(0.128 * sx, 0.0, 0.152) @ RZ(24 * sx) @ RY(-22 * sx) @ RX(6),
          Trel=T_(0.122 * sx, -0.012, 0.150) @ RZ(14 * sx) @ RY(-26 * sx) @ RX(-12), win=(0.62, 0.86), coll='Face',
          shape='circle', shape_scale=0.06)
        # pig ear tip held 1.25x (Ref03: big upright ears), back to 1x as it retracts into the tiger ear
        A('Head_Ear_Tip_' + sd, 'Head_Ear_' + sd, Prel=T_(0, 0.0, 0.0), Trel=T_(0, -0.002, -0.100),
          win=(0.62, 0.84), coll='Face', shape='diamond', shape_scale=0.04, pscale=(1.25, 1.25, 1.25))
    # snout: housing hinges down under the chin, ring 2 and face disc telescope back into it
    A('Head_Snout_Housing', hb, Prel=T_(0, 0.165, -0.125),
      Trel=T_(0, 0.035, -0.125), win=(0.64, 0.80), coll='Face', shape='circle', shape_scale=0.1,
      keys=[(0.60, 0.0, Matrix()), (0.65, 0.0, Matrix()), (0.72, 0.5, Matrix()), (0.79, 1.0, Matrix())])
    A('Head_Snout_Ring2', 'Head_Snout_Housing', Prel=T_(0, 0, 0), Trel=T_(0, -0.03, 0), win=(0.58, 0.66),
      coll='Face', shape='circle', shape_scale=0.08)
    A('Head_Snout_Face', 'Head_Snout_Ring2', Prel=T_(0, 0, 0), Trel=T_(0, -0.035, 0), win=(0.58, 0.67),
      coll='Face', shape='circle', shape_scale=0.07)
    A('Head_Muzzle_Bridge', hb, Prel=T_(0, 0.11, 0.0), Trel=T_(0, 0.205, 0.035),
      win=(0.70, 0.88), coll='Face', shape='diamond', shape_scale=0.06)
    A('Head_Upper_Teeth', hb, Prel=T_(0, 0.18, -0.065), Trel=T_(0, 0.262, -0.10),
      win=(0.72, 0.88), coll='Face', shape='diamond', shape_scale=0.05)
    for sd, sx in (('L', 1), ('R', -1)):
        A('Head_Fang_Upper_' + sd, 'Head_Upper_Teeth', Prel=T_(0.034 * sx, 0.035, 0.05), Trel=T_(0.034 * sx, 0.035, 0.0),
          win=(0.86, 0.96), coll='Face', shape='diamond', shape_scale=0.03)
    A('Jaw_CTRL', hb, Prel=T_(0, 0.03, -0.095) @ T_(0, -0.07, 0.03), Trel=T_(0, 0.03, -0.095) @ RX(-20),   # roaring open jaw like Ref03
      win=(0.70, 0.88), coll='Head', shape='circle', shape_scale=0.9)
    for sd, sx in (('L', 1), ('R', -1)):
        A('Jaw_Fang_' + sd, 'Jaw_CTRL', Prel=T_(0.031 * sx, 0.235, -0.07), Trel=T_(0.031 * sx, 0.235, -0.025),
          win=(0.86, 0.96), coll='Face', shape='diamond', shape_scale=0.03)


# ----------------------------------------------------------------------------------------------- helpers
def ell_patch(center, radii, th0, th1, ph0, ph1, nu=20, nv=16, p=2.3):
    """Patch on a superellipsoid in z-up head coords: theta from +Z, phi from +Y toward +X."""
    def S(ph, th):
        st, ct = math.sin(th), math.cos(th)
        sp, cp = math.sin(ph), math.cos(ph)
        e = 2 / p
        x = radii.x * math.copysign(abs(st) ** e, st) * math.copysign(abs(sp) ** e, sp)
        y = radii.y * math.copysign(abs(st) ** e, st) * math.copysign(abs(cp) ** e, cp)
        z = radii.z * math.copysign(abs(ct) ** e, ct)
        return center + Vector((x, y, z))
    return L.patch(S, ph0, ph1, th0, th1, nu, nv), S


def thick_patch(verts, faces, nu, nv, t, outward=True):
    v, f = L.solidify_patch(verts, faces, nu, nv, t, normal_sign=1.0 if outward else -1.0)
    g = L.Geo()
    g.add(v, f, 0)
    return g


def to_bone(g, frame_zup):
    """frame_zup: matrix in z-up head coords for where the part sits; returns geo in part-bone space."""
    pass


def place(g, bone_rel):
    """g authored in head z-up coords; bone_rel = bone's frame relative to the head (bone space).
    Converts to the part bone's local space."""
    g.transform(bone_rel.inverted() @ FLIP)


def geometry(cx):
    S = cx.S
    hb = 'Head_CTRL'

    def rel(bn, form='P'):
        return S.bones[hb].P.inverted() @ S.bones[bn].P if form == 'P' else S.bones[hb].T.inverted() @ S.bones[bn].T

    # ---- skull core (graphite face mask), eyes, inner jaw cavity
    g = L.Geo()
    v, f = L.superellipsoid(0.160, 0.155, 0.142, 2.7, 2.5, 72, 36)
    g.add(v, f, 0)
    g.transform(Matrix.Translation((0, 0.07, 0.0)))
    for sx in (1, -1):
        o = len(g.v)
        v, f = L.superellipsoid(0.037, 0.013, 0.021, 2.2, 2.2, 20, 10)
        g.add(v, f, 1)
        g.transform(Matrix.Translation((0.079 * sx, 0.211, 0.026)) @ Matrix.Rotation(math.radians(-17 * sx), 4, 'Y')
                    @ Matrix.Rotation(math.radians(-14 * sx), 4, 'Z'), start=o)
        o = len(g.v)
        v, f = L.tube((0.118 * sx, 0.155, -0.045), (0.128 * sx, 0.12, -0.05), 0.012, n=12, cap0='round', cap1='round')
        g.add(v, f, 1)   # blue cheek indicators (visible in the pig mask)
    # white face (stripes appear in the tiger form) with a black mask band across the eyes (pig look)
    # tiger side-of-head stripes (revealed only in the tiger form): bands sweeping down-back over the temples,
    # snapped to the nearest skull vertices so they sit on the surface
    nsk = len(L.superellipsoid(0.160, 0.155, 0.142, 2.7, 2.5, 72, 36)[0])
    sk = g.v[:nsk]

    def snap(p):
        return min(sk, key=lambda q: (q - p).length_squared) + (p - Vector((0, 0.07, 0))).normalized() * 0.003
    side = []
    for sx in (1, -1):
        for dy, hw in ((0.0, 0.015), (-0.05, 0.016), (-0.10, 0.013)):
            pts = [snap(Vector((0.13 * sx, 0.13 + dy, 0.11))), snap(Vector((0.165 * sx, 0.08 + dy, 0.02))),
                   snap(Vector((0.15 * sx, 0.04 + dy, -0.07))), snap(Vector((0.11 * sx, 0.02 + dy, -0.12)))]
            side.append((pts, [hw * 0.4, hw, hw * 0.9, 0.0]))
    g.vattr['StripeField'] = [-1.0] * len(g.v)
    PC.apply_stripes(g, side)
    for i, fc in enumerate(g.f):
        if g.mi[i] != 0:
            continue
        c = sum((g.v[k] for k in fc), Vector()) / len(fc)
        if -0.035 < c.z < 0.085 and c.y > 0.0:
            g.mi[i] = 2
    g.transform(FLIP)
    cx.part('Head_Skull_Core', hb, g, 'head', ['stripe', 'eye', 'black'])

    # ---- pig forehead dome (white) with black crest
    # dome as theta-phi cap: build with a custom direction grid (front -0.62 .. back 1.45 rad)
    def dome_S(a, b):
        d = Matrix.Rotation(b, 3, 'X') @ Matrix.Rotation(a, 3, 'Y') @ Vector((0, 0, 1))
        return PIG_C + Vector((PIG_R.x * d.x, PIG_R.y * d.y, PIG_R.z * d.z))
    verts, faces, prm = L.patch(dome_S, -0.98, 0.98, -0.80, 1.32, 26, 26)
    g = thick_patch(verts, faces, 26, 26, 0.013)
    crest = [([dome_S(0, b) + Vector((0, 0, 0.004)) for b in (-0.55, -0.25, 0.1, 0.5)], [0.010, 0.020, 0.024, 0.018])]
    for sx in (1, -1):
        crest.append(([dome_S(0.55 * sx, b) for b in (-0.55, -0.2, 0.15)], [0.006, 0.014, 0.0]))
    PC.apply_stripes(g, crest)
    place(g, rel('Head_Forehead_Dome'))
    cx.part('Head_Pig_Forehead_Dome', 'Head_Forehead_Dome', g, 'head', ['stripe'])

    # ---- pig cheeks (white) - lower face sides, swing out into tiger cheek armour
    for sd, sx in (('L', 1), ('R', -1)):
        ph0, ph1 = (0.56, 1.72) if sx > 0 else (-1.72, -0.56)
        (verts, faces, prm), Sf = ell_patch(PIG_C + Vector((0, 0.004, 0)), PIG_R + Vector((0.003, 0.003, 0.0)),
                                            1.42, 2.40, ph0, ph1, 18, 14)
        g = thick_patch(verts, faces, 18, 14, 0.013)
        # bold tiger cheek stripes sweeping back-down (hidden in the pig form by StripeReveal)
        cst = []
        for f0, f1, t0, t1, hw in ((0.40, 0.62, 1.50, 2.25, 0.017), (0.66, 0.90, 1.58, 2.30, 0.014)):
            a, b = (f0, f1) if sx > 0 else (1 - f0, 1 - f1)
            pts = []
            for k in range(4):
                s = k / 3
                q = Sf(ph0 + (ph1 - ph0) * (a + (b - a) * s), t0 + (t1 - t0) * s)
                pts.append(q + (q - PIG_C).normalized() * 0.008)
            cst.append((pts, [hw * 0.7, hw, hw * 0.75, 0.002]))
        PC.apply_stripes(g, cst)
        # silver bolts + blue indicator slot
        c = Sf((ph0 + ph1) / 2, 1.85)
        nrm = (c - PIG_C).normalized()
        PC.bolt_ring(g, c + nrm * 0.004, nrm, 0.03, 5, mat=1)
        # blue cheek indicator slot (forward of the bolt ring)
        a0, a1 = Sf(ph0 + (ph1 - ph0) * (0.18 if sx > 0 else 0.82), 1.66), Sf(ph0 + (ph1 - ph0) * (0.30 if sx > 0 else 0.70), 1.70)
        na = (a0 - PIG_C).normalized()
        v, f = L.tube(a0 + na * 0.012, a1 + na * 0.012, 0.0065, n=10, cap0='round', cap1='round')
        g.add(v, f, 2)
        place(g, rel('Head_Cheek_' + sd))
        cx.part('Head_Pig_Cheek_' + sd, 'Head_Cheek_' + sd, g, 'head', ['stripe', 'silver', 'glow'])

    # ---- snout: housing (outer ring), ring 2, face disc with two nostrils
    def oval_tube(y0, y1, rx, rz, zc, n=36, cap='flat'):
        path = [Vector((0, y0, zc)), Vector((0, y1, zc))]
        return L.sweep(path, [(rx, rz), (rx, rz)], n=n, p=2.3, up=Vector((0, 0, 1)), cap0='flat', cap1=cap)
    zc = -0.06
    g = L.Geo()
    v, f = oval_tube(0.14, 0.25, 0.088, 0.072, zc)
    g.add(v, f, 0)
    v, f = oval_tube(0.24, 0.257, 0.092, 0.076, zc)
    g.add(v, f, 1)
    place(g, rel('Head_Snout_Housing'))
    cx.part('Head_Pig_Snout_Housing', 'Head_Snout_Housing', g, 'head', ['white', 'silver'])
    g = L.Geo()
    v, f = oval_tube(0.17, 0.28, 0.080, 0.065, zc)
    g.add(v, f, 0)
    place(g, rel('Head_Snout_Ring2'))
    cx.part('Head_Pig_Snout_Ring2', 'Head_Snout_Ring2', g, 'head', ['white'])
    g = L.Geo()
    v, f = oval_tube(0.20, 0.293, 0.072, 0.058, zc, cap='flat')
    g.add(v, f, 0)
    v, f = oval_tube(0.271, 0.291, 0.075, 0.061, zc, cap='flat')
    g.add(v, f, 2)
    for sx in (1, -1):
        v, f = L.superellipsoid(0.016, 0.012, 0.024, 2.2, 2.2, 16, 8)
        o = g.add(v, f, 1)
        g.transform(Matrix.Translation((0.028 * sx, 0.297, zc + 0.002)), start=o)
    place(g, rel('Head_Snout_Face'))
    cx.part('Head_Pig_Snout_Face', 'Head_Snout_Face', g, 'head', ['white', 'black', 'silver'])

    # ---- ears: base (small tiger ear) + tip extension (makes the tall pig ear)
    for sd, sx in (('L', 1), ('R', -1)):
        for part, ol, yoff in (('Base', PC.ol_poly([(-0.056, -0.03), (0.056, -0.03), (0.034, 0.045), (0.004, 0.082), (-0.004, 0.082), (-0.034, 0.045)], 3), 0.0),
                               ('Tip', PC.ol_poly([(-0.048, -0.035), (0.048, -0.035), (0.070, 0.035), (0.050, 0.092), (0.010, 0.130), (-0.010, 0.130), (-0.050, 0.092), (-0.070, 0.035)], 3), 0.0)):
            g, surf = PC.shield(ol, Rx=0.06, Ry=0.25, thick=0.011, nr=6)
            g.vattr['StripeField'] = [-1.0] * len(g.v)
            o = len(g.v)
            inner = [(x * 0.80, y * 0.84 - 0.002) for x, y in ol]
            gi, si = PC.shield(inner, Rx=0.06, Ry=0.25, thick=0.004, nr=5)
            gi.transform(Matrix.Translation((0, 0, 0.0035)))
            g.add(gi.v, gi.f, 1)
            # ear plate faces forward: plate local Z -> head +Y, plate Y -> head up
            M = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
            if part == 'Tip':
                M = Matrix.Translation((0, -0.013, 0.05)) @ M
            g.transform(M)
            if sx < 0:
                g = PC.mirror_geo(g)
            bn = 'Head_Ear_' + sd if part == 'Base' else 'Head_Ear_Tip_' + sd
            # authored relative to the ear base frame (z-up): convert to bone space
            ear_rel = S.bones['Head_Ear_' + sd].P.inverted() @ S.bones[bn].P
            g.transform(ear_rel.inverted() @ FLIP)
            cx.part('Head_Ear_%s_%s' % (part, sd), bn, g, 'head', ['white', 'inner'])

    # ---- tiger forehead plate (striped markings)
    # broad plate that follows the dome (plate +Y points back over the crown, -Y down to the nose bridge)
    ol = PC.ol_teardrop(0.11, 0.27, 0.22, p=2.3)
    g, surf = PC.shield(ol, Rx=0.21, Ry=0.19, thick=0.012, nr=9)
    marks = []
    # central "crown" bars, short and stacked, converging toward the nose
    for i, (y, w, hw) in enumerate([(-0.065, 0.014, 0.008), (-0.040, 0.022, 0.009), (-0.012, 0.030, 0.010),
                                    (0.020, 0.024, 0.009)]):
        marks.append(([(-w, y + 0.004), (0, y - 0.004), (w, y + 0.004)], [hw * 0.45, hw, hw * 0.45]))
    marks.append(([(0, 0.045), (0, 0.095)], [0.010, 0.002]))
    for sx in (1, -1):
        # long side stripes sweeping from the crown down-forward over the temples
        marks.append(([(0.035 * sx, 0.095), (0.075 * sx, 0.05), (0.105 * sx, 0.0), (0.112 * sx, -0.03)],
                      [0.003, 0.012, 0.010, 0.0]))
        marks.append(([(0.06 * sx, 0.10), (0.10 * sx, 0.07), (0.128 * sx, 0.035)], [0.003, 0.010, 0.0]))
        marks.append(([(0.03 * sx, -0.01), (0.062 * sx, -0.035), (0.08 * sx, -0.06)], [0.002, 0.009, 0.0]))
    PC.apply_stripes(g, [([Vector((x, y, surf(x, y) + 0.002)) for x, y in pts], [h * 1.6 for h in hw]) for pts, hw in marks])
    # plate frame in z-up head coords: centre on the dome front, facing up-forward, plate +Y toward the back
    g.transform(PC.plate_frame((0, 0.0, 0.0), (0, 0.632, 0.775), (0, -0.775, 0.632)))
    g.transform(FLIP)        # now in bone space relative to the Forehead_Tiger bone origin
    cx.part('Head_Tiger_Forehead_Plate', 'Head_Forehead_Tiger', g, 'head', ['stripe'])

    # ---- brows (heavy, angled) narrow the eyes when lowered
    for sd, sx in (('L', 1), ('R', -1)):
        ol = PC.ol_poly([(-0.058, -0.018), (0.062, -0.002), (0.058, 0.03), (-0.052, 0.026)], 3)
        g, surf = PC.shield(ol, Rx=0.09, Ry=0.2, thick=0.022, nr=5)
        PC.apply_stripes(g, [([Vector((x, 0.022, surf(x, 0.022) + 0.002)) for x in (-0.05, 0.0, 0.055)],
                              [0.004, 0.014, 0.003])])
        g.transform(PC.plate_frame((0, 0.058, -0.032), (0, 0.85, 0.52), (0, -0.52, 0.85)))
        g.transform(Matrix.Rotation(math.radians(-12), 4, 'Y'))
        if sx < 0:
            g = PC.mirror_geo(g)
        g.transform(FLIP)
        cx.part('Head_Tiger_Brow_' + sd, 'Head_Brow_' + sd, g, 'head', ['stripe'])

    # ---- muzzle bridge + nose (slides forward out of the skull)
    g = L.Geo()
    path = [Vector((0, -0.03, 0.005)), Vector((0, 0.03, -0.01)), Vector((0, 0.085, -0.03)), Vector((0, 0.125, -0.045))]
    v, f = L.sweep(path, [(0.058, 0.040), (0.054, 0.040), (0.048, 0.036), (0.040, 0.030)], n=28, p=3.2,
                   up=Vector((0, 0, 1)), cap0='flat', cap1='round')
    g.add(v, f, 0)
    o = len(g.v)
    # triangular nose: wide flat top, narrowing down
    v, f = L.superellipsoid(0.040, 0.024, 0.022, 2.2, 2.6, 22, 10)
    g.add(v, f, 1)
    for i in range(o, len(g.v)):
        p = g.v[i]
        k = 0.55 + 0.45 * max(0.0, min(1.0, (p.z + 0.022) / 0.044))
        g.v[i] = Vector((p.x * k, p.y, p.z))
    g.transform(Matrix.Translation((0, 0.135, -0.03)), start=o)
    PC.apply_stripes(g, [([Vector((0, -0.02, 0.045)), Vector((0, 0.03, 0.03))], [0.009, 0.0]),
                         ([Vector((0.045, -0.02, 0.02)), Vector((0.052, 0.04, -0.005))], [0.004, 0.0]),
                         ([Vector((-0.045, -0.02, 0.02)), Vector((-0.052, 0.04, -0.005))], [0.004, 0.0])])
    g.transform(FLIP)
    cx.part('Head_Tiger_Muzzle_Bridge', 'Head_Muzzle_Bridge', g, 'head', ['stripe', 'black'])

    # ---- whisker pads (white, black whisker dots)
    for sd, sx in (('L', 1), ('R', -1)):
        g = L.Geo()
        v, f = L.superellipsoid(0.050, 0.044, 0.044, 2.2, 2.3, 24, 12)
        g.add(v, f, 0)
        dots = []
        for row, zz in enumerate((0.014, -0.002, -0.018)):
            for k in range(3):
                x = (0.014 + 0.013 * k) * sx
                dots.append(([Vector((x, 0.041 - 0.007 * k, zz)), Vector((x + 0.0005 * sx, 0.041 - 0.007 * k, zz))],
                             [0.004, 0.004]))
        PC.apply_stripes(g, dots)
        g.transform(FLIP)
        cx.part('Head_Tiger_Whisker_Pad_' + sd, 'Head_Whisker_Pad_' + sd, g, 'head', ['stripe'])

    # ---- upper teeth carrier + fangs
    g = L.Geo()
    path = [Vector((-0.055, -0.02, 0.0)), Vector((-0.035, 0.035, 0.0)), Vector((0.035, 0.035, 0.0)), Vector((0.055, -0.02, 0.0))]
    v, f = L.sweep(path, [(0.012, 0.01)] * 4, n=12, p=2.5, up=Vector((0, 0, 1)), cap0='round', cap1='round')
    g.add(v, f, 0)
    for k in range(4):
        x = (-0.018 + 0.012 * k)
        v, f = PC.fang(0.016, 0.0055, 0.2)
        o = g.add(v, f, 1)
        g.transform(Matrix.Translation((x, 0.04, -0.006)), start=o)
    g.transform(FLIP)
    cx.part('Head_Tiger_Upper_Teeth', 'Head_Upper_Teeth', g, 'head', ['titanium', 'tooth'])
    for sd, sx in (('L', 1), ('R', -1)):
        g = L.Geo()
        v, f = PC.fang(0.068, 0.0125, 0.5)
        g.add(v, f, 0)
        g.transform(FLIP)
        cx.part('Head_Tiger_Fang_Upper_' + sd, 'Head_Fang_Upper_' + sd, g, 'head', ['tooth'])

    # ---- lower jaw (white chin armour, graphite mouth, lower fangs)
    g = L.Geo()
    path = [Vector((0, -0.02, 0.0)), Vector((0, 0.07, -0.03)), Vector((0, 0.155, -0.05)), Vector((0, 0.232, -0.055))]
    v, f = L.sweep(path, [(0.08, 0.036), (0.077, 0.042), (0.066, 0.042), (0.05, 0.034)], n=28, p=2.6,
                   up=Vector((0, 0, 1)), cap0='flat', cap1='round')
    g.add(v, f, 0)
    o = len(g.v)
    path2 = [Vector((0, 0.02, -0.006)), Vector((0, 0.11, -0.026)), Vector((0, 0.205, -0.032))]
    v, f = L.sweep(path2, [(0.055, 0.012), (0.05, 0.014), (0.032, 0.012)], n=20, p=2.6, up=Vector((0, 0, 1)),
                   cap0='round', cap1='round')
    g.add(v, f, 1)
    g.transform(Matrix.Translation((0, 0, 0.022)), start=o)
    PC.apply_stripes(g, [([Vector((0.07 * s, 0.05, -0.04)), Vector((0.06 * s, 0.14, -0.07))], [0.004, 0.0]) for s in (1, -1)])
    for k in range(5):
        x = -0.024 + 0.012 * k
        if k == 2:
            continue
        v, f = PC.fang(0.012, 0.005, 0.15)
        oo = g.add(v, f, 2)
        g.transform(Matrix.Translation((x, 0.212, -0.03)) @ Matrix.Scale(-1, 4, Vector((0, 0, 1))), start=oo)
    g.transform(FLIP)
    cx.part('Head_Tiger_Lower_Jaw', 'Jaw_CTRL', g, 'head', ['stripe', 'black', 'tooth'])
    for sd, sx in (('L', 1), ('R', -1)):
        g = L.Geo()
        v, f = PC.fang(0.042, 0.0105, 0.4)
        g.add(v, f, 0)
        g.transform(Matrix.Scale(-1, 4, Vector((0, 0, 1))))
        g.transform(FLIP)
        cx.part('Head_Tiger_Fang_Lower_' + sd, 'Jaw_Fang_' + sd, g, 'head', ['tooth'])

    # ---- cheek ruff blades (3 striped blades per side fanning back)
    for sd, sx in (('L', 1), ('R', -1)):
        g = L.Geo()
        for k, (ang, ln) in enumerate(((-22, 0.14), (6, 0.155), (34, 0.12))):
            ol = PC.ol_poly([(-0.04, 0.0), (0.04, 0.0), (0.018, ln), (-0.012, ln)], 3)
            gg, surf = PC.shield(ol, Rx=0.08, Ry=0.3, thick=0.009, nr=5)
            PC.apply_stripes(gg, [([Vector((0.0, ln * 0.45, surf(0, ln * 0.45) + 0.002)), Vector((0.0, ln * 0.62, surf(0, ln * 0.62) + 0.002))],
                                   [0.017, 0.0])])
            # blade lies on the cheek side: plate normal +X, blade grows backward-down
            M = PC.plate_frame((0, 0, 0), (1, 0.15, -0.1), (0, -math.cos(math.radians(ang)), -math.sin(math.radians(ang))))
            gg.transform(Matrix.Translation((0.005 * k, 0.02 - 0.012 * k, 0.03 - 0.03 * k)) @ M)
            g.add(gg.v, gg.f, 0, {'StripeField': gg.vattr['StripeField']})
        if sx < 0:
            g = PC.mirror_geo(g)
        g.transform(FLIP)
        cx.part('Head_Tiger_Cheek_Blades_' + sd, 'Head_Cheek_Blade_' + sd, g, 'head', ['stripe'])
