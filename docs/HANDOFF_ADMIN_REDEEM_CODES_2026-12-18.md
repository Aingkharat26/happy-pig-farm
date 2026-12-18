# Hand-off: แท็บ REDEEM CODES ใน Admin Console (2026-12-18)

แท็กในสคริปต์: `[AdminRedeemCodes 2026-12-18]`
Studio: TeamCreate **v832** (บันทึกแล้ว **ยังไม่ publish** — ผู้เล่นจะเห็นหลัง owner กด Publish)

## สรุป
แอดมินสร้าง / แก้ไข / ปิดใช้ / ลบ โค้ดแลกของได้จากในเกม (F2 หรือ `/admin` → แท็บ **REDEEM CODES**) ไม่ต้องแก้สคริปต์และไม่ต้อง publish ใหม่
- โค้ดใหม่เก็บใน DataStore กลาง ใช้ได้ทุกเซิร์ฟเวอร์ทันที
- ลบโค้ด built-in เดิม 4 อัน (WELCOME, HAPPYPIG, NINJAHOG, PRANKTIME) ได้ และกู้คืนได้
- โค้ดเดิมใน `RewardsConfig.Codes` ยังใช้ได้เหมือนเดิม (fallback)

## ตำแหน่งในเกม / สิ่งที่เปลี่ยน
| ที่ | อะไร |
|---|---|
| `ServerScriptService.Services.RedeemCodeService` (ใหม่) | ระบบโค้ดทั้งหมด: DataStore, cache, MessagingService, จองสิทธิ์ + rollback, action ของแอดมิน |
| `ServerScriptService.Services.RewardsAndAdminService` | `RedeemCode` เช็คโค้ดใน DataStore ก่อน แล้วค่อย fallback ไป RewardsConfig; เพิ่ม action `CodesList / CodeCreate / CodeUpdate / CodeSetEnabled / CodeDelete / CodeRestoreBuiltIn` (หลังเช็ค `AdminConfig.IsAdmin` ฝั่ง server เหมือน action อื่น) |
| `ReplicatedStorage.Shared.Config.Localization` | คำใหม่ TH/EN: `CodeExpired`, `CodeNotStarted`, `CodeUsedUp`, `CodeDisabled`, `CodeRewardFailed`, `Wait` (ของเดิม `CodeInvalid` / `CodeAlreadyUsed` ยังใช้) |
| `StarterPlayer.StarterPlayerScripts.UI.AdminConsoleUI` | แท็บที่ 7 **REDEEM CODES** (ก่อน COMMAND LOGS) ปุ่มแท็บเตี้ยลงนิดหน่อย (52px) ให้การ์ด TARGET PLAYER ยังพอดี |

UI ฝั่งผู้เล่น (ช่องกรอกโค้ดใน GameHUD / RewardsAndAdminUI) **ไม่ได้แก้** เพราะแปลง error key ผ่าน Localization อยู่แล้ว

### DataStore
- จริง: `RedeemCodes_v1` / Studio: `RedeemCodes_Studio_v1` (แยกกัน เทสใน Studio ไม่ไปโผล่ในเกมจริง)
- key ต่อโค้ด `code_<CODE>` = `{ Code, Rewards = {{Type="Coins"|"CandyCanes"|"Item", ItemId?, Amount}}, MaxUses (0 = ไม่จำกัด), Uses, StartsAt?, ExpiresAt?, Enabled, CreatedBy, CreatedById, CreatedAt, UpdatedBy, UpdatedAt, V=1 }`
- key `__index` = `{ Codes = { [CODE] = true }, DeletedBuiltIn = { [CODE] = true } }` (DeletedBuiltIn = tombstone ของโค้ด built-in ที่ถูกลบ)
- ผู้เล่นใช้แล้ว = `PigDataStore Economy.RedeemedCodes[CODE]` (ที่เดิม) → 1 คน 1 ครั้งต่อชื่อโค้ด

### กฎของระบบ
- ชื่อโค้ด A-Z / 0-9 ยาว 3-20 ตัว ผู้เล่นพิมพ์เล็ก/ใหญ่ได้ (ตัดช่องว่างหน้าหลัง)
- รางวัลสูงสุด 6 แถว: Coins 1-10,000,000 • Candy Canes 1-1,000,000 • Item 1-99 ต่อชนิด (รายการไอเทม = ItemRegistry ตัด Legacy/Removed/Hidden ออก เหมือนแท็บ Economy; server ตรวจซ้ำ)
- เวลาเริ่ม / หมดอายุ พิมพ์เป็นเวลาไทย `DD/MM/YYYY HH:MM` (เว้นวันเริ่มว่าง = เริ่มทันที, ติ๊ก NO EXPIRY = ไม่หมดอายุ) server ตรวจวันที่ผิด เช่น 31/02
- ลำดับตอนผู้เล่นกดแลก: โค้ด DataStore → ถ้าไม่มี → โค้ด built-in (ถ้าไม่ถูกลบ) → ไม่พบ
  - โค้ดแอดมินชื่อเดียวกับ built-in จะ "แทน" built-in (ปุ่ม COPY ใช้ทำแบบนี้)
