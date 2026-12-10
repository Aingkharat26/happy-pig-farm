"""P027 Roblox VFX meshes (unit-sized, light) -> export/roblox_vfx/P027_RobloxVFX_Meshes.fbx (+ one FBX per mesh)

blender -b --factory-startup --python-exit-code 1 -P p027_roblox_vfx.py
Meshes are modelled in the same metres as the game pig FBX, so they import at the same relative scale.
In Roblox every piece is a MeshPart with Material = Neon (the colour is set per part), so no textures are needed.
"""
import os
import sys
import json
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "export", "roblox_vfx")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, HERE)
import p027_lib as L

bpy.ops.wm.read_homefile(use_empty=True)
col = bpy.context.scene.collection
mat = L.principled("M_P027_RVFX_Neon", (1.0, 0.75, 0.35), emit=(1.0, 0.75, 0.35), estr=3.0)


def ring_pts(R, n):
    return [Vector((R * math.cos(2 * math.pi * k / n), R * math.sin(2 * math.pi * k / n), 0)) for k in range(n)]


def add(name, bm):
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    ob = L.obj_from_bm(name, bm, mat, col)
    ob.data.uv_layers.new(name="UVMap")
    return ob


objs = []
# rings: radius 1.0 (scale the MeshPart per ring: A 1.05, B 0.98, C 1.02 x pig size; thin D 1.30)
objs.append(add("P027_RVFX_RingGold", L.tube_bm(ring_pts(1.0, 96), 0.011, 6, closed=True)))
objs.append(add("P027_RVFX_RingThin", L.tube_bm(ring_pts(1.0, 96), 0.0055, 5, closed=True)))
# crystal planet shell (Glass/ForceField, Transparency 0.4) + Neon cores
objs.append(add("P027_RVFX_Planet", L.bm_sphere(0.09, 20, 10)))
objs.append(add("P027_RVFX_PlanetCoreStar", L.bm_star(5, 0.05, 0.023, 0.02, 0.02)))
pts = []
for k in range(34):
    t = k / 33
    a = t * 2 * math.pi * 1.6
    r = 0.056 * (1 - 0.6 * t)
    pts.append(Vector((r * math.cos(a), r * math.sin(a), 0.03 * (t - 0.5))))
objs.append(add("P027_RVFX_PlanetCoreSwirl", L.tube_bm(pts, 0.0065, 5)))
# floating star (Neon gold)
objs.append(add("P027_RVFX_Star", L.bm_star(5, 0.05, 0.023, 0.021, 0.021)))
# constellation cluster (stars + thin lines, one mesh)
bm = bmesh.new()
nodes = [(-0.30, 0.10), (-0.05, 0.28), (0.18, 0.05), (0.40, 0.20), (0.22, -0.22)]
P = [Vector((x * 0.55, 0, z * 0.55)) for x, z in nodes]
for a, b in [(0, 1), (1, 2), (2, 3), (2, 4)]:
    L.tube_bm([P[a], P[b]], 0.003, 4, bm=bm)
for k, p in enumerate(P):
    s = L.bm_star(5, 0.032 if k % 2 == 0 else 0.022, 0.013, 0.01, 0.01)
    L.place(s, p, Matrix.Rotation(math.radians(90), 4, "X"))
    L.merge_bm(bm, s)
objs.append(add("P027_RVFX_ConstellationCluster", bm))
# shooting star head + trail ribbon (Beam is preferred in game; mesh is a fallback)
objs.append(add("P027_RVFX_ShootingStarTrail",
                L.tube_bm([Vector((-0.55 * k / 23, 0, 0)) for k in range(24)],
                          [0.011 * (1 - k / 24) ** 1.3 + 0.0008 for k in range(24)], 6)))
# ground circle (flat Neon mesh alternative to the decal texture), radius 1.12
bm = bmesh.new()


def flat(pts, w, closed=True):
    b = bmesh.new()
    N = len(pts)
    Lv, Rv = [], []
    for i, p in enumerate(pts):
        t = (pts[(i + 1) % N] - pts[i - 1]).normalized()
        s = Vector((-t.y, t.x, 0))
        Lv.append(b.verts.new(p + s * w / 2))
        Rv.append(b.verts.new(p - s * w / 2))
    for i in range(N if closed else N - 1):
        j = (i + 1) % N
        b.faces.new((Lv[i], Rv[i], Rv[j], Lv[j]))
    return b


for r, w in ((1.12, 0.022), (0.97, 0.010), (0.56, 0.012)):
    L.merge_bm(bm, flat(ring_pts(r, 96), w))
sp = [Vector((0.97 * math.cos(math.pi / 2 + 4 * math.pi * k / 5), 0.97 * math.sin(math.pi / 2 + 4 * math.pi * k / 5), 0))
      for k in range(5)]
L.merge_bm(bm, flat(sp, 0.009))
objs.append(add("P027_RVFX_GroundCircle", bm))

report = {}
for ob in objs:
    ob.data.calc_loop_triangles()
    report[ob.name] = len(ob.data.loop_triangles)


def export(sel, path):
    for o in bpy.context.view_layer.objects:
        o.select_set(o in sel)
    bpy.context.view_layer.objects.active = sel[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"},
                             apply_scale_options="FBX_SCALE_UNITS", add_leaf_bones=False, bake_anim=False,
                             mesh_smooth_type="FACE", axis_forward="-Z", axis_up="Y")
    return os.path.getsize(path)


files = {"P027_RobloxVFX_Meshes.fbx": export(objs, os.path.join(OUT, "P027_RobloxVFX_Meshes.fbx"))}
for ob in objs:
    files[ob.name + ".fbx"] = export([ob], os.path.join(OUT, ob.name + ".fbx"))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "P027_RobloxVFX_Meshes.blend"))
json.dump({"tris": report, "files": files}, open(os.path.join(OUT, "P027_RobloxVFX_report.json"), "w"), indent=1)
print("RVFX_OK", json.dumps(report))
