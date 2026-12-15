# ระบบล็อกหมู (Pig Lock) — แพตช์สคริปต์ (2026-12-15)

Studio คือของจริง. ค้นหาแท็ก `[PigLock 2026-12-15]` ใน Studio เพื่อดูทุกจุดที่แก้. ต้นฉบับก่อนแก้ทุกสคริปต์: `ServerStorage.Backups.PigLock_2026-12-15`.

ไฟล์ใน repo ที่แพตช์ตรงแล้ว (ใส่เฉพาะบล็อกนี้ เพราะไฟล์ repo เก่ากว่า Studio อยู่แล้ว ไม่ได้ตรงทุกไบต์):
`src/Server/Data/PigDataStore.lua`, `src/Server/Services/NPCOrderService.lua`, `src/Client/UI/NewSystemsUI.client.lua`

สคริปต์ด้านล่างนี้ไม่มีใน repo (หรือไฟล์ repo เก่ามาก เช่น GameHUD) จึงบันทึกเป็นแพตช์ "เดิม → ใหม่"

---

## ServerScriptService.Data.PigDataStore (มีใน repo — แพตช์แล้ว)

1. `migrate()` หลังบรรทัด `record.GoldenStruck=...` (Studio) / `record.IsPoisoned=...` (repo):
```lua
                record.Locked=if entry.Locked==true then true else nil -- [PigLock 2026-12-15] ผู้เล่นล็อกหมู (ขาย/แปรรูป/ลบไม่ได้) เซฟถาวร
```
2. `Store.Remove` หลังเช็ก PigLocks ของซุ้ม:
```lua
    if session.Pigs[id].Locked==true then return false end -- [PigLock 2026-12-15]
```
3. ฟังก์ชันใหม่ก่อน `Store.Discoveries`:
```lua
function Store.SetLocked(player, id, locked: boolean)
    local session=ready(player)
    if not session then return false,"Unavailable" end
    local record=if type(id)=="string" then session.Pigs[id] else nil
    if not record or record.OwnerUserId~=player.UserId then return false,"Denied" end
    record.Locked=if locked==true then true else nil
    return true,record.Locked==true
end

function Store.IsLocked(player, id): boolean
    local session=ready(player)
    local record=session and session.Pigs[id]
    return record~=nil and record.Locked==true
end
```
`save()` คัดลอก `session.Pigs` ทั้งเรคคอร์ด จึงเซฟ `Locked` ไปด้วยอัตโนมัติ (ไม่ต้องแก้ save).

## ServerScriptService.Services.PigService (ไม่มีใน repo)

1. spawn โมเดล — หลัง `model:SetAttribute("SaleMultiplier",...)`:
```lua
    model:SetAttribute("Locked",data.Locked==true) -- [PigLock 2026-12-15]
```
2. `commerce()` (Quote/Sell) — หลังบรรทัดเช็ก PigLocks ของซุ้ม:
```lua
    if command~="Medicine" and data.Locked==true then return false,"PigLocked" end -- [PigLock 2026-12-15]
```
3. `inspect()` payload ของ "Inspect": เพิ่ม `Locked=data.Locked==true,` หลัง `CanRename=...`
4. `ListStorage()`: เพิ่ม `Locked = data.Locked == true,` หลัง `StoredAt = ...`
5. ฟังก์ชันใหม่ก่อน `PigService.UpdatePigData`:
```lua
function PigService.SetLocked(player: Player, id: string, locked: boolean): (boolean, any)
    if type(id) ~= "string" or #id ~= 36 or type(locked) ~= "boolean" then return false, "Invalid" end
    local ok, result = Store.SetLocked(player, id, locked)
    if not ok then return false, result end
    local pig = active[id]
    if pig and pig.Owner == player and pig.Brain.Model then
        pig.Brain.Model:SetAttribute("Locked", result == true)
    end
    return true, result
end
```
6. `PigService.Start()` หลัง `storageRemote.Parent = ...` + PlayerRemoving — RemoteFunction ใหม่ `Remotes.PigLockAction`:
```lua
    local lockRate = {}
    local lockRemote = ReplicatedStorage.Remotes:FindFirstChild("PigLockAction") :: RemoteFunction?
    if not lockRemote then
        local r = Instance.new("RemoteFunction")
        r.Name = "PigLockAction"
        r.Parent = ReplicatedStorage.Remotes
        lockRemote = r
    end
    (lockRemote :: RemoteFunction).OnServerInvoke = function(player: Player, pigId: unknown, locked: unknown)
        local now = os.clock()
        if now - (lockRate[player] or -math.huge) < 0.3 then return false, "Wait" end
        lockRate[player] = now
        if type(pigId) ~= "string" or type(locked) ~= "boolean" then return false, "Invalid" end
        return PigService.SetLocked(player, pigId, locked)
    end
    Players.PlayerRemoving:Connect(function(p) lockRate[p] = nil end)
```

## ServerScriptService.Services.FarmUpgradeAndFactoryService (ไม่มีใน repo)

1. action "List": เพิ่ม `Locked = pig.Locked == true,` หลัง `Payout = payout,`
2. action "Process" ในลูปตรวจ (หลังเช็ก `BoothLocked`) — ทั้งชุดถูกปฏิเสธถ้ามีตัวที่ล็อก (เช็กก่อนคำนวณเงิน/ลบหมู):
```lua
                if pig.Locked == true then
                    return false, "PigLocked"
                end
```

## ServerScriptService.Services.NPCOrderService (มีใน repo — แพตช์แล้ว)
`CheckPig`: `if pig.Locked == true then return false, "PigLocked" end` หลังเช็ก InStorage; `serialize` เพิ่ม `Locked = pig.Locked == true,`

