"""Step 1: Import NPCMODEL.fbx, normalize transforms, decimate to Roblox-budget low-poly via
blender-retopology-uv/auto_retopo.py, clean manifold geometry, UV unwrap via uv_pack.py,
and verify via blender-asset-qa/qa_check.py --profile roblox.
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

REPO = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SKILLS = os.path.join(REPO, "tools", "blender-skills", "skills")
OUT_DIR = os.path.join(REPO, "assets", "characters", "Pippa")
os.makedirs(OUT_DIR, exist_ok=True)

for rel in [
    os.path.join(SKILLS, "blender-retopology-uv", "scripts"),
    os.path.join(SKILLS, "blender-asset-qa", "scripts"),
]:
    if rel not in sys.path:
        sys.path.insert(0, rel)

import auto_retopo  # noqa: E402
import uv_pack  # noqa: E402
import qa_check  # noqa: E402


def clean_mesh_for_roblox(ob):
    """Weld doubles, dissolve degenerate faces, fill small holes, ensure outward normals, triangulate ngons."""
    bpy.ops.object.mode_set(mode="OBJECT")
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
    # Remove loose geometry
    loose_v = [v for v in bm.verts if not v.link_faces]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
    # Remove any non-manifold internal faces (>2 faces per edge)
    for _ in range(3):
        nm_edges = [e for e in bm.edges if len(e.link_faces) > 2]
        if not nm_edges:
            break
        # Remove smallest extra face on each non-manifold edge
        kill = set()
        for e in nm_edges:
            fs = sorted(e.link_faces, key=lambda f: f.calc_area())
            for f in fs[:-2]:
                kill.add(f)
        if kill:
            bmesh.ops.delete(bm, geom=list(kill), context="FACES_ONLY")
    # Fill any boundary holes
    boundary = [e for e in bm.edges if len(e.link_faces) == 1]
    if boundary:
        bmesh.ops.holes_fill(bm, edges=boundary, sides=12)
    # Triangulate any n-gons
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    # Smooth shading across organic character
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    fbx_path = os.path.join(REPO, "NPCMODEL.fbx")
    bpy.ops.import_scene.fbx(filepath=fbx_path)

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    assert len(meshes) == 1, f"Expected 1 mesh, got {[m.name for m in meshes]}"
    hi = meshes[0]
    hi.name = hi.data.name = "Pippa_High"

    # Apply rotation & scale cleanly
    bpy.ops.object.select_all(action="DESELECT")
    hi.select_set(True)
    bpy.context.view_layer.objects.active = hi
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.context.view_layer.update()

    # Center X, center Y around feet/torso midpoint, put bottom exactly at Z = 0
    bb = [hi.matrix_world @ Vector(c) for c in hi.bound_box]
    min_x = min(v.x for v in bb)
    max_x = max(v.x for v in bb)
    min_y = min(v.y for v in bb)
    max_y = max(v.y for v in bb)
    min_z = min(v.z for v in bb)
    cx = 0.5 * (min_x + max_x)
    cy = 0.5 * (min_y + max_y)

    # Shift vertices directly so object origin stays at (0, 0, 0)
    shift = Vector((-cx, -cy, -min_z))
    bm = bmesh.new()
    bm.from_mesh(hi.data)
    bmesh.ops.translate(bm, verts=bm.verts, vec=shift)
    bm.to_mesh(hi.data)
    bm.free()
    hi.location = (0.0, 0.0, 0.0)
    hi.data.update()
    bpy.context.view_layer.update()

    # Smooth shade high-poly so normal bake captures smooth organic surfaces without faceting
    hi.data.polygons.foreach_set("use_smooth", [True] * len(hi.data.polygons))

    # 1. Retopologize / Decimate using blender-retopology-uv skill script (target 18,000 tris <= 20k Roblox limit)
    retopo_rep = auto_retopo.run(objects=["Pippa_High"], method="decimate", tris=18000, symmetry=False)
    print("@@RETOPO@@", json.dumps(retopo_rep))

    lo = bpy.data.objects["Pippa_High_low"]
    lo.name = lo.data.name = "Pippa"

    # Remove any leftover color attributes (Roblox / GLB rule: COLOR_0 absent)
    while lo.data.color_attributes:
        lo.data.color_attributes.remove(lo.data.color_attributes[0])
    while hi.data.color_attributes:
        hi.data.color_attributes.remove(hi.data.color_attributes[0])

    # Clean topology for Roblox watertight/manifold compliance
    clean_mesh_for_roblox(lo)

    # Keep Pippa_High hidden in viewport/render for baking step (do not delete yet)
    hi.hide_set(True)
    hi.hide_render = True
    lo.hide_set(False)
    lo.hide_render = False

    # 2. Unwrap & pack UVs using blender-retopology-uv/uv_pack.py (2048px, 8px margin)
    uv_rep = uv_pack.run(objects=["Pippa"], method="smart", angle=58.0, res=2048, margin_px=8, shape="AABB")
    print("@@UV@@", json.dumps(uv_rep))

    # 3. Assign temporary placeholder material so QA doesn't flag missing material yet
    mat = bpy.data.materials.new("M_Pippa")
    lo.data.materials.append(mat)

    # 4. Run QA check (roblox profile) using blender-asset-qa/qa_check.py
    qa_rep = qa_check.run(objects=["Pippa"], profile="roblox")
    print("@@QA_STEP1@@", json.dumps(qa_rep))

    # Save Step 1 blend
    out_blend = os.path.join(OUT_DIR, "Pippa_step1.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    print("@@SAVED@@", out_blend)


if __name__ == "__main__":
    main()
