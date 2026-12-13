--!strict
--[[
    MULTI-CATEGORY ORDERED DATASTORE LEADERBOARD SERVICE (P5)
    Categories: Power / Collector / Style / Farm
    (Note: Style evaluates breed diversity, rarity stars & cozy pig care — zero skin dependency, non-P2W)
    [NewSystems 2026-12-13] + weekly boards (Farm Value / Factory Coins / Farm Likes), weekly rewards by mail, plaza board
    Studio path: ServerScriptService.Services.LeaderboardService
]]
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local LeaderboardConfig = require(Shared.Config.LeaderboardConfig)
local LiveOpsConfig = require(Shared.Config.LiveOpsConfig)
local LaunchResetConfig = require(Shared.Config.LaunchResetConfig)
local BreedRegistry = require(Shared.Config.PigBreedRegistry)
local PigBreedingConfig = require(Shared.Config.PigBreedingConfig)
local PigStats = require(Shared.Modules.PigStats)

local PigDataStore = require(script.Parent.Parent.Data.PigDataStore)
local EconomyService = require(script.Parent.EconomyService)
local EconomyConfig = require(Shared.Config.PigEconomyConfig) -- [NewSystems 2026-12-13]

local LeaderboardService = {}
local started = false
local isStudio = RunService:IsStudio()

local RARITY_STYLE_WEIGHT: { [string]: number } = {
    Common = 1,
    Uncommon = 2,
    Rare = 4,
    Epic = 6,
    Special = 8,
    Legendary = 9,
    Secret = 10,
    Limited = 10,
}

local orderedStores: { [string]: OrderedDataStore? } = {}
local memoryBoards: { [string]: { [string]: number } } = {}
local nameCache: { [number]: string } = {}
local lastWrittenScores: { [number]: { [string]: number } } = {}
local lastRefreshByPlayer: { [Player]: number } = {}
local warnedFallback = false

local function shouldFallback(err: unknown): boolean
    if not isStudio then return false end
    local msg = string.lower(tostring(err))
    return msg:find("403") ~= nil or msg:find("502") ~= nil or msg:find("api") ~= nil or msg:find("forbidden") ~= nil or msg:find("not allowed") ~= nil
end

local activeSeasonId: string = ""

local function ensureSeasonStores()
    local season = LiveOpsConfig.GetCurrentSeason()
    if season.SeasonId == activeSeasonId then
        return season
    end
    activeSeasonId = season.SeasonId
    table.clear(lastWrittenScores)
    for _, cat in ipairs(LeaderboardConfig.Categories) do
        memoryBoards[cat.Id] = {}
        local storeKey = cat.StoreName .. "_" .. activeSeasonId .. (if LaunchResetConfig.ResetEnabled then "_Launch" else "")
        local ok, store = pcall(function()
            return DataStoreService:GetOrderedDataStore(storeKey)
        end)
        orderedStores[cat.Id] = if ok then store else nil
    end
    return season
end

local function initStores()
    ensureSeasonStores()
end

local function resolveUserName(userId: number): string
    if userId <= 0 then
        return "Guest"
    end
    local online = Players:GetPlayerByUserId(userId)
    if online then
        nameCache[userId] = online.DisplayName
        return online.DisplayName
    end
    if nameCache[userId] then
        return nameCache[userId]
    end
    local ok, name = pcall(function()
        return Players:GetNameFromUserIdAsync(userId)
    end)
    if ok and type(name) == "string" and name ~= "" then
        nameCache[userId] = name
        return name
    end
    return "Farmer #" .. tostring(userId)
end

