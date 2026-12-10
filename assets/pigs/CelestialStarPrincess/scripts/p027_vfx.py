"""P027 VFX aura (round 2, matched to the user's aura concept) - exec'd from p027_build.py.

Uses build globals: L, M, C_VFX, scn, mat_glow, GOLD_EMIT, PASTEL_BLUE, LAVENDER, skin ...
Everything lives in collection P027_VFX_Aura (toggle it to hide the aura).
Loop: frames 1..120 (24 fps, 5 s); every motion is whole turns / full sine periods so it loops cleanly.

Contents
- 3 dominant golden-amber orbital rings + 1 thin pastel lavender-blue ring, each with a soft halo
- 6 translucent crystal mini-planets riding the rings (gold swirls / stars inside, one golden glass orb
  with a gold star, one pale-gold orb)
- golden stardust trails that follow each ring (rotate with it, denser behind the planets)
- 4 floating constellation clusters (stars joined by thin lines) + loose floating stars
- shooting star top-right with a tapered trail
- warm rim-glow shell around the pig + warm point light (soft bloom look)
- glowing ellipse ring + star circle on the ground
"""
import math
import random
import bmesh
import bpy
from mathutils import Vector, Matrix

random.seed(2701)
AURA_C = Vector((0.0, -0.05, 0.80))
LOOP = 120
AMBER = (1.0, 0.66, 0.24)
LAV_BLUE = (0.62, 0.62, 1.0)

M["ring_gold"] = mat_glow("M_P027_VFX_RingGold", AMBER, 11.0, alpha_tex=True)
M["ring_lav"] = mat_glow("M_P027_VFX_RingLavender", LAV_BLUE, 7.0, alpha_tex=True)
M["ring_halo"] = mat_glow("M_P027_VFX_RingHalo", (1.0, 0.75, 0.40), 1.6)
M["ring_halo"].node_tree.nodes["Mix Shader"].inputs[0].default_value = 0.16
M["ring_halo_lav"] = mat_glow("M_P027_VFX_RingHaloLav", (0.65, 0.65, 1.0), 1.2)
M["ring_halo_lav"].node_tree.nodes["Mix Shader"].inputs[0].default_value = 0.12
M["vfx_star"] = L.principled("M_P027_VFX_Star", GOLD_EMIT, metal=0.3, rough=0.3, emit=GOLD_EMIT, estr=12.0)
M["const_line"] = mat_glow("M_P027_VFX_ConstLine", (1.0, 0.80, 0.45), 6.0)
M["dust_gold"] = mat_glow("M_P027_VFX_DustGold", (1.0, 0.80, 0.42), 16.0)
M["dust_pale"] = mat_glow("M_P027_VFX_DustPale", (1.0, 0.95, 0.80), 12.0)
M["circle"] = mat_glow("M_P027_VFX_MagicCircle", (1.0, 0.72, 0.30), 8.0)
M["circle_glow"] = mat_glow("M_P027_VFX_CircleGlow", (1.0, 0.70, 0.40), 1.0)
M["swirl"] = mat_glow("M_P027_VFX_PlanetSwirl", (1.0, 0.80, 0.40), 9.0)


def glass(name, col, estr=1.4, film=320.0):
    return L.principled(name, col, rough=0.04, trans=0.92, ior=1.45, coat=1.0, emit=col, estr=estr,
                        thin_film=film)


M["pl_clear"] = glass("M_P027_VFX_PlanetClear", (0.85, 0.90, 1.0))
M["pl_lav"] = glass("M_P027_VFX_PlanetLavender", (0.78, 0.70, 1.0))
M["pl_blue"] = glass("M_P027_VFX_PlanetBlue", (0.62, 0.82, 1.0))
M["pl_gold"] = glass("M_P027_VFX_PlanetGold", (1.0, 0.78, 0.40), estr=1.2)
M["pl_pale"] = glass("M_P027_VFX_PlanetPaleGold", (1.0, 0.92, 0.70), estr=0.9)


