"""Reusable farmhouse parts. Every function adds geometry to a builder `b` (fh_lib.B).
Module-style parts (windows, lanterns, props) are built around the origin facing -Y and are
instanced with a matrix; architecture is built directly in world coordinates."""
import math
from mathutils import Vector, Matrix
from fh_lib import B, mat, T, Rx, Ry, Rz, _M, arc


def palette():
    return dict(
        red=mat("M_RedWood", (0.43, 0.030, 0.022), 0.62),
        groove=mat("M_RedWoodGroove", (0.25, 0.016, 0.012), 0.7),
        trim=mat("M_WoodTrim", (0.62, 0.30, 0.075), 0.55),
        wood=mat("M_NaturalWood", (0.40, 0.21, 0.085), 0.65),
        dwood=mat("M_DarkWood", (0.17, 0.085, 0.04), 0.7),
        cream=mat("M_DoorCream", (0.86, 0.72, 0.52), 0.55),
        roof=mat("M_GreenRoof", (0.03, 0.155, 0.065), 0.5),
        roof2=mat("M_GreenRoofDark", (0.018, 0.095, 0.04), 0.55),
        snow=mat("M_Snow", (0.93, 0.95, 1.0), 0.42),
        stone=mat("M_GrayStone", (0.47, 0.47, 0.50), 0.8),
        stone2=mat("M_LightStone", (0.66, 0.65, 0.66), 0.78),
        gold=mat("M_Gold", (1.0, 0.66, 0.20), 0.28, 1.0),
        steel=mat("M_Steel", (0.72, 0.74, 0.77), 0.25, 1.0),
        dsteel=mat("M_DarkSteel", (0.22, 0.23, 0.25), 0.4, 1.0),
        glass=mat("M_Glass", (0.62, 0.80, 0.88), 0.03, 0.0, alpha=0.22),
        glow=mat("M_WindowGlow", (1.0, 0.70, 0.30), 0.3, emit=(1.0, 0.66, 0.28), emit_strength=5.0),
        brick=mat("M_Brick", (0.40, 0.065, 0.04), 0.82),
        brick2=mat("M_BrickDark", (0.27, 0.04, 0.025), 0.85),
        hay=mat("M_Hay", (0.86, 0.64, 0.20), 0.85),
        hay2=mat("M_HayDark", (0.62, 0.42, 0.10), 0.85),
        sack=mat("M_Sack", (0.88, 0.80, 0.62), 0.9),
        holly=mat("M_Holly", (0.03, 0.30, 0.08), 0.45),
        leaf=mat("M_PlantLeaf", (0.10, 0.42, 0.08), 0.5),
        berry=mat("M_Berry", (0.75, 0.01, 0.02), 0.3),
        bow=mat("M_RedRibbon", (0.78, 0.02, 0.04), 0.4),
        soil=mat("M_Soil", (0.16, 0.08, 0.04), 0.9),
        yellow=mat("M_HazardYellow", (1.0, 0.72, 0.02), 0.5),
        black=mat("M_HazardBlack", (0.02, 0.02, 0.02), 0.6),
        smoke=mat("M_Smoke", (0.92, 0.92, 0.94), 1.0),
    )


# ======================================================================= walls & roofs
def plank_wall(b, P, x0, x1, y0, y1, z0, z1, faces=("-Y",), step=0.24):
    """Red board wall: solid box + darker vertical batten strips on the listed outer faces."""
    b.box2(P["red"], x0, x1, y0, y1, z0, z1)
    for f in faces:
        if f in ("-Y", "+Y"):
            y = y0 - 0.006 if f == "-Y" else y1 + 0.006
            n = max(1, int((x1 - x0) / step))
            for i in range(1, n):
                x = x0 + (x1 - x0) * i / n
                b.box(P["groove"], (0.022, 0.014, z1 - z0 - 0.02), loc=(x, y, (z0 + z1) / 2))
        else:
            x = x0 - 0.006 if f == "-X" else x1 + 0.006
            n = max(1, int((y1 - y0) / step))
            for i in range(1, n):
                y = y0 + (y1 - y0) * i / n
                b.box(P["groove"], (0.014, 0.022, z1 - z0 - 0.02), loc=(x, y, (z0 + z1) / 2))
    return b


