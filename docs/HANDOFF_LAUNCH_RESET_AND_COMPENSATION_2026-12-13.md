# Hand-off Log: Launch Data Reset & Beta Auto-Compensation (`2026-12-13`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] HAPPY PIG FARM` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** ล่าสุดหลังบันทึก (`Saved to Roblox`)

## 2. สรุปการเปลี่ยนแปลง
1. **สร้าง Config กลาง (`ReplicatedStorage.Shared.Config.LaunchResetConfig`):**
   - `ResetEnabled = false` (ค่าเริ่มต้นเป็น `false` เพื่อไม่ให้ข้อมูลช่วง Beta ถูกล้างระหว่างกำลังเทสต์ — เมื่อพร้อมเปิดจริงให้เปลี่ยนเป็น `true` แล้ว Publish)
   - `LegacyStoreName = "OwnedPigs_v1"`, `LaunchStoreName = "OwnedPigs_v2"`
   - `ClaimFlag = "BetaLaunchCompensated_v1"` (กันรับชดเชยซ้ำ)
   - ตั้งค่าของขวัญขอบคุณผู้เล่น Beta (`BetaThankYouCoins = 1000`, `BetaThankYouItems = { I004 = 2, I010 = 1 }`)
   - เปิดการคืนสิทธิ์อัตโนมัติ: `PreserveGiftedPasses = true`, `PreserveLimitedPigs = true`, `RestoreRobuxItems = true`
2. **อัปเดต `ServerScriptService.Data.PigDataStore`:**
   - สลับ DataStore อัตโนมัติระหว่าง `OwnedPigs_v1` และ `OwnedPigs_v2` ตาม `LaunchResetConfig.ResetEnabled`
   - เพิ่ม `Store.ConsumeLegacyCompensation(player)` สำหรับอ่านข้อมูลเดิมจาก `OwnedPigs_v1` แบบ Read-Only (ไม่ลบ Backup) เมื่อผู้เล่นเข้าเกมครั้งแรกหลังรีเซ็ต
3. **อัปเดต `ServerScriptService.Services.MailService`:**
   - เพิ่ม `MailService.ProcessLaunchCompensation(player)` เรียกอัตโนมัติใน `PlayerAdded`
   - คืน `GiftedPasses` เข้าบัญชีทันที และส่งของขวัญ Beta + ไอเทม Robux + หมู `Limited` เข้า **Mailbox** ให้ผู้เล่นกดรับ
4. **อัปเดต `ServerScriptService.Services.LeaderboardService`:**
   - ต่อท้าย `_Launch` ให้คีย์ `OrderedDataStore` เมื่อ `LaunchResetConfig.ResetEnabled == true` เพื่อรีเซ็ต Leaderboard ทุกหมวดเป็น 0 พร้อมกัน

## 3. วิธีใช้งานในวันเปิดเกมจริง
1. เปิด `ReplicatedStorage.Shared.Config.LaunchResetConfig`
2. แก้ `ResetEnabled = false` → **`ResetEnabled = true`** (ปรับจำนวน Coins/Items ชดเชยได้ตามต้องการ)
3. กด **Save & Publish to Roblox**
   - ผู้เล่นทุกคนจะเริ่มใหม่ 100% ใน `OwnedPigs_v2`
   - ผู้เล่นเก่าที่มีข้อมูลใน `OwnedPigs_v1` จะได้รับของชดเชย, ไอเทม Robux, หมู Limited, และ GiftedPasses อัตโนมัติ 1 ครั้ง
   - Game Pass ที่ซื้อด้วย Robux (เช่น VIP) คงอยู่ตามปกติผ่าน `MarketplaceService`
