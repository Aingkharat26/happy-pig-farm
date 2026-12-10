# Hand-off: ระบบให้อาหารหมูแบบเข้าคิว (Feeding & Queue) — 2026-12-08

เกม: Happy Pig Farm (placeId 117448148254928) — แก้ใน Studio แบบ Team Create
สถานะ place: **ยังไม่ได้กด Save/Publish** (สคริปต์ถูกแก้ใน session Team Create; ต้องให้คนดูแล publish ตามรอบปกติ)

## สรุปสั้น
- หมูเกิดใหม่มีน้ำหนักแรกเกิดสุ่ม `math.random(80,120)/100` kg (0.80–1.20)
- อาหาร 10 ชนิด = ถุงอาหารในกระเป๋า (ItemRegistry I016–I025) ซื้อที่ร้านลิลี่ (PigMarket `BuyItem` เดิม)
- เทอาหารที่รางเดิม (ProximityPrompt `OpenTroughUI` → remote `PigCareStation` เดิม) → `FeedingManager.FeedTrough`
  - N = จำนวนหมูในคอก ต้องมีอาหาร **ชนิดเดียวกัน** ≥ N ถุง → หัก N ถุง
  - ล็อกราง (`IsFeeding=true`) ระหว่างหมูกิน, หมูเข้าคิว (ตัวใกล้สุดก่อน) ที่ `QueueSpot` แล้วเดินไปกินที่ `EatingSpot` ทีละตัว (ท่า Eat เดิม)
  - กินเสร็จ: น้ำหนัก + (kg อาหาร × ตัวคูณแรร์), ป้าย `+X.XX kg` ลอยเหนือหัว, หมูเดินออกไปเล่นต่อ
  - `FoodRemaining` = 0 → ปลดล็อก, ซ่อนอาหารในราง
- ท่าเทอาหาร + ชิ้นอาหารที่ตก + กองอาหารในราง แยกตามชนิด (10 แบบ), ของหายากมีประกาย/เรืองแสง

## ตัวคูณความหายาก
Common 1.0 · Uncommon 1.1 · Rare 1.25 · Epic 1.5 · Legendary(Legend) 2.0 · Special 2.5 · Secret 3.0 · Limited 3.0
(อยู่ใน `FeedingManager.Config.RarityMultiplier`)

## เมนูอาหาร (PigCareConfig.FoodMenu / ItemRegistry)
| # | FoodId | ไทย | Item | +kg | ราคา | ไอคอน (rbxassetid) | PourStyle | ชิ้นอาหาร |
|---|---|---|---|---|---|---|---|---|
| 1 | RiceBran | รำข้าว | I016 | 0.5 | 10 | 116612092545322 | Scoop | Grain |
| 2 | FreshCabbage | ผักกาดสด | I017 | 1.0 | 25 | 81562672055198 | Basket | Leaf |
| 3 | SweetCorn | ข้าวโพดหวาน | I018 | 2.0 | 60 | 98195224758212 | Basket | Cob |
| 4 | CrunchyCarrot | แครอทกรอบ | I019 | 3.5 | 120 | 139748583687476 | Basket | Carrot |
| 5 | SweetPumpkin | ฟักทองหวาน | I020 | 5.5 | 220 | 123364437032485 | Place | Pumpkin |
| 6 | RedApple | แอปเปิลแดง | I021 | 8.5 | 400 | 129383148853807 | Place | Apple |
| 7 | BakedSweetPotato | มันเทศอบ | I022 | 13 | 750 | 74605278816729 | Place | SweetPotato |
| 8 | PremiumPellets | อาหารเม็ดพรีเมียม | I023 | 20 | 1400 | 103685868576906 | Scoop | Pellet (+ประกาย) |
| 9 | BlackTruffle | เห็ดทรัฟเฟิลดำ | I024 | 32 | 2800 | 108462796442675 | Sparkle | Truffle (+ประกาย) |
| 10 | GoldenApple | แอปเปิลทองคำ | I025 | 50 | 5500 | 93874074628701 | Golden | GoldenApple (+เรืองแสง) |

- ไอคอน: ไฟล์ PNG ที่ `assets/ui/food_icons/Food_XX_*.png` (512×512) อัปโหลดผ่าน Studio MCP `upload_image` แล้ว
  - ⚠️ ตอนทดสอบ (หลังอัปโหลดไม่กี่นาที) `ContentProvider` ยังโหลดไม่ได้ (Failure) → น่าจะรอ moderation/ประมวลผล ให้เช็กอีกครั้งใน Play
- ไอเทมเก่า I001 (อาหารหมูพื้นฐาน) นับเป็น "รำข้าว" ได้ (`LegacyItemIds`)
- tier เดิม Standard/Veggie/Honey/Royal ยังอยู่ (`FeedTiers`) และแมปไปอาหารใหม่ผ่าน `LegacyTierToFood`