def gable(b, P, xL, xR, zb, zt, y, thick=0.09, face="-Y", trim=True, gold=True, axis="X", step=0.24):
    """Triangular gable end in the XZ plane at depth y (axis='X'), or in the YZ plane at x=y (axis='Y')."""
    M = T((0, y, 0)) if axis == "X" else T((y, 0, 0)) @ Rz(90)
    xm = (xL + xR) / 2
    b.prism(P["red"], [(xL, zb), (xR, zb), (xm, zt)], thick, M)
    s = -1 if face in ("-Y", "+X") else 1   # local -Y is world -Y (axis X) or world +X (axis Y)
    n =max(1, int((xR - xL) / step))
    for i in range(1, n):
        x = xL + (xR - xL) * i / n
        top = zt - abs(x - xm) * (zt - zb) / (xm - xL) - 0.05
        if top - zb > 0.08:
            b.box(P["groove"], (0.022, 0.014, top - zb), M=M @ T((x, s * (thick / 2 + 0.006), (zb + top) / 2)))
    if trim:
        L = math.hypot(xm - xL, zt - zb)
        a = math.degrees(math.atan2(zt - zb, xm - xL))
        for sx, xc in ((1, (xL + xm) / 2), (-1, (xR + xm) / 2)):
            b.box(P["trim"], (L + 0.08, thick + 0.05, 0.09), M=M @ T((xc, 0, (zb + zt) / 2 - 0.03)) @ Ry(-sx * a))
            if gold:
                b.box(P["gold"], (L + 0.06, 0.02, 0.025),
                      M=M @ T((xc, s * (thick / 2 + 0.035), (zb + zt) / 2 - 0.03)) @ Ry(-sx * a))
    return b


def gable_roof(P, cx, cy, hs, depth, He, Hr, ovL=0.16, ovR=0.16, ovY=0.16, rz=0.0, drips=True, t=0.085,
               rows=5):
    """Returns dict of builders + pivots: panel_L/R (pivot ridge), snow_L/R, ridge.
    Local frame: x across the span, y along the ridge; world = T(cx,cy) @ Rz(rz)."""
    W = T((cx, cy, 0)) @ Rz(rz)
    a = math.atan2(Hr - He, hs)
    ca, sa = math.cos(a), math.sin(a)
    R = Vector((0, 0, Hr))
    D = depth + 2 * ovY
    out = {}
    for s in (-1, 1):
        side = "R" if s > 0 else "L"
        ov = ovR if s > 0 else ovL
        L = hs / ca + ov
        d = Vector((s * ca, 0, -sa))
        n = Vector((s * sa, 0, ca))
        rot = math.degrees(a) if s > 0 else -math.degrees(a)
        b = B()
        b.box(P["roof"], (L, D, t), M=W @ T(R + d * (L / 2) + n * (t / 2)) @ Ry(rot))
        for i in range(rows):
            f = (i + 0.6) / (rows + 0.2)
            b.box(P["roof2"], (0.04, D - 0.02, 0.02), M=W @ T(R + d * (L * f) + n * (t + 0.006)) @ Ry(rot))
        # gold eave edge
        b.box(P["gold"], (0.03, D + 0.01, t + 0.02), M=W @ T(R + d * (L - 0.015) + n * (t / 2)) @ Ry(rot))
        out["panel_" + side] = (b, W @ R)
        sb = B()
        e_top = R + d * (L - 0.12) + n * (t + 0.05)
        sb.box(P["snow"], (0.28, D + 0.07, 0.12), M=W @ T(e_top) @ Ry(rot))
        for yy in (-D / 2 + 0.07, D / 2 - 0.07):
            mid = R + d * (L / 2) + n * (t + 0.045) + Vector((0, yy, 0))
            sb.box(P["snow"], (L, 0.14, 0.1), M=W @ T(mid) @ Ry(rot))
        sb.box(P["snow"], (L * 0.62, D * 0.7, 0.05), M=W @ T(R + d * (L * 0.45) + n * (t + 0.025)) @ Ry(rot))
        if drips:
            for i, f in enumerate((0.3, 0.5, 0.7, 0.92)):
                p = R + d * (L * f) + n * (t * 0.3) + Vector((0, -D / 2, -0.05 - 0.02 * (i % 2)))
                sb.sph(P["snow"], 0.05, M=W @ T(p) @ Matrix.Diagonal((1, 1, 1.5 + 0.3 * (i % 2), 1)), u=10, v=6)
            for i, f in enumerate((0.2, 0.45, 0.7)):
                p = R + d * (L + 0.0) + n * 0.02 + Vector((0, -D / 2 + D * f, -0.06))
                sb.sph(P["snow"], 0.055, M=W @ T(p) @ Matrix.Diagonal((1.3, 1.6, 1.3, 1)), u=10, v=6)
        out["snow_" + side] = (sb, W @ (R + d * (L / 2) + n * t))
    rb = B().tube(P["snow"], [W @ (R + Vector((0, y, t + 0.05))) for y in (-D / 2 - 0.02, 0, D / 2 + 0.02)], 0.1, segs=10)
    out["ridge"] = (rb, W @ (R + Vector((0, 0, t))))
    out["front_ridge"] = W @ (R + Vector((0, -D / 2, t)))
    return out


