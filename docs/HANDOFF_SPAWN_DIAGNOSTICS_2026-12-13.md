# Hand-off Log: Withdraw & BuyPig `SpawnFailed` Verification (`2026-12-13`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] Raise a Piggy!` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** ล่าสุดหลังบันทึก (`Saved to Roblox`)

## 2. สิ่งที่ตรวจสอบและแก้ไข
1. **ตรวจสอบสาเหตุ `SpawnFailed` ในฟาร์ม 1–6:**
   - ตรวจสอบ `WalkableGround` และ `PigSpawn01`–`PigSpawn16` ของทั้ง 6 ฟาร์ม (`Farm 1`–`Farm 6`) พบว่าครบทุกจุดและ `Ground.Sample` ผ่านทั้งหมด (`bad = 0`)
2. **เพิ่ม Diagnostic Logging ใน `ServerScriptService.Services.PigService` (`spawn`):**
   - เพิ่ม `warn("[PigService.spawn] FAIL ...")` ในทุกเงื่อนไข `return nil` ก่อนถึงจุดวางหมู เพื่อระบุสาเหตุทันทีใน Output หากเกิด `SpawnFailed` อีก
3. **ผลทดสอบ Playtest จริง (`start_stop_play`):**
   - ทดสอบเรียก `PigStorageAction:InvokeServer("Withdraw", storedId)` (`45e0e3b4-4461-4823-9644-74a8ee6884fd`) ผ่านได้สำเร็จ (`true, "Withdrawn"`)
   - ไม่พบ `warn` หรือ Script Error ใน `get_console_output`
