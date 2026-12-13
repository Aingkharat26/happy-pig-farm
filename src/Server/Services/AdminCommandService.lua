--!strict
--[[
    ============================================================
    ADMIN CHAT COMMAND SERVICE (GIVE COINS / PIGS / ITEMS)
    ============================================================
    ใช้ได้สำหรับ:
    - ทุกคนเมื่อทดสอบใน Roblox Studio
    - เจ้าของแมพ (game.CreatorId) และ UserId ที่เพิ่มใน ADMINS ด้านล่าง

    คำสั่งที่รองรับ (พิมพ์ในแชทได้ทั้ง ! หรือ /):
      /admin                                  -- เปิดหน้าต่าง Admin Control Panel (เฉพาะแอดมิน)
      !givecoins <จำนวน>                      -- ให้เหรียญตัวเอง
      !givecoins <ชื่อผู้เล่น> <จำนวน>          -- ให้เหรียญผู้เล่นอื่น
      !givepig <C001|U001|LM001> [จำนวน]            -- เสกหมูให้ตัวเอง (เช่น !givepig U001)
      !givepig <ชื่อผู้เล่น> <C001|U001|LM001> [จำนวน] -- เสกหมูให้ผู้เล่นอื่น
      !giveitem <I001-I006> [จำนวน]           -- เสกไอเทมให้ตัวเอง
      !giveitem <ชื่อผู้เล่น> <I001-I006> [จำนวน] -- เสกไอเทมให้ผู้เล่นอื่น
      /santaevent [วินาที]                    -- เปิดอีเวนต์เลื่อนซานต้าทันที (ค่าเริ่ม 180 วิ, 30-1800)
      /santaevent stop                        -- ปิดอีเวนต์ซานต้า
      /santaevent in <นาที> [วินาที]           -- ตั้งเวลารอบถัดไป (ป้ายนับถอยหลัง แล้วเปิดเอง)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BreedRegistry = require(Shared.Config.PigBreedRegistry)
local ItemRegistry = require(Shared.Config.ItemRegistry)

local EconomyService = require(script.Parent.EconomyService)
local PigService = require(script.Parent.PigService)
local FarmUpgradeService = require(script.Parent.FarmUpgradeAndFactoryService)
local MailService = require(script.Parent.MailService)
local SantaEventControl = require(script.Parent.SantaEventControl)

-- [AdminSlots 2026-12-13] รายชื่อแอดมินย้ายไปที่เดียว: ServerStorage.Modules.AdminConfig (ADMIN_USER_IDS / GROUP_ID)
local AdminConfig = require(game:GetService("ServerStorage").Modules.AdminConfig)

local AdminCommandService = {}
local started = false

local function getOrCreateOpenAdminRemote(): RemoteEvent
    local remotes = ReplicatedStorage:FindFirstChild("Remotes")
    if not remotes then
        remotes = Instance.new("Folder")
        remotes.Name = "Remotes"
        remotes.Parent = ReplicatedStorage
    end
    local existing = remotes:FindFirstChild("OpenAdminPanel")
    if existing and existing:IsA("RemoteEvent") then
        return existing
    end
    local ev = Instance.new("RemoteEvent")
    ev.Name = "OpenAdminPanel"
    ev.Parent = remotes
    return ev
end

local function isAdmin(player: Player): boolean
    return AdminConfig.IsAdmin(player)
end

local function findPlayer(query: string): Player?
    local q = string.lower(query)
    if q == "me" then return nil end
    for _, p in ipairs(Players:GetPlayers()) do
        if string.lower(p.Name) == q or string.lower(p.DisplayName) == q then
            return p
        end
    end
    for _, p in ipairs(Players:GetPlayers()) do
        if string.sub(string.lower(p.Name), 1, #q) == q or string.sub(string.lower(p.DisplayName), 1, #q) == q then
            return p
        end
    end
    return nil
end

local function handleCommand(speaker: Player, rawText: string)
    if not isAdmin(speaker) then return end
    local trimmed = string.match(rawText, "^%s*(.-)%s*$") or ""
    local prefix = string.sub(trimmed, 1, 1)
    if prefix ~= "!" and prefix ~= "/" then return end

    local args = string.split(string.sub(trimmed, 2), " ")
    local cleanArgs = {}
    for _, a in ipairs(args) do
        if a ~= "" then table.insert(cleanArgs, a) end
    end
    if #cleanArgs == 0 then return end

    local cmd = string.lower(cleanArgs[1])

    -- 1. GIVE COINS / MONEY
    if cmd == "givecoins" or cmd == "givemoney" or cmd == "givegold" or cmd == "coins" then
        local target: Player = speaker
        local amount: number? = nil
        if #cleanArgs == 2 then
            amount = tonumber(cleanArgs[2])
        elseif #cleanArgs >= 3 then
            target = findPlayer(cleanArgs[2]) or speaker
            amount = tonumber(cleanArgs[3])
        end
        if amount and amount > 0 then
            local floored = math.floor(amount)
            local entry = MailService.SendAdminGift(target, speaker, "แอดมินส่งของขวัญให้คุณ!", "Admin Sent You a Gift!", { Coins = floored })
            print(("[Admin] GiveCoins Mail -> %s +%d (ok=%s)"):format(target.Name, floored, tostring(entry ~= nil)))
        else
            warn("[Admin] วิธีใช้: !givecoins <จำนวน> หรือ !givecoins <ชื่อผู้เล่น> <จำนวน>")
        end

    -- 2. GIVE PIG
    elseif cmd == "givepig" or cmd == "spawnpig" or cmd == "pig" then
        local target: Player = speaker
        local breedRaw: string? = nil
        local qty = 1

        if #cleanArgs >= 2 then
            local maybeBreed = string.upper(cleanArgs[2])
            if BreedRegistry.ById[maybeBreed] then
                breedRaw = maybeBreed
                qty = math.clamp(math.floor(tonumber(cleanArgs[3]) or 1), 1, 10)
            else
                local found = findPlayer(cleanArgs[2])
                if found then
                    target = found
                    breedRaw = cleanArgs[3] and string.upper(cleanArgs[3]) or nil
                    qty = math.clamp(math.floor(tonumber(cleanArgs[4]) or 1), 1, 10)
                else
                    breedRaw = maybeBreed
                end
            end
        end

        local breed = breedRaw and BreedRegistry.ById[breedRaw] or nil
        if breed then
            local entry = MailService.SendAdminGift(target, speaker, "แอดมินส่งหมูให้คุณ!", "Admin Sent You a Pig!", {
                PigBreedId = breed.BreedId,
                PigQty = qty,
            })
            print(("[Admin] GivePig Mail -> %s +%d %s (%s, ok=%s)"):format(target.Name, qty, breed.BreedId, breed.DisplayName, tostring(entry ~= nil)))
        else
            warn("[Admin] วิธีใช้: !givepig <C001|U001|LM001> [จำนวน] หรือ !givepig <ชื่อผู้เล่น> <C001|U001|LM001> [จำนวน]")
        end

    -- 3. GIVE ITEM
    elseif cmd == "giveitem" or cmd == "item" then
        local target: Player = speaker
        local itemRaw: string? = nil
        local qty = 1

        if #cleanArgs >= 2 then
            local maybeItem = string.upper(cleanArgs[2])
            if ItemRegistry[maybeItem] then
                itemRaw = maybeItem
                qty = math.clamp(math.floor(tonumber(cleanArgs[3]) or 1), 1, 99)
            else
                local found = findPlayer(cleanArgs[2])
                if found then
                    target = found
                    itemRaw = cleanArgs[3] and string.upper(cleanArgs[3]) or nil
                    qty = math.clamp(math.floor(tonumber(cleanArgs[4]) or 1), 1, 99)
                end
            end
        end

        if itemRaw and ItemRegistry[itemRaw] then
            local entry = MailService.SendAdminGift(target, speaker, "แอดมินส่งไอเทมให้คุณ!", "Admin Sent You an Item!", {
                Items = { [itemRaw] = qty },
            })
            print(("[Admin] GiveItem Mail -> %s +%d %s (ok=%s)"):format(target.Name, qty, itemRaw, tostring(entry ~= nil)))
        else
            warn("[Admin] วิธีใช้: !giveitem <I001-I006> [จำนวน] หรือ !giveitem <ชื่อผู้เล่น> <I001-I006> [จำนวน]")
        end

    -- 3.5 SEND PASS GIFT MAIL
    elseif cmd == "sendpass" or cmd == "givepass" then
        local target: Player = speaker
        local passParts = {}
        if #cleanArgs >= 2 then
            local maybeTarget = findPlayer(cleanArgs[2])
            local startIdx = 2
            if maybeTarget then
                target = maybeTarget
                startIdx = 3
            end
            for i = startIdx, #cleanArgs do
                table.insert(passParts, cleanArgs[i])
            end
        end
        local passName = if #passParts > 0 then table.concat(passParts, " ") else "VIP Farm Pass"
        local passId = passName:gsub("%W+", "")
        MailService.SendPassGift(target, speaker.DisplayName, passId, passName, passName, speaker.UserId)
        print(("[Admin] SendPass -> %s (%s)"):format(target.Name, passName))

    -- 4. INSTANT BIRTH & RESET BREED COOLDOWN
    elseif cmd == "birth" or cmd == "instantbirth" or cmd == "fastbirth" then
        local target: Player = speaker
        if #cleanArgs >= 2 then
            local found = findPlayer(cleanArgs[2])
            if found then target = found end
        end
        local PigDataStore = require(script.Parent.Parent.Data.PigDataStore)
        local pregnancies = PigDataStore.Pregnancies(target)
        local records = PigDataStore.List(target)
        if pregnancies and records then
            local count = 0
            for _, row in pairs(pregnancies) do
                if row.Status == "Pregnant" then
                    row.Remaining = 0
                    count += 1
                end
            end
            for _, pig in pairs(records) do
                pig.BreedingCooldownRemaining = 0
            end
            task.delay(1.5, function()
                if target.Parent == Players then
                    FarmUpgradeService.SyncPlayerFarmAttributes(target)
                end
            end)
            print(("[Admin] InstantBirth -> %s (Pregnancies=%d, Cooldowns Reset)"):format(target.Name, count))
        end

    -- 4.5 SANTA SLEIGH EVENT (เปิดทันที / หยุด / ตั้งเวลา)
    elseif cmd == "santaevent" or cmd == "xmasevent" or cmd == "santa" then
        local sub = cleanArgs[2] and string.lower(cleanArgs[2]) or ""
        if sub == "stop" or sub == "end" or sub == "off" then
            local was = SantaEventControl.Stop("admin:" .. speaker.Name)
            print(("[Admin] SantaEvent stop by %s (was active=%s)"):format(speaker.Name, tostring(was)))
        elseif sub == "in" then
            local mins = tonumber(cleanArgs[3])
            if mins and mins >= 0 then
                SantaEventControl.ScheduleIn(mins, speaker.Name, tonumber(cleanArgs[4]))
                print(("[Admin] SantaEvent scheduled in %s min by %s"):format(tostring(mins), speaker.Name))
            else
                warn("[Admin] วิธีใช้: /santaevent in <นาที> [วินาที]")
            end
        else
            local endsAt, d = SantaEventControl.StartNow(speaker.Name, tonumber(cleanArgs[2]))
            print(("[Admin] SantaEvent START by %s for %ds (endsAt=%.0f)"):format(speaker.Name, d, endsAt))
        end

    -- 5. OPEN ADMIN UI PANEL
    elseif cmd == "admin" or cmd == "adminui" or cmd == "adminpanel" then
        getOrCreateOpenAdminRemote():FireClient(speaker)
    end
end

local function registerSlashCommands()
    local folder = TextChatService:FindFirstChild("TextChatCommands") or TextChatService:WaitForChild("TextChatCommands", 10)
    if not folder then return end
    local defs = {
        { Name = "AdminOpenPanel", Primary = "/admin", Secondary = "/adminpanel" },
        { Name = "AdminGiveCoins", Primary = "/givecoins", Secondary = "/givemoney" },
        { Name = "AdminGivePig", Primary = "/givepig", Secondary = "/spawnpig" },
        { Name = "AdminGiveItem", Primary = "/giveitem", Secondary = "/item" },
        { Name = "AdminInstantBirth", Primary = "/birth", Secondary = "/instantbirth" },
        { Name = "AdminSantaEvent", Primary = "/santaevent", Secondary = "/xmasevent" },
    }
    for _, def in ipairs(defs) do
        local existing = folder:FindFirstChild(def.Name)
        if existing then existing:Destroy() end
        local cmd = Instance.new("TextChatCommand")
        cmd.Name = def.Name
        cmd.PrimaryAlias = def.Primary
        cmd.SecondaryAlias = def.Secondary
        cmd.Triggered:Connect(function(textSource, unfilteredText)
            local player = Players:GetPlayerByUserId(textSource.UserId)
            if player then
                handleCommand(player, unfilteredText)
            end
        end)
        cmd.Parent = folder
    end
end

function AdminCommandService.Start()
    if started then return end
    started = true

    getOrCreateOpenAdminRemote()
    task.spawn(function()
        pcall(registerSlashCommands)
    end)

    local function bindPlayer(p: Player)
        p.Chatted:Connect(function(msg)
            handleCommand(p, msg)
        end)
    end
    Players.PlayerAdded:Connect(bindPlayer)
    for _, p in ipairs(Players:GetPlayers()) do
        bindPlayer(p)
    end
end

return AdminCommandService