def lean_roof(P, hi, lo, a0, a1, z_hi, z_lo, ov=0.16, ovS=0.16, axis="X", t=0.085):
    """Single-slope roof descending from coordinate hi to lo along `axis` (X or Y), spanning a0..a1
    on the other axis. z values are the underside heights at hi / lo. Returns panel, snow (builder, pivot)."""
    run = abs(lo - hi)
    a = math.atan2(z_hi - z_lo, run)
    sgn = 1 if lo > hi else -1
    L = run / math.cos(a) + ov
    span = (a1 - a0) + 2 * ovS
    mid_o = (a0 + a1) / 2
    if axis == "X":
        W = T((hi, mid_o, z_hi)) @ (Rz(0) if sgn > 0 else Rz(180))
    else:
        W = T((mid_o, hi, z_hi)) @ (Rz(90) if sgn > 0 else Rz(-90))
    d = Vector((math.cos(a), 0, -math.sin(a)))
    n = Vector((math.sin(a), 0, math.cos(a)))
    rot = math.degrees(a)
    b = B()
    b.box(P["roof"], (L, span, t), M=W @ T(d * (L / 2) + n * (t / 2)) @ Ry(rot))
    for i in range(4):
        f = (i + 0.6) / 4.2
        b.box(P["roof2"], (0.04, span - 0.02, 0.02), M=W @ T(d * (L * f) + n * (t + 0.006)) @ Ry(rot))
    b.box(P["gold"], (0.03, span + 0.01, t + 0.02), M=W @ T(d * (L - 0.015) + n * (t / 2)) @ Ry(rot))
    sb = B()
    sb.box(P["snow"], (0.28, span + 0.06, 0.12), M=W @ T(d * (L - 0.12) + n * (t + 0.05)) @ Ry(rot))
    sb.box(P["snow"], (L * 0.8, span * 0.85, 0.06), M=W @ T(d * (L * 0.45) + n * (t + 0.03)) @ Ry(rot))
    for yy in (-span / 2 + 0.07, span / 2 - 0.07):
        sb.box(P["snow"], (L, 0.13, 0.09), M=W @ T(d * (L / 2) + n * (t + 0.04) + Vector((0, yy, 0))) @ Ry(rot))
    for i, f in enumerate((0.15, 0.4, 0.65, 0.88)):
        p = d * L + n * 0.02 + Vector((0, -span / 2 + span * f, -0.06))
        sb.sph(P["snow"], 0.055, M=W @ T(p) @ Matrix.Diagonal((1.3, 1.6, 1.3, 1)), u=10, v=6)
    return dict(panel=(b, W @ Vector((0, 0, 0))), snow=(sb, W @ (d * (L / 2) + n * t)))


def column(b, P, x, y, z0, z1, s=0.14, base=True):
    b.box(P["trim"], (s, s, z1 - z0), loc=(x, y, (z0 + z1) / 2))
    if base:
        b.box(P["stone2"], (s + 0.08, s + 0.08, 0.1), loc=(x, y, z0 + 0.05))
    b.box(P["trim"], (s + 0.05, s + 0.05, 0.06), loc=(x, y, z1 - 0.03))
    return b


def beam(b, P, p0, p1, s=0.11, m=None):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    L = d.length
    q = Vector((1, 0, 0)).rotation_difference(d.normalized())
    M = T((p0 + p1) / 2) @ q.to_matrix().to_4x4()
    b.box(m or P["trim"], (L, s, s), M=M)
    return b


# ======================================================================= modules (origin, facing -Y)
def window_arched(P, w=0.46, h=0.42):
    """Pivot = bottom centre on the wall surface; glass faces -Y."""
    b = B()
    r = w / 2
    b.box(P["glow"], (w, 0.02, h), loc=(0, -0.01, h / 2))
    b.cyl(P["glow"], r, 0.02, loc=(0, -0.01, h), rot=(90, 0, 0), segs=16)
    b.tube(P["trim"], [(-r - 0.02, -0.03, 0)] + arc((0, -0.03, h), r + 0.02, 180, 0, 12) + [(r + 0.02, -0.03, 0)], 0.035, segs=6)
    b.tube(P["gold"], [(-r - 0.02, -0.065, h)] + arc((0, -0.065, h), r + 0.02, 180, 0, 12)[1:-1] + [(r + 0.02, -0.065, h)], 0.012, segs=5, caps=True)
    b.box(P["trim"], (w + 0.14, 0.11, 0.05), loc=(0, -0.05, -0.02))
    b.box(P["snow"], (w + 0.1, 0.09, 0.045), loc=(0, -0.06, 0.025))
    b.box(P["dwood"], (0.025, 0.03, h + r * 0.95), loc=(0, -0.03, (h + r * 0.95) / 2))
    b.box(P["dwood"], (w, 0.03, 0.025), loc=(0, -0.03, h * 0.55))
    return b


