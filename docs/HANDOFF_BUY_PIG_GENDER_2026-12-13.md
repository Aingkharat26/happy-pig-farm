# Hand-off Log: Male/Female Gender Selector in Pig Shop (`2026-12-13`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] Raise a Piggy!` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** ล่าสุดหลังบันทึก (`Saved to Roblox`)

## 2. สรุปการเปลี่ยนแปลง
1. **`StarterPlayer.StarterPlayerScripts.UI.PigMarketUI` (หน้าซื้อหมูแท็บ `PIGS`):**
   - เพิ่มปุ่มเลือกเพศ **`♂ ตัวผู้`** / **`♀ ตัวเมีย`** (`GenderRow` → `MaleBtn` / `FemaleBtn`) บนการ์ดซื้อหมูด้านซ้าย
   - ปรับระยะตำแหน่งแนวตั้งของ `PortraitBox`, `CommonBadge`, `Name`, `GrowTime` ให้วางปุ่มเลือกเพศเหนือปุ่มราคาได้พอดีไม่ทับซ้อน
   - ส่งค่า `selectedPigGender` (`"Male"` หรือ `"Female"`) ไปกับ `request("BuyPig", featuredId, 1, selectedPigGender)`
2. **`ServerScriptService.Services.PigService` (`shop` & `CreateOwnedPig`):**
   - เพิ่มพารามิเตอร์ `gender` ใน `shop(player, command, id, qty, seq, gender)` และส่ง `chosenGender` (เฉพาะ `"Male"` หรือ `"Female"`) เข้า `PigService.CreateOwnedPig(..., chosenGender)`
   - อัปเดต `data.Appearance` ใน `CreateOwnedPig` ให้เพศตรงกับ `genderOverride` ด้วย

## 3. ผลตรวจสอบ (QA)
- ตรวจสอบ `PigService` และ `PigMarketUI` ใน Studio (`execute_luau`) ยืนยัน `psOk`, `puiOk` เป็น `true` ทั้งหมด
- บันทึก Place ขึ้น Roblox Cloud แล้ว
