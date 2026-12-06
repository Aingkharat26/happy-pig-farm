"""Standalone headless verification test: re-opens HappyPigFarm_Shopkeeper.blend and checks everything."""
import bpy

scene = bpy.context.scene
print("=== RE-OPEN VERIFICATION OF HappyPigFarm_Shopkeeper.blend ===")
print("FPS:", scene.render.fps, "| Range:", scene.frame_start, "..", scene.frame_end)
print("Cameras:", sorted([o.name for o in bpy.data.objects if o.type == "CAMERA"]), "| Active:", scene.camera.name)
print("Actions:", [(a.name, a.use_fake_user, int(a.frame_start), int(a.frame_end)) for a in bpy.data.actions])
print("Markers:", [(m.frame, m.name) for m in sorted(scene.timeline_markers, key=lambda x: x.frame)])
npc = bpy.data.objects["NPC_Origin"]
print("NPC_Origin Custom Props: GreetDistance =", npc["GreetDistance"], "| ResetDistance =", npc["ResetDistance"])
unpacked = [i.name for i in bpy.data.images if i.source == "FILE" and not i.packed_file]
print("Packed Images:", len(bpy.data.images), "| Unpacked:", len(unpacked))

# 1. Mesh & Rig QA audit
col_char = bpy.data.collections["01_Shopkeeper_Character"]
unweighted, over4, bad_scale, no_uv = 0, 0, 0, 0
for obj in col_char.objects:
    if obj.type != "MESH":
        continue
    if any(abs(s - 1.0) > 1e-4 for s in obj.scale):
        bad_scale += 1
    if not obj.data.uv_layers:
        no_uv += 1
    for v in obj.data.vertices:
        if len(v.groups) == 0:
            unweighted += 1
        elif len(v.groups) > 4:
            over4 += 1
print(f"QA AUDIT: meshes={len(col_char.objects)} | bad_scale={bad_scale} | no_uv={no_uv} | unweighted={unweighted} | over4={over4}")

# 2. Run embedded Proximity_Greeting.py TWICE (verify idempotency on freshly reopened file!)
txt = bpy.data.texts["Proximity_Greeting.py"]
exec(txt.as_string(), {"__name__": "__main__"})
exec(txt.as_string(), {"__name__": "__main__"})
h_cnt = sum(1 for fn in bpy.app.handlers.frame_change_post if getattr(fn, "_happy_pig_farm_proximity_greeting_handler", False))
print("Active Proximity Handlers after 2x Run Script:", h_cnt)

# 3. Play frames 1..380 and verify BOTH Greet #1 and Greet #2 actually raise Hand.R & lift right heel!
arm = bpy.data.objects["Shopkeeper_Rig"]
pb = arm.pose.bones
max_z_g1, max_z_idle_wait, max_z_g2 = 0.0, 0.0, 0.0
max_ankle_g1, max_ankle_g2 = 0.0, 0.0
for f in range(1, 381):
    scene.frame_set(f)
    hz = (arm.matrix_world @ pb["Hand.R"].tail).z
    az = (arm.matrix_world @ pb["Shin.R"].tail).z
    if 33 <= f <= 105:
        max_z_g1 = max(max_z_g1, hz)
        max_ankle_g1 = max(max_ankle_g1, az)
    elif 110 <= f <= 185:
        max_z_idle_wait = max(max_z_idle_wait, hz)
    elif 251 <= f <= 323:
        max_z_g2 = max(max_z_g2, hz)
        max_ankle_g2 = max(max_ankle_g2, az)

gcnt = npc["_GreetCount"]
print(f"RE-OPEN PLAYBACK PROOF: GreetCount={gcnt} | Hand.R max Z: Greet1={max_z_g1:.3f}m, WaitIdle={max_z_idle_wait:.3f}m, Greet2={max_z_g2:.3f}m")
print(f"  Right Ankle Lift Z: Greet1={max_ankle_g1:.4f}m, Greet2={max_ankle_g2:.4f}m (rest=0.0880m)")

assert h_cnt == 1, "Duplicate handler detected!"
assert gcnt == 2, f"Expected 2 greetings, got {gcnt}!"
assert max_z_g1 > 0.80 and max_z_g2 > 0.80 and max_z_idle_wait < 0.48, "Wave motion check failed!"
assert len(unpacked) == 0 and bad_scale == 0 and no_uv == 0 and unweighted == 0 and over4 == 0, "QA check failed!"
print("ALL RE-OPEN & QA CHECKS PASSED 100%!")
