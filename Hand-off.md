# Hand-off (ล่าสุด)

> **กฎโปรเจกต์ (owner สั่ง 2026-12-15):** ทุกครั้งที่ทำงาน ไอคอนในเกมต้อง **เจนรูปใหม่ทั้งหมด** (อัปโหลดเป็น ImageLabel asset) — **ห้ามใช้ emoji** ใน UI/ข้อความของเกม
>
> **กฎโปรเจกต์ (owner สั่ง 2026-12-20):** **ห้ามปั้นโมเดลจาก Roblox** (Part/Union/CSG) — ให้ปั้นโมเดลจากข้างนอกเท่านั้น (Blender ฯลฯ) แล้วนำเข้าเป็น MeshPart; Part ใช้ได้เฉพาะของล่องหน (กำแพงล่องหน, TeleportTarget, ที่วาง Prompt/ป้าย, hitbox)

## 2026-12-20 — ครัวในสวนผู้เล่น + มินิเกมทำอาหาร 3 ด่าน + อาหารเสีย + ป้อนอาหารหมู/Bond (Studio TeamCreate v915, ยังไม่ publish) `[Cooking 2026-12-19]`
- **สิ่งที่เปลี่ยน:** ครัว (เตา/หม้อ/เคาน์เตอร์/ชั้นเครื่องเทศ/กันสาด/ป้าย "ครัวของฉัน") ในฟาร์ม 1-6 + `KitchenReturnPoint`; หน้าครัว 4 แท็บ (ทำอาหาร 30 เมนูด้วยรูปของ owner / ซื้อแป้ง-นม 40/50 / ขายอาหารเสีย / ป้อนหมู); มินิเกม 3 ด่าน (คุมไฟเตา-เข็ม, คนหม้อตามจังหวะ, แตะวัตถุดิบที่อยู่ในสูตร) เวลารวม = CookTime (10/15/20/25-30 วิ), ยากขึ้นตาม tier, server สุ่มแผน+คิดคะแนน+กันส่งผลเร็วเกิน; ผ่าน = ได้อาหาร (เข้ากระเป๋า), พลาด/ยอมแพ้/ออกเกม = วัตถุดิบหาย + ได้ FAILED_DISH_T1-T4 ขายได้อย่างเดียว 20/60/150/400; ป้อนอาหาร = บัฟโต +5% 5 นาที / ของโปรด +15% 10 นาที (Lv4 12 นาที), Bond XP +10/+30 คูลดาวน์ 3 นาที, Lv 50/150/300/500, ของโปรด = เหรียญ 40×rarity (Lv3 +25%) + ค้นพบครั้งแรกต่อสายพันธุ์ = เหรียญครั้งเดียว
- **ตำแหน่งในเกม:** `Farm N.FarmObstacles.FarmKitchen` (ข้างรั้วซ้าย) · `ServerScriptService.Services.CookingService` · `ServerScriptService.World.BuildFarmKitchens` · `ReplicatedStorage.Shared.Config.RecipeConfig` · `StarterPlayerScripts.UI.KitchenUI` · แก้ `MaterialRegistry`, `GameHUD` (กระเป๋า), `HudLayoutGuard`, `Main`, `Pigs.PigProgression` (บัฟโต — ไฟล์นี้มีเฉพาะใน Studio)
- **Asset ID:** ใช้รูปอาหาร/วัตถุดิบของ owner เดิม (ForageIconIds); อาหารเสีย/ไอคอนครัว **ยังไม่มีรูป** แสดงเป็นตัวหนังสือ "อาหารเสีย" รอ owner ส่งรูป
- **สิ่งที่สำรองไว้:** `ServerStorage.Backups.Cooking_2026-12-19` (MaterialRegistry, GameHUD, HudLayoutGuard, Main, PigProgression)
- **สิ่งที่ทดสอบแล้ว:** Play: เปิดหน้าครัว, ทำอาหารผ่าน (100%) / พลาด (ได้ FAILED_DISH_T1), ส่งผลเร็วเกิน = พลาด (TooFast), ขายอาหารเสีย +20, ซื้อแป้ง -80, ป้อนหมู +10 Bond + บัฟ 5 นาที + ป้าย "อร่อย!" บนหัวหมู, จอ 800x360 คำนวณ UIScale 0.58 (แผง 545x336 พอดีจอ); ไม่มี Script Error
- **สิ่งที่ยังค้าง:** (1) **ตัวครัวสร้างด้วย Part** — ขัดกฎใหม่ 2026-12-20 ต้องปั้นใหม่ใน Blender แล้วเปลี่ยนเป็น MeshPart (เก็บ Pot/Prompt/KitchenReturnPoint ไว้เป็นของล่องหน) (2) รูปอาหารเสีย T1-T4 + ไอคอนครัว (รอ owner) (3) ไอคอนหัวใจ Bond Lv2 บนชื่อหมู, หน้า Pig Index แสดงของโปรด, Expedition พักเร็วขึ้น 10% ที่ Lv5 (มีค่าคงที่แล้ว ยังไม่ต่อ ExpeditionService), ท่าหมุนกระโดด/หน้ายิ้มเป็นรูป (4) repo `GameHUD.client.lua` เก่ากว่า Studio (เป็นมาก่อน) — แก้ส่วนกระเป๋าไว้ทั้งสองที่ (5) ทดสอบด้วย device sim ไม่ได้เพราะอีก session ใช้ Play อยู่พร้อมกัน
- **วิธีทำต่อ:** รายละเอียด: `docs/HANDOFF_COOKING_2026-12-19.md`

## 2026-12-20 — จุดวาร์ปหาของป่าย้ายไปที่เรือเหาะใน World `[Forage 2026-12-20 airship warp]`
- **สิ่งที่เปลี่ยน:** owner สั่ง "จุดวาปหาของป่า ที่เรือลำนี้ใน World" → เพิ่ม Part ล่องหน `ForageWarpAnchor` (4x5x4, Transparency 1, CanCollide/CanQuery/CanTouch false) ที่ตีนบันไดเรือเหาะ + ProximityPrompt `ForageWarpPrompt` (ActionText "เลือกโซนหาของป่า", ObjectText "ออกหาของป่า", Hold 0, ระยะ 12, ปุ่ม E) → ForageUI เปิดหน้าเลือกโซนเหมือนป้ายเดิม. ไม่ได้ใส่อะไรในโมเดลเรือ (เรือเป็น Package) และไม่มีชิ้นที่มองเห็น (ตามกฎห้ามปั้นจาก Roblox). `BuildForageZones`: เพิ่ม `Builder.AirshipWarp(root)` (หาเรือ `World.FarmWorld.HappyPigValley.WarpAirship`, วางห่างตีนบันได `AirshipWarpOffset`=3.5 ตามทิศบันได, raycast หาพื้น), `All()` เรียกต่อจาก Hub, `Hub()` ไม่สร้าง `ForageWarpBoard` แล้ว
- **ตำแหน่งในเกม:** `workspace.World.ForageZones.AirshipWarp.ForageWarpAnchor` ≈ (-148.0, 13.2, -38.9) หน้าบันไดเรือ `workspace.World.FarmWorld.HappyPigValley.WarpAirship`
- **Asset ID:** ไม่มี (ใช้เรือเดิม 99912569006991 ของงาน WarpAirship)
- **สิ่งที่สำรองไว้:** ไม่ต้องสำรอง — ป้ายวาร์ปเดิม `World.ForageZones.Hub` ไม่มีอยู่ใน place แล้วตอนเริ่มงาน (ไม่มีของให้ลบ); ไม่มี prompt อื่น (เช่น Expeditions) ในรัศมี 60 studs จากเรือ
- **สิ่งที่ทดสอบแล้ว:** Play: prompt แสดงเมื่อยืนบนลานหินหน้าบันได (PromptShown), กดแล้ว Triggered + หน้าต่าง "ออกหาของป่า" เปิด, วาร์ปไป Meadow ลงที่ (8000,6,199), Return กลับฟาร์ม (หน้าครัว ตาม homeCFrame เดิม), ไม่มี Script Error; ภาพ `docs/screenshots/forage_map_meadow_v2_2026-12-19/14_airship_warp_spot.jpg`, `15_airship_zone_window.jpg`
- **สิ่งที่ยังค้าง:** ยังไม่ publish; ยังไม่มีป้าย/เครื่องหมายบอกตำแหน่งที่เรือ (ถ้าต้องการต้องปั้นใน Blender); การกลับจากหาของป่ายังลงหน้าครัวในฟาร์ม (ไม่ได้เปลี่ยนให้ลงที่เรือ); ร้านรับซื้อในฟาร์มเดิม (Hub) ไม่มีอยู่ใน place — ขายได้ที่ร้านในแมพหาของป่า; ยังไม่ได้เช็คบนจอมือถือ (Device Simulator)
- **วิธีทำต่อ:** สร้างจุดวาร์ปใหม่: `require(game.ServerScriptService.World.BuildForageZones).AirshipWarp(workspace.World.ForageZones)` (ปรับระยะด้วย `AirshipWarpOffset`)
## 2026-12-20 — ตั้งกฎ: ห้ามปั้นโมเดลจาก Roblox ให้ปั้นจากข้างนอกเท่านั้น `[Rule 2026-12-20 modelling]`
- **สิ่งที่เปลี่ยน:** owner สั่ง "ต่อไปตั้งกฏ ไม่ให้ปั้นจาก Roblox ให้ปั้นโมเดลจากข้างนอกเท่านั้น" → เพิ่มกฎใน `AGENTS.md`, `GEMINI.md` (ส่วน Modelling rule) และหัวไฟล์ Hand-off.md
- **ตำแหน่งในเกม:** ไม่มีการแก้ในเกม (กฎการทำงาน)
- **Asset ID:** ไม่มี
- **สิ่งที่สำรองไว้:** ไม่มี (เพิ่มข้อความอย่างเดียว)
- **สิ่งที่ทดสอบแล้ว:** ไม่ต้องทดสอบในเกม
- **สิ่งที่ยังค้าง:** ของเก่าที่ยังเป็น Part (เช่นแมพ/สิ่งปลูกสร้างอื่นที่สร้างก่อนกฎนี้) ยังไม่ถูกแปลง — แปลงเมื่อ owner สั่งงานชิ้นนั้น
- **วิธีทำต่อ:** งานโมเดลใหม่ทุกชิ้น: ปั้นใน Blender (สคริปต์เก็บใน `assets/...`), export glb → Open Cloud upload → MeshPart; ตัวอย่าง pipeline: `assets/forage_maps/meadow/scripts`
## 2026-12-20 — แก้ต้นสน + พุ่มเบอร์รี่/พุ่มเบอร์รี่ทอง ในแมพ Meadow ให้เหมือนสไตล์ World (Studio TeamCreate v913, ยังไม่ publish) `[ForageMap 2026-12-20 trees]`
- **สิ่งที่เปลี่ยน:** (1) ต้นสนทุกแบบ (PineTall, PineRound + LOD ป่า 4 แบบ) ปั้นใหม่: ชั้นใบเป็น "กระโปรง" บานซ้อนกันไม่มีช่องโหว่ ขอบหยักเป็นลอน บางที่ขอบ ยอดแหลมต่อจากชั้นบนสุด (ไม่มีลูกกลมบนยอด) ลำต้นน้ำตาลหนาโผล่ใต้ชั้นล่าง สีสองโทน (บนเขียวอ่อน/ขอบล่างเขียวอมฟ้าเข้ม) (2) Wild Berry Bush ปั้นใหม่: พุ่มกลมจากก้อนใบซ้อน + ปุ่มใบเล็กให้ขอบเป็นลอน + ใบไม้แบนแปะผิว, กิ่งไม้สั้นที่โคน, ผลเบอร์รี่เล็กลงเป็นช่อ 3-5 ลูก มีขั้ว+กลีบเลี้ยง ฝังผิวพุ่ม (3) Golden Berry Bush: พุ่มแบบเดียวกันสีเขียวอุ่น, ผลทองเป็น MeshPart แยก `GoldenBerries` วัสดุ Neon สีทอง, PointLight อ่อนลง (Range 10, Brightness 0.8), เปลี่ยนก้อนสี่เหลี่ยมขาวเป็นอนุภาค `GoldSparkle` ใช้รูปประกายดาวทองที่เจนใหม่ (ไม่ใช้ emoji)
- **ตำแหน่งในเกม:** `workspace.ForageMap_1_Meadow` (Forest + ForageNodes) · builder `ServerScriptService.World.BuildForageMap_Meadow` · data `ServerScriptService.World.MeadowMapData` (เพิ่ม proto `Node_GoldenBerries`)
- **Asset ID:** Kit v2 **72956276095246** · Scenery v3 **77437407470493** · รูปประกายทอง T_GoldSparkle (Image) **114723886601966** · Terrain/Detail เดิม (76735139398566 / 91550526506480) · ที่เลิกใช้: Kit 113874229597343, Scenery 115480027799074
- **สิ่งที่สำรองไว้:** ไม่มีการลบ — asset เดิมยังอยู่บน Roblox; แมพ Part v1 ยังอยู่ที่ `ServerStorage.Backups.ForageMap_PartBuilt_2026-12-19`; ลำดับสุ่ม (rng) ของ layout ถูกรักษาไว้ ตำแหน่งต้นไม้/โหนดทุกจุดเหมือนเดิม (diff MeadowMapData: เปลี่ยนแค่ขนาด proto + ขอบเขต chunk Forest)
- **สิ่งที่ทดสอบแล้ว:** เรนเดอร์ Blender หลายมุม (`assets/forage_maps/meadow/renders/20-25`), Build ใหม่ 295 MeshPart / 429 instance, Validate 0 issue, node ทั้ง 35 ยังมีชื่อ/PrimaryPart `Node`/tag ForageNode/attribute ครบ; Play: เก็บ Wild Berry Bush และ Golden Berry Bush ได้ (event Collected, prompt ปิดหลังเก็บ), อนุภาคประกายแสดงผล, ไม่มี Script Error; ภาพ Studio `docs/screenshots/forage_map_meadow_v2_2026-12-19/09-13`
- **สิ่งที่ยังค้าง:** ยังไม่ publish; ใน Studio แสงกลางคืน (อีเวนต์) ทำให้ภาพ Play มืด — ควรดูตอนกลางวันด้วยตา
- **วิธีทำต่อ:** ปรับรูปทรงใน `meadow_props.py` (`pine`, `skirt`, `_bush_body`, `berry_bush`, `golden_berries`) → build → `blender -b Meadow.blend --python meadow_render.py -- trees` ตรวจภาพ → อัปโหลด Kit/Scenery → แก้ `asset_ids.json` → `meadow_to_luau.py` → วางข้อมูลใน Studio → Build/Validate. **ห้ามเปลี่ยนจำนวนการเรียก `rr()` ใน prop** (จะทำให้ layout ทั้งแมพเลื่อน) — ใช้ `random.Random` เฉพาะที่แทน
## 2026-12-19 — รีแมพ ForageMap_1_Meadow ใหม่หมด: ปั้นโมเดลใน Blender ทั้งแมพ (Studio TeamCreate v908, ยังไม่ publish) `[ForageMap 2026-12-19 v2]`
- **สิ่งที่เปลี่ยน:** owner สั่งรีแมพใหม่ อ้างอิงสไตล์ `workspace.World` และห้ามปั้นจาก Part ของ Roblox → ทุกอย่างที่มองเห็นเป็น MeshPart ที่ปั้นด้วยสคริปต์ Blender 5.3 (headless) แล้วอัปโหลดเป็น Model: พื้น/เนิน 64 แผ่น, ทางหินแผ่นสีทราย + ขอบหินครีม 628 ก้อน, บึง+ลำธาร, ภูเขาเขียว 8 ส่วน, ป่าสน 365 ต้น, กังหันลม (ใบพัดหมุนฝั่ง client), แปลงร้าง/รั้ว/หุ่นไล่กา, สะพาน/ท่าน้ำ/เรือพาย, ลานเรือบิน + ท่าจอด + เรือบินบอลลูนลายชมพูหัวหมูทอง, ซุ้มร้านรับซื้อ, 35 จุดเก็บของ. Part ของ Roblox เหลือแค่ของล่องหน (InvisibleWall x4, TeleportTarget, ที่วาง Prompt/ข้อความป้าย)
- **ตำแหน่งในเกม:** `workspace.ForageMap_1_Meadow` (ศูนย์ 8000,0,0) · สร้างด้วย `ServerScriptService.World.BuildForageMap_Meadow` + ข้อมูล `MeadowMapData` · โมเดลต้นแบบเก็บที่ `ServerStorage.ForageMapAssets.Meadow`
- **Asset ID (Model):** Kit 113874229597343 · Terrain 76735139398566 · Scenery 115480027799074 · Detail 91550526506480 (เวอร์ชันแรกที่ไม่ใช้แล้ว: Terrain 136415469414266, Scenery 85923583189267, ทดสอบ pipeline 136856611742285)
- **สิ่งที่สำรองไว้:** แมพ Part เดิมย้ายไป `ServerStorage.Backups.ForageMap_PartBuilt_2026-12-19` (ถอด tag ForageNode เก็บใน attribute `BackupTag`, ปิดสคริปต์)
- **สิ่งที่ทดสอบแล้ว:** Validate 0 issue (35 nodes: 11/11/11/2, 293 MeshParts, ไม่มี Part ที่มองเห็น, กำแพง 4), Play: วาร์ปลง TeleportTarget หันเข้าแมพ, เก็บครบ 4 ชนิด, กำแพงกันที่ 251.4 ทั้งตะวันออก/ใต้, ร้านเปิด, ป้ายกลับฟาร์มวาร์ปกลับ, จำลอง iPhone 14, ไม่มี Script Error; แมพมี 427 instance (เดิม ~11k)
- **สิ่งที่ยังค้าง:** ยังไม่ publish; console มีเตือน ContentId ของ texture Kit "No asset content representation" (ภาพขึ้นปกติ); ปุ่ม X ปิดร้านกดจากเครื่องมือทดสอบไม่ติด (UI เดิม ไม่เกี่ยวกับแมพ ควรเช็คด้วยมือ)
- **วิธีทำต่อ:** แก้โมเดลใน `assets/forage_maps/meadow/scripts` → `blender -b --factory-startup --python meadow_build.py` → อัปโหลด glb → แก้ `export/asset_ids.json` → `python meadow_to_luau.py` → วาง `MeadowMapData.lua` ลง Studio → Build/Validate. รายละเอียด: `docs/HANDOFF_FORAGE_MAP_MEADOW_2026-12-19.md` (ส่วน v2)