def window_square(P, w=0.6, h=0.62, shutters=False):
    b = B()
    b.box(P["glow"], (w, 0.02, h), loc=(0, -0.01, h / 2))
    for x in (-w / 2 - 0.03, w / 2 + 0.03):
        b.box(P["trim"], (0.06, 0.07, h + 0.12), loc=(x, -0.035, h / 2))
    for z in (-0.03, h + 0.03):
        b.box(P["trim"], (w + 0.12, 0.07, 0.06), loc=(0, -0.035, z))
    b.box(P["dwood"], (0.025, 0.03, h), loc=(0, -0.03, h / 2))
    b.box(P["dwood"], (w, 0.03, 0.025), loc=(0, -0.03, h / 2))
    b.box(P["trim"], (w + 0.18, 0.12, 0.05), loc=(0, -0.06, -0.06))
    b.box(P["snow"], (w + 0.14, 0.1, 0.045), loc=(0, -0.07, -0.015))
    b.box(P["gold"], (w + 0.14, 0.02, 0.02), loc=(0, -0.075, h + 0.07))
    if shutters:
        for s in (-1, 1):
            b.box(P["roof"], (0.16, 0.03, h), loc=(s * (w / 2 + 0.15), -0.02, h / 2))
    return b


def door_double(P, w=0.95, h=1.22):
    """Arched double barn door, pivot bottom centre on wall surface."""
    b = B()
    r = w / 2
    # cream frame
    for s in (-1, 1):
        b.box(P["cream"], (0.11, 0.1, h), loc=(s * (r + 0.055), -0.05, h / 2))
    b.tube(P["cream"], arc((0, -0.05, h), r + 0.055, 180, 0, 12), 0.058, segs=6)
    b.box(P["stone2"], (w + 0.3, 0.16, 0.05), loc=(0, -0.08, 0.025))
    # leaves (door cream with orange cross-bracing)
    b.box(P["cream"], (w, 0.05, h), loc=(0, -0.03, h / 2))
    b.cyl(P["cream"], r, 0.05, loc=(0, -0.03, h), rot=(90, 0, 0), segs=20)
    b.box(P["dwood"], (0.02, 0.06, h + r * 0.95), loc=(0, -0.04, (h + r * 0.95) / 2))
    for s in (-1, 1):
        cx = s * r / 2
        lw = r - 0.06
        b.box(P["trim"], (lw, 0.07, 0.07), loc=(cx, -0.06, 0.12))
        b.box(P["trim"], (lw, 0.07, 0.07), loc=(cx, -0.06, h * 0.6))
        b.box(P["trim"], (0.07, 0.07, h * 0.6 - 0.12), loc=(s * 0.06, -0.06, (h * 0.6 + 0.12) / 2))
        b.box(P["trim"], (0.07, 0.07, h * 0.6 - 0.12), loc=(s * (r - 0.06), -0.06, (h * 0.6 + 0.12) / 2))
        ang = math.degrees(math.atan2(h * 0.6 - 0.12, lw - 0.07))
        L = math.hypot(h * 0.6 - 0.12, lw - 0.07)
        b.box(P["trim"], (L, 0.065, 0.06), M=T((cx, -0.06, (h * 0.6 + 0.12) / 2)) @ Ry(ang))
        b.box(P["trim"], (L, 0.065, 0.06), M=T((cx, -0.06, (h * 0.6 + 0.12) / 2)) @ Ry(-ang))
        b.sph(P["gold"], 0.025, loc=(s * 0.07, -0.1, h * 0.48), u=8, v=6)
    b.tube(P["trim"], arc((0, -0.06, h), r - 0.04, 180, 0, 12), 0.03, segs=6)
    return b


def lantern_wall(P, out=0.17):
    """Wall lantern; pivot = mount point on wall. Returns (builder, light_offset)."""
    b = B()
    dirv = Vector((0, -1, 0))
    c = dirv * out
    b.box(P["dwood"], (0.08, 0.05, 0.16), loc=(0, -0.025, 0.06))
    b.tube(P["gold"], [Vector((0, -0.03, 0.12)), dirv * (out * 0.6) + Vector((0, 0, 0.19)), c + Vector((0, 0, 0.19))], 0.013, segs=6)
    b.box(P["glow"], (0.1, 0.1, 0.15), loc=c)
    for dx in (-0.055, 0.055):
        for dy in (-0.055, 0.055):
            b.box(P["gold"], (0.016, 0.016, 0.17), loc=c + Vector((dx, dy, 0)))
    b.box(P["gold"], (0.15, 0.15, 0.03), loc=c + Vector((0, 0, -0.085)))
    b.cyl(P["gold"], 0.105, 0.08, loc=c + Vector((0, 0, 0.115)), r2=0.02, segs=4, rot=(0, 0, 45))
    b.sph(P["gold"], 0.022, loc=c + Vector((0, 0, 0.17)), u=8, v=6)
    b.box(P["snow"], (0.12, 0.12, 0.025), loc=c + Vector((0, 0, 0.15)))
    return b, c


