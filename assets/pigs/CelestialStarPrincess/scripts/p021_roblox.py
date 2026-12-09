"""P021 Celestial Star Princess Pig (built as P027) -> Roblox skinned rig + farm clips + aura meshes.

blender -b P027_CelestialStarPrincess_Game.blend --python-exit-code 1 -P scripts/p021_roblox.py
(headless; never saves the .blend)

Same export convention as P030 (proven in game):
  * flat rig: every bone is a child of Root, rest rotation = identity (translation only)
  * the Roblox GLB importer gives Root the rotation (x,y,z)->(-x,z,y), so every bone-local frame keeps
    Blender axes and a Blender-space delta (studs) is the Roblox Bone.Transform as is
  * pig head at Blender -Y faces Roblox -Z, feet at y = 0
Outputs in roblox/: P021_CelestialPig.glb, P021_AnimPoses.json, P021_Export.json
Farm clip names follow ImportedPigSkin (01_Idle, 02_Walk, 03_Run, 04_Eat, 05_Sleep, 06_HappyJump).
Aura bones (Aura_*) are not keyed: ImportedPigSkin spins them at runtime (axes in P021_Export.json).
"""
import bpy, bmesh, json, math, os, random, sys
from mathutils import Matrix, Vector, Quaternion, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "roblox")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, HERE)
import p027_lib as L

random.seed(21)
SCALE = 2.65          # metres -> studs: adult length ~3.95 studs, height ~3.1 (same as Pink Pig) at BodyScale 1
FPS = 30
AURA_C = Vector((0.0, -0.05, 0.80))

# ------------------------------------------------------------------ bone layout (Blender metres)
HEADS = {
    "Body": Vector((0, 0.10, 0.45)),
    "Head": Vector((0, -0.22, 0.70)),
    "Ear_L": Vector((0.20, -0.44, 1.08)),
    "Ear_R": Vector((-0.20, -0.44, 1.08)),
    "Tail": Vector((0, 0.46, 0.78)),
    "Leg_FL": Vector((0.205, -0.20, 0.27)),
    "Leg_FR": Vector((-0.205, -0.20, 0.27)),
    "Leg_BL": Vector((0.205, 0.38, 0.27)),
    "Leg_BR": Vector((-0.205, 0.38, 0.27)),
}
PARENT = {"Body": None, "Head": "Body", "Ear_L": "Head", "Ear_R": "Head", "Tail": "Body",
          "Leg_FL": "Body", "Leg_FR": "Body", "Leg_BL": "Body", "Leg_BR": "Body"}
PIG_BONES = list(HEADS)

RINGS = [  # name, radius, tilt (deg), tube r, gold?, spin dir, planets [(angle, size, kind)]
    ("A", 1.05, (24, 12, 0), 0.0095, True, 1, [(0.4, 0.075, "swirl"), (3.3, 0.068, "star")]),
    ("B", 0.98, (54, 4, 38), 0.0085, True, -1, [(1.7, 0.070, "swirl"), (4.6, 0.060, "dust")]),
    ("C", 1.02, (52, -10, -52), 0.0085, True, 1, [(2.6, 0.072, "swirl")]),
    ("D", 1.30, (9, -6, 0), 0.0045, False, -1, [(5.4, 0.058, "star")]),
]
CLUSTERS = [
    ((0.95, 0.55, 0.95), 0.55, [(-0.30, 0.10), (-0.05, 0.28), (0.18, 0.05), (0.40, 0.20), (0.22, -0.22)],
     [(0, 1), (1, 2), (2, 3), (2, 4)], 30),
    ((-1.20, -0.30, -0.55), 0.45, [(-0.25, -0.15), (0.0, 0.05), (0.25, -0.05), (0.38, 0.22)],
     [(0, 1), (1, 2), (2, 3)], -40),
    ((-1.05, 0.70, 0.75), 0.40, [(-0.2, 0.0), (0.0, 0.18), (0.2, 0.02), (0.05, -0.18)],
     [(0, 1), (1, 2), (2, 3), (3, 0)], -20),
    ((1.25, -0.65, -0.35), 0.38, [(-0.22, 0.1), (0.0, -0.05), (0.24, 0.12)], [(0, 1), (1, 2)], 50),
]
AURA_HEADS = {"Aura_Ring_" + r[0]: AURA_C.copy() for r in RINGS}
AURA_HEADS["Aura_Stars"] = AURA_C.copy()
for i, c in enumerate(CLUSTERS):
    AURA_HEADS["Aura_Const_%d" % i] = AURA_C + Vector(c[0])
