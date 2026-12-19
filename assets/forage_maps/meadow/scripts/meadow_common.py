"""Forage map 1 "Meadow" - shared helpers (palette, geometry builder, primitives, noise, layout).

Authoring space "R" = Roblox map-local studs: X right, Y up, Z south (towards the dock).
1 Blender unit = 1 stud. Geometry is converted to Blender space with CONV so that after the
Roblox glTF importer (which turns the scene 180 deg around up) the mesh shows exactly the R layout.
"""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

SEED = 20261219
rng = random.Random(SEED)


def rr(a, b):
    return a + (b - a) * rng.random()


def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ palette
# name: (hi sRGB, lo sRGB or None -> hi*0.72). A cell is a vertical ramp lo (t=0) -> hi (t=1).
PAL_DEF = [
    ("Grass", (166, 224, 110), (112, 186, 76)),
    ("MtnGrass", (128, 192, 96), (74, 142, 70)),
    ("MtnRock", (186, 182, 172), (112, 110, 106)),
    ("Sand", (240, 220, 172), (214, 190, 140)),
    ("PondBed", (92, 164, 166), (46, 104, 122)),
    ("Water", (130, 210, 242), (70, 164, 220)),
    ("Dirt", (146, 102, 64), (104, 70, 42)),
    ("DirtDark", (112, 76, 46), (78, 52, 32)),
    ("Wood", (164, 110, 64), None),
    ("WoodDark", (112, 72, 42), None),
    ("WoodLight", (214, 170, 112), (176, 132, 82)),
    ("Bark", (122, 84, 52), None),
    ("StumpTop", (226, 184, 124), (196, 150, 96)),
    ("Cream", (252, 246, 232), (226, 214, 190)),
    ("White", (250, 250, 246), (214, 216, 214)),
    ("Red", (222, 78, 66), (170, 50, 44)),
    ("Pink", (246, 150, 160), (214, 110, 124)),
    ("Gold", (255, 210, 70), (214, 150, 30)),
    ("Iron", (92, 88, 86), None),
    ("Stone", (214, 208, 196), (168, 160, 148)),
    ("StoneGrey", (176, 174, 168), (118, 116, 112)),
    ("PineTier", (150, 216, 108), (34, 122, 104)),
    ("PineDark", (70, 160, 96), (24, 96, 84)),
    ("Leaf", (122, 198, 80), (66, 140, 54)),
    ("Bush", (112, 190, 82), (52, 124, 56)),
    ("GoldLeaf", (176, 214, 92), (110, 160, 60)),
    ("Berry", (240, 60, 80), (170, 20, 44)),
    ("Carrot", (255, 150, 52), (214, 100, 26)),
    ("Honey", (250, 196, 60), (214, 146, 30)),
    ("HoneyDark", (222, 156, 40), (170, 108, 22)),
    ("HiveDark", (78, 50, 24), None),
    ("BeeBlack", (44, 34, 24), None),
    ("Hay", (240, 208, 112), (204, 164, 74)),
    ("FlowerYellow", (255, 222, 84), None),
    ("FlowerPink", (250, 150, 186), None),
    ("FlowerLilac", (190, 166, 246), None),
    ("FlowerOrange", (255, 160, 96), None),
    ("Glass", (176, 222, 244), (120, 180, 214)),
    ("LampGlow", (255, 236, 170), (255, 206, 110)),
    ("Blue", (100, 142, 214), None),
    ("Skin", (230, 204, 158), None),
    ("Curb", (246, 234, 206), (206, 188, 150)),
    ("Cloud", (255, 255, 255), (222, 232, 244)),
    ("Rope", (206, 170, 120), None),
    ("Metal", (150, 154, 160), (96, 100, 106)),
    ("LilyPad", (100, 184, 86), (64, 140, 64)),
    ("Reed", (128, 176, 80), (80, 128, 56)),
    ("Cattail", (140, 92, 56), None),
    ("Fungus", (238, 210, 160), None),
    ("Roof", (214, 70, 60), (150, 40, 36)),
    ("Leaf2", (150, 210, 90), (84, 150, 60)),
    ("HayDark", (210, 170, 84), (170, 128, 56)),
    ("MtnBlend", (132, 122, 108), (118, 188, 82)),
]
PAL_IDX = {n: i for i, (n, _, _) in enumerate(PAL_DEF)}
CELLS = 8
TEX = 1024
CELL = TEX // CELLS


