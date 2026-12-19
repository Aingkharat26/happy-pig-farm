# HANDOFF — ระบบหาของป่า + วาร์ปโซน + ร้านรับซื้อของป่า (ก้อนที่ 1) — 2026-12-19 `[Forage 2026-12-19]`

อ้างอิงเอกสาร owner: "เอกสารออกแบบระบบหาของป่า ทำอาหาร และเศรษฐกิจฟาร์ม" + "สูตรอาหารเซ็ตแรก 30 เมนู" (F001–F030)
แผน 4 ก้อน: **(1) ของป่า + ร้านรับซื้อ ← รอบนี้** → (2) ครัว + Bond → (3) ออร์เดอร์ชาวบ้าน + ผลผลิตหมู → (4) ตกแต่งฟาร์ม + กระปุก

## สรุปการตัดสินใจ
- **แมพ**: ไม่แยก Place — 4 โซนเป็น "เกาะลอยฟ้า" ในแมพเดิม (`workspace.World.ForageZones`) วาร์ปพร้อม **คัตซีนบิน** (owner อยากให้มีหน้าโหลดแบบบินไป) ไม่ย้ายเซิร์ฟ
- **คัตซีน**: owner จะส่งรูปใหม่ทั้งหมด (ไม่ใช้เรือเหาะของ Expeditions) → ตอนนี้เป็นภาพชั่วคราว (ฟ้าไล่สี + เมฆ + บอลลูนบล็อก) ใส่รูปจริงที่ `ForageConfig.Warp.Cutscene` (VehicleImage / BackgroundImage / CloudImage / ZoneArt)
- **ไอคอน**: owner สั่ง "ไม่ต้องเจนเอง เดี๋ยวส่งรูปให้" → ทุกช่องไอคอนว่างไว้ (`ForageConfig.Icons`, `MaterialRegistry.ING_*.Icon`) ระหว่างนี้ UI แสดงข้อความแทน **ไม่มี emoji**
- **กระเป๋า**: ใช้ระบบเดิม — ING_* ลงทะเบียนใน `MaterialRegistry` → เซฟใน `Economy.Materials`, ได้ของผ่าน `InventoryService.AddMaterial`, โชว์ในแท็บ "วัตถุดิบ" ของกระเป๋า (GameHUD) — ไม่สร้างกระเป๋าใหม่
- **ID ไม่ชน**: repo ไม่มี `ING_*` หรือ `F001–F030` มาก่อน (ไอเทม = I0xx, วัตถุดิบสำรวจ = M101–M120)
- **ปลดล็อกโซนตามเลเวลฟาร์ม** (เพิ่มเอง กันได้ของ Legend ตั้งแต่เริ่มเกม, ปรับได้ที่ `Zones[i].UnlockFarmLevel`): ทุ่งหญ้า Lv1 / ป่าสน Lv5 / ลำธาร Lv10 / เนินเพลิง Lv18
- **หมูติดตาม**: เลือกหมูโตเต็มวัย 1 ตัวในหน้าเลือกโซน → โมเดลจำลองเดินตามในโซน (หมูตัวจริงยังอยู่ในฟาร์ม ไม่กระทบ PigAI/care) → `HasCompanionPig` โอกาส +1 ชิ้น 20%, ขึ้น "!" เมื่อเข้าใกล้จุดวิบวับ

## ไฟล์ / ตำแหน่งใน Studio
| repo | Studio |
|---|---|
| `src/Shared/Config/ForageConfig.lua` (ใหม่) | `ReplicatedStorage.Shared.Config.ForageConfig` |
| `src/Shared/Config/MaterialRegistry.lua` (+16 ING_*) | `ReplicatedStorage.Shared.Config.MaterialRegistry` |
| `src/Shared/Config/FarmLevelConfig.lua` (+source `Forage`) | `ReplicatedStorage.Shared.Config.FarmLevelConfig` |
| `src/Server/Services/ForagingService.lua` (ใหม่) | `ServerScriptService.Services.ForagingService` |
| `src/Server/World/BuildForageZones.lua` (ใหม่) | `ServerScriptService.World.BuildForageZones` (ModuleScript, รันใน Command Bar) |
| `src/Server/Main.server.lua` (+1 บรรทัด Start) | `ServerScriptService.Main` |
| `src/Client/UI/ForageUI.client.lua` (ใหม่) | `StarterPlayer.StarterPlayerScripts.UI.ForageUI` |
| `src/Client/UI/GameHUD.client.lua` (แท็บวัตถุดิบโชว์ ING_*) | `StarterPlayer.StarterPlayerScripts.UI.GameHUD` |