def rim_glow_mat():
    """Warm transparent rim glow: emission grows toward silhouette (1 - facing)^2."""
    m = mat_glow("M_P027_VFX_RimGlow", (1.0, 0.72, 0.38), 1.0)
    nt = m.node_tree
    em = next(n for n in nt.nodes if n.type == "EMISSION")
    mx = next(n for n in nt.nodes if n.type == "MIX_SHADER")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 3.0
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    st = nt.nodes.new("ShaderNodeMath")
    st.operation = "MULTIPLY"
    st.inputs[1].default_value = 2.6
    nt.links.new(pw.outputs[0], st.inputs[0])
    nt.links.new(st.outputs[0], em.inputs["Strength"])
    fa = nt.nodes.new("ShaderNodeMath")
    fa.operation = "MULTIPLY"
    fa.inputs[1].default_value = 0.22
    fa.use_clamp = True
    nt.links.new(pw.outputs[0], fa.inputs[0])
    nt.links.new(fa.outputs[0], mx.inputs[0])
    return m


M["rim"] = rim_glow_mat()


def linear_cycles(ob, keep_bezier_loc=False):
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
        bez = keep_bezier_loc and fc.data_path == "location"
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER" if bez else "LINEAR"
            if bez:
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
        if not any(m.type == "CYCLES" for m in fc.modifiers):
            fc.modifiers.new("CYCLES")


def spin(ob, axis, turns, frames=LOOP, start=1):
    ob.rotation_mode = "XYZ"
    base = ob.rotation_euler[axis]
    ob.keyframe_insert("rotation_euler", index=axis, frame=start)
    ob.rotation_euler[axis] = base + 2 * math.pi * turns
    ob.keyframe_insert("rotation_euler", index=axis, frame=start + frames)
    ob.rotation_euler[axis] = base
    linear_cycles(ob)


def bob(ob, amp, phase):
    z0 = ob.location.z
    for k in range(5):
        ob.location.z = z0 + amp * math.sin(2 * math.pi * k / 4 + phase)
        ob.keyframe_insert("location", index=2, frame=1 + k * LOOP / 4)
    ob.location.z = z0
    linear_cycles(ob, keep_bezier_loc=True)


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    e = L.link(bpy.data.objects.new(name, None), C_VFX)
    e.empty_display_size = 0.2
    e.location, e.rotation_euler = loc, rot
    if parent:
        e.parent = parent
    return e


def ring_pts(R, n):
    return [Vector((R * math.cos(2 * math.pi * k / n), R * math.sin(2 * math.pi * k / n), 0)) for k in range(n)]


def star(name, size, mat=None, puff=0.42, n=5):
    bm = L.bm_star(n, size, size * 0.46, size * puff, size * puff)
    return L.obj_from_bm(name, bm, mat or M["vfx_star"], C_VFX, smooth=False)


vroot = empty("P027_VFX_Root", AURA_C)

# --- crystal mini-planets ------------------------------------------------------
def planet(name, size, mat, inner):
    """Glass sphere with a glowing gold inner star or swirl."""
    size *= 1.35
    pl = L.obj_from_bm(name, L.bm_sphere(size, 32, 16), mat, C_VFX)
    if inner == "star":
        s = star(name + "_Star", size * 0.55)
        s.parent = pl
        s.rotation_euler = (math.radians(90), 0, 0)
    elif inner == "swirl":
        pts = []
        for k in range(46):
            t = k / 45
            a = t * 2 * math.pi * 1.6
            r = size * 0.62 * (1 - 0.6 * t)
            pts.append(Vector((r * math.cos(a), r * math.sin(a), size * 0.35 * (t - 0.5))))
        sw = L.obj_from_bm(name + "_Swirl", L.tube_bm(pts, size * 0.07, 6), M["swirl"], C_VFX)
        sw.parent = pl
        sw.rotation_euler = (math.radians(70), 0, math.radians(20))
        for k in range(3):  # tiny sparkles inside
            dot = L.obj_from_bm(name + f"_Spark{k}", L.bm_sphere(size * 0.07, 8, 4), M["dust_pale"], C_VFX)
            dot.parent = pl
            a = 2.1 * k
            dot.location = (size * 0.45 * math.cos(a), size * 0.3 * math.sin(a), size * 0.25 * (k - 1))
    elif inner == "dust":
        bm = bmesh.new()
        for k in range(18):
            v = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
            L.merge_bm(bm, L.place(L.bm_sphere(size * random.uniform(0.04, 0.08), 6, 3), v * size * random.uniform(0.2, 0.7)))
        d = L.obj_from_bm(name + "_Dust", bm, M["dust_gold"], C_VFX)
        d.parent = pl
    return pl


