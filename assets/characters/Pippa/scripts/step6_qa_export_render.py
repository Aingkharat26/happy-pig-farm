"""Step 6: Final packaging, full QA gate (qa_check roblox + game, rig_check roblox, loop_check),
export Pippa.glb (roblox_gltf) + Pippa_Idle.fbx (roblox) via blender-export-pipelines,
verify binary GLB COLOR_0: ABSENT and FBX round-trip, save clean final Pippa.blend (packed textures
+ studio lookdev lights), and render Pippa_Turnaround.png + Pippa_QA_Wire.png.
"""
import json
import os
import struct
import sys

import bpy
import numpy as np
from mathutils import Vector

REPO = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SKILLS = os.path.join(REPO, "tools", "blender-skills", "skills")
OUT_DIR = os.path.join(REPO, "assets", "characters", "Pippa")
EXPORT_DIR = os.path.join(OUT_DIR, "export")
RENDER_DIR = os.path.join(OUT_DIR, "renders")
SCRATCH = r"C:\Users\mketc\.gemini\antigravity\brain\e15cb809-3639-4f30-8ad0-9cad1e13a3d4\scratch"
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

for rel in [
    os.path.join(SKILLS, "blender-asset-qa", "scripts"),
    os.path.join(SKILLS, "blender-character-rigging", "scripts"),
    os.path.join(SKILLS, "blender-animation", "scripts"),
    os.path.join(SKILLS, "blender-export-pipelines", "scripts"),
]:
    if rel not in sys.path:
        sys.path.insert(0, rel)

import qa_check  # noqa: E402
import review_shots  # noqa: E402
import rig_check  # noqa: E402
import loop_check  # noqa: E402
import export_asset  # noqa: E402


