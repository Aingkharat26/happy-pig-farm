# Patches — Admin Console redesign + Broadcast/Reboot (2026-12-13)

สคริปต์ 3 ตัวนี้ repo ไม่ได้เก็บทั้งไฟล์ — ด้านล่างคือโค้ดที่เพิ่มเข้าไปใน Studio (ค้นด้วย script_grep `AdminConsole 2026-12-13`, `AdminBroadcastReboot 2026-12-13`, `AdminReboot 2026-12-13`)
ต้นฉบับก่อนแก้: `ServerStorage.Backups.AdminConsoleRedesign_2026-12-13` และ `ServerStorage.Backups.AdminBroadcastReboot_2026-12-13`

## 1) `ServerScriptService.Services.RewardsAndAdminService` (ModuleScript)

ด้านบน (ต่อจาก `local SantaEventControl = ...`):
```lua
-- [AdminBroadcastReboot 2026-12-13] Broadcast + Reboot Server backend
local AdminServerOps = require(script.Parent.AdminServerOpsService)
```

ใน `Service.Start()` ต่อจากบรรทัดสร้าง `adminRemote`:
```lua
    AdminServerOps.Start() -- [AdminBroadcastReboot 2026-12-13] Remotes.AdminAnnouncement + MessagingService + reboot holding
```

ใน `adminRemote.OnServerInvoke` ต่อจากบล็อก `JoinPlayerServer` (ก่อนหา target):
```lua
        -- [AdminBroadcastReboot 2026-12-13] server-wide ops (no target player needed)
        -- Broadcast: param = text or { Text = string, AllServers = boolean }
        -- RebootServer: param = countdown seconds (5..60, default 10)
        if action == "Broadcast" then
            local text = if type(param) == "table" then param.Text else param
            local allServers = type(param) == "table" and param.AllServers == true
            return AdminServerOps.Broadcast(player, text, allServers)
        elseif action == "RebootServer" then
            return AdminServerOps.Reboot(player, param)
        end
```

ก่อน `elseif action == "BalanceReport"` (action ใหม่ที่เรียกระบบเดิมที่มีอยู่แล้วเท่านั้น):
```lua
        -- [AdminConsole 2026-12-13] additive actions for the new Admin Console UI
        -- (each one only calls a backend that already exists: EconomyService.AddCandyCanes,
        --  PlazaTransformService.GetState/SetPlazaState (= chat /plaza), SantaEventControl.ScheduleIn (= /santaevent in))
        elseif action == "GiveCandyCanes" then
            local amount = math.clamp(math.floor(tonumber(param) or 0), 1, 1_000_000)
            local okCc, total = EconomyService.AddCandyCanes(target, amount)
            if not okCc then return false, "Unavailable" end
            return true, ("Gave +%d Candy Canes -> %s (total %s)"):format(amount, target.DisplayName, tostring(total))

        elseif action == "PlazaGet" or action == "PlazaSet" then
            local holder = game:GetService("ServerScriptService"):FindFirstChild("PlazaTransformServer")
            local mod = holder and holder:FindFirstChild("PlazaTransformService")
            if not (mod and mod:IsA("ModuleScript")) then return false, "Unavailable" end
            local okReq, Plaza = pcall(require, mod)
            if not okReq or type(Plaza) ~= "table" then return false, "Unavailable" end
            if action == "PlazaGet" then
                return true, Plaza.GetState()
            end
            local want = param == true
            local accepted = Plaza.SetPlazaState(want)
            if accepted == false then
                return true, if want then "Plaza is already the Christmas Tree" else "Plaza is already the Fountain"
            end
            return true, if want then "Plaza -> Christmas Tree" else "Plaza -> Fountain"

        elseif action == "SantaEventSchedule" then
            local mins = tonumber(param)
            if not mins or mins < 0 then return false, "Invalid" end
            SantaEventControl.ScheduleIn(mins, player.Name, tonumber(qty))
            return true, ("ตั้งเวลาเลื่อนซานต้าอีก %s นาที"):format(tostring(mins))
```

## 2) `ServerScriptService.Data.PigDataStore` (ModuleScript) — เพิ่มก่อน `function Store.Start()`
```lua
-- [AdminReboot 2026-12-13] save every open session right now (lock kept); used by Admin Console REBOOT SERVER
-- returns savedCount, totalCount (waits up to 20 s)
function Store.SaveAll(): (number, number)
    local savedCount, total, pending = 0, 0, 0
    for _,session in sessions do
        if not session.Opening and not session.Closing and not session.Lost then
            total += 1
            pending += 1
            task.spawn(function()
                local expires=os.clock()+10
                while session.Saving and os.clock()<expires do task.wait() end
                if save(session,false) then savedCount += 1 end
                pending -= 1
            end)
        end
    end
    local expires=os.clock()+20
    while pending>0 and os.clock()<expires do task.wait(.1) end
    return savedCount, total
end
```
`game:BindToClose` เดิมใน `Store.Start()` (เซฟทุก session ตอนปิดเซิร์ฟ) และใน `PlayerSettingsService` มีอยู่แล้ว — ไม่ได้แก้

## 3) `StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI` (LocalScript) — ปิดหน้าแอดมินเก่า
ก่อน `local function openAdminPanel()`:
```lua
-- [AdminConsole 2026-12-13] แผงแอดมินใหม่อยู่ที่ StarterPlayerScripts.UI.AdminConsoleUI (F2 / /admin)
-- หน้าต่างเก่าด้านล่างเก็บไว้เป็น fallback: ตั้ง true เพื่อใช้หน้าเก่า (และปิด AdminConsoleUI)
local USE_LEGACY_ADMIN_PANEL = false
```
และบรรทัดแรกใน `openAdminPanel()`:
```lua
    if not USE_LEGACY_ADMIN_PANEL then return end
```

## 5) [AdminAutoItemList 2026-12-13]
`ReplicatedStorage.Shared.Config.ItemRegistry` — comment ด้านบน `return table.freeze({` + `Legacy=true` ใน I001 (`Price=20, ForSale=false, Legacy=true, Units=40,`) และ I005 (`Price=250, ForSale=false, Legacy=true, Icon=...`)

`RewardsAndAdminService` ใน `GiveItem` ต่อจาก `if not item then return false, "Invalid" end`:
```lua
            -- [AdminAutoItemList 2026-12-13] ไอเทมที่เลิกใช้แล้ว (Legacy/Removed/Hidden) ให้ไม่ได้
            if type(item) ~= "table" or item.Legacy == true or item.Removed == true or item.Hidden == true then
                return false, ("%s ถูกลบออกจากเกมแล้ว ให้ไม่ได้"):format(tostring(param))
            end
```

## 4) `ServerScriptService.Services.PlayerService` — อยู่ใน repo แล้ว (`src/Server/Services/PlayerService.lua`, บล็อก `[AdminReboot 2026-12-13]` ใน `addPlayer`)
