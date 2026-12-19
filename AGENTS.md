# Project delivery

For each completed change in this repository, use Fork's Git at `C:\Users\DarkRecon\AppData\Local\Fork\git\2.56.1\cmd\git.exe` or `$env:LOCALAPPDATA\Fork\gitInstance\2.50.1\cmd\git.exe`. Check out `DrNeet-DEV` and preserve unrelated working changes. Write a dated hand-off under `docs`, stage the task files, commit with a descriptive message and push to `origin/DrNeet-DEV` at `https://github.com/Aingkharat26/happy-pig-farm`. Push to `main` only on explicit request. If interactive authentication blocks the push, ask the user to click Push in Fork or sign in.

For Studio changes, test Play Mode, inspect Client and Server Console errors, and save the place. Report the actual save version and short commit SHA. End successful delivery reports with the following section. If a step fails or is unverified, report that status accurately in its place.

## การบันทึก & ทดสอบ

บันทึกเข้า Roblox Studio แล้ว (version <XXX>) และทดสอบ Play Mode ไม่มี Script Error ใน Console

บันทึก Hand-off และ Push ขึ้น GitHub สาขา DrNeet-DEV (<short_sha>) แล้ว: <HANDOFF_FILE.md>

## Modelling rule (owner, 2026-12-20)

กฎ: **ห้ามปั้นโมเดลจาก Roblox** (ห้ามประกอบของที่มองเห็นในเกมจาก Part / Union / WedgePart / CSG ใน Studio) — **ให้ปั้นโมเดลจากข้างนอกเท่านั้น** (Blender หรือโปรแกรม 3D ภายนอก) แล้ว export (glb/fbx) อัปโหลดเป็น MeshPart/Model เข้าเกม และเก็บสคริปต์/ไฟล์ต้นฉบับไว้ใน repo.

Rule: never build visible in-game models out of Roblox Parts/Unions/CSG in Studio. Model every visible asset outside Roblox (Blender or another external 3D tool), export it and import it as MeshParts. Roblox Parts are allowed only for invisible helpers (InvisibleWall, TeleportTarget, prompt/SurfaceGui holders, hitboxes). Keep the build script or source file in the repo.