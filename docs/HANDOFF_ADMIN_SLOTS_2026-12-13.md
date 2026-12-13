# Hand-off: Admin Slots (ผู้เล่น 6 + แอดมิน 2 = 8) — 2026-12-13

TeamCreate place `[BETA TEST] Raise a Piggy!` (universe 10780225925, place 117448148254928). แก้ใน Studio แล้ว **ยังไม่ publish**
ทุกจุดที่แก้มี comment `[AdminSlots 2026-12-13]`

## ขนาดเซิร์ฟเวอร์ (ตรวจจริงผ่าน Open Cloud GET place)
- `serverSize = 8` ✓ (ไม่ได้แก้)
- Server Fill (Custom 6) API ไม่แสดง → owner บอกว่าตั้ง Custom 6 แล้วใน Creator Dashboard > Places > Server Fill

## เช็คไฟล์ซ้ำในเกม (ก่อนแก้)
| ที่ | ของเดิม | ตอนนี้ |
|---|---|---|
| `ServerScriptService.Services.AdminCommandService` | มีตาราง `ADMINS` + `isAdmin()` ของตัวเอง | ใช้ `AdminConfig.IsAdmin` |
| `ServerScriptService.Services.RewardsAndAdminService` | มีตาราง `ADMINS` + `isAdmin()` ซ้ำอีกชุด (ตั้ง `IsGameAdmin`) | ใช้ `AdminConfig.IsAdmin` + action ใหม่ `JoinPlayerServer` |
| `ServerScriptService.Services.PlayerService` | เตะคนที่ 7 "Server is full. All farm plots are occupied." | slot guard 6+2 + ServerSlots status |
| `PlazaTransformServer`, `GameHUD`, `RewardsAndAdminUI` | อ่าน attribute `IsGameAdmin` | ไม่แตะ (ยังใช้ได้เหมือนเดิม) |

รายชื่อแอดมิน (DarkReconCH 1224025393, ColarBear 124810140) เหลือที่เดียวคือ `ServerStorage.Modules.AdminConfig`

## ไฟล์ใหม่ (2 ไฟล์ — เพราะไม่มีของเดิมให้รวม)
1. `ServerStorage.Modules.AdminConfig` → `src/ServerStorage/Modules/AdminConfig.lua`
   - `NORMAL_PLAYER_CAP = 6`, `MAX_SERVER_SLOTS = 8`, `ADMIN_USER_IDS`, `GROUP_ID = 0` (ปิด), `MIN_STAFF_RANK = 250`
   - `IsAdmin(player)` = Studio (พฤติกรรมเดิม) / เจ้าของเกม (User: CreatorId, Group: rank 255) / whitelist / group rank ≥ MIN_STAFF_RANK (pcall + cache ต่อผู้เล่น)
   - `Apply(player)` ตั้ง `player:GetAttribute("IsAdmin")`
2. `ServerScriptService.Services.AdminJoinService` → `src/Server/Services/AdminJoinService.lua`
   - `JoinPlayerServer(admin, target)`; ติดตาม AFK (`LastActiveAt`); MessagingService `AdminMakeRoom_RaiseAPiggy`
   - `Start()` ถูกเรียกจาก `PlayerService.Start()` (ไม่ต้องแก้ Main)

ไม่ได้สร้าง `SlotGuard.server.lua` แยก — รวมเข้า `PlayerService` ที่มีการเตะคนที่ 7 อยู่แล้ว (owner ไม่อยากให้ไฟล์ซ้ำ)

## Slot guard (PlayerService.addPlayer — ทำก่อนให้แปลงฟาร์ม/โหลดเซฟ)
- นับเฉพาะผู้เล่นที่ไม่ใช่แอดมิน; ถ้าเกิน 6 → `TeleportService:TeleportAsync(game.PlaceId, {player})` (pcall, ข้ามใน Studio) ถ้าล้มเหลว/Studio/ค้างเกิน 15 วิ → Kick `"Server is full (6/6). The remaining 2 slots are reserved for Staff."`
- ผู้เล่นทั่วไปที่ไม่มีแปลงว่าง (เช่นแอดมินถือแปลงอยู่ 1 แปลง) → redirect แบบเดียวกัน
- แอดมินเข้าเป็นคนที่ 7/8 ได้เสมอ; ถ้าไม่มีแปลงว่าง → **AdminSpectator** (attribute `AdminSpectator=true`, ไม่มี FarmId, ไม่โหลดเซฟ/หมู, เกิดที่ PlazaSpawn) ตอนออกจะไม่ save/close ข้อมูล
- `PlayerService.DecideSlot(isAdmin, nonAdminCount, hasFreePlot, cap?) -> "Admit"|"Spectate"|"Redirect"` (pure, ไว้เทส)

## สำหรับเธรด GUI (Admin Console footer)
- **สถานะ**: `ReplicatedStorage.ServerSlots` (Configuration) attributes:
  `NormalPlayers`, `AdminPlayers`, `TotalPlayers`, `NormalCap`(=6), `MaxSlots`(=8), `StatusText`
  - ไม่มีแอดมิน: `"Players: 6/6 (+2 Admin Slots)"` — มีแอดมิน: `"Players: 7/8 (1 Admin)"`
  - อัปเดตตอน PlayerAdded/PlayerRemoving → ใช้ `ServerSlots:GetAttributeChangedSignal("StatusText")`
