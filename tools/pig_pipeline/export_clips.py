"""Parameterized exporter for Blender 5.3 pig actions (Idle, Walk, HappyHop) to Roblox KeyframeSequence JSON.

Usage (headless Blender 5.3):
  blender -b --factory-startup --python-exit-code 1 -P tools/pig_pipeline/export_clips.py -- \\
      --blend assets/pigs/GoldenSunPig/GoldenSunPig.blend \\
      --out-json assets/pigs/GoldenSunPig/exports/GoldenSunPig_RobloxClips.json
"""
import argparse
import json
import os
import sys

_TOOLS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)

from pig_pipeline import pig_common as pc  # noqa: E402

try:
    import bpy
except ImportError:
    bpy = None


def export_roblox_clips(
    out_json,
    blend=None,
    armature=None,
    species=None,
    clip_map=None,
    fps=30.0,
    step=2,
):
    """Export Idle/Walk/HappyHop bone pose curves to compact Roblox KeyframeSequence JSON."""
    if blend:
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend))

    rig = pc.find_armature(species=species, name=armature)
    if rig is None:
        raise RuntimeError(f"Armature not found (armature={armature!r}, species={species!r})")

    scene = bpy.context.scene
    clips_spec = clip_map if clip_map is not None else pc.DEFAULT_CLIPS

    order = []
    parents = {}

    def _visit(b):
        order.append(b.name)
        parents[b.name] = b.parent.name if b.parent else "RootPart"
        for ch in b.children:
            _visit(ch)

    for b in rig.data.bones:
        if b.parent is None:
            _visit(b)

    prev_pose = rig.data.pose_position
    ad = rig.animation_data
    prev_act = ad.action if ad else None
    prev_slot = getattr(ad, "action_slot", None) if ad else None
    prev_mutes = [(tr, tr.mute) for tr in (ad.nla_tracks if ad else [])]
    prev_frame = scene.frame_current

    rig.data.pose_position = "POSE"
    clips = {}
    try:
        for act_name, rb_name, f_start, f_end, is_loop in clips_spec:
            act = bpy.data.actions.get(act_name)
            if act is None:
                raise RuntimeError(f"Required action {act_name!r} not found in blend file")
            if rig.animation_data is None:
                rig.animation_data_create()
            for tr in rig.animation_data.nla_tracks:
                tr.mute = True
            rig.animation_data.action = act
            if hasattr(act, "slots") and len(act.slots) > 0:
                rig.animation_data.action_slot = act.slots[0]

            sample_frames = sorted(set(range(f_start, f_end + 1, step)) | {f_start, f_end})
            frames_out = []
            for f in sample_frames:
                scene.frame_set(f)
                bpy.context.view_layer.update()
                t_sec = round((f - f_start) / float(fps), 4)
                bmap = {}
                for bname in order:
                    pb = rig.pose.bones[bname]
                    loc, rot, _ = pb.matrix_basis.decompose()
                    if f in (f_start, f_end) or loc.length > 1e-4 or abs(1.0 - abs(rot.w)) > 1e-4:
                        bmap[bname] = [
                            round(loc.x, 5), round(loc.y, 5), round(loc.z, 5),
                            round(rot.x, 5), round(rot.y, 5), round(rot.z, 5), round(rot.w, 5),
                        ]
                frames_out.append([t_sec, bmap])

            clips[rb_name] = {"loop": is_loop, "frames": frames_out}
    finally:
        if ad:
            ad.action = prev_act
            if hasattr(ad, "action_slot"):
                try:
                    ad.action_slot = prev_slot
                except Exception:
                    pass
            for tr, m in prev_mutes:
                tr.mute = m
        rig.data.pose_position = prev_pose
        scene.frame_set(prev_frame)
        bpy.context.view_layer.update()

    payload = {"parents": parents, "order": order, "clips": clips}
    out_abs = os.path.abspath(out_json)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    with open(out_abs, "w", encoding="utf-8") as fp:
        json.dump(payload, fp, separators=(",", ":"))

    return {
        "ok": True,
        "out_json": out_abs,
        "bytes": os.path.getsize(out_abs),
        "armature": rig.name,
        "bones": len(order),
        "clips": list(clips.keys()),
    }


def build_parser():
    p = argparse.ArgumentParser(
        description="Export Blender 5.3 pig Idle/Walk/HappyHop clips to Roblox KeyframeSequence JSON"
    )
    p.add_argument("--blend", default=None, help="Path to <Species>.blend (optional if opened via blender -b <file>)")
    p.add_argument("--out-json", default=None, help="Output JSON path (default: assets/pigs/<species>/exports/<species>_RobloxClips.json)")
    p.add_argument("--armature", default=None, help="Armature object name (auto-detected if omitted)")
    p.add_argument("--species", default=None, help="Optional species name to infer default --out-json and armature")
    p.add_argument("--fps", type=float, default=30.0, help="Animation FPS (default: 30.0)")
    p.add_argument("--step", type=int, default=2, help="Frame sampling stride (default: 2)")
    return p


def main(argv=None):
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    args = build_parser().parse_args(argv)
    if bpy is None:
        raise RuntimeError("This script must be run inside headless Blender (bpy not available).")

    out_json = args.out_json
    if not out_json:
        if args.species:
            out_json = os.path.join(
                pc.REPO_ROOT, "assets", "pigs", args.species, "exports", f"{args.species}_RobloxClips.json"
            )
        else:
            raise SystemExit("Either --out-json or --species must be provided.")

    res = export_roblox_clips(
        out_json=out_json,
        blend=args.blend,
        armature=args.armature,
        species=args.species,
        fps=args.fps,
        step=args.step,
    )
    print("@@JSON@@" + json.dumps(res))


if __name__ == "__main__":
    main()
