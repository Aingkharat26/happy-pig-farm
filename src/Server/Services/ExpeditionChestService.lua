-- ExpeditionChestService (ServerScriptService.Services.ExpeditionChestService)
-- [Expeditions 2026-12-17] One treasure chest per finished run, in front of the owner's farm entrance.
-- Driven only from saved run data (ExpeditionService calls Ensure after a run returns / on rejoin),
-- so an unclaimed chest re-appears after rejoin. Opening = ProximityPrompt or click (owner only).
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Debris = game:GetService("Debris")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config.ExpeditionConfig)
local FarmRegistry = require(script.Parent.FarmRegistry)

local ChestService = {}
local onOpen: ((Player, string) -> ())? = nil
local chestsByKey: { [string]: Model } = {}

local WOOD = Color3.fromRGB(150, 92, 50)
local WOOD_DARK = Color3.fromRGB(112, 66, 34)

local function folder(): Folder
	local f = workspace:FindFirstChild("ExpeditionChests")
	if not f then
		f = Instance.new("Folder")
		f.Name = "ExpeditionChests"
		f.Parent = workspace
	end
	return f :: Folder
end

local function keyOf(userId: number, runId: string): string
	return tostring(userId) .. "_" .. runId
end

local function part(parent: Instance, name: string, size: Vector3, cf: CFrame, color: Color3, material: Enum.Material?, shape: Enum.PartType?): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	if shape then p.Shape = shape end
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CastShadow = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

-- spot in front of the farm entrance; index spreads several chests side by side
local function chestCFrame(player: Player, index: number): CFrame?
	local farmId = player:GetAttribute("FarmId")
	local farm = if type(farmId) == "number" then FarmRegistry.Get(farmId) else nil
	if not farm or not farm.SpawnPoint then return nil end
	local spawnPos = farm.SpawnPoint.Position
	local center = if farm.FarmBounds then farm.FarmBounds.Position else spawnPos + Vector3.new(0, 0, -10)
	local dir = Vector3.new(center.X - spawnPos.X, 0, center.Z - spawnPos.Z)
	dir = if dir.Magnitude > 0.1 then dir.Unit else Vector3.new(0, 0, -1)
	local right = dir:Cross(Vector3.yAxis)
	local offset = (index - 1)
	local side = if offset % 2 == 0 then 1 else -1
	local lateral = 5 + math.floor(offset / 2) * 4.5
	local pos = spawnPos + dir * 6 + right * lateral * side
	-- ground snap
	local params = RaycastParams.new()
	local ignore = { folder() }
	for _, plr in ipairs(Players:GetPlayers()) do
		if plr.Character then table.insert(ignore, plr.Character) end
	end
	params.FilterDescendantsInstances = ignore
	params.FilterType = Enum.RaycastFilterType.Exclude
	local hit = workspace:Raycast(pos + Vector3.new(0, 40, 0), Vector3.new(0, -120, 0), params)
	local y = if hit then hit.Position.Y else spawnPos.Y - 0.5
	local look = CFrame.lookAt(Vector3.new(pos.X, y, pos.Z), Vector3.new(spawnPos.X, y, spawnPos.Z))
	return look
end