# --- rings ---------------------------------------------------------------------------
RINGS = [  # name, radius, tilt (deg), tube r, material, halo, spin, planets [(angle, size, mat, inner)]
    ("A", 1.05, (24, 12, 0), 0.0095, "ring_gold", "ring_halo", 1,
     [(0.4, 0.075, "pl_clear", "swirl"), (3.3, 0.068, "pl_gold", "star")]),
    ("B", 0.98, (54, 4, 38), 0.0085, "ring_gold", "ring_halo", -1,
     [(1.7, 0.070, "pl_lav", "swirl"), (4.6, 0.060, "pl_pale", "dust")]),
    ("C", 1.02, (52, -10, -52), 0.0085, "ring_gold", "ring_halo", 1,
     [(2.6, 0.072, "pl_blue", "swirl")]),
    ("D", 1.30, (9, -6, 0), 0.0045, "ring_lav", "ring_halo_lav", -1,
     [(5.4, 0.058, "pl_clear", "star")]),
]
for name, R, tilt, tr, mk, hk, turns, planets in RINGS:
    tilt_e = empty(f"P027_VFX_RingTilt_{name}", rot=tuple(math.radians(a) for a in tilt), parent=vroot)
    carrier = empty(f"P027_VFX_RingSpin_{name}", parent=tilt_e)
    ring = L.obj_from_bm(f"P027_VFX_Ring_{name}", L.tube_bm(ring_pts(R, 200), tr, 8, closed=True), M[mk], C_VFX)
    ring.parent = carrier
    halo = L.obj_from_bm(f"P027_VFX_RingHalo_{name}", L.tube_bm(ring_pts(R, 160), tr * 3.6, 8, closed=True),
                         M[hk], C_VFX)
    halo.parent = carrier
    # stardust trail that follows the ring: denser just behind each planet
    bm = bmesh.new()
    n_dust = 260 if mk == "ring_gold" else 120
    for k in range(n_dust):
        if planets and random.random() < 0.6:
            a0 = random.choice(planets)[0]
            a = a0 - abs(random.gauss(0, 0.55)) * (1 if turns > 0 else -1)
        else:
            a = random.uniform(0, 2 * math.pi)
        rr = R + random.gauss(0, 0.028)
        p = Vector((rr * math.cos(a), rr * math.sin(a), random.gauss(0, 0.02)))
        L.merge_bm(bm, L.place(L.bm_sphere(random.uniform(0.0025, 0.0075), 6, 3), p))
    dust = L.obj_from_bm(f"P027_VFX_RingDust_{name}", bm, M["dust_gold" if mk == "ring_gold" else "dust_pale"], C_VFX)
    dust.parent = carrier
    for i, (ang, size, pm, inner) in enumerate(planets):
        pl = planet(f"P027_VFX_Planet_{name}{i}", size, M[pm], inner)
        pl.parent = carrier
        pl.location = (R * math.cos(ang), R * math.sin(ang), 0)
        spin(pl, 2, 2 * (1 if i % 2 else -1))
    spin(carrier, 2, turns)

