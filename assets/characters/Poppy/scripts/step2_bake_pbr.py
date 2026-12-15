"""Step 2: Bake 2K PBR maps (BaseColor, Normal, Roughness, Metallic, AO + packed ORM)
from Poppy_High (1.5M tris with original 4K PBR textures) -> Poppy (18k tris clean UV atlas)
via Cycles GPU (blender-texture-baking/bake_maps.py), wire M_Poppy via
blender-pbr-materials/build_pbr_material.py, and render a verification sheet.
"""
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

REPO = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SKILLS = os.path.join(REPO, "tools", "blender-skills", "skills")
OUT_DIR = os.path.join(REPO, "assets", "characters", "Poppy")
TEX_DIR = os.path.join(OUT_DIR, "textures")
SCRATCH = r"C:\Users\mketc\.gemini\antigravity\brain\61a4d1e1-e932-4522-b39b-74c41422fcb5\scratch"
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(SCRATCH, exist_ok=True)

for rel in [
    os.path.join(SKILLS, "blender-texture-baking", "scripts"),
    os.path.join(SKILLS, "blender-pbr-materials", "scripts"),
    os.path.join(SKILLS, "blender-asset-qa", "scripts"),
]:
    if rel not in sys.path:
        sys.path.insert(0, rel)

import bake_maps  # noqa: E402
import build_pbr_material  # noqa: E402
import qa_check  # noqa: E402


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT_DIR, "Poppy_step1.blend"))
    lo = bpy.data.objects["Poppy"]
    hi = bpy.data.objects["Poppy_High"]

    # Make both visible to Cycles ray tracer during selected-to-active bake
    hi.hide_set(False)
    hi.hide_render = False
    lo.hide_set(False)
    lo.hide_render = False

    # Bake 2K BaseColor, Normal, Roughness, Metallic, AO + ORM from Poppy_High -> Poppy on GPU
    # Use tight 0.004m extrusion so thin hair strands & double-sided skirt never overshoot to backfaces!
    bake_rep = bake_maps.run(
        low="Poppy",
        high=["Poppy_High"],
        maps=["basecolor", "normal", "roughness", "metallic", "ao"],
        res=2048,
        samples=64,
        margin_px=16,
        extrusion=0.004,
        directx=False,
        out=TEX_DIR,
        name="Poppy",
        pack_orm=True,
        device="GPU",
    )
    print("@@BAKE@@", json.dumps(bake_rep))

    # Re-hide high-poly
    hi.hide_set(True)
    hi.hide_render = True

    # Wire clean PBR material M_Poppy from baked separate 2K maps via blender-pbr-materials
    bc_path = os.path.join(TEX_DIR, "T_Poppy_BC.png")
    n_path = os.path.join(TEX_DIR, "T_Poppy_N.png")
    r_path = os.path.join(TEX_DIR, "T_Poppy_R.png")
    m_path = os.path.join(TEX_DIR, "T_Poppy_M.png")
    ao_path = os.path.join(TEX_DIR, "T_Poppy_AO.png")

    mat_rep = build_pbr_material.run(
        name="M_Poppy",
        textures=[bc_path, n_path, r_path, m_path, ao_path],
        objects=["Poppy"],
    )
    print("@@PBR_MAT@@", json.dumps(mat_rep))

    # Clean PBR normal strength & dielectric specular (standard 0.45 for soft stylized character)
    mat = bpy.data.materials["M_Poppy"]
    for n in mat.node_tree.nodes:
        if n.type == "NORMAL_MAP":
            n.inputs["Strength"].default_value = 0.85
        elif n.type == "BSDF_PRINCIPLED":
            if "Specular IOR Level" in n.inputs:
                n.inputs["Specular IOR Level"].default_value = 0.45

    qa_rep = qa_check.run(objects=["Poppy"], profile="roblox")
    print("@@QA_STEP2@@", json.dumps(qa_rep))
    assert qa_rep["pass"], f"Step 2 QA failed: {qa_rep['errors']}"

    out_blend = os.path.join(OUT_DIR, "Poppy_step2.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    print("@@SAVED@@", out_blend)

    # Render a 2x2 verification sheet (Front, 3/4, Side, Back) of baked low-poly Poppy + ortho front/side measurement views!
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    try:
        scene.view_settings.view_transform = "Khronos PBR Neutral"
    except TypeError:
        scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.05
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("BakePreviewWorld")
    scene.world = world
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.94, 0.92, 0.88, 1.0)
    bg.inputs["Strength"].default_value = 0.82

    for lname, loc, energy, color, sz in [
        ("KeyLight", (1.4, -2.2, 2.0), 145.0, (1.0, 0.97, 0.92), 1.4),
        ("FillLight", (-1.8, -1.5, 1.1), 85.0, (0.96, 0.96, 1.0), 1.6),
        ("RimLight", (0.2, 2.2, 1.9), 100.0, (1.0, 0.95, 0.90), 1.2),
    ]:
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.size = sz
        lo_l = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo_l)
        lo_l.location = loc
        lo_l.rotation_euler = (Vector((0.0, 0.0, 0.58)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("BakePreviewCam")
    cam_d.lens = 55
    cam = bpy.data.objects.new("BakePreviewCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    shots = [
        ("bake_front", Vector((0.0, -2.15, 0.62)), Vector((0.0, 0.0, 0.58))),
        ("bake_3q", Vector((1.20, -1.78, 0.68)), Vector((0.0, 0.0, 0.58))),
        ("bake_side", Vector((2.15, 0.0, 0.62)), Vector((0.0, 0.0, 0.58))),
        ("bake_back", Vector((0.0, 2.15, 0.62)), Vector((0.0, 0.0, 0.58))),
    ]
    tiles = []
    for tag, pos_c, tgt_c in shots:
        cam.location = pos_c
        cam.rotation_euler = (tgt_c - pos_c).to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(SCRATCH, f"{tag}.png")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p)
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        tiles.append(buf.reshape(h, w, 4).copy())
        bpy.data.images.remove(im)

    top_row = np.concatenate([tiles[0], tiles[1]], axis=1)
    bot_row = np.concatenate([tiles[2], tiles[3]], axis=1)
    sheet = np.concatenate([bot_row, top_row], axis=0)
    sh_im = bpy.data.images.new("Poppy_Bake_Verify", width=sheet.shape[1], height=sheet.shape[0], alpha=False)
    sh_im.pixels.foreach_set(sheet.ravel())
    sheet_path = os.path.join(SCRATCH, "poppy_bake_verify.png")
    sh_im.filepath_raw = sheet_path
    sh_im.file_format = "PNG"
    sh_im.save()
    bpy.data.images.remove(sh_im)
    print("@@BAKE_VERIFY@@", sheet_path)


if __name__ == "__main__":
    main()
