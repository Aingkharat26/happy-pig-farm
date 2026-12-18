--[[
    ChristmasEventServer (Script, ServerScriptService) — Santa sleigh event, server side. 2026-12-13

    Phases: Waiting -> Warning (last 60 s before a start) -> Active (default 180 s) -> Cleanup (60 s) -> Waiting
    Cleanup: uncollected drops can still be picked up for 60 s after the event ends (timeout or admin stop),
    then every remaining drop is removed. A new round that starts earlier clears them at its own start.
    Drop area: Workspace.EventSpawnZone (attributes Radius, MaxGroundY). 2026-12-14: zone/MaxGroundY moved with
    the raised+rotated CommunityPlaza (ground 3.5 -> 10.77); with the old MaxGroundY=6 every spot was "too high".
    Automatic start every 30 minutes, aligned to workspace:GetServerTimeNow() (xx:00 and xx:30 UTC).
    Admin start/stop: ServerScriptService.Services.SantaEventControl (/santaevent, admin panel F2) fires
    ServerStorage.SantaEventSignals.StartRequested(duration, by) / StopRequested(reason); the scheduled start
    also goes through SantaEventControl.StartNow, so the SantaEvent_* attributes have one owner.

    Replicated state (ReplicatedStorage attributes):
      SantaEvent_Active / _StartedAt / _EndsAt / _NextStart / _StartedBy  (SantaEventControl)
      SantaEvent_State        : "Waiting" | "Warning" | "Active" | "Cleanup"
      SantaEvent_PhaseEndsAt  : number (server time)
      SantaEvent_EventStartsAt: number (start of the current/last flight, for the sleigh path)
      SantaEvent_EventId      : number
    Remotes (ReplicatedStorage.Remotes):
      EventStateChanged:FireAllClients(state, {eventStartsAt, phaseEndsAt, quota, eventId, nextStart})
      ItemCollectedVFX:FireClient(player, position, reward)
    Reward: CandyCanes, saved in player data via EconomyService.AddCandyCanes (PigDataStore Economy.CandyCanes).
    script.RewardGranted:Fire(player, amount) after paying.
    Player list: leaderstats.Money mirrors the player attribute Coins (set by PigDataStore/EconomyService; read-only
    mirror, never written back). [LeaderstatsMoney 2026-12-14] replaced the old leaderstats.CandyCanes column;
    candy canes still live in the player attribute CandyCanes (HUD / Candy Cane shop read that).
]]

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")

local SantaEventControl = require(ServerScriptService.Services.SantaEventControl)
local EconomyService = require(ServerScriptService.Services.EconomyService)
local PigDataStore = require(ServerScriptService.Data.PigDataStore) -- [EconomyBalance 2026-12-13] โควตาต่อรอบเซฟลงข้อมูลผู้เล่น

local CONFIG = {
	Period = 30 * 60,
	WarningTime = 60,
	ActiveTime = 180,
	CleanupTime = 60, -- [SantaDropFix 2026-12-14] owner: remove leftover boxes 1 minute after the event ends
	SpawnInterval = 2.5,
	MaxItems = 80,
	Quota = 20,
	ClaimDistance = 15,
	MinNormalY = 0.55,
	SpawnTries = 10,
	BeamHeight = 45,
}

local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local StateRemote = Remotes:WaitForChild("EventStateChanged") :: RemoteEvent
local VFXRemote = Remotes:WaitForChild("ItemCollectedVFX") :: RemoteEvent
local DropTemplates = ReplicatedStorage:WaitForChild("EventAssets"):WaitForChild("DropItems")
local Zone = Workspace:WaitForChild("EventSpawnZone") :: BasePart

local RewardGranted = script:FindFirstChild("RewardGranted") :: BindableEvent?
if not RewardGranted then
	local b = Instance.new("BindableEvent")
	b.Name = "RewardGranted"
	b.Parent = script
	RewardGranted = b
end

