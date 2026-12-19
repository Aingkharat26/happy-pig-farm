"""Forage map 1 "Meadow" - prop prototypes (each built at R origin, base on y=0, front = +Z)."""
import math

from mathutils import Vector

import random

from meadow_common import (CONV, PAL_IDX, Geo, I4, RX, RY, RZ, SC, TR, add_r, box, cyl, ico, lathe, lookat_y, rng, rr, sphere)

PI = math.pi
OCT = -PI / 8  # rotate octagons so a flat face looks at +Z


def oct_r(apothem):
    return apothem / math.cos(PI / 8)


def rod(g, a, b, r, col, segs=6):
    a, b = Vector(a), Vector(b)
    cyl(g, r, r, (b - a).length, lookat_y(a, b), col, segs=segs, smooth=True, cap=False)


def plank(g, a, b, w, t, col, up=(0, 1, 0), bevel=0.06):
    """Box from point a to b (R), width w (sideways), thickness t."""
    a, b = Vector(a), Vector(b)
    m = lookat_y(a, b) @ TR(0, (b - a).length / 2, 0)
    box(g, w, (b - a).length, t, m, col, bevel=bevel)


# ------------------------------------------------------------------ vegetation
def _add_rt(g, verts_r, faces, cols, vts, M, smooth=True):
    """Raw R-space polygons with an explicit palette ramp value t per vertex."""
    Mb = CONV @ M
    g.add_raw_b([Mb @ Vector(v) for v in verts_r], faces, [PAL_IDX[c] for c in cols], smooth, vts=list(vts))


# (radius fraction, height fraction, palette t) from the underside centre, round the rim, up to the tip
_SKIRT0 = [(0.0, 0.20, 0.02), (0.45, 0.10, 0.04), (0.82, 0.02, 0.10), (0.97, 0.03, 0.18), (1.04, 0.11, 0.30),
           (1.0, 0.20, 0.46), (0.84, 0.30, 0.60), (0.58, 0.50, 0.76), (0.30, 0.74, 0.90), (0.0, 1.0, 1.0)]
_SKIRT1 = [(0.0, 0.20, 0.02), (0.88, 0.02, 0.12), (1.02, 0.14, 0.36), (0.55, 0.52, 0.78), (0.0, 1.0, 1.0)]


def skirt(g, R, H, M, col, segs=24, lobes=9, amp=0.10, phase=0.0, prof=None):
    """Flared pine tier: wide thin scalloped rim, rounded lip, cone top (like the World pines).
    Base of the rim at y=0, tip at y=H. Two-tone: dark teal underside/rim, light top."""
    prof = prof or _SKIRT0
    verts, vts, faces, cols = [], [], [], []
    rings = []
    for (rf, yf, t) in prof:
        if rf == 0.0:
            rings.append([len(verts)])
            verts.append((0.0, yf * H, 0.0))
            vts.append(t)
            continue
        ring = []
        for j in range(segs):
            a = 2 * PI * j / segs
            w = 0.5 + 0.5 * math.cos(lobes * a + phase)
            k = 1 + amp * (w - 0.5) * 2 * rf ** 2
            droop = -0.05 * H * w * rf ** 3
            ring.append(len(verts))
            verts.append((R * rf * k * math.cos(a), yf * H + droop, -R * rf * k * math.sin(a)))
            vts.append(t)
        rings.append(ring)
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]
        if len(A) == 1:
            for j in range(segs):
                faces.append((A[0], B[(j + 1) % segs], B[j]))
                cols.append(col)
        elif len(B) == 1:
            for j in range(segs):
                faces.append((A[j], A[(j + 1) % segs], B[0]))
                cols.append(col)
        else:
            for j in range(segs):
                faces.append((A[j], A[(j + 1) % segs], B[(j + 1) % segs], B[j]))
                cols.append(col)
    _add_rt(g, verts, faces, cols, vts, M)


def pine(h=28.0, tiers=4, width=0.62, lod=0, dark=False):
    """Stacked scalloped skirts that nest into each other, pointed top, chunky trunk (World pine style)."""
    g = Geo()
    lr = random.Random(int(h * 100) + tiers * 7 + lod * 3 + (11 if dark else 0))
    segs = 24 if lod == 0 else 10
    prof = _SKIRT0 if lod == 0 else _SKIRT1
    cyl(g, h * 0.075, h * 0.055, h * 0.30, TR(0, -0.4, 0), "Bark", segs=10 if lod == 0 else 6, cap=(lod == 0), local_t=True)
    col = "PineDark" if dark else "PineTier"
    base = h * 0.17
    canopy = h - base
    step = canopy * 0.74 / tiers
    for i in range(tiers):
        _ = rr(0, PI)  # keep the shared random stream identical to the first build (layout stays the same)
        f = i / max(1, tiers - 1)
        R = h * width / 2 * (1.0 - 0.58 * f)
        y0 = base + i * step
        H = (h - y0) if i == tiers - 1 else step * 2.1
        skirt(g, R, H, TR(0, y0, 0), col, segs=segs, lobes=(9 - min(i, 3)) if lod == 0 else 5,
              amp=0.10 if lod == 0 else 0.07, phase=lr.uniform(0, 2 * PI), prof=prof)
    return g

def round_tree(h=20.0):
    g = Geo()
    cyl(g, 0.9, 0.6, h * 0.45, TR(0, -0.3, 0), "Bark", segs=8)
    for (x, y, z, r) in [(0, 0.62, 0, 0.30), (0.18, 0.5, 0.1, 0.22), (-0.17, 0.52, -0.08, 0.22), (0.02, 0.78, 0.02, 0.2)]:
        sphere(g, h * r, h * r * 0.85, h * r, TR(x * h, y * h, z * h) @ RY(rr(0, PI)), "Leaf2", segs=14, rings=8,
               local_t=True, lobes=5, lobe_amt=0.06)
    return g


def bush_geo(s=1.0, col="Bush", segs=10, rings=6):
    g = Geo()
    for (x, y, z, r) in [(0, 1.1, 0, 1.6), (1.2, 0.85, 0.4, 1.15), (-1.1, 0.9, -0.3, 1.2), (0.2, 0.8, -1.2, 1.05)]:
        sphere(g, r * s, r * 0.85 * s, r * s, TR(x * s, y * s, z * s), col, segs=segs, rings=rings, local_t=True, flat_bottom=0.7)
    return g


def rock_geo(s=1.0, n=2, col="StoneGrey"):
    g = Geo()
    ico(g, s, TR(0, s * 0.35, 0) @ RY(rr(0, PI)), col, subdiv=1, jit=0.2, sy=0.72)
    if n > 1:
        ico(g, s * 0.6, TR(s * 0.75, s * 0.2, s * 0.35) @ RY(rr(0, PI)), col, subdiv=1, jit=0.22, sy=0.7)
    return g


def grass_tuft(g, M, col="Leaf"):
    for i in range(3):
        a = i * 2 * PI / 3 + rr(-0.3, 0.3)
        hh = rr(1.0, 1.7)
        cyl(g, 0.22, 0.0, hh, M @ TR(math.cos(a) * 0.25, 0, math.sin(a) * 0.25) @ RZ(rr(-0.35, 0.35)) @ RX(rr(-0.35, 0.35)),
            col, segs=3, smooth=False, cap=False, local_t=True)


def flower(g, M, col):
    hh = rr(1.0, 1.6)
    cyl(g, 0.09, 0.08, hh, M, "Leaf", segs=4, smooth=False, cap=False)
    top = M @ TR(0, hh, 0) @ RY(rr(0, PI))
    sphere(g, 0.62, 0.16, 0.62, top, col, segs=6, rings=3, lobes=5, lobe_amt=0.0)
    sphere(g, 0.24, 0.16, 0.24, top @ TR(0, 0.1, 0), "FlowerYellow" if col != "FlowerYellow" else "FlowerOrange", segs=5, rings=3)


