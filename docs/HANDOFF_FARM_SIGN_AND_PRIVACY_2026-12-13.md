# Hand-off Log: Farm Sign Owner-Only Display & Other-Farm Care Lock (`2026-12-13`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] HAPPY PIG FARM` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** ล่าสุดหลังบันทึก (`Saved to Roblox`)

## 2. สรุปการเปลี่ยนแปลง
1. **ป้ายหน้าฟาร์ม (`ServerScriptService.Services.FarmSignController`):**
   - เมื่อฟาร์มมีเจ้าของแล้ว (`state == "Occupied"`): ซ่อน `FarmNumberLabel` และ `StatusLabel` และจัดให้ `OwnerNameLabel` แสดง **เฉพาะชื่อผู้เล่นเจ้าของฟาร์ม** แบบกึ่งกลางและใหญ่ขึ้น (`Position = (0.05, 0.25)`, `Size = (0.9, 0.50)`)
   - เมื่อฟาร์มว่าง (`Available` / `Loading`): แสดง `FARM XX`, `ฟาร์มว่าง`, `AVAILABLE FARM` ตามเดิม
2. **ล็อกไม่ให้กดอาหารและอาบน้ำของฟาร์มคนอื่นได้:**
   - **`ServerScriptService.Pigs.PigCareService`:** ติด `Attribute("FarmId", id)` บน `OpenTroughUI` (`ProximityPrompt`) ของรางอาหาร/น้ำ (ควบคู่กับ `Farms.CanEdit(player, id)` ฝั่ง Server)
   - **`ServerScriptService.Pigs.PigShower`:** ติด `Attribute("FarmId", id)` บน `ProximityPrompt` ของเครื่องอาบน้ำ (ควบคู่กับ `FarmService.CanEdit(player, id)` ฝั่ง Server)
   - **`StarterPlayer.StarterPlayerScripts.UI.PigCareHUD`:** เพิ่ม `isOtherFarmPrompt()` + `ProximityPromptService.PromptShown` และ `syncFarmPromptVisibility()` เพื่อปิด `prompt.Enabled = false` ทันทีสำหรับรางอาหารและจุดอาบน้ำของฟาร์มอื่น ทำให้ผู้เล่นอื่นมองไม่เห็นและกดไม่ได้เลย

## 3. ผลตรวจสอบ (QA)
- ตรวจสอบทั้ง 4 สคริปต์ใน Studio (`execute_luau`) ยืนยัน `fscOk`, `pcsOk`, `psOk`, `hudOk` เป็น `true` ทั้งหมด
- บันทึก Place ขึ้น Roblox Cloud แล้ว
