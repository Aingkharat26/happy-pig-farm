"""Step 1: Import Poppy.fbx (1.5M tris, 4K PBR textures), normalize transforms & origin,
decimate cleanly to Roblox-budget low-poly (18,000 tris <= 20,000 limit) via
blender-retopology-uv/auto_retopo.py, enforce watertight manifold topology,
unwrap & pack clean 0..1 UVs via uv_pack.py, and verify via qa_check.py --profile roblox.
"""
import json
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

REPO = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SKILLS = os.path.join(REPO, "tools", "blender-skills", "skills")
OUT_DIR = os.path.join(REPO, "assets", "characters", "Poppy")
SCRATCH = r"C:\Users\mketc\.gemini\antigravity\brain\61a4d1e1-e932-4522-b39b-74c41422fcb5\scratch"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(SCRATCH, exist_ok=True)

for rel in [
    os.path.join(SKILLS, "blender-retopology-uv", "scripts"),
    os.path.join(SKILLS, "blender-asset-qa", "scripts"),
]:
    if rel not in sys.path:
        sys.path.insert(0, rel)

import auto_retopo  # noqa: E402
import uv_pack  # noqa: E402
import texel_density  # noqa: E402
import qa_check  # noqa: E402


def clean_mesh_for_roblox(ob):
    """Weld doubles, dissolve degenerate faces, remove non-manifold extras, fill holes, triangulate ngons."""
    bpy.ops.object.mode_set(mode="OBJECT")
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
    loose_v = [v for v in bm.verts if not v.link_faces]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
    for _ in range(4):
        nm_edges = [e for e in bm.edges if len(e.link_faces) > 2]
        if not nm_edges:
            break
        kill = set()
        for e in nm_edges:
            fs = sorted(e.link_faces, key=lambda f: f.calc_area())
            for f in fs[:-2]:
                kill.add(f)
        if kill:
            bmesh.ops.delete(bm, geom=list(kill), context="FACES_ONLY")
    # Fill any boundary holes
    for _ in range(3):
        boundary = [e for e in bm.edges if len(e.link_faces) == 1]
        if not boundary:
            break
        bmesh.ops.holes_fill(bm, edges=boundary, sides=16)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    fbx_path = os.path.join(REPO, "Poppy.fbx")
    bpy.ops.import_scene.fbx(filepath=fbx_path)

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    assert len(meshes) == 1, f"Expected 1 mesh, got {[m.name for m in meshes]}"
    hi = meshes[0]
    hi.name = hi.data.name = "Poppy_High"

    # Keep the high-poly PBR material clean (fix Specular IOR Level from FBX 1.0 -> PBR 0.5)
    for slot in hi.material_slots:
        if slot.material and slot.material.node_tree:
            slot.material.name = "M_Poppy_High"
            for n in slot.material.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    n.inputs["Specular IOR Level"].default_value = 0.5

    # Ensure packed high-poly images have correct colorspaces before baking
    for img in bpy.data.images:
        lname = img.name.lower()
        if any(k in lname for k in ("normal", "rough", "metal")):
            img.colorspace_settings.name = "Non-Color"
        else:
            img.colorspace_settings.name = "sRGB"

    # Apply rotation & scale cleanly (bakes FBX 90 deg X rot into verts)
    bpy.ops.object.select_all(action="DESELECT")
    hi.select_set(True)
    bpy.context.view_layer.objects.active = hi
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.context.view_layer.update()

    # Center X & Y and ground feet exactly at Z = 0 while keeping origin at (0, 0, 0)
    bb = [hi.matrix_world @ Vector(c) for c in hi.bound_box]
    cx = 0.5 * (min(v.x for v in bb) + max(v.x for v in bb))
    cy = 0.5 * (min(v.y for v in bb) + max(v.y for v in bb))
    min_z = min(v.z for v in bb)
    shift = Vector((-cx, -cy, -min_z))

    bm = bmesh.new()
    bm.from_mesh(hi.data)
    bmesh.ops.translate(bm, verts=bm.verts, vec=shift)
    bm.to_mesh(hi.data)
    bm.free()
    hi.location = (0.0, 0.0, 0.0)
    hi.data.update()
    bpy.context.view_layer.update()

    # Smooth shade high-poly for smooth normal bake
    hi.data.polygons.foreach_set("use_smooth", [True] * len(hi.data.polygons))

    # 1. Decimate to 18,000 tris via blender-retopology-uv/auto_retopo.py (leaves Poppy_High hidden)
    retopo_rep = auto_retopo.run(objects=["Poppy_High"], method="decimate", tris=18000, symmetry=False)
    print("@@RETOPO@@", json.dumps(retopo_rep))

    lo = bpy.data.objects["Poppy_High_low"]
    lo.name = lo.data.name = "Poppy"

    # Clear materials on low-poly so we assign a dedicated M_Poppy for baking & final PBR
    lo.data.materials.clear()
    mat_lo = bpy.data.materials.new("M_Poppy")
    lo.data.materials.append(mat_lo)

    # Remove any color attributes (Roblox / GLB rule: COLOR_0 absent)
    while lo.data.color_attributes:
        lo.data.color_attributes.remove(lo.data.color_attributes[0])
    while hi.data.color_attributes:
        hi.data.color_attributes.remove(hi.data.color_attributes[0])

    # Enforce watertight manifold topology for Roblox
    clean_mesh_for_roblox(lo)

    # Unfold any decimate fold-over triangles (faces whose normal opposes >=2 neighbors AND Poppy_High)
    # via local Laplacian relaxation snapped onto Poppy_High + shortest-edge collapse fallback.
    import mathutils
    hi.hide_set(False)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    bvh_hi = mathutils.bvhtree.BVHTree.FromObject(hi, deps)
    bm = bmesh.new()
    bm.from_mesh(lo.data)
    for it in range(12):
        bm.normal_update()
        bad_verts = set()
        bad_faces = []
        for f in bm.faces:
            nbs = [nf for e in f.edges for nf in e.link_faces if nf != f]
            if nbs and sum(1 for nf in nbs if f.normal.dot(nf.normal) < -0.25) >= 2:
                c = f.calc_center_median()
                _, hnorm, _, _ = bvh_hi.find_nearest(c)
                if hnorm is not None and f.normal.dot(hnorm) < -0.2:
                    bad_faces.append(f)
                    for v in f.verts:
                        bad_verts.add(v)
        if not bad_faces:
            break
        ring = set(bad_verts)
        for v in list(bad_verts):
            for e in v.link_edges:
                ring.add(e.other_vert(v))
        if it < 5:
            for _ in range(3):
                new_pos = {}
                for v in ring:
                    nbs_v = [e.other_vert(v).co for e in v.link_edges]
                    if nbs_v:
                        avg = sum(nbs_v, Vector()) / len(nbs_v)
                        loc, _, _, _ = bvh_hi.find_nearest(avg)
                        if loc is not None:
                            new_pos[v] = loc
                for v, p in new_pos.items():
                    v.co = p
        else:
            edges_to_collapse = []
            used = set()
            for f in bad_faces:
                if not f.is_valid:
                    continue
                se = min(f.edges, key=lambda e: e.calc_length())
                if se.verts[0] not in used and se.verts[1] not in used:
                    edges_to_collapse.append(se)
                    used.add(se.verts[0])
                    used.add(se.verts[1])
            if edges_to_collapse:
                bmesh.ops.collapse(bm, edges=edges_to_collapse, uvs=True)
    bm.normal_update()
    bm.to_mesh(lo.data)
    bm.free()
    lo.data.update()
    # Final manifold/watertight pass after edge collapses
    clean_mesh_for_roblox(lo)
    print("@@UNFOLD_DONE@@", {"verts": len(lo.data.vertices), "faces": len(lo.data.polygons)})

    # Ensure Poppy_High stays hidden while unwrapping/checking Poppy
    hi.hide_set(True)
    hi.hide_render = True
    lo.hide_set(False)
    lo.hide_render = False

    # 2. Fresh clean non-overlapping UV unwrap & CONVEX pack for 2K PBR bake
    uv_rep = uv_pack.run(objects=["Poppy"], method="smart", angle=66.0, res=2048, margin_px=6, shape="CONVEX")
    print("@@UV@@", json.dumps(uv_rep))

    td_rep = texel_density.run(objects=["Poppy"], res=2048)
    print("@@TEXEL_DENSITY@@", json.dumps(td_rep))

    # 3. Verify low-poly geometry against Roblox QA profile
    qa_rep = qa_check.run(objects=["Poppy"], profile="roblox")
    print("@@QA_STEP1@@", json.dumps(qa_rep))
    assert qa_rep["pass"], f"Step 1 QA failed: {qa_rep['errors']}"

    # Record precise vertex bounds & landmark geometry measurements for Step 3 rigging
    verts = np.empty(len(lo.data.vertices) * 3, dtype=np.float32)
    lo.data.vertices.foreach_get("co", verts)
    verts = verts.reshape(-1, 3)
    dims = [round(float(x), 5) for x in lo.dimensions]
    vmin = [round(float(x), 5) for x in verts.min(axis=0)]
    vmax = [round(float(x), 5) for x in verts.max(axis=0)]
    print("@@DIMS@@", json.dumps({"dims": dims, "vmin": vmin, "vmax": vmax, "verts": len(lo.data.vertices), "tris": sum(len(p.vertices) - 2 for p in lo.data.polygons)}))

    out_blend = os.path.join(OUT_DIR, "Poppy_step1.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    print("@@SAVED@@", out_blend)


if __name__ == "__main__":
    main()
