"""
===============================================================================
Happy Pig Farm — Shopkeeper Proximity Greeting Controller (Blender 5.2+)
===============================================================================
วิธีเปิดใช้งาน (How to enable):
  1. เปิด Scripting workspace หรือ Text Editor แล้วเลือก Text Block:
     `Proximity_Greeting.py`
  2. กดปุ่ม Run Script (หรือกด Alt+P) เพื่อลงทะเบียนตัวตรวจจับระยะ
     * สามารถกด Run Script ซ้ำได้ตลอด — สคริปต์จะถอด handler เดิมออกก่อนเสมอ
       จึงไม่มีการลงทะเบียนซ้อน (100% idempotent)
  3. กด Play (Spacebar) ตั้งแต่เฟรม 1 เพื่อดู Timeline สาธิต:
     - Player_Proxy เดินเข้ามาในระยะ <= GreetDistance (3.0 m) -> แม่ค้าทักทายรอบที่ 1
     - Player_Proxy ยืนรอใกล้ ๆ -> แม่ค้ากลับสู่ท่า Idle นิ่ง ๆ ไม่ทักซ้ำ
     - Player_Proxy เดินออกไปพ้นระยะ > ResetDistance (4.0 m) -> รีเซ็ตสถานะพร้อมทักใหม่
     - Player_Proxy เดินกลับเข้ามา <= 3.0 m อีกครั้ง -> แม่ค้าทักทายรอบที่ 2!

การปรับค่าระยะ & ทดลองลากเอง (Customizing & Manual Drag Test):
  - เลือก Empty `NPC_Origin` -> Object Properties -> Custom Properties:
      * GreetDistance (ค่าเริ่มต้น 3.0 เมตร)
      * ResetDistance (ค่าเริ่มต้น 4.0 เมตร)
  - ต้องการทดลองลาก `Player_Proxy` เอง:
      * เลือก `Player_Proxy` -> เปิด Action Editor หรือ Dope Sheet แล้วกดปิด/Unlink
        Action `Player_Proxy_Demo` (หรือ Mute แทร็กคีย์เฟรม)
      * กด Play (Spacebar) แล้วใช้ G (Shift+Z) ลาก `Player_Proxy` เข้า-ออกบนระนาบ XY
===============================================================================
"""
import math
import bpy

NPC_ORIGIN_NAME = "NPC_Origin"
PLAYER_PROXY_NAME = "Player_Proxy"
RIG_NAME = "Shopkeeper_Rig"
GREET_TRACK_NAME = "NLA_Greet_Trigger"
GREET_STRIP_NAME = "Greet_Once"

GREET_DURATION_FRAMES = 72  # Greet action frames 1..73 (2.4s @ 30fps)
BLEND_IN_FRAMES = 6.0
BLEND_OUT_FRAMES = 8.0

HANDLER_TAG = "_happy_pig_farm_proximity_greeting_handler"

# Runtime state dictionary
_STATE = {
    "mode": "READY",        # READY | GREETING | COOLDOWN_CLOSE
    "greet_start": -999,
    "greet_end": -999,
    "last_frame": -999,
    "greet_count": 0,
    "was_outside": True,
}


def _get_xy_distance(npc_obj, proxy_obj):
    p_npc = npc_obj.matrix_world.translation
    p_ply = proxy_obj.matrix_world.translation
    return math.hypot(p_ply.x - p_npc.x, p_ply.y - p_npc.y)


def _get_thresholds(npc_obj):
    greet_dist = float(npc_obj.get("GreetDistance", 3.0))
    reset_dist = float(npc_obj.get("ResetDistance", 4.0))
    if reset_dist < greet_dist:
        reset_dist = greet_dist + 0.5
    return greet_dist, reset_dist


def _get_greet_strip():
    arm = bpy.data.objects.get(RIG_NAME)
    if not arm or not arm.animation_data:
        return None
    tr = arm.animation_data.nla_tracks.get(GREET_TRACK_NAME)
    if not tr:
        return None
    return tr.strips.get(GREET_STRIP_NAME)


def _reset_controller(strip, npc_obj=None, dist=None, greet_dist=3.0):
    _STATE["greet_start"] = -999
    _STATE["greet_end"] = -999
    _STATE["greet_count"] = 0
    # If Player_Proxy starts already outside GreetDistance, arm as READY; else wait for exit
    if dist is None or dist > greet_dist:
        _STATE["mode"] = "READY"
        _STATE["was_outside"] = True
    else:
        _STATE["mode"] = "COOLDOWN_CLOSE"
        _STATE["was_outside"] = False
    if strip:
        strip.mute = True
        strip.influence = 1.0
        strip.blend_in = BLEND_IN_FRAMES
        strip.blend_out = BLEND_OUT_FRAMES
    if npc_obj is not None:
        npc_obj["_State"] = _STATE["mode"]
        npc_obj["_GreetCount"] = 0
        if dist is not None:
            npc_obj["_XY_Distance"] = round(dist, 3)


