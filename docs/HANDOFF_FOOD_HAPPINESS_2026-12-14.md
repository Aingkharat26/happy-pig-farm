# Hand-off — หมูกินอาหารแล้วความสุขเพิ่มตามระดับอาหาร (2026-12-14)

Place: [BETA TEST] Raise a Piggy! (placeId 117448148254928) — บันทึก TeamCreate **v615**, ยังไม่ publish
คำสั่ง owner: "เพิ่มระบบกินข้าวแล้วเพิ่มค่าความสุขหมูด้วย ค่าความสุขที่เพิ่มขึ้นจะแตกต่างกันตามระดับอาหารที่ให้"

## สิ่งที่เปลี่ยน
เดิม `FeedingManager.serve()` บวกความสุข +4 เท่ากันทุกอาหาร. ตอนนี้แต่ละอาหารมีช่อง `Happiness` ใน
`PigCareConfig.FoodMenu` และ `serve()` บวกค่านั้นตอนหมูกินเสร็จ 1 มื้อ (clamp 0–100).
ถ้าอาหารไหนไม่มีค่า → ใช้ `FeedingManager.Config.HappinessGain = 4` เหมือนเดิม.

| ระดับ | อาหาร | ItemId | ราคา | +kg | +ความสุข |
|---|---|---|---|---|---|
| 1 | RiceBran รำข้าว | I016 | 10 | 0.5 | 3 |
| 2 | FreshCabbage ผักกาดสด | I017 | 25 | 1.0 | 5 |
| 3 | SweetCorn ข้าวโพดหวาน | I018 | 60 | 2.0 | 7 |
| 4 | CrunchyCarrot แครอทกรอบ | I019 | 120 | 3.5 | 9 |
| 5 | SweetPumpkin ฟักทองหวาน | I020 | 220 | 5.5 | 12 |
| 6 | RedApple แอปเปิลแดง | I021 | 400 | 8.5 | 15 |
| 7 | BakedSweetPotato มันเทศอบ | I022 | 750 | 13.0 | 18 |
| 8 | PremiumPellets อาหารเม็ดพรีเมียม | I023 | 1400 | 20.0 | 22 |
| 9 | BlackTruffle เห็ดทรัฟเฟิล | I024 | 2800 | 32.0 | 26 |
| 10 | GoldenApple แอปเปิลทองคำ | I025 | 5500 | 50.0 | 30 |

## ไฟล์ / ตำแหน่งในเกม (comment `[FoodHappiness 2026-12-14]`)
| Studio | repo |
|---|---|
| `ReplicatedStorage.Shared.Config.PigCareConfig` — `FoodMenu[x].Happiness` | `src/Shared/Config/PigCareConfig.lua` (ใหม่) |
| `ServerScriptService.Pigs.FeedingManager` — `serve()`, `showGainBillboard(model, gain, happy)`, `Config.HappinessBillboardColor` | `src/Server/Feeding/FeedingManager.lua` |
| `ServerScriptService.Pigs.PigCareService` — nil-safe `tier.Happiness/WeightBonus/GrowthBoost` | `src/Server/Pigs/PigCareService.lua` |
| `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD` — ป้าย `HappyBadge` บนการ์ดอาหาร | `src/Client/UI/PigCareHUD.client.lua` |

ไฟล์ใน repo export จาก Studio ทั้งไฟล์ (ตรวจ checksum ตรงกับ Studio แล้ว) — FeedingManager ใน repo เดิมเป็นเวอร์ชันเก่า
จึงมีการเปลี่ยนแปลงอื่นจาก 2026-12-13 ติดมาด้วย (ให้หมูกินพร้อมกัน, kg ไม่คูณตามความหายาก, นับเฉพาะหมูที่ความอิ่ม ≤ 50%).

## ความสุขไม่ถูกบวกซ้ำ
- `PigCareService.grantPourBonusToFarmPigs` (โบนัสตอนเท, เคยบวก `tier.Happiness × 0.5`) — ไม่มีที่ไหนเรียกแล้วตั้งแต่ระบบคิว 2026-12-08
- ทางกินรางแบบเก่าใน `Care.Step` (`tier.Happiness`) — `prioritize()` คืน Food = false เสมอ จึงไม่ทำงาน
- ทั้งสองจุดแก้ให้ไม่ error ถ้า tier เป็นอาหาร FoodMenu (`or 0`) เผื่อมีคนเปิดใช้อีก

## ป้ายลอย / UI
- ป้ายเหนือหัวหมูตอนกินเสร็จ: บรรทัดบน "+X.XX kg" (เขียวเดิม) + บรรทัดล่าง "+N ความสุข" สีชมพู (255,136,196); ป้ายสูง 76px (เดิม 46px)
- การ์ดเลือกอาหารใน PigCareHUD: ป้ายชมพู 76×20 "+N ความสุข" (EN "+N Happy") อยู่ใต้ป้าย "+kg" มุมขวา; ข้อความ "มี N ถุง" แคบลงเพื่อไม่ทับ

## สำรอง
`ServerStorage.Backups.FoodHappiness_2026-12-14` — FeedingManager, PigCareService, PigCareConfig, PigCareHUD (ก่อนแก้; HUD ถูกปิด Enabled)

## ทดสอบ (Studio Play, Farm 1, หมู 6 ตัว)
ตั้ง Hunger 20 / Happiness 40 ทุกตัวแล้วเรียก `FeedingManager.FeedTrough` ผ่าน Script ชั่วคราว (ลบแล้ว)
- RiceBran: Done 6/6, ทุกตัว Happy +3 (HappyBefore ≈ 39.1–39.6 → 42.1–42.6), +0.5 kg
- GoldenApple: Done 6/6, ทุกตัว Happy +30 (≈ 39.6 → 69.6), +50 kg
- RedApple: ป้ายลอย "+8.50 kg" / "+15 ความสุข" ขนาด 160×76; attribute Happiness บนโมเดล 40 → 54
- Client: การ์ด 10 ใบ แสดง +3, +5, +7, +9, +12, +15, +18, +22, +26, +30
- Output: ไม่มี script error (มีแค่ warning TexturePack เดิม)
(ค่าก่อนกินต่ำกว่า 40 เล็กน้อยเพราะ decay ปกติระหว่างหมูเดินมาที่ราง)

## ยังค้าง / ทำต่อ
- publish (owner ทำเอง)
- ปรับสมดุล: แก้ตัวเลขที่ `PigCareConfig.FoodMenu[x].Happiness` ได้เลย ไม่ต้องแก้ที่อื่น
- ย้อนกลับ: copy 4 สคริปต์ใน Backups กลับตำแหน่งเดิม
