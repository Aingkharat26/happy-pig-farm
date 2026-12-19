"""Forage map 1 "Meadow" - build everything headless and export Roblox-ready GLBs + manifest + previews.

Run:  blender.exe -b --factory-startup --python meadow_build.py -- [--no-render]
Out:  ../export/ForageMeadow_*.glb, ../export/meadow_manifest.json, ../renders/*.png, ../Meadow.blend
"""
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meadow_common as mc  # noqa: E402
from meadow_common import (CONV, CONV_INV, DOCK, H, HILLS, I4, PAD_TOP, POND, POOL, RING, RY, SC, SEGS, STREAM, TR,
                           WATER_Y, Geo, add_r, box, clamp, fbm, path_dist, rmetric, rr, rng, stream_dist)  # noqa: E402
import meadow_props as mp  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP = os.path.join(ROOT, "export")
REN = os.path.join(ROOT, "renders")
os.makedirs(EXP, exist_ok=True)
os.makedirs(REN, exist_ok=True)
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PI = math.pi

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
pal_img = mc.build_palette_image(os.path.join(EXP, "T_MeadowPalette.png"))
flag_img = mc.build_flagstone_image(os.path.join(EXP, "T_MeadowFlagstone.png"))
M_PAL = mc.make_material("M_MeadowPalette", pal_img)
M_PATH = mc.make_material("M_MeadowFlagstone", flag_img)