AURA_HEADS["Aura_Ground"] = Vector((0, 0, 0.0))
ALL_HEADS = dict(HEADS, **AURA_HEADS)


def smooth(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def head_inside(p):
    return (p.x / 0.34) ** 2 + ((p.y + 0.40) / 0.30) ** 2 + ((p.z - 0.80) / 0.32) ** 2


def pig_weights(p, part):
    w = {}
    if part == "Tiara":
        return {"Head": 1.0}
    legs = {"Leg_FL": (0.205, -0.20), "Leg_FR": (-0.205, -0.20), "Leg_BL": (0.205, 0.38), "Leg_BR": (-0.205, 0.38)}
    if part == "Cuffs":
        n = min(legs, key=lambda k: math.hypot(p.x - legs[k][0], p.y - legs[k][1]))
        return {n: 1.0}
    for n, (lx, ly) in legs.items():
        d = math.hypot(p.x - lx, p.y - ly)
        wl = smooth(0.33, 0.21, p.z) * smooth(0.18, 0.12, d)
        if wl > 0:
            w[n] = wl
    wh = smooth(-0.13, -0.30, p.y) * smooth(0.30, 0.44, p.z)
    if part == "Collar":
        wh *= 0.35
    for side, sx in (("Ear_L", 1), ("Ear_R", -1)):
        if p.x * sx > 0.10 and p.z > 0.95 and head_inside(p) > 1.03:
            r = (p - HEADS[side]).length
            we = smooth(0.02, 0.08, r)
            if we > 0:
                w[side] = we
                wh *= (1 - we)
    wt = smooth(0.44, 0.50, p.y) * smooth(0.66, 0.72, p.z)
    if wt > 0:
        w["Tail"] = wt
    if wh > 0:
        w["Head"] = wh
    s = sum(w.values())
    if s > 1:
        w = {k: v / s for k, v in w.items()}
        s = 1.0
    if s < 1:
        w["Body"] = w.get("Body", 0) + (1 - s)
    return w


# ------------------------------------------------------------------ export rig
sc = bpy.context.scene
coll = bpy.data.collections.new("P021_EXPORT")
sc.collection.children.link(coll)
ad_ = bpy.data.armatures.new("P021_Rig")
rig = bpy.data.objects.new("P021_Rig", ad_)
coll.objects.link(rig)
for o in bpy.context.view_layer.objects:
    o.select_set(False)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
root = ad_.edit_bones.new("Root")
root.head, root.tail = (0, 0, 0), (0, 0.3 * SCALE, 0)
for name, h in ALL_HEADS.items():
    eb = ad_.edit_bones.new(name)
    eb.head = h * SCALE
    eb.tail = h * SCALE + Vector((0, 0.15, 0))
    eb.roll = 0.0
    eb.parent = root
    eb.use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")
assert all(abs(bn.matrix_local.to_quaternion().w) > 0.99999 for bn in ad_.bones), "rest rotation not identity"

meshes = {}


def finish_mesh(name, me, groups_w, mat_name):
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    vg = {}
    for vi, wd in enumerate(groups_w):
        for b, wt in wd.items():
            if b not in vg:
                vg[b] = ob.vertex_groups.new(name=b)
            vg[b].add([vi], wt, "REPLACE")
    ob.parent = rig
    md = ob.modifiers.new("Armature", "ARMATURE")
    md.object = rig
    me.materials.clear()
    me.materials.append(bpy.data.materials.new(mat_name))
    meshes[name] = ob
    return ob


# pig game meshes (copy, apply world matrix, scale to studs)
PARTS = {"Body": "P027_Game_Body", "Glow": "P027_Game_Glow", "Tiara": "P027_Game_Tiara",
         "Collar": "P027_Game_Collar", "Cuffs": "P027_Game_Cuffs"}
for part, src in PARTS.items():
    so = bpy.data.objects[src]
    me = so.data.copy()
    me.name = "P021_" + part
    me.transform(so.matrix_world)
    gw = [pig_weights(v.co, part) for v in me.vertices]
    me.transform(Matrix.Scale(SCALE, 4))
    finish_mesh("P021_" + part, me, gw, "M_P021_" + part)

# ------------------------------------------------------------------ aura meshes (built per bone, Blender metres)
chunks = {k: [] for k in ("AuraGold", "AuraHalo", "AuraLav", "AuraGlass", "AuraGround")}


def ring_pts(R, n):
    return [Vector((R * math.cos(2 * math.pi * k / n), R * math.sin(2 * math.pi * k / n), 0)) for k in range(n)]


def octa(r):
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in ((r, 0, 0), (-r, 0, 0), (0, r, 0), (0, -r, 0), (0, 0, r), (0, 0, -r))]
    for a, b, c in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)):
        bm.faces.new((vs[a], vs[b], vs[c]))
    return bm