# --- floating constellation clusters ----------------------------------------------------
CLUSTERS = [  # centre (local to aura root), scale, nodes (x, z), edges, facing yaw (deg)
    ((0.95, 0.55, 0.95), 0.55, [(-0.30, 0.10), (-0.05, 0.28), (0.18, 0.05), (0.40, 0.20), (0.22, -0.22)],
     [(0, 1), (1, 2), (2, 3), (2, 4)], 30),
    ((-1.20, -0.30, -0.55), 0.45, [(-0.25, -0.15), (0.0, 0.05), (0.25, -0.05), (0.38, 0.22)],
     [(0, 1), (1, 2), (2, 3)], -40),
    ((-1.05, 0.70, 0.75), 0.40, [(-0.2, 0.0), (0.0, 0.18), (0.2, 0.02), (0.05, -0.18)],
     [(0, 1), (1, 2), (2, 3), (3, 0)], -20),
    ((1.25, -0.65, -0.35), 0.38, [(-0.22, 0.1), (0.0, -0.05), (0.24, 0.12)], [(0, 1), (1, 2)], 50),
]
for ci, (c, sc, nodes, edges, yaw) in enumerate(CLUSTERS):
    grp = empty(f"P027_VFX_Constellation_{ci}", loc=c, rot=(0, 0, math.radians(yaw)), parent=vroot)
    pts = [Vector((x * sc, 0, z * sc)) for x, z in nodes]
    bm = bmesh.new()
    for a, b in edges:
        L.tube_bm([pts[a], pts[b]], 0.0028, 5, bm=bm)
    ln = L.obj_from_bm(f"P027_VFX_ConstLines_{ci}", bm, M["const_line"], C_VFX)
    ln.parent = grp
    for k, p in enumerate(pts):
        s = star(f"P027_VFX_ConstStar_{ci}_{k}", 0.034 if k % 2 == 0 else 0.024, n=5 if k % 3 else 4)
        s.parent = grp
        s.location = p
        s.rotation_euler = (math.radians(90), 0, 0)
    bob(grp, 0.03, ci * 1.3)

# --- loose floating stars + sparkles -------------------------------------------------------
for i in range(9):
    a = 2 * math.pi * i / 9 + random.uniform(-0.25, 0.25)
    r = random.uniform(1.15, 1.45)
    s = star(f"P027_VFX_FloatStar_{i:02d}", random.uniform(0.028, 0.05), n=4 if i % 3 == 0 else 5)
    s.parent = vroot
    s.location = (r * math.cos(a), r * math.sin(a), random.uniform(-0.45, 0.85))
    s.rotation_euler = (math.radians(90), 0, a + math.pi / 2)
    bob(s, 0.04, random.uniform(0, 6.28))
bm = bmesh.new()  # ambient sparkle cloud around the pig (slow drift)
for k in range(220):
    v = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 0.7))).normalized()
    p = v * random.uniform(0.7, 1.5)
    L.merge_bm(bm, L.place(L.bm_sphere(random.uniform(0.002, 0.006), 6, 3), p))
sp = L.obj_from_bm("P027_VFX_SparkleCloud", bm, M["dust_pale"], C_VFX)
sp.parent = vroot
spin(sp, 2, 1)

# --- shooting star (top right of the beauty camera) ------------------------------------------
ss = empty("P027_VFX_ShootingStar", loc=(1.35, 0.55, 0.85), rot=(0, math.radians(-28), math.radians(35)), parent=vroot)
trail = [Vector((-0.55 * k / 39, 0, 0.0)) for k in range(40)]
tr = L.obj_from_bm("P027_VFX_ShootingStarTrail", L.tube_bm(trail, [0.011 * (1 - k / 40) ** 1.3 + 0.0008 for k in range(40)], 8),
                   M["ring_gold"], C_VFX)
tr.parent = ss
head = star("P027_VFX_ShootingStarHead", 0.048)
head.parent = ss
head.rotation_euler = (math.radians(90), 0, 0)
hg = L.obj_from_bm("P027_VFX_ShootingStarGlow", L.bm_sphere(0.05, 16, 8), M["ring_halo"], C_VFX)
hg.parent = ss
for k in range(5):   # streak: slides along its own axis and back over the loop (fade via bob of scale)
    f = 1 + k * LOOP / 4
    ss.scale = (1.0, 1.0, 1.0) if k % 2 == 0 else (1.15, 1.15, 1.15)
    ss.keyframe_insert("scale", frame=f)
