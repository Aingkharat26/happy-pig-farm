--!strict
--[[
	PigBirthRevealUI  [BirthReveal 2026-12-19]
	Per-rarity "new piglet" reveal card shown when a piglet is born.

	Called from PigInspectController's Remotes.PigBirth handler (payload unchanged:
	BreedId, Gender, Generation, PigId, Genetics). Every server path that fires PigBirth
	shows it: breeding timer births (PigBreedingService.Step -> notify), Labor Potion /
	admin instant birth (same Step path) and Co-op Booth births (PigService.SpawnBornChild).

	Art: owner frames, assets/ui/birth_reveal/asset_ids.json (1024x768, 4:3).
	API:
		PigBirthRevealUI.Show({ BreedId, Gender?, Generation?, PigId?, Name?, Language? })
			-- queued: several births in a row play one after another
			-- only the 7 rarities with a frame; Limited / unknown are ignored (no card)
		PigBirthRevealUI.Close()      -- closes the current card (next queued one follows)
		PigBirthRevealUI.ClearQueue()
	No emoji anywhere: all icons are generated images.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local PigPortrait3D = require(Shared.Modules.PigPortrait3D)
local BreedRegistry = require(Shared.Config.PigBreedRegistry)
local Localization = require(Shared.Config.Localization)

local C = Color3.fromRGB
local PigBirthRevealUI = {}

local FRAMES = {
	Common = "rbxassetid://128970485774537",
	Uncommon = "rbxassetid://92560734677375",
	Rare = "rbxassetid://94883645469439",
	Epic = "rbxassetid://118055231017478",
	Legend = "rbxassetid://85378770919643",
	Spacial = "rbxassetid://82295784558006",
	Secret = "rbxassetid://116579831741049",
}
local FX = {
	Sparkle = "rbxassetid://107963303382546", -- breed popup generated sparkle
	SoftGlow = "rbxassetid://116370561677268",
	LightRays = "rbxassetid://82607100245665",
}
-- registry rarity -> frame art
local RARITY_FRAME = {
	Common = "Common",
	Uncommon = "Uncommon",
	Rare = "Rare",
	Epic = "Epic",
	Legendary = "Legend",
	Special = "Spacial",
	Secret = "Secret",
	-- Limited (and unknown rarities) get NO reveal card: owner decision 2026-12-19,
	-- they keep only the old PigBirthNotice toast.
}
-- {posX, posY, sizeX, sizeY} as fraction of the frame image (verified on all 7 frames)
local LAYOUT = {
	Banner = { 0.283, 0.131, 0.428, 0.097 },
	Stage = { 0.24, 0.29, 0.52, 0.40 },
	PedestalTopY = 0.64,
	Inner = { 0.165, 0.27, 0.67, 0.46 }, -- painted inner panel (rays clip)
	NamePlate = { 0.308, 0.731, 0.385, 0.068 },
	Button = { 0.377, 0.839, 0.252, 0.074 },
	CardBounds = { 0.10, 0.045, 0.80, 0.885 }, -- visible card art (for click-outside)
}
-- intensity level 1 = quick, 2 = sparkle burst, 3 = build-up + flash + strong particles
local STYLE = {
	Common = { Level = 1, Ink = C(58, 112, 46), Glow = C(255, 248, 205), Flash = C(255, 255, 255) },
	Uncommon = { Level = 1, Ink = C(16, 106, 104), Glow = C(205, 255, 240), Flash = C(255, 255, 255) },
	Rare = { Level = 2, Ink = C(24, 58, 140), Glow = C(205, 228, 255), Flash = C(255, 255, 255) },
	Epic = { Level = 2, Ink = C(96, 30, 132), Glow = C(250, 205, 255), Flash = C(255, 255, 255) },
	Legend = { Level = 3, Ink = C(150, 92, 12), Glow = C(255, 228, 150), Flash = C(255, 246, 214) },
	Spacial = { Level = 3, Ink = C(120, 92, 168), Glow = C(255, 240, 255), Flash = C(255, 255, 255) },
	Secret = { Level = 3, Ink = C(28, 20, 64), Glow = C(255, 214, 150), Flash = C(70, 34, 130) },
}
local BASE_W, BASE_H = 640, 480
local AUTO_CLOSE = 8.0

export type RevealInfo = {
	BreedId: string,
	Gender: string?,
	Generation: number?,
	PigId: string?,
	Name: string?,
	Language: string?,
	RarityOverride: string?, -- testing only
}

local queue: { RevealInfo } = {}
local active: { Close: () -> () }? = nil

local function outBack(x: number): number
	local t = math.clamp(x, 0, 1)
	local c1 = 1.70158
	local c3 = c1 + 1
	return 1 + c3 * (t - 1) ^ 3 + c1 * (t - 1) ^ 2
end

local function smooth(x: number): number
	local t = math.clamp(x, 0, 1)
	return t * t * (3 - 2 * t)
end

local function rect(parent: Instance, name: string, r: { number }, z: number): Frame
	local f = Instance.new("Frame")
	f.Name = name
	f.Position = UDim2.fromScale(r[1], r[2])
	f.Size = UDim2.fromScale(r[3], r[4])
	f.BackgroundTransparency = 1
	f.BorderSizePixel = 0
	f.ZIndex = z
	f.Parent = parent
	return f
end

local function textLabel(parent: Instance, name: string, r: { number }, z: number, font: Enum.Font, maxSz: number, minSz: number): TextLabel
	local l = Instance.new("TextLabel")
	l.Name = name
	l.Position = UDim2.fromScale(r[1], r[2])
	l.Size = UDim2.fromScale(r[3], r[4])
	l.BackgroundTransparency = 1
	l.Font = font
	l.TextColor3 = Color3.new(1, 1, 1)
	l.TextScaled = true
	l.ZIndex = z
	l.Parent = parent
	local lim = Instance.new("UITextSizeConstraint")
	lim.MinTextSize = minSz
	lim.MaxTextSize = maxSz
	lim.Parent = l
	return l
end

local function stroke(obj: Instance, color: Color3, th: number)
	local s = Instance.new("UIStroke")
	s.Color = color
	s.Thickness = th
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual
	s.LineJoinMode = Enum.LineJoinMode.Round
	s.Parent = obj
end

local function findLiveModel(pigId: string?): Model?
	if type(pigId) ~= "string" or pigId == "" then return nil end
	local world = workspace:FindFirstChild("World")
	local plots = world and world:FindFirstChild("FarmPlots")
	for _, root in { plots or workspace } do
		for _, d in root:GetDescendants() do
			if d:IsA("Model") and (d:GetAttribute("PigId") == pigId or d.Name == pigId) and d:GetAttribute("PigDisplayName") ~= nil then
				return d
			end
		end
	end
	return nil
end

local function previewModel(breedId: string): Model?
	local previews = Shared:FindFirstChild("PigPreviews")
	if not previews then return nil end
	local m = previews:FindFirstChild(breedId) or previews:FindFirstChild("C001")
	return if m and m:IsA("Model") then m else nil
end

type RigEntry = { Part: BasePart, Pos: Vector3, Rot: CFrame, Size: Vector3, Resize: boolean }

-- Clones the pig for the viewport, scales it to ~targetDim studs, feet at y = 0
local function preparePig(source: Model, targetDim: number): (Model?, { RigEntry }, number)
	local clone, extents = PigPortrait3D.CloneVisualPig(source)
	if not clone then return nil, {}, 1 end
	local coreBottom = clone:GetAttribute("PortraitCoreBottomY")
	local bottomY = if type(coreBottom) == "number" then coreBottom else -extents.Y * 0.5
	local span = clone:GetAttribute("PortraitCoreSpanXZ")
	local maxDim = math.max(if type(span) == "number" then span else math.max(extents.X, extents.Z), extents.Y * 0.8, 0.5)
	local f = targetDim / maxDim
	clone:ScaleTo(clone:GetScale() * f)
	local feet = bottomY * f
	local height = extents.Y * f
	local entries: { RigEntry } = {}
	for _, d in clone:GetDescendants() do
		if d:IsA("BasePart") then
			local cf = CFrame.new(0, -feet, 0) * d.CFrame
			table.insert(entries, {
				Part = d,
				Pos = cf.Position,
				Rot = cf.Rotation,
				Size = d.Size,
				Resize = d:FindFirstChildWhichIsA("Bone", true) == nil,
			})
		end
	end
	return clone, entries, height
end

-- Poses every part: root transform + non-uniform squash (sx, sy, sz) around the feet
local function posePig(entries: { RigEntry }, root: CFrame, sx: number, sy: number, sz: number)
	local squashed = math.abs(sx - 1) + math.abs(sy - 1) + math.abs(sz - 1) > 0.002
	for _, e in entries do
		local p = e.Pos
		e.Part.CFrame = root * CFrame.new(p.X * sx, p.Y * sy, p.Z * sz) * e.Rot
		if e.Resize then
			if squashed then
				local r = e.Rot
				local function k(v: Vector3): number
					return math.sqrt((v.X * sx) ^ 2 + (v.Y * sy) ^ 2 + (v.Z * sz) ^ 2)
				end
				e.Part.Size = Vector3.new(e.Size.X * k(r.RightVector), e.Size.Y * k(r.UpVector), e.Size.Z * k(-r.LookVector))
			elseif e.Part.Size ~= e.Size then
				e.Part.Size = e.Size
			end
		end
	end
end

local function rarityText(rarity: string, lang: string): string
	return Localization.Get("BirthRevealRarity" .. rarity, lang)
end

local playNext: () -> ()

local function play(info: RevealInfo)
	local player = Players.LocalPlayer
	local lang = info.Language or Localization.GetLanguage(player)
	lang = if lang == "en" then "en" else "th"
	local breed = BreedRegistry.ById[info.BreedId]
	local rarity = tostring(info.RarityOverride or (breed and breed.Rarity) or "Common")
	local frameKey = RARITY_FRAME[rarity]
	if not frameKey then return end
	local style = STYLE[frameKey]
	local level = style.Level
	local isSecret = frameKey == "Secret"

	-- timeline (seconds from open)
	local buildUp = if level == 3 then 1.25 elseif level == 2 then 0.35 else 0.12
	local dropT = buildUp + 0.05
	local fallTime = if level == 3 then 0.42 else 0.34
	local landT = dropT + fallTime
	local typeT = landT + 0.12
	local doneT = math.max(typeT + 0.45, if level == 1 then 1.5 elseif level == 2 then 2.0 else 3.0)

	local pgui = player:WaitForChild("PlayerGui")
	local screen = Instance.new("ScreenGui")
	screen.Name = "PigBirthReveal"
	screen.ResetOnSpawn = false
	screen.IgnoreGuiInset = true
	screen.DisplayOrder = 36
	screen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	screen:SetAttribute("Rarity", rarity)
	screen:SetAttribute("Frame", frameKey)
	screen.Parent = pgui

	local backdrop = Instance.new("TextButton")
	backdrop.Name = "Backdrop"
	backdrop.Text = ""
	backdrop.AutoButtonColor = false
	backdrop.Size = UDim2.fromScale(1, 1)
	backdrop.BackgroundColor3 = if isSecret then C(6, 4, 18) else C(10, 12, 24)
	backdrop.BackgroundTransparency = 1
	backdrop.BorderSizePixel = 0
	backdrop.ZIndex = 1
	backdrop.Parent = screen

	-- holder keeps the 4:3 card centred; UIScale does pop-in + fit-to-screen
	local holder = Instance.new("Frame")
	holder.Name = "Holder"
	holder.AnchorPoint = Vector2.new(0.5, 0.5)
	holder.Position = UDim2.fromScale(0.5, 0.5)
	holder.Size = UDim2.fromOffset(BASE_W, BASE_H)
	holder.BackgroundTransparency = 1
	holder.ZIndex = 2
	holder.Parent = screen
	local aspect = Instance.new("UIAspectRatioConstraint")
	aspect.AspectRatio = 4 / 3
	aspect.Parent = holder
	local scale = Instance.new("UIScale")
	scale.Scale = 0.6
	scale.Parent = holder

	-- glow + rays sit behind the card art's stage, clipped to the painted inner panel
	local inner = rect(holder, "InnerFX", LAYOUT.Inner, 3)
	inner.ClipsDescendants = true
	local pedX = 0.5
	local pedYInner = (LAYOUT.PedestalTopY - 0.07 - LAYOUT.Inner[2]) / LAYOUT.Inner[4]

	local card = Instance.new("ImageLabel")
	card.Name = "Card"
	card.Size = UDim2.fromScale(1, 1)
	card.BackgroundTransparency = 1
	card.Image = FRAMES[frameKey]
	card.ScaleType = Enum.ScaleType.Stretch
	card.ZIndex = 2
	card.Parent = holder

	local rays = Instance.new("ImageLabel")
	rays.Name = "Rays"
	rays.AnchorPoint = Vector2.new(0.5, 0.5)
	rays.Position = UDim2.fromScale(pedX, pedYInner)
	rays.Size = UDim2.fromScale(1.5, 1.5 * (LAYOUT.Inner[3] / LAYOUT.Inner[4]) * (4 / 3))
	rays.BackgroundTransparency = 1
	rays.Image = FX.LightRays
	rays.ImageColor3 = style.Glow
	rays.ImageTransparency = 1
	rays.ZIndex = 3
	rays.Parent = inner

	local glow = Instance.new("ImageLabel")
	glow.Name = "Glow"
	glow.AnchorPoint = Vector2.new(0.5, 0.5)
	glow.Position = UDim2.fromScale(pedX, pedYInner)
	glow.Size = UDim2.fromScale(0.7, 0.7 * (LAYOUT.Inner[3] / LAYOUT.Inner[4]) * (4 / 3))
	glow.BackgroundTransparency = 1
	glow.Image = FX.SoftGlow
	glow.ImageColor3 = style.Glow
	glow.ImageTransparency = 1
	glow.ZIndex = 4
	glow.Parent = inner

	-- 3D piglet
	local stage = rect(holder, "Stage", LAYOUT.Stage, 5)
	local viewport = Instance.new("ViewportFrame")
	viewport.Name = "Viewport"
	viewport.Size = UDim2.fromScale(1, 1)
	viewport.BackgroundTransparency = 1
	viewport.Ambient = if isSecret then C(190, 170, 220) else C(215, 210, 220)
	viewport.LightColor = C(255, 250, 238)
	viewport.LightDirection = Vector3.new(0.3, -0.6, -0.8)
	viewport.ZIndex = 5
	viewport.Parent = stage
	local world = Instance.new("WorldModel")
	world.Parent = viewport
	local fov = 30
	local camDist = 6.2
	local tanHalf = math.tan(math.rad(fov * 0.5))
	local feetV = (LAYOUT.PedestalTopY - LAYOUT.Stage[2]) / LAYOUT.Stage[4]
	local camY = (feetV - 0.5) * 2 * camDist * tanHalf
	local cam = Instance.new("Camera")
	cam.FieldOfView = fov
	cam.CFrame = CFrame.lookAt(Vector3.new(0, camY, camDist), Vector3.new(0, camY, 0))
	cam.Parent = viewport
	viewport.CurrentCamera = cam

	local liveModel = findLiveModel(info.PigId)
	local source = liveModel or previewModel(info.BreedId)
	local pigModel: Model? = nil
	local rig: { RigEntry } = {}
	local pigHeight = 1.6
	if source then
		local ok, m, entries, h = pcall(preparePig, source, 2.45)
		if ok and m then
			pigModel, rig, pigHeight = m, entries, h
			m.Parent = world
		end
	end
	local dropHeight = (1 - feetV) * 0 + (camY + camDist * tanHalf) + pigHeight + 0.2
	local baseYaw = math.rad(180 - 32) -- clone faces -Z; turn it toward the camera, 3/4 view
	local function rootAt(y: number, yaw: number): CFrame
		return CFrame.new(0, y, 0) * CFrame.Angles(0, baseYaw + yaw, 0)
	end
	if pigModel then posePig(rig, rootAt(dropHeight, 0), 1, 1, 1) end

	-- banner / name / button text
	local banner = textLabel(holder, "Banner", { LAYOUT.Banner[1] + 0.03, LAYOUT.Banner[2] + 0.012, LAYOUT.Banner[3] - 0.06, LAYOUT.Banner[4] - 0.024 }, 7, Enum.Font.GothamBlack, 40, 12)
	banner.Text = rarityText(rarity, lang)
	stroke(banner, style.Ink, 3)
	local bannerScale = Instance.new("UIScale")
	bannerScale.Parent = banner

	local pigName = info.Name
	if (type(pigName) ~= "string" or pigName == "") and liveModel then
		local n = liveModel:GetAttribute("PigDisplayName")
		if type(n) == "string" then pigName = n end
	end
	if type(pigName) ~= "string" or pigName == "" then
		pigName = if breed then (if lang == "en" then breed.DisplayName else breed.DisplayNameTH) else "Piggy"
	end
	local nameLbl = textLabel(holder, "PigName", { LAYOUT.NamePlate[1] + 0.02, LAYOUT.NamePlate[2] + 0.006, LAYOUT.NamePlate[3] - 0.04, LAYOUT.NamePlate[4] - 0.012 }, 7, Enum.Font.GothamBlack, 30, 10)
	nameLbl.Text = tostring(pigName)
	nameLbl.MaxVisibleGraphemes = 0
	stroke(nameLbl, style.Ink, 2.2)
	local nameGraphemes = utf8.len(nameLbl.Text) or #nameLbl.Text

	local btn = Instance.new("TextButton")
	btn.Name = "OkBtn"
	btn.Position = UDim2.fromScale(LAYOUT.Button[1], LAYOUT.Button[2])
	btn.Size = UDim2.fromScale(LAYOUT.Button[3], LAYOUT.Button[4])
	btn.BackgroundTransparency = 1
	btn.AutoButtonColor = false
	btn.Font = Enum.Font.GothamBlack
	btn.Text = Localization.Get("BirthRevealOk", lang)
	btn.TextColor3 = Color3.new(1, 1, 1)
	btn.TextScaled = true
	btn.ZIndex = 8
	btn.Parent = holder
	local btnPad = Instance.new("UIPadding")
	btnPad.PaddingTop = UDim.new(0.18, 0)
	btnPad.PaddingBottom = UDim.new(0.18, 0)
	btnPad.Parent = btn
	local btnLim = Instance.new("UITextSizeConstraint")
	btnLim.MaxTextSize = 30
	btnLim.MinTextSize = 10
	btnLim.Parent = btn
	stroke(btn, style.Ink, 2.4)
	local btnScale = Instance.new("UIScale")
	btnScale.Parent = btn

	-- fx layer over everything inside the card
	local fxLayer = Instance.new("Frame")
	fxLayer.Name = "FX"
	fxLayer.Size = UDim2.fromScale(1, 1)
	fxLayer.BackgroundTransparency = 1
	fxLayer.ZIndex = 9
	fxLayer.Parent = holder

	local flash = Instance.new("Frame")
	flash.Name = "Flash"
	flash.Size = UDim2.fromScale(1, 1)
	flash.BackgroundColor3 = style.Flash
	flash.BackgroundTransparency = 1
	flash.BorderSizePixel = 0
	flash.ZIndex = 20
	flash.Parent = screen

	-- fit to screen: max ~90% width / 90% height (phones 800x360, 667x375 too)
	local fit = 1
	local function updateFit()
		local w, h = screen.AbsoluteSize.X, screen.AbsoluteSize.Y
		if w < 40 or h < 40 then
			local cam0 = workspace.CurrentCamera
			if not cam0 then return end
			w, h = cam0.ViewportSize.X, cam0.ViewportSize.Y
		end
		-- the painted card is ~80% x 88.5% of the image (transparent margins)
		local b = LAYOUT.CardBounds
		fit = math.clamp(math.min(w * 0.92 / (BASE_W * b[3]), h * 0.9 / (BASE_H * b[4])), 0.3, 1.35)
	end
	updateFit()

	local rng = Random.new()
	local function sparkle(x: number, y: number, size: number, life: number, dx: number, dy: number, tint: Color3?)
		local s = Instance.new("ImageLabel")
		s.AnchorPoint = Vector2.new(0.5, 0.5)
		s.Position = UDim2.fromScale(x, y)
		s.Size = UDim2.fromOffset(size, size)
		s.BackgroundTransparency = 1
		s.Image = FX.Sparkle
		s.ImageColor3 = tint or Color3.new(1, 1, 1)
		s.ScaleType = Enum.ScaleType.Fit
		s.Rotation = rng:NextNumber(-30, 30)
		s.ZIndex = 10
		s.Parent = fxLayer
		TweenService:Create(s, TweenInfo.new(life, Enum.EasingStyle.Cubic, Enum.EasingDirection.Out), {
			Position = UDim2.fromScale(x + dx, y + dy),
			ImageTransparency = 1,
			Rotation = s.Rotation + rng:NextNumber(-90, 90),
			Size = UDim2.fromOffset(size * 0.4, size * 0.4),
		}):Play()
		task.delay(life + 0.05, function() s:Destroy() end)
	end
	local pedCardY = LAYOUT.PedestalTopY - 0.05
	local function burst(count: number, power: number)
		for i = 1, count do
			local a = (i / count) * math.pi * 2 + rng:NextNumber(-0.25, 0.25)
			local d = rng:NextNumber(0.12, 0.26) * power
			local tint = if isSecret and i % 2 == 0 then C(200, 170, 255) else nil
			sparkle(0.5, pedCardY - 0.06, rng:NextInteger(18, 34) * (0.8 + power * 0.25), rng:NextNumber(0.6, 1.0), math.cos(a) * d * 0.75, math.sin(a) * d - 0.04, tint)
		end
	end
	local function ring(maxScale: number, life: number)
		local r = Instance.new("Frame")
		r.AnchorPoint = Vector2.new(0.5, 0.5)
		r.Position = UDim2.fromScale(0.5, pedCardY - 0.06)
		r.Size = UDim2.fromScale(0.05, 0.0667)
		r.BackgroundTransparency = 1
		r.ZIndex = 9
		r.Parent = fxLayer
		local cr = Instance.new("UICorner")
		cr.CornerRadius = UDim.new(1, 0)
		cr.Parent = r
		local st = Instance.new("UIStroke")
		st.Color = style.Glow
		st.Thickness = 5
		st.Parent = r
		TweenService:Create(r, TweenInfo.new(life, Enum.EasingStyle.Cubic, Enum.EasingDirection.Out), { Size = UDim2.fromScale(0.05 * maxScale, 0.0667 * maxScale) }):Play()
		TweenService:Create(st, TweenInfo.new(life, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Transparency = 1, Thickness = 1 }):Play()
		task.delay(life + 0.05, function() r:Destroy() end)
	end

	-- state / closing
	local start = os.clock()
	local finished = false
	local closed = false
	local closing = false
	local conns: { RBXScriptConnection } = {}
	local landed, flashed, typedDone = false, false, false
	local nextAmbient = 0

	local function destroyNow()
		if closed then return end
		closed = true
		for _, c in conns do c:Disconnect() end
		table.clear(conns)
		screen:Destroy()
		active = nil
		task.defer(playNext)
	end
	local function close()
		if closed or closing then return end
		closing = true
		TweenService:Create(backdrop, TweenInfo.new(0.18), { BackgroundTransparency = 1 }):Play()
		TweenService:Create(scale, TweenInfo.new(0.18, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Scale = fit * 0.8 }):Play()
		task.delay(0.2, destroyNow)
	end
	active = { Close = close }

	table.insert(conns, screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
		updateFit()
		if not closing and os.clock() - start > 0.5 then scale.Scale = fit end
	end))
	table.insert(conns, btn.Activated:Connect(function()
		if finished then close() end
	end))
	table.insert(conns, backdrop.Activated:Connect(function()
		if not finished then return end
		-- only a click outside the painted card closes it
		local mouse = UserInputService:GetMouseLocation()
		local p0, sz = holder.AbsolutePosition, holder.AbsoluteSize
		local inset = game:GetService("GuiService"):GetGuiInset()
		local mx, my = mouse.X, mouse.Y - inset.Y + (if screen.IgnoreGuiInset then inset.Y else 0)
		local b = LAYOUT.CardBounds
		local x0, y0 = p0.X + sz.X * b[1], p0.Y + sz.Y * b[2]
		local inside = mx >= x0 and mx <= x0 + sz.X * b[3] and my >= y0 and my <= y0 + sz.Y * b[4]
		if not inside then close() end
	end))
	table.insert(conns, UserInputService.InputBegan:Connect(function(input, processed)
		if processed or not finished then return end
		if input.KeyCode == Enum.KeyCode.Escape or input.KeyCode == Enum.KeyCode.ButtonB or input.KeyCode == Enum.KeyCode.Return or input.KeyCode == Enum.KeyCode.ButtonA then
			close()
		end
	end))

	-- open
	TweenService:Create(backdrop, TweenInfo.new(0.22, Enum.EasingStyle.Quad), { BackgroundTransparency = if isSecret then 0.25 else 0.45 }):Play()
	btn.TextTransparency = 0.45

	table.insert(conns, RunService.RenderStepped:Connect(function()
		if closed then return end
		local t = os.clock() - start
		-- card pop: 0.6 -> 1.05 -> 1 (Back easing)
		if not closing then
			local pop = if t < 0.38 then 0.6 + 0.4 * outBack(t / 0.38) else 1
			scale.Scale = fit * pop
		end

		-- build-up (level 3: shake + growing glow + flash), level 2: short glow
		local shake = Vector2.zero
		if level == 3 and t < buildUp then
			local k = smooth(t / buildUp)
			local amp = 2 + 8 * k
			shake = Vector2.new(math.sin(t * 61) * amp, math.cos(t * 47) * amp * 0.6)
			glow.ImageTransparency = 1 - 0.85 * k
			glow.Size = UDim2.fromScale((0.25 + 0.7 * k) * (1 + 0.08 * math.sin(t * 22)), (0.25 + 0.7 * k) * (1 + 0.08 * math.sin(t * 22)) * (LAYOUT.Inner[3] / LAYOUT.Inner[4]) * (4 / 3))
			if t > nextAmbient then
				nextAmbient = t + 0.07
				local a = rng:NextNumber(0, math.pi * 2)
				local d = rng:NextNumber(0.18, 0.3)
				-- sparks get sucked into the pedestal
				sparkle(0.5 + math.cos(a) * d * 0.75, pedCardY - 0.06 + math.sin(a) * d, rng:NextInteger(12, 22), 0.45, -math.cos(a) * d * 0.7, -math.sin(a) * d * 0.9, if isSecret then C(190, 150, 255) else nil)
			end
		elseif level == 2 and t < buildUp then
			glow.ImageTransparency = 1 - 0.6 * smooth(t / buildUp)
		end
		holder.Position = UDim2.new(0.5, shake.X, 0.5, shake.Y)

		if level == 3 and not flashed and t >= buildUp then
			flashed = true
			flash.BackgroundTransparency = if isSecret then 0.05 else 0.1
			TweenService:Create(flash, TweenInfo.new(if isSecret then 0.7 else 0.5, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { BackgroundTransparency = 1 }):Play()
			ring(9, 0.7)
		end

		-- rays: fade in from the drop, rotate forever
		if t >= dropT * 0.6 then
			local target = if level == 1 then 0.62 elseif level == 2 then 0.45 else 0.3
			rays.ImageTransparency = 1 - (1 - target) * smooth((t - dropT * 0.6) / 0.4)
		end
		rays.Rotation = t * (if level == 3 then 22 else 12)
		if t >= buildUp then
			local pulse = 1 + 0.06 * math.sin(t * 3.2)
			local gt = if level == 1 then 0.45 elseif level == 2 then 0.3 else 0.15
			glow.ImageTransparency = gt + (if t < landT + 0.25 then 0 else 0.1)
			glow.Size = UDim2.fromScale(0.75 * pulse, 0.75 * pulse * (LAYOUT.Inner[3] / LAYOUT.Inner[4]) * (4 / 3))
		end

		-- piglet: fall -> squash bounce -> idle breathing + gentle sway
		if pigModel then
			local y, sx, sy, yaw = dropHeight, 1, 1, 0
			if t < dropT then
				y = dropHeight
			elseif t < landT then
				local u = (t - dropT) / fallTime
				y = dropHeight * (1 - u * u)
				sy, sx = 1.08, 0.95
			else
				local lt = t - landT
				y = 0
				if lt < 0.12 then
					local q = math.sin(lt / 0.12 * math.pi * 0.5)
					sy, sx = 1 - 0.3 * q, 1 + 0.2 * q
				elseif lt < 0.5 then
					local u = (lt - 0.12) / 0.38
					local hop = math.sin(u * math.pi) * 0.35 * (1 - u * 0.4)
					y = hop
					local wob = math.cos(u * math.pi * 2.5) * (1 - u)
					sy, sx = 1 - 0.3 * (1 - u) * 0.5 + 0.12 * wob, 1 + 0.2 * (1 - u) * 0.5 - 0.08 * wob
				elseif lt < 0.7 then
					local u = (lt - 0.5) / 0.2
					local q = math.sin(u * math.pi)
					sy, sx = 1 - 0.12 * q, 1 + 0.08 * q
				else
					local it = lt - 0.7
					sy = 1 + 0.025 * math.sin(it * 4.2)
					sx = 1 - 0.012 * math.sin(it * 4.2)
					yaw = math.rad(18) * math.sin(it * 1.1)
				end
			end
			posePig(rig, rootAt(y, yaw), sx, sy, sx)
		end

		if not landed and t >= landT then
			landed = true
			if level >= 2 then burst(if level == 3 then 18 else 10, if level == 3 then 1.5 else 1.0) end
			ring(if level == 1 then 4 else 6, 0.5)
			bannerScale.Scale = 1.18
			TweenService:Create(bannerScale, TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
		end

		-- type the pig name
		if t >= typeT and not typedDone then
			local n = math.floor((t - typeT) / 0.045)
			if n >= nameGraphemes then
				nameLbl.MaxVisibleGraphemes = -1
				typedDone = true
			else
				nameLbl.MaxVisibleGraphemes = n
			end
		end

		-- ambient particles after the reveal (stronger for higher rarity)
		if t > landT + 0.3 and level >= 2 and t > nextAmbient and not closing then
			nextAmbient = t + (if level == 3 then 0.12 else 0.3)
			sparkle(rng:NextNumber(0.2, 0.8), rng:NextNumber(0.3, 0.66), rng:NextInteger(12, if level == 3 then 28 else 20), rng:NextNumber(0.7, 1.1), rng:NextNumber(-0.02, 0.02), -rng:NextNumber(0.04, 0.1), if isSecret and rng:NextNumber() < 0.5 then C(200, 170, 255) else nil)
		end

		if not finished and t >= doneT then
			finished = true
			TweenService:Create(btn, TweenInfo.new(0.2), { TextTransparency = 0 }):Play()
		end
		btnScale.Scale = if finished then 1 + 0.035 * math.sin(t * 4.5) else 1

		if t >= AUTO_CLOSE then close() end
		if t >= AUTO_CLOSE + 2 then destroyNow() end -- hard failsafe
	end))
end

local waitingSince: number? = nil
playNext = function()
	if active then return end
	if #queue == 0 then return end
	-- offline births arrive while the join loading screen (DisplayOrder 100) is still up:
	-- hold the reveal until the player has entered the farm (max 90 s)
	local pg = Players.LocalPlayer:FindFirstChild("PlayerGui")
	local loading = pg and pg:FindFirstChild("HappyPigLoadingScreen")
	if loading and loading:IsA("ScreenGui") and loading.Enabled then
		waitingSince = waitingSince or os.clock()
		if os.clock() - (waitingSince :: number) < 90 then
			task.delay(0.5, playNext)
			return
		end
	end
	waitingSince = nil
	local info = table.remove(queue, 1)
	if not info then return end
	local ok, err = pcall(play, info)
	if ok and not active then
		task.defer(playNext) -- nothing shown (no frame for this rarity)
	elseif not ok then
		warn("[PigBirthRevealUI] " .. tostring(err))
		local pg = Players.LocalPlayer:FindFirstChild("PlayerGui")
		local left = pg and pg:FindFirstChild("PigBirthReveal")
		if left then left:Destroy() end
		active = nil
		task.defer(playNext)
	end
end

function PigBirthRevealUI.Show(info: RevealInfo)
	if type(info) ~= "table" or type(info.BreedId) ~= "string" then return end
	local breed = BreedRegistry.ById[info.BreedId]
	local rarity = info.RarityOverride or (breed and breed.Rarity)
	if not RARITY_FRAME[tostring(rarity)] then return end -- Limited / unknown: no reveal
	if #queue >= 12 then return end
	table.insert(queue, info)
	if not active and #queue == 1 then
		-- short delay so the newborn model has replicated (for its name + look)
		task.delay(0.35, playNext)
	end
end

function PigBirthRevealUI.Close()
	if active then active.Close() end
end

function PigBirthRevealUI.ClearQueue()
	table.clear(queue)
end

function PigBirthRevealUI.IsOpen(): boolean
	return active ~= nil
end

return PigBirthRevealUI