def proximity_greeting_handler(scene, depsgraph=None):
    npc_obj = bpy.data.objects.get(NPC_ORIGIN_NAME)
    proxy_obj = bpy.data.objects.get(PLAYER_PROXY_NAME)
    strip = _get_greet_strip()
    if not npc_obj or not proxy_obj or not strip:
        return

    frame = scene.frame_current
    greet_dist, reset_dist = _get_thresholds(npc_obj)
    dist = _get_xy_distance(npc_obj, proxy_obj)

    # Reset cleanly when rewinding / looping back to start of timeline
    if frame <= scene.frame_start or frame < _STATE["last_frame"] - 2:
        _reset_controller(strip, npc_obj, dist, greet_dist)
        _STATE["last_frame"] = frame
        return

    mode = _STATE["mode"]

    if mode == "READY":
        if dist <= greet_dist and _STATE["was_outside"]:
            # Trigger ONE smooth Idle -> Greet -> Idle cycle via native NLA strip!
            _STATE["mode"] = "GREETING"
            _STATE["greet_start"] = frame
            _STATE["greet_end"] = frame + GREET_DURATION_FRAMES
            _STATE["greet_count"] += 1
            _STATE["was_outside"] = False

            strip.use_animated_influence = False
            strip.use_animated_time = False
            strip.blend_in = BLEND_IN_FRAMES
            strip.blend_out = BLEND_OUT_FRAMES
            strip.influence = 1.0
            strip.frame_start = float(frame)
            strip.frame_end = float(frame + GREET_DURATION_FRAMES)
            strip.mute = False
            print(f"[Proximity_Greeting] Frame {frame}: Player entered {dist:.2f}m (<= {greet_dist:.2f}m) -> Greet #{_STATE['greet_count']} triggered!")
        elif dist > greet_dist:
            _STATE["was_outside"] = True

    elif mode == "GREETING":
        if frame > _STATE["greet_end"]:
            # Greet completed -> mute overlay so Idle loops cleanly
            strip.mute = True
            if dist > reset_dist:
                _STATE["mode"] = "READY"
                _STATE["was_outside"] = True
            else:
                _STATE["mode"] = "COOLDOWN_CLOSE"
                _STATE["was_outside"] = False

    elif mode == "COOLDOWN_CLOSE":
        strip.mute = True
        if dist > reset_dist:
            _STATE["mode"] = "READY"
            _STATE["was_outside"] = True
            print(f"[Proximity_Greeting] Frame {frame}: Player exited to {dist:.2f}m (> {reset_dist:.2f}m) -> Reset READY!")

    _STATE["last_frame"] = frame
    npc_obj["_State"] = _STATE["mode"]
    npc_obj["_XY_Distance"] = round(dist, 3)
    npc_obj["_GreetCount"] = _STATE["greet_count"]


setattr(proximity_greeting_handler, HANDLER_TAG, True)


def unregister():
    removed = 0
    for h_list in (bpy.app.handlers.frame_change_post, bpy.app.handlers.frame_change_pre):
        for fn in list(h_list):
            if getattr(fn, HANDLER_TAG, False) or getattr(fn, "__name__", "") == "proximity_greeting_handler":
                h_list.remove(fn)
                removed += 1
    return removed


def register():
    removed = unregister()
    bpy.app.handlers.frame_change_post.append(proximity_greeting_handler)
    npc_obj = bpy.data.objects.get(NPC_ORIGIN_NAME)
    proxy_obj = bpy.data.objects.get(PLAYER_PROXY_NAME)
    strip = _get_greet_strip()
    dist = _get_xy_distance(npc_obj, proxy_obj) if (npc_obj and proxy_obj) else None
    greet_dist = float(npc_obj.get("GreetDistance", 3.0)) if npc_obj else 3.0
    _reset_controller(strip, npc_obj, dist, greet_dist)
    _STATE["last_frame"] = bpy.context.scene.frame_current
    print(f"[Proximity_Greeting] Registered cleanly (removed {removed} prior handler(s)). Press Spacebar to Play!")


if __name__ == "__main__":
    register()
