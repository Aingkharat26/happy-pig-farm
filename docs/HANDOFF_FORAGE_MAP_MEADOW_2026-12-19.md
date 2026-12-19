# HANDOFF — แมพหาของป่าที่ 1 "ทุ่งหญ้าชนบท" (ForageMap_1_Meadow) — 2026-12-19 `[ForageMap 2026-12-19]`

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
