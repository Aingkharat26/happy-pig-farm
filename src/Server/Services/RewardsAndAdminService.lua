--!strict
--[[
    ============================================================
    REWARDS (REDEEM CODE + PLAYTIME) & ADMIN PANEL SERVICE
    ============================================================
    - RedeemCode: แลกโค้ดรับเหรียญและไอเทมฟรี (1 ครั้งต่อโค้ด)
    - PlaytimeRewards: นับเวลาออนไลน์และกดรับของฟรีตามขั้น
    - AdminPanel: เฉพาะ Studio / เจ้าของแมพ / UserId ใน ADMINS เท่านั้น
      เสกเงิน, เสกหมู C001/U001/LM001, เสกไอเทม I001-I006, เร่งหมูโต Adult, รักษาทั้งหมด
]]

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CollectionService = game:GetService("CollectionService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local RewardsConfig = require(Shared.Config.RewardsConfig)
local BreedRegistry = require(Shared.Config.PigBreedRegistry)
local ItemRegistry = require(Shared.Config.ItemRegistry)
local PigConfig = require(Shared.Config.PigConfig)
local GrowthConfig = require(Shared.Config.PigGrowthConfig)
local PigStats = require(Shared.Modules.PigStats)
local TagTemplates = require(Shared.Config.TagTemplates)
local PigSkillRegistry = require(Shared.Config.PigSkillRegistry)

local EconomyService = require(script.Parent.EconomyService)
local PigService = require(script.Parent.PigService)
local FarmUpgradeService = require(script.Parent.FarmUpgradeAndFactoryService)
local PigDataStore = require(script.Parent.Parent.Data.PigDataStore)
local PigGrowthService = require(script.Parent.Parent.Pigs.PigGrowthService)
local MailService = require(script.Parent.MailService)
local TelemetryService = require(script.Parent.TelemetryService)
local CoopBossService = require(script.Parent.CoopBossService)
local AdminJoinService = require(script.Parent.AdminJoinService)

-- [AdminSlots 2026-12-13] รายชื่อแอดมินย้ายไปที่เดียว: ServerStorage.Modules.AdminConfig
local AdminConfig = require(game:GetService("ServerStorage").Modules.AdminConfig)

local Service = {}
local started = false

local joinTimeByUser: { [number]: number } = {}
local claimedCodesByUser: { [number]: { [string]: boolean } } = {}
local claimedPlaytimeByUser: { [number]: { [number]: boolean } } = {}

local SantaEventControl = require(script.Parent.SantaEventControl)
-- [AdminBroadcastReboot 2026-12-13] Broadcast + Reboot Server backend
local AdminServerOps = require(script.Parent.AdminServerOpsService)
-- [AdminRedeemCodes 2026-12-18] admin-managed redeem codes (DataStore RedeemCodes_v1)
local RedeemCodeService = require(script.Parent.RedeemCodeService)

local function isAdmin(player: Player): boolean
    return AdminConfig.IsAdmin(player)
end

local function getOrCreateRemote(name: string, className: string): Instance
    local remotes = ReplicatedStorage:FindFirstChild("Remotes")
    if not remotes then
        remotes = Instance.new("Folder")
        remotes.Name = "Remotes"
        remotes.Parent = ReplicatedStorage
    end
    local existing = remotes:FindFirstChild(name)
    if existing then return existing end
    local r = Instance.new(className)
    r.Name = name
    r.Parent = remotes
    return r
end

-- [EconomyBalance 2026-12-13] โค้ดที่ใช้แล้ว (ถาวร) + รางวัลออนไลน์ที่รับแล้ว (ต่อวัน UTC) เซฟใน PigDataStore.Economy
-- กันการย้ายเซิร์ฟเวอร์แล้วรับซ้ำ (เดิมเก็บแค่ใน memory ของเซิร์ฟเวอร์)
local function savedCodes(player: Player): { [string]: any }?
    local economy = PigDataStore.Economy(player)
    if not economy then return nil end
    if type(economy.RedeemedCodes) ~= "table" then economy.RedeemedCodes = {} end
    return economy.RedeemedCodes
end

local function savedPlaytime(player: Player): { [string]: any }?
    local daily = PigDataStore.Daily(player)
    return daily and daily.Playtime
end

local function grantBundle(player: Player, coins: number?, items: { [string]: number }?)
    if coins and coins > 0 then
        EconomyService.AddCoins(player, coins)
    end
    if items then
        for itemId, qty in pairs(items) do
            if ItemRegistry[itemId] and qty > 0 then
                EconomyService.AddItem(player, itemId, qty)
            end
        end
    end
end

function Service.Start()
    if started then return end
    started = true

    local rewardsRemote = getOrCreateRemote("RewardsAction", "RemoteFunction") :: RemoteFunction
    local adminRemote = getOrCreateRemote("AdminPanelAction", "RemoteFunction") :: RemoteFunction
    AdminServerOps.Start() -- [AdminBroadcastReboot 2026-12-13] Remotes.AdminAnnouncement + MessagingService + reboot holding
    RedeemCodeService.Start() -- [AdminRedeemCodes 2026-12-18]

    local function initPlayer(p: Player)
        if not joinTimeByUser[p.UserId] then
            joinTimeByUser[p.UserId] = os.clock()
        end
        if not claimedCodesByUser[p.UserId] then
            claimedCodesByUser[p.UserId] = {}
        end
        if not claimedPlaytimeByUser[p.UserId] then
            claimedPlaytimeByUser[p.UserId] = {}
        end
        p:SetAttribute("IsGameAdmin", isAdmin(p))
    end

    Players.PlayerAdded:Connect(initPlayer)
    for _, p in ipairs(Players:GetPlayers()) do
        initPlayer(p)
    end

    -- ========================================================
    -- REDEEM CODES & PLAYTIME REWARDS REMOTE
    -- ========================================================
    rewardsRemote.OnServerInvoke = function(player: Player, action: string, arg: any)
        initPlayer(player)
        local uid = player.UserId

        if action == "GetState" then
            local elapsed = math.floor(os.clock() - (joinTimeByUser[uid] or os.clock()))
            for code in pairs(savedCodes(player) or {}) do
                claimedCodesByUser[uid][code] = true
            end
            for id in pairs(savedPlaytime(player) or {}) do
                local n = tonumber(id)
                if n then claimedPlaytimeByUser[uid][n] = true end
            end
            return true, {
                Elapsed = elapsed,
                ClaimedPlaytime = claimedPlaytimeByUser[uid],
                ClaimedCodes = claimedCodesByUser[uid],
            }

        elseif action == "RedeemCode" and type(arg) == "string" then
            local code = string.upper(string.match(arg, "^%s*(.-)%s*$") or "")
            -- [AdminRedeemCodes 2026-12-18] admin codes (DataStore) first, RewardsConfig is the fallback
            do
                local savedTbl = savedCodes(player)
                if not savedTbl then return false, "Unavailable" end
                if claimedCodesByUser[uid][code] then savedTbl[code] = savedTbl[code] or os.time() end
                local handled, okR, resR = RedeemCodeService.TryRedeem(player, code, savedTbl)
                if handled then
                    if okR then claimedCodesByUser[uid][code] = true end
                    return okR == true, resR
                end
            end
            local spec = RewardsConfig.Codes[code]
            if not spec then
                return false, "CodeInvalid"
            end
            local codes = savedCodes(player)
            if not codes then return false, "Unavailable" end
            if claimedCodesByUser[uid][code] or codes[code] then
                return false, "CodeAlreadyUsed"
            end
            claimedCodesByUser[uid][code] = true
            codes[code] = os.time()
            grantBundle(player, spec.Coins, spec.Items)
            return true, {
                Code = code,
                DescTH = spec.DescTH,
                DescEN = spec.DescEN,
            }

        elseif action == "ClaimPlaytime" and type(arg) == "number" then
            local slot = RewardsConfig.Playtime[arg]
            if not slot then return false, "Invalid" end
            local played = savedPlaytime(player)
            if not played then return false, "Unavailable" end
            if claimedPlaytimeByUser[uid][arg] or played[tostring(arg)] then
                return false, "ClaimedLbl"
            end
            local elapsed = os.clock() - (joinTimeByUser[uid] or os.clock())
            if elapsed < slot.Seconds then
                return false, "Wait"
            end
            claimedPlaytimeByUser[uid][arg] = true
            played[tostring(arg)] = true
            grantBundle(player, slot.Coins, slot.Items)
            return true, { Id = arg }
        end

        return false, "Invalid"
    end

    -- ========================================================
    -- ADMIN PANEL REMOTE (STRICTLY SERVER-VALIDATED)
    -- ========================================================
    adminRemote.OnServerInvoke = function(player: Player, action: string, targetUserId: number?, param: any, qty: number?)
        if not isAdmin(player) then
            return false, "Denied"
        end

        if action == "ListPlayers" then
            local list = {}
            for _, p in ipairs(Players:GetPlayers()) do
                table.insert(list, {
                    UserId = p.UserId,
                    Name = p.Name,
                    DisplayName = p.DisplayName,
                    FarmId = p:GetAttribute("FarmId"),
                })
            end
            return true, list
        end

        -- [AdminSlots 2026-12-13] แอดมินตามไปเซิร์ฟเวอร์ของผู้เล่น (param = Username/UserId หรือใช้ targetUserId)
        -- returns ok: boolean, message: string, payload: AdminJoinService.JoinResult
        if action == "JoinPlayerServer" then
            local joinTarget: any = if (type(param) == "string" and param ~= "") or type(param) == "number" then param else targetUserId
            local okJoin, payload = AdminJoinService.JoinPlayerServer(player, joinTarget)
            return okJoin, payload.Message, payload
        end

        if action == "TpTo" then
            local query = if type(param) == "table" then param.Target else param
            local uid = AdminJoinService.ResolveUserId(if query ~= nil and query ~= "" then query else targetUserId)
            local targetPlr = if uid then Players:GetPlayerByUserId(uid) else nil
            if targetPlr and targetPlr.Parent == Players then
                if targetPlr == player then return false, "ไม่สามารถวาร์ปหาตัวเองได้" end
                local tChar, aChar = targetPlr.Character, player.Character
                if tChar and tChar.PrimaryPart and aChar then
                    aChar:PivotTo(tChar:GetPivot() * CFrame.new(0, 0, 4))
                    return true, ("วาร์ปไปหา %s แล้ว"):format(targetPlr.DisplayName)
                end
                return false, "ไม่พบตัวละครของผู้เล่นเป้าหมาย"
            end
            if not uid then return false, "ไม่พบผู้เล่น (พิมพ์ Username หรือ UserId)" end
            local okTp, resTp = AdminJoinService.JoinPlayerServer(player, uid, { AdminTeleportToUserId = uid })
            return okTp, (if type(resTp) == "table" and resTp.Message then resTp.Message else tostring(resTp))
        elseif action == "Bring" then
            local query = if type(param) == "table" then param.Target else param
            local uid = AdminJoinService.ResolveUserId(if query ~= nil and query ~= "" then query else targetUserId)
            local targetPlr = if uid then Players:GetPlayerByUserId(uid) else nil
            local aChar = player.Character
            if not (aChar and aChar.PrimaryPart) then return false, "ไม่พบตัวละครของคุณ" end
            if targetPlr and targetPlr.Parent == Players then
                if targetPlr == player then return false, "ไม่สามารถดึงตัวเองได้" end
                local tChar = targetPlr.Character
                if not tChar then return false, "ไม่พบตัวละครของผู้เล่นเป้าหมาย" end
                tChar:PivotTo(aChar:GetPivot() * CFrame.new(0, 0, -4))
                return true, ("ดึง %s มาหาแล้ว"):format(targetPlr.DisplayName)
            end
            if #Players:GetPlayers() >= AdminConfig.MAX_SERVER_SLOTS then
                return false, ("เซิร์ฟเวอร์เต็ม %d/%d ช่องแล้ว ไม่สามารถดึงคนเพิ่มได้"):format(AdminConfig.MAX_SERVER_SLOTS, AdminConfig.MAX_SERVER_SLOTS)
            end
            local activeFarms = 0
            for _, plr in ipairs(Players:GetPlayers()) do
                if type(plr:GetAttribute("FarmId")) == "number" then activeFarms += 1 end
            end
            local enteredSpec = false
            if activeFarms >= AdminConfig.NORMAL_PLAYER_CAP and type(player:GetAttribute("FarmId")) == "number" then
                local PlayerService = require(script.Parent.PlayerService)
                enteredSpec = PlayerService.EnterSpectatorMode(player)
            end
            local okB, msgB = AdminJoinService.SendCrossServerBring(player, query or targetUserId)
            if okB and enteredSpec then
                msgB ..= " (สลับแอดมินเป็นโหมด Spectator เพื่อเปิดช่องฟาร์มให้แล้ว)"
            end
            return okB, msgB
        elseif action == "Kick" then
            local req = if type(param) == "table" then param else {}
            local reason = if type(req.Reason) == "string" then (req.Reason:match("^%s*(.-)%s*$") or "") else ""
            if reason == "" then reason = "ถูกเตะออกจากเซิร์ฟเวอร์ โดยแอดมิน" end
            local query = if req.Target ~= nil and req.Target ~= "" then req.Target else targetUserId
            local uid = AdminJoinService.ResolveUserId(query)
            local targetPlr = if uid then Players:GetPlayerByUserId(uid) else nil
            if targetPlr and targetPlr.Parent == Players then
                if targetPlr == player then return false, "ไม่สามารถเตะตัวเองได้" end
                if AdminConfig.IsAdmin(targetPlr) and not RunService:IsStudio() then
                    return false, "ไม่สามารถเตะ Admin/Dev ด้วยกันได้"
                end
                local tName = targetPlr.DisplayName
                targetPlr:Kick("ถูกเตะออกจากเซิร์ฟเวอร์ โดยแอดมิน\nเหตุผล: " .. reason)
                return true, ("เตะ %s ออกแล้ว (เหตุผล: %s)"):format(tName, reason)
            end
            return AdminJoinService.SendCrossServerKick(player, query, reason)
        elseif action == "Ban" then
            local req = if type(param) == "table" then param else {}
            local reason = if type(req.Reason) == "string" then (req.Reason:match("^%s*(.-)%s*$") or "") else ""
            if reason == "" then return false, "กรุณาพิมพ์เหตุผลในการแบน" end
            local query = if req.Target ~= nil and req.Target ~= "" then req.Target else targetUserId
            local uid = AdminJoinService.ResolveUserId(query)
            if not uid then return false, "ไม่พบผู้เล่น (พิมพ์ Username หรือ UserId)" end
            if uid == player.UserId then return false, "ไม่สามารถแบนตัวเองได้" end
            if AdminConfig.ADMIN_USER_IDS[uid] == true or (game.CreatorType == Enum.CreatorType.User and uid == game.CreatorId) then
                return false, "ไม่สามารถแบน Admin/Dev ด้วยกันได้"
            end
            local hours = tonumber(req.DurationHours) or 0
            local durationSec = if hours <= 0 then -1 else math.floor(hours * 3600)
            local durLabel = if durationSec < 0 then "ถาวร" else (tostring(hours) .. " ชม.")
            if RunService:IsStudio() then
                local tp = Players:GetPlayerByUserId(uid)
                if tp then
                    tp:Kick(("ถูกแบน (%s)\nเหตุผล: %s"):format(durLabel, reason))
                end
                return true, ("[Studio] ทดสอบแบน UserId %d (%s) เหตุผล: %s"):format(uid, durLabel, reason)
            end
            local okBan, errBan = pcall(function()
                Players:BanAsync({
                    UserIds = { uid },
                    ApplyToUniverse = true,
                    Duration = durationSec,
                    DisplayReason = reason,
                    PrivateReason = ("Banned by %s (%d): %s"):format(player.Name, player.UserId, reason),
                    ExcludeAltAccounts = false,
                })
            end)
            if not okBan then return false, "BanAsync failed: " .. tostring(errBan) end
            return true, ("แบน UserId %d (%s) สำเร็จ! เหตุผล: %s"):format(uid, durLabel, reason)
        elseif action == "Unban" then
            local req = if type(param) == "table" then param else {}
            local query = if req.Target ~= nil and req.Target ~= "" then req.Target else param
            local uid = AdminJoinService.ResolveUserId(query)
            if not uid then return false, "กรุณาพิมพ์ UserId หรือ Username ที่ต้องการปลดแบน" end
            if RunService:IsStudio() then
                return true, ("[Studio] ทดสอบปลดแบน UserId %d เรียบร้อย"):format(uid)
            end
            local okUn, errUn = pcall(function()
                Players:UnbanAsync({
                    UserIds = { uid },
                    ApplyToUniverse = true,
                })
            end)
            if not okUn then return false, "UnbanAsync failed: " .. tostring(errUn) end
            return true, ("ปลดแบน UserId %d สำเร็จแล้ว"):format(uid)
        end

        -- [AdminRedeemCodes 2026-12-18] redeem code management (param = table, see RedeemCodeService)
        if action == "CodesList" then
            return RedeemCodeService.List()
        elseif action == "CodeCreate" then
            return RedeemCodeService.Create(player, param)
        elseif action == "CodeUpdate" then
            return RedeemCodeService.Update(player, param)
        elseif action == "CodeSetEnabled" then
            return RedeemCodeService.SetEnabled(player, param)
        elseif action == "CodeDelete" then
            return RedeemCodeService.Delete(player, param)
        elseif action == "CodeRestoreBuiltIn" then
            return RedeemCodeService.RestoreBuiltIn(player, param)
        end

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

        local uidNum = tonumber(targetUserId)
        local target = if uidNum then Players:GetPlayerByUserId(uidNum) else player
        if not target then return false, "Unavailable" end

        if action == "GiveCoins" then
            local amount = math.clamp(math.floor(tonumber(param) or 0), 1, 10_000_000)
            local entry = MailService.SendAdminGift(target, player, "แอดมินส่งของขวัญให้คุณ!", "Admin Sent You a Gift!", { Coins = amount })
            if not entry then return false, "Unavailable" end
            return true, ("Sent +%d Coins mail -> %s"):format(amount, target.DisplayName)

        elseif action == "GivePig" and (type(param) == "string" or type(param) == "table") then
            local breedId = if type(param) == "table" then param.BreedId else param
            local reqGender = if type(param) == "table" then param.Gender else nil
            local breed = if type(breedId) == "string" then BreedRegistry.ById[breedId] else nil
            if not breed then return false, "Unavailable" end
            local pigGender: string? = nil
            if (reqGender == "Male" or reqGender == "Female") and breed.FixedGender ~= "None" then
                pigGender = reqGender
            end
            local count = math.clamp(math.floor(tonumber(qty) or 1), 1, 5)
            local entry = MailService.SendAdminGift(target, player, "แอดมินส่งหมูให้คุณ!", "Admin Sent You a Pig!", {
                PigBreedId = breed.BreedId,
                PigQty = count,
                PigGender = pigGender,
            })
            if not entry then return false, "Unavailable" end
            local gLabel = if pigGender then (" (" .. pigGender .. ")") else ""
            return true, ("Sent %s%s ×%d mail -> %s"):format(breed.DisplayName, gLabel, count, target.DisplayName)

        elseif action == "GiveItem" and type(param) == "string" then
            local item = ItemRegistry[param]
            if not item then return false, "Invalid" end
            -- [AdminAutoItemList 2026-12-13] ไอเทมที่เลิกใช้แล้ว (Legacy/Removed/Hidden) ให้ไม่ได้
            if type(item) ~= "table" or item.Legacy == true or item.Removed == true or item.Hidden == true then
                return false, ("%s ถูกลบออกจากเกมแล้ว ให้ไม่ได้"):format(tostring(param))
            end
            local count = math.clamp(math.floor(tonumber(qty) or 5), 1, 99)
            local entry = MailService.SendAdminGift(target, player, "แอดมินส่งไอเทมให้คุณ!", "Admin Sent You an Item!", {
                Items = { [param] = count },
            })
            if not entry then return false, "Unavailable" end
            return true, ("Sent %s ×%d mail -> %s"):format(item.Name, count, target.DisplayName)

        elseif action == "SendGiftMail" then
            MailService.SendAdminGift(target, player, "ของขวัญพิเศษจากแอดมิน!", "Special Admin Gift!", {
                Coins = 1000,
                Items = { I011 = 1 },
            })
            return true, ("Sent Gift Mail -> %s"):format(target.DisplayName)

        elseif action == "SendPassMail" then
            local passName = if type(param) == "string" and param ~= "" then param else "VIP Farm Pass"
            local passId = passName:gsub("%W+", "")
            MailService.SendPassGift(target, player.DisplayName, passId, passName, passName, player.UserId)
            return true, ("Sent Pass (%s) -> %s"):format(passName, target.DisplayName)

        elseif action == "GrowAllAdult" then
            local records = PigDataStore.List(target)
            if not records then return false, "Unavailable" end
            local grown = 0
            local BreedRegistry = require(Shared.Config.PigBreedRegistry)
            local PigProgression = require(script.Parent.Parent.Pigs.PigProgression)
            for id, pig in records do
                local breed = pig.BreedId and BreedRegistry.ById[pig.BreedId]
                local d = GrowthConfig.ForRarity(breed and breed.Rarity)
                if pig.GrowthState then
                    pig.GrowthState.Stage = "Adult"
                    pig.GrowthState.IsMature = true
                    pig.GrowthState.TargetAdultSeconds = d.AdultSeconds
                    pig.GrowthState.EffectiveGrowthSeconds = d.AdultSeconds
                    pig.GrowthState.Progress = 1
                end
                pig.Stage = "Adult"
                pig.State = PigStats.ComputeState(pig)
                for _, model in ipairs(CollectionService:GetTagged(PigConfig.Tag)) do
                    if model:GetAttribute("PigId") == id and model:GetAttribute("OwnerUserId") == target.UserId then
                        local adultScale = (pig.GrowthState and pig.GrowthState.AdultScale) or 1
                        if pig.GrowthState then
                            PigGrowthService.Apply(model :: Model, pig.GrowthState, adultScale)
                            PigGrowthService.Publish(model :: Model, pig.GrowthState)
                            PigProgression.Publish(pig, model :: Model)
                        end
                        PigService.RefreshPigStats(target, id)
                        model:SetAttribute("JustGrewAt", workspace:GetServerTimeNow())
                        grown += 1
                    end
                end
            end
            return true, ("Adult ×%d -> %s"):format(grown, target.DisplayName)

        elseif action == "FullCareAll" then
            local records = PigDataStore.List(target)
            if not records then return false, "Unavailable" end
            for id, pig in records do
                pig.Hunger, pig.Thirst, pig.Cleanliness, pig.Happiness, pig.Health = 100, 100, 100, 100, 100
                pig.IsSick, pig.IsPoisoned, pig.IsDirty = false, false, false
                for _, model in ipairs(CollectionService:GetTagged(PigConfig.Tag)) do
                    if model:GetAttribute("PigId") == id and model:GetAttribute("OwnerUserId") == target.UserId then
                        model:SetAttribute("Health", 100)
                        model:SetAttribute("Cleanliness", 100)
                        model:SetAttribute("Fullness", 100)
                        model:SetAttribute("Hydration", 100)
                        model:SetAttribute("Happiness", 100)
                        model:SetAttribute("IsSick", false)
                        model:SetAttribute("IsPoisoned", false)
                        model:SetAttribute("IsDirty", false)
                    end
                end
            end
            return true, ("Full Care -> %s"):format(target.DisplayName)

        elseif action == "InstantBirth" then
            local pregnancies = PigDataStore.Pregnancies(target)
            local records = PigDataStore.List(target)
            if not pregnancies or not records then return false, "Unavailable" end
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
            return true, ("Instant Birth ×%d (+Reset Cooldown) -> %s"):format(count, target.DisplayName)

        elseif action == "RushExpeditions" then
            local expeditions = PigDataStore.Expeditions(target)
            if not expeditions then return false, "Unavailable" end
            local now = os.time()
            local count = 0
            if type(param) == "string" and param ~= "" then
                local exp = expeditions[param]
                if not exp then return false, "Unavailable" end
                exp.EndsAt = now
                count = 1
            else
                for _, exp in pairs(expeditions) do
                    if (exp.EndsAt or 0) > now then
                        exp.EndsAt = now
                        count += 1
                    end
                end
            end
            return true, ("Rushed Expeditions ×%d -> %s"):format(count, target.DisplayName)

        elseif action == "SantaEventStart" then
            local endsAt, d = SantaEventControl.StartNow(player.Name, if type(param) == "number" then param else nil)
            return true, ("เปิดอีเวนต์เลื่อนซานต้าแล้ว %d วินาที"):format(d)

        elseif action == "SantaEventStop" then
            local was = SantaEventControl.Stop("admin:" .. player.Name)
            return true, if was then "ปิดอีเวนต์เลื่อนซานต้าแล้ว" else "อีเวนต์ซานต้าไม่ได้เปิดอยู่"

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

        elseif action == "BalanceReport" then
            return true, TelemetryService.GetBalanceReport()

        elseif action == "AddFarmLevel" then
            local levels = math.clamp(math.floor(tonumber(param) or 1), 1, 100)
            local okFL, FL = pcall(require, script.Parent.FarmLevelService)
            if not okFL or not FL then return false, "Unavailable" end
            local okAdd, res = (FL :: any).AddLevels(target, levels)
            if not okAdd then return false, tostring(res or "Unavailable") end
            local lv = if type(res) == "table" then (res.Level or 1) else 1
            return true, ("Added +%d Level (Now Lv.%d) -> %s"):format(levels, lv, target.DisplayName)

        elseif action == "TriggerPigSkill" then
            local req = if type(param) == "table" then param else {}
            local skillTarget = target
            if tonumber(req.TargetUserId) then
                local found = Players:GetPlayerByUserId(tonumber(req.TargetUserId) :: number)
                if found then skillTarget = found end
            end
            local skillId = tostring(req.SkillId or "")
            local skillInfo = PigSkillRegistry.FindById(skillId)
            if not skillInfo then
                return false, "UnknownSkill"
            end
            local forceProc = (req.ForceProc == true)
            local okSvc, svc = pcall(require, script.Parent.FarmUpgradeAndFactoryService)
            if not okSvc or type(svc) ~= "table" then
                return false, "ServiceUnavailable"
            end
            local triggerFn = (svc :: any)["Trigger" .. skillInfo.Id]
            if type(triggerFn) ~= "function" then
                return false, "SkillHandlerMissing"
            end
            local okRun, res = triggerFn(skillTarget, forceProc)
            if okRun then
                local procState = if type(res) == "table" and res.Proc ~= nil then tostring(res.Proc) else "true"
                return true, ("%s (Force=%s, Proc=%s) -> %s"):format(skillInfo.Id, tostring(forceProc), procState, skillTarget.DisplayName)
            end
            return false, ("%s -> %s: %s"):format(skillInfo.Id, skillTarget.DisplayName, tostring(res))

        elseif action == "SetPlayerTag" then
            local req = if type(param) == "table" then param else {}
            local tagTarget = target
            if tonumber(req.TargetUserId) then
                local found = Players:GetPlayerByUserId(tonumber(req.TargetUserId) :: number)
                if found then tagTarget = found end
            elseif type(req.Target) == "string" and req.Target ~= "" then
                local q = string.lower((req.Target:match("^%s*(.-)%s*$") or ""))
                for _, plr in ipairs(Players:GetPlayers()) do
                    if string.lower(plr.Name) == q or string.lower(plr.DisplayName) == q or tostring(plr.UserId) == q then
                        tagTarget = plr
                        break
                    end
                end
            end
            local econ = PigDataStore.Economy(tagTarget)
            local clear = (req.Clear == true)
            local rawText = if type(req.Text) == "string" then (req.Text:match("^%s*(.-)%s*$") or "") else ""
            rawText = rawText:gsub("[<>&]", "")
            if clear or rawText == "" then
                if econ then
                    econ.CustomTag = ""
                    econ.CustomTagStyle = "Normal"
                    econ.CustomTagColor = "#FFD24C"
                end
                tagTarget:SetAttribute("CustomTag", "")
                tagTarget:SetAttribute("CustomTagStyle", "Normal")
                tagTarget:SetAttribute("CustomTagColor", "#FFD24C")
                return true, ("Cleared custom tag -> %s"):format(tagTarget.DisplayName)
            end
            local cleanText = string.sub(rawText, 1, 20)
            local style = if TagTemplates.IsValid(req.Style) then req.Style else "Normal"
            local color = if type(req.Color) == "string" and req.Color:match("^#%x%x%x%x%x%x$") then string.upper(req.Color) else "#FFD24C"
            if econ then
                econ.CustomTag = cleanText
                econ.CustomTagStyle = style
                econ.CustomTagColor = color
            end
            tagTarget:SetAttribute("CustomTag", cleanText)
            tagTarget:SetAttribute("CustomTagStyle", style)
            tagTarget:SetAttribute("CustomTagColor", color)
            return true, ("Set Tag [%s] (%s) -> %s"):format(cleanText, style, tagTarget.DisplayName)

        elseif action == "RushCoop" then
            local touched = CoopBossService.StudioRush(target)
            return true, ("Rushed Co-op / Boss ×%d -> %s"):format(touched, target.DisplayName)

        elseif action == "ResetCooldowns" then
            local records = PigDataStore.List(target)
            local expeditions = PigDataStore.Expeditions(target)
            local now = os.time()
            local breedReset = 0
            local expReset = 0
            if records then
                for _, pig in pairs(records) do
                    if (pig.BreedingCooldownRemaining or 0) > 0 then
                        breedReset += 1
                    end
                    pig.BreedingCooldownRemaining = 0
                    if type(pig.ExpRestUntil) == "number" then -- [Expeditions 2026-12-17] clear resting
                        pig.ExpRestUntil = nil
                        expReset += 1
                    end
                end
            end
            if expeditions then
                for _, exp in pairs(expeditions) do
                    if (exp.EndsAt or 0) > now then
                        exp.EndsAt = now
                        expReset += 1
                    end
                    if type(exp.CooldownUntil) == "number" and exp.CooldownUntil > now then
                        exp.CooldownUntil = 0
                        expReset += 1
                    end
                    if type(exp.CooldownEndsAt) == "number" and exp.CooldownEndsAt > now then
                        exp.CooldownEndsAt = 0
                        expReset += 1
                    end
                end
            end
            task.delay(1.5, function()
                if target.Parent == Players then
                    FarmUpgradeService.SyncPlayerFarmAttributes(target)
                end
            end)
            return true, ("Reset Cooldowns (Breed:%d, Exp:%d) -> %s"):format(breedReset, expReset, target.DisplayName)
        end

        return false, "Invalid"
    end
end

return Service
