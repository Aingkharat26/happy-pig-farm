"""Preview videos (headless): blender -b V2.blend -P v2_videos.py -- [names...]
Renders each clip straight to H.264 MP4 with a fixed three-quarter camera that frames both forms."""
import sys, os, math
sys.path.insert(0, r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts")
import bpy
from mathutils import Vector

ONLY = [999]
exec(open(r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts\v2_final.py", encoding='utf-8').read())

VID = RD.V2 + r"\videos"
os.makedirs(VID, exist_ok=True)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
RES = (1280, 720)
CLIPS = [  # name, action, first, last (inclusive), framing ('pig' | 'tiger' | 'both')
    ('Pig_Idle_Preview', 'PIG_IDLE', 1, 90, 'pig'),
    ('Pig_To_Tiger_Preview', 'TRANSFORM_PIG_TO_TIGER', 1, 150, 'both'),
    ('Tiger_Run_Preview', 'TIGER_RUN', 1, 96, 'tiger'),          # 4 loops of the 0.8 s cycle
    ('Tiger_To_Pig_Preview', 'TRANSFORM_TIGER_TO_PIG', 1, 150, 'both'),
    ('Full_Transformation_Loop', 'FULL_TRANSFORMATION_LOOP', 1, 480, 'both'),
]


def frame_box(kind):
    boxes = []
    for ta in ((0.0,) if kind == 'pig' else (1.0,) if kind == 'tiger' else (0.0, 1.0)):
        pose_rest(ta)
        boxes.append(bbox(char_objs()))
    lo = Vector([min(b[0][i] for b in boxes) for i in range(3)])
    hi = Vector([max(b[1][i] for b in boxes) for i in range(3)])
    lo.z = 0.0
    hi.z += 0.25 if kind != 'pig' else 0.1          # head room for the roar / jump / holo rings
    return lo, hi


def set_video(path):
    r = sc.render
    try:
        r.image_settings.media_type = 'VIDEO'
    except Exception:
        pass
    r.image_settings.file_format = 'FFMPEG'
    r.ffmpeg.format = 'MPEG4'
    r.ffmpeg.codec = 'H264'
    r.ffmpeg.constant_rate_factor = 'HIGH'
    r.ffmpeg.ffmpeg_preset = 'GOOD'
    r.ffmpeg.audio_codec = 'NONE'
    r.fps, r.fps_base = 30, 1.0
    r.resolution_x, r.resolution_y = RES
    r.resolution_percentage = 100
    r.film_transparent = False
    r.filepath = path


sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 16
c = cam()
for name, an, f0, f1, kind in CLIPS:
    if argv and name not in argv:
        continue
    lo, hi = frame_box(kind)
    place(c, TQ, (0, 0, 1), lo, hi, False, 1.0, 50)
    RD.look('dark', 0.5)
    act = bpy.data.actions[an]
    ad = arm.animation_data
    track = None
    span = act.frame_range[1] - act.frame_range[0]
    if f1 - f0 + 1 > span + 1:                     # loop a cycle with a repeated NLA strip (no keys are changed)
        ad.action = None
        track = ad.nla_tracks.new()
        track.name = 'VIDEO_LOOP_TEMP'
        st = track.strips.new(an, int(act.frame_range[0]), act)
        try:
            st.action_slot = act.slots[0]
        except Exception:
            pass
        st.repeat = math.ceil((f1 - f0 + 1) / span)
        st.extrapolation = 'HOLD'
    else:
        ad.action = act
        ad.action_slot = act.slots[0]
    sc.frame_start, sc.frame_end = f0, f1
    out = VID + "\\" + name + ".mp4"
    set_video(out)
    bpy.ops.render.render(animation=True)
    if track:
        ad.nla_tracks.remove(track)
    print('@@VIDEO', name, os.path.exists(out), os.path.getsize(out) if os.path.exists(out) else 0, flush=True)
print('@@DONE', flush=True)
