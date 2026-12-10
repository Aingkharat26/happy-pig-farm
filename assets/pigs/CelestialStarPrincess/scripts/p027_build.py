"""P027 Celestial Star Princess Pig - full scripted build (hero pig + accessories + VFX + stage).

Headless : blender -b --factory-startup --python-exit-code 1 -P p027_build.py -- --save <blend>
Live     : python blender_live.py p027_build.py            (builds into a NEW scene, nothing else touched)

Orientation: head faces -Y, Z up, feet on Z=0, 1 unit = 1 m (pig ~1.1 m tall).
"""
import os
import sys
import math
import random
import importlib
import bpy
import bmesh
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import p027_lib as L
importlib.reload(L)
from p027_lib import X, Y, Z

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAVE = argv[argv.index("--save") + 1] if "--save" in argv else os.path.join(ROOT, "P027_CelestialStarPrincess.blend")
random.seed(27)

# ------------------------------------------------------------------ scene
SCENE_NAME = "P027_CelestialStarPrincess"
if bpy.app.background:
    bpy.ops.wm.read_homefile(use_empty=True)
    scn = bpy.context.scene
    scn.name = SCENE_NAME
else:
    old = bpy.data.scenes.get(SCENE_NAME)
    if old:
        for ob in list(old.objects):
            bpy.data.objects.remove(ob)
        bpy.data.scenes.remove(old)
    scn = bpy.data.scenes.new(SCENE_NAME)
    bpy.context.window.scene = scn
scn.unit_settings.system = "METRIC"
scn.render.fps = 24
scn.frame_start, scn.frame_end = 1, 120


def new_col(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scn.collection).children.link(c)
    return c


C_ROOT = new_col("P027_CelestialStarPrincess")
C_PIG = new_col("P027_Pig", C_ROOT)
C_ACC = new_col("P027_Accessories", C_ROOT)
C_VFX = new_col("P027_VFX_Aura", C_ROOT)
C_STAGE = new_col("P027_Stage", C_ROOT)
C_TMP = new_col("_tmp")

# ------------------------------------------------------------------ palette (linear)
DEEP_BLUE = (0.005, 0.009, 0.065)
GALAXY_BLUE = (0.016, 0.032, 0.220)
INDIGO = (0.075, 0.030, 0.300)
VIOLET = (0.180, 0.065, 0.420)
SOFT_PINK = (0.930, 0.420, 0.560)
BLUSH = (1.000, 0.300, 0.480)
GOLD = (1.000, 0.640, 0.200)
GOLD_EMIT = (1.000, 0.700, 0.260)
LAVENDER = (0.640, 0.520, 0.950)
PEARL = (0.930, 0.910, 0.960)
PASTEL_BLUE = (0.420, 0.700, 1.000)

HEAD_C = Vector((0.0, -0.40, 0.80))

# ------------------------------------------------------------------ materials
def mat_galaxy():
    m = L.principled("M_P027_GalaxySkin", GALAXY_BLUE, rough=0.40, coat=0.30, sheen=0.12,
                     sheen_tint=LAVENDER, viewport=(0.12, 0.10, 0.45))
    b = L._bsdf(m)
    t = L.NT(m)
    tc = t.n("ShaderNodeTexCoord")
    sep = t.n("ShaderNodeSeparateXYZ")
    t.l(tc.outputs["Object"], sep.inputs[0])
    # vertical gradient: deep blue belly -> galaxy blue -> indigo-violet back
    zr = t.n("ShaderNodeMapRange", in_From_Min=0.05, in_From_Max=1.15)
    t.l(sep.outputs["Z"], zr.inputs[0])
    grad = L.ramp(t, zr.outputs[0], [(0.0, DEEP_BLUE), (0.32, GALAXY_BLUE), (0.68, INDIGO), (1.0, VIOLET)])
    # nebula clouds
    nz = t.n("ShaderNodeTexNoise", in_Scale=2.2, in_Detail=6.0, in_Roughness=0.62)
    t.l(tc.outputs["Object"], nz.inputs["Vector"])
    neb = L.ramp(t, nz.outputs["Fac"], [(0.0, (0, 0, 0)), (0.52, (0, 0, 0)), (0.68, (0.55, 0.20, 0.75)),
                                         (0.80, (0.25, 0.45, 1.0))])
    mix = t.n("ShaderNodeMix", data_type="RGBA", blend_type="SCREEN")
    mix.inputs["Factor"].default_value = 0.42
    t.l(grad.outputs[0], mix.inputs[6])
    t.l(neb.outputs[0], mix.inputs[7])
    # rosy cheeks (object-space distance to cheek centres; set later via node names)
    blush = None
    for nm in ("CheekL", "CheekR"):
        vm = t.n("ShaderNodeVectorMath", operation="DISTANCE", name=nm)
        t.l(tc.outputs["Object"], vm.inputs[0])
        mr = t.n("ShaderNodeMapRange", in_From_Min=0.02, in_From_Max=0.115, in_To_Min=0.85, in_To_Max=0.0)
        t.l(vm.outputs["Value"], mr.inputs[0])
        blush = mr.outputs[0] if blush is None else L.math_node(t, "MAXIMUM", blush, mr.outputs[0])
    mix2 = t.n("ShaderNodeMix", data_type="RGBA")
    t.l(blush, mix2.inputs["Factor"])
    t.l(mix.outputs[2], mix2.inputs[6])
    mix2.inputs[7].default_value = (*BLUSH, 1)
    # golden stardust specks (two voronoi layers)
    dust = None
    for sc, size, keep in ((70.0, 0.10, 0.55), (28.0, 0.075, 0.25)):
        vo = t.n("ShaderNodeTexVoronoi", in_Scale=sc)
        t.l(tc.outputs["Object"], vo.inputs["Vector"])
        d = t.n("ShaderNodeMapRange", in_From_Min=0.0, in_From_Max=size, in_To_Min=1.0, in_To_Max=0.0)
        t.l(vo.outputs["Distance"], d.inputs[0])
        sel = t.n("ShaderNodeMath", operation="GREATER_THAN")
        t.l(vo.outputs["Color"], sel.inputs[0])
        sel.inputs[1].default_value = 1.0 - keep
        sel2 = L.math_node(t, "MULTIPLY", d.outputs[0], sel.outputs[0])
        sel3 = L.math_node(t, "POWER", sel2, 2.0)
        dust = sel3 if dust is None else L.math_node(t, "MAXIMUM", dust, sel3)
    mix3 = t.n("ShaderNodeMix", data_type="RGBA")
    t.l(dust, mix3.inputs["Factor"])
    t.l(mix2.outputs[2], mix3.inputs[6])
    mix3.inputs[7].default_value = (*GOLD_EMIT, 1)
    t.l(mix3.outputs[2], b.inputs["Base Color"])
    b.inputs["Emission Color"].default_value = (*GOLD_EMIT, 1)
    es = L.math_node(t, "MULTIPLY", dust, 9.0)
    t.l(es, b.inputs["Emission Strength"])
    # bump for clay feel
    bump = t.n("ShaderNodeBump", in_Strength=0.08, in_Distance=0.02)
    t.l(nz.outputs["Fac"], bump.inputs["Height"])
    t.l(bump.outputs[0], b.inputs["Normal"])
    return m


