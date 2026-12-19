--!nonstrict
--[[ [Forage 2026-12-19] FORAGING SERVICE   (Studio path: ServerScriptService.Services.ForagingService)
  ก้อนที่ 1: หาของป่า + วาร์ปโซน + ร้านรับซื้อของป่า + Hot Item

  - จุดเก็บ: CollectionService tag "ForageNode" (Model/BasePart) + Attributes NodeType, Cooldown, NodeId, ZoneId
    ProximityPrompt ถูกสร้างที่นี่. คูลดาวน์แยกต่อผู้เล่น (server จำ), client ของคนที่เก็บซ่อนจุดนั้นเอง
  - วัตถุดิบเข้า Economy.Materials ผ่าน InventoryService.AddMaterial (กระเป๋าแท็บ "วัตถุดิบ" เดิม)
  - หมูติดตาม: เลือกหมูโตเต็มวัย 1 ตัวพาไปโซน (โมเดลจำลองเดินตาม, หมูตัวจริงยังอยู่ในฟาร์ม)
      -> player attribute HasCompanionPig = true, โอกาส +1 ชิ้น 20%
  - จุดวิบวับ: ทุก 5–10 นาที สุ่ม 2–3 จุด (ทั้งเซิร์ฟ) คนแรกที่เก็บได้ x3 หรือการันตีของแรร์ประจำโซน
  - วาร์ป: "Warp"(zoneId) / "Return" -> client เล่นคัตซีนบิน, server ย้ายตัวหลัง TeleportDelay
  - ร้านรับซื้อ: "Sell"(id, qty) / "SellAll" ราคาตาม ForageConfig.SellPrice (Hot Item ประจำชั่วโมง)

  Remotes (ReplicatedStorage.Remotes):
    ForageAction (RemoteFunction): "GetState" | "Warp"(zoneId, companionPigId?) | "Return" | "Sell"(id, qty) | "SellAll"
    ForageEvent  (RemoteEvent, server->client): "Collected", "Sparkle", "SparkleGone", "Warped", "Hot"
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared.Config.ForageConfig)
local MaterialRegistry = require(Shared.Config.MaterialRegistry)
local BreedRegistry = require(Shared.Config.PigBreedRegistry)
local PigDataStore = require(script.Parent.Parent.Data.PigDataStore)
local EconomyService = require(script.Parent.EconomyService)
local InventoryService = require(script.Parent.InventoryService)

local okFL, FarmLevelService = pcall(require, script.Parent.FarmLevelService)
local okPS, PigService = pcall(require, script.Parent.PigService)
local okFR, FarmRegistry = pcall(require, script.Parent.FarmRegistry)

local Service = {}
local started = false
local rng = Random.new()

local nodesById: { [string]: Instance } = {}
local cooldowns: { [number]: { [string]: number } } = {}   -- userId -> nodeId -> readyAt (server time)
local lastCollect: { [number]: number } = {}
local lastWarp: { [number]: number } = {}
local lastSell: { [number]: number } = {}
local sparkles: { [string]: number } = {}                   -- nodeId -> expiresAt
local companions: { [number]: { Model: Model, PigId: string, Conn: RBXScriptConnection? } } = {}

local actionRemote: RemoteFunction
local eventRemote: RemoteEvent

-- ------------------------------------------------------------ helpers
local function now(): number
	return Workspace:GetServerTimeNow()
end

local function hourKey(): number
	return math.floor(os.time() / Config.Shop.HotPeriod)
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

local function nodePart(node: Instance): BasePart?
	if node:IsA("Model") then
		return node.PrimaryPart or node:FindFirstChildWhichIsA("BasePart", true)
	elseif node:IsA("BasePart") then
		return node
	end
	return nil
end

local function rootOf(player: Player): BasePart?
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function farmLevel(player: Player): number
	return tonumber(player:GetAttribute("FarmExpLevel")) or 1
end

local function zoneUnlocked(player: Player, zone: any): boolean
	return farmLevel(player) >= (zone.UnlockFarmLevel or 1)
end

local function materialsOf(player: Player): { [string]: number }
	local econ = PigDataStore.Economy(player)
	local mats = econ and econ.Materials
	return if type(mats) == "table" then mats else {}
end

-- ลบวัตถุดิบ: ใช้ InventoryService.RemoveMaterial ถ้ามี ไม่งั้นแก้ Economy.Materials ตรง ๆ แล้ว sync
local function removeMaterial(player: Player, id: string, qty: number): boolean
	local inv = InventoryService :: any
	if type(inv.RemoveMaterial) == "function" then
		local ok, res = pcall(inv.RemoveMaterial, player, id, qty)
		return ok and res ~= false
	end
	local econ = PigDataStore.Economy(player)
	if not econ or type(econ.Materials) ~= "table" then return false end
	local have = tonumber(econ.Materials[id]) or 0
	if have < qty then return false end
	local left = have - qty
	econ.Materials[id] = if left > 0 then left else nil
	for _, fnName in ipairs({ "Sync", "SyncPlayer", "PushSnapshot", "Publish" }) do
		if type(inv[fnName]) == "function" then
			pcall(inv[fnName], player)
			break
		end
	end
	return true
end

local function addExp(player: Player, amount: number)
	if okFL and FarmLevelService and FarmLevelService.AddExp then
		pcall(FarmLevelService.AddExp, player, amount, "Forage")
	end
end

local function zoneSpawnCFrame(zoneId: string): CFrame?
	local world = Workspace:FindFirstChild("World")
	local folder = world and world:FindFirstChild(Config.WorldFolderName)
	local zoneModel = folder and folder:FindFirstChild(zoneId)
	local spawn = zoneModel and zoneModel:FindFirstChild("WarpArrival", true)
	if spawn and spawn:IsA("BasePart") then return spawn.CFrame end
	local zone = Config.ZonesById[zoneId]
	return zone and CFrame.new(zone.Center + Vector3.new(0, 6, 0)) or nil
end

local function homeCFrame(player: Player): CFrame?
	-- กลับหน้าหม้อทำอาหาร (ก้อนที่ 2) ถ้ามี KitchenReturnPoint ในฟาร์ม ไม่งั้นจุดเกิดฟาร์ม
	if okFR and FarmRegistry then
		for farmId = 1, 6 do
			local ok, rec = pcall(FarmRegistry.Get, farmId)
			if ok and rec and rec.OwnerUserId == player.UserId then
				local farmModel = rec.Model or rec.Farm
				local kitchen = farmModel and typeof(farmModel) == "Instance" and farmModel:FindFirstChild("KitchenReturnPoint", true)
				if kitchen and kitchen:IsA("BasePart") then return kitchen.CFrame end
				if rec.SpawnPoint then return rec.SpawnPoint.CFrame end
			end
		end
	end
	local spawnLoc = Workspace:FindFirstChildWhichIsA("SpawnLocation", true)
	return spawnLoc and spawnLoc.CFrame or nil
end

local function teleport(player: Player, cf: CFrame)
	local char = player.Character
	if not char or not char.PrimaryPart then return end
	local hum = char:FindFirstChildOfClass("Humanoid")
	local seat = hum and hum.SeatPart
	if hum then hum.Sit = false end
	if seat then
		local weld = seat:FindFirstChild("SeatWeld")
		if weld then weld:Destroy() end
		task.wait(0.25)
		if char.Parent == nil or not char.PrimaryPart then return end
	end
	pcall(function() player:RequestStreamAroundAsync(cf.Position, 4) end)
	char:PivotTo(cf + Vector3.new(0, 4, 0))
end

-- ------------------------------------------------------------ loot
local function rollLoot(nodeType: string, hasCompanion: boolean, sparkle: boolean): (string?, number, boolean)
	local list = Config.LootTables[nodeType]
	if not list then return nil, 0, false end
	if sparkle and rng:NextNumber() < Config.Sparkle.GuaranteeRareChance then
		for _, e in ipairs(list) do
			local ing = Config.Ingredients[e.Id]
			if ing and ing.Rare then return e.Id, 1, true end
		end
	end
	local total = 0
	for _, e in ipairs(list) do total += e.Weight end
	local roll = rng:NextNumber() * total
	for _, e in ipairs(list) do
		roll -= e.Weight
		if roll <= 0 then
			local amount = rng:NextInteger(e.Min, e.Max)
			local bonus = false
			if hasCompanion and rng:NextNumber() < Config.CompanionBonusChance then
				amount += 1
				bonus = true
			end
			if sparkle then amount *= Config.Sparkle.Multiplier end
			return e.Id, amount, bonus
		end
	end
	return nil, 0, false
end

-- ------------------------------------------------------------ nodes
local function onCollect(player: Player, node: Instance)
	local nodeId = node:GetAttribute("NodeId")
	if type(nodeId) ~= "string" then return end
	local zone = Config.ZonesById[node:GetAttribute("ZoneId") or ""]
	if zone and not zoneUnlocked(player, zone) then return end

	local part = nodePart(node)
	local root = rootOf(player)
	if not part or not root or (root.Position - part.Position).Magnitude > Config.CollectMaxDistance + 6 then return end

	local uid = player.UserId
	local t = now()
	if t - (lastCollect[uid] or 0) < Config.CollectRateLimit then return end
	cooldowns[uid] = cooldowns[uid] or {}
	if t < (cooldowns[uid][nodeId] or 0) then return end

	local nodeType = node:GetAttribute("NodeType") or "BerryBush"
	local cd = tonumber(node:GetAttribute("Cooldown")) or (zone and zone.Cooldown) or 60
	local isSparkle = (sparkles[nodeId] or 0) > t
	local hasCompanion = player:GetAttribute("HasCompanionPig") == true
	local itemId, amount, bonus = rollLoot(nodeType, hasCompanion, isSparkle)
	if not itemId or amount <= 0 or not MaterialRegistry[itemId] then return end

	local ok, added = pcall(InventoryService.AddMaterial, player, itemId, amount)
	if not ok or added == false then
		warn("[ForagingService] AddMaterial failed", itemId, amount, added)
		return
	end
	lastCollect[uid] = t
	cooldowns[uid][nodeId] = t + cd
	if isSparkle then
		sparkles[nodeId] = nil
		node:SetAttribute("Sparkling", false)
		eventRemote:FireAllClients("SparkleGone", nodeId)
	end
	addExp(player, if isSparkle then 6 else 2)
	eventRemote:FireClient(player, "Collected", {
		NodeId = nodeId, ReadyAt = t + cd, ItemId = itemId, Amount = amount,
		CompanionBonus = bonus, Sparkle = isSparkle,
	})
end

local function setupNode(node: Instance)
	local part = nodePart(node)
	if not part then return end
	local nodeId = node:GetAttribute("NodeId")
	if type(nodeId) ~= "string" or nodeId == "" then
		nodeId = node:GetFullName()
		node:SetAttribute("NodeId", nodeId)
	end
	nodesById[nodeId :: string] = node
	local nodeType = node:GetAttribute("NodeType") or "BerryBush"
	local names = Config.NodeNames[nodeType]

	local prompt = part:FindFirstChild("ForagePrompt") :: ProximityPrompt?
	if not prompt then
		local p = Instance.new("ProximityPrompt")
		p.Name = "ForagePrompt"
		p.Parent = part
		prompt = p
	end
	local pr = prompt :: ProximityPrompt
	pr.ActionText = "เก็บวัตถุดิบ"
	pr.ObjectText = names and names.TH or node.Name
	pr.HoldDuration = Config.CollectHoldSeconds
	pr.MaxActivationDistance = Config.CollectMaxDistance
	pr.RequiresLineOfSight = false
	pr.KeyboardKeyCode = Enum.KeyCode.E
	pr:SetAttribute("ForageNodeId", nodeId)
	pr.Triggered:Connect(function(player)
		onCollect(player, node)
	end)
end

-- ------------------------------------------------------------ sparkle
local function sparkleLoop()
	while true do
		task.wait(rng:NextInteger(Config.Sparkle.IntervalMin, Config.Sparkle.IntervalMax))
		local t = now()
		local ids = {}
		for id in pairs(nodesById) do
			if (sparkles[id] or 0) <= t then table.insert(ids, id) end
		end
		local picks = {}
		local count = math.min(#ids, rng:NextInteger(Config.Sparkle.CountMin, Config.Sparkle.CountMax))
		for _ = 1, count do
			local i = rng:NextInteger(1, #ids)
			local id = table.remove(ids, i)
			sparkles[id] = t + Config.Sparkle.LifeSeconds
			local node = nodesById[id]
			if node then node:SetAttribute("Sparkling", true) end
			table.insert(picks, id)
		end
		if #picks > 0 then
			eventRemote:FireAllClients("Sparkle", { NodeIds = picks, ExpiresAt = t + Config.Sparkle.LifeSeconds })
			task.delay(Config.Sparkle.LifeSeconds, function()
				for _, id in ipairs(picks) do
					if sparkles[id] and sparkles[id] <= now() + 0.5 then
						sparkles[id] = nil
						local node = nodesById[id]
						if node then node:SetAttribute("Sparkling", false) end
						eventRemote:FireAllClients("SparkleGone", id)
					end
				end
			end)
		end
	end
end

-- ------------------------------------------------------------ companion pig
local function eligiblePigs(player: Player): { any }
	local out = {}
	local records = PigDataStore.List(player)
	if not records then return out end
	for id, pig in records do
		if type(pig) == "table" and not pig.InStorage and not (pig.ExpeditionId or pig.State == "Expedition") then
			local stage = (pig.GrowthState and pig.GrowthState.Stage) or pig.Stage or "Baby"
			if stage == "Adult" then
				local breed = BreedRegistry.ById[pig.BreedId or "C001"]
				table.insert(out, {
					Id = id, Name = pig.Name or (breed and breed.Name) or id,
					BreedId = pig.BreedId, Rarity = breed and breed.Rarity or "Common",
					BreedTH = breed and (breed.TH or breed.NameTH) or nil, BreedEN = breed and breed.Name or nil,
				})
			end
		end
	end
	table.sort(out, function(a, b) return tostring(a.Name) < tostring(b.Name) end)
	return out
end

local function clearCompanion(player: Player)
	local c = companions[player.UserId]
	if c then
		if c.Conn then c.Conn:Disconnect() end
		if c.Model then c.Model:Destroy() end
		companions[player.UserId] = nil
	end
	player:SetAttribute("HasCompanionPig", false)
	player:SetAttribute("CompanionPigId", nil)
end

local function spawnCompanion(player: Player, pigId: string): boolean
	clearCompanion(player)
	if not (okPS and PigService and PigService.GetActiveModel) then return false end
	local records = PigDataStore.List(player)
	local pig = records and records[pigId]
	if type(pig) ~= "table" then return false end
	local ok, source = pcall(PigService.GetActiveModel, pigId)
	if not ok or not source or not source:IsA("Model") then return false end

	local archivable = source.Archivable
	source.Archivable = true
	local clone = source:Clone()
	source.Archivable = archivable
	if not clone then return false end
	for _, tag in ipairs(CollectionService:GetTags(clone)) do CollectionService:RemoveTag(clone, tag) end
	for _, d in ipairs(clone:GetDescendants()) do
		for _, tag in ipairs(CollectionService:GetTags(d)) do CollectionService:RemoveTag(d, tag) end
		if d:IsA("Script") or d:IsA("LocalScript") or d:IsA("ProximityPrompt") or d:IsA("ClickDetector") then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.Anchored = true
			d.CanCollide = false
			d.CanTouch = false
			d.CanQuery = false
			d.Massless = true
		end
	end
	for name in pairs(clone:GetAttributes()) do clone:SetAttribute(name, nil) end
	clone.Name = "ForageCompanion_" .. player.UserId
	clone:SetAttribute("ForageCompanionOf", player.UserId)

	local world = Workspace:FindFirstChild("World")
	local folder = world and world:FindFirstChild(Config.WorldFolderName)
	clone.Parent = folder or Workspace

	local bbCf, bbSize = clone:GetBoundingBox()
	local pivotAboveBottom = clone:GetPivot().Position.Y - (bbCf.Position.Y - bbSize.Y / 2)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude

	local current: CFrame? = nil
	local conn = RunService.Heartbeat:Connect(function(dt)
		local root = rootOf(player)
		if not root or not clone.Parent then return end
		local behind = root.CFrame * CFrame.new(3.5, 0, 6)
		params.FilterDescendantsInstances = { player.Character :: Instance, clone }
		local hit = Workspace:Raycast(behind.Position + Vector3.new(0, 6, 0), Vector3.new(0, -40, 0), params)
		local groundY = if hit then hit.Position.Y else root.Position.Y - 3
		local target = Vector3.new(behind.Position.X, groundY + pivotAboveBottom, behind.Position.Z)
		local look = root.Position - target
		look = Vector3.new(look.X, 0, look.Z)
		local goal = if look.Magnitude > 0.5 then CFrame.lookAt(target, target + look.Unit) else CFrame.new(target) * (current or clone:GetPivot()).Rotation
		if not current or (current.Position - goal.Position).Magnitude > 60 then
			current = goal
		else
			current = (current :: CFrame):Lerp(goal, math.clamp(dt * 6, 0, 1))
		end
		clone:PivotTo(current :: CFrame)
	end)
	companions[player.UserId] = { Model = clone, PigId = pigId, Conn = conn }
	player:SetAttribute("HasCompanionPig", true)
	player:SetAttribute("CompanionPigId", pigId)
	return true
end

-- ------------------------------------------------------------ actions
local function hotInfo()
	local hk = hourKey()
	local id, mult = Config.HotFor(hk)
	return { Id = id, Mult = mult, EndsAt = (hk + 1) * Config.Shop.HotPeriod, HourKey = hk }
end

local function buildState(player: Player)
	local uid = player.UserId
	local t = now()
	local cd = {}
	for id, readyAt in pairs(cooldowns[uid] or {}) do
		if readyAt > t then cd[id] = readyAt end
	end
	local sp = {}
	for id, exp in pairs(sparkles) do
		if exp > t then sp[id] = exp end
	end
	local zones = {}
	for _, z in ipairs(Config.Zones) do
		zones[z.Id] = { Unlocked = zoneUnlocked(player, z), UnlockFarmLevel = z.UnlockFarmLevel }
	end
	local hk = hourKey()
	local prices = {}
	for id in pairs(Config.Ingredients) do prices[id] = Config.SellPrice(id, hk) end
	local mats = {}
	for id, q in pairs(materialsOf(player)) do
		if Config.Ingredients[id] then mats[id] = q end
	end
	return {
		ServerTime = t, Cooldowns = cd, Sparkles = sp, Zones = zones, Hot = hotInfo(), Prices = prices,
		Materials = mats, InZone = player:GetAttribute("ForageZone"), FarmLevel = farmLevel(player),
		CompanionPigId = player:GetAttribute("CompanionPigId"), Pigs = eligiblePigs(player),
	}
end

local function doWarp(player: Player, zoneId: unknown, companionPigId: unknown): (boolean, any)
	if type(zoneId) ~= "string" then return false, "Invalid" end
	local zone = Config.ZonesById[zoneId]
	if not zone then return false, "Invalid" end
	if not zoneUnlocked(player, zone) then return false, "Locked" end
	local t = now()
	if t - (lastWarp[player.UserId] or 0) < Config.Warp.Cooldown then return false, "Cooldown" end
	if not rootOf(player) then return false, "NoCharacter" end
	local cf = zoneSpawnCFrame(zoneId)
	if not cf then return false, "Unavailable" end
	lastWarp[player.UserId] = t
	task.delay(Config.Warp.TeleportDelay, function()
		if player.Parent ~= Players then return end
		teleport(player, cf)
		player:SetAttribute("ForageZone", zoneId)
		if type(companionPigId) == "string" and companionPigId ~= "" then
			spawnCompanion(player, companionPigId)
		elseif companionPigId == false then
			clearCompanion(player)
		elseif player:GetAttribute("CompanionPigId") then
			-- พาหมูตัวเดิมต่อไปยังโซนใหม่ (โมเดลเดินตามอยู่แล้ว)
		end
		eventRemote:FireClient(player, "Warped", { ZoneId = zoneId })
	end)
	return true, { ZoneId = zoneId, Delay = Config.Warp.TeleportDelay }
end

local function doReturn(player: Player): (boolean, any)
	local t = now()
	if t - (lastWarp[player.UserId] or 0) < Config.Warp.Cooldown then return false, "Cooldown" end
	if not rootOf(player) then return false, "NoCharacter" end
	local cf = homeCFrame(player)
	if not cf then return false, "Unavailable" end
	lastWarp[player.UserId] = t
	task.delay(Config.Warp.TeleportDelay, function()
		if player.Parent ~= Players then return end
		teleport(player, cf)
		player:SetAttribute("ForageZone", nil)
		clearCompanion(player)
		eventRemote:FireClient(player, "Warped", { ZoneId = nil })
	end)
	return true, { Delay = Config.Warp.TeleportDelay }
end

local function doSell(player: Player, id: unknown, qty: unknown): (boolean, any)
	if type(id) ~= "string" or not Config.Ingredients[id] then return false, "Invalid" end
	local q = math.floor(tonumber(qty) or 0)
	if q <= 0 or q > Config.Shop.MaxSellPerRequest then return false, "Invalid" end
	local t = now()
	if t - (lastSell[player.UserId] or 0) < Config.Shop.SellRateLimit then return false, "Cooldown" end
	local have = tonumber(materialsOf(player)[id]) or 0
	if have < q then return false, "NotEnough" end
	local price = Config.SellPrice(id, hourKey())
	if not removeMaterial(player, id, q) then return false, "Failed" end
	lastSell[player.UserId] = t
	local coins = price * q
	EconomyService.AddCoins(player, coins)
	return true, { Id = id, Qty = q, Coins = coins, Price = price, Materials = buildState(player).Materials }
end

local function doSellAll(player: Player): (boolean, any)
	local t = now()
	if t - (lastSell[player.UserId] or 0) < Config.Shop.SellRateLimit then return false, "Cooldown" end
	local hk = hourKey()
	local total, count = 0, 0
	local snapshot = table.clone(materialsOf(player))
	for id, q in pairs(snapshot) do
		local ing = Config.Ingredients[id]
		-- ขายเฉพาะของป่า (ไม่ขายแป้ง/นมที่ซื้อจากร้าน)
		if ing and ing.Source == "Forage" and type(q) == "number" and q > 0 then
			if removeMaterial(player, id, q) then
				total += Config.SellPrice(id, hk) * q
				count += q
			end
		end
	end
	lastSell[player.UserId] = t
	if total <= 0 then return false, "Empty" end
	EconomyService.AddCoins(player, total)
	return true, { Coins = total, Count = count, Materials = buildState(player).Materials }
end

-- ------------------------------------------------------------ start
function Service.GetState(player: Player)
	return buildState(player)
end
Service.ClearCompanion = clearCompanion

function Service.Start()
	if started then return end
	started = true
	actionRemote = getRemote("ForageAction", "RemoteFunction") :: RemoteFunction
	eventRemote = getRemote("ForageEvent", "RemoteEvent") :: RemoteEvent

	actionRemote.OnServerInvoke = function(player: Player, action: unknown, a: unknown, b: unknown)
		local ok, r1, r2 = pcall(function()
			if action == "GetState" then return true, buildState(player)
			elseif action == "Warp" then return doWarp(player, a, b)
			elseif action == "Return" then return doReturn(player)
			elseif action == "Sell" then return doSell(player, a, b)
			elseif action == "SellAll" then return doSellAll(player)
			end
			return false, "Invalid"
		end)
		if not ok then
			warn("[ForagingService]", action, r1)
			return false, "Error"
		end
		return r1, r2
	end

	for _, node in ipairs(CollectionService:GetTagged(Config.NodeTag)) do setupNode(node) end
	CollectionService:GetInstanceAddedSignal(Config.NodeTag):Connect(setupNode)
	CollectionService:GetInstanceRemovedSignal(Config.NodeTag):Connect(function(node)
		local id = node:GetAttribute("NodeId")
		if type(id) == "string" and nodesById[id] == node then nodesById[id] = nil end
	end)

	local function watch(player: Player)
		player.CharacterAdded:Connect(function()
			-- ตาย/เกิดใหม่ = กลับฟาร์มแล้ว
			player:SetAttribute("ForageZone", nil)
			clearCompanion(player)
		end)
	end
	for _, p in ipairs(Players:GetPlayers()) do watch(p) end
	Players.PlayerAdded:Connect(watch)
	Players.PlayerRemoving:Connect(function(player)
		clearCompanion(player)
		local uid = player.UserId
		cooldowns[uid] = nil
		lastCollect[uid] = nil
		lastWarp[uid] = nil
		lastSell[uid] = nil
	end)

	-- ออกนอกเกาะ (ตกเกาะ/เดินไปไกล) = เคลียร์สถานะโซน
	task.spawn(function()
		while true do
			task.wait(2)
			for _, p in ipairs(Players:GetPlayers()) do
				local zid = p:GetAttribute("ForageZone")
				local zone = type(zid) == "string" and Config.ZonesById[zid]
				local root = rootOf(p)
				if zone and root and (root.Position - zone.Center).Magnitude > Config.IslandRadius * 2.2 then
					p:SetAttribute("ForageZone", nil)
					clearCompanion(p)
				end
			end
		end
	end)

	-- Hot Item เปลี่ยนต้นชั่วโมง -> แจ้งทุกคน
	task.spawn(function()
		while true do
			local info = hotInfo()
			task.wait(math.max(1, info.EndsAt - os.time()) + 0.5)
			eventRemote:FireAllClients("Hot", hotInfo())
		end
	end)

	task.spawn(sparkleLoop)
end

return Service