# ------------------------------------------------------------------ forage nodes
def _leaf(g, p, n, L, W, col, lr, segs=6):
    """Stylised leaf card: a thin pointed ellipsoid lying almost flat on the surface at p (face along normal n)."""
    n = Vector(n).normalized()
    M = lookat_y(p, p + n) @ RY(lr.uniform(0, 2 * PI)) @ RX(lr.uniform(-0.12, 0.05))
    sphere(g, W, 0.07, L, M @ TR(0, 0.0, L * 0.35), col, segs=segs, rings=3, lobes=2, lobe_amt=-0.22)


def _surface_pts(lr, clumps, n, ymin=-0.3):
    out = []
    for _ in range(n):
        x, y, z, r = clumps[lr.randrange(len(clumps))]
        while True:
            d = Vector((lr.uniform(-1, 1), lr.uniform(ymin, 1), lr.uniform(-1, 1)))
            if 0.2 < d.length <= 1.0:
                break
        d.normalize()
        out.append((Vector((x + d.x * r * 0.96, y + d.y * r * 0.8, z + d.z * r * 0.96)), d))
    return out


def _bush_body(g, lr, leaf, n_leaves, clumps, accent=None):
    """Rounded bush = overlapping clumps + small half-sunk puffs (scalloped silhouette) + flat leaf cards.
    Colour ramp follows the bush height: dark base, light top."""
    for (x, y, z, r) in clumps:
        sphere(g, r, r * 0.82, r, TR(x, y, z) @ RY(lr.uniform(0, PI)), leaf, segs=14, rings=8,
               lobes=7, lobe_amt=0.07, flat_bottom=0.75)
    for (p, d) in _surface_pts(lr, clumps, 34, ymin=-0.1):
        pr = lr.uniform(0.5, 0.75)
        c = p - d * pr * 0.45
        sphere(g, pr, pr * 0.85, pr, TR(c.x, c.y, c.z), leaf, segs=9, rings=5)
    cards = _surface_pts(lr, clumps, n_leaves)
    for i, (p, d) in enumerate(cards):
        col = accent if (accent and i % 9 == 0) else leaf
        _leaf(g, p + d * 0.05, d, lr.uniform(0.45, 0.62), lr.uniform(0.3, 0.4), col, lr)
    return cards

def berry_bush(golden=False):
    """Forage node: leafy two-tone bush on short woody stems with small tucked-in berry clusters."""
    g = Geo()
    for _ in range(42 + (60 if golden else 0)):
        rr(0, 1)  # keep the shared random stream identical to the first build (layout stays the same)
    lr = random.Random(9001 if golden else 9000)
    leaf = "GoldLeaf" if golden else "Bush"
    for k in range(5):
        a = k * 2 * PI / 5 + 0.4
        rod(g, (0, -0.2, 0), (math.cos(a) * 1.1, 1.2, -math.sin(a) * 1.1), 0.16, "Bark")
    clumps = [(0, 1.85, 0, 2.05), (1.45, 1.45, 0.75, 1.45), (-1.4, 1.5, 0.85, 1.45), (0.25, 1.4, -1.55, 1.45),
              (-0.5, 2.75, -0.25, 1.25), (0.85, 2.6, 0.95, 1.15), (-1.0, 1.3, -0.9, 1.2)]
    cards = _bush_body(g, lr, leaf, 70, clumps, accent=None)
    # berry clusters (3-5 small berries, partly sunk into the foliage, with a calyx and a stem)
    berry = "Gold" if golden else "Berry"
    rb = 0.24 if golden else 0.21
    spots = [c for c in cards if c[1].y > -0.1]
    lr.shuffle(spots)
    used, nclus = [], 0
    for (p, d) in spots:
        if nclus >= (8 if golden else 10):
            break
        if any((p - q).length < 1.2 for q in used):
            continue
        used.append(p)
        nclus += 1
        cnt = lr.randint(3, 5)
        tside = d.cross(Vector((0, 1, 0)))
        if tside.length < 1e-3:
            tside = Vector((1, 0, 0))
        tside.normalize()
        tup = tside.cross(d).normalized()
        for b in range(cnt):
            a = b * 2 * PI / cnt + lr.uniform(-0.3, 0.3)
            q = p + d * (rb * 0.35) + (tside * math.cos(a) + tup * math.sin(a)) * rb * 1.25
            if not golden:  # golden berries are a separate Neon part (golden_berries)
                sphere(g, rb, rb * 0.95, rb, TR(q.x, q.y, q.z), berry, segs=8, rings=5)
            cap = q + Vector((0, rb * 0.85, 0))
            for k in range(3):
                ca = k * 2 * PI / 3 + a
                sphere(g, rb * 0.55, 0.035, rb * 0.22, TR(cap.x, cap.y, cap.z) @ RY(ca) @ TR(rb * 0.3, 0, 0), "Leaf", segs=5, rings=2)
        top = p + d * 0.1
        rod(g, top, p + d * (rb * 0.35) + Vector((0, rb * 1.1, 0)), 0.035, "WoodDark", segs=4)
    return g


def golden_berries():
    """Same berry layout as berry_bush(golden=True), berries only (placed as a separate glowing Neon part)."""
    full = Geo()
    lr = random.Random(9001)
    tmp = Geo()
    clumps = [(0, 1.85, 0, 2.05), (1.45, 1.45, 0.75, 1.45), (-1.4, 1.5, 0.85, 1.45), (0.25, 1.4, -1.55, 1.45),
              (-0.5, 2.75, -0.25, 1.25), (0.85, 2.6, 0.95, 1.15), (-1.0, 1.3, -0.9, 1.2)]
    cards = _bush_body(tmp, lr, "GoldLeaf", 70, clumps, accent=None)
    rb = 0.24
    spots = [c for c in cards if c[1].y > -0.1]
    lr.shuffle(spots)
    used, nclus = [], 0
    for (p, d) in spots:
        if nclus >= 8:
            break
        if any((p - q).length < 1.2 for q in used):
            continue
        used.append(p)
        nclus += 1
        cnt = lr.randint(3, 5)
        tside = d.cross(Vector((0, 1, 0)))
        if tside.length < 1e-3:
            tside = Vector((1, 0, 0))
        tside.normalize()
        tup = tside.cross(d).normalized()
        for b in range(cnt):
            a = b * 2 * PI / cnt + lr.uniform(-0.3, 0.3)
            q = p + d * (rb * 0.35) + (tside * math.cos(a) + tup * math.sin(a)) * rb * 1.25
            sphere(full, rb, rb * 0.95, rb, TR(q.x, q.y, q.z), "Gold", segs=8, rings=5)
    return full

def carrot_patch():
    g = Geo()
    sphere(g, 2.8, 0.7, 2.3, TR(0, 0.05, 0), "Dirt", segs=14, rings=6, local_t=True, flat_bottom=0.1)
    sphere(g, 1.9, 0.5, 1.5, TR(0.3, 0.35, -0.2) @ RY(0.5), "DirtDark", segs=10, rings=5, local_t=True, flat_bottom=0.1)
    for i, (x, z) in enumerate([(-1.5, -0.9), (0.2, -1.2), (1.6, -0.3), (-0.8, 0.9), (1.0, 1.2)]):
        base = TR(x, 0.55, z)
        cyl(g, 0.42, 0.0, 1.3, base @ TR(0, 0.55, 0) @ RX(PI) @ RZ(rr(-0.1, 0.1)), "Carrot", segs=8, local_t=True)
        for k in range(3):
            a = k * 2 * PI / 3 + i
            cyl(g, 0.16, 0.02, 1.7, base @ TR(0, 0.5, 0) @ RY(a) @ RZ(0.35), "Leaf", segs=4, smooth=False, local_t=True)
    for i in range(4):
        a = i * PI / 2 + 0.4
        grass_tuft(g, TR(math.cos(a) * 2.9, 0, math.sin(a) * 2.4))
    return g


