# Hand-off: ลบโบนัสนินจาจาก P021 + เลิกขายอาหารหมูพื้นฐาน (2026-12-13)

Place: [BETA TEST] HAPPY PIG FARM (117448148254928) — saved TeamCreate **v501**, ยังไม่ publish

## 1. โบนัสนินจาของ P021
- เดิม P021 = Ninja Hog (ถูกถอดไปแล้ว) ตอนนี้ P021 = Celestial Star Princess Pig
- โค้ดที่ยังให้โบนัส: `ReplicatedStorage.Shared.Modules.PigStats` → `ComputePower` บรรทัด ~165
  ```lua
  if pig.BreedId == "P021" then power *= AdventureConfig.NinjaCritBonus end
  ```
  ลบออกแล้ว (แทนด้วยคอมเมนต์) — `ComputePower` ใช้ทั้งผจญภัยและบอส จึงหายจากทั้งสองที่
- ค้นหา `IsNinja` / `Ninja` ทั้งเกม: ไม่มีใน AdventureService / CoopBossService / FestivalGachaService แล้ว
- ทดสอบ: P021 Adult, Health 100, ไม่มีสเตตัส → ก่อน 162, หลัง 116 (= 80 × 1.45)
- `AdventureConfig.NinjaCritBonus` ยังอยู่ (ไม่มีใครอ่าน) เพื่อไม่ให้สคริปต์อื่นที่อาจอ้างพัง

## 2. "อาหารหมูพื้นฐาน" (I001, 20 Coin, ไอคอนข้าวโพด)
- นิยามที่ `ReplicatedStorage.Shared.Config.ItemRegistry.I001`
- ร้านที่โชว์: `PigMarketUI` (ร้านลิลี่ แท็บ ITEMS) — กรอง `item.ForSale ~= false`
- server ซื้อ: `ServerScriptService.Services.PigService` `BuyItem` — ปฏิเสธเมื่อ `ForSale==false`
- ความผูกพัน (จึงไม่ลบ item ทิ้ง):
  - `RewardsConfig.Codes.WELCOME` → I001 ×3 (โค้ดผู้เล่นใหม่)
  - `RewardsConfig.Playtime[2]` → I001 ×3
  - `AdventureConfig.Stages[1].DropItemId = "I001"`
  - `PigCareConfig.Foods.RiceBran.LegacyItemIds = {"I001"}` → FeedingManager นับ I001 เป็นรำข้าวและหักได้
  - GameHUD กระเป๋า (bag) แสดงเมื่อมีของ, Admin GiveItem
- อาหารที่ผู้เล่นใหม่ซื้อได้แทน: รำข้าว I016 (10 Coin) และอาหาร I017–I025
- การแก้: เพิ่ม `ForSale=false` ให้ I001 เท่านั้น

## 3. สำรอง
`ServerStorage.Backups.P021NinjaFood_2026-12-13`: PigStats, AdventureConfig, ItemRegistry, Localization (ต้นฉบับก่อนแก้)

## 4. ทดสอบ (Studio Play)
- ร้านลิลี่ → ITEMS หน้า 1: รำข้าว, ผักกาดสด, ข้าวโพดหวาน, แครอทกรอบ, ฟักทองหวาน, แอปเปิลแดง
- หน้า 2: มันเทศอบ, อาหารเม็ดพรีเมียม, เห็ดทรัฟเฟิล, แอปเปิลทองคำ, ยารักษา, โพชั่นเร่งโต — ไม่มีอาหารหมูพื้นฐาน (เดิมอยู่ระหว่างแอปเปิลทองคำกับยารักษา)
- `PigMarket:InvokeServer("BuyItem","I001",1)` → `false, "Invalid"`
- Admin GiveItem I017 ×10 → ClaimAll → `PigCareStation:InvokeServer(1,"Food","FreshCabbage")` → `FeedStarted:FreshCabbage:5`
- Console: ไม่มี error จากสคริปต์เกม (มีแต่คำเตือน TexturePack ของ Studio)
- ภาพ: `docs/screenshots/shop_2026-12-13/FarmShop_Items_Page1.jpg`, `FarmShop_Items_Page2_NoBasicFeed.jpg`

## 5. ค้าง
- ข้อความ UI/NPC ที่ยังพูดถึง Ninja Hog (Localization: GameSubtitle, Tip2, NinjaHogTag, GachaSubtitle, GachaRates, CodePlaceholder; NPCConfig Greeting) — ไม่กระทบเกมเพลย์
- Publish: เจ้าของกดเอง
