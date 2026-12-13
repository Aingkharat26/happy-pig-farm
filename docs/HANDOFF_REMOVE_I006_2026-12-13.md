# Hand-off Log: Remove `I006` Festival Mystery Box (`2026-12-13`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] HAPPY PIG FARM` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** ล่าสุดหลังบันทึก (`Saved to Roblox`)

## 2. สรุปการเปลี่ยนแปลง (ลบกล่องสุ่ม `I006` ออกจากเกมและแอดมิน)
1. **`ReplicatedStorage.Shared.Config.ItemRegistry`:**
   - ลบรายการ `I006` (`Festival Mystery Box` / `กล่องสุ่มหมูพิเศษ & นินจา`) ออกจากตารางไอเทม
   - ส่งผลให้ `ServerScriptService.Data.PigDataStore` (`validItems` check ตอนโหลดโปรไฟล์) คัด `I006` ออกจากกระเป๋าผู้เล่นเดิมอัตโนมัติ
2. **`StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI`:**
   - ลบ `"I006"` ออกจาก `itemIds` ในหน้า Admin Panel
3. **`StarterPlayer.StarterPlayerScripts.UI.GameHUD`:**
   - ลบข้อมูลเมตา `I006` ออกจากหน้ากระเป๋า/UI
4. **อัปเดตจุดรางวัลที่เคยอ้างอิง `I006` ไม่ให้ดรอปของว่าง:**
   - `ReplicatedStorage.Shared.Config.AdventureConfig` (Stage 4): เปลี่ยน `DropItemId` จาก `"I006"` → **`"I011"`** (`Mutation Gene Lv.2`) และ `AltDropItemId` → **`"I008"`** (`Growth Potion Lv.3`)
   - `ReplicatedStorage.Shared.Config.RewardsConfig` (Playtime 30 นาที `[5]`): เปลี่ยน `Items = { I006 = 1 }` → **`{ I011 = 1 }`**
   - `ServerScriptService.Services.RewardsAndAdminService` (`SendGiftMail`): เปลี่ยน `Items = { I006 = 1 }` → **`{ I011 = 1 }`**
   - `ServerScriptService.Services.PigService`: ลบเงื่อนไข `or id=="I006"` ที่ไม่ใช้แล้ว

## 3. ผลตรวจสอบ (QA)
- `script_grep` คำว่า `I006` ไม่พบการใช้งานในสคริปต์จริงแล้ว (เหลือเพียงคอมเมนต์/ข้อความช่วยเหลือเก่า และโฟลเดอร์ `ServerStorage.Backups`)
- บันทึก Place ขึ้น Roblox Cloud แล้ว
