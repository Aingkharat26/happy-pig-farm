"""Stage A: save the live file as V2 (original stays untouched), clear the V1 content from V2,
create the 20 project collections, reference image planes and orthographic cameras."""
import bpy, os, math
from mathutils import Vector, Euler

ROOT = r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer"
V2 = os.path.join(ROOT, "V2")
V2_BLEND = os.path.join(V2, "Mecha_Pig_White_Tiger_Transformer_V2.blend")
REF = os.path.join(V2, "reference")
ORIGINAL = os.path.join(ROOT, "Mecha_Pig_White_Tiger_Transformer.blend")

# 1. switch the live session to the V2 path so the original can never be overwritten
if os.path.normcase(bpy.data.filepath) == os.path.normcase(ORIGINAL) or not bpy.data.filepath:
    bpy.ops.wm.save_as_mainfile(filepath=V2_BLEND)
print("current file:", bpy.data.filepath)

# 2. clear V1 content (it is preserved in the original file and in backup/)
V1_COLLS = ['01_Mechanical_Armor', '02_Internal_Mechanisms', '03_Head_Components', '04_Leg_Components',
            '05_Tail_Components', '06_Armature', '07_Transformation_Controls', '08_VFX', '09_Lighting',
            '10_Preview_Camera']
for cn in V1_COLLS:
    c = bpy.data.collections.get(cn)
    if not c:
        continue
    for o in list(c.all_objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(c)
for ac in list(bpy.data.actions):
    if ac.name in ('Full_Transformation_Loop', 'Pig_Idle', 'Pig_Run', 'Pig_Walk', 'Tiger_Idle', 'Tiger_Roar',
                   'Tiger_Run', 'Tiger_Walk', 'Transform_Pig_To_Tiger', 'Transform_Tiger_To_Pig'):
        bpy.data.actions.remove(ac)
for m in list(bpy.data.materials):
    if m.name.startswith(('M_Armor_', 'M_Energy_', 'M_Mech_', 'M_VFX_', 'M_Studio_Floor')):
        bpy.data.materials.remove(m)
for ng in list(bpy.data.node_groups):
    if ng.name in ('GN_ElecArcs', 'GN_LockSparks', 'GN_MechSteam'):
        bpy.data.node_groups.remove(ng)
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)

# 3. project collections
COLLS = ["00_Reference_Images", "01_Master_Character", "02_Shared_Mechanical_Core", "03_Head_Mechanisms",
         "04_Torso_Armor", "05_Shoulder_Armor", "06_Front_Leg_Mechanisms", "07_Rear_Leg_Mechanisms",
         "08_Paw_And_Claw_Mechanisms", "09_Tail_Mechanisms", "10_Armature", "11_Transformation_Controls",
         "12_VFX_Energy", "13_VFX_Electricity", "14_VFX_Sparks", "15_VFX_Trails", "16_Optimized_Game_Model",
         "17_Studio_Lighting", "18_Preview_Cameras", "19_Validation"]
MASTER_CHILDREN = COLLS[2:10]
sc = bpy.context.scene


def get_coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    if c.name not in [ch.name for ch in parent.children]:
        parent.children.link(c)
    return c


top = sc.collection
get_coll("00_Reference_Images", top)
master = get_coll("01_Master_Character", top)
for n in MASTER_CHILDREN:
    get_coll(n, master)
for n in COLLS[10:]:
    get_coll(n, top)

# 4. reference image planes (viewport only, never rendered)
refc = bpy.data.collections["00_Reference_Images"]
sub = {k: get_coll(k, refc) for k in ("Ref_Sheets", "Ref_Pig_Ortho", "Ref_Tiger_Ortho")}
for o in list(refc.all_objects):
    bpy.data.objects.remove(o, do_unlink=True)