Remotes (server สร้างเอง): `ReplicatedStorage.Remotes.ForageAction` (RemoteFunction: GetState / Warp(zoneId, companionPigId|false) / Return / Sell(id, qty) / SellAll), `ForageEvent` (RemoteEvent: Collected / Sparkle / SparkleGone / Warped / Hot)

โลก: `require(game.ServerScriptService.World.BuildForageZones).All()` → `workspace.World.ForageZones` = Meadow, PineForest, CrystalCreek, EmberPeak (เกาะละ 9–10 จุดเก็บ tag `ForageNode`) + `Hub` (ป้าย "ออกหาของป่า" `ForageWarpPrompt` + ร้านรับซื้อ `ForageShopPrompt`, วางข้าง CommunityPlaza ตาม `Builder.HubOffset`)

## ตัวเลขหลัก (ForageConfig)
- คูลดาวน์ต่อจุด/ผู้เล่น: 60 / 90 / 120 / 180 วิ, กดค้าง 1.2 วิ, ระยะ 12
- ตารางของ 9 แบบ (BerryBush, CarrotPatch, FallenHive, MushroomLog, TreeRoot, WaterPlant, DewCrystal, GlowBush, MysticFlower) ของแรร์ 5–10%
- จุดวิบวับ: ทุก 300–600 วิ สุ่ม 2–3 จุด อยู่ 150 วิ, x3 หรือ 35% การันตีของแรร์ 1 ชิ้น, คนแรกที่เก็บได้
- ราคารับซื้อ (ต่อชิ้น): โซน1 25–35 (เบอร์รีทอง 180), โซน2 60–70 (ทรัฟเฟิล 300), โซน3 150 (น้ำค้าง 450), โซน4 350–400 (ฟีนิกซ์ 1,000); แป้ง/นม (ร้านฟาร์ม ก้อน 2) ขาย 10/12 ไม่ถูกรวมใน "ขายทั้งหมด"
- Hot Item: สุ่มจากเลขชั่วโมง (`ForageConfig.HotFor`) ตรงกันทุกเซิร์ฟ x1.50–2.00
- EXP ฟาร์ม: เก็บ +2 (วิบวับ +6) นับเพดานรายวันเดิม

## สิ่งที่สำรองไว้
- ก่อนแก้ใน Studio: `ServerStorage.Backups.Forage_2026-12-19` (MaterialRegistry, FarmLevelConfig, Main, GameHUD, HudLayoutGuard — Disabled)

