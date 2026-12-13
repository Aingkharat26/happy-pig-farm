# Hand-off Log: No-Queue Simultaneous Feeding & Eat/Bath-Only Overlap (`2026-12-13`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] Raise a Piggy!` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** ล่าสุดหลังบันทึก (`Saved to Roblox`)

## 2. สรุปการเปลี่ยนแปลง
1. **`ServerScriptService.Pigs.FeedingManager` (ยกเลิกระบบเข้าคิวกินอาหาร):**
   - เปลี่ยนจาก `s.Current` + `s.Queue` (เข้าคิวกินทีละตัว) เป็น `s.Entries` ให้หมูทุกตัวในคอกเดินไปกินที่ `EatingSpot` พร้อมกันทันทีในรอบเดียว
   - ลดการรอคิว `FeedQueueWait` ออกทั้งหมด เมื่อหมูทุกตัวกินเสร็จแต่ละตัวจะได้รับน้ำหนัก + `+X.XX kg` + `Hunger = 100` แล้วปลด `FeedHold` คืนให้ `PigAI` ตามปกติ
2. **`ServerScriptService.Pigs.PigShower` (อาบน้ำพร้อมกันทั้งคอก):**
   - ปรับ `batchSize = #job.Queue` และ `maxTotal = math.max(Config.MaxTotalPerRun or 4, #candidates)` กระจายลง `station.Slots` เพื่อให้หมูที่ต้องการอาบน้ำเดินเข้าอาบพร้อมกันได้
3. **`ServerScriptService.Pigs.PigAI` (จำกัดให้ซ้อนกันได้เฉพาะตอนกินข้าวและอาบน้ำเท่านั้น):**
   - เพิ่มเงื่อนไข `isEatingCare = caring and (brain.CareAction == "Eating" or brain.FeedHold == true)`
   - ตั้ง `sepFactor = 0` เฉพาะตอน `isEatingCare` (กำลังเดินไปกิน/กินข้าว) และ `traveling` (`GoingToShower` / `LeavingShower`) เท่านั้น
   - เวลาปกติทั้งหมด (เดินเล่น, นอน, วิ่งโชว์, กินน้ำ) ยังคงใช้ `sepFactor = 1.0` (และ `0.5` สำหรับกินน้ำ) เพื่อป้องกันหมูซ้อนกันตามเดิม

## 3. ผลตรวจสอบ (QA)
- ตรวจสอบ `PigAI`, `FeedingManager`, และ `PigShower` ใน Studio (`execute_luau`) ยืนยัน `pigAIOk`, `fmOk`, `pshOk` เป็น `true` ทั้งหมด
- บันทึก Place ขึ้น Roblox Cloud แล้ว
