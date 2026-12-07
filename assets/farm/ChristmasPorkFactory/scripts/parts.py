"""Reusable decorative / structural parts."""
import math
from mathutils import Vector, Matrix, Euler
from fx_lib import B, mat, _M, arc

R90 = 90.0


def T(v):
    return Matrix.Translation(Vector(v))


def Ry(a):
    return Matrix.Rotation(a, 4, "Y")


def Rz(a):
    return Matrix.Rotation(a, 4, "Z")


def M_():
    return dict(
        red=mat("M_RedWood", (0.42, 0.028, 0.022), 0.6),
        beam=mat("M_DarkRedBeam", (0.2, 0.018, 0.014), 0.6),
        roof=mat("M_GreenRoof", (0.035, 0.17, 0.08), 0.5),
        roof2=mat("M_GreenRoofDark", (0.02, 0.11, 0.05), 0.55),
        snow=mat("M_Snow", (0.93, 0.95, 1.0), 0.42),
        stone=mat("M_CreamStone", (0.80, 0.72, 0.56), 0.75),
        gray=mat("M_GrayStone", (0.52, 0.53, 0.56), 0.8),
        gold=mat("M_Gold", (1.0, 0.68, 0.22), 0.28, 1.0),
        steel=mat("M_Steel", (0.72, 0.74, 0.77), 0.28, 1.0),
        dsteel=mat("M_DarkSteel", (0.25, 0.26, 0.28), 0.4, 1.0),
        glass=mat("M_Glass", (0.45, 0.65, 0.75), 0.03, 0.0, alpha=0.14),
        pork=mat("M_Pork", (0.85, 0.28, 0.32), 0.45),
        fat=mat("M_PorkFat", (1.0, 0.90, 0.86), 0.5),
        sausage=mat("M_Sausage", (0.72, 0.20, 0.08), 0.35),
        ham=mat("M_SmokedHam", (0.62, 0.22, 0.07), 0.4),
        bone=mat("M_Bone", (0.95, 0.9, 0.8), 0.5),
        brick=mat("M_Brick", (0.40, 0.05, 0.03), 0.8),
        brick2=mat("M_BrickDark", (0.32, 0.035, 0.025), 0.8),
        teal=mat("M_TealCabinet", (0.06, 0.28, 0.22), 0.5),
        white=mat("M_White", (0.94, 0.92, 0.88), 0.5),
        stripe=mat("M_AwningRed", (0.7, 0.02, 0.02), 0.55),
        holly=mat("M_Holly", (0.03, 0.30, 0.08), 0.45),
        berry=mat("M_Berry", (0.75, 0.01, 0.02), 0.3),
        bow=mat("M_RedBow", (0.78, 0.02, 0.04), 0.4),
        floor=mat("M_FloorTile", (0.62, 0.55, 0.45), 0.7),
        wood=mat("M_InteriorWood", (0.42, 0.24, 0.12), 0.6),
        green=mat("M_InsulatedGreen", (0.07, 0.24, 0.14), 0.5),
        rubber=mat("M_Rubber", (0.06, 0.06, 0.07), 0.7),
        yellow=mat("M_SafetyYellow", (1.0, 0.75, 0.02), 0.5),
        black=mat("M_SafetyBlack", (0.02, 0.02, 0.02), 0.6),
        concrete=mat("M_Concrete", (0.62, 0.62, 0.62), 0.85),
        pallet=mat("M_PalletWood", (0.55, 0.38, 0.2), 0.7),
        dark=mat("M_InteriorDark", (0.10, 0.04, 0.03), 0.8),
        screen=mat("M_Screen", (0.05, 0.4, 0.6), 0.3, emit=(0.2, 0.8, 1.0), emit_strength=2.0),
        smoke=mat("M_Smoke", (0.92, 0.92, 0.94), 1.0),
        film=mat("M_FilmWhite", (0.98, 0.98, 0.98), 0.3),
    )


def glow(level, warm=(1.0, 0.68, 0.30), strength=4.0):
    return mat(f"M_Glow_LV0{level}", warm, 0.3, emit=warm, emit_strength=strength)


def oven_glow():
    return mat("M_OvenGlow_LV03", (1.0, 0.35, 0.06), 0.4, emit=(1.0, 0.38, 0.08), emit_strength=6.0)


