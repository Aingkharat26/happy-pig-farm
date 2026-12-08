"""P027 VFX aura - exec'd from p027_build.py (uses its globals: L, M, C_VFX, scn, GOLD_EMIT ...).

Everything lives in collection P027_VFX_Aura (toggle that collection to hide the aura).
Loop: frames 1..120 (24 fps, 5 s) - all motion is whole turns / full sine periods, so it loops cleanly.
"""
import math
import random
import bmesh
import bpy
from mathutils import Vector, Matrix, Euler

random.seed(2701)
AURA_C = Vector((0.0, 0.0, 0.75))
LOOP = 120

M["ring_gold"] = mat_glow("M_P027_VFX_RingGold", GOLD_EMIT, 9.0, alpha_tex=True)
M["ring_blue"] = mat_glow("M_P027_VFX_RingBlue", PASTEL_BLUE, 8.0, alpha_tex=True)
M["ring_halo"] = mat_glow("M_P027_VFX_RingHalo", (1.0, 0.82, 0.55), 1.2)
M["ring_halo"].node_tree.nodes["Mix Shader"].inputs[0].default_value = 0.12
M["vfx_star"] = L.principled("M_P027_VFX_Star", GOLD_EMIT, metal=0.3, rough=0.3, emit=GOLD_EMIT, estr=10.0)
M["dust_gold"] = mat_glow("M_P027_VFX_DustGold", (1.0, 0.78, 0.38), 14.0)
M["dust_blue"] = mat_glow("M_P027_VFX_DustBlue", (0.55, 0.78, 1.0), 12.0)
M["circle"] = mat_glow("M_P027_VFX_MagicCircle", (1.0, 0.72, 0.30), 7.0)
M["circle_glow"] = mat_glow("M_P027_VFX_CircleGlow", (0.62, 0.50, 1.0), 1.0)


def planet_mat(name, col):
    m = L.principled(name, col, rough=0.05, trans=0.8, ior=1.5, coat=1.0, emit=col, estr=2.2, thin_film=300.0)
    return m


def spin(ob, axis, turns, frames=LOOP, start=1):
    """Linear whole-turn rotation about a local axis index (0,1,2), cyclic."""
    ob.rotation_mode = "XYZ"
    base = ob.rotation_euler[axis]
    ob.keyframe_insert("rotation_euler", index=axis, frame=start)
    ob.rotation_euler[axis] = base + 2 * math.pi * turns
    ob.keyframe_insert("rotation_euler", index=axis, frame=start + frames)
    ob.rotation_euler[axis] = base
    linear_cycles(ob)


def linear_cycles(ob):
    ad = ob.animation_data
    if not ad or not ad.action:
        return
    fcs = []
    try:
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    fcs.extend(cb.fcurves)
    except AttributeError:
        fcs = list(getattr(ad.action, "fcurves", []))
    for fc in fcs:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        if not any(m.type == "CYCLES" for m in fc.modifiers):
            fc.modifiers.new("CYCLES")


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    e = L.link(bpy.data.objects.new(name, None), C_VFX)
    e.empty_display_size = 0.2
    e.location, e.rotation_euler = loc, rot
    if parent:
        e.parent = parent
    return e


vroot = empty("P027_VFX_Root", AURA_C)

