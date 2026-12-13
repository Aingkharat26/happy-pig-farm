# Hand-off Log: Farm Like Sign & Gate Arch Farm Name (`2026-12-13`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] Raise a Piggy!` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** ล่าสุดหลังบันทึก (`Saved to Roblox`)

## 2. สรุปการเปลี่ยนแปลง
1. **ป้ายซุ้มประตูฟาร์ม (`GateFarmPlaque.Front.Label` ใน `FarmSignController`):**
   - เมื่อมีผู้เล่นเข้าจองฟาร์ม (`Occupied`): เปลี่ยนข้อความจาก `"FARM"` เป็น **`"<ชื่อผู้เล่น>'s Farm"`** อัตโนมัติ
   - เมื่อฟาร์มว่าง (`Available` / `Loading`): คืนกลับเป็น `"FARM"`
2. **ป้ายกดไลค์ฟาร์ม (`OwnershipDisplay` + `LikeFarmClick` ใน `FarmSignController`):**
   - เมื่อฟาร์มมีเจ้าของแล้ว (`Occupied`): ซ่อนข้อความเดิมและแสดง `LikePanel` แทน ประกอบด้วย:
     - **รูปโปรไฟล์ผู้เล่น** (`Avatar` วงกลมขอบทอง จาก `rbxthumb://type=AvatarHeadShot`)
     - **ชื่อผู้เล่นเจ้าของฟาร์ม** (`OwnerTitle`)
     - **ป้าย/ปุ่มจำนวนไลค์** (`LikeBox`: `"❤️ กดไลค์ฟาร์มนี้ • <count>"`)
   - เปลี่ยนจาก `ProximityPrompt` (`LikeFarmPrompt`) เป็น **`ClickDetector` (`LikeFarmClick`, `MaxActivationDistance = 14` เมื่อมีเจ้าของ / `0` เมื่อว่าง)** บน `FarmSign` เพื่อให้คลิก/แตะที่ป้ายได้โดยตรง โดยไม่มีกล่อง `[E]` เด้งบังป้าย
3. **ระบบนับและบันทึกยอดไลค์ (`FarmService` & `PlayerService`):**
   - รับอีเวนต์ `LikeClick.MouseClick` กดไลค์ได้ 1 ครั้งต่อคนต่อรอบการเข้าเล่น (กันกดซ้ำ และกันเจ้าของกดไลค์ฟาร์มตัวเองในเซิร์ฟเวอร์จริง; ใน Studio ทดสอบคนเดียวได้)
   - บันทึกยอดไลค์รวมลง `econ.FarmLikes` ใน `PigDataStore` และซิงก์อัตโนมัติผ่าน `FarmService.SyncOwnerLikes(player)` เมื่อเจ้าของฟาร์มเข้าเกม

## 3. ผลตรวจสอบ (QA)
- ตรวจสอบ `FarmSignController` และ `FarmService` ใน Studio (`execute_luau`) ยืนยันการใช้ `LikeFarmClick` (`ClickDetector` + `MouseClick`) และไม่มี `LikePrompt` เหลืออยู่แล้ว
- บันทึก Place ขึ้น Roblox Cloud แล้ว