# ------------------------------------------------------------------ simple solids
def box_obj(name, coll, m, x0, x1, y0, y1, z0, z1, bevel=0.015, pivot=None):
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    piv = pivot if pivot is not None else (c[0], c[1], z0)
    return B().box(m, (x1 - x0, y1 - y0, z1 - z0), loc=c).done(name, coll, pivot=piv, bevel=bevel)


def gable_obj(name, coll, m, xL, xR, zb, zt, y, thick=0.09, pivot=None, trim=None):
    xm = (xL + xR) / 2
    b = B().prism(m, [(xL, zb), (xR, zb), (xm, zt)], thick, T((0, y, 0)))
    if trim is not None:  # barge boards along the two roof edges
        L = math.hypot(xm - xL, zt - zb)
        a = math.atan2(zt - zb, xm - xL)
        b.box(trim, (L + 0.06, thick + 0.04, 0.07), M=T(((xL + xm) / 2, y, (zb + zt) / 2 - 0.02)) @ Ry(-a))
        b.box(trim, (L + 0.06, thick + 0.04, 0.07), M=T(((xR + xm) / 2, y, (zb + zt) / 2 - 0.02)) @ Ry(a))
    return b.done(name, coll, pivot=pivot or (xm, y, zb), bevel=0.01)


# ------------------------------------------------------------------ roof
def gable_roof(P, prefix, coll, cx, cy, hs, depth, He, Hr, ovL=0.2, ovR=0.2, ovY=0.16, rz=0.0,
               drips=True, roof_m=None):
    """Two roof panels pivoting on the ridge, eave/verge snow per side, ridge snow.
    Local frame: x across the span, y along the ridge; world = T(cx,cy) @ Rz(rz)."""
    W = T((cx, cy, 0)) @ Rz(math.radians(rz))
    a = math.atan2(Hr - He, hs)
    ca, sa = math.cos(a), math.sin(a)
    t = 0.08
    R = Vector((0, 0, Hr))
    out = {}
    roof_m = roof_m or P["roof"]
    D = depth + 2 * ovY
    for s in (-1, 1):
        side = "R" if s > 0 else "L"
        ov = ovR if s > 0 else ovL
        L = hs / ca + ov
        d = Vector((s * ca, 0, -sa))
        n = Vector((s * sa, 0, ca))
        rot = a if s > 0 else -a
        b = B()
        b.box(roof_m, (L, D, t), M=W @ T(R + d * (L / 2) + n * (t / 2)) @ Ry(rot))
        for f in (0.3, 0.52, 0.74):
            b.box(P["roof2"], (0.045, D - 0.02, 0.022), M=W @ T(R + d * (L * f) + n * (t + 0.008)) @ Ry(rot))
        out["panel_" + side] = b.done(f"{prefix}_Roof_{side}", coll, pivot=W @ R)
        sb = B()
        e_top = R + d * (L - (0.11 if ov > 0.05 else 0.16)) + n * (t + 0.045)
        sb.box(P["snow"], (0.26, D + 0.06, 0.11), M=W @ T(e_top) @ Ry(rot))
        for yy in (-D / 2 + 0.07, D / 2 - 0.07):
            mid = R + d * (L / 2) + n * (t + 0.04) + Vector((0, yy, 0))
            sb.box(P["snow"], (L, 0.13, 0.09), M=W @ T(mid) @ Ry(rot))
        top = R + d * 0.14 + n * (t + 0.04)
        sb.box(P["snow"], (0.28, D + 0.02, 0.09), M=W @ T(top) @ Ry(rot))
        if drips:
            for i, f in enumerate((0.35, 0.55, 0.75, 0.93)):
                p = R + d * (L * f) + n * (t * 0.3) + Vector((0, -D / 2 - 0.0, -0.05 - 0.02 * (i % 2)))
                sb.sph(P["snow"], 0.045, M=W @ T(p) @ Matrix.Diagonal((1, 1, 1.5 + 0.3 * (i % 2), 1)), u=10, v=6)
        out["snow_" + side] = sb.done(f"{prefix}_RoofSnow_{side}", coll, pivot=W @ (R + d * (L / 2) + n * t), bevel=0.035, segs=3)
    rb = B().tube(P["snow"], [W @ (R + Vector((0, y, t + 0.05))) for y in (-D / 2 - 0.02, 0, D / 2 + 0.02)], 0.095, segs=10)
    out["ridge"] = rb.done(f"{prefix}_RidgeSnow", coll, pivot=W @ (R + Vector((0, 0, t))))
    out["a"] = a
    return out


