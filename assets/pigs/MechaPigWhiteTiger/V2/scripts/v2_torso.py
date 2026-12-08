"""Torso: internal frame, telescopic spine, waist bands, pig shell, shared shoulder/haunch armour."""
import math
from mathutils import Vector, Matrix
import v2_lib as L
import v2_parts_core as PC

TAU = math.tau
PIG_AXIS_Z = 0.355


def SP(u, v, dr=0.0):
    """Pig barrel surface (pig world). u 0 front .. 1 rump, v 0 top, +pi/2 left (+X)."""
    y = -0.17 + 0.575 * u
    e = max(1e-4, (1 - abs(2 * u - 1) ** 3.0)) ** 0.45
    a, b = 0.240 * e + dr, 0.228 * e + dr          # narrower than tall (Ref03 front/top views)
    s, c = math.sin(v), math.cos(v)
    return Vector((a * math.copysign(abs(s) ** (2 / 2.3), s), y, PIG_AXIS_Z + b * math.copysign(abs(c) ** (2 / 2.3), c)))


def tiger_axis(y):
    """Tiger spine axis height (tiger world)."""
    ys = [0.70, 0.50, 0.38, 0.232, 0.084, -0.064, -0.212, -0.36, -0.52]
    zs = [0.63, 0.625, 0.645, 0.665, 0.672, 0.672, 0.668, 0.660, 0.655]
    if y >= ys[0]:
        return zs[0]
    for i in range(len(ys) - 1):
        if ys[i] >= y >= ys[i + 1]:
            f = (ys[i] - y) / (ys[i] - ys[i + 1])
            return zs[i] + (zs[i + 1] - zs[i]) * f
    return zs[-1]


def barrel_frame(u, v, dr=0.0):
    """Plate frame on the pig barrel: Z = outward normal, Y = tangent toward the back ridge."""
    e = 1e-3
    p = SP(u, v, dr)
    du = SP(u + e, v, dr) - SP(u - e, v, dr)
    dv = SP(u, v + e, dr) - SP(u, v - e, dr)
    n = -du.cross(dv).normalized()
    up = (dv * (-1.0 if v > 0 else 1.0)).normalized()
    return PC.plate_frame(p, n, up)


def rot_about_y(angle, pivot_from, pivot_to):
    return (Matrix.Translation(pivot_to) @ Matrix.Rotation(angle, 4, 'Y') @ Matrix.Translation(-Vector(pivot_from)))