def lantern_hanging(P, length=0.28):
    b = B()
    b.box(P["dwood"], (0.06, 0.06, 0.05), loc=(0, 0, -0.01))
    b.tube(P["dsteel"], [(0, 0, 0), (0, 0, -length)], 0.008, segs=6)
    c = Vector((0, 0, -length - 0.1))
    b.cyl(P["gold"], 0.1, 0.07, loc=c + Vector((0, 0, 0.09)), r2=0.025, segs=4, rot=(0, 0, 45))
    b.box(P["glow"], (0.1, 0.1, 0.13), loc=c)
    for dx in (-0.055, 0.055):
        for dy in (-0.055, 0.055):
            b.box(P["gold"], (0.015, 0.015, 0.15), loc=c + Vector((dx, dy, 0)))
    b.box(P["gold"], (0.14, 0.14, 0.025), loc=c + Vector((0, 0, -0.075)))
    return b, c


def lantern_post(P, h=1.05):
    b = B()
    b.box(P["stone"], (0.2, 0.2, 0.12), loc=(0, 0, 0.06))
    b.cyl(P["dsteel"], 0.035, h, loc=(0, 0, 0.12 + h / 2), segs=10)
    b.cyl(P["gold"], 0.05, 0.05, loc=(0, 0, 0.12 + h - 0.02), segs=10)
    c = Vector((0, 0, 0.12 + h + 0.09))
    b.box(P["glow"], (0.12, 0.12, 0.15), loc=c)
    for dx in (-0.065, 0.065):
        for dy in (-0.065, 0.065):
            b.box(P["gold"], (0.018, 0.018, 0.17), loc=c + Vector((dx, dy, 0)))
    b.cyl(P["gold"], 0.12, 0.09, loc=c + Vector((0, 0, 0.12)), r2=0.025, segs=4, rot=(0, 0, 45))
    b.box(P["snow"], (0.13, 0.13, 0.03), loc=c + Vector((0, 0, 0.16)))
    b.sph(P["gold"], 0.025, loc=c + Vector((0, 0, 0.19)), u=8, v=6)
    return b, c


def bell(P):
    """Pivot = hanging point."""
    b = B()
    b.tor(P["gold"], 0.025, 0.008, loc=(0, 0, -0.01), rot=(90, 0, 0), seg=10, sseg=6)
    b.sph(P["gold"], 0.05, loc=(0, 0, -0.065), u=12, v=8)
    b.cyl(P["gold"], 0.12, 0.16, loc=(0, 0, -0.15), r2=0.05, segs=16)
    b.tor(P["gold"], 0.115, 0.016, loc=(0, 0, -0.23), seg=18, sseg=6)
    b.sph(P["gold"], 0.032, loc=(0, 0, -0.25), u=10, v=6)
    return b


def bow(b, P, pos, s=1.0):
    x, y, z = pos
    b.tor(P["bow"], 0.075 * s, 0.027 * s, loc=(x - 0.075 * s, y, z), rot=(90, 0, 0), seg=14, sseg=6)
    b.tor(P["bow"], 0.075 * s, 0.027 * s, loc=(x + 0.075 * s, y, z), rot=(90, 0, 0), seg=14, sseg=6)
    b.sph(P["bow"], 0.045 * s, loc=(x, y - 0.01, z), u=10, v=6)
    b.tube(P["bow"], [(x - 0.02 * s, y, z), (x - 0.07 * s, y, z - 0.09 * s), (x - 0.1 * s, y, z - 0.18 * s)], 0.02 * s, segs=6)
    b.tube(P["bow"], [(x + 0.02 * s, y, z), (x + 0.07 * s, y, z - 0.09 * s), (x + 0.1 * s, y, z - 0.18 * s)], 0.02 * s, segs=6)
    return b


def holly(b, P, pos, s=1.0, rotz=0.0):
    x, y, z = pos
    for ang in (-35, 35, 160):
        a = math.radians(ang + rotz)
        b.sph(P["holly"], 0.06 * s, loc=(x + math.cos(a) * 0.06 * s, y - 0.01, z + math.sin(a) * 0.05 * s),
              scale=(1.6, 0.35, 0.7), rot=(0, -ang, 0), u=5, v=3)
    for dx, dz in ((-0.015, 0.0), (0.018, 0.01)):
        b.sph(P["berry"], 0.025 * s, loc=(x + dx * s, y - 0.03, z + dz * s), u=8, v=6)
    return b


def wreath(P, R=0.15):
    """Facing -Y, pivot = centre."""
    b = B()
    b.tor(P["holly"], R, R * 0.34, rot=(90, 0, 0), seg=18, sseg=7)
    for i in range(10):
        a = 2 * math.pi * i / 10 + 0.3
        p = (math.cos(a) * R, -R * 0.3, math.sin(a) * R)
        b.sph(P["berry"] if i % 2 else P["gold"], 0.024, loc=p, u=8, v=6)
    bow(b, P, (0, -R * 0.4, -R * 0.85), 0.6)
    return b