def roof_z(cx, hs, He, Hr, x):
    return Hr - abs(x - cx) * (Hr - He) / hs


# ------------------------------------------------------------------ decorations
def finial(P, name, coll, pos, h=0.28):
    x, y, z = pos
    b = B()
    b.cyl(P["gold"], 0.05, 0.06, loc=(x, y, z + 0.03), segs=12)
    b.sph(P["gold"], 0.06, loc=(x, y, z + 0.1), u=12, v=8)
    b.cyl(P["gold"], 0.045, h * 0.55, loc=(x, y, z + 0.13 + h * 0.275), r2=0.0, segs=12)
    return b.done(name, coll, pivot=(x, y, z))


def bell(P, name, coll, top):
    x, y, z = top
    b = B()
    b.tor(P["gold"], 0.025, 0.008, loc=(x, y, z - 0.01), rot=(90, 0, 0), seg=10, sseg=6)
    b.sph(P["gold"], 0.045, loc=(x, y, z - 0.06), u=12, v=8)
    b.cyl(P["gold"], 0.11, 0.15, loc=(x, y, z - 0.14), r2=0.045, segs=16)
    b.tor(P["gold"], 0.105, 0.015, loc=(x, y, z - 0.215), seg=18, sseg=6)
    b.sph(P["gold"], 0.03, loc=(x, y, z - 0.235), u=10, v=6)
    return b.done(name, coll, pivot=top)


def bow(P, name, coll, pos, s=1.0):
    x, y, z = pos
    b = B()
    b.tor(P["bow"], 0.07 * s, 0.025 * s, loc=(x - 0.07 * s, y, z), rot=(90, 0, 0), seg=14, sseg=6)
    b.tor(P["bow"], 0.07 * s, 0.025 * s, loc=(x + 0.07 * s, y, z), rot=(90, 0, 0), seg=14, sseg=6)
    b.sph(P["bow"], 0.04 * s, loc=(x, y - 0.01, z), u=10, v=6)
    b.tube(P["bow"], [(x - 0.02 * s, y, z), (x - 0.06 * s, y, z - 0.08 * s), (x - 0.09 * s, y, z - 0.16 * s)], 0.018 * s, segs=6)
    b.tube(P["bow"], [(x + 0.02 * s, y, z), (x + 0.06 * s, y, z - 0.08 * s), (x + 0.09 * s, y, z - 0.16 * s)], 0.018 * s, segs=6)
    return b.done(name, coll, pivot=pos)


def holly(P, b, pos, s=1.0, rotz=0.0):
    x, y, z = pos
    for i, ang in enumerate((-35, 35, 160)):
        a = math.radians(ang + rotz)
        b.sph(P["holly"], 0.06 * s, loc=(x + math.cos(a) * 0.06 * s, y - 0.01, z + math.sin(a) * 0.05 * s),
              scale=(1.6, 0.35, 0.7), rot=(0, -ang, 0), u=10, v=6)
    for dx, dz in ((-0.015, 0.01), (0.02, 0.012), (0.0, -0.015)):
        b.sph(P["berry"], 0.025 * s, loc=(x + dx * s, y - 0.03, z + dz * s), u=8, v=6)