## 2026-12-19 — ไอคอนรูปของ owner: วัตถุดิบหาของป่า 16 + เมนูอาหาร 30 (Studio TeamCreate v904, ยังไม่ publish) `[Forage 2026-12-19]`
- **สิ่งที่เปลี่ยน**: ตัดรูป 6 ชีตของ owner (ไม่วาดใหม่) เป็น PNG โปร่งใส 46 รูป + pixelfix + อัปโหลด; ใส่ `Icon` ให้ ING_* 16 ตัว; โมดูลใหม่ `ForageIconIds` (Ingredients + Foods F001–F030 สำหรับก้อน 2)
- **ตำแหน่งในเกม**: `ReplicatedStorage.Shared.Config.MaterialRegistry`, `ReplicatedStorage.Shared.Config.ForageIconIds`; ใช้ในกระเป๋าแท็บวัตถุดิบ, ร้านรับซื้อของป่า, หน้าเลือกโซน, toast ตอนเก็บ
- **Asset ID**: ทั้ง 46 ตัวใน `assets/ui/forage_2026-12-19/asset_ids.json` และตารางใน doc
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.ForageIcons_2026-12-19` (MaterialRegistry); ต้นฉบับชีต `assets/ui/forage_2026-12-19/owner_sheets/`
- **สิ่งที่ทดสอบแล้ว**: Play Mode มือถือ (iPhone 14 sim) + คอม: 4 หน้าแสดงไอคอนครบ, Console ไม่มี error
- **สิ่งที่ยังค้าง**: ไอคอน UI ระบบหาของป่า + ภาพคัตซีน (รอ owner), ก้อน 2 ใช้ Foods, owner publish
- **วิธีทำต่อ / รายละเอียด**: `docs/HANDOFF_FORAGE_2026-12-19.md` (หัวข้อ "ไอคอนรูปของ owner"), ตัดใหม่ `python tools/cut_forage_owner_icons.py`

## 2026-12-19 — แมพหาของป่าที่ 1 "ทุ่งหญ้าชนบท" ForageMap_1_Meadow (Studio TeamCreate v904, ยังไม่ publish) `[ForageMap 2026-12-19]`
- **สิ่งที่เปลี่ยน**: แทนเกาะลอยฟ้าของโซน Meadow ด้วยแมพเต็ม 550x550 ที่ (8000,0,0) ล้อมภูเขาเขียว 2 ชั้น + ป่าสน 360° + InvisibleWall 4 ด้าน; กังหันลมไม้ (ใบพัดหมุน, ระเบียง), แปลงเกษตรร้าง, กองฟาง, รั้ว, บึง+ลำธาร+สะพาน, ทางเดินหินขอบครีม, AirshipDock (TeleportTarget, ป้าย "กลับฟาร์ม", ซุ้มรับซื้อ, เรือบินจอด); ForageNodes 35 จุด (Wild Berry Bush / Wild Carrot Patch / Wild Honey Hive อย่างละ 11, Golden Berry Bush 2 จุดลับหลังกังหัน + ยอด SecretHill); สไตล์ต้นสน/ทางเดิน/กังหันตามภาพแมพหลักของ owner; ForageConfig (MapName/LeaveRadius/Center + loot HoneyHive/GoldenBerryBush), ForagingService วาร์ปลง TeleportTarget, BuildForageZones ข้ามโซนที่มีแมพ
- **ตำแหน่งในเกม**: `workspace.ForageMap_1_Meadow`, `ServerScriptService.World.BuildForageMap_Meadow` (สร้างใหม่ด้วย `.Build()` / ตรวจ `.Validate()`), `ReplicatedStorage.Shared.Config.ForageConfig`, `ServerScriptService.Services.ForagingService`, `ServerScriptService.World.BuildForageZones`
- **Asset ID**: ไม่มี (Part ล้วน ป้ายเป็นข้อความ ไม่มี emoji)
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.ForageMap_2026-12-19` (3 สคริปต์ + เกาะ placeholder เดิม ถอด tag ไว้ใน Attribute `BackupTag`)
- **สิ่งที่ทดสอบแล้ว**: Build 10,334 parts / 35 nodes / Validate 0 issues; ตรวจภาพ 11 มุม แก้ 5 จุด (เสาป้ายบังตัวหนังสือ, Fabric ออกเทา→SmoothPlastic, ครีบเรือบิน, แกนใบพัด, พุ่มไม้ทะลุรั้ว); Play คอม: วาร์ปลง TeleportTarget, ใบพัดหมุน, เก็บได้ครบ 4 แบบ+คูลดาวน์, กำแพงขอบกันได้, ซุ้มขายเปิดร้าน, ป้ายกลับฟาร์มวาร์ปกลับ; มือถือ iPhone 14 sim ร้านพอดีจอ; Console ไม่มี error จากงานนี้
- **สิ่งที่ยังค้าง**: ยังไม่วัด FPS มือถือจริง (10k parts), แมพ 2–4 รอ owner สั่ง, owner publish
- **วิธีทำต่อ / รายละเอียด**: `docs/HANDOFF_FORAGE_MAP_MEADOW_2026-12-19.md` (ภาพ `docs/screenshots/forage_map_meadow_2026-12-19/`)
## 2026-12-19 — ระบบหาของป่า + วาร์ปโซน (คัตซีนบิน) + ร้านรับซื้อของป่า / Hot Item (ก้อนที่ 1) `[Forage 2026-12-19]`
- **สิ่งที่เปลี่ยน**: 4 โซนหาของป่าเป็นเกาะลอยฟ้าในแมพเดิม (ทุ่งหญ้า/ป่าสน/ลำธารคริสตัล/เนินเพลิง) วาร์ปผ่านป้ายที่ลานหรือปุ่ม HUD พร้อมคัตซีนบิน (ภาพชั่วคราว รอรูป owner), จุดเก็บคูลดาวน์แยกผู้เล่น 60–180 วิ, หมูติดตาม +1 ชิ้น 20%, จุดวิบวับ x3, ปุ่มกลับฟาร์ม, ร้านรับซื้อ + Hot Item รายชั่วโมง x1.5–2.0, วัตถุดิบ ING_* 16 ชนิดเข้ากระเป๋าแท็บวัตถุดิบเดิม, EXP ฟาร์ม source `Forage`
- **ตำแหน่งในเกม**: `ReplicatedStorage.Shared.Config.ForageConfig`, `ServerScriptService.Services.ForagingService` (Start ใน Main), `ServerScriptService.World.BuildForageZones`, `StarterPlayerScripts.UI.ForageUI`, `workspace.World.ForageZones` (Hub ข้าง CommunityPlaza offset 52,0,-40), `Remotes.ForageAction/ForageEvent`; แก้ MaterialRegistry, FarmLevelConfig, GameHUD, Main, HudLayoutGuard
- **Asset ID**: ยังไม่มี — owner สั่งไม่ต้องเจน จะส่งรูปไอคอน/คัตซีนเอง (ช่องว่างไว้ใน `ForageConfig.Icons`, `MaterialRegistry.ING_*.Icon`, `ForageConfig.Warp.Cutscene`) ไม่มี emoji
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.Forage_2026-12-19` (MaterialRegistry, FarmLevelConfig, Main, GameHUD, HudLayoutGuard)
- **สิ่งที่ทดสอบแล้ว**: Studio TeamCreate v888 — Play Mode คอม + มือถือ (iPhone 14 sim): วาร์ป/คัตซีน/เก็บของ/หมูตาม/โซนล็อก/กลับฟาร์ม/ขาย/ขายทั้งหมด/Hot Item ผ่าน ไม่มี Script Error (รายละเอียดใน doc)
- **สิ่งที่ยังค้าง**: รูปจาก owner (ไอคอนวัตถุดิบ 16 + ไอคอน UI + ภาพคัตซีน), โมเดลเกาะจริง, เทส loot x3 วิบวับขณะรัน, ก้อน 2 (หม้อต้ม/สูตร F001–F030/Bond), owner publish
- **วิธีทำต่อ / รายละเอียด**: `docs/HANDOFF_FORAGE_2026-12-19.md`

## 2026-12-19: แก้ขอบดำจางๆ รอบ UI ทุกอัน (alpha bleed + ขอบ default) (Studio TeamCreate v879, ยังไม่ publish) `[UIAlphaBleed 2026-12-19]`

รายละเอียดเต็ม: `docs/HANDOFF_UI_ALPHA_BLEED_2026-12-19.md` ; ตาราง id: `docs/UI_ALPHA_BLEED_ID_MAP_2026-12-19.json`
- **สิ่งที่เปลี่ยน:** รูป UI ที่ใช้ในเกม 367 รูป มีสีดำซ่อนใต้ส่วนโปร่งใส (Roblox ย่อรูปแล้วสีดำซึมเป็นขอบ) -> เติมสีขอบ (pixelfix) แล้วอัปโหลดใหม่ **330 รูป** (37 รูปไม่ต้องแก้) และเปลี่ยน id ใหม่ทุกที่; ลบขอบ default 1px สีเข้มของ GuiObject ที่สร้างด้วยสคริปต์ (พบ 63 จุด) ด้วย LocalScript ใหม่ `UIBorderGuard`
- **ตำแหน่งในเกม:** 32 สคริปต์ (Shared.Config 14 ตัว, ItemEffectInfo, PigBirthRevealUI, PigBreedingAnimationUI, LoadingScreen, PlayerService, GameHUD, PigCareHUD, PigMarketUI, AdminConsoleUI ฯลฯ) + ใหม่ `StarterPlayer.StarterPlayerScripts.UIBorderGuard`
- **Asset ID:** old -> new 330 คู่ใน `docs/UI_ALPHA_BLEED_ID_MAP_2026-12-19.json` (asset_ids.json ใน `assets/ui/**` อัปเดตแล้ว)
- **สิ่งที่สำรองไว้:** `ServerStorage.Backups.UIAlphaBleed_2026-12-19` (32 สคริปต์); id เก่ายังใช้ได้บน Roblox
- **สิ่งที่ทดสอบแล้ว:** Play Mode desktop + iPhone 14, รูปโหลดครบ (PlayerGui 85/85, Config 224/225 — ตัวที่ fail เป็น id เสียง), ขอบ default เหลือ 0, Console ไม่มี error; ภาพ `docs/screenshots/ui_alpha_bleed_2026-12-19/`
- **สิ่งที่ยังค้าง:** ยังไม่ publish; ยังไม่ได้ screenshot ทุกหน้าทีละหน้า (shop/bag/pig info/birth reveal/admin)
- **วิธีทำต่อ:** รูปใหม่ทุกรูปให้รัน `python tools/pixelfix_alpha_bleed.py` ก่อนอัปโหลด; รูปที่อยู่บน Roblox แล้วใช้ `tools/pixelfix_studio.luau`

## 2026-12-19: ผู้เล่นกดคลอดลูกหมูเอง (Studio TeamCreate v877, ยังไม่ publish) `[PlayerBirth 2026-12-19]`

รายละเอียดเต็ม + patch replay: `docs/HANDOFF_PLAYER_BIRTH_2026-12-19.md`
- **สิ่งที่เปลี่ยน:** ครรภ์ครบเวลาไม่คลอดอัตโนมัติแล้ว (ออนไลน์/ออฟไลน์/น้ำยาเร่งคลอด) → แม่หมูได้ `ReadyToBirth=true` → ผู้เล่น **แตะที่แม่หมู** / กด Prompt "คลอดลูกหมู" / กดปุ่ม "คลอดลูกหมู" ในหน้าข้อมูลหมู → server `Breeding.Deliver` → spawn ลูก + `Remotes.PigBirth` เหมือนเดิม (การ์ด reveal ขึ้นตามปกติ); ฟาร์มเต็ม = ไม่คลอด ครรภ์ยังอยู่ + toast
- **ตำแหน่งในเกม:** `Pigs.PigBreedingService` (ReadyRow/IsReady/Deliver, Step ไม่ grant), `Services.PigService` (คำสั่ง `"Deliver"` ใน `Remotes.PigInspect`), ใหม่ `StarterPlayerScripts.Controllers.PlayerBirthClient`, `PigInspectController`, `PigCareHUD`, `GameHUD`, `OfflineProgressToast`, `Localization`, `PigInformationText`, `GameIcons`, `TutorialConfig`
- **Asset ID (รูปเจนใหม่):** BirthReady `rbxassetid://116680517503987`, BirthBundle `rbxassetid://115501651761580` (`tools/gen_player_birth_icons.py` → `assets/ui/player_birth/`)
- **สิ่งที่สำรองไว้:** `ServerStorage.Backups.PlayerBirth_2026-12-19` (11 สคริปต์)
- **สิ่งที่ทดสอบแล้ว:** ไม่คลอดเองเมื่อครบเวลา, Prompt/คลิกที่ตัวหมู/ปุ่มหน้าข้อมูล คลอดได้และ PigBirth ยิงครั้งเดียว, ฟาร์มเต็ม, rejoin ยังพร้อมคลอด, Console ไม่มี error; ภาพ `docs/screenshots/player_birth_2026-12-19/`
- **สิ่งที่ยังค้าง:** ยังไม่ทดสอบบนมือถือจริง; พบว่า raycast แตะหมูทั่วไปยิงไม่โดน (collision group FarmPig) — ของเดิม ไม่ได้แก้; ยังไม่ publish
- **วิธีทำต่อ:** ดูหัวข้อ "วิธีทำต่อ" ใน doc ด้านบน

## 2026-12-19: การ์ดเปิดตัวลูกหมูเกิดใหม่ตามความหายาก (Studio TeamCreate v873, ยังไม่ publish) `[BirthReveal 2026-12-19]`

รายละเอียดเต็ม: `docs/HANDOFF_BIRTH_REVEAL_2026-12-19.md`
- ใหม่ `ReplicatedStorage.Shared.Modules.PigBirthRevealUI` (`src/Shared/Modules/PigBirthRevealUI.lua`): กรอบ 7 แบบของ owner (Common/Uncommon/Rare/Epic/Legend/Spacial/Secret) + หมู 3D หล่นลงแท่น เด้ง squash, ชื่อพิมพ์ทีละตัว, ปุ่ม "รับ"/"OK", คิวหลายตัว, ปิดเองใน 8 วิ
- เรียกจาก `PigInspectController` handler ของ `Remotes.PigBirth` (ไม่แก้ชื่อ/payload remote) -> ครอบคลุมคลอดปกติ, Labor Potion/admin instant birth, Co-op Booth
- **Limited ไม่มีการ์ด** (owner: "Limited ไม่เอา") — Limited/rarity ที่ไม่รู้จัก แสดงแค่ toast เดิม
- Asset: `assets/ui/birth_reveal/asset_ids.json` (7 กรอบ + SoftGlow + LightRays ที่เจนใหม่) ; Localization keys `BirthRevealRarity*`, `BirthRevealOk`
- Backup: `ServerStorage.Backups.BirthReveal_2026-12-19` (PigInspectController, Localization)
- ทดสอบ Play Mode ครบ 7 ระดับ + Limited ถูกข้าม + คิว + ปุ่ม/คลิกนอกการ์ด/ปิดเอง + มือถือ iPhone 14 (90% ความสูง) ; Console Client/Server ไม่มี error

## 2026-12-19: หน้าโหลดรอรูปภาพ/UI ให้ครบก่อนเข้าเกม (Studio TeamCreate v868, ยังไม่ publish) `[LoadingPreloadUI 2026-12-19]`

รายละเอียดเต็ม: `docs/HANDOFF_LOADING_PRELOAD_UI_2026-12-19.md`
- ใหม่ `ReplicatedStorage.Shared.Modules.UIAssetPreloader` (`src/Shared/Modules/UIAssetPreloader.lua`): รอ game load + HUD นิ่ง, เก็บ id รูปจาก PlayerGui + Shared.Config ทั้งหมด, PreloadAsync ทีละ 30 (ห่อด้วย ImageLabel เพราะ string id ได้ Failure), timeout 25 วิแล้วปล่อยเข้าเกม
- แก้ `ReplicatedFirst.LoadingScreen` (export เป็น `src/ReplicatedFirst/LoadingScreen.client.lua`): แถบ + "กำลังโหลดรูปภาพและ UI... x/y" (TH/EN), ปุ่มเข้าเกมโผล่หลังโหลดเสร็จ/timeout
- ทดสอบ: 263 รูป failed 0 ~6.3 วิ; timeout บังคับยังเข้าเกมได้; Console ไม่มี error; ไม่มี asset ใหม่
- รอบ 2 (v871): ช่วงแรกของหลอดวัดการโหลดเกมจริง (`ContentProvider.RequestQueueSize` + `game.Loaded`) แสดง "กำลังโหลดเกม... x/y" (หลอด 5-50%) ต่อด้วยรูป UI (52-98%) ไม่มีขั้นหลอกแล้ว

## 2026-12-19: ปุ่ม < / > หน้าข้อมูลหมู เปลี่ยนเป็นรูปที่เจนใหม่ (Studio TeamCreate v864, ยังไม่ publish) `[PigInfoNavArrows 2026-12-19]`

รายละเอียดเต็ม + patch replay: `docs/HANDOFF_PIGINFO_NAV_ARROWS_2026-12-19.md`
- รูปใหม่ (สติกเกอร์ปุ่มกลมส้ม ลูกศรครีม + จมูกหมู): `tools/gen_pig_nav_arrow_icons.py` -> `assets/ui/pig_nav_arrows/`
- Asset: PigNavPrev `rbxassetid://85841453613208`, PigNavNext `rbxassetid://116609129785102` (เพิ่มใน `GameIcons`)
- `PigInspectController`: PrevPigBtn/NextPigBtn เป็น ImageButton 68px (hover/press สี + bounce) แทน TextButton `<` `>`
- สำรอง: `ServerStorage.Backups.PigInfoNavArrows_2026-12-19` (PigInspectController + GameIcons)
- ทดสอบ: รูปโหลดได้ แสดงผลทั้ง 2 ข้าง, คลิกรัวๆ 7 ครั้งยังไปจบตัวที่ถูก, Console ไม่มี Error; ภาพ `docs/screenshots/piginfo_nav_arrows_2026-12-19/`

## 2026-12-19: แก้ปุ่ม < / > หน้าข้อมูลหมู กดรัวๆ แล้วหมูไม่เปลี่ยนตัว (Studio TeamCreate v863, ยังไม่ publish) `[PigInfoRapidNav 2026-12-19]`

รายละเอียดเต็ม + patch replay: `docs/HANDOFF_PIGINFO_RAPID_NAV_2026-12-19.md`
- สาเหตุ: (1) โมเดลพรีวิว 3D ใน ViewportFrame ยังมี tag/PigId จึงถูกนับเป็นหมูในฟาร์ม (รายการซ้ำ -> เปิด clone -> ค้าง/วน) (2) server Inspect cooldown 0.35s ทำให้การกดเร็วๆ ล้ม (3) ลูปของการกดเก่าเปิดหมูทับการกดล่าสุด
- แก้ `PigInspectController` เฉพาะจุด: `getFarmPigs` ใช้ `IsDescendantOf(workspace)`; `navTarget` ขยับทันทีทุกการกด + ลูปเดียวรอ cooldown แล้วโหลดตัวล่าสุด (ผลเก่าทิ้งด้วย ticket); เปิดจากที่อื่นยกเลิกการเลื่อน
- สำรอง: `ServerStorage.Backups.PigInfoRapidNav_2026-12-19.PigInspectController`
- ทดสอบ: กด `>` 15 ครั้ง/40ms และ `<` 13 ครั้ง/30ms จบที่ตัวที่คำนวณไว้ ชื่อ/Breed/โมเดล 3D ตรง viewport มีโมเดล 1 ตัว; Console ไม่มี Error

## 2026-12-19: ปรับสมดุลราคายาในร้านลิลี่ (Studio TeamCreate v861 + Repo, ยังไม่ publish) `[PotionPrices 2026-12-19]`

รายละเอียดเต็ม: `docs/HANDOFF_POTION_PRICES_2026-12-19.md`

### สิ่งที่เปลี่ยน
- `ItemRegistry` (Studio + `src/Shared/Config/ItemRegistry.lua`): I007 โพชั่นเร่งโต Lv.2 **220 -> 450**, I008 โพชั่นเร่งโต Lv.3 **380 -> 1500** (แก้แค่ Price ไม่แตะกลไก); ตัวอื่นคงเดิม (I002 50, I004 100, I010-I012 300/600/1200, I026-I028 120/220/320, I029-I031 150/280/420)
- เหตุผล: ราคาเทียบมูลค่าเวลาโตที่ประหยัดได้ (Lv.1 20/นาที, Lv.2 22.5/นาที, Lv.3 25/นาที) เดิม Lv.2/Lv.3 ถูกเกิน (11 และ 6.3/นาที)
- ค่าที่อ่านได้: PigBreedingConfig `Fee=200, Duration=1800, Cooldown=3600, OffspringCount=1`; GrowthPotion ลดเวลาแบบ `GrowthBoostSeconds` คงที่ (Frac เป็นแค่ fallback) ไม่จำกัดขวดต่อหมู; PigMarketUI อ่านราคาจาก ItemRegistry ไม่ได้เขียนตาย

### ตำแหน่งในเกม
ร้านลิลี่ (CommunityPlaza.VillageNPCs.Lily) -> ร้านอาหารและยา -> แท็บ "ยา & ยีน"

### Asset ID
ไม่มีไอคอนใหม่ (ไม่ได้แก้ UI)

### สิ่งที่สำรองไว้
- `ServerStorage.Backups.PotionPrices_2026-12-19.ItemRegistry`

### สิ่งที่ทดสอบแล้ว
- Play Mode: การ์ดแสดง I007 450 / I008 1,500; กดซื้อ x1 หักเหรียญ 450 และ 1,500 ตรง; Console Client+Server ไม่มี Error; ภาพใน `docs/screenshots/potion_prices_2026-12-19/`

### สิ่งที่ยังค้าง
- ลูป Legendary (P022 10,000 + I008 3 ขวด -> โรงงาน ~49,875) ยังกำไร ~35k เพราะยาลดเวลาแบบวินาทีคงที่ แก้ได้ด้วยกลไก (จำกัด 2 ขวด/ตัว หรือลดเป็น % ของเวลาโต) รอเจ้าของตัดสินใจ
- ยังไม่ publish

### วิธีทำต่อ / ย้อนกลับ
- ย้อนกลับ: ตั้ง I007 `Price=220`, I008 `Price=380` หรือคัดลอกจาก backup ข้างบน แล้ว revert commit

## 2026-12-18 (รอบ 12): สำรองข้อมูลผู้เล่นทั้งหมด + Tag "Beta Test" (Studio TeamCreate v833, ยังไม่ publish)

รายละเอียดเต็ม: `docs/HANDOFF_BETA_TAG_PLAYER_BACKUP_2026-12-18.md`
- อ่าน `OwnedPigs_v1` ครบ 17 คน (read-only) เก็บไว้ในเครื่องที่ `backups/player_data/` (JSON เต็ม + CSV สรุป) — ไม่ push (อยู่ใน .gitignore)
- Tag แสดงผล "Beta Tester" -> "Beta Test" ใน ChristmasEventServer / ChatStyler / CustomPlayerList / AdminConsoleUI preset; สำรองที่ `ServerStorage.Backups.BetaTestTag_2026-12-18`
- **ยังไม่รีเซ็ตของ** — รอเจ้าของยืนยันการใช้ `LaunchResetConfig.ResetEnabled = true` (ย้ายไป `OwnedPigs_v2`, v1 ไม่ถูกลบ) และเรื่องคืนของ/ของขวัญ Beta

## 2026-12-18 (รอบ 11): แท็บ REDEEM CODES ใน Admin Console (Studio TeamCreate v832 + Repo, ยังไม่ publish) `[AdminRedeemCodes 2026-12-18]`

รายละเอียดเต็ม: `docs/HANDOFF_ADMIN_REDEEM_CODES_2026-12-18.md`

### สิ่งที่เปลี่ยน
- ใหม่ `ServerScriptService.Services.RedeemCodeService`: โค้ดแลกของที่แอดมินสร้างเอง เก็บใน DataStore `RedeemCodes_v1` (Studio: `RedeemCodes_Studio_v1`) รางวัล Coins / Candy Canes / Item, MaxUses (0 = ไม่จำกัด), 1 คน 1 ครั้ง, วันเริ่ม/หมดอายุเวลาไทย, เปิด/ปิด, จองสิทธิ์ด้วย UpdateAsync + rollback ถ้าแจกพัง, MessagingService ล้าง cache ทุกเซิร์ฟเวอร์
- `RewardsAndAdminService`: RedeemCode เช็ค DataStore ก่อน แล้ว fallback ไป `RewardsConfig.Codes`; action แอดมินใหม่ `CodesList / CodeCreate / CodeUpdate / CodeSetEnabled / CodeDelete / CodeRestoreBuiltIn`
- ลบโค้ด built-in (WELCOME, HAPPYPIG, NINJAHOG, PRANKTIME) ได้ด้วย tombstone ใน key `__index.DeletedBuiltIn` (ปฏิเสธทันทีทุกเซิร์ฟเวอร์ ไม่ต้อง publish) และกู้คืนได้; ลบต้องกดยืนยันทุกครั้ง
- `Localization`: `CodeExpired`, `CodeNotStarted`, `CodeUsedUp`, `CodeDisabled`, `CodeRewardFailed`, `Wait`
- `AdminConsoleUI`: แท็บที่ 7 REDEEM CODES (รายการโค้ด + ฟอร์มแก้ไข) ใช้ได้บนมือถือ 800x360 / 667x375

### Asset ID ไอคอนใหม่ (เจนใหม่ ไม่มี emoji)
Admin_Tab_Codes 118358026465297 • Admin_Code_Uses 130220208563626 • Admin_Code_Calendar 80061395394170 • Admin_Code_Gift 116735184196526 • Admin_Code_Dice 104925716292841 • Admin_Code_Trash 122762105895877 • Admin_Code_Restore 76522457297161 • Admin_Code_Add 132906026981196

### สิ่งที่สำรองไว้
- `ServerStorage.Backups.AdminRedeemCodes_2026-12-18` (RewardsAndAdminService, AdminConsoleUI, Localization)

### สิ่งที่ทดสอบแล้ว
- แลกได้ / ใช้ซ้ำ / ใช้ครบ / หมดอายุ / ยังไม่เริ่ม / ปิดใช้ / rollback ตอนแจกพัง / โค้ดเดิม PRANKTIME ยังใช้ได้ / ลบ+กู้คืน built-in / ลบโค้ดแอดมิน / ไม่ใช่แอดมินถูกปฏิเสธทุก action / UI สร้าง-ลบผ่านปุ่มจริง / มือถือ 2 ขนาด / Console ไม่มี error

### สิ่งที่ยังค้าง
- ยังไม่ publish → ยังไม่ได้เทสข้ามเซิร์ฟเวอร์จริงและหลายผู้เล่น
- AdminConsoleUI เดิมยังมี emoji ใน toast/tooltip (`⛔` `⏳` `⚠`) ควรแก้ในงานถัดไป

## 2026-12-18 (รอบ 10): ราคาเหรียญในโต๊ะคราฟบนมือถือ (Studio TeamCreate v826 + Repo, ยังไม่ publish) `[CraftPriceCompact 2026-12-18]`

### ปัญหา
- บนมือถือ ช่องราคาเหรียญกว้าง 42px ทำให้ 2500 และ 25000 แสดงเป็น "250" ทั้งคู่
- ที่จอ 667x375 แถวสูตรยาว (น้ำยารีเพดาน: วัตถุดิบ 6 ชนิด + เหรียญ) ถูกตัดหัวท้าย มองไม่เห็นวัตถุดิบตัวแรกและราคา

### สิ่งที่เปลี่ยน (GameHUD `openCraftingModal`)
- ราคาแบบย่อ: 1000 ขึ้นไปแสดงเป็น "2.5k" / "25k" และล้านขึ้นไปเป็น "1.2M"; ต่ำกว่า 1000 แสดงเต็มเหมือนเดิม
- ถ้าแถววัตถุดิบยาวเกินช่อง จะย่อทั้งแถวให้พอดี (UIScale ต่ำสุด 0.5) และลด MinTextSize ของตัวเลขตามสัดส่วน เพื่อให้ "0/15" กับ "25k" ไม่ถูกตัด

### สิ่งที่สำรองไว้
- `ServerStorage.Backups.CraftPriceCompact_2026-12-18.GameHUD`

### Repo
- `src/Client/UI/GameHUD.client.lua` ได้ 2 จุดนี้แล้ว (ไฟล์ทั้งไฟล์ไม่ตรงกับ Studio อยู่แล้วตั้งแต่ก่อน)

### สิ่งที่ทดสอบแล้ว
- จอ 800x360 และ 667x375: ราคาแสดง 2.5k / 25k และทุกแถวแสดงครบ ไม่ถูกตัด
- Console ไม่มี error
- รูป: `docs/screenshots/expeditions_2026-12-18/craft_price_*.jpg`
## 2026-12-18 (รอบ 9): ย้ายปุ่ม "People (N)" บนมือถือขึ้นไปแถวบนสุด มุมขวา (Studio TeamCreate v824 + Repo, ยังไม่ publish) `[PeopleButton 2026-12-18]`

### ปัญหา
- บนมือถือ ปุ่ม "People (1)" บังปุ่มปิด (X) ของหน้าต่างโต๊ะคราฟ และหน้าต่างอื่นๆ ใน HappyPigGameHUD
- ปุ่มนี้เป็น UI ของเกมเราเอง (`StarterPlayerScripts.UI.CustomPlayerList` → `PlayerGui.CustomPlayerListGui.OpenPlayerListBtn`) ไม่ใช่ CoreGui ของ Roblox

### สิ่งที่เปลี่ยน
- บนมือถือ ย้ายปุ่มขึ้นไปอยู่ในแถว top bar ของ Roblox ชิดขวาสุด
  - คำนวณจาก `GuiService.TopbarInset` ลบด้วย `GetGuiInset()`
  - คำนวณใหม่เมื่อ TopbarInset เปลี่ยน
- ตอนเปิดหน้าต่างท่าเรือสำรวจ (`ExpeditionUI.Window` ซึ่งเต็มจอถึงแถวบน) ปุ่มจะซ่อน เพื่อไม่ให้บังตัวนับ "ช่องเรือ" และปิดหน้าต่างแล้วปุ่มก็กลับมา
- PC ไม่เปลี่ยน (PC ไม่มีปุ่มนี้ ใช้ Tab)
- ตัวรายชื่อผู้เล่นตอนเปิดยังอยู่ที่เดิม (ใต้ top bar มุมขวา)

### สิ่งที่สำรองไว้
- `ServerStorage.Backups.PeopleButton_2026-12-18.CustomPlayerList`

### Repo
- `src/Client/UI/CustomPlayerList.client.lua` เป็นไฟล์ใหม่ (ก่อนหน้านี้ไม่มีใน repo) hash ตรงกับ Studio

### สิ่งที่ทดสอบแล้ว
- จอ 800x360, 667x375 และ iPhone 14 แนวนอน: ปุ่มอยู่บนแถวบนสุดมุมขวา และปุ่มปิดของโต๊ะคราฟไม่โดนบัง
- กดปุ่มแล้วเปิดรายชื่อได้
- ปุ่มซ่อนตอนเปิดท่าเรือ และกลับมาตอนปิด
- Console ไม่มี error
- รูป: `docs/screenshots/expeditions_2026-12-18/people_button_*.jpg` (`people_button_before_800x360.jpg` คือก่อนแก้)

### หมายเหตุ
- บนมือถือ RightResourceBars ยังเลื่อนลงที่ y=42 แบบเดิม (เดิมเว้นที่ไว้ให้ปุ่ม People) ตอนนี้ขยับขึ้นได้ถ้าต้องการ
- user_mouse_input ใน Device Simulator: พิกัดเป็นพิกัด GUI (ใต้ top bar) และแกน x อาจเลื่อนตาม letterbox; จะกดของในแถว top bar ใช้ y ติดลบ
## 2026-12-18 (รอบ 8): ไอคอน M117-M120 เป็นรูปของเจ้าของ (Studio TeamCreate v822 + Repo, ยังไม่ publish) `[ExpeditionsMaterials 2026-12-18]`

### สิ่งที่เปลี่ยน
- MaterialRegistry: เปลี่ยนไอคอน M117-M120 เป็นรูปของเจ้าของ (ตัดขอบ ย่อเหลือ 512 แล้วอัปโหลด) ตอนนี้วัตถุดิบสำรวจครบทั้ง M101-M120 แล้ว

### asset ID (เพิ่มใน `owner_materials/asset_ids.json` และจด `old_asset` ไว้ด้วย)
- M117 ละอองดาว 74605956538920 (เดิม 133438691541360)
- M118 แก่นเนบิวลา 122058130122290 (เดิม 130185801453965)
- M119 ขนนกสวรรค์ 122706222836794 (เดิม 92775786730743)
- M120 หัวใจดารา 76186262389509 (เดิม 125286520973209)

### สิ่งที่สำรองไว้
- `ServerStorage.Backups.ExpeditionsMaterials_2026-12-18.MaterialRegistry_beforeM117`

### สิ่งที่ทดสอบแล้ว
- ป๊อปอัปรางวัล (หีบรุ้ง โซน 9/10), กระเป๋าแท็บวัตถุดิบ, โต๊ะคราฟแถวน้ำยารีเพดาน: ทั้งบน desktop และจอ 800x360
- Console ไม่มี error
- Repo `src/Shared/Config/MaterialRegistry.lua` hash ตรงกับ Studio
- รูป: `docs/screenshots/expeditions_2026-12-18/materials_M117-M120_*.jpg`

### สิ่งที่เจอระหว่างทดสอบ (มีมาก่อนแล้ว ยังไม่ได้แก้)
- โต๊ะคราฟบนจอโทรศัพท์: ช่องราคาเหรียญแคบ ทำให้ "2500" แสดงเป็น "250" และ "25000" แสดงเป็น "250"
- ต้นเหตุคือ label `CC` ใน GameHUD (~บรรทัด 1711) กว้างประมาณ 24px
- ทางแก้: ย่อเป็น 2.5k/25k หรือขยายช่อง

### หมายเหตุ Studio
- Play ที่เริ่มทันทีหลังแก้ Source บางครั้งได้โค้ดเก่า ต้องหยุดแล้วเริ่มใหม่
## 2026-12-18 (รอบ 7): ลบวัตถุดิบเก่า M001-M006 ออกจากเกมทั้งหมด (Studio TeamCreate v821 + Repo, ยังไม่ publish) `[RemoveLegacyMats 2026-12-18]`

เจ้าของขอให้ลบวัตถุดิบเก่าออกทั้งหมด ให้เหลือแต่วัตถุดิบสำรวจใหม่ M101-M120

### ของเก่าที่ผู้เล่นมีอยู่: แปลง 1:1 (ไม่ได้ลบทิ้ง)
| เก่า | ใหม่ |
|---|---|
| M001 สมุนไพรทุ่งหญ้า (Common) | M101 เห็ดหมวกเรืองแสง (Common โซน 1) |
| M004 ข้าวสาลีทอง (Common) | M103 เหรียญโจรสลัด (Common โซน 2) |
| M002 เห็ดเรืองแสง (Rare) | M102 โคลเวอร์ภูติ (Rare โซน 1) |
| M005 สปอร์ป่าลึก (Rare) | M104 เศษแผนที่สมบัติ (Rare โซน 2) |
| M003 ผลึกแสงดาว (Legendary) | M110 ผลึกออโรร่า (Rare โซน 5) |
| M006 แร่อุกกาบาต (Legendary) | M112 เกล็ดมังกร (Rare โซน 6) |

- ตารางนี้อยู่ในโมดูลใหม่ `ReplicatedStorage.Shared.Config.LegacyMaterialMap`
- `PigDataStore.Open` แปลงตอนโหลดโปรไฟล์ ลบคีย์เก่าทิ้ง และตั้ง `Economy.LegacyMatsMigrated=1` พร้อม log `[PigDataStore] RemoveLegacyMats: user X converted N old materials`
- `InventoryService.AddMaterial` และ `ExpeditionService.grant` แปลง id เก่าเป็นใหม่ด้วย จดหมายเก่าหรือรอบสำรวจที่สุ่มของไว้ก่อนแก้จึงยังได้ของใหม่

### สูตรคราฟที่เปลี่ยน (ราคาเหรียญเท่าเดิม)
- R_GROW_1 โพชั่นเร่งโต 1: M101×2 + M103×2 + 20
- R_GROW_2 โพชั่นเร่งโต 2: M101×3 + M103×3 + M102×1 + 50
- R_MED ยารักษา/ยาแก้พิษ: M101×2 + M102×1 + 15
- R_GENE_1 ขวดยีน 1: M102×2 + M104×2 + 80
- R_GENE_2 ขวดยีน 2: M104×2 + M110×1 + M112×1 + 160
- ลบ R_REROLL_OLD (น้ำยารีสเตตัสสูตรวัตถุดิบเก่า) เพราะยังทำได้จาก R_REROLL
- สูตรของระบบสำรวจ (R_REROLL, R_VIT_TONIC, R_SPEED_TICKET, R_FOCUS, R_PRIME, R_CAP) ไม่ได้แตะ

### แหล่งได้ของที่เปลี่ยน (เปลี่ยน id ตามตารางข้างบน)
- PigConfig ค่าล็อกสเตตัสตอนรีโรล, DailyQuestConfig ของรางวัลเควส, CoopConfig ของดรอปและรางวัลบอส, LiveOpsConfig ของดรอปอีเวนต์
- ExpeditionConfig: ลบรายการ `Legacy` ของทุกโซน และตั้ง `LegacyMatChance=0` (หีบไม่ดรอปของเก่าแล้ว)
- MaterialRegistry: ลบ M001-M006 ออก
- กระเป๋า (GameHUD): แท็บวัตถุดิบแสดงแค่ M101-M120

### สิ่งที่สำรองไว้
`ServerStorage.Backups.RemoveLegacyMats_2026-12-18` เก็บ 11 สคริปต์ก่อนแก้:
MaterialRegistry, FactoryRecipeConfig, PigConfig, DailyQuestConfig, CoopConfig, LiveOpsConfig, ExpeditionConfig, ExpeditionService, PigDataStore, InventoryService, GameHUD

### Repo
- ไฟล์เหล่านี้ hash ตรงกับ Studio ทั้งไฟล์: `src/Shared/Config/` MaterialRegistry, FactoryRecipeConfig, ExpeditionConfig, LegacyMaterialMap (ไฟล์ใหม่); `src/Server/Services/ExpeditionService.lua`; `src/Server/Data/PigDataStore.lua`
- GameHUD ได้แค่ matOrder
- PigConfig / DailyQuestConfig / CoopConfig / LiveOpsConfig / InventoryService **ไม่มีใน repo** อยู่แล้ว จึงเปลี่ยนแค่ใน Studio (การเปลี่ยนเขียนไว้ข้างบน)

### สิ่งที่ทดสอบแล้ว (Play)
- ใส่ของเก่า 17 ชิ้นแล้ว Close→Open: แปลงครบทุกตัว ไม่เหลือคีย์เก่า และตั้ง flag แล้ว (ข้อมูลเทสต์เดิมก็มีของเก่า 48 ชิ้น ซึ่งแปลงแล้วเช่นกัน)
- `AddMaterial("M006")` เข้า M112
- ทุกสูตรใช้ id ที่มีจริง และ config ทั้งหมดไม่มี id วัตถุดิบที่ไม่มีอยู่
- คราฟ R_GROW_1 / R_MED / R_GENE_1 ได้ ส่วน R_REROLL_OLD ขึ้น Invalid
- เปิดหีบสำรวจ 48 หีบ (โซน 1-6 ระดับ Bronze-Rainbow) ไม่มีของเก่าดรอปเลย
- กระเป๋าและโต๊ะคราฟไม่มีของเก่า ทั้งบน desktop และจอ 800x360
- Console ไม่มี error
- รูป: `docs/screenshots/expeditions_2026-12-18/legacy_removed_*.jpg`

### สิ่งที่ยังค้าง
- M117-M120 ยังเป็นไอคอนเดิม (รอเจ้าของแนบไฟล์)
- ถ้าจะคืนค่า ให้เอาสคริปต์จากโฟลเดอร์สำรองไปทับ แต่ข้อมูลผู้เล่นที่แปลงไปแล้วจะไม่ย้อนกลับ
## 2026-12-18 (รอบ 6): ไอคอนวัตถุดิบสำรวจ M101-M116 + ไอเทมสำรวจ I033-I037 เป็นรูปของเจ้าของ (Studio TeamCreate v820 + Repo, ยังไม่ publish) `[ExpeditionsMaterials 2026-12-18]` `[ExpeditionsItems 2026-12-18]`

### สิ่งที่เปลี่ยน
- MaterialRegistry: ไอคอน M101-M116 เป็นรูปของเจ้าของ (ตัดขอบโปร่งใส ย่อเหลือ 512 แล้วอัปโหลด) ส่วน **M117-M120 ยังเป็นรูปเดิม** เพราะรูปอยู่ใน Library ของโปรเจกต์ ซึ่งเครื่องนี้อ่านไม่ได้ ต้องให้เจ้าของแนบไฟล์มาตรงๆ
- ItemRegistry: ไอคอน I033-I037 เป็นรูปของเจ้าของ (ยาฟื้นพลังสำรวจ, น้ำยารีสเตตัสเจาะจง, น้ำยารีสเตตัสพรีเมียม, น้ำยารีเพดาน, ตั๋วเร่งเรือเหาะ)
- แก้บั๊กในกระเป๋า (GameHUD):
  - แท็บวัตถุดิบนับ M101-M120 แต่ไม่เคยแสดงรายการ ตอนนี้แสดงครบแล้ว (`matOrder` เพิ่ม M101-M120)
  - ไอเทม I033-I037 ถูกนับในแท็บยา แต่ไม่มีช่องให้เห็น ตอนนี้แสดงในแท็บยาแล้ว (ใช้ไอคอนจาก ItemRegistry, `EXP_BAG_TAGS`)
- Hook ทดสอบ Studio (มีแค่ใน Studio): `LocalPlayer:SetAttribute("StudioBagPickTest","CRAFT")` = เปิดโต๊ะคราฟ
- จุดที่ไอคอนเปลี่ยนตามเอง (ทุกจุดอ่าน Icon จาก registry): ป๊อปอัปรางวัลเปิดหีบ, กระเป๋า, โต๊ะคราฟ (ทั้งวัตถุดิบและไอเทมที่ได้)

### asset ID
- วัตถุดิบ (`assets/ui/expeditions_2026-12-17/owner_materials/asset_ids.json`):
  - M101 86902862770403 · M102 134477149054540 · M103 140274496953500 · M104 77193913269925
  - M105 129517377779989 · M106 106015263920184 · M107 108195997589438 · M108 77964246834340
  - M109 122381798678932 · M110 127292985407784 · M111 93802324004396 · M112 135744572238076
  - M113 82727657694579 · M114 132141309719020 · M115 88523032354456 · M116 133370194078127
- ไอเทม (`assets/ui/expeditions_2026-12-17/owner_items/asset_ids.json`):
  - I033 94066843367228 · I034 132348263293924 · I035 72001605761764 · I036 116082529772334 · I037 82182622858037

### สิ่งที่สำรองไว้
- `ServerStorage.Backups.ExpeditionsMaterials_2026-12-18` (MaterialRegistry, GameHUD ก่อนแก้)
- `ServerStorage.Backups.ExpeditionsItems_2026-12-18` (ItemRegistry ก่อนแก้)
- ไอคอนเดิมของ I033-I037 จดไว้ใน `old_asset_id` ใน asset_ids.json

### Repo
- `src/Shared/Config/MaterialRegistry.lua` และ `src/Shared/Config/ItemRegistry.lua` เป็น**ไฟล์ใหม่** (ก่อนหน้านี้ไม่มีใน repo) hash ตรงกับ Studio
- `src/Client/UI/GameHUD.client.lua` ได้แค่ส่วนแก้กระเป๋า 2 จุด (ไฟล์ GameHUD ใน repo **ไม่ตรงกับ Studio ทั้งไฟล์** อยู่แล้ว; hook CRAFT ไม่ได้ใส่ เพราะใน repo ไม่มีตัวจัดการ StudioBagPickTest)

### สิ่งที่ทดสอบแล้ว (Play, desktop และจอโทรศัพท์ 800x360)
- ป๊อปอัปรางวัลแสดงไอคอนวัตถุดิบและ I033 ใหม่, กระเป๋าแท็บวัตถุดิบ 26 แถว และแท็บยามี I034/I035/I037, โต๊ะคราฟแสดงไอคอนใหม่ทั้งวัตถุดิบและผลลัพธ์
- จอโทรศัพท์: กระเป๋า, โต๊ะคราฟ, ป๊อปอัป ไม่ล้นจอ
- Console: ไม่มี error (มีแค่ `[ChristmasEvent] Waiting…`)
- รูป: `docs/screenshots/expeditions_2026-12-18/materials_*.jpg`, `items_*.jpg`

### สิ่งที่ยังค้าง / วิธีทำต่อ
- M117-M120 (Stardust, Nebula Essence, Celestial Feather, Heart of Stars): ให้เจ้าของแนบรูปมาตรงๆ แล้วทำแบบเดียวกัน ได้แก่ ตัดขอบ, ย่อเหลือ 512, upload_image, แก้ Icon ใน MaterialRegistry และเพิ่มเข้า asset_ids.json
## 2026-12-18 (รอบ 5): รูปโบราณวัตถุ (Relic) 10 ชุดเป็นรูปของเจ้าของ (Studio TeamCreate v813 + Repo, ยังไม่ publish) `[ExpeditionsRelics 2026-12-18]`

### สิ่งที่เปลี่ยน
- เปลี่ยน `Zones[].Relic` ทั้ง 10 โซนใน ExpeditionConfig เป็นรูปที่เจ้าของส่งมา (ตัดขอบโปร่งใสออกแล้วย่อเหลือ 512x512 ก่อนอัปโหลด)
- หน้า "โบราณวัตถุ" ในท่าเรือ: เปลี่ยนจุดสีเป็นรูปชิ้นส่วน 3 ชิ้น แต่ละชิ้นใช้รูปของชุด และมีป้ายเลข 1/2/3 (ป้ายสีทอง = มีแล้ว, สีเทา = ยังไม่มี)
  - ชิ้นที่ยังไม่มีเป็นเงามืด; ชุดที่ยังไม่มีสักชิ้น รูปใหญ่ก็เป็นเงามืดด้วย; ชุดครบ 3 ชิ้น การ์ดเป็นสีเขียว (เหมือนเดิม)
- ป๊อปอัปรางวัล: ช่องโบราณวัตถุใช้รูปใหม่ และมีป้ายเลขชิ้นที่ได้
- Hook ทดสอบ Studio: `StudioFakeRun(tier, zone, -1)` (ใส่ a3 ติดลบ) = run ที่จบแล้วและได้ชิ้นที่ยังขาดแน่นอน (`run.StudioForceRelic`)

### ตำแหน่งในเกม
- `ReplicatedStorage.Shared.Config.ExpeditionConfig` (Zones[].Relic)
- `StarterPlayer.StarterPlayerScripts.UI.ExpeditionUI` (renderRelics, pieceBadge, showRewards)
- `ServerScriptService.Services.ExpeditionService` (แค่ hook ทดสอบ)
- Repo: ไฟล์ src ทั้ง 3 ไฟล์ hash ตรงกับ Studio

### asset ID (`assets/ui/expeditions_2026-12-17/owner_relics/asset_ids.json`)
- 1 ชุดเห็ดวิเศษ 134652279668756 · 2 ชุดโจรสลัด 91131765912347 · 3 ชุดภูตซากุระ 114429720195170 · 4 ชุดห้วงสมุทร 130139274182130 · 5 ชุดผลึกน้ำแข็ง 125080036950614
- 6 ชุดเตาหลอมมังกร 100522784150143 · 7 ชุดฟาโรห์ทองคำ 106291288456385 · 8 ชุดจักรกล 95824719762400 · 9 ชุดอวกาศ 125310437468070 · 10 ชุดดาราสวรรค์ 115346646008974
- รูปต้นฉบับอยู่ใน `owner_relics/` ส่วนรูปที่อัปโหลดจริงอยู่ใน `owner_relics/icon512/`

### สิ่งที่สำรองไว้
- `ServerStorage.Backups.ExpeditionsRelics_2026-12-18` = ExpeditionConfig, ExpeditionService, ExpeditionUI ก่อนแก้ (Disabled)

### สิ่งที่ทดสอบแล้ว
- Studio Play: บังคับให้ดรอปโบราณวัตถุ → ป๊อปอัปแสดงรูปพร้อมเลขชิ้น; สะสมชุดเห็ดครบ 3 ชิ้น → การ์ดเป็นสีเขียว; ชุดที่ยังไม่มีเป็นเงามืด
- Desktop + มือถือ 800x360 (samsung_galaxy_a06): หน้าโบราณวัตถุพอดีจอ, Lua error 0
- รูป: `docs/screenshots/expeditions_2026-12-18/relic_*.jpg` (6 รูป)

### สิ่งที่ยังค้าง
- รูปวัตถุดิบ M101-M120 และไอเทม I033-I037 ฯลฯ เจ้าของจะส่งมาให้เปลี่ยนเป็นงานต่อไป
- Device Emulator ใน Studio อาจยังเปิดค้างไว้ (ปิดเองได้ที่ Test → Device)
- ยังไม่ publish

## 2026-12-18 (รอบ 4): หีบรางวัลสำรวจ 5 ระดับ ไม้/ทองแดง/เงิน/ทอง/รุ้ง ตามรูปของเจ้าของ + แสง/ออร่า (Studio TeamCreate v812 + Repo, ยังไม่ publish) `[ExpeditionsChests 2026-12-18]`

### สิ่งที่เปลี่ยน
- **เพิ่มระดับ "ไม้" (Wood)** ใต้ทองแดง: TeamScore/พลังแนะนำ 25-49% → หีบไม้ (เหรียญ x0.30 + วัตถุดิบธรรมดาของโซน 1 ชิ้น, ไม่มีวัตถุดิบเก่า/ไอเทม). ทองแดง 50-79%, เงิน 80-109%, ทอง 110-149%, รุ้ง 150%+ คงเดิม
  - `Config.MinLaunchRatio` 0.50 → **0.25** (ต่ำกว่า 25% ยังส่งไม่ได้) และข้อความ LowPower เป็น 25%
  - id ระดับเป็นข้อความเหมือนเดิม (run.LootTier, rewards.Tier) → run เก่าใช้ได้; ค่าเดียวที่เก็บเป็นเลข `ExpV2.Best` ถูกแปลงครั้งเดียว (`TierV = 2`, `Config.LegacyTierIds`)
  - ExpeditionService: โอกาสได้ไอเทมใช้ `Config.TierIndex.Gold/Silver` แทนเลขตายตัว
- **หีบ 3D 5 แบบตามรูป**: เทมเพลตอยู่ที่ `ServerStorage.ExpeditionChestModels.{Wood,Bronze,Silver,Gold,Rainbow}` (สร้างด้วย `tools/build_expedition_chests.luau`). ฝาโค้ง + แถบโลหะ + หมุด + กุญแจ, หีบรุ้งมีปีกขนนก 4 เส้นและอัญมณี, ข้างในมีเหรียญทอง (Treasure) เห็นตอนเปิดฝา
  - `ExpeditionChestService` clone เทมเพลตตามระดับ (ขนาด 1.26-1.5) วางที่ทางเข้าฟาร์ม; ตอนรับ ฝาทั้งชิ้นหมุนเปิด 105° + แสงวาบ + ประกาย 30 เม็ด แล้วหีบจางหายไป (เหมือนเดิม)
  - แก้บัก: หีบ 2 ใบซ้อนที่เดียวกัน → แต่ละใบจำช่อง `Slot` ของตัวเอง (ใบใหม่ได้ช่องว่างต่ำสุด) + ห่างกันมากขึ้น
- **แสง/ออร่า** (เบาเครื่องสำหรับมือถือ): รุ้ง = ออร่าวงกลม + ประกาย + แสงไล่สีรุ้ง (ไล่สีฝั่ง client ใน LocalScript ใหม่ `ExpeditionChestFXClient` ที่ 20Hz); ทอง = แสงอุ่นสีทองนิดๆ + ประกายไม่กี่เม็ด; เงิน = แสงเย็นสีเงินนิดๆ + ประกายจางๆ; ทองแดง/ไม้ = ไม่มีแสง
- **รูปไอคอน**: แถบเดินทาง (LootChest), มาตรวัดระดับ 5 ช่อง (ช่องปัจจุบันใหญ่กว่า) และป๊อปอัปรางวัล ใช้รูปหีบของเจ้าของทั้ง 5 รูป (ไม่มี emoji)
- Hook ทดสอบ Studio เท่านั้น: `ExpeditionAction("StudioFakeRun", tier, zoneId, วินาที)` สร้าง run ปลอมไม่มีหมู; `StudioRush(runId, tier)` บังคับระดับ

### ตำแหน่งในเกม
- `ReplicatedStorage.Shared.Config.ExpeditionConfig` ↔ `src/Shared/Config/ExpeditionConfig.lua`
- `ServerScriptService.Services.ExpeditionService` / `ExpeditionChestService` ↔ `src/Server/Services/`
- `StarterPlayer.StarterPlayerScripts.UI.ExpeditionUI` ↔ `src/Client/UI/ExpeditionUI.client.lua`
- `StarterPlayer.StarterPlayerScripts.ExpeditionChestFXClient` ↔ `src/Client/ExpeditionChestFXClient.client.lua` (ใหม่)
- `ReplicatedStorage.Shared.Modules.ExpeditionCalculator` (แก้แค่คอมเมนต์)
- `ServerStorage.ExpeditionChestModels` (เทมเพลต 5 ใบ, 479 parts) ↔ `tools/build_expedition_chests.luau`
- ทุกไฟล์ใน repo hash ตรงกับ Studio

### asset ID (รูปหีบของเจ้าของ, `assets/ui/expeditions_2026-12-17/owner_chests/asset_ids.json`)
- ไม้ 97689496850320 · ทองแดง 107019858027988 · เงิน 128322526800556 · ทอง 110395275108427 · รุ้ง 90948272892386

### สิ่งที่สำรองไว้
- `ServerStorage.Backups.ExpeditionsChests_2026-12-18` = ExpeditionConfig, ExpeditionCalculator, ExpeditionService, ExpeditionChestService, ExpeditionUI ก่อนแก้ (Disabled)

### สิ่งที่ทดสอบแล้ว (Studio Play, ฟาร์ม 1)
- หีบ 5 ระดับขึ้นที่ทางเข้าฟาร์มคนละช่อง; รับหีบไม้ = 22 เหรียญ + Glow Cap 1 ชิ้น; รุ้ง 135 เหรียญ + rare + common 5; ทอง 105 เหรียญ + caps 5 + ยาโต Lv1; ฝาเปิด + ประกาย, หีบหายหลังรับ
- แถบเดินทางแสดงรูปหีบทอง, มาตรวัด 5 ระดับ, ป๊อปอัปบนมือถือ (iphone_14 sim) พอดีจอ; แสงรุ้งเปลี่ยนสีจริง; Lua error 0
- รูป: `docs/screenshots/expeditions_2026-12-18/chest_tier_*.jpg` (14 รูป)

### สิ่งที่ยังค้าง
- ~~ต้องให้เจ้าของยืนยันเกณฑ์ 25%~~ → **เจ้าของยืนยันแล้ว 2026-12-18: คง `MinLaunchRatio = 0.25` ไว้** (ทีม 25-49% ส่งสำรวจได้และได้หีบไม้)
- หีบไม้ถ้า "สำเร็จอย่างยอดเยี่ยม" วัตถุดิบอาจคูณ 2 เป็น 2 ชิ้น
- ใน Studio Edit อาจยังเปิด Device Emulator ค้างไว้ (ปิดเองได้ที่ Test → Device)
- ยังไม่ publish

### วิธีทำต่อ
- แก้รูปทรง/สีหีบ: แก้ `tools/build_expedition_chests.luau` แล้วรันใน Studio (Edit) เพื่อสร้าง `ServerStorage.ExpeditionChestModels` ใหม่ (เทมเพลตไม่มี PrimaryPart; ใช้ WorldPivot = จุดกลางพื้น, ด้านหน้า = -Z; attr `HingeRel`, `TopY`)
- ปรับรางวัล: `Config.Tiers` (CoinMult/MatMin/MatMax) ใน ExpeditionConfig

## 2026-12-18 (รอบ 3): แก้ "หมูลอย" บนเรือเหาะ (Studio TeamCreate v806 + Repo, ยังไม่ publish)

### สิ่งที่เปลี่ยน
- วัดเส้นดาดฟ้าจริงในรูป airship_owner.png (1024x578): ใต้บอลลูน y≈291, ขอบกราบเรือช่วงดาดฟ้าโล่งกลางลำ y≈413 (0.715) ช่วง x≈379-558
- `PigDeck` ย้ายไปอยู่ช่วงดาดฟ้านั้นพอดี (X 379/1024-558/1024, Y 0.46-0.75): ขอบล่างของหมู (เท้า, AnchorPoint Y=1) อยู่ต่ำกว่าเส้นกราบเรือเล็กน้อย
- เพิ่ม `HullFront` = รูปเรือเดิมตัดเฉพาะส่วนตัวเรือ/ราว/เชือก (ImageRect x300-680, y295-480 ตรงพิกเซล) วางทับหน้าหมู (ZIndex 4) → ขาหมูถูกราวเรือบัง ดูเหมือนยืนอยู่บนดาดฟ้า
- เรือสูงขึ้นเป็น 65% ของฉาก (เดิม 60%) หมูจึงใหญ่ขึ้น; หมูยังอยู่ใต้บอลลูน/เชือก และลอยขึ้นลงไปพร้อมเรือ (เป็นลูกของ Airship)
- หมู 1-4 ตัววางเองทีละช่อง (ไม่ใช้ UIListLayout แล้ว) เท้าชิดพื้นดาดฟ้า 4 ตัวจะเล็กลงนิดและซ้อนกันเล็กน้อย
- **บั๊กที่เจอ:** การเอียงเรือ (`ship.Rotation`) ทำให้ ViewportFrame (รูปหมู 3D) ไม่แสดงเลย → ตัดการเอียงออก เหลือแค่ขึ้นลงเบาๆ
- รูปหมูเป็น ViewportFrame 3D ไม่มีขอบใสด้านล่างให้ตัด (เท้าอยู่ล่างสุดของช่องแล้ว)

### ตำแหน่งในเกม
- `StarterPlayer.StarterPlayerScripts.UI.ExpeditionUI` → TravelStrip.Scene.Airship.{Ship, PigDeck, HullFront}
- Repo: `src/Client/UI/ExpeditionUI.client.lua` (ตรงกับ Studio, hash ตรงกัน)

### asset ID
- ไม่มี asset ใหม่ (HullFront ใช้รูปเรือเดิม airship_owner 88628214842590)

### สิ่งที่สำรองไว้
- `ServerStorage.Backups.ExpeditionsArtDeck_2026-12-18.ExpeditionUI` (สำเนา v801, Disabled)

### สิ่งที่ทดสอบแล้ว
- Desktop + มือถือ 667x375 + 800x360 ด้วยหมู 1, 2, 3, 4 ตัว → หมูยืนบนดาดฟ้า ขาโดนราวบัง, Lua error 0 (Client + Server)
- รูป: `docs/screenshots/expeditions_2026-12-18/pigs_on_deck_*.jpg` (9 รูป)
- หมายเหตุ: ไอคอนหีบท้ายแถบในรูป zoom เป็นไอคอนทดลองที่ยกเลิกแล้ว (ดูด้านล่าง) ในเกมจริงยังเป็นหีบชุดเดิม

### สิ่งที่ยังค้าง
- **หีบตามระดับ (ไม้/ทองแดง/เงิน/ทอง/รุ้ง):** เจ้าของจะส่งรูปหีบของตัวเอง 5 รูปมาให้ แล้วให้ทำโมเดล 3D + ออร่าตามรูปนั้น → งานถัดไป ผมเคยเริ่มเจนไอคอนเองแล้วแต่ **ยกเลิกและคืนค่าทั้งหมดแล้ว** (Studio + repo กลับเป็นแบบเดิม, ไฟล์ทดลองย้ายไปไว้นอก repo ไม่ได้ commit)
- 4 หมูยังตัวค่อนข้างเล็กเพราะดาดฟ้าแคบ (กว้าง ~17% ของรูปเรือ)

### วิธีทำต่อ
- ปรับตำแหน่ง/ขนาดดาดฟ้า: ค่าคงที่ `DECK_X0/X1`, `DECK_TOP/BOTTOM` และ crop `HF_X/Y/W/H` ใน ExpeditionUI (หน่วยเป็นพิกเซลของรูปเรือ 1024x578)
- อย่าใส่ Rotation ให้ Airship หรือ ancestor ของหมู (ViewportFrame จะหาย)
## 2026-12-18 (รอบ 2): แถบเดินทางสำรวจ ใช้รูปของเจ้าของเกม + ฉากเลื่อน (Studio TeamCreate v801 + Repo, ยังไม่ publish)

### สิ่งที่เปลี่ยน
- **ฉากระหว่างเดินทางใช้รูปที่เจ้าของเกมวาดเองทั้ง 10 โซน** (ไม่ได้เจนฉากใหม่) แทนฉากเวกเตอร์เดิมทั้งหมด (ภูเขาเขียว, เห็ด 3 ดอก, เกาะสามเหลี่ยม, ไอคอนบนฉาก ถูกเอาออก)
  - ภาพ 21:9 ใน `ImageLabel` (ScaleType Crop) ข้างในกรอบ `Scene` ที่เปิด `ClipsDescendants`
  - **ฉากเลื่อน:** ภาพกว้างกว่ากรอบ เลื่อนจากซ้ายไปขวาตาม % ความคืบหน้า (แลนด์มาร์กปลายทางทางขวาค่อยๆ เข้ามา) + ลอยไปมาช้าๆ ตลอด + เส้นลมสีขาวบางๆ 6 เส้นลอยผ่าน ฉากจึงไม่นิ่ง
  - อนิเมชันทำทุกเฟรมเฉพาะตอนแถบเปิดอยู่ (เซ็ต property ไม่กี่ตัว) เบาบนมือถือ
- **เรือเหาะ = รูป airship.png ของเจ้าของ** สูง 60% ของฉาก (ไม่ชนขอบบน/ล่าง) โยกขึ้นลงเบาๆ เลื่อนจากซ้าย (ขอบซ้ายเรือ X 0.08) ไปขวา (กลางเรือ X 0.78) ตาม %
- **หมูบนดาดฟ้า:** `Frame` ชื่อ `PigDeck` เป็นลูกของรูปเรือ วางตรงช่องดาดฟ้ากลางลำ หมู 1-4 ตัว (ของเรา + เพื่อนในปาร์ตี้) ยืนเรียงกัน สูงไม่เกินดาดฟ้า ไม่ทับบอลลูน หันหน้าไปทางที่เรือบิน
- **ZIndex:** ฉาก 1, เรือ 2, หมู 3, ปุ่ม/ไอคอนบนฉาก 10
- **ปุ่ม X แดงมุมขวาบนถูกเอาออก** เหลือปุ่มพับ (ไอคอนลูกศรลงสีส้ม เป็นรูป ไม่ใช่ emoji) ห่างขอบ 10 px กดแล้วพับเป็นแคปซูล ระบบไม่มีคำสั่ง "ยกเลิกการสำรวจ" จึงไม่มีปุ่มยกเลิก
- **แถบล่างอ่านง่ายขึ้น:** ชื่อโซนสีทอง #FFD54F 20px, ป้าย "ธีมตรงด่าน +25%" ตัวทองบนพื้นน้ำตาลขอบทอง, ไอคอนสมอสีทอง (เจนใหม่), หลอด progress มีขอบครีม UIStroke + แถบไล่สีทอง→เขียว, ตัวเลข % อยู่กลางหลอด, **ไอคอนหีบตามระดับรางวัลที่คาด (ทองแดง/เงิน/ทอง/รุ้ง)** ที่ปลายขวาของหลอด
- **โซน 7 เปลี่ยนเป็น "ทะเลทรายพีระมิดทอง" (Golden Pyramid Desert)** เพราะเจ้าของส่งรูปทะเลทรายมาแทนเมืองขนม
  - Id ยังเป็น `candy_cloud` (เซฟ/การปลดล็อกเดิมใช้ได้), เวลา/พลัง/พัก/เหรียญเท่าเดิม
  - ธีม: `Desert, Ancient, Adventurer` (เพิ่ม Desert ให้ E007, Ancient ให้ E004)
  - M113 = **ทรายทองคำ** (Golden Sand), M114 = **ด้วงสคารับทอง** (Golden Scarab) ไอคอนเจนใหม่ สูตรคราฟใช้ ID เดิม
  - ชุดโบราณวัตถุโซน 7 = "ชุดฟาโรห์ทองคำ" (Pharaoh Set) ไอคอนใหม่ บัฟเดิม
- **การ์ดเลือกโซนในท่าเรือเหาะ:** รูปย่อ 10 โซนตัดจากรูปของเจ้าของ (ตรงแลนด์มาร์กปลายทาง) แบนเนอร์ใช้รูปฉากใหม่อัตโนมัติ

### ตำแหน่งในเกม
- `StarterPlayer.StarterPlayerScripts.UI.ExpeditionUI` → `PlayerGui.ExpeditionUI.TravelStrip` (`Scene.Pan`, `Scene.Airship.Ship`, `Scene.Airship.PigDeck`, `Scene.Collapse`, `BottomBar.LootChest`)
- `ReplicatedStorage.Shared.Config.ExpeditionConfig` (Scene/Thumb ทุกโซน, โซน 7, `Assets.airship_owner`, `Assets.ui_dock_gold`)
- `ReplicatedStorage.Shared.Config.MaterialRegistry` (M113/M114 ชื่อ+ไอคอน) — ไฟล์นี้ไม่มีใน repo
- Repo: `src/Client/UI/ExpeditionUI.client.lua`, `src/Shared/Config/ExpeditionConfig.lua` (ตรงกับ Studio ทุกตัวอักษร เช็ก hash แล้ว)

### Asset ID (ทั้งหมดอยู่ใน `assets/ui/expeditions_2026-12-17/owner_art/asset_ids.json`)
| อะไร | ID |
|---|---|
| เรือเหาะของเจ้าของ | 88628214842590 |
| ฉาก z01-z10 | 105537234495343, 135779535969079, 135971842926538, 81315310113806, 70878310044529, 77387215460997, 78848911946162, 107889922796114, 105738465276730, 73210011334866 |
| รูปย่อโซน z01-z10 | 138980794476385, 97170916002516, 84694709523779, 133965462722156, 139824305991941, 119835475520301, 73606314603005, 100323901927880, 75168003221039, 116152538603385 |
| M113 ทรายทองคำ | 86311393330907 |
| M114 ด้วงสคารับทอง | 131919509633455 |
| โบราณวัตถุโซน 7 | 139855776886383 |
| สมอสีทอง (แถบล่าง) | 95295717345860 |

รูปต้นฉบับของเจ้าของ: `assets/ui/expeditions_2026-12-17/owner_art/*.jpg|png`, ไฟล์ที่ย่อแล้วอัปโหลด: `owner_art/processed/`, สคริปต์: `tools/gen_expeditions_owner_art.py`

### สิ่งที่สำรองไว้
- `ServerStorage.Backups.ExpeditionsArt_2026-12-18`: `ExpeditionUI` (Disabled), `ExpeditionConfig`, `MaterialRegistry` (ModuleScript บรรทัดแรก `--[[BACKUP ExpeditionsArt 2026-12-18]] do return {} end`)
- ทุกจุดที่แก้มีแท็ก `[ExpeditionsArt 2026-12-18]`

### สิ่งที่ทดสอบแล้ว (Studio Play, 2026-12-18)
- Desktop 1809x653: โซน 1 (0%, ทองแดง), โซน 4 (50%, เงิน, ธีม), โซน 7 (100%, ทอง, ธีม), โซน 10 (0%/50%, ปาร์ตี้ 4 หมู, รุ้ง), แบบพับ (แคปซูล), หน้าต่างท่าเรือ (รูปย่อ+แบนเนอร์ใหม่)
- มือถือ 667x375 และ 800x360 (Device Simulator) แบบเปิดและแบบพับ
- Lua error 0, สคริปต์คอมไพล์ผ่าน, Save TeamCreate v801 (ไม่ publish)
- ภาพหน้าจอ: `docs/screenshots/expeditions_2026-12-18/`

### สิ่งที่ยังค้าง
- บนจอมือถือ 800x360 แถบเดินทางทับปุ่ม HUD ล่างขวา (กระเป๋า/น้องหมู) บางส่วน เหมือนเวอร์ชันก่อน ถ้าต้องการให้ย้ายแถบหรือย่อเพิ่ม บอกได้
- ตอน 100% เรือ (กลาง X 0.78) บังแลนด์มาร์กปลายทางบางส่วน ตามสเปกที่ให้มา ถ้าอยากให้เห็นแลนด์มาร์กชัดขึ้นลดเป็น ~0.65 ได้
- หมูบนดาดฟ้าตัวเล็ก (สูงราว 25% ของเรือ) เพราะต้องไม่ทับบอลลูน
- ยังไม่ publish

### วิธีทำต่อ
- ปรับตำแหน่ง/ขนาด: ค่าคงที่ต้นบล็อก `TRAVEL STRIP` ใน ExpeditionUI (`SW, SCH, BH, PAN_W, SHIP_H`) และ `PigDeck` (Position 0.24/0.47, Size 0.36/0.25)
- ทดสอบ % ใน Studio: ตั้ง workspace attribute `ExpeditionUIProgress` = 0..1 (ทำงานเฉพาะ Studio) + `ExpeditionUITest` = `strip` / `pill`
- ต้องมีรอบที่กำลังบินอยู่: ใช้ temp Script ใน ServerScriptService ใส่ run ปลอมลง `PigDataStore.Expeditions(player)` (ดูหัวข้อ 10 ใน `docs/HANDOFF_EXPEDITIONS_V2_2026-12-17.md`) แล้วลบ Script ก่อน Save
- เปลี่ยนรูปฉาก: วางรูปใหม่ใน `owner_art/` รัน `python tools/gen_expeditions_owner_art.py` อัปโหลด `processed/scene_owner_zNN.png` แล้วแก้ `Scene` ใน ExpeditionConfig

## 2026-12-18: ระบบสำรวจ V2 แบบใหม่ทั้งระบบ (Studio TeamCreate v798 + Repo, ยังไม่ publish)

### สิ่งที่เปลี่ยน

**ระบบสำรวจใหม่ทั้งระบบ (ท่าเรือเหาะสำรวจ)**
- มี 10 โซน ปลดล็อกทีละโซน ต้องเคลียร์โซนก่อนหน้าได้ระดับเงินขึ้นไป
- โหมดสำรวจเดี่ยว ส่งหมูได้ 1-4 ตัว
- โหมดปาร์ตี้ เล่นได้ 2-4 คน มีปุ่มพร้อมและปุ่มออกเดินทาง
  - โบนัส +10% ต่อเพื่อน 1 คน สูงสุด +30%
  - แบ่งรางวัลแบบกันคนเกาะ 70/30
- **ไม่มีสเตตัสถาวร +1..+3 แล้ว**
  - รางวัลเป็นเหรียญ วัตถุดิบโซน และโบราณวัตถุ
  - วัตถุดิบเอาไปคราฟยาที่โต๊ะคราฟ

**UI ระหว่างเดินทาง**
- แสดงฉากวาดตามโซน และเรือเหาะที่มีหมูเราและหมูเพื่อนอยู่บนเรือ
- เรือลอยไปตามความคืบหน้า
- มีแถบ % เวลาที่เหลือ ชื่อโซน และชิป "ธีมตรงด่าน +25%"
- พับเป็นแคปซูลเล็กได้ หรือปิดได้โดยที่เรือยังบินต่อ
- ระหว่างทางมีเหตุการณ์สุ่ม (popup) ถ้าไม่ตอบ ระบบเลือกทางปลอดภัยให้

**หีบรางวัล**
- เมื่อกลับถึงบ้าน หีบจะไปวางหน้าฟาร์มของเรา สีของหีบตามระดับ ทองแดง/เงิน/ทอง/รุ้ง
- กดหรือเดินไปใกล้ ๆ เพื่อเปิด จะมี popup รางวัล แล้วหีบหายไป
- เพื่อนในปาร์ตี้ได้หีบของตัวเองที่ฟาร์มตัวเอง

**สถานะหมู พร้อม → กำลังสำรวจ → พักฟื้น**
- ระหว่างสำรวจ หมูถูกล็อก ห้ามขายและห้ามผสม
- พักฟื้น 10-90 นาทีตามโซน VIT ลดเวลาพักได้สูงสุด 50%
- แสดงบนการ์ดข้อมูลหมูและป้ายเหนือหมู
- ส่งตัวเดิมซ้ำไม่ได้จนกว่าจะพักครบ

**ยาใหม่ (คราฟอย่างเดียว ไม่ขายในร้าน)**
- I033 ยาฟื้นพลังสำรวจ
- I034 น้ำยารีสเตตัสเจาะจง (เลือก 1 ค่า)
- I035 น้ำยารีสเตตัสพรีเมียม
- **I036 น้ำยารีเพดาน: ใช้ได้กับหมู Secret เท่านั้น server ตรวจเอง สูตรยากมาก**
- I037 ตั๋วเร่งเรือเหาะ
- น้ำยารีสเตตัส I013 มีสูตรใหม่จากวัตถุดิบสำรวจ (สูตรเก่ายังอยู่)

**สูตรคราฟ**

| สูตร | ได้ | วัตถุดิบ | เหรียญ |
|---|---|---|---|
| R_REROLL | น้ำยารีสเตตัส | M101×6, M103×4, M105×3, M102×1 | 200 |
| R_VIT_TONIC | ยาฟื้นพลังสำรวจ | M107×4, M105×3, M108×1 | 300 |
| R_SPEED_TICKET | ตั๋วเร่งเรือเหาะ | M103×6, M109×4, M113×4 | 500 |
| R_FOCUS | น้ำยารีสเตตัสเจาะจง | M109×6, M111×5, M110×2, M112×1 | 900 |
| R_PRIME | น้ำยารีสเตตัสพรีเมียม | M113×8, M115×6, M114×2, M116×1 | 2,500 |
| R_CAP | น้ำยารีเพดาน (Secret) | M116×3, M118×3, M120×2, M117×15, M119×10, M110×4 | 25,000 |

**ระบบเก่า**: ห้องสำรวจ Co-op เดิมใน CoopBossService ถูกปิดแล้วพาไปท่าเรือเหาะแทน ส่วนบอสโลกยังอยู่

### ตำแหน่งในเกม (ค้นด้วยแท็ก `[Expeditions 2026-12-17]`)

**ไฟล์ใหม่**
- `ReplicatedStorage.Shared.Config.ExpeditionConfig`
- `ReplicatedStorage.Shared.Modules.ExpeditionCalculator`
- `ReplicatedStorage.Shared.ExpeditionUIOpen`
- `ServerScriptService.Services.ExpeditionService`
- `ServerScriptService.Services.ExpeditionChestService`
- `StarterPlayer.StarterPlayerScripts.UI.ExpeditionUI`

**ไฟล์ที่แก้**
- `PigDataStore` (ExpRestUntil)
- `RewardsAndAdminService` (รีเซ็ตพักฟื้น)
- `CoopBossService`
- `MaterialRegistry` (M101-M120)
- `ItemRegistry` (I033-I037)
- `FactoryRecipeConfig`
- `ItemEffectInfo`
- `PigInformationText`
- `PigInspectController`
- `GameHUD` (ปุ่มสำรวจ/ปาร์ตี้เปิดท่าเรือเหาะ และใช้ยาจากกระเป๋า)
- `HudLayoutGuard`

**หีบ**: วางใน `Workspace.ExpeditionChests`

### asset ID

รูปเจนใหม่ทั้งหมด 86 รูป ไม่ใช้ emoji ดูที่ `assets/ui/expeditions_2026-12-17/asset_ids.json`

- ฉาก z01-z10: 87987044955044, 78012735132494, 134041435241220, 130252169352443, 83557522971070, 131518616795871, 82802217384908, 121390664504785, 123438822814674, 81429169912373
- เรือเหาะ: 115651392561358 (หลัง), 90090176870111 (หน้า)
- หีบรุ้ง: 74826912783987 (ปิด), 105557434991780 (เปิด)
- I033 83551706237368
- I034 91449892328731
- I035 137627860759500
- I036 89672479865110
- I037 129838287847698

### สิ่งที่สำรองไว้

`ServerStorage.Backups.Expeditions_2026-12-17` เก็บสคริปต์ก่อนแก้ 14 ตัว รวม ExpeditionService/Config ตัวเก่า

วิธีคืนค่าอยู่ใน `docs/PATCHES_EXPEDITIONS_V2_2026-12-17.md`

### สิ่งที่ทดสอบแล้ว (Studio Play)

- สำรวจเดี่ยวโซน 1 แล้วหมูถูกล็อก
- แอดมินเร่งเวลา แล้วหีบรุ้งโผล่หน้าฟาร์ม เปิดได้ มี popup รางวัล หีบหายไป
- พักฟื้น: VIT ลดเวลา ส่งซ้ำไม่ได้ และโซน 2 ปลดล็อก
- คราฟยาฟื้นพลังและน้ำยาเจาะจงจากโต๊ะคราฟจริง แล้วใช้ได้ (STR 14 → 34)
- น้ำยารีเพดานกับหมูที่ไม่ใช่ Secret ถูกปฏิเสธ
- เหตุการณ์ระหว่างทาง: popup ขึ้น และตอบซ้ำไม่ได้
- พับแถบเป็นแคปซูลและปิดแถบได้
- มือถือ 667x375 ไม่ทับปุ่ม (800x360 ตรวจจากการคำนวณขนาด)
- Lua error 0 รายการ
- ภาพหน้าจออยู่ที่ `docs/screenshots/expeditions_2026-12-17/`

### สิ่งที่ยังค้าง

- owner ต้องกด Publish เอง
- ต้องใส่ id จริงของ Game Pass ช่องเรือที่ 3 และ dev product "กลับทันที" (ตอนนี้เป็น 0 จึงซ่อนไว้)
- ทดสอบ rejoin ใน Studio ไม่ได้ เพราะ Studio ไม่บันทึกข้อมูลหมูเลย ต้องทดสอบหลัง publish
- ปาร์ตี้หลายคนต้องทดสอบกับผู้เล่นจริง
- ยังไม่ได้ลองน้ำยารีเพดานกับหมู Secret จริง
- ป้ายพักฟื้นเหนือหมูยังไม่มีภาพยืนยัน เพราะเครื่องมือถ่ายภาพของ Studio ไม่แสดง BillboardGui
- GameHUD และ PigInspectController ใน repo ยังเก่ากว่า Studio (จุดที่แก้อยู่ในไฟล์ PATCHES)

### วิธีทำต่อ

อ่าน `docs/HANDOFF_EXPEDITIONS_V2_2026-12-17.md` ซึ่งมีตาราง 10 โซน สูตร และ hook ทดสอบ `ExpeditionUITest` / `StudioRush` และอ่าน `docs/PATCHES_EXPEDITIONS_V2_2026-12-17.md`

## 2026-12-17: กระเป๋าแสดงรายละเอียดไอเทม เช่น เพิ่มน้ำหนัก ความสุข เร่งโตกี่นาที (Studio TeamCreate v782 + Repo, ยังไม่ publish)
- **สิ่งที่เปลี่ยน**
  - ในหน้ากระเป๋า เมื่อแตะไอเทม จะมีแถบรายละเอียดขึ้นเหนือตาราง แสดงรูปไอเทม ชื่อ ×จำนวน และชิปผล 1-3 อัน ทุกอันมีไอคอนรูปภาพ เช่น "น้ำหนัก +13 กก./ตัว", "ความสุข +18", "EXP ฟาร์ม +15", "เร่งโต 5 นาที", "คะแนนยีน +70"
  - ถ้ายังไม่ได้แตะไอเทม แถบจะแสดง "แตะไอเทมเพื่อดูรายละเอียด"
  - แท็บวัตถุดิบมีบรรทัด "ใช้ทำ: ..." เพิ่ม
  - ตัวเลขทุกตัวอ่านจาก config ตอนรัน ผ่านโมดูลใหม่ `ItemEffectInfo`
  - แก้ปัญหาตารางเด้งกลับขึ้นบนหลังแตะไอเทม
  - I002 เพิ่ม `CureHealth=100` และ Server อ่านค่านี้แทนเลขที่เขียนตายตัว
- **ตำแหน่งในเกม**
  - `ReplicatedStorage.Shared.Modules.ItemEffectInfo` (ใหม่)
  - `StarterPlayer.StarterPlayerScripts.UI.GameHUD` ฟังก์ชัน `openInventory()`
  - `ReplicatedStorage.Shared.Config.ItemRegistry` (I002)
  - `ServerScriptService.Services.FarmUpgradeAndFactoryService` (Cure)
  - tag สำหรับค้นหา: `[BagItemDetails 2026-12-17]`
- **asset ID**: ไอคอนเจนใหม่ 19 ไอคอน ดูที่ `assets/ui/bag_item_details/asset_ids.json` (เช่น WeightUp 100985471217488, Happy 74441903130436, GrowTime 71513702339622, Info 81009580463585) ไม่ใช้ emoji
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.BagItemDetails_2026-12-17` เก็บ GameHUD (Disabled), ItemRegistry และ FarmUpgradeAndFactoryService
- **สิ่งที่ทดสอบแล้ว**
  - ตัวเลขตรงกับ config ครบทุกไอเทม ทั้งภาษาไทยและอังกฤษ
  - ทดสอบใน Play ด้วย hook TAP แล้ว ตารางไม่เด้ง
  - มือถือขนาด 800x360 และ 667x375 อ่านได้ปกติ
  - Lua error 0 รายการ
  - ภาพหน้าจออยู่ที่ `docs/screenshots/bag_item_details_2026-12-17/`
- **สิ่งที่ยังค้าง**
  - owner ต้องกด Publish เอง
  - ยาพิษ I003 ยังใช้จริงไม่ได้ เพราะ Server ตอบกลับ "PeacefulDisabled"
  - `src/Client/UI/GameHUD.client.lua` ใน repo ยังเก่ากว่าใน Studio
- **วิธีทำต่อ**: อ่าน `docs/HANDOFF_BAG_ITEM_DETAILS_2026-12-17.md` และ `docs/PATCHES_BAG_ITEM_DETAILS_2026-12-17.md`

## 2026-12-15 (ต่อ 3) — ระบบล็อกหมู (Pig Lock): หมูที่ล็อกขาย/แปรรูป/ส่งออเดอร์ไม่ได้ (Studio TeamCreate + Repo, ยังไม่ publish)
- **สิ่งที่เปลี่ยน**
  - ผู้เล่นกดล็อก/ปลดล็อกหมูของตัวเองได้ทุกตัว ที่ปุ่มกุญแจข้างปุ่ม "ขายหมู" ในหน้าต่างข้อมูลหมู (ปุ่มชมพู = ล็อกอยู่, ปุ่มเขียว = ปลดล็อก) — หมูที่ล็อก **ขายไม่ได้ แปรรูปในโรงงานไม่ได้ ส่งออเดอร์ NPC ไม่ได้ และถูกลบไม่ได้ทุกทาง** จนกว่าจะปลดล็อก; ผสมพันธุ์/ให้อาหาร/โกดัง/ออกสำรวจ ยังทำได้ปกติ
  - **เซฟถาวร**: ฟิลด์ `Locked=true` ในเรคคอร์ดหมู (PigDataStore migrate/save) อยู่หลังออก-เข้าเกมใหม่
  - ตรวจที่ server เท่านั้นถึงจะนับ: `PigDataStore.Remove` ปฏิเสธหมูที่ล็อก (กันทุกเส้นทางที่ลบหมู) + เหตุผล `"PigLocked"` ใน PigService (Quote/Sell), FarmUpgradeAndFactoryService (Process — ถ้าส่งหลายตัวแล้วมีตัวที่ล็อก ทั้งชุดถูกปฏิเสธ ไม่มีหมูหาย), NPCOrderService (Deliver)
  - Remote ใหม่ `ReplicatedStorage.Remotes.PigLockAction` (RemoteFunction: `pigId, locked:boolean` → `ok, locked|reason`) ตรวจเจ้าของ (ค้นในข้อมูลของผู้เรียกเท่านั้น คนอื่นล็อกหมูเราไม่ได้) + rate limit 0.3 วิ
  - Client: attribute `Locked` บนโมเดลหมู + `Locked` ใน Inspect / ListStorage / Factory List / NPC Orders; ปุ่มขายเป็นสีเทา + ป้ายกุญแจ กดแล้วขึ้น "หมูตัวนี้ถูกล็อก ปลดล็อกก่อนขาย/แปรรูป"; การ์ด My Pigs/โกดังมีป้ายกุญแจมุมล่างซ้ายรูปหมู; โรงงาน: แถวหมูที่ล็อกเป็นสีเทา ช่องติ๊กเป็นกุญแจ ปุ่ม "ล็อกอยู่" และ "เลือก N ตัว"/แปรรูปหลายตัวข้ามตัวที่ล็อก; หน้าออเดอร์ NPC แสดงเหตุผล "หมูถูกล็อก (ปลดล็อกก่อน)"; ข้อความ TH/EN ผ่าน Localization + PigInformationText
- **ตำแหน่งในเกม** (ค้นแท็ก `[PigLock 2026-12-15]`): `ServerScriptService.Data.PigDataStore` (SetLocked/IsLocked), `Services.PigService` (SetLocked + PigLockAction), `Services.FarmUpgradeAndFactoryService`, `Services.NPCOrderService`, `ReplicatedStorage.Shared.Config.GameIcons/Localization/PigInformationText`, `StarterPlayerScripts.Controllers.PigInspectController` (ปุ่ม `Actions.PigLockToggle`), `StarterPlayerScripts.UI.GameHUD` (My Pigs + โรงงาน), `StarterPlayerScripts.UI.NewSystemsUI` (ออเดอร์ NPC)
- **Asset ID** (`assets/ui/pig_lock/asset_ids.json`, เจนด้วย `tools/gen_pig_lock_icons.py` สไตล์เดียวกับชุดซุ้ม Co-op, ไม่มี emoji): กุญแจล็อก (ตัวกุญแจชมพูรูปจมูกหมู) `rbxassetid://139868448221014`, กุญแจปลดล็อก (เขียว) `rbxassetid://113807046852294`, ป้ายกุญแจกลมแดง `rbxassetid://128286212687522` — ใช้ผ่าน `GameIcons.PigLocked/PigUnlocked/PigLockBadge` เป็น ImageLabel เท่านั้น
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.PigLock_2026-12-15` — PigDataStore, PigService, FarmUpgradeAndFactoryService, NPCOrderService, Localization, GameIcons, PigInformationText, GameHUD (Disabled), PigInspectController, NewSystemsUI (Disabled)
- **สิ่งที่ทดสอบแล้ว (Studio Play, ข้อมูลในหน่วยความจำ ไม่แตะ DataStore จริง, ไม่มี Lua error)**: ล็อก → Quote/Sell ได้ `PigLocked`; ล็อก → แปรรูปรายตัวได้ `PigLocked`; แปรรูปหลายตัว {หมูปกติ, หมูล็อก} → ทั้งชุดถูกปฏิเสธ หมูปกติไม่หาย; ส่งออเดอร์ NPC → `PigLocked`; `Store.Remove` หมูล็อก → false หมูยังอยู่; ล็อก id ที่ไม่ใช่หมูของเรา → `Denied`; ส่งค่า locked ผิดชนิด → `Invalid`; ปลดล็อก → Quote+Sell ขายได้จริง (+360 เหรียญ); ล็อกแล้วจำลองออก-เข้าเกม (Close→Open→LoadOwnedPigs) → `Locked` ยังเป็น true ทั้งข้อมูลและ attribute; กดปุ่มกุญแจใน UI สลับล็อก/ปลดล็อกได้ ข้อความถูกต้อง; โรงงานแสดงแถวเทา + toast; มือถือ 667x375 (iPhone 7) หน้าต่างข้อมูลหมู + โรงงานพอดีจอ — รูป `docs/screenshots/pig_lock_2026-12-15/` (8 รูป)
- **สิ่งที่ยังค้าง**: ยังไม่ได้ถ่ายบนจอ 800x360; หน้าต่างข้อมูลหมูบนมือถือถูกย่อทั้งหน้าต่าง (ของเดิม) ปุ่มกุญแจจึงเล็กประมาณ 20x20 px เท่าปุ่มอื่นในแถว; บนการ์ด My Pigs ยังไม่มีปุ่มล็อกตรง (ต้องกด "ข้อมูล" ก่อน) ถ้า owner อยากได้ปุ่มบนการ์ดเลยค่อยเพิ่ม; เจอ bug เดิมที่ไม่ใช่งานนี้: ข้อความ `GoldenStruckBadge` ขึ้นเป็นชื่อคีย์ดิบบนจอมือถือ (ไม่มีคำแปลใน PigInformationText); `src/Client/UI/GameHUD.client.lua` ใน repo ยังเก่ากว่า Studio (บล็อก GameHUD ดูใน patches doc); owner Publish เอง
- **วิธีทำต่อ**: แพตช์ทุกบล็อก (เดิม → ใหม่): `docs/PATCHES_PIG_LOCK_2026-12-15.md`; ถ้าจะเพิ่มเส้นทางลบหมูใหม่ ให้ผ่าน `PigDataStore.Remove` (กันหมูล็อกให้อัตโนมัติ) และคืนเหตุผล `"PigLocked"` ถ้าเช็ก `data.Locked`; เจนไอคอนใหม่: `python tools/gen_pig_lock_icons.py`

## 2026-12-15 (ต่อ 2) — ป้าย "ระหว่างที่คุณไม่อยู่" เลิกใช้ emoji หมู + สแกน emoji ทั้งเกม (Studio TeamCreate + Repo, ยังไม่ publish)
- **สิ่งที่เปลี่ยน**: `OfflineProgressToast` ลบ emoji หมูออกจากหัวข้อ (TH/EN) ใส่ ImageLabel `PigIcon` 54x54 ทางซ้ายของป้าย ข้อความเลื่อนไปทางขวา 62 px; ไฟล์ repo ตรงกับ Studio ทุกไบต์
- **ตำแหน่งในเกม**: `StarterPlayer.StarterPlayerScripts.UI.OfflineProgressToast` (แท็ก `[BagBreedUI 2026-12-15]`), `src/Client/UI/OfflineProgressToast.client.lua`
- **Asset ID**: ใช้ไอคอนหมูที่เจนไว้แล้วชุด Co-op Booth `rbxassetid://124662608575886` (`assets/ui/coop_booth/`) ไม่ได้เจนใหม่ เพราะเข้ากับสไตล์ป้าย
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.BagBreedUI_2026-12-15.OfflineProgressToast` (Disabled)
- **สิ่งที่ทดสอบแล้ว (Studio Play)**: desktop + 800x360 (Galaxy A06) ป้ายขึ้นพร้อมรูปหมู ไม่มี emoji ไม่มี Lua error — `17_offline_toast_pig_icon_desktop.jpg`, `18_offline_toast_pig_icon_phone_800x360.jpg`
- **สิ่งที่ยังค้าง — emoji อื่นที่ยังเหลือในข้อความที่ผู้เล่นเห็น (สแกน Studio 161 สคริปต์, ยังไม่ได้แก้)**: ChristmasEventClient (3: +N ลูกอม, ระฆังรถซานต้า, ซานต้ามาแล้ว), EventBoardDisplay (1: ซานต้ามาแล้ว), TutorialController (1), RewardsAndAdminUI (7), NewSystemsUI (4: กุญแจ "ยังไม่ถึง", ไฟ streak), CandyCaneShopUI (6: ต้นคริสต์มาสในหัวข้อ, ลูกอมหน้าราคา), AdminAnnouncementUI (1: โทรโข่ง "ประกาศจากแอดมิน"), GiftShopUI (6: กล่องของขวัญในแจ้งเตือน), NPCConfig (2), ItemRegistry (2), Localization (2), MailService (4: กล่องของขวัญในหัวข้อจดหมาย) — นับเฉพาะ emoji ช่วง U+1F300+; ต้องเจนไอคอนรูปแทนทีละระบบ
- **วิธีทำต่อ**: เปิดสคริปต์ตามรายการ ค้นตัวอักษร emoji แล้วแทนด้วย ImageLabel ไอคอนที่เจน (ข้อความจดหมาย/แจ้งเตือนให้ตัด emoji ออก แล้วใส่ไอคอนในตัว UI ที่แสดงแทน)

## 2026-12-15 (ต่อ) — ปุ่ม "ใช้" ในกระเป๋าขึ้นหลังกดไอเทม 1 ครั้ง (Studio TeamCreate + Repo, ยังไม่ publish)
- **สิ่งที่เปลี่ยน**: owner สั่ง "กดที่ Items ก่อน 1 ที คำว่าใช้ค่อยขึ้น ไม่ใช่ขึ้นค้างไว้" → ปุ่ม `UseTile` ซ่อนไว้ทุกช่อง แตะไอเทม 1 ครั้ง ปุ่ม "ใช้" จึงขึ้นเฉพาะช่องนั้น (แตะช่องอื่นปุ่มย้ายไป), เปิดกระเป๋าใหม่ = ซ่อนทั้งหมด, กดย้อนกลับจากหน้าเลือกหมูปุ่มยังอยู่ที่ช่องเดิม
- **ตำแหน่งในเกม**: `StarterPlayerScripts.UI.GameHUD` ตัวแปร `bagTapId` (แท็ก `[BagBreedUI 2026-12-15]`) + test hook รับ `"TAP:<ItemId>"`
- **Asset ID**: ไม่มีรูปใหม่
- **สิ่งที่สำรองไว้**: ใช้สำรองเดิม `ServerStorage.Backups.BagBreedUI_2026-12-15`
- **สิ่งที่ทดสอบแล้ว (Studio Play)**: เปิดกระเป๋า ปุ่มใช้ขึ้น 0 ช่อง → แตะ I002 ขึ้นเฉพาะ Slot_I002, ไม่มี Lua error; รูป `15_bag_grid_no_use_before_tap.jpg`, `16_bag_use_after_tap.jpg`
- **สิ่งที่ยังค้าง**: ยังไม่ได้ทดสอบบนจอมือถือรอบนี้; owner Publish เอง
- **วิธีทำต่อ**: `docs/PATCHES_BAG_BREED_UI_2026-12-15.md` ข้อ 0

## 2026-12-15 — กระเป๋ามือถือใช้ง่ายขึ้น + สถานะหลังผสม + รูปหมูในหน้าผสมพันธุ์ + Popup ผสมพันธุ์แบบใหม่ (Studio TeamCreate + Repo, ยังไม่ publish)
- **สิ่งที่เปลี่ยน**
  - **กระเป๋า**: ทุกช่องไอเทมมีปุ่ม **"ใช้"** ใหญ่กลางรูป → ไอเทมที่ต้องเลือกหมู (ยารักษา I002, เร่งโต I004/I007/I008/I009, รีสเตตัส I013, เร่งคลอด I026-I028, บำรุง I029-I032) เปิด **หน้าเลือกหมูแยก** (ปุ่มย้อนกลับ, รูปไอเทม, "ใช้: ชื่อ • เหลือ ×N") แต่ละแถวมีรูปหมู 3D, ไอคอนเพศ, **สถานะหลังผสม** (ตั้งท้อง/พักฟื้น นับถอยหลังสด, พร้อมผสม, กำลังโต), ค่า อิ่ม/น้ำ/สะอาด/โต
  - ใช้ไอเทมแล้ว **อยู่หน้าเดิม** (ไม่เด้งกลับ/ไม่เลื่อนขึ้นบน) จำนวนอัปเดตทันที; ของหมดค่อยกลับหน้ากระเป๋า; เปิดกระเป๋าใหม่ไม่กระพริบหน้าว่างแล้ว (ดึงข้อมูลก่อนสร้างหน้า + จำตำแหน่งเลื่อน)
  - ลบรายการเลือกหมูแบบพับในกระเป๋าเดิม (255 บรรทัด) ปุ่มในการ์ดรายละเอียดเปลี่ยนเป็น "ใช้ - เลือกหมู"
  - **เอาค่าเลือด (Health) ออก** จากบรรทัดสถานะการ์ดหมู (My Pigs + โกดัง) และหน้าเลือกหมู; การ์ดหมูโตเต็มวัยแสดงสถานะหลังผสมต่อท้าย
  - **หน้าผสมพันธุ์ (เลือกคู่)**: แต่ละแถวมีรูปหมู 3D 52x52 + สติกเกอร์เพศที่มุมรูป (ไม่ได้ลบชิป Health ในหน้านี้ เพราะเป็นเงื่อนไขผสม และอีก session เป็นคนเพิ่ม)
  - **Popup ผสมพันธุ์สำเร็จ** ทำใหม่ตามรูปที่ 4: แผงภาพวาด (ริบบิ้นชมพู, เวทีหญ้า, ป้ายเพศเมีย/ผู้, หัวใจกลาง, ปุ่มชมพู) + หมู 3D ตัวจริงกระโดดมาจุ๊บกัน, หัวใจใหญ่เต้น, ประกาย/หัวใจลอย, ตัวเมียอยู่ซ้าย ตัวผู้อยู่ขวา, คู่ระดับ Epic ขึ้นไปมีป้ายดาว + หัวใจมีปีก, ปุ่ม "น่ารักมาก!" + แถบเวลาปิดเอง, ปรับขนาดพอดีจอมือถือ
- **ตำแหน่งในเกม**: `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (แท็ก `[BagBreedUI 2026-12-15]`: helper `pigBreedStatus` ~บรรทัด 347, `renderPickPage` ~6992, ปุ่ม `UseTile` ~7531, test hook ~8975), `StarterPlayerScripts.Controllers.PigInspectController` (Portrait ~2326), `ReplicatedStorage.Shared.Modules.PigBreedingAnimationUI` (ทั้งไฟล์)
- **Asset ID** (`assets/ui/breed_popup/asset_ids.json`): Panel 72467141871832, Heart 101227641579970, Female 139966747322153, Male 96810055684399, Sparkle 107963303382546, HeartCluster 130298962248416, StarBadge 109818106248579, WingedHeart 104024230095138; ไอคอนสถานะหมูใช้รูปเจนชุดซุ้ม Co-op (ไม่ใช่ emoji): Pregnant/Heart 129021255261524, Cooldown/Stamina 78045363149522, Ready/Check 110172871396999, Growing/Pig 124662608575886, Female 113061172488352, Male 131338234563371
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.BagBreedUI_2026-12-15` — GameHUD (Disabled, สำเนาล่าสุดก่อนผมแก้), PigBreedingAnimationUI, PigInspectController (สำเนาก่อน session อื่นเพิ่มชิป care/Health 22 บรรทัด → ถ้าจะย้อน ให้ย้อนเฉพาะบล็อก Portrait)
- **สิ่งที่ทดสอบแล้ว (Studio Play, ไม่มี Lua error)**: desktop — ปุ่มใช้, หน้าเลือกหมู, รักษาหมู (×4→×3 อยู่หน้าเดิม), ยาบำรุง I032 (19→18), ยาเร่งคลอด I028 (29:32→14:23), ย้อนกลับ; การ์ด My Pigs แสดงสถานะหลังผสม; หน้าผสมพันธุ์มีรูปหมูทุกแถว; ผสมจริง (Mint Choco Chip ♀ × Royal Crown ♂) → Popup ใหม่ ตัวเมียซ้าย + ป้าย Epic แล้วปิดเอง; มือถือ 800x360 (Galaxy A06) หน้าเลือกหมู/กระเป๋า/Popup พอดีจอ, 667x375 (iPhone 7) Popup + นับถอยหลังสด — รูปทั้งหมด `docs/screenshots/bag_breed_ui_2026-12-15/` (14 รูป)
- **สิ่งที่ยังค้าง**: ยังไม่ได้ทดสอบ 844x390 (iPhone 14); ปุ่ม "ใช้" บนช่องไอเทมขยายใหญ่ขึ้นหลังทดสอบมือถือ ยังไม่ได้ถ่ายซ้ำบนมือถือ; owner Publish เอง; มี test hook เฉพาะ Studio (`StudioBagPickTest`, ไม่ทำงานในเซิร์ฟจริง) ลบได้ถ้าไม่ใช้; มีอีก session แก้ GameHUD/PigInspectController พร้อมกันใน TeamCreate; `src/Client/UI/GameHUD.client.lua` ใน repo ยังเก่ากว่า Studio มาก
- **วิธีทำต่อ / รายละเอียด**: `docs/HANDOFF_BAG_BREED_UI_2026-12-15.md`; โค้ดทุกบล็อกที่แก้ใน GameHUD/PigInspectController: `docs/PATCHES_BAG_BREED_UI_2026-12-15.md`; Popup เต็มไฟล์: `src/Shared/Modules/PigBreedingAnimationUI.lua` (ตรงกับ Studio ทุกไบต์); ทดสอบในจำลองมือถือ: `LocalPlayer:SetAttribute("StudioBagPickTest", "I002")` (เปิดกระเป๋าก่อน) / `"GRID"`

## 2026-12-15 — Co-op Breeding Booth (ซุ้มยืมพ่อแม่พันธุ์) + ไอคอนเจนใหม่ 20 ชิ้น (Studio TeamCreate + Repo, ยังไม่ publish)
- **สิ่งที่เปลี่ยน**
  - ซุ้มหน้าฟาร์มทั้ง 6 ฟาร์ม: เจ้าของตั้งหมูโตเต็มวัย 1 ตัว + ตั้งค่าบริการ → ผู้เล่นอื่นกด E เลือกหมูตัวเอง (ต่างเพศ) จ่ายเหรียญ ได้ลูก 1 ตัวเกิดในฟาร์มตัวเองทันที; Host ได้ค่าบริการหักภาษี 10%; หมู Host ไม่โดนคูลดาวน์/ไม่หาย แค่ถูกล็อกระหว่างตั้งซุ้ม
  - ยีน: `avg = (Guest + Host×0.8)/2` แล้วใช้สูตร Gene Score เดิม (`BreedingLogic`); ยืมสูงกว่าตัวเองได้ไม่เกิน +2 ขั้น; Limited ตั้งโชว์ได้อย่างเดียว
  - ปลดล็อก: ผสมในฟาร์มสำเร็จ 5 ครั้ง หรืออัปเกรดฟาร์ม Lv.3; Stamina ซุ้ม 5 (ฟื้น 1/10 นาที); Guest ใช้ซุ้มเดิมซ้ำทุก 15 นาที; ชื่อเสียง 10/50/200 ครั้ง (ป้ายเงิน/น้ำยายีน/ป้ายทอง+ฉายา); ประกาศทั้งเซิร์ฟเมื่อได้ Special/Secret
  - กันโกง: server คำนวณทุกอย่าง, mutex ต่อซุ้ม, RequestId กันกดซ้ำ, Revision กันราคาเปลี่ยนกลางทาง, ระยะ 20 studs, ทุกอย่างใน Transaction เดียว
  - owner สั่ง **"เอาป้ายออก"** → ซุ้มปิดไม่มีป้ายลอยแล้ว (ปุ่ม E ยังอยู่) ป้ายข้อมูลขึ้นเฉพาะตอนเปิดซุ้ม
  - owner ตั้งกฎ **ห้ามใช้ Emoji** → ลบ emoji ทั้งหมดจาก UI/ป้าย/แจ้งเตือน/ประกาศของซุ้ม ใช้ไอคอนรูปที่เจนใหม่ (ImageLabel) แทน + เพิ่มกฎลง `GEMINI.md` ข้อ 3.3
- **ตำแหน่งในเกม**: ซุ้ม `Workspace.World.FarmPlots["Farm 1..6"].CoopBooth` (ขวาป้ายชื่อฟาร์ม นอกรั้ว); `ReplicatedStorage.Shared.Config.CoopBoothConfig`, `ServerScriptService.Services.CoopBoothService` (Start ใน `Main`), `ServerScriptService.Pigs.PigLocks`, `ServerScriptService.World.BuildCoopBooth`, `StarterPlayerScripts.UI.CoopBoothUI`, `Remotes.CoopBooth.*`; แพตช์แท็ก `[CoopBooth 2026-12-15]` ใน BreedingLogic, PigBreedingService, PigDataStore, PigService, ExpeditionService, FarmUpgradeAndFactoryService, Localization, PigInformationText, HudLayoutGuard
- **Asset ID ไอคอน** (`assets/ui/coop_booth/`, สคริปต์เจน `tools/gen_coop_booth_icons.py`, `asset_ids.json`): Booth 101951707267351, Pig 124662608575886, Gene 86972135127130, Coin 108138813772708, Stamina 78045363149522, Rest 87125682611510, Bell 80301301267571, Celebrate 112240773822689, Heart 129021255261524, Star 84596049031322, Lock 119133557142258, Warning 77007050449198, PotionLv1 110178762026011, PotionLv2 115040052080401, PotionLv3 90876849785476, Male 131338234563371, Female 113061172488352, Check 110172871396999, Refresh 118733866088317, Stop 80202837262390
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.CoopBooth_2026-12-15` (Disabled) — ต้นฉบับ 10 สคริปต์ก่อนแก้ + `CoopBoothService_v1`
- **สิ่งที่ทดสอบแล้ว (Studio Play, ข้อมูลในหน่วยความจำ ไม่แตะ DataStore จริง)**: ล็อกปลดล็อก, เพดานค่าบริการ, ล็อกหมู (ขาย/โกดัง/ผสม), โอกาสตรงสูตร + สุ่ม 20,000 ครั้ง, RarityGap/เพศ/Limited, StaleRevision, ผสมจริง (จ่าย 15,000 Host ได้ 4,500, ลูก Epic, คูลดาวน์ Guest ×1.25, Host ไม่มีคูลดาวน์), RequestId ซ้ำไม่หักเงิน, GuestCooldown, Busy, Stamina หมด/ฟื้น, เงินไม่พอ, ไม่มีน้ำยา, Showcase — ผ่านทั้งหมด, ไม่มี Lua error (ตารางเต็มใน doc); รอบไอคอน: ไอคอนขึ้นครบ, Emoji ในสคริปต์ซุ้ม = 0, ภาพหน้าจอ 914x572 / 800x360 / 667x375 ที่ `docs/screenshots/coop_booth/`
- **สิ่งที่ยังค้าง**: owner Publish เอง; ทดสอบ 2 ผู้เล่นจริง; โมเดลป้ายเงิน/ทองแบบพิเศษ (ตอนนี้เปลี่ยนสีป้าย)
- **วิธีทำต่อ / รายละเอียด**: `docs/HANDOFF_COOP_BREEDING_BOOTH_2026-12-15.md`, แพตช์สคริปต์ที่ไม่มีใน repo: `docs/PATCHES_COOP_BREEDING_BOOTH_2026-12-15.md`; ปรับตัวเลขที่ `CoopBoothConfig`, สร้างซุ้มใหม่ `require(ServerScriptService.World.BuildCoopBooth).All()`

## 2026-12-15 — ระบบเลเวลฟาร์ม (Farm Level / EXP) + ไอคอนเจนใหม่ 14 ชิ้น (Studio TeamCreate + Repo, ยังไม่ publish)
- **สิ่งที่เปลี่ยน**
  - ระบบใหม่ `FarmLevelConfig` + `FarmLevelService` + `FarmLevelUI` — เลเวล 1–50, สูตร EXP `max(100, ปัดสิบ(60×L^1.4+40))`, รางวัลทุกเลเวล `100+20×เลเวล` เหรียญ, ทุก 5 เลเวลได้ไอเทม, ฉายา 7 ขั้น
  - EXP จาก: ให้อาหาร 4–28 (ตามระดับอาหาร), ดื่มน้ำ 2, อาบน้ำ 6, ลูบ 3, หมูโต 25/50, ผสม 20, คลอด 40, ผจญภัยชนะ 20/35/55/80 แพ้ 5, สำรวจ 30, สำรวจทีม 40, ตีบอส 3, ล้มบอส 60, ออเดอร์ NPC 40, โรงงาน 15, คราฟต์ 10, ขายหมู 10, ล็อกอิน 50
  - กันฟาร์ม: คูลดาวน์ต่อหมูตัวเดิม (อาหาร 60 วิ, น้ำ 120, อาบ 180, ลูบ 90), ตีบอส 8 วิ, EXP ดูแลหมูรวมไม่เกิน 2,500/วัน
  - UI: การ์ดเลเวลใต้แถบเหรียญ, ป๊อปอัป +EXP, ป๊อปอัป Level Up พร้อมรางวัล, หน้าต่างข้อมูล (รางวัลถัดไป/วิธีได้ EXP), TH/EN, มือถือ — ไม่มี emoji
  - ไม่ชนระบบเดิม: `FarmLevel` (อัปเกรดฟาร์ม 1–5) ไม่ได้แตะ ระบบใหม่ใช้ `Economy.FarmExpLevel/FarmExp/FarmExpTotal` + attributes `FarmExp*`
- **ตำแหน่งในเกม**: `ReplicatedStorage.Shared.Config.FarmLevelConfig`, `ServerScriptService.Services.FarmLevelService` (Start ใน `Main`), `StarterPlayerScripts.UI.FarmLevelUI`, `Remotes.FarmLevelEvent`; hooks แท็ก `[FarmLevel 2026-12-15]` ใน FeedingManager, PigCareService, PigService, AdventureService, ExpeditionService, NPCOrderService, DailyLoginService, CoopBossService, FarmUpgradeAndFactoryService, HudLayoutGuard (อาบน้ำต่อ `PigShower.OnPigCleaned`)
- **Asset ID ไอคอน**: Badge 131048406695813, ExpOrb 127278994658917, LevelUpBurst 94200146154351, RewardChest 83855101816678, Feed 73966094749926, Water 102001872009172, Bath 124406687653562, Pet 133375462175490, Adventure 111050854025411, Growth 97690394352745, Breed 118090180643445, Order 128481044038967, Factory 110549046880078, Login 79493411832673 (ไฟล์ใน `assets/ui/farm_level/`, สคริปต์เจน `tools/generate_farm_level_icons.py`)
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.FarmLevel_2026-12-15` (11 สคริปต์ต้นฉบับ, Disabled)
- **สิ่งที่ทดสอบแล้ว (Studio Play)**: ลูบหมูจริง +3 / ลูบซ้ำคูลดาวน์, ให้อาหารรางจริง 4 ตัว +112, ผจญภัย/ตีบอส/คูลดาวน์/source ผิด, เลเวลอัปหลายขั้น + รางวัล Lv5, เซฟ Close→Open ค่าคงเดิม, มือถือ iPhone 14 (HUD ไม่ทับ), ไม่มี error
- **สิ่งที่ยังค้าง**: owner Publish เอง; ปุ่ม Admin Set Level / Leaderboard เลเวลฟาร์มยังไม่ทำ; ป้าย "Lv.N" ใน GameHUD (เลเวลอัปเกรดฟาร์ม) อาจสับสน; ยังไม่มีเสียงเลเวลอัป (`SoundService.LevelUp`)
- **วิธีทำต่อ / รายละเอียด**: `docs/HANDOFF_FARM_LEVEL_2026-12-15.md`, hooks สคริปต์ที่ไม่มีใน repo: `docs/PATCHES_FARM_LEVEL_2026-12-15.md`

## 2026-12-15 — ปรับโฉมร้านค้าฟาร์ม 2 แท็บ (`PigMarketUI`) & แก้ UI ทุกส่วนใน Studio/Repo (Studio TeamCreate + Repo, ยังไม่ publish)
- **สิ่งที่เปลี่ยน**
  - **`PigMarketUI` (`StarterPlayer.StarterPlayerScripts.UI.PigMarketUI` ↔ `src/Client/UI/PigMarketUI.client.lua`)**:
    - ปรับโฉมใหม่หมดเป็น **Cozy Valley Warm Wood & Cream + Responsive Mobile** และนำแท็บล็อกข้ามร้านออกแล้ว
    - **ร้านขายหมู (`PigShop`):** ไม่แสดงแท็บด้านบน (เต็มกรอบ) แสดงหมู 3D (`PigPortrait3D`, `C001`), ป้ายความจุคอก, ตัวเลือกเพศ `♂/♀`, ปุ่มซื้อ 3D + การ์ด `ผสมพันธุ์เพื่อปลดล็อก!` (6 ระดับ)
    - **ร้านอาหารและยา (`Lily`):** มี 2 แท็บชัดเจนคือ **`🍎 อาหารหมู`** และ **`🧪 ยา & ยีน`** กริดเลื่อนได้ 3 คอลัมน์ (2 คอลัมน์บนจอแคบ) พร้อมปุ่มซื้อ `×1` / `×5` และใช้ `Sequence + 1` ตรงกับ `PigService`
    - แก้ `CoinPill` ให้กว้าง `174px` ไม่ตัดเลข `1,923,952+` ทั้ง Desktop และมือถือ (`800x360`)
  - **แก้จุดบกพร่อง UI อื่นๆ (Studio + Repo):**
    - `GameHUD`: แก้ปุ่ม `ขยายฟาร์ม` ไม่ให้โดนตัดเหลือ `ขยายฟา` บน `800x360`, เปลี่ยน `VisitBar` & `Toast` จากสีกรมท่าเป็นธีมครีม-ขอบไม้ Cozy Valley
    - `HudLayoutGuard`: กัน `TutorialBanner` ซ้อน `WarningBanner` และ clamp ขอบซ้าย/ขวา
    - `CandyCaneShopUI` (export ไปที่ `src/Client/UI/CandyCaneShopUI.client.lua`): เพิ่ม `FitScale` `UIScale` (`860x728` logical) + `TextTruncate`
    - `OfflineProgressToast`: กว้าง `0.92` (`MaxSize 420x76`) + `FitScale` `UIScale`
    - `AdminConsoleUI` & `AdminAnnouncementUI`: เพิ่ม `PaddingTop/Left=6` ใน `ScrollingFrame` 3 จุด, อัปเดต `holdingScale` ตามขนาดจอ
- **สำรองใน Studio**: `ServerStorage.Backups.UIFixes_2026-12-15` (Disabled)
- **ทดสอบแล้ว (`screen_capture` + Play Mode)**: Desktop (`914x572`) & Galaxy A06 (`800x360`) — `PigMarketUI` ทั้ง 2 แท็บ, `ขยายฟาร์ม` เต็มคำ, `VisitBar` ธีมครีม-ไม้ ทำงานปกติ และ **0 Lua errors**; Studio reset to default viewport
- **รายละเอียดเต็ม**: `docs/HANDOFF_UI_REDESIGN_AND_FIXES_2026-12-15.md`

## 2026-12-15 — ปรับโฉม UI ล็อกอิน 7 วัน (Cozy Valley + Responsive Mobile) & ตรวจ UI ใน Studio (Studio TeamCreate + Repo, ยังไม่ publish)
- **สิ่งที่เปลี่ยน**
  - **`StarterPlayer.StarterPlayerScripts.UI.NewSystemsUI` & `src/Client/UI/NewSystemsUI.client.lua`**:
    - รวมอัปเดต `LoginTile` (ลบ `OrdersTile` จาก HUD, ย้าย `LoginTile` ไป `x=88` ข้าง `จดหมาย`, ซิงก์ `UIScale`/ตำแหน่งกับ `LeftIconMenu`)
    - ออกแบบหน้าต่างล็อกอิน 7 วันใหม่ตามธีม Cozy Valley (ครีม/ขอบไม้ + หัวส้มน้ำผึ้ง + ป้ายสตรีค + แถบความคืบหน้า + ปุ่ม Claim 3D)
    - รองรับ **Responsive Mobile** (`fitWindowToScreen` + `UIScale`): แนวนอน/PC/iPad (`3×2` + การ์ดใหญ่ Day 7 Hero ทางขวา), จอแคบ/แนวตั้ง (`ScrollingFrame` 2 คอลัมน์ + Day 7 Hero เต็มกว้าง), และปรับ `renderOrders` ให้รองรับมือถือด้วย
    - แก้บั๊กที่พบจากภาพ Playtest จริงใน Studio: ลบ `TextWrapped = false` ที่ทับ `TextScaled = true` จนตัวหนังสือหด 8px, ย้าย `UIGradient` บนปุ่ม Claim ไปที่ `Bg` เพื่อไม่ให้ตัวหนังสือสีขาวกลายเป็นสีเขียว, และเพิ่มพื้นที่ข้อความรางวัลวันที่ 3/5 ไม่ให้ตัด `...` บน `800x360` / `667x375`
- **ตำแหน่ง**: `StarterPlayer.StarterPlayerScripts.UI.NewSystemsUI`, `src/Client/UI/NewSystemsUI.client.lua`, `docs/HANDOFF_LOGIN_7DAY_MOBILE_2026-12-15.md`
- **สำรอง**: `ServerStorage.Backups.Login7Day_2026-12-15.NewSystemsUI` (Disabled)
- **สิ่งที่ทดสอบแล้ว (Studio Play Mode + Device Simulator + `screen_capture`)**:
  - ทดสอบบน Desktop (`914x572`), `iPhone 14 (844x390)`, `Samsung Galaxy A06 (800x360)`, `iPhone 7 (667x375)` แล้ว: `LoginTile` ตรงแถว, การ์ดครบ 7 วันไม่ล้นไม่ตัดคำ, กดรับรางวัลวันที่ 2 บน `iPhone 7` สำเร็จและอัปเดต `🔥 2/7`, Console ไม่มี Lua error
  - เปิดตรวจ UI ส่วนอื่นใน Studio (`LoadingScreen`, `HUD`, `Upgrade`, `Bag`, `RobuxShop`, `PigMarketUI`, `PiggyCollectionUI`, `CandyCaneExchangeShopGui`, `GiftShopUI`, `MailModal`) พบจุดปรับปรุงเพิ่มเติม: `ขยายฟาร์ม` บน `800x360` ตัดเหลือ `ขยายฟา`, กล่องเหรียญใน `PigMarketUI` ตัดเลข `1,923,9` บน `800x360`, และ `VisitBar`/`Toast` ใน `GameHUD` ยังใช้สีกรมท่าเข้ม (รายละเอียดใน `docs/HANDOFF_LOGIN_7DAY_MOBILE_2026-12-15.md`)
- **สิ่งที่ยังค้าง**: Publish Place (`Alt+P`) และพิจารณาเก็บงาน UI ส่วนอื่นที่พบเพิ่มในรอบถัดไป

## 2026-12-15 — ระบบโตออฟไลน์ (หมูโต / ตั้งท้อง / คูลดาวน์ นับเวลาตอนออฟไลน์) (Studio TeamCreate, ยังไม่ publish)
- **สิ่งที่เปลี่ยน** (owner สั่ง "เพิ่มระบบโตออฟไลน์ หมูตั้งท้องแล้วออก เข้ามาใหม่ก็นับเวลาที่ออฟไลน์ไปด้วย")
  - **เซฟเวลา**: ทุกครั้งที่เซฟ (autosave 45 วิ / ออกเกม / BindToClose / Admin SaveAll) เขียน `Economy.LastOnlineAt = os.time()`
  - **ตอนเข้าเกม** (`PigDataStore.Open`, ก่อน spawn หมู): offline = clamp(now − LastOnlineAt, 0, 48 ชม.) แล้วใส่ผลครั้งเดียว
    - **โต**: `GrowthState.EffectiveGrowthSeconds += offline × Rate` (สูตรเดียวกับตอนออนไลน์ `Progression.Rate` คิดจากค่าอิ่ม/น้ำ/สะอาด/ความสุขที่เซฟไว้, VIP ×1.5) เปลี่ยนร่าง Baby→Juvenile→Adult เองหลัง spawn ด้วยระบบเดิม (`Growth.RequestAutomatic`) มีเอฟเฟกต์โตเหมือนเดิม
    - หมูที่หิวหรือกระหาย ≤ 15 (Critical) ไม่โต เหมือนกฎออนไลน์
    - **ตั้งท้อง**: `Pregnancy.Remaining −= offline`; ถ้าครบ 0 → breeding tick แรกหลังฟาร์มโหลดจะคลอดและ spawn ลูกหมูเอง (`Breeding.Step` เดิม) + ป้ายคลอดเดิม
    - **คูลดาวน์ผสมพันธุ์** (`BreedingCooldownRemaining`) ลดตามเวลาออฟไลน์
    - หมูในโกดัง (InStorage) และหมูออกสำรวจ **ไม่นับ** (เหมือนออนไลน์)
    - **ค่าหิว/กระหาย/สะอาด/สุขภาพ ไม่ลดตอนออฟไลน์** (เลือกแบบ "ข้ามการลด") → หมูไม่ตาย/ไม่ป่วยเพราะผู้เล่นไม่อยู่ (ระบบ care เดิมนับจาก `CareTime` ตอน spawn อยู่แล้ว ไม่ต้องแก้)
  - **กันนับซ้ำ**: ใช้ LastOnlineAt ครั้งเดียวตอน Open แล้วลบออกจาก session, เซฟถัดไปเขียนเวลาปัจจุบันทับ → rejoin/ย้ายเซิร์ฟไม่นับซ้ำ; ถ้าเซิร์ฟล่มก่อนเซฟ ข้อมูลหมูก็ไม่ถูกเซฟเหมือนกัน จึงไม่ซ้ำ
  - เซฟเก่าที่ไม่มี LastOnlineAt → ไม่ได้เวลาออฟไลน์รอบแรก (เริ่มนับตั้งแต่เซฟครั้งถัดไป)
  - **ป้ายแจ้งเตือน** (ใหม่ `OfflineProgressToast`): หลังผ่านหน้า Loading แสดง 7 วิ "🐷 ระหว่างที่คุณไม่อยู่ (2 ชม. 0 นาที) — หมูโตขึ้น X ตัว • คลอดลูก Y ตัว" (+ "(นับสูงสุด 48 ชม.)" ถ้าโดน cap), ไทย/อังกฤษตามภาษา, ธีม Cozy Valley (ครีม + ขอบไม้) ตาม GEMINI.md; ออฟไลน์ < 60 วิไม่แจ้ง
- **ตำแหน่งในเกม**
  - `ServerScriptService.Data.PigDataStore` — `applyOffline()`, `Store.TakeOfflineSummary()`, ใน `save()` และ `Store.Open()`, RemoteFunction ใน `Store.Start()` (comment `[OfflineProgress 2026-12-15]`)
  - `ReplicatedStorage.Shared.Config.PigGrowthConfig` — `OfflineMaxSeconds = 48*3600`, `OfflineMinNotifySeconds = 60`
  - `ReplicatedStorage.Remotes.OfflineProgressSummary` (RemoteFunction, server สร้างตอนรัน, คืนค่าได้ครั้งเดียว)
  - `StarterPlayer.StarterPlayerScripts.UI.OfflineProgressToast` (LocalScript ใหม่)
  - repo: `src/Server/Data/PigDataStore.lua` (ใหม่), `src/Shared/Config/PigGrowthConfig.lua` (ใหม่), `src/Client/UI/OfflineProgressToast.client.lua` (ใหม่)
  - ไม่ได้แก้ PigService / PigBreedingService / PigCareService / PigProgression
- **asset ID**: ไม่มี
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.OfflineProgress_2026-12-15` → `PigDataStore`, `PigGrowthConfig` (ก่อนแก้)
- **สิ่งที่ทดสอบแล้ว** (Studio Play, เซฟแบบ memory, จำลอง rejoin = PigService.RemovePlayer → Store.Close → เลื่อนเวลา `Store.TestTimeOffset` → Store.Open → LoadOwnedPigs)
  - ออฟไลน์ 2 ชม.: OfflineSeconds = 7200; หมู Baby C008 (0 วิ) → Adult ในเกม; ท้อง Remaining 600 → 0 แล้วคลอดลูก 2 ตัว (R007, C007) spawn ในฟาร์ม (โมเดล 4 → 6); คูลดาวน์ 1000 → 0; พ่อแม่ได้คูลดาวน์ใหม่ตามปกติ
  - rejoin ซ้ำทันที: OfflineSeconds = 0 (ไม่นับซ้ำ)
  - ออฟไลน์ +100 ชม.: OfflineSeconds = 172800 (cap 48 ชม.), ป้ายขึ้น "(นับสูงสุด 48 ชม.)"
  - หมูในโกดังไม่เปลี่ยน; หมูที่หิว 0 ไม่โต; ค่า care/สุขภาพไม่ลดตอนออฟไลน์
  - ป้ายรอจนหน้า Loading ปิดก่อนค่อยโชว์ (เช็คด้วย screen_capture); Output ไม่มี error
  - สคริปต์ทดสอบชั่วคราว `_OfflineTest` ลบออกแล้ว; ข้อมูลทดสอบเป็น memory ของ Studio ไม่กระทบ DataStore จริง
- **สิ่งที่ค้าง**
  - owner publish place เอง (ยังไม่ได้ publish)
  - หลัง publish: ทดสอบจริง 1 รอบ — ออกเกมตอนหมูตั้งท้อง/ยังเด็ก แล้วกลับเข้ามาหลังเวลาผ่านไป
  - ผู้เล่นเดิมได้เวลาออฟไลน์ครั้งแรกหลังมีเซฟที่มี LastOnlineAt แล้ว (ต้องเข้าเกมเวอร์ชันใหม่ 1 ครั้งก่อน)
  - ลูกหมูที่คลอดตอนออฟไลน์เริ่มโตจากตอนเข้าเกม (ไม่ได้นับเวลาที่เหลือหลังคลอด) — ถ้าอยากให้นับต่อ บอกได้
- **วิธีทำต่อ / ย้อนกลับ**
  - ปรับ cap: แก้ `OfflineMaxSeconds` ใน PigGrowthConfig
  - ย้อนกลับ: คัดลอก Source จาก `ServerStorage.Backups.OfflineProgress_2026-12-15` กลับ แล้วลบ `OfflineProgressToast` (field LastOnlineAt ที่ค้างในเซฟไม่มีผลกับโค้ดเก่า)

## 2026-12-14 — แก้ asset ID 5 (ไม่พบ) ตอน Publish
- **อาการ**: กด Alt+P (Publish) แล้วขึ้นปัญหา asset ชื่อ "5" / Resource ID 5 / ประเภทไม่ทราบ / ไม่พบ
  - Output ของ Studio ขึ้น `Failed to upload TexturePack ... Referenced Asset 5 is NOT found`
- **ต้นเหตุ**: โมเดลทดสอบเก่า `ServerStorage._P025_Probe` (Sleigh Pig P025 รุ่นแรกที่ import มาจาก package)
  - SurfaceAppearance 3 อันตั้ง `EmissiveMaskContent = rbxassetid://5` (ค่า placeholder ที่ไม่มีอยู่จริง)
  - Studio จึงสร้าง TexturePack ไม่ได้และแจ้งปัญหาตอน Publish
  - ไม่มีสคริปต์ไหนอ้าง `_P025_Probe` และไม่ใช่ตัวหมูที่ใช้ในเกม (ตัวจริงอยู่ที่ `AssetTemplates.Pigs.Limited.LM002` ใช้ emissive `rbxassetid://116418715002378` ปกติดี)
- **สิ่งที่เปลี่ยน** (Studio, ยังไม่ publish)
  - `ServerStorage._P025_Probe.P025_FX_Rings.SurfaceAppearance.EmissiveMaskContent`: `rbxassetid://5` → ว่าง
  - `ServerStorage._P025_Probe.P025_PigForm.SurfaceAppearance.EmissiveMaskContent`: `rbxassetid://5` → ว่าง
  - `ServerStorage._P025_Probe.P025_SleighForm.SurfaceAppearance.EmissiveMaskContent`: `rbxassetid://5` → ว่าง
  - ไม่ได้ใส่ id ของ LM002 แทน เพราะ texture ของ probe ต่างจากตัวจริง (ColorMap คนละอัน) mask อาจไม่ตรง UV
- **ตำแหน่งในเกม**: ServerStorage เท่านั้น (ไม่อยู่ใน Workspace, ผู้เล่นไม่เห็น)
- **asset ID**: 5 (ไม่มีอยู่จริง) — ตัวจริงของ P025 = 116418715002378
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.AssetId5Fix_2026-12-14` → `<ชื่อ>_SurfaceAppearance_orig` 3 อัน
  - ค่าเดิมเก็บใน attribute `OldEmissiveMaskContent = "rbxassetid://5"` และ `OriginalPath`
  - ตัว property ใน backup ถูกล้างด้วย ไม่งั้น Publish จะเจอ id 5 จาก backup อีก
- **สิ่งที่ทดสอบแล้ว**
  - สแกน property asset ทุกตัว (Image/Texture/MeshId/SoundId/AnimationId/SurfaceAppearance maps/Sky/Shirt/Pants/Font ฯลฯ) ของ 315,002 instance + attribute: ก่อนแก้เจอ 3 จุด หลังแก้ 0 จุด
  - grep สคริปต์ทั้งหมดหา `rbxassetid://5`, `id=5`, `LoadAsset(5)`, `Id = 5`: เจอแค่ `RewardsConfig` `[5] = { Id = 5 ... }` ซึ่งเป็นลำดับรางวัล ไม่ใช่ asset
- **สิ่งที่ค้าง**: owner กด Alt+P อีกครั้งเพื่อยืนยันว่ารายการ "5" หายแล้ว
  - ถ้าไม่ต้องใช้แล้ว ลบ `ServerStorage._P025_Probe` ทิ้งได้ (ไม่มีสคริปต์อ้างถึง)
- **วิธีทำต่อ / ย้อนกลับ**: ถ้าจะคืนค่าเดิม ให้ใส่ค่า attribute `OldEmissiveMaskContent` ของ backup กลับเข้า property ตาม `OriginalPath` (แต่จะกลับมาเจอปัญหาตอน Publish)

## 2026-12-15 — หน้า "น้องหมู" และ "กระเป๋า" ใหญ่เกินจอมือถือ (Studio TeamCreate v651, ยังไม่ publish)
- **สิ่งที่เปลี่ยน** (owner สั่ง "หน้า น้องหมูในโทรสับมันใหญ่เกินทำให้เห็นได้ไม่ครบ กระเป๋าด้วยใหญ่เกินไป")
  - **ต้นเหตุ**: หน้าต่างกลาง (Modal) ที่ใช้ร่วมกันตั้งขนาดเป็น 92%x84% ของจอ แต่การ์ดข้างในออกแบบมาสำหรับจอ PC
    - บน iPhone 7 พื้นที่เนื้อหาเหลือสูงแค่ 171 px หลังหักหัวหน้าต่างกับแท็บ
    - ผลคือหน้าน้องหมูมองไม่เห็นการ์ดหมูเลย ส่วนกระเป๋าเห็นแค่ขอบบนของไอเทม
  - **วิธีแก้**: เพิ่ม `fitModalToScreen()` เมื่อจอเตี้ยกว่าที่ต้องการ (ความสูงจริงขั้นต่ำ 400, กว้าง 640)
    - วางหน้าต่างด้วยขนาดตายตัวแบบ PC (กว้างสูงสุด 860)
    - ย่อทั้งหน้าต่างด้วย `modalScale` (k = 0.64–0.76 บนมือถือ) ให้พอดีพื้นที่ใต้แถบบน
    - ยังเลื่อนดูเนื้อหาได้เหมือนเดิม และคำนวณใหม่เมื่อจอเปลี่ยนขนาดหรือหมุนจอ
    - ใช้ได้กับทุกหน้าต่างที่ใช้ Modal ร่วมกัน (น้องหมู, กระเป๋า, ร้าน, คราฟ ฯลฯ)
  - PC และแท็บเล็ตได้ k=1 เหมือนเดิมทุกอย่าง
  - HUD ถูกซ่อนตอนเปิดหน้าต่างอยู่แล้ว (ตัวรับ Visible เดิม และ HudLayoutGuard)
- **ตำแหน่งในเกม**: `StarterPlayer.StarterPlayerScripts.UI.GameHUD` ส่วน SHARED MODAL CONTAINER (comment `[MobilePanels 2026-12-14]`) → patch บล็อกเดียวกันใน `src/Client/UI/GameHUD.client.lua` (ไฟล์ใน repo ยังเก่ากว่า Studio)
- **asset ID**: ไม่มี
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.MobilePanels_2026-12-14` มี GameHUD และ HudLayoutGuard ฉบับเดิม (Disabled)
- **สิ่งที่ทดสอบแล้ว** (Play + Device Simulator วัดด้วย AbsolutePosition)

| อุปกรณ์ | k | หน้าต่าง (ซ้ายบน → ขวาล่าง) | จอใต้แถบบน |
|---|---|---|---|
| iPhone 7 (667x375) | 0.727 | 20,13 → 646,303 | 666x316 |
| Galaxy A06 (800x360) | 0.644 | 76,11 → 629,269 | 705x280 |
| iPhone 14 (844x390) | 0.759 | 48,13 → 701,317 | 749x330 |
| 1334x750 | 1.0 | 860x564 | 1333x671 |
| iPad 1024x768 | 1.0 | 860x596 | 1023x710 |
| PC 1621x653 | 1.0 | 860x500 (เหมือนเดิม) | — |

  - ทุกขนาดอยู่ในจอทั้งหมด รวมปุ่มปิด ×
  - ตัวอักษรเล็กสุดสูง 12–13 px
  - หน้าน้องหมูบนมือถือเห็นแท็บ แถบข้อมูล และการ์ดหมูเต็มใบ แล้วเลื่อนดูตัวถัดไปได้
  - กระเป๋าบนมือถือเห็นหมวดครบ 5 แท็บ และไอเทมแถวแรกเต็มแถว
  - Output ไม่มี error ใหม่ มีแค่คำเตือน TexturePack เดิม
  - ภาพ: `assets/ui/mobile_panels_2026-12-14/` (before_* / after_* ของ mypigs และ bag บน pc, iphone7, iphone14, a06, ipad)
- **สิ่งที่ยังค้าง**
  - ยังไม่ publish
  - ยังไม่ได้ลองบนมือถือจริง
  - ถ้าอยากให้ตัวหนังสือใหญ่ขึ้นแลกกับเห็นเนื้อหาน้อยลง ให้ลด `MODAL_MIN_LOGICAL_H` (เช่น 360)
- **วิธีทำต่อ**: ปรับค่า `MODAL_MIN_LOGICAL_H` / `MODAL_MIN_LOGICAL_W` ใน GameHUD ถ้าต้องย้อนกลับ ให้คัด Source จากสำเนาสำรอง

## 2026-12-14 — แก้หมูเดินติดตอนไปกินอาหาร / กินน้ำ / อาบน้ำ (Studio TeamCreate v646, ยังไม่ publish)
- **ต้นเหตุ**: `PigRoute.Find` คิดเส้นทางช่วงกลางด้วยหมูขนาด 1 แต่หมูโตจริงขนาด 1.5–2.8 และเช็กชนตามขนาดตัว → เส้นทางเฉียดมุมบ้าน/โรงงาน/ตัวรางที่ตัวใหญ่ผ่านไม่ได้ → ยืนชนมุมจนถูกยกเลิก/ข้ามคิว (อาบน้ำไม่ส่ง scale เลย). จุดกิน/น้ำ/อาบน้ำทุกจุดไม่ทับ collider
- **สิ่งที่เปลี่ยน**: `PigRoute` เช็กทุกช่วงด้วยขนาดหมูจริง (ช่วงท้ายใช้ทรงกลมเล็กเท่า AI.Move) + fallback; `PigAI` ส่งขนาดหมูทุกที่ + ระบบกันติด (เลี่ยงข้าง → หาเส้นทางใหม่ 0.8 วิ → ขยับไป waypoint 2 วิ, attribute `UnstuckCount`); `FeedingManager` หมูที่ยังเดินอยู่ไม่ถูกข้ามที่ 20 วิ (รอได้ 40 วิ)
- **ตำแหน่ง**: `ServerScriptService.Pigs.PigRoute / PigAI / FeedingManager` → repo `src/Server/Pigs/PigRoute.lua` (ใหม่), `src/Server/Pigs/PigAI.lua`, `src/Server/Feeding/FeedingManager.lua` (hash ตรง Studio)
- **asset ID**: ไม่มี
- **สำรอง**: `ServerStorage.Backups.PigUnstuck_2026-12-14`
- **ทดสอบแล้ว**: ให้อาหาร 6/6 (รวม LM002 2.8), กินน้ำครบ, อาบน้ำ 5/5, กำแพงทดสอบขวาง → อ้อมถึง 6/6, ปิดทางหมด → snap ทำงาน; ไม่มี error ใหม่
- **ค้าง**: ยังไม่ publish; อาบน้ำรอบแรก (6 ตัว/4 ช่อง) พลาด 1 ตัวครั้งเดียว ทดสอบซ้ำไม่เกิดอีก
- รายละเอียด: `docs/HANDOFF_PIG_UNSTUCK_2026-12-14.md`

## 2026-12-14 — Santa event กล่องไม่ดรอป + ลบกล่องหลังจบ 60 วิ + คอลัมน์ player list เป็น Money (Studio TeamCreate, ยังไม่ publish)
- **สาเหตุกล่องไม่ดรอป**
  - `ChristmasEventServer.groundPoint()` สุ่มจุดใน `Workspace.EventSpawnZone` แล้วทิ้งจุดที่พื้นสูงกว่า attribute `MaxGroundY` (= 6)
  - พื้นลาน/หมู่บ้านถูกยกจาก Y 3.5 → 10.77 (ลาน CommunityPlaza ถูกย้าย+หมุน 26° วันนี้) ทุกจุดจึง "สูงเกิน" → ไม่ดรอปเลย (สุ่ม 300 จุด: ผ่าน 0)
- **สิ่งที่เปลี่ยน**
  - `Workspace.EventSpawnZone`: ย้ายด้วย transform เดียวกับลาน → ศูนย์กลาง `(-29.78, 12.09, 32.65)`, `MaxGroundY` 6 → **13.27** (Radius 36 เท่าเดิม) สุ่ม 300 จุดผ่าน 246
  - `Workspace.SleighWaypoints`: เลื่อน XZ ตามศูนย์ลานใหม่ (+1.17, +15.69) ความสูงเท่าเดิม ให้เลื่อนบินวนรอบลานใหม่
  - `ServerScriptService.ChristmasEventServer`
    - `CleanupTime` 120 → **60** วินาที: หลังอีเวนต์จบ (หมดเวลาหรือแอดมินสั่งหยุด) ยังเก็บได้อีก 60 วิ แล้วกล่องที่เหลือถูกลบหมด; ถ้ารอบใหม่เริ่มก่อนครบ จะล้างกล่องเก่าตอนเริ่มรอบ และไม่ลบกล่องของรอบใหม่
    - warn `[ChristmasEvent] no valid drop spot ...` (ทุก 30 วิ) ถ้าหาจุดดรอปไม่ได้ กันพังเงียบอีก
    - **player list**: `leaderstats.CandyCanes` → `leaderstats.Money` ที่ mirror attribute `Coins` (เงินจริงจาก PigDataStore/EconomyService, อ่านอย่างเดียว) ลบคอลัมน์ CandyCanes เดิมทิ้ง; Candy Cane ยังอยู่ที่ attribute `CandyCanes` (HUD/ร้าน Candy Cane อ่านจาก attribute ไม่ได้อ่าน leaderstats)
- **ตำแหน่งในเกม**: `ServerScriptService.ChristmasEventServer` → repo `src/Server/Events/ChristmasEventServer.server.luau` (hash ตรงกับ Studio; repo เดิมมีบรรทัดว่างเกิน 2 บรรทัด แก้ให้ตรงแล้ว)
- **asset ID**: ไม่มี
- **สิ่งที่สำรองไว้**
  - `ServerStorage.Backups.SantaDropFix_2026-12-14` (EventSpawnZone, SleighWaypoints, ChristmasEventServer ก่อนแก้)
  - `ServerStorage.Backups.LeaderstatsMoney_2026-12-14` (ChristmasEventServer ก่อนเปลี่ยนเป็น Money)
- **สิ่งที่ทดสอบแล้ว** (Play ใน Studio)
  - `SantaEventControl.StartNow`: 12 วิได้กล่อง 5 อัน วางบนพื้นลาน (hitbox Y 13.77 = พื้น 10.77 + 3) มีลำแสง (ภาพ `docs/screenshots/santa_drops_fix_2026-12-14.jpg`)
  - เดินชนกล่อง: Candy Cane 10 → 11, เก็บแล้ว 0 → 1, กล่องหายไป
  - หมดเวลา: เข้า Cleanup (เหลือ 59.8 วิ), +30 วิ ยังมี 16 กล่อง, +61.5 วิ เป็น Waiting และกล่องเหลือ 0
  - แอดมินสั่งหยุด: เข้า Cleanup 60 วิเหมือนกัน; เริ่มรอบใหม่ก่อนครบ → กล่องรอบใหม่ไม่ถูกลบ (+66 วิ ยังมี 24 กล่อง)
  - Money: `leaderstats.Money` = 1,607,909 ตรงกับ HUD; AddCoins +25 → 1,607,934, RemoveCoins → กลับ 1,607,909; Candy Cane +1 ยังทำงาน, ไม่มี leaderstats.CandyCanes แล้ว (ภาพ player list ถ่ายไม่ได้เพราะ screen capture ไม่รวม CoreGui)
  - ไม่มี warn/error ใหม่
  - ภาพโหมดน้ำพุ (Merry ซ่อน, น้ำพุกลับมา): `docs/screenshots/plaza_elf_event_2026-12-14_off.jpg`
- **สิ่งที่ยังค้าง**: ยังไม่ publish
- **วิธีทำต่อ**
  - ถ้าย้ายพื้น/ลานอีก ต้องย้าย `EventSpawnZone` และปรับ `MaxGroundY` (= ความสูงพื้น + ~2.5) ด้วย ดู warn ใน Output
  - ปรับเวลาล้างกล่องชั่วคราว: ตั้ง attribute `CleanupTime` (วินาที) บนสคริปต์ ChristmasEventServer

## 2026-12-14 — NPC Merry the Elf (ร้านแลก Candy Cane) มาพร้อมต้นคริสต์มาสลานกลาง (Studio TeamCreate, ยังไม่ publish)
- **สิ่งที่เปลี่ยน**
  - Merry โผล่พร้อมต้นคริสต์มาสตอนลานเปลี่ยนเป็นโหมดคริสต์มาส (pop-in ขยายตัวแบบ Back + ประกาย PopSparkle/StarBurst + เสียงกระดิ่ง ที่วินาที 5.5 ของแอนิเมชัน) และหายไปก่อนอย่างอื่นตอนกลับเป็นน้ำพุ (ย่อหาย 0.35 วิ)
  - ตอนซ่อน server เก็บ Merry ไว้ใต้ดิน 80 studs แบบเดียวกับต้นไม้ และปิด `CandyCaneShopPrompt` + ป้ายชื่อ `NPCName` ส่วนระหว่างแปลงร่างก็ปิดไว้ แล้วเปิดเมื่อโหมดคริสต์มาสเสร็จ
  - ฝั่ง server ของร้าน (`CandyCaneShopService`) ไม่ได้ตรวจระยะจาก NPC และยังมีทางเข้าร้านจาก GameHUD อยู่ จึงไม่ได้แก้ server ร้าน (ผู้เล่นยังแลกผ่าน HUD ได้ตามเดิม)
  - Merry มี idle animation แล้ว (Merry เป็น mesh ไม่มี rig จึงทำแบบ procedural ฝั่ง client: ตัวกระดก/โยกซ้ายขวา/หันมอง หมวกแกว่งตามช้า ๆ โดยขยับเฉพาะ `CharacterMesh` เทียบกับ `RootPart`)
  - Merry ตั้ง `ModelStreamingMode = Persistent` เพื่อให้ client มีโมเดลเสมอ
- **ตำแหน่งในเกม**
  - `Workspace.PlazaEventSystem.EventNPC` (ObjectValue ใหม่) → `Workspace.World.FarmWorld.HappyPigValley.CommunityPlaza.VillageNPCs.MerryTheElf` (ไม่ได้ย้าย Merry ออกจาก VillageNPCs)
  - attribute `HomePivot` บน MerryTheElf = `(1.56, 13.29, 33.96)` (ตำแหน่งเดิมข้างต้นไม้)
  - `ServerScriptService.PlazaTransformServer.PlazaTransformService` → repo `src/Server/Events/PlazaTransformService.luau`
  - `StarterPlayer.StarterPlayerScripts.PlazaTransformClient` → repo `src/Client/Events/PlazaTransformClient.client.luau`
  - ไฟล์ใน repo ตรวจ hash ตรงกับใน Studio แล้ว
- **asset ID**: ไม่มี (ใช้ VFX/SFX `PlazaTransition` เดิม)
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.PlazaElfEvent_2026-12-14` (MerryTheElf, PlazaTransformService, PlazaTransformClient ก่อนแก้)
- **สิ่งที่ทดสอบแล้ว** (Play ใน Studio)
  - เริ่มเกม (โหมดน้ำพุ): Merry อยู่ใต้ดิน, prompt และป้ายชื่อปิด
  - `TestChristmasMode` = true: ระหว่างแปลงร่าง prompt ปิด; จบแล้ว Merry อยู่ที่ HomePivot, prompt/ป้ายชื่อเปิด; client เห็น Merry ข้างต้นไม้ และ idle ขยับจริง (ภาพ `docs/screenshots/plaza_elf_event_2026-12-14_on.jpg`)
  - late join: ย้าย Merry/ต้นไม้ลงใต้ดินบน client แล้วรัน PlazaTransformClient ใหม่ → snap กลับมาถูกตำแหน่ง
  - `TestChristmasMode` = false: Merry กลับใต้ดิน ทั้ง server/client, prompt/ป้ายชื่อปิด
  - ไม่มี warn/error ใหม่
- **สิ่งที่ยังค้าง**
  - ยังไม่ publish
  - ภาพตอนโหมดน้ำพุ (OFF) ถ่ายไม่ได้: ภาพจาก Studio ออกมาดำในรอบนั้น แต่ตรวจตำแหน่ง/prompt ด้วยสคริปต์แล้ว
  - (เดิม) ถ้าสั่งโหมดคริสต์มาสในช่วงแรกหลังเริ่มเกม อาจถูกตั้งกลับเป็นน้ำพุ 1 ครั้ง (ยังไม่ได้หาว่าสคริปต์ไหน)
- **วิธีทำต่อ**
  - เปลี่ยน NPC event ตัวอื่น: ชี้ `PlazaEventSystem.EventNPC.Value` ไปที่โมเดลนั้น แล้วตั้ง attribute `HomePivot` = pivot ที่ต้องการ
  - ย้อนกลับ: ลบ ObjectValue `EventNPC` (ระบบจะไม่ยุ่งกับ Merry) แล้วเปิด prompt/ป้ายชื่อ Merry กลับ หรือใช้สคริปต์จาก Backups

## 2026-12-14 — แก้ต้นคริสต์มาสลานกลางไม่อยู่ตรงกลาง + แอนิเมชันแปลงร่างหาย (Studio TeamCreate, ยังไม่ publish)
- **สาเหตุ**
  - ลาน `CommunityPlaza` ทั้งชุดถูกย้ายและหมุนไปแล้ว (ศูนย์กลางเดิม `(-10.36, 3.5, 13.03)` → ใหม่ `(-9.18, 10.77, 28.73)`, สูงขึ้น 7.27 studs, หมุน 26°) แต่ `Workspace.PlazaEventSystem` อยู่นอกโฟลเดอร์ลานเลยไม่ได้ย้ายตาม
  - ผล: ต้นไม้ไปโผล่ทางซ้ายบนของลาน; ส่วนวงกลมสว่างตรงกลางคือ `PlazaCoreRing` ของลานที่ว่างอยู่ (น้ำพุถูกซ่อนตอนโหมดคริสต์มาส)
  - "แอนิเมชันหาย": ฝาประตูกล (TrapdoorRing), วงแสงทอง, vortex, น้ำกระเซ็น ทุกอย่างอิง `CenterPoint` ซึ่งจมอยู่ใต้พื้นลาน 7 studs เลยมองไม่เห็น; ของขวัญ/พวงม้านั่งก็อยู่ใต้พื้น
- **สิ่งที่เปลี่ยน**
  - ย้าย `Workspace.PlazaEventSystem` ทั้งก้อนด้วย transform เดียวกับลาน (เลื่อน + หมุน -26° รอบศูนย์กลาง) และอัปเดต attribute `HomePivot` ทั้ง 18 ตัว (ต้นไม้, TrapdoorRing, Gifts, BenchGarlands) ให้ตรงตำแหน่งใหม่
  - พวงม้านั่ง 4 ชุดกลับมาอยู่บนพนักพิงม้านั่ง (ห่าง pivot ม้านั่ง 0.83 studs)
  - `Gift_07` หมุนออกไป 48° รอบศูนย์กลาง เพราะทับ NPC MerryTheElf (ระยะห่างตอนนี้ ≥ 4.27 studs)
  - `PlazaTransformService.Init` เพิ่ม warn ถ้า `CenterPoint` ห่างจากน้ำพุเกิน 1 stud (กันเกิดซ้ำตอนย้ายลาน)
- **ตำแหน่งในเกม**
  - `Workspace.PlazaEventSystem` (CenterPoint ใหม่ `(-9.18, 10.77, 28.73)` = กลางลาน/ตำแหน่งน้ำพุ)
  - `ServerScriptService.PlazaTransformServer.PlazaTransformService` → repo `src/Server/Events/PlazaTransformService.luau`
- **asset ID**: ไม่มี (ไม่ได้อัปโหลดอะไรใหม่)
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.PlazaTreeFix_2026-12-14` (`PlazaEventSystem` ก่อนย้าย + `PlazaTransformService_original`)
- **สิ่งที่ทดสอบแล้ว** (Play ใน Studio)
  - Server: เริ่มเกมเป็นโหมดน้ำพุ ต้นไม้ถูกเก็บไว้ใต้ดินที่ X/Z กลางลาน
  - `TestChristmasMode` = true: น้ำพุจม → ฝาประตูกลเปิดกลางลาน → ต้นไม้หมุนขึ้นมา → ไฟ/ดาว/ของขวัญ/พวงม้านั่งโผล่ ครบทุกขั้น; ย้อนกลับ (ต้นไม้จม/น้ำพุขึ้น) ก็เล่นปกติ
  - NPC ในลาน (Lily, FarmerBen, MayorHogwood, MrCelebration, PigShop) เล่น idle animation ทั้งฝั่ง server/client; ตัวผู้เล่นมี Animate ปกติ; MerryTheElf เป็นโมเดลนิ่งตั้งแต่แรก (ไม่มี Humanoid/Animator)
  - ไม่มี warn/error ใหม่ (มีแต่ TexturePack upload error เดิม)
  - ภาพ: `docs/screenshots/plaza_tree_fix_2026-12-14_top.jpg`, `..._trapdoor.jpg`, `..._tree_up.jpg`
- **สิ่งที่ยังค้าง**
  - ยังไม่ publish
  - ถ้าสั่ง TestChristmasMode ในช่วง ~5 วินาทีแรกของเกม ระบบจะกลับเป็นน้ำพุเมื่อ Santa event ตั้งสถานะ `Waiting` (เป็นพฤติกรรมเดิม: สถานะ Santa ชนะ)
- **วิธีทำต่อ**
  - ถ้าย้าย/หมุนลานอีก ให้ย้าย `Workspace.PlazaEventSystem` ด้วย transform เดียวกัน และคูณ transform เข้ากับ attribute `HomePivot` ทุกตัว (ดู Output: `[PlazaTransform] CenterPoint is X studs from the fountain`)
  - ย้อนกลับ: ลบ `Workspace.PlazaEventSystem` แล้วย้ายตัวใน Backups กลับมาที่ Workspace

## 2026-12-14 — ระบบผสมพันธุ์ตามสเปค Gene Score (Studio TeamCreate v634, ยังไม่ publish)
- **สิ่งที่เปลี่ยน** (owner ส่ง `breeding_and_gene_system_spec.md`)
  - ระดับลูกหมูมาจาก `BreedingLogic.RollPigRarity` อย่างเดียว ตามสเปค:
    - base weight: C65 / U24 / R8 / E2.3 / Legend0.5 / Special0.15 / Secret0.05
    - คะแนนยีนพ่อแม่เฉลี่ย + ขวดยีน +15 / +35 / +70
    - Luck = 1 + คะแนน/50, Lucky Pass x1.5, เพดาน 10
  - ได้ระดับแล้วจึงสุ่มสายพันธุ์ในระดับนั้น ไม่รวม Limited
  - ระดับที่ยังไม่มีหมู (Secret) ได้น้ำหนัก 0 จึงไม่ตกไปเป็นระดับอื่น
  - **ลบออก:**
    - โบนัสอีเวนต์ FEST_WINTER_FROST
    - เครื่องราง I005 (ไม่ถูกหักแล้ว)
    - โอกาสกลายพันธุ์ 24% / 45% / 70% / 92%
    - การเลื่อนขั้น
    - การสืบสายพันธุ์พ่อแม่ 50/50
  - หน้าผสมพันธุ์แสดง "โชค ×N" และ % ทุกระดับ โดยเรียก `BreedingLogic.GetChances` ด้วยค่าเดียวกับ server
  - คำอธิบายขวดยีน I010–I012 เปลี่ยนเป็น +15 / +35 / +70 คะแนนยีน
  - **อัตราก่อน/หลัง (Legendary ต่อตัว):**

    | คู่ | ก่อน | หลัง |
    | --- | --- | --- |
    | Common + Common + ยีน Lv.3 | ~50.6% | 1.04% |
    | Legendary + Common | ~68% | 0.87% |

- **ตำแหน่งในเกม**
  - `ServerScriptService.Pigs.PigBreedingService` → repo `src/Server/Pigs/PigBreedingService.lua` (ใหม่)
  - `ReplicatedStorage.Shared.Modules.BreedingLogic` → repo `src/Shared/Modules/BreedingLogic.lua`
  - `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`: patch อยู่ใน doc
  - `ReplicatedStorage.Shared.Config.ItemRegistry` (Desc I010–I012)
  - `StarterPlayerScripts.UI.GameHUD` (desc I010–I012)
- **asset ID**: ไม่มี
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.BreedingSpec_2026-12-14` (PigBreedingService, BreedingLogic, PigInspectController, ItemRegistry, GameHUD)
- **สิ่งที่ทดสอบแล้ว**
  - สุ่ม 10,000 ครั้งต่อกรณีได้ตรงกับ `GetChances`
  - ตัวอย่างในสเปคได้ค่าตรงทุกตัว
  - Play mode: เรียก `ResolveOffspring` จริง 3,000 ครั้ง ได้ Legendary 0.93% ไม่มี error
  - UI โหลดได้
  - รายละเอียดอยู่ใน `docs/HANDOFF_BREEDING_SPEC_2026-12-14.md`
- **สิ่งที่ยังค้าง**
  - ยังไม่ได้กดผสมจริงผ่าน UI (จะได้ไม่แตะเซฟจริง)
  - ยังไม่มี gamepass Lucky Pass (ใช้ attribute `HasLuckyPass` บน Player)
  - ยังไม่ publish
- **วิธีทำต่อ**
  - ปรับตัวเลขใน BreedingLogic ที่เดียว
  - เพิ่มหมู Secret แล้วระบบจะสุ่ม Secret ได้เอง
  - ย้อนกลับด้วย Backups

## 2026-12-14 — แก้กล่องเปลี่ยนชื่อหมูที่อ่านไม่ออก (Studio TeamCreate v629, ยังไม่ publish)
- **สิ่งที่เปลี่ยน** (owner สั่ง "แก้ตรงเปลี่ยนชื่อหมูด้วยเป็นสีดำอ่านไม่ออกเลย")
  - **สาเหตุ**: ช่องพิมพ์ชื่อมีพื้นกรมท่าเข้ม (38,48,78) แต่ตัวอักษรเป็นน้ำตาลเข้ม จึงมองไม่เห็นชื่อที่พิมพ์ บนมือถือ Journal ยังถูกย่อเหลือประมาณ 0.52 ทำให้กล่องเหลือ 191x87 px และตัวอักษรสูงแค่ 9 px
  - **สีใหม่**:
    - ช่องพิมพ์: พื้นครีมขาว (255,255,250), ตัวอักษรน้ำตาลเข้ม (62,34,14) ขนาด 20
    - placeholder: น้ำตาลอ่อน (168,134,100)
    - ขอบ: น้ำตาลทอง หนา 2.2
    - ข้อความ error: แดงเข้ม (196,50,40) ตัวหนา
    - ตั้ง `ClearTextOnFocus=false`
  - **ขนาดบนมือถือ**: เพิ่ม UIScale ชื่อ `ReadableScale` เพื่อขยายกล่องกลับ (ไม่เกินพื้นที่ Pages, ช่วง 1–2.2)
  - ชื่อหมูบนหัวสมุดและช่องชื่อในหน้าข้อมูลอ่านออกอยู่แล้ว จึงไม่ได้แก้
- **ตำแหน่งในเกม**
  - `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController` ส่วนที่จัดสไตล์ `RenameDialog` (comment `[PigRename 2026-12-14]`)
  - UI: `StarterGui.PigInformation.Journal.Pages.RenameDialog`
  - สคริปต์นี้ยังไม่อยู่ใน repo จึงบันทึก patch ทั้งหมดไว้ที่ `docs/HANDOFF_PIG_RENAME_2026-12-14.md` (ขนาด 116278 bytes, djb2 0d13523b)
- **asset ID**: ไม่มี
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.PigRename_2026-12-14` มี `PigInspectController` และ `PigInformation` ฉบับเดิม
- **สิ่งที่ทดสอบแล้ว** (Play)
  - PC: dialog 366x166 อ่านชัด
  - iPhone 14: dialog 366x166 อยู่ใน Pages 448x308, ช่องพิมพ์ 336x41, ตัวอักษรสูง 20 px
  - HudLayoutGuard ซ่อน HUD ขณะเปิด
  - Output ไม่มี error ใหม่
  - ภาพก่อน/หลังอยู่ที่ `assets/ui/pig_rename_2026-12-14/` (before_pc_empty, before_pc_typed, before_phone, after_pc, after_phone)
- **สิ่งที่ยังค้าง**
  - ยังไม่ได้ทดสอบเปลี่ยนชื่อจริงกับหมูที่เป็นเจ้าของผ่านการกดตามปกติ (ทดสอบโดยเปิด dialog ตรงๆ)
  - ยังไม่ publish
- **วิธีทำต่อ**
  - ถ้าต้องปรับสี ให้แก้บรรทัด `dialog.Input.*` ใน PigInspectController
  - ถ้าต้องย้อนกลับ ให้คัด Source จากสำเนาสำรองกลับมาใส่

## 2026-12-14 — ความสุขหมูลดช้าลง + ลูบหัวได้ความสุขมากขึ้น (Studio TeamCreate v625, ยังไม่ publish)
- **สิ่งที่เปลี่ยน** (owner สั่ง "ปรับให้ค่าความสุขลดช้ากว่านี้ ลูบหัวให้เพิ่มเยอะกว่านี้"):

| ค่า | เดิม | ใหม่ |
|---|---|---|
| ความสุขลดลง (`Decay.Happiness`) | 3 / นาที (100→50 ใน ~17 นาที) | **1 / นาที** (100→50 ใน ~50 นาที) |
| ลูบหัว (`PetGain`) | +10 | **+25** (สูงสุด 100) |
| คูลดาวน์ลูบหัว (`PetCooldown`) | 60 วิ | 60 วิ (ไม่เปลี่ยน) |

- **ตำแหน่งในเกม**: `ReplicatedStorage.Shared.Config.PigCareConfig` บรรทัด Decay / PetGain (comment `[HappinessTuning 2026-12-14]`) → `src/Shared/Config/PigCareConfig.lua`. ตรวจแล้วว่าความสุขลดลงที่เดียวคือ loop decay ใน `PigCareService.Step` (ใช้ `Config.Decay`) — ไม่มี offline decay ที่อื่น; ลูบหัวใช้ `Config.PetGain` ที่ `PigCareService.Pet` ที่เดียว; ไม่มีข้อความ UI ที่โชว์ตัวเลข +10 (ข้อความลูบหัว "หมูของคุณมีความสุขขึ้น" ไม่มีตัวเลข)
- **asset ID**: ไม่มี
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.HappinessTuning_2026-12-14.PigCareConfig`
- **สิ่งที่ทดสอบแล้ว** (Studio Play, StudioCareAccelerated ปิด): ตั้งความสุข 50 ทุกตัว รอ 60 วิ → หมูในคอก 50 → 49.01 (0.99/นาที ✓), หมูในคลังไม่ลด (เหมือนเดิม); ลูบหัวผ่าน remote PigInspect "Pet": หมู 50 → 75 (+25 ✓), หมู 90 → 100 (ชนเพดาน ✓); ไม่มี script error
- **สิ่งที่ยังค้าง**: publish (owner ทำเอง)
- **วิธีทำต่อ**: ปรับตัวเลขได้ที่ `PigCareConfig.Decay.Happiness` / `PetGain`; ย้อนกลับ = copy PigCareConfig จาก Backups กลับ

## 2026-12-14 — จัด UI ฝั่งมือถือ: ไอคอนไม่ซ้อน GUI / ไม่ชนปุ่มกระโดด-จอยสติ๊ก (Studio TeamCreate v620, ยังไม่ publish)
- **ต้นเหตุ (ที่ซ้อนกัน)**: การ์ดเวลาซานต้าทับป้ายสอนเล่น Farmer Ben (ทุกจอ) และทับทุกหน้าต่างเพราะ DisplayOrder 50; ป้ายสอนเล่นทับเมนูซ้าย+แถบเหรียญบนมือถือ; แถวปุ่มขวาล่าง (อันดับ/กระเป๋า/น้องหมู/เพื่อน) อยู่ใต้ปุ่มกระโดด; ปุ่ม ⚙ + แถวจดหมาย/ล็อกอิน อยู่ในจอยสติ๊ก; เปิดร้าน/ถาดอาหาร/จดหมาย ฯลฯ แล้วไอคอน HUD ยังโผล่ทับหน้าต่าง; ถาดอาหาร/Gift/Candy/Admin console/จดหมาย/บทสนทนา NPC ล้นจอหรือไปอยู่ใต้ปุ่ม Roblox มุมซ้ายบน; VisitBar ทับปุ่มขวาล่าง
- **สิ่งที่เปลี่ยน**:
  - `StarterPlayerScripts.UI.GameHUD` → บนจอสัมผัส ⚙ ย้ายขึ้นแถบ top bar ข้างปุ่ม Roblox, แถวปุ่มขวาล่างอยู่ซ้ายของปุ่มกระโดด, เมนูซ้ายย่อให้จบเหนือจอยสติ๊ก (แท็บเล็ตยกขึ้น), re-layout ตาม viewport/ปุ่มกระโดด/TopbarInset — desktop เหมือนเดิม → `src/Client/UI/GameHUD.client.lua`
  - `ChristmasEventClient` → DisplayOrder 21 (อยู่ใต้หน้าต่าง), ย่อการ์ดบนมือถือ, banner อยู่ใต้การ์ด → `src/Client/Events/ChristmasEventClient.client.luau` (ทั้งไฟล์)
  - ใหม่ `StarterPlayerScripts.UI.HudLayoutGuard` → วางป้ายสอนเล่นใต้การ์ดเวลา/ระหว่างเมนูซ้ายกับแถบเหรียญ; **เปิดหน้าต่างไหนก็ซ่อนไอคอน HUD+การ์ดเวลา แล้วคืนเมื่อปิด**; จัด VisitBar → `src/Client/UI/HudLayoutGuard.client.lua`
  - `PigCareHUD` (ถาดอาหาร), `GiftShopUI`, `AdminConsoleUI`, `CandyCaneShopUI`, `RewardsAndAdminUI` (MinSize จดหมาย/แอดมิน), `Controllers.NPCInteractionController` (บทสนทนา) → fit พื้นที่ใต้ top bar (3 ตัวหลังยังไม่มีใน repo: patch อยู่ใน doc)
  - รายละเอียดเต็ม + ตาราง: `docs/HANDOFF_MOBILE_LAYOUT_2026-12-14.md`
- **asset ID**: ไม่มีใหม่
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.MobileLayout_2026-12-14` (StarterPlayerScripts ทั้งหมด + StarterGui)
- **สิ่งที่ทดสอบแล้ว** (Play + Device Simulator, ตรวจสี่เหลี่ยมจริงทุกชิ้น + JumpButton/Thumbstick + เปิดหน้าต่าง 12 อัน): iPhone 7 667x375, iPhone 14 844x390, Galaxy A06 800x360, iPad 1024x768, 1334x750, Desktop 1621x653 → HUD ซ้อน 0, หน้าต่างล้น 0; เปิด/ปิดหน้าต่างแล้ว HUD ซ่อน/คืนถูก; Output ไม่มี error ใหม่. ภาพ: `assets/ui/mobile_layout_2026-12-14/` (before_01..04, after_01..09)
- **สิ่งที่ยังค้าง**: publish (owner); ลองเปิดถาดอาหารจริงบนมือถือ; toast ชั่วคราวกลางบนยังอาจขึ้นทับการ์ดเวลาไม่กี่วินาที; หน้าต่างใหญ่บนมือถือถูกย่อ ตัวหนังสือเล็ก (ถ้าต้องการใหญ่ต้องทำ layout มือถือแยก)
- **วิธีทำต่อ / ย้อนกลับ**: ย้อน = ลบ `UI.HudLayoutGuard` + copy สคริปต์จาก Backups กลับ. เพิ่มหน้าต่างที่ต้องซ่อน HUD → เพิ่มใน `PANELS`/`PANEL_GUIS` ของ HudLayoutGuard; เพิ่มไอคอน HUD → `CHROME`

## 2026-12-14 — แก้บัค "นั่งค้างอะไรไม่รู้" ที่ทางเข้าฟาร์ม (ใต้ป้าย VIP) (Studio TeamCreate, ยังไม่ publish)
- **ต้นเหตุ**: ที่นั่งล่องหน `BenchSeat` (Seat, Transparency 1) ของม้านั่งลานกลาง `Workspace.World.FarmWorld.HappyPigValley.CommunityPlaza.Decorations.StylizedBenches.PlazaBench_1..4` ถูก "ลาก" ไปที่จุดเกิดฟาร์ม: ผู้เล่นนั่งม้านั่ง → กดปุ่ม "ฟาร์มฉัน"/ไปลานกลาง/ไปร้าน/เยี่ยมฟาร์มเพื่อน → `ServerScriptService.Services.SocialService` `teleportPlayerTo()` (บรรทัด 93-98 เดิม) เรียก `char:PivotTo()` ขณะยังนั่ง → SeatWeld พาที่นั่ง (Anchored) ย้ายไปด้วย → Seat ล่องหนไปค้างอยู่หน้าประตูฟาร์ม (ใต้ป้าย VIP) และคนที่เดินผ่านก็ถูกนั่งลงบน "อากาศ". จำลองบัคได้ใน Play: นั่ง PlazaBench_2 → TeleportHome → BenchSeat ย้ายจาก (0.6, 5.0, 2.1) ไป (-102.4, 5.9, -47.5) = หน้าประตู Farm 1. ไม่มีสคริปต์ไหนสั่ง `Humanoid.Sit = true` และใน Workspace มี Seat แค่ 4 ตัวนี้ (ไม่มี Seat จากรถเลื่อน/ซานต้า/หมู)
- **สิ่งที่เปลี่ยน**:
  - `ServerScriptService.Services.SocialService` → `teleportPlayerTo()` ลุกจากที่นั่งก่อน (Sit=false + ลบ SeatWeld + รอ 0.25 วิ ให้ client เห็น) แล้วค่อย PivotTo → `src/Server/Services/SocialService.lua` (ไฟล์ใหม่ใน repo, ทั้งไฟล์)
  - ใหม่ `ServerScriptService.World.SeatHomeGuard` (Script) → จำตำแหน่งบ้านของ Seat ที่ Anchored ทุกตัว ถ้าถูกย้ายเกิน 0.5 stud จะให้คนนั่งลุก + ย้าย Seat กลับ (warn `[SeatHomeGuard]` ใน Output) → `src/Server/Systems/SeatHomeGuard.server.luau`
  - ใหม่ `StarterPlayer.StarterPlayerScripts.SeatHomeGuardClient` (LocalScript, ไม่ใช่ UI) → กันกรณี client teleport เอง (เช่นปุ่ม "ไปหา" หมูใน GameHUD บรรทัด ~6021 ที่ `char:PivotTo` ฝั่ง client — ไม่ได้แก้ GameHUD เพราะอีก session กำลังแก้ UI) → `src/Client/Systems/SeatHomeGuardClient.client.luau`
  - ม้านั่ง 4 ตัวยังนั่งได้ตามปกติ (ไม่ได้ปิด Seat)
- **asset ID**: ไม่มี
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.SitBugFix_2026-12-14` (SocialService ก่อนแก้ + โมเดล StylizedBenches)
- **สิ่งที่ทดสอบแล้ว** (Studio Play): นั่งม้านั่งแล้ว TeleportHome / TeleportPlaza / TeleportPigShop → ลุกยืน (Running), ไปถึงที่หมาย, Seat อยู่ที่เดิมครบ 4 ตัว; นั่งแล้ว client `PivotTo` ไปฟาร์ม → ลุกยืน, Seat อยู่ที่เดิม; ฝั่ง server ย้าย Seat ไปหน้าฟาร์มเอง → guard ดึงกลับภายใน 1 วิ; เดินผ่านประตู Farm 1 และ Farm 2 (ใต้ป้าย VIP) → ไม่นั่ง; Output ไม่มี error ใหม่ (มีแค่ TexturePack upload เดิมของ Studio)
- **สิ่งที่ยังค้าง**: publish (owner ทำเอง). เซิร์ฟเวอร์จริงที่รันอยู่ตอนนี้อาจมี Seat ค้างหน้าฟาร์มอยู่แล้ว → หายเมื่อ publish แล้วเซิร์ฟเวอร์ใหม่เปิด
- **วิธีทำต่อ / ย้อนกลับ**: ย้อน = copy `SocialService` จาก Backups กลับ แล้วลบ `SeatHomeGuard` + `SeatHomeGuardClient`. ถ้าเพิ่ม Seat ที่ตั้งใจให้ขยับได้ (รถ/ยานพาหนะ) ให้ Anchored = false — guard ดูแค่ Seat ที่ Anchored

## 2026-12-14 — หมูกินอาหารแล้วความสุขเพิ่ม ตามระดับอาหาร (Studio TeamCreate v615, ยังไม่ publish)
- **สิ่งที่เปลี่ยน** (owner สั่ง "เพิ่มระบบกินข้าวแล้วเพิ่มค่าความสุขหมู ค่าความสุขที่เพิ่มขึ้นจะแตกต่างกันตามระดับอาหาร"): เดิมทุกอาหาร +4 ความสุขเท่ากัน → ตอนนี้แต่ละอาหารให้ความสุขต่างกัน (เพิ่มตอนหมูกินเสร็จ 1 มื้อ, สูงสุด 100)

| ระดับ | อาหาร | ItemId | +kg | +ความสุข |
|---|---|---|---|---|
| 1 | รำข้าว RiceBran | I016 | 0.5 | **3** |
| 2 | ผักกาดสด FreshCabbage | I017 | 1.0 | **5** |
| 3 | ข้าวโพดหวาน SweetCorn | I018 | 2.0 | **7** |
| 4 | แครอทกรอบ CrunchyCarrot | I019 | 3.5 | **9** |
| 5 | ฟักทองหวาน SweetPumpkin | I020 | 5.5 | **12** |
| 6 | แอปเปิลแดง RedApple | I021 | 8.5 | **15** |
| 7 | มันเทศอบ BakedSweetPotato | I022 | 13.0 | **18** |
| 8 | อาหารเม็ดพรีเมียม PremiumPellets | I023 | 20.0 | **22** |
| 9 | เห็ดทรัฟเฟิล BlackTruffle | I024 | 32.0 | **26** |
| 10 | แอปเปิลทองคำ GoldenApple | I025 | 50.0 | **30** |

- **ตำแหน่งในเกม** (ทุกจุดมี comment `[FoodHappiness 2026-12-14]`):
  - `ReplicatedStorage.Shared.Config.PigCareConfig` → `FoodMenu[x].Happiness` (ปรับตัวเลขที่นี่ที่เดียว) — FeedTiers เก่าไม่ได้แตะ → `src/Shared/Config/PigCareConfig.lua` (ไฟล์ใหม่ใน repo)
  - `ServerScriptService.Pigs.FeedingManager` → `serve()` ใช้ `Food.Happiness` (ไม่มีค่า → `Config.HappinessGain = 4`); ป้ายลอยเหนือหัวมี 2 บรรทัด "+X.XX kg" (เขียว) + "+N ความสุข" (ชมพู); `s.Log` เก็บ HappyBefore/HappyAfter → `src/Server/Feeding/FeedingManager.lua`
  - `ServerScriptService.Pigs.PigCareService` → ทางเก่า (`grantPourBonusToFarmPigs`, legacy trough feed) ใช้ `(tier.Happiness or 0)` กัน nil. ทั้งสองทางนี้**ไม่ถูกเรียกแล้ว** (pour bonus ถูกตัดตั้งแต่ 2026-12-08, `prioritize()` ไม่คืน "Food") → ความสุขไม่ถูกบวกซ้ำ → `src/Server/Pigs/PigCareService.lua`
  - `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD` → การ์ดอาหาร 10 ใบมีป้ายชมพู "+N ความสุข" ใต้ป้าย "+kg" (EN: "+N Happy") → `src/Client/UI/PigCareHUD.client.lua`
- **asset ID**: ไม่มีใหม่
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.FoodHappiness_2026-12-14` (FeedingManager, PigCareService, PigCareConfig, PigCareHUD ก่อนแก้)
- **สิ่งที่ทดสอบแล้ว** (Studio Play, Farm 1, หมู 6 ตัว, ตั้ง Hunger 20 / Happiness 40 ก่อนเท): RiceBran → ทุกตัว +3 (≈39.5 → 42.5) Done 6/6; GoldenApple → ทุกตัว +30 (≈39.6 → 69.6) Done 6/6; RedApple → ป้ายลอย "+8.50 kg / +15 ความสุข", attribute Happiness บนโมเดล 40 → 54 (หัก decay ปกติระหว่างเดินมากิน); HUD การ์ด 10 ใบแสดง +3…+30 ถูกต้อง; ไม่มี script error ใน Output
- **สิ่งที่ยังค้าง**: publish (owner ทำเอง); ยังไม่ได้ดูภาพการ์ดด้วยตา (เช็คจากขนาด/ข้อความ UI แล้ว)
- **วิธีทำต่อ**: ปรับค่าความสุขที่ `PigCareConfig.FoodMenu[x].Happiness`; ย้อนกลับ = copy สคริปต์จาก Backups กลับ. รายละเอียด: `docs/HANDOFF_FOOD_HAPPINESS_2026-12-14.md`

## 2026-12-14 — ปรับราคา Robux แพ็คโพชั่นให้ตรงป้ายในร้าน (Open Cloud + Studio TeamCreate, ยังไม่ publish)
- **สิ่งที่เปลี่ยน** (owner สั่ง "แก้ราคา Robux ให้ตรงป้าย"): ป้ายการ์ดในร้าน (`ItemRegistry.RobuxPrice`) = 179 / 285 R$ แต่ราคาจริงบน Dashboard = 249 / 389 R$ → ปรับราคาจริงลงให้ตรงป้าย (ป้าย/ItemRegistry ไม่ได้แก้)

| Developer Product | ID | เดิม | ใหม่ |
|---|---|---|---|
| Potions 3 (โพชั่น Lv.4 แพ็ค 3 ขวด) | 3741585737 | 249 R$ (managed pricing + regional) | **179 R$** ราคาคงที่ |
| Potion 5 (โพชั่น Lv.4 แพ็ค 5 ขวด) | 3741586043 | 389 R$ (managed pricing + regional) | **285 R$** ราคาคงที่ |
| Gift: Growth Potion 3-Pack | 3745028484 | 249 R$ | **179 R$** |
| Gift: Growth Potion 5-Pack | 3745028490 | 389 R$ | **285 R$** |

- ทำผ่าน Open Cloud `PATCH /developer-products/v2/universes/10780225925/developer-products/<id>` (price + `isManagedPricingEnabled=false` สำหรับ 2 ตัวเดิม) — ตรวจกลับด้วย GET แล้ว ราคาตรงทั้ง 4 ตัว, managed pricing ปิด, regional pricing ไม่ได้เปิดแล้ว
- **ตำแหน่งในเกม**: `ReplicatedStorage.Shared.Config.GiftConfig` ค่า `Price` (ราคาสำรองตอนแสดงผล) ของ Potion3Pack/Potion5Pack → 179/285 (+ `src/Shared/Config/GiftConfig.lua`)
- **สำรองไว้**: ไม่ต้อง (แก้แค่ตัวเลข 2 บรรทัด) — ราคาเดิมอยู่ในตารางนี้ ถ้าจะย้อนก็ PATCH กลับ
- **ยังค้าง**: ถ้าอยากได้ regional pricing (ราคาตามประเทศ) อีก ต้องเปิด managed pricing ใน Creator Dashboard ซึ่ง Roblox จะปรับราคาเองได้ (อาจไม่ตรงป้ายอีก); publish

## 2026-12-13 — ระบบส่งของขวัญด้วย Robux (Gift Game Pass / ไอเทม Robux ให้ผู้เล่นอื่น → เข้าจดหมายผู้รับ) (Studio TeamCreate, ยังไม่ publish)
- **อัปเดต 2026-12-14 (owner สั่ง)**: ลบปุ่มยาว "🎁 ส่งของขวัญให้เพื่อน" ที่ขอบล่างร้าน Robux ออก (รก) และย้ายปุ่มกล่องของขวัญ 🎁 จากมุมซ้ายบนการ์ดมาไว้ต่อท้ายปุ่มราคา R$ สีเขียว (เช่น "99 R$ 🎁") ทุกการ์ดที่ส่งเป็นของขวัญได้. ทดสอบ Studio Play: ไม่มีปุ่มยาวแล้ว, ปุ่ม 🎁 อยู่ข้างปุ่มราคาทั้งแท็บ Game Passes และ Potions, กดแล้วหน้าต่างของขวัญเปิดพร้อมเลือกของชิ้นนั้นไว้, ไม่มี error. ไม่ได้เปลี่ยนระบบฝั่งเซิร์ฟ
ทุกจุดมี comment `[GiftSystem 2026-12-13]` • โค้ดที่แก้ในสคริปต์ที่ repo ไม่เก็บทั้งไฟล์: `docs/PATCHES_GIFT_SYSTEM_2026-12-13.md`
- **หลักการ**: Roblox ให้คนอื่นเป็นเจ้าของ Game Pass แทนไม่ได้ → สร้าง Developer Product "Gift: …" แยกต่อของ 1 ตัว ราคาเท่าของจริง; ProcessReceipt แยกซื้อเอง/ซื้อเป็นของขวัญได้ชัด. Pass ที่ได้เป็นของขวัญ = flag ในเซฟผู้รับ `Economy.GiftedPasses.VIPFarmPass` (ระบบเดิมของ MailService) → ตอนเข้าเกม `MailService.SyncAttributes` ตั้ง attribute `Pass_VIPFarmPass` ซึ่ง PlayerService/PigService ถือว่าเป็น VIP อยู่แล้ว (ไม่ต้องแก้ PlayerService)
- **Developer Product ใหม่ (สร้างผ่าน Open Cloud, ราคาคงที่, isForSale=true)** — ID รวมไว้ที่ `ReplicatedStorage.Shared.Config.GiftConfig` ที่เดียว

| ของขวัญ | ให้ผู้รับ | ราคา | Product ID |
|---|---|---|---|
| Gift: VIP Pass | flag VIPFarmPass (หมูโต 1.5×) | 299 R$ | 3745028340 |
| Gift: Growth Potion Lv.4 | I009 ×1 | 99 R$ | 3745028476 |
| Gift: Growth Potion 3-Pack | I009 ×3 | ~~249~~ 179 R$ (2026-12-14) | 3745028484 |
| Gift: Growth Potion 5-Pack | I009 ×5 | ~~389~~ 285 R$ (2026-12-14) | 3745028490 |
| Gift: Prank Poison Vial | I003 ×1 | 5 R$ | 3745028496 |

  - Game Pass ในเกมมีตัวเดียว (VIP 2110463343); Developer Product เดิม 9 ตัว. **ไม่เปิดให้ส่ง Storage Lv.2-6** (เป็นการอัปเกรดทีละขั้นของแต่ละคน)
  - ราคาแพ็ค 3/5 ขวดตั้งตามราคาจริงที่ Roblox เก็บตอนซื้อเอง (249/389 R$ บน Dashboard) — ⚠ การ์ดในร้านแสดง 179/285 R$ จาก `ItemRegistry.RobuxPrice` ซึ่งไม่ตรงกับ Dashboard (ปัญหาเดิม ไม่ได้แก้ owner ตัดสินใจว่าจะปรับฝั่งไหน)
- **สิ่งที่เปลี่ยน / ไฟล์**
  - ใหม่ `ReplicatedStorage.Shared.Config.GiftConfig` → `src/Shared/Config/GiftConfig.lua`
  - ใหม่ `ServerScriptService.Services.GiftService` → `src/Server/Services/GiftService.lua`: Remote `GiftRequest` (`Lookup` ชื่อ/UserId → {UserId, Name, DisplayName}; `Request` giftKey,userId → ตรวจทุกอย่างฝั่งเซิร์ฟ + เก็บ `Economy.PendingGift` ในเซฟ**ผู้ซื้อ** แล้วเซิร์ฟเวอร์เปิด PromptProductPurchase; `Cancel`), Remote `GiftNotify` (แจ้งผลผู้ซื้อ), `ProcessReceipt`, `DrainInbox`; กันส่งให้ตัวเอง, กัน VIP ซ้ำ (UserOwnsGamePassAsync + attribute/flag), rate-limit (Request 2 วิ, Lookup 1 วิ), ปิด prompt ไม่ซื้อ → ล้าง pending
  - แก้ `ServerScriptService.Services.RobuxShopService` (`src/…/RobuxShopService.lua`): ProcessReceipt ตัวเดิมตัวเดียว → ถ้าเป็น gift product ส่งให้ `GiftService.ProcessReceipt` (กันซ้ำด้วย `Economy.Receipts` เหมือนเดิม)
  - แก้ `ServerScriptService.Services.MailService` (เพิ่มเข้า repo `src/Server/Services/MailService.lua`): `SendGiftMail` (Kind `PlayerGift` / `PassGift`, หัวข้อ "🎁 <ชื่อผู้ซื้อ> ส่งของขวัญให้คุณ!"), เช็คช่องกระเป๋าก่อนรับ (`ItemStackFull` — เดิมของเกิน stack หายแต่จดหมายถูกนับว่ารับแล้ว), Pass ที่มีอยู่แล้วตอนเปิดกล่อง → ได้เหรียญแทน 100/R$ (VIP = 29,900), จดหมายเกิน 40 ลบฉบับที่**รับแล้ว**ก่อน (ไม่ดันของขวัญที่ยังไม่เปิดทิ้ง; เกิน 80 ค่อยลบเก่าสุด)
  - แก้ `ServerScriptService.Main` (`src/Server/Main.server.lua`): `GiftService.Start()`
  - ใหม่ `StarterPlayer.StarterPlayerScripts.UI.GiftShopUI` → `src/Client/UI/GiftShopUI.client.lua`: หน้าต่าง "🎁 ส่งของขวัญให้เพื่อน" ซ้าย = เลือกของ (ราคาจริงจาก GetProductInfo), ขวา = ผู้เล่นในเซิร์ฟ (รูปหัว+ชื่อ) + ช่องค้นหาชื่อผู้ใช้ Roblox ใดก็ได้ → ปุ่ม "🎁 ซื้อเป็นของขวัญ • xx R$"; toast ผลลัพธ์
  - แก้ `GameHUD` (patch doc): ปุ่ม 🎁 ต่อท้ายปุ่มราคา R$ สีเขียวของการ์ด VIP + โพชั่น 4 ใบ (ปุ่มราคาแคบลงเลื่อนซ้ายให้มีที่), การ์ด VIP นับ `Pass_VIPFarmPass` (VIP ที่ได้เป็นของขวัญ) ว่า "มีแล้ว"
  - แก้ `RewardsAndAdminUI` (patch doc): จดหมายของขวัญใช้ไอคอนกล่องของขวัญ + ปุ่ม "🎁 เปิดกล่อง"; `Localization` เพิ่ม `ItemStackFull`, `MailOpenGift`, `GiftSelf`, `GiftAlreadyOwned`, `NotFound`
- **ทางส่งของ**: ผู้รับอยู่เซิร์ฟเดียวกัน → MailService ทันที; ไม่อยู่/อยู่เซิร์ฟอื่น → DataStore `GiftInbox_v1` key `u_<UserId>` (UpdateAsync ต่อท้าย, ไม่ซ้ำ Id, ค้างได้ 100) + MessagingService `GiftInbox_RaiseAPiggy` → เซิร์ฟของผู้รับย้ายเข้าจดหมายตอนเข้าเกม/ตอนได้ ping; รายการใน inbox แค่ "mark Delivered" (ลบหลัง 30 วัน) และกันซ้ำด้วย `Economy.GiftRefs` → เซิร์ฟล่มก่อนเซฟก็ส่งใหม่ได้ ไม่หาย ไม่เขียนลงโปรไฟล์คนอื่น. Studio ใช้ store แยก `GiftInbox_Studio_v1`
- **กัน Robux หาย**: ไม่มี pending / หมดเวลา (15 นาที) / ผู้รับมี VIP แล้ว / inbox เต็ม → ของขวัญเข้าจดหมายผู้ซื้อเอง ("🎁 ของขวัญกลับมาหาคุณ" + เหตุผล); เขียน inbox ไม่สำเร็จ → `NotProcessedYet` ให้ Roblox ส่งใบเสร็จมาใหม่
- **สำรองไว้**: `ServerStorage.Backups.GiftSystem_2026-12-13` (MailService, RobuxShopService, Main, RewardsAndAdminUI, GameHUD, Localization)
- **ทดสอบแล้ว (Studio Play, 1 ผู้เล่น)**: Lookup "Roblox"/"156"(builderman) ✓, ชื่อมั่ว → NotFound ✓, ตัวเอง → IsSelf/GiftSelf ✓, key ผิด → Invalid ✓, กดถี่ → Wait ✓; **ซื้อจริงผ่านหน้าต่าง Studio test purchase** Potion3Pack → user 1 (offline) → ProcessReceipt → GiftInbox (Queued) ✓; ใบเสร็จจำลอง: ไม่มี pending → กลับเข้าจดหมายผู้ซื้อ ✓, pending หมดอายุ → กลับผู้ซื้อ ✓, ใบเสร็จซ้ำ → PurchaseGranted ไม่ซ้ำใน inbox ✓, DrainInbox → จดหมาย "🎁 builderman ส่งของขวัญให้คุณ!" 1 ฉบับ, เรียกซ้ำไม่ซ้ำ, inbox mark Delivered ✓; เปิดกล่อง VIP ตอนมี VIP แล้ว → +29,900 เหรียญ ✓; ลบ VIP ออกแล้วเปิดกล่อง → `Pass_VIPFarmPass=true` + flag ในเซฟ ✓, ลบ attribute แล้ว SyncAttributes (เหมือนเข้าเกมใหม่) → กลับมาเป็น VIP ✓; stack เต็ม → `ItemStackFull` จดหมายยังไม่ถูกรับ ✓; หน้าต่าง Gift / ปุ่มในร้าน / การ์ดจดหมายดูด้วยภาพแล้ว; console ไม่มี error ใหม่. ลบข้อมูลทดสอบใน `GiftInbox_Studio_v1` แล้ว
- **ยังค้าง / ทดสอบไม่ได้ใน Studio**: ส่งให้ผู้เล่นคนที่ 2 ในเซิร์ฟเดียวกัน (Studio Play มีคนเดียว — ทางโค้ดเรียก `SendGiftMail` ตัวเดียวกับที่เทสแล้ว), MessagingService ข้ามเซิร์ฟ, เข้าเกมใหม่จริง (Studio เซฟในหน่วยความจำ) → เทสบนเซิร์ฟจริงหลัง publish ด้วย 2 บัญชี; ถ้าผู้รับ offline ได้ VIP จาก Gift ไปแล้ว (flag ยังไม่โหลด) ระบบจะไม่บล็อกตอนซื้อ แต่ตอนเปิดกล่องจะได้เหรียญแทน; ไอคอน Gift product เป็นค่าเริ่มต้น Roblox (เปลี่ยนใน Creator Dashboard ได้); ราคาแพ็คโพชั่นในการ์ดร้านไม่ตรง Dashboard (ดูด้านบน); publish
- **วิธีทำต่อ**: เพิ่มของขวัญใหม่ = สร้าง Developer Product "Gift: …" แล้วเพิ่มแถวใน `GiftConfig.Gifts` (Kind Item: ItemId/Quantity/SourceItemId = id การ์ดในร้าน; Kind Pass: PassKey/GamePassId) ไม่ต้องแก้ GiftService. ถ้าจะย้อนกลับ: copy สคริปต์จาก Backups กลับ แล้วลบ GiftService/GiftConfig/GiftShopUI และตั้ง product "Gift: …" เป็น off-sale

## 2026-12-13 — หน้าแอดมิน: รายการไอเทมอัตโนมัติ + เอา I001 / I005 ออก (Studio TeamCreate, ยังไม่ publish)
ทุกจุดมี comment `[AdminAutoItemList 2026-12-13]` — รายละเอียดใน `docs/HANDOFF_ADMIN_CONSOLE_2026-12-13.md` หัวข้อ 10
- **กติกาอัตโนมัติ**: หน้าแอดมิน (แท็บ Economy & Items + ปุ่ม Give All Food) สร้างรายการจาก `ReplicatedStorage.Shared.Config.ItemRegistry` ตอนเปิดเกม — ไอเทมทุกตัวในตารางขึ้นเอง **ยกเว้น** ที่มี `Legacy=true` / `Removed=true` / `Hidden=true`; `ForSale=false` อย่างเดียวยังโชว์ (เช่น I013 น้ำยารีสเตตัส ที่ใช้เป็นรางวัล). เรียงตามหมวด Food → Consumable → Boost → Bundle → Prank แล้วตาม ID
- **ItemRegistry**: เพิ่ม `Legacy=true` ให้ I001 Basic Pig Feed และ I005 Lucky Breed Charm (+ comment อธิบายด้านบน) — ไม่ได้ลบ entry (ของเก่าในกระเป๋าผู้เล่นยังอ่านได้)
- **Server** `RewardsAndAdminService` GiveItem: ปฏิเสธไอเทม Legacy/Removed/Hidden ("I001 ถูกลบออกจากเกมแล้ว ให้ไม่ได้")
- **สายพันธุ์หมู**: ใช้ `PigBreedRegistry.OrderedIds` อยู่แล้ว (อัตโนมัติ, สายที่ลบแล้วไม่อยู่ใน registry) — ไม่ต้องแก้
- **รายการตอนนี้ (22)**: I016-I025 (อาหาร 10), I002, I004, I007, I008, I009, I010, I011, I012, I013, I014, I015, I003
- **สำรองไว้**: `ServerStorage.Backups.AdminAutoItemList_2026-12-13` (ItemRegistry, RewardsAndAdminService, AdminConsoleUI)
- **ทดสอบแล้ว (Studio Play)**: รายการไม่มี I001/I005 ✓; GiveItem I001/I005 → ถูกปฏิเสธ ✓; GiveItem I017 → ส่งจดหมายได้ ✓; เพิ่มไอเทมทดสอบ I099 ชั่วคราวใน ItemRegistry → ขึ้นในหน้าแอดมินเอง ✓ แล้วลบออก → หายไป ✓; ไม่มี error ใหม่ — ภาพ `assets/ui/admin_console/renders/11-13`
- **วิธีทำต่อ**: เพิ่มไอเทมใหม่ = เพิ่มใน ItemRegistry อย่างเดียว; จะเลิกใช้ไอเทม = ใส่ `Legacy=true` (หายจากหน้าแอดมิน + server ไม่ให้)
- **ยังค้าง**: กระเป๋า/GameHUD ยังมีลิสต์ hardcode ของตัวเอง (`allOrder` มี I001) — ไม่ได้แตะ; publish

## 2026-12-13 — Admin Console ใหม่ (ADMIN CONTROL PANEL) + ระบบ Broadcast / Reboot Server (Studio TeamCreate, ยังไม่ publish)
รายละเอียดเต็ม: `docs/HANDOFF_ADMIN_CONSOLE_2026-12-13.md` • โค้ดที่แก้ในสคริปต์ที่ repo ไม่เก็บทั้งไฟล์: `docs/PATCHES_ADMIN_CONSOLE_2026-12-13.md`
- **หน้าแอดมินใหม่** `StarterPlayer.StarterPlayerScripts.UI.AdminConsoleUI` (`src/Client/UI/AdminConsoleUI.client.lua`) ตาม mockup: กรอบไม้ + ริบบิ้นทอง, 6 แท็บ (Players / Pig Spawner / Economy & Items / Event Controls / Server Settings / Command Logs), footer สถานะเซิร์ฟ (อ่าน `ServerSlots.StatusText`), F2 หรือ `/admin`; หน้าเก่าปิดด้วย `USE_LEGACY_ADMIN_PANEL = false` ใน RewardsAndAdminUI
- **ไอคอน 19 รูป** อัปโหลดแล้ว (ตาราง asset ID ใน handoff doc), ต้นฉบับ + mockup + ภาพทดสอบ: `assets/ui/admin_console/`
- **ต่อปุ่มกับระบบเดิม** ผ่าน `Remotes.AdminPanelAction`; action ใหม่ที่เรียกระบบเดิม: `GiveCandyCanes`, `PlazaGet/PlazaSet`, `SantaEventSchedule`
- **ระบบใหม่ (owner สั่ง)**: `ServerScriptService.Services.AdminServerOpsService` (`src/Server/Services/AdminServerOpsService.lua`) — `Broadcast` (กรองข้อความ, 200 ตัว, 1 ครั้ง/5 วิ, แบนเนอร์ทุกคน + แชทระบบ, ติ๊กส่งทุกเซิร์ฟผ่าน MessagingService) และ `RebootServer` (หน้ายืนยัน → นับถอยหลัง 10 วิ → `PigDataStore.SaveAll()` → soft shutdown ผ่านเซิร์ฟพัก reserved → กลับเซิร์ฟใหม่; ล็อกคนเข้าใหม่; Studio ข้ามการย้ายเซิร์ฟ); แบนเนอร์ผู้เล่น `UI.AdminAnnouncementUI` (`src/Client/UI/AdminAnnouncementUI.client.lua`); `PlayerService.addPlayer` ไม่โหลดฟาร์มระหว่างรีบูต
- **ยังปิดไว้ (ยังไม่มีระบบ)**: TP TO, BRING, KICK, BAN, FREEZE, Gems, Set Level, สวิตช์ Christmas Event (แสดงสถานะ), Server Boosters, FORCE SAVE ALL DATA
- **สำรองไว้**: `ServerStorage.Backups.AdminConsoleRedesign_2026-12-13`, `ServerStorage.Backups.AdminBroadcastReboot_2026-12-13`
- **ทดสอบแล้ว (Studio Play)**: ทุกแท็บเปิดได้ ไม่มี error ใหม่; คำสั่งเดิมทำงานผ่านหน้าใหม่; Broadcast (แบนเนอร์, กันส่งถี่, ยาวเกิน, ว่าง, ทุกเซิร์ฟ publish ได้); Reboot (ยืนยัน → นับถอยหลัง → เซฟ 1/1 → "Studio: skipped teleport" → ปลดล็อก)
- **ยังค้าง**: เทส Reboot/Broadcast ทุกเซิร์ฟ/JOIN บนเซิร์ฟจริงหลัง publish; ปุ่มที่ยังปิดรอ owner ตัดสินใจ; publish
- ⚠ เซิร์ฟ reserved ทุกตัวถูกถือเป็นเซิร์ฟพักรีบูต (ตอนนี้เกมไม่ได้ใช้ reserved ที่อื่น)

## 2026-12-13 — Admin Slots: ผู้เล่น 6 + ช่องแอดมิน 2 (Max 8) + แอดมินตามไปเซิร์ฟเวอร์ผู้เล่น (Studio TeamCreate, ยังไม่ publish)
ทุกจุดมี comment `[AdminSlots 2026-12-13]` — รายละเอียดเต็ม: `docs/HANDOFF_ADMIN_SLOTS_2026-12-13.md`
- **ขนาดเซิร์ฟเวอร์จริง** (Open Cloud): `serverSize = 8` ✓ ไม่ได้แก้; Server Fill Custom 6 ตั้งใน Creator Dashboard (API ไม่แสดง)
- **รวมไฟล์ซ้ำ**: เดิมมีรายชื่อแอดมิน + `isAdmin()` ซ้ำ 2 ที่ (`AdminCommandService`, `RewardsAndAdminService`) → ย้ายไปที่เดียว `ServerStorage.Modules.AdminConfig` (`src/ServerStorage/Modules/AdminConfig.lua`): `NORMAL_PLAYER_CAP=6`, `MAX_SERVER_SLOTS=8`, `ADMIN_USER_IDS`, `GROUP_ID/MIN_STAFF_RANK`, `IsAdmin()`, `Apply()` (ตั้ง attribute `IsAdmin`) — แอดมินเดิมยังเป็นแอดมินเหมือนเดิม, Studio = แอดมินเหมือนเดิม
- **Slot guard** รวมใน `ServerScriptService.Services.PlayerService` (ที่เดิมเตะคนที่ 7) ไม่สร้าง SlotGuard แยก: ผู้เล่นทั่วไปคนที่ 7+ หรือไม่มีแปลงว่าง → TeleportAsync ไปเซิร์ฟอื่น (Studio/ล้มเหลว → Kick "Server is full (6/6)..."); แอดมินเข้าคนที่ 7/8 ได้ ถ้าแปลงเต็มเป็น AdminSpectator (ไม่มีฟาร์ม ไม่โหลดเซฟ)
- **ใหม่** `ServerScriptService.Services.AdminJoinService` (`src/Server/Services/AdminJoinService.lua`): JoinPlayerServer + ติดตาม AFK (`LastActiveAt`) + 8/8 MessagingService `AdminMakeRoom_RaiseAPiggy` (เตะคน AFK นานสุด 1 คน แล้ว retry 1 ครั้ง)
- **สำหรับ GUI**: footer อ่าน `ReplicatedStorage.ServerSlots.StatusText` (+ NormalPlayers/AdminPlayers/TotalPlayers/NormalCap/MaxSlots); ปุ่ม Join → `Remotes.AdminPanelAction:InvokeServer("JoinPlayerServer", nil, "<Username/UserId>")` คืน `ok, message, {Status, Message, TargetUserId?, PlaceId?, JobId?}` — ไม่ได้แตะ `RewardsAndAdminUI`
- **สำรองไว้**: `ServerStorage.Backups.AdminSlots_2026-12-13` (PlayerService, RewardsAndAdminService, AdminCommandService)
- **ทดสอบแล้ว (Studio Play)**: ไม่มี error ใหม่; owner IsAdmin=true; StatusText "Players: 1/8 (1 Admin)"; DecideSlot ครบทุกกรณี (คนที่ 7 → Redirect, cap=0 → Redirect, แอดมินไม่มีแปลง → Spectate); JoinPlayerServer: ชื่อผิด → NotFound, กดซ้ำ → RateLimited, ตัวเอง → Invalid
- **ยังค้าง**: เทเลพอร์ต/redirect/make-room/AdminSpectator ต้องเทสบนเซิร์ฟจริงหลัง publish; GUI ปุ่ม Join + footer (เธรด Admin Console); publish
- **วิธีทำต่อ**: เพิ่มแอดมินแก้แค่ `AdminConfig.ADMIN_USER_IDS`; ถ้าย้อนกลับ ให้ copy สคริปต์จาก Backups กลับ แล้วลบ `AdminConfig`/`AdminJoinService`

## 2026-12-13 — สร้าง Developer Product ขยายคลัง 5 ตัว + ใส่ ID แล้ว (Studio, ยังไม่ publish)
owner กด "สร้างเลย" + เปิดสิทธิ์ developer-product:read/write ใน Assistant MCP Permissions → สร้างผ่าน Open Cloud (universe 10780225925) เช็คก่อนแล้วว่าไม่มีชื่อซ้ำ

| สินค้า | ราคา | Product ID |
|---|---|---|
| Storage Lv.2 (10 ช่อง) | 25 R$ | 3744976613 |
| Storage Lv.3 (15 ช่อง) | 49 R$ | 3744976741 |
| Storage Lv.4 (20 ช่อง) | 99 R$ | 3744976754 |
| Storage Lv.5 (25 ช่อง) | 199 R$ | 3744976762 |
| Storage Lv.6 (30 ช่อง) | 399 R$ | 3744976774 |

- ทั้ง 5 ตัว isForSale=true, ราคาคงที่ (ไม่เปิด managed pricing), ไอคอนเป็นค่าเริ่มต้นของ Roblox (เปลี่ยนได้ใน Creator Dashboard) — Developer Product ลบไม่ได้ ปิดขายได้อย่างเดียว
- ใส่ ID ที่ `ReplicatedStorage.Shared.Config.PigEconomyConfig.StorageUpgrades[n].DevProductId` (+ `src/Shared/Config/PigEconomyConfig.lua`)
- **ทดสอบ (Studio Play)**: เรียกโค้ด ProcessReceipt จริง (โคลนโมดูลชั่วคราว แล้วลบทิ้ง) ด้วยใบเสร็จจำลอง — ซื้อ Lv.2 ที่ Lv.1 → ขั้น 2 / ช่อง 10 ✓; ใบเสร็จเดิมส่งซ้ำ → ไม่ให้ซ้ำ ✓; ซื้อ Lv.2 อีกใบ (ไม่ใช่ขั้นถัดไป) → คืน 2,500 เหรียญ ✓; ซื้อ Lv.4 ตอนอยู่ Lv.2 → ไม่ข้ามขั้น คืน 50,000 เหรียญ ✓; ซื้อ Lv.3 → ขั้น 3 / 15 ช่อง ✓; product ไม่รู้จัก → NotProcessedYet ✓; console ไม่มี error ใหม่
- **ยังค้าง**: หน้าต่างซื้อจริงของ Roblox (PromptProductPurchase) เปิดจาก MCP ไม่ขึ้นใน Studio — ให้ owner ลองกดปุ่ม R$ ในแท็บคลังเองใน Studio Play (ซื้อทดสอบฟรี); publish

## 2026-12-13 — ขยายคลังเก็บหมู: ขึ้นราคาเหรียญ Lv.4-6 + ซื้อด้วย Robux ได้ทุกขั้น (Studio TeamCreate, ยังไม่ publish)
ทุกจุดมี comment `[StorageUpgrade 2026-12-13]`

| ขั้น | ช่อง | เหรียญ (เดิม → ใหม่) | Robux | เหรียญต่อ 1 R$ |
|---|---|---|---|---|
| Lv.2 | 10 | 2,500 (เท่าเดิม) | 25 R$ | 100 |
| Lv.3 | 15 | 10,000 (เท่าเดิม) | 49 R$ | ~204 |
| Lv.4 | 20 | 35,000 → **50,000** | 99 R$ | ~505 |
| Lv.5 | 25 | 100,000 → **200,000** | 199 R$ | ~1,005 |
| Lv.6 | 30 | 250,000 → **600,000** | 399 R$ | ~1,504 |

- **เหตุผลราคา Robux**: ในเกมยังไม่มีแพ็คเหรียญ (แท็บ COINS ในร้าน Robux ขึ้น "เร็วๆ นี้") จึงไม่มีอัตราเหรียญ/R$ ให้เทียบ → ใช้ราคามาตรฐาน Roblox (25/49/99/199/399) ให้ขั้นสูงได้เหรียญต่อ R$ มากขึ้น (คนเล่นนานเงินในเกมมากกว่า) และ 99 R$ เท่ากับโพชั่น Lv.4 ที่มีอยู่แล้ว
- **สิ่งที่เปลี่ยน**
  - `ReplicatedStorage.Shared.Config.PigEconomyConfig` → `src/Shared/Config/PigEconomyConfig.lua`: ราคาเหรียญใหม่ + `RobuxPrice` / `DevProductId` ต่อขั้น (ID รวมอยู่ในตารางนี้ที่เดียว)
  - `ServerScriptService.Services.RobuxShopService` → `src/Server/Services/RobuxShopService.lua`: ใน `ProcessReceipt` ตัวเดิม (ไม่มีตัวที่ 2) เพิ่มสินค้าคลัง — กันใบเสร็จซ้ำด้วย `Economy.Receipts` แบบเดียวกับโพชั่น Lv.4, ให้เฉพาะ "ขั้นถัดไป" เท่านั้น; ถ้าซื้อซ้อน/ไม่ใช่ขั้นถัดไป คืนเหรียญเท่าราคาเหรียญของขั้นนั้น (ไม่ให้เสีย Robux ฟรี), เซฟ `Economy.StorageLevel` + attribute `StorageCapacity`
  - `ServerScriptService.Services.LeaderboardService` (+ `src/`): บอร์ดรายสัปดาห์ "มูลค่าฟาร์ม" **ไม่นับหมูในคลัง** แล้ว; `LeaderboardConfig` แก้คำอธิบาย
  - `StarterPlayer...UI.GameHUD` (repo ไม่ได้เก็บทั้งไฟล์): แท็บคลังเก็บหมู มีปุ่มเหรียญ `ExpandStorage` + ปุ่มใหม่ `ExpandStorageRobux` ("99 R$") ข้างกัน, อ่านราคาจาก config; กดแล้ว `PromptProductPurchase` ถ้า ID ยังเป็น 0 ขึ้น toast "กำลังเตรียมเปิดขาย"; ซื้อสำเร็จ (attribute StorageCapacity เปลี่ยน) ขึ้น toast + รีเฟรชแท็บ
- **asset / product ID**: Developer Product ยัง**ไม่ได้สร้าง** (DevProductId = 0 ทุกขั้น) — สร้างแล้วลบไม่ได้ จึงรอ owner ยืนยัน
- **สำรองไว้**: `ServerStorage.Backups.StorageUpgrade_2026-12-13` (PigEconomyConfig, PigService, RobuxShopService, LeaderboardService, GameHUD)
- **ทดสอบแล้ว (Studio Play)**: ซื้อด้วยเหรียญ Lv3→4→5→6 หักจริง 50,000 / 200,000 / 600,000, ครั้งที่ 4 → MaxLevel; มูลค่าฟาร์ม 726,660 → เก็บหมู 1 ตัวเข้าคลังเหลือ 723,780 → นำออกกลับเป็น 726,660; หน้าคลังแสดง "ขยายคลัง (20) • 50,000" + "99 R$" กดแล้วขึ้น toast เตรียมเปิดขาย; console ไม่มี error ใหม่
- **ยังค้าง**: สร้าง Developer Product 5 ตัว (Storage Lv.2-Lv.6 ราคา 25/49/99/199/399) แล้วใส่ ID ใน `PigEconomyConfig.StorageUpgrades[n].DevProductId`; ทางซื้อ Robux จริงยังไม่ได้เทส (ต้องมี ID ก่อน แล้วใช้ test purchase ใน Studio); publish
- **วิธีทำต่อ**: Creator Dashboard → เกม → Monetization → Developer Products → Create 5 ตัวตามตาราง → ใส่ ID → Play ใน Studio กดปุ่ม R$ (Studio เป็นการซื้อทดสอบ ไม่เสีย Robux) → เช็คขั้นขึ้น + ใบเสร็จซ้ำไม่ให้ซ้ำ

## 2026-12-13 — 3 ระบบใหม่: ล็อกอิน 7 วัน / ลีดเดอร์บอร์ดรายสัปดาห์ / บอร์ดออร์เดอร์ NPC (Studio TeamCreate, ยังไม่ publish)
ทุกจุดใน Studio มี comment `[NewSystems 2026-12-13]` (ค้นด้วย script_grep `NewSystems 2026`) — ไม่แตะสูตรโรงงาน, ไม่แตะราคาโพชั่น/ยีน/อาหาร

- **สิ่งที่เปลี่ยน / ไฟล์**
  - ใหม่ `ReplicatedStorage.Shared.Config.NewSystemsConfig` → `src/Shared/Config/NewSystemsConfig.lua` (รางวัลล็อกอิน + ค่าออร์เดอร์ทั้งหมด ปรับตรงนี้ที่เดียว)
  - ใหม่ `ServerScriptService.Services.DailyLoginService` → `src/Server/Services/DailyLoginService.lua` (remote `DailyLoginAction` Get/Claim)
  - ใหม่ `ServerScriptService.Services.NPCOrderService` → `src/Server/Services/NPCOrderService.lua` (remote `NPCOrderAction` Get/Deliver/RefreshAll)
  - ใหม่ `StarterPlayer.StarterPlayerScripts.UI.NewSystemsUI` → `src/Client/UI/NewSystemsUI.client.lua` (ปุ่ม HUD "ล็อกอิน" + "ออร์เดอร์" ใต้แถวปุ่มซ้าย, popup ล็อกอินตอนเข้าเกม 8 วิ ถ้ายังไม่รับ, หน้าต่าง 7 ช่อง, หน้าต่างออร์เดอร์ 3 ช่อง + เลือกหมู)
  - แก้ `ServerScriptService.Services.LeaderboardService` → `src/Server/Services/LeaderboardService.lua` (บอร์ดรายสัปดาห์ 3 หมวด, รางวัลทางจดหมาย, บอร์ดในลานกลาง)
  - แก้ `ReplicatedStorage.Shared.Config.LeaderboardConfig` → `src/Shared/Config/LeaderboardConfig.lua` (WeeklyCategories, WeeklyRewards, WeeklyMaxEntries=50)
  - แก้ `ServerScriptService.Main` → `src/Server/Main.server.lua` (Start DailyLoginService + NPCOrderService)
  - แก้เป็นบล็อกเล็ก (โค้ดอยู่ใน `docs/PATCHES_NEW_SYSTEMS_2026-12-13.md`): `PigDataStore` (Economy.LoginStreak/Weekly/WeeklyRewardWeek/NPCOrders, `Store.Now/DayKey/WeekKey/Weekly`; **`Store.Daily` เปลี่ยนเป็นตัดวันเที่ยงคืนไทย** แทน UTC), `PigService.GrantAdultPig`, `FarmService` (ไลก์ +1 รายสัปดาห์), `FarmUpgradeAndFactoryService` (เหรียญโรงงานรายสัปดาห์ — สูตรเดิม), `GameHUD` (แถบแท็บรายสัปดาห์แถวที่ 2 + ป้ายรีเซ็ต/รางวัล + prompt บอร์ดลานกลาง)
- **กติกา**
  - ล็อกอิน: ตัดวัน 00:00 ไทย, ขาด 1 วันเริ่มวันที่ 1 ใหม่, ครบ 7 วนกลับวันที่ 1. D1 300 / D2 500 / D3 500 + I004×2 / D4 800 / D5 1,000 + I010×1 / D6 1,500 / D7 3,000 + I008×1 + หมู Rare โตแล้วสุ่ม (P011-P014) — ฟาร์มเต็มเข้าโกดัง, เพิ่มไม่ได้ส่งจดหมาย; ไอเทมเกิน stack ส่งจดหมาย
  - รายสัปดาห์: มูลค่าฟาร์ม (ราคาขายตลาดของหมูทุกตัว + เหรียญที่ใช้อัปเกรดฟาร์ม/โรงงาน), เหรียญโรงงานสัปดาห์นี้, ไลก์ฟาร์มสัปดาห์นี้. รีเซ็ตจันทร์ 00:00 ไทย. OrderedDataStore `Weekly_FarmValue_v1_W<week>` / `Weekly_FactoryCoins_v1_W<week>` / `Weekly_FarmLikes_v1_W<week>` (+`_Launch` ถ้า LaunchReset เปิด). HUD top 50 + อันดับตัวเอง, บอร์ดลานกลาง top 10. รางวัลสัปดาห์ก่อนส่งจดหมายตอนเข้าเกมครั้งแรก: ที่ 1 = 20,000 / 2-3 = 10,000 / 4-10 = 5,000 / 11-50 = 1,500 ต่อบอร์ด
  - ออร์เดอร์: 3 ช่อง, หมู Common/Uncommon (ระบุสายพันธุ์ หรือ "ตัวไหนก็ได้" 35%), 35-50 kg ทีละ 5. จ่ายเป็น**ไอเทมเท่านั้น** มูลค่า (ราคาร้าน) ≈ ราคาหมู × 3.0 × (kg/30)^1.5 จาก I004/I007/I008/I010/I011/I020-I023 ไม่เกิน 3 ชนิด (ไม่มีเหรียญ/CandyCane/Lv4/Robux). หมูต้องโตแล้ว, ไม่อยู่โกดัง/สำรวจ/ผสมพันธุ์, เลี้ยงมา ≥ 10 นาที, น้ำหนัก ≥ ที่สั่ง; ลบหมูแบบเดียวกับโรงงาน. ส่งแล้วช่องรอ 20 นาที, รีเฟรชทั้งหมดฟรีทุก 20 นาที, สูงสุด 15 ออร์เดอร์/วัน
- **ตำแหน่งในเกม**: `CommunityPlaza.WeeklyLeaderboardBoard` (-17, 3.46, -12) หันเข้ากลางลาน, prompt `WeeklyBoardPrompt` เปิดแท็บรายสัปดาห์; `CommunityPlaza.NPCOrderBoard` (12, 3.46, 3) ข้างลิลลี่, prompt `NPCOrderBoardPrompt`; ปุ่ม HUD `NewSystemsUI.LoginOrdersRow` (16, 0.42+230)
- **asset ID ที่ใช้** (ของเดิมในเกม): ล็อกอิน GameIcons.Daily 85614797465693, ออร์เดอร์ GameIcons.QuestScroll 97009565482712, รายสัปดาห์ 128362991878915 (ฟาร์ม) / 100206500686583 (โรงงาน) / 93480935521391 (ไลก์)
- **สำรองไว้**: `ServerStorage.Backups.NewSystems_2026-12-13` (PigDataStore, PigService, LeaderboardService, LeaderboardConfig, FarmService, FarmUpgradeAndFactoryService, GameHUD, Main — ปิด Disabled)
- **ทดสอบแล้ว (Studio Play, ข้อมูลในหน่วยความจำ)**
  - ล็อกอิน: popup ขึ้น; D1-D7 ได้ 300/500/500/800/1,000/1,500/3,000 ครบ, I004 +2, I010 +1, I008 +1, D7 ได้ P014 เข้าฟาร์ม (Adult 30 kg); ฟาร์มเต็ม 7/7 → P013 เข้าโกดัง; รับซ้ำ → AlreadyClaimed; วันที่ 8 วนเป็นวันที่ 1; ขาดวัน → เริ่มใหม่
  - รายสัปดาห์: ส่งหมูเข้าโรงงาน payout 4,273 → นับ FactoryCoins 4,273; HUD แท็บ "รายสัปดาห์ ยอดโรงงาน" อันดับ #1 คะแนน 4,273; บอร์ดลานกลางขึ้นชื่อ + footer นับถอยหลังวันจันทร์ถูก; รางวัลสัปดาห์ก่อน (ที่ 1 โรงงาน + ที่ 3 ไลก์) → จดหมาย 30,000 เหรียญ ข้อความถูก, รับซ้ำไม่ได้
  - ออร์เดอร์ตัวอย่าง: P001 40kg → I004×4 + I010×1 + I020×1 (มูลค่า 920) • Uncommon ตัวไหนก็ได้ 40kg → I007×1 + I010×2 + I020×5 (1,920) • P001 50kg → I008×1 + I022×1 (1,130) • P008 40kg → I004×3 + I007×7 + I020×2 (2,280) • P002 40kg → I007×2 + I010×1 + I011×2 (1,940)
  - ส่งหมู: หมูในโกดัง → InStorage, ผิดพันธุ์ → WrongBreed, 30kg → TooLight; หมู 42.5kg เลี้ยง 11 นาที → สำเร็จ ได้ไอเทมครบ หมูหาย; ช่องรอ 20 นาทีแล้วมีออร์เดอร์ใหม่; รีเฟรชซ้ำ → Cooldown; ครบ 15 → DailyCap; ข้ามวัน Done รีเซ็ต
  - UI: เปิดหน้าออร์เดอร์ 3 การ์ด + รางวัล + มูลค่า + นับถอยหลังได้; console ไม่มี error ใหม่
- **หมายเหตุ OrderedDataStore**: Studio มีสิทธิ์ API จึงเคยเขียนคะแนนทดสอบลง store จริงของสัปดาห์ W2971 (ฟาร์ม 698,040 / โรงงาน 4,273 / ไลก์ 0 ของบัญชีทดสอบ) — ลบออกแล้วด้วย RemoveAsync (store ใหม่ ยังไม่มีผู้เล่นอื่น) และแก้ให้ **Studio ใช้บอร์ดในหน่วยความจำเสมอ** (`getWeeklyStore` คืน nil เมื่อ isStudio) ในเกมจริงใช้ store ปกติ
- **ยังค้าง**
  - ยังไม่ publish (owner ต้อง publish เอง)
  - ไลก์รายสัปดาห์ยังไม่ได้กดทดสอบจริง (ClickDetector ยิงจากสคริปต์ไม่ได้) — โค้ดต่อจากจุดที่บวก FarmLikes เดิม
  - TooNew ยังไม่ได้แยกเทสเดี่ยว ๆ
  - รางวัลรายสัปดาห์ให้เฉพาะ "สัปดาห์ก่อนหน้า" ล่าสุด ถ้าหายไปหลายสัปดาห์จะไม่ได้ย้อนหลัง
  - บอร์ดลานกลางแสดง 10 อันดับ, HUD แสดง 50
  - `src/Client/UI/GameHUD.client.lua` ใน repo เก่ากว่า Studio — ส่วน weekly ของ GameHUD อยู่ใน docs/PATCHES_NEW_SYSTEMS_2026-12-13.md
  - การปรับราคาโพชั่น/ยีน/อาหาร ยังรอ owner ยืนยัน (ไม่ได้แก้)
- **วิธีทำต่อ**: ปรับตัวเลขที่ `NewSystemsConfig` (รางวัลล็อกอิน, ValueMult, kg, cooldown, DailyCap, ItemPool) และ `LeaderboardConfig.WeeklyRewards`; ทดสอบใน Studio ใช้ `PigDataStore.TestTimeOffset` (เฉพาะ Studio) เลื่อนวัน/สัปดาห์ และ `LeaderboardService._WeeklyMemory(week, catId)` ใส่คะแนนจำลอง

## 2026-12-13 — ป้ายราคาแพ็คโพชั่น Lv.4 ให้ตรงกับที่ Roblox เก็บจริง (Studio TeamCreate v555, ยังไม่ publish)
เจ้าของเลือก "179 / 285 R$ (ตามที่เก็บจริง)" → แก้แค่ป้ายใน config ไม่แตะ dev product และราคา Coin

| Item | ก่อน | หลัง |
|---|---|---|
| I014 แพ็ค 3 ขวด (dev product 3741585737 = 179 R$) | RobuxPrice 249, ประหยัด 48 R$ (16%), ~83 R$/ขวด | RobuxPrice **179**, ประหยัด 118 R$ (40%), ~60 R$/ขวด |
| I015 แพ็ค 5 ขวด (dev product 3741586043 = 285 R$) | RobuxPrice 389, ประหยัด 106 R$ (21%), ~78 R$/ขวด, ป้าย "เหมือนซื้อ 4 แถม 1" | RobuxPrice **285**, ประหยัด 210 R$ (42%), ~57 R$/ขวด, ป้าย "⭐ คุ้มสุด!" |

- ที่แก้: `ReplicatedStorage.Shared.Config.ItemRegistry` บรรทัด I014/I015 (RobuxPrice, SaveRobux, DiscountPct, PerBottleText, Badge I015, Desc/DescTH) — "ราคาเต็ม" ยังเป็น 297/495 (= 99 × 3 / × 5)
- ร้าน Robux (GameHUD แท็บ Potions) อ่าน `RobuxPrice` จาก config ไม่มีตัวเลขเขียนตายในสคริปต์
- สำรองไว้: `ServerStorage.Backups.PotionPackLabels_2026-12-13.ItemRegistry`
- ทดสอบ: require ItemRegistry ใหม่ผ่าน ค่าออกมา 179 / 285; ไม่ได้กด Play (Studio มีอีก session ใช้อยู่)

## 2026-12-13 — ปรับเศรษฐกิจตามที่ owner เลือก (Studio TeamCreate, ยังไม่ publish)
- **สิ่งที่เปลี่ยน** (ทุกจุดมี comment `[EconomyBalance 2026-12-13]`):
  - `ReplicatedStorage.Shared.Config.PigEconomyConfig`: ฟาร์ม L2 25,000 → **8,000**, โรงงาน L2 20,000 → **6,000** (L3+ เดิม; UI อ่านราคาจาก server `NextCost` ไม่มีเลขฝังใน UI)
  - `ReplicatedStorage.Shared.Config.AdventureConfig`: CooldownSeconds 15 → **300**, เพิ่ม `DailyLimit = 40`, Stage 4 RewardCoins 750 → **400**
  - `ServerScriptService.Services.AdventureService`: นับรอบ/วัน (UTC) ใน `PigDataStore.Daily`, ครบ 40 → error `AdventureDailyLimit`; หมูในโกดังไม่แสดงใน GetData และ Battle ตอบ `InStorage`
  - `ReplicatedStorage.Shared.Config.PigConfig`: เพิ่ม `AI.SleighShowCooldown = 90-120` วิ (P025 เท่านั้น; P023/P030 ยัง 45-75)
  - `ServerScriptService.Pigs.PigAI` (`src/Server/Pigs/PigAI.lua`): ใช้ SleighShowCooldown กับ SleighShow
  - `ServerScriptService.Services.SleighCoinService`: เหรียญ 100-500 → **30-120** (สัดส่วน 65/25/10% เดิม: 30-57 / 58-88 / 89-120), 7 → **3 เหรียญ/โชว์** (DROP_INTERVAL 1.2 → 3.0 + MAX_DROPS_PER_SHOW=3) ≈ 5-6k/ชม./ตัว
  - `ServerScriptService.Data.PigDataStore`: เพิ่มใน Economy (เซฟเก่าเริ่มค่าว่าง) `RedeemedCodes`, `Daily {Day, AdventureRuns, SocialCoins, Playtime}`, `SantaQuota {Round, Count}` + ฟังก์ชัน `Store.Daily(player)` (รีเซ็ตเมื่อเปลี่ยนวัน UTC)
  - `ServerScriptService.Services.RewardsAndAdminService`: โค้ดที่ใช้แล้วเซฟถาวร, รางวัลออนไลน์ที่รับแล้วเซฟต่อวัน UTC (เวลาออนไลน์ยังนับต่อเซิร์ฟเหมือนเดิม) → ย้ายเซิร์ฟรับซ้ำไม่ได้
  - `ServerScriptService.ChristmasEventServer` (`src/Server/Events/ChristmasEventServer.server.luau`): โควตา 20 ชิ้น/รอบ เซฟเป็น `{Round = floor(eventStartsAt/1800), Count}` → ย้ายเซิร์ฟในรอบเดียวกันไม่ได้โควตาใหม่
  - `ServerScriptService.Services.SocialService`: เพดานเหรียญจาก ช่วยให้อาหาร/รักษา/เชียร์ รวม **1,500/วัน** (UTC, เซฟใน Daily) เกินแล้วยังกดได้แต่ได้ 0 และตอบ `Capped`
  - `ReplicatedStorage.Shared.Config.Localization`: เพิ่ม `AdventureDailyLimit`, `InStorage`, `SocialDailyCapReached`
  - `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`src/Client/UI/GameHUD.client.lua`): toast ครบ 40 รอบ / ครบเพดานช่วยเพื่อน
- **ยกเลิกโดย owner**: เปลี่ยนสูตรโรงงาน (×1.25 / rarity) — ไม่ได้แตะ `FarmUpgradeAndFactoryService`
- **สิ่งที่สำรองไว้**: `ServerStorage.Backups.EconomyBalance_2026-12-13` (สคริปต์เดิม 12 ตัวที่แก้)
- **ทดสอบแล้ว** (เพลเทส Studio, ข้อมูลใน memory):
  - ราคา config: Farm L2 8000, Factory L2 6000, L3 150000/120000
  - Adventure: Stage 4 +400 ✔, กดซ้ำ `Cooldown:300` ✔, หมูโกดัง → `InStorage` ✔, GetData แสดง 6 ตัว (เดิม 13 รวมโกดัง), ตั้ง runs=40 → `AdventureDailyLimit` ✔, runs อยู่ครบหลัง Store.Close/Open
  - โค้ด WELCOME/HAPPYPIG: ครั้งแรก +500/+1000, ครั้งสอง `CodeAlreadyUsed` ✔, หลัง Close/Open ยังจำ ✔
  - ออนไลน์ 1 นาที: +200 แล้ว `ClaimedLbl` ✔, เซฟเป็น `Playtime={1}` หลัง Close/Open ✔
  - Santa: เก็บ 11 ชิ้น = 16 CC, เซฟ `SantaQuota = 998420:11` ตรงกับรอบปัจจุบัน ✔
  - P025: 1 โชว์ = 3 เหรียญ (79, 51, 55 = 185) ✔
  - Console: ไม่มี error สคริปต์ (มีแค่ TexturePack warning เดิม)
  - **ยังไม่ได้เพลเทส Social cap** (ต้องมีผู้เล่น 2 คน) — ตรวจจากโค้ดแล้ว
- **สิ่งที่ยังค้าง**:
  - ราคายา/ยีน/อาหาร (งานเพิ่ม) ยังไม่ได้แก้ — รอ owner ยืนยันตัวเลขเอง (ข้อเสนอใน `docs/HANDOFF_ECONOMY_AUDIT_2026-12-13.md`)
  - ลูป Legendary + ยาเร่งโต + โรงงาน ยังได้กำไร เพราะยกเลิกการแก้สูตรโรงงาน
  - ร้านแลก CandyCanes
  - owner ต้อง publish เอง
- **วิธีทำต่อ**: ถ้าจะย้อน ให้คัดลอก Source จาก `ServerStorage.Backups.EconomyBalance_2026-12-13` กลับ; เทส Social cap ด้วย Studio Test 2 Players

## 2026-12-13 — โพชั่นเร่งโต Lv.1–4 ตามสเปกเจ้าของ (Studio TeamCreate v554, ยังไม่ publish)
รายละเอียด: [docs/HANDOFF_GROW_POTIONS_2026-12-13.md](docs/HANDOFF_GROW_POTIONS_2026-12-13.md)

- **ค่าที่มีอยู่แล้วตรงสเปก** (ไม่ต้องแก้ตัวเลข): Lv.1 I004 −5 นาที 100 Coin, Lv.2 I007 −20 นาที 220 Coin, Lv.3 I008 −1 ชม. 380 Coin, Lv.4 I009 โตทันที 99 R$ (dev product 3739719274 ราคาจริง 99 R$)
- **สิ่งที่แก้**
  - `FarmUpgradeAndFactoryService` (GrowthPotion): หมูโตเต็มวัยแล้ว → ตอบ `AlreadyAdult` และไม่หักโพชั่น; หักโพชั่นไม่สำเร็จ → `NoPotion`
  - `RobuxShopService` ProcessReceipt: จำ `PurchaseId` ไว้ใน `Economy.Receipts` (ล่าสุด 100 ใบ) ใบเสร็จซ้ำไม่ให้ของซ้ำ
  - `PigInformationText`: ข้อความ `AlreadyAdult` (ไทย/อังกฤษ)
  - `ItemRegistry`: คำอธิบาย Lv.1–3 เป็น "ลดเวลาโตของน้องหมู 5 นาที / 20 นาที / 1 ชั่วโมง"
- **สำรองไว้**: `ServerStorage.Backups.GrowPotions_2026-12-13` (FarmUpgradeAndFactoryService, RobuxShopService, ItemRegistry)
- **ทดสอบแล้ว (Play)**: ซื้อ Lv.1/2/3 ด้วย Coin ได้ (หักเหรียญ 100/220/380); หมู P001 (โต 480 วิ) 42 วิ → Lv.1 → 347 วิ (Juvenile) → Lv.2 → 480 วิ Adult (ไม่เกินเพดาน); Lv.3 กับหมูที่โตแล้ว → AlreadyAdult โพชั่นไม่หาย; ไม่มี script error
- **ยังไม่ได้ทดสอบจริง**: Lv.3 ลด 3600 วิ บนหมูที่ยังไม่โต (ฟาร์มเต็ม เกิดหมูใหม่ไม่ได้) และ Lv.4 โตทันที — ใช้โค้ดเส้นเดียวกับที่ผ่าน/ไม่ได้แก้; การซื้อ Robux จริงทดสอบใน Studio ไม่ได้
- **ข้อสังเกต**: แพ็ค Lv.4 ×3 (I014) / ×5 (I015) ใน config เขียน 249/389 R$ แต่ dev product จริงบน Roblox ตั้งไว้ 179/285 R$ — ป้ายราคาในร้านไม่ตรงกับที่เก็บเงินจริง ต้องเลือกว่าจะใช้ราคาไหน

## 2026-12-13 — ตรวจระบบเศรษฐกิจ + เพลเทส (อ่านอย่างเดียว ไม่ได้แก้เกม)
- **สิ่งที่เปลี่ยน**: ไม่มี (ไม่ได้แก้สคริปต์ ไม่ได้ Save/Publish)
- **รายงานเต็ม**: `docs/HANDOFF_ECONOMY_AUDIT_2026-12-13.md`
- **พบช่องโหว่หลัก**: ยาเร่งโต flat 3600 วิ + หมู Legendary (กำไร ~38.7k ต่อรอบ ใช้เวลาไม่ถึงนาที), Adventure CD 15 วิ ไม่จำกัด (180k/ชม.), โค้ด/รางวัลออนไลน์/โควตา Santa เก็บใน memory (ย้ายเซิร์ฟรับซ้ำ), เลื่อน P025 ~70k/ชม.
- **การเลี้ยงปกติ**: 20-44 เหรียญ/นาที/ช่อง สมดุลดี; เริ่มเกม ≈ 6k/ชม.
- **ทดสอบแล้ว**: เพลเทส Studio ซื้อ/ขาย/โรงงาน/Adventure/เลื่อน P025/Santa, ไม่มี error สคริปต์
- **ค้าง**: owner เลือกข้อเสนอที่จะแก้ (ตารางหัวข้อ 5 ในรายงาน); ร้านแลก CandyCanes
- **ทำต่อ**: แก้ใน Studio ตามไฟล์:บรรทัดในรายงาน สำรองใน ServerStorage.Backups ก่อนแก้ แล้วเพลเทสวัดเงิน/ชม. ซ้ำ

## 2026-12-13 — CandyCanes เซฟลงข้อมูลผู้เล่น + แสดงใน HUD (Studio TeamCreate v528, ยังไม่ publish)
- **สิ่งที่เปลี่ยน**:
  - **`ServerScriptService.Data.PigDataStore`** (ไม่มีใน repo):
    - ตอนโหลดเพิ่ม `economy.CandyCanes`: ต้องเป็นจำนวนเต็ม 0..MaxCoins ไม่งั้นเป็น 0 (เซฟเก่าได้ 0)
    - ตั้ง player attribute `CandyCanes`
    - เซฟไปกับ Economy ที่มีอยู่ (autosave 45 วิ, ตอนออกเกม, BindToClose)
  - **`ServerScriptService.Services.EconomyService`** (ไม่มีใน repo): เพิ่ม `GetCandyCanes`, `AddCandyCanes(p,n)`, `RemoveCandyCanes(p,n)` (พร้อมใช้กับร้านแลกของภายหลัง)
  - **`ChristmasEventServer`**:
    - เก็บของ → `EconomyService.AddCandyCanes` ก่อน; ถ้าข้อมูลผู้เล่นยังไม่โหลด จะไม่เก็บ (ของยังอยู่ที่พื้น)
    - `leaderstats.CandyCanes` แสดงตาม attribute
  - **`GameHUD`**:
    - เพิ่มแถบ `CandyCanesPill` ใต้ Coins สไตล์เดียวกัน ไอคอนลูกกวาดใหม่ `rbxassetid://75388063341095`
    - ซ่อนปุ่ม + เพราะยังไม่มีร้าน
    - `rightStack` สูง 108 → 170
- **ไฟล์ใน repo**:
  - `src/Server/Events/ChristmasEventServer.server.luau`, `src/Client/UI/GameHUD.client.lua`
  - `assets/christmas/05_SantaSleighEvent/ui/CandyCaneIcon.png`, `HUD_CandyCanes.jpg`
- **สำรอง**: `ServerStorage.Backups.CandyCanesSave_2026-12-13` (PigDataStore, EconomyService, ChristmasEventServer, GameHUD ก่อนแก้)
- **ทดสอบแล้ว (Play)**:
  - เริ่มอีเว้นท์ → เดินไปเก็บของจริง: attribute/leaderstat 0 → 2
  - ใน Studio `PigDataStore` ใช้หน่วยความจำ (ทุก Play เริ่มจากสำเนาอ่านอย่างเดียว) จึงทดสอบเซฟด้วย `Store.Close` → `Store.Open` ในเซิร์ฟเดียวกัน: เพิ่ม 7 CandyCanes + 11 Coins → ปิด → เปิดใหม่ → candy=7, coins ตรง
  - HUD แสดง 7, ไม่มี error/warning
- **ค้าง**: ร้านแลก CandyCanes (ยังไม่มี); owner publish เอง

## 2026-12-13 — สกุลรางวัลอีเว้นท์ซานต้า: ใช้ CandyCanes
- Owner เลือก **CandyCanes**: ใช้ `leaderstats.CandyCanes` ตามที่มีอยู่แล้ว (ชั่วคราว ไม่ save, รีเซ็ตเมื่อออกเกม) ไม่ต่อ Coins
- ไม่ได้แก้โค้ดเกม: `ChristmasEventServer` ทำแบบนี้อยู่แล้ว (L124-127 สร้าง leaderstat, L214 `RewardGranted:Fire`)
- `RewardGranted` (BindableEvent) ยังเก็บไว้ ถ้าภายหลังอยากให้ CandyCanes ใช้แลกของหรือ save ข้ามเซิร์ฟ ให้ต่อที่นี่

## 2026-12-13 — Server Size 50 → 6
- เปลี่ยนผ่าน Open Cloud: `PATCH /cloud/v2/universes/10780225925/places/117448148254928?updateMask=serverSize` `{"serverSize":6}`
  - ตอบกลับ 200, serverSize = 6
  - มีผลทันทีกับเซิร์ฟใหม่ ไม่ต้อง publish
  - เซิร์ฟที่เปิดอยู่แล้วยังใช้ค่าเดิมจนกว่าจะปิด
- เหตุผล: แมพมีแปลงฟาร์ม 6 แปลง (`World...FarmPlots` มี 6 ลูก)
  - `PlayerService` เตะผู้เล่นคนที่ 7 ด้วยข้อความ "Server is full. All farm plots are occupied."
  - ตอนนี้ Roblox จะไม่ส่งคนที่ 7 เข้าเซิร์ฟที่เต็มแล้ว
- ไม่ได้แก้สคริปต์; ตรวจแล้วไม่พบโค้ดที่ต้องการผู้เล่นเกิน 6 คน (`FarmRegistry.FirstAvailable` ใช้แปลงที่ว่าง)
- ย้อนกลับ: `PATCH` เดิมด้วย `{"serverSize":50}` หรือ Studio > Game Settings > Places > Server Size

## 2026-12-13 — โหมดประหยัดแบต / ลดเอฟเฟกต์ ลดได้จริง + จำค่าการตั้งค่า (Studio TeamCreate v517, ยังไม่ publish)
- **ปัญหาเดิม**:
  - ปุ่มนี้ลดแค่ Rate ของอนุภาคที่มีอยู่ตอนกด (อนุภาคที่โหลดหรือสร้างทีหลังไม่ลด)
  - อนุภาคแบบ burst ที่ Rate 0 กลับถูกตั้งเป็น 1
  - ไม่ได้ปิดไฟ, เงา หรือ bloom
  - การตั้งค่าทุกอย่างรีเซ็ตทุกครั้งที่เข้าเกม
- **สิ่งที่ทำ**:
  - `StarterPlayerScripts.PerformanceModeClient` (ใหม่) ทำงานเมื่อ `SettingLowDetail` = true:
    - อนุภาคทุกตัวเหลือ 25% (รวมตัวที่ stream เข้ามา, ถูกสร้าง หรือถูกสคริปต์เปลี่ยน Rate ทีหลัง)
    - ปิด PointLight/SpotLight/SurfaceLight ทั้งหมด (Neon ยังเรือง)
    - Beam เหลือ 3 segments; ปิดคลื่นและแสงสะท้อนน้ำ
    - ปิดโหมดแล้วคืนค่าเดิมทุกอย่าง
  - `GameHUD`:
    - โหมดนี้บังคับปิด Global Shadows, Bloom และ Color Correction
    - เอาโค้ดลดอนุภาคแบบเดิมออก
    - แก้ข้อความใต้ปุ่มให้บอกว่าปิดอะไรบ้าง
    - โหลดและบันทึกการตั้งค่าทุกอย่าง
    - เข้าเกมครั้งแรกบนมือถือ ถ้า FPS < 30 จะเปิดโหมดนี้ให้อัตโนมัติ 1 ครั้งพร้อม toast
  - `ServerScriptService.PlayerSettingsService` (ใหม่): DataStore `PlayerSettings_v1` key `u_<UserId>`
    - ตรวจค่าด้วย whitelist, เขียนได้ไม่เกิน 1 ครั้งต่อ 8 วิ, เขียนตอนออกเกมและตอนปิดเซิร์ฟ
    - RemoteEvent `RS.Events.SaveSettings`
  - `PlazaTransformClient`: โหมดนี้ลดจำนวนประกาย burst เหลือ 30% และไฟต้นคริสต์มาสไม่เปิด
- **ไฟล์ใน repo**:
  - `src/Client/Systems/PerformanceModeClient.client.luau`, `src/Server/Systems/PlayerSettingsService.server.luau`
  - `src/Client/UI/GameHUD.client.lua` (patch เดียวกับใน Studio)
  - `src/Client/Events/PlazaTransformClient.client.luau`
- **หมายเหตุ**: `GameHUD` ใน Studio ใหม่กว่าใน repo (341k vs 323k ตัวอักษร) — ผม patch เฉพาะส่วนนี้ทั้งสองที่ ส่วนอื่นของ repo ยังไม่ sync
- **สำรอง**: `ServerStorage.Backups.BatterySaver_2026-12-13.GameHUD` (ก่อน patch); ก่อนหน้าคือ v516 / git b0f6f2e
- **ทดสอบแล้ว (Play)**:
  - ไฟติด 130 → 0, อนุภาครวม 164 → 41 /วิ, Beam 87 อันเหลือ 3 segments, คลื่นน้ำ 0.15 → 0; ปิดโหมดแล้วกลับ 130/164 ครบ
  - อนุภาคใหม่ 100 → 25; สคริปต์ตั้ง 200 → 50; ไฟที่สคริปต์สั่งเปิดยังปิดอยู่; ปิดโหมดแล้วกลับ 200/เปิด
  - บันทึก lowDetail แล้ว Play ใหม่: โหลดกลับมาเป็นโหมดประหยัด, เงา/bloom/cc ปิด, ไฟ 0, ไม่มี error
  - (หลังทดสอบได้รีเซ็ตค่าของบัญชี owner กลับเป็นปิดแล้ว)
- **ค้าง**: ยังไม่ได้วัด FPS บนมือถือจริง; owner publish เอง

## 2026-12-13 — ลานกลาง: อีเว้นท์จบแล้วกลับเป็นน้ำพุทันที (Studio TeamCreate v516, ยังไม่ publish)
- **สิ่งที่เปลี่ยน**: `PlazaTransformServer` ตอนนี้ให้ต้นไม้อยู่เฉพาะช่วง SantaEvent_State = Warning/Active
  - พอเข้า Cleanup (อีเว้นท์หมดเวลา หรือแอดมินสั่งหยุด) จะเปลี่ยนกลับเป็นน้ำพุทันที
  - เดิมต้องรอจบ Cleanup อีก 120 วิ
- **ไฟล์**: `src/Server/Events/PlazaTransformServer.server.luau` (ตาราง SANTA_ON)
- **สำรอง**: ก่อนแก้คือ v515 / git aaeab28
- **ทดสอบแล้ว (Play)**: SantaEventControl.StartNow → Active → plaza=true; พอเข้า Cleanup → plaza=false
  - ฝั่ง client: น้ำพุกลับที่ y 7.1, ต้นไม้ถูกเก็บใต้ดิน, น้ำเปิดครบ 13/13 emitters, ไม่มี error

## 2026-12-13 — ลานกลาง: น้ำพุ ↔ ต้นคริสต์มาส (Studio TeamCreate v515, ยังไม่ publish)
- **สิ่งที่ทำ**:
  - โมเดลใหม่จาก Blender: ต้นคริสต์มาสสูง 32 studs, ฝาวงแหวนหิน 8 ชิ้น, ของขวัญ 10, หมู 2, กองหิมะ 12, พวงม้านั่ง 4 ชุด
  - ระบบเปลี่ยนน้ำพุเป็นต้นไม้ 4 ขั้น (ต้นไม้ขึ้นราว 5.8 วิ / กลับเป็นน้ำพุ 5.0 วิ) มี VFX 4 แบบและ SFX 5 เสียง
  - ผูกกับอีเว้นท์ซานต้า 30 นาที (แก้ไขภายหลัง: กลับเป็นน้ำพุเมื่อเข้า Cleanup)
- **ตำแหน่ง**: `Workspace.PlazaEventSystem`, `RS.Events.PlazaTransformEvent`, `RS.VFX/SFX.PlazaTransition`, `SSS.PlazaTransformServer`(+`PlazaTransformService`), `SPS.PlazaTransformClient`
  - repo: `src/Server/Events/PlazaTransform*.luau`, `src/Client/Events/PlazaTransformClient.client.luau`, `assets/christmas/06_PlazaTransform/`
- **Asset ID**: tree 92874280695801 · ring 93732217605318 · props 135925111574057 · scripts 85777124907797
- **สำรอง**: ไม่ได้แก้ของเดิมใน Edit (น้ำพุยังอยู่ที่เดิม อ้างผ่าน ObjectValue); โน้ตกับ raw import อยู่ที่ `ServerStorage.Backups.PlazaTransformInstall_2026-12-13`; ก่อนหน้านี้คือ v511 / git 736f942
- **ทดสอบแล้ว**: Play ไป-กลับหลายรอบ ไม่มี error, ตำแหน่งและสเกลไม่เพี้ยน, ดันผู้เล่นออกไป 16 studs, collision ถูกต้อง, ภาพ 01–05
- **ทดสอบเอง**: ติ๊ก `TestChristmasMode` ที่ `PlazaTransformServer` ตอน Play หรือพิมพ์ `/plaza on|off` (แอดมิน)
- **ค้าง**: owner publish เอง; วิดีโอจาก video_capture ออกมาดำ เลยมีแค่ภาพนิ่ง
- รายละเอียดเต็มและ setup checklist อยู่ที่ `docs/HANDOFF_PLAZA_TRANSFORM_2026-12-13.md`

## 2026-12-13 — อีเว้นท์ซานต้า: เอฟเฟคลากเลื่อนติดตัว + สวยขึ้น, หิมะตกหนัก (Studio TeamCreate v511, ยังไม่ publish)
- **สาเหตุเอฟเฟคห่าง**: Attachment ของ Trail/ประกายถูกตั้ง `WorldPosition` ก่อน parent เลยไปอยู่ห่างลากเลื่อน ~67 studs
- **สิ่งที่เปลี่ยน**
  - `ReplicatedStorage.EventAssets.SantaSleigh`: ลบ TrailA/TrailB/DustA/GoldTrail เดิม แล้วใส่ใหม่ (ทุกชิ้นมี attribute `XmasFX`)
    - `RunnerTrail-1/1`: ริบบิ้นทองจากท้ายแท่นเลื่อนทั้งสองข้าง
    - `MagicTrail`: แถบแสงกว้างทอง-ชมพู-ฟ้าด้านหลัง
    - `Stardust`: ประกายดาวหมุน 80/วิ
    - `Glitter`: ประกายรอบตัวลากเลื่อน
    - `HoofSparks` + `DeerTrail`: ประกายและริบบิ้นทองที่เท้ากวาง
    - ตะเกียงสว่างขึ้น (Range 24)
  - `ChristmasEventClient`: หิมะตามกล้อง 2 ชั้น (ไกล 450/วิ บนพื้นที่ 220x220, ใกล้ 140/วิ) เกล็ดขาวนุ่ม; emitter หิมะเดิมในฉาก Rate 250
    - เดิมหิมะอยู่ที่จุด (0,0,0) ไม่ตามกล้อง
  - `ChristmasEventServer`: ลำแสงของดรอปบางลง (Width 0.9→0.15) และโปร่งขึ้น ไม่บังจอเวลายืนใกล้
- **สำรองไว้**: git commit `f2a3c94` / TeamCreate v510 (ก่อนแก้)
- **ทดสอบแล้ว (Play)**: ภาพ `renders/roblox/07_Sleigh_Trail_Sparkles.jpg` (หางแสงติดท้ายแท่นเลื่อน), `08_Plaza_HeavySnow.jpg` (หิมะหนักที่ลาน); ไม่มี script error

## 2026-12-13 — อีเว้นท์ซานต้า: การ์ดเวลาบนสุดกลางจอ + เดินชนเก็บของ (Studio TeamCreate v510, ยังไม่ publish)
- **สิ่งที่เปลี่ยน**
  - `StarterPlayerScripts.ChristmasEventClient`: การ์ดเวลาอยู่ชิดขอบบนสุดกลางจอ (`IgnoreGuiInset = true`, y = 6) และวาดทับ HUD/แผงเควสต์ของเกม (`DisplayOrder = 50`); แบนเนอร์เตือนย้ายมาที่ y = 108
  - `ServerScriptService.ChristmasEventServer`: เอา ProximityPrompt (ปุ่ม E) ออกจากของดรอป เก็บด้วยการเดินชน hitbox 6x6x6 อย่างเดียว (ยังเช็คระยะ ≤15 และโควตา 20 บน server เหมือนเดิม)
  - สำเนาใน repo: `src/Client/Events/ChristmasEventClient.client.luau`, `src/Server/Events/ChristmasEventServer.server.luau`
- **สำรองไว้**: เวอร์ชันก่อนหน้าอยู่ใน git commit `f05f3da` และ TeamCreate v509
- **ทดสอบแล้ว (Play)**: ของดรอปไม่มี ProximityPrompt (0 ชิ้น); ใช้ `Humanoid:MoveTo` เดินไปหาของ 3 ชิ้น → เก็บได้ครบ 3 (0 → 3/20); การ์ดอยู่บนสุดกลางจอและไม่ถูกแผงเควสต์บัง (ภาพ `assets/christmas/05_SantaSleighEvent/renders/roblox/06_TimerCard_TopCentre_WalkPickup.jpg`)
- **ยังค้าง**: เหมือนหัวข้อด้านล่าง (สกุลรางวัล, เสียง, publish)

## 2026-12-13 — อีเว้นท์รถลากซานต้าเล่นได้จริงในเกม (Studio TeamCreate v509, ยังไม่ publish)
รายละเอียดเต็ม: หัวข้อ "ติดตั้งในเกม" ใน [docs/HANDOFF_SANTA_SLEIGH_EVENT_2026-12-13.md](docs/HANDOFF_SANTA_SLEIGH_EVENT_2026-12-13.md) · ภาพ: `assets/christmas/05_SantaSleighEvent/renders/roblox/`

- **สิ่งที่เปลี่ยน (เพิ่มใหม่ทั้งหมด ไม่ได้แก้สคริปต์เดิม)**
  - `ReplicatedStorage.EventAssets.SantaSleigh` (ลากเลื่อน x7 ยาว 36 studs, กวางมีกระดูก, ตะเกียง Neon + PointLight, Trail ทอง, ประกายดาว) · `EventAssets.DropItems.GiftBox` (Reward 2) / `CandyCane` (Reward 1)
  - ป้าย `...CommunityPlaza.EventPlaza.SantaSleighEventBoard` อยู่ขอบลานฝั่งทางไป spawn หันเข้าน้ำพุ (จุด marker `EventNoticeBoard` เดิมมีแผงขายของตั้งอยู่ เลยย้าย)
  - `Workspace.SleighWaypoints` Point1–12 (วงรอบลาน รัศมี ~140, สูง ~75) · `Workspace.EventSpawnZone` (ลานกลมรัศมี 36)
  - `ReplicatedStorage.Remotes.EventStateChanged`, `ItemCollectedVFX`
  - `ServerScriptService.ChristmasEventServer` · `StarterPlayerScripts.ChristmasEventClient` · `StarterPlayerScripts.EventBoardDisplay` (สำเนา: `src/Server/Events/`, `src/Client/Events/`)
- **การทำงาน**: ทุก 30 นาที (xx:00/xx:30 UTC) → เตือน 60 วิ → บิน 3 นาที (ดรอปทุก 2.5 วิ, สูงสุด 80 ชิ้น, เก็บได้ 20 ชิ้น/คน/รอบ) → เก็บกวาด 2 นาที · แอดมินเปิดทันทีได้จากการ์ด F2 / `/santaevent [วินาที]`
- **รางวัล (ผู้ใช้เลือก CandyCanes แล้ว 2026-12-13)**: ตอนนี้ให้ `leaderstats.CandyCanes` (ไม่ save) + ยิง `ChristmasEventServer.RewardGranted(player, amount)` — ถ้าจะจ่ายเป็น Coins ให้ต่อ BindableEvent นี้กับ `EconomyService.AddCoins`
- **Asset ID**: SantaSleigh_Assembly 137409803869936 · Reindeer_Rigged 104709346136432 · Santa_Rigged 94313558036565 · GiftBox 106414823875695 · CandyCane 134892203758188 · EventBoard 88069317497635 · ตัวติดตั้งสคริปต์ 135302353714996 / 105430539062808 / 85982988461163
- **สำรองไว้**: `ServerStorage.Backups.SantaEventInstall_2026-12-13` (สำเนา marker + RawImports ของทุกโมเดล) — ย้อนกลับ = ลบของใหม่ตามรายการข้างบน
- **ทดสอบแล้ว (Play)**: ลากเลื่อนบินเอียงตามโค้ง (−25°…−7°), ของตกถึงพื้นพอดี (ก้น = จุดชนพื้น), เดินชนเก็บได้, ครบ 20 แล้วเก็บต่อไม่ได้, ระยะ >15 ไม่ให้เก็บ, ตอนจบท้องฟ้า/แสงกลับเป็นค่าของ DayNightService และของหายหมด, สถานะ Warning → Active จากการตั้งเวลา, ไม่มี script error
- **ยังค้าง**: เลือกสกุลรางวัล, เสียง (`EventAssets.Sounds` JingleBells/HoHoHo/Collect ยังไม่มี), Santa ในลากเลื่อนเป็นท่านิ่ง (ไม่โบกมือ), publish ให้ผู้ใช้กดเอง

## 2026-12-13 — คำสั่งแอดมิน "เปิดอีเวนต์เลื่อนซานต้าทันที" (Studio TeamCreate, ยังไม่ publish)
รายละเอียด: หัวข้อ "คำสั่งแอดมิน" ใน [docs/HANDOFF_SANTA_SLEIGH_EVENT_2026-12-13.md](docs/HANDOFF_SANTA_SLEIGH_EVENT_2026-12-13.md)

- **สิ่งที่เปลี่ยน**
  - ใหม่: `ServerScriptService.Services.SantaEventControl` (StartNow / Stop / ScheduleIn; ตั้ง attribute `SantaEvent_*` บน ReplicatedStorage + ยิง `ServerStorage.SantaEventSignals.StartRequested/StopRequested`)
  - `AdminCommandService`: คำสั่งแชต `/santaevent [วินาที]` (เปิดทันที, ค่าเริ่ม 180 วิ), `/santaevent stop`, `/santaevent in <นาที> [วินาที]` (alias `/xmasevent`, `!santa`)
  - `RewardsAndAdminService`: action `SantaEventStart` / `SantaEventStop`
  - `RewardsAndAdminUI` (แผงแอดมิน F2 / `/admin` แท็บ Quick): การ์ด "เปิดอีเวนต์เลื่อนซานต้าทันที" (3 นาที) + "ปิดอีเวนต์เลื่อนซานต้า"
- **สำรองไว้**: `ServerStorage.Backups.SantaEventAdmin_2026-12-13` (AdminCommandService, RewardsAndAdminService, RewardsAndAdminUI ก่อนแก้)
- **ทดสอบแล้ว (Play)**: ปุ่ม/remote เปิด 60 วิ → Active=true เหลือ 59 วิ, ปิด → false; แชต `/santaevent 45`, `in 2` (NextStart 118 วิ), `stop` (ปิด + ยกเลิกรอบที่ตั้งไว้); แผงแอดมินแสดงการ์ดซานต้า 2 ใบ
- **ข้อควรรู้**: ตอนนี้คำสั่งเปลี่ยนแค่ "สถานะอีเวนต์" (ป้ายนับเวลาอ่านได้) — ตัวเลื่อนบิน/ดรอปของยังไม่อยู่ในเกม ต้องให้สคริปต์ server อีเวนต์ (commit `b93e0c5`) ฟัง `SantaEventSignals.StartRequested`; คำสั่งแชตในระบบเดิมถูกจับ 2 ครั้ง (TextChatCommand + Chatted) — กับคำสั่งนี้ไม่มีผลเสีย

## 2026-12-13 — ป้ายบอกเวลาอีเวนต์เลื่อนซานต้า (EventBoard + นาฬิกา) ใน Blender + สคริปต์แสดงเวลา (ยังไม่ลง Roblox)
รายละเอียด: หัวข้อ "ป้ายบอกเวลาอีเวนต์" ใน [docs/HANDOFF_SANTA_SLEIGH_EVENT_2026-12-13.md](docs/HANDOFF_SANTA_SLEIGH_EVENT_2026-12-13.md)

- **สิ่งที่เปลี่ยน**: เพิ่มป้ายประกาศสไตล์คริสต์มาส: เสาลายลูกกวาด, กระดานดำ, ป้ายหัวเรื่อง, นาฬิกาทองด้านบน, พวงฮอลลี่, กระดิ่ง, กล่องของขวัญ (6,112 tris, 3.16×0.79×3.43 ม. ≈ 11.3×2.8×12.3 studs) + `EventBoardDisplay.client.luau` (นับถอยหลัง/เวลารอบถัดไปบนจอ, หมุนเข็มนาฬิกาตามเวลาเครื่อง)
- **ตำแหน่ง**: `D:\ModelPigHappyPigFarm\ChristmasSleighEvent\` (scripts `xmas_board*.py`, `exports\EventBoard.fbx`) · repo `assets/christmas/05_SantaSleighEvent/{scripts,renders,roblox}` · ในเกมตั้งใจวางที่ `EventPlaza.EventNoticeBoard`
- **Asset ID**: ยังไม่มี · **สำรอง**: ไม่ต้อง (ของใหม่) · **ทดสอบแล้ว**: เรนเดอร์ 4 มุม + ภาพตัวอย่างข้อความ, export FBX แล้ว import กลับเช็กชื่อ + `Col` · ยังไม่ได้รันสคริปต์ใน Studio
- **ยังค้าง**: import/ติดตั้งใน Studio, ให้สคริปต์ server ของอีเวนต์ (commit `b93e0c5`) ตั้ง attribute `SantaEvent_Active / SantaEvent_NextStart / SantaEvent_EndsAt` บน ReplicatedStorage

## 2026-12-13 — Christmas Sleigh Event: โมเดล Santa / กวางน้อย / ลากเลื่อน + ของดรอป สร้างใหม่ใน Blender ที่เปิดอยู่ (ยังไม่ลง Roblox)
รายละเอียด: [docs/HANDOFF_SANTA_SLEIGH_EVENT_2026-12-13.md](docs/HANDOFF_SANTA_SLEIGH_EVENT_2026-12-13.md) · ไฟล์ใน repo: `assets/christmas/05_SantaSleighEvent/`

- **สิ่งที่เปลี่ยน**: เขียน `xmas_build.py` ใหม่ทั้งหมด (เมตร, vertex color `Col` + material เดียว) สร้าง Santa (5,396 tris, `SantaRig`, `Santa_SitWave` 2 วิ), Reindeer (4,638 tris, `ReindeerRig`, `Reindeer_FlyRun` 1 วิ), Sleigh 6 ชิ้น (รวม 7,474 tris), `DropItem_GiftBox`, `DropItem_CandyCane`, ชุดบิน `SantaSleigh_Assembly`
- **ตำแหน่ง**: `D:\ModelPigHappyPigFarm\ChristmasSleighEvent\` (`ChristmasSleighEvent.blend`, `exports\*.fbx` 6 ไฟล์, `renders\`) — .blend/.fbx ไม่ขึ้น git
- **Asset ID**: ยังไม่มี (ยังไม่อัปโหลด)
- **สำรองไว้**: draft เดิมไม่ได้เก็บ (ยังไม่เคยใช้งาน/ทดสอบ ถูกเขียนทับตามสั่ง)
- **ทดสอบแล้ว**: tris ผ่านงบ, turnaround/contact sheet ตรวจด้วยตา (แก้แผงหน้าลากเลื่อน), export 6 FBX แล้ว import กลับเช็กชื่อ object/bone/`Col`/take อนิเมชัน
- **ยังค้าง**: อัปโหลด/ติดตั้งใน Studio; สคริปต์ Luau อีเวนต์ (commit `b93e0c5` จาก cloud session) จะเพิ่มแยกต่างหาก
- **วิธีทำต่อ**: รัน `xmas_build.py` → `xmas_render.py` → `xmas_export.py` ผ่าน `blender_live.py` (ดู hand-off เต็ม)

## 2026-12-13 — ลบโบนัสนินจาเก่าออกจาก P021 + เลิกขาย "อาหารหมูพื้นฐาน" (I001) ในร้าน (Studio TeamCreate v501, ยังไม่ publish)
รายละเอียด: [docs/HANDOFF_P021_NINJA_FOOD_2026-12-13.md](docs/HANDOFF_P021_NINJA_FOOD_2026-12-13.md)

- **สิ่งที่เปลี่ยน**
  - `ReplicatedStorage.Shared.Modules.PigStats` (ComputePower): ลบ `if pig.BreedId == "P021" then power *= NinjaCritBonus` → P021 โตเต็มวัย พลัง 162 → 116
  - `ReplicatedStorage.Shared.Config.AdventureConfig`: `NinjaCritBonus` เหลือไว้แต่ไม่มีใครใช้แล้ว (แก้คอมเมนต์)
  - `ReplicatedStorage.Shared.Config.ItemRegistry` I001: เพิ่ม `ForSale=false` → ไม่โชว์ในร้านลิลี่ และ server ปฏิเสธ `BuyItem I001` ("Invalid")
- **ไม่ได้ลบ I001 ทั้งหมด** เพราะยังผูกกับ: โค้ด `WELCOME` (×3), รางวัลออนไลน์ 5 นาที (×3), ดรอปด่านผจญภัย 1, ปุ่ม Admin GiveItem และ `PigCareConfig.RiceBran.LegacyItemIds` (ของที่มีอยู่นับเป็นรำข้าว ใช้ให้อาหารได้ตามเดิม)
- **ไม่พบ** `IsNinja` ใน AdventureService/CoopBossService แล้ว (โบนัสเหลือจุดเดียวที่ PigStats)
- **สำรองไว้**: `ServerStorage.Backups.P021NinjaFood_2026-12-13` (PigStats, AdventureConfig, ItemRegistry, Localization)
- **ทดสอบแล้ว (Play)**: ร้านหน้า Items 1–3 ไม่มีการ์ดอาหารหมูพื้นฐาน, ซื้อ I001 ผ่าน remote = Invalid, ให้อาหารผักกาดสดที่ Farm 1 = `FeedStarted:FreshCabbage:5`, ไม่มี script error ของเกม
- **ภาพ**: `docs/screenshots/shop_2026-12-13/`
- **ยังค้าง**: ข้อความนินจาอื่นที่ไม่กระทบเกมเพลย์ (Localization `NinjaHogTag`/`GameSubtitle`/`Tip2`/`GachaSubtitle`, NPCConfig คำทักทาย) ยังพูดถึง Ninja Hog — ถ้าต้องการให้แก้ข้อความด้วยบอกได้; รางวัล WELCOME/ออนไลน์ยังแจก I001 (ใช้ได้เป็นรำข้าว) ถ้าอยากเปลี่ยนเป็น I016 ก็แก้ RewardsConfig
- **วิธีย้อนกลับ**: คัดลอก Source จากโฟลเดอร์สำรองกลับไปที่สคริปต์เดิม

## 2026-12-09 — นำหมู Celestial Star Princess ลงเกมเป็น **P021** (Studio TeamCreate v490, ยังไม่ publish)
รายละเอียดเต็ม: หัวข้อ "รอบ 3" ใน [docs/HANDOFF_P027_CELESTIALSTARPRINCESS_2026-12-09.md](docs/HANDOFF_P027_CELESTIALSTARPRINCESS_2026-12-09.md) (ทำใน Blender ในชื่อ P027)

- **P021 เดิม**
  - เป็น Ninja Hog ซึ่งถูกเอาออกจาก registry ไปแล้วและไม่มีโมเดลเหลือ
  - โค้ดโบนัสนินจาเก่าที่อ้าง P021 ยังอยู่ (+40% พลังผจญภัย, `IsNinja`) **รอผู้ใช้ตัดสินใจ**
- **สิ่งที่เปลี่ยน**
  - template ใหม่ `ServerStorage.AssetTemplates.Pigs.Special.P021_CelestialStarPrincess`
    - ริก 20 bone, ท่าฟาร์ม 6 ท่า
    - 10 MeshPart พร้อม PBR / Neon / Glass
    - PointLight + ParticleEmitter 3 ตัว
  - `PigBreedRegistry`: P021 tier **Special** ★5, BasePower 80, BodyScale 1.5
  - `ImportedPigSkin`: aura หมุนทุกเฟรม (วง 4 วง, ดาว, วงเวทย์บนพื้น) ปิดได้ด้วย `PigSpecialEffects=false`
  - `PigAnimationController`: เพิ่ม P021 ในเงื่อนไข Walk/Run
  - `FarmUpgradeAndFactoryService`: ไม่ใส่อนุภาคนินจาให้ P021
  - `Localization`: ชื่อ tier Special ไม่มี "(Ninja)" แล้ว
- **ตำแหน่งในเกม**
  - หมูเกิดในแปลงฟาร์มของผู้เล่น (ทดสอบที่ `Workspace.World.FarmPlots.Farm 1`)
  - ตอนนี้ได้จาก Admin panel เท่านั้น
- **Asset ID**
  - ริก 128604321029624
  - AnimSaves 128396405015282
  - texture 16 ไฟล์ + sprite 5 ไฟล์ (ตารางอยู่ใน hand-off เต็ม)
- **สำรองไว้**: `ServerStorage.Backups.P021Install_2026-12-09` (สคริปต์ต้นฉบับ 5 ตัว)
- **ทดสอบแล้ว**
  - Play: GivePig → ClaimAll → GrowAllAdult แล้วหมูเกิด
  - เดินได้ หลับได้, aura หมุน, ไม่มี script error
  - client ~157 fps
  - ภาพอยู่ที่ `assets/pigs/CelestialStarPrincess/renders/roblox/`
- **ค้าง**
  - ตัดสินใจเรื่องโบนัสนินจา
  - publish (ผู้ใช้กดเอง)
  - ท่าโชว์ + เสียง
  - ไอคอน/ราคา/ช่องทางได้รับในเกม
- **ทำต่อ**: pipeline `scripts/p021_roblox.py` → `p021_animsaves_rbxm.py` → อัปโหลด → `roblox/install_p021_template.lua`

## 2026-12-09 — P027 รอบ 2: เอฟเฟคแสง + Aura ตามภาพ concept ใหม่ + Roblox VFX kit (รอผู้ใช้ดู)
รายละเอียดเต็ม: หัวข้อ "รอบ 2" ใน [docs/HANDOFF_P027_CELESTIALSTARPRINCESS_2026-12-09.md](docs/HANDOFF_P027_CELESTIALSTARPRINCESS_2026-12-09.md)

- **สิ่งที่เปลี่ยน**
  - ดีไซน์
    - หูทั้ง 2 ข้างพับไปข้างหน้าแล้วห้อยลง
    - มงกุฎอยู่กลางหัว
    - หางขดใหญ่ มองเห็นชัด
    - ชมพูในหูขอบเนียน
    - กำไลใน game ไม่เรืองแสงเกินแล้ว
  - Aura ใหม่ตามภาพ
    - วงโคจรทอง 3 วง + วงลาเวนเดอร์ 1 วง
    - ดาวเคราะห์คริสตัลมีดาว/เกลียวทองข้างใน
    - ละอองดาวตามวง, กลุ่มดาว 4 กลุ่ม, ดาวตก
    - glow อุ่นรอบตัว + ไฟทองเต้น, วงแสงบนพื้น
    - bloom แรงขึ้น
  - Roblox VFX kit (ยังไม่ import)
    - mesh วง / ดาวเคราะห์ / ดาว / กลุ่มดาว / หางดาวตก / วงพื้น (ทุกชิ้นต่ำกว่า 1,200 tris)
    - sprite 7 ไฟล์ (ประกาย, ดาว, ละออง, flipbook 4x4, trail, decal วงเวทย์, glow)
    - สคริปต์แผน `roblox/P027_AuraController.lua` (PointLight + ParticleEmitter 3 ตัว + หมุนวงฝั่ง client)
  - render ใหม่ทั้งหมด + reference sheet + วิดีโอ loop
  - game re-bake: Body 14,991 / Glow 5,050 / Tiara 7,372 / Collar 13,994 / Cuffs 6,000 tris
- **ตำแหน่ง**
  - ต้นฉบับ: `D:\ModelPigHappyPigFarm\P027_CelestialStarPrincess\` (VFX kit อยู่ที่ `export\roblox_vfx\`)
  - repo: `assets/pigs/CelestialStarPrincess/` (renders, sheets, videos, scripts, `roblox/`, `export/roblox_vfx/textures/`)
  - **ยังไม่ได้ import เข้า Studio**
- **Asset ID**: ยังไม่มี (sprite ยังไม่อัปโหลด, `TEX` ในสคริปต์ยังเป็น 0)
- **สำรองไว้**
  - ผลงานรอบ 1 อยู่ที่ `P027_CelestialStarPrincess\backup\round1_2026-12-09\`
  - ใน git ดูได้ที่ commit `1e1968c`
- **ทดสอบแล้ว**
  - build ใหม่จาก scene ว่าง
  - render Cycles 8 ภาพ ตรวจด้วยตาแล้ว
  - bake game ใหม่ + render ตรวจ
  - export VFX kit สำเร็จ
  - ยังไม่ได้ทดสอบใน Roblox
- **ค้าง**
  - รอผู้ใช้อนุมัติ
  - อัปโหลด sprite + ใส่ asset id
  - ติดตั้ง VFX ใน Studio
  - ริก/แอนิเมชัน
  - tier Special
  - glow รอบตัวทำให้ผิวขุ่นเล็กน้อย ปรับได้ใน `rim_glow_mat()`
- **ทำต่อ**: ดูแผนติดตั้ง Roblox (instance tree, ตาราง emitter, ค่าแสง) ใน hand-off เต็ม

## 2026-12-09 — หมูใหม่ P027 Celestial Star Princess Pig (Blender, รอผู้ใช้ดู render)
รายละเอียดเต็ม: [docs/HANDOFF_P027_CELESTIALSTARPRINCESS_2026-12-09.md](docs/HANDOFF_P027_CELESTIALSTARPRINCESS_2026-12-09.md)

- **สิ่งที่เปลี่ยน**
  - สร้างหมู Special ตัวใหม่ **P027** (P027–P029 ว่าง) ด้วยสคริปต์ Blender ทั้งหมด
  - ตัวหมู: ผิวกาแล็กซี่ + ละอองดาวทอง, เส้นกลุ่มดาวเรืองแสง, ดาวหน้าผาก
  - เครื่องประดับ: มงกุฎดาวคริสตัล + สร้อยมุก, ปกลูกไม้ + จี้พระจันทร์, กำไลกีบทองลายดาว
  - VFX aura แยก collection (`P027_VFX_Aura`) เปิด/ปิดได้: วงโคจร 3 วง, ดาวเคราะห์คริสตัล, ดาวลอย, ละอองดาว, ดาวตก, วงเวทย์บนพื้น — วนลูป 5 วิ
  - Game version 5 mesh, bake texture แล้ว
    - Body 14,991 tris / Glow 5,050 / Tiara 7,532 / Collar 13,994 / Cuffs 6,000
    - export FBX + GLB ที่ `D:\ModelPigHappyPigFarm\P027_CelestialStarPrincess\export\`
- **ตำแหน่ง**
  - ต้นฉบับ: `D:\ModelPigHappyPigFarm\P027_CelestialStarPrincess\`
  - repo: `assets/pigs/CelestialStarPrincess/` (scripts, renders, sheets, textures, video; ไม่มี .blend/.fbx/.glb ตาม .gitignore)
  - **ยังไม่ได้ import เข้า Roblox Studio** (ผู้ใช้ขอดู render ก่อน)
- **Asset ID**: ยังไม่มี (ยังไม่อัปโหลด)
- **สำรองไว้**: ไม่ได้แก้ไฟล์เดิมใด ๆ, .blend สร้างใหม่ได้จากสคริปต์
- **ทดสอบแล้ว**
  - build จาก scene ว่างสำเร็จ
  - render พรีวิว 3 รอบ แล้วแก้สี / แสง / หู / มงกุฎ / VFX
  - render จริง Cycles 8 ภาพ + reference sheet + วิดีโอ loop
  - render game mesh ตรวจ bake แล้ว (แก้ทองที่ bake ออกมาดำ)
- **ค้าง**
  - รอผู้ใช้อนุมัติดีไซน์
  - ยังไม่มีริก/แอนิเมชันเกม
  - ยังไม่ตัดสินใจ tier "Special" ใน `PigBreedRegistry`
  - ยังไม่ได้ทำ installer Roblox
- **ทำต่อ**: ดูคำสั่งในหัวข้อ "วิธีทำต่อ" ของ hand-off เต็ม

## 2026-12-09 — เสียง + VFX ตอนโชว์ของหมู Limited (P023 / P025 / P030)
รายละเอียดเต็ม (asset ID ทุกเสียง, เวลาแต่ละจังหวะ): [docs/HANDOFF_LIMITED_PIGS_FX_SFX_2026-12-09.md](docs/HANDOFF_LIMITED_PIGS_FX_SFX_2026-12-09.md)

- **สิ่งที่เปลี่ยน**
  - ใหม่ `Shared.Config.PigShowFXConfig`: config กลางแยกตาม BreedId (เสียง / VFX / เวลา) คอมเมนต์ภาษาไทย
  - ใหม่ `Shared.Modules.PigShowFX`: ตัวเล่นฝั่ง client
    - ยิงเสียงหรือ VFX ตามชื่อคลิป + เวลาในคลิป
    - เสียงวนพร้อมเฟด
    - สร้าง Sound ไว้ล่วงหน้า เสียงจึงไม่ดีเลย์
  - `ImportedPigSkin`: เพิ่ม `ShowFX.Step` ต่อท้าย step ของ Sleigh / Tiger V1, V2 / คีย์เฟรมทั่วไป และ `ShowFX.Reset` ใน `Skin.Reset` (ไม่ได้ลบโค้ดเดิม)
  - **P023**
    - VFX ใหม่: วงแหวนพลังงาน, ประกายไฟแผงเกราะ, ไฟเรืองแสงแกนกลาง, แสงวาบตอนแปลงเสร็จ, ไฟจุดเครื่อง + ควันท้ายเจ็ต, ฝุ่น + คลื่นกระแทกตอนลงจอด
    - เสียง: เซอร์โว, ชาร์จพลัง, ล็อกเกราะ, จุดเครื่อง, เครื่องเจ็ตวน, บูสต์, ลงจอด
  - **P030**: เสียงคำราม (Tiger Roars 11) + เสียงครางต่ำ และเสียงแปลงร่างทั้งสองทาง ตรงกับจังหวะแสงวาบ SwapToTiger/SwapToPig
  - **P025**: เสียงกระดิ่งวิเศษตอนแปลงร่าง, ลมวูบ, กระดิ่งเลื่อนวนระหว่างบิน, แตะพื้น (VFX เดิมครบแล้ว)
  - สวิตช์ใหม่ `Workspace.PigShowSounds = false` ปิดเสียงโชว์ / `PigSpecialEffects = false` ปิด VFX ใหม่ด้วย
  - export ลง repo
    - `src/Shared/Config/PigShowFXConfig.lua`
    - `src/Shared/Modules/PigShowFX.lua`
    - `src/Shared/Modules/ImportedPigSkin.lua`
- **Asset ID เสียง (โหลดได้ทุกตัว)**
  - 9118981164, 9118377325, 9120732643, 9113469138, 9119414209, 82496091617037, 9114376837
  - 9118201688, 9120048710, 9126100173
  - 9119447936, 9119448154, 9113840530, 9113840624, 9114826038
- **สำรองไว้**: `ServerStorage.Backups.LimitedFX_2026-12-09` (ImportedPigSkin ก่อนแก้)
- **ทดสอบแล้ว (Play)**
  - โคลน template ทั้ง 3 ตัวแล้วเล่นโชว์ตามเวลาจริงบน client: เสียงทุกจังหวะเล่นตรงเวลา IsLoaded=true และ VFX P023 ถูกสร้างครบ
  - หลัง Reset ไม่มีเสียงค้าง
  - P025 ตัวจริงใน Farm 1 ได้ pool เสียงครบ
  - console ไม่มี error ใหม่
- **ค้าง**
  - ยังไม่ได้ฟังด้วยหูและดู VFX ด้วยตา (screenshot ติดหน้าโหลด) ควรเปิด Play แล้วปรับความดัง/ขนาดใน config
  - P023/P030 ตัวจริงในฟาร์มยังไม่ได้ทดสอบ
  - **ยังไม่ได้ Save/Publish place**

## 2026-12-09 — แก้ P025 (Sleigh Pig) ไม่ยอมกินอาหาร
รายละเอียดเต็ม: [docs/HANDOFF_FEEDING_QUEUE_2026-12-08.md](docs/HANDOFF_FEEDING_QUEUE_2026-12-08.md) (หัวข้อ "แก้ P025 ไม่กินอาหาร")

- **สาเหตุ**
  - `PigAI.Move` เช็กชนด้วย Spherecast ที่ขยายตามขนาดหมู
  - P025 ใหญ่ ×2.8 ทรงกลมจึงกว้าง ~3.4 stud และชน `SM_FoodWaterStation_Mesh` ก่อนถึงจุดกิน
  - หมูจึงยืนนิ่ง (MoveSpeed 0) ครบ 20 วิ แล้วถูกข้ามคิว (SeekTimeout) ผลที่เห็นคือ Done:4/6, 5/6
  - rig P025 (และ P030) ไม่มีคลิป Eat ต่อให้ได้กินก็แค่ยืน Pig_Idle
- **สิ่งที่เปลี่ยน**
  - `PigAI`
    - ช่วงท้ายของ care route (≤ 3.5 × ขนาดหมู) ใช้ทรงกลมเช็กชนขนาดไม่เกิน ×1.2
    - ห้ามเริ่มโชว์ Sleigh/AeroJet/Tiger ระหว่าง FeedHold (RequestAction / RequestAeroPet)
    - ทิ้ง SleepAfterAeroJet / AeroJetAfterWake ระหว่างคิว
  - `FeedingManager`: ตอนเทอาหาร และตอนหมูตัวหน้ากำลัง Seeking ถ้ามี action/โชว์ค้างอยู่จะยกเลิก (หมูกลับเป็นร่างหมู)
  - `PigCareService.Pet`: ลูบหมูที่อยู่ในคิวกินไม่ได้ (CareBusy)
  - `ImportedPigSkin`: เพิ่ม `applyEatPose` ท่าก้มหัว + เคี้ยวแบบ procedural ให้ rig ที่ไม่มีคลิป Eat (P025 Sleigh, P026/P030 Tiger) ใช้เฉพาะตอนเป็นร่างหมู
  - export สคริปต์ลง repo: `src/Server/Pigs/PigAI.lua`, `src/Server/Pigs/PigCareService.lua`, `src/Shared/Modules/ImportedPigSkin.lua`, `src/Server/Feeding/FeedingManager.lua`
- **สำรองไว้**: `ServerStorage.Backups.FeedingP025Fix_2026-12-09` (PigAI, FeedingManager, ImportedPigSkin, PigCareService ก่อนแก้)
- **ทดสอบแล้ว (Play ใน Studio)**
  - ก่อนแก้ (คอก 6 ตัว): Done:4/6, 5/6 และ P025 ค้างห่างราง ~5 stud
  - หลังแก้ P025 ตัวเดียว: RiceBran 3 รอบ ได้ Done:1/1 ทุกรอบ น้ำหนัก +1.5 kg ทุกรอบ (0.5 × 3 Limited)
  - หลังแก้ P025 ตัวเดียว: SweetCorn ได้ +6 kg
  - หลังแก้ P025 + P001 ×3: ได้ Done:4/4 สองรอบ ทั้งรอบที่ P025 ได้คิวแรกและคิวสุดท้าย
  - ท่ากิน: จมูก P025 ลดจาก 2.56 เหลือ 1.19 stud เหนือ root ระหว่าง Eating
  - console ไม่มี error ใหม่
- **ค้าง**
  - ยังไม่ได้ดูท่าก้มหัวด้วยตา (screenshot ติดหน้าโหลด) วัดได้แค่ตัวเลขตำแหน่ง bone
  - P023/P030 ไม่ได้ทดสอบใน Play เพราะไม่มีในคอกทดสอบ แต่โค้ดแก้ครอบคลุม (ขนาด ×2 / ×1.65)
  - P024/P026 ไม่อยู่ใน PigBreedRegistry
  - ยังไม่ได้ทดสอบกรณีโชว์กำลังเล่นอยู่ตอนเทอาหาร
  - **ยังไม่ได้ Save/Publish place**

## 2026-12-08 — ระบบให้อาหารหมูแบบเข้าคิว + อาหาร 10 ชนิด + ร้านลิลี่ + ท่าเทแยกตามอาหาร
รายละเอียดเต็ม: [docs/HANDOFF_FEEDING_QUEUE_2026-12-08.md](docs/HANDOFF_FEEDING_QUEUE_2026-12-08.md)

- **สิ่งที่เปลี่ยน**
  - ใหม่: `FeedingManager` (คิวให้อาหาร), `FoodPieces` (โมเดลชิ้นอาหาร)
  - แก้ server: PigCareService, PigProgression, PigDataStore, PigAI
  - แก้ config: PigCareConfig (FoodMenu / FoodVisual), ItemRegistry (I016–I025), PigGrowthConfig
  - แก้ UI: PigCareHUD (หน้าเลือกอาหาร + ท่าเท), GameHUD (กระเป๋า), PigMarketUI (ร้านลิลี่)
- **ตำแหน่งในเกม**
  - `Farm N.FarmObstacles.FoodAndWaterStation` มี `EatingSpot` / `QueueSpot` / `FoodPile`
  - attribute ของราง: IsFeeding / FoodRemaining / FoodTotal / FeedFoodId
- **Asset ID ไอคอนถุงอาหาร** (I016→I025):
  - 116612092545322, 81562672055198, 98195224758212, 139748583687476, 123364437032485
  - 129383148853807, 74605278816729, 103685868576906, 108462796442675, 93874074628701
  - ไฟล์ PNG อยู่ใน `assets/ui/food_icons/`
- **สำรองไว้**: `ServerStorage.Backups.Feeding_2026-12-08` (สำรองก่อนแก้ทุกสคริปต์)
- **ทดสอบแล้ว**
  - ซื้อของที่ร้านลิลี่แล้วหักเหรียญถูก
  - หักถุง N ถุงตามจำนวนหมูในคอก
  - กันเทเมื่ออาหารไม่พอ (NotEnoughFood)
  - ล็อกรางระหว่างหมูกิน (FeedingBusy)
  - คิวกินทีละตัว และปลดล็อกเมื่อกินครบ
  - น้ำหนักเพิ่มตามตัวคูณความหายาก
  - ป้าย +kg เหนือหัวหมู
  - น้ำหนักแรกเกิดสุ่ม 0.8–1.2 kg
- **ค้าง**
  - กรณีเหรียญไม่พอยังไม่ได้ทดสอบ
  - ภาพท่าเทยังถ่ายไม่ครบ 10 แบบ
  - ไอคอนใหม่โหลดได้แล้ว (เช็กด้วย ContentProvider) แต่ยังไม่ได้ดูภาพใน Play
  - กรณีหมูนอน/อาบน้ำ/ถูกขายระหว่างคิว ยังไม่ได้ทดสอบแยก
  - **ยังไม่ได้ Save/Publish place**
- **ทำต่อ**
  - เปิด Play แล้วเช็กไอคอน
  - ทดสอบเหรียญไม่พอ ด้วยผู้เล่นที่เหรียญน้อย
  - ปรับสมดุลอัตราหิว/ราคา
  - publish ตามรอบของทีม