# --- orbital rings -----------------------------------------------------------
RINGS = [  # name, radius, tilt euler (deg), material, spin turns, planets
    ("A", 1.00, (28, 8, 0), "ring_gold", 1, [(0.0, "planet_lav", 0.060), (2.3, "star", 0.050)]),
    ("B", 1.10, (-24, 32, 40), "ring_blue", -1, [(1.0, "planet_blue", 0.070), (3.9, "planet_pink", 0.045)]),
    ("C", 0.88, (48, -18, 120), "ring_gold", 2, [(4.6, "planet_mint", 0.050)]),
]
M["planet_lav"] = planet_mat("M_P027_VFX_PlanetLavender", (0.70, 0.58, 1.0))
M["planet_blue"] = planet_mat("M_P027_VFX_PlanetBlue", (0.45, 0.72, 1.0))
M["planet_pink"] = planet_mat("M_P027_VFX_PlanetPink", (1.0, 0.55, 0.78))
M["planet_mint"] = planet_mat("M_P027_VFX_PlanetMint", (0.55, 1.0, 0.88))
for name, R, tilt, mk, turns, planets in RINGS:
    tilt_e = empty(f"P027_VFX_RingTilt_{name}", (0, 0, 0), tuple(math.radians(a) for a in tilt), vroot)
    carrier = empty(f"P027_VFX_RingSpin_{name}", parent=tilt_e)
    bm = L.tube_bm([Vector((R * math.cos(2 * math.pi * k / 160), R * math.sin(2 * math.pi * k / 160), 0))
                    for k in range(160)], 0.0055, 8, closed=True)
    ring = L.obj_from_bm(f"P027_VFX_Ring_{name}", bm, M[mk], C_VFX)
    ring.parent = carrier
    bm = L.tube_bm([Vector((R * math.cos(2 * math.pi * k / 120), R * math.sin(2 * math.pi * k / 120), 0))
                    for k in range(120)], 0.013, 8, closed=True)
    halo = L.obj_from_bm(f"P027_VFX_RingHalo_{name}", bm, M["ring_halo"], C_VFX)
    halo.parent = tilt_e
    for ang, kind, size in planets:
        pos = Vector((R * math.cos(ang), R * math.sin(ang), 0))
        if kind == "star":
            bm = L.bm_star(5, size * 1.3, size * 0.58, size * 0.5, size * 0.5)
            pl = L.obj_from_bm(f"P027_VFX_StarPlanet_{name}", bm, M["vfx_star"], C_VFX, smooth=False)
            pl.location = pos
            pl.rotation_euler = (math.radians(90), 0, ang + math.pi / 2)
        else:
            bm = L.bm_sphere(size, 32, 16)
            pl = L.obj_from_bm(f"P027_VFX_Planet_{name}_{kind}", bm, M[kind], C_VFX)
            pl.location = pos
            if kind == "planet_blue":  # little saturn ring
                rb = L.tube_bm([Vector((size * 1.7 * math.cos(2 * math.pi * k / 48),
                                        size * 1.7 * math.sin(2 * math.pi * k / 48), 0)) for k in range(48)],
                               0.004, 6, closed=True)
                rr = L.obj_from_bm(f"P027_VFX_PlanetRing_{name}", rb, M["ring_gold"], C_VFX)
                rr.parent = pl
                rr.rotation_euler = (math.radians(25), math.radians(15), 0)
        pl.parent = carrier
    spin(carrier, 2, turns)

# --- floating gold stars (bob + spin) ------------------------------------------
for i in range(11):
    a = 2 * math.pi * i / 11 + random.uniform(-0.2, 0.2)
    r = random.uniform(0.95, 1.35)
    h = random.uniform(-0.35, 0.75)
    size = random.uniform(0.028, 0.055)
    bm = L.bm_star(5, size, size * 0.46, size * 0.42, size * 0.42)
    st = L.obj_from_bm(f"P027_VFX_FloatStar_{i:02d}", bm, M["vfx_star"], C_VFX, smooth=False)
    st.parent = vroot
    st.location = (r * math.cos(a), r * math.sin(a), h)
    st.rotation_euler = (math.radians(90), 0, a + math.pi / 2)
    ph = random.randint(0, LOOP - 1)
    for k in range(5):  # one sine period over the loop
        f = 1 + k * LOOP / 4
        st.location.z = h + 0.045 * math.sin(2 * math.pi * (k / 4) + ph)
        st.keyframe_insert("location", index=2, frame=f)
    st.location.z = h
    spin(st, 1, 1 if i % 2 else -1)
    ad = st.animation_data
    linear_cycles(st)
    # make the bob smooth again (bezier) while spin stays linear
    try:
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        if fc.data_path == "location":
                            for kp in fc.keyframe_points:
                                kp.interpolation = "BEZIER"
                                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
    except AttributeError:
        pass

# --- orbiting stardust (3 merged particle clouds on different tilts/speeds) ------
for gi, (tilt, cnt, rad, mk, turns) in enumerate(((20, 160, 1.05, "dust_gold", 1), (-35, 120, 0.85, "dust_blue", -1),
                                                    (60, 110, 1.20, "dust_gold", 2))):
    bm = bmesh.new()
    for k in range(cnt):
        a = random.uniform(0, 2 * math.pi)
        r = rad + random.gauss(0, 0.07)
        p = Vector((r * math.cos(a), r * math.sin(a), random.gauss(0, 0.05)))
        L.merge_bm(bm, L.place(bmesh_ico := L.bm_sphere(random.uniform(0.0035, 0.0095), 6, 3), p))
    cl = L.obj_from_bm(f"P027_VFX_Stardust_{gi}", bm, M[mk], C_VFX)
    tilt_e = empty(f"P027_VFX_DustTilt_{gi}", rot=(math.radians(tilt), math.radians(tilt * 0.4), 0), parent=vroot)
    cl.parent = tilt_e
    spin(cl, 2, turns)

# --- shooting star (head + tapered glowing trail) on a slow orbit ------------------
ss_orbit = empty("P027_VFX_ShootingStarOrbit", rot=(math.radians(-18), math.radians(10), 0), parent=vroot)
RS, H = 1.45, 0.70
trail = []
for k in range(40):
    a = -math.radians(65) * k / 39
    trail.append(Vector((RS * math.cos(a), RS * math.sin(a), H - 0.12 * k / 39)))
