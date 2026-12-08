# Hand-off (ล่าสุด)

## 2026-12-09 — แก้ P025 (Sleigh Pig) ไม่ยอมกินอาหาร
รายละเอียดเต็ม: [docs/HANDOFF_FEEDING_QUEUE_2026-12-08.md](docs/HANDOFF_FEEDING_QUEUE_2026-12-08.md) (หัวข้อ "แก้ P025 ไม่กินอาหาร")

- **สาเหตุ**
  - `PigAI.Move` เช็กชนด้วย Spherecast ที่ขยายตามขนาดหมู
  - P025 ใหญ่ ×2.8 ทรงกลมจึงกว้าง ~3.4 stud และชน `SM_FoodWaterStation_Mesh` ก่อนถึงจุดกิน
  - หมูจึงยืนนิ่ง (MoveSpeed 0) ครบ 20 วิ แล้วถูกข้ามคิว (SeekTimeout) ผลที่เห็นคือ Done:4/6, 5/6
  - rig P025 (และ P030) ไม่มีคลิป Eat ต่อให้ได้กินก็แค่ยืน Pig_Idle
- **สิ่งที่เปลี่ยน**
  - `PigAI`
    - ช่วงท้ายของ care route (≤ 3.5 × ขนาดหมู) ใช้ทรงกลมเช็กชนขนาดไม่เกิน ×1.2
    - ห้ามเริ่มโชว์ Sleigh/AeroJet/Tiger ระหว่าง FeedHold (RequestAction / RequestAeroPet)
    - ทิ้ง SleepAfterAeroJet / AeroJetAfterWake ระหว่างคิว
  - `FeedingManager`: ตอนเทอาหาร และตอนหมูตัวหน้ากำลัง Seeking ถ้ามี action/โชว์ค้างอยู่จะยกเลิก (หมูกลับเป็นร่างหมู)
  - `PigCareService.Pet`: ลูบหมูที่อยู่ในคิวกินไม่ได้ (CareBusy)
  - `ImportedPigSkin`: เพิ่ม `applyEatPose` ท่าก้มหัว + เคี้ยวแบบ procedural ให้ rig ที่ไม่มีคลิป Eat (P025 Sleigh, P026/P030 Tiger) ใช้เฉพาะตอนเป็นร่างหมู
  - export สคริปต์ลง repo: `src/Server/Pigs/PigAI.lua`, `src/Server/Pigs/PigCareService.lua`, `src/Shared/Modules/ImportedPigSkin.lua`, `src/Server/Feeding/FeedingManager.lua`
- **สำรองไว้**: `ServerStorage.Backups.FeedingP025Fix_2026-12-09` (PigAI, FeedingManager, ImportedPigSkin, PigCareService ก่อนแก้)
- **ทดสอบแล้ว (Play ใน Studio)**
  - ก่อนแก้ (คอก 6 ตัว): Done:4/6, 5/6 และ P025 ค้างห่างราง ~5 stud
  - หลังแก้ P025 ตัวเดียว: RiceBran 3 รอบ ได้ Done:1/1 ทุกรอบ น้ำหนัก +1.5 kg ทุกรอบ (0.5 × 3 Limited)
  - หลังแก้ P025 ตัวเดียว: SweetCorn ได้ +6 kg
  - หลังแก้ P025 + P001 ×3: ได้ Done:4/4 สองรอบ ทั้งรอบที่ P025 ได้คิวแรกและคิวสุดท้าย
  - ท่ากิน: จมูก P025 ลดจาก 2.56 เหลือ 1.19 stud เหนือ root ระหว่าง Eating
  - console ไม่มี error ใหม่
- **ค้าง**
  - ยังไม่ได้ดูท่าก้มหัวด้วยตา (screenshot ติดหน้าโหลด) วัดได้แค่ตัวเลขตำแหน่ง bone
  - P023/P030 ไม่ได้ทดสอบใน Play เพราะไม่มีในคอกทดสอบ แต่โค้ดแก้ครอบคลุม (ขนาด ×2 / ×1.65)
  - P024/P026 ไม่อยู่ใน PigBreedRegistry
  - ยังไม่ได้ทดสอบกรณีโชว์กำลังเล่นอยู่ตอนเทอาหาร
  - **ยังไม่ได้ Save/Publish place**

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
