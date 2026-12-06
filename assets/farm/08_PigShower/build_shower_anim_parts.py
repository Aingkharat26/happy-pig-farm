"""
Happy Pig Farm - PigShower animation parts splitter (Blender 5.x).

Run inside Blender with `08_PigShower.blend` open (object `SM_PigShower`):
    exec(open(r"<this file>").read())

Splits the single merged mesh into separately-animatable parts (all keep the
ORIGINAL world coordinates and the shared M_PigShower UV/texture):
    SM_PigShower_Base    - pool, stone ring, stem, leaves, post, sign, hose, pebbles
    SM_PigShower_Head    - sunflower shower head (wobble / pulse while running)
    SM_PigShower_Valve   - red hand-wheel valve (spins when the player presses it)
    SM_PigShower_Duck    - rubber ducky (bobs on the water)
and models two new FX meshes:
    SM_PigShower_WaterJets - 18 tapered water strands falling from the head
    SM_PigShower_Ripple    - flat ring on the pool surface (expands / fades)
Exports one GLB per part into ./animated/ (glTF Y-up, 1 unit = 1 m).
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT_DIR = os.path.join(os.path.dirname(bpy.data.filepath) or r"C:\Users\mketc\OneDrive\Documents\HappinessPig\assets\farm\08_PigShower", "animated")
os.makedirs(OUT_DIR, exist_ok=True)

SRC_NAME = "SM_PigShower"
HEAD_CENTER = Vector((0.0, -0.35, 3.30))
HEAD_NORMAL = Vector((0.0, -0.616, -0.788))  # face direction (down + toward front)
POOL_WATER_Z = 0.14
VALVE_ISLANDS = {135, 136, 137, 138, 139, 140, 132}
STEM_ISLAND = 45

src = bpy.data.objects[SRC_NAME]
src.hide_set(False)


def islands_of(bm):
    seen, out = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            x = stack.pop()
            comp.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen:
                    seen.add(y.index)
                    stack.append(y)
        out.append(comp)
    return out


bm0 = bmesh.new()
bm0.from_mesh(src.data)
bm0.verts.ensure_lookup_table()
isl = islands_of(bm0)
part_of = {}
for i, comp in enumerate(isl):
    cen = sum((v.co for v in comp), Vector()) / len(comp)
    g = "Base"
    if i != STEM_ISLAND and (cen - HEAD_CENTER).length < 1.1 and cen.z > 2.6:
        g = "Head"
    elif i in VALVE_ISLANDS:
        g = "Valve"
    elif 0.7 < cen.x < 1.25 and -1.5 < cen.y < -1.05 and 0.1 < cen.z < 0.7 and len(comp) < 200 and len(comp) not in (30,):
        g = "Duck"
    for v in comp:
        part_of[v.index] = g
bm0.free()

coll = bpy.context.scene.collection


def make_part(group):
    me = src.data.copy()
    me.name = f"{SRC_NAME}_{group}_mesh"
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    kill = [v for v in bm.verts if part_of[v.index] != group]
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(f"{SRC_NAME}_{group}", me)
    ob.matrix_world = src.matrix_world.copy()
    coll.objects.link(ob)
    return ob


for old in [o for o in bpy.data.objects if o.name.startswith(SRC_NAME + "_")]:
    bpy.data.objects.remove(old, do_unlink=True)

parts = {g: make_part(g) for g in ("Base", "Head", "Valve", "Duck")}


# ---------------------------------------------------------------- FX meshes
def get_fx_material(name, rgba):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Alpha"].default_value = rgba[3]
    return mat


def build_jets():
    """18 tapered strands: 1 centre + 7 inner ring + 10 outer ring, gravity-bent."""
    bm = bmesh.new()
    tilt = Vector((0, -1, 0)) * math.tan(math.radians(14))  # lean toward front
    up_axis = Vector((0, 0, -1))
    strands = [(0.0, 0.0, 0.0)]
    strands += [(0.24 * math.cos(a), 0.24 * math.sin(a), a) for a in [i * 2 * math.pi / 7 for i in range(7)]]
    strands += [(0.50 * math.cos(a), 0.50 * math.sin(a), a) for a in [i * 2 * math.pi / 10 + 0.3 for i in range(10)]]
    # head local frame: face normal is HEAD_NORMAL, tangent plane spans local x and (n x x)
    n = HEAD_NORMAL.normalized()
    tx = Vector((1, 0, 0))
    ty = n.cross(tx).normalized()
    top_z = HEAD_CENTER.z - 0.18
    bottom_z = POOL_WATER_Z
    segs, sides = 6, 5
    for k, (ox, oy, _a) in enumerate(strands):
        start = HEAD_CENTER + n * 0.16 + tx * ox + ty * oy
        spread = Vector((ox, oy, 0)) * 0.20  # outward fan with gravity
        r0 = 0.032 if k else 0.040
        rings = []
        for s in range(segs + 1):
            t = s / segs
            z = start.z + (bottom_z - start.z) * t
            fall = t
            # horizontal drift: starts leaning along face dir then falls straight down
            drift = Vector((n.x, n.y, 0)) * 0.55 * (1 - (1 - t) ** 2) * 1.2
            fan = Vector((ox * 0.9, oy * 0.0 + ty.y * oy * 0.9, 0)) * t * 0.9
            p = Vector((start.x, start.y, z)) + drift + Vector((fan.x, 0, 0)) + Vector((0, fan.y, 0))
            r = r0 * (1.0 - 0.45 * t)
            ring = []
            for j in range(sides):
                a = 2 * math.pi * j / sides
                ring.append(bm.verts.new(p + Vector((math.cos(a) * r, math.sin(a) * r, 0))))
            rings.append(ring)
        for s in range(segs):
            for j in range(sides):
                bm.faces.new((rings[s][j], rings[s][(j + 1) % sides], rings[s + 1][(j + 1) % sides], rings[s + 1][j]))
    me = bpy.data.meshes.new("SM_PigShower_WaterJets_mesh")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("SM_PigShower_WaterJets", me)
    coll.objects.link(ob)
    ob.data.materials.append(get_fx_material("M_PigShower_Water", (0.55, 0.86, 1.0, 0.55)))
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def build_ripple():
    """Flat ring (torus-ish, 4 sides) lying on the water surface, 1m outer radius."""
    bm = bmesh.new()
    R, r, rings_n, sides = 1.0, 0.045, 40, 4
    rings = []
    for i in range(rings_n):
        a = 2 * math.pi * i / rings_n
        c = Vector((math.cos(a), math.sin(a), 0))
        ring = []
        for j in range(sides):
            b = 2 * math.pi * j / sides + math.pi / 4
            ring.append(bm.verts.new(Vector((0, 0, POOL_WATER_Z)) + c * (R + math.cos(b) * r) + Vector((0, 0, math.sin(b) * r * 0.6))))
        rings.append(ring)
    for i in range(rings_n):
        for j in range(sides):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % sides], rings[(i + 1) % rings_n][(j + 1) % sides], rings[(i + 1) % rings_n][j]))
    me = bpy.data.meshes.new("SM_PigShower_Ripple_mesh")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("SM_PigShower_Ripple", me)
    coll.objects.link(ob)
    ob.data.materials.append(get_fx_material("M_PigShower_Water", (0.55, 0.86, 1.0, 0.55)))
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


parts["WaterJets"] = build_jets()
parts["Ripple"] = build_ripple()
# Ripple is centred on the pool centre in XY so Roblox can scale it in place
rp = parts["Ripple"]
pool_center_xy = Vector((0.0, -0.35, 0.0))
for v in rp.data.vertices:
    v.co.x += pool_center_xy.x
    v.co.y += pool_center_xy.y

src.hide_set(True)
src.hide_render = True

# ---------------------------------------------------------------- report + export
report = {}
for name, ob in parts.items():
    ws = [ob.matrix_world @ v.co for v in ob.data.vertices]
    mn = Vector((min(w.x for w in ws), min(w.y for w in ws), min(w.z for w in ws)))
    mx = Vector((max(w.x for w in ws), max(w.y for w in ws), max(w.z for w in ws)))
    report[name] = {"verts": len(ob.data.vertices), "tris": sum(len(p.vertices) - 2 for p in ob.data.polygons),
                    "min": tuple(round(c, 4) for c in mn), "max": tuple(round(c, 4) for c in mx)}
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT_DIR, f"SM_PigShower_{name}.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_materials="EXPORT", export_image_format="AUTO")
    report[name]["glb"] = path
for k, v in report.items():
    print(k, v)
