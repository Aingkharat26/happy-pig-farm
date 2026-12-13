# Hand-off: ตรวจระบบเศรษฐกิจ + เพลเทส (2026-12-13)

> **อ่านอย่างเดียว**: ไม่ได้แก้สคริปต์ ไม่ได้ Save/Publish place เพลเทสใน Studio ใช้ข้อมูลในหน่วยความจำ (`PigDataStore:71` → `backend = nil` ใน Studio) จึงไม่เขียนทับเซฟจริง
> Place: `[BETA TEST] Raise a Piggy!` (placeId 117448148254928)

## 1. ช่องโหว่ที่ทำเงินเกินการเลี้ยงหมูหลายสิบเท่า (แก้ก่อน)

| # | ช่องโหว่ | ตัวเลข | ที่มา (script:line) |
|---|---|---|---|
| 1 | ยาเร่งโตแบบ flat + หมู Legendary | ซื้อ P022 (10,000) + ยา Lv.3 `I008` ×3 (380/ขวด, +3600 วิ/ขวด; Legendary ใช้ 10,800 วิ) → โตเต็มวัยทันที 30 kg → โรงงาน Lv1 = 49,875 → **กำไร ~38.7k/รอบ ไม่ถึงนาที**; ถ้าป้อน Golden Apple จนตัวคูณน้ำหนักเต็ม ~118k/ตัว → หลายล้าน/ชม. (คำนวณจากโค้ด) | `FarmUpgradeAndFactoryService:722-786`, `ItemRegistry` (I004 +300 วิ/100, I007 +1200 วิ/220, I008 +3600 วิ/380), `PigGrowthConfig:18` |
| 2 | Adventure คูลดาวน์ 15 วิ ไม่จำกัดรอบ | Stage 4 = 750 ทุก 15 วิ = **180,000/ชม.** (+Gene Lv.2 55%); Stage 1 ใช้ P001 ตัวเดียว (power 85) = 140/15 วิ = 33,600/ชม.; ใช้หมูใน InStorage ได้ | `AdventureService:80-124`, `AdventureConfig:11, 25-66` |
| 3 | โค้ด / รางวัลออนไลน์ / โควตา Santa เก็บใน memory | ย้ายเซิร์ฟรับซ้ำ: โค้ด 4 อัน = 3,050 + ไอเทม; ออนไลน์ 2,650/เซิร์ฟ; Santa 20 ชิ้น/รอบ/เซิร์ฟ | `RewardsAndAdminService:43-45, 125-154`, `ChristmasEventServer:76, 204-213` |
| 4 | เลื่อน P025 | วัดจริง 2 โชว์/115 วิ เก็บ 13 เหรียญ = 2,351 → **~1,200/นาที ≈ 70k/ชม./ตัว** (เหรียญละ 100-500, 7 เหรียญ/โชว์, CD 45-75 วิ) | `SleighCoinService:20-24, 73-82`, `PigConfig:91-92`, `PigAI:189-201` |

## 2. ค่าปัจจุบัน

**เงินเริ่มต้น / ทั่วไป** — `PigEconomyConfig:2-3`
- StartingCoins 1000 (ซ้ำกับ `GameConfig:4` Gold=1000), MaxCoins 1e9, FarmCapacity 5, ProtectLastPig, MaxPurchase 20, MaxStack 999

**ราคาหมู** — `PigEconomyConfig:4`
- Common: P001 200, P003 250, P004 250, P005 300, P006 300
- Uncommon: P002 450, P007 500, P008 500, P009 550, P010 550
- Rare: P011 1200, P012 1400, P013 1500, P014 1600
- Epic: P015 3500, P016 3800, P017 4200, P018 4500
- Legendary: P019 8000, P020 9000, P022 10000
- ไม่มีราคา (ขายตลาดไม่ได้, โรงงานใช้ fallback BasePower×12 = 960-1200): P021 (Special), P023/P025/P030 (Limited)

**ขายตลาด** — `PigService:530-539`: ราคา × (SaleBase 0.5 + SaleGrowth 1.3 × progress) → โตเต็มวัย ×1.8, ไม่ขึ้นกับน้ำหนัก, หมูโดนพิษ ×0.6