def ref_material(img):
    name = "M_REF_" + os.path.splitext(img.name)[0]
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def ref_plane(name, file, coll, center, axis, width_m):
    """axis: 'X+' plane faces +X (seen by side camera), 'Y-' faces -Y (front cam), 'Y+' (back), 'Z+' (top)."""
    path = os.path.join(REF, file)
    img = bpy.data.images.load(path, check_existing=True)
    img.pack()
    w, h = img.size
    hw, hh = width_m / 2, width_m * h / w / 2
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-hw, -hh, 0), (hw, -hh, 0), (hw, hh, 0), (-hw, hh, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for i, co in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = co
    me.materials.append(ref_material(img))
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    rot = {"X+": Euler((math.radians(90), 0, math.radians(90))),   # image right -> +Y (tail), up -> Z
           "Y-": Euler((math.radians(90), 0, 0)),                    # image right -> +X (character left)
           "Y+": Euler((math.radians(90), 0, math.radians(180))),
           "Z+": Euler((0, 0, math.radians(90)))}[axis]               # image right -> +Y
    ob.rotation_euler = rot
    ob.location = center
    ob.hide_render = True
    ob.hide_select = True
    return ob


# Pig: 1 px = 0.0035 m on the pig crops (ear tip 0.62 m); Tiger: 1 px = 0.00539 m (shoulder 0.90 m)
PIG_PX, TIG_PX = 0.0035, 0.0054
# side views: plane behind the model (x = -1.2) so the side camera at +X sees it behind the character
ref_plane("REF_Pig_Side", "Ref02_Pig_Side.png", sub["Ref_Pig_Ortho"],
          Vector((-1.2, (154 - 154) * PIG_PX, (182 - 97.5) * PIG_PX)), "X+", 307 * PIG_PX)
ref_plane("REF_Pig_Front", "Ref02_Pig_Front.png", sub["Ref_Pig_Ortho"],
          Vector((0, 1.2, (182 - 97.5) * PIG_PX)), "Y-", 210 * PIG_PX)
ref_plane("REF_Pig_Back", "Ref02_Pig_Back.png", sub["Ref_Pig_Ortho"],
          Vector((0, -1.2, (182 - 97.5) * PIG_PX)), "Y+", 213 * PIG_PX)
ref_plane("REF_Pig_Top", "Ref02_Pig_Top.png", sub["Ref_Pig_Ortho"],
          Vector((0, 0, -0.6)), "Z+", 328 * PIG_PX)
ref_plane("REF_Tiger_Side", "Ref02_Tiger_Side.png", sub["Ref_Tiger_Ortho"],
          Vector((-1.5, -0.98 + 180 * TIG_PX, (222 - 125) * TIG_PX)), "X+", 380 * TIG_PX)
ref_plane("REF_Tiger_Front", "Ref02_Tiger_Front.png", sub["Ref_Tiger_Ortho"],
          Vector((0, 1.6, (232 - 125) * TIG_PX)), "Y-", 170 * TIG_PX)
ref_plane("REF_Tiger_Back", "Ref02_Tiger_Back.png", sub["Ref_Tiger_Ortho"],
          Vector((0, -1.8, (232 - 125) * TIG_PX)), "Y+", 165 * TIG_PX)
ref_plane("REF_Tiger_Top", "Ref02_Tiger_Top.png", sub["Ref_Tiger_Ortho"],
          Vector((0, 0.3, -0.7)), "Z+", 353 * TIG_PX)
# full sheets on a board beside the character (viewport only)
for i, (n, f) in enumerate([("REF_Sheet_01_Primary_Concept", "Ref01_Primary_Concept_Turnaround.png"),
                            ("REF_Sheet_02_Turnaround", "Ref02_Turnaround_Blueprint.png"),
                            ("REF_Sheet_03_Dynamic_Transformation", "Ref03_Dynamic_Transformation.png"),
                            ("REF_Sheet_04_Mechanical_Design", "Ref04_Mechanical_Design_Sheet.png")]):
    ref_plane(n, f, sub["Ref_Sheets"], Vector((4.5 + (i % 2) * 2.9, 1.5, 1.2 + (1 - i // 2) * 2.2)), "Y-", 2.8)
# tiger ortho refs hidden by default (toggle collection); pig refs shown
vl = bpy.context.view_layer


def lc_find(lc, name):
    if lc.name == name:
        return lc
    for ch in lc.children:
        r = lc_find(ch, name)
        if r:
            return r


lc_find(vl.layer_collection, "Ref_Tiger_Ortho").hide_viewport = True

# 5. orthographic preview cameras + perspective hero cameras
camc = bpy.data.collections["18_Preview_Cameras"]
for o in list(camc.objects):
    bpy.data.objects.remove(o, do_unlink=True)


def camera(name, loc, rot_deg, ortho=None, lens=50):
    cd = bpy.data.cameras.new(name)
    if ortho:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho
    else:
        cd.lens = lens
    cd.clip_end = 100
    ob = bpy.data.objects.new(name, cd)
    camc.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = Euler([math.radians(a) for a in rot_deg])
    return ob


camera("CAM_Ortho_Front", (0, -6, 0.45), (90, 0, 0), ortho=1.6)
camera("CAM_Ortho_Side", (6, 0, 0.45), (90, 0, 90), ortho=2.2)
camera("CAM_Ortho_Back", (0, 6, 0.45), (90, 0, 180), ortho=1.6)
camera("CAM_Ortho_Top", (0, 0, 6), (0, 0, 90), ortho=2.4)
camera("CAM_Hero_34", (2.6, -3.4, 1.35), (78, 0, 37.5), lens=55)
sc.camera = bpy.data.objects["CAM_Ortho_Side"]
sc.render.fps = 30
bpy.ops.wm.save_as_mainfile(filepath=V2_BLEND)
print("collections:", [c.name for c in sc.collection.children])
print("refs:", [o.name for o in refc.all_objects])
print("cams:", [o.name for o in camc.objects])
