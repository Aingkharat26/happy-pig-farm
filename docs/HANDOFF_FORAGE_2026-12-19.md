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