def add(kind, bm, bone, M=None):
    if M is not None:
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    chunks[kind].append(([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], bone))
    bm.free()


AXES = {}
for name, R, tilt, tr, gold, turns, planets in RINGS:
    bone = "Aura_Ring_" + name
    Mt = Matrix.Translation(AURA_C) @ Euler(tuple(math.radians(a) for a in tilt)).to_matrix().to_4x4()
    AXES[bone] = {"axis": list((Mt.to_3x3() @ Vector((0, 0, 1))).normalized()), "turns": turns}
    add("AuraGold" if gold else "AuraLav", L.tube_bm(ring_pts(R, 96), tr * 1.25, 6, closed=True), bone, Mt)
    add("AuraHalo", L.tube_bm(ring_pts(R, 64), tr * 3.6, 6, closed=True), bone, Mt)
    nd = 70 if gold else 40
    for k in range(nd):
        if planets and random.random() < 0.6:
            a = random.choice(planets)[0] - abs(random.gauss(0, 0.55)) * turns
        else:
            a = random.uniform(0, 2 * math.pi)
        rr = R + random.gauss(0, 0.028)
        p = Vector((rr * math.cos(a), rr * math.sin(a), random.gauss(0, 0.02)))
        add("AuraGold" if gold else "AuraLav", L.place(octa(random.uniform(0.005, 0.011)), p), bone, Mt)
    for ang, size, kind in planets:
        size *= 1.35
        pc = Vector((R * math.cos(ang), R * math.sin(ang), 0))
        add("AuraGlass", L.place(L.bm_sphere(size, 16, 8), pc), bone, Mt)
        if kind == "star":
            add("AuraGold", L.place(L.bm_star(5, size * 0.55, size * 0.25, size * 0.2, size * 0.2), pc,
                                    Matrix.Rotation(math.radians(90), 4, "X")), bone, Mt)
        elif kind == "swirl":
            pts = []
            for k in range(30):
                t = k / 29
                a = t * 2 * math.pi * 1.6
                r = size * 0.62 * (1 - 0.6 * t)
                pts.append(Vector((r * math.cos(a), r * math.sin(a), size * 0.35 * (t - 0.5))))
            add("AuraGold", L.place(L.tube_bm(pts, size * 0.08, 5), pc, Matrix.Rotation(math.radians(70), 4, "X")),
                bone, Mt)
        else:
            for k in range(10):
                v = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
                add("AuraGold", L.place(octa(size * random.uniform(0.06, 0.1)), pc + v * size * random.uniform(0.2, 0.6)),
                    bone, Mt)