def wreath(P, name, coll, pos, face="-Y", R=0.14):
    x, y, z = pos
    rot = (90, 0, 0) if face in ("-Y", "+Y") else (90, 0, 90)
    b = B()
    b.tor(P["holly"], R, R * 0.33, loc=pos, rot=rot, seg=20, sseg=8)
    off = (0, -R * 0.3, 0) if face == "-Y" else ((R * 0.3, 0, 0) if face == "+X" else (0, 0, 0))
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.3
        if face in ("-Y", "+Y"):
            p = (x + math.cos(a) * R + off[0], y + off[1], z + math.sin(a) * R)
        else:
            p = (x + off[0], y + math.cos(a) * R, z + math.sin(a) * R)
        b.sph(P["berry"] if i % 2 else P["gold"], 0.022, loc=p, u=8, v=6)
    bp = (x + off[0] * 1.2, y + off[1] * 1.2, z - R * 0.9)
    if face in ("-Y", "+Y"):
        b.tor(P["bow"], 0.04, 0.014, loc=(bp[0] - 0.04, bp[1], bp[2]), rot=(90, 0, 0), seg=10, sseg=6)
        b.tor(P["bow"], 0.04, 0.014, loc=(bp[0] + 0.04, bp[1], bp[2]), rot=(90, 0, 0), seg=10, sseg=6)
    else:
        b.tor(P["bow"], 0.04, 0.014, loc=(bp[0], bp[1] - 0.04, bp[2]), rot=(90, 0, 90), seg=10, sseg=6)
        b.tor(P["bow"], 0.04, 0.014, loc=(bp[0], bp[1] + 0.04, bp[2]), rot=(90, 0, 90), seg=10, sseg=6)
    return b.done(name, coll, pivot=pos)


def lantern(P, name, coll, mount, level, face="-Y", out=0.16):
    """Wall lantern on a bracket. mount = point on the wall face."""
    x, y, z = mount
    dirv = {"-Y": Vector((0, -1, 0)), "+X": Vector((1, 0, 0)), "-X": Vector((-1, 0, 0))}[face]
    c = Vector(mount) + dirv * out
    b = B()
    b.box(P["beam"], (0.07, 0.07, 0.12), loc=Vector(mount) + Vector((0, 0, 0.05)))
    b.tube(P["gold"], [Vector(mount) + Vector((0, 0, 0.12)), Vector(mount) + dirv * (out * 0.6) + Vector((0, 0, 0.16)), c + Vector((0, 0, 0.16))], 0.012, segs=6)
    b.box(glow(level), (0.09, 0.09, 0.13), loc=c + Vector((0, 0, -0.0)))
    for dx in (-0.05, 0.05):
        for dy in (-0.05, 0.05):
            b.box(P["gold"], (0.015, 0.015, 0.15), loc=c + Vector((dx, dy, 0)))
    b.box(P["gold"], (0.13, 0.13, 0.025), loc=c + Vector((0, 0, -0.075)))
    b.cyl(P["gold"], 0.095, 0.07, loc=c + Vector((0, 0, 0.1)), r2=0.02, segs=4, rot=(0, 0, 45))
    b.sph(P["gold"], 0.02, loc=c + Vector((0, 0, 0.15)), u=8, v=6)
    return b.done(name, coll, pivot=mount), c


def snowflake(P, b, center, r, face="-Y", m=None):
    m = m or P["white"]
    cx, cy, cz = center
    for i in range(6):
        a = math.radians(i * 60 + 90)
        def pt(rr, da=0.0):
            aa = a + math.radians(da)
            if face == "-Y":
                return (cx + math.cos(aa) * rr, cy, cz + math.sin(aa) * rr)
            return (cx, cy + math.cos(aa) * rr, cz + math.sin(aa) * rr)
        b.tube(m, [center, pt(r)], r * 0.07, segs=6)
        b.tube(m, [pt(r * 0.55), pt(r * 0.8, 18)], r * 0.05, segs=6)
        b.tube(m, [pt(r * 0.55), pt(r * 0.8, -18)], r * 0.05, segs=6)
        b.sph(m, r * 0.09, loc=pt(r), u=8, v=6)
    b.sph(m, r * 0.15, loc=center, u=10, v=6)


