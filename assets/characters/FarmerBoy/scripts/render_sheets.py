"""Render studio QA & showcase contact sheets for FarmerBoy from FarmerBoy.blend:
  1. renders/FarmerBoy_Turnaround.png   (2x2: Front, 3/4 Front, Left Side, 3/4 Back)
  2. renders/FarmerBoy_Hands5Fingers.png (1x2 close-up: Left Hand + Right Hand proving 5 distinct fingers each)
  3. renders/FarmerBoy_AnimPreview.png  (3x3 contact sheet: Idle / Wave / HappyBounce key poses)

Run headless:
  blender -b FarmerBoy.blend --factory-startup --python-exit-code 1 -P render_sheets.py
"""
import math
import os
import tempfile

import bpy
import numpy as np
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPT_DIR)
RENDERS_DIR = os.path.join(ROOT_DIR, "renders")
os.makedirs(RENDERS_DIR, exist_ok=True)


def setup_studio_scene():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False

    # Bright cheerful AgX studio look
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except TypeError:
        scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.16

    # Clean bright cheerful sky-cream studio world
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.90, 0.93, 0.97, 1.0)
    bg.inputs["Strength"].default_value = 0.78
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Soft light neutral studio floor disc for subtle contact shadow under boots
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=4.5, fill_type="NGON", location=(0, 0, -0.001))
    floor = bpy.context.active_object
    floor.name = "_StudioFloor"
    fmat = bpy.data.materials.new("_StudioFloorMat")
    bsdf = next(n for n in fmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.92, 0.94, 0.97, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    floor.data.materials.append(fmat)

    # 3-point + soft face-fill warm studio lighting
    def add_area(name, loc, target, energy, size, color):
        ldata = bpy.data.lights.new(name, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        scene.collection.objects.link(lobj)
        lobj.location = Vector(loc)
        direction = Vector(target) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lobj

    add_area("_KeyLight",  (-1.8, -2.5, 2.4), (0, 0, 0.66), 165.0, 1.8, (1.00, 0.97, 0.92))
    add_area("_FillLight", ( 2.2, -2.0, 1.7), (0, 0, 0.66), 105.0, 2.4, (0.92, 0.96, 1.00))
    add_area("_RimLight",  ( 0.5,  2.5, 2.2), (0, 0, 0.72), 130.0, 1.6, (1.00, 0.98, 0.93))
    add_area("_LowFill",   ( 0.0, -2.3, 0.55),(0, 0, 0.68),  48.0, 2.0, (1.00, 0.97, 0.94))

    # Camera
    cam_data = bpy.data.cameras.new("_StudioCam")
    cam_data.lens = 55.0
    cam_obj = bpy.data.objects.new("_StudioCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def aim_camera(cam_obj, loc, target, lens=55.0):
    cam_obj.data.lens = lens
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def render_tile(cam_obj, loc, target, res_x, res_y, lens=55.0) -> np.ndarray:
    scene = bpy.context.scene
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    aim_camera(cam_obj, loc, target, lens=lens)

    tmp = os.path.join(tempfile.gettempdir(), "fb_tile.png")
    scene.render.filepath = tmp
    bpy.ops.render.render(write_still=True)

    img = bpy.data.images.load(tmp, check_existing=False)
    arr = np.empty(res_x * res_y * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return arr.reshape((res_y, res_x, 4))


def save_grid(tiles_rows, out_path, gap=12, bg=(0.14, 0.16, 0.20, 1.0)):
    """Compose a list of rows (top-to-bottom visually) of (H, W, 4) bottom-up numpy arrays into a PNG."""
    n_rows = len(tiles_rows)
    n_cols = len(tiles_rows[0])
    th, tw, _ = tiles_rows[0][0].shape
    out_w = n_cols * tw + (n_cols + 1) * gap
    out_h = n_rows * th + (n_rows + 1) * gap
    canvas = np.empty((out_h, out_w, 4), dtype=np.float32)
    canvas[:, :] = np.array(bg, dtype=np.float32)

    for r_vis, row in enumerate(tiles_rows):
        # r_vis=0 is TOP row -> highest Y in bottom-up image coordinates
        r_bot = n_rows - 1 - r_vis
        y0 = gap + r_bot * (th + gap)
        for c, tile in enumerate(row):
            x0 = gap + c * (tw + gap)
            canvas[y0:y0 + th, x0:x0 + tw, :] = tile

    img = bpy.data.images.new(name="_GridOut", width=out_w, height=out_h, alpha=True)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(np.clip(canvas, 0.0, 1.0).ravel())
    img.filepath_raw = out_path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    print(f"[render_sheets] Saved {out_path} ({out_w}x{out_h})")


def set_rest_pose(arm_obj):
    arm_obj.data.pose_position = "REST"
    bpy.context.view_layer.update()


def set_action_frame(arm_obj, action_name: str, frame: int):
    arm_obj.data.pose_position = "POSE"
    act = bpy.data.actions[action_name]
    arm_obj.animation_data.action = act
    slot = next((s for s in act.slots if s.target_id_type == "OBJECT"), None)
    arm_obj.animation_data.action_slot = slot
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()


def main():
    cam = setup_studio_scene()
    arm_obj = bpy.data.objects["FarmerBoy_Armature"]
    floor = bpy.data.objects["_StudioFloor"]

    # ------------------------------------------------------------------
    # 1. Turnaround Sheet (2x2: Front, 3/4 Front, Left Side, 3/4 Back) in clean Rest A-Pose
    # ------------------------------------------------------------------
    set_rest_pose(arm_obj)
    target = (0.0, 0.0, 0.66)
    dist = 2.65
    z_cam = 0.72
    views = [
        ("Front",     (0.0, -dist, z_cam)),
        ("3/4 Front", (-dist * 0.62, -dist * 0.78, z_cam + 0.06)),
        ("Left Side", (dist, 0.0, z_cam)),
        ("3/4 Back",  (dist * 0.58, dist * 0.81, z_cam + 0.08)),
    ]
    t_tiles = [render_tile(cam, pos, target, 760, 760, lens=58.0) for _, pos in views]
    save_grid(
        [[t_tiles[0], t_tiles[1]],
         [t_tiles[2], t_tiles[3]]],
        os.path.join(RENDERS_DIR, "FarmerBoy_Turnaround.png"),
    )

    # ------------------------------------------------------------------
    # 2. Close-Up 5-Finger Hands Verification Sheet (Left Hand + Right Hand)
    # ------------------------------------------------------------------
    set_rest_pose(arm_obj)
    # Hide floor slightly or leave clean; frame each open hand super closely from palm-front!
    floor.hide_render = True
    # Compute exact hand centers from bones (Hand.L/R tail is palm knuckle center)
    h_tiles = []
    for sfx, sx in ((".L", +1.0), (".R", -1.0)):
        hb = arm_obj.data.bones[f"Hand{sfx}"]
        m2 = arm_obj.data.bones[f"Middle_01{sfx}"]
        # Focus slightly past palm center toward the 5 fanned fingers!
        focus = (hb.head_local + hb.tail_local + m2.tail_local) / 3.0
        # Place camera directly in front of the open palm (-Y, slightly inward) so all 5 fingers fan cleanly!
        cam_pos = focus + Vector((-sx * 0.09, -0.34, -0.05))
        h_tiles.append(render_tile(cam, cam_pos, focus, 800, 800, lens=65.0))
    save_grid(
        [[h_tiles[0], h_tiles[1]]],
        os.path.join(RENDERS_DIR, "FarmerBoy_Hands5Fingers.png"),
    )
    floor.hide_render = False

    # ------------------------------------------------------------------
    # 3. Animation Preview Contact Sheet (3x3: Idle / Wave / HappyBounce key poses)
    # ------------------------------------------------------------------
    anim_rows = []
    specs = [
        ("Idle",        [1, 16, 45]),
        ("Wave",        [1, 12, 24]),
        ("HappyBounce", [1, 18, 28]),
    ]
    cam_anim = (-0.85, -2.55, 0.78)
    for act_name, frames in specs:
        row = []
        for f in frames:
            set_action_frame(arm_obj, act_name, f)
            row.append(render_tile(cam, cam_anim, (0.0, 0.0, 0.68), 540, 540, lens=54.0))
        anim_rows.append(row)
    save_grid(anim_rows, os.path.join(RENDERS_DIR, "FarmerBoy_AnimPreview.png"))
    print("[render_sheets] All 3 showcase sheets rendered successfully!")


if __name__ == "__main__":
    main()