def honey_hive():
    g = Geo()
    cyl(g, 2.2, 1.9, 3.4, TR(0, -0.3, 0), "Bark", segs=12, local_t=True)
    cyl(g, 1.95, 1.95, 0.12, TR(0, 3.08, 0), "StumpTop", segs=12, smooth=False)
    for k in range(4):
        a = k * PI / 2 + 0.4
        sphere(g, 1.2, 0.7, 0.6, TR(math.cos(a) * 2.0, 0.35, -math.sin(a) * 2.0) @ RY(a), "Bark", segs=8, rings=5, flat_bottom=0.4)
    sphere(g, 0.9, 0.16, 0.55, TR(0, 1.6, 2.1), "Fungus", segs=8, rings=4)
    sphere(g, 0.7, 0.14, 0.45, TR(0.6, 2.1, 1.95), "Fungus", segs=8, rings=4)
    prof = [(3.15, 1.3), (3.5, 1.65), (3.9, 1.7), (4.25, 1.5), (4.55, 1.6), (4.95, 1.45), (5.25, 1.2), (5.55, 1.15), (5.85, 0.85), (6.1, 0.4), (6.2, 0.0)]
    lathe(g, prof, I4, ["Honey", "Honey", "HoneyDark", "Honey", "HoneyDark", "Honey", "HoneyDark", "Honey", "Honey", "Honey"], segs=14)
    cyl(g, 0.48, 0.48, 0.2, TR(0, 4.3, 1.55) @ RX(PI / 2), "HiveDark", segs=10, smooth=False)
    for (x, z) in [(1.0, 1.1), (-1.15, 0.8)]:
        sphere(g, 0.22, 0.55, 0.22, TR(x, 3.15, z), "Honey", segs=6, rings=4)
    for i in range(3):
        a = i * 2.1
        bp = TR(math.cos(a) * 2.6, 5.2 + i * 0.4, -math.sin(a) * 2.6) @ RY(a)
        sphere(g, 0.3, 0.26, 0.42, bp, "Honey", segs=8, rings=5)
        sphere(g, 0.31, 0.27, 0.12, bp, "BeeBlack", segs=8, rings=4)
        for s in (-1, 1):
            sphere(g, 0.32, 0.05, 0.18, bp @ TR(s * 0.3, 0.25, 0), "Glass", segs=6, rings=3)
    return g


# ------------------------------------------------------------------ farm props
def barrel():
    g = Geo()
    lathe(g, [(0, 0.9), (0.5, 1.05), (1.2, 1.15), (1.9, 1.05), (2.4, 0.9)], I4, "Wood", segs=12)
    for y in (0.45, 1.95):
        r = 1.07 if y < 1 else 1.07
        lathe(g, [(y - 0.12, r + 0.04), (y + 0.12, r + 0.04)], I4, "Iron", segs=12, cap0=False, cap1=False)
    return g


def crate(s=2.0):
    g = Geo()
    box(g, s, s, s, TR(0, s / 2, 0), "Wood", bevel=0.08)
    for face in (1, -1):
        box(g, s * 1.02, 0.25, 0.12, TR(0, s / 2, face * s / 2) @ RZ(PI / 4 * face), "WoodDark")
        box(g, 0.12, 0.25, s * 1.02, TR(face * s / 2, s / 2, 0) @ RX(PI / 4 * face), "WoodDark")
    return g


def round_bale():
    g = Geo()
    m = TR(0, 2.4, 0) @ RZ(-PI / 2) @ TR(0, -1.8, 0)
    lathe(g, [(0, 2.05), (0.12, 2.38), (3.48, 2.38), (3.6, 2.05)], m, "Hay", segs=16)
    for y in (-0.01, 3.61):
        cyl(g, 1.7, 1.7, 0.02, m @ TR(0, y, 0), "HayDark", segs=16, smooth=False)
    lathe(g, [(1.0, 2.41), (1.25, 2.41)], m, "Rope", segs=16, cap0=False, cap1=False)
    lathe(g, [(2.35, 2.41), (2.6, 2.41)], m, "Rope", segs=16, cap0=False, cap1=False)
    return g


def square_bale_into(g, M):
    box(g, 3.6, 2.0, 2.2, M @ TR(0, 1.0, 0), "Hay", bevel=0.3, seg=2, smooth=True, local_t=True)
    for x in (-0.9, 0.9):
        box(g, 0.18, 2.06, 2.26, M @ TR(x, 1.0, 0), "Rope")


def square_bale():
    g = Geo()
    square_bale_into(g, I4)
    return g


def hay_stack():
    g = Geo()
    for i, x in enumerate((-3.7, 0, 3.7)):
        square_bale_into(g, TR(x, 0, 0) @ RY(rr(-0.05, 0.05)))
    for x in (-1.85, 1.85):
        square_bale_into(g, TR(x, 2.0, 0.1) @ RY(rr(-0.08, 0.08)))
    square_bale_into(g, TR(0.2, 4.0, 0) @ RY(0.15))
    return g


def hay_cart():
    g = Geo()
    box(g, 5, 0.6, 8, TR(0, 2.4, 0), "Wood", bevel=0.08)
    for s in (-1, 1):
        box(g, 0.4, 1.4, 8, TR(s * 2.4, 3.3, 0), "WoodLight", bevel=0.06)
        cyl(g, 1.7, 1.7, 0.5, TR(s * 2.9, 1.7, -1.5) @ RZ(PI / 2) @ TR(0, -0.25, 0), "WoodDark", segs=14, smooth=False)
        cyl(g, 0.45, 0.45, 0.6, TR(s * 3.0, 1.7, -1.5) @ RZ(PI / 2) @ TR(0, -0.3, 0), "Iron", segs=8, smooth=False)
        plank(g, (s * 1.0, 2.2, 4.0), (s * 0.5, 1.5, 7.5), 0.35, 0.35, "WoodDark")
    box(g, 4.4, 1.9, 6.6, TR(0, 3.6, 0) @ RX(0.05), "Hay", bevel=0.5, seg=2, smooth=True, local_t=True)
    return g


def scarecrow():
    g = Geo()
    box(g, 0.5, 8, 0.5, TR(0, 4, 0), "Wood")
    box(g, 7, 0.45, 0.45, TR(0, 5.6, 0) @ RZ(0.05), "Wood")
    box(g, 3, 3, 1.6, TR(0, 5.0, 0), "Red", bevel=0.25, seg=2, smooth=True)
    box(g, 0.9, 0.9, 0.12, TR(0.6, 4.4, 0.82) @ RZ(0.3), "Blue")
    for s in (-1, 1):
        box(g, 2.2, 1.1, 1.1, TR(s * 2.4, 5.6, 0), "Red", bevel=0.2, seg=2, smooth=True)
        cyl(g, 0.45, 0.0, 1.0, TR(s * 3.5, 5.6, 0) @ RZ(-s * PI / 2), "Hay", segs=6, smooth=False)
    sphere(g, 1.1, 1.1, 1.1, TR(0, 7.6, 0), "Skin", segs=12, rings=8)
    for s in (-1, 1):
        sphere(g, 0.16, 0.16, 0.08, TR(s * 0.4, 7.8, 1.05), "BeeBlack", segs=6, rings=4)
    cyl(g, 2.2, 2.2, 0.2, TR(0, 8.5, 0), "Hay", segs=14, smooth=False)
    cyl(g, 1.0, 0.25, 1.7, TR(0, 8.6, 0), "HayDark", segs=10)
    return g


def wheelbarrow():
    g = Geo()
    box(g, 3, 1.3, 2.2, TR(0, 1.6, 0) @ RZ(0.12), "Metal", bevel=0.2, seg=1)
    cyl(g, 0.8, 0.8, 0.4, TR(1.6, 0.8, 0) @ RX(PI / 2) @ TR(0, -0.2, 0), "WoodDark", segs=12, smooth=False)
    for s in (-1, 1):
        plank(g, (1.4, 1.0, s * 0.7), (-2.6, 1.9, s * 0.9), 0.25, 0.25, "Wood")
        plank(g, (-0.8, 0.0, s * 0.7), (-0.8, 1.2, s * 0.7), 0.25, 0.25, "Wood")
    return g


