# Hand-off: Christmas Pork Factory (LV1–LV5) → Happy Pig Farm Roblox

อัปเดต 7 ธ.ค. 2026 · Place 117448148254928 (universe 10780225925)
**สถานะ: ทำเสร็จใน Studio และ Save Place (`Version 369`) เรียบร้อยแล้ว**

---

## 1. สิ่งที่ทำไปแล้ว

### 1.1 Blender (โมเดล + แอนิเมชัน)
- **ไฟล์หลัก:** `Christmas_Pork_Factory.blend` สร้างจากสคริปต์ทั้งหมด ไม่ได้แก้มือ
- **สคริปต์:** `scripts/build_factory.py` + `fx_lib.py` + `parts.py`
- **เนื้อหา:**
  - 5 เลเวล แยก Collection ตามเลเวล
  - แอนิเมชันอัปเกรด 4 Action ชื่อ `Upgrade_LV0X_to_LV0Y` (60 fps, 252 เฟรม)
- **ขนาด:**
  - LV5 ใหญ่ 29.9 × 22.2 × 19.3 studs
  - อยู่ในกรอบช่องโรงงานเดิม 30 × 26 × 26
- **ไฟล์ส่งมอบ:**
  - `renders/Preview_LV0*.png`
  - `renders/Upgrade_*.mp4`
  - `export/*.fbx`

### 1.2 เข้า Roblox

| ชิ้น | ทำอะไรไป |
|---|---|
| โมเดล | อัปโหลด LV5 (มีทุกชิ้นของทุกเลเวล) เป็น asset **124516346917353**<br>หลัง import แก้ขนาด (×3.571 เพราะไฟล์เป็นเมตร) และหมุน 180° ให้ถูกทิศ<br>Anchor ทุกชิ้น สีมาจาก vertex color<br>ใส่ไฟ PointLight 13 ดวง, ควันปล่องไฟ LV3, ไอเย็น LV5<br>ตั้งกระจก LV4 เป็นวัสดุ Glass |
| วางแทนที่ | ทั้ง 6 ฟาร์ม: `Farm N.FarmObstacles.ProcessingFactory.ChristmasPorkFactory`<br>อยู่ตำแหน่งเดิม หันหน้าเข้าลานฟาร์ม (Farm 1–3 และ 4–6 หันกันคนละทาง ถูกต้องทั้งคู่) |
| ของเกมเดิมที่ยังใช้ได้ | **Counter** (ส่วนที่มองไม่เห็น ใช้เป็นตำแหน่งปุ่ม "เปิดโรงงานแปรรูป") ย้ายไปหน้าร้าน LV1<br>**CraftingTable** ย้ายไปหน้าฟาร์มริมรั้วด้านหน้า (ระหว่าง `HayBaleStack_FrontRight` กับพุ่มฮอลลี่หิมะ หน้า `GrassFlowerBorder_02`) ครบทั้ง 6 ฟาร์ม<br>**Countertop** ยังอยู่ |
| ข้อมูลแอนิเมชัน | `ReplicatedStorage.ChristmasFactory.FactoryUpgradeData`<br>อัปโหลดเป็น rbxmx asset **85541826529814** แล้ว insert เข้ามา |
| ตัวเล่นแอนิเมชัน | `ReplicatedStorage.ChristmasFactory.FactoryUpgradePlayer`<br>สำเนาอยู่ใน `export/FactoryUpgradePlayer.lua` |
| ฝั่ง Server | `ServerScriptService.ChristmasFactoryLevelSync`<br>เอา FactoryLevel ของเจ้าของฟาร์มไปใส่เป็น attribute `FactoryLevel` บนโมเดล (ฟาร์มว่าง = 1) |
| ฝั่ง Client | `StarterPlayerScripts.ChristmasFactoryClient`<br>แสดงเลเวลตาม attribute และเล่นแอนิเมชันเมื่อเลเวล +1 (กระโดดหลายขั้นจะเปลี่ยนทันที)<br>หมุนพัดลม LV5 |
| รูปในหน้าอัปเกรด | `GameHUD` บรรทัด ~1905 `FACTORY_LEVEL_IMAGES` เปลี่ยนเป็นรูปใหม่<br>LV1–5 = 130593680812057, 92814055959388, 137244364857391, 86195401019085, 75891036657013<br>เรนเดอร์ด้วย `scripts/render_thumbs.py` เก็บไว้ที่ `renders/thumbs/` |