# ----------------------------------------------------------------------------------------------- bones
def bones(S):
    A = S.add
    pf = PC.plate_frame
    # shared shoulder plates (white, striped top third) slide along the scapula rail
    for sd, sx in (('L', 1), ('R', -1)):
        A('Armor_Shoulder_' + sd, 'Chest_CTRL',
          P=barrel_frame(0.25, 1.72 * sx, 0.042),
          T=pf((0.272 * sx, -0.37, 0.66), (1 * sx, -0.12, 0.22), (-0.04 * sx, 0.34, 0.94)),
          win=(0.25, 0.80), coll='Armor', shape='diamond', shape_scale=0.12,
          keys=[(0.12, 0.0, Matrix()), (0.25, 0.0, Matrix.Translation((0, 0, 0.018))),
                (0.45, 0.25, Matrix.Translation((0, 0, 0.07)) @ Matrix.Rotation(math.radians(-25), 4, 'Y')),
                (0.65, 0.65, Matrix.Translation((0, 0, 0.05)) @ Matrix.Rotation(math.radians(-12), 4, 'Y')),
                (0.85, 0.97, Matrix.Translation((0, 0, 0.01))), (0.95, 1.0, Matrix())])
        A('Armor_Haunch_' + sd, 'Pelvis_CTRL',
          P=barrel_frame(0.78, 1.70 * sx, 0.042),
          T=pf((0.265 * sx, 0.50, 0.58), (1 * sx, 0.22, 0.10), (0, -0.30, 1)),
          win=(0.25, 0.80), coll='Armor', shape='diamond', shape_scale=0.12,
          keys=[(0.12, 0.0, Matrix()), (0.25, 0.0, Matrix.Translation((0, 0, 0.018))),
                (0.45, 0.25, Matrix.Translation((0, 0, 0.07)) @ Matrix.Rotation(math.radians(25), 4, 'Y')),
                (0.65, 0.65, Matrix.Translation((0, 0, 0.05))),
                (0.85, 0.97, Matrix.Translation((0, 0, 0.01))), (0.95, 1.0, Matrix())])
        # black pig saddle halves rotate down around the body axis and become the tiger belly armour
        c_p = SP(0.52, 0.70)
        Pm = pf(c_p, Vector((math.sin(0.7) * sx, 0, math.cos(0.7))), (0, -1, 0))
        ang = math.radians(112) * sx
        Tm = (Matrix.Translation((0, 0.13, tiger_axis(0.13) + 0.03)) @ Matrix.Rotation(math.radians(5), 4, 'X')
              @ Matrix.Translation((0, -0.13, -(tiger_axis(0.13) + 0.03)))
              @ rot_about_y(ang, (0, 0.10, PIG_AXIS_Z), (0, 0.10 + 0.032, tiger_axis(0.13) + 0.03)) @ Pm)
        if sd == 'R':
            Tm = Tm @ Matrix.Translation((0, 0, 0.007))
        # the saddle also retracts (0.75 cross-section) so it tucks inside the slimmer tiger belly line
        A('Armor_Saddle_' + sd, 'Spine_03', P=Pm, T=Tm, win=(0.18, 0.62), coll='Armor', shape='diamond',
          shape_scale=0.12, tscale=(0.75, 0.92, 0.75),
          keys=[(0.10, 0.0, Matrix()), (0.20, 0.0, Matrix.Translation((0, 0, 0.02))),
                (0.32, 0.18, Matrix.Translation((0, 0, 0.06))), (0.45, 0.55, Matrix.Translation((0, 0, 0.06))),
                (0.56, 0.92, Matrix.Translation((0, 0, 0.015))), (0.64, 1.0, Matrix())])
        # black side panels fold under the chest as keel armour
        c_s = SP(0.49, 1.85 * sx)
        Pm2 = pf(c_s, Vector((math.sin(1.85) * sx, 0, math.cos(1.85))), (0, -1, 0))
        Tm2 = pf((0.105 * sx, -0.33, 0.445), (0.55 * sx, -0.1, -1), (0, -1, 0.1))
        A('Armor_Side_' + sd, 'Chest_CTRL', P=Pm2, T=Tm2, win=(0.2, 0.66), coll='Armor', shape='diamond',
          shape_scale=0.1,
          keys=[(0.10, 0.0, Matrix()), (0.22, 0.0, Matrix.Translation((0, 0, 0.02))),
                (0.40, 0.3, Matrix.Translation((0, 0, 0.07))), (0.58, 0.9, Matrix.Translation((0, 0, 0.02))),
                (0.66, 1.0, Matrix())])
    # tiger-only top plates stowed inside the pig body
    A('Armor_Withers', 'Chest_CTRL', P=pf((0, 0.02, 0.40), (0, -0.05, 1), (0, -1, 0)),
      T=pf((0, -0.36, 0.885), (0, 0.05, 1), (0, -1, 0)), win=(0.40, 0.86), coll='Armor', shape='diamond',
      shape_scale=0.12, pscale=(0.5, 0.5, 0.5))   # the wide hump plate folds small inside the pig
    A('Armor_Rump_Top', 'Pelvis_CTRL', P=pf((0, 0.19, 0.41), (0, 0.1, 1), (0, -1, 0)),
      T=pf((0, 0.49, 0.835), (0, 0.15, 1), (0, -1, 0)), win=(0.40, 0.86), coll='Armor', shape='diamond',
      shape_scale=0.12)
    A('Armor_Rump_Cap', 'Pelvis_CTRL', P=pf((0, 0.41, 0.335), (0, 1, -0.05), (0, 0, 1)),
      T=pf((0, 0.67, 0.585), (0, 1, -0.25), (0, 0.2, 1)), win=(0.30, 0.75), coll='Armor', shape='diamond',
      shape_scale=0.12, tscale=(0.10, 0.10, 0.10))   # tiger: the black cap shrinks away (Ref03 rump is striped)
    # tiger rump rear plate: stowed small inside the pig barrel, covers the hip frame from behind in the tiger
    A('Armor_Rump_Rear', 'Pelvis_CTRL', P=pf((0, 0.22, 0.42), (0, 1, 0.0), (0, 0, 1)),
      T=pf((0, 0.645, 0.615), (0, 1, 0.12), (0, 0, 1)), win=(0.42, 0.86), coll='Armor', shape='diamond',
      shape_scale=0.12, pscale=(0.3, 0.3, 0.3))
    A('Armor_Chest_Front', 'Chest_CTRL', P=pf((0, -0.205, 0.20), (0, -1, -0.45), (0, -0.3, 1)),
      T=pf((0, -0.535, 0.505), (0, -1, -0.65), (0, -0.4, 1)), win=(0.30, 0.78), coll='Armor', shape='diamond',
      shape_scale=0.12)
    A('Armor_Belly', 'Spine_03', P=pf((0, 0.07, 0.122), (0, 0, -1), (0, -1, 0)),
      T=pf((0, 0.11, 0.455), (0, 0, -1), (0, -1, 0)), win=(0.30, 0.70), coll='Armor', shape='diamond',
      shape_scale=0.12)
    # neck telescopic collar stage
    A('Neck_Collar_Stage2', 'Neck_CTRL', Prel=Matrix(), Trel=Matrix.Translation((0, 0.075, 0)), length=0.04,
      win=(0.5, 0.82), coll='Telescopic', shape='box', shape_scale=0.4)
    # energy core control (FX)
    A('Energy_Core_CTRL', 'Chest_CTRL', Prel=Matrix.Translation((0, 0.0, -0.06)),
      Trel=Matrix.Translation((0, 0.0, -0.08)), length=0.04, win=(0.3, 0.7), coll='FX', shape='diamond',
      shape_scale=0.15)