def mat_eye():
    m = L.principled("M_P027_Eye", (0.05, 0.01, 0.10), rough=0.08, coat=1.0, viewport=(0.1, 0.03, 0.2))
    b = L._bsdf(m)
    t = L.NT(m)
    tc = t.n("ShaderNodeTexCoord")
    sep = t.n("ShaderNodeSeparateXYZ")
    t.l(tc.outputs["Object"], sep.inputs[0])
    mr = t.n("ShaderNodeMapRange", in_From_Min=-0.09, in_From_Max=0.07)
    t.l(sep.outputs["Y"], mr.inputs[0])
    r = L.ramp(t, mr.outputs[0], [(0.0, (0.42, 0.16, 0.70)), (0.45, (0.16, 0.04, 0.32)), (1.0, (0.015, 0.0, 0.035))])
    t.l(r.outputs[0], b.inputs["Base Color"])
    b.inputs["Emission Color"].default_value = (0.35, 0.12, 0.6, 1)
    t.l(L.math_node(t, "MULTIPLY", L.math_node(t, "SUBTRACT", 1.0, mr.outputs[0], clamp=True), 0.6),
        b.inputs["Emission Strength"])
    return m


def mat_lace(name, color, edge_col):
    m = L.principled(name, color, rough=0.45, sheen=0.8, sheen_tint=(1, 1, 1), trans=0.15,
                     viewport=color)
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    m.use_backface_culling = False
    b = L._bsdf(m)
    t = L.NT(m)
    uv = t.n("ShaderNodeUVMap", uv_map="UVMap")
    sep = t.n("ShaderNodeSeparateXYZ")
    t.l(uv.outputs["UV"], sep.inputs[0])
    # scallop holes row near outer edge: circles in a repeating cell
    fu = L.math_node(t, "FRACT", L.math_node(t, "MULTIPLY", sep.outputs["X"], 64.0))
    du = L.math_node(t, "SUBTRACT", fu, 0.5)
    dv = L.math_node(t, "MULTIPLY", L.math_node(t, "SUBTRACT", sep.outputs["Y"], 0.62), 3.2)
    d = L.math_node(t, "SQRT", L.math_node(t, "ADD", L.math_node(t, "MULTIPLY", du, du),
                                            L.math_node(t, "MULTIPLY", dv, dv)))
    hole = L.math_node(t, "LESS_THAN", d, 0.27)
    # fine net
    vo = t.n("ShaderNodeTexVoronoi", in_Scale=180.0, feature="DISTANCE_TO_EDGE")
    t.l(uv.outputs["UV"], vo.inputs["Vector"])
    net = L.math_node(t, "GREATER_THAN", vo.outputs["Distance"], 0.12)
    netm = L.math_node(t, "MULTIPLY", net, L.math_node(t, "LESS_THAN", sep.outputs["Y"], 0.45))
    a = L.math_node(t, "SUBTRACT", 0.92, L.math_node(t, "ADD", L.math_node(t, "MULTIPLY", hole, 0.75),
                                                       L.math_node(t, "MULTIPLY", netm, 0.35)), clamp=True)
    t.l(a, b.inputs["Alpha"])
    # pearl/edge tint toward outer edge
    mix = t.n("ShaderNodeMix", data_type="RGBA")
    edge = L.math_node(t, "POWER", sep.outputs["Y"], 3.0)
    t.l(edge, mix.inputs["Factor"])
    mix.inputs[6].default_value = (*color, 1)
    mix.inputs[7].default_value = (*edge_col, 1)
    t.l(mix.outputs[2], b.inputs["Base Color"])
    return m


