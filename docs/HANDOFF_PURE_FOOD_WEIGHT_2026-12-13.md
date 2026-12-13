# Hand-off Log: Pure Food Weight Gain (No Rarity Multiplier) (`2026-12-13`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] Raise a Piggy!` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** ล่าสุดหลังบันทึก (`Saved to Roblox`)

## 2. สรุปการเปลี่ยนแปลง
1. **`ServerScriptService.Pigs.FeedingManager`:**
   - ปรับ `Config.RarityMultiplier` ทุกสายพันธุ์เป็น `1.0` และใน `serve()` ใช้ `gain = math.round(s.Food.WeightGainKg * 100) / 100` เพื่อให้น้ำหนักเพิ่มเพียว ๆ ตามชนิดอาหารที่ให้โดยไม่คูณความหายาก
2. **`ReplicatedStorage.Shared.Config.ItemRegistry` & `PigCareConfig`:**
   - ลบข้อความ `(คูณตามความหายาก)` และ `(x rarity bonus)` ออกจากคำอธิบายถุงอาหารทั้ง 10 ชนิด (`I016`–`I025`)

## 3. ผลตรวจสอบ (QA)
- ตรวจสอบ `FeedingManager`, `ItemRegistry`, และ `PigCareConfig` ใน Studio (`execute_luau`) ยืนยัน `fmPure`, `regCleanTH`, `regCleanEN` เป็น `true` ทั้งหมด
- บันทึก Place ขึ้น Roblox Cloud แล้ว