# ----------------------------------------------------------------------------------------------- stripes
def shoulder_stripes(top_y=0.17, h=0.36, w=0.24):
    curves = []
    for i, (y0, x0, x1, hw) in enumerate([(0.17, -0.11, 0.08, 0.024), (0.112, -0.13, 0.10, 0.021),
                                          (0.058, -0.12, 0.06, 0.016)]):
        pts = []
        n = 8
        for k in range(n):
            t = k / (n - 1)
            x = x0 + (x1 - x0) * t
            y = y0 - 0.06 * t - 0.025 * math.sin(math.pi * t)
            pts.append((x, y))
        curves.append((pts, PC.taper(n, hw, start=0.25, tip=0.0)))
    return curves


def lift_curves(curves2d, surf, zoff=0.0):
    out = []
    for pts, hw in curves2d:
        out.append(([Vector((x, y, surf(x, y) + zoff)) for x, y in pts], hw))
    return out


def band_stripes(y0, y1, rx, rz, zc, seed=0):
    """Two stripes per waist band, from near the spine down each side (tiger world coords)."""
    curves = []
    for k, (fy, vend, hw) in enumerate([(0.06, 2.3, 0.058), (0.48, 2.0, 0.050)]):
        for sx in (1, -1):
            pts = []
            n = 10
            for i in range(n):
                t = i / (n - 1)
                v = (0.12 + (vend - 0.12) * t) * sx
                y = y0 + (y1 - y0) * (fy + 0.42 * t + 0.07 * math.sin(3.4 * t + seed))
                s, c = math.sin(v), math.cos(v)
                x = rx * math.copysign(abs(s) ** (2 / 2.3), s)
                z = zc + rz * math.copysign(abs(c) ** (2 / 2.3), c)
                pts.append(Vector((x * 1.02, y, z + (0.004 if c > 0 else -0.004))))
            curves.append((pts, PC.taper(n, hw, start=0.15, tip=0.45)))
    return curves


