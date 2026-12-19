# HANDOFF — แมพหาของป่าที่ 1 "ทุ่งหญ้าชนบท" (ForageMap_1_Meadow) — 2026-12-19 `[ForageMap 2026-12-19]`

> **v2.1 (ล่าสุด 2026-12-20, Studio v913):** ต้นสน/พุ่มเบอร์รี่ใหม่ — ดูส่วน v2.1. **v2 (Studio TeamCreate v908):** owner สั่ง "รี Map ใหม่หมด อ้างอิง World ใน Roblox Studio ห้ามปั้นจาก Roblox ให้ปั้นโมเดลจากข้างนอกเท่านั้น" → แมพทั้งหมดถูกปั้นใหม่ใน Blender. เนื้อหาเวอร์ชัน Part (v1) ด้านล่างเก็บไว้เป็นประวัติ — แมพ v1 อยู่ที่ `ServerStorage.Backups.ForageMap_PartBuilt_2026-12-19`

## จุดวาร์ปในฟาร์ม (2026-12-20)

จุดวาร์ปไปหาของป่าอยู่ที่เรือเหาะ `workspace.World.FarmWorld.HappyPigValley.WarpAirship`: Part ล่องหน `workspace.World.ForageZones.AirshipWarp.ForageWarpAnchor` + ProximityPrompt `ForageWarpPrompt` (สร้างโดย `BuildForageZones.AirshipWarp`). ป้ายวาร์ป Part เดิม (`ForageWarpBoard`) เลิกใช้แล้ว.
## v2.1 (2026-12-20) — ต้นสน + พุ่มเบอร์รี่ใหม่ (Studio v913)

| ส่วน | รายละเอียด |
|---|---|
| ต้นสน | `pine()` + `skirt()` ใน `meadow_props.py`: ชั้นกระโปรงบานซ้อนกัน (ช่วงทับ 2.1×step), ขอบหยัก 6-9 ลอน (`lobes`, `amp`), ยอดคือชั้นบนสุดที่บีบเป็นจุดเดียว, ลำต้น cyl 0.075h×0.30h, สองโทนจาก palette `PineTier`/`PineDark` (ramp ตามความสูงในแต่ละชั้น) |
| พุ่มเบอร์รี่ | `_bush_body()`: 7 ก้อนใบหลัก + 34 ปุ่มฝังครึ่ง + 70 ใบไม้แบน (เอียง ≤0.12 rad), กิ่ง 5 ท่อน, ช่อผล 8-10 ช่อ ช่อละ 3-5 ลูก (r 0.21) พร้อมขั้วและกลีบเลี้ยง |
| พุ่มทอง | ใบ palette `GoldLeaf` (156,214,84)/(62,134,56); ผลทองแยกเป็น proto `Node_GoldenBerries` → ใน builder clone เป็น `GoldenBerries` (Neon, GOLD, TextureID ว่าง) วางที่ `baseCF` เดียวกับพุ่ม; PointLight Range 10 / Brightness 0.8; ParticleEmitter `GoldSparkle` Texture `rbxassetid://114723886601966` |
| รูปประกาย | `scripts/make_sparkle.py` (numpy+bpy) → `textures/T_GoldSparkle.png` 256px โปร่งใส ดาว 4 แฉก |
| rng | prop ใหม่ใช้ `random.Random` เฉพาะที่ + เรียก `rr()` หลอกให้เท่าของเดิม (pine: 1 ครั้ง/ชั้น; berry_bush: 42 + 60 ถ้าทอง) เพื่อไม่ให้ layout เลื่อน |
| Asset | Kit 72956276095246, Scenery 77437407470493, Terrain 76735139398566, Detail 91550526506480 |
## v2 — แมพจากโมเดล Blender