**โรงงานแปรรูป** — `FarmUpgradeAndFactoryService:168-188`
- payout = ราคา × 1.25 × rarity × weightMult × (1 + โบนัสโรงงาน%)
- rarity (`PigEconomyConfig:7-9`): C 1.00, U 1.35, R 1.85, E 2.60, L 3.80, Special 4.60, Secret 5.50, Limited 5.00
- weightMult = clamp(0.75 + (kg/30 − 0.75) × 1.2, 0.75, 2.50) (เต็มที่ ~66 kg)

**อัปเกรดฟาร์ม** — `PigEconomyConfig:10-16`: L1 5 ช่อง 0 | L2 7 ช่อง 25,000 | L3 9 ช่อง 150,000 | L4 12 ช่อง 650,000 | L5 15 ช่อง 2,500,000 (FactoryBonusPct 0/10/20/30/45 — ไม่ถูกใช้)
**อัปเกรดโรงงาน** — `PigEconomyConfig:17-23`: L1 0 (0%, 20 วิ, 1 ช่อง) | L2 20,000 (+3%, 16 วิ, 2) | L3 120,000 (+6%, 12 วิ, 3) | L4 550,000 (+10%, 8 วิ, 4) | L5 2,000,000 (+15%, 5 วิ, 6)

**เวลาโต (Juvenile / Adult)** — `PigGrowthConfig:13-22`: Common 3m/8m, Uncommon 7m30s/20m, Rare 17m/45m, Epic 33m45s/1h30m, Legendary 1h7m30s/3h, Special 2h15m/6h, Secret 4h30m/12h, Limited 9h/24h
- อัตราตามการดูแล (`PigGrowthConfig:31-32`): Excellent ×1.5, Normal ×1, Poor ×0.75, VeryPoor ×0.4, หิว/กระหายวิกฤต (≤15) = 0
- VIP ×1.5 ฝังใน `PigProgression:91-92` (`GameConfig:14` GrowthMultiplier ไม่ถูกใช้)
- ค่าลดต่อนาที (`PigCareConfig:2`): Hunger 10, Thirst 12, Cleanliness 3.5, Happiness 3
- น้ำหนัก (`PigGrowthConfig:36-38`): แรกเกิด 0.8-1.2 kg, Target 30, Maximum 34 (เพดาน ×1.5 ใช้กับน้ำหนักจากการโตเท่านั้น; น้ำหนักจากอาหารไม่มีเพดาน `PigProgression:139-144`)

**อาหาร** — `PigCareConfig:12-23` / `ItemRegistry:19-28` (ราคา / +kg / เหรียญต่อ kg)
- I016 รำข้าว 10 / 0.5 / 20 · I017 ผักกาด 25 / 1.0 / 25 · I018 ข้าวโพด 60 / 2.0 / 30 · I019 แครอท 120 / 3.5 / 34 · I020 ฟักทอง 220 / 5.5 / 40
- I021 แอปเปิลแดง 400 / 8.5 / 47 · I022 มันเทศอบ 750 / 13 / 58 · I023 Premium Pellets 1400 / 20 / 70 · I024 Truffle 2800 / 32 / 88 · I025 Golden Apple 5500 / 50 / 110
- FeedTiers เดิม (`PigCareConfig:44-73`): Standard 25, Veggie 60, Honey 140, Royal 280

**ไอเทมอื่น** — `ItemRegistry`: I002 ยา 50, I004 ยาเร่งโต Lv.1 100 (+300 วิ), I007 Lv.2 220 (+1200 วิ), I008 Lv.3 380 (+3600 วิ), I009 Lv.4 99 R$ (โตทันที; แพ็ก 3 = 249 R$, 5 = 389 R$), I010/I011/I012 ยีน 300/600/1200, I003 ยาพิษ 5 R$

