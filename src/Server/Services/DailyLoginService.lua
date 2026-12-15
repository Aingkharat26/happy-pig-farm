--!strict
--[[ [NewSystems 2026-12-13] 7-DAY LOGIN STREAK   (Studio path: ServerScriptService.Services.DailyLoginService)
  - claim once per day (00:00 Thailand time), consecutive days advance, missing a full day resets to Day 1,
    after Day 7 loops to Day 1. Saved in PigDataStore Economy.LoginStreak = { Streak, LastDay, Total }.
  - Remote: ReplicatedStorage.Remotes.DailyLoginAction (RemoteFunction) "Get" | "Claim"
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Cfg = require(Shared.Config.NewSystemsConfig)
local BreedRegistry = require(Shared.Config.PigBreedRegistry)
local PigDataStore = require(script.Parent.Parent.Data.PigDataStore)
local EconomyService = require(script.Parent.EconomyService)

local Service = {}
local started = false
local rate: { [Player]: number } = {}
local rng = Random.new()

local function state(player: Player)
    local econ = PigDataStore.Economy(player)
    if not econ then return nil end
    if type(econ.LoginStreak) ~= "table" then econ.LoginStreak = {} end
    return econ.LoginStreak
end

function Service.GetStatus(player: Player)
    local s = state(player)
    if not s then return nil end
    local today = PigDataStore.DayKey()
    local last = tonumber(s.LastDay)
    local streak = math.clamp(math.floor(tonumber(s.Streak) or 0), 0, 7)
    if last == today then
        return { ClaimedToday = true, Today = streak, ClaimedThrough = streak, Rewards = Cfg.LoginRewards, Total = s.Total or 0 }
    end
    local nextDay = 1
    local reset = false
    if last == today - 1 and streak >= 1 then
        nextDay = (streak % 7) + 1
    elseif last ~= nil then
        reset = true
    end
    return {
        ClaimedToday = false,
        Today = nextDay,
        ClaimedThrough = nextDay - 1,
        Reset = reset,
        Rewards = Cfg.LoginRewards,
        Total = s.Total or 0,
    }
end

local function grantItems(player: Player, items: { [string]: number }?): { [string]: number }
    local leftover: { [string]: number } = {}
    for id, n in pairs(items or {}) do
        if not EconomyService.AddItem(player, id, n) then
            leftover[id] = n
        end
    end
    return leftover
end

local function mail(player: Player, titleTH: string, titleEN: string, bodyTH: string, bodyEN: string, rewards: any)
    local ok, MailService = pcall(require, script.Parent.MailService)
    if ok and MailService then
        MailService.SendMail(player, {
            Kind = "System", SenderName = "Happy Pig Valley",
            TitleTH = titleTH, TitleEN = titleEN, BodyTH = bodyTH, BodyEN = bodyEN, Rewards = rewards,
        })
        return true
    end
    return false
end

function Service.Claim(player: Player)
    local st = Service.GetStatus(player)
    local s = state(player)
    if not st or not s then return false, "Unavailable" end
    if st.ClaimedToday then return false, "AlreadyClaimed" end
    local day = st.Today
    local reward = Cfg.LoginRewards[day]
    if not reward then return false, "Unavailable" end
    -- mark first so a failure part-way can never be claimed twice
    s.Streak = day
    s.LastDay = PigDataStore.DayKey()
    s.Total = (tonumber(s.Total) or 0) + 1
    if reward.Coins and reward.Coins > 0 then
        if not EconomyService.AddCoins(player, reward.Coins) then
            mail(player, "รางวัลล็อกอินรายวัน", "Daily Login Reward", "เหรียญล็อกอินวันที่ " .. day, "Login coins day " .. day, { Coins = reward.Coins })
        end
    end
    local leftover = grantItems(player, reward.Items)
    if next(leftover) then
        mail(player, "รางวัลล็อกอินรายวัน", "Daily Login Reward", "กระเป๋าเต็ม ส่งไอเทมมาทางจดหมาย", "Bag full - items sent by mail", { Items = leftover })
    end
    local pigInfo = nil
    if reward.RarePig then
        local pool = Cfg.LoginRarePigPool
        local breedId = pool[rng:NextInteger(1, #pool)]
        local breed = BreedRegistry.ById[breedId]
        local PigService = require(script.Parent.PigService)
        local id, placed = PigService.GrantAdultPig(player, breedId, "LoginReward")
        if not id then
            mail(player, "หมูรางวัลล็อกอินวันที่ 7", "Day 7 Login Pig", "รับหมูได้จากจดหมายนี้", "Claim your pig from this mail", { PigBreedId = breedId, PigQty = 1 })
            placed = "Mail"
        end
        pigInfo = { BreedId = breedId, NameTH = breed and breed.DisplayNameTH, NameEN = breed and breed.DisplayName, Placed = placed }
    end
    do -- [FarmLevel 2026-12-15] EXP เลเวลฟาร์ม
        local okFL, FL = pcall(require, script.Parent.FarmLevelService)
        if okFL and FL then (FL :: any).AddExp(player, nil, "DailyLogin") end
    end
    return true, { Day = day, Reward = reward, Pig = pigInfo, Status = Service.GetStatus(player) }
end

function Service.Start()
    if started then return end
    started = true
    local remotes = ReplicatedStorage:WaitForChild("Remotes")
    local remote = remotes:FindFirstChild("DailyLoginAction") :: RemoteFunction?
    if not remote then
        local r = Instance.new("RemoteFunction")
        r.Name = "DailyLoginAction"
        r.Parent = remotes
        remote = r
    end
    (remote :: RemoteFunction).OnServerInvoke = function(player: Player, action: unknown)
        local now = os.clock()
        if now - (rate[player] or -math.huge) < 0.4 then return false, "Wait" end
        rate[player] = now
        if action == "Get" then
            local st = Service.GetStatus(player)
            if not st then return false, "Unavailable" end
            return true, st
        elseif action == "Claim" then
            return Service.Claim(player)
        end
        return false, "Invalid"
    end
    Players.PlayerRemoving:Connect(function(p) rate[p] = nil end)
end

return Service