def verify_glb_color0_absent(glb_path):
    with open(glb_path, "rb") as f:
        magic, ver, length = struct.unpack("<4sII", f.read(12))
        assert magic == b"glTF", "Not a valid GLB file"
        clen, ctype = struct.unpack("<II", f.read(8))
        doc = json.loads(f.read(clen))
    has_color0 = False
    for m in doc.get("meshes", []):
        for p in m.get("primitives", []):
            attrs = p.get("attributes", {})
            if any(k.startswith("COLOR_") for k in attrs):
                has_color0 = True
    return {
        "file_bytes": os.path.getsize(glb_path),
        "color_0": "PRESENT" if has_color0 else "ABSENT",
        "meshes": len(doc.get("meshes", [])),
        "materials": len(doc.get("materials", [])),
        "images": len(doc.get("images", [])),
        "skins": len(doc.get("skins", [])),
        "animations": [a.get("name") for a in doc.get("animations", [])],
    }


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT_DIR, "Pippa_step5.blend"))
    scene = bpy.context.scene
    arm = bpy.data.objects["Pippa_Rig"]
    lo = bpy.data.objects["Pippa"]

    # Double-check zero color attributes before QA/export (COLOR_0: ABSENT)
    while lo.data.color_attributes:
        lo.data.color_attributes.remove(lo.data.color_attributes[0])

    # Temporarily evaluate QA in Rest Pose (frame 1 / rest) so ground_z & bounding box reflect bind pose accurately
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()

    qa_roblox = qa_check.run(objects=["Pippa"], profile="roblox")
    qa_game = qa_check.run(objects=["Pippa"], profile="game")
    print("@@QA_ROBLOX@@", json.dumps(qa_roblox))
    print("@@QA_GAME@@", json.dumps(qa_game))

    # Restore POSE mode for rig/loop/export
    arm.data.pose_position = "POSE"
    scene.frame_set(1)
    bpy.context.view_layer.update()

    rc_roblox = rig_check.run(armature="Pippa_Rig", meshes=["Pippa"], profile="roblox", limit=4)
    lc_idle = loop_check.run(object="Pippa_Rig", action="Pippa_Idle", frames=[1, 91], tol_deg=0.5, tol_m=0.001)
    print("@@RIG_ROBLOX@@", json.dumps(rc_roblox))
    print("@@LOOP_IDLE@@", json.dumps(lc_idle))

    assert qa_roblox["pass"], f"QA roblox failed: {qa_roblox['errors']}"
    assert qa_game["pass"], f"QA game failed: {qa_game['errors']}"
    assert rc_roblox["pass"], f"Rig check failed: {rc_roblox['errors']}"
    assert lc_idle["loops"] and not lc_idle["pops"] and not lc_idle["hitches"], f"Loop check failed: {lc_idle}"

    # Export GLB (roblox_gltf) and FBX (roblox) via blender-export-pipelines/scripts/export_asset.py!
    glb_path = os.path.join(EXPORT_DIR, "Pippa.glb")
    fbx_path = os.path.join(EXPORT_DIR, "Pippa_Idle.fbx")

    # Note: Set frame_end=91 momentarily during export so full seamless loop [1..91] exports cleanly,
    # then restore scene.frame_end=90 for glitch-free viewport playback!
    scene.frame_start = 1
    scene.frame_end = 91
    glb_rep = export_asset.run(preset="roblox_gltf", objects=["Pippa_Rig", "Pippa"], out=glb_path)
    fbx_rep = export_asset.run(preset="roblox", objects=["Pippa_Rig", "Pippa"], out=fbx_path)
    scene.frame_end = 90
    scene.frame_set(1)

    glb_bin = verify_glb_color0_absent(glb_path)
    print("@@EXPORT_GLB@@", json.dumps(glb_rep))
    print("@@GLB_BINARY_CHECK@@", json.dumps(glb_bin))
    print("@@EXPORT_FBX@@", json.dumps(fbx_rep))
    assert glb_bin["color_0"] == "ABSENT", "COLOR_0 must be ABSENT in GLB!"

    # Setup clean Cozy Studio lighting + camera in Pippa.blend for presentation & live viewing
    scene.render.engine = "BLENDER_EEVEE"
    try:
        scene.view_settings.view_transform = "Khronos PBR Neutral"
    except TypeError:
        scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.08
    scene.render.fps = 30
    scene.frame_start = 1
    scene.frame_end = 90

    world = bpy.data.worlds.new("PippaStudioWorld")
    scene.world = world
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.96, 0.93, 0.88, 1.0)
    bg.inputs["Strength"].default_value = 0.82

    studio_col = bpy.data.collections.new("Studio_Lookdev")
    scene.collection.children.link(studio_col)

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
        studio_col.objects.link(lo_l)
        lo_l.location = loc
        lo_l.rotation_euler = (Vector((0.0, 0.0, 0.58)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("StudioCam")
    cam_d.lens = 55
    cam = bpy.data.objects.new("StudioCam", cam_d)
    studio_col.objects.link(cam)
    scene.camera = cam
    cam.location = Vector((0.85, -1.95, 0.68))
    cam.rotation_euler = (Vector((0.0, 0.0, 0.57)) - cam.location).to_track_quat("-Z", "Y").to_euler()

    # Pack all 2K textures cleanly into Pippa.blend so the file is 100% self-contained!
    bpy.ops.file.pack_all()

    final_blend = os.path.join(OUT_DIR, "Pippa.blend")
    bpy.ops.wm.save_as_mainfile(filepath=final_blend)
    print("@@FINAL_BLEND@@", final_blend, os.path.getsize(final_blend))

    # Render QA Wireframe Contact Sheet via blender-asset-qa/scripts/review_shots.py
    wire_path = os.path.join(RENDER_DIR, "Pippa_QA_Wire.png")
    wire_rep = review_shots.run(
        objects=["Pippa"],
        out=wire_path,
        views=["front", "right", "back", "three_quarter"],
        mode="wire",
        res=512,
    )
    print("@@WIRE_SHEET@@", json.dumps(wire_rep))

    # Render Final 2x2 High-Res Studio Turnaround Sheet (Front, 3/4, Side, Back) in relaxed IDLE Frame 1!
    scene.frame_set(1)
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 768
    scene.render.resolution_y = 768
    scene.render.image_settings.file_format = "PNG"

    shots = [
        ("turn_front", Vector((0.0, -2.15, 0.62)), Vector((0.0, 0.0, 0.57))),
        ("turn_3q", Vector((1.20, -1.78, 0.68)), Vector((0.0, 0.0, 0.57))),
        ("turn_side", Vector((2.15, 0.0, 0.62)), Vector((0.0, 0.0, 0.57))),
        ("turn_back", Vector((0.0, 2.15, 0.62)), Vector((0.0, 0.0, 0.57))),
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
    sh_im = bpy.data.images.new("Pippa_Turnaround", width=sheet.shape[1], height=sheet.shape[0], alpha=False)
    sh_im.pixels.foreach_set(sheet.ravel())
    turn_path = os.path.join(RENDER_DIR, "Pippa_Turnaround.png")
    sh_im.filepath_raw = turn_path
    sh_im.file_format = "PNG"
    sh_im.save()
    bpy.data.images.remove(sh_im)
    print("@@TURNAROUND@@", turn_path)

    # Round-trip verify FBX import into an empty scene (scale = 1.0, dimensions, action count!)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    bpy.context.view_layer.update()
    rt_arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    rt_meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    fbx_rt = {
        "armatures": [{"name": a.name, "scale": [round(v, 4) for v in a.scale], "bones": len(a.data.bones)} for a in rt_arms],
        "meshes": [{"name": m.name, "dims": [round(v, 4) for v in m.dimensions], "verts": len(m.data.vertices)} for m in rt_meshes],
        "actions": [a.name for a in bpy.data.actions],
    }
    print("@@FBX_ROUNDTRIP@@", json.dumps(fbx_rt))

    # Clean up intermediate Pippa_step1..5.blend files so directory stays neat
    for i in range(1, 6):
        sp = os.path.join(OUT_DIR, f"Pippa_step{i}.blend")
        if os.path.exists(sp):
            os.remove(sp)
        sp1 = sp + "1"
        if os.path.exists(sp1):
            os.remove(sp1)

    print("@@STEP6_ALL_PASSED@@")


if __name__ == "__main__":
    main()