def soil_plot():
    g = Geo()
    box(g, 18, 0.7, 26, TR(0, 0.2, 0), "Dirt", bevel=0.25, seg=1, local_t=True)
    for r in range(-3, 4):
        rx = r * 2.4
        box(g, 1.4, 0.7, 24.5, TR(rx, 0.55, 0), "DirtDark", bevel=0.3, seg=2, smooth=True, local_t=True)
        for zz in range(-10, 11, 4):
            if rng.random() < 0.6:
                col = "Hay" if rng.random() < 0.6 else "Leaf"
                hh = rr(0.8, 1.8)
                cyl(g, 0.2, 0.02, hh, TR(rx + rr(-0.3, 0.3), 0.85, zz + rr(-1.2, 1.2)) @ RX(rr(-0.4, 0.4)) @ RZ(rr(-0.4, 0.4)),
                    col, segs=3, smooth=False, local_t=True)
    return g


def bench():
    g = Geo()
    for z in (-0.5, 0, 0.5):
        box(g, 5, 0.25, 0.45, TR(0, 1.65, z), "WoodLight", bevel=0.06)
    for y in (2.4, 2.95):
        box(g, 5, 0.42, 0.2, TR(0, y, -0.85) @ RX(-0.12), "WoodLight", bevel=0.05)
    for x in (-2.0, 2.0):
        box(g, 0.35, 1.6, 1.4, TR(x, 0.8, 0), "WoodDark", bevel=0.05)
        box(g, 0.3, 1.7, 0.3, TR(x, 2.4, -0.8), "WoodDark")
    return g


def flour_sacks():
    g = Geo()
    for i, x in enumerate((-1.6, 0, 1.6)):
        m = TR(x, 0, rr(-0.2, 0.2)) @ RY(rr(-0.4, 0.4))
        sphere(g, 0.75, 1.05, 0.6, m @ TR(0, 1.0, 0), "Cream", segs=10, rings=6, local_t=True, flat_bottom=0.85)
        cyl(g, 0.3, 0.42, 0.45, m @ TR(0, 1.9, 0), "Cream", segs=8)
        cyl(g, 0.33, 0.33, 0.12, m @ TR(0, 1.95, 0), "Rope", segs=8, smooth=False)
    return g


# ------------------------------------------------------------------ fences, lamps
def picket_fence():
    g = Geo()
    box(g, 0.6, 3.7, 0.6, TR(-4, 1.85, 0), "White", bevel=0.08)
    sphere(g, 0.36, 0.3, 0.36, TR(-4, 3.85, 0), "White", segs=8, rings=4)
    for y in (1.1, 2.5):
        box(g, 8.0, 0.34, 0.24, TR(0, y, -0.12), "White", bevel=0.05)
    x = -3.4
    while x < 3.7:
        box(g, 0.5, 2.7, 0.18, TR(x, 1.45, 0.1), "White", bevel=0.04)
        cyl(g, 0.36, 0.0, 0.5, TR(x, 2.8, 0.1) @ RY(PI / 4), "White", segs=4, smooth=False)
        x += 0.8
    return g


def rail_fence(broken=False):
    g = Geo()
    box(g, 0.6, 3.1, 0.6, TR(-4, 1.4, 0) @ RZ(0.04), "WoodDark", bevel=0.06)
    if broken:
        plank(g, (-4, 1.0, 0.1), (4, 1.05, 0.1), 0.42, 0.3, "Wood")
        plank(g, (-4, 2.2, 0.1), (1.2, 0.3, 0.3), 0.42, 0.3, "Wood")
    else:
        plank(g, (-4, 1.0, 0.1), (4, 1.0, 0.1), 0.42, 0.3, "Wood")
        plank(g, (-4, 2.2, 0.1), (4, 2.15, 0.1), 0.42, 0.3, "Wood")
    return g


def lamp():
    g = Geo()
    box(g, 1.7, 1.3, 1.7, TR(0, 0.65, 0), "Stone", bevel=0.18, seg=1)
    box(g, 1.3, 0.3, 1.3, TR(0, 1.45, 0), "Stone", bevel=0.08)
    box(g, 0.55, 5.4, 0.55, TR(0, 4.3, 0), "WoodDark", bevel=0.06)
    box(g, 1.7, 0.25, 1.7, TR(0, 7.0, 0), "WoodDark", bevel=0.05)
    box(g, 1.2, 1.5, 1.2, TR(0, 7.85, 0), "LampGlow")
    for sx in (-1, 1):
        for sz in (-1, 1):
            box(g, 0.2, 1.6, 0.2, TR(sx * 0.66, 7.85, sz * 0.66), "WoodDark")
    box(g, 1.7, 0.22, 1.7, TR(0, 8.7, 0), "WoodDark", bevel=0.05)
    cyl(g, 1.25, 0.0, 1.0, TR(0, 8.8, 0) @ RY(PI / 4), "WoodDark", segs=4, smooth=False)
    sphere(g, 0.2, 0.2, 0.2, TR(0, 9.9, 0), "Gold", segs=6, rings=4)
    return g