def build_palette_image(path):
    arr = np.ones((TEX, TEX, 4), dtype=np.float32)
    for i, (name, hi, lo) in enumerate(PAL_DEF):
        if lo is None:
            lo = tuple(c * 0.72 for c in hi)
        cx, cy = i % CELLS, i // CELLS
        ys = np.arange(CELL, dtype=np.float32)
        t = np.clip((ys - 12) / (CELL - 24), 0, 1)
        for ch in range(3):
            col = (lo[ch] + (hi[ch] - lo[ch]) * t) / 255.0
            arr[cy * CELL:(cy + 1) * CELL, cx * CELL:(cx + 1) * CELL, ch] = col[:, None]
    img = bpy.data.images.new("T_MeadowPalette", TEX, TEX, alpha=False)
    img.pixels.foreach_set(arr.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img


def cell_uv(ci, t):
    cx, cy = ci % CELLS, ci // CELLS
    return ((cx * CELL + CELL * 0.5) / TEX, (cy * CELL + 12 + clamp(t) * (CELL - 24)) / TEX)


def build_flagstone_image(path, n=512, cells=34):
    """Tileable flagstone (sand stones + grout), like the main map plaza paths."""
    r = random.Random(77)
    pts = np.array([[r.random(), r.random()] for _ in range(cells)], dtype=np.float32)
    cols = []
    for _ in range(cells):
        k = r.uniform(-1, 1)
        cols.append((232 + 10 * k, 208 + 10 * k, 160 + 12 * k))
    cols = np.array(cols, dtype=np.float32) / 255.0
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
    d1 = np.full((n, n), 9.0, dtype=np.float32)
    d2 = np.full((n, n), 9.0, dtype=np.float32)
    idx = np.zeros((n, n), dtype=np.int32)
    for i, (px, py) in enumerate(pts):
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                d = np.sqrt((xx - px - ox) ** 2 + (yy - py - oy) ** 2)
                closer = d < d1
                d2 = np.where(closer, d1, np.minimum(d2, d))
                idx = np.where(closer, i, idx)
                d1 = np.where(closer, d, d1)
    edge = d2 - d1
    grout = np.clip((edge - 0.006) / 0.012, 0, 1)
    shade = 0.93 + 0.07 * np.clip(1 - d1 * 6, 0, 1)
    arr = np.ones((n, n, 4), dtype=np.float32)
    g = np.array([178, 152, 112], dtype=np.float32) / 255.0
    for ch in range(3):
        stone = cols[idx, ch] * shade
        arr[:, :, ch] = g[ch] + (stone - g[ch]) * grout
    img = bpy.data.images.new("T_MeadowFlagstone", n, n, alpha=False)
    img.pixels.foreach_set(arr.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img


def make_material(name, img, rough=0.85):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    return mat


# ------------------------------------------------------------------ transforms (R space)
CONV = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
CONV_INV = CONV.inverted()
L2R = Matrix.Rotation(math.radians(-90), 4, "X")  # bmesh local Z-up -> R Y-up
I4 = Matrix.Identity(4)


def TR(x, y, z):
    return Matrix.Translation((x, y, z))


def RY(a):
    return Matrix.Rotation(a, 4, "Y")


def RX(a):
    return Matrix.Rotation(a, 4, "X")


def RZ(a):
    return Matrix.Rotation(a, 4, "Z")


def SC(x, y, z):
    m = Matrix.Identity(4)
    m[0][0], m[1][1], m[2][2] = x, y, z
    return m


def lookat_y(a, b):
    """Matrix whose local +Y points from a to b (R space), origin at a."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    up = d
    if abs(up.y) < 0.95:
        x = up.cross(Vector((0, 1, 0))).normalized()  # horizontal, perpendicular to the run
    else:
        x = Vector((1, 0, 0))
    z = x.cross(up).normalized()
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2] = x[i], up[i], z[i]
    m.translation = a
    return m


# ------------------------------------------------------------------ geometry builder
class Geo:
    """Geometry accumulated in Blender space with per-face palette colour and smooth flag."""

    def __init__(self):
        self.V, self.F, self.FC, self.FS, self.VT = [], [], [], [], []

    def ntris(self):
        return sum(len(f) - 2 for f in self.F)

    def add_bm(self, bm, M, col, smooth=False, local_t=False, cap_flat=True):
        Mb = CONV @ M @ L2R
        base = len(self.V)
        bm.verts.index_update()
        zs = [v.co.z for v in bm.verts]
        z0, z1 = min(zs), max(zs)
        bm.normal_update()
        for v in bm.verts:
            self.V.append(Mb @ v.co)
            self.VT.append(((v.co.z - z0) / max(z1 - z0, 1e-6)) if local_t else None)
        ci = PAL_IDX[col]
        for f in bm.faces:
            self.F.append(tuple(base + v.index for v in f.verts))
            self.FC.append(ci)
            s = smooth
            if smooth and cap_flat and abs(f.normal.z) > 0.985 and len(f.verts) > 4:
                s = False
            self.FS.append(s)
        bm.free()

    def add_raw_b(self, verts_b, faces, fcols, fsmooth, vts=None):
        base = len(self.V)
        self.V.extend(Vector(v) for v in verts_b)
        self.VT.extend(vts if vts is not None else [None] * len(verts_b))
        for i, f in enumerate(faces):
            self.F.append(tuple(base + k for k in f))
            self.FC.append(fcols[i] if isinstance(fcols, list) else PAL_IDX[fcols])
            self.FS.append(fsmooth[i] if isinstance(fsmooth, list) else fsmooth)

    def add_geo(self, g, M):
        """Append another Geo (Blender space) transformed by an R-space matrix M."""
        Mb = CONV @ M @ CONV_INV
        base = len(self.V)
        z0 = min(v.z for v in g.V)
        z1 = max(v.z for v in g.V)
        self.V.extend(Mb @ v for v in g.V)
        # keep the source object's height ramp (as if it were placed alone)
        self.VT.extend((t if t is not None else (v.z - z0) / max(z1 - z0, 1e-6)) for v, t in zip(g.V, g.VT))
        self.F.extend(tuple(base + k for k in f) for f in g.F)
        self.FC.extend(g.FC)
        self.FS.extend(g.FS)

    def to_object(self, name, mat, collection, uv_mode="palette", uv_scale=0.1):
        zs = [v.z for v in self.V]
        z0, z1 = min(zs), max(zs)
        lo = Vector((min(v.x for v in self.V), min(v.y for v in self.V), z0))
        hi = Vector((max(v.x for v in self.V), max(v.y for v in self.V), z1))
        c = (lo + hi) / 2
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v - c) for v in self.V], [], self.F)
        uv = me.uv_layers.new(name="UVMap")
        uvd = uv.data
        for p in me.polygons:
            ci = self.FC[p.index]
            for li in p.loop_indices:
                vi = me.loops[li].vertex_index
                if uv_mode == "world":
                    v = self.V[vi]
                    uvd[li].uv = (-v.x * uv_scale, v.y * uv_scale)
                else:
                    t = self.VT[vi]
                    if t is None:
                        t = (self.V[vi].z - z0) / max(z1 - z0, 1e-6)
                    uvd[li].uv = cell_uv(ci, t)
        me.polygons.foreach_set("use_smooth", self.FS)
        me.validate(clean_customdata=False)
        me.update()
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        ob.location = c
        collection.objects.link(ob)
        size_b = hi - lo
        center_r = CONV_INV @ c
        return ob, {
            "center": [round(center_r.x, 4), round(center_r.y, 4), round(center_r.z, 4)],
            "size": [round(size_b.x, 4), round(size_b.z, 4), round(size_b.y, 4)],
            "tris": self.ntris(),
        }


# ------------------------------------------------------------------ primitives (R space, M = placement)
def box(g, sx, sy, sz, M, col, bevel=0.0, seg=1, smooth=False, local_t=False):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sz
        v.co.z *= sy
    if bevel > 0:
        off = min(bevel, min(sx, sy, sz) * 0.45)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=off, offset_type="OFFSET", segments=seg,
                        profile=0.5, affect="EDGES", clamp_overlap=True)
    g.add_bm(bm, M, col, smooth, local_t, cap_flat=False)


def cyl(g, r1, r2, h, M, col, segs=12, smooth=True, cap=True, local_t=False):
    """Cylinder/cone along +Y from y=0 to y=h (R space before M)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r1, radius2=max(r2, 0.0), depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    if r2 <= 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    g.add_bm(bm, M, col, smooth, local_t)


def sphere(g, rx, ry, rz, M, col, segs=12, rings=7, smooth=True, local_t=False, wobble=0.0, lobes=0, lobe_amt=0.0, flat_bottom=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        k = 1.0
        if lobes:
            a = math.atan2(y, x)
            k += lobe_amt * math.cos(lobes * a) * (1 - z * z)
        if wobble:
            k += wobble * (rng.random() - 0.5)
        v.co.x = x * rx * k
        v.co.y = y * rz * k
        zz = z * ry
        if flat_bottom is not None and zz < -ry * flat_bottom:
            zz = -ry * flat_bottom
        v.co.z = zz
    g.add_bm(bm, M, col, smooth, local_t, cap_flat=False)


def ico(g, r, M, col, subdiv=1, jit=0.18, sy=1.0, smooth=False, local_t=True):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        k = 1 + jit * (rng.random() - 0.5) * 2
        v.co.x *= r * k
        v.co.y *= r * k
        v.co.z *= r * k * sy
    g.add_bm(bm, M, col, smooth, local_t, cap_flat=False)


def lathe(g, prof, M, cols, segs=16, smooth=True, cap0=True, cap1=True):
    """Surface of revolution around local +Y (R). prof = [(y, r), ...]; cols = colour per band or single name."""
    verts, faces, fc = [], [], []
    rings = []
    for (y, r) in prof:
        ring = []
        for j in range(segs):
            a = 2 * math.pi * j / segs
            ring.append(len(verts))
            verts.append((r * math.cos(a), y, -r * math.sin(a)))
        rings.append(ring)
    for i in range(len(prof) - 1):
        col = cols if isinstance(cols, str) else cols[i % len(cols)]
        for j in range(segs):
            a, b = rings[i][j], rings[i][(j + 1) % segs]
            c, d = rings[i + 1][(j + 1) % segs], rings[i + 1][j]
            faces.append((a, b, c, d))
            fc.append(col)
    capcols = cols if isinstance(cols, str) else cols[0]
    if cap0 and prof[0][1] > 0:
        ci = len(verts)
        verts.append((0, prof[0][0], 0))
        for j in range(segs):
            faces.append((rings[0][(j + 1) % segs], rings[0][j], ci))
            fc.append(capcols)
    if cap1 and prof[-1][1] > 0:
        ci = len(verts)
        verts.append((0, prof[-1][0], 0))
        lastc = cols if isinstance(cols, str) else cols[(len(prof) - 2) % len(cols)]
        for j in range(segs):
            faces.append((rings[-1][j], rings[-1][(j + 1) % segs], ci))
            fc.append(lastc)
    add_r(g, verts, faces, fc, M, smooth)


def add_r(g, verts_r, faces, fcols, M, smooth=True, orient=None, orient_up=False):
    """Raw R-space polygons. orient=(x,y,z): flip faces whose normal points at that point;
    orient_up: flip faces whose normal points down."""
    if orient is not None or orient_up:
        vs = [Vector(v) for v in verts_r]
        ref = Vector(orient) if orient is not None else None
        fixed = []
        for f in faces:
            c = sum((vs[k] for k in f), Vector()) / len(f)
            n = (vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[1]])
            if orient_up:
                bad = n.y < 0
            else:
                bad = n.dot(c - ref) < 0
            fixed.append(tuple(reversed(f)) if bad else f)
        faces = fixed
    Mb = CONV @ M
    vb = [Mb @ Vector(v) for v in verts_r]
    g.add_raw_b(vb, faces, [PAL_IDX[c] for c in fcols], smooth)


# ------------------------------------------------------------------ noise
def _h(i, j, s):
    n = (i * 374761393 + j * 668265263 + s * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def vnoise(x, z, s=0):
    i, j = math.floor(x), math.floor(z)
    fx, fz = x - i, z - j
    ux, uz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    a = _h(i, j, s)
    b = _h(i + 1, j, s)
    c = _h(i, j + 1, s)
    d = _h(i + 1, j + 1, s)
    return (a + (b - a) * ux + (c - a) * uz + (a - b - c + d) * ux * uz) * 2 - 1


def fbm(x, z, octaves=3, s=0):
    t, amp, f, norm = 0.0, 1.0, 1.0, 0.0
    for o in range(octaves):
        t += amp * vnoise(x * f, z * f, s + o * 31)
        norm += amp
        amp *= 0.5
        f *= 2.0
    return t / norm


# ------------------------------------------------------------------ layout (R space, map local)
HALF = 275
WALL = 252
DOCK = (0.0, 195.0)
PAD_TOP = 1.6

HILLS = [
    # name, x, z, layers (bottomR, topR, height)
    ("SecretHill", -180, -178, [(64, 46, 12), (44, 30, 12), (28, 14, 12)]),
    ("NorthEastHill", 175, -175, [(56, 38, 9), (36, 20, 9)]),
    ("NorthHill", 20, -212, [(40, 24, 6)]),
    ("SouthWestHill", -170, 165, [(50, 30, 8), (28, 16, 6)]),
    ("SouthEastHill", 172, 178, [(46, 28, 6)]),
    ("WindmillMound", 0, 0, [(50, 36, 5)]),
    ("Wave1", -60, -158, [(26, 10, 3)]),
    ("Wave2", 70, -150, [(24, 10, 3)]),
    ("Wave3", -212, -70, [(22, 9, 3)]),
    ("Wave4", -100, 212, [(24, 10, 3)]),
]

POND = (185.0, -30.0, 34.0)  # x, z, radius (shore edge)
POOL = (76.0, 22.0, 12.0)
STREAM = [(154, -18), (125, 0), (92, 15), (76, 22)]
FARM_RECT = (-222, -152, -22, 22)
DOCK_RECT = (-75, 90, 160, 262)

SEGS = []  # (ax, az, bx, bz, w)
RING = []


def build_paths_layout():
    SEGS.clear()
    RING.clear()
    pts = []
    for i in range(12):
        th = i * math.pi / 6
        r = 125 if i % 3 == 0 else 125 + rr(-9, 9)
        if i == 0:
            pts.append((125.0, -13.0))
            pts.append((125.0, 13.0))
        else:
            pts.append((math.cos(th) * r, math.sin(th) * r))
    RING.extend(pts)
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        if i != 0:  # bridge gap (125,-13)->(125,13)
            SEGS.append((a[0], a[1], b[0], b[1], 12.0))
    SEGS.append((0, 177, 0, 125, 11.0))
    SEGS.append((0, 125, 0, 22, 11.0))
    SEGS.append((-125, 0, -151, 0, 10.0))
    SEGS.append((pts[-1][0], pts[-1][1], 150, -40, 10.0))


def dist_seg(px, pz, ax, az, bx, bz):
    abx, abz = bx - ax, bz - az
    t = clamp(((px - ax) * abx + (pz - az) * abz) / max(abx * abx + abz * abz, 1e-9))
    cx, cz = ax + abx * t, az + abz * t
    return math.hypot(px - cx, pz - cz), cx, cz


def path_dist(px, pz):
    """Signed distance to the path network edge (<0 inside) and nearest seg."""
    best, bs = 1e9, None
    for s in SEGS:
        d, _, _ = dist_seg(px, pz, s[0], s[1], s[2], s[3])
        e = d - s[4] / 2
        if e < best:
            best, bs = e, s
    return best, bs


def stream_dist(px, pz):
    best = 1e9
    for i in range(len(STREAM) - 1):
        a, b = STREAM[i], STREAM[i + 1]
        d, _, _ = dist_seg(px, pz, a[0], a[1], b[0], b[1])
        best = min(best, d)
    return best


def rmetric(x, z, p=6):
    return (abs(x) ** p + abs(z) ** p) ** (1.0 / p)


def flat_mask(x, z):
    k = 1.0
    pd, _ = path_dist(x, z)
    k = min(k, smooth((pd - 3) / 10))
    k = min(k, smooth((math.hypot(x - POND[0], z - POND[1]) - 40) / 12))
    k = min(k, smooth((math.hypot(x - POOL[0], z - POOL[1]) - 16) / 8))
    k = min(k, smooth((stream_dist(x, z) - 8) / 8))
    fx0, fx1, fz0, fz1 = FARM_RECT
    dx = max(fx0 - x, 0, x - fx1)
    dz = max(fz0 - z, 0, z - fz1)
    k = min(k, smooth((math.hypot(dx, dz) - 2) / 10))
    dx0, dx1, dz0, dz1 = DOCK_RECT
    dx = max(dx0 - x, 0, x - dx1)
    dz = max(dz0 - z, 0, z - dz1)
    k = min(k, smooth((math.hypot(dx, dz) - 2) / 10))
    k = min(k, smooth((math.hypot(x, z) - 55) / 10))
    k = min(k, smooth((262 - rmetric(x, z)) / 14))
    return k


def hills_h(x, z):
    h = 0.0
    for hi, (name, hx, hz, layers) in enumerate(HILLS):
        d = math.hypot(x - hx, z - hz)
        if d > layers[0][0] + 8:
            continue
        a = math.atan2(z - hz, x - hx)
        d *= 1 + 0.045 * vnoise(a * 1.6 + 10, hi * 7.3, 5) + 0.02 * vnoise(a * 4 + 3, hi * 3.1, 6)
        for (rb, rt, hh) in layers:
            h += hh * smooth((rb - d) / (rb - rt))
    return h


def mtn_h(x, z):
    m = rmetric(x, z)
    if m <= 300:
        return 0.0
    k = smooth((m - 300) / 150)
    a = math.atan2(z, x)
    ridge = 125 + 55 * fbm(a * 2.2 + 5, 0.37, 3, 11)
    peaks = 85 * max(0.0, fbm(x / 95.0, z / 95.0, 3, 12))
    small = 7 * fbm(x / 24.0, z / 24.0, 2, 13)
    return k * (ridge + peaks + small)


def H(x, z):
    h = 1.1 * fbm(x / 55.0, z / 55.0, 3, 1) * flat_mask(x, z)
    h += hills_h(x, z)
    dp = math.hypot(x - POND[0], z - POND[1])
    h -= 3.0 * smooth((POND[2] - dp) / 7)
    dq = math.hypot(x - POOL[0], z - POOL[1])
    h -= 2.2 * smooth((POOL[2] - dq) / 4)
    ds = stream_dist(x, z)
    h -= 1.8 * smooth((5.6 - ds) / 2.4)
    h += mtn_h(x, z)
    return h


WATER_Y = -0.75
