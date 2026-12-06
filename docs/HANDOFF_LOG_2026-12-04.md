# เอกสาร Handoff และประวัติการแก้ไข — Happy Pig Farm (`[BETA TEST] HAPPY PIG FARM`)

- **วันที่**: 2026-12-04 (20:26 – 20:50 +07:00)
- **Roblox Place**: `[BETA TEST] HAPPY PIG FARM`
  - **Place ID**: `117448148254928`
  - **Universe ID**: `10780225925`
  - **Studio ID**: `78d51096-15ee-444a-8d1c-bfefc7348af7`
- **สถานะ Studio ปัจจุบัน**: โหมด `Edit` (หยุดโหมด Play หลังทดสอบเรียบร้อยแล้ว)
  > ⚠️ **สถานะการบันทึก**: การแก้ไขทั้งหมดอยู่ใน DataModel โหมด `Edit` ของ Roblox Studio ที่เปิดอยู่ **ยังไม่ได้กด Save ขึ้น Roblox Cloud** (`save_place`) กรุณากด Save (`Ctrl+S` หรือ `File > Save to Roblox`) และ Publish เมื่อพร้อมใช้งานจริง

---

## สรุปการแก้ไขทั้งหมด

### 1. ปรับหน้าดูข้อมูลจากปุ่ม "น้องหมู" ให้เหมือนหน้าดูข้อมูลตอนกด `E`
ปรับให้ปุ่ม **`📋 ดูข้อมูล`** ในหน้าต่าง **น้องหมู (`MyPigs`)** เปิดหน้า **`StarterGui.PigInformation`** ตัวเดียวกันกับหน้าดูข้อมูลตอนกด **`E` (`InspectPig`)** หรือคลิกที่ตัวหมูในฉาก

- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD`**
  - เพิ่มการโหลดโมดูล `PigInspectController` (`Controllers.PigInspectController`)
  - เปลี่ยนปุ่ม `📋 ดูข้อมูล` ใน `openMyPigs()` จากเดิมที่เรียก `openPigDetail()` มาเรียก `PigInspectController.Open(pigModel, { AllowRemote = true })` และปิดหน้าต่าง `Modal` ของ `GameHUD` (`modal.Visible = false; activeModal = nil`) เมื่อเปิดสำเร็จ
  - ลบฟังก์ชัน `openPigDetail()` และตัวจัดการพรีวิวเดิม (`activeDetailSpinConn`, `activeDetailDragConns`, `cleanupDetailPreview`) ที่ไม่ได้ใช้งานแล้ว
- **`StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`**
  - เพิ่มเมธอด `Controller.Open(model, options)` พร้อมตัวเลือก `AllowRemote` เพื่ออนุญาตให้เปิดดูข้อมูลและจัดการหมูของตัวเองจากหน้ารายการ `MyPigs` ได้แม้ยืนอยู่ไกลเกินระยะ `InspectDistance + 3` (โดยยังคงตรวจสอบ `OwnerUserId`, `FarmId` และ `model.Parent`)
  - เพิ่มตัวกันการรันซ้ำ `started` ใน `Controller.Start()` และตั้ง `screen.DisplayOrder = 26` (อยู่เหนือ `HappyPigGameHUD` ที่ `22` และ `FarmCareStation` ที่ `25`)
  - เพิ่มปุ่มที่ 8 `GrowthPotion` (`⚡ เร่งโต` / `⚡ Grow`) ลงในช่อง `detail.Actions` (`col = 3, row = 1`) เชื่อมกับ `ReplicatedStorage.Remotes.PigActionExtra:InvokeServer("GrowthPotion", record.Id)` (ป้องกันการใช้ซ้ำเมื่อหมูเป็น `Adult` / `IsMature` แล้ว)
  - ปรับปุ่ม `detail.Actions.Medicine` (`💊 รักษา`) ให้ตรวจสอบสถานะป่วย/โดนยาพิษ (`IsSick` หรือ `IsPoisoned`) เพื่อเรียก `PigActionExtra:InvokeServer("Cure", record.Id)` สำหรับล้างเอฟเฟกต์ป่วยและฟื้นฟูสุขภาพ ส่วนกรณีสุขภาพลดปกติจะเรียก `transact("Medicine")` ตามเดิม
- **`ReplicatedStorage.Shared.Config.PigInformationText`**
  - เพิ่มข้อความแปล TH/EN สำหรับ `CureSuccess`, `GrowthPotion`, `GrowthPotionUsed`, `NoPotion`
- **`ServerScriptService.Services.PigService`**
  - เพิ่มพารามิเตอร์ `requireNear: boolean?` ให้ `resolve(player, pigId, farmId, requireNear)` โดยยังคงตรวจสอบสิทธิ์เจ้าของ (`pig.Owner == player`, `FarmId`, `OwnerUserId`, `FarmService.CanEdit` และสถานะตัวละคร) เพื่อให้เจ้าของฟาร์มใช้ `Inspect`, `Rename`, `BreedList`, `Breed`, `Quote`, `Sell`, `Medicine` และ `Pet` จากหน้า `MyPigs` ได้ทุกที่ในแมพ (ส่วนการกดคลิกที่ตัวหมูและ `InspectPig` ProximityPrompt ยังคงเช็กระยะ `InspectDistance` ฝั่ง Client ตามเดิม)

---

### 2. แก้ไขกรอบ UI ล้น, ขอบ `UIStroke` ถูกตัด และการย่อขยายตามขนาดหน้าจอ
ตรวจสอบและปรับ Layout ของหน้าต่าง UI ทั้งหมดไม่ให้กรอบ `UIStroke` ถูกตัดขอบ, ไม่ให้ปุ่ม/ข้อความล้นกรอบ และไม่ให้ทับกันบนหน้าจอขนาดเล็ก:

- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD`**
  - เพิ่มตัวช่วย `fitText(lbl, minSz, maxSz)` (`TextScaled = true` + `UITextSizeConstraint`)
  - เพิ่ม `UIPadding` (`Top=4, Bottom=6, Left=4, Right=10`) ใน `modalBody` และปรับ `makeCard` ให้กว้าง `UDim2.new(1, 0, 0, height)` เพื่อไม่ให้เส้นขอบ `UIStroke` ของ `topBox`, `PigCard`, `gridWrap`, `infoCard` และการ์ดต่างๆ ถูกขอบ `ScrollingFrame` ตัดหรือโดนแถบเลื่อนทับ
  - ปรับ `modal` เป็น `Size = UDim2.new(0.88, 0, 0.78, 0)`, `Position = UDim2.fromScale(0.5, 0.52)`, `MaxSize = Vector2.new(780, 560)` ให้มีระยะห่างจากขอบจอและ Roblox TopBar
  - แก้ปุ่มกาชาใน `openGacha()` (`RollCoins`, `RollBox`) จากความกว้าง/ตำแหน่งตายตัว (`250px`, `x=278`) เป็นแบ่งครึ่ง `0.5` (`UDim2.new(0.5, -18, 0, 46)`)
  - ปรับ `toast` (`0.9` กว้างสุด `440×44`) และ `visitBar` (`0.94` กว้างสุด `600×78`, ปุ่ม 5 ปุ่มขนาด `UDim2.new(0.20, -5, 0, 34)`) ให้รองรับจอแคบ
  - เปลี่ยนความกว้างข้อความฝั่งซ้ายที่เคยใช้สัดส่วน `0.60`–`0.75` แล้วชนปุ่มฝั่งขวาใน `openUpgradeAndFactory()`, `openPigdex()`, `openSocial()`, `openAdventure()`, `openMyPigs()`, และ `openInventory()` รวมถึงปรับ `CellSize` ของกริดกระเป๋าเป็น `UDim2.new(0.25, -8, 0, 112)`
- **`StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`**
  - เพิ่ม `fitText` ให้ปุ่มใน `styleGlossyButton`, `head.PigName`, `head.Breed`, `portrait.Rarity`, `portrait.Stage`, `detail.Tabs`, แถบสถานะ, การ์ดข้อมูลทั่วไป และรายการคู่ผสมพันธุ์
  - แก้ `head.PigName` และ `head.Breed` ทับปุ่มภาษา (`Size = UDim2.new(1, -190, ...)` + `TextTruncate.AtEnd`)
  - เพิ่ม `UIPadding` (`Top=4, Bottom=6, Left=4, Right=10`) ใน `body` (`ScrollingFrame`) และหัก `14px` ใน `resize()` (`contentW = inside - 14`) รวมถึงเพิ่ม `UIPadding` ใน `breeding.Options`
  - ลดความสูงแถว `metadata` ในแท็บพันธุกรรม (`Genetics`) จาก `31` เหลือ `27` เพื่อให้ครบทั้ง 8 แถวตอนหมูตั้งท้องพอดีใน `detail.Content` (`251px <= 260px`)
