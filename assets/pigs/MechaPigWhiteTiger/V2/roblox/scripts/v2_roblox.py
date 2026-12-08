"""P030 Roblox export (headless, never saves the master .blend):
  blender -b Mecha_Pig_White_Tiger_Transformer_V2.blend -y -P scripts/v2_roblox.py

Roblox bones cannot scale, so the few parts that the rig scales between the forms are split out:
  P030_Shared    every part whose size is (almost) the same in both forms (head parts baked at the mean scale)
  P030_PigOnly   parts shown only in pig form (rump cap) + pig-size copies of saddles and ear tips
  P030_TigerOnly parts shown only in tiger form (withers hump, rear rump plate) + tiger-size saddles / ear tips
The runtime cross-fades PigOnly/TigerOnly at the middle of the transformation (hidden by the energy burst).

Export rig: flat, every bone a child of Root, every bone's rest rotation = identity (only a translation). The
Roblox importer gives Root the rotation (x, y, z) -> (-x, z, y), so every bone-local frame keeps Blender axes and a
Blender-space delta is the Roblox Bone.Transform as is (checked on the imported asset).
Outputs in V2/roblox: P030_MechaTigerV2.glb, P030_AnimPoses.json, P030_Points.json, P030_Export.json"""
import bpy, bmesh, json, math, os
from mathutils import Matrix, Vector

V2 = r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2"
OUT = os.path.join(V2, "roblox")
os.makedirs(OUT, exist_ok=True)
SCALE = 3.5                                                 # metres -> studs (same as P026)
M_CONV = Matrix.Scale(SCALE, 4)     # Roblox import maps Blender (x, y, z) -> RootPart (-x, z, y): head (-Y) faces -Z
C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
CI = C.inverted()
FPS = 30
CLIPS = [("PIG_IDLE", "Pig_Idle", True), ("PIG_WALK", "Pig_Walk", True), ("PIG_RUN", "Pig_Run", True),
         ("PIG_JUMP", "Pig_Jump", False), ("TRANSFORM_PIG_TO_TIGER", "Transform_Pig_To_Tiger", False),
         ("TIGER_IDLE", "Tiger_Idle", True), ("TIGER_WALK", "Tiger_Walk", True), ("TIGER_RUN", "Tiger_Run", True),
         ("TIGER_SPRINT", "Tiger_Sprint", True), ("TIGER_ROAR", "Tiger_Roar", False),
         ("TIGER_JUMP", "Tiger_Jump", False), ("TRANSFORM_TIGER_TO_PIG", "Transform_Tiger_To_Pig", False)]

arm = bpy.data.objects["ARM_Mecha_Pig_WhiteTiger"]
go = bpy.data.objects["SM_MechaPigWhiteTiger_Game"]
sc = bpy.context.scene
ad = arm.animation_data or arm.animation_data_create()
PROPS = ["TransformAmount", "EnergyPulse", "RunTrail", "Shockwave"]


def rigid(m):
    loc, rot, _ = m.decompose()
    return Matrix.Translation(loc) @ rot.to_matrix().to_4x4()


def evaluate():
    arm.update_tag()
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    return arm.evaluated_get(dg)


def set_form(ta):
    ad.action = None
    for pb in arm.pose.bones:
        if not pb.name.startswith("MCH_"):
            pb.location = (0, 0, 0)
            pb.rotation_euler = (0, 0, 0)
            pb.rotation_quaternion = (1, 0, 0, 0)
    for p in PROPS:
        arm.pose.bones["Root_CTRL"][p] = 0.0
    arm.pose.bones["Root_CTRL"]["TransformAmount"] = ta
    sc.frame_set(1)
    return evaluate()


def bone_world(ev, b):
    """full (scaled) conv-space matrix of a source bone"""
    return M_CONV @ arm.matrix_world @ ev.pose.bones[b].matrix


# ------------------------------------------------------------------ source data
me = go.data
gname = {vg.index: vg.name for vg in go.vertex_groups}
vbone = [gname[max(v.groups, key=lambda g: g.weight).group] for v in me.vertices]
bones_used = sorted(set(vbone))
ev = set_form(0.0)
WP = {b: bone_world(ev, b) for b in bones_used}
ev = set_form(1.0)
WT = {b: bone_world(ev, b) for b in bones_used}


def uscale(m):
    s = m.to_scale()
    return s


# classify
plan = {}                    # source bone -> list of (export bone name, mesh, ref 'P'/'T', k uniform rescale)
for b in bones_used:
    sp, st = uscale(WP[b]) / SCALE, uscale(WT[b]) / SCALE
    msp, mst = min(sp), min(st)
    if mst < 0.6 and msp >= 0.6:
        plan[b] = [(b, "P030_PigOnly", "P", 1.0)]
    elif msp < 0.6 and mst >= 0.6:
        plan[b] = [(b, "P030_TigerOnly", "T", 1.0)]
    else:
        uni_p = max(sp) - min(sp) < 1e-3
        uni_t = max(st) - min(st) < 1e-3
        r = max(abs(sp[i] / st[i] - 1) for i in range(3))
        if r < 0.005:
            plan[b] = [(b, "P030_Shared", "P", 1.0)]
        elif uni_p and uni_t and r < 0.06:
            plan[b] = [(b, "P030_Shared", "P", math.sqrt(sp[0] * st[0]) / sp[0])]
        else:
            plan[b] = [(b, "P030_PigOnly", "P", 1.0), (b + "_T", "P030_TigerOnly", "T", 1.0)]