## สคริปต์ที่สร้างใหม่
| Studio path | repo |
|---|---|
| ServerScriptService.Pigs.FeedingManager (ModuleScript) | `src/Server/Feeding/FeedingManager.lua` |
| ReplicatedStorage.Shared.Modules.FoodPieces (ModuleScript) | `src/Shared/Modules/FoodPieces.lua` |

API ของ FeedingManager: `RegisterNewPig(pigModel)`, `FeedTrough(player, troughModel, foodType) -> (ok, reason)`, `GetRequiredFoodCount(player)` (+ภายใน `Bind/Step/IsQueued/RemovePig/CancelForPlayer/ResolveFood/GetOwnedFoodCount/GetSession/EnsureSpots`)

## สคริปต์ที่แก้ (สำรองไว้ก่อนแก้ที่ `ServerStorage.Backups.Feeding_2026-12-08`, สคริปต์สำรองถูก Disabled + attribute OriginalPath)
- **ServerScriptService.Pigs.PigCareService**
  - require FeedingManager + FoodPieces, `Feeding.Bind(...)` ใน `Care.Start`, `Feeding.Step` ใน `Care.Step`
  - `refill()` ส่วนอาหาร → `Feeding.FeedTrough` (น้ำทำงานเหมือนเดิม). ทางเดิมที่จ่ายเหรียญ/ConsumeFeed I001 + `grantPourBonusToFarmPigs` **ไม่ถูกเรียกแล้ว** (ฟังก์ชันยังอยู่ ไม่ได้ลบ)
  - `prioritize()` → food=false: หมู**ไม่เดินไปกินรางเองแล้ว** (กินได้เฉพาะรอบให้อาหาร) — Hunger ฟื้นได้จากการให้อาหารเท่านั้น
  - รางอาหารเริ่มว่าง (FoodAmount 0), ReleaseFarm → CancelForPlayer + รางว่าง, Care.Remove → RemovePig
  - หมูที่อยู่ในคิวไม่ถูก ticket น้ำเดิมดึงไป, `updateFoodPile()` สร้างโมเดล `FoodPile` ใน FoodAndWaterStation ตามชนิดอาหาร (หายตามสัดส่วน FoodRemaining, ลบเมื่อ 0)
  - `openUiEvent:FireClient(player, id, requiredBags)`, สร้าง EatingSpot/QueueSpot ทุกฟาร์มตอน Start
- **ServerScriptService.Pigs.PigProgression**: `RollBirthWeight()`, ใช้ `BirthWeight` ต่อหมู, บันทึก/โหลด `BirthWeight`, `FeedWeightBonus`, `PoisonWeightPenalty` (เดิม FeedWeightBonus หายตอนโหลดใหม่ = บั๊กเดิม), น้ำหนักจากอาหารเกินเพดาน Max ได้, attribute `BirthWeight`
- **ServerScriptService.Data.PigDataStore**: `Store.Create` สุ่ม BirthWeight (ครอบคลุมซื้อหมู/หมูเริ่มต้น/ผสมพันธุ์)
- **ServerScriptService.Pigs.PigAI**: `AI.Decide` เคารพ `brain.FeedHold` (หมูในคิวไม่เดินเล่น/ไม่นอน)
- **ReplicatedStorage.Shared.Config.PigCareConfig**: `FoodOrder`, `FoodMenu`, `LegacyTierToFood`, `FoodVisualScale`, `FoodVisual`
- **ReplicatedStorage.Shared.Config.ItemRegistry**: I016–I025 (Category "Food", BagGroup "Care")
- **ReplicatedStorage.Shared.Config.PigGrowthConfig**: `BirthWeightRoll {Min=80,Max=120,Divisor=100}`
- **StarterPlayer…UI.PigCareHUD** (`src/Client/UI/PigCareHUD.client.lua`): ตารางเลือกอาหาร 10 ชนิด (ScrollingFrame), แสดง "หมูในคอก N ตัว → ใช้ N ถุง", จำนวนถุงที่มี (InventoryQuery), สถานะ "กำลังให้…เหลือ R/T", ข้อความ reason ใหม่, ท่าเทแยก 5 แบบ (`POUR_STYLES`) + ชิ้นอาหาร FoodPieces; ท่าเทเดิมเก็บเป็น `playFoodPour3DLegacy`
- **StarterPlayer…UI.GameHUD** (`src/Client/UI/GameHUD.client.lua`): กระเป๋าแสดง I016–I025 ในหมวด "ดูแล" + ปุ่ม "กลับฟาร์มเติมราง"
- **StarterPlayer…UI.PigMarketUI**: แท็บของใช้ของร้านลิลี่ขาย I016–I025 (อยู่หน้าแรก ๆ, ปุ่ม ×1/×5, ตรวจฝั่ง server ด้วย BuyItem + Economy.Transaction เดิม)