- **`StarterPlayer.StarterPlayerScripts.UI.PigCareHUD`**
  - เพิ่ม `UIScale` บน `panel` (`520×396`) ปรับตาม `CurrentCamera.ViewportSize` (`0.55`–`1.0`), ใส่ `TextTruncate.AtEnd` บน `pLbl` และ `TextScaled` + `UITextSizeConstraint` บน `makeActionBtn`
- **`StarterPlayer.StarterPlayerScripts.UI.PigMarketUI`**
  - เพิ่ม `UIPadding` ใน `list`, ใส่ `TextScaled` + `UITextSizeConstraint` บนแท็บและแถบสถานะ, และปรับขนาดข้อความในแถว (`UDim2.new(1, -132, 0, 22)` + `TextTruncate.AtEnd`) ไม่ให้ทับปุ่ม `×1`/`×5` ในแท็บ `Supplies`
- **`StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI`**
  - เพิ่ม `UIPadding` ใน `ptScroll` และ `admBody`
  - แก้แถวปุ่มแจกเหรียญใน `AdminModal` (`+1000`, `+10000`, `+100000`) จากตำแหน่งตายตัว (`x=130..540`) เป็นคอลัมน์สัดส่วน `0.25`
  - ป้องกันข้อความทับปุ่มใน `ptScroll`, `pCard`, `qRow`, `GiveItem` และ `GivePig`
- **`ReplicatedFirst.LoadingScreen`**
  - จัดกลุ่ม `HeroShadow`, `HeroWrap` และ `LoadingDock` ลงในคอนเทนเนอร์ `Stage` (`540×560`) พร้อม `UIScale` ตาม `ViewportSize` (`0.52`–`1.0`) เพื่อไม่ให้ปุ่ม `เข้าสู่ฟาร์มเลย!` ล้นขอบล่างบนจอความสูงน้อย

---

### 3. แก้ไขอักษรภาษาไทยขาดในหน้าผจญภัย (UTF-8)
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD`**
  - แก้ปุ่มเลือกด่านใน `openAdventure()`: เปลี่ยนจาก `T("SelectStage"):sub(1, 10)` (ซึ่งตัดกลางไบต์ตัวอักษรภาษาไทย `"เลือกด่านผจญภัย"` จนแสดงเป็น `เล`) เป็น `if isSel then "✓" else (if lang() == "en" then "Select" else "เลือก")`
  - ตรวจสอบทุกสคริปต์ในเกมด้วย `script_grep` (`:sub` / `string%.sub`) และรันสแกน `utf8.len` / `\239\191\189` บน `LuaSourceContainer` ทั้งหมดแล้ว ไม่พบจุดตัดอักษรไทยหรืออักขระเสียอื่น

---

### 4. ปิดการกดพื้นหลัง / หน้าจอ UI แล้วปิด Dialog เอง
นำตัวจับเหตุการณ์คลิกพื้นหลังเพื่อปิดหน้าต่างออกทั้งหมด ให้ปิดได้เฉพาะการกดปุ่ม `×`, `Cancel`, หรือ `Esc` / `ButtonB` (โดยยังคงบล็อกการคลิกไม่ให้ทะลุไปโดนโมเดลในฉากหลัง):

- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD`**: เปลี่ยน `ModalBackdrop` จาก `TextButton` เป็น `Frame` (`Active = true`) และลบ `modalBackdrop.Activated` ออก
- **`StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`**: เปลี่ยน `DimOverlay` จาก `TextButton` เป็น `Frame` (`Active = true`), ตั้ง `shell.Active = true` และลบ `dimOverlay.Activated` ออก
- **`StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI`**: เปลี่ยน `RewardsBackdrop` จาก `TextButton` เป็น `Frame` (`Active = true`) และลบ `rewBackdrop.Activated` ออก

---

