# Hand-off Log: P025 Coin Drop Lifetime 20 Seconds (`2026-12-08`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] HAPPY PIG FARM` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** `463` (`Saved to Roblox`)

## 2. สรุปการเปลี่ยนแปลง
- ปรับระยะเวลาเก็บเหรียญดาวจากหมู `P025` (`Christmas Magic Sleigh Pig`) เป็น **`20` วินาที** (จากเดิม 25s → ทดลอง 60s → สรุปที่ 20s เพื่อสมดุลกับการแสดง `SleighShow` 11 วินาที):
  1. `ServerScriptService.Services.SleighCoinService`:
     - เปลี่ยน `COIN_LIFETIME` → **`COIN_LIFETIME = 20.0`**
     - อัปเดตคอมเมนต์ประกอบเป็น `20s`
  2. `StarterPlayer.StarterPlayerScripts.Controllers.SleighCoinController`:
     - เปลี่ยนค่า fallback `ExpiresAt` → **`+ 20`** วินาที

## 3. ผลตรวจสอบ (QA)
- ตรวจสอบ `SleighCoinService` และ `SleighCoinController` ใน Studio (`execute_luau`) ยืนยันค่า `COIN_LIFETIME = 20.0` และ fallback `+ 20` ครบถ้วน
- บันทึก Place ขึ้น Roblox Cloud แล้ว (`TeamCreate Version 463`)