# ------------------------------------------------------------------ export armature
coll = bpy.data.collections.new("P030_EXPORT")
sc.collection.children.link(coll)
ad_ = bpy.data.armatures.new("P030_Rig")
rig = bpy.data.objects.new("P030_Rig", ad_)
coll.objects.link(rig)
for o in bpy.context.view_layer.objects:
    o.select_set(False)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
root = ad_.edit_bones.new("Root")
root.head, root.tail = (0, 0, 0), (0, 0.3, 0)
HEAD = {}
REF = {}
SRC = {}
for b, items in plan.items():
    for name, mesh, ref, k in items:
        W = WP[b] if ref == "P" else WT[b]
        h = W.translation.copy()
        eb = ad_.edit_bones.new(name)
        eb.head = h
        eb.tail = h + Vector((0, 0.15, 0))
        eb.roll = 0.0
        eb.parent = root
        eb.use_connect = False
        HEAD[name], REF[name], SRC[name] = h, ref, b
bpy.ops.object.mode_set(mode="OBJECT")
assert all(abs(bn.matrix_local.to_quaternion().w) > 0.99999 for bn in ad_.bones), "bone rest rotation not identity"

# ------------------------------------------------------------------ meshes
inv_rest = {b: arm.data.bones[b].matrix_local.inverted() for b in bones_used}
uv_src = me.uv_layers.active.data
meshes = {}
for mname in ("P030_Shared", "P030_PigOnly", "P030_TigerOnly"):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    dl = bm.verts.layers.deform.verify()
    groups = []
    for b, items in plan.items():
        for name, mesh, ref, k in items:
            if mesh == mname:
                groups.append((b, name, ref, k))
    gidx = {g[1]: i for i, g in enumerate(groups)}
    for b, name, ref, k in groups:
        W = WP[b] if ref == "P" else WT[b]
        Mv = W @ inv_rest[b]
        h = W.translation
        vmap = {}
        for p in me.polygons:
            if vbone[p.vertices[0]] != b:
                continue
            vs = []
            for vi in p.vertices:
                if vi not in vmap:
                    pw = Mv @ me.vertices[vi].co
                    if k != 1.0:
                        pw = h + (pw - h) * k
                    nv = bm.verts.new(pw)
                    nv[dl][gidx[name]] = 1.0
                    vmap[vi] = nv
                vs.append(vmap[vi])
            try:
                f = bm.faces.new(vs)
            except ValueError:
                continue
            f.smooth = p.use_smooth
            for loop, li in zip(f.loops, p.loop_indices):
                loop[uvl].uv = uv_src[li].uv
    nm = bpy.data.meshes.new(mname)
    bm.to_mesh(nm)
    bm.free()
    ob = bpy.data.objects.new(mname, nm)
    coll.objects.link(ob)
    for b, name, ref, k in groups:
        ob.vertex_groups.new(name=name)
    ob.parent = rig
    md = ob.modifiers.new("Armature", "ARMATURE")
    md.object = rig
    mat = bpy.data.materials.new("M_P030_Atlas")
    nm.materials.append(mat)
    try:
        nm.set_sharp_from_angle(angle=math.radians(40))
    except Exception:
        pass
    meshes[mname] = ob

# ------------------------------------------------------------------ attachment points (rest-local offsets, Roblox axes)
points = {}


def add_point(name, bone, ref, pw):
    """pw: conv-space point measured in form `ref`; stored as Roblox-space offset from the export bone's rest"""
    off = pw - HEAD[bone]          # Blender axes (bone-local frame of the imported bones)
    points[name] = {"bone": bone, "offset": [round(off.x, 4), round(off.y, 4), round(off.z, 4)]}


