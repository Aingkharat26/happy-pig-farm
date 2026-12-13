# Hand-off Log: Exclude Pigs With Hunger > 50% From Feeding (`2026-12-13`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] Raise a Piggy!` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** ล่าสุดหลังบันทึก (`Saved to Roblox`)

## 2. สรุปการเปลี่ยนแปลง
1. **`ServerScriptService.Pigs.FeedingManager`:**
   - เพิ่ม `Config.MaxHungerToEat = 50` และฟังก์ชัน `hungryPenPigs(player, farmId)` คัดเฉพาะหมูที่มี `Hunger <= 50`
   - `FeedingManager.GetRequiredFoodCount(player)` คืนจำนวนเฉพาะหมูที่ `Hunger <= 50` (ทำให้ `FeedRequiredBags` และ UI หักหมูที่อิ่มเกิน 50% ออกอัตโนมัติ)
   - `FeedingManager.FeedTrough`: หากหมูทุกตัวในคอกมี `Hunger > 50` จะคืน `false, "AllPigsFull"` (ไม่หักถุงอาหาร); หากมีบางตัวที่ `<= 50` จะหักถุงอาหารเฉพาะจำนวนตัวที่หิวและเรียกมากินเฉพาะตัวเหล่านั้น
2. **`StarterPlayer.StarterPlayerScripts.UI.PigCareHUD`:**
   - เพิ่มข้อความแจ้งเตือนสำหรับ `"AllPigsFull"` (`"น้องหมูทุกตัวยังอิ่มอยู่ (ความอิ่ม > 50%)"` / `"All pigs are still full (> 50%)"`)

## 3. ผลตรวจสอบ (QA)
- ตรวจสอบ `FeedingManager` และ `PigCareHUD` ใน Studio (`execute_luau`) ยืนยัน `fmOk`, `hudOk` เป็น `true` ทั้งหมด
- บันทึก Place ขึ้น Roblox Cloud แล้ว