linear_cycles(ss)

# --- warm rim glow shell around the pig + warm light ------------------------------------------
dgv = bpy.context.evaluated_depsgraph_get()
for src_name in ("P027_Skin",):
    src = bpy.data.objects[src_name]
    me = bpy.data.meshes.new_from_object(src.evaluated_get(dgv))
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for v in bm.verts:
        v.co += v.normal * 0.018
    bm.to_mesh(me)
    bm.free()
    me.materials.clear()
    me.materials.append(M["rim"])
    sh = L.link(bpy.data.objects.new("P027_VFX_RimGlowShell", me), C_VFX)
    sh.parent = bpy.data.objects["P027_Pig_Root"]
ld = bpy.data.lights.new("P027_VFX_WarmAuraLight", "POINT")
ld.energy, ld.color, ld.shadow_soft_size = 60.0, (1.0, 0.72, 0.40), 0.6
wl = L.link(bpy.data.objects.new("P027_VFX_WarmAuraLight", ld), C_VFX)
wl.location = (0.0, -1.1, 1.3)
for k in range(5):  # gentle pulse
    ld.energy = 60.0 if k % 2 == 0 else 85.0
    ld.keyframe_insert("energy", frame=1 + k * LOOP / 4)

# --- glowing ground ellipse ring + star circle ------------------------------------------------
gc = empty("P027_VFX_MagicCircleSpin", (0, 0, 0.004 - AURA_C.z), parent=vroot)


def flat_line(pts, w, closed=False):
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
    for i in range(N if closed else N - 1):
        j = (i + 1) % N
        b.faces.new((L_[i], R_[i], R_[j], L_[j]))
    return b


bm = bmesh.new()
for r, w in ((1.12, 0.022), (1.05, 0.007), (0.97, 0.010), (0.62, 0.007), (0.56, 0.012)):
    L.merge_bm(bm, flat_line(ring_pts(r, 180), w, closed=True))
star_pts = [Vector((0.97 * math.cos(math.pi / 2 + 4 * math.pi * k / 5),
                    0.97 * math.sin(math.pi / 2 + 4 * math.pi * k / 5), 0)) for k in range(5)]
L.merge_bm(bm, flat_line(star_pts, 0.009, closed=True))
for k in range(16):
    a = 2 * math.pi * k / 16
    st = L.bm_star(4 if k % 2 else 5, 0.024, 0.009, 0.0, 0.0)
    L.place(st, Vector((1.085 * math.cos(a), 1.085 * math.sin(a), 0.001)), Matrix.Rotation(a - math.pi / 2, 4, "Z"))
    L.merge_bm(bm, st)
mc = L.obj_from_bm("P027_VFX_MagicCircle", bm, M["circle"], C_VFX, smooth=False)
mc.parent = gc
bm = bmesh.new()
bmesh.ops.create_circle(bm, cap_ends=True, segments=96, radius=1.25)
cg = L.obj_from_bm("P027_VFX_MagicCircleGlow", bm, M["circle_glow"], C_VFX, smooth=False)
cg.parent = gc
cg.location.z = -0.001
nt_ = M["circle_glow"].node_tree
tc = nt_.nodes.new("ShaderNodeTexCoord")
gr = nt_.nodes.new("ShaderNodeTexGradient")
gr.gradient_type = "SPHERICAL"
mp = nt_.nodes.new("ShaderNodeMapping")
mp.inputs["Scale"].default_value = (0.8, 0.8, 0.8)
nt_.links.new(tc.outputs["Object"], mp.inputs[0])
nt_.links.new(mp.outputs[0], gr.inputs[0])
mx = next(n for n in nt_.nodes if n.type == "MIX_SHADER")
mul = nt_.nodes.new("ShaderNodeMath")
mul.operation = "MULTIPLY"
mul.inputs[1].default_value = 0.6
nt_.links.new(gr.outputs["Fac"], mul.inputs[0])
nt_.links.new(mul.outputs[0], mx.inputs[0])
spin(gc, 2, 1)