# ------------------------------------------------------------------ windmill
def windmill():
    g = Geo()
    cyl(g, 16, 16, 0.5, TR(0, -0.1, 0), "Stone", segs=24, smooth=False)
    cyl(g, oct_r(9.5), oct_r(9.2), 6, TR(0, 0.3, 0) @ RY(OCT), "StoneGrey", segs=8, smooth=False, local_t=True)
    y = 6.3
    for i, (a0, a1) in enumerate([(8.4, 7.6), (7.4, 6.8), (6.4, 6.0)]):
        cyl(g, oct_r(a0), oct_r(a1), 10, TR(0, y, 0) @ RY(OCT), "Cream", segs=8, smooth=False, local_t=True)
        cyl(g, oct_r(a0 + 0.35), oct_r(a0 + 0.35), 0.8, TR(0, y, 0) @ RY(OCT), "WoodDark", segs=8, smooth=False)
        cyl(g, oct_r((a0 + a1) / 2 + 0.12), oct_r((a0 + a1) / 2 + 0.12), 0.45, TR(0, y + 5, 0) @ RY(OCT), "WoodDark", segs=8, smooth=False)
        for k in range(8):
            th = PI / 8 + k * PI / 4
            rc0, rc1 = oct_r(a0) - 0.05, oct_r(a1) - 0.05
            rod(g, (math.cos(th) * rc0, y, -math.sin(th) * rc0), (math.cos(th) * rc1, y + 10, -math.sin(th) * rc1), 0.3, "WoodDark", segs=4)
        # X braces on the four diagonal-free faces
        for k in (0, 2, 4, 6):
            th0 = PI / 8 + k * PI / 4 - PI / 4
            th1 = th0 + PI / 4
            mid = (a0 + a1) / 2 + 0.08
            r = oct_r(mid)
            p0 = (math.cos(th0) * r, y + 0.6, -math.sin(th0) * r)
            p1 = (math.cos(th1) * r, y + 4.8, -math.sin(th1) * r)
            if k != 6 or i == 0:
                rod(g, p0, p1, 0.18, "WoodDark", segs=4)
        if i >= 1:
            for face in (0, 1, 2):  # +Z, +X, -X
                ang = [PI / 2, 0, PI][face]
                ap = (a0 + a1) / 2 + 0.18
                wp = Vector((math.cos(ang) * ap, y + 5.3, math.sin(ang) * ap))
                yaw = math.atan2(-wp.x, wp.z) * -1
                m = TR(*wp) @ RY(-ang + PI / 2)
                box(g, 2.6, 3.2, 0.3, m, "WoodDark")
                box(g, 2.0, 2.6, 0.32, m @ TR(0, 0, 0.04), "Glass")
                box(g, 0.18, 2.6, 0.36, m @ TR(0, 0, 0.05), "WoodDark")
                box(g, 3.0, 0.7, 0.8, m @ TR(0, -1.9, 0.4), "Wood", bevel=0.08)
                for fx in (-0.9, 0, 0.9):
                    sphere(g, 0.36, 0.32, 0.36, m @ TR(fx, -1.35, 0.45), ["FlowerPink", "FlowerYellow", "FlowerLilac"][int(fx + 1.5) % 3], segs=6, rings=4)
        y += 10
    # balcony
    by = 26.3
    cyl(g, oct_r(10), oct_r(10), 0.6, TR(0, by - 0.6, 0) @ RY(OCT), "WoodLight", segs=8, smooth=False)
    for k in range(8):
        th0 = PI / 8 + k * PI / 4
        th1 = th0 + PI / 4
        r = oct_r(10) - 0.4
        a = (math.cos(th0) * r, by + 2.0, -math.sin(th0) * r)
        b = (math.cos(th1) * r, by + 2.0, -math.sin(th1) * r)
        plank(g, a, b, 0.35, 0.35, "WoodDark", bevel=0.04)
        box(g, 0.4, 2.1, 0.4, TR(a[0], by + 1.0, a[2]), "WoodDark")
        mid = ((a[0] + b[0]) / 2, (a[2] + b[2]) / 2)
        box(g, 0.28, 2.0, 0.28, TR(mid[0], by + 1.0, mid[1]), "WoodDark")
    # roof
    cyl(g, oct_r(7.4), oct_r(7.4), 1.0, TR(0, y, 0) @ RY(OCT), "WoodDark", segs=8, smooth=False)
    cyl(g, oct_r(8.6), 0.0, 11, TR(0, y + 0.9, 0) @ RY(OCT), "Roof", segs=8, smooth=False, local_t=True)
    cyl(g, 0.3, 0.3, 2.0, TR(0, y + 11.3, 0), "Gold", segs=6)
    sphere(g, 0.55, 0.55, 0.55, TR(0, y + 13.4, 0), "Gold", segs=8, rings=5)
    # door (+Z)
    box(g, 4.2, 6.0, 0.4, TR(0, 3.3, 9.45), "WoodDark")
    box(g, 3.6, 5.4, 0.42, TR(0, 3.2, 9.5), "Wood", bevel=0.05)
    cyl(g, 1.8, 1.8, 0.44, TR(0, 5.9, 9.28) @ RX(PI / 2), "Wood", segs=12, smooth=False)
    sphere(g, 0.22, 0.22, 0.22, TR(1.1, 3.0, 9.8), "Gold", segs=6, rings=4)
    # axle to the blade hub (hub at y-3, z=11.6)
    cyl(g, 0.7, 0.7, 7.4, TR(0, y - 3, 4.6) @ RX(PI / 2), "WoodDark", segs=10, smooth=True)
    # sacks, barrel, crate by the door
    for i in range(3):
        sp = TR(-5.5 + i * 1.6, 0.2, 12.2) @ RY(rr(-0.4, 0.4))
        sphere(g, 0.75, 1.0, 0.6, sp @ TR(0, 1.0, 0), "Cream", segs=10, rings=6, local_t=True, flat_bottom=0.85)
        cyl(g, 0.3, 0.4, 0.4, sp @ TR(0, 1.85, 0), "Cream", segs=8)
    g.add_geo(barrel(), TR(6, 0.2, 11.5))
    g.add_geo(crate(2.0), TR(8.6, 0.2, 9.5) @ RY(0.3))
    return g, y - 3  # hub height


def windmill_blades():
    g = Geo()
    cyl(g, 1.5, 1.5, 2.4, TR(0, 0, -1.2) @ RX(PI / 2), "WoodDark", segs=12, smooth=True)
    sphere(g, 0.9, 0.9, 0.9, TR(0, 0, 1.3), "Gold", segs=10, rings=6)
    for k in range(4):
        rot = RZ(k * PI / 2 + PI / 4)
        box(g, 1.0, 26, 0.8, rot @ TR(0, 13.5, 0), "WoodDark", bevel=0.1)
        box(g, 5.4, 19, 0.3, rot @ TR(3.2, 15.5, 0.3), "Cream", bevel=0.05)
        box(g, 5.6, 3.0, 0.42, rot @ TR(3.2, 24, 0.3), "Red", bevel=0.06)
        box(g, 5.6, 1.6, 0.42, rot @ TR(3.2, 6.6, 0.3), "Red", bevel=0.06)
        box(g, 0.4, 19.4, 0.5, rot @ TR(6.0, 15.5, 0.3), "WoodDark")
        for s in range(4):
            box(g, 6.0, 0.35, 0.46, rot @ TR(3.0, 7.0 + s * 5.6, 0.35), "WoodDark")
    return g


# ------------------------------------------------------------------ water side
def bridge():
    g = Geo()
    W = 12.6
    L = 13.0
    rise = 2.2

    def yz(z):
        return 0.2 + rise * math.cos(clamp_(z / L) * PI / 2)

    z = -L
    while z < L - 0.01:
        z1 = min(z + 1.25, L)
        zm = (z + z1) / 2
        y0, y1 = yz(z), yz(z1)
        a = (0, y0 + 0.2, z)
        b = (0, y1 + 0.2, z1)
        m = lookat_y(a, b) @ TR(0, math.dist(a, b) / 2, 0)
        box(g, W, math.dist(a, b) - 0.08, 0.3, m, "WoodLight" if int(zm) % 2 == 0 else "Wood", bevel=0.05)
        z = z1
    for s in (-1, 1):
        x = s * (W / 2 - 0.6)
        zz = [-L + i * (2 * L / 10) for i in range(11)]
        for i in range(10):
            plank(g, (x, yz(zz[i]) - 0.35, zz[i]), (x, yz(zz[i + 1]) - 0.35, zz[i + 1]), 0.7, 0.6, "WoodDark", bevel=0.05)
        xr = s * (W / 2 + 0.15)
        posts = [-L + 0.5, -L / 2, 0, L / 2, L - 0.5]
        for pz in posts:
            box(g, 0.6, 3.6, 0.6, TR(xr, yz(pz) + 1.6, pz), "Wood", bevel=0.06)
            sphere(g, 0.36, 0.28, 0.36, TR(xr, yz(pz) + 3.5, pz), "WoodDark", segs=8, rings=4)
        for i in range(len(posts) - 1):
            p0, p1 = posts[i], posts[i + 1]
            plank(g, (xr, yz(p0) + 3.0, p0), (xr, yz(p1) + 3.0, p1), 0.4, 0.4, "WoodDark", bevel=0.05)
            plank(g, (xr, yz(p0) + 1.6, p0), (xr, yz(p1) + 1.6, p1), 0.3, 0.3, "Wood", bevel=0.04)
        for pz in (-L + 2, L - 2):
            cyl(g, 0.45, 0.45, 3.5, TR(s * 3.5, -2.4, pz), "WoodDark", segs=8)
    return g


def clamp_(v):
    return max(-1.0, min(1.0, v))


def pier():
    g = Geo()
    L = 20
    for i in range(16):
        z = 0.6 + i * 1.25
        box(g, 6, 0.32, 1.15, TR(0, 1.5, z), "WoodLight" if i % 2 else "Wood", bevel=0.05)
    for s in (-1, 1):
        box(g, 0.45, 0.6, L, TR(s * 2.6, 1.1, L / 2), "WoodDark")
        for z in range(2, L + 1, 6):
            cyl(g, 0.38, 0.38, 4.2, TR(s * 2.7, -2.6, z), "WoodDark", segs=8)
            sphere(g, 0.4, 0.3, 0.4, TR(s * 2.7, 1.7, z), "WoodDark", segs=8, rings=4)
    return g