### Pipeline
| ขั้น | ไฟล์ / คำสั่ง |
|---|---|
| ปั้นโมเดล + จัดวาง + export | `assets/forage_maps/meadow/scripts/meadow_build.py` (ใช้ `meadow_common.py` = palette/เรขาคณิต/เลย์เอาต์, `meadow_props.py` = พร็อพ 35 แบบ) → `E:\...\blender.exe -b --factory-startup --python meadow_build.py` |
| ผลลัพธ์ (นอก git) | `D:\ModelPigHappyPigFarm\ForageMaps\Meadow\Meadow.blend`, `export\ForageMeadow_{Kit,Terrain,Scenery,Detail}.glb`, `export\meadow_manifest.json` (สำเนาใน `assets/forage_maps/meadow/`) |
| ภาพตรวจ | `meadow_render.py` (Workbench) → `assets/forage_maps/meadow/renders/*.jpg` |
| อัปโหลด | Open Cloud `POST /assets/v1/assets` (Model, creator userId 1224025393) |
| ข้อมูล Luau | ใส่ id ใน `export/asset_ids.json` → `python meadow_to_luau.py` → `src/Server/World/MeadowMapData.lua` |
| สร้างใน Studio | `ServerScriptService.World.BuildForageMap_Meadow` `.Build()` / `.Validate()` (โหลด asset ไปเก็บ `ServerStorage.ForageMapAssets.Meadow` ครั้งแรก) — ถ้าแก้ Source ใน Studio ให้ clone ทั้ง builder+data ไปโฟลเดอร์ชั่วคราวก่อน require (กัน cache) |

แกนพิกัด: เขียนโมเดลในพิกัด Roblox (R) แล้วแปลงเป็น Blender ด้วย `CONV` (−x, z, y) เพราะ Roblox import glTF หมุนฉาก 180° — 1 unit = 1 stud. MeshPart แต่ละชิ้นใช้ texture palette 1024px (ไล่สี 8x8 ช่อง) ทางเดินใช้ texture หินแผ่น tileable

### Asset ID (Model)
| ชุด | Asset | เนื้อหา |
|---|---|---|
| Kit | 113874229597343 | พร็อพ 35 แบบ (กังหันลม, ใบพัด, รั้ว 3 แบบ, โคมไฟ, ม้านั่ง, ถัง/ลัง/กระสอบ, ฟาง 4 แบบ, เกวียน, หุ่นไล่กา, รถเข็น, แปลงดิน, สะพาน, ท่าน้ำ, เรือพาย, กก, หินใหญ่, พุ่มไม้, ต้นสน 2 แบบ, ต้นไม้กลม, ลานเรือบิน, ท่าจอด, เรือบิน, ซุ้มร้าน, ป้าย, node 4 แบบ) |
| Terrain | 76735139398566 | พื้น 64 แผ่น, ทางเดิน, น้ำ |
| Scenery | 115480027799074 | ภูเขา 8 ส่วน, ป่า 16 ส่วน |
| Detail | 91550526506480 | ขอบหิน 4 ส่วน, ของประดับ (หญ้า 420, ดอกไม้ 230, พุ่ม 46, หิน 50, บัว, กก), ขั้นบันไดเนิน, เมฆ |
ไม่ใช้แล้ว: Terrain v1 136415469414266, Scenery v1 85923583189267 (หินภูเขาสีอ่อนดูเหมือนหิมะ → ปรับเป็นสีหินอุ่น), pipeline test 136856611742285

### ตัวเลข
- โพลีรวม ~258k tri (chunk ใหญ่สุด 13.7k, พร็อพใหญ่สุด เรือบิน 6.1k) · แมพ 427 instance: 293 MeshPart, 8 Part ล่องหน, 22 PointLight, 35 node
- Collision: พื้น/ทางเดิน/พร็อพใหญ่ PreciseConvexDecomposition, ภูเขา/ต้นไม้ Hull, รั้ว/โคม Box, ของประดับ/node/ขอบหิน/ป่าไกล CanCollide=false

### โครงสร้าง (`workspace.ForageMap_1_Meadow`)
`Ground` `Paths` `Water` `Mountains` `Forest` `Landmarks` (Windmill > Blades[Hub + SpinBlades client]) `Lamps` `Decor` `Sky` `AirshipDock` (AirshipLandingPad, TeleportTarget, ReturnSign[Board: SurfaceGui "กลับฟาร์ม / Back to Farm" + ForageReturnPrompt], ForageStall[Counter: ForageShopPrompt, SignText], MooringDeck, Airship) `ForageNodes` (35 Model, PrimaryPart "Node", tag ForageNode, NodeType/Cooldown/ZoneId/NodeId, Golden = Secret + แสง + ประกาย) `InvisibleWalls`

