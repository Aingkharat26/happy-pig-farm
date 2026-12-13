# Hand-off Log: Auto-Include New Non-Limited Pigs in Breeding (`2026-12-13`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] HAPPY PIG FARM` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** ล่าสุดหลังบันทึก (`Saved to Roblox`)

## 2. สรุปการเปลี่ยนแปลง
1. **`ReplicatedStorage.Shared.Config.PigBreedRegistry`:**
   - เปลี่ยน `isObtainable` จากการระบุ `id == "P001" or ...` แบบตายตัว เป็น `local isObtainable = true` เพื่อให้หมูใหม่ทุกตัวที่เพิ่มใน `rows` เปิดใช้งานอัตโนมัติ
   - เปลี่ยน `BreedingEnabled` จากการระบุรายตัว `(id~="P023" and id~="P030")` เป็น `BreedingEnabled=(rarity ~= "Limited")` เพื่อให้หมูใหม่ทุกระดับ (`Common`, `Uncommon`, `Rare`, `Epic`, `Special`, `Legendary`, `Secret`) ผสมพันธุ์ได้อัตโนมัติ ยกเว้นเฉพาะระดับ `Limited`
2. **`ServerScriptService.Pigs.PigBreedingService`:**
   - เปลี่ยน `TIER_POOLS` จากตารางแบบ hardcode เป็นการสร้างอัตโนมัติจาก `Registry.OrderedIds` / `Registry.ById` โดยคัดเฉพาะหมูที่ `IsProductionEnabled ~= false`, `IsObtainable ~= false`, `BreedingEnabled ~= false`, และ `Rarity ~= "Limited"`
   - เพิ่มฟังก์ชัน `pickPoolForTier(targetTier)` สำหรับดึงพูลของระดับนั้น ๆ และ fallback ลงระดับที่ต่ำกว่าอย่างปลอดภัยหากระดับสูงสุด (เช่น `Secret`) ยังไม่มีหมูใน Registry

## 3. ผลตรวจสอบ (QA)
- ตรวจสอบ `PigBreedRegistry` และ `PigBreedingService` ใน Studio (`execute_luau`) ยืนยันการอัปเดตทั้ง 3 จุด (`regAutoObtain`, `regAutoBreed`, `pbsDynamicPools`) เป็น `true`
- บันทึก Place ขึ้น Roblox Cloud แล้ว