local dropsFolder = Workspace:FindFirstChild("ChristmasEventDrops")
if not dropsFolder then
	dropsFolder = Instance.new("Folder")
	dropsFolder.Name = "ChristmasEventDrops"
	dropsFolder.Parent = Workspace
end

local function now(): number
	return Workspace:GetServerTimeNow()
end

-- ------------------------------------------------------------------ state
local state = "Waiting"
local phaseEndsAt = 0
local eventStartsAt = 0
local eventId = 0
local claims: { [number]: { id: number, count: number } } = {} -- by UserId, survives rejoin

local function nextAutoStart(t: number): number
	return (math.floor(t / CONFIG.Period) + 1) * CONFIG.Period
end

local function broadcast()
	ReplicatedStorage:SetAttribute("SantaEvent_State", state)
	ReplicatedStorage:SetAttribute("SantaEvent_PhaseEndsAt", phaseEndsAt)
	ReplicatedStorage:SetAttribute("SantaEvent_EventStartsAt", eventStartsAt)
	ReplicatedStorage:SetAttribute("SantaEvent_EventId", eventId)
	ReplicatedStorage:SetAttribute("SantaEvent_Quota", CONFIG.Quota)
	StateRemote:FireAllClients(state, {
		eventStartsAt = eventStartsAt,
		phaseEndsAt = phaseEndsAt,
		quota = CONFIG.Quota,
		eventId = eventId,
		nextStart = ReplicatedStorage:GetAttribute("SantaEvent_NextStart"),
	})
end

local function setState(s: string, endsAt: number)
	if s == state and math.abs(endsAt - phaseEndsAt) < 0.01 then
		return
	end
	state = s
	phaseEndsAt = endsAt
	print(("[ChristmasEvent] %s until %.0f (in %.0fs)"):format(s, endsAt, endsAt - now()))
	broadcast()
end

-- keep a NextStart for the board/timer: the earlier of an admin schedule and the next 30-minute slot
local function refreshNextStart()
	local t = now()
	local auto = nextAutoStart(t)
	local cur = ReplicatedStorage:GetAttribute("SantaEvent_NextStart")
	if typeof(cur) ~= "number" or cur <= t or cur > auto then
		ReplicatedStorage:SetAttribute("SantaEvent_NextStart", auto)
	end
end

-- ------------------------------------------------------------------ rewards
local function leaderstat(player: Player): IntValue
	local ls = player:FindFirstChild("leaderstats")
	if not ls then
		ls = Instance.new("Folder")
		ls.Name = "leaderstats"
		ls.Parent = player
	end
	local old = ls:FindFirstChild("CandyCanes")
	if old then
		old:Destroy()
	end
	local oldFarm = ls:FindFirstChild("Farm")
	if oldFarm then
		oldFarm:Destroy()
	end

	-- 1. Level (FarmExpLevel)
	local levelV = ls:FindFirstChild("Level")
	if not levelV then
		local lv = Instance.new("IntValue")
		lv.Name = "Level"
		lv.Value = tonumber(player:GetAttribute("FarmExpLevel")) or 1
		lv.Parent = ls
		player:GetAttributeChangedSignal("FarmExpLevel"):Connect(function()
			lv.Value = math.max(1, tonumber(player:GetAttribute("FarmExpLevel")) or 1)
		end)
	end

	-- 2. Money (Coins)
	local v = ls:FindFirstChild("Money")
	if not v then
		v = Instance.new("IntValue")
		v.Name = "Money"
		v.Value = tonumber(player:GetAttribute("Coins")) or 0
		v.Parent = ls
		local iv = v :: IntValue
		player:GetAttributeChangedSignal("Coins"):Connect(function()
			iv.Value = tonumber(player:GetAttribute("Coins")) or 0
		end)
	end

	-- Role Tag for CustomPlayerList (CustomTag > [ Dev ] > [ Beta Test ] > none after Beta launches) [2026-12-18 tag text Beta Tester -> Beta Test]
	local AdminConfig = require(game:GetService("ServerStorage").Modules.AdminConfig)
	local function syncRoleTag()
		local custom = player:GetAttribute("CustomTag")
		if type(custom) == "string" and custom ~= "" then
			if custom == "Beta Tester" then custom = "Beta Test" end
			player:SetAttribute("PlayerRoleTag", custom)
			return
		end
		local isDev = (player:GetAttribute("IsGameAdmin") == true) or AdminConfig.IsAdmin(player)
		if isDev then
			player:SetAttribute("PlayerRoleTag", "Dev")
		elseif (player:GetAttribute("IsBetaTester") == true) or (AdminConfig.IS_BETA_TEST == true) then
			player:SetAttribute("PlayerRoleTag", "Beta Test")
		else
			player:SetAttribute("PlayerRoleTag", "")
		end
	end
	syncRoleTag()
	player:GetAttributeChangedSignal("CustomTag"):Connect(syncRoleTag)
	player:GetAttributeChangedSignal("IsGameAdmin"):Connect(syncRoleTag)
	player:GetAttributeChangedSignal("IsBetaTester"):Connect(syncRoleTag)

	return v :: IntValue