### ทดสอบ (v908)
- Validate: 0 issue · Play: วาร์ปด้วย ForageAction "Warp" ลง (8000, 3.7, 199) หัน −Z; เก็บ BerryBush/CarrotPatch/HoneyHive/GoldenBerryBush ได้ event Collected ครบ; เดินชนกำแพงหยุด x=8251.4 / z=251.4; ForageShopPrompt เปิดร้าน (เห็นของ 4 ชนิด); ForageReturnPrompt วาร์ปกลับฟาร์ม; จำลอง iPhone 14; ไม่มี Script Error (มีเตือน ContentId texture Kit "No asset content representation" แต่ภาพขึ้นปกติ)
- ภาพ: `docs/screenshots/forage_map_meadow_v2_2026-12-19/` (overview, dock, windmill, secret edge, farm, play landing, shop, phone) + render Blender `assets/forage_maps/meadow/renders/`

### ค้าง
- ยังไม่ publish
- ปุ่ม X ปิด ShopModal กดผ่านเครื่องมือทดสอบไม่ติด (UI เดิม) — เช็คด้วยมือ

---

แทนที่เกาะลอยฟ้า placeholder ของโซน Meadow (จากงาน `[Forage 2026-12-19]`) ด้วยแมพเต็มขนาด 550x550 ตามกฎเหล็ก 4 ข้อของ owner

## สิ่งที่เปลี่ยน
- **ใหม่** `src/Server/World/BuildForageMap_Meadow.lua` ↔ `ServerScriptService.World.BuildForageMap_Meadow` (ModuleScript)
  - รันใน Command Bar: `require(game.ServerScriptService.World.BuildForageMap_Meadow).Build()` แล้ว `.Validate()`
  - สร้าง `workspace.ForageMap_1_Meadow` ใหม่ทั้งหมดทุกครั้ง (ลบของเก่าก่อน) — seed คงที่ ผลลัพธ์เหมือนเดิมทุกครั้ง
- **ForageConfig**: โซน Meadow เพิ่ม `MapName = "ForageMap_1_Meadow"`, `LeaveRadius = 420`, `Center = (8000, 0, 0)`; เพิ่ม LootTables + NodeNames ของ `HoneyHive` (เหมือน FallenHive) และ `GoldenBerryBush` (เบอร์รีทอง 60% x1 / เบอร์รีป่า 40% x2–3)
- **ForagingService**: `zoneSpawnCFrame` ถ้าโซนมี `MapName` วาร์ปลง `TeleportTarget` ในแมพนั้น; เช็คออกนอกโซนใช้ `zone.LeaveRadius` ถ้ามี
- **BuildForageZones.All()**: ข้ามโซนที่มี `MapName` (ลบเกาะ placeholder ของโซนนั้นถ้ายังอยู่)

