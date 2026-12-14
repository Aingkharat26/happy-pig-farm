# Hand-off: ระบบผสมพันธุ์ตามสเปค Gene Score (2026-12-14)

Studio: "[BETA TEST] Raise a Piggy!" (placeId 117448148254928), TeamCreate **v634**, ยังไม่ publish
สเปคที่ใช้: `breeding_and_gene_system_spec.md` (owner ส่งมา 2026-12-14)

## ปัญหาเดิม
- `ReplicatedStorage.Shared.Modules.BreedingLogic` (สูตร Gene Score ตามสเปค) มีอยู่แล้ว แต่ไม่มีสคริปต์ไหนเรียกใช้
- ระดับลูกหมูจริงมาจาก `PigBreedingService.ResolveOffspring` ซึ่งใช้ "โอกาสกลายพันธุ์" + "เลื่อนขั้น"
  - ยีน Lv.3 ทำให้กลายพันธุ์ 92% และสุ่ม Secret 18% / Legendary 37% / Special 25% / Epic 20% โดยไม่ดูระดับพ่อแม่
  - Secret ไม่มีหมู จึงตกเป็น Legendary
  - Legendary + Common: เลื่อนขั้นจาก Legendary ไป Secret (ว่าง) จึงได้ Legendary ทุกครั้งที่กลายพันธุ์
  - ถ้าไม่กลายพันธุ์ ได้สายพันธุ์ของพ่อหรือแม่ 50/50
- อัตราเดิม (มีโบนัสอีเวนต์ FEST_WINTER_FROST +0.12):

| คู่ | Legendary ต่อตัว |
| --- | --- |
| Common + Common + ยีน Lv.3 | ~50.6% |
| Legendary + Common (ไม่ใช้ยีน) | ~68% |
| Legendary + Common (มีเครื่องราง I005) | ~80% |

## สิ่งที่เปลี่ยน

### 1. `ReplicatedStorage.Shared.Modules.BreedingLogic`
repo: `src/Shared/Modules/BreedingLogic.lua`
- ตัวเลขในสเปคไม่เปลี่ยน
- `validateRarity` รับ `"Legendary"` ได้ (แปลงเป็น `"Legend"`)
- `RollPigRarity(...)` และ `GetChances(...)` เพิ่มพารามิเตอร์ตัวที่ 5 `availableTiers`
  - ระดับที่ไม่อยู่ใน set จะได้น้ำหนัก 0 (ตอนนี้คือ Secret ที่ยังไม่มีหมู)
  - Common ได้น้ำหนักเสมอ
- `GetChances` คืนค่า `chances, luckMultiplier`
- ฟังก์ชันใหม่:
  - `ToLogicRarity`, `ToRegistryRarity`: แปลง Legendary ↔ Legend
  - `IsBreedablePig`
  - `BuildAvailableTiers(registry)`
  - `RARITY_ORDER`

### 2. `ServerScriptService.Pigs.PigBreedingService`
repo: `src/Server/Pigs/PigBreedingService.lua` (เพิ่มเข้า repo ครั้งแรก)
- **ระดับลูกหมูมาจากที่เดียว:**
  `BreedingLogic.RollPigRarity(ระดับพ่อ, ระดับแม่, potionLevel, hasLuckyPass, AVAILABLE_TIERS)`
  จากนั้นสุ่มสายพันธุ์ 1 ตัวจาก `TIER_POOLS` ของระดับนั้น (ไม่รวม Limited)
- `potionLevel` = `GeneTier` ของไอเทมที่ผู้เล่นเลือก: I010 = 1, I011 = 2, I012 = 3, ไม่เลือก = 0
  - ขวดถูกใช้เฉพาะตอนผู้เล่นเลือก เหมือนเดิม
- `hasLuckyPass` = `player:GetAttribute("HasLuckyPass") == true`
  - ตอนนี้ยังไม่มี gamepass Lucky Pass ในเกม จึงเป็น false เสมอ
  - ถ้าจะทำ pass ให้ตั้ง attribute นี้ตอนผู้เล่นเข้าเกม/ซื้อ
