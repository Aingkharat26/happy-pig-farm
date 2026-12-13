# HANDOFF — Admin Console ใหม่ (ADMIN CONTROL PANEL) + ระบบ Broadcast / Reboot Server — 2026-12-13

Place: "[BETA TEST] Raise a Piggy!" (placeId 117448148254928) — แก้ใน Studio TeamCreate, **ยังไม่ publish**

## 1. สิ่งที่ทำ
1. **หน้าแอดมินใหม่** ตาม `assets/ui/admin_console/Mockup_Blank.png` (กรอบไม้ + ริบบิ้นทอง "ADMIN CONTROL PANEL", ซับไตเติล "Raise a Piggy! • Staff & Developer Tools", หมูมาสคอต + AdminBadge, ปุ่ม Close แดง, "Logged in as", แถบซ้าย 6 แท็บ, footer สถานะเซิร์ฟ + REBOOT / FORCE SAVE)
   - เปิด: กด **F2** หรือพิมพ์ `/admin` (เฉพาะผู้เล่นที่มี attribute `IsGameAdmin`) — Esc ปิด
   - ขนาด: canvas 1280×720 + UIScale ย่อตามจอ (มือถือ/PC)
   - หน้าเก่า (`RewardsAndAdminUI` AdminModal) ปิดด้วย `USE_LEGACY_ADMIN_PANEL = false` — ไม่ได้ลบ
2. **ต่อปุ่มกับระบบแอดมินที่มีอยู่แล้ว** ผ่าน `Remotes.AdminPanelAction` (ตรวจสิทธิ์ฝั่ง server ด้วย `AdminConfig.IsAdmin` เหมือนเดิม)
3. **ระบบใหม่ (owner สั่งให้ทำ)**: ประกาศข้อความ (Broadcast) และรีบูตเซิร์ฟเวอร์ (Reboot Server)

## 2. ตำแหน่งในเกม / ไฟล์
| Studio | repo | หมายเหตุ |
|---|---|---|
| `StarterPlayer.StarterPlayerScripts.UI.AdminConsoleUI` (LocalScript, ใหม่) | `src/Client/UI/AdminConsoleUI.client.lua` | หน้าแอดมินทั้งหมด |
| `StarterPlayer.StarterPlayerScripts.UI.AdminAnnouncementUI` (LocalScript, ใหม่) | `src/Client/UI/AdminAnnouncementUI.client.lua` | แบนเนอร์ประกาศ/นับถอยหลังรีบูต ให้ผู้เล่นทุกคน |
| `ServerScriptService.Services.AdminServerOpsService` (ModuleScript, ใหม่) | `src/Server/Services/AdminServerOpsService.lua` | backend Broadcast + Reboot |
| `ServerScriptService.Services.RewardsAndAdminService` (แก้เพิ่ม) | `docs/PATCHES_ADMIN_CONSOLE_2026-12-13.md` | action ใหม่: GiveCandyCanes, PlazaGet/PlazaSet, SantaEventSchedule, Broadcast, RebootServer + `AdminServerOps.Start()` |
| `ServerScriptService.Data.PigDataStore` (แก้เพิ่ม) | patches doc | `Store.SaveAll()` |
| `ServerScriptService.Services.PlayerService` (แก้เพิ่ม) | `src/Server/Services/PlayerService.lua` | ไม่โหลดฟาร์ม/เซฟ ระหว่างรีบูต หรือในเซิร์ฟพัก |
| `StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI` (แก้ 2 บรรทัด) | patches doc | ปิดหน้าแอดมินเก่า |
| Remote ใหม่ `ReplicatedStorage.Remotes.AdminAnnouncement` (RemoteEvent) | — | สร้างตอน server start |

ค้นทุกจุดที่แก้: script_grep `AdminConsole 2026-12-13`, `AdminBroadcastReboot 2026-12-13`, `AdminReboot 2026-12-13`

## 3. Asset ID (ไอคอน 19 รูป อัปโหลดแล้ว) — ต้นฉบับ `assets/ui/admin_console/icons/`
| ชื่อ | rbxassetid |
|---|---|
| AdminBadge | 114779219306872 |
| Broadcast | 136701058836668 |
| CandyCane | 105120959074194 |
| Close | 94163186664648 |
| Coin | 127907623685244 |
| Fountain | 90543279697341 |
| Gem | 125519451656831 |
| Reboot | 70861554032354 |
| SaveData | 71008235074715 |
| Search | 75519714912867 |
| ServerSpeed | 130392752008886 |
| Sleigh | 97131777793278 |
| XmasTree | 134751965091803 |
| Tab_Players | 130709020674917 |
| Tab_PigSpawner | 123061017597858 |
| Tab_Economy | 97066258744354 |
| Tab_Events | 109631644281686 |
| Tab_Server | 80652746248510 |
| Tab_Logs | 110066321460776 |
| (มาสคอตหมูเดิม) | 72375409549900 |