## ผลติดตั้ง Studio (2026-12-19, TeamCreate **v888**)
- สร้าง: `ForageConfig`, `ForagingService`, `World.BuildForageZones`, `UI.ForageUI`; แก้: MaterialRegistry (+16 ING_*), FarmLevelConfig (+Forage), Main (+ForagingService.Start), GameHUD (matOrder), HudLayoutGuard
- รัน `BuildForageZones.All()` แล้ว → `workspace.World.ForageZones` 4 เกาะ + Hub, 37 จุดเก็บ (tag `ForageNode`), 638 parts
- สคริปต์ใน Studio ตรงกับ repo ทุกไฟล์ (เช็ค hash แล้ว)
- แก้ระหว่างติดตั้ง (ตรวจกับ API จริง):
  - `homeCFrame` ใช้ `rec.FarmModel` (FarmRegistry ไม่มี field Model)
  - ชื่อหมูใช้ `breed.DisplayNameTH / DisplayName`
  - ขายใช้ `InventoryService.RemoveMaterial` (คืน boolean) ตรง ๆ
  - Hub: ใช้แค่ yaw ของ CommunityPlaza (pivot เอียง) + `HubOffset = (52,0,-40)` วางบนลานหญ้า ไม่ชนต้นไม้/อาคาร
  - HudLayoutGuard: ลงทะเบียน `ZoneModal`/`ShopModal` (ซ่อน HUD ตอนเปิด) + `HudButton` เป็น chrome
  - ปุ่ม HUD "หาของป่า": มือถือวางซ้ายวิดเจ็ตเลเวลฟาร์ม (ไม่ทับปุ่มกระโดด), คอมวางใต้วิดเจ็ต
  - ปุ่มเลือกหมูอ่านง่ายขึ้น (เอา stroke ออกตอนไม่ได้เลือก)

## สิ่งที่ทดสอบแล้ว (Play Mode, ไม่มี Script Error ใน Console)
- ปุ่ม HUD → หน้าต่างโซน 4 โซน + เลือกหมูไปด้วย
- วาร์ป Meadow: คัตซีนบอลลูนชั่วคราวเล่น → ลงเกาะ, `ForageZone=Meadow`, หมูเดินตาม
- กด E ค้างที่ BerryBush: "+2 เบอร์รีแดง", EXP ฟาร์ม +2, จุดเก็บซ่อน+นับถอยหลัง, ของเข้ากระเป๋าแท็บวัตถุดิบ
- โซนล็อก (EmberPeak / CrystalCreek ที่ฟาร์ม Lv8) → Locked
- ปุ่ม "กลับฟาร์ม" → กลับบ้าน, เคลียร์โซน+หมู
- ร้านรับซื้อที่ลาน (E): แบนเนอร์ Hot Item x1.5 + นับถอยหลัง, ขาย 1 ชิ้น +25 coins, "ขายทั้งหมด" ถูกต้อง
- ป้ายวาร์ปที่ลาน (E) เปิดหน้าต่างโซน
- วิบวับ: highlight + ป้าย "วิบวับ x3!" แสดงถูก (ยังไม่ได้เทส loot x3 จริงขณะรัน)
- มือถือ (iPhone 14 sim 749x388): หน้าต่างพอดีจอ, ปุ่มไม่ทับกัน

## สิ่งที่ยังค้าง
- **รูปจาก owner**: ไอคอนวัตถุดิบ 16 ชิ้น + ไอคอน UI (`ForageConfig.Icons`: Forage, ReturnHome, SellShop, Hot, Sparkle, Alert, Companion, Lock, Timer, Zone_* x4) + ภาพคัตซีน → อัปโหลด (Studio MCP `upload_image`) แล้วใส่ id
- โมเดลเกาะ/จุดเก็บเป็นบล็อก placeholder — แทนที่ได้ทั้ง Model ขอแค่คง tag `ForageNode` + attributes `NodeType/Cooldown/NodeId/ZoneId`
- ก้อน 2: หม้อต้ม (`CookingService` + `RecipeConfig` F001–F030), ร้านแป้ง/นม, `KitchenReturnPoint` (ปุ่มกลับฟาร์มจะวาร์ปไปหน้าหม้อเองถ้ามี part ชื่อนี้ในฟาร์ม)
- owner Publish เอง

## วิธีทำต่อ
- ปรับตำแหน่งเกาะ: แก้ `ForageConfig.Zones[i].Center` แล้วรัน `BuildForageZones.All()` ใหม่ (ลบ/สร้างใหม่ทั้งโซน)
- ปรับตำแหน่งป้าย/ร้าน: `BuildForageZones.HubOffset` แล้ว `BuildForageZones.Hub(workspace.World.ForageZones)`
- ใส่รูปคัตซีน: `ForageConfig.Warp.Cutscene.VehicleImage = "rbxassetid://..."` ฯลฯ (ถ้ามี VehicleImage บอลลูนชั่วคราวจะซ่อนเอง)
- `InventoryService.RemoveMaterial` ถ้าไม่มี ForagingService จะลบจาก `Economy.Materials` ตรง ๆ แล้วเรียก Sync/SyncPlayer/PushSnapshot/Publish ตัวที่มี