## ตำแหน่งในเกม / โครงสร้างแมพ
`workspace.ForageMap_1_Meadow` (Model, ศูนย์กลาง 8000,0,0)
- `Ground` พื้นฐาน 1100x1100 + พื้นเล่นได้ 550x550 (แผ่น 50x50 สีไล่กัน)
- `Hills` เนินลูกคลื่น 10 ลูก (frustum 12 เหลี่ยม) — SecretHill สูงสุด 36 studs (NW, บันไดไม้ด้านหลัง), NorthEastHill (บันได), WindmillMound กลางแมพ
- `Paths` ทางเดินหิน Slate สีทราย + ขอบหินครีมต่อเนื่อง: Dock → วงรอบรัศมี ~125 → กังหันลม / แปลงร้าง / ท่าน้ำบึง + หินแผ่นหน้า Dock
- `Mountains` ภูเขาเขียวซ้อนชั้น 2 แถว (ระยะ 318 และ 440) ล้อมรอบ 360°
- `Forest` ป่าสนซ้อนชั้น 2 แถวที่ขอบ + ต้นสนกระจายในทุ่ง
- `Landmarks` กังหันลมไม้ (ใบพัดหมุนด้วย Script RunContext=Client), แปลงเกษตรร้าง 3 แปลง + รั้วผุ + หุ่นไล่กา, บึงน้ำ + ลำธาร + บ่อเล็ก + ท่าน้ำ + เรือพาย, สะพานไม้โค้ง, กองฟาง + เกวียน, ม้านั่งชมวิวบนเนินลับ
- `Lamps` โคมไฟไม้ตามทางเดิน (PointLight)
- `Decor` หญ้า ดอกไม้ พุ่มไม้ หินเล็ก (CanCollide/CanQuery = false) · `Sky` เมฆ
- `InvisibleWalls` 4 ด้าน `InvisibleWall` (Transparency 1, CanCollide true, Anchored true) ที่ระยะ 252
- `AirshipDock`: `AirshipLandingPad`, `TeleportTarget` (หันหน้าเข้าแมพ), `ReturnSign` "กลับฟาร์ม" (ProximityPrompt `ForageReturnPrompt`), `ForageStall` ซุ้มผ้าใบลายทาง (ProximityPrompt `ForageShopPrompt` → ร้านรับซื้อเดิม), `MooringDeck` + บันได + `Airship` (บอลลูนครีมลายชมพู เรือไม้ หัวหมูทอง ตามภาพ owner)
- `ForageNodes` 35 จุด (Model + PrimaryPart, Tag `ForageNode`, Attributes `NodeType` / `Cooldown` / `ZoneId="Meadow"` / `NodeId`)
  - Wild Berry Bush (BerryBush, 60) x11 · Wild Carrot Patch (CarrotPatch, 60) x11 · Wild Honey Hive (HoneyHive, 60) x11
  - Golden Berry Bush (GoldenBerryBush, 300, `Secret=true`) x2 — หลังกังหันลม (ซ่อนหลังพุ่มไม้) + ยอด SecretHill

## Asset ID
- ไม่มี asset ใหม่ — แมพสร้างจาก Part/Wedge/CornerWedge ทั้งหมด, ป้ายเป็น SurfaceGui ข้อความ (ไม่มี emoji), ไม่มีไอคอน UI ใหม่ในงานนี้

## สิ่งที่สำรองไว้
- `ServerStorage.Backups.ForageMap_2026-12-19`: `ForageConfig`, `ForagingService`, `BuildForageZones` (สำเนาก่อนแก้) + `Meadow_IslandPlaceholder` (เกาะ placeholder เดิมของ `workspace.World.ForageZones.Meadow` ย้ายออกจาก workspace แล้ว; ถอด Tag `ForageNode` ออกจาก 10 จุดในสำเนา เก็บไว้ใน Attribute `BackupTag` เพื่อไม่ให้ ForagingService ไปเซ็ตอัปจุดใน ServerStorage) — คืนค่า: ย้ายกลับ + AddTag ตาม `BackupTag`