# ----------------------------------------------------------------------------------------------- geometry
def geometry(cx):
    S, M = cx.S, cx.M
    # ---- spine core: vertebra blocks + nested telescopic tubes + light rail (rides on each spine bone)
    for i in range(1, 6):
        n = 'Spine_%02d' % i
        b = S.bones[n]
        lt = (S.bones['Chest_CTRL' if i == 5 else 'Spine_%02d' % (i + 1)].T.translation - b.T.translation).length
        g = L.Geo()
        v, f = L.superellipsoid(0.085, 0.035, 0.07, 3.0, 3.0, 20, 10)
        g.add(v, f, 0)
        r = 0.05 - 0.005 * i
        v, f = L.tube((0, 0, 0), (0, lt * 0.98, 0), r * 0.62, r * 0.55, n=18, cap0='flat', cap1='flat')
        g.add(v, f, 1)
        for sx in (1, -1):
            v, f = L.tube((0.05 * sx, 0.01, 0.045), (0.05 * sx, lt * 0.95, 0.045), 0.009, n=10)
            g.add(v, f, 1)
        v, f = L.tube((0, -0.02, 0.072), (0, 0.03, 0.072), 0.008, n=10)
        g.add(v, f, 2)
        cx.part('Mech_Spine_Vertebra_%02d' % i, n, g, 'core', ['titanium', 'silver', 'glow'])
    # ---- chest core and hip core (dark internal frames)
    g = L.Geo()
    v, f = L.superellipsoid(0.165, 0.15, 0.17, 2.6, 2.8, 32, 16)
    g.add(v, f, 0)
    v, f = L.tube((0, -0.13, -0.05), (0, -0.165, -0.05), 0.055, n=28, cap0='flat', cap1='flat')
    g.add(v, f, 1)
    v, f = L.tube((0, -0.16, -0.05), (0, -0.172, -0.05), 0.038, n=28, cap0='flat', cap1='flat')
    g.add(v, f, 2)
    g.transform(Matrix.Translation((0, -0.03, -0.03)))
    # white ceramic shell: it shows between the neck collars and the withers in the tiger (ref: white chest)
    cx.part('Mech_Chest_Frame', 'Chest_CTRL', g, 'core', ['white', 'silver', 'energy'])
    g = L.Geo()
    v, f = L.superellipsoid(0.15, 0.14, 0.15, 2.6, 2.8, 32, 16)
    g.add(v, f, 0)
    g.transform(Matrix.Translation((0, 0.03, -0.03)))
    cx.part('Mech_Hip_Frame', 'Pelvis_CTRL', g, 'core', ['titanium'])
    # ---- energy core (glowing cylinder + rings) on its FX control
    g = L.Geo()
    v, f = L.tube((-0.05, 0, 0), (0.05, 0, 0), 0.03, n=24)
    g.add(v, f, 0)
    for xx in (-0.055, 0.055):
        v, f = L.tube((xx - 0.008, 0, 0), (xx + 0.008, 0, 0), 0.042, n=24)
        g.add(v, f, 1)
    cx.part('Mech_Energy_Core', 'Energy_Core_CTRL', g, 'core', ['energy', 'silver'])

    # ---- telescopic waist bands (tiger world authoring, striped)
    bands = [('Spine_05', -0.255, -0.075, 0.255, 0.250), ('Spine_04', -0.115, 0.065, 0.240, 0.226),
             ('Spine_03', 0.025, 0.205, 0.226, 0.204), ('Spine_02', 0.165, 0.345, 0.215, 0.186)]
    for k, (bn, y0, y1, rx, rz) in enumerate(bands):
        zc = tiger_axis((y0 + y1) / 2) + 0.18 - rz       # common top line, belly tucks up toward the hips
        g, Sf = PC.arc_band(y0, y1, rx, rz, -2.70, 2.70, thick=0.011, nu=14, nv=52, flare=0.035, zc=zc, lip=0.02)
        PC.apply_stripes(g, band_stripes(y0, y1, rx, rz, zc, seed=k))
        cx.part('Armor_Waist_Band_%d' % (k + 1), bn, g, 'torso', ['stripe'], space='T')
    # withers: domed shoulder hump (Ref03 side view: the shoulders are the highest point), wraps down over the
    # scapulae and fades flush into the body front and back
    ol = PC.ol_superellipse(0.58, 0.42, 2.6, n=96)
    g, surf = PC.shield(ol, Rx=0.20, Ry=0.42, thick=0.013, nr=18)
    wc = []
    for j, fy in enumerate((-0.12, -0.02, 0.08)):
        for sx in (1, -1):
            pts = [((0.03 + 0.032 * i) * sx, fy - 0.02 * i) for i in range(9)]
            wc.append((pts, PC.taper(9, 0.034 - 0.003 * j, start=0.4, tip=0.3)))
    PC.apply_stripes(g, lift_curves(wc, surf, 0.002))
    g.transform(PC.plate_frame((0, -0.37, 0.945), (0, 0.12, 1), (0, -1, 0)))
    cx.part('Armor_Withers_Plate', 'Armor_Withers', g, 'torso', ['stripe'], space='T')
    # ---- withers + rump top (tiger only, striped)
    for nm, bn, y0, y1, rx, rz in (('Armor_Rump_Top_Plate', 'Armor_Rump_Top', 0.345, 0.63, 0.258, 0.206),):
        zc = tiger_axis((y0 + y1) / 2) - 0.0 + (0.0 if 'Withers' in nm else -0.005)
        top = 0.835
        zc = top - rz
        g, Sf = PC.arc_band(y0, y1, rx, rz, -1.05, 1.05, thick=0.012, nu=14, nv=28, flare=0.05, zc=zc)
        curves = []
        for j, fy in enumerate((0.22, 0.52, 0.80)):
            for sx in (1, -1):
                pts = []
                for i in range(8):
                    t = i / 7
                    v = (0.10 + 1.0 * t) * sx
                    y = y0 + (y1 - y0) * (fy + 0.08 * t)
                    pts.append(Sf(y, v) + Vector((0, 0, 0.003)))
                curves.append((pts, PC.taper(8, 0.040 - 0.004 * j, start=0.5, tip=0.5)))
        PC.apply_stripes(g, curves)
        cx.part(nm, bn, g, 'torso', ['stripe'], space='T')

    # ---- shared shoulder plates (teardrop shield; stripes on the upper third)
    for sd, sx in (('L', 1), ('R', -1)):
        ol = PC.ol_teardrop(0.28, 0.15, 0.40, p=2.4)
        g, surf = PC.shield(ol, Rx=0.24, Ry=0.22, thick=0.015, nr=9)
        PC.apply_stripes(g, lift_curves(shoulder_stripes(), surf, 0.002))
        o = len(g.v)
        PC.hub(0.045, 0.012, 'Z', at=(0, -0.085, surf(0, -0.085) + 0.004), g=g, mat=1, ring_r=0.028, ring_mat=2)
        PC.bolt_ring(g, (0, -0.085, surf(0, -0.085) + 0.010), (0, 0, 1), 0.036, 6, mat=1)
        v, f = L.tube((0.0, -0.17, surf(0, -0.17)), (0.0, -0.13, surf(0, -0.13) + 0.002), 0.006, n=8)
        if sx < 0:
            g = PC.mirror_geo(g)
        cx.part('Armor_Shoulder_Blade_' + sd, 'Armor_Shoulder_' + sd, g, 'shoulder', ['stripe', 'silver', 'glow'])
        # haunch plate (rounded; stripes on upper-front arc)
        ol = PC.ol_superellipse(0.33, 0.31, 2.3)
        g, surf = PC.shield(ol, Rx=0.24, Ry=0.24, thick=0.015, nr=9)
        hc = []
        for j, (r, a0, a1, hw) in enumerate([(0.145, 0.25, 1.55, 0.024), (0.105, 0.35, 1.45, 0.020),
                                             (0.066, 0.5, 1.35, 0.015)]):
            pts = []
            for i in range(9):
                t = i / 8
                a = a0 + (a1 - a0) * t
                pts.append((-math.cos(a) * r * 0.95 - 0.015, math.sin(a) * r + 0.035))
            hc.append((pts, PC.taper(9, hw, start=0.35, tip=0.05)))
        PC.apply_stripes(g, lift_curves(hc, surf, 0.002))
        PC.hub(0.048, 0.012, 'Z', at=(0.01, -0.035, surf(0.01, -0.035) + 0.004), g=g, mat=1, ring_r=0.03, ring_mat=2)
        PC.bolt_ring(g, (0.01, -0.035, surf(0.01, -0.035) + 0.010), (0, 0, 1), 0.039, 6, mat=1)
        if sx < 0:
            g = PC.mirror_geo(g)
        cx.part('Armor_Haunch_' + sd + '_Plate', 'Armor_Haunch_' + sd, g, 'torso', ['stripe', 'silver', 'glow'])
        # pig saddle half (black) authored on the pig barrel
        v0, v1 = (0.03, 2.55) if sx > 0 else (-2.55, -0.03)

        def sad(u, v):
            return SP(u, v, 0.012)
        verts, faces, prm = L.patch(sad, 0.03, 0.95, v0, v1, 32, 30)
        vv, ff = L.solidify_patch(verts, faces, 32, 30, 0.013, normal_sign=1.0)
        g = L.Geo()
        g.add(vv, ff, 0)
        # patchwork like the reference: white panels over the shoulders (front top), black spine line + rump
        for i, fc in enumerate(g.f):
            c = sum((g.v[k] for k in fc), Vector()) / len(fc)
            u = (c.y + 0.17) / 0.575
            vv_ = abs(math.atan2(c.x, c.z - PIG_AXIS_Z))
            if 0.12 < u < 0.62 and 0.05 < vv_ < 0.62:          # white plate row along the spine (Ref03 top view)
                g.mi[i] = 1
        cx.part('Armor_Pig_Saddle_' + sd, 'Armor_Saddle_' + sd, g, 'torso', ['black', 'white'], space='P')
        # pig side panel (black rounded shield with bolts and an ice-blue light slit)
        ol = PC.ol_superellipse(0.20, 0.15, 3.2)
        g, surf = PC.shield(ol, Rx=0.9, Ry=0.2, thick=0.013, nr=7)
        PC.bolt_ring(g, (0, 0, surf(0, 0) + 0.004), (0, 0, 1), 0.058, 6, mat=1)
        v, f = L.tube((-0.06, -0.045, surf(0, -0.045) - 0.002), (0.06, -0.045, surf(0, -0.045) - 0.002), 0.0045,
                      n=10, cap0='round', cap1='round')
        g.add(v, f, 2)
        c_s = SP(0.49, 1.85 * sx, 0.026)
        nrm = Vector((math.sin(1.85) * sx, 0, math.cos(1.85))).normalized()
        g.transform(PC.plate_frame(c_s, nrm, (0, 0, 1)))
        cx.part('Armor_Pig_Side_Panel_' + sd, 'Armor_Side_' + sd, g, 'torso', ['black', 'silver', 'glow'], space='P')

    # spine light strip under the saddle seam (visible as the blue line along the pig back)
    g = L.Geo()
    v, f = L.tube((0, -0.10, 0.497), (0, 0.33, 0.497), 0.0055, n=10, cap0='round', cap1='round')
    g.add(v, f, 0)
    cx.part('FX_Pig_Back_Light_Strip', 'Spine_03', g, 'torso', ['glow'], space='P')

    # rump cap (black dome + blue light ring)
    ol = PC.ol_superellipse(0.25, 0.23, 2.2)
    g, surf = PC.shield(ol, Rx=0.16, Ry=0.16, thick=0.014, nr=8)
    v, f = L.tube((0, 0, surf(0, 0) - 0.006), (0, 0, surf(0, 0) + 0.006), 0.035, n=28)
    g.add(v, f, 1)
    v, f = L.tube((0, 0, surf(0, 0) + 0.004), (0, 0, surf(0, 0) + 0.009), 0.022, n=28)
    g.add(v, f, 2)
    cx.part('Armor_Rump_Cap_Plate', 'Armor_Rump_Cap', g, 'torso', ['black', 'silver', 'glow'])
    # tiger rump rear plate (white, bold stripes curving down each buttock like Ref03 back view)
    ol = PC.ol_superellipse(0.40, 0.34, 2.4, n=96)
    g, surf = PC.shield(ol, Rx=0.26, Ry=0.24, thick=0.014, nr=18)
    rc = []
    for sx in (1, -1):
        for j, (x0, hw) in enumerate(((0.045, 0.026), (0.100, 0.028), (0.152, 0.022))):
            pts = [((x0 + 0.01 * i) * sx, 0.15 - 0.075 * i) for i in range(5)]
            rc.append((pts, PC.taper(5, hw, start=0.3, tip=0.1)))
    PC.apply_stripes(g, lift_curves(rc, surf, 0.002))
    cx.part('Armor_Rump_Rear_Plate', 'Armor_Rump_Rear', g, 'torso', ['stripe'])
    # chest front plate (white) and belly (graphite)
    ol = PC.ol_superellipse(0.24, 0.17, 2.6)
    g, surf = PC.shield(ol, Rx=0.20, Ry=0.30, thick=0.014, nr=8)
    PC.bolt_ring(g, (0, 0, surf(0, 0) + 0.004), (0, 0, 1), 0.07, 8, mat=1)
    cx.part('Armor_Chest_Front_Plate', 'Armor_Chest_Front', g, 'torso', ['white', 'silver'])
    ol = PC.ol_superellipse(0.25, 0.44, 2.6)
    g, surf = PC.shield(ol, Rx=0.24, Ry=0.9, thick=0.013, nr=8)
    cx.part('Armor_Belly_Plate', 'Armor_Belly', g, 'torso', ['black'])
    # neck collars (two telescopic striped rings)
    for k, (bn, y0, y1, r) in enumerate((('Neck_CTRL', -0.01, 0.075, 0.125), ('Neck_Collar_Stage2', -0.005, 0.08, 0.112))):
        g, Sf = PC.arc_band(y0, y1, r, r * 0.95, -2.3, 2.3, thick=0.010, nu=8, nv=36, flare=0.04, zc=0.0)
        curves = []
        for sx in (1, -1):
            pts = [Sf(y0 + (y1 - y0) * 0.5, (0.15 + 1.6 * t) * sx) * 1.02 for t in [i / 6 for i in range(7)]]
            curves.append((pts, PC.taper(7, 0.022, 0.2, tip=0.0)))
        PC.apply_stripes(g, curves)
        g.transform(Matrix.Rotation(math.pi, 4, 'Y'))
        cx.part('Armor_Neck_Collar_%d' % (k + 1), bn, g, 'torso', ['stripe'])