## จุดในเกม
- `Workspace.World.FarmPlots.Farm N.FarmObstacles.FoodAndWaterStation`
  - ลูกใหม่: `EatingSpot`, `QueueSpot` (Part ล่องหน, Anchored), `FoodPile` (ตอนมีอาหาร)
  - Attributes: `IsFeeding`, `FoodRemaining`, `FoodTotal`, `FeedFoodId`, `LastFeedResult`
- Player attribute: `FeedRequiredBags`
- Pig attributes: `FeedQueueState` (Waiting/Seeking/Eating), `CareState` FeedQueue/Eating, `LastFeedFoodId`, `BirthWeight`

## ผลทดสอบ (Studio Play, ผู้เล่นทดสอบ DarkReconCH, DataStore ใน Studio เป็น in-memory ไม่แตะเซฟจริง)
- ซื้อที่ร้านลิลี่: I021 ×5 → หัก 2,000 เหรียญ ✓, I025 ×1 → หัก 5,500 ✓, I016 ×5 → หัก 50 ✓, qty 0 / ไอดีผิด → Invalid ✓
- ซื้อหมู P001+P002 เพิ่ม → คอกมี 3 ตัว, `FeedRequiredBags` = 3 ✓; หมูใหม่ BirthWeight 0.83 / 0.99 ✓
- เทผักโพด (มี 0) → `NotEnoughFood:SweetCorn:0:3` ✓ (ไม่หักของ)
- เท RedApple (มี 5) → `FeedStarted:RedApple:3`, เหลือ 2 ถุง ✓
- ระหว่างกิน เทซ้ำ → `FeedingBusy` ✓ (ล็อกราง)
- คิว: ตัวแรก Seeking→Eating ตัวอื่น Waiting, กินทีละตัว, FoodRemaining 3→2→1→0, จบ `LastFeedResult=Done:3/3`, ปลดล็อก ✓
- น้ำหนัก: RedApple P025 (Limited) +25.50 ✓ (8.5×3), P001 (Common) +8.50 ✓; GoldenApple P002 (Uncommon) +55 ✓, P025 +150 ✓, P001 +50 ✓
- ป้าย `+X.XX kg` ขึ้นเหนือหัวหมู ✓
- UI รางอาหาร (screenshot): การ์ดอาหาร +kg/ราคา/จำนวนที่มี, "หมูในคอก 3 ตัว → ใช้ 3 ถุง", ปุ่มล็อก "หมูกำลังกิน… รอสักครู่" ✓
- กองอาหารในรางของ GoldenApple ถูกสร้าง/ซ่อนตาม FoodRemaining ✓ (ขยายขนาดขึ้นหลังทดสอบ: `FoodVisualScale`)

## ยังไม่ได้ทดสอบ / ค้าง
- **เหรียญไม่พอ** ในร้าน: ผู้เล่นทดสอบมี ~1.7M เหรียญ ทดสอบไม่ได้ (ใช้ `Economy.Transaction` เดิมที่ตรวจยอดอยู่แล้ว)
- ภาพท่าเท 10 แบบยังไม่ได้ถ่ายครบ (viewport ของ Studio ดำตอนถ่ายบางรอบ) — ทดสอบจริงแล้ว GoldenApple/RedApple ไม่มี error
- ไอคอนใหม่: เช็กซ้ำภายหลัง ContentProvider โหลดได้แล้ว (Success) — ควรเปิดดูใน Play อีกรอบ
- ระหว่างทดสอบมี session อื่น/ผู้ร่วมงานควบคุม Play client เดียวกัน (ตัวละครถูกนั่งม้านั่ง, เปิดหน้าหมู) ทำให้ผลบางรอบเป็น TooFar
- กรณีหมูนอน/อาบน้ำ/ถูกขาย/ผู้เล่นออก มีโค้ดรองรับ (ปลุก, ข้าม+คืนถุง, CancelForPlayer) แต่ยังไม่ได้ทดสอบแยกทีละกรณี
- ผลต่อเศรษฐกิจ: ความอิ่ม (Hunger) จะฟื้นเฉพาะตอนให้อาหาร (ต้องใช้ N ถุง) — ทีมควรตัดสินใจเรื่องสมดุลราคา/อัตราหิว

## วิธีย้อนกลับ
คัดลอกสคริปต์จาก `ServerStorage.Backups.Feeding_2026-12-08` กลับไปที่ `OriginalPath` (เปิด Enabled), ลบ `FeedingManager` และ `FoodPieces`