def coll(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


C_KIT = coll("Kit")
C_TER = coll("Terrain")
C_SCN = coll("Scenery")
C_DET = coll("Detail")
C_INST = coll("Instances")

mc.build_paths_layout()
MAN = {"protos": {}, "chunks": [], "placements": [], "points": {}, "stats": {}}

# ------------------------------------------------------------------ prototypes
PROTOS = mp.build_all()
PROTO_OB = {}
for name, (g, meta) in PROTOS.items():
    ob, info = g.to_object(name, M_PAL, C_KIT)
    info.update(meta)
    MAN["protos"][name] = info
    PROTO_OB[name] = ob
print("[meadow] protos:", len(PROTOS), "max tris", max(v["tris"] for v in MAN["protos"].values()))


def place(proto, x, z, yaw=0.0, s=1.0, y=None, group="Landmarks", name=None, attrs=None):
    if y is None:
        y = H(x, z)
    sv = [s, s, s] if isinstance(s, (int, float)) else list(s)
    rec = {"p": proto, "g": group, "x": round(x, 3), "y": round(y, 3), "z": round(z, 3), "yaw": round(yaw, 5),
           "s": [round(v, 4) for v in sv]}
    if name:
        rec["n"] = name
    if attrs:
        rec["a"] = attrs
    MAN["placements"].append(rec)
    return rec


def yaw_face(fx, fz):
    """yaw so that the proto's +Z front looks along (fx, fz)."""
    return math.atan2(fx, fz)


def yaw_along(dx, dz):
    """yaw so that the proto's +X runs along (dx, dz)."""
    return math.atan2(-dz, dx)


def fence_line(proto, a, b, group="Landmarks", y=None, broken_chance=0.0):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    n = max(1, math.ceil(L / 8.6))
    piece = L / n
    for k in range(n):
        t = (k + 0.5) * piece / L
        cx, cz = a[0] + dx * t, a[1] + dz * t
        p = proto
        if broken_chance and rng.random() < broken_chance:
            p = "RailFenceBroken8"
        place(p, cx, cz, yaw_along(dx, dz), [piece / 8.0, 1, 1], y=(H(cx, cz) if y is None else y), group=group)


# ------------------------------------------------------------------ exclusion (for scatter)
CIRCLES = [(0, 0, 22, False), (POND[0], POND[1], 36, False), (POOL[0], POOL[1], 13, False), (144, 140, 16, False), (118, 132, 7, False)]
RECTS = [(-222, -152, -22, 22), (-75, 90, 160, 262)]
for (n_, hx, hz, layers) in HILLS:
    CIRCLES.append((hx, hz, layers[0][0], True))
NODE_DEFS = {
    "BerryBush": ("Wild Berry Bush", 60, [(-30, 140), (95, 95), (-115, 78), (60, -120), (-140, -70), (215, 60), (-230, 120), (125, -150),
                                          (-60, -215), (42, 30), (230, -200)]),
    "CarrotPatch": ("Wild Carrot Patch", 60, [(-170, -8), (-206, 6), (-188, -8), (-215, -17), (-140, 40), (20, 150), (140, 60), (-90, -130),
                                              (100, -190), (-235, -210), (235, 200)]),
    "HoneyHive": ("Wild Honey Hive", 60, [(-75, 175), (100, 170), (205, -110), (-215, 60), (-120, -205), (60, -232), (225, 125), (-25, -95),
                                          (175, -180), (-210, 205), (85, -40)]),
    "GoldenBerryBush": ("Golden Berry Bush", 300, [(0, -27), (-182, -180)]),
}
NODE_SPOTS = [s for d in NODE_DEFS.values() for s in d[2]]


def blocked(x, z, pad, hills_too=False):
    pd, _ = path_dist(x, z)
    if pd < 1.5 + pad:
        return True
    if stream_dist(x, z) < 6 + pad:
        return True
    for (cx, cz, r, hill) in CIRCLES:
        if (not hill or hills_too) and math.hypot(x - cx, z - cz) < r + pad:
            return True
    for (x0, x1, z0, z1) in RECTS:
        if x0 - pad < x < x1 + pad and z0 - pad < z < z1 + pad:
            return True
    for (sx, sz) in NODE_SPOTS:
        if math.hypot(x - sx, z - sz) < 5 + pad:
            return True
    return False


# ------------------------------------------------------------------ terrain colouring
def face_col(x, z, ny, h):
    dp = math.hypot(x - POND[0], z - POND[1])
    dq = math.hypot(x - POOL[0], z - POOL[1])
    ds = stream_dist(x, z)
    if dp < POND[2] - 3.5 or dq < POOL[2] - 2.5 or ds < 3.4:
        return "PondBed"
    if dp < POND[2] + 1.2 or dq < POOL[2] + 1.2 or ds < 6.2:
        return "Sand"
    if rmetric(x, z) > 300:
        return "MtnBlend"
    return "Grass"


def vert_t(x, z, h, col_hint=None):
    m = rmetric(x, z)
    if m > 299:
        e = 3.0
        gx = (mc.mtn_h(x + e, z) - mc.mtn_h(x - e, z)) / (2 * e)
        gz = (mc.mtn_h(x, z + e) - mc.mtn_h(x, z - e)) / (2 * e)
        s = math.hypot(gx, gz)
        rock = mc.smooth((s - 0.85) / 0.6)
        high = mc.smooth((h - 165) / 80) * 0.7
        return clamp(max(rock, high) + 0.1 * fbm(x / 30.0, z / 30.0, 2, 8), 0.0, 1.0)
    t = 0.56 + 0.3 * fbm(x / 16.0, z / 16.0, 2, 7) + 0.004 * h
    return clamp(t, 0.05, 0.97)


def heightfield(x0, z0, nx, nz, step, keep=None, skirt_edges=()):
    """Returns Geo with a heightfield patch (R-space grid). keep(xc, zc) -> bool filters quads."""
    g = Geo()
    verts, vts, idx = [], [], {}
    faces, fcols = [], []

    def vid(i, j):
        k = (i, j)
        if k not in idx:
            x, z = x0 + i * step, z0 + j * step
            h = HCACHE.get((round(x, 3), round(z, 3)))
            if h is None:
                h = H(x, z)
                HCACHE[(round(x, 3), round(z, 3))] = h
            idx[k] = len(verts)
            verts.append((x, h, z))
            vts.append(vert_t(x, z, h))
        return idx[k]

    for i in range(nx):
        for j in range(nz):
            xc, zc = x0 + (i + 0.5) * step, z0 + (j + 0.5) * step
            if keep and not keep(xc, zc):
                continue
            a, b, c, d = vid(i, j), vid(i, j + 1), vid(i + 1, j + 1), vid(i + 1, j)
            pa, pb, pd_ = verts[a], verts[b], verts[d]
            # normal y from the quad's gradient
            gx = (verts[d][1] - verts[a][1] + verts[c][1] - verts[b][1]) / (2 * step)
            gz = (verts[b][1] - verts[a][1] + verts[c][1] - verts[d][1]) / (2 * step)
            ny = 1 / math.sqrt(1 + gx * gx + gz * gz)
            hc = (verts[a][1] + verts[b][1] + verts[c][1] + verts[d][1]) / 4
            col = face_col(xc, zc, ny, hc)
            faces.append((a, b, c, d))
            fcols.append(col)
    vb = [CONV @ mc.Vector(v) for v in verts]
    g.add_raw_b(vb, faces, [mc.PAL_IDX[c] for c in fcols], True, vts)
    # skirts (hide hairline cracks where the ground meets the mountain mesh)
    for edge in skirt_edges:
        sv, sf = [], []
        if edge in ("x0", "x1"):
            i = 0 if edge == "x0" else nx
            line = [(x0 + i * step, z0 + j * step) for j in range(nz + 1)]
            out = (-1, 0) if edge == "x0" else (1, 0)
        else:
            j = 0 if edge == "z0" else nz
            line = [(x0 + i * step, z0 + j * step) for i in range(nx + 1)]
            out = (0, -1) if edge == "z0" else (0, 1)
        for (x, z) in line:
            h = HCACHE.get((round(x, 3), round(z, 3)), H(x, z))
            sv.append((x, h, z))
            sv.append((x, h - 4, z))
        for k in range(len(line) - 1):
            sf.append((2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2))
        cx, cz = line[len(line) // 2]
        add_r(g, sv, sf, ["Grass"] * len(sf), I4, smooth=False, orient=(cx - out[0] * 50, 0, cz - out[1] * 50))
    return g


HCACHE = {}

# ------------------------------------------------------------------ ground tiles (8x8 of 76 studs, 4-stud grid)
G0, GSTEP, GQ, GT = -304, 4, 19, 8
for ti in range(GT):
    for tj in range(GT):
        edges = []
        if ti == 0:
            edges.append("x0")
        if ti == GT - 1:
            edges.append("x1")
        if tj == 0:
            edges.append("z0")
        if tj == GT - 1:
            edges.append("z1")
        g = heightfield(G0 + ti * GQ * GSTEP, G0 + tj * GQ * GSTEP, GQ, GQ, GSTEP, skirt_edges=edges)
        name = f"Ground_{ti}_{tj}"
        ob, info = g.to_object(name, M_PAL, C_TER)
        info.update({"name": name, "g": "Ground", "collide": True, "fid": "PreciseConvexDecomposition", "kind": "ground"})
        MAN["chunks"].append(info)
print("[meadow] ground tiles done")

# ------------------------------------------------------------------ mountains (8-stud grid, outside the ground square)
MSTEP, M0 = 8, -640
NM = (2 * 640) // MSTEP
sectors = {}
for k in range(8):
    a0 = -PI + k * PI / 4
    a1 = a0 + PI / 4

    def keep(xc, zc, a0=a0, a1=a1):
        if max(abs(xc), abs(zc)) < 304:
            return False
        a = math.atan2(zc, xc)
        return a0 <= a < a1

    g = heightfield(M0, M0, NM, NM, MSTEP, keep=keep)
    name = f"Mountains_{k}"
    ob, info = g.to_object(name, M_PAL, C_SCN)
    info.update({"name": name, "g": "Mountains", "collide": True, "fid": "Hull", "kind": "mountain"})
    MAN["chunks"].append(info)
print("[meadow] mountains done")

# ------------------------------------------------------------------ paths (flagstone) + curbs
pg_verts, pg_idx, pg_faces = [], {}, []
PS = 1.5
px0, px1, pz0, pz1 = -162, 162, -146, 182


def pvid(i, j):
    k = (i, j)
    if k not in pg_idx:
        x, z = px0 + i * PS, pz0 + j * PS
        pd, s = path_dist(x, z)
        if pd > 0 and s is not None:
            _, cx, cz = mc.dist_seg(x, z, s[0], s[1], s[2], s[3])
            dx, dz = x - cx, z - cz
            L = math.hypot(dx, dz) or 1
            x, z = cx + dx / L * s[4] / 2, cz + dz / L * s[4] / 2
        pg_idx[k] = len(pg_verts)
        pg_verts.append((x, H(x, z) + 0.3, z))
    return pg_idx[k]


ni, nj = int((px1 - px0) / PS), int((pz1 - pz0) / PS)
for i in range(ni):
    for j in range(nj):
        xc, zc = px0 + (i + 0.5) * PS, pz0 + (j + 0.5) * PS
        if path_dist(xc, zc)[0] < 0.15:
            pg_faces.append((pvid(i, j), pvid(i, j + 1), pvid(i + 1, j + 1), pvid(i + 1, j)))
gp = Geo()
add_r(gp, pg_verts, pg_faces, ["Stone"] * len(pg_faces), I4, smooth=True, orient_up=True)
ob, info = gp.to_object("Paths", M_PATH, C_TER, uv_mode="world", uv_scale=1 / 12.0)
info.update({"name": "Paths", "g": "Paths", "collide": True, "fid": "PreciseConvexDecomposition", "kind": "path"})
MAN["chunks"].append(info)

curbs = [Geo() for _ in range(4)]
ncurb = 0
for s in SEGS:
    ax, az, bx, bz, w = s
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    ux, uz = dx / L, dz / L
    sx, sz = -uz, ux
    t = 1.4
    while t < L - 1.4:
        cl = rr(2.4, 3.0)
        for side in (-1, 1):
            off = w / 2 + 0.55
            x, z = ax + ux * (t + cl / 2) + sx * side * off, az + uz * (t + cl / 2) + sz * side * off
            if path_dist(x, z)[0] < 0.3:
                continue
            if math.hypot(x - DOCK[0], z - DOCK[1]) < 21 or math.hypot(x, z) < 17.5:
                continue
            if stream_dist(x, z) < 5.5:
                continue
            q = (0 if x >= 0 else 1) + (0 if z >= 0 else 2)
            m = TR(x, H(x, z) + 0.28, z) @ RY(yaw_along(dx, dz) + rr(-0.05, 0.05)) @ mc.RX(rr(-0.04, 0.04))
            box(curbs[q], cl, rr(0.85, 1.0), rr(1.3, 1.5), m, "Curb", bevel=0.42, seg=1, smooth=True, local_t=True)
            ncurb += 1
        t += cl + 0.22
for q, g in enumerate(curbs):
    name = f"Curbs_{q}"
    ob, info = g.to_object(name, M_PAL, C_DET)
    info.update({"name": name, "g": "Paths", "collide": False, "kind": "curb"})
    MAN["chunks"].append(info)
print("[meadow] paths done, curbs", ncurb)

# ------------------------------------------------------------------ water
gw = Geo()


def disc(cx, cz, r, segs=36):
    verts = [(cx, WATER_Y, cz)] + [(cx + r * math.cos(2 * PI * k / segs), WATER_Y, cz + r * math.sin(2 * PI * k / segs)) for k in range(segs)]
    faces = [(0, 1 + k, 1 + (k + 1) % segs) for k in range(segs)]
    add_r(gw, verts, faces, ["Water"] * segs, I4, smooth=False, orient_up=True)


disc(POND[0], POND[1], POND[2] - 2.0)
disc(POOL[0], POOL[1], POOL[2] - 1.6, 24)
for i in range(len(STREAM) - 1):
    (ax, az), (bx, bz) = STREAM[i], STREAM[i + 1]
    L = math.hypot(bx - ax, bz - az)
    ux, uz = (bx - ax) / L, (bz - az) / L
    sx, sz = -uz * 4.4, ux * 4.4
    ax, az, bx, bz = ax - ux * 2, az - uz * 2, bx + ux * 2, bz + uz * 2
    verts = [(ax + sx, WATER_Y + 0.01, az + sz), (ax - sx, WATER_Y + 0.01, az - sz), (bx - sx, WATER_Y + 0.01, bz - sz), (bx + sx, WATER_Y + 0.01, bz + sz)]
    add_r(gw, verts, [(0, 1, 2, 3)], ["Water"], I4, smooth=False, orient_up=True)
gw.VT = [0.62] * len(gw.V)
ob, info = gw.to_object("Water", M_PAL, C_TER)
info.update({"name": "Water", "g": "Water", "collide": False, "kind": "water"})
MAN["chunks"].append(info)

# ------------------------------------------------------------------ hill steps (decor planks on the two tall hills)
gs = Geo()
for (hname, ang) in (("SecretHill", PI * 0.25), ("NorthEastHill", PI * 0.75)):
    hx, hz, layers = [(h[1], h[2], h[3]) for h in HILLS if h[0] == hname][0]
    r0, r1 = layers[0][0] + 2, layers[-1][1] - 2
    dxu, dzu = math.cos(ang), math.sin(ang)
    r = r0
    while r > r1:
        x, z = hx + dxu * r, hz + dzu * r
        y = H(x, z)
        box(gs, 6.0, 0.45, 1.3, TR(x, y + 0.12, z) @ RY(yaw_along(-dzu, dxu)), "WoodLight", bevel=0.08, local_t=True)
        r -= 1.7
    for side in (-1, 1):
        for rp in (r0, (r0 + r1) / 2, r1):
            x, z = hx + dxu * rp - dzu * side * 3.6, hz + dzu * rp + dxu * side * 3.6
            box(gs, 0.4, 1.6, 0.4, TR(x, H(x, z) + 0.6, z), "WoodDark")
ob, info = gs.to_object("HillSteps", M_PAL, C_TER)
info.update({"name": "HillSteps", "g": "Paths", "collide": False, "kind": "decor"})
MAN["chunks"].append(info)

# ------------------------------------------------------------------ landmarks (instances)
WM_Y = H(0, 0)
hub_y = MAN["protos"]["Windmill"]["hubY"]
place("Windmill", 0, 0, 0, 1, y=WM_Y, name="Windmill")
place("WindmillBlades", 0, 11.6, 0, 1, y=WM_Y + hub_y, name="WindmillBlades")
for sgn in (-1, 1):
    place("Bench", sgn * 12.5, 4, yaw_face(sgn, 0), 1, y=WM_Y)
for k in range(12):
    th0, th1 = k * PI / 6, (k + 1) * PI / 6
    mid = (th0 + th1) / 2
    if abs(math.sin(mid) - 1) < 0.2:
        continue
    if k % 3 == 1:
        continue
    r = 34
    fence_line("PicketFence8", (math.cos(th0) * r, math.sin(th0) * r), (math.cos(th1) * r, math.sin(th1) * r), y=WM_Y)
for (x, z) in ((-6, -29.5), (6.5, -29.5), (-1.5, -31.5), (4, -23)):
    place("Bush", x, z, rr(0, 2 * PI), 1.25, y=H(x, z), group="Decor")
place("RockBig", -9, -27, 0.4, 0.55, group="Decor")
CIRCLES.append((0, 0, 40, False))

# farm
for px in (-209, -188, -167):
    place("SoilPlot", px, 0, rr(-0.03, 0.03), 1)
x0, x1, z0, z1 = -222, -152, -22, 22
fence_line("RailFence8", (x0, z0), (x1, z0), broken_chance=0.3)
fence_line("RailFence8", (x1, z1), (x0, z1), broken_chance=0.3)
fence_line("RailFence8", (x0, z1), (x0, z0), broken_chance=0.3)
fence_line("RailFence8", (x1, z0), (x1, -5.5), broken_chance=0.3)
fence_line("RailFence8", (x1, 5.5), (x1, z1), broken_chance=0.3)
place("Scarecrow", -188, 7, 0.3, 1)
place("Wheelbarrow", -158, -15, 0.4, 1)
place("Barrel", -216, 17, 0, 1)
place("RoundBale", -214, -18, 0.3, 1)
place("RoundBale", -158, 17, 1.2, 1)
place("Crate", -160, 12, 0.5, 1)

# bridge, pier, boat
place("Bridge", 125, 0, 0, 1, y=0.0)
place("Lamp", 125 + 8.0, 13.8, 0, 1, group="Lamps")
p0 = (148.0, -40.0)
d = (POND[0] - p0[0], POND[1] - p0[1])
dl = math.hypot(*d)
d = (d[0] / dl, d[1] / dl)
side = (-d[1], d[0])
py = H(*p0)
place("Pier", p0[0], p0[1], yaw_face(*d), 1, y=py)
place("Lamp", p0[0] + d[0] * 19 + side[0] * 2.2, p0[1] + d[1] * 19 + side[1] * 2.2, 0, 1, y=py + 1.66, group="Lamps")
bx, bz = p0[0] + d[0] * 12 + side[0] * 6, p0[1] + d[1] * 12 + side[1] * 6
place("RowBoat", bx, bz, yaw_face(*d), 1, y=WATER_Y - 0.75)

# hay field
place("HayStack", 140, 138, 0.5, 1)
place("RoundBale", 152, 128, 0.2, 1)
place("RoundBale", 128, 150, 1.4, 1)
place("RoundBale", 158, 146, 2.2, 1)
place("HayStack", 172, 182, 1.9, 1)
place("RoundBale", 162, 170, 0.9, 1)
place("HayCart", 118, 132, 0.8, 1)

# dock
place("LandingPad", DOCK[0], DOCK[1], 0, 1, y=0.0, group="AirshipDock", name="AirshipLandingPad")
MAN["points"]["TeleportTarget"] = {"x": 0, "y": PAD_TOP + 0.5, "z": DOCK[1] + 4, "fx": 0, "fz": -1}
place("SignBoard", -13, DOCK[1] - 8, PI, 1, y=PAD_TOP, group="AirshipDock", name="ReturnSign")
for (lx, lz) in ((-14.5, 13), (14.5, 13), (-8, -16.4), (8, -16.4)):
    place("Lamp", DOCK[0] + lx, DOCK[1] + lz, yaw_face(-lx, -lz), 1, y=PAD_TOP, group="AirshipDock")
fence_line("PicketFence8", (-26, 220), (24, 220), group="AirshipDock")
place("ForageStall", -34, 186, PI, 1, group="AirshipDock", name="ForageStall")
place("MooringDeck", 48, 198, 0, 1, y=0.0, group="AirshipDock", name="MooringDeck")
place("Airship", 49, 198, 0, 1, y=6.2 + 4.6, group="AirshipDock", name="Airship")

# lamps along paths
for i, p in enumerate(RING):
    if i > 2 and i % 2 == 1:
        L = math.hypot(*p)
        ox, oz = p[0] / L, p[1] / L
        x, z = p[0] + ox * 8.5, p[1] + oz * 8.5
        place("Lamp", x, z, yaw_face(-ox, -oz), 1, group="Lamps")
for zz in (150, 100, 70):
    place("Lamp", 8.5, zz, yaw_face(-1, 0), 1, group="Lamps")
    place("Lamp", -8.5, zz, yaw_face(1, 0), 1, group="Lamps")
place("Lamp", -151, 8.5, yaw_face(0, -1), 1, group="Lamps")

# lookout on the secret hill
place("Bench", -174, -170, PI * 0.75, 1, group="Landmarks", name="LookoutBench")
place("Lamp", -170, -184, yaw_face(-1, 0), 1, group="Lamps")

# big rocks
for (x, z) in ((-100, -40), (60, 80), (-150, 110), (200, -150), (-30, -190), (210, 20)):
    if not blocked(x, z, 3):
        place("RockBig", x, z, rr(0, 2 * PI), rr(0.9, 1.3))

# ------------------------------------------------------------------ forage nodes
for ntype in ("BerryBush", "CarrotPatch", "HoneyHive", "GoldenBerryBush"):
    nm, cd, spots = NODE_DEFS[ntype]
    for i, (x, z) in enumerate(spots):
        attrs = {"NodeType": ntype, "Cooldown": cd, "ZoneId": "Meadow", "NodeId": "Meadow_%s_%02d" % (ntype, i + 1)}
        if ntype == "GoldenBerryBush":
            attrs["Secret"] = True
        place("Node_" + ntype, x, z, rr(0, 2 * PI), 1, group="ForageNodes", name=nm, attrs=attrs)

# ------------------------------------------------------------------ trees: inner instances
inner = 0
tries = 0
while inner < 42 and tries < 900:
    tries += 1
    x, z = rr(-228, 228), rr(-228, 228)
    if max(abs(x), abs(z)) > 150 and not blocked(x, z, 7, True):
        kind = rng.choice(["PineTall", "PineTall", "PineRound", "RoundTree"])
        place(kind, x, z, rr(0, 2 * PI), rr(0.75, 1.05), y=H(x, z) - 0.3, group="Forest")
        CIRCLES.append((x, z, 6, False))
        inner += 1
for (x, z) in ((-228, -238), (-240, -190), (-205, -232)):
    place("PineTall", x, z, rr(0, 2 * PI), rr(1.0, 1.2), y=H(x, z) - 0.3, group="Forest")
for (x, z) in ((28, -26), (-26, -24)):
    place("PineRound", x, z, rr(0, 2 * PI), 0.8, y=H(x, z) - 0.3, group="Forest")

# ------------------------------------------------------------------ forest rings + mountain-foot forest (chunks)
LOD = [mp.pine(24, 3, 0.66, lod=1), mp.pine(30, 4, 0.6, lod=1), mp.pine(26, 4, 0.62, lod=1, dark=True), mp.pine(22, 3, 0.72, lod=1, dark=True)]


def square_ring(metric, spacing, jit):
    pts = []
    n = max(1, int(metric * 2 / spacing))
    for side_ in range(4):
        for i in range(n):
            t = -metric + (i + 0.5) * (metric * 2 / n) + rr(-jit, jit)
            m = metric + rr(-jit, jit)
            if side_ == 0:
                pts.append((t, -m))
            elif side_ == 1:
                pts.append((m, t))
            elif side_ == 2:
                pts.append((-t, m))
            else:
                pts.append((-m, -t))
    return pts


trees = []
for (metric, spacing, jit, h0, h1) in ((232, 14, 6, 0.85, 1.15), (252, 16, 6, 0.95, 1.3)):
    for (x, z) in square_ring(metric, spacing, jit):
        if not blocked(x, z, 3, True):
            trees.append((x, z, rr(h0, h1)))
tries = 0
foot = 0
while foot < 170 and tries < 6000:
    tries += 1
    x, z = rr(-420, 420), rr(-420, 420)
    m = rmetric(x, z)
    if 276 < m < 350 and max(abs(x), abs(z)) > 268:
        trees.append((x, z, rr(1.1, 1.5) * (1 + (m - 290) / 300)))
        foot += 1
print("[meadow] forest trees", len(trees))
NSEC = 16
fsec = [Geo() for _ in range(NSEC)]
for (x, z, s) in trees:
    a = math.atan2(z, x)
    k = int((a + PI) / (2 * PI) * NSEC) % NSEC
    fsec[k].add_geo(rng.choice(LOD), TR(x, H(x, z) - 0.4, z) @ RY(rr(0, 2 * PI)) @ SC(s, s * rr(0.92, 1.1), s))
for k, g in enumerate(fsec):
    if not g.V:
        continue
    name = f"Forest_{k}"
    ob, info = g.to_object(name, M_PAL, C_SCN)
    info.update({"name": name, "g": "Forest", "collide": False, "kind": "forest"})
    MAN["chunks"].append(info)

# ------------------------------------------------------------------ decor (merged per quadrant)
dq = [Geo() for _ in range(4)]
counts = {"tuft": 0, "flower": 0, "bush": 0, "rock": 0}
FLOWERS = ["White", "FlowerYellow", "FlowerPink", "FlowerLilac", "FlowerOrange"]
BUSH_LOD = [mp.bush_geo(1.0, segs=8, rings=5), mp.bush_geo(1.0, "Leaf", segs=8, rings=5)]
ROCK_LOD = [mp.rock_geo(1.0, 2), mp.rock_geo(1.0, 1)]


def qidx(x, z):
    return (0 if x >= 0 else 1) + (0 if z >= 0 else 2)


def scatter(kind, target, pad, fn):
    tries = 0
    while counts[kind] < target and tries < target * 10:
        tries += 1
        x, z = rr(-242, 242), rr(-242, 242)
        if not blocked(x, z, pad):
            fn(dq[qidx(x, z)], x, z, H(x, z))
            counts[kind] += 1


scatter("tuft", 420, 0.5, lambda g, x, z, y: mp.grass_tuft(g, TR(x, y - 0.1, z) @ RY(rr(0, PI)), rng.choice(["Leaf", "Leaf2", "Reed"])))


def _flower(g, x, z, y):
    col = rng.choice(FLOWERS)
    mp.flower(g, TR(x, y - 0.05, z), col)
    for _ in range(rng.randint(0, 2)):
        mp.flower(g, TR(x + rr(-1.4, 1.4), y - 0.05, z + rr(-1.4, 1.4)), col)


scatter("flower", 230, 0.5, _flower)
scatter("bush", 46, 2, lambda g, x, z, y: g.add_geo(rng.choice(BUSH_LOD), TR(x, y - 0.2, z) @ RY(rr(0, 2 * PI)) @ SC(*(lambda s: (s, s, s))(rr(0.7, 1.2)))))
scatter("rock", 50, 2, lambda g, x, z, y: g.add_geo(rng.choice(ROCK_LOD), TR(x, y - 0.25, z) @ RY(rr(0, 2 * PI)) @ SC(*(lambda s: (s, s, s))(rr(0.8, 1.9)))))
# pond: lily pads + reeds; stream-side pebbles
for i in range(7):
    a, r = rr(0, 2 * PI), rr(6, 24)
    x, z = POND[0] + math.cos(a) * r, POND[1] + math.sin(a) * r
    mp.lily_pads(dq[qidx(x, z)], TR(x, WATER_Y + 0.03, z))
REEDS = mp.reeds()
for i in range(16):
    a = rr(0, 2 * PI)
    x, z = POND[0] + math.cos(a) * rr(30, 33.5), POND[1] + math.sin(a) * rr(30, 33.5)
    if math.hypot(x - 152, z + 36) > 8:
        dq[qidx(x, z)].add_geo(REEDS, TR(x, H(x, z) - 0.2, z) @ RY(rr(0, PI)))
for i in range(len(STREAM) - 1):
    (ax, az), (bx, bz) = STREAM[i], STREAM[i + 1]
    L = math.hypot(bx - ax, bz - az)
    t = 2
    while t < L - 3:
        ux, uz = (bx - ax) / L, (bz - az) / L
        sgn = rng.choice((-1, 1))
        x, z = ax + ux * t - uz * sgn * rr(5.2, 6.4), az + uz * t + ux * sgn * rr(5.2, 6.4)
        if math.hypot(x - 125, z) > 10:
            dq[qidx(x, z)].add_geo(rng.choice(ROCK_LOD), TR(x, H(x, z) - 0.2, z) @ RY(rr(0, PI)) @ SC(0.8, 0.8, 0.8))
        t += rr(4, 7)
for q, g in enumerate(dq):
    name = f"Decor_{q}"
    ob, info = g.to_object(name, M_PAL, C_DET)
    info.update({"name": name, "g": "Decor", "collide": False, "kind": "decor"})
    MAN["chunks"].append(info)
print("[meadow] decor", counts)

# clouds
gc = Geo()
CL = [mp.cloud() for _ in range(4)]
for i in range(14):
    a = i * 2 * PI / 14 + rr(-0.2, 0.2)
    r = rr(300, 470)
    gc.add_geo(CL[i % 4], TR(math.cos(a) * r, rr(250, 300), math.sin(a) * r) @ RY(rr(0, PI)) @ SC(1.6, 1.4, 1.6))
ob, info = gc.to_object("Clouds", M_PAL, C_DET)
info.update({"name": "Clouds", "g": "Sky", "collide": False, "kind": "sky"})
MAN["chunks"].append(info)

# ------------------------------------------------------------------ export
def export(coll_list, fname):
    bpy.ops.object.select_all(action="DESELECT")
    for c in coll_list:
        for o in c.objects:
            o.select_set(True)
    path = os.path.join(EXP, fname)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=False)
    return path, os.path.getsize(path)


bpy.context.view_layer.update()
outs = {}
outs["Kit"] = export([C_KIT], "ForageMeadow_Kit.glb")
outs["Terrain"] = export([C_TER], "ForageMeadow_Terrain.glb")
outs["Scenery"] = export([C_SCN], "ForageMeadow_Scenery.glb")
outs["Detail"] = export([C_DET], "ForageMeadow_Detail.glb")
MAN["files"] = {k: {"path": v[0], "bytes": v[1]} for k, v in outs.items()}
MAN["stats"] = {
    "protos": len(MAN["protos"]), "chunks": len(MAN["chunks"]), "placements": len(MAN["placements"]),
    "chunk_tris": sum(c["tris"] for c in MAN["chunks"]), "max_chunk_tris": max(c["tris"] for c in MAN["chunks"]),
    "max_proto_tris": max(p["tris"] for p in MAN["protos"].values()), "forest_trees": len(trees), "curbs": ncurb, "decor": counts,
}
with open(os.path.join(EXP, "meadow_manifest.json"), "w", encoding="utf-8") as f:
    json.dump(MAN, f, ensure_ascii=False, indent=1)
print("[meadow] stats", json.dumps(MAN["stats"]))
print("[meadow] files", json.dumps(MAN["files"]))

# ------------------------------------------------------------------ preview scene: instances at their placements
for rec in MAN["placements"]:
    proto = PROTO_OB[rec["p"]]
    info = MAN["protos"][rec["p"]]
    o = bpy.data.objects.new("I_" + rec["p"], proto.data)
    Mr = TR(rec["x"], rec["y"], rec["z"]) @ RY(rec["yaw"]) @ SC(*rec["s"]) @ TR(*info["center"])
    o.matrix_world = CONV @ Mr @ CONV_INV
    C_INST.objects.link(o)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "Meadow.blend"))
print("[meadow] saved blend")
