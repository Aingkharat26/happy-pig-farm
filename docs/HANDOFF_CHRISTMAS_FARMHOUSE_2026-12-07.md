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

## รอบ 2 — นำเข้า Roblox Studio (2026-12-07)
นำเข้าเข้าเพลส `[BETA TEST] HAPPY PIG FARM` แล้วเซฟขึ้น Roblox (TeamCreate version 374) ยังไม่ได้ publish

**อัปโหลด (บัญชีผู้ใช้ 1224025393):**
- โมเดล `HappyPigFarm Christmas Farmhouse AllParts` = asset **70786683937708** (241 ชิ้น + `FarmhouseOrigin`, export จาก `export_roblox.py --union`)
- สคริปต์ (rbxm ที่สร้างด้วย `scripts/make_rbxm.py`) = asset **110804376154660**

**ในเพลส:**
- `Farm 1–6 > FarmObstacles > Farmhouse` มี `ChristmasFarmhouse` (MeshPart 241 ชิ้น, ModelStreamingMode = Atomic) และโฟลเดอร์ `Collision` (กล่องชนแยกต่อเลเวล)
  - `Farmhouse` ติด tag `ChristmasFarmhouse` และมี attribute `FarmhouseLevel`, `SlotOrigin`
  - ด้านหน้าหันเข้ากลางแปลง: Farm 1–3 หัน +Z, Farm 4–6 หัน −Z
- `ReplicatedStorage.ChristmasFarmhouse`
  - `FarmhouseData`: JSON ย่อขนาด ตำแหน่งต่อเลเวลแบบ delta + คีย์คลิป
  - `FarmhouseUpgradePlayer`: `setLevel` / `upgrade` / `stepIdle`
- `ServerScriptService.ChristmasFarmhouseLevelSync` อ่าน `FarmLevel` ของเจ้าของฟาร์ม (1–5) แล้วตั้งเลเวลบ้านและเปิด/ปิดกล่องชน
- `StarterPlayerScripts.ChristmasFarmhouseClient`
  - เล่นอนิเมชันอัปเกรดเมื่อเลเวลขึ้นทีละ 1
  - หมุนกังหัน LV5 (1 รอบ / 6 วิ) และแกว่งระฆัง
- ไฟ PointLight และควัน ParticleEmitter อยู่บน `FarmhouseOrigin` และเปิดตามเลเวล
- ชิ้น `_Glow` เป็น Neon และชิ้น `_Glass_` เป็น Glass ที่ Transparency 0.55
- **ของเดิมสำรองไว้ใน `ServerStorage.ChristmasFarmhouseBackup`:**
  - บ้านเก่า `StylizedRedBarnFarmhouse` และป้าย
  - `BarnSnowRoof` ทั้ง 6 อันจาก SeasonOverlay_Christmas
- template อยู่ที่ `ServerStorage.ChristmasFarmhouseTemplate`

**ทดสอบใน Play:**
- เลเวลซิงก์ถูกต้อง
- อัปเกรด 2→3 และ 4→5 เล่นจริง (หลังคาส่วนต่อเก่าถูกรื้อ, ไซโลโผล่ระหว่างคลิป)
- LV5 กังหันหมุน 60°/วิ, ระฆังแกว่ง ±4°, ควันเปิด, ไฟ 12 ดวง
- ไม่มี error ใน output
- ไม่ได้เปลี่ยน FarmLevel จริงของผู้เล่น: ทดสอบโดยตั้ง attribute `FarmhouseLevel` ชั่วคราวเท่านั้น

**ข้อควรรู้:**
- prompt อัปเกรดบ้านใน `FarmUpgradeAndFactoryService` หา `UpgradePad` ใน Farmhouse ซึ่งบ้านเก่าก็ไม่มีอยู่แล้ว พฤติกรรมเลยเหมือนเดิม (อัปเกรดผ่าน UI)
- ถ้าแก้โมเดลใน Blender ต้องทำซ้ำตามลำดับ:
  1. `export_roblox.py --union`
  2. อัปโหลดใหม่
  3. สร้าง rbxm ใหม่ด้วย `make_rbxm.py` (ใช้ `FarmhouseData.min.json`)
## รอบ 3 — รูปในหน้าต่าง "ขยายฟาร์ม" (2026-12-07)
- เรนเดอร์การ์ด 852×400 ต่อเลเวลด้วย `scripts/render_thumbs.py` (สไตล์เดียวกับการ์ดโรงงาน) → `renders/ui_thumbs/FarmThumb_LV0N.png`
- อัปโหลดเป็น Image (ผ่าน moderation ทั้ง 5): LV1 87571459479440, LV2 137805385928451, LV3 80018571881661, LV4 84063868769561, LV5 98235981944051
- แก้ `FARM_LEVEL_IMAGES` ใน `StarterPlayerScripts.UI.GameHUD` (~บรรทัด 1614) ให้ใช้รูปใหม่ (ID เดิม: 132643925127636, 96190164035607, 98035693115108, 126538342858141, 82466888779593)
- เซฟเพลสแล้ว ยังไม่ publish
## รอบ 4 — ปรับการ์ดอัปเกรดให้สวยขึ้น ทั้งบ้านและโรงงาน (2026-12-07)
- เรนเดอร์ตัวอาคารพื้นหลังโปร่งใส: `render_thumbs.py -- <dir> 1704 800 cutout` (ลบพื้น `RENDER_Ground*` และ `Common_SnowPad` ของโรงงานเฉพาะตอนเรนเดอร์ ไม่เซฟ .blend)
- ประกอบการ์ด 852×400 ด้วย `scripts/compose_cards.py <cutout_dir> <out_dir>` (Python + Pillow, ใช้ seed คงที่):
  - ฉากหลังเป็นท้องฟ้าไล่สี มีเมฆ แสงอาทิตย์อุ่นๆ หลังอาคาร และเนินหิมะ 2 ชั้นที่มีต้นสน
  - มีหิมะตก ประกายดาว เงาใต้ตัวอาคาร ขอบขาวเรืองแสง และ vignette
  - ปรับสีให้สดขึ้น และจัดอาคารให้อยู่กลางการ์ดเต็มกรอบเท่ากันทุกเลเวล
- ผลลัพธ์: `ChristmasFarmhouse/renders/ui_cards/`, `ChristmasPorkFactory/renders/ui_cards/` และภาพรวม `ChristmasFarmhouse/renders/ui_cards_sheet.png`
- อัปโหลดแล้ว ผ่าน moderation ครบ 10 รูป
  - บ้าน (`FARM_LEVEL_IMAGES`): 72887276073036, 83231557900159, 97515452586983, 79249679289942, 81835390170597
  - โรงงาน (`FACTORY_LEVEL_IMAGES`): 74909787372236, 115414113840146, 99037115220084, 71933451618655, 85221431474470
- ID รุ่นก่อนหน้า
  - บ้าน: 87571459479440, 137805385928451, 80018571881661, 84063868769561, 98235981944051
  - โรงงาน: 130593680812057, 92814055959388, 137244364857391, 86195401019085, 75891036657013
- เซฟเพลสแล้ว (TeamCreate version 376) ยังไม่ publish