## ไอคอนรูปของ owner: วัตถุดิบ 16 + เมนูอาหาร 30 (2026-12-19, Studio TeamCreate **v904**) `[Forage 2026-12-19]`
- **ที่มา**: รูปของ owner 6 ชีต (Gemini_Generated_Image (20)-(25), 2688x1512) **ไม่ได้วาด/เจนใหม่** ตัดพื้นหลังออกอย่างเดียว ไม่มี emoji
  - เก็บต้นฉบับไว้ที่ `assets/ui/forage_2026-12-19/owner_sheets/` (20→ingredients_1, 21→ingredients_2, 24→foods_F001_F008, 25→foods_F009_F016, 22→foods_F017_F023, 23→foods_F024_F030) ตรวจด้วยตาแล้วว่าตรงกับรายการ
- **เครื่องมือ**: `tools/cut_forage_owner_icons.py` → PNG 512x512 โปร่งใส `assets/ui/forage_2026-12-19/ingredients/ING_*.png` + `foods/F001..F030.png` แล้ว `tools/pixelfix_alpha_bleed.py` ทั้งหมด (กันขอบดำ) ก่อนอัปโหลด
  - ชีตพื้นขาว: ตัดพื้นขาวที่ต่อกับขอบภาพ
  - ชีตพื้นดำ (อาหาร): ควัน/แสงเรืองเป็น "แสงทับพื้นมืด" → ทำเป็นโปร่งแสง (ไม่เหลือกล่องดำ/เงาดำรอบควัน); ตัวชามหินสีเข้มที่สีเท่าพื้นหลังเติมทึบจากเส้นขอบดำด้านล่างของวัตถุ; มีค่าปรับรายรูปใน `LOWER_FRAC_OVERRIDE` / `DIM_FULL` / `DARK_NEAR_OFF` ถ้ารูปไหนเพี้ยนแก้ตรงนั้นแล้วรันใหม่
  - ภาพรวมบนพื้นครีม: `docs/screenshots/forage_icons_2026-12-19/icons_contact_sheet.png`
- **อัปโหลด**: Studio MCP `upload_image` (เสิร์ฟผ่าน `python -m http.server`) → `assets/ui/forage_2026-12-19/asset_ids.json`
- **ติดตั้ง (Studio + repo ตรงกัน เช็ค hash แล้ว)**:
  - `ReplicatedStorage.Shared.Config.MaterialRegistry` (`src/Shared/Config/MaterialRegistry.lua`): `Icon` ของ ING_* 16 ตัว
  - ใหม่ `ReplicatedStorage.Shared.Config.ForageIconIds` (`src/Shared/Config/ForageIconIds.lua`): `{ Ingredients = ING_* x16, Foods = F001..F030 }` — Foods สำหรับก้อน 2 (หม้อต้ม / RecipeConfig) ยังไม่มีระบบเรียกใช้
  - สำรอง: `ServerStorage.Backups.ForageIcons_2026-12-19.MaterialRegistry` (ModuleScript ใน ServerStorage ไม่รัน)
  - ไม่ได้แตะ ForageConfig Zones/LootTables / ForagingService (อีกเธรดกำลังแก้แมพ)

