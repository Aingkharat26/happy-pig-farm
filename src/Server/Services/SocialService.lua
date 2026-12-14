--!strict
--[[
    ============================================================
    SOCIAL SERVICE — VISIT FRIENDS, HELP & PRANK / REVENGE (2.3)
    ============================================================
    Allows players to:
    - Teleport to friends' farms, own farm, or Community Plaza
    - Help friends: Refill trough (+Coins), Cure sick/poisoned pig (+Coins)
    - Prank friends: Poison a pig (uses I003), Steal coins
    - Track Revenge Log & send real-time notifications
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CollectionService = game:GetService("CollectionService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local PigConfig = require(Shared.Config.PigConfig)
local CareConfig = require(Shared.Config.PigCareConfig)

local FarmRegistry = require(script.Parent.FarmRegistry)
local FarmService = require(script.Parent.FarmService)
local EconomyService = require(script.Parent.EconomyService)
local PigDataStore = require(script.Parent.Parent.Data.PigDataStore)

local SocialService = {}
local started = false

-- [EconomyBalance 2026-12-13] เพดานเหรียญจากการช่วยเพื่อน (ให้อาหาร/รักษา/เชียร์) ต่อวัน (UTC) เซฟใน PigDataStore.Economy.Daily
local SOCIAL_DAILY_CAP = 1500
local function grantSocialCoins(player: Player, amount: number): (number, boolean)
    local daily = PigDataStore.Daily(player)
    if not daily then return 0, false end
    local room = math.max(0, SOCIAL_DAILY_CAP - daily.SocialCoins)
    local give = math.min(amount, room)
    if give > 0 and EconomyService.AddCoins(player, give) then
        daily.SocialCoins += give
    else
        give = 0
    end
    return give, give == 0 -- Capped = ไม่ได้เหรียญเลยเพราะครบเพดาน
end

type LogEntry = {
    Kind: string, -- "HelpFeed" | "HelpCure" | "PrankPoison" | "PrankSteal"
    ActorUserId: number,
    ActorName: string,
    Amount: number?,
    Timestamp: number,
}

local logsByUserId: { [number]: { LogEntry } } = {}
local cooldowns: { [string]: number } = {}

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

local function addLog(targetUserId: number, entry: LogEntry)
    local list = logsByUserId[targetUserId]
    if not list then
        list = {}
        logsByUserId[targetUserId] = list
    end
    table.insert(list, 1, entry)
    if #list > 25 then
        table.remove(list, #list)
    end
end

local function checkCooldown(actor: Player, targetUserId: number, kind: string, seconds: number): (boolean, number)
    local key = ("%d_%d_%s"):format(actor.UserId, targetUserId, kind)
    local now = os.clock()
    local readyAt = cooldowns[key] or 0
    if now < readyAt then
        return false, math.ceil(readyAt - now)
    end
    cooldowns[key] = now + seconds
    return true, 0
end

local function teleportPlayerTo(player: Player, cf: CFrame)
    local char = player.Character
    if char and char.PrimaryPart then
        -- SitBugFix 2026-12-14: unseat first. PivotTo on a seated character also moves the
        -- (anchored, invisible) Seat it is welded to, which dragged plaza BenchSeats to farm gates.
        local hum = char:FindFirstChildOfClass("Humanoid")
        local seat = hum and hum.SeatPart
        if hum then hum.Sit = false end
        if seat then
            local weld = seat:FindFirstChild("SeatWeld")
            if weld then weld:Destroy() end
            -- let the client (network owner) see the weld removal before moving, or it snaps back
            task.wait(0.25)
            if char.Parent == nil or not char.PrimaryPart then return end
        end
        char:PivotTo(cf + Vector3.new(0, 4, 0))
    end
end

local function getFarmRecordByUserId(userId: number)
    for farmId = 1, 6 do
        local rec = FarmRegistry.Get(farmId)
        if rec and rec.OwnerUserId == userId then
            return rec
        end
    end
    return nil
end

function SocialService.Start()
    if started then return end
    started = true

    local remote = getOrCreateRemote("SocialAction", "RemoteFunction") :: RemoteFunction
    local notify = getOrCreateRemote("SocialNotify", "RemoteEvent") :: RemoteEvent

    remote.OnServerInvoke = function(player: Player, action: string, targetUserId: number?)
        if action == "ListPlayers" then
            local result = {}
            for _, p in ipairs(Players:GetPlayers()) do
                local farmId = p:GetAttribute("FarmId")
                local sickCount = 0
                for _, model in ipairs(CollectionService:GetTagged(PigConfig.Tag)) do
                    if model:GetAttribute("OwnerUserId") == p.UserId and (model:GetAttribute("IsSick") == true or model:GetAttribute("IsPoisoned") == true) then
                        sickCount += 1
                    end
                end
                table.insert(result, {
                    UserId = p.UserId,
                    Name = p.Name,
                    DisplayName = p.DisplayName,
                    FarmId = farmId,
                    PigCount = p:GetAttribute("PigCount") or 0,
                    SickCount = sickCount,
                    PeacefulMode = true,
                    IsSelf = p == player,
                })
            end
            return true, result

        elseif action == "GetRevengeLog" or action == "GetHelpLog" then
            return true, logsByUserId[player.UserId] or {}

        elseif action == "TeleportHome" then
            local rec = getFarmRecordByUserId(player.UserId)
            if rec and rec.SpawnPoint then
                teleportPlayerTo(player, rec.SpawnPoint.CFrame)
                return true, "OK"
            end
            return false, "Unavailable"

        elseif action == "TeleportPlaza" then
            local ok, spawn = pcall(FarmService.GetCentralSpawn)
            if ok and spawn then
                teleportPlayerTo(player, spawn.CFrame)
                return true, "OK"
            end
            return false, "Unavailable"

        elseif action == "TeleportFoodShop" or action == "TeleportPigShop" then
            local plaza = workspace:FindFirstChild("World")
                and workspace.World:FindFirstChild("FarmWorld")
                and workspace.World.FarmWorld:FindFirstChild("HappyPigValley")
                and workspace.World.FarmWorld.HappyPigValley:FindFirstChild("CommunityPlaza")
            local npcs = plaza and plaza:FindFirstChild("VillageNPCs")
            local targetNpc = npcs and npcs:FindFirstChild(if action == "TeleportPigShop" then "PigShop" else "Lily")
            if targetNpc and targetNpc.PrimaryPart then
                local npcPos = targetNpc.PrimaryPart.Position
                local center = Vector3.new(-10.4, npcPos.Y, 13.0)
                local dir = (center - npcPos)
                dir = Vector3.new(dir.X, 0, dir.Z)
                dir = if dir.Magnitude > 0.1 then dir.Unit else Vector3.new(0, 0, 1)
                local standPos = Vector3.new(npcPos.X, 3.6, npcPos.Z) + dir * 6.0
                teleportPlayerTo(player, CFrame.lookAt(standPos, Vector3.new(npcPos.X, 3.6, npcPos.Z)))
                return true, "OK"
            end
            local ok, spawn = pcall(FarmService.GetCentralSpawn)
            if ok and spawn then
                teleportPlayerTo(player, spawn.CFrame)
                return true, "OK"
            end
            return false, "Unavailable"

        elseif action == "VisitFarm" and type(targetUserId) == "number" then
            local rec = getFarmRecordByUserId(targetUserId)
            if rec and rec.SpawnPoint then
                teleportPlayerTo(player, rec.SpawnPoint.CFrame)
                return true, { FarmId = rec.FarmId }
            end
            return false, "Unavailable"
        end

        -- Actions targeting another player's farm
        if type(targetUserId) ~= "number" or targetUserId == player.UserId then
            return false, "Invalid"
        end
        local targetPlayer = Players:GetPlayerByUserId(targetUserId)
        local targetFarm = getFarmRecordByUserId(targetUserId)
        if not targetPlayer or not targetFarm then
            return false, "Unavailable"
        end

        if action == "HelpFeed" then
            local okCd, waitSec = checkCooldown(player, targetUserId, "HelpFeed", 30)
            if not okCd then return false, "Cooldown:" .. waitSec end
            local station = targetFarm.FarmModel:FindFirstChild("FoodAndWaterStation", true)
            if station then
                local curFood = tonumber(station:GetAttribute("FoodAmount")) or 0
                local curWater = tonumber(station:GetAttribute("WaterAmount")) or 0
                station:SetAttribute("FoodAmount", math.min(CareConfig.Food.Capacity, curFood + 30))
                station:SetAttribute("WaterAmount", math.min(CareConfig.Water.Capacity, curWater + 30))
            end
            local reward, capped = grantSocialCoins(player, 40)
            addLog(targetUserId, { Kind = "HelpFeed", ActorUserId = player.UserId, ActorName = player.DisplayName, Amount = reward, Timestamp = os.time() })
            notify:FireClient(targetPlayer, "SocialAlertHelped", player.DisplayName)
            return true, { Reward = reward, TargetName = targetPlayer.DisplayName, Capped = capped, DailyCap = SOCIAL_DAILY_CAP }

        elseif action == "HelpCure" then
            local okCd, waitSec = checkCooldown(player, targetUserId, "HelpCure", 30)
            if not okCd then return false, "Cooldown:" .. waitSec end
            local curedModel: Model? = nil
            for _, model in ipairs(CollectionService:GetTagged(PigConfig.Tag)) do
                if model:GetAttribute("OwnerUserId") == targetUserId and (model:GetAttribute("IsSick") == true or model:GetAttribute("IsPoisoned") == true) then
                    curedModel = model :: Model
                    break
                end
            end
            if not curedModel then
                return false, "NoSickPig"
            end
            curedModel:SetAttribute("Health", 100)
            curedModel:SetAttribute("IsSick", false)
            curedModel:SetAttribute("IsPoisoned", false)
            curedModel:SetAttribute("CuredAt", workspace:GetServerTimeNow())
            local pigId = curedModel:GetAttribute("PigId")
            local records = PigDataStore.List(targetPlayer)
            if records and pigId and records[pigId] then
                records[pigId].Health = 100
                records[pigId].IsSick = false
                records[pigId].IsPoisoned = false
            end
            local reward, capped = grantSocialCoins(player, 60)
            addLog(targetUserId, { Kind = "HelpCure", ActorUserId = player.UserId, ActorName = player.DisplayName, Amount = reward, Timestamp = os.time() })
            notify:FireClient(targetPlayer, "SocialAlertHelped", player.DisplayName)
            return true, { Reward = reward, TargetName = targetPlayer.DisplayName, Capped = capped, DailyCap = SOCIAL_DAILY_CAP }

        elseif action == "HelpCheer" then
            local okCd, waitSec = checkCooldown(player, targetUserId, "HelpCheer", 25)
            if not okCd then return false, "Cooldown:" .. waitSec end
            local cheered = false
            for _, model in ipairs(CollectionService:GetTagged(PigConfig.Tag)) do
                if model:GetAttribute("OwnerUserId") == targetUserId then
                    model:SetAttribute("Happiness", 100)
                    model:SetAttribute("PetReactionAt", workspace:GetServerTimeNow())
                    local pigId = model:GetAttribute("PigId")
                    local records = PigDataStore.List(targetPlayer)
                    if records and pigId and records[pigId] then
                        records[pigId].Happiness = 100
                    end
                    cheered = true
                    break
                end
            end
            if not cheered then
                return false, "Unavailable"
            end
            local reward, capped = grantSocialCoins(player, 35)
            addLog(targetUserId, { Kind = "HelpCheer", ActorUserId = player.UserId, ActorName = player.DisplayName, Amount = reward, Timestamp = os.time() })
            notify:FireClient(targetPlayer, "SocialAlertHelped", player.DisplayName)
            return true, { Reward = reward, TargetName = targetPlayer.DisplayName, Capped = capped, DailyCap = SOCIAL_DAILY_CAP }

        elseif action == "PrankPoison" or action == "PrankSteal" then
            return false, "PeacefulDisabled"
        end

        return false, "Invalid"
    end
end

return SocialService