### 1.3 สำรองของเดิม (ยังไม่ได้ลบอะไร)
ทุกอย่างอยู่ใน `ServerStorage.ChristmasFactory.OldProcessingFactoryBackup`

- **โรงงานเก่าทั้ง 6 หลัง:** ชื่อ `Farm 1` … `Farm 6` เป็นโมเดลเต็มก่อนแก้ ลากกลับไปวางที่เดิมได้เลย
- **หลังคาหิมะเก่า:** `Farm N_FactorySnowRoof` จากชุดตกแต่งคริสต์มาส
  - เดิมอยู่ที่ `SeasonOverlay_Christmas.BuildingChristmasOverlays.Farm N_Christmas`
  - ย้ายออกเพราะลอยค้างเหนือโรงงานใหม่
  - ตำแหน่งเดิมจดไว้ใน attribute `OriginalParent`

ต้นแบบโมเดลใหม่อยู่ที่ `ServerStorage.ChristmasFactory.ChristmasPorkFactory_Template`

---

## 2. ทดสอบแล้ว
- **Play mode:**
  - ทุกโรงงานเริ่มที่ LV1 (เห็น 35 ชิ้น)
  - อัปเกรด LV1→2→3→4→5 ทีละขั้น ชิ้นส่วนค่อยๆ ประกอบเข้าที่
  - จบแล้วทุกชิ้นอยู่ตำแหน่งตรงกับต้นแบบ (คลาดไม่ถึง 0.00001 stud)
- **ปุ่มโรงงาน:** FactoryPrompt ยังถูกสร้างบน Counter ครบทั้ง 6 ฟาร์ม
- **รูปในหน้าอัปเกรด:** โหลดรูปใหม่ได้ครบทั้ง 5 รูป (ContentProvider = Success)
- **ภาพยืนยัน:** `renders/roblox/` มี Farm1_LV1, Farm1_LV3, Farm4_LV5

> ระหว่างทดสอบ ผมเปลี่ยนแค่ attribute บนโมเดลฝั่ง server ไม่ได้แตะ FactoryLevel ของผู้เล่น ข้อมูลเซฟของผู้เล่นจึงไม่โดนแก้

---

## 3. สิ่งที่ยังค้าง / ต้องตัดสินใจ
1. **Publish place:** ยังไม่ได้ทำ (Save ขึ้น Cloud แล้ว) ต้องให้เจ้าของกดเอง หรือสั่งให้ Claude ทำ
2. **ลบ backup:** เมื่อพอใจแล้วลบ `OldProcessingFactoryBackup` ได้
3. **ยังไม่ได้ดูด้วยตาตอนเล่นจริง:** ช่วงแอนิเมชันกับหน้าต่างอัปเกรดในเกม เพราะตอนทดสอบมีหน้าโหลดบังจอ แนะนำให้ลองกดอัปเกรดจริงหนึ่งครั้ง
4. **ข้อจำกัดเล็กๆ ที่รู้อยู่:**
   - พัดลม LV5 หมุนทับแอนิเมชัน "ประกอบเข้า" ของตัวเอง ระหว่างอัปเกรด LV4→5 พัดลมจะโผล่ขึ้นมาเฉยๆ
   - ไม่มีหิมะตกรอบโรงงาน (FX_Snowfall ใน Blender ไม่ได้ส่งออก)
   - Asset ที่อัปโหลดทั้ง 7 ชิ้น (โมเดล, ข้อมูลแอนิเมชัน, รูป 5 รูป) อยู่ในบัญชี user 1224025393

