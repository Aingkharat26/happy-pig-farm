# Hand-off Log: P025 Coin Drop Lifetime 60 Seconds (`2026-12-08`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] HAPPY PIG FARM` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** ล่าสุดหลังบันทึก (`Saved to Roblox`)

## 2. สรุปการเปลี่ยนแปลง
- ปรับระยะเวลาเก็บเหรียญดาวจากหมู `P025` (`Christmas Magic Sleigh Pig`) จากเดิม `25` วินาที เป็น **`60` วินาที (1 นาที)** หากไม่เก็บภายใน 1 นาทีเหรียญจะหายไป:
  1. `ServerScriptService.Services.SleighCoinService`:
     - เปลี่ยน `COIN_LIFETIME = 25.0` → **`COIN_LIFETIME = 60.0`**
     - อัปเดตคอมเมนต์ประกอบเป็น `60s`
  2. `StarterPlayer.StarterPlayerScripts.Controllers.SleighCoinController`:
     - เปลี่ยนค่า fallback `ExpiresAt` จาก `+ 25` → **`+ 60`** วินาที

## 3. ผลตรวจสอบ (QA)
- ตรวจสอบ `SleighCoinService` และ `SleighCoinController` ใน Studio (`execute_luau`) ยืนยันค่า `COIN_LIFETIME = 60.0` และ fallback `+ 60` ครบถ้วน
- บันทึก Place ขึ้น Roblox Cloud แล้ว