def mat_glow(name, col, strength, alpha_tex=False):
    """Emission+transparent mix with a dashed/sparkle pattern along object angle."""
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*col, 1)
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    nt = m.node_tree
    for nd in list(nt.nodes):
        if nd.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(nd)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    t = L.NT(m)
    em = t.n("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*col, 1)
    tr = t.n("ShaderNodeBsdfTransparent")
    mx = t.n("ShaderNodeMixShader")
    if alpha_tex:
        tc = t.n("ShaderNodeTexCoord")
        gr = t.n("ShaderNodeTexGradient", gradient_type="RADIAL")
        t.l(tc.outputs["Object"], gr.inputs["Vector"])
        w = L.math_node(t, "FRACT", L.math_node(t, "MULTIPLY", gr.outputs["Fac"], 18.0))
        sp = L.math_node(t, "POWER", L.math_node(t, "SUBTRACT", 1.0, w), 3.0)
        comet = L.math_node(t, "POWER", gr.outputs["Fac"], 2.0)
        f = L.math_node(t, "ADD", L.math_node(t, "MULTIPLY", sp, 0.55),
                        L.math_node(t, "MULTIPLY", comet, 0.55))
        f = L.math_node(t, "ADD", f, 0.22, clamp=True)
        t.l(L.math_node(t, "MULTIPLY", f, strength), em.inputs["Strength"])
        t.l(f, mx.inputs[0])
    else:
        em.inputs["Strength"].default_value = strength
        mx.inputs[0].default_value = 0.9
    t.l(tr.outputs[0], mx.inputs[1])
    t.l(em.outputs[0], mx.inputs[2])
    t.l(mx.outputs[0], out.inputs["Surface"])
    return m


M = {}
M["galaxy"] = mat_galaxy()
M["hoof"] = L.principled("M_P027_Hoof", (0.10, 0.07, 0.22), rough=0.25, coat=0.6)
M["snout"] = L.principled("M_P027_Snout", SOFT_PINK, rough=0.45, sheen=0.5, coat=0.15)
M["nostril"] = L.principled("M_P027_Nostril", (0.30, 0.05, 0.14), rough=0.6)
M["earin"] = L.principled("M_P027_EarInner", (0.95, 0.48, 0.62), rough=0.5, sheen=0.6)
M["mouth"] = L.principled("M_P027_Mouth", (0.16, 0.02, 0.08), rough=0.5)
M["eye"] = mat_eye()
M["eyehi"] = L.principled("M_P027_EyeHighlight", (1, 1, 1), rough=0.2, emit=(1, 1, 1), estr=3.0)
M["lash"] = L.principled("M_P027_Lash", (0.03, 0.01, 0.06), rough=0.4)
M["starglow"] = L.principled("M_P027_StarGlow", GOLD_EMIT, metal=0.6, rough=0.25, emit=GOLD_EMIT, estr=7.0)
M["gold"] = L.principled("M_P027_Gold", GOLD, metal=1.0, rough=0.22, emit=GOLD, estr=0.15)
M["pearl"] = L.principled("M_P027_Pearl", PEARL, rough=0.18, coat=1.0, sheen=0.4, thin_film=380.0,
                          emit=(1, 0.95, 1), estr=0.08)
M["gem"] = L.principled("M_P027_StarGem", LAVENDER, rough=0.03, trans=0.85, ior=1.6, coat=1.0,
                        emit=(0.75, 0.62, 1.0), estr=1.6, thin_film=250.0)
M["lace_w"] = mat_lace("M_P027_LacePearl", PEARL, (1.0, 0.95, 0.98))
M["lace_l"] = mat_lace("M_P027_LaceLavender", (0.72, 0.62, 0.98), (0.88, 0.82, 1.0))


def smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def mat_ear():
    """Galaxy skin + soft pink inner ear driven by the vertex attribute 'pink'."""
    m = M["galaxy"].copy()
    m.name = "M_P027_GalaxyEar"
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    lk = b.inputs["Base Color"].links[0]
    src = lk.from_socket
    nt.links.remove(lk)
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "pink"
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    nt.links.new(at.outputs["Fac"], mx.inputs["Factor"])
    nt.links.new(src, mx.inputs[6])
    mx.inputs[7].default_value = (0.95, 0.48, 0.62, 1)
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    # no stardust emission on the pink part
    le = b.inputs["Emission Strength"].links[0]
    es = le.from_socket
    nt.links.remove(le)
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "MULTIPLY"
    one = nt.nodes.new("ShaderNodeMath")
    one.operation = "SUBTRACT"
    one.inputs[0].default_value = 1.0
    nt.links.new(at.outputs["Fac"], one.inputs[1])
    nt.links.new(es, inv.inputs[0])
    nt.links.new(one.outputs[0], inv.inputs[1])
    nt.links.new(inv.outputs[0], b.inputs["Emission Strength"])
    return m


M["ear"] = mat_ear()

# ------------------------------------------------------------------ 1. skin (metaball union)
K = 0.575  # isolated ball surface radius / element radius (stiffness 2, threshold 0.6)
mb = bpy.data.metaballs.new("MB_P027_Skin")
mb.resolution = 0.011
mb.render_resolution = 0.011
mb.threshold = 0.6
mbo = L.link(bpy.data.objects.new("MB_P027_Skin", mb), C_TMP)


def mball(co, r, stiff=2.0):
    e = mb.elements.new(type="BALL")
    e.co, e.radius, e.stiffness = co, r / K, stiff


def mell(co, rx, ry, rz, stiff=2.0, rot=None):
    e = mb.elements.new(type="ELLIPSOID")
    R = max(rx, ry, rz)
    e.co, e.radius, e.stiffness = co, R / K, stiff
    e.size_x, e.size_y, e.size_z = rx / R, ry / R, rz / R
    if rot is not None:
        e.rotation = rot


def mcaps(co, half, r, stiff=2.0):
    e = mb.elements.new(type="CAPSULE")
    e.co, e.radius, e.stiffness = co, r / K, stiff
    e.size_x = half
    e.rotation = Quaternion(Y, -math.pi / 2)


SK = dict(  # tunables (metres)
    body=((0, 0.10, 0.50), (0.40, 0.48, 0.35)),
    belly=((0, 0.02, 0.36), 0.24),
    rump=((0, 0.36, 0.50), 0.27),
    head=(tuple(HEAD_C), (0.34, 0.30, 0.32)),
    jowl=((0, -0.56, 0.64), 0.15),
    cheek=((0.19, -0.58, 0.69), 0.115),
    legs=[(0.205, -0.20), (0.205, 0.38)],
    leg_r=0.10, leg_half=0.075, leg_z=0.165,
)
mell(SK["body"][0], *SK["body"][1])
mball(SK["belly"][0], SK["belly"][1])
mball(SK["rump"][0], SK["rump"][1])
mell(SK["head"][0], *SK["head"][1])
mball(SK["jowl"][0], SK["jowl"][1])
cx, cy, cz = SK["cheek"][0]
mball((cx, cy, cz), SK["cheek"][1])
mball((-cx, cy, cz), SK["cheek"][1])
for lx, ly in SK["legs"]:
    for s in (1, -1):
        mcaps((s * lx, ly, SK["leg_z"]), SK["leg_half"], SK["leg_r"])

bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
skin_me = bpy.data.meshes.new_from_object(mbo.evaluated_get(dg))
skin_me.name = "P027_Skin"
bpy.data.objects.remove(mbo)
bpy.data.metaballs.remove(mb)

bm = bmesh.new()
bm.from_mesh(skin_me)
for v in bm.verts:            # flat hoof soles on the ground
    if v.co.z < 0.0:
        v.co.z = 0.0
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0005)
bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if v.co.z > 0.004], factor=0.5,
                      use_axis_x=True, use_axis_y=True, use_axis_z=True)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bm.to_mesh(skin_me)
