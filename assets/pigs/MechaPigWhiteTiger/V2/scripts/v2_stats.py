"""Write V2/stats.json from the live scene (bones, drivers, parts, render tris, VFX, actions, materials)."""
import bpy, json
V2 = r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2"
arm = bpy.data.objects['ARM_Mecha_Pig_WhiteTiger']
PART_COLLS = ['02_Shared_Mechanical_Core', '03_Head_Mechanisms', '04_Torso_Armor', '05_Shoulder_Armor',
              '06_Front_Leg_Mechanisms', '07_Rear_Leg_Mechanisms', '08_Paw_And_Claw_Mechanisms', '09_Tail_Mechanisms']
parts = [o for c in PART_COLLS for o in bpy.data.collections[c].all_objects if o.type == 'MESH']
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
vfx = {c: len([o for o in bpy.data.collections[c].all_objects]) for c in
       ('12_VFX_Energy', '13_VFX_Electricity', '14_VFX_Sparks', '15_VFX_Trails')}
acts = {a.name: [int(a.frame_range[0]), int(a.frame_range[1])] for a in bpy.data.actions
        if a.name.isupper() and ('PIG' in a.name or 'TIGER' in a.name or 'TRANSFORM' in a.name)}
mats = sorted({s.material.name for o in parts for s in o.material_slots if s.material})
ndrv = sum(len(i.animation_data.drivers) for coll in (bpy.data.objects, bpy.data.materials, bpy.data.node_groups)
           for i in coll if i.animation_data)
ndrv += sum(len(m.node_tree.animation_data.drivers) for m in bpy.data.materials if m.node_tree and m.node_tree.animation_data)
st = dict(bones=len(arm.data.bones), drivers=ndrv, parts=len(parts), tris=tris, vfx=vfx,
          actions=dict(sorted(acts.items())), materials=mats,
          per_collection={c: len([o for o in bpy.data.collections[c].all_objects if o.type == 'MESH']) for c in PART_COLLS},
          dims_pig=None)
json.dump(st, open(V2 + r"\stats.json", 'w'), indent=1)
print({k: v for k, v in st.items() if k not in ('actions', 'materials')})