end

-- [EconomyBalance 2026-12-13] รอบอีเวนต์แบบเดียวกันทุกเซิร์ฟ (ช่อง 30 นาที) -> ย้ายเซิร์ฟในรอบเดียวกันไม่ได้โควตาใหม่
local function roundKey(): number
	return math.floor(eventStartsAt / CONFIG.Period)
end

local function savedQuota(player: Player): any
	local economy = PigDataStore.Economy(player)
	if not economy then return nil end
	if type(economy.SantaQuota) ~= "table" then economy.SantaQuota = {} end
	return economy.SantaQuota
end

local function collectedCount(player: Player): number
	local c = claims[player.UserId]
	local mem = if c and c.id == eventId then c.count else 0
	local q = savedQuota(player)
	local saved = if q and q.Round == roundKey() then (tonumber(q.Count) or 0) else 0
	return math.max(mem, saved)
end

local function syncCount(player: Player)
	player:SetAttribute("SantaEvent_Collected", collectedCount(player))
end

Players.PlayerAdded:Connect(function(player)
	leaderstat(player)
	syncCount(player)
	task.defer(function()
		StateRemote:FireClient(player, state, {
			eventStartsAt = eventStartsAt,
			phaseEndsAt = phaseEndsAt,
			quota = CONFIG.Quota,
			eventId = eventId,
			nextStart = ReplicatedStorage:GetAttribute("SantaEvent_NextStart"),
		})
	end)
end)
for _, p in Players:GetPlayers() do
	leaderstat(p)
	syncCount(p)
end

-- ------------------------------------------------------------------ drops
local liveItems: { [Model]: boolean } = {}
local itemCount = 0

local function removeItem(item: Model)
	if liveItems[item] then
		liveItems[item] = nil
		itemCount -= 1
	end
	item:Destroy()
end

local function clearItems()
	for item in liveItems do
		item:Destroy()
	end
	table.clear(liveItems)
	itemCount = 0
	dropsFolder:ClearAllChildren()
end

local function claim(player: Player, item: Model)
	if state ~= "Active" and state ~= "Cleanup" then
		return
	end
	if not liveItems[item] or item:GetAttribute("Claimed") then
		return
	end
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	if not root or not hum or hum.Health <= 0 then
		return
	end
	local hitbox = item:FindFirstChild("Hitbox") :: BasePart?
	if not hitbox or (root.Position - hitbox.Position).Magnitude > CONFIG.ClaimDistance then
		return
	end
	local have = collectedCount(player)
	local c = claims[player.UserId]
	if not c or c.id ~= eventId then
		c = { id = eventId, count = have }
		claims[player.UserId] = c
	end
	c.count = math.max(c.count, have)
	if c.count >= CONFIG.Quota then
		return
	end
	local reward = item:GetAttribute("Reward") or 1
	if not EconomyService.AddCandyCanes(player, reward) then
		return -- player data not loaded yet: leave the item for later
	end
	item:SetAttribute("Claimed", true)
	c.count += 1
	local q = savedQuota(player)
	if q then
		q.Round = roundKey()
		q.Count = c.count
	end
	leaderstat(player)
	syncCount(player)
	local pos = hitbox.Position
	removeItem(item)
	VFXRemote:FireClient(player, pos, reward)
	RewardGranted:Fire(player, reward)