bm.free()
skin = L.link(bpy.data.objects.new("P027_Skin", skin_me), C_PIG)
skin_me.materials.append(M["galaxy"])
skin_me.materials.append(M["hoof"])
idx = []
for p in skin_me.polygons:
    c = p.center
    idx.append(1 if (c.z < 0.042 and abs(c.x) > 0.09) else 0)
skin_me.polygons.foreach_set("material_index", idx)
skin_me.polygons.foreach_set("use_smooth", [True] * len(skin_me.polygons))
BVH = BVHTree.FromPolygons([v.co.copy() for v in skin_me.vertices], [list(p.vertices) for p in skin_me.polygons])


def hit(origin, direction):
    loc, nor, _, _ = BVH.ray_cast(Vector(origin), Vector(direction).normalized())
    if loc is None:
        raise RuntimeError(f"ray miss {tuple(origin)} {tuple(direction)}")
    return loc, nor.normalized()


def from_head(d):
    return hit(HEAD_C, Vector(d).normalized())


def nearest(p):
    loc, nor, _, _ = BVH.find_nearest(Vector(p))
    return loc, nor.normalized()


# ------------------------------------------------------------------ 2. face
# snout
sp, sn = from_head((0, -0.97, -0.20))
snout_r = (0.135, 0.105, 0.065)       # x, y(up), z(depth) in snout frame
bm = L.bm_ellipsoid(snout_r, 28, 14, p=2.6)
L.place(bm, sp + sn * 0.018, L.frame(sn, Z))
snout = L.obj_from_bm("P027_Snout", bm, M["snout"], C_PIG)
snout_front = sp + sn * (0.018 + snout_r[2])
SF = L.frame(sn, Z)
sx_ax, sy_ax = SF.col[0].xyz, SF.col[1].xyz
for s in (1, -1):
    bm = L.bm_ellipsoid((0.022, 0.034, 0.012), 16, 8)
    rot = L.frame(sn, Z) @ Matrix.Rotation(s * 0.25, 4, "Z")
    L.place(bm, snout_front + sx_ax * (s * 0.047) + sy_ax * 0.006 - sn * 0.008, rot)
    L.obj_from_bm("P027_Nostril_" + ("R" if s > 0 else "L"), bm, M["nostril"], C_PIG)

# mouth (gentle smile under the snout)
mpts = []
for i in range(13):
    u = -1 + 2 * i / 12
    x = 0.062 * u
    z = sp.z - snout_r[1] - 0.030 + 0.020 * (u * u)
    loc, nor = hit((x, -2.0, z), (0, 1, 0))
    mpts.append(loc + nor * 0.004)
mpts = L.catmull(mpts, 3)
L.obj_from_bm("P027_Mouth", L.tube_bm(mpts, [0.0045] * len(mpts), 6), M["mouth"], C_PIG)