## บันทึกผลการทดสอบ (Playtest ใน Roblox Studio)
1. **การเปิดดูข้อมูลหมูจากหน้า `MyPigs` (`PigInspectController.Open`)**: ทดสอบในโหมด Play ฝั่ง Client กับหมู `"Piggy"` (`1785ae39-002a-4ca4-aa57-20a945a51cd3`) พบว่า `PigInformation.Enabled == true`, `DisplayOrder == 26` และมีปุ่มครบทั้ง 8 ปุ่ม (`Feed`, `Water`, `Shower`, `Pet`, `Medicine`, `BreedAction`, `Sell`, `GrowthPotion`)
2. **การตรวจขอบเขต UI (`1452×841`)**: ตรวจ `AbsolutePosition` / `AbsoluteSize` เทียบกับ Viewport และกรอบแม่ของ `PigInformation.Journal` (Header, Tabs, Actions), `GameHUD.Modal`, `GameHUD.VisitBar`, `FarmCareStation.Trough`, `PigMarketUI.Shop`, `RewardsAndAdminUI.RewardsModal`, `RewardsAndAdminUI.AdminModal` และ `VillageDialogue.DialogueCard` ไม่พบปัญหาล้นกรอบ (`0` issues)
3. **การตรวจ UTF-8 และ Backdrop**: ผ่านการตรวจ `utf8.len` ทุกสคริปต์, ยืนยันว่า `ModalBackdrop`, `DimOverlay` และ `RewardsBackdrop` สร้างเป็น `Frame` และตรวจ `get_console_output` ในทุกการทดสอบไม่พบ error หรือ warning

---

## รายชื่อสคริปต์ที่แก้ไข
- `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`LocalScript`)
- `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController` (`ModuleScript`)
- `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD` (`LocalScript`)
- `StarterPlayer.StarterPlayerScripts.UI.PigMarketUI` (`LocalScript`)
- `StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI` (`LocalScript`)
- `ReplicatedFirst.LoadingScreen` (`LocalScript`)
- `ReplicatedStorage.Shared.Config.PigInformationText` (`ModuleScript`)
- `ServerScriptService.Services.PigService` (`ModuleScript`)

---

# รอบแก้ไขที่ 2 — ล็อกระบบให้เหลือเฉพาะหมู 2 สายพันธุ์ (`P001` Common & `P021` Epic)

- **วันที่/เวลา**: 2026-12-04 (21:26 – 21:39 +07:00)
- **สถานะ Studio ปัจจุบัน**: โหมด `Edit` (หยุด Playtest หลังทดสอบเรียบร้อยแล้ว)
  > ⚠️ **สถานะการบันทึก**: การแก้ไขทั้งหมดในรอบนี้ยังอยู่ใน DataModel โหมด `Edit` ของ Roblox Studio ที่เปิดอยู่ **ยังไม่ได้กด Save ขึ้น Roblox Cloud** (`save_place`) กรุณากด Save (`Ctrl+S` หรือ `File > Save to Roblox`) และ Publish เมื่อพร้อมใช้งานจริง

## ปัญหาที่พบ
แม้ใน `ServerStorage.AssetTemplates.Pigs` จะมีโมเดล 3D เพียง 2 ตัวคือ `Common.P001` (`PinkPig`) และ `Epic.P021` (`NinjaPig`) แต่ตอน Playtest พบหมูสายพันธุ์อื่น (เช่น `Black Pig` / `P003`) เกิดขึ้นได้จาก:
- `ReplicatedStorage.Shared.Config.PigBreedRegistry` เปิด `IsProductionEnabled = true` ไว้ครบ `P001`–`P021`
- ร้านลิลี่ (`PigMarketUI` / `PigService` `BuyPig` / `PigEconomyConfig.PigPrices`) เปิดขาย `P001`–`P006` และตกลงไปใช้โมเดล Sphere แบบเก่าใน `PigSpecies` (เช่น `BlackPig`, `BrownPig`, `SpottedPig`)
- กาชา (`FestivalGachaService`), ผสมพันธุ์ (`PigBreedingService`), สมุดหมู (`GameHUD.openPigdex`), และแผง/คำสั่ง Admin (`RewardsAndAdminUI`, `AdminCommandService`) ยังอ้างถึง `P002`–`P020`

## สรุปการแก้ไขในรอบที่ 2

### 1. ข้อมูลกลางและราคา (`ReplicatedStorage.Shared.Config`)
- **`ReplicatedStorage.Shared.Config.PigBreedRegistry`**
  - ลบ `P002`–`P020` ออกจาก `rows`, `effects`, `motions` เหลือเฉพาะ `P001` (`PinkPig`, Common) และ `P021` (`NinjaPig`, Epic)
  - เพิ่มการส่งออก `OrderedIds` (`{"P001", "P021"}`)
- **`ReplicatedStorage.Shared.Config.PigSpecies`**
  - ลบสายพันธุ์สำรองเก่า (`BrownPig`, `SpottedPig`, `BlackPig`, `GoldenPig`, `CrystalPig`) ออก เหลือเฉพาะ `PinkPig`
- **`ReplicatedStorage.Shared.Config.PigEconomyConfig`**
  - ปรับ `PigPrices = table.freeze({P001=200})` และ `BaseOverrides = table.freeze({P021=1500})`
- **`ReplicatedStorage.Shared.Config.PigGrowthConfig`**
  - ปรับ `Overrides` ให้เหลือเฉพาะ `P021` และตั้ง `Weights = table.freeze({})`
- **`ReplicatedStorage.Shared.Config.Localization`**
  - ปรับข้อความ `GachaSubtitle` และ `GachaRates` ให้ตรงกับพูล 2 สายพันธุ์ (`Common (หมูชมพู) 80% • Epic (หมูนินจา) 20%`)

### 2. บริการฝั่งเซิร์ฟเวอร์ (`ServerScriptService`)
- **`ServerScriptService.Services.PigService`**
  - เพิ่มการตรวจสอบ `local breed = BreedRegistry.ById[id]` และ `breed.IsObtainable` ในคำสั่ง `BuyPig`
- **`ServerScriptService.Services.FestivalGachaService`**
  - ปรับ `POOLS` เหลือเฉพาะ `Epic = { "P021" }` (20%) และ `Common = { "P001" }` (80%) พร้อมเปลี่ยน fallback จาก `P011` เป็น `P001`
- **`ServerScriptService.Pigs.PigBreedingService`**
  - ปรับ `TIER_ORDER` เป็น `{"Common", "Epic"}` และ `TIER_POOLS` เป็น `{ Common = {"P001"}, Epic = {"P021"} }` พร้อมตรวจ `Registry.ById[entry]` ใน `ResolveOffspring`
- **`ServerScriptService.Services.AdminCommandService` & `ServerScriptService.Services.RewardsAndAdminService`**
  - อัปเดตคอมเมนต์/ข้อความแนะนำคำสั่ง `!givepig` ให้สอดคล้องกับ `P001 | P021`

### 3. หน้าต่าง UI (`StarterPlayer.StarterPlayerScripts.UI`)
- **`StarterPlayer.StarterPlayerScripts.UI.PigMarketUI`**
  - เปลี่ยนแท็บ `Pigs` จาก `for i = 1, 6` เป็นวนตาม `prices` ที่มีอยู่ใน `breeds` (เรียงตามรหัสสายพันธุ์ — ปัจจุบันแสดงเฉพาะ `P001`)
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD`**
  - ปรับ `openPigdex()` ให้วนตาม `BreedRegistry.OrderedIds` (นับยอดรวม `2` สายพันธุ์ แทนการฟิกซ์ `1..21`)