### Asset ID วัตถุดิบ
| Id | Asset |
|---|---|
| ING_FLOUR | `rbxassetid://101231147867068` |
| ING_MILK | `rbxassetid://117875871443988` |
| ING_WILD_BERRY | `rbxassetid://110284798406327` |
| ING_WILD_CARROT | `rbxassetid://93307179961690` |
| ING_HONEY | `rbxassetid://73353241799829` |
| ING_GOLDEN_BERRY | `rbxassetid://131402595301913` |
| ING_WHITE_MUSHROOM | `rbxassetid://136437471834983` |
| ING_ACORN | `rbxassetid://95530428943945` |
| ING_HERB | `rbxassetid://97111680530795` |
| ING_BLACK_TRUFFLE | `rbxassetid://75998295591967` |
| ING_LOTUS_LEAF | `rbxassetid://97233491370090` |
| ING_COOL_MINT | `rbxassetid://95893515341124` |
| ING_CRYSTAL_DEW | `rbxassetid://132146299122514` |
| ING_SUN_CHILI | `rbxassetid://119956012857876` |
| ING_CLOUD_PEACH | `rbxassetid://78947734456473` |
| ING_PHOENIX_FRUIT | `rbxassetid://132526684090050` |

### Asset ID เมนูอาหาร
| Id | Asset |
|---|---|
| F001 | `rbxassetid://103919648601927` |
| F002 | `rbxassetid://94697022544554` |
| F003 | `rbxassetid://125917371201898` |
| F004 | `rbxassetid://76476975589286` |
| F005 | `rbxassetid://94266527047654` |
| F006 | `rbxassetid://128565544013975` |
| F007 | `rbxassetid://76587202706719` |
| F008 | `rbxassetid://72488748908191` |
| F009 | `rbxassetid://103971504599437` |
| F010 | `rbxassetid://130030090866742` |
| F011 | `rbxassetid://125737515515413` |
| F012 | `rbxassetid://123438924715671` |
| F013 | `rbxassetid://75516953588055` |
| F014 | `rbxassetid://88372944234037` |
| F015 | `rbxassetid://84910757317675` |
| F016 | `rbxassetid://129305048503510` |
| F017 | `rbxassetid://130899327400548` |
| F018 | `rbxassetid://85056743893763` |
| F019 | `rbxassetid://131988902640340` |
| F020 | `rbxassetid://139221542303849` |
| F021 | `rbxassetid://107482117228182` |
| F022 | `rbxassetid://81832909230108` |
| F023 | `rbxassetid://103309980070344` |
| F024 | `rbxassetid://98844852564597` |
| F025 | `rbxassetid://102753286417248` |
| F026 | `rbxassetid://76012423089375` |
| F027 | `rbxassetid://72204683639297` |
| F028 | `rbxassetid://108009138743553` |
| F029 | `rbxassetid://132901403697908` |
| F030 | `rbxassetid://125752779011698` |

### ทดสอบแล้ว (Play Mode, v904)
- เสก ING_* x5 ทุกชนิดด้วย Script ชั่วคราว (ลบแล้ว; Studio ไม่เซฟข้อมูล)
- มือถือ (iPhone 14 sim 749x388) + คอม (1727x635): หน้าเลือกโซน (ชิปวัตถุดิบ 14 ไอคอน — แป้ง/นมเป็นของร้านฟาร์ม ไม่อยู่ในโซน), ร้านรับซื้อ (Hot Item + รายการ 16 ไอคอน), กระเป๋าแท็บวัตถุดิบ (16 ไอคอนครบ), toast ตอนเก็บ (ยิง `ForageEvent` "Collected" ทดสอบ) — ภาพใน `docs/screenshots/forage_icons_2026-12-19/`
- Console ไม่มี Script Error จากเกม
- หมายเหตุทดสอบ: `user_mouse_input` ใช้ไม่ได้ตอนเปิด device sim → ใช้ prompt `InputHoldBegin/End` ฝั่ง client หรือปิด sim ด้วย `StudioDeviceSimulatorService:SetDeviceAsync("default")` (เปิดกลับ `"iphone_14"`)

### ยังค้าง
- ไอคอน UI ของระบบหาของป่า (`ForageConfig.Icons`: ปุ่ม HUD "หาของป่า" ยังไม่มีรูป ฯลฯ) + ภาพคัตซีน → รอรูป owner
- ก้อน 2 ใช้ `ForageIconIds.Foods` ใน RecipeConfig/หม้อต้ม
- owner Publish เอง