- `Genetics.BreedSource`: เป็น `"TierMutation"` เมื่อระดับลูกสูงกว่าพ่อแม่ทั้งคู่ ไม่อย่างนั้นเป็น `"Inherited"` (UI ใช้ป้ายเดิม)
- Secret recipe ยังทำงานเหมือนเดิม (ตอนนี้ไม่มีสูตร) แต่เงื่อนไข GeneChance ใช้ยีนอย่างเดียว ไม่มีเครื่องรางแล้ว
- **ที่ลบออก:**
  - โบนัสกลายพันธุ์จากอีเวนต์ (`LiveOpsConfig ... BreedingMutationBonus`) เลิกใช้ใน breeding และลบ require LiveOpsConfig ออกจากไฟล์นี้ ค่าใน LiveOpsConfig ยังอยู่
  - การใช้เครื่องราง I005 อัตโนมัติ: **ไม่หัก I005 แล้ว** และไม่มีผลกับโอกาส
  - โอกาสกลายพันธุ์พื้นฐาน 0.24 / 0.48 และค่ายีน 0.45 / 0.70 / 0.92
  - การเลื่อนขั้น `nextRarityTier` และ roll2 / roll3
  - การสืบสายพันธุ์พ่อหรือแม่ 50/50 (`FatherBreedProbability` ไม่ถูกใช้แล้ว)
- `PigStats.InheritFromParents` (สเตตัส/Potential ที่ใช้ geneTier) ไม่ได้แก้

### 3. `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`
ไฟล์นี้ไม่มีใน repo ด้านล่างคือ patch ทั้งหมดที่ใช้

```lua
-- (a) ใต้ local PigStats = require(Shared.Modules.PigStats)
local BreedingLogic = require(Shared.Modules.BreedingLogic)
local breedAvailableTiers = BreedingLogic.BuildAvailableTiers(registry) -- same tier set the server rolls with

-- (b) breeding.State.Size = UDim2.new(1, -28, 0, 34)  ->  UDim2.new(1, -28, 0, 40)

-- (c) ใน updateBreedPrediction: แทน breeding.State.Text เดิม
		-- Rarity odds: exactly the server's BreedingLogic.GetChances inputs (parents' rarity, potion level, Lucky Pass, available tiers)
		local pInfo = registry.ById[breedPrimaryData.BreedId]
		local mInfo = registry.ById[breedPickData.BreedId]
		local hasLuckyPass = game:GetService("Players").LocalPlayer:GetAttribute("HasLuckyPass") == true
		local chances, luck = BreedingLogic.GetChances(
			BreedingLogic.ToLogicRarity(pInfo and pInfo.Rarity), BreedingLogic.ToLogicRarity(mInfo and mInfo.Rarity),
			geneTier, hasLuckyPass, breedAvailableTiers
		)
		local short = { Common = "C", Uncommon = "U", Rare = "R", Epic = "E", Legend = "L", Special = "SP", Secret = "SC" }
		local parts = {}
		for _, rName in ipairs(BreedingLogic.RARITY_ORDER) do
			local pct = chances[rName] or 0
			if pct > 0 then
				table.insert(parts, ("%s %s%%"):format(short[rName] or rName, if pct < 10 then ("%.2f"):format(pct) else ("%.1f"):format(pct)))
			end
		end
		breeding.State.Text = ("%s Power %d–%d ★%d–%d (Gen %d)%s\n%s ×%.2f · %s"):format(
			tr("PredictedBaby"), pred.MinPower, pred.MaxPower, pred.MinPotential, pred.MaxPotential,
			pred.NextGeneration, recTxt, if language == "en" then "Luck" else "โชค", luck, table.concat(parts, " · ")
		)

-- (d) หัว GenePanel
--   EN: "Gene Potion (Optional — adds Gene Score, boosts Rare–Secret luck!)"
--   TH: "เลือกใช้น้ำยายีน (ไม่บังคับ — เพิ่มคะแนนยีน ลุ้นหมู Rare–Secret!)"
-- (e) local chanceText = { I010 = "+15", I011 = "+35", I012 = "+70" }   (เดิม 45% / 70% / 92%)
```

ตัวอย่างบรรทัดที่หน้าผสมพันธุ์แสดง:
`โชค ×2.40 · C 56.4% · U 20.8% · R 16.7% · E 4.79% · L 1.04% · SP 0.31%`