ev = set_form(1.0)
for side in ("L", "R"):
    o = bpy.data.objects.get("VFX_Eye_Flare_" + side)
    if o:
        ow = M_CONV @ o.matrix_world
        c = sum((ow @ v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
        cP =WP["Head_CTRL"].translation + (rigid(WP["Head_CTRL"]).to_3x3() @ (rigid(WT["Head_CTRL"]).to_3x3().inverted() @ (c - WT["Head_CTRL"].translation)))
        add_point("Eye_" + side, "Head_CTRL", "P", cP)
ring = bpy.data.objects.get("VFX_Roar_Ring_1")
if ring:
    c = (M_CONV @ ring.matrix_world).translation
    cP = WP["Head_CTRL"].translation + (rigid(WP["Head_CTRL"]).to_3x3() @ (rigid(WT["Head_CTRL"]).to_3x3().inverted() @ (c - WT["Head_CTRL"].translation)))
    add_point("Mouth", "Head_CTRL", "P", cP)
add_point("Core", "Energy_Core_CTRL", "P", WP["Energy_Core_CTRL"].translation)
add_point("Back", "Spine_03", "P", WP["Spine_03"].translation)
evp = set_form(0.0)
for lg in ("FL", "FR", "RL", "RR"):
    b = "Leg_%s_Paw" % lg
    tail = M_CONV @ arm.matrix_world @ evp.pose.bones[b].tail
    add_point("Paw_" + lg, b, "P", tail)
tail = M_CONV @ arm.matrix_world @ evp.pose.bones["Tail_14"].tail
add_point("TailTip", "Tail_14", "P", tail)

# ------------------------------------------------------------------ animation -> Bone.Transform per frame
exp_bones = [n for n in HEAD]
Einv = {n: Matrix.Translation(-HEAD[n]) for n in exp_bones}
Eb = {n: Matrix.Translation(HEAD[n]) for n in exp_bones}
REFI = {n: rigid(WP[SRC[n]] if REF[n] == "P" else WT[SRC[n]]).inverted() for n in exp_bones}
clips = {}
meta = {}
for aname, cname, loop in CLIPS:
    act = bpy.data.actions[aname]
    ad.action = act
    ad.action_slot = act.slots[0]
    f0, f1 = int(round(act.frame_range[0])), int(round(act.frame_range[1]))
    frames = []
    props = {p: [] for p in PROPS}
    prevq = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        evf = evaluate()
        A = {b: rigid(bone_world(evf, b)) for b in bones_used}
        pd = {}
        for n in exp_bones:
            D = Einv[n] @ A[SRC[n]] @ REFI[n] @ Eb[n]
            T = D            # bone-local frame under the imported Root bone = Blender axes
            loc = T.translation
            q = T.to_quaternion()
            if q.w < 0:
                q = -q
            if loc.length < 1e-4 and abs(1 - q.w) < 1e-6 and f not in (f0, f1):
                continue
            pd[n] = [round(loc.x, 4), round(loc.y, 4), round(loc.z, 4),
                     round(q.x, 5), round(q.y, 5), round(q.z, 5), round(q.w, 5)]
        frames.append({"t": round((f - f0) / FPS, 4), "p": pd})
        for p in PROPS:
            props[p].append(round(float(evf.pose.bones["Root_CTRL"].get(p, 0.0)), 4))
    clips[cname] = {"length": round((f1 - f0) / FPS, 4), "loop": loop, "frames": frames}
    meta[cname] = props
    print("CLIP", cname, len(frames))
ad.action = None


def first_cross(vals, thr, rising=True):
    for i in range(1, len(vals)):
        if (vals[i - 1] < thr <= vals[i]) if rising else (vals[i - 1] > thr >= vals[i]):
            return round(i / FPS, 3)
    return None


swap = {"Transform_Pig_To_Tiger": first_cross(meta["Transform_Pig_To_Tiger"]["TransformAmount"], 0.5, True),
        "Transform_Tiger_To_Pig": first_cross(meta["Transform_Tiger_To_Pig"]["TransformAmount"], 0.5, False)}

json.dump({"fps": FPS, "bones": exp_bones, "clips": clips}, open(os.path.join(OUT, "P030_AnimPoses.json"), "w"),
          separators=(",", ":"))
json.dump(points, open(os.path.join(OUT, "P030_Points.json"), "w"), indent=1)

# ------------------------------------------------------------------ export GLB (rest pose, no animation)
set_form(0.0)
for o in bpy.context.view_layer.objects:
    o.select_set(False)
rig.select_set(True)
for o in meshes.values():
    o.select_set(True)
bpy.context.view_layer.objects.active = rig
glb = os.path.join(OUT, "P030_MechaTigerV2.glb")
bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_format="GLB", export_yup=True, export_apply=False,
                          export_texcoords=True, export_normals=True, export_tangents=False, export_materials="EXPORT",
                          export_animations=False, export_skins=True, export_all_influences=False,
                          export_def_bones=False, export_extras=False, export_cameras=False, export_lights=False)
info = {"swap_time": swap,
        "tris": {k: sum(len(p.vertices) - 2 for p in o.data.polygons) for k, o in meshes.items()},
        "verts": {k: len(o.data.vertices) for k, o in meshes.items()},
        "bones": len(exp_bones),
        "plan": {b: [(n, m, r, round(k, 4)) for n, m, r, k in it] for b, it in plan.items() if it[0][1] != "P030_Shared" or it[0][3] != 1.0},
        "glb_bytes": os.path.getsize(glb)}
mn = [1e9] * 3
mx = [-1e9] * 3
for k in ("P030_Shared", "P030_PigOnly"):
    for v in meshes[k].data.vertices:
        for i in range(3):
            mn[i] = min(mn[i], v.co[i])
            mx[i] = max(mx[i], v.co[i])
info["pig_bounds_conv"] = [mn, mx]
mn = [1e9] * 3
mx = [-1e9] * 3
json.dump(info, open(os.path.join(OUT, "P030_Export.json"), "w"), indent=1)
print("P030 EXPORT DONE", json.dumps(info["tris"]), info["swap_time"], info["glb_bytes"])
