# Hand-off: โพชั่นเร่งโต Lv.1–4 (2026-12-13)

Place 117448148254928 — saved TeamCreate **v554**, ยังไม่ publish

## สเปกจากเจ้าของ
| ระดับ | ผล | จ่ายด้วย |
|---|---|---|
| Lv.1 | ลดเวลาโต 5 นาที | Coin |
| Lv.2 | ลดเวลาโต 20 นาที | Coin |
| Lv.3 | ลดเวลาโต 1 ชั่วโมง | Coin |
| Lv.4 | โตเต็มวัยทันที | 99 Robux |

## ก่อน / หลัง
| Item | ก่อน | หลัง |
|---|---|---|
| I004 Lv.1 | GrowthBoostSeconds=300, 100 Coin | เหมือนเดิม; คำอธิบาย "ลดเวลาโตของน้องหมู 5 นาที!" |
| I007 Lv.2 | 1200 วิ, 220 Coin | เหมือนเดิม; คำอธิบาย "ลด… 20 นาที!" |
| I008 Lv.3 | 3600 วิ, 380 Coin | เหมือนเดิม; คำอธิบาย "ลด… 1 ชั่วโมง!" |
| I009 Lv.4 | InstantAdult, RobuxPrice=99, DevProduct 3739719274 (ราคาจริงบน Roblox 99 R$) | เหมือนเดิม |

ตัวเลขทั้งหมดตรงสเปกอยู่แล้ว ที่แก้คือความปลอดภัยและข้อความ

## โค้ดที่แก้
1. `ServerScriptService.Services.FarmUpgradeAndFactoryService` — action `GrowthPotion`
   - หมูที่ `Stage == "Adult"` หรือ `IsMature` → `return false, "AlreadyAdult"` ก่อนหักโพชั่น
   - เช็กผลของ `EconomyService.RemoveItem` (ไม่สำเร็จ → `NoPotion`)
   - การลดเวลาเดิม clamp อยู่ในช่วง 0..AdultSeconds อยู่แล้ว (ไม่ติดลบ ไม่เกิน)
2. `ServerScriptService.Services.RobuxShopService` — `ProcessReceipt`
   - เก็บ `receiptInfo.PurchaseId` ใน `Economy.Receipts` (บันทึกไปกับข้อมูลผู้เล่น เก็บ 100 ใบล่าสุด)
   - ถ้าเจอ PurchaseId เดิม → ตอบ `PurchaseGranted` โดยไม่ให้ของซ้ำ
3. `ReplicatedStorage.Shared.Config.PigInformationText` — เพิ่ม `AlreadyAdult`
4. `ReplicatedStorage.Shared.Config.ItemRegistry` — Desc/DescTH ของ I004/I007/I008

## สำรอง
`ServerStorage.Backups.GrowPotions_2026-12-13`: FarmUpgradeAndFactoryService, RobuxShopService, ItemRegistry (ต้นฉบับ)
(PigInformationText แก้แค่เพิ่ม 1 บรรทัด `AlreadyAdult`)

## ทดสอบ (Studio Play)
- ซื้อที่ร้านลิลี่: I004 −100, I007 −220, I008 −380 Coin ได้ของครบ
- หมู P001 (โตเต็มที่ 480 วิ): 42 วิ → ใช้ Lv.1 → 347 วิ (Juvenile) → ใช้ Lv.2 → 480 วิ (Adult, clamp)
- ใช้ Lv.3 กับหมูตัวเดิมที่โตแล้ว → `AlreadyAdult`, โพชั่นยังอยู่ (1 → 1)
- Console: ไม่มี error จากสคริปต์เกม
- ไม่ได้ทดสอบ: Lv.3 บนหมูยังไม่โต (ฟาร์มเต็ม เกิดหมูใหม่ไม่ได้), Lv.4 ใช้จริง, ซื้อด้วย Robux จริง (Studio ทดสอบไม่ได้)

## ข้อสังเกต / ค้าง
- แพ็ค Lv.4: I014 (×3) config 249 R$ แต่ dev product 3741585737 จริง 179 R$; I015 (×5) config 389 R$ แต่ 3741586043 จริง 285 R$ → ป้ายในร้านกับราคาที่ Roblox เก็บไม่ตรงกัน ต้องแก้ที่ Creator Dashboard หรือแก้ config
- ภาพร้าน: `docs/screenshots/potions_2026-12-13/FarmShop_Items_Page2_PotionLv1.jpg` (ถ่ายตอนรอบเลิกขายอาหาร, การ์ดโพชั่น Lv.1 100 Coin)
- Publish: เจ้าของกดเอง