# floating stars (slow orbit around the pig)
AXES["Aura_Stars"] = {"axis": [0, 0, 1], "turns": 1}
for i in range(9):
    a = 2 * math.pi * i / 9 + random.uniform(-0.25, 0.25)
    r = random.uniform(1.15, 1.45)
    s = random.uniform(0.032, 0.055)
    p = AURA_C + Vector((r * math.cos(a), r * math.sin(a), random.uniform(-0.45, 0.85)))
    add("AuraGold", L.bm_star(5 if i % 3 else 4, s, s * 0.46, s * 0.4, s * 0.4), "Aura_Stars",
        Matrix.Translation(p) @ Matrix.Rotation(a + math.pi / 2, 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X"))

# constellations (bob)
for ci, (c, scl, nodes, edges, yaw) in enumerate(CLUSTERS):
    bone = "Aura_Const_%d" % ci
    Mc = Matrix.Translation(AURA_C + Vector(c)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    pts = [Vector((x * scl, 0, z * scl)) for x, z in nodes]
    for a, b in edges:
        add("AuraGold", L.tube_bm([pts[a], pts[b]], 0.0045, 4), bone, Mc)
    for k, p in enumerate(pts):
        s = 0.038 if k % 2 == 0 else 0.027
        add("AuraGold", L.place(L.bm_star(5 if k % 3 else 4, s, s * 0.45, s * 0.35, s * 0.35), p,
                                Matrix.Rotation(math.radians(90), 4, "X")), bone, Mc)


# ground magic circle (flat, faces up)
def flat_line(pts, w):
    b = bmesh.new()
    N = len(pts)
    Lv, Rv = [], []
    for i, p in enumerate(pts):
        t = (pts[(i + 1) % N] - pts[i - 1]).normalized()
        s = Vector((-t.y, t.x, 0))
        Lv.append(b.verts.new(p + s * w / 2))
        Rv.append(b.verts.new(p - s * w / 2))
    for i in range(N):
        j = (i + 1) % N
        b.faces.new((Lv[i], Rv[i], Rv[j], Lv[j]))
    return b


AXES["Aura_Ground"] = {"axis": [0, 0, 1], "turns": 1}
Mg = Matrix.Translation((0, 0, 0.012))
for r, w in ((1.12, 0.03), (1.05, 0.010), (0.97, 0.014), (0.62, 0.010), (0.56, 0.016)):
    add("AuraGround", flat_line(ring_pts(r, 96), w), "Aura_Ground", Mg)
star_pts = [Vector((0.97 * math.cos(math.pi / 2 + 4 * math.pi * k / 5),
                    0.97 * math.sin(math.pi / 2 + 4 * math.pi * k / 5), 0)) for k in range(5)]
add("AuraGround", flat_line(star_pts, 0.013), "Aura_Ground", Mg)
for k in range(16):
    a = 2 * math.pi * k / 16
    add("AuraGround", L.place(L.bm_star(4 if k % 2 else 5, 0.03, 0.011, 0.0, 0.0),
                              Vector((1.085 * math.cos(a), 1.085 * math.sin(a), 0.001)),
                              Matrix.Rotation(a - math.pi / 2, 4, "Z")), "Aura_Ground", Mg)

for kind, lst in chunks.items():
    verts, faces, gw = [], [], []
    for vs, fs, bone in lst:
        o = len(verts)
        verts += [v * SCALE for v in vs]
        faces += [[i + o for i in f] for f in fs]
        gw += [{bone: 1.0}] * len(vs)
    me = bpy.data.meshes.new("P021_" + kind)
    me.from_pydata(verts, [], faces)
    me.update()
    if kind == "AuraGround":   # make sure every face points up
        for p in me.polygons:
            if p.normal.z < 0:
                p.flip()
    me.uv_layers.new(name="UVMap")
    finish_mesh("P021_" + kind, me, gw, "M_P021_" + kind)

# ------------------------------------------------------------------ clips
R = lambda x=0, y=0, z=0: Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix().to_4x4()


def pose_idle(t, T):
    w = 2 * math.pi * t / T
    return {"Body": (Vector((0, 0, 0.010 * math.sin(w))), R(0, 1.2 * math.sin(w), 0)),
            "Head": (Vector(), R(3 * math.sin(w + 0.8), 0, 4 * math.sin(w * 0.5))),
            "Ear_L": (Vector(), R(8 * math.sin(w + 1.6), 0, 0)),
            "Ear_R": (Vector(), R(8 * math.sin(w + 2.2), 0, 0)),
            "Tail": (Vector(), R(0, 0, 25 * math.sin(2 * w)))}


def pose_walk(t, T, amp=28, bob=0.022, head=4):
    w = 2 * math.pi * t / T
    s = math.sin(w)
    d = {"Body": (Vector((0, 0, bob * abs(math.sin(w)))), R(0, 3 * s, 0)),
         "Head": (Vector(), R(head * math.sin(2 * w), 0, 2 * s)),
         "Ear_L": (Vector(), R(10 * math.sin(2 * w + 0.6), 0, 0)),
         "Ear_R": (Vector(), R(10 * math.sin(2 * w + 0.9), 0, 0)),
         "Tail": (Vector(), R(0, 0, 20 * math.sin(2 * w)))}
    for n, sg in (("Leg_FL", 1), ("Leg_BR", 1), ("Leg_FR", -1), ("Leg_BL", -1)):
        d[n] = (Vector(), R(amp * s * sg, 0, 0))
    return d


def pose_run(t, T):
    d = pose_walk(t, T, amp=42, bob=0.05, head=6)
    w = 2 * math.pi * t / T
    d["Body"] = (d["Body"][0], R(-4 + 3 * math.sin(2 * w), 0, 0))
    return d


def pose_eat(t, T):
    w = 2 * math.pi * t / T
    return {"Body": (Vector((0, 0, -0.01)), R(4, 0, 0)),
            "Head": (Vector(), R(26 + 6 * math.sin(4 * w), 0, 3 * math.sin(w))),
            "Ear_L": (Vector(), R(10 + 6 * math.sin(4 * w + 0.5), 0, 0)),
            "Ear_R": (Vector(), R(10 + 6 * math.sin(4 * w + 0.8), 0, 0)),
            "Tail": (Vector(), R(0, 0, 30 * math.sin(2 * w)))}


def pose_sleep(t, T):
    w = 2 * math.pi * t / T
    d = {"Body": (Vector((0, 0, -0.12 + 0.008 * math.sin(w))), R(0, 0, 0)),
         "Head": (Vector((0, 0, -0.02)), R(14 + 1.5 * math.sin(w), 0, 6)),
         "Ear_L": (Vector(), R(14, 0, 0)), "Ear_R": (Vector(), R(14, 0, 0)),
         "Tail": (Vector(), R(0, 0, 4 * math.sin(w)))}
    for n, sg in (("Leg_FL", -1), ("Leg_FR", -1), ("Leg_BL", 1), ("Leg_BR", 1)):
        d[n] = (Vector(), R(75 * sg, 0, 0))
    return d


def pose_jump(t, T):
    u = t / T
    h = 0.28 * max(0.0, math.sin(math.pi * min(1.0, u / 0.7)))
    squash = math.sin(math.pi * min(1.0, u / 0.7))
    w = 2 * math.pi * u
    d = {"Body": (Vector((0, 0, h)), R(-6 * squash, 0, 0)),
         "Head": (Vector(), R(-10 * squash, 0, 0)),
         "Ear_L": (Vector(), R(-18 * squash + 6 * math.sin(3 * w), 0, 0)),
         "Ear_R": (Vector(), R(-18 * squash + 6 * math.sin(3 * w + 0.4), 0, 0)),
         "Tail": (Vector(), R(0, 0, 35 * math.sin(4 * w)))}
    for n, sg in (("Leg_FL", -1), ("Leg_FR", -1), ("Leg_BL", 1), ("Leg_BR", 1)):
        d[n] = (Vector(), R(30 * sg * squash, 0, 0))
    return d


CLIPS = [("01_Idle", pose_idle, 2.0, True), ("02_Walk", pose_walk, 0.8, True), ("03_Run", pose_run, 0.5, True),
         ("04_Eat", pose_eat, 2.0, True), ("05_Sleep", pose_sleep, 3.0, True), ("06_HappyJump", pose_jump, 1.0, False)]


def world_deltas(local):
    W = {}
    for b in PIG_BONES:
        loc, rot = local.get(b, (Vector(), Matrix.Identity(4)))
        h = HEADS[b]
        Mloc = Matrix.Translation(loc) @ Matrix.Translation(h) @ rot @ Matrix.Translation(-h)
        par = PARENT[b]
        W[b] = (W[par] @ Mloc) if par else Mloc
    return W


clips = {}
for cname, fn, T, loop in CLIPS:
    n = int(round(T * FPS))
    frames = []
    for f in range(n + 1):
        t = f / FPS
        W = world_deltas(fn(t, T))
        pd = {}
        for b in PIG_BONES:
            h = HEADS[b]
            D = Matrix.Translation(-h) @ W[b] @ Matrix.Translation(h)
            loc = D.translation * SCALE
            q = D.to_quaternion()
            if q.w < 0:
                q = -q
            pd[b] = [round(loc.x, 4), round(loc.y, 4), round(loc.z, 4),
                     round(q.x, 5), round(q.y, 5), round(q.z, 5), round(q.w, 5)]
        frames.append({"t": round(t, 4), "p": pd})
    clips[cname] = {"length": round(n / FPS, 4), "loop": loop, "frames": frames}
    print("CLIP", cname, len(frames))

json.dump({"fps": FPS, "bones": PIG_BONES, "clips": clips}, open(os.path.join(OUT, "P021_AnimPoses.json"), "w"),
          separators=(",", ":"))

# ------------------------------------------------------------------ GLB
for o in bpy.context.view_layer.objects:
    o.select_set(False)
rig.select_set(True)
for o in meshes.values():
    o.select_set(True)
bpy.context.view_layer.objects.active = rig
glb = os.path.join(OUT, "P021_CelestialPig.glb")
bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_format="GLB", export_yup=True, export_apply=False,
                          export_texcoords=True, export_normals=True, export_tangents=False, export_materials="EXPORT",
                          export_animations=False, export_skins=True, export_all_influences=False,
                          export_def_bones=False, export_extras=False, export_cameras=False, export_lights=False)
tris = {}
for k, o in meshes.items():
    o.data.calc_loop_triangles()
    tris[k] = len(o.data.loop_triangles)
mn = [min(v.co[i] for v in meshes["P021_Body"].data.vertices) for i in range(3)]
mx = [max(v.co[i] for v in meshes["P021_Body"].data.vertices) for i in range(3)]
info = {"scale_studs_per_m": SCALE, "tris": tris, "tris_total": sum(tris.values()), "bones": list(ALL_HEADS),
        "aura_axes": AXES, "aura_center_studs": list(AURA_C * SCALE),
        "bone_heads_studs": {k: [round(c, 4) for c in v * SCALE] for k, v in ALL_HEADS.items()},
        "body_bounds_studs": [mn, mx], "glb_bytes": os.path.getsize(glb)}
json.dump(info, open(os.path.join(OUT, "P021_Export.json"), "w"), indent=1)
print("P021_EXPORT_OK", json.dumps(tris), info["tris_total"], info["glb_bytes"])