## 4. GitHub
- **Repo:** https://github.com/Aingkharat26/happy-pig-farm · **branch `DrNeet-DEV`** (กฎโปรเจกต์: push ลง branch นี้เท่านั้น)
- **ไฟล์ในเครื่อง:** clone อยู่ที่ `D:\ModelPigHappyPigFarm\happy-pig-farm`
- **git ที่ใช้:** ตัวที่มากับโปรแกรม Fork `C:\Users\DarkRecon\AppData\Local\Fork\gitInstance\2.50.1\cmd\git.exe` (เครื่องนี้ไม่มี git ใน PATH)
- **ที่อยู่ในรีโป:**
  - งานนี้: `assets/farm/ChristmasPorkFactory/`
  - hand-off: `docs/HANDOFF_CHRISTMAS_PORK_FACTORY_2026-12-07.md` (สำเนาของไฟล์นี้)
- **อัปขึ้นแล้ว:**
  - สคริปต์ Blender
  - Luau (modules + server/client scripts)
  - ข้อมูลแอนิเมชัน JSON
  - ภาพเรนเดอร์ / วิดีโอ / รูป UI
- **ไม่อัปขึ้น:** `.blend` / `.fbx` / `.rbxmx` ตาม `.gitignore` ของรีโป เพราะไฟล์ใหญ่ เก็บไว้ในเครื่องและบน Roblox แทน

## 5. ประวัติการแก้ไข
| วันที่ | รอบ | ทำอะไร |
|---|---|---|
| 2026-12-07 | 1 | สร้างโมเดล 5 เลเวล + แอนิเมชันใน Blender |
| 2026-12-07 | 2 | นำเข้า Roblox แทนที่โรงงานแปรรูปทั้ง 6 ฟาร์ม + ระบบเลเวล/แอนิเมชัน |
| 2026-12-07 | 3 | เปลี่ยนรูปเลเวลโรงงานในหน้าอัปเกรด (GameHUD) |
| 2026-12-07 | 4 | ทำ Hand-off + อัปขึ้น GitHub branch DrNeet-DEV |

## 6. วิธีแก้ต่อ
- **แก้โมเดล:**
  1. แก้ `scripts/build_factory.py`
  2. รัน Blender headless (ดู README)
  3. `export_roblox.py`
  4. อัปโหลด FBX ใหม่
  5. ทำขั้นตอนข้อ 1.2 ซ้ำ: scale ×(1/0.28), หมุน 180°, ใส่ `FactoryOrigin`
  6. Stamp attribute `BaseTransparency` / `BaseCollide` / `BaseQuery` ให้ทุกชิ้น
- **แก้ GameHUD:** ไฟล์ยาวเกิน 200,000 ตัวอักษร ตั้ง `.Source` ตรงๆ ไม่ได้ ต้องใช้เครื่องมือ multi_edit
- **เปลี่ยนเลเวลเพื่อทดสอบ:** ใน Play (Server) ใช้
  `workspace.World.FarmPlots["Farm 1"].FarmObstacles.ProcessingFactory:SetAttribute("FactoryLevel", n)`


## อัปเดต — การ์ดอัปเกรดโรงงานรุ่นใหม่ (2026-12-07)
- `scripts/render_thumbs.py` รับอาร์กิวเมนต์ตัวที่ 4 เป็น `cutout` เพื่อเรนเดอร์พื้นหลังโปร่งใส โดยลบ `RENDER_GroundSnow` และ `Common_SnowPad` เฉพาะตอนเรนเดอร์
- ประกอบการ์ดด้วย `scripts/compose_cards.py` (ฉากหิมะเดียวกับการ์ดบ้าน) → `renders/ui_cards/Thumb_LV0N.png`
- `FACTORY_LEVEL_IMAGES` ใหม่: 74909787372236, 115414113840146, 99037115220084, 71933451618655, 85221431474470
  - ID เดิม: 130593680812057, 92814055959388, 137244364857391, 86195401019085, 75891036657013
- เซฟเพลสแล้ว (version 376) ยังไม่ publish