def garland(b, P, x0, x1, y, ztop, sag, swags=2, berries=True):
    pts = []
    n = 8 * swags
    for i in range(n + 1):
        f = i / n
        x = x0 + (x1 - x0) * f
        local = (f * swags) % 1.0
        pts.append((x, y, ztop - sag * math.sin(math.pi * local)))
    b.tube(P["holly"], pts, 0.055, segs=5)
    if berries:
        for i, p in enumerate(pts[1:-1:2]):
            b.sph(P["berry"] if i % 2 else P["gold"], 0.034, loc=(p[0], p[1] - 0.05, p[2] - 0.03), u=8, v=6)
            if i % 2 == 0:
                holly(b, P, (p[0], p[1] - 0.04, p[2] + 0.02), 0.65, i * 47)
    return b


def snowflake(b, P, center, r, m=None):
    m = m or P["cream"]
    cx, cy, cz = center
    for i in range(6):
        a = math.radians(i * 60 + 90)

        def pt(rr, da=0.0):
            aa = a + math.radians(da)
            return (cx + math.cos(aa) * rr, cy, cz + math.sin(aa) * rr)
        b.tube(m, [center, pt(r)], r * 0.08, segs=6)
        b.tube(m, [pt(r * 0.55), pt(r * 0.82, 20)], r * 0.06, segs=6)
        b.tube(m, [pt(r * 0.55), pt(r * 0.82, -20)], r * 0.06, segs=6)
    b.sph(P["berry"], r * 0.17, loc=(cx, cy - 0.01, cz), u=10, v=6)
    return b


def finial(P, h=0.28):
    b = B()
    b.cyl(P["gold"], 0.055, 0.06, loc=(0, 0, 0.03), segs=12)
    b.sph(P["gold"], 0.065, loc=(0, 0, 0.1), u=12, v=8)
    b.cyl(P["gold"], 0.045, h * 0.55, loc=(0, 0, 0.14 + h * 0.275), r2=0.0, segs=12)
    return b


def star(P, r=0.17):
    b = B()
    pts = []
    for i in range(10):
        a = math.radians(90 + i * 36)
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((math.cos(a) * rr, math.sin(a) * rr + r + 0.1))
    b.prism(P["gold"], pts, 0.05, Matrix.Identity(4))
    b.cyl(P["gold"], 0.035, 0.12, loc=(0, 0, 0.05), segs=10)
    return b


def fence_section(P, L=0.8, h=0.55):
    """Along +X from 0..L at y=0."""
    b = B()
    for x in (0.0, L):
        b.box(P["trim"], (0.09, 0.09, h + 0.06), loc=(x, 0, (h + 0.06) / 2))
        b.box(P["snow"], (0.12, 0.12, 0.05), loc=(x, 0, h + 0.075))
    for z in (h * 0.42, h * 0.82):
        b.box(P["wood"], (L, 0.05, 0.09), loc=(L / 2, -0.02, z))
    b.box(P["wood"], (math.hypot(L, h * 0.4), 0.04, 0.07),
          M=T((L / 2, -0.03, h * 0.62)) @ Ry(-math.degrees(math.atan2(h * 0.4, L))))
    b.box(P["snow"], (L - 0.08, 0.06, 0.035), loc=(L / 2, -0.02, h * 0.82 + 0.06))
    return b


def barrel(P, r=0.2, h=0.46):
    b = B()
    b.cyl(P["wood"], r * 0.92, h / 2, loc=(0, 0, h / 4), r2=r, segs=14)
    b.cyl(P["wood"], r, h / 2, loc=(0, 0, 3 * h / 4), r2=r * 0.92, segs=14)
    for z in (0.07, h - 0.07):
        b.tor(P["dsteel"], r * 0.95, 0.014, loc=(0, 0, z), seg=18, sseg=5)
    b.tor(P["dsteel"], r * 1.0, 0.014, loc=(0, 0, h / 2), seg=18, sseg=5)
    b.cyl(P["dwood"], r * 0.86, 0.02, loc=(0, 0, h + 0.005), segs=16)
    b.sph(P["snow"], r * 0.8, loc=(0, 0, h + 0.01), scale=(1, 1, 0.2), u=10, v=4)
    return b


def hay_bale(P, sx=0.56, sy=0.38, sz=0.38):
    b = B()
    b.box(P["hay"], (sx, sy, sz), loc=(0, 0, sz / 2))
    for x in (-sx * 0.28, sx * 0.28):
        b.box(P["hay2"], (0.035, sy + 0.012, sz + 0.012), loc=(x, 0, sz / 2))
    for i in range(5):
        b.box(P["hay2"], (sx * 0.8, 0.01, 0.012), loc=(0, -sy / 2 - 0.004, 0.06 + i * (sz - 0.1) / 4))
    return b