- **Join Player Server**: remote เดิม `ReplicatedStorage.Remotes.AdminPanelAction` (RemoteFunction)
  - client ส่ง: `AdminPanelAction:InvokeServer("JoinPlayerServer", nil, "<Username หรือ UserId>")`
    (หรือ `InvokeServer("JoinPlayerServer", targetUserId)` ถ้าเลือกผู้เล่นไว้แล้ว)
  - คืนค่า: `ok: boolean, message: string, payload: { Status, Message, TargetUserId?, PlaceId?, JobId? }`
  - `Status` = `Teleporting` | `SameServer` | `Offline` | `NotFound` | `Invalid` | `RateLimited` (1 ครั้ง/10 วิ/แอดมิน) | `Studio` | `Failed` | `Denied`
  - `invokeAdmin(...)` เดิมของ UI แสดงค่าที่ 2 (string) ได้เลย
- ตัวเช็คฝั่ง client ใช้ `IsGameAdmin` (เดิม) หรือ `IsAdmin` (ใหม่) ได้ทั้งคู่ ค่าเท่ากัน

## 8/8 fallback
TeleportInitFailed (GameFull) ของแอดมินที่กำลัง Join → `MessagingService:PublishAsync("AdminMakeRoom_RaiseAPiggy", {targetJobId, adminUserId})` → ทุกเซิร์ฟเวอร์ Subscribe; เซิร์ฟเวอร์ที่ JobId ตรงและเต็ม 8 → Kick ผู้เล่นทั่วไปที่ `LastActiveAt` เก่าสุด 1 คน ("A staff member needed this slot. Please rejoin — sorry!") → แอดมินรอ 1.5 วิ แล้ว TeleportAsync ซ้ำ 1 ครั้ง
`LastActiveAt` = ตำแหน่ง/MoveDirection เปลี่ยน (เช็คทุก 2 วิ) หรือยิง RemoteEvent ใดๆ ใน `ReplicatedStorage.Remotes`

## สำรองไว้
`ServerStorage.Backups.AdminSlots_2026-12-13` (PlayerService, RewardsAndAdminService, AdminCommandService — ก่อนแก้)

## patch ที่ใส่ใน RewardsAndAdminService (ไม่ได้ copy ทั้งไฟล์ลง repo เพราะเธรด GUI กำลังแก้ไฟล์นี้อยู่)
```lua
-- แทนตาราง ADMINS เดิม
local AdminConfig = require(game:GetService("ServerStorage").Modules.AdminConfig)
local function isAdmin(player: Player): boolean
    return AdminConfig.IsAdmin(player)
end
-- ใน adminRemote.OnServerInvoke หลัง ListPlayers (ก่อน resolve target)
if action == "JoinPlayerServer" then
    local AdminJoinService = require(script.Parent.AdminJoinService)
    local joinTarget: any = if (type(param) == "string" and param ~= "") or type(param) == "number" then param else targetUserId
    local okJoin, payload = AdminJoinService.JoinPlayerServer(player, joinTarget)
    return okJoin, payload.Message, payload
end
```

## ทดสอบแล้ว (Studio Play, server)
- ไม่มี script error ใหม่ใน console; owner (DarkReconCH) `IsAdmin=true`, `IsGameAdmin=true`, ได้ Farm 1
- `ServerSlots.StatusText = "Players: 1/8 (1 Admin)"` (Studio ทุกคนเป็นแอดมินตามพฤติกรรมเดิม)
- DecideSlot: ปกติคนที่ 6 → Admit, คนที่ 7 → Redirect, ไม่มีแปลง → Redirect, แอดมินไม่มีแปลง → Spectate, cap=0 → Redirect
- JoinPlayerServer: ชื่อไม่มีจริง → `NotFound`; เรียกซ้ำทันที → `RateLimited`; ตัวเอง → `Invalid`; UserId 1 → `Failed` (Studio ได้ HTTP 403 จาก GetPlayerPlaceInstanceAsync — ในเซิร์ฟเวอร์จริงจะได้ `Offline`/teleport)
- ไม่มีของทดสอบค้างในเกม

## ยังค้าง / ทดสอบไม่ได้ใน Studio
- เทเลพอร์ตจริง, redirect คนที่ 7, MessagingService make-room, AdminSpectator ตอนแปลงเต็ม → ต้องเทสบนเซิร์ฟเวอร์จริงหลัง publish (ต้องมีคน 6-8 คน)
- GUI: ปุ่ม/ช่องกรอก Join Player Server + footer อ่าน `ServerSlots.StatusText` (เธรด Admin Console ทำ)
- publish

## วิธีทำต่อ
- เพิ่มแอดมิน: แก้ `ADMIN_USER_IDS` ใน `ServerStorage.Modules.AdminConfig` เท่านั้น
- ใช้กลุ่ม: ตั้ง `GROUP_ID` และ `MIN_STAFF_RANK`
- เปลี่ยนจำนวนช่อง: `NORMAL_PLAYER_CAP` / `MAX_SERVER_SLOTS` (ต้องตรงกับ Max Players ใน Dashboard และจำนวน FarmPlots)