- **`StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI`**
  - ปรับรายการ `Spawn Pigs` ใน `AdminModal` (`F2`) ให้สร้างจาก `BreedRegistry.ById` (`P021` และ `P001`) แทนลูป `P001`–`P021`

## บันทึกผลการทดสอบ (Playtest ใน Roblox Studio)
1. **`PigBreedRegistry` & `PigSpecies`**: ยืนยัน `OrderedIds` / `ById` มีเฉพาะ `{"P001", "P021"}` และ `PigSpecies` มีเฉพาะ `PinkPig`
2. **`PigBreedingService.ResolveOffspring` (100 รอบ)**: ออกเฉพาะ `"P001"` (66) และ `"P021"` (34)
3. **`FestivalGacha` & การเสกโมเดลใน `Farm 1`**: สุ่มได้เฉพาะ `"P001"` (`VisualRig = "PinkPigMaster"`) และ `"P021"` (`VisualRig = "P021"`)
4. **การบล็อกสายพันธุ์ที่ลบออก**: `PigService.CreateOwnedPig` สำหรับ `"P003"` คืนค่า `false` และ `AdminPanelAction` (`GivePig`, `"P003"`) คืนค่า `false, "Unavailable"` ส่วน `"P021"` เสกได้สำเร็จ
5. **Console Output**: ตรวจ `get_console_output` หลังหยุด Playtest ไม่พบ error หรือ warning