# eyes
for s in (1, -1):
    ep, en = from_head((s * 0.40, -0.90, 0.17))
    er = (0.064, 0.086, 0.034)
    F = L.frame(en, Z)
    bm = L.bm_ellipsoid(er, 32, 16)
    me_eye = L.obj_from_bm("P027_Eye_" + ("R" if s > 0 else "L"), bm, M["eye"], C_PIG)
    me_eye.matrix_world = Matrix.Translation(ep - en * 0.004) @ F
    ex, ey = F.col[0].xyz, F.col[1].xyz
    outer = 1 if ex.x * s > 0 else -1

    def on_eye(lx, ly, lift=0.002):
        zz = er[2] * math.sqrt(max(0.0, 1 - (lx / er[0]) ** 2 - (ly / er[1]) ** 2))
        return ep - en * 0.004 + ex * lx + ey * ly + en * (zz + lift)
    hb = L.bm_ellipsoid((0.020, 0.024, 0.007), 16, 8)
    L.place(hb, on_eye(outer * 0.020, 0.030), F)
    hs = L.bm_sphere(0.0105, 12, 6)
    L.place(hs, on_eye(-outer * 0.022, -0.030), F)
    L.merge_bm(hb, hs)
    st = L.bm_star(4, 0.016, 0.004, 0.002, 0.002)
    L.place(st, on_eye(-outer * 0.004, 0.044 * -0.15 + 0.012), F)
    L.merge_bm(hb, st)
    L.obj_from_bm("P027_EyeHighlight_" + ("R" if s > 0 else "L"), hb, M["eyehi"], C_PIG)
    lb = bmesh.new()
    for a_deg in (18, 42, 66):
        a = math.radians(a_deg)
        base = on_eye(outer * er[0] * 0.98 * math.cos(a), er[1] * 0.98 * math.sin(a), -0.004)
        d = (ex * outer * math.cos(a) + ey * math.sin(a)).normalized()
        pts = [base, base + d * 0.016 + en * 0.004, base + d * 0.030 + ey * 0.004 - en * 0.002]
        pts = L.catmull(pts, 4)
        L.tube_bm(pts, [0.0042 * (1 - 0.8 * i / (len(pts) - 1)) for i in range(len(pts))], 6, bm=lb)
    L.obj_from_bm("P027_Lashes_" + ("R" if s > 0 else "L"), lb, M["lash"], C_PIG)

# cheeks (blush centre into the skin shader) + star freckles
freck = bmesh.new()
CHEEK = {}
for s in (1, -1):
    cp_, cn = from_head((s * 0.72, -0.66, -0.20))
    CHEEK[s] = cp_
    F = L.frame(cn, Z)
    for (ox, oy, sz) in ((0.030, 0.018, 0.011), (-0.004, -0.024, 0.009), (0.040, -0.020, 0.008)):
        p, n = nearest(cp_ + F.col[0].xyz * ox * s + F.col[1].xyz * oy)
        st = L.bm_star(5, sz, sz * 0.45, sz * 0.25, 0.0)
        L.place(st, p + n * 0.002, L.frame(n, Z))
        L.merge_bm(freck, st)
nt = M["galaxy"].node_tree
nt.nodes["CheekR"].inputs[1].default_value = CHEEK[1]
nt.nodes["CheekL"].inputs[1].default_value = CHEEK[-1]

# ears (floppy, tipping forward)
for s in (1, -1):
    eb, en_ = from_head((s * 0.62, 0.05, 0.78))
    bm = L.bm_ellipsoid((0.120, 0.032, 0.150), 48, 28)
    Lr = 0.30
    for v in bm.verts:
        v.co.z += 0.145
        t = max(0.0, min(1.0, v.co.z / Lr))
        v.co.x *= (1.0 - 0.55 * t ** 1.6) * (1.0 + 0.25 * math.sin(math.pi * t))

    # smooth inner-ear pink mask (vertex attribute "pink", mixed in the ear shader -> no stair steps)
    pl = bm.verts.layers.float.new("pink")
    for v in bm.verts:
        c = v.co
        hx = 0.082 * (1.0 - 0.45 * min(1.0, max(0.0, c.z / Lr)))
        e = math.sqrt((c.x / hx) ** 2 + ((c.z - 0.135) / 0.118) ** 2)
        fe = 1.0 - smooth(0.70, 1.0, e)
        fy = smooth(-0.006, -0.020, c.y)
        v[pl] = fe * fy
    bend = math.radians(118)
    R = Lr / bend
    for v in bm.verts:
        z, y = max(0.0, v.co.z), v.co.y
        th = bend * (z / Lr) ** 1.3
        cy_, cz_ = -(R - R * math.cos(th)), R * math.sin(th)
        v.co.y = cy_ + y * math.cos(th)
        v.co.z = cz_ + y * math.sin(th) + min(0.0, v.co.z)
    rot = (Matrix.Rotation(s * math.radians(24), 4, "Z") @ Matrix.Rotation(s * math.radians(42), 4, "Y") @
           Matrix.Rotation(math.radians(38), 4, "X"))   # lean forward + outward, then flop down
    L.place(bm, eb - en_ * 0.035, rot)
    L.obj_from_bm("P027_Ear_" + ("R" if s > 0 else "L"), bm, M["ear"], C_PIG)

# curly tail
tp_, tn_ = hit((0, 0.15, 0.58), (0, 1, 0.55))
tail_dir = (tn_ + Z * 0.6).normalized()           # curl rises up-back so it reads from the side
F = L.frame(tail_dir, Y)
pts = [tp_ - tn_ * 0.03, tp_ + tail_dir * 0.03]
for i in range(1, 40):
    t = i / 39
    a = t * 2 * math.pi * 1.75
    rr = 0.058 * (1 - 0.4 * t)
    pts.append(tp_ + tail_dir * (0.06 + 0.07 * t) + F.col[0].xyz * rr * math.sin(a) +
               F.col[1].xyz * (rr * (1 - math.cos(a))))
L.obj_from_bm("P027_Tail", L.tube_bm(pts, [0.030 * (1 - 0.5 * i / (len(pts) - 1)) for i in range(len(pts))], 12),
              M["galaxy"], C_PIG)

# ------------------------------------------------------------------ 3. constellations + forehead star
glow = freck  # freckles share the gold glow material


def surf_cyl(yv, th_deg, zc=0.50):
    th = math.radians(th_deg)
    return hit((0, yv, zc), (math.cos(th), 0, math.sin(th)))


