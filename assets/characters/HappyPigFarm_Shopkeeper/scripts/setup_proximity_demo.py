"""
Setup `NPC_Origin`, `Player_Proxy`, Custom Properties (`GreetDistance=3.0`, `ResetDistance=4.0`),
Demo Timeline (`1..380` @ 30fps) with Timeline Markers, and embed `Proximity_Greeting.py`
into the Blender .blend Text Block!
"""
import os
import bpy

PROX_SCRIPT_PATH = r"D:\ModelPigHappyPigFarm\HappyPigFarm_Shopkeeper\scripts\Proximity_Greeting.py"


def get_or_create_col(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def setup_proximity_and_demo():
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.frame_start = 1
    scene.frame_end = 380

    col_rig = get_or_create_col("02_Rig_And_Proxies")

    # Remove old proxies if re-running
    for nm in ("NPC_Origin", "Player_Proxy"):
        old = bpy.data.objects.get(nm)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)

    # 1. NPC_Origin at character base (0, 0, 0) with editable Custom Properties!
    npc_origin = bpy.data.objects.new("NPC_Origin", None)
    npc_origin.empty_display_type = 'PLAIN_AXES'
    npc_origin.empty_display_size = 0.35
    npc_origin.location = (0.0, 0.0, 0.0)
    npc_origin.show_name = True
    col_rig.objects.link(npc_origin)

    # Editable Custom Properties: GreetDistance = 3.0m, ResetDistance = 4.0m
    npc_origin["GreetDistance"] = 3.0
    npc_origin.id_properties_ui("GreetDistance").update(
        min=0.5, max=15.0, soft_min=1.0, soft_max=8.0,
        description="XY distance (meters) at which Shopkeeper triggers Greet once"
    )
    npc_origin["ResetDistance"] = 4.0
    npc_origin.id_properties_ui("ResetDistance").update(
        min=1.0, max=20.0, soft_min=1.5, soft_max=10.0,
        description="XY distance (meters) Player_Proxy must exceed before Greet can trigger again"
    )
    # Live status debug readouts
    npc_origin["_State"] = "READY"
    npc_origin["_XY_Distance"] = 5.5
    npc_origin["_GreetCount"] = 0

    # 2. Player_Proxy Empty (with separate editable Action `Player_Proxy_Demo`!)
    proxy = bpy.data.objects.new("Player_Proxy", None)
    proxy.empty_display_type = 'SPHERE'
    proxy.empty_display_size = 0.28
    proxy.location = (0.0, -5.5, 0.0)
    proxy.show_name = True
    col_rig.objects.link(proxy)

    old_act = bpy.data.actions.get("Player_Proxy_Demo")
    if old_act:
        bpy.data.actions.remove(old_act, do_unlink=True)
    demo_act = bpy.data.actions.new("Player_Proxy_Demo")
    demo_act.use_fake_user = True
    proxy.animation_data_create()
    proxy.animation_data.action = demo_act
    if hasattr(demo_act, "slots"):
        slot = demo_act.slots.new(id_type='OBJECT', name=proxy.name)
        proxy.animation_data.action_slot = slot

    # Demo Timeline keyframes (1..380 @ 30fps):
    # Walk in (1..45) -> crosses 3m at ~frame 33 (Greet #1!)
    # Stand close (45..155) -> finishes Greet #1 at ~105, stays Idle!
    # Walk out (155..215) -> crosses 4m at ~frame 193 (Resets!)
    # Walk back in (215..265) -> crosses 3m at ~frame 251 (Greet #2!)
    # Stand close (265..380) -> finishes Greet #2 at ~323, stays Idle!
    waypoints = [
        (1,   (0.0, -5.5, 0.0)),
        (45,  (0.0, -2.0, 0.0)),
        (155, (0.0, -2.0, 0.0)),
        (215, (0.0, -5.2, 0.0)),
        (265, (0.0, -2.1, 0.0)),
        (380, (0.0, -2.1, 0.0)),
    ]
    for f, loc in waypoints:
        proxy.location = loc
        proxy.keyframe_insert(data_path="location", frame=f)

    # Set linear/smooth predictable interpolation on Player_Proxy_Demo
    fcurves = []
    if hasattr(demo_act, "layers"):
        for layer in demo_act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    fcurves.extend(bag.fcurves)
    for fc in fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'

    # 3. Timeline Markers at all key beats!
    scene.timeline_markers.clear()
    markers = [
        (1,   "01_Start_Outside_5.5m"),
        (33,  "02_Enter_3m_Greet1"),
        (105, "03_Greet1_Done_Idle"),
        (155, "04_Leave_Start"),
        (193, "05_Exit_4m_Reset"),
        (251, "06_ReEnter_3m_Greet2"),
        (323, "07_Greet2_Done_Idle"),
    ]
    for f, label in markers:
        scene.timeline_markers.new(label, frame=f)

    # 4. Embed `Proximity_Greeting.py` as Blender Python Text Block!
    txt_name = "Proximity_Greeting.py"
    old_txt = bpy.data.texts.get(txt_name)
    if old_txt:
        bpy.data.texts.remove(old_txt, do_unlink=True)
    txt = bpy.data.texts.new(txt_name)
    with open(PROX_SCRIPT_PATH, "r", encoding="utf-8") as fp:
        src_code = fp.read()
    txt.from_string(src_code)
    txt.use_module = False

    # Execute the embedded text block TWICE to verify idempotency (no double registration!)
    ns = {"__name__": "__main__"}
    exec(txt.as_string(), ns)
    exec(txt.as_string(), ns)

    handlers_count = sum(
        1 for fn in bpy.app.handlers.frame_change_post
        if getattr(fn, "_happy_pig_farm_proximity_greeting_handler", False)
    )
    print(f"EMBEDDED '{txt_name}' | Active handlers after 2x run = {handlers_count} (must be 1!)")

    # 5. Simulate full timeline playback 1..380 and verify BOTH Greet #1 and Greet #2 fire!
    events = []
    last_mode = None
    for f in range(1, 381):
        scene.frame_set(f)
        cur_mode = npc_origin["_State"]
        if cur_mode != last_mode:
            events.append((f, cur_mode, npc_origin["_XY_Distance"], npc_origin["_GreetCount"]))
            last_mode = cur_mode

    print("DEMO TIMELINE PLAYBACK TRACE (frames 1..380):")
    for ev in events:
        print(f"  Frame {ev[0]:3d}: State={ev[1]:14s} | XY_Dist={ev[2]:.2f}m | GreetCount={ev[3]}")
    scene.frame_set(1)


if __name__ == "__main__":
    setup_proximity_and_demo()