## รายชื่อสคริปต์ที่แก้ไขในรอบที่ 2
- `ReplicatedStorage.Shared.Config.PigBreedRegistry` (`ModuleScript`)
- `ReplicatedStorage.Shared.Config.PigSpecies` (`ModuleScript`)
- `ReplicatedStorage.Shared.Config.PigEconomyConfig` (`ModuleScript`)
- `ReplicatedStorage.Shared.Config.PigGrowthConfig` (`ModuleScript`)
- `ReplicatedStorage.Shared.Config.Localization` (`ModuleScript`)
- `ServerScriptService.Services.PigService` (`ModuleScript`)
- `ServerScriptService.Services.FestivalGachaService` (`ModuleScript`)
- `ServerScriptService.Pigs.PigBreedingService` (`ModuleScript`)
- `ServerScriptService.Services.AdminCommandService` (`ModuleScript`)
- `ServerScriptService.Services.RewardsAndAdminService` (`ModuleScript`)
- `StarterPlayer.StarterPlayerScripts.UI.PigMarketUI` (`LocalScript`)
- `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`LocalScript`)
- `StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI` (`LocalScript`)

## หมายเหตุสำหรับรอบถัดไป
- ใน `ReplicatedStorage.Shared.Modules.ImportedPigSkin` ยังมีเงื่อนไขเช็กสายพันธุ์ `P008`, `P016`, `P020` เหลืออยู่สำหรับรองรับโมเดลในอนาคต (ไม่มีผลกระทบตอนรันจริงตราบใดที่ยังไม่เพิ่มสายพันธุ์เหล่านั้นกลับเข้า `PigBreedRegistry`)
- หากมีการเพิ่มโมเดลสายพันธุ์ใหม่เข้า `ServerStorage.AssetTemplates.Pigs` ในอนาคต ให้เพิ่มข้อมูลกลับใน `PigBreedRegistry` (และเพิ่มราคา/พูลใน `PigEconomyConfig`, `FestivalGachaService`, `PigBreedingService` ตามต้องการ) แล้ว UI (`Pigdex`, `PigMarketUI`, `RewardsAndAdminUI`) จะอัปเดตตามอัตโนมัติ

---

# รอบแก้ไขที่ 3 — แก้บั๊ก Upgrade ซ้ำ, แยกแท็บ/ระบบอัปเกรดโรงงานแปรรูป และลบแท่น Upgrade หน้าบ้านฟาร์ม

- **วันที่/เวลา**: 2026-12-04 (21:41 – 22:03 +07:00)
- **สถานะ Studio ปัจจุบัน**: โหมด `Edit` (หยุด Playtest หลังทดสอบเรียบร้อยแล้ว)
  > ⚠️ **สถานะการบันทึก**: การแก้ไขทั้งหมดในรอบนี้ยังอยู่ใน DataModel โหมด `Edit` ของ Roblox Studio ที่เปิดอยู่ **ยังไม่ได้กด Save ขึ้น Roblox Cloud** (`save_place`) กรุณากด Save (`Ctrl+S` หรือ `File > Save to Roblox`) และ Publish เมื่อพร้อมใช้งานจริง

## ปัญหาที่พบ
1. **หน้าขยายฟาร์มแสดงการ์ดฟาร์มและโรงงานซ้ำหลายชุดเมื่อกด `Upgrade`**:
   - เมื่อกด `Upgrade` ค่าแอตทริบิวต์ `Coins`, `FarmLevel` และ `FarmCapacity` บนผู้เล่นเปลี่ยนพร้อมกัน ส่งผลให้ `refreshTexts()` เรียก `openUpgradeAndFactory()` ซ้ำหลายรอบพร้อมกับปุ่ม `UpgradeBtn` โดยแต่ละรอบเรียก `clearBody()` แล้ว yield รอ `InvokeServer(...)` ก่อนสร้างการ์ด ทำให้การ์ดจากทุกคอร์รูทีนถูกต่อซ้อนกันใน `modalBody`
2. **หน้าต่างขยายฟาร์มและโรงงานแปรรูปปนกันและอัปเกรดร่วมกัน**:
   - เดิมหน้าขยายฟาร์มและโรงงานแปรรูปอยู่ในหน้าเดียวกัน และใช้ `FarmLevel` ตัวเดียวร่วมกันทั้งความจุคอกหมูและโบนัสโรงงาน
3. **แท่น Upgrade และป้าย `★ UPGRADE` หน้าบ้านฟาร์ม**:
   - มีโมเดลแท่นเรืองแสง (`UpgradePad`) และป้ายไม้ (`★ UPGRADE`) ขวางอยู่หน้า `Farmhouse` ใน `Farm 1`–`Farm 6`

## สรุปการแก้ไขในรอบที่ 3

### 1. แก้บั๊ก Render ซ้ำ, ปรับโฉม UI และแยกแท็บขยายฟาร์ม / โรงงานแปรรูป (`StarterPlayer.StarterPlayerScripts.UI.GameHUD`)
- เพิ่มตัวนับ `modalRenderSeq` พร้อมตัวช่วย `beginModal()`, `isRenderCurrent()`, `closeModal()` ให้ทุก Modal (`Upgrade`, `Factory`, `Pigdex`, `Social`, `Gacha`, `Adventure`, `MyPigs`, `Bag`) เพื่อยกเลิกผลลัพธ์จาก `InvokeServer` รอบเก่าที่กลับมาทีหลัง
- แยก `refreshHudStats()` (อัปเดตเฉพาะ `Coins` และ `FarmLevel`/`PigCount`/`FarmCapacity` บน Pill ด้านขวา) ออกจาก `refreshTexts()` (รีเฟรชข้อความและ Modal เฉพาะตอนเปิด/เปลี่ยนภาษา)
- เพิ่มตัวล็อกกันกดซ้ำ (`upgrading`, `upgradingFac`, `processing`) บนปุ่มอัปเกรดและปุ่มแปรรูป
- ปรับ `openUpgradeAndFactory()` เป็น `openUpgradeModal(requestedTab)` แบบ 2 แท็บเรียงตาม `LayoutOrder`:
  - **แท็บ 1 (`TabUpgrade` — `🏡 ขยายฟาร์ม`)**: แสดงเฉพาะข้อมูลระดับฟาร์ม (`Lv.1–5`), ชิปความจุคอกหมู, แถบความคืบหน้าเหรียญ, ปุ่ม `UpgradeBtn`, และแผนผังระดับ `Lv.1 – Lv.5` (นำข้อมูลโบนัสโรงงานออกจากหน้าขยายฟาร์มทั้งหมด)
  - **แท็บ 2 (`TabFactory` — `🏭 โรงงานแปรรูป`)**: แสดงการ์ดระดับโรงงานแยกต่างหาก (`Lv.1–5`), ชิปโบนัสราคาขายและจำนวนหมูพร้อมแปรรูป, ปุ่ม `UpgradeFactoryBtn`, รายการหมูโตเต็มวัยพร้อมพอร์ตเทรต 3D (`PigPortrait3D.Mount`), ป้ายแจ้งเตือน `LastPig` เมื่อเหลือหมูตัวสุดท้าย, และหน้าว่างพร้อมปุ่มไปหน้า `MyPigs`
- ปรับ `ProximityPromptService.PromptTriggered` ให้ `FactoryPrompt` เปิดตรงไปที่แท็บ `"Factory"` และ `FarmhouseUpgradePrompt` เปิดไปที่แท็บ `"Upgrade"`
- ใช้ `borderStroke` (`ApplyStrokeMode.Border`) บน Badge/Pill ที่เป็น `TextLabel` และเปลี่ยนไอคอนเหรียญจากอักขระที่แสดงเป็นกล่องในฟอนต์เป็น `ICONS.Coin` และคำว่า `Coins`/`เหรียญ`

### 2. แยกความก้าวหน้าและการอัปเกรดฟาร์มออกจากโรงงาน (`ReplicatedStorage.Shared.Config`, `ServerScriptService.Services`)
- **`ReplicatedStorage.Shared.Config.PigEconomyConfig`**:
  - เพิ่มตาราง `FactoryUpgrades` (`[1..5]`: `Cost = 0 / 500 / 1200 / 2500 / 5000`, `BonusPct = 0 / 10 / 20 / 35 / 50`) แยกจาก `FarmUpgrades`
- **`ServerScriptService.Services.FarmUpgradeAndFactoryService`**:
  - อัปเดต `SyncPlayerFarmAttributes(player)` ให้ซิงก์ทั้ง `FarmLevel`/`FarmCapacity` และ `FactoryLevel`/`FactoryBonusPct` แยกกัน
  - ปรับ `computeFactoryPayout()` ให้อ่านโบนัสจาก `FactoryLevel` ใน `EconomyConfig.FactoryUpgrades`
  - ปรับ `FarmUpgrade` (`Get`, `Upgrade`) ให้จัดการเฉพาะระดับฟาร์มและความจุ และเพิ่ม action `GetInfo` กับ `Upgrade` บน `RemoteFunction` `FarmFactory` สำหรับอัปเกรดโรงงานแยก
- **`ReplicatedStorage.Shared.Config.Localization`**:
  - เพิ่มคีย์แปล TH/EN: `TabFarmUpgrade`, `TabFactory`, `RoadmapTitle`, `LastPig`, `NotAdult`, `FactoryUpgradeSuccess`, `FactoryMaxLevelReached`

### 3. ลบแท่น Upgrade และป้าย `★ UPGRADE` หน้าบ้านฟาร์ม (`Workspace` & `ServerScriptService`)
- **`Workspace.World.FarmPlots.Farm 1` – `Farm 6`**:
  - ลบชิ้นส่วน `UpgradePad`, `UpgradePadRim`, `UpgradeGlowDisc`, `UpgradeGlowInner`, `UpgradeStarCoin`, `UpgradeStarRim`, `UpgradePost`, `UpgradeSignBoard` ออกจาก `FarmObstacles.Farmhouse` ทั้ง 6 ฟาร์ม (รวม 48 ชิ้น) และตั้ง `Farmhouse.PrimaryPart` เป็น `WoodFloor`
- **`ServerScriptService.World.BuildFarm`**:
  - ลบโค้ดสร้างแท่น Upgrade และป้าย `★ UPGRADE` ออกจาก `buildFarmhouse()` และตั้ง `model.PrimaryPart = model:FindFirstChild("WoodFloor")`
- **`ServerScriptService.Services.FarmUpgradeAndFactoryService`**:
  - ปรับ `setupFactoryPrompts()` ให้ค้นหาเฉพาะ `UpgradePad` (ไม่ตกไปสร้าง `FarmhouseUpgradePrompt` บน `PrimaryPart` หรือชิ้นส่วนอื่นของ `Farmhouse`)

## บันทึกผลการทดสอบ (Playtest & Visual Verification ใน Roblox Studio)
1. **การอัปเกรดฟาร์ม (`TabUpgrade`)**: กด `UpgradeBtn` (`Lv.1 -> Lv.2`, `600` เหรียญ) พบว่าอัปเกรดเป็น `Lv.2 • 1/14` ได้สำเร็จโดยไม่เกิดการ์ดซ้ำ, แท็บขยายฟาร์มอยู่ด้านซ้ายเป็นแท็บแรก, ไม่มีข้อมูลโบนัสโรงงานในหน้าขยายฟาร์ม, และ `FactoryLevel` ยังคงอยู่ที่ `Lv.1`
2. **การอัปเกรดโรงงานแยก (`TabFactory`)**: กด `UpgradeFactoryBtn` (`Lv.1 -> Lv.2 -> Lv.3`) พบว่า `FactoryLevel` เพิ่มเป็น `Lv.2` (`+10%`) และ `Lv.3` (`+20%`) แยกจาก `FarmLevel` (`Lv.2`) และราคาแปรรูปของหมู `Piggy` ปรับเพิ่มจาก `+275` เป็น `+300` เหรียญตามระดับโรงงานใหม่ทันที
3. **การแปรรูปหมู (`Process`)**: ทดสอบแปรรูป `Ninja Pig` (`P021`, Adult) ได้รับ `+2,062` เหรียญ (`Coins` อัปเดตเป็น `2,962`), รายการหมูอัปเดตเหลือ `Piggy` เพียงตัวเดียวโดยไม่ซ้ำ และแสดงแถบเตือน `LastPig` ถูกต้อง
4. **การลบแท่น Upgrade ในฉาก & Console Output**: ตรวจภาพหน้า `Farmhouse` ใน `Farm 1` ยืนยันว่าแท่นและป้ายหายไปสะอาดเรียบร้อย และตรวจ `get_console_output` หลังทดสอบ Playtest แล้วไม่พบ error หรือ warning

## รายชื่อสคริปต์และวัตถุที่แก้ไขในรอบที่ 3
- `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`LocalScript`)
- `ReplicatedStorage.Shared.Config.PigEconomyConfig` (`ModuleScript`)
- `ReplicatedStorage.Shared.Config.Localization` (`ModuleScript`)
- `ServerScriptService.Services.FarmUpgradeAndFactoryService` (`ModuleScript`)
- `ServerScriptService.World.BuildFarm` (`ModuleScript`)
- `Workspace.World.FarmPlots.Farm 1` – `Farm 6` (`FarmObstacles.Farmhouse`)