def arched_window(P, name, coll, center, w, h, level, face="+X", frame_m=None):
    """Arched glowing window on a wall face. center = bottom-centre on the wall surface."""
    x, y, z = center
    frame_m = frame_m or P["gold"]
    b = B()
    r = w / 2
    if face == "-Y":
        b.box(glow(level), (w, 0.02, h), loc=(x, y - 0.01, z + h / 2))
        b.cyl(glow(level), r, 0.02, loc=(x, y - 0.01, z + h), rot=(90, 0, 0), segs=16)
        b.tube(frame_m, [(x - r, y - 0.02, z)] + arc((x, y - 0.02, z + h), r, 180, 0, 10) + [(x + r, y - 0.02, z)], 0.025, segs=6)
        b.box(frame_m, (w + 0.08, 0.06, 0.04), loc=(x, y - 0.03, z - 0.02))
        b.box(frame_m, (0.025, 0.03, h + r * 0.9), loc=(x, y - 0.025, z + (h + r * 0.9) / 2))
        b.box(frame_m, (w, 0.03, 0.025), loc=(x, y - 0.025, z + h * 0.55))
    else:
        b.box(glow(level), (0.02, w, h), loc=(x + 0.01, y, z + h / 2))
        b.cyl(glow(level), r, 0.02, loc=(x + 0.01, y, z + h), rot=(0, 90, 0), segs=16)
        b.tube(frame_m, [(x + 0.02, y - r, z)] + arc((x + 0.02, y, z + h), r, 180, 0, 10, plane="YZ") + [(x + 0.02, y + r, z)], 0.025, segs=6)
        b.box(frame_m, (0.06, w + 0.08, 0.04), loc=(x + 0.03, y, z - 0.02))
        b.box(frame_m, (0.03, 0.025, h + r * 0.9), loc=(x + 0.025, y, z + (h + r * 0.9) / 2))
        b.box(frame_m, (0.03, w, 0.025), loc=(x + 0.025, y, z + h * 0.55))
    return b.done(name, coll, pivot=center)


def pendant(P, name, coll, top, length, level):
    x, y, z = top
    b = B()
    b.tube(P["dsteel"], [(x, y, z), (x, y, z - length)], 0.008, segs=6)
    b.cyl(P["gold"], 0.09, 0.08, loc=(x, y, z - length - 0.03), r2=0.025, segs=16)
    b.sph(glow(level), 0.04, loc=(x, y, z - length - 0.07), u=10, v=6)
    return b.done(name, coll, pivot=top), Vector((x, y, z - length - 0.1))


def sausage(P, b, top, length=0.36, r=0.042, m=None, hook=True):
    x, y, z = top
    m = m or P["sausage"]
    if hook:
        b.tor(P["gold"], 0.02, 0.006, loc=(x, y, z - 0.015), rot=(90, 0, 0), seg=10, sseg=5)
    # two-link sausage loop like the reference
    b.sph(m, r, loc=(x - 0.03, y, z - 0.03 - length / 2), scale=(1, 1, length / (2 * r)), u=12, v=8)
    b.sph(m, r, loc=(x + 0.03, y, z - 0.03 - length / 2 - 0.02), scale=(1, 1, length / (2 * r)), u=12, v=8)
    b.tube(P["fat"], [(x - 0.03, y, z - 0.035), (x, y, z - 0.01), (x + 0.03, y, z - 0.035)], 0.008, segs=5)


def pork_slab(P, b, c, sx=0.22, sy=0.14, h=0.05):
    x, y, z = c
    b.cyl(P["fat"], 0.5, h, loc=(x, y, z + h / 2), segs=18, M=T((x, y, z + h / 2 + 0.003)) @ Matrix.Diagonal((sx, sy, 1, 1)))
    b.cyl(P["pork"], 0.46, h + 0.008, loc=(x, y, z + h / 2), segs=18, M=T((x + 0.004, y, z + h / 2 + 0.002)) @ Matrix.Diagonal((sx * 0.94, sy * 0.86, 1, 1)))
    b.sph(P["fat"], 0.02, loc=(x - sx * 0.2, y + 0.01, z + h + 0.004), scale=(2.4, 1, 0.25), u=8, v=4)


def emblem_frame(P, b, c, w, h, face="-Y", inner=None, depth=0.05):
    """Gold oval plaque facing -Y."""
    x, y, z = c
    b.cyl(P["gold"], 0.5, depth, M=T((x, y, z)) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Diagonal((w, h, 1, 1)), segs=24)
    b.cyl(inner or P["bow"], 0.5, depth + 0.01, M=T((x, y - 0.006, z)) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Diagonal((w * 0.86, h * 0.8, 1, 1)), segs=24)
    for s in (-1, 1):  # laurel leaves
        for i in range(4):
            a = math.radians(200 + i * 22) if s < 0 else math.radians(-20 - i * 22)
            px = x + math.cos(a) * (w * 0.52)
            pz = z + math.sin(a) * (h * 0.52) * -1
            b.sph(P["gold"], 0.03, loc=(px, y - 0.01, pz), scale=(1.8, 0.4, 0.8), rot=(0, s * (30 + i * 20), 0), u=8, v=5)