## 4. ปุ่มที่ใช้งานได้ vs ปิดไว้ (เทา + tooltip "ยังไม่มีระบบ")
**ใช้งานได้ (ต่อกับระบบเดิม)**: ค้นหา/เลือกผู้เล่นในเซิร์ฟ, JOIN (JoinPlayerServer), ให้เหรียญ (GiveCoins ทางจดหมาย), ให้ Candy Cane (GiveCandyCanes), เสกหมูทุกสายพันธุ์/เพศ/จำนวน (GivePig), Growth Potion Lv.3 / Gene Potion / อาหารทั้งหมด / ไอเทมทุกชิ้น (GiveItem), Gift Mail, VIP/Custom Pass Mail, เปิด/ปิด/ตั้งเวลาเลื่อนซานต้า (SantaEventStart/Stop/Schedule), สลับลาน น้ำพุ↔ต้นคริสต์มาส (PlazaSet), Grow All Adult, Full Care, Instant Birth, Rush Expeditions, Rush Co-op, Reset Cooldowns, Balance Report, Command Logs
**ใหม่**: BROADCAST MESSAGE TO ALL (+ ช่องติ๊ก "ทุกเซิร์ฟเวอร์", Enter ก็ส่งได้, ตัวนับ 0/200), REBOOT SERVER (footer + หน้า Server Settings, มีหน้ายืนยัน)
**ยังปิดไว้ (ไม่มีระบบหลังบ้าน)**: TP TO, BRING, KICK, BAN, FREEZE, แถว Gems (เกมไม่มีเพชร), Set Level, สวิตช์ Christmas Event (แสดงสถานะอย่างเดียว), Server Boosters (x Coins / x Growth), FORCE SAVE ALL DATA (ตอนนี้มี `PigDataStore.SaveAll()` แล้ว เปิดได้ง่าย ถ้า owner ต้องการ)

## 5. ระบบ Broadcast / Reboot (รายละเอียด)
- **Broadcast** (`AdminPanelAction:InvokeServer("Broadcast", nil, {Text=..., AllServers=bool})`): ตัดช่องว่าง, 1–200 ตัวอักษร, 1 ครั้ง/5 วิ ต่อแอดมิน, กรองด้วย `TextService:FilterStringAsync(..., PublicChat):GetNonChatStringForBroadcastAsync()`, ส่ง `AdminAnnouncement` ให้ทุกคน → แบนเนอร์ไม้/ทองด้านบน ~8 วิ (คิวถ้าส่งหลายอัน) + ข้อความระบบในแชท (RBXSystem). ติ๊ก "ทุกเซิร์ฟเวอร์" → MessagingService topic `AdminBroadcast_RaiseAPiggy`
- **Reboot** (`"RebootServer", nil, 10`): ReserveServer (เซิร์ฟพัก) → แบนเนอร์แดงนับถอยหลัง 10 วิ ทุกคน (+ แชท) → `PigDataStore.SaveAll()` → TeleportAsync ทุกคนไปเซิร์ฟพัก → เซิร์ฟพักรอ 10 วิ แล้วส่งกลับเซิร์ฟสาธารณะใหม่. ระหว่างรีบูต `ReplicatedStorage.AdminRebootLock = true` → คนเข้าใหม่ไม่โหลดฟาร์ม/เซฟ และถูกส่งไปเซิร์ฟพักด้วย (เด้งได้สูงสุด 3 ครั้ง แล้ว kick ให้เข้าใหม่). เทเลพอร์ตพลาด → kick พร้อมข้อความให้เข้าใหม่ (ข้อมูลเซฟแล้ว + PlayerRemoving เซฟซ้ำ). **Studio**: นับถอยหลัง + เซฟเท่านั้น log "Studio: skipped teleport"
- `game:BindToClose` มีอยู่แล้วใน `PigDataStore.Start()` และ `PlayerSettingsService` — ไม่ได้แก้
- ⚠ **ข้อควรระวัง**: เซิร์ฟ reserved ทุกตัว (`PrivateServerId ~= "" and PrivateServerOwnerId == 0`) ถูกถือว่าเป็นเซิร์ฟพักรีบูต — ตอนนี้เกมไม่ได้ใช้ reserved server ที่อื่น ถ้าอนาคตใช้ ต้องเช็ค TeleportData เพิ่มใน `AdminServerOpsService.isHoldingServer`