## แก้ P025 ไม่กินอาหาร (2026-12-09)
- **อาการ**
  - เทอาหารในคอกที่มี P025 (Christmas Magic Sleigh Pig ×2.8) แล้วได้ `LastFeedResult` = Done:4/6 หรือ 5/6
  - P025 เดิน (PigState=Walking) แต่ MoveSpeed=0 ค้างห่างราง ~5 stud จนครบ SeekTimeout 20 วิ แล้วถูกข้ามคิวและได้ถุงคืน
- **สาเหตุ**
  - `PigAI.Move` เช็กสิ่งกีดขวางด้วย `Spherecast(radius 1.22 × rigScale, สูง 1.42 × rigScale)`
  - สำหรับ ×2.8 ทรงกลมกว้าง 3.4 stud ซึ่งชน `SM_FoodWaterStation_Mesh` ก่อนถึงจุดกิน (log ฝั่ง server ยืนยันว่า hit=SM_FoodWaterStation_Mesh ทุก tick)
  - `Route.Find` ใช้ขนาดปกติตอนหาเส้นทาง จึงได้เส้นทาง แต่ตอนเดินจริงถูกบล็อก
  - rig `P025_SleighPig` มีแค่ Pig_Idle / Pig_Run / Pig_AirRun / Transform / Sleigh_Fly ไม่มี Eat (P030 ก็ไม่มี) จึงยืนเฉยตอนกิน
- **แก้**
  - `PigAI`
    - `CARE_FINAL_APPROACH = 3.5` และ `CARE_CAST_SCALE_MAX = 1.2`
    - เมื่อเดิน care route และเหลือระยะ ≤ 3.5 × ขนาดหมู ใช้ `castScale = min(rigScale, 1.2)` ทั้ง Spherecast และ Route.Clear ของ detour
  - `PigAI.RequestAction` / `RequestAeroPet`: ปฏิเสธ AeroJetShow / SleighShow / TigerShow ถ้า `brain.FeedHold`
  - `PigAI.Decide`: ระหว่าง FeedHold ล้าง `SleepAfterAeroJet` / `AeroJetAfterWake`
  - `FeedingManager.FeedTrough`: `AI.CancelAction` ถ้ามี action/โชว์ค้างอยู่ จากนั้น client จะพากลับเป็นร่างหมูเอง (ร่อนลงแล้ว Transform_ToPig)
  - `FeedingManager.stepSession` (Seeking): ถ้ามี action อื่นที่ไม่ใช่ Eating ค้างอยู่ ยกเลิกก่อนแล้วค่อย SeekCare
  - `PigCareService.Pet`: หมูที่อยู่ในคิวลูบไม่ได้ (CareBusy) กันโชว์และกัน Happy แทรก
  - `ImportedPigSkin.applyEatPose`
    - ซ้อนท่าบน Pig_Idle: ลำตัวก้ม 8° และหัวก้ม ~32° ±6° (ใช้ bone `Head`/`Head_CTRL`)
    - เคี้ยวด้วย bone `Mouth`/`Jaw_CTRL`
    - หมุนรอบแกนขวาของหมู ใช้กับ P025 (stepSleigh) และ P026/P030 (stepMechaTiger/V2) เฉพาะตอนเป็นร่างหมู
- **สำรอง**: `ServerStorage.Backups.FeedingP025Fix_2026-12-09` (PigAI, FeedingManager, ImportedPigSkin, PigCareService ก่อนแก้)
- **ทดสอบหลังแก้**
  - P025 ตัวเดียว: RiceBran 3 รอบ ได้ Done:1/1 ทุกรอบ (38.6 → 40.1 → 41.6 → 43.1 kg)
  - P025 ตัวเดียว: SweetCorn +6 kg
  - P025 + P001 ×3: Done:4/4 สองรอบ (P025 ได้คิวแรกรอบหนึ่ง และคิวสุดท้ายอีกรอบ)
  - ท่ากิน: bone Snout สูงจาก root 2.56 → 1.19 stud ระหว่าง Eating
- **ยังไม่ได้ทดสอบ**
  - ดูภาพท่ากินด้วยตา
  - P023 / P030 ใน Play
  - เทอาหารตอนโชว์ Sleigh กำลังบิน
- **ย้อนกลับ**: ลบสคริปต์ทั้ง 4 แล้ว copy จาก `ServerStorage.Backups.FeedingP025Fix_2026-12-09` กลับที่เดิม (PigAI/FeedingManager/PigCareService อยู่ใน `ServerScriptService.Pigs`, ImportedPigSkin อยู่ใน `ReplicatedStorage.Shared.Modules`)