**ผสมพันธุ์** — `PigBreedingConfig:25`: ค่าธรรมเนียม 200, 30 นาที, คูลดาวน์ 1 ชม., ได้ลูก 1 ตัว
**สมุดภาพ** — `PigBreedingConfig:4-6`: 3 สายพันธุ์ = 300 + I010, 6 = 800 + I013×2, 10 = 2,500 + I012
**รีโรลค่าสถานะ** — `PigConfig:57-62`: ล็อก 0/1/2/3 = 100/250/500/1000 เหรียญ + ยา 1/2/3/5
**Festival Gacha** — `FestivalGachaService:6`: 350 เหรียญ/ครั้ง

**แหล่งเงินอื่น**
- โค้ด (`RewardsConfig:11-36`): WELCOME 500, HAPPYPIG 1000, NINJAHOG 300, PRANKTIME 250
- ออนไลน์ (`RewardsConfig:39-45`): 1 นาที 200, 5 นาที 300, 12 นาที 500, 20 นาที 650, 30 นาที 1000
- Daily Quest (`DailyQuestConfig`): 150 / 250 / 200 / 500
- Expedition (`ExpeditionConfig:43-105`, `ExpeditionService:335-339`): BaseCoins 80/180/360 (ค่าเข้า 0/40/100) × ตัวคูณเวลา 1/2.4/5.2/12.5 (5m/30m/2h/8h) × ทีม (1 + 0.25 ต่อหมูที่เพิ่ม) × 1.25 ถ้าพลังถึงเกณฑ์ × event (`LiveOpsConfig` 1.2-1.3); ไปพร้อมกันได้สูงสุด 3 ทีม
- Coop (`CoopConfig`, `CoopBossService:392-393`): 240/520 × (1 + 0.35 ต่อผู้เล่นที่เพิ่ม)
- World Boss (`CoopBossService:467-505`): ตีครั้งละ 20-300 ทุก 25 วิ, ฆ่าได้ 600/1000 (MVP ×1.5), เกิดใหม่ 12 วิ
- Social (`SocialService:165-231`): ช่วยให้อาหาร 40/30 วิ, ช่วยรักษา 60/30 วิ, เชียร์ 35/25 วิ (คิดต่อเป้าหมาย ไม่มีเพดาน)
- Beta Thank You (`LaunchResetConfig:22-26`): 1000 + I004×2 + I010×1 (ResetEnabled=false)

**CandyCanes / Santa** — `ChristmasEventServer:32-44`: เปิดทุก 30 นาที, Active 180 วิ, ดรอปทุก 2.5 วิ, สูงสุด 80 ชิ้น, โควตา 20 ชิ้น/คน/รอบ, CandyCane = 1, GiftBox = 2 (attribute `Reward` ใน `ReplicatedStorage.EventAssets.DropItems`)

## 3. ผลเพลเทสจริง (Studio, VIP, Farm L2, Factory L4)
- ซื้อ P001: −200 ✔ ขายตอนเป็นลูกหมูทันที: 101
- การโต P001 (VIP): progress 0.104 ใน 30 วิ ที่ rate 2.25; Fullness ลด ~10/นาที, ต่ำกว่า 60 → rate ตกเหลือ 1.5; Juvenile ~70 วิ → Adult ≈ 3.6 นาที (VIP + ดีเยี่ยม) / 8 นาที (ปกติ)
- น้ำหนักตามการโต: 2.3 kg → 16.8 kg ที่ progress 0.51 → 30 kg ตอนโตเต็มวัย
- P001 โตเต็มวัย: ตลาด 360, โรงงาน 288 (ใช้เวลา 8.8 วิ, เหรียญ +288 ✔)
- ราคาโรงงานใน List: P014 4,273, P013 4,006, P012 3,739, P011 3,205, P021 6,375, P025 8,662; ตลาด P014 2,880; P021 ขายตลาดไม่ได้ (Unavailable)
- Adventure: Stage 1 ด้วย P001 power 85 → +140 ✔; Stage 4 ทีม power 620 → +750 + Gene Lv.2 ✔; กดซ้ำ → `Cooldown:14`
- Santa (เปิดผ่าน admin 90 วิ): เก็บ 19 ชิ้นใน 62 วิ = 25 CandyCanes
- เลื่อน P025: 2 โชว์/115 วิ, เหรียญเกิด 14 เก็บได้ 13 = 2,351 เหรียญ; หมูที่หิวจนวิกฤตจะไม่โชว์ (`PigAI:195-199`)
- ไม่มีรายได้ระหว่างยืนเฉย ๆ (เหรียญคงที่ระหว่างรอ)
- Console: ไม่มี error สคริปต์เกม; มีแค่ `Failed to upload TexturePack (Referenced Asset 5 NOT found)` และ `DataStore request was added to queue` ตอน join ใน Studio