## ReplicatedStorage.Shared.Config.GameIcons (ไม่มีใน repo)
ต่อท้ายตาราง (หลัง `Globe`):
```lua
    PigLocked     = "rbxassetid://139868448221014",
    PigUnlocked   = "rbxassetid://113807046852294",
    PigLockBadge  = "rbxassetid://128286212687522",
```

## ReplicatedStorage.Shared.Config.Localization (ไม่มีใน repo)
หลัง `BoothLocked = {...}`:
```lua
    PigLocked = { th = "หมูตัวนี้ถูกล็อก ปลดล็อกก่อนขาย/แปรรูป", en = "This pig is locked. Unlock it before selling/processing." },
    PigLockedShort = { th = "ล็อกอยู่", en = "Locked" },
    PigLockOn = { th = "ล็อกหมูแล้ว ขาย/แปรรูปไม่ได้จนกว่าจะปลดล็อก", en = "Pig locked. It can't be sold or processed until unlocked." },
    PigLockOff = { th = "ปลดล็อกหมูแล้ว", en = "Pig unlocked." },
```

## ReplicatedStorage.Shared.Config.PigInformationText (ไม่มีใน repo)
หลัง `BoothLocked={...},`:
```lua
 PigLocked={"หมูตัวนี้ถูกล็อก ปลดล็อกก่อนขาย/แปรรูป","This pig is locked. Unlock it before selling/processing."},
 PigLockOn={"ล็อกหมูแล้ว ขาย/แปรรูปไม่ได้จนกว่าจะปลดล็อก","Pig locked. It can't be sold or processed until unlocked."},
 PigLockOff={"ปลดล็อกหมูแล้ว","Pig unlocked."},
 PigLockBtn={"ล็อก","Lock"},PigUnlockBtn={"ปลดล็อก","Unlock"},
```

## StarterPlayerScripts.Controllers.PigInspectController (ไม่มีใน repo)

1. `actLayout.Sell` แคบลงเพื่อเว้นที่ปุ่มล็อก: `size = UDim2.new(0.500, -50, 0, 39)` (เดิม `-4`)
2. หลัง `local notice` (ส่วน CORE CONTROLLER LOGIC): สร้างปุ่ม `Actions.PigLockToggle` (40x39 ที่ `UDim2.new(0.5,-44,0,47)` ปุ่มเงา + ImageLabel `LockIcon` 28x28), preload ไอคอน 3 รูป, ฟังก์ชัน `pigIsLocked()` (`record.Locked` → fallback attribute `Locked` บนโมเดล), `refreshPigLockUi()` (ปุ่มแสดงเฉพาะหมูของเรา `record.CanRename`; ล็อก = ปุ่มชมพู+กุญแจปิด, ปลดล็อก = ปุ่มเขียว+กุญแจเปิด; ปุ่มขายเป็นสีเทา+ป้าย `PigLockBadge` 22x22 ตอนล็อก) และ handler กดสลับ → `Remotes.PigLockAction:InvokeServer(id, want)` → ข้อความ `PigLockOn` / `PigLockOff` / เหตุผลจาก server
3. ใน `localize()` หลังลูปตั้งค่า `b.Active` ของปุ่ม action: `refreshPigLockUi() -- [PigLock 2026-12-15]`
4. ต้น handler `detail.Actions.Sell.Activated`:
```lua
		if record and record.CanRename == true and pigIsLocked() then -- [PigLock 2026-12-15]
			notice = "PigLocked"
			detail.Message.Text = tr(notice)
			return
		end
```
(ถึงไม่มีเช็กนี้ server ก็ตอบ `PigLocked` และ `transact` จะแสดงข้อความเดียวกัน)

## StarterPlayerScripts.UI.GameHUD (repo เก่ากว่า Studio มาก — ไม่ได้แพตช์ไฟล์ repo)

1. ก่อน `local function addPigCardTitle(...)` ใน My Pigs: helper `addPigLockBadge(card)` — ImageLabel `PigLockBadge` 32x32 ที่ `(8, 84)` มุมล่างซ้ายรูปหมู, `ICONS.PigLockBadge`, ZIndex 9
2. การ์ดโกดัง (หลัง `addPigCardTitle(card, pName, gender, ...)`): `if sp.Locked == true then addPigLockBadge(card) end`
3. การ์ดหมูในฟาร์ม (หลัง `addPigCardTitle(card, pName, sex, ...)`): `if pigModel:GetAttribute("Locked") == true then addPigLockBadge(card) end`
4. โรงงานแปรรูป แถวหมู (หลัง `corner(chkBtn, 8)`): `local pigLocked = pig.Locked == true` → ถ้าล็อก: ช่องติ๊กเป็นสีเทา + ป้ายกุญแจ, แถวพื้นเทา + เส้นขอบเทา, **ไม่ใส่ใน `rowCheckboxes`** (ปุ่ม "เลือก N ตัว"/แปรรูปหลายตัวจะข้ามตัวที่ล็อก); กดช่องติ๊ก → toast `T("PigLocked")`
5. ปุ่มแปรรูปรายตัว (ก่อน `local processing = false`): ถ้าล็อก ปุ่มเทา ข้อความ `T("PigLockedShort")` + ไอคอน `ICONS.PigLocked` 26px; กด → toast `T("PigLocked")` (ไม่เรียก server)

## StarterPlayerScripts.UI.NewSystemsUI (มีใน repo — แพตช์แล้ว)
ตาราง `ERR` + `REASON` เพิ่ม `PigLocked`; `clientCheck` → `if pig.Locked then return "PigLocked" end` (หน้าเลือกหมูส่งออเดอร์ NPC แสดงเหตุผล "หมูถูกล็อก (ปลดล็อกก่อน)")