local function build(player: Player, run: any, index: number): Model?
	local base = chestCFrame(player, index)
	if not base then return nil end
	local tierIdx = Config.TierIndex[run.LootTier or "Bronze"] or 1
	local tier = Config.Tiers[tierIdx]
	local zone = Config.ZonesById[run.ZoneId] or Config.Zones[1]

	local m = Instance.new("Model")
	m.Name = "ExpeditionChest_" .. keyOf(player.UserId, run.Id)
	m:SetAttribute("OwnerUserId", player.UserId)
	m:SetAttribute("RunId", run.Id)
	m:SetAttribute("Tier", tier.Id)

	local s = 1.25 + (tierIdx - 1) * 0.12 -- higher tier = slightly bigger chest
	local origin = base * CFrame.new(0, 1.0 * s, 0)
	local body = part(m, "Body", Vector3.new(3.4, 2.0, 2.4) * s, origin, WOOD, Enum.Material.Wood)
	m.PrimaryPart = body
	part(m, "Bottom", Vector3.new(3.6, 0.3, 2.6) * s, origin * CFrame.new(0, -1.0 * s, 0), WOOD_DARK, Enum.Material.Wood)
	local metal = if tier.Id == "Rainbow" then Enum.Material.Neon else Enum.Material.Metal
	part(m, "BandL", Vector3.new(0.35, 2.05, 2.5) * s, origin * CFrame.new(-1.1 * s, 0, 0), tier.Color, metal)
	part(m, "BandR", Vector3.new(0.35, 2.05, 2.5) * s, origin * CFrame.new(1.1 * s, 0, 0), tier.Color, metal)
	part(m, "Rim", Vector3.new(3.5, 0.28, 2.5) * s, origin * CFrame.new(0, 0.95 * s, 0), tier.Color, metal)
	-- lid: half cylinder look (cylinder part, hinge at the back top edge)
	-- cylinder axis = X, centred on the rim line: the upper half shows as a rounded lid
	part(m, "Lid", Vector3.new(3.4 * s, 2.3 * s, 2.3 * s), origin * CFrame.new(0, 1.0 * s, 0), WOOD, Enum.Material.Wood, Enum.PartType.Cylinder)
	local lidBand = part(m, "LidBand", Vector3.new(0.4 * s, 2.36 * s, 2.36 * s), origin * CFrame.new(0, 1.0 * s, 0), tier.Color, metal, Enum.PartType.Cylinder)
	local lock = part(m, "Lock", Vector3.new(0.7, 0.8, 0.3) * s, origin * CFrame.new(0, 0.75 * s, -1.25 * s), tier.Color, Enum.Material.Neon)
	-- hide lower half of the cylinder inside the body (cylinder is centered on the rim line)
	m:SetAttribute("LidHinge", origin * CFrame.new(0, 1.0 * s, 1.15 * s))

	local light = Instance.new("PointLight")
	light.Color = tier.Color
	light.Brightness = 1.5 + tierIdx * 0.4
	light.Range = 10 + tierIdx * 2
	light.Parent = lock

	local sparkle = Instance.new("ParticleEmitter")
	sparkle.Name = "Sparkle"
	sparkle.Color = ColorSequence.new(tier.Color, Color3.new(1, 1, 1))
	sparkle.LightEmission = 0.8
	sparkle.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(1, 0) })
	sparkle.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.1), NumberSequenceKeypoint.new(1, 1) })
	sparkle.Lifetime = NumberRange.new(0.8, 1.4)
	sparkle.Rate = 4 + tierIdx * 3
	sparkle.Speed = NumberRange.new(1, 2.5)
	sparkle.SpreadAngle = Vector2.new(60, 60)
	sparkle.Parent = lidBand

	-- billboard: tier badge + zone name (images, no emoji)
	local bb = Instance.new("BillboardGui")
	bb.Name = "ChestTag"
	bb.Size = UDim2.fromOffset(170, 74)
	bb.StudsOffsetWorldSpace = Vector3.new(0, 3.6 * s, 0)
	bb.AlwaysOnTop = true
	bb.MaxDistance = 70
	bb.Parent = body
	local badge = Instance.new("ImageLabel")
	badge.Name = "Badge"
	badge.BackgroundTransparency = 1
	badge.Size = UDim2.fromOffset(46, 46)
	badge.Position = UDim2.new(0.5, -23, 0, 0)
	badge.Image = tier.Icon
	badge.Parent = bb
	local lbl = Instance.new("TextLabel")
	lbl.Name = "Zone"
	lbl.BackgroundTransparency = 1
	lbl.Size = UDim2.new(1, 0, 0, 24)
	lbl.Position = UDim2.fromOffset(0, 48)
	lbl.Font = Enum.Font.GothamBlack
	lbl.TextScaled = true
	lbl.TextColor3 = Color3.fromRGB(255, 250, 236)
	lbl.TextStrokeColor3 = Color3.fromRGB(72, 38, 16)
	lbl.TextStrokeTransparency = 0
	lbl.Text = zone.NameTH
	lbl.Parent = bb

	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "OpenPrompt"
	prompt.ActionText = "เปิดหีบ"
	prompt.ObjectText = "หีบสำรวจ " .. tier.TH
	prompt.HoldDuration = 0.25
	prompt.MaxActivationDistance = 12
	prompt.RequiresLineOfSight = false
	prompt.Parent = body
	prompt:SetAttribute("OwnerUserId", player.UserId)
	prompt:AddTag("ExpeditionChestPrompt")

	local click = Instance.new("ClickDetector")
	click.MaxActivationDistance = 40
	click.Parent = body

	local runId = run.Id
	local uid = player.UserId
	local function tryOpen(who: Player)
		if who.UserId ~= uid then return end
		if m:GetAttribute("Opening") then return end
		if onOpen then onOpen(who, runId) end
	end
	prompt.Triggered:Connect(tryOpen)
	click.MouseClick:Connect(tryOpen)

	m.Parent = folder()
	-- gentle idle bob of the badge is done on the client; spawn pop here
	return m