end

local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Exclude
rayParams.IgnoreWater = false

local function groundPoint(): Vector3?
	local radius = Zone:GetAttribute("Radius")
	local maxY = Zone:GetAttribute("MaxGroundY")
	local exclude = { Zone, dropsFolder }
	for _, p in Players:GetPlayers() do
		if p.Character then
			table.insert(exclude, p.Character)
		end
	end
	local cam = Workspace:FindFirstChild("SleighWaypoints")
	if cam then
		table.insert(exclude, cam)
	end
	rayParams.FilterDescendantsInstances = exclude
	local c, half = Zone.Position, Zone.Size / 2
	for _ = 1, CONFIG.SpawnTries do
		local x, z
		if typeof(radius) == "number" then
			local a, r = math.random() * math.pi * 2, math.sqrt(math.random()) * radius
			x, z = c.X + math.cos(a) * r, c.Z + math.sin(a) * r
		else
			x = c.X + (math.random() * 2 - 1) * half.X
			z = c.Z + (math.random() * 2 - 1) * half.Z
		end
		local hit = Workspace:Raycast(Vector3.new(x, c.Y + 150, z), Vector3.new(0, -300, 0), rayParams)
		if hit and hit.Normal.Y >= CONFIG.MinNormalY and hit.Material ~= Enum.Material.Water then
			local inst = hit.Instance
			local name = inst.Name:lower()
			local watery = name:find("water") ~= nil or (inst:IsA("BasePart") and inst.Transparency > 0.6)
			local tooHigh = typeof(maxY) == "number" and hit.Position.Y > maxY
			if not watery and not tooHigh then
				return hit.Position
			end
		end
	end
	return nil
end

local missWarned = 0
local function spawnItem()
	if itemCount >= CONFIG.MaxItems then
		return
	end
	local templates = DropTemplates:GetChildren()
	if #templates == 0 then
		return
	end
	local pos = groundPoint()
	if not pos then
		if os.clock() - missWarned > 30 then
			missWarned = os.clock()
			warn("[ChristmasEvent] no valid drop spot in EventSpawnZone (check its position / MaxGroundY vs the ground height)")
		end
		return
	end
	local item = templates[math.random(1, #templates)]:Clone() :: Model
	item:PivotTo(CFrame.new(pos) * CFrame.Angles(0, math.random() * math.pi * 2, 0))
	local bcf, bsize = item:GetBoundingBox()
	item:PivotTo(item:GetPivot() + Vector3.new(0, pos.Y - (bcf.Y - bsize.Y / 2), 0)) -- bottom exactly on the ground
	for _, p in item:GetDescendants() do
		if p:IsA("BasePart") then
			p.Anchored = true
			p.CanCollide = false
			p.CanTouch = false
			p.CanQuery = false
		end
	end
	-- hitbox + beam + light (walk into it to collect)
	local hb = Instance.new("Part")
	hb.Name = "Hitbox"
	hb.Size = Vector3.new(6, 6, 6)
	hb.CFrame = CFrame.new(pos + Vector3.new(0, 3, 0))
	hb.Transparency = 1
	hb.Anchored = true
	hb.CanCollide = false
	hb.CanQuery = false
	hb.CanTouch = true
	hb.CastShadow = false
	local a0 = Instance.new("Attachment")
	a0.Name = "BeamBase"
	a0.Position = Vector3.new(0, -3, 0)
	a0.Parent = hb
	local a1 = Instance.new("Attachment")
	a1.Name = "BeamTop"
	a1.Position = Vector3.new(0, CONFIG.BeamHeight - 3, 0)
	a1.Parent = hb
	local beam = Instance.new("Beam")
	beam.Attachment0 = a0
	beam.Attachment1 = a1
	beam.Color = ColorSequence.new(Color3.fromRGB(255, 214, 90))
	beam.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.3),
		NumberSequenceKeypoint.new(0.6, 0.75),
		NumberSequenceKeypoint.new(1, 1),
	})
	beam.LightEmission = 1
	beam.Width0 = 0.9
	beam.Width1 = 0.15
	beam.FaceCamera = true
	beam.Parent = hb
	local light = Instance.new("PointLight")
	light.Color = Color3.fromRGB(255, 220, 120)
	light.Range = 10
	light.Brightness = 2
	light.Parent = hb
	hb.Parent = item
	item:SetAttribute("SpawnedAt", now())
	item.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	item.Parent = dropsFolder
	CollectionService:AddTag(item, "ChristmasEventDrop")
	liveItems[item] = true
	itemCount += 1

	-- walk-over pickup only (no E prompt, owner request 2026-12-13)
	hb.Touched:Connect(function(hit)
		local player = Players:GetPlayerFromCharacter(hit.Parent)
		if player then
			claim(player, item)
		end
	end)
