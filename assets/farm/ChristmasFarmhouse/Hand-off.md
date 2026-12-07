# Hand-off — Christmas Farmhouse LV.1–LV.5 (2026-12-07)

## สรุป
สร้างบ้านฟาร์มธีมคริสต์มาสครบ 5 เลเวล และอนิเมชันก่อสร้างอัปเกรด 4 คลิป (60 FPS) ใน Blender 5.3 ด้วยสคริปต์ทั้งหมด
- โปรเจกต์แยก: `D:\ModelPigHappyPigFarm\ChristmasFarmhouse\HappyPigFarm_ChristmasFarmhouse.blend`
- ไม่ได้แตะไฟล์โรงงาน (ChristmasPorkFactory) หรือ asset อื่น

## สร้างใหม่ / export ใหม่
```
cd D:\ModelPigHappyPigFarm\ChristmasFarmhouse
blender -b --factory-startup --python-exit-code 1 -P scripts\build_farmhouse.py
blender -b HappyPigFarm_ChristmasFarmhouse.blend --python-exit-code 1 -P scripts\export_roblox.py -- <โฟลเดอร์ export>
blender -b HappyPigFarm_ChristmasFarmhouse.blend -P scripts\render_previews.py -- <โฟลเดอร์ renders> 1200 1000 48
```
- `fh_lib.py`: ตัวช่วยสร้าง mesh (bevel แบบ bake เฉพาะขอบยาวเกิน 0.5 m, RES = 0.62)
- `parts_fh.py`: palette 29 วัสดุ และโมดูล (หน้าต่าง, ประตู, โคมไฟ, ระฆัง, พวงหรีด, garland, ไซโล, กังหัน ฯลฯ)
- `build_farmhouse.py`: ทุกเลเวล, rig, idle, collision, validation และไฟล์ JSON

## ขนาดและแกน
- 1 stud = 0.28 m
- Footprint สูงสุด 30×26×30 studs (object `Farmhouse_MaxFootprint`)
- Origin = กึ่งกลางพื้นของช่อง Farmhouse เดิม
- ด้านหน้า = Blender -Y = Roblox +Z
- ทุกเลเวลใช้ origin, ระดับพื้น และตำแหน่งประตู (0, -1.2, 0.25) เดียวกัน

## ผล validation (build_report.json)
| LV | tris | เป้า | objects | materials | ขนาด (studs) | ใน footprint |
|---|---|---|---|---|---|---|
| 1 | 9,982 | 5–10k | 39 | 17 | 17.5×13.3×15.9 | ✓ |
| 2 | 12,732 | 8–15k | 61 | 21 | 23.6×13.3×15.9 | ✓ |
| 3 | 18,366 | 12–22k | 92 | 21 | 23.6×17.1×15.9 | ✓ |
| 4 | 22,558 | 18–30k | 111 | 23 | 23.7×17.6×18.2 | ✓ |
| 5 | 39,364 | 25–40k | 193 | 28 | 29.9×20.2×22.6 | ✓ |

- ไม่มีชิ้นลอย
- เฟรมแรกและเฟรมสุดท้ายของทุก rig ตรงกับโมเดล static (error ≤ 0.000001 m)
- ไม่มี warning

## อนิเมชัน
- **อัปเกรด:** LV1→2 252f, LV2→3 288f, LV3→4 312f, LV4→5 360f
  - armature 1 ตัวต่อคลิป: Root + bone ต่อชิ้น, weight แบบ rigid, bake แล้ว
  - ชิ้นที่ยังไม่โผล่หรือถูกรื้อแล้วจะจอดไว้ใต้ดิน 60 m
- **Idle:** กังหัน LV5 (1 รอบ / 6 วิ, linear), ระฆัง (2 วิ), ควันปล่องไฟ LV4/LV5 (ใน Roblox ใช้ ParticleEmitter)
- **Runtime:** ไฟ / Neon / กระจก / ควัน อยู่ใน `Farmhouse_RuntimeEffects.json` และ `Farmhouse_AnimationController.lua` เป็นตัวจัดการ

## ไฟล์ export (`export/`)
- `Farmhouse_LV01..05.fbx`
- `Farmhouse_LV0N_Collision.fbx`
- `Farmhouse_Upgrade_LV0X_LV0Y.fbx` (2.7–24 MB)
- `Farmhouse_Idle_Windmill.fbx`, `Farmhouse_Idle_ChristmasBells.fbx`
- `textures/T_Farmhouse_Atlas.png`
- `Farmhouse_UpgradeData.json/.lua`, `Farmhouse_RuntimeEffects.json`
- `Farmhouse_AnimationController.lua`, `EXPORT_README.md`

FBX/.blend ไม่ขึ้น git (.gitignore) ให้เอาจากเครื่องหรือ build ใหม่

## ภาพ
- `renders/Comparison_LV1-LV5.png`
- `renders/Preview_LV01..05.png` (ไม่ขึ้น git เพราะ .gitignore ตัด `preview_*.png`)

## ยังไม่ได้ทำ / ข้อควรรู้
- ยังไม่ได้ import เข้า Roblox Studio และยังไม่ได้รัน `Farmhouse_AnimationController.lua` จริง (ยังไม่ได้ทดสอบ)
- หิมะบนหลังคาฝั่งขวาดูเป็นแผ่นเรียบ ถ้าต้องการให้เหมือนภาพอ้างอิงมากขึ้น ให้เพิ่มลอนหิมะได้
- ไฟล์ FBX อัปเกรดใหญ่ เพราะ bake ทุกเฟรมตามสเปก ถ้าใหญ่เกินไปให้ใช้ `bake_anim_simplify_factor` ได้