CONST = [  # (nodes [(y, theta)], edges)
    # right flank: dipper
    ([(-0.04, 18), (0.08, 28), (0.20, 24), (0.30, 8), (0.42, -6), (0.31, -16), (0.44, -24)],
     [(0, 1), (1, 2), (2, 3), (3, 4), (4, 6), (6, 5), (5, 3)]),
    # left flank: W (cassiopeia) + triangle
    ([(-0.08, 160), (0.04, 146), (0.14, 168), (0.26, 148), (0.38, 166), (0.30, 196), (0.44, 190), (0.42, 206)],
     [(0, 1), (1, 2), (2, 3), (3, 4), (5, 6), (6, 7), (7, 5)]),
    # back: swan cross
    ([(-0.14, 92), (0.06, 88), (0.30, 90), (0.08, 66), (0.06, 112), (0.46, 84)],
     [(0, 1), (1, 2), (3, 1), (1, 4), (2, 5)]),
]
lines = bmesh.new()
for nodes, edges in CONST:
    for i, (yv, th) in enumerate(nodes):
        p, n = surf_cyl(yv, th)
        size = 0.030 if i % 3 == 0 else 0.021
        st = L.bm_star(4 if i % 2 else 5, size, size * 0.38, size * 0.35, 0.0)
        L.place(st, p + n * 0.003, L.frame(n, Z) @ Matrix.Rotation(random.uniform(-0.3, 0.3), 4, "Z"))
        L.merge_bm(glow, st)
        L.merge_bm(glow, L.place(L.bm_sphere(size * 0.32, 10, 5), p + n * 0.004))
    for a, b in edges:
        (ya, ta), (yb, tb) = nodes[a], nodes[b]
        seg = []
        for k in range(15):
            u = k / 14
            p, n = surf_cyl(ya + (yb - ya) * u, ta + (tb - ta) * u)
            seg.append(p + n * 0.0035)
        L.tube_bm(seg, 0.0032, 5, bm=lines)
L.merge_bm(glow, lines)
L.obj_from_bm("P027_Constellations", glow, M["starglow"], C_PIG)

fp, fn = from_head((0, -0.80, 0.62))
bm = L.bm_star(5, 0.062, 0.027, 0.024, 0.004)
L.place(bm, fp + fn * 0.004, L.frame(fn, Z))
L.obj_from_bm("P027_ForeheadStar", bm, M["starglow"], C_PIG, smooth=False)

# ------------------------------------------------------------------ 4. tiara
gold = bmesh.new()
pearls = bmesh.new()


def tiara_dir(phi_deg, e_deg):
    ph, e = math.radians(phi_deg), math.radians(e_deg)
    return Vector((math.sin(ph) * math.cos(e), -math.cos(ph) * math.cos(e), math.sin(e)))


def band_e(phi):
    return 66 - 9 * (abs(phi) / 62) ** 2


band_pts, band_n = [], []
for i in range(32):
    phi = -62 + 124 * i / 31
    p, n = from_head(tiara_dir(phi, band_e(phi)))
    band_pts.append(p + n * 0.012)
    band_n.append(n)
L.tube_bm(band_pts, 0.017, 10, aspect=0.42, normals=band_n, bm=gold)
for i in range(1, 31, 2):  # gold beads along the top edge
    p, n = band_pts[i], band_n[i]
    t = (band_pts[i + 1] - band_pts[i - 1]).normalized()
    up = t.cross(n)
    if up.z < 0:
        up = -up
    L.merge_bm(gold, L.place(L.bm_sphere(0.0058, 10, 5), p + up * 0.018 + n * 0.002))

# crest frame at phi = 0
c_mid = len(band_pts) // 2
C0 = (band_pts[c_mid - 1] + band_pts[c_mid]) / 2
n0 = (band_n[c_mid - 1] + band_n[c_mid]).normalized()
U = (Z - n0 * Z.dot(n0)).normalized()
U = (U * 0.25 + Z * 0.75).normalized()
FX = X.copy()
FW = FX.cross(U).normalized()        # crest facing (forward/up)
CREST_S = 1.25


def cp(x, h, f=0.0):
    return C0 + (FX * x + U * h + FW * f) * CREST_S


CREST = L.frame(FW, U)
# central star gem + gold frame
gem = L.bm_star(5, 0.050 * CREST_S, 0.023 * CREST_S, 0.024 * CREST_S, 0.016 * CREST_S)
L.place(gem, cp(0, 0.075, 0.006), CREST)
L.obj_from_bm("P027_TiaraStarGem", gem, M["gem"], C_ACC, smooth=False)
outline = []
for k in range(11):
    a = math.pi / 2 + math.pi * k / 5
    r = 0.060 if k % 2 == 0 else 0.030
    outline.append(cp(r * math.cos(a), 0.075 + r * math.sin(a), 0.0))
L.tube_bm(outline[:-1], 0.0045, 6, closed=True, bm=gold)
# filigree scrolls (mirrored)
SCROLLS = [
    [(0.010, 0.005), (0.040, 0.010), (0.070, 0.030), (0.080, 0.058), (0.066, 0.075), (0.050, 0.064), (0.056, 0.050)],
    [(0.030, 0.0), (0.085, 0.004), (0.122, 0.022), (0.130, 0.046), (0.116, 0.056), (0.104, 0.046)],
    [(0.060, 0.032), (0.090, 0.050), (0.098, 0.074), (0.090, 0.090)],
]
for sgn in (1, -1):
    for sc in SCROLLS:
        pts = [cp(sgn * x, h) for x, h in sc]
        pts = L.catmull(pts, 5)
        L.tube_bm(pts, [0.0042 * (1 - 0.45 * i / (len(pts) - 1)) for i in range(len(pts))], 6, bm=gold)
    # small star points
    for (x, h, sz) in ((0.094, 0.100, 0.019), (0.136, 0.064, 0.014)):
        L.tube_bm([cp(sgn * x * 0.92, h - 0.03), cp(sgn * x, h - sz * 0.6)], 0.0035, 6, bm=gold)
        sz *= CREST_S
        st = L.bm_star(5, sz, sz * 0.45, sz * 0.4, sz * 0.4)
        L.place(st, cp(sgn * x, h), CREST)
        L.merge_bm(gold, st)
# arch of pearls above the gem
for k in range(7):
    a = math.radians(20 + 140 * k / 6)
    L.merge_bm(pearls, L.place(L.bm_sphere((0.0075 if k % 3 else 0.0095) * CREST_S, 12, 6),
                               cp(0.088 * math.cos(a), 0.075 + 0.075 * math.sin(a), 0.0)))
# side star points standing on the band
for phi in (-44, -24, 24, 44):
    i = int(round((phi + 62) / 124 * 31))
    p, n = band_pts[i], band_n[i]
    up = (Z - n * Z.dot(n)).normalized()
    up = (up * 0.5 + Z * 0.5).normalized()
    top = p + up * 0.045
    L.tube_bm([p + up * 0.01, top - up * 0.012], 0.0035, 6, bm=gold)
    st = L.bm_star(5, 0.017, 0.0075, 0.007, 0.007)
    L.place(st, top, L.frame(n, up))
    L.merge_bm(gold, st)
    L.merge_bm(pearls, L.place(L.bm_sphere(0.0065, 10, 5), p + up * 0.022 + n * 0.004))


def surf_out(p, off):
    d = (p - HEAD_C).normalized()
    q, n = from_head(d)
    return q + n * off, n


# pearl swags + teardrops hanging over the forehead/sides
for (pa, pb) in ((-14, -46), (14, 46)):
    A = band_pts[int(round((pa + 62) / 124 * 31))]
    B = band_pts[int(round((pb + 62) / 124 * 31))]
    length = (B - A).length * 1.2
    nb = max(6, int(length / 0.017))
    mid = None
    for k in range(nb + 1):
        u = k / nb
        p = A.lerp(B, u) - Z * 0.045 * math.sin(math.pi * u)
        q, n = surf_out(p, 0.010)
        L.merge_bm(pearls, L.place(L.bm_sphere(0.0072, 10, 5), q))
        if k == nb // 2:
            mid = (q, n)
    q, n = mid
    down = (-Z - n * (-Z).dot(n)).normalized()
    for off, r in ((0.017, 0.0045), (0.029, 0.0045)):
        L.merge_bm(gold, L.place(L.bm_sphere(r, 8, 4), q + down * off + n * 0.004))
    drop = L.bm_ellipsoid((0.011, 0.018, 0.011), 16, 10)
    for v in drop.verts:  # teardrop: pinch the top
        if v.co.y > 0:
            k_ = v.co.y / 0.018
            v.co.x *= (1 - 0.75 * k_ ** 1.5)
            v.co.z *= (1 - 0.75 * k_ ** 1.5)
    L.place(drop, q + down * 0.052 + n * 0.012, L.frame(n, -down))
    L.merge_bm(pearls, drop)

# crescent moon charm hanging at the centre of the band (symmetric, under the star gem)
pe, ne = C0 - U * 0.006, n0
down = (-Z - ne * (-Z).dot(ne)).normalized()
L.tube_bm([pe + down * 0.01, pe + down * 0.032], 0.0025, 5, bm=gold)
moon = L.bm_prism(L.crescent_poly(0.028), 0.009)
face_ = (ne * 0.35 - Y).normalized()
L.place(moon, pe + down * 0.060 + ne * 0.012, L.frame(face_, -down) @ Matrix.Rotation(math.radians(-30), 4, "Z"))
L.merge_bm(gold, moon)
L.obj_from_bm("P027_TiaraGold", gold, M["gold"], C_ACC)
L.obj_from_bm("P027_TiaraPearls", pearls, M["pearl"], C_ACC)

# ------------------------------------------------------------------ 5. lace collar + pearls + pendant
NC = Vector((0, -0.22, 0.62))
NN = Vector((0, -0.84, 0.54)).normalized()      # neck axis (toward head)
DD = NN.cross(X).normalized()                    # in-plane "up-back"
SEG = 120
ring_p, ring_n = [], []
for i in range(SEG):
    a = 2 * math.pi * i / SEG
    d = X * math.cos(a) + DD * math.sin(a)
    p, n = hit(NC, d)
    ring_p.append(p)
    ring_n.append(n)


def ruffle(name, mat, width, flare, shift, waves, amp, rows=7, lift=0.008):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    grid = []
    for r in range(rows):
        v = r / (rows - 1)
        row = []
        for i in range(SEG):
            a = 2 * math.pi * i / SEG
            p, n = ring_p[i], ring_n[i]
            o = (n + (-NN) * flare).normalized()
            w = width * (1 + 0.10 * math.cos(a * waves * 2))
            wave = amp * math.sin(a * waves) * (v ** 1.2)
            row.append(bm.verts.new(p + n * lift + NN * shift + o * (w * v) + NN * wave))
        grid.append(row)
    for r in range(rows - 1):
        for i in range(SEG):
            i2 = (i + 1) % SEG
            f = bm.faces.new((grid[r][i], grid[r][i2], grid[r + 1][i2], grid[r + 1][i]))
            for l_, (uu, vv) in zip(f.loops, ((i, r), (i + 1, r), (i + 1, r + 1), (i, r + 1))):
                l_[uvl].uv = (uu / SEG, vv / (rows - 1))
    ob = L.obj_from_bm(name, bm, mat, C_ACC)
    sol = ob.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.003
    sol.offset = 0
    return ob


