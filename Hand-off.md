# Hand-off (ล่าสุด)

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