def hull_half(g, L, W, D, M, col, deck_col, n=14, segs=10, bow_p=1.7, stern_p=3.0):
    verts, faces, fc = [], [], []
    rings = []
    for i in range(n + 1):
        x = -L / 2 + L * i / n
        u = abs(x) / (L / 2)
        p = bow_p if x > 0 else stern_p
        s = max(0.0, 1 - u ** p) ** (1 / p)
        s = max(s, 0.04)
        ring = []
        for j in range(segs + 1):
            ph = PI * j / segs
            ring.append(len(verts))
            verts.append((x, -D * s ** 0.6 * math.sin(ph), W * s * math.cos(ph)))
        rings.append(ring)
    for i in range(n):
        for j in range(segs):
            faces.append((rings[i][j], rings[i + 1][j], rings[i + 1][j + 1], rings[i][j + 1]))
            fc.append(col)
    for i in range(n):  # deck (left edge j=0, right edge j=segs)
        faces.append((rings[i][0], rings[i][segs], rings[i + 1][segs], rings[i + 1][0]))
        fc.append(deck_col)
    # end caps
    for ring in (rings[0], rings[-1]):
        c = len(verts)
        verts.append((verts[ring[0]][0], -D * 0.2, 0))
        for j in range(segs):
            faces.append((ring[j], ring[j + 1], c))
            fc.append(col)
    add_r(g, verts, faces, fc, M, smooth=True, orient=(0, -D * 0.4, 0))
    return lambda x: max(0.04, (1 - (abs(x) / (L / 2)) ** (bow_p if x > 0 else stern_p))) ** (1 / (bow_p if x > 0 else stern_p)) * W


def rowboat():
    g = Geo()
    hull_half(g, 7.4, 1.6, 1.3, TR(0, 1.2, 0) @ RY(PI / 2), "Wood", "WoodLight", n=10, segs=8, bow_p=1.6, stern_p=2.6)
    box(g, 2.9, 0.22, 0.8, TR(0, 1.05, 0.6), "WoodLight")
    box(g, 2.6, 0.22, 0.8, TR(0, 1.05, -1.6), "WoodLight")
    for s in (-1, 1):
        plank(g, (s * 0.6, 1.25, 0.2), (s * 2.6, 0.5, -2.2), 0.22, 0.22, "WoodDark")
    return g


def reeds():
    g = Geo()
    for j in range(6):
        hh = rr(2.4, 4.4)
        b = TR(rr(-0.8, 0.8), 0, rr(-0.8, 0.8)) @ RX(rr(-0.15, 0.15)) @ RZ(rr(-0.15, 0.15))
        cyl(g, 0.1, 0.06, hh, b, "Reed", segs=4, smooth=False, cap=False, local_t=True)
        if j % 2 == 0:
            sphere(g, 0.22, 0.5, 0.22, b @ TR(0, hh + 0.3, 0), "Cattail", segs=6, rings=4)
    for k in range(3):
        cyl(g, 0.25, 0.0, rr(1.5, 2.4), TR(rr(-0.9, 0.9), 0, rr(-0.9, 0.9)) @ RZ(rr(-0.4, 0.4)), "Reed", segs=3, smooth=False, local_t=True)
    return g


# ------------------------------------------------------------------ airship dock
def landing_pad():
    g = Geo()
    cyl(g, oct_r(20.4), oct_r(20.0), 1.6, TR(0, -0.4, 0) @ RY(OCT), "Stone", segs=8, smooth=False, local_t=True)
    cyl(g, oct_r(18.4), oct_r(18.4), 0.4, TR(0, 1.2, 0) @ RY(OCT), "WoodLight", segs=8, smooth=False)
    for i in range(-8, 9):
        box(g, 0.14, 0.06, 36.6 * max(0.15, 1 - (abs(i) / 9.6) ** 3) ** 0.5, TR(i * 2.1, 1.62, 0), "Wood")
    lathe(g, [(1.62, 9.2), (1.62, 7.8)], I4, "Cream", segs=24, cap0=False, cap1=False)
    lathe(g, [(1.63, 9.2), (1.66, 9.2)], I4, "Cream", segs=24, cap0=False, cap1=False)
    cyl(g, 9.2, 9.2, 0.07, TR(0, 1.6, 0), "Cream", segs=24, smooth=False)
    cyl(g, 7.8, 7.8, 0.09, TR(0, 1.61, 0), "WoodLight", segs=24, smooth=False)
    for k in range(8):
        a = k * PI / 4
        L = 7.6 if k % 2 == 0 else 5.2
        verts = [(0, 1.72, 0), (math.cos(a + 0.12) * 1.3, 1.72, -math.sin(a + 0.12) * 1.3), (math.cos(a) * L, 1.72, -math.sin(a) * L),
                 (math.cos(a - 0.12) * 1.3, 1.72, -math.sin(a - 0.12) * 1.3)]
        add_r(g, verts, [(0, 1, 2, 3)], ["Red" if k % 2 == 0 else "Gold"], I4, smooth=False, orient_up=True)
    cyl(g, 1.0, 1.0, 0.14, TR(0, 1.68, 0), "Gold", segs=12, smooth=False)
    for i in range(1, 4):
        hh = PAD * (4 - i) / 4
        box(g, 11, hh, 1.6, TR(0, hh / 2, -18.9 - i * 1.5), "WoodLight", bevel=0.05)
    return g


PAD = 1.6


def mooring_deck():
    """Origin = deck centre on the ground. Deck top at 6.2; stairs climb +X from the pad (x=-29..-17)."""
    g = Geo()
    top = 6.2
    for i in range(14):
        x = -16.25 + i * 2.5
        box(g, 2.4, 0.4, 18, TR(x, top - 0.2, 0), "WoodLight" if i % 2 else "Wood", bevel=0.05)
    box(g, 34, 0.6, 0.6, TR(0, top - 0.7, 8.6), "WoodDark")
    box(g, 34, 0.6, 0.6, TR(0, top - 0.7, -8.6), "WoodDark")
    for x in (-16, -8, 0, 8, 16):
        for z in (-8.4, 8.4):
            cyl(g, 0.55, 0.55, top - 0.2, TR(x, -0.6, z), "WoodDark", segs=8)
    for z in (-8.8, 8.8):
        box(g, 34, 0.4, 0.4, TR(0, top + 2.6, z), "WoodDark", bevel=0.05)
        for x in range(-16, 17, 4):
            box(g, 0.45, 2.8, 0.45, TR(x, top + 1.4, z), "WoodDark")
    steps = 8
    for i in range(steps):
        y = PAD + (top - PAD) * (i + 1) / steps
        x = -29 + 12 * (i + 0.5) / steps
        box(g, 12 / steps + 0.05, y - 0.2, 6, TR(x, (y - 0.2) / 2, 0), "WoodLight", bevel=0.05)
    for s in (-1, 1):
        plank(g, (-29, PAD + 1.8, s * 3.2), (-17, top + 2.4, s * 3.2), 0.35, 0.35, "WoodDark")
        box(g, 0.4, 2.6, 0.4, TR(-28.6, PAD + 1.3, s * 3.2), "WoodDark")
    for x in (-12, 12):
        cyl(g, 0.55, 0.45, 1.6, TR(x, top, 7), "Iron", segs=10)
        sphere(g, 0.6, 0.35, 0.6, TR(x, top + 1.6, 7), "Iron", segs=10, rings=4)
    lathe(g, [(top, 1.1), (top + 0.6, 1.1)], TR(4, 0, -6.4), "Rope", segs=14, cap0=False)
    g.add_geo(crate(2.0), TR(12, top, -5.5))
    g.add_geo(barrel(), TR(14.5, top, -3))
    plank(g, (-2, top, -6.5), (-2, top + 5.3, -1.6), 3.0, 0.4, "WoodLight")
    return g


