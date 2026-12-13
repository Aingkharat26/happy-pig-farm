# Hand-off Log: Farm Like Sign & Gate Arch Farm Name (`2026-12-13`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] HAPPY PIG FARM` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** ล่าสุดหลังบันทึก (`Saved to Roblox`)

## 2. สรุปการเปลี่ยนแปลง
1. **ป้ายซุ้มประตูฟาร์ม (`GateFarmPlaque.Front.Label` ใน `FarmSignController`):**
   - เมื่อมีผู้เล่นเข้าจองฟาร์ม (`Occupied`): เปลี่ยนข้อความจาก `"FARM"` เป็น **`"<ชื่อผู้เล่น>'s Farm"`** อัตโนมัติ
   - เมื่อฟาร์มว่าง (`Available` / `Loading`): คืนกลับเป็น `"FARM"`
2. **ป้ายกดไลค์ฟาร์ม (`OwnershipDisplay` + `LikeFarmPrompt` ใน `FarmSignController`):**
   - เมื่อฟาร์มมีเจ้าของแล้ว (`Occupied`): ซ่อนข้อความเดิมและแสดง `LikePanel` แทน ประกอบด้วย:
     - **รูปโปรไฟล์ผู้เล่น** (`Avatar` วงกลมขอบทอง จาก `rbxthumb://type=AvatarHeadShot`)
     - **ชื่อผู้เล่นเจ้าของฟาร์ม** (`OwnerTitle`)
     - **ปุ่ม/ป้ายจำนวนไลค์** (`LikeBox`: `"❤️ กดไลค์ฟาร์มนี้ • <count>"`)
   - เพิ่ม `ProximityPrompt` (`LikeFarmPrompt`, `ClickablePrompt = true`) บน `FarmSign` เพื่อให้ผู้เล่นเดินเข้าไปกด `E` หรือคลิกกดไลค์ฟาร์มได้
3. **ระบบนับและบันทึกยอดไลค์ (`FarmService` & `PlayerService`):**
   - กดไลค์ได้ 1 ครั้งต่อคนต่อรอบการเข้าเล่น (กันกดซ้ำ และกันเจ้าของกดไลค์ฟาร์มตัวเองในเซิร์ฟเวอร์จริง; ใน Studio ทดสอบคนเดียวได้)
   - บันทึกยอดไลค์รวมลง `econ.FarmLikes` ใน `PigDataStore` และซิงก์อัตโนมัติผ่าน `FarmService.SyncOwnerLikes(player)` เมื่อเจ้าของฟาร์มเข้าเกม

## 3. ผลตรวจสอบ (QA)
- ตรวจสอบ `FarmSignController`, `FarmService`, และ `PlayerService` ใน Studio (`execute_luau`) ยืนยัน `fscOk`, `fsOk`, `plsOk` เป็น `true` ทั้งหมด
- บันทึก Place ขึ้น Roblox Cloud แล้ว