def sack(P):
    b = B()
    b.sph(P["sack"], 0.2, loc=(0, 0, 0.18), scale=(1.05, 0.85, 1.0), u=14, v=8)
    b.cyl(P["sack"], 0.07, 0.12, loc=(0, 0, 0.39), r2=0.05, segs=10)
    b.tor(P["trim"], 0.06, 0.012, loc=(0, 0, 0.36), seg=12, sseg=5)
    b.cyl(P["sack"], 0.03, 0.06, loc=(0, 0, 0.46), r2=0.06, segs=10)
    # wheat stamp
    for i, a in enumerate((-30, 0, 30)):
        b.sph(P["trim"], 0.022, loc=(math.sin(math.radians(a)) * 0.04, -0.17, 0.2 + 0.04 * math.cos(math.radians(a))),
              scale=(0.6, 0.3, 1.4), rot=(0, a, 0), u=8, v=5)
    b.box(P["trim"], (0.008, 0.01, 0.1), loc=(0, -0.172, 0.15))
    return b


def crate(P, s=0.42):
    b = B()
    b.box(P["wood"], (s, s, s), loc=(0, 0, s / 2))
    for face in (-1, 1):
        y = face * (s / 2 + 0.006)
        for x in (-s / 2 + 0.03, s / 2 - 0.03):
            b.box(P["trim"], (0.06, 0.015, s), loc=(x, y, s / 2))
        for z in (0.03, s - 0.03):
            b.box(P["trim"], (s, 0.015, 0.06), loc=(0, y, z))
        ang = math.degrees(math.atan2(s - 0.12, s - 0.12))
        b.box(P["trim"], (math.hypot(s - 0.12, s - 0.12), 0.015, 0.05), M=T((0, y, s / 2)) @ Ry(ang))
    b.box(P["snow"], (s - 0.04, s - 0.04, 0.035), loc=(0, 0, s + 0.015))
    return b


def holly_bush(P, s=1.0):
    b = B()
    for dx, dy, r in ((0, 0, 0.2), (0.16, 0.02, 0.15), (-0.15, 0.03, 0.15), (0.03, 0.1, 0.16)):
        b.sph(P["holly"], r * s, loc=(dx * s, dy * s, r * s * 0.9), u=10, v=6)
    for i in range(5):
        a = i * 2.4
        b.sph(P["berry"], 0.03 * s, loc=(math.cos(a) * 0.16 * s, -0.12 * s + math.sin(a) * 0.03, (0.18 + 0.06 * math.sin(a * 2)) * s), u=8, v=6)
    b.sph(P["snow"], 0.17 * s, loc=(0, 0.02, 0.33 * s), scale=(1.3, 1.0, 0.35), u=12, v=6)
    return b


def dormer(P, w=0.55, depth=0.75, hw=0.5, rise=0.32):
    """Facing -Y; pivot at front-bottom centre (z=0 = top of the host roof at the front face)."""
    b = B()
    y0, y1 = -depth / 2, depth / 2
    plank_wall(b, P, -w / 2, w / 2, y0, y1, -0.5, hw, faces=("-Y",))
    gable(b, P, -w / 2 - 0.02, w / 2 + 0.02, hw, hw + rise, y0 + 0.045, thick=0.09, gold=True)
    r = 0.13
    b.box(P["glow"], (0.26, 0.02, 0.2), loc=(0, y0 - 0.01, 0.1 + 0.06))
    b.cyl(P["glow"], r, 0.02, loc=(0, y0 - 0.01, 0.26 + 0.06), rot=(90, 0, 0), segs=14)
    b.tube(P["trim"], [(-r - 0.02, y0 - 0.03, 0.06)] + arc((0, y0 - 0.03, 0.32), r + 0.02, 180, 0, 10) + [(r + 0.02, y0 - 0.03, 0.06)], 0.03, segs=6)
    b.box(P["snow"], (0.36, 0.08, 0.04), loc=(0, y0 - 0.05, 0.05))
    a = math.atan2(rise, w / 2)
    L = (w / 2 + 0.08) / math.cos(a)
    for s in (-1, 1):
        d = Vector((s * math.cos(a), 0, -math.sin(a)))
        n = Vector((s * math.sin(a), 0, math.cos(a)))
        top = Vector((0, 0.02, hw + rise + 0.01))
        rot = math.degrees(a) if s > 0 else -math.degrees(a)
        b.box(P["roof"], (L, depth + 0.12, 0.06), M=T(top + d * (L / 2) + n * 0.03) @ Ry(rot))
        b.box(P["snow"], (L * 0.9, depth + 0.14, 0.07), M=T(top + d * (L * 0.5) + n * 0.09) @ Ry(rot))
    b.tube(P["snow"], [(0, y0 - 0.08, hw + rise + 0.1), (0, y1 + 0.06, hw + rise + 0.1)], 0.07, segs=8)
    return b


