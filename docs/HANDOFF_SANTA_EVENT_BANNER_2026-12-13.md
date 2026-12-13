# Hand-off Log: Santa Sleigh Event UI Banner Redesign (`2026-12-13`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] HAPPY PIG FARM` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** `512` (`Saved to Roblox`)

## 2. สินทรัพย์รูปภาพที่สร้างและอัปโหลดใหม่
1. **ป้ายแบนเนอร์คริสต์มาส (`t_ui_santa_event_banner.png`, `1024x359`):**
   - Asset ID: `rbxassetid://70854152402978`
   - Repo Mirror: `assets/ui/t_ui_santa_event_banner.png`
2. **ไอคอนซานต้าขี่รถลาก (`t_ui_santa_event_icon.png`, `256x256`):**
   - Asset ID: `rbxassetid://77446970502865`
   - Repo Mirror: `assets/ui/t_ui_santa_event_icon.png`

## 3. สรุปการแก้ไขสคริปต์ (`StarterPlayer.StarterPlayerScripts.ChristmasEventClient`)
- เปลี่ยน `TimerCard` จาก `TextButton` พื้นหลังสีพื้นธรรมดา เป็น `ImageButton` ที่ใช้กรอบป้าย `rbxassetid://70854152402978` (`296x104` เมื่อขยาย, `176x52` เมื่อพับเก็บ)
- เพิ่ม `SantaIcon` (`ImageLabel`, `rbxassetid://77446970502865`) แทนที่อิโมจิ `🎅` เดิม
- เพิ่ม `ActiveTint` เพื่อเปลี่ยนโทนด้านในเป็นสีเขียวมรกตเมื่ออีเว้นต์อยู่ในสถานะ `Active` โดยยังคงกรอบทอง หิมะ และใบฮอลลี่ให้คมชัด
- อัปเดต `WarningBanner` ให้ใช้กรอบป้าย `rbxassetid://70854152402978` ให้เข้าชุดกัน

## 4. ผลตรวจสอบ (QA)
- ทดสอบ Playtest ใน Studio (`start_stop_play`) และจับภาพหน้าจอ (`screen_capture`):
  - ป้ายแสดงผลคมชัด ไม่มีขอบขาวตกค้าง ทั้งสถานะ `Waiting`, `Warning` และ `Active`
  - `get_console_output` ไม่พบ Script Error จาก `ChristmasEventClient`
- บันทึก Place ขึ้น Roblox Cloud แล้ว (`TeamCreate Version 512`)
