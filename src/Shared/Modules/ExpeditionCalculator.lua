-- ExpeditionCalculator (ReplicatedStorage.Shared.Modules.ExpeditionCalculator)
-- [Expeditions 2026-12-17] Shared math: client shows previews, server computes the real snapshot at Launch.
local Shared = script.Parent.Parent
local Config = require(Shared.Config.ExpeditionConfig)
local PigStats = require(Shared.Modules.PigStats)
local BreedRegistry = require(Shared.Config.PigBreedRegistry)

local Calc = {}
local F = Config.Formula

function Calc.Zone(zoneId)
	return Config.ZonesById[zoneId]
end

function Calc.Rarity(pig)
	if type(pig) ~= "table" then return "Common" end
	if type(pig.Rarity) == "string" then return pig.Rarity end
	local b = BreedRegistry.ById[pig.BreedId or "C001"]
	return (b and b.Rarity) or "Common"
end

function Calc.Tags(breedId)
	return Config.BreedTags[breedId or ""] or {}
end

function Calc.IsTheme(breedId, zone)
	if not zone then return false end
	for _, t in ipairs(Calc.Tags(breedId)) do
		for _, zt in ipairs(zone.Tags) do
			if t == zt then return true end
		end
	end
	return false
end

-- returns multiplier, kind ("Theme" | "Secret" | nil)
function Calc.ThemeMultiplier(pig, zone)
	local theme = Calc.IsTheme(pig and pig.BreedId, zone)
	local secret = Calc.Rarity(pig) == "Secret"
	if theme then return F.ThemeMultiplier, "Theme" end
	if secret then return F.SecretMultiplier, "Secret" end
	return 1.0, nil
end

function Calc.WeightKg(pig)
	return math.max(0, tonumber(pig and (pig.CurrentWeight or pig.Weight)) or 0)
end

function Calc.WeightBonus(kg)
	return math.floor(math.sqrt(math.max(0, kg)) * F.WeightBonusMult)
end

function Calc.PigPower(pig)
	return PigStats.ComputeExpeditionCombatPower(pig)
end

function Calc.PigScore(pig, zone)
	local mult, kind = Calc.ThemeMultiplier(pig, zone)
	local power = Calc.PigPower(pig)
	local wb = Calc.WeightBonus(Calc.WeightKg(pig))
	return math.floor((power + wb) * mult), power, wb, mult, kind
end

-- relics: { [zoneId] = { p1=true, p2=true, p3=true } } (string keys: DataStore-safe)
function Calc.RelicBuffs(relics)
	local b = { Coins = 0, Great = 0, Rest = 0, Incident = 0, Score = 0, Common = 0, Rare = 0, CommonFlat = 0, Travel = 0, PartyCap = 0, Sets = 0 }
	if type(relics) ~= "table" then return b end
	for _, r in ipairs(Config.Relics) do
		local set = relics[r.Zone]
		local n = 0
		if type(set) == "table" then
			for i = 1, Config.RelicPieces do if set["p" .. i] or set[i] then n += 1 end end
		end
		if n >= Config.RelicPieces then
			b[r.Buff] = (b[r.Buff] or 0) + r.Value
			b.Sets += 1
		end
	end
	return b
end

function Calc.PartyBonus(playerCount, buffs)
	local cap = Config.Coop.MaxBonus + ((buffs and buffs.PartyCap) or 0)
	return math.min(cap, Config.Coop.BonusPerFriend * math.max(0, (playerCount or 1) - 1))
end

function Calc.TierFor(ratio)
	local tier = nil
	for i, t in ipairs(Config.Tiers) do
		if ratio >= t.Min then tier = i end
	end
	return tier -- nil = below Wood (cannot launch) [ExpeditionsChests 2026-12-18]
end

function Calc.RestSeconds(zone, vit, buffs)
	local base = (zone and zone.RestMinutes or 10) * 60
	local red = math.min(F.VitRestMax, math.max(0, tonumber(vit) or 0) * F.VitRestPerPoint)
	local relic = (buffs and buffs.Rest) or 0
	return math.max(30, math.floor(base * (1 - red) * (1 - relic)))
end

-- pigs: list of pig tables (records or snapshots). Returns a preview/snapshot table.
function Calc.Team(pigs, zone, playerCount, buffs)
	local sum, agi, luk, vit, themeCount, n = 0, 0, 0, 0, 0, 0
	local rows = {}
	for _, pig in ipairs(pigs) do
		local score, power, wb, mult, kind = Calc.PigScore(pig, zone)
		sum += score
		n += 1
		local st = type(pig.Stats) == "table" and pig.Stats or {}
		agi += tonumber(st.AGI) or 0
		luk += tonumber(st.LUK) or 0
		vit += tonumber(st.VIT) or 0
		if kind == "Theme" then themeCount += 1 end
		table.insert(rows, { Id = pig.Id, Score = score, Power = power, WeightBonus = wb, Mult = mult, Kind = kind })
	end
	local avgAgi = if n > 0 then agi / n else 0
	local avgLuk = if n > 0 then luk / n else 0
	local avgVit = if n > 0 then vit / n else 0
	local party = Calc.PartyBonus(playerCount, buffs)
	local scoreMult = 1 + ((buffs and buffs.Score) or 0)
	local teamScore = math.floor(sum * (1 + party) * scoreMult)
	local timeRed = math.min(F.AgiTimeMax, avgAgi * F.AgiTimePerPoint)
	local travelRelic = (buffs and buffs.Travel) or 0
	local base = (zone and zone.Minutes or 15) * 60
	local duration = math.max(60, math.floor(base * (1 - timeRed) * (1 - travelRelic)))
	local great = math.min(F.GreatMax, F.GreatBase + avgLuk * F.GreatPerLuk) + ((buffs and buffs.Great) or 0)
	local rp = (zone and zone.RecommendedPower) or 100
	local ratio = teamScore / rp
	return {
		RawScore = sum,
		TeamScore = teamScore,
		PartyBonus = party,
		AvgAGI = avgAgi, AvgLUK = avgLuk, AvgVIT = avgVit,
		ThemeCount = themeCount,
		TimeReduction = timeRed,
		BaseSeconds = base,
		Duration = duration,
		GreatRate = great,
		Ratio = ratio,
		Tier = Calc.TierFor(ratio),
		Rows = rows,
	}
end

function Calc.FormatTime(sec)
	sec = math.max(0, math.floor(sec))
	local h, m, s = sec // 3600, (sec % 3600) // 60, sec % 60
	if h > 0 then return ("%d:%02d:%02d"):format(h, m, s) end
	return ("%02d:%02d"):format(m, s)
end

return Calc