end

function ChestService.SetOpenHandler(fn: (Player, string) -> ())
	onOpen = fn
end

function ChestService.Has(player: Player, runId: string): boolean
	local m = chestsByKey[keyOf(player.UserId, runId)]
	return m ~= nil and m.Parent ~= nil
end

-- runs: list of returned, unclaimed runs for this player (ordered)
function ChestService.Sync(player: Player, runs: { any })
	local wanted: { [string]: boolean } = {}
	for i, run in ipairs(runs) do
		local k = keyOf(player.UserId, run.Id)
		wanted[k] = true
		local existing = chestsByKey[k]
		if not existing or not existing.Parent then
			local ok, m = pcall(build, player, run, i)
			if ok and m then
				chestsByKey[k] = m
			elseif not ok then
				warn("[ExpeditionChest] build failed: " .. tostring(m))
			end
		end
	end
	local prefix = tostring(player.UserId) .. "_"
	for k, m in pairs(chestsByKey) do
		if k:sub(1, #prefix) == prefix and not wanted[k] and not (m.Parent and m:GetAttribute("Opening")) then
			if m.Parent then m:Destroy() end
			chestsByKey[k] = nil
		end
	end
end

-- play the opening animation then remove the chest
function ChestService.PlayOpen(player: Player, runId: string)
	local k = keyOf(player.UserId, runId)
	local m = chestsByKey[k]
	chestsByKey[k] = nil
	if not m or not m.Parent then return end
	m:SetAttribute("Opening", true)
	local prompt = m:FindFirstChild("OpenPrompt", true)
	if prompt then (prompt :: ProximityPrompt).Enabled = false end
	local hinge = m:GetAttribute("LidHinge")
	local lid = m:FindFirstChild("Lid") :: BasePart?
	local band = m:FindFirstChild("LidBand") :: BasePart?
	if typeof(hinge) == "CFrame" and lid and band then
		for _, p in ipairs({ lid, band }) do
			local rel = hinge:ToObjectSpace(p.CFrame)
			local target = hinge * CFrame.Angles(math.rad(-75), 0, 0) * rel
			TweenService:Create(p, TweenInfo.new(0.55, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { CFrame = target }):Play()
		end
	end
	local lock = m:FindFirstChild("Lock")
	local light = lock and lock:FindFirstChildOfClass("PointLight")
	if light then
		TweenService:Create(light, TweenInfo.new(0.4), { Brightness = 8, Range = 22 }):Play()
	end
	local sparkle = m:FindFirstChild("Sparkle", true) :: ParticleEmitter?
	if sparkle then sparkle:Emit(40) end
	task.delay(2.6, function()
		if m.Parent then
			for _, d in ipairs(m:GetDescendants()) do
				if d:IsA("BasePart") then
					TweenService:Create(d, TweenInfo.new(0.5), { Transparency = 1 }):Play()
				end
			end
			Debris:AddItem(m, 0.6)
		end
	end)
end

function ChestService.Clear(player: Player)
	local prefix = tostring(player.UserId) .. "_"
	for k, m in pairs(chestsByKey) do
		if k:sub(1, #prefix) == prefix then
			if m.Parent then m:Destroy() end
			chestsByKey[k] = nil
		end
	end
end

return ChestService