## 6. สิ่งที่สำรองไว้
- `ServerStorage.Backups.AdminConsoleRedesign_2026-12-13`: RewardsAndAdminUI, RewardsAndAdminService, AdminCommandService (ก่อนทำหน้าใหม่)
- `ServerStorage.Backups.AdminBroadcastReboot_2026-12-13`: PigDataStore, PlayerService, RewardsAndAdminService, AdminConsoleUI (ก่อนทำ Broadcast/Reboot)
- สคริปต์สำรองถูกตั้ง Disabled และมี attribute `OriginalPath`

## 7. ทดสอบแล้ว (Studio Play, client + server)
- เปิดด้วย F2 ครบ 6 แท็บ ไม่มี error ใหม่ (มีแค่คำเตือน TexturePack เดิม) — ภาพ `assets/ui/admin_console/renders/01–06`
- remote: GiveCandyCanes ✓, GiveCoins ✓, GivePig C001 ✓, GiveItem I008 ✓, PlazaGet/PlazaSet ✓, SantaEventStart/Stop ✓, SantaEventSchedule 0.5 นาที → ซานต้าเริ่มจริง ✓, BalanceReport ✓, JoinPlayerServer → 403 ใน Studio (ปกติ ต้องเทสเซิร์ฟจริง)
- Broadcast: พิมพ์ในช่อง + Enter → แบนเนอร์ขึ้น ✓ (`07_broadcast_banner.jpg`); ส่งติดกัน → "ส่งถี่เกินไป รออีก 5 วินาที" ✓; 201 ตัว → ปฏิเสธ ✓; ว่าง → ปฏิเสธ ✓; ภาษาไทย + ทุกเซิร์ฟ → publish สำเร็จ ✓
- Reboot: กดปุ่ม → หน้ายืนยัน ✓ (`08`) → ยืนยัน → แบนเนอร์นับถอยหลัง ✓ (`09`) → "บันทึกข้อมูลแล้ว 1/1 คน" → "Studio: skipped teleport" ✓ (`10`, Command Logs) → `AdminRebootLock` ถูกล้างหลังจบ ✓
- แก้: ป้ายอีเวนต์ซานต้า (DisplayOrder 50) บังหัว → หน้าแอดมิน DisplayOrder 60 ✓; ปุ่ม FREEZE ตัวอักษรเล็กลงพอดี ✓

## 8. ยังค้าง
- **เทสบนเซิร์ฟจริงหลัง publish**: Reboot (ReserveServer/Teleport/เด้งกลับ), Broadcast ทุกเซิร์ฟ (MessagingService ข้ามเซิร์ฟ), JOIN, การกรองคำหยาบ (Studio กรองไม่เต็มที่)
- ผู้เล่นที่เข้ามาระหว่างนับถอยหลังรีบูต (หลายเครื่อง) ยังไม่ได้เทส
- ปุ่มที่ยังปิด (หัวข้อ 4) — รอ owner สั่งว่าจะทำระบบไหนต่อ
- publish

## 10. อัปเดต: รายการไอเทมอัตโนมัติ (AdminAutoItemList)
- `AdminConsoleUI`: `isAdminItem(it)` = มีใน ItemRegistry และไม่ใช่ `Legacy` / `Removed` / `Hidden`; `adminItemIds(filter)` ใช้ทั้งตารางไอเทม และปุ่ม Give All Food (`Category == "Food"`); ปุ่ม Growth Potion Lv.3 (I008) / Gene Potion (I012) จะเป็นสีเทาเองถ้าไอเทมนั้นถูกตั้ง Legacy
- `ItemRegistry`: I001, I005 → `Legacy=true`
- `RewardsAndAdminService` GiveItem ปฏิเสธไอเทม Legacy/Removed/Hidden
- สำรอง: `ServerStorage.Backups.AdminAutoItemList_2026-12-13`
- ทดสอบ: ไอเทมทดสอบ I099 ชั่วคราวขึ้นเองแล้วลบออก (ภาพ renders 11-13)

## 9. วิธีทำต่อ
- เปลี่ยนเวลานับถอยหลัง: `REBOOT_SECONDS` ใน AdminConsoleUI (server รับ 5–60); เวลารอในเซิร์ฟพัก: `HOLD_SECONDS` ใน AdminServerOpsService
- เปิด FORCE SAVE: ใน AdminConsoleUI เปลี่ยน `disable(saveBtn, ...)`/`disable(r2, ...)` เป็น onClick → action ใหม่ใน RewardsAndAdminService ที่เรียก `PigDataStore.SaveAll()`
- ย้อนกลับ: copy สคริปต์จาก Backups กลับ, ลบ `AdminServerOpsService` / `AdminAnnouncementUI` / `AdminConsoleUI`, ตั้ง `USE_LEGACY_ADMIN_PANEL = true`