## 4. ค่าขัดกันเอง
- Common ขายตลาด (×1.8) ได้มากกว่าโรงงาน (×1.31 ที่ 30 kg); Uncommon พอ ๆ กัน (×1.77); โรงงานคุ้มกว่าเฉพาะ Rare ขึ้นไป
- ค่า 1 kg ในโรงงาน = ราคา × rarity × 0.05 → P001 = 10 เหรียญ/kg (อาหารถูกสุด 20/kg ป้อนแล้วขาดทุนเสมอ), P022 = 1,900/kg (กำไร ~17 เท่า); ตลาดไม่สนน้ำหนักเลย
- คอมเมนต์บอกว่าน้ำหนักจากอาหารคูณตามความหายาก แต่ `FeedingManager:403` ตั้ง `mult = 1.0`
- `FarmUpgrades.FactoryBonusPct` ไม่ถูกใช้; `GameConfig.VIP.GrowthMultiplier` ไม่ถูกใช้
- ความจุฟาร์มนิยามไว้ 3 ที่: `PigConfig.FarmCapacity=16`, `PigEconomyConfig.FarmCapacity=5`, `FarmUpgrades`
- P021/P023/P025/P030 ไม่อยู่ใน PigPrices → ขายตลาดไม่ได้ แต่เข้าโรงงานได้
- สมุดภาพเขียน "10/10" แต่มี 25 สายพันธุ์
- Adventure ไม่กรองหมู InStorage
- CandyCanes ไม่มีที่ใช้ (ไม่มีสคริปต์ไหนเรียก `EconomyService.RemoveCandyCanes`, `EconomyService:129`)

## 5. ข้อเสนอปรับ (รอ owner เลือก, ยังไม่แก้)

| ระบบ | ปัจจุบัน | เสนอ |
|---|---|---|
| ยาเร่งโต | +3600 วิ flat | ลดตาม % เวลาโต (Lv1 10%, Lv2 20%, Lv3 35%) ใช้ได้สูงสุด 2 ขวด/ตัว + ห้ามเข้าโรงงานภายใน 10 นาทีหลังซื้อ |
| โรงงาน | ×1.25 × rarity (1.00…5.50) | ตัด ×1.25, rarity C2.0 U2.0 R2.1 E2.2 L2.4 Sp2.6 Se2.8 Lim2.8 (Common 30kg = 400 > ตลาด 360) |
| Adventure | CD 15 วิ ไม่จำกัด | CD 300 วิ, 40 รอบ/วัน, Stage4 750 → 400, ไม่ให้ใช้หมู InStorage |
| เลื่อน P025 | 100-500 × 7 เหรียญ CD 45-75 วิ | 30-120 × 3 เหรียญ CD 90-120 วิ (≈6k/ชม.) |
| โค้ด/ออนไลน์/Santa quota | memory | บันทึกใน PigDataStore |
| ฟาร์ม L2 / โรงงาน L2 | 25k / 20k | 8k / 6k, L3+ คงเดิม |
| Social | ไม่มีเพดาน | เพดาน 1,500 เหรียญ/วัน |
| CandyCanes | ไม่มีที่ใช้ | ร้านแลก: ยา 50 CC, ของแต่ง 100-300 CC, หมูอีเวนต์ 1,500 CC |

## สิ่งที่สำรองไว้
ไม่มี (ไม่ได้แก้อะไร)

## วิธีทำต่อ
owner เลือกข้อเสนอ → แก้ใน Studio ตามไฟล์:บรรทัดด้านบน → สำรองสคริปต์เดิมใน `ServerStorage.Backups` ก่อนแก้ → เพลเทสวัดเงิน/ชม. ซ้ำ