end

-- ------------------------------------------------------------------ phase changes
local spawnAcc = 0

local function enterActive(duration: number)
	clearItems()
	eventId += 1
	eventStartsAt = now()
	spawnAcc = CONFIG.SpawnInterval -- first drop right away
	for _, p in Players:GetPlayers() do
		syncCount(p)
	end
	setState("Active", eventStartsAt + duration)
end

local function enterCleanup()
	-- optional override for testing/tuning: attribute CleanupTime (seconds) on this script
	local t = script:GetAttribute("CleanupTime")
	setState("Cleanup", now() + (if typeof(t) == "number" then t else CONFIG.CleanupTime))
end

SantaEventControl.Started:Connect(function(duration: number, by: string)
	enterActive(tonumber(duration) or CONFIG.ActiveTime)
end)
SantaEventControl.Stopped:Connect(function(reason: string)
	if state == "Active" then
		enterCleanup()
	end
end)

-- ------------------------------------------------------------------ main loop
local lastAutoSlot = nextAutoStart(now()) - CONFIG.Period -- never fire a slot that passed before this server started
refreshNextStart()
setState("Waiting", ReplicatedStorage:GetAttribute("SantaEvent_NextStart") or nextAutoStart(now()))

local acc = 0
game:GetService("RunService").Heartbeat:Connect(function(dt)
	acc += dt
	if state == "Active" then
		spawnAcc += dt
		if spawnAcc >= CONFIG.SpawnInterval then
			spawnAcc -= CONFIG.SpawnInterval
			spawnItem()
		end
	end
	if acc < 0.25 then
		return
	end
	acc = 0
	local t = now()

	-- automatic 30-minute slot
	local slot = nextAutoStart(t) - CONFIG.Period
	if slot > lastAutoSlot then
		lastAutoSlot = slot
		if state ~= "Active" and t - slot < 5 then
			SantaEventControl.StartNow("schedule", CONFIG.ActiveTime)
		end
	end

	if state == "Active" then
		if not SantaEventControl.IsActive() then
			enterCleanup()
		end
	elseif state == "Cleanup" then
		if t >= phaseEndsAt then
			clearItems()
			refreshNextStart()
			setState("Waiting", ReplicatedStorage:GetAttribute("SantaEvent_NextStart"))
		end
	else
		refreshNextStart()
		local nextStart = ReplicatedStorage:GetAttribute("SantaEvent_NextStart") :: number
		if nextStart - t <= CONFIG.WarningTime then
			setState("Warning", nextStart)
		else
			setState("Waiting", nextStart)
		end
	end
end)