function LeaderboardService.ComputeScores(player: Player): { [string]: number }
    local records = PigDataStore.List(player)
    local discoveries = PigDataStore.Discoveries(player)
    local metrics = PigDataStore.PlayMetrics(player)

    local pigPowers: { number } = {}
    local styleScores: { number } = {}
    local uniqueBreeds: { [string]: boolean } = {}
    local totalPigs = 0
    local highestGen = 0

    if records then
        for _, pig in records do
            totalPigs += 1
            local bid = pig.BreedId or "P001"
            uniqueBreeds[bid] = true
            local gen = tonumber(pig.Generation) or 0
            if gen > highestGen then
                highestGen = gen
            end

            -- Power category contribution (Power + 50% Expedition Combat Power)
            local pwr = PigStats.ComputePower(pig)
            local cbt = PigStats.ComputeExpeditionCombatPower(pig)
            table.insert(pigPowers, pwr + math.floor(cbt * 0.5))

            -- Style category contribution (cosmetic rarity + stars + happiness & cleanliness care)
            local rWeight = RARITY_STYLE_WEIGHT[pig.Rarity or "Common"] or 1
            local pot = tonumber(pig.Potential) or 1
            local careAvg = ((tonumber(pig.Happiness) or 80) + (tonumber(pig.Cleanliness) or 80)) * 0.5
            local pigStyle = rWeight * 35 + pot * 20 + math.floor(careAvg * 0.8) + (if gen > 0 then math.min(60, gen * 10) else 0)
            table.insert(styleScores, pigStyle)
        end
    end

    table.sort(pigPowers, function(a, b) return a > b end)
    table.sort(styleScores, function(a, b) return a > b end)

    local powerScore = 0
    for i = 1, math.min(3, #pigPowers) do
        powerScore += pigPowers[i]
    end

    local styleScore = 0
    local uniqueOwnedCount = 0
    for _ in pairs(uniqueBreeds) do
        uniqueOwnedCount += 1
    end
    styleScore += uniqueOwnedCount * 120
    for i = 1, math.min(6, #styleScores) do
        styleScore += styleScores[i]
    end

    local discoveredCount = 0
    for bid in pairs(discoveries) do
        if BreedRegistry.ById[bid] then
            discoveredCount += 1
        end
    end
    local secretFound = 0
    for _, rec in ipairs(PigBreedingConfig.SecretRecipes or {}) do
        if discoveries[rec.ResultBreedId] then
            secretFound += 1
        end
    end
    local collectorScore = discoveredCount * 150 + secretFound * 300 + totalPigs * 10 + highestGen * 25

    local farmLevel = math.max(1, math.floor(tonumber(player:GetAttribute("FarmLevel")) or 1))
    local factoryLevel = math.max(1, math.floor(tonumber(player:GetAttribute("FactoryLevel")) or 1))
    local coins = math.max(0, math.floor(EconomyService.GetBalance(player) or 0))
    local expClaimed = if type(metrics) == "table" then (tonumber(metrics.ExpeditionsClaimed) or 0) else 0
    local crafts = if type(metrics) == "table" then (tonumber(metrics.CraftsCount) or 0) else 0
    local farmScore = farmLevel * 500 + factoryLevel * 400 + math.floor(coins / 50) + expClaimed * 80 + crafts * 40

    return {
        Power = math.max(0, math.floor(powerScore)),
        Collector = math.max(0, math.floor(collectorScore)),
        Style = math.max(0, math.floor(styleScore)),
        Farm = math.max(0, math.floor(farmScore)),
    }
end

local function writeCategoryScore(userId: number, catId: string, score: number)
    local key = tostring(userId)
    memoryBoards[catId] = memoryBoards[catId] or {}
    memoryBoards[catId][key] = score

    local cache = lastWrittenScores[userId]
    if not cache then
        cache = {}
        lastWrittenScores[userId] = cache
    end
    if cache[catId] == score then
        return
    end

    local store = orderedStores[catId]
    if store then
        local ok, err = pcall(function()
            store:SetAsync(key, score)
        end)
        if ok then
            cache[catId] = score
            return
        elseif shouldFallback(err) then
            if not warnedFallback then
                warnedFallback = true
                warn("[LeaderboardService] Studio OrderedDataStore unavailable; using in-memory boards.")
            end
            orderedStores[catId] = nil
        end
    end
    cache[catId] = score
end

-- ============================================================
-- [NewSystems 2026-12-13] WEEKLY BOARDS (Farm Value / Factory Coins / Farm Likes)
-- Store per week: <StoreName>_W<weekKey>. Week = Monday 00:00 Thailand time (PigDataStore.WeekKey).
-- Studio without API access -> in-memory boards (weeklyMemory) so it can be tested.
-- ============================================================
local storeCache: { [string]: any } = {}
local weeklyMemory: { [number]: { [string]: { [string]: number } } } = {}
local lastWeeklyWritten: { [number]: { [string]: string } } = {}
local weeklyStoreDisabled = false
local WEEKLY_MAX = LeaderboardConfig.WeeklyMaxEntries or 50

local function getWeeklyStore(cat: any, week: number): OrderedDataStore?
    -- Studio always uses the in-memory weekly boards so tests never write into live weekly stores/rewards
    if weeklyStoreDisabled or isStudio then return nil end
    local key = cat.StoreName .. "_W" .. tostring(week) .. (if LaunchResetConfig.ResetEnabled then "_Launch" else "")
    local cached = storeCache[key]
    if cached == nil then
        local ok, st = pcall(function()
            return DataStoreService:GetOrderedDataStore(key)
        end)
        cached = if ok and st then st else false
        storeCache[key] = cached
    end
    return if cached then cached else nil
end

local function weeklyMem(week: number, catId: string): { [string]: number }
    local w = weeklyMemory[week]
    if not w then
        w = {}
        weeklyMemory[week] = w
    end
    local m = w[catId]
    if not m then
        m = {}
        w[catId] = m
    end
    return m
end
LeaderboardService._WeeklyMemory = weeklyMem -- Studio test hook

local function pigSaleValue(pig: any): number
    local base = EconomyConfig.PigPrices[pig.BreedId] or EconomyConfig.BaseOverrides[pig.BreedId]
    if not base then return 0 end
    local progress = pig.GrowthState and pig.GrowthState.Progress or 0
    local v = math.floor(base * (EconomyConfig.SaleBase + EconomyConfig.SaleGrowth * math.clamp(progress, 0, 1)))
    if pig.IsPoisoned then
        v = math.floor(v * 0.60)
    end
    return v
end

function LeaderboardService.ComputeWeeklyScores(player: Player): { [string]: number }
    local records = PigDataStore.List(player)
    local pigValue = 0
    if records then
        for _, pig in records do
            if not pig.InStorage then -- [StorageUpgrade 2026-12-13] pigs in storage do not count toward farm value
                pigValue += pigSaleValue(pig)
            end
        end
    end
    local farmLevel = math.max(1, math.floor(tonumber(player:GetAttribute("FarmLevel")) or 1))
    local factoryLevel = math.max(1, math.floor(tonumber(player:GetAttribute("FactoryLevel")) or 1))
    local spent = 0
    for i = 2, math.min(farmLevel, #EconomyConfig.FarmUpgrades) do
        spent += tonumber(EconomyConfig.FarmUpgrades[i].Cost) or 0
    end
    for i = 2, math.min(factoryLevel, #EconomyConfig.FactoryUpgrades) do
        spent += tonumber(EconomyConfig.FactoryUpgrades[i].Cost) or 0
    end
    local w = PigDataStore.Weekly(player)
    return {
        WeeklyFarmValue = math.max(0, math.floor(pigValue + spent)),
        WeeklyFactory = math.max(0, math.floor(if w then w.FactoryCoins else 0)),
        WeeklyLikes = math.max(0, math.floor(if w then w.Likes else 0)),
    }
end

local function writeWeeklyScore(userId: number, catId: string, score: number, week: number)
    local key = tostring(userId)
    weeklyMem(week, catId)[key] = score
    local cache = lastWeeklyWritten[userId]
    if not cache then
        cache = {}
        lastWeeklyWritten[userId] = cache
    end
    local stamp = tostring(week) .. ":" .. tostring(score)
    if cache[catId] == stamp then return end
    local cat = LeaderboardConfig.ById[catId]
    local store = cat and getWeeklyStore(cat, week)
    if store then
        local ok, err = pcall(function()
            store:SetAsync(key, score)
        end)
        if not ok then
            if shouldFallback(err) then
                weeklyStoreDisabled = true
                warn("[LeaderboardService] Studio OrderedDataStore unavailable; weekly boards use memory.")
            else
                return -- try again next sync
            end
        end
    end
    cache[catId] = stamp
end

-- returns ({ {UserId, Score} }, ok)
local function fetchWeeklyTop(cat: any, week: number, count: number): ({ { UserId: number, Score: number } }, boolean)
    local out = {}
    local store = getWeeklyStore(cat, week)
    if store then
        local ok, pages = pcall(function()
            return store:GetSortedAsync(false, count)
        end)
        if ok and pages then
            local okPage, list = pcall(function()
                return pages:GetCurrentPage()
            end)
            if okPage and type(list) == "table" then
                for _, item in ipairs(list) do
                    table.insert(out, { UserId = tonumber(item.key) or 0, Score = tonumber(item.value) or 0 })
                end
                return out, true
            end
            return out, false
        elseif shouldFallback(pages) then
            weeklyStoreDisabled = true
        else
            return out, false
        end
    end
    for k, v in pairs(weeklyMem(week, cat.Id)) do
        table.insert(out, { UserId = tonumber(k) or 0, Score = tonumber(v) or 0 })
    end
    table.sort(out, function(a, b)
        if a.Score ~= b.Score then return a.Score > b.Score end
        return a.UserId < b.UserId
    end)
    while #out > count do
        table.remove(out)
    end
    return out, true
end
LeaderboardService.FetchWeeklyTop = fetchWeeklyTop

local function weekInfo()
    local week = PigDataStore.WeekKey()
    local now = PigDataStore.Now()
    local day = PigDataStore.DayKey(now)
    local nextMondayDay = (week + 1) * 7 - 3
    local resetAt = nextMondayDay * 86400 - 25200
    local mondayDay = week * 7 - 3
    local mondayDate = os.date("!*t", mondayDay * 86400)
    return {
        Week = week,
        Label = string.format("%02d/%02d/%04d", mondayDate.day, mondayDate.month, mondayDate.year),
        DaysLeft = math.max(1, nextMondayDay - day),
        ResetsIn = math.max(0, resetAt - now),
        Weekly = true,
    }
end
LeaderboardService.WeekInfo = weekInfo

function LeaderboardService.SyncPlayer(player: Player): { [string]: number }
    ensureSeasonStores()
    local scores = LeaderboardService.ComputeScores(player)
    nameCache[player.UserId] = player.DisplayName
    for catId, val in pairs(scores) do
        writeCategoryScore(player.UserId, catId, val)
    end
    local week = PigDataStore.WeekKey()
    local okW, weekly = pcall(LeaderboardService.ComputeWeeklyScores, player)
    if okW and weekly then
        for catId, val in pairs(weekly) do
            writeWeeklyScore(player.UserId, catId, val, week)
            scores[catId] = val
        end
    end
    return scores
end

function LeaderboardService.GetWeeklyBoard(player: Player, cat: any)
    local myScores = LeaderboardService.SyncPlayer(player)
    local info = weekInfo()
    local top = fetchWeeklyTop(cat, info.Week, WEEKLY_MAX)
    local entries = {}
    local myRank: number? = nil
    for rank, row in ipairs(top) do
        local isSelf = row.UserId == player.UserId
        if isSelf then myRank = rank end
        table.insert(entries, {
            Rank = rank,
            UserId = row.UserId,
            DisplayName = resolveUserName(row.UserId),
            Score = row.Score,
            IsSelf = isSelf,
        })
    end
    return {
        CategoryId = cat.Id,
        Weekly = true,
        Season = info,
        Entries = entries,
        MyRank = myRank,
        MyScore = myScores[cat.Id] or 0,
        MyScores = myScores,
        Rewards = LeaderboardConfig.WeeklyRewards,
    }
end

local function weeklyRewardFor(rank: number): number
    for _, tier in ipairs(LeaderboardConfig.WeeklyRewards) do
        if rank <= tier.MaxRank then
            return tier.Coins
        end
    end
    return 0
end

-- Weekly rewards for the PREVIOUS week, granted once on the first join after it ends (sent by mail).
function LeaderboardService.ClaimWeeklyRewards(player: Player): (boolean, number)
    local econ = PigDataStore.Economy(player)
    if not econ then return false, 0 end
    local prev = PigDataStore.WeekKey() - 1
    if type(econ.WeeklyRewardWeek) == "number" and econ.WeeklyRewardWeek >= prev then
        return false, 0
    end
    local total = 0
    local linesTH, linesEN = {}, {}
    for _, cat in ipairs(LeaderboardConfig.WeeklyCategories) do
        local top, ok = fetchWeeklyTop(cat, prev, WEEKLY_MAX)
        if not ok then
            return false, 0 -- DataStore problem: try again on the next join
        end
        for rank, row in ipairs(top) do
            if row.UserId == player.UserId then
                local coins = weeklyRewardFor(rank)
                if coins > 0 then
                    total += coins
                    table.insert(linesTH, ("%s อันดับ #%d = %d เหรียญ"):format(cat.TitleTH, rank, coins))
                    table.insert(linesEN, ("%s rank #%d = %d coins"):format(cat.TitleEN, rank, coins))
                end
                break
            end
        end
    end
    econ.WeeklyRewardWeek = prev
    if total > 0 then
        local okMail, MailService = pcall(require, script.Parent.MailService)
        if okMail and MailService then
            MailService.SendMail(player, {
                Kind = "System",
                SenderName = "Happy Pig Valley",
                TitleTH = "รางวัลลีดเดอร์บอร์ดรายสัปดาห์",
                TitleEN = "Weekly Leaderboard Rewards",
                BodyTH = "ยินดีด้วย! สัปดาห์ที่แล้วคุณติดอันดับ:\n" .. table.concat(linesTH, "\n"),
                BodyEN = "Congratulations! Last week you placed:\n" .. table.concat(linesEN, "\n"),
                Rewards = { Coins = total },
            })
        else
            EconomyService.AddCoins(player, total)
        end
    end
    return true, total
end

-- Physical board in the plaza: CommunityPlaza.WeeklyLeaderboardBoard (SurfaceGui "Board", columns per weekly category)
local function updatePlazaBoard()
    local world = workspace:FindFirstChild("World")
    local plaza = world and world:FindFirstChild("CommunityPlaza", true)
    local board = plaza and plaza:FindFirstChild("WeeklyLeaderboardBoard")
    local gui = board and board:FindFirstChild("Board", true)
    if not gui then return end
    local info = weekInfo()
    for _, cat in ipairs(LeaderboardConfig.WeeklyCategories) do
        local col = gui:FindFirstChild("Col_" .. cat.Id, true)
        if col then
            local top = fetchWeeklyTop(cat, info.Week, 10)
            for i = 1, 10 do
                local row = col:FindFirstChild("Row" .. i)
                if row and row:IsA("TextLabel") then
                    local r = top[i]
                    row.Text = if r then ("%d. %s  %s"):format(i, resolveUserName(r.UserId), tostring(r.Score)) else ("%d. -"):format(i)
                end
            end
        end
    end
    local footer = gui:FindFirstChild("Footer", true)
    if footer and footer:IsA("TextLabel") then
        local hrs = math.floor(info.ResetsIn / 3600)
        footer.Text = ("รีเซ็ตทุกวันจันทร์ 00:00 (อีก %d วัน %d ชม.)  •  ที่ 1: 20,000  ที่ 2-3: 10,000  ที่ 4-10: 5,000  ที่ 11-50: 1,500 เหรียญ"):format(math.floor(hrs / 24), hrs % 24)
    end
end
LeaderboardService.UpdatePlazaBoard = updatePlazaBoard

function LeaderboardService.GetBoard(player: Player, categoryId: string)
    local season = ensureSeasonStores()
    local cat = LeaderboardConfig.ById[categoryId] or LeaderboardConfig.ById.Power
    if (cat :: any).Weekly then
        return LeaderboardService.GetWeeklyBoard(player, cat)
    end
    local myScores = LeaderboardService.SyncPlayer(player)
    local myScore = myScores[cat.Id] or 0

    local entries: { { Rank: number, UserId: number, DisplayName: string, Score: number, IsSelf: boolean } } = {}
    local store = orderedStores[cat.Id]
    local fetchedFromStore = false

    if store then
        local ok, pages = pcall(function()
            return store:GetSortedAsync(false, LeaderboardConfig.BalanceThresholds.MaxTopEntries)
        end)
        if ok and pages then
            local okPage, list = pcall(function()
                return pages:GetCurrentPage()
            end)
            if okPage and type(list) == "table" then
                fetchedFromStore = true
                for rank, item in ipairs(list) do
                    local uid = tonumber(item.key) or 0
                    table.insert(entries, {
                        Rank = rank,
                        UserId = uid,
                        DisplayName = resolveUserName(uid),
                        Score = tonumber(item.value) or 0,
                        IsSelf = uid == player.UserId,
                    })
                end
            end
        elseif shouldFallback(pages) then
            orderedStores[cat.Id] = nil
        end
    end

    if not fetchedFromStore then
        local raw = {}
        for k, v in pairs(memoryBoards[cat.Id] or {}) do
            local uid = tonumber(k) or 0
            table.insert(raw, { UserId = uid, Score = tonumber(v) or 0 })
        end
        table.sort(raw, function(a, b)
            if a.Score ~= b.Score then return a.Score > b.Score end
            return a.UserId < b.UserId
        end)
        for rank = 1, math.min(LeaderboardConfig.BalanceThresholds.MaxTopEntries, #raw) do
            local row = raw[rank]
            table.insert(entries, {
                Rank = rank,
                UserId = row.UserId,
                DisplayName = resolveUserName(row.UserId),
                Score = row.Score,
                IsSelf = row.UserId == player.UserId,
            })
        end
    end

    local myRank: number? = nil
    for _, row in ipairs(entries) do
        if row.UserId == player.UserId then
            myRank = row.Rank
            break
        end
    end

    return {
        CategoryId = cat.Id,
        Season = season,
        Entries = entries,
        MyRank = myRank,
        MyScore = myScore,
        MyScores = myScores,
    }
end

function LeaderboardService.Start()
    if started then return end
    started = true
    initStores()

    local remotes = ReplicatedStorage:FindFirstChild("Remotes")
    if not remotes then
        remotes = Instance.new("Folder")
        remotes.Name = "Remotes"
        remotes.Parent = ReplicatedStorage
    end
    local remote = remotes:FindFirstChild("LeaderboardQuery") :: RemoteFunction?
    if not remote then
        remote = Instance.new("RemoteFunction")
        remote.Name = "LeaderboardQuery"
        remote.Parent = remotes
    end

    remote.OnServerInvoke = function(player: Player, action: unknown, categoryId: unknown)
        local catId = if type(categoryId) == "string" and LeaderboardConfig.ById[categoryId] then categoryId else "Power"
        if action == "Refresh" then
            local now = os.clock()
            local cooldown = LeaderboardConfig.BalanceThresholds.ManualRefreshCooldown
            if now - (lastRefreshByPlayer[player] or -math.huge) < cooldown then
                return false, "Wait"
            end
            lastRefreshByPlayer[player] = now
            return true, LeaderboardService.GetBoard(player, catId)
        end
        return true, LeaderboardService.GetBoard(player, catId)
    end

    Players.PlayerAdded:Connect(function(p)
        task.delay(3, function()
            if p.Parent == Players then
                LeaderboardService.SyncPlayer(p)
            end
        end)
        -- [NewSystems 2026-12-13] last week's rewards (mail)
        task.delay(10, function()
            if p.Parent == Players then
                pcall(LeaderboardService.ClaimWeeklyRewards, p)
            end
        end)
    end)
    task.spawn(function()
        task.wait(5)
        while true do
            pcall(updatePlazaBoard)
            task.wait(LeaderboardConfig.BalanceThresholds.SyncIntervalSeconds)
        end
    end)

    Players.PlayerRemoving:Connect(function(p)
        pcall(LeaderboardService.SyncPlayer, p)
        lastRefreshByPlayer[p] = nil
        lastWrittenScores[p.UserId] = nil
        lastWeeklyWritten[p.UserId] = nil
    end)

    task.spawn(function()
        while task.wait(LeaderboardConfig.BalanceThresholds.SyncIntervalSeconds) do
            for _, p in ipairs(Players:GetPlayers()) do
                task.spawn(function()
                    pcall(LeaderboardService.SyncPlayer, p)
                end)
            end
        end
    end)
end

return LeaderboardService
