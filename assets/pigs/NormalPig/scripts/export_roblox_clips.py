"""Export NormalPig Blender 5.3 actions (Idle, Walk, HappyHop) to compact Roblox KeyframeSequence JSON."""
import json
import os
import bpy

ROOT_DIR = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\assets\pigs\NormalPig"
OUT_JSON = os.path.join(ROOT_DIR, "exports", "NormalPig_RobloxClips.json")

CLIP_MAP = [
    ("Idle", "01_Idle", 1, 60, True),
    ("Walk", "02_Walk", 1, 32, True),
    ("HappyHop", "06_HappyJump", 1, 40, True),
]


def main():
    rig = bpy.data.objects["NormalPig_Armature"]
    scene = bpy.context.scene
    fps = 30.0

    # Topological bone order (parents before children)
    order = []
    parents = {}

    def visit(b):
        order.append(b.name)
        parents[b.name] = b.parent.name if b.parent else "RootPart"
        for ch in b.children:
            visit(ch)

    for b in rig.data.bones:
        if b.parent is None:
            visit(b)

    clips = {}
    for act_name, rb_name, f_start, f_end, is_loop in CLIP_MAP:
        act = bpy.data.actions[act_name]
        # Mute all NLA tracks so direct action evaluation is clean
        if rig.animation_data:
            for tr in rig.animation_data.nla_tracks:
                tr.mute = True
            rig.animation_data.action = act
            if hasattr(act, "slots") and len(act.slots) > 0:
                rig.animation_data.action_slot = act.slots[0]

        sample_frames = sorted(set(range(f_start, f_end + 1, 2)) | {f_start, f_end})
        frames_out = []
        for f in sample_frames:
            scene.frame_set(f)
            bpy.context.view_layer.update()
            t_sec = round((f - f_start) / fps, 4)
            bmap = {}
            for bname in order:
                pb = rig.pose.bones[bname]
                # Use matrix_basis directly (exact bone-local delta in rest bone axes = Roblox Bone.Transform!)
                loc, rot, _ = pb.matrix_basis.decompose()
                if f in (f_start, f_end) or loc.length > 1e-4 or abs(1.0 - abs(rot.w)) > 1e-4:
                    bmap[bname] = [
                        round(loc.x, 5), round(loc.y, 5), round(loc.z, 5),
                        round(rot.x, 5), round(rot.y, 5), round(rot.z, 5), round(rot.w, 5),
                    ]
            frames_out.append([t_sec, bmap])

        clips[rb_name] = {"loop": is_loop, "frames": frames_out}

    payload = {"parents": parents, "order": order, "clips": clips}
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as fp:
        json.dump(payload, fp, separators=(",", ":"))
    print("WROTE", OUT_JSON, "bytes=", os.path.getsize(OUT_JSON), "clips=", list(clips.keys()))


if __name__ == "__main__":
    main()
