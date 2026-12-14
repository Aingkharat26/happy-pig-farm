# Hand-off: หมูเดินติดตอนไปกินอาหาร / กินน้ำ / อาบน้ำ (2026-12-14)

สถานะ: แก้ใน Studio แล้ว Save ลง TeamCreate **v646** — **ยังไม่ publish**

## ต้นเหตุ
- หมูเดินแบบ kinematic (ไม่มี Humanoid) ทุกก้าวเช็กชนด้วย `Spherecast` รัศมี `1.22 × ขนาดหมู` ที่ความสูง `1.42 × ขนาดหมู`
- แต่ `PigRoute.Find` (คำนวณเส้นทางไปราง/อ่างน้ำ/ห้องอาบน้ำ) เช็ก **ช่วงกลางของเส้นทางด้วยขนาด 1 เสมอ** (ส่ง scale ไปแค่เช็กเส้นตรงแรก) และ `AI.ShowerRoute` ไม่ส่ง scale เลย
- หมูโตในเกมขนาด 1.5–2.8 (SP001 1.5, LM003 1.65, LM001 2, LM002/P025 2.8) → เส้นทางเฉียดมุมบ้าน (`Farmhouse...Collision.COL_LV02_Main`), โรงงาน (`LV05_Sleigh_GoldTrim`, `LV05_Wreath`, `SM_CraftingTable_Mesh`) และตัวราง (`SM_FoodWaterStation_Mesh`) ที่หมูตัวใหญ่ผ่านไม่ได้ → หมูหยุดนิ่งชนมุม
- เมื่อชน: care route ถูก `CancelCare` หลัง ~4.5 วิ แล้วลองเส้นทางเดิมซ้ำจนโดน SeekTimeout 20 วิ (ถูกข้ามคิว ไม่ได้กิน); ระหว่างไปอาบน้ำ (`GoingToShower`) ไม่มี timeout ฝั่ง AI เลย
- ทดสอบใน Farm 1 (จุดเริ่ม 49 จุดในคอก): เส้นทางแบบเดิม "ชนระหว่างทาง" 3–7 จุดต่อเป้าหมาย; แบบใหม่ 0 จุด
- ตรวจจุดกิน/จุดรอคิว/ช่องน้ำ 3 ช่อง/ช่องอาบน้ำ 4 ช่อง ที่ขนาด 1–2.8: **ไม่มีจุดไหนทับ collider** (ไม่ต้องย้ายจุด)
- แผนที่/รั้ว: obstacle params = `FarmObstacles` + `PigShower` + `EntranceGate` (RespectCanCollide) ไม่พบชิ้นตกแต่งที่ต้องเอาออก

## สิ่งที่เปลี่ยน
1. `ServerScriptService.Pigs.PigRoute` (repo `src/Server/Pigs/PigRoute.lua` — ไฟล์ใหม่ใน repo)
   - ทุกช่วงของเส้นทางเช็กด้วยขนาดหมูจริง
   - ช่วงสุดท้ายเข้าเป้าหมาย (`approach` studs) ใช้ `approachScale` (ทรงกลมเล็ก) ให้ตรงกับ `AI.Move` ช่วงท้ายของ care route
   - ถ้าไม่มีทางกว้างพอ → fallback เส้นทางแบบเดิม (ขนาด 1) แล้วให้ระบบกันติดช่วย
   - signature: `Route.Find(frame, extent, from, to, params, scale?, approach?, approachScale?)` (เข้ากันได้กับของเดิม)
2. `ServerScriptService.Pigs.PigAI` (repo `src/Server/Pigs/PigAI.lua`)
   - `findRoute()` ใหม่: SeekCare ส่ง scale + `CARE_FINAL_APPROACH × scale` + `min(scale, 1.2)`; ShowerRoute ส่ง scale
   - Wandering / StepAway เช็ก `Route.Clear` ด้วยขนาดหมู (เดิมเลือกจุดเดินเล่นที่ตัวใหญ่ไปไม่ได้)
   - ระบบกันติด (เฉพาะเดินไปกิน/ดื่ม/อาบน้ำ และชนสิ่งกีดขวาง ไม่ใช่ชนหมู): (1) เลี่ยงข้างทีละก้าว ±30..105°, (2) ติด 0.8 วิ → คำนวณเส้นทางใหม่จากจุดที่ยืน, (3) ติด 2 วิ → ขยับหมูไป waypoint ปัจจุบันตรง ๆ (Placement.Resolve แบบ recovering) และนับ attribute `UnstuckCount` บนโมเดลหมู
   - care block limit = max(BlockTimeout, 4.5, 4)
   - repo PigAI เดิมเก่ากว่า Studio (บรรทัด LM002 SleighShow / LM003 TigerShow) — export ทั้งไฟล์ให้ตรง Studio แล้ว (hash ตรง)