bm = L.tube_bm(trail, [0.010 * (1 - k / 40) ** 1.2 + 0.001 for k in range(40)], 8)
tr = L.obj_from_bm("P027_VFX_ShootingStarTrail", bm, M["ring_gold"], C_VFX)
tr.parent = ss_orbit
bm = L.bm_star(5, 0.050, 0.022, 0.024, 0.024)
head = L.obj_from_bm("P027_VFX_ShootingStarHead", bm, M["vfx_star"], C_VFX, smooth=False)
head.parent = ss_orbit
head.location = trail[0]
head.rotation_euler = (math.radians(90), 0, math.radians(90))
bm = L.bm_sphere(0.05, 16, 8)
hg = L.obj_from_bm("P027_VFX_ShootingStarGlow", bm, M["ring_halo"], C_VFX)
hg.parent = ss_orbit
hg.location = trail[0]
spin(ss_orbit, 2, 1)

# --- magic star circle on the ground ---------------------------------------------
gc = empty("P027_VFX_MagicCircleSpin", (0, 0, 0.004 - AURA_C.z), parent=vroot)
bm = bmesh.new()


def flat_line(pts, w, closed=False):
    """Flat ribbon on the ground plane (local z = 0)."""
    b = bmesh.new()
    P = [Vector(p) for p in pts]
    N = len(P)
    L_, R_ = [], []
    for i, p in enumerate(P):
        t = (P[(i + 1) % N] - P[i - 1]) if closed else (P[min(i + 1, N - 1)] - P[max(i - 1, 0)])
        t.normalize()
        s = Vector((-t.y, t.x, 0))
        L_.append(b.verts.new(p + s * w / 2))
        R_.append(b.verts.new(p - s * w / 2))
    segs = N if closed else N - 1
    for i in range(segs):
        j = (i + 1) % N
        b.faces.new((L_[i], R_[i], R_[j], L_[j]))
    return b


def circle_pts(r, n=180):
    return [Vector((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), 0)) for k in range(n)]


for r, w in ((1.10, 0.016), (1.04, 0.007), (0.96, 0.010), (0.62, 0.007), (0.56, 0.012)):
    L.merge_bm(bm, flat_line(circle_pts(r), w, closed=True))
star_pts = [Vector((0.96 * math.cos(math.pi / 2 + 4 * math.pi * k / 5),
                    0.96 * math.sin(math.pi / 2 + 4 * math.pi * k / 5), 0)) for k in range(5)]
L.merge_bm(bm, flat_line(star_pts, 0.010, closed=True))
for k in range(16):  # small star glyphs in the outer band
    a = 2 * math.pi * k / 16
    st = L.bm_star(4 if k % 2 else 5, 0.024, 0.009, 0.0, 0.0)
    L.place(st, Vector((1.07 * math.cos(a), 1.07 * math.sin(a), 0.001)),
            Matrix.Rotation(a - math.pi / 2, 4, "Z"))
    L.merge_bm(bm, st)
for k in range(48):  # rune dots between the inner rings
    a = 2 * math.pi * (k + 0.5) / 48
    L.merge_bm(bm, L.place(L.bm_ellipsoid((0.007, 0.007, 0.001), 8, 4),
                           Vector((0.59 * math.cos(a), 0.59 * math.sin(a), 0.001))))
mc = L.obj_from_bm("P027_VFX_MagicCircle", bm, M["circle"], C_VFX, smooth=False)
mc.parent = gc
bm = bmesh.new()
bmesh.ops.create_circle(bm, cap_ends=True, segments=96, radius=1.18)
cg = L.obj_from_bm("P027_VFX_MagicCircleGlow", bm, M["circle_glow"], C_VFX, smooth=False)
cg.parent = gc
cg.location.z = -0.001
# radial falloff for the soft glow disc
nt_ = M["circle_glow"].node_tree
tc = nt_.nodes.new("ShaderNodeTexCoord")
gr = nt_.nodes.new("ShaderNodeTexGradient")
gr.gradient_type = "SPHERICAL"
mp = nt_.nodes.new("ShaderNodeMapping")
mp.inputs["Scale"].default_value = (0.85, 0.85, 0.85)
nt_.links.new(tc.outputs["Object"], mp.inputs[0])
nt_.links.new(mp.outputs[0], gr.inputs[0])
mx = next(n for n in nt_.nodes if n.type == "MIX_SHADER")
mul = nt_.nodes.new("ShaderNodeMath")
mul.operation = "MULTIPLY"
mul.inputs[1].default_value = 0.55
nt_.links.new(gr.outputs["Fac"], mul.inputs[0])
nt_.links.new(mul.outputs[0], mx.inputs[0])
spin(gc, 2, 1)