## สิ่งที่ทดสอบแล้ว
- Studio TeamCreate **v904** (save แล้ว, ยังไม่ publish)
- Build: `[ForageMap] calibrate: WedgeHigh=1 CornerPeak=(1,-1)` · `ForageMap_1_Meadow built: 10334 parts, 35 nodes, 239 trees, decor tuft=360 flower=240 bush=45 rock=50` · `Validate: 35 nodes, 0 issues`
- ใส่สไตล์ตามภาพแมพหลักที่ owner ส่ง (diff จาก coordinator): ต้นสนชั้นกลม (ขอบเขียวอมฟ้า + บนเขียวอ่อน), ทางเดิน Slate + ขอบหินครีมต่อเนื่อง, กังหันมีระเบียงไม้, ใบพัดครีมปลาย/โคนแดง, ดุมยื่นออกไป z=11.6
- ตรวจภาพ (Edit, `docs/screenshots/forage_map_meadow_2026-12-19/` + ทุกภาพใน `_inbox/forage_map_meadow_2026-12-19/shots/`): ภาพรวม, ลานจอดมองเหนือ, กังหัน (หน้า+ข้าง: ใบพัดไม่ชนระเบียง/หอ), เรือบิน, ซุ้มขาย, บึง+สะพาน, แปลงร้าง+แครอท, พุ่มเบอร์รี, พุ่มทองหลังกังหัน, มองจากยอด SecretHill ออกขอบ (เห็นแต่ภูเขา/ป่า ไม่เห็นขอบโลก); ยอดภูเขา/หลังคาเป็นพีระมิดถูกทิศ, ทางลาด/บันไดลาดถูกทาง, ต้นสนชั้นซ้อนไม่มีช่อง
- แก้จากการตรวจภาพ: (1) เสาป้าย "กลับฟาร์ม" บังตัวหนังสือ → ย้ายเสาออกนอกแผ่นป้าย (x ±4.85) (2) วัสดุ Fabric ในเพลสนี้ออกเทาเข้ม (บอลลูน/ผ้าใบ/ใบพัด/ฟาง) → เปลี่ยนเป็น SmoothPlastic ทั้งหมด (3) ครีบหางเรือบินใหญ่เกิน → ย่อ (4) ดุมใบพัดลอยห่างหอ → เพิ่มแกนเพลา `Axle` (5) พุ่มไม้บังจุดลับหลังกังหันทะลุรั้ว → ขยับเข้าใน
- Play Mode (คอม): วาร์ปผ่านหน้าต่างเลือกโซน (ปุ่ม "บินไปเลย") และผ่าน remote → ลงที่ `TeleportTarget` (8000, 199) ForageZone=Meadow; ใบพัดหมุน; เก็บได้ครบ 4 แบบ (BerryBush/CarrotPatch/HoneyHive/GoldenBerryBush) กด E ค้าง 1.2 วิ → `Collected` + ของเข้ากระเป๋า + prompt ปิดระหว่างคูลดาวน์ (Golden ~300 วิ); เดินชนขอบตะวันออก → หยุดที่ x≈250 (InvisibleWall 252); ซุ้มขาย → เปิด ShopModal แสดงของที่เก็บ; ป้าย "กลับฟาร์ม" → วาร์ปกลับฟาร์ม ForageZone ถูกล้าง
- มือถือ (Device Simulator iPhone 14): วาร์ปลงลาน, เปิดร้านขายพอดีจอ, HUD ไม่ทับ
- Console Client/Server: ไม่มี Script Error จากงานนี้ (ระหว่างรอบเล่นยาวรอบแรกมี error `ImportedPigSkin:1541 bindPhoenixAura` จากงานหมูฟีนิกซ์ของอีก session — ไม่เกี่ยวกับแมพ)

## สิ่งที่ยังค้าง
- ไอคอน ING_* ของเบอร์รีทอง/น้ำผึ้ง ใช้ของงาน Forage (owner ส่งรูปมา) ไม่ได้เจนใหม่
- แมพ 2–4 (PineForest / CrystalCreek / EmberPeak) รอ owner สั่งทีละแมพ — ใช้ pattern เดียวกัน (MapName + TeleportTarget)
- owner Publish เอง
- ภาพแมพหลักที่ owner ส่งมา 3 ภาพ (ทางเดินหินขอบครีม, บึง/สะพาน, กังหันลม) ใช้เป็นแนวสไตล์แล้ว; ภาพยังไม่อยู่ในดิสก์/repo
- แมพนี้ 10,334 parts — ยังไม่ได้วัด FPS บนมือถือจริง; ถ้าหนักให้ลด `buildDecor` (tuft/flower) หรือ forest แถวนอก
- ในเกมตอนกลางคืน (ClockTime ~23) แมพมืดตามแสงของเกมหลัก
- Device Simulator ใน Studio อาจยังค้างที่ iPhone 14 — ปิดได้ที่ปุ่ม Device ใน Test tab

## วิธีทำต่อ
- แก้ตำแหน่ง/จำนวนจุดเก็บ: `NODE_DEFS` ใน BuildForageMap_Meadow (พิกัด local x,z จากศูนย์กลาง) แล้ว `.Build()` ใหม่
- เปลี่ยนสี/ความหนาแน่น: ตาราง `C` (palette), `buildForest`, `buildDecor`
- แมพใหม่: คัดลอกไฟล์นี้ เปลี่ยน `MapName/Origin/ZoneId` + ธีม แล้วใส่ `MapName/LeaveRadius/Center` ในโซนของ ForageConfig