- กันแจกเกิน: `UpdateAsync` จอง Uses +1 ก่อน (เช็คสถานะในธุรกรรม) แล้วค่อยแจกของ ถ้าแจกพังจะดึงของที่ให้ไปแล้วคืน + ลด Uses กลับ + ไม่ mark ว่าใช้แล้ว (ผู้เล่นเห็น `CodeRewardFailed`)
- cache: index รีเฟรชทุก 60 วิ, ข้อมูลโค้ด 30 วิ; แอดมินแก้ไข → MessagingService topic `AdminRedeemCodes_RaiseAPiggy` ล้าง cache ทุกเซิร์ฟเวอร์ทันที (ถ้า Messaging ล่ม อย่างช้า 60 วิ)
- Studio: ถ้า DataStore ใช้ไม่ได้จะสลับไปเก็บใน memory และขึ้น warning (เกมจริงไม่สลับ)
- ทุก action ของแอดมินลง **COMMAND LOGS** (คอลัมน์ target = ชื่อโค้ด) + `print [RedeemCodes] ...` ใน server console

## หน้าตาแท็บ (ดูรูปใน `assets/ui/admin_console/renders/14-19_*.jpg`)
- ซ้าย **CODES**: REFRESH / NEW, รายการโค้ดแอดมิน (สถานะ ACTIVE / SCHEDULED / EXPIRED / USED UP / DISABLED, ใช้ไป x / y, วันหมดอายุ), หัวข้อ BUILT-IN (RewardsConfig), หัวข้อ DELETED BUILT-IN (กดเพื่อกู้คืน)
- ขวา ฟอร์ม: CODE + RANDOM (สุ่ม PIGxxxxxx), REWARDS (ADD REWARD, เลือกชนิด, เลือกไอเทมจาก dropdown มีรูปไอเทม, จำนวน, ปุ่มถังขยะลบแถว), MAX USES, START, EXPIRES (+1D / +7D / NO EXPIRY), ENABLED, ปุ่ม CREATE CODE|SAVE CHANGES / DISABLE|ENABLE / DELETE|RESTORE / COPY
- DELETE ต้องยืนยันในหน้าต่าง "ยืนยันลบโค้ด?" ทุกครั้ง
  - โค้ดแอดมิน = ลบจาก DataStore ถาวร
  - โค้ด built-in = ใส่ tombstone ปฏิเสธทันทีทุกเซิร์ฟเวอร์ไม่ต้อง publish, ซ่อนจากรายการ built-in, ไปอยู่หัวข้อ DELETED BUILT-IN → RESTORE ได้
- COPY: built-in → ฟอร์มใหม่ชื่อเดิม (แก้ได้แล้ว CREATE = แทน built-in); โค้ดแอดมิน → ฟอร์มใหม่ใช้รางวัลเดิม ให้ตั้งชื่อใหม่
- มือถือ: ใช้การย่อทั้งแผงแบบเดียวกับแท็บอื่น ทดสอบ 800x360 และ 667x375 พอดีจอ

## ไอคอนใหม่ (เจนใหม่ทั้งหมด ไม่มี emoji)
สคริปต์: `tools/generate_admin_redeem_code_icons.py` (ใช้ stickerize จาก `generate_admin_icons_v3.py`) → `assets/ui/admin_console/icons/`
| ไฟล์ | ใช้ที่ | Asset ID |
|---|---|---|
| Admin_Tab_Codes.png | ไอคอนแท็บ + หัวการ์ด CODES | rbxassetid://118358026465297 |
| Admin_Code_Uses.png | จำนวนครั้งที่ใช้ | rbxassetid://130220208563626 |
| Admin_Code_Calendar.png | วันหมดอายุ | rbxassetid://80061395394170 |
| Admin_Code_Gift.png | หัวข้อ REWARDS / ชนิด Item | rbxassetid://116735184196526 |
| Admin_Code_Dice.png | ปุ่ม RANDOM | rbxassetid://104925716292841 |
| Admin_Code_Trash.png | ลบแถว / DELETE / ยืนยันลบ | rbxassetid://122762105895877 |
| Admin_Code_Restore.png | RESTORE built-in | rbxassetid://76522457297161 |
| Admin_Code_Add.png | NEW / ADD REWARD / COPY | rbxassetid://132906026981196 |

## สิ่งที่สำรองไว้
`ServerStorage.Backups.AdminRedeemCodes_2026-12-18` (สำเนาก่อนแก้, สคริปต์ Disabled): `RewardsAndAdminService`, `AdminConsoleUI`, `Localization`
(`RedeemCodeService` เป็นไฟล์ใหม่ ไม่มีของเดิม)