### 4. คำอธิบายขวดยีน
- `ReplicatedStorage.Shared.Config.ItemRegistry` I010 / I011 / I012: แก้ `Desc` / `DescTH` เป็น "+15/+35/+70 คะแนนยีน (โชค Rare–Secret x1.3/x1.7/x2.4)"
  - ฟิลด์ `MutationChance` / `PreferLegendary` ยังอยู่ แต่ไม่มีโค้ดไหนอ่าน
- `GameHUD` ตาราง desc I010–I012: แก้แบบเดียวกัน (repo `src/Client/UI/GameHUD.client.lua` ก็แก้ 3 บรรทัดนี้ แต่ไฟล์ใน repo เป็นสำเนาเก่ากว่าใน Studio)

## สิ่งที่สำรองไว้
`ServerStorage.Backups.BreedingSpec_2026-12-14` มีฉบับก่อนแก้ของ:
- PigBreedingService
- BreedingLogic
- PigInspectController (รวมงาน PigRename แล้ว)
- ItemRegistry
- GameHUD

## สิ่งที่ทดสอบแล้ว
`GetChances` เทียบกับการสุ่ม `RollPigRarity` 10,000 ครั้ง (ใช้ tier ที่มีหมูจริง ไม่มี Secret):

| คู่ | Luck | Legend (คำนวณ / สุ่ม) | อื่นๆ (คำนวณ) |
| --- | --- | --- | --- |
| Common + Common + Lv.3 | ×2.40 | 1.04% / 1.17% | Special 0.31%, Epic 4.79%, Rare 16.66% |
| Legendary + Common (ไม่ใช้ยีน) | ×1.90 | 0.87% / 0.94% | |
| Legendary + Common + Lv.3 | ×3.30 | 1.32% / 1.42% | |
| Common + Common (ไม่ใช้ยีน) | ×1.00 | 0.50% | ตรงกับ base weight |

- ตัวอย่างในสเปค (Secret + Secret + Lv.3 + Pass, ไม่กรอง tier): C 32.66 / U 12.06 / R 40.20 / E 11.56 / L 2.51 / SP 0.75 / SC 0.25 **ตรงกับสเปคทุกค่า**
- Play mode, temp Script เรียก `PigBreedingService.ResolveOffspring` ของจริง 3,000 ครั้ง (L001 x C001)
  - ได้ Legendary 28 (0.93%), Special 7, Epic 120, Rare 467, Uncommon 649, Common 1729
  - ไม่มี error
- ฝั่ง Client: PigInspectController โหลดได้ (GenePanel สร้างแล้ว, State สูง 40) ไม่มี error
  - ทดสอบ format ข้อความ % แล้ว

## สิ่งที่ยังค้าง
- ยังไม่ได้กดผสมจริงผ่าน UI ด้วยหมูของผู้เล่น จะได้ไม่แตะเซฟและเหรียญจริง
  - ทดสอบ `ResolveOffspring` ตรงๆ แทน ส่วน `Begin` เปลี่ยนแค่เรื่องตัด I005 + ส่ง hasLuckyPass
- ยังไม่มี gamepass Lucky Pass
- ยังไม่ publish
- BreedList ใน PigService ยังส่ง `HasCharm` ไป client (ไม่มีผล)
- ข้อความ `PigInformationText` "กลายพันธุ์เลื่อนระดับสายพันธุ์" ยังใช้เป็นป้ายของลูกที่ระดับสูงกว่าพ่อแม่

## วิธีทำต่อ / ย้อนกลับ
- ปรับตัวเลข: แก้ตาราง `BASE_WEIGHTS` / `GENE_SCORES` / `POTIONS` ใน BreedingLogic ที่เดียว ทั้ง server และ UI จะตามกันเอง
- เพิ่มหมู Secret ใน PigBreedRegistry แล้ว Secret จะเริ่มสุ่มได้เอง (`BuildAvailableTiers`)
- ย้อนกลับ: เอาสคริปต์จาก `ServerStorage.Backups.BreedingSpec_2026-12-14` มาแทน Source เดิม
