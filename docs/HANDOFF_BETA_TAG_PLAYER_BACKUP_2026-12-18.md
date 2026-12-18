# Hand-off: สำรองข้อมูลผู้เล่น + เปลี่ยน Tag เป็น "Beta Test" (2026-12-18)

## สิ่งที่ทำ
1. **ดึง/สำรองข้อมูลผู้เล่นทั้งหมด (อ่านอย่างเดียว ไม่แก้ DataStore)**
   - อ่าน DataStore `OwnedPigs_v1` (ข้อมูลผู้เล่นจริงของเกมตอนนี้) ทุก key ด้วย `ListKeysAsync` + `GetAsync` จาก Studio (Edit)
   - พบ **17 ผู้เล่น** อ่านครบทุกคน ไม่มี error; `OwnedPigs_v2` (store สำหรับเปิดจริง) ยังว่าง 0 key
   - ไฟล์ (เก็บในเครื่องเท่านั้น ไม่ push ขึ้น GitHub เพราะเป็นข้อมูลผู้เล่น; เพิ่ม `backups/player_data/` ใน `.gitignore`):
     - `backups/player_data/OwnedPigs_v1_2026-12-18.json` ข้อมูลเต็มทุกคน (data + version + updated time)
     - `backups/player_data/PlayerSummary_2026-12-18.csv` สรุป UserId / Username / Coins / CandyCanes / จำนวนหมู / ไอเทม / BetaTester / FarmLevel / เวลาเซฟล่าสุด
   - ยังไม่ได้ export store อื่น (PlayerSettings, TutorialStatus, Gift inbox, RedeemCodes) — ถ้าต้องการบอกได้
2. **เปลี่ยนข้อความ Tag ในเกม "Beta Tester" -> "Beta Test"**
   - `ServerScriptService.ChristmasEventServer` (syncRoleTag): ตั้ง `PlayerRoleTag = "Beta Test"`; CustomTag เก่าที่เป็น "Beta Tester" แสดงเป็น "Beta Test"
   - `StarterPlayerScripts.Controllers.ChatStyler`: แท็กในแชท `[Beta Test]` (รับทั้งค่าเก่า/ใหม่)
   - `StarterPlayerScripts.UI.CustomPlayerList`: แท็กหน้าชื่อใน Player List `[ Beta Test ]` (รับทั้งค่าเก่า/ใหม่)
   - `StarterPlayerScripts.UI.AdminConsoleUI`: ปุ่ม preset tag เปลี่ยนเป็น "Beta Test"
   - ชื่อ attribute/flag เดิม (`IsBetaTester`, `Economy.BetaTester`, `AdminConfig.IS_BETA_TEST`) ไม่เปลี่ยน เพื่อไม่ให้ข้อมูลเดิมเสีย

## สำรองไว้
- `ServerStorage.Backups.BetaTestTag_2026-12-18` (ChristmasEventServer, ChatStyler, CustomPlayerList, AdminConsoleUI ก่อนแก้)

## ทดสอบแล้ว
- Play Mode: server ตั้ง `PlayerRoleTag = "Beta Test"`, CustomTag "Beta Tester" -> แสดง `[ Beta Test ]` ใน CustomPlayerList (เช็คข้อความ UI ฝั่ง client), แอดมินยังเป็น Dev
- Console ไม่มี Script Error
- Studio save: TeamCreate v833 (ยังไม่ publish)

## ยังค้าง / ต้องให้เจ้าของเกมยืนยัน
- **รีเซ็ตของทั้งหมด (Wipe) ยังไม่ได้ทำ** ระบบมีอยู่แล้วใน `ReplicatedStorage.Shared.Config.LaunchResetConfig`:
  - `ResetEnabled = true` -> ทุกคนเริ่มใหม่ใน `OwnedPigs_v2`, `OwnedPigs_v1` ยังอยู่ครบ (ไม่ลบ = มี backup ในตัว)
  - ตอนนี้ตั้งค่าคืนของอัตโนมัติไว้: ของขวัญขอบคุณ 1000 coins + I004 x2 + I010 x1, คืน Pass ที่ได้จากของขวัญ, คืนหมู Limited, คืนไอเทมที่ซื้อด้วย Robux (ผ่าน Mailbox)
  - Leaderboard ใช้ key `_Launch` แยกใหม่อัตโนมัติ
  - ต้องการคำตอบ: รีเซ็ตแบบนี้ไหม, จะคืนของ/ของขวัญเหมือนตั้งไว้หรือรีหมดไม่คืนอะไร, และให้ผมเปลี่ยนค่าแล้ว publish เองหรือเจ้าของกด publish
- เมื่อ ResetEnabled = true ผู้เล่นทุกคนยังได้ Beta Test ใหม่เพราะ `AdminConfig.IS_BETA_TEST = true`

## วิธีทำต่อ
- Export ซ้ำ: ใช้ `ListKeysAsync`/`GetAsync` บน `OwnedPigs_v1` จาก execute_luau (Edit) แล้วแบ่ง JSON เป็นชิ้น ~80KB ส่งออก (ดู memory export trick)
- เปิด Wipe: แก้ `LaunchResetConfig.ResetEnabled = true` -> Save -> Publish