## สิ่งที่ทดสอบแล้ว (Play Mode ใน Studio, DataStore `RedeemCodes_Studio_v1` จริง)
- สร้างโค้ด TESTRC1 = 123 เหรียญ + รำข้าว (I016) ×2, MaxUses 2, หมดอายุพรุ่งนี้ → แลก (พิมพ์ ` testrc1 `) ได้ เหรียญ +123 ✔ / แลกซ้ำ → `CodeAlreadyUsed` ✔
- MaxUses ครบ (TESTRC2 MaxUses 1, จองสิทธิ์ 1 ครั้งแทนผู้เล่นอื่นผ่าน temp Script) → `CodeUsedUp` ✔; แก้ MaxUses เป็น 0 → แลกได้ ✔
- หมดอายุแล้ว → `CodeExpired` ✔ / วันเริ่มพรุ่งนี้ → `CodeNotStarted` ✔ / ปิดใช้ → `CodeDisabled` ✔ / เปิดกลับ → แลกได้ ✔
- validation: ชื่อผิด, ไอเทม I001 (Legacy), วันที่ 31/02, ชื่อซ้ำ → ถูกปฏิเสธพร้อมข้อความไทย ✔
- แจกของพัง (บังคับ AddItem = false) → `CodeRewardFailed`, เหรียญไม่เพิ่ม (คืนแล้ว), Uses กลับเป็น 0/5, ไม่ถูก mark ว่าใช้แล้ว; เอา hook ออกแล้วแลกได้ปกติ ✔
- built-in: PRANKTIME แลกได้ (+250) ✔; ลบ NINJAHOG → แลกได้ `CodeInvalid`, หายจาก BUILT-IN ไปอยู่ DELETED ✔; RESTORE → แลกได้ ✔
- ลบโค้ดแอดมิน → แลกได้ `CodeInvalid` ✔
- ไม่ใช่แอดมิน (บังคับ `AdminConfig.IsAdmin` = false ชั่วคราว) → ทั้ง 6 action ได้ `Denied` ✔
- UI: เปิดแท็บ, ADD REWARD, dropdown ไอเทม (มีรูป), RANDOM, CREATE CODE, รายการอัปเดต, DELETE → หน้ายืนยัน → ลบ, COMMAND LOGS มี CodeCreate/CodeDelete ✔
- มือถือ 800x360 และ 667x375 ✔ (รูป 18, 19)
- Console client + server ไม่มี error
- ลบโค้ดทดสอบทั้งหมดและกู้คืน NINJAHOG ใน Studio store แล้ว (store จริงไม่ถูกแตะ)

## สิ่งที่ยังค้าง / ยังไม่ได้ทดสอบ
- ยังไม่ publish → ยังไม่ได้เทสข้ามเซิร์ฟเวอร์จริง (MessagingService) และหลายผู้เล่นพร้อมกันในเกมจริง
- Studio ไม่เซฟข้อมูลผู้เล่น (rejoin แล้ว RedeemedCodes หาย) → ทดสอบ "ใช้แล้ว" ข้าม session ไม่ได้ใน Studio (ใช้กลไกเดิมของโค้ด built-in)
- โค้ด built-in ที่ลบแล้วยังอยู่ใน `RewardsConfig.Codes` (แค่ถูก tombstone) ถ้าอยากลบถาวรให้ลบจากไฟล์ตอน publish ครั้งถัดไป
- ข้อสังเกต (ไม่ได้แก้ ไม่อยู่ในงานนี้): AdminConsoleUI เดิมยังมีสัญลักษณ์ emoji ในข้อความ toast/tooltip เช่น `⛔` `⏳` `⚠` — ขัดกฎห้าม emoji ควรเปลี่ยนเป็นไอคอนในงานถัดไป
- Repo: `src/Client/UI/AdminConsoleUI.client.lua` ตอนนี้ตรงกับ Studio ทั้งไฟล์ (ก่อนหน้านี้ไฟล์ใน repo ตามหลัง Studio อยู่); `RewardsAndAdminService.lua`, `Localization.lua`, `RedeemCodeService.lua` เพิ่มเข้า repo ครั้งแรก (ตรงกับ Studio v832, เช็ค djb2 แล้ว)

## วิธีทำต่อ
- เพิ่มชนิดรางวัลใหม่ (เช่น หมู): เพิ่มใน `validateRewards` + `grantRewards` + `DescribeRewards` (RedeemCodeService) และ `TYPE_TEXT/TYPE_ICON` + dropdown ชนิดใน `pageBuilders.Codes` (AdminConsoleUI)
- ดู/แก้ข้อมูลดิบ: DataStore `RedeemCodes_v1` key `__index` และ `code_<CODE>`
- เทส: Play → client `Remotes.AdminPanelAction:InvokeServer("CodeCreate", uid, {...})` และ `Remotes.RewardsAction:InvokeServer("RedeemCode", "CODE")`; จำลองผู้เล่นอื่นใช้โค้ด = temp Script `require(RedeemCodeService).TryRedeem(player, "CODE", {})`