3. `ServerScriptService.Pigs.FeedingManager` (repo `src/Server/Feeding/FeedingManager.lua`)
   - `SeekTimeoutMoving = 40`: หมูที่ยังเดินอยู่ (มี CareRoute และ MoveSpeed > 0.2) ไม่ถูกข้ามตอนครบ 20 วิ รอได้ถึง 40 วิ (หมูเดินช้า/อ้อมไกล) — session deadline เดิม 54.5 วิ ยังครอบคลุม
- Shower (`PigShower`) มี timeout ของตัวเองอยู่แล้ว (Gathering = 15 วิ + เวลาวิ่ง, MaxAttempts 2) ไม่ได้แก้

## ตำแหน่งในเกม
- `ServerScriptService.Pigs.PigRoute`, `ServerScriptService.Pigs.PigAI`, `ServerScriptService.Pigs.FeedingManager`
- asset ID: ไม่มี

## สำรองไว้
- `ServerStorage.Backups.PigUnstuck_2026-12-14`: PigAI, PigRoute, PigPlacement, FeedingManager, PigCareService, PigShower, PigGround (ก่อนแก้)
- กู้คืน: ลากสคริปต์จากโฟลเดอร์ backup กลับไปแทนใน `ServerScriptService.Pigs`

## ทดสอบแล้ว (Play ใน Studio, Farm 1, หมูจริง 3 ตัว + หมูทดสอบชั่วคราว LM002 2.8 / C001 / R003 / SP001)
- ให้อาหาร 6 ตัว: `Done:6/6` ใน ~12 วิ (รวม LM002 2.8, LM001 2), UnstuckCount 0
- กินน้ำ: หมูทดสอบ 3 ตัวไปดื่มครบ (LM002 ด้วย)
- อาบน้ำ: รอบ 5 ตัว `cleaned=5 missed=0` (LM002 วิ่งจากมุมคอกถึงใน 4 วิ); ทดสอบหมูยืนจุดที่เคยค้าง → ถึงช่องอาบใน 1.6 วิ
- วางกำแพงทดสอบขวางกลางคอก: หมูอ้อมถึงราง `Done:6/6` (ตัวช้าสุดถึงที่ 20.5 วิ — ก่อนเพิ่ม SeekTimeoutMoving ตัวนี้ถูกข้าม `Done:3/4`)
- กำแพงปิดทั้งคอก (ไปไม่ได้จริง): ระบบ snap ทำงาน `UnstuckCount=1` แล้วหมูได้ดื่มน้ำ
- Output ไม่มี error/warn ใหม่จากสคริปต์หมู; สคริปต์ทดสอบชั่วคราวและกำแพงทดสอบลบแล้ว
- ภาพ: `docs/screenshots/pig_unstuck_trough_2026-12-14.jpg`
- ข้อสังเกต: รอบอาบน้ำแรก (6 ตัวในห้อง 4 ช่อง) มีหมู 1 ตัว (Celestial) ไม่เข้าช่อง (`missed=1`) ทดสอบซ้ำ 3 รอบไม่เกิดอีก ยังไม่ทราบสาเหตุแน่ชัด

## ยังค้าง
- ยังไม่ publish
- ถ้าเจอ `missed` ในการอาบน้ำอีก ให้ดู attribute `PigState` ของตัวที่พลาด (ค้าง `WaitingForShower` ไกลจากช่อง = หาเส้นทางไม่ได้)

## วิธีทำต่อ / ดีบัก
- ดู attribute `UnstuckCount` บนโมเดลหมู: ขึ้นบ่อยที่ฟาร์มไหน = มีสิ่งกีดขวางขวางทางจริง ควรย้ายของ/เพิ่ม node
- ปรับความไว: `UNSTUCK_REROUTE`, `UNSTUCK_SNAP` ใน PigAI; `SeekTimeoutMoving` ใน FeedingManager
- grid node ของ PigRoute เป็น 5×5 (ทดสอบ 9×9 แล้วผลเท่ากันแต่ช้ากว่า ~8 เท่า)