# ======================================================================= big structures
def silo_parts(P, c, r=0.5, z0=0.22, sec_h=0.75, nsec=4):
    """Returns dict of builders+pivots (world coordinates) for a modular silo at centre c=(x,y)."""
    x, y = c
    out = {}
    b = B()
    b.cyl(P["stone"], r + 0.05, z0, loc=(x, y, z0 / 2), segs=20)
    for i in range(10):
        a = 2 * math.pi * i / 10
        b.box(P["stone2"], (0.18, 0.05, z0 * 0.8), M=T((x + math.cos(a) * (r + 0.045), y + math.sin(a) * (r + 0.045), z0 / 2)) @ Rz(math.degrees(a) + 90))
    out["Base"] = (b, (x, y, 0))
    for i in range(nsec):
        za = z0 + i * sec_h
        b = B()
        b.cyl(P["red"], r, sec_h, loc=(x, y, za + sec_h / 2), segs=24)
        for k in range(12):
            a = 2 * math.pi * (k + 0.5) / 12
            b.box(P["groove"], (0.018, 0.02, sec_h - 0.04), M=T((x + math.cos(a) * (r + 0.004), y + math.sin(a) * (r + 0.004), za + sec_h / 2)) @ Rz(math.degrees(a)))
        out[f"Wall_{i + 1}"] = (b, (x, y, za))
    for i in range(nsec):
        zr = z0 + (i + 1) * sec_h
        b = B().tor(P["gold"], r + 0.012, 0.035, loc=(x, y, zr), seg=28, sseg=6)
        out[f"Ring_{i + 1}"] = (b, (x, y, zr))
    ztop = z0 + nsec * sec_h
    b = B()
    b.sph(P["roof"], r + 0.04, loc=(x, y, ztop), scale=(1, 1, 0.62), u=24, v=10)
    b.cyl(P["gold"], r + 0.06, 0.05, loc=(x, y, ztop + 0.02), segs=24)
    out["Roof"] = (b, (x, y, ztop))
    b = B()
    b.sph(P["snow"], r + 0.07, loc=(x, y, ztop + 0.05), scale=(1, 1, 0.56), u=24, v=10)
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.2
        b.sph(P["snow"], 0.055, loc=(x + math.cos(a) * (r + 0.03), y + math.sin(a) * (r + 0.03), ztop + 0.03), scale=(1, 1, 1.5), u=8, v=6)
    out["RoofSnow"] = (b, (x, y, ztop + 0.05))
    b = B()
    zt = ztop + (r + 0.07) * 0.56 + 0.04
    b.cyl(P["gold"], 0.06, 0.08, loc=(x, y, zt), segs=12)
    b.sph(P["gold"], 0.085, loc=(x, y, zt + 0.1), u=12, v=8)
    b.cyl(P["gold"], 0.03, 0.12, loc=(x, y, zt + 0.22), r2=0.0, segs=10)
    out["Ornament"] = (b, (x, y, zt - 0.04))
    return out, ztop


def wheat_emblem(P, s=1.0):
    """Facing -Y, pivot centre."""
    b = B()
    b.cyl(P["gold"], 0.2 * s, 0.03, rot=(90, 0, 0), segs=20)
    b.cyl(P["bow"], 0.17 * s, 0.04, loc=(0, -0.005, 0), rot=(90, 0, 0), segs=20)
    b.box(P["gold"], (0.02 * s, 0.03, 0.22 * s), loc=(0, -0.03, -0.02 * s))
    for k, z in enumerate((-0.04, 0.02, 0.08)):
        for sgn in (-1, 1):
            b.sph(P["gold"], 0.03 * s, loc=(sgn * 0.045 * s, -0.03, z * s), scale=(0.6, 0.4, 1.4), rot=(0, sgn * 35, 0), u=8, v=5)
    b.sph(P["gold"], 0.03 * s, loc=(0, -0.03, 0.12 * s), scale=(0.6, 0.4, 1.4), u=8, v=5)
    return b


def blade(P, R=1.35):
    """Windmill blade from hub origin along +Z in the XZ plane (faces -Y)."""
    b = B()
    b.box(P["trim"], (0.07, 0.07, R), loc=(0, 0, R / 2 + 0.08))
    w0, w1 = 0.12, 0.38
    z0, z1 = 0.35, R
    b.box(P["gold"], (0.04, 0.05, z1 - z0), loc=(w1, 0, (z0 + z1) / 2))
    b.box(P["gold"], (w1, 0.05, 0.04), loc=(w1 / 2, 0, z1))
    b.box(P["gold"], (w1, 0.05, 0.04), loc=(w1 / 2, 0, z0))
    n = 6
    for i in range(n + 1):
        z = z0 + (z1 - z0) * i / n
        b.box(P["cream"], (w1 - 0.04, 0.02, 0.07), loc=(w1 / 2 + 0.01, 0.01, z))
    b.box(P["trim"], (0.03, 0.04, z1 - z0), loc=(w1 / 2, -0.005, (z0 + z1) / 2))
    return b