def airship():
    """Origin = hull deck centre. Bow = +X. Cream/pink striped balloon, wooden hull, golden pig figurehead."""
    g = Geo()
    L, W, D = 26, 5.2, 5.0
    half_w = hull_half(g, L, W, D, I4, "Wood", "WoodLight", n=16, segs=12)
    # gold trim + rails
    xs = [-L / 2 + 0.6 + i * (L - 1.2) / 12 for i in range(13)]
    for s in (-1, 1):
        for i in range(12):
            a = (xs[i], 0.1, s * half_w(xs[i]) * 0.98)
            b = (xs[i + 1], 0.1, s * half_w(xs[i + 1]) * 0.98)
            plank(g, a, b, 0.5, 0.45, "Gold", bevel=0.05)
            a2 = (xs[i], 1.6, s * half_w(xs[i]) * 0.92)
            b2 = (xs[i + 1], 1.6, s * half_w(xs[i + 1]) * 0.92)
            plank(g, a2, b2, 0.3, 0.3, "WoodDark", bevel=0.04)
        for x in xs:
            box(g, 0.28, 1.5, 0.28, TR(x, 0.85, s * half_w(x) * 0.92), "WoodDark")
        # engines
        cyl(g, 0.9, 0.9, 4.6, TR(1.3, -1.6, s * 6.0) @ RZ(PI / 2), "Wood", segs=12)
        cyl(g, 1.05, 1.05, 0.5, TR(-1.6, -1.6, s * 6.0) @ RZ(PI / 2), "Gold", segs=12)
        box(g, 0.3, 4.2, 0.7, TR(1.6, -1.6, s * 6.0), "WoodDark", bevel=0.05)
        plank(g, (0, -1.0, s * 4.6), (0, -1.4, s * 5.4), 0.5, 0.5, "Iron")
        sphere(g, 0.55, 0.55, 0.15, TR(-4, -1.6, s * (half_w(-4) * 0.93)), "Gold", segs=10, rings=5)
    # cabin + wheel
    box(g, 4.2, 3.0, 5.0, TR(-9.2, 1.5, 0), "WoodLight", bevel=0.08)
    box(g, 4.3, 1.3, 3.8, TR(-9.2, 2.0, 0), "Glass")
    box(g, 5.0, 0.45, 6.0, TR(-9.2, 3.3, 0) @ RZ(0.08), "Red", bevel=0.1)
    lathe(g, [(-0.12, 1.1), (0.12, 1.1)], TR(-6.6, 2.6, 0) @ RZ(PI / 2), "WoodDark", segs=12)
    plank(g, (-6.6, 0, 0), (-6.6, 2.6, 0), 0.3, 0.3, "WoodDark")
    # crates & barrel on deck
    g.add_geo(crate(1.6), TR(4, 0, -2.4))
    g.add_geo(crate(1.4), TR(6.2, 0, -2.6) @ RY(0.4))
    g.add_geo(barrel(), TR(5, 0, 2.2) @ SC(0.8, 0.8, 0.8))
    # golden pig figurehead (bow)
    hp = TR(13.6, 0.6, 0)
    sphere(g, 1.5, 1.4, 1.4, hp, "Gold", segs=14, rings=8)
    cyl(g, 0.65, 0.6, 0.8, hp @ TR(1.2, -0.2, 0) @ RZ(-PI / 2), "Gold", segs=12)
    for s in (-1, 1):
        sphere(g, 0.14, 0.16, 0.14, hp @ TR(2.0, -0.2, s * 0.25), "HiveDark", segs=6, rings=4)
        sphere(g, 0.2, 0.22, 0.2, hp @ TR(1.1, 0.45, s * 0.6), "BeeBlack", segs=6, rings=4)
        cyl(g, 0.5, 0.0, 0.9, hp @ TR(-0.2, 1.1, s * 0.75) @ RX(-s * 0.35), "Gold", segs=6, smooth=False)
    for k in range(5):
        a = k * 0.9
        sphere(g, 0.28, 0.28, 0.28, TR(-13.8 - 0.4 * math.cos(a) - k * 0.15, 0.9 + 0.4 * math.sin(a), 0), "Pink", segs=6, rings=4)
    # balloon (lathe along X): cream with pink stripes
    bc = TR(-1, 14.6, 0) @ RZ(-PI / 2)
    n = 18
    prof = []
    for i in range(n + 1):
        y = -14 + 28 * i / n
        u = abs(y) / 14.0
        r = 7.3 * max(0.0, 1 - u ** 2.2) ** (1 / 2.2)
        prof.append((y, max(r, 0.0)))
    cols = []
    for i in range(n):
        cols.append("Pink" if i % 3 == 1 else "Cream")
    lathe(g, prof, bc, cols, segs=24)
    for y in (-5.5, 6.0):
        r = 7.3 * max(0.0, 1 - (abs(y) / 14) ** 2.2) ** (1 / 2.2) + 0.12
        lathe(g, [(y - 0.35, r), (y + 0.35, r)], bc, "Rope", segs=24, cap0=False, cap1=False)
    sphere(g, 0.8, 0.8, 0.8, TR(13.0, 14.6, 0), "Gold", segs=10, rings=6)
    # tail fins
    for k in range(4):
        r = RX(k * PI / 2)
        box(g, 4.6, 3.4, 0.35, TR(-11.8, 14.6, 0) @ r @ TR(0, 5.6, 0) @ RZ(-0.35), "WoodLight", bevel=0.08)
        box(g, 4.8, 0.4, 0.5, TR(-11.8, 14.6, 0) @ r @ TR(0.6, 7.3, 0) @ RZ(-0.35), "Red", bevel=0.05)
    cyl(g, 0.6, 0.4, 1.8, TR(-14.6, 14.6, 0) @ RZ(PI / 2), "Iron", segs=10)
    box(g, 0.3, 4.6, 0.7, TR(-16.6, 14.6, 0), "WoodDark", bevel=0.05)
    # ropes
    for x in (-8, 0, 8):
        for s in (-1, 1):
            rod(g, (x, 1.6, s * half_w(x) * 0.9), (x * 0.9, 8.2, s * 3.4), 0.09, "Rope", segs=4)
    # lantern under the balloon
    box(g, 1.0, 1.3, 1.0, TR(1.0, 6.4, 0), "LampGlow")
    box(g, 1.2, 0.2, 1.2, TR(1.0, 7.15, 0), "WoodDark")
    rod(g, (1.0, 7.2, 0), (1.0, 7.6, 0), 0.08, "Rope")
    # bowsprit + pennants
    plank(g, (12.4, 1.4, 0), (17.8, 4.0, 0), 0.4, 0.4, "WoodDark")
    rod(g, (17.8, 4.0, 0), (12.8, 14.4, 0), 0.05, "Rope", segs=3)
    for i in range(1, 4):
        t = i / 4
        px, py = 17.8 + (12.8 - 17.8) * t, 4.0 + (14.4 - 4.0) * t
        add_r(g, [(px, py, 0), (px - 0.2, py - 1.7, 0), (px + 0.9, py - 0.6, 0)], [(0, 1, 2), (0, 2, 1)], ["Pink", "Pink"], I4, smooth=False)
    return g


