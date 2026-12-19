--!nonstrict
--[[ [Cooking 2026-12-19] COOKING SERVICE   (Studio path: ServerScriptService.Services.CookingService)
  ก้อนที่ 2: ครัวในสวนของผู้เล่น + มินิเกมทำอาหาร 3 ด่าน + อาหารเสีย + ป้อนอาหารหมู (Bond)

  - ครัว: Farm N.FarmObstacles.FarmKitchen (สร้างโดย ServerScriptService.World.BuildFarmKitchens)
      Pot (ProximityPrompt "KitchenCookPrompt") + KitchenReturnPoint (ForagingService.homeCFrame ใช้จุดนี้)
      ใช้ได้เฉพาะเจ้าของฟาร์ม และต้องยืนใกล้หม้อ (KITCHEN_RANGE)
  - StartCook: server หักวัตถุดิบทันที + สร้างแผนมินิเกม (สุ่มที่ server) ส่งให้ client
  - FinishCook: client ส่งเวลาที่แตะในแต่ละด่าน -> server คิดคะแนนเองจากแผน + ตรวจว่าใช้เวลาจริง >= CookTime
      ผ่าน -> ได้อาหาร (MaterialRegistry F001-F030 ใน Economy.Materials)
      ไม่ผ่าน / ปิดกลางคัน / หมดเวลา -> ได้ FAILED_DISH_T<tier> (วัตถุดิบหายไปแล้ว)
  - Buy: ซื้อแป้ง/นมด้วยเหรียญ (ForageConfig.Ingredients BuyPrice)   SellFailed: ขายอาหารเสีย
  - Feed: ป้อนอาหารทำเองให้หมู -> บัฟโต (+5% 5 นาที / ของโปรด +15% 10 นาที), Bond XP (+10/+30, คูลดาวน์ 3 นาที/ตัว),
      ของโปรดครั้งแรกของสายพันธุ์ = Economy.DiscoveredFavorites + เหรียญครั้งเดียว, ของโปรด = เหรียญ (Base x rarity)

  Remotes (ReplicatedStorage.Remotes):
    CookingAction (RemoteFunction): "GetState" | "Buy"(id, qty) | "StartCook"(recipeId) | "FinishCook"(sessionId, report)
                                    | "Cancel"(sessionId) | "SellFailed"(id, qty) | "Feed"(pigId, dishId)
    CookingEvent  (RemoteEvent, server->clients): "Fed" { PigId, DishId, Favorite, Coins, FirstDiscovery, BondLevel, LevelUp }
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local HttpService = game:GetService("HttpService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local RecipeConfig = require(Shared.Config.RecipeConfig)
local ForageConfig = require(Shared.Config.ForageConfig)
local MaterialRegistry = require(Shared.Config.MaterialRegistry)
local PigDataStore = require(script.Parent.Parent.Data.PigDataStore)
local EconomyService = require(script.Parent.EconomyService)
local InventoryService = require(script.Parent.InventoryService)
local okFR, FarmRegistry = pcall(require, script.Parent.FarmRegistry)
local okPS, PigService = pcall(require, script.Parent.PigService)
local okProg, Progression = pcall(require, script.Parent.Parent.Pigs.PigProgression)

local Service = {}
local started = false
local rng = Random.new()

local KITCHEN_RANGE = 26
local MG = RecipeConfig.Minigame

-- ------------------------------------------------------------ bond / feeding config
Service.Bond = {
	Cooldown = 180,                            -- วินาที ต่อหมู 1 ตัว
	XPNormal = 10, XPFavorite = 30,
	Levels = { 0, 50, 150, 300, 500 },         -- Lv1..Lv5 (MAX)
	NormalBuff = { Mult = 1.05, Duration = 300 },
	FavBuff = { Mult = 1.15, Duration = 600, DurationLv4 = 720 },
	FavCoinBase = 40,
	FavCoinLv3Bonus = 0.25,
	RarityMult = { Common = 1, Uncommon = 1.5, Rare = 2.5, Epic = 4, Legendary = 6, Special = 8, Secret = 10, Limited = 10 },
	FirstFavoriteCoins = { Common = 250, Uncommon = 500, Rare = 1000, Epic = 2500, Legendary = 5000, Special = 8000, Secret = 15000, Limited = 15000 },
	ExpeditionRestCutLv5 = 0.10,
}

local sessions: { [number]: any } = {}     -- userId -> pending cook session
local lastAction: { [number]: number } = {}

local actionRemote: RemoteFunction
local eventRemote: RemoteEvent

-- ------------------------------------------------------------ helpers
local function now(): number
	return Workspace:GetServerTimeNow()
end

local function getRemote(name: string, className: string): Instance
	local folder = ReplicatedStorage:FindFirstChild("Remotes")
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = "Remotes"
		folder.Parent = ReplicatedStorage
	end
	local r = folder:FindFirstChild(name)
	if not r then
		r = Instance.new(className)
		r.Name = name
		r.Parent = folder
	end
	return r
end

local function economy(player: Player)
	return PigDataStore.Economy(player)
end

local function materialsOf(player: Player): { [string]: number }
	local e = economy(player)
	local m = e and e.Materials
	return if type(m) == "table" then m else {}
end

local function addMaterial(player: Player, id: string, qty: number): boolean
	local ok, res = pcall(InventoryService.AddMaterial, player, id, qty)
	return ok and res == true
end

local function removeMaterial(player: Player, id: string, qty: number): boolean
	local ok, res = pcall(InventoryService.RemoveMaterial, player, id, qty)
	return ok and res == true
end

local function rootOf(player: Player): BasePart?
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function ownFarmModel(player: Player): Model?
	if not (okFR and FarmRegistry) then return nil end
	for farmId = 1, 6 do
		local ok, rec = pcall(FarmRegistry.Get, farmId)
		if ok and rec and rec.OwnerUserId == player.UserId then
			return rec.FarmModel
		end
	end
	return nil
end

function Service.KitchenOf(farmModel: Instance?): Model?
	if not farmModel then return nil end
	local k = farmModel:FindFirstChild("FarmKitchen", true)
	return if k and k:IsA("Model") then k else nil
end

local function nearOwnKitchen(player: Player): (boolean, string?)
	local kitchen = Service.KitchenOf(ownFarmModel(player))
	if not kitchen then return false, "NoKitchen" end
	local pot = kitchen:FindFirstChild("Pot", true)
	local root = rootOf(player)
	if not root then return false, "NoCharacter" end
	if pot and pot:IsA("BasePart") and (pot.Position - root.Position).Magnitude > KITCHEN_RANGE then
		return false, "TooFar"
	end
	return true, nil
end

local function rateLimited(player: Player, gap: number): boolean
	local t = os.clock()
	if t - (lastAction[player.UserId] or 0) < gap then return true end
	lastAction[player.UserId] = t
	return false
end

local function cookableMaterials(player: Player)
	local mats = materialsOf(player)
	local out = {}
	for id, q in pairs(mats) do
		local spec = MaterialRegistry[id]
		if spec and (ForageConfig.Ingredients[id] or spec.Cooked or spec.FailedDish) and type(q) == "number" and q > 0 then
			out[id] = q
		end
	end
	return out
end

local function buildState(player: Player)
	local e = economy(player)
	local buy = {}
	for _, id in ipairs(RecipeConfig.BuyableBase) do
		local ing = ForageConfig.Ingredients[id]
		buy[id] = ing and ing.BuyPrice or 0
	end
	return {
		Materials = cookableMaterials(player),
		Coins = e and e.Coins or 0,
		BuyPrices = buy,
		CookedFoods = if e and type(e.CookedFoods) == "table" then table.clone(e.CookedFoods) else {},
		DiscoveredFavorites = if e and type(e.DiscoveredFavorites) == "table" then table.clone(e.DiscoveredFavorites) else {},
		Pending = sessions[player.UserId] and sessions[player.UserId].RecipeId or nil,
	}
end

-- ------------------------------------------------------------ minigame plan + scoring
local function makePlan(recipe)
	local tier = recipe.Tier
	local dHeat, dStir, dCatch = RecipeConfig.StageDurations(recipe)
	local h = MG.Heat[tier]
	local heat = {
		Duration = dHeat, Period = h.Period, ZoneWidth = h.ZoneWidth, Required = h.Required,
		ZoneCenter = rng:NextNumber(0.25, 0.75), Phase = rng:NextNumber(0, 1),
	}
	local s = MG.Stir[tier]
	local beats = {}
	local t = 0.7
	while t <= dStir - 0.25 do
		table.insert(beats, math.floor(t * 1000) / 1000)
		t += s.Interval
	end
	local stir = { Duration = dStir, Beats = beats, Tolerance = s.Tolerance, Interval = s.Interval }
	local c = MG.Catch[tier]
	local good = {}
	for id in pairs(recipe.Ingredients) do table.insert(good, id) end
	table.sort(good)
	local decoys = {}
	for _, id in ipairs(ForageConfig.IngredientOrder) do
		if not recipe.Ingredients[id] then table.insert(decoys, id) end
	end
	local items = {}
	local gi = rng:NextInteger(1, #good)
	local ct = 0.35
	while ct + c.Window <= dCatch + 0.05 do
		local isDecoy = rng:NextNumber() < c.Decoy and #decoys > 0
		local id
		if isDecoy then
			id = decoys[rng:NextInteger(1, #decoys)]
		else
			id = good[gi]
			gi = gi % #good + 1
		end
		table.insert(items, { Id = id, T = math.floor(ct * 1000) / 1000, Good = not isDecoy, Lane = rng:NextInteger(1, 3) })
		ct += c.Spawn
	end
	-- ต้องมีของดีอย่างน้อย 2 ชิ้นเสมอ
	local goodCount = 0
	for _, it in ipairs(items) do if it.Good then goodCount += 1 end end
	for i = 1, #items do
		if goodCount >= 2 then break end
		if not items[i].Good then
			items[i].Good = true
			items[i].Id = good[gi]; gi = gi % #good + 1
			goodCount += 1
		end
	end
	local catch = { Duration = dCatch, Items = items, Window = c.Window }
	return { Heat = heat, Stir = stir, Catch = catch, Lead = MG.StartLead, Tier = tier, CookTime = recipe.CookTime }
end

local function numList(v: any, maxN: number): { number }
	local out = {}
	if type(v) ~= "table" then return out end
	for i, x in ipairs(v) do
		if i > maxN then break end
		if type(x) == "number" and x == x then table.insert(out, x) end
	end
	table.sort(out)
	return out
end

local function clamp01(x: number): number
	return math.clamp(x, 0, 1)
end

local function scoreHeat(plan, taps: { number }): number
	local hits, misses, last = 0, 0, -1
	for _, t in ipairs(taps) do
		if t >= 0 and t <= plan.Duration + 0.1 and t - last >= 0.2 then
			last = t
			local x = RecipeConfig.NeedleAt(t, plan.Period, plan.Phase)
			if math.abs(x - plan.ZoneCenter) <= plan.ZoneWidth / 2 + 0.03 then
				hits += 1
			else
				misses += 1
			end
		end
	end
	return clamp01((math.min(hits, plan.Required) - MG.MissPenalty * misses) / plan.Required)
end

local function scoreStir(plan, taps: { number }): number
	local used = {}
	local hits, misses = 0, 0
	for _, t in ipairs(taps) do
		local best, bestD = nil, math.huge
		for i, b in ipairs(plan.Beats) do
			local d = math.abs(t - b)
			if not used[i] and d <= plan.Tolerance + 0.03 and d < bestD then best, bestD = i, d end
		end
		if best then used[best] = true; hits += 1 else misses += 1 end
	end
	local n = math.max(1, #plan.Beats)
	return clamp01((hits - MG.MissPenalty * misses) / n)
end

local function scoreCatch(plan, taps: any): number
	local goodTotal = 0
	for _, it in ipairs(plan.Items) do if it.Good then goodTotal += 1 end end
	local got, wrong, seen = 0, 0, {}
	if type(taps) == "table" then
		for i, tap in ipairs(taps) do
			if i > 80 then break end
			local idx = type(tap) == "table" and tonumber(tap[1]) or nil
			local t = type(tap) == "table" and tonumber(tap[2]) or nil
			local it = idx and plan.Items[idx]
			if it and t and not seen[idx] then
				seen[idx] = true
				local inWindow = t >= it.T - 0.05 and t <= it.T + plan.Window + 0.05
				if it.Good and inWindow then got += 1 else wrong += 1 end
			elseif idx then
				wrong += 1
			end
		end
	end
	return clamp01((got - MG.MissPenalty * wrong) / math.max(1, goodTotal))
end

-- ------------------------------------------------------------ cooking actions
local function grantResult(player: Player, session, passed: boolean)
	local recipe = RecipeConfig.Recipes[session.RecipeId]
	local itemId = if passed then recipe.Id else RecipeConfig.FailedIdForTier(recipe.Tier)
	local ok = addMaterial(player, itemId, 1)
	if passed and ok then
		local e = economy(player)
		if e then
			e.CookedFoods = if type(e.CookedFoods) == "table" then e.CookedFoods else {}
			e.CookedFoods[recipe.Id] = (tonumber(e.CookedFoods[recipe.Id]) or 0) + 1
		end
	end
	if not ok then warn("[CookingService] AddMaterial failed", itemId) end
	return itemId, ok
end

local function failPending(player: Player, reason: string)
	local s = sessions[player.UserId]
	if not s then return nil end
	sessions[player.UserId] = nil
	local itemId = grantResult(player, s, false)
	return { Passed = false, ItemId = itemId, Reason = reason }
end

local function doStartCook(player: Player, recipeId: unknown)
	if type(recipeId) ~= "string" then return false, "Invalid" end
	local recipe = RecipeConfig.Recipes[recipeId]
	if not recipe then return false, "Invalid" end
	if rateLimited(player, 0.5) then return false, "Cooldown" end
	local near, why = nearOwnKitchen(player)
	if not near then return false, why end
	if sessions[player.UserId] then failPending(player, "Restarted") end
	local mats = materialsOf(player)
	for id, need in pairs(recipe.Ingredients) do
		if (tonumber(mats[id]) or 0) < need then return false, "NotEnough" end
	end
	local removed = {}
	for id, need in pairs(recipe.Ingredients) do
		if removeMaterial(player, id, need) then
			removed[id] = need
		else
			for rid, q in pairs(removed) do addMaterial(player, rid, q) end -- คืนของถ้าหักไม่ครบ
			return false, "Failed"
		end
	end
	local plan = makePlan(recipe)
	local session = { Id = HttpService:GenerateGUID(false), RecipeId = recipe.Id, StartedAt = now(), Plan = plan }
	sessions[player.UserId] = session
	local delay = MG.SessionTimeout + recipe.CookTime
	task.delay(delay, function()
		if sessions[player.UserId] == session and player.Parent == Players then
			failPending(player, "Timeout")
		end
	end)
	return true, { SessionId = session.Id, RecipeId = recipe.Id, Plan = plan, Materials = cookableMaterials(player) }
end

local function doFinishCook(player: Player, sessionId: unknown, report: unknown)
	local s = sessions[player.UserId]
	if not s or s.Id ~= sessionId then return false, "NoSession" end
	local recipe = RecipeConfig.Recipes[s.RecipeId]
	local elapsed = now() - s.StartedAt
	local minTime = recipe.CookTime + MG.StartLead - MG.MinDurationSlack
	if elapsed < minTime then
		-- ส่งผลเร็วเกินจริง = โกง/บั๊ก -> นับเป็นทำพลาด
		local r = failPending(player, "TooFast")
		r.Materials = cookableMaterials(player)
		return true, r
	end
	sessions[player.UserId] = nil
	local rep = if type(report) == "table" then report else {}
	local plan = s.Plan
	local heat = scoreHeat(plan.Heat, numList(rep.Heat, plan.Heat.Required + 6))
	local stir = scoreStir(plan.Stir, numList(rep.Stir, #plan.Stir.Beats * 2 + 4))
	local catch = scoreCatch(plan.Catch, rep.Catch)
	local total = (heat + stir + catch) / 3
	local passed = total >= (MG.PassScore[recipe.Tier] or 0.6)
	local itemId = grantResult(player, s, passed)
	return true, {
		Passed = passed, ItemId = itemId, Score = math.floor(total * 100 + 0.5),
		Stages = { Heat = math.floor(heat * 100 + 0.5), Stir = math.floor(stir * 100 + 0.5), Catch = math.floor(catch * 100 + 0.5) },
		Materials = cookableMaterials(player),
	}
end

local function doCancel(player: Player, sessionId: unknown)
	local s = sessions[player.UserId]
	if not s or s.Id ~= sessionId then return false, "NoSession" end
	local r = failPending(player, "Cancelled")
	r.Materials = cookableMaterials(player)
	return true, r
end

local function doBuy(player: Player, id: unknown, qty: unknown)
	if type(id) ~= "string" or not table.find(RecipeConfig.BuyableBase, id) then return false, "Invalid" end
	local q = math.floor(tonumber(qty) or 0)
	if q <= 0 or q > RecipeConfig.MaxBuyPerRequest then return false, "Invalid" end
	if rateLimited(player, 0.3) then return false, "Cooldown" end
	local ing = ForageConfig.Ingredients[id]
	local price = (ing and ing.BuyPrice or 0) * q
	if price <= 0 then return false, "Invalid" end
	if not EconomyService.CanAfford(player, price) then return false, "NoCoins" end
	local ok = EconomyService.RemoveCoins(player, price)
	if not ok then return false, "NoCoins" end
	if not addMaterial(player, id, q) then
		EconomyService.AddCoins(player, price)
		return false, "Failed"
	end
	return true, { Id = id, Qty = q, Cost = price, Materials = cookableMaterials(player) }
end

local function doSellFailed(player: Player, id: unknown, qty: unknown)
	if type(id) ~= "string" then return false, "Invalid" end
	local f = RecipeConfig.FailedDishes[id]
	if not f then return false, "Invalid" end
	local q = math.floor(tonumber(qty) or 0)
	if q <= 0 or q > RecipeConfig.MaxSellPerRequest then return false, "Invalid" end
	if rateLimited(player, 0.3) then return false, "Cooldown" end
	if (tonumber(materialsOf(player)[id]) or 0) < q then return false, "NotEnough" end
	if not removeMaterial(player, id, q) then return false, "Failed" end
	local coins = f.SellPrice * q
	EconomyService.AddCoins(player, coins)
	return true, { Id = id, Qty = q, Coins = coins, Materials = cookableMaterials(player) }
end

-- ------------------------------------------------------------ feeding / bond
function Service.BondLevelFor(xp: number): number
	local lv = 1
	for i, need in ipairs(Service.Bond.Levels) do
		if xp >= need then lv = i end
	end
	return lv
end

-- ตัวคูณการโตจากอาหารทำเอง (PigProgression.Rate เรียกใช้)
function Service.GrowthMultiplier(data): number
	if type(data) ~= "table" then return 1 end
	local t = os.time()
	if type(data.FavBuffEnd) == "number" and data.FavBuffEnd > t then return Service.Bond.FavBuff.Mult end
	if type(data.NormalBuffEnd) == "number" and data.NormalBuffEnd > t then return Service.Bond.NormalBuff.Mult end
	return 1
end

local function publishBond(record, model: Model?)
	if not model then return end
	model:SetAttribute("BondLevel", record.BondLevel or 1)
	model:SetAttribute("BondXP", record.BondXP or 0)
	model:SetAttribute("FavBuffEnd", record.FavBuffEnd)
	model:SetAttribute("NormalBuffEnd", record.NormalBuffEnd)
end

local function doFeed(player: Player, pigId: unknown, dishId: unknown)
	if type(pigId) ~= "string" or type(dishId) ~= "string" then return false, "Invalid" end
	local spec = MaterialRegistry[dishId]
	if not spec or not spec.Cooked then return false, "Invalid" end
	if rateLimited(player, 0.4) then return false, "Cooldown" end
	local record = PigDataStore.Get(player, pigId)
	if type(record) ~= "table" then return false, "NoPig" end
	if record.InStorage == true or record.State == "Expedition" or record.ExpeditionId then return false, "PigAway" end
	if (tonumber(materialsOf(player)[dishId]) or 0) < 1 then return false, "NotEnough" end
	if not removeMaterial(player, dishId, 1) then return false, "Failed" end

	local B = Service.Bond
	local t = os.time()
	local species = record.Species
	local rarity = record.Rarity or "Common"
	local fav = RecipeConfig.FavoriteFor(species, rarity)
	local isFav = dishId == fav
	local xp = math.max(0, math.floor(tonumber(record.BondXP) or 0))
	local oldLv = Service.BondLevelFor(xp)

	-- บัฟโต: กินซ้ำ = รีเซ็ตเวลา ไม่ซ้อน
	if isFav then
		record.FavBuffEnd = t + (if oldLv >= 4 then B.FavBuff.DurationLv4 else B.FavBuff.Duration)
	else
		record.NormalBuffEnd = t + B.NormalBuff.Duration
	end

	-- Bond XP (คูลดาวน์ต่อหมู)
	local gained = 0
	local lastFeed = tonumber(record.LastBondFeedTime) or 0
	if t - lastFeed >= B.Cooldown then
		gained = if isFav then B.XPFavorite else B.XPNormal
		xp = math.min(xp + gained, B.Levels[#B.Levels])
		record.LastBondFeedTime = t
	end
	record.BondXP = xp
	record.BondLevel = Service.BondLevelFor(xp)

	-- เหรียญ: ของโปรด = Base x rarity (Lv3+ +25%) + ของโปรดครั้งแรกของสายพันธุ์
	local coins, firstBonus = 0, 0
	if isFav then
		coins = math.floor(B.FavCoinBase * (B.RarityMult[rarity] or 1) * (if record.BondLevel >= 3 then 1 + B.FavCoinLv3Bonus else 1))
		local e = economy(player)
		if e and type(species) == "string" then
			e.DiscoveredFavorites = if type(e.DiscoveredFavorites) == "table" then e.DiscoveredFavorites else {}
			if not e.DiscoveredFavorites[species] then
				e.DiscoveredFavorites[species] = true
				firstBonus = B.FirstFavoriteCoins[rarity] or B.FirstFavoriteCoins.Common
			end
		end
		if coins + firstBonus > 0 then EconomyService.AddCoins(player, coins + firstBonus) end
	end

	local model = okPS and PigService and PigService.GetActiveModel and PigService.GetActiveModel(pigId) or nil
	publishBond(record, model)
	if okProg and Progression and model then pcall(Progression.Publish, record, model) end

	local payload = {
		PigId = pigId, DishId = dishId, Favorite = isFav, Coins = coins, FirstDiscovery = firstBonus > 0,
		FirstBonus = firstBonus, BondXP = xp, BondGained = gained, BondLevel = record.BondLevel,
		LevelUp = record.BondLevel > oldLv, OwnerUserId = player.UserId,
		BuffEnd = if isFav then record.FavBuffEnd else record.NormalBuffEnd,
	}
	eventRemote:FireAllClients("Fed", payload)
	payload.Materials = cookableMaterials(player)
	return true, payload
end

local function doPigs(player: Player)
	local list = {}
	local e = economy(player)
	local disc = if e and type(e.DiscoveredFavorites) == "table" then e.DiscoveredFavorites else {}
	local t = os.time()
	for id, rec in pairs(PigDataStore.List(player) or {}) do
		if type(rec) == "table" and rec.InStorage ~= true then
			local species = rec.Species
			local fav = RecipeConfig.FavoriteFor(species, rec.Rarity)
			table.insert(list, {
				Id = id, Name = rec.Name, BreedId = rec.BreedId, Species = species, Rarity = rec.Rarity, Stage = rec.Stage,
				Away = rec.ExpeditionId ~= nil or rec.State == "Expedition",
				BondXP = tonumber(rec.BondXP) or 0, BondLevel = Service.BondLevelFor(tonumber(rec.BondXP) or 0),
				Favorite = if disc[species] then fav else nil,
				BuffLeft = math.max(0, (tonumber(rec.FavBuffEnd) or 0) - t, (tonumber(rec.NormalBuffEnd) or 0) - t),
				FavBuff = (tonumber(rec.FavBuffEnd) or 0) > t,
				CooldownLeft = math.max(0, (tonumber(rec.LastBondFeedTime) or 0) + Service.Bond.Cooldown - t),
			})
		end
	end
	table.sort(list, function(a, b) return tostring(a.Name) < tostring(b.Name) end)
	return true, { Pigs = list }
end

-- ------------------------------------------------------------ start
function Service.GetState(player: Player)
	return buildState(player)
end

function Service.Start()
	if started then return end
	started = true
	actionRemote = getRemote("CookingAction", "RemoteFunction") :: RemoteFunction
	eventRemote = getRemote("CookingEvent", "RemoteEvent") :: RemoteEvent
	-- ครัวถูกสร้างไว้ใน place แล้ว ถ้าฟาร์มไหนไม่มี (เช่น ฟาร์มสร้างใหม่) ให้สร้างตอนเริ่มเซิร์ฟ
	local world = script.Parent.Parent:FindFirstChild("World")
	local builder = world and world:FindFirstChild("BuildFarmKitchens")
	if builder then
		local okB, B = pcall(require, builder)
		if okB and B and B.EnsureAll then pcall(B.EnsureAll) end
	end

	actionRemote.OnServerInvoke = function(player: Player, action: unknown, a1: unknown, a2: unknown)
		if type(action) ~= "string" then return false, "Invalid" end
		if not economy(player) then return false, "Loading" end
		local ok, r1, r2 = pcall(function()
			if action == "GetState" then return true, buildState(player)
			elseif action == "StartCook" then return doStartCook(player, a1)
			elseif action == "FinishCook" then return doFinishCook(player, a1, a2)
			elseif action == "Cancel" then return doCancel(player, a1)
			elseif action == "Buy" then return doBuy(player, a1, a2)
			elseif action == "SellFailed" then return doSellFailed(player, a1, a2)
			elseif action == "Feed" then return doFeed(player, a1, a2)
			elseif action == "Pigs" then return doPigs(player)
			end
			return false, "Invalid"
		end)
		if not ok then
			warn("[CookingService]", action, r1)
			return false, "Error"
		end
		return r1, r2
	end

	Players.PlayerRemoving:Connect(function(player)
		-- ออกเกมกลางมินิเกม = ทำพลาด (ได้อาหารเสีย ถ้า Economy ยังเปิดอยู่)
		if sessions[player.UserId] then pcall(failPending, player, "Left") end
		sessions[player.UserId] = nil
		lastAction[player.UserId] = nil
	end)
end

return Service
