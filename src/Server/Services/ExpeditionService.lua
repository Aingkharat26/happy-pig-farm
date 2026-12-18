-- ExpeditionService (ServerScriptService.Services.ExpeditionService)
-- [Expeditions 2026-12-17] V2 rebuild: airship dock, 10 zones, solo + co-op party, loot meter,
-- incidents, relics, resting, chests at the farm, materials for the crafting table.
--
-- Saved data (per player, PigDataStore session.Expeditions[runId], DataStore-safe):
--   { V=2, Id, ZoneId, Mode="Solo"|"Coop", PlayerCount, PigIds (locked pigs while travelling, {} after return),
--     ReturnedPigIds, PigBreeds, PartyPigs, TeamScore, MyScore, PersonalFactor, AvgLUK, AvgVIT, AvgAGI, ThemeCount,
--     LootTier, GreatRate, StartedAt, EndsAt (server os.time), Duration, Incident={Id,At,Resolved,Choice,Result},
--     Returned, Rewards }
-- Pig lock = record.ExpeditionId + State "Expedition" (every older system already checks those).
-- Resting = record.ExpRestUntil (os.time) -> model attribute ExpRestUntil.
-- Economy.ExpV2 = { Best = { zoneId = tierIndex }, Relics = { zoneId = { p1=true,... } }, Launched = n }

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local MarketplaceService = game:GetService("MarketplaceService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared.Config.ExpeditionConfig)
local Calc = require(Shared.Modules.ExpeditionCalculator)
local LiveOpsConfig = require(Shared.Config.LiveOpsConfig)
local MaterialRegistry = require(Shared.Config.MaterialRegistry)
local LegacyMaterialMap = require(game:GetService("ReplicatedStorage").Shared.Config.LegacyMaterialMap) -- [RemoveLegacyMats 2026-12-18]
local ItemRegistry = require(Shared.Config.ItemRegistry)
local BreedRegistry = require(Shared.Config.PigBreedRegistry)
local PigConfig = require(Shared.Config.PigConfig)
local PigStats = require(Shared.Modules.PigStats)

local PigDataStore = require(script.Parent.Parent.Data.PigDataStore)
local EconomyService = require(script.Parent.EconomyService)
local InventoryService = require(script.Parent.InventoryService)
local PigService = require(script.Parent.PigService)
local DailyQuestService = require(script.Parent.DailyQuestService)
local TelemetryService = require(script.Parent.TelemetryService)
local PigLocks = require(script.Parent.Parent.Pigs.PigLocks)
local ChestService = require(script.Parent.ExpeditionChestService)

local ExpeditionService = {}
local started = false
local rng = Random.new()
local remoteEvent: RemoteEvent? = nil
local busy: { [number]: boolean } = {}
local passCache: { [number]: boolean } = {}
local migrated: { [number]: boolean } = {}

-- ============================================================ helpers
local function now(): number
	return os.time()
end

local function getRemote(name: string, className: string): Instance
	local remotes = ReplicatedStorage:FindFirstChild("Remotes")
	if not remotes then
		remotes = Instance.new("Folder")
		remotes.Name = "Remotes"
		remotes.Parent = ReplicatedStorage
	end
	local r = remotes:FindFirstChild(name)
	if r and r.ClassName ~= className then r:Destroy() r = nil end
	if not r then
		r = Instance.new(className)
		r.Name = name
		r.Parent = remotes
	end
	return r
end

local function fire(player: Player, kind: string, payload: any?)
	if remoteEvent and player.Parent == Players then
		remoteEvent:FireClient(player, kind, payload)
	end
end

local function expData(player: Player): any?
	local eco = PigDataStore.Economy(player)
	if not eco then return nil end
	if type(eco.ExpV2) ~= "table" then eco.ExpV2 = {} end
	local d = eco.ExpV2
	if type(d.Best) ~= "table" then d.Best = {} end
	if type(d.Relics) ~= "table" then d.Relics = {} end
	d.Launched = tonumber(d.Launched) or 0
	-- [ExpeditionsChests 2026-12-18] Best was saved as a 4-tier index (1=Bronze); Wood is now index 1 -> remap once
	if d.TierV ~= 2 then
		for zid, v in pairs(d.Best) do
			local n = tonumber(v)
			local id = n and Config.LegacyTierIds[n]
			d.Best[zid] = if id then (Config.TierIndex[id] or 0) else 0
		end
		d.TierV = 2
	end
	return d
end

local function buffsFor(player: Player)
	local d = expData(player)
	return Calc.RelicBuffs(d and d.Relics)
end

local function maxSlots(player: Player): number
	if player:GetAttribute("ExpExtraSlot") == true then return Config.MaxSlots end
	if Config.SlotGamepassId and Config.SlotGamepassId > 0 then
		local cached = passCache[player.UserId]
		if cached == nil then
			local ok, owns = pcall(function()
				return MarketplaceService:UserOwnsGamePassAsync(player.UserId, Config.SlotGamepassId)
			end)
			cached = ok and owns == true
			passCache[player.UserId] = cached
		end
		if cached then return Config.MaxSlots end
	end
	return Config.FreeSlots
end

local function travellingCount(runs: any): number
	local n = 0
	for _, run in pairs(runs) do
		if type(run) == "table" and run.V == 2 and not run.Returned then n += 1 end
	end
	return n
end

local function zoneUnlocked(player: Player, zone: any): boolean
	if zone.Order <= 1 then return true end
	if player:GetAttribute("ExpUnlockAll") == true then return true end
	local d = expData(player)
	local prev = Config.Zones[zone.Order - 1]
	local best = d and prev and tonumber(d.Best[prev.Id]) or 0
	return best >= (Config.TierIndex.Silver or 2)
end

local function pigRarity(pig: any): string
	return Calc.Rarity(pig)
end

-- why a pig cannot be dispatched (nil = ok)
local function blockReason(pig: any): string?
	if type(pig) ~= "table" then return "Unavailable" end
	if pig.InStorage then return "InStorage" end
	if pig.ExpeditionId or pig.State == "Expedition" then return "OnExpedition" end
	local lr = PigLocks.Reason(pig.Id)
	if lr then return lr end
	if pig.IsTutorialLocked == true then return "TutorialLocked" end
	if pig.PregnancyId then return "BreedReserved" end
	local stage = (pig.GrowthState and pig.GrowthState.Stage) or pig.Stage or "Baby"
	local mature = pig.GrowthState and pig.GrowthState.IsMature == true
	if stage ~= "Adult" or not mature then return "NotAdult" end
	if pig.IsSick == true or pig.IsPoisoned == true or (tonumber(pig.Health) or 100) <= PigConfig.StateThresholds.SickHealth then return "Sick" end
	if (tonumber(pig.Hunger) or 100) <= PigConfig.StateThresholds.Hungry then return "Hungry" end
	if (tonumber(pig.ExpRestUntil) or 0) > now() then return "Resting" end
	return nil
end
ExpeditionService.BlockReason = blockReason

local function pigView(id: string, pig: any)
	local breed = BreedRegistry.ById[pig.BreedId or "C001"]
	return {
		Id = id,
		Name = pig.Name or (breed and breed.DisplayName) or "Pig",
		BreedId = pig.BreedId or "C001",
		BreedName = breed and breed.DisplayName or "Pig",
		BreedNameTH = breed and breed.DisplayNameTH or "หมู",
		Rarity = pigRarity(pig),
		Potential = pig.Potential or 1,
		Stats = if type(pig.Stats) == "table" then { STR = pig.Stats.STR, VIT = pig.Stats.VIT, LUK = pig.Stats.LUK, AGI = pig.Stats.AGI } else nil,
		CurrentWeight = tonumber(pig.CurrentWeight) or 0,
		Health = pig.Health,
		Block = blockReason(pig),
		RestUntil = tonumber(pig.ExpRestUntil) or 0,
		OnRun = pig.ExpeditionId,
	}
end

local function serializeRun(run: any)
	local zone = Config.ZonesById[run.ZoneId] or Config.Zones[1]
	local inc = run.Incident
	return {
		Id = run.Id, ZoneId = zone.Id, Mode = run.Mode, PlayerCount = run.PlayerCount,
		StartedAt = run.StartedAt, EndsAt = run.EndsAt, Duration = run.Duration,
		TeamScore = run.TeamScore, LootTier = run.LootTier, ThemeCount = run.ThemeCount or 0,
		PigBreeds = run.PigBreeds or {}, PartyPigs = run.PartyPigs or {},
		Returned = run.Returned == true, Legacy = run.Legacy == true,
		Incident = if type(inc) == "table" then { Id = inc.Id, Resolved = inc.Resolved == true, Choice = inc.Choice, Result = inc.Result } else nil,
		Rewards = if run.Returned then run.Rewards else nil,
	}
end

local function runs(player: Player): any?
	return PigDataStore.Expeditions(player)
end

local function sortedChestRuns(all: any): { any }
	local list = {}
	for _, run in pairs(all) do
		if type(run) == "table" and run.V == 2 and run.Returned then table.insert(list, run) end
	end
	table.sort(list, function(a, b) return (a.EndsAt or 0) < (b.EndsAt or 0) end)
	return list
end

local function syncChests(player: Player)
	local all = runs(player)
	if not all then return end
	ChestService.Sync(player, sortedChestRuns(all))
end

-- ============================================================ snapshot
function ExpeditionService.BuildSnapshot(player: Player)
	local records = PigDataStore.List(player)
	local all = runs(player)
	local d = expData(player)
	if not records or not all or not d then return nil end
	local t = now()
	local pigs = {}
	for id, pig in records do
		if not pig.InStorage then table.insert(pigs, pigView(id, pig)) end
	end
	local runList = {}
	for _, run in pairs(all) do
		if type(run) == "table" and run.V == 2 then table.insert(runList, serializeRun(run)) end
	end
	table.sort(runList, function(a, b) return (a.EndsAt or 0) < (b.EndsAt or 0) end)
	local zones = {}
	for _, z in ipairs(Config.Zones) do
		zones[z.Id] = { Unlocked = zoneUnlocked(player, z), Best = tonumber(d.Best[z.Id]) or 0 }
	end
	local relics = {}
	for zid, set in pairs(d.Relics) do
		relics[zid] = { p1 = set.p1 == true, p2 = set.p2 == true, p3 = set.p3 == true }
	end
	return {
		ServerTime = t,
		Pigs = pigs,
		Runs = runList,
		Slots = { Used = travellingCount(all), Max = maxSlots(player) },
		Zones = zones,
		Relics = relics,
		Buffs = Calc.RelicBuffs(d.Relics),
		Items = {
			Tonic = InventoryService.GetItemCount(player, Config.Items.VitalityTonic),
			Ticket = InventoryService.GetItemCount(player, Config.Items.SpeedTicket),
		},
		InstantReturnProductId = Config.InstantReturnProductId,
	}
end

-- ============================================================ launching
local function lockPigs(player: Player, records: any, ids: { string }, runId: string)
	for _, pid in ipairs(ids) do
		local pig = records[pid]
		pig.ExpeditionId = runId
		pig.State = "Expedition"
		PigService.DespawnOwnedPig(player, pid)
	end
end

local function makeRun(zone: any, team: any, mode: string, playerCount: number, myIds: { string }, myBreeds: { string }, partyPigs: { any }, myScore: number, personal: number)
	local t = now()
	local tierIdx = team.Tier or 1
	return {
		V = 2,
		Id = HttpService:GenerateGUID(false),
		ZoneId = zone.Id,
		Mode = mode,
		PlayerCount = playerCount,
		PigIds = myIds,
		PigBreeds = myBreeds,
		PartyPigs = partyPigs,
		TeamScore = team.TeamScore,
		MyScore = myScore,
		PersonalFactor = personal,
		AvgLUK = math.floor(team.AvgLUK * 10) / 10,
		AvgVIT = math.floor(team.AvgVIT * 10) / 10,
		AvgAGI = math.floor(team.AvgAGI * 10) / 10,
		ThemeCount = team.ThemeCount,
		GreatRate = team.GreatRate,
		LootTier = Config.Tiers[tierIdx].Id,
		StartedAt = t,
		Duration = team.Duration,
		EndsAt = t + team.Duration,
		Returned = false,
	}
end

local function afterLaunch(player: Player, run: any)
	local d = expData(player)
	if d then d.Launched += 1 end
	pcall(DailyQuestService.RecordProgress, player, "ExpeditionStart", 1)
	pcall(TelemetryService.RecordExpeditionStart, player, run.ZoneId, run.TeamScore or 0)
	fire(player, "Launched", serializeRun(run))
end

function ExpeditionService.LaunchSolo(player: Player, zoneId: unknown, pigIds: unknown): (boolean, any)
	if busy[player.UserId] then return false, "Wait" end
	local records = PigDataStore.List(player)
	local all = runs(player)
	if not records or not all then return false, "Unavailable" end
	if type(zoneId) ~= "string" or type(pigIds) ~= "table" then return false, "Invalid" end
	local zone = Config.ZonesById[zoneId]
	if not zone then return false, "Invalid" end
	if not zoneUnlocked(player, zone) then return false, "ZoneLocked" end
	if travellingCount(all) >= maxSlots(player) then return false, "MaxExpeditions" end
	if #pigIds < Config.MinTeamSize or #pigIds > Config.MaxTeamSize then return false, "NeedTeam" end
	local seen, ids, team = {}, {}, {}
	for _, pid in ipairs(pigIds) do
		if type(pid) ~= "string" or seen[pid] then return false, "Invalid" end
		seen[pid] = true
		local pig = records[pid]
		local why = blockReason(pig)
		if why then return false, why end
		table.insert(ids, pid)
		table.insert(team, pig)
	end
	local buffs = buffsFor(player)
	local calc = Calc.Team(team, zone, 1, buffs)
	if calc.Ratio < Config.MinLaunchRatio or not calc.Tier then
		pcall(TelemetryService.RecordExpeditionReject, player, zone.Id, "LowPower")
		return false, "LowPower"
	end
	busy[player.UserId] = true
	local breeds = {}
	for _, pig in ipairs(team) do table.insert(breeds, pig.BreedId or "C001") end
	local run = makeRun(zone, calc, "Solo", 1, ids, breeds, {}, calc.TeamScore, 1.0)
	all[run.Id] = run
	lockPigs(player, records, ids, run.Id)
	busy[player.UserId] = nil
	afterLaunch(player, run)
	return true, serializeRun(run)
end

-- ============================================================ incidents
local function themeInTeam(run: any): boolean
	return (run.ThemeCount or 0) > 0
end

local function rollIncident(run: any)
	local total = 0
	for _, inc in ipairs(Config.Incidents) do total += inc.Weight end
	local pick = rng:NextNumber(0, total)
	local acc = 0
	for _, inc in ipairs(Config.Incidents) do
		acc += inc.Weight
		if pick <= acc then
			run.Incident = { Id = inc.Id, At = now(), Resolved = false }
			return
		end
	end
end

local function applyChoice(player: Player, run: any, choiceId: string): (boolean, string?)
	local inc = run.Incident
	if type(inc) ~= "table" or inc.Resolved then return false, "Invalid" end
	local spec = Config.IncidentsById[inc.Id]
	if not spec then return false, "Invalid" end
	local okChoice = false
	for _, c in ipairs(spec.Choices) do
		if c.Id == choiceId then
			okChoice = true
			if c.NeedTheme and not themeInTeam(run) then return false, "NeedThemePig" end
		end
	end
	if not okChoice then return false, "Invalid" end
	local t = now()
	local buffs = buffsFor(player)
	inc.Resolved = true
	inc.Choice = choiceId
	if choiceId == "Risk" then
		local chance = math.min(0.85, 0.35 + (run.AvgLUK or 0) * 0.004 + (buffs.Incident or 0))
		if rng:NextNumber() < chance then
			inc.Result = "RareBonus"
		else
			local save = math.min(0.6, (run.AvgVIT or 0) * 0.004)
			inc.Result = if rng:NextNumber() < save then "Saved" else "CoinLoss"
		end
	elseif choiceId == "Guide" then
		local remaining = math.max(0, (run.EndsAt or t) - t)
		run.EndsAt = t + math.floor(remaining * 0.85)
		inc.Result = "Faster"
	elseif choiceId == "Harvest" then
		local remaining = math.max(0, (run.EndsAt or t) - t)
		run.EndsAt = t + math.floor(remaining * 1.10)
		inc.Result = "Harvest"
	else
		inc.Result = "Safe"
	end
	return true, inc.Result
end

-- ============================================================ rewards
local function addTo(t: any, id: string, qty: number)
	if qty > 0 then t[id] = (t[id] or 0) + qty end
end

local function computeRewards(player: Player, run: any)
	local zone = Config.ZonesById[run.ZoneId] or Config.Zones[1]
	local tierIdx = Config.TierIndex[run.LootTier or "Bronze"] or 1
	local tier = Config.Tiers[tierIdx]
	local buffs = buffsFor(player)
	local personal = math.clamp(tonumber(run.PersonalFactor) or 1, 0.5, 1.5)
	local D = Config.Drops
	local mats, items = {}, {}
	local eventMult = 1
	local ev = LiveOpsConfig.GetCurrentEvent(now())
	if ev and ev.ExpeditionCoinMult then eventMult = ev.ExpeditionCoinMult end

	local coins = zone.BaseCoins * tier.CoinMult * (1 + (buffs.Coins or 0)) * eventMult * personal
	-- commons
	local common = rng:NextInteger(tier.MatMin, tier.MatMax)
	common = math.floor(common * (1 + (buffs.Common or 0)) * personal + 0.5) + (buffs.CommonFlat or 0)
	if tier.Id == "Wood" then common = 1 end
	addTo(mats, zone.Common, math.max(1, common))
	-- legacy materials keep the old recipes useful
	if tier.Id ~= "Wood" and zone.Legacy and #zone.Legacy > 0 and rng:NextNumber() < D.LegacyMatChance then -- Wood = consolation: 1 common only
		addTo(mats, zone.Legacy[rng:NextInteger(1, #zone.Legacy)], rng:NextInteger(1, 2))
	end
	-- rares (Gold+)
	local luk = tonumber(run.AvgLUK) or 0
	if tier.Id == "Gold" then
		if rng:NextNumber() < D.GoldRareChance + luk * D.RareLukBonus + (buffs.Rare or 0) then addTo(mats, zone.Rare, 1) end
	elseif tier.Id == "Rainbow" then
		addTo(mats, zone.Rare, D.RainbowRareGuaranteed)
		if rng:NextNumber() < D.RainbowSecondRare + (buffs.Rare or 0) then addTo(mats, zone.Rare, 1) end
	end
	-- zone item
	local itemChance = if tierIdx >= Config.TierIndex.Gold then D.GoldItemChance elseif tierIdx == Config.TierIndex.Silver then D.SilverItemChance else 0
	if itemChance > 0 and #zone.Items > 0 and rng:NextNumber() < itemChance then
		local iid = zone.Items[rng:NextInteger(1, #zone.Items)]
		if ItemRegistry[iid] then addTo(items, iid, 1) end
	end
	-- incident effects
	local inc = run.Incident
	local res = type(inc) == "table" and inc.Result or nil
	if res == "RareBonus" then addTo(mats, zone.Rare, 1) end
	if res == "CoinLoss" then coins *= 0.85 end
	if res == "Harvest" then
		addTo(mats, zone.Common, 2)
		if rng:NextNumber() < 0.30 then addTo(mats, zone.Rare, 1) end
	end
	-- great success x2
	local great = rng:NextNumber() < math.min(0.6, tonumber(run.GreatRate) or 0.05)
	if great then
		coins *= 2
		for k, v in pairs(mats) do mats[k] = v * 2 end
	end
	-- relic piece (Gold / Rainbow)
	local relic = nil
	local rc = D.RelicChance[tier.Id]
	-- [ExpeditionsRelics 2026-12-18] StudioForceRelic: Studio-only fake runs (StudioFakeRun a3 < 0) always drop a missing piece
	if run.StudioForceRelic == true or (rc and rng:NextNumber() < rc + luk * D.RelicLukBonus) then
		local d = expData(player)
		local set = d and d.Relics[zone.Id] or {}
		local missing = {}
		for i = 1, Config.RelicPieces do
			if not set["p" .. i] then table.insert(missing, i) end
		end
		if #missing > 0 then relic = { Zone = zone.Id, Piece = missing[rng:NextInteger(1, #missing)] } end
	end
	return {
		Tier = tier.Id,
		Coins = math.max(1, math.floor(coins)),
		Materials = mats,
		Items = items,
		Great = great,
		Relic = relic,
		Mode = run.Mode,
	}
end

-- ============================================================ return / claim
local function spawnBack(player: Player, records: any, pid: string)
	local pig = records[pid]
	if not pig then return end
	local farmId = player:GetAttribute("FarmId")
	if type(farmId) == "number" and not pig.InStorage then
		local ok, model = pcall(PigService.SpawnOwnedPig, player, farmId, pid)
		if not ok or not model then
			pig.InStorage = true
			pig.StoredAt = now()
		end
	end
end

local function returnRun(player: Player, run: any)
	local records = PigDataStore.List(player)
	if not records then return end
	if type(run.Incident) == "table" and not run.Incident.Resolved then
		applyChoice(player, run, "Safe")
	end
	local zone = Config.ZonesById[run.ZoneId] or Config.Zones[1]
	local buffs = buffsFor(player)
	local t = now()
	local back = {}
	for _, pid in ipairs(run.PigIds or {}) do
		local pig = records[pid]
		if pig and pig.ExpeditionId == run.Id then
			pig.ExpeditionId = nil
			pig.State = nil
			pig.State = PigStats.ComputeState(pig)
			local vit = type(pig.Stats) == "table" and tonumber(pig.Stats.VIT) or 0
			pig.ExpRestUntil = t + Calc.RestSeconds(zone, vit, buffs)
			table.insert(back, pid)
		end
	end
	run.ReturnedPigIds = back
	run.PigIds = {}
	run.Returned = true
	run.ReturnedAt = t
	run.Rewards = computeRewards(player, run)
	-- progression: best tier per zone (unlocks the next zone at Silver+)
	local d = expData(player)
	if d then
		local idx = Config.TierIndex[run.LootTier] or 1
		if (tonumber(d.Best[run.ZoneId]) or 0) < idx then d.Best[run.ZoneId] = idx end
	end
	for _, pid in ipairs(back) do spawnBack(player, records, pid) end
	syncChests(player)
	fire(player, "Returned", serializeRun(run))
end

local function grant(player: Player, rewards: any): any
	local list = {}
	EconomyService.AddCoins(player, rewards.Coins or 0)
	table.insert(list, { Kind = "Coins", Id = "Coins", Qty = rewards.Coins or 0 })
	for mid, qty in pairs(rewards.Materials or {}) do
		mid = LegacyMaterialMap[mid] or mid -- [RemoveLegacyMats 2026-12-18] runs rolled before the change
		local spec = MaterialRegistry[mid]
		if spec and InventoryService.AddMaterial(player, mid, qty) then
			table.insert(list, { Kind = "Material", Id = mid, Qty = qty, Name = spec.Name, TH = spec.TH, Icon = spec.Icon, Rarity = spec.Rarity })
		end
	end
	for iid, qty in pairs(rewards.Items or {}) do
		local spec = ItemRegistry[iid]
		if spec and InventoryService.AddItem(player, iid, qty) then
			table.insert(list, { Kind = "Item", Id = iid, Qty = qty, Name = spec.Name, TH = spec.TH, Icon = spec.Icon })
		end
	end
	if type(rewards.Relic) == "table" then
		local d = expData(player)
		if d then
			local z = rewards.Relic.Zone
			d.Relics[z] = d.Relics[z] or {}
			d.Relics[z]["p" .. rewards.Relic.Piece] = true
			local zone = Config.ZonesById[z]
			table.insert(list, { Kind = "Relic", Id = z, Qty = 1, Piece = rewards.Relic.Piece, Icon = zone and zone.Relic, TH = "โบราณวัตถุ " .. (zone and zone.NameTH or z), Name = "Relic: " .. (zone and zone.Name or z) })
		end
	end
	return list
end

function ExpeditionService.ClaimChest(player: Player, runId: unknown): (boolean, any)
	if type(runId) ~= "string" then return false, "Invalid" end
	local all = runs(player)
	if not all then return false, "Unavailable" end
	local run = all[runId]
	if type(run) ~= "table" or run.V ~= 2 then return false, "Unavailable" end
	if not run.Returned then
		if now() < (run.EndsAt or 0) then return false, "NotReady" end
		returnRun(player, run)
	end
	if run.Claiming then return false, "Wait" end
	run.Claiming = true
	local rewards = run.Rewards or computeRewards(player, run)
	all[runId] = nil -- remove first: a second request cannot double-claim
	local list = grant(player, rewards)
	pcall(DailyQuestService.RecordProgress, player, "ExpeditionClaim", 1)
	do -- [FarmLevel 2026-12-15] keep the EXP hook (Expedition 30 / CoopExpedition 40)
		local okFL, FL = pcall(require, script.Parent.FarmLevelService)
		if okFL and FL then pcall((FL :: any).AddExp, player, nil, if run.Mode == "Coop" then "CoopExpedition" else "Expedition") end
	end
	pcall(TelemetryService.RecordExpeditionClaim, player, run.ZoneId, rewards.Coins or 0)
	ChestService.PlayOpen(player, runId)
	local zone = Config.ZonesById[run.ZoneId] or Config.Zones[1]
	local payload = { RunId = runId, ZoneId = zone.Id, Tier = rewards.Tier, Great = rewards.Great, Rewards = list, Mode = run.Mode }
	fire(player, "ChestOpened", payload)
	return true, payload
end

-- ============================================================ items on pigs
local function pigModel(pid: string): Model?
	local ok, m = pcall(PigService.GetActiveModel, pid)
	return if ok then m else nil
end

local function publishStats(player: Player, pid: string, pig: any)
	pcall(PigService.RefreshPigStats, player, pid)
	local m = pigModel(pid)
	if m then
		m:SetAttribute("StatSTR", pig.Stats.STR)
		m:SetAttribute("StatVIT", pig.Stats.VIT)
		m:SetAttribute("StatLUK", pig.Stats.LUK)
		m:SetAttribute("StatAGI", pig.Stats.AGI)
		m:SetAttribute("Potential", pig.Potential)
		m:SetAttribute("Power", PigStats.ComputePower(pig))
	end
end

local function rerollRange(cap: number, floorRatio: number, rarity: string): number
	local bonus = math.floor((PigConfig.RarityStatBonus[rarity] or 0) * 0.5)
	local low = math.max(1, math.floor(cap * floorRatio))
	return math.clamp(rng:NextInteger(low, cap) + bonus, 1, cap)
end

function ExpeditionService.UseItem(player: Player, pigId: unknown, itemId: unknown, arg: unknown): (boolean, any)
	if type(pigId) ~= "string" or type(itemId) ~= "string" then return false, "Invalid" end
	local records = PigDataStore.List(player)
	local pig = records and records[pigId]
	if not pig then return false, "Unavailable" end
	local I = Config.Items
	if itemId ~= I.VitalityTonic and itemId ~= I.FocusRestat and itemId ~= I.PrimeRestat and itemId ~= I.CapReroll then
		return false, "Invalid"
	end
	if not InventoryService.HasItem(player, itemId, 1) then return false, "NoItem" end
	if itemId ~= I.VitalityTonic and (pig.ExpeditionId or pig.State == "Expedition") then return false, "OnExpedition" end
	local rarity = pigRarity(pig)
	local cap = PigStats.CapForPotential(pig.Potential or 1)
	pig.Stats = PigStats.Normalize(pig.Stats, rarity, pig.Potential)

	if itemId == I.VitalityTonic then
		if (tonumber(pig.ExpRestUntil) or 0) <= now() then return false, "NotResting" end
		InventoryService.RemoveItem(player, itemId, 1)
		pig.ExpRestUntil = nil
		local m = pigModel(pigId)
		if m then m:SetAttribute("ExpRestUntil", 0) end
		return true, { Result = "RestCleared" }
	elseif itemId == I.FocusRestat then
		if type(arg) ~= "string" or not table.find(PigStats.CoreKeys, arg) then return false, "PickStat" end
		InventoryService.RemoveItem(player, itemId, 1)
		local before = pig.Stats[arg]
		pig.Stats[arg] = rerollRange(cap, Config.FocusFloor, rarity)
		if arg == "AGI" then pig.Stats.Speed = math.clamp(math.round((6 + pig.Stats.AGI * 0.25) * 100) / 100, 6, 14) end
		publishStats(player, pigId, pig)
		return true, { Result = "Focus", Stat = arg, Before = before, After = pig.Stats[arg], Stats = table.clone(pig.Stats), Cap = cap }
	elseif itemId == I.PrimeRestat then
		InventoryService.RemoveItem(player, itemId, 1)
		for _, k in ipairs(PigStats.CoreKeys) do
			pig.Stats[k] = rerollRange(cap, Config.PrimeFloor, rarity)
		end
		pig.Stats.Speed = math.clamp(math.round((6 + pig.Stats.AGI * 0.25) * 100) / 100, 6, 14)
		publishStats(player, pigId, pig)
		return true, { Result = "Prime", Stats = table.clone(pig.Stats), Cap = cap }
	else -- Cap Reroll: Secret only
		if rarity ~= "Secret" then return false, "CapSecretOnly" end
		local cur = math.clamp(math.floor(tonumber(pig.Potential) or 3), 1, 5)
		local floorStar = math.max(3, cur - 1)
		local total = 0
		for star = floorStar, 5 do total += Config.CapRerollWeights[star] or 0 end
		local pick, acc, newStar = rng:NextNumber(0, total), 0, 5
		for star = floorStar, 5 do
			acc += Config.CapRerollWeights[star] or 0
			if pick <= acc then newStar = star break end
		end
		InventoryService.RemoveItem(player, itemId, 1)
		pig.Potential = newStar
		local newCap = PigStats.CapForPotential(newStar)
		for _, k in ipairs(PigStats.CoreKeys) do
			pig.Stats[k] = math.clamp(tonumber(pig.Stats[k]) or 1, 1, newCap)
		end
		publishStats(player, pigId, pig)
		return true, { Result = "Cap", Before = cur, After = newStar, OldCap = cap, NewCap = newCap }
	end
end

function ExpeditionService.SpeedUp(player: Player, runId: unknown): (boolean, any)
	if type(runId) ~= "string" then return false, "Invalid" end
	local all = runs(player)
	local run = all and all[runId]
	if type(run) ~= "table" or run.V ~= 2 or run.Returned then return false, "Unavailable" end
	if not InventoryService.HasItem(player, Config.Items.SpeedTicket, 1) then return false, "NoItem" end
	InventoryService.RemoveItem(player, Config.Items.SpeedTicket, 1)
	run.EndsAt = now()
	returnRun(player, run)
	return true, serializeRun(run)
end

-- called by a Robux receipt handler once Config.InstantReturnProductId exists (see PATCHES doc)
function ExpeditionService.GrantInstantReturn(player: Player): boolean
	local all = runs(player)
	if not all then return false end
	local soon = nil
	for _, run in pairs(all) do
		if type(run) == "table" and run.V == 2 and not run.Returned and (not soon or run.EndsAt < soon.EndsAt) then soon = run end
	end
	if not soon then return false end
	soon.EndsAt = now()
	returnRun(player, soon)
	return true
end

-- forceTier (admin/Studio test): [ExpeditionsChests 2026-12-18] e.g. "Wood" .. "Rainbow" overrides the run's loot tier
function ExpeditionService.Rush(player: Player, runId: string?, forceTier: string?): number
	local all = runs(player)
	if not all then return 0 end
	local n = 0
	for id, run in pairs(all) do
		if type(run) == "table" and run.V == 2 and not run.Returned and (runId == nil or runId == "" or id == runId) then
			if forceTier and Config.TierIndex[forceTier] then run.LootTier = forceTier end
			run.EndsAt = now()
			n += 1
		end
	end
	return n
end

-- ============================================================ co-op party lobby (in-memory, same server)
local rooms: { [string]: any } = {}

local function roomOf(uid: number): any?
	for _, r in pairs(rooms) do
		if r.Members[uid] then return r end
	end
	return nil
end

local function memberCount(r: any): number
	local n = 0
	for _ in pairs(r.Members) do n += 1 end
	return n
end

local function roomView(r: any, viewer: Player)
	local members = {}
	local totalPigs = 0
	local team = {}
	local zone = Config.ZonesById[r.ZoneId]
	for _, uid in ipairs(r.Order) do
		local m = r.Members[uid]
		if m then
			local plr = Players:GetPlayerByUserId(uid)
			local recs = plr and PigDataStore.List(plr)
			local pigs = {}
			for _, pid in ipairs(m.PigIds) do
				local pig = recs and recs[pid]
				if pig then
					table.insert(pigs, { Id = pid, BreedId = pig.BreedId, Name = pig.Name })
					table.insert(team, pig)
				end
			end
			totalPigs += #pigs
			table.insert(members, { UserId = uid, Name = m.Name, Ready = m.Ready, Pigs = pigs, IsHost = uid == r.HostUserId })
		end
	end
	local calc = if zone and #team > 0 then Calc.Team(team, zone, memberCount(r), nil) else nil
	return {
		Id = r.Id, ZoneId = r.ZoneId, Privacy = r.Privacy, HostUserId = r.HostUserId, HostName = r.HostName,
		Members = members, MemberCount = memberCount(r), TotalPigs = totalPigs,
		IsMember = r.Members[viewer.UserId] ~= nil, IsHost = r.HostUserId == viewer.UserId,
		TeamScore = calc and calc.TeamScore or 0, Tier = calc and calc.Tier or nil, Duration = calc and calc.Duration or 0,
		PartyBonus = calc and calc.PartyBonus or 0,
	}
end

local function pushRoom(r: any)
	for uid in pairs(r.Members) do
		local plr = Players:GetPlayerByUserId(uid)
		if plr then fire(plr, "Coop", roomView(r, plr)) end
	end
end

local function leaveRoom(player: Player)
	local r = roomOf(player.UserId)
	if not r then return end
	r.Members[player.UserId] = nil
	local idx = table.find(r.Order, player.UserId)
	if idx then table.remove(r.Order, idx) end
	if memberCount(r) == 0 then
		rooms[r.Id] = nil
		return
	end
	if r.HostUserId == player.UserId then
		r.HostUserId = r.Order[1]
		local host = Players:GetPlayerByUserId(r.HostUserId)
		r.HostName = host and host.DisplayName or "?"
	end
	for _, m in pairs(r.Members) do m.Ready = false end
	pushRoom(r)
end

local function coopList(player: Player)
	local list = {}
	for _, r in pairs(rooms) do
		table.insert(list, roomView(r, player))
	end
	table.sort(list, function(a, b) return a.MemberCount > b.MemberCount end)
	local mine = roomOf(player.UserId)
	return { Rooms = list, MyRoom = mine and roomView(mine, player) or nil }
end

local function coopCreate(player: Player, zoneId: unknown, privacy: unknown)
	if type(zoneId) ~= "string" then return false, "Invalid" end
	local zone = Config.ZonesById[zoneId]
	if not zone then return false, "Invalid" end
	if not zoneUnlocked(player, zone) then return false, "ZoneLocked" end
	leaveRoom(player)
	local id = HttpService:GenerateGUID(false)
	rooms[id] = {
		Id = id, ZoneId = zone.Id, Privacy = if privacy == "Friends" then "Friends" else "Public",
		HostUserId = player.UserId, HostName = player.DisplayName, CreatedAt = now(),
		Members = { [player.UserId] = { Name = player.DisplayName, PigIds = {}, Ready = false } },
		Order = { player.UserId },
	}
	pushRoom(rooms[id])
	return true, roomView(rooms[id], player)
end

local function coopJoin(player: Player, roomId: unknown)
	local r = type(roomId) == "string" and rooms[roomId] or nil
	if not r then return false, "Unavailable" end
	if r.Members[player.UserId] then return true, roomView(r, player) end
	if memberCount(r) >= Config.Coop.MaxPlayers then return false, "RoomFull" end
	if r.Privacy == "Friends" then
		local ok, isFriend = pcall(function() return player:IsFriendsWith(r.HostUserId) end)
		if not (ok and isFriend) and not RunService:IsStudio() then return false, "FriendsOnly" end
	end
	leaveRoom(player)
	r.Members[player.UserId] = { Name = player.DisplayName, PigIds = {}, Ready = false }
	table.insert(r.Order, player.UserId)
	for _, m in pairs(r.Members) do m.Ready = false end
	pushRoom(r)
	return true, roomView(r, player)
end

local function coopSetPigs(player: Player, pigIds: unknown)
	local r = roomOf(player.UserId)
	if not r then return false, "Unavailable" end
	if type(pigIds) ~= "table" or #pigIds > Config.Coop.MaxPigsPerPlayer then return false, "NeedTeam" end
	local records = PigDataStore.List(player)
	if not records then return false, "Unavailable" end
	local others = 0
	for uid, m in pairs(r.Members) do
		if uid ~= player.UserId then others += #m.PigIds end
	end
	if others + #pigIds > Config.Coop.SharedPigSlots then return false, "PartyPigsFull" end
	local seen, ids = {}, {}
	for _, pid in ipairs(pigIds) do
		if type(pid) ~= "string" or seen[pid] then return false, "Invalid" end
		seen[pid] = true
		local why = blockReason(records[pid])
		if why then return false, why end
		table.insert(ids, pid)
	end
	local m = r.Members[player.UserId]
	m.PigIds = ids
	m.Ready = false
	pushRoom(r)
	return true, roomView(r, player)
end

local function coopReady(player: Player, ready: unknown)
	local r = roomOf(player.UserId)
	if not r then return false, "Unavailable" end
	local m = r.Members[player.UserId]
	if ready == true and #m.PigIds == 0 then return false, "NeedTeam" end
	m.Ready = ready == true
	pushRoom(r)
	return true, roomView(r, player)
end

local function coopLaunch(player: Player)
	local r = roomOf(player.UserId)
	if not r then return false, "Unavailable" end
	if r.HostUserId ~= player.UserId then return false, "OwnerOnly" end
	if memberCount(r) < Config.Coop.MinPlayers then return false, "NeedPlayers" end
	local zone = Config.ZonesById[r.ZoneId]
	-- validate every member again (double-dispatch guard)
	local team, perMember = {}, {}
	for _, uid in ipairs(r.Order) do
		local m = r.Members[uid]
		local plr = Players:GetPlayerByUserId(uid)
		if not plr then return false, "MemberLeft" end
		if not m.Ready then return false, "NotAllReady" end
		local recs = PigDataStore.List(plr)
		local all = runs(plr)
		if not recs or not all then return false, "Unavailable" end
		if travellingCount(all) >= maxSlots(plr) then return false, "MemberNoSlot:" .. m.Name end
		if #m.PigIds < 1 then return false, "NeedTeam" end
		local mine = {}
		for _, pid in ipairs(m.PigIds) do
			local why = blockReason(recs[pid])
			if why then return false, why .. ":" .. m.Name end
			table.insert(team, recs[pid])
			table.insert(mine, recs[pid])
		end
		perMember[uid] = { Player = plr, Pigs = mine, Records = recs, Runs = all }
	end
	local n = memberCount(r)
	local calc = Calc.Team(team, zone, n, nil)
	if calc.Ratio < Config.MinLaunchRatio or not calc.Tier then return false, "LowPower" end
	local partyPigs = {}
	for _, uid in ipairs(r.Order) do
		local info = perMember[uid]
		for _, pig in ipairs(info.Pigs) do
			table.insert(partyPigs, { BreedId = pig.BreedId or "C001", Name = pig.Name or "Pig", OwnerUserId = uid, OwnerName = r.Members[uid].Name })
		end
	end
	for _, uid in ipairs(r.Order) do
		local info = perMember[uid]
		local mySum = 0
		local ids, breeds = {}, {}
		for _, pig in ipairs(info.Pigs) do
			mySum += (Calc.PigScore(pig, zone))
			table.insert(ids, pig.Id)
			table.insert(breeds, pig.BreedId or "C001")
		end
		local share = if calc.RawScore > 0 then mySum / calc.RawScore else 1 / n
		local personal = Config.Coop.PartyShare + Config.Coop.PersonalShare * math.clamp(share * n, 0.3, 1.5)
		local run = makeRun(zone, calc, "Coop", n, ids, breeds, partyPigs, math.floor(mySum * (1 + calc.PartyBonus)), personal)
		info.Runs[run.Id] = run
		lockPigs(info.Player, info.Records, ids, run.Id)
		afterLaunch(info.Player, run)
	end
	rooms[r.Id] = nil
	for _, uid in ipairs(r.Order) do
		local plr = Players:GetPlayerByUserId(uid)
		if plr then fire(plr, "Coop", nil) end
	end
	return true, "Launched"
end

-- ============================================================ per-player upkeep
local function migrateLegacy(player: Player)
	local all = runs(player)
	local records = PigDataStore.List(player)
	if not all or not records then return false end
	local t = now()
	for id, run in pairs(all) do
		if type(run) == "table" and run.V ~= 2 then
			-- old V1 run: keep its timer, convert to a V2 Silver chest of the mapped zone
			local zid = Config.LegacyZoneMap[run.ZoneId] or Config.Zones[1].Id
			local zone = Config.ZonesById[zid]
			run.V = 2
			run.Id = id
			run.ZoneId = zid
			run.Mode = "Solo"
			run.PlayerCount = 1
			run.Legacy = true
			run.LootTier = "Silver"
			run.TeamScore = zone.RecommendedPower
			run.PersonalFactor = 1
			run.StartedAt = tonumber(run.StartedAt) or t
			run.EndsAt = math.min(tonumber(run.EndsAt) or t, t + zone.Minutes * 60)
			run.Duration = math.max(60, run.EndsAt - run.StartedAt)
			run.GreatRate = 0.05
			run.PigBreeds = {}
			for _, pid in ipairs(run.PigIds or {}) do
				local pig = records[pid]
				if pig then table.insert(run.PigBreeds, pig.BreedId or "C001") end
			end
			run.Incident = { Id = "Storm", At = t, Resolved = true, Choice = "Safe", Result = "Safe" }
		end
	end
	-- softlock repair: a pig locked to a run that is no longer travelling gets unlocked
	local liveRun: { [string]: boolean } = {}
	for id, run in pairs(all) do
		if type(run) == "table" and run.V == 2 and not run.Returned then liveRun[id] = true end
	end
	for pid, pig in records do
		if pig.ExpeditionId and not liveRun[pig.ExpeditionId] then
			pig.ExpeditionId = nil
			pig.State = nil
			pig.State = PigStats.ComputeState(pig)
			spawnBack(player, records, pid)
		end
	end
	return true
end

local function syncRestAttributes(player: Player)
	local records = PigDataStore.List(player)
	if not records then return end
	local t = now()
	for pid, pig in records do
		local untilT = tonumber(pig.ExpRestUntil) or 0
		if untilT > 0 and untilT <= t then
			pig.ExpRestUntil = nil
			untilT = 0
		end
		local m = pigModel(pid)
		if m and (m:GetAttribute("ExpRestUntil") or 0) ~= untilT then
			m:SetAttribute("ExpRestUntil", untilT)
		end
	end
end

local function tickPlayer(player: Player)
	local all = runs(player)
	if not all then return end
	if not migrated[player.UserId] then
		if migrateLegacy(player) then
			migrated[player.UserId] = true
			syncChests(player)
		end
		return
	end
	local t = now()
	for _, run in pairs(all) do
		if type(run) == "table" and run.V == 2 and not run.Returned then
			if not run.Incident and t >= (run.StartedAt or t) + (run.Duration or 0) * Config.IncidentAt then
				rollIncident(run)
				fire(player, "Incident", serializeRun(run))
			end
			if t >= (run.EndsAt or 0) then
				returnRun(player, run)
			end
		end
	end
	syncRestAttributes(player)
	-- self-heal: (re)build any missing chest, e.g. farm assigned late after rejoin
	for _, run in ipairs(sortedChestRuns(all)) do
		if not ChestService.Has(player, run.Id) then syncChests(player) break end
	end
end

-- ============================================================ remote
function ExpeditionService.Start()
	if started then return end
	started = true
	remoteEvent = getRemote("ExpeditionEvent", "RemoteEvent") :: RemoteEvent
	local remote = getRemote("ExpeditionAction", "RemoteFunction") :: RemoteFunction

	ChestService.SetOpenHandler(function(player, runId)
		local ok, err = ExpeditionService.ClaimChest(player, runId)
		if not ok then fire(player, "Toast", err) end
	end)

	remote.OnServerInvoke = function(player: Player, action: unknown, a1: unknown, a2: unknown, a3: unknown)
		if action == "GetData" then
			local snap = ExpeditionService.BuildSnapshot(player)
			if not snap then return false, "Unavailable" end
			return true, snap
		elseif action == "Launch" then
			return ExpeditionService.LaunchSolo(player, a1, a2)
		elseif action == "Incident" then
			local all = runs(player)
			local run = type(a1) == "string" and all and all[a1] or nil
			if type(run) ~= "table" or run.Returned then return false, "Unavailable" end
			if type(a2) ~= "string" then return false, "Invalid" end
			local ok, res = applyChoice(player, run, a2)
			if ok then fire(player, "Incident", serializeRun(run)) end
			return ok, res
		elseif action == "ClaimChest" then
			return ExpeditionService.ClaimChest(player, a1)
		elseif action == "UseItem" then
			return ExpeditionService.UseItem(player, a1, a2, a3)
		elseif action == "SpeedUp" then
			return ExpeditionService.SpeedUp(player, a1)
		elseif action == "CoopList" then
			return true, coopList(player)
		elseif action == "CoopCreate" then
			return coopCreate(player, a1, a2)
		elseif action == "CoopJoin" then
			return coopJoin(player, a1)
		elseif action == "CoopLeave" then
			leaveRoom(player)
			return true, coopList(player)
		elseif action == "CoopPigs" then
			return coopSetPigs(player, a1)
		elseif action == "CoopReady" then
			return coopReady(player, a1)
		elseif action == "CoopLaunch" then
			return coopLaunch(player)
		elseif action == "StudioRush" then
			if RunService:IsStudio() or player:GetAttribute("IsAdmin") == true or player:GetAttribute("IsGameAdmin") == true then
				return true, ExpeditionService.Rush(player, if type(a1) == "string" then a1 else nil, if type(a2) == "string" then a2 else nil)
			end
			return false, "Denied"
		elseif action == "StudioFakeRun" then
			-- [ExpeditionsChests 2026-12-18] Studio only: a pig-less finished run of tier a1 -> chest appears at the farm entrance
			if not RunService:IsStudio() then return false, "Denied" end
			local all = runs(player)
			local tierId = if type(a1) == "string" and Config.TierIndex[a1] then a1 else "Bronze"
			local zone = Config.ZonesById[if type(a2) == "string" then a2 else ""] or Config.Zones[1]
			if not all then return false, "Unavailable" end
			local t = now()
			local forceRelic = (tonumber(a3) or 0) < 0 -- [ExpeditionsRelics 2026-12-18] negative a3 = finished run that always drops a relic piece
			local dur = math.clamp(math.abs(tonumber(a3) or 1), 1, 3600) -- a3 = seconds still travelling (travel-strip tests)
			local run = { V = 2, Id = HttpService:GenerateGUID(false), ZoneId = zone.Id, Mode = "Solo", PlayerCount = 1, PigIds = {}, PigBreeds = { "C001" }, PartyPigs = {},
				TeamScore = 0, MyScore = 0, PersonalFactor = 1, AvgLUK = 0, AvgVIT = 0, AvgAGI = 0, ThemeCount = 0, GreatRate = 0,
				LootTier = tierId, StartedAt = t - 1, Duration = dur, EndsAt = t - 1 + dur, Returned = false, StudioFake = true, StudioForceRelic = forceRelic or nil, Incident = { Id = "none", Resolved = true } }
			all[run.Id] = run
			return true, run.Id
		end
		return false, "Invalid"
	end

	Players.PlayerRemoving:Connect(function(player)
		leaveRoom(player)
		ChestService.Clear(player)
		busy[player.UserId] = nil
		passCache[player.UserId] = nil
		migrated[player.UserId] = nil
	end)

	task.spawn(function()
		while true do
			task.wait(Config.TickSeconds)
			for _, player in ipairs(Players:GetPlayers()) do
				local ok, err = pcall(tickPlayer, player)
				if not ok then warn("[ExpeditionService] tick: " .. tostring(err)) end
			end
			-- drop idle rooms
			local t = now()
			for id, r in pairs(rooms) do
				if t - (r.CreatedAt or t) > Config.Coop.RoomIdleSeconds and memberCount(r) < Config.Coop.MinPlayers then
					rooms[id] = nil
				end
			end
		end
	end)
end

return ExpeditionService