def stall():
    """Front (customer side) = +Z."""
    g = Geo()
    box(g, 12, 3.4, 3.2, TR(0, 1.7, 0), "Wood", bevel=0.1)
    box(g, 12.6, 0.4, 3.8, TR(0, 3.6, 0), "WoodLight", bevel=0.08)
    box(g, 11, 2.2, 0.2, TR(0, 1.8, 1.65), "Cream", bevel=0.05)
    for x in (-3.6, 0, 3.6):
        box(g, 0.3, 2.4, 0.26, TR(x, 1.8, 1.72), "WoodDark")
    for x in (-6, 6):
        box(g, 0.7, 9.0, 0.7, TR(x, 4.5, 2.0), "WoodDark", bevel=0.06)
        box(g, 0.7, 10.6, 0.7, TR(x, 5.3, -3.5), "WoodDark", bevel=0.06)
    strips = 8
    for i in range(strips):
        x = -6.6 + (i + 0.5) * (13.2 / strips)
        a = (x, 10.6, -3.9)
        b = (x, 8.7, 2.9)
        plank(g, a, b, 13.2 / strips + 0.02, 0.3, "Red" if i % 2 == 0 else "Cream", bevel=0.03)
        sphere(g, 13.2 / strips / 2 + 0.02, 0.55, 0.18, TR(x, 8.45, 2.95), "Cream" if i % 2 == 0 else "Red", segs=8, rings=4, flat_bottom=None)
    # sign board above the awning front (text = SurfaceGui on an invisible anchor in Roblox)
    box(g, 9.4, 2.6, 0.4, TR(0, 11.6, 2.3), "WoodDark", bevel=0.08)
    box(g, 8.8, 2.1, 0.42, TR(0, 11.6, 2.3), "Cream")
    for x in (-3.8, 3.8):
        box(g, 0.35, 1.6, 0.35, TR(x, 10.3, 2.3), "WoodDark")
    # baskets with goods
    for bx, kind in ((-3.8, "Berry"), (-1.0, "Carrot")):
        lathe(g, [(3.8, 0.9), (4.6, 1.15), (4.65, 1.05)], TR(bx, 0, 0.3), "WoodLight", segs=12, cap1=False)
        for i in range(7):
            p = TR(bx + rr(-0.7, 0.7), 4.75, 0.3 + rr(-0.6, 0.6))
            if kind == "Berry":
                sphere(g, 0.32, 0.32, 0.32, p, "Berry", segs=8, rings=5)
            else:
                cyl(g, 0.22, 0.0, 1.1, p @ RX(PI / 2 + rr(-0.3, 0.3)) @ RZ(rr(-1, 1)), "Carrot", segs=6)
    for i in range(3):
        jx = 2 + i * 1.2
        lathe(g, [(3.8, 0.42), (4.2, 0.5), (4.75, 0.46), (4.85, 0.3)], TR(jx, 0, 0.2), "Honey", segs=12)
        cyl(g, 0.34, 0.34, 0.24, TR(jx, 4.85, 0.2), "Red", segs=10, smooth=False)
    g.add_geo(crate(2.0), TR(-4, 0, -3) @ RY(0.1))
    g.add_geo(crate(1.7), TR(3.4, 0, -3.2) @ RY(0.3))
    g.add_geo(barrel(), TR(7.4, 0, 1.6))
    return g


def sign_board():
    """Front = +Z. Board centre (0, 5.4, 0), 9 x 4.2 x 0.6."""
    g = Geo()
    for x in (-4.85, 4.85):
        box(g, 0.7, 7.4, 0.7, TR(x, 3.7, 0), "WoodDark", bevel=0.08)
        cyl(g, 0.6, 0.0, 0.8, TR(x, 7.4, 0) @ RY(PI / 4), "Red", segs=4, smooth=False)
    box(g, 9.0, 4.2, 0.6, TR(0, 5.4, 0), "WoodLight", bevel=0.12, seg=2)
    box(g, 9.4, 0.35, 0.7, TR(0, 7.55, 0), "WoodDark", bevel=0.05)
    return g


def rock_big():
    g = Geo()
    ico(g, 4.0, TR(0, 1.4, 0) @ RY(rr(0, PI)), "StoneGrey", subdiv=2, jit=0.16, sy=0.7)
    ico(g, 2.2, TR(3.2, 0.8, 1.2), "StoneGrey", subdiv=1, jit=0.2, sy=0.75)
    ico(g, 1.4, TR(-2.6, 0.5, 2.0), "StoneGrey", subdiv=1, jit=0.2, sy=0.75)
    return g


def lily_pads(g, M):
    for i in range(3):
        a = rr(0, 2 * PI)
        p = M @ TR(math.cos(a) * rr(0.5, 2.2), 0, math.sin(a) * rr(0.5, 2.2)) @ RY(rr(0, 2 * PI))
        cyl(g, rr(0.9, 1.5), rr(0.9, 1.5), 0.08, p, "LilyPad", segs=10, smooth=False)
        if i == 0:
            for k in range(5):
                b = k * 2 * PI / 5
                sphere(g, 0.3, 0.22, 0.14, p @ TR(math.cos(b) * 0.22, 0.2, math.sin(b) * 0.22) @ RY(-b), "FlowerPink", segs=6, rings=3)


def cloud():
    g = Geo()
    for k in range(5):
        d = rr(14, 24)
        sphere(g, d / 2, d * 0.36, d / 2, TR(rr(-16, 16), rr(-2, 4), rr(-7, 7)), "Cloud", segs=10, rings=5, local_t=True, flat_bottom=0.5)
    return g


# ------------------------------------------------------------------ catalogue
def build_all():
    """Returns {name: (Geo, meta)}; meta: collide, fidelity, extras."""
    P = {}
    wm, hub_y = windmill()
    P["Windmill"] = (wm, {"collide": True, "fid": "PreciseConvexDecomposition", "hubY": hub_y})
    P["WindmillBlades"] = (windmill_blades(), {"collide": False})
    P["PicketFence8"] = (picket_fence(), {"collide": True, "fid": "Box"})
    P["RailFence8"] = (rail_fence(False), {"collide": True, "fid": "Box"})
    P["RailFenceBroken8"] = (rail_fence(True), {"collide": True, "fid": "Box"})
    P["Lamp"] = (lamp(), {"collide": True, "fid": "Box", "light": [0, 7.85, 0]})
    P["Bench"] = (bench(), {"collide": True, "fid": "Hull"})
    P["Barrel"] = (barrel(), {"collide": True, "fid": "Hull"})
    P["Crate"] = (crate(2.0), {"collide": True, "fid": "Box"})
    P["FlourSacks"] = (flour_sacks(), {"collide": False})
    P["RoundBale"] = (round_bale(), {"collide": True, "fid": "Hull"})
    P["SquareBale"] = (square_bale(), {"collide": True, "fid": "Box"})
    P["HayStack"] = (hay_stack(), {"collide": True, "fid": "Default"})
    P["HayCart"] = (hay_cart(), {"collide": True, "fid": "Default"})
    P["Scarecrow"] = (scarecrow(), {"collide": True, "fid": "Default"})
    P["Wheelbarrow"] = (wheelbarrow(), {"collide": False})
    P["SoilPlot"] = (soil_plot(), {"collide": True, "fid": "PreciseConvexDecomposition"})
    P["Bridge"] = (bridge(), {"collide": True, "fid": "PreciseConvexDecomposition"})
    P["Pier"] = (pier(), {"collide": True, "fid": "PreciseConvexDecomposition"})
    P["RowBoat"] = (rowboat(), {"collide": False})
    P["Reeds"] = (reeds(), {"collide": False})
    P["RockBig"] = (rock_big(), {"collide": True, "fid": "Hull"})
    P["Bush"] = (bush_geo(1.0), {"collide": False})
    P["PineTall"] = (pine(30, 4, 0.6), {"collide": True, "fid": "Hull"})
    P["PineRound"] = (pine(22, 3, 0.75), {"collide": True, "fid": "Hull"})
    P["RoundTree"] = (round_tree(20), {"collide": True, "fid": "Hull"})
    P["LandingPad"] = (landing_pad(), {"collide": True, "fid": "PreciseConvexDecomposition"})
    P["MooringDeck"] = (mooring_deck(), {"collide": True, "fid": "PreciseConvexDecomposition"})
    P["Airship"] = (airship(), {"collide": True, "fid": "PreciseConvexDecomposition", "light": [1.0, 6.4, 0]})
    P["ForageStall"] = (stall(), {"collide": True, "fid": "PreciseConvexDecomposition"})
    P["SignBoard"] = (sign_board(), {"collide": True, "fid": "Default"})
    P["Node_BerryBush"] = (berry_bush(False), {"collide": False})
    P["Node_GoldenBerryBush"] = (berry_bush(True), {"collide": False})
    P["Node_GoldenBerries"] = (golden_berries(), {"collide": False})
    P["Node_CarrotPatch"] = (carrot_patch(), {"collide": False})
    P["Node_HoneyHive"] = (honey_hive(), {"collide": False})
    return P