ruffle("P027_CollarLace_Pearl", M["lace_w"], 0.105, 0.55, -0.010, 13, 0.020)
ruffle("P027_CollarLace_Lavender", M["lace_l"], 0.072, 0.35, 0.012, 11, 0.016, lift=0.014)

# pearl strand + crescent pendant
strand = bmesh.new()
for i in range(0, SEG, 2):
    p, n = ring_p[i], ring_n[i]
    o = (n + (-NN) * 0.35).normalized()
    L.merge_bm(strand, L.place(L.bm_sphere(0.0105, 12, 6), p + n * 0.02 + NN * 0.024 + o * 0.012))
low = min(range(SEG), key=lambda i: ring_p[i].z)
p, n = ring_p[low], ring_n[low]
bail = p + n * 0.032 + NN * 0.026
pend_n = (n * 0.6 - Y * 0.8).normalized()
pend_dn = (-Z - pend_n * (-Z).dot(pend_n)).normalized()
L.obj_from_bm("P027_CollarPearls", strand, M["pearl"], C_ACC)
pg = bmesh.new()
L.tube_bm([bail, bail + pend_dn * 0.022], 0.0032, 6, bm=pg)
L.merge_bm(pg, L.place(L.bm_sphere(0.008, 10, 5), bail))
moon = L.bm_prism(L.crescent_poly(0.050, 0.80, 0.40), 0.012)
pc = bail + pend_dn * 0.068 + pend_n * 0.006
L.place(moon, pc, L.frame(pend_n, -pend_dn) @ Matrix.Rotation(math.radians(-90 + 25), 4, "Z"))
L.merge_bm(pg, moon)
st = L.bm_star(5, 0.016, 0.007, 0.006, 0.006)
L.place(st, pc + pend_dn * 0.004 + L.frame(pend_n, -pend_dn).col[0].xyz * 0.016 + pend_n * 0.004,
        L.frame(pend_n, -pend_dn))
L.merge_bm(pg, st)
L.obj_from_bm("P027_CollarPendant", pg, M["gold"], C_ACC)

# ------------------------------------------------------------------ 6. hoof cuffs
cuff = bmesh.new()
for lx, ly in SK["legs"]:
    for s in (1, -1):
        cx_, cy_ = s * lx, ly
        zc = 0.072
        rs = []
        for k in range(16):
            a = 2 * math.pi * k / 16
            p, _ = hit((cx_, cy_, zc), (math.cos(a), math.sin(a), 0))
            rs.append((p - Vector((cx_, cy_, zc))).length)
        r = sum(rs) / len(rs) + 0.007
        ring = [Vector((cx_ + r * math.cos(2 * math.pi * k / 40), cy_ + r * math.sin(2 * math.pi * k / 40), zc))
                for k in range(40)]
        L.tube_bm(ring, 0.020, 10, closed=True, aspect=0.45,
                  normals=[(q - Vector((cx_, cy_, zc))).normalized() for q in ring], bm=cuff)
        for zz in (zc - 0.021, zc + 0.021):
            ring2 = [Vector((cx_ + (r + 0.002) * math.cos(2 * math.pi * k / 40),
                             cy_ + (r + 0.002) * math.sin(2 * math.pi * k / 40), zz)) for k in range(40)]
            L.tube_bm(ring2, 0.0035, 6, closed=True, bm=cuff)
        for k in range(5):
            a = 2 * math.pi * k / 5 + (0.3 if s > 0 else -0.3)
            nrm = Vector((math.cos(a), math.sin(a), 0))
            st = L.bm_star(5, 0.017, 0.0075, 0.006, 0.0)
            L.place(st, Vector((cx_, cy_, zc)) + nrm * (r + 0.009), L.frame(nrm, Z))
            L.merge_bm(cuff, st)
L.obj_from_bm("P027_HoofCuffs", cuff, M["gold"], C_ACC)

# ------------------------------------------------------------------ 7. pig root (idle breathing)
root = L.link(bpy.data.objects.new("P027_Pig_Root", None), C_PIG)
root.empty_display_type = "PLAIN_AXES"
for c in (C_PIG, C_ACC):
    for ob in c.objects:
        if ob is not root:
            ob.parent = root
            ob.matrix_parent_inverse = Matrix.Identity(4)
for f, sz in ((1, 1.0), (61, 1.018), (121, 1.0)):
    root.scale = (1.0 + (sz - 1) * 0.4, 1.0, sz)
    root.keyframe_insert("scale", frame=f)

# ------------------------------------------------------------------ 8. VFX aura
exec(open(os.path.join(HERE, "p027_vfx.py"), encoding="utf-8").read())

# ------------------------------------------------------------------ 9. stage (world, lights, ground)
exec(open(os.path.join(HERE, "p027_stage.py"), encoding="utf-8").read())

bpy.data.collections.remove(C_TMP)
os.makedirs(os.path.dirname(SAVE), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=SAVE)
stats = {}
dg = bpy.context.evaluated_depsgraph_get()
for c in (C_PIG, C_ACC, C_VFX):
    tris = 0
    for ob in c.all_objects:
        if ob.type == "MESH":
            me = ob.evaluated_get(dg).to_mesh()
            me.calc_loop_triangles()
            tris += len(me.loop_triangles)
            ob.evaluated_get(dg).to_mesh_clear()
    stats[c.name] = (len(c.all_objects), tris)
print("P027_BUILD_OK", SAVE, stats, "skin dims", tuple(round(v, 3) for v in skin.dimensions))
