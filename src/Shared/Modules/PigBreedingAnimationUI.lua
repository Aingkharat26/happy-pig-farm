--!strict
--[[
	PigBreedingAnimationUI
	Celebratory 3D UI popup when two pigs breed:
	- Articulated 3D pigs (legs, ears, tail, wings/aura) smoothly hop toward each other,
	  kiss noses twice with gentle squash/recoil, and nuzzle together.
	- A plump 3D sculpted heart + glowing halo, ripple rings, and floating mini-hearts
	  bloom right between the two pig heads with cinematic camera push-in.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local GuiService = game:GetService("GuiService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local PigPortrait3D = require(Shared.Modules.PigPortrait3D)
local BreedRegistry = require(Shared.Config.PigBreedRegistry)

local C = Color3.fromRGB
local PigBreedingAnimationUI = {}

-- [BreedPopup 2026-12-15] owner-designed popup art (assets/ui/breed_popup/asset_ids.json)
local ASSETS = {
	Panel = "rbxassetid://72467141871832",
	Heart = "rbxassetid://101227641579970",
	Female = "rbxassetid://139966747322153",
	Male = "rbxassetid://96810055684399",
	Sparkle = "rbxassetid://107963303382546",
	HeartCluster = "rbxassetid://130298962248416",
	StarBadge = "rbxassetid://109818106248579",
	WingedHeart = "rbxassetid://104024230095138",
}
-- {posX, posY, sizeX, sizeY} as scale of the panel (assets/ui/breed_popup/layout.json)
local LAYOUT = {
	Title = { 0.258, 0.070, 0.485, 0.090 },
	Stage = { 0.039, 0.181, 0.922, 0.492 },
	FemalePlate = { 0.097, 0.694, 0.331, 0.090 },
	CenterHeart = { 0.467, 0.698, 0.067, 0.078 },
	MalePlate = { 0.628, 0.694, 0.328, 0.090 },
	Status = { 0.10, 0.795, 0.80, 0.050 },
	Button = { 0.330, 0.854, 0.340, 0.094 },
}
local RARITY_RANK = { Common = 1, Uncommon = 2, Rare = 3, Special = 3, Epic = 4, Legendary = 5, Limited = 6 }

export type PigParticipant = {
	Model: Model?,
	BreedId: string?,
	Name: string?,
	Gender: string?,
}

export type PlayOptions = {
	PigA: PigParticipant,
	PigB: PigParticipant,
	Language: string?,
	ParentGui: BasePlayerGui?,
	Duration: number?,
	OnClosed: (() -> ())?,
}

type PartRigEntry = {
	Part: BasePart,
	BaseCF: CFrame,
	Role: string,
	Pivot: Vector3,
}

type PreparedPig = {
	Model: Model,
	Extents: Vector3,
	BottomY: number,
	FrontDist: number,
	HeadY: number,
	RestY: number,
	TouchX: number,
	StartX: number,
	Yaw: number,
	Parts: { PartRigEntry },
}

local activeSession: { Cleanup: () -> () }? = nil

local function smooth01(x: number): number
	local t = math.clamp(x, 0, 1)
	return t * t * (3 - 2 * t)
end

local function smoother01(x: number): number
	local t = math.clamp(x, 0, 1)
	return t * t * t * (t * (t * 6 - 15) + 10)
end

local function bell(t: number, t0: number, t1: number): number
	if t <= t0 or t >= t1 then
		return 0
	end
	local u = (t - t0) / (t1 - t0)
	local s = math.sin(math.pi * u)
	return s * s
end

local function outBack(x: number): number
	local t = math.clamp(x, 0, 1)
	local c1 = 1.70158
	local c3 = c1 + 1
	return 1 + c3 * math.pow(t - 1, 3) + c1 * math.pow(t - 1, 2)
end

local function addCorner(obj: Instance, radius: number): UICorner
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, radius)
	c.Parent = obj
	return c
end

local function addStroke(obj: Instance, color: Color3, thickness: number, mode: Enum.ApplyStrokeMode?): UIStroke
	local s = Instance.new("UIStroke")
	s.Color = color
	s.Thickness = thickness
	s.ApplyStrokeMode = mode or Enum.ApplyStrokeMode.Border
	s.Parent = obj
	return s
end

local function fitText(lbl: TextLabel | TextButton, minSz: number, maxSz: number)
	local p = Players.LocalPlayer
	local isTh = (p and p:GetAttribute("PigUILanguage") or "th") ~= "en"
	lbl.TextScaled = true
	local lim = Instance.new("UITextSizeConstraint")
	lim.MinTextSize = if isTh then math.min(maxSz, minSz + 1) else minSz
	lim.MaxTextSize = if isTh then math.round(maxSz * 1.2) else maxSz
	lim.Parent = lbl
end

local function resolveSourceModel(participant: PigParticipant): Model?
	if participant.Model and participant.Model.Parent then
		return participant.Model
	end
	local previews = Shared:FindFirstChild("PigPreviews")
	if previews then
		if participant.BreedId then
			local byBreed = previews:FindFirstChild(participant.BreedId)
			if byBreed and byBreed:IsA("Model") then
				return byBreed
			end
		end
		local fallback = previews:FindFirstChild("C001")
		if fallback and fallback:IsA("Model") then
			return fallback
		end
	end
	return nil
end

local function measureCoreExtents(clone: Model, fallbackExtents: Vector3): (Vector3, number)
	local minV = Vector3.new(math.huge, math.huge, math.huge)
	local maxV = Vector3.new(-math.huge, -math.huge, -math.huge)
	local found = false
	for _, d in ipairs(clone:GetDescendants()) do
		if d:IsA("BasePart") then
			local n = d.Name:lower()
			if not n:find("katana") and not n:find("scarf") and not n:find("tail") and not n:find("wing") and not n:find("scroll") and not n:find("shuriken") and not n:find("aura_") then
				found = true
				local cf = d.CFrame
				local hs = d.Size * 0.5
				local rx = math.abs(cf.RightVector.X) * hs.X + math.abs(cf.UpVector.X) * hs.Y + math.abs(cf.LookVector.X) * hs.Z
				local ry = math.abs(cf.RightVector.Y) * hs.X + math.abs(cf.UpVector.Y) * hs.Y + math.abs(cf.LookVector.Y) * hs.Z
				local rz = math.abs(cf.RightVector.Z) * hs.X + math.abs(cf.UpVector.Z) * hs.Y + math.abs(cf.LookVector.Z) * hs.Z
				local pos = cf.Position
				minV = Vector3.new(math.min(minV.X, pos.X - rx), math.min(minV.Y, pos.Y - ry), math.min(minV.Z, pos.Z - rz))
				maxV = Vector3.new(math.max(maxV.X, pos.X + rx), math.max(maxV.Y, pos.Y + ry), math.max(maxV.Z, pos.Z + rz))
			end
		end
	end
	if not found then
		return fallbackExtents, -fallbackExtents.Z * 0.5
	end
	return maxV - minV, minV.Z
end

local function classifyPartRole(name: string, localPos: Vector3): string
	local n = name:lower()
	if n:find("scarftail") then return "Scarf" end
	if n:find("wing_l") then return "WingL" end
	if n:find("wing_r") then return "WingR" end
	if n:find("aura_halo") or n:find("aura_star") or n:find("aura_orb") then return "Aura" end
	if n:find("tail") then return "Tail" end
	if n:find("ear_l") or n:find("innerear_l") or n:find("leftear") then return "EarL" end
	if n:find("ear_r") or n:find("innerear_r") or n:find("rightear") then return "EarR" end
	if n:find("_fl") or n:find("frontleft") then return "LegFL" end
	if n:find("_fr") or n:find("frontright") then return "LegFR" end
	if n:find("_bl") or n:find("backleft") then return "LegBL" end
	if n:find("_br") or n:find("backright") then return "LegBR" end
	if (n:find("haunch") or n:find("calf") or n:find("coronet") or n:find("clovenhoof") or n:find("leg")) then
		if localPos.Z < 0 then
			return if localPos.X < 0 then "LegFL" else "LegFR"
		else
			return if localPos.X < 0 then "LegBL" else "LegBR"
		end
	end
	return "Body"
end

local function buildPartRig(clone: Model): { PartRigEntry }
	local grouped: { [string]: { BasePart } } = {}
	local allParts: { BasePart } = {}
	for _, d in ipairs(clone:GetDescendants()) do
		if d:IsA("BasePart") then
			local role = classifyPartRole(d.Name, d.Position)
			grouped[role] = grouped[role] or {}
			table.insert(grouped[role], d)
			table.insert(allParts, d)
		end
	end

	local pivots: { [string]: Vector3 } = {}
	for role, list in pairs(grouped) do
		if role ~= "Body" then
			local minV = Vector3.new(math.huge, math.huge, math.huge)
			local maxV = Vector3.new(-math.huge, -math.huge, -math.huge)
			for _, p in ipairs(list) do
				local hs = p.Size * 0.5
				local pos = p.Position
				minV = Vector3.new(math.min(minV.X, pos.X - hs.X), math.min(minV.Y, pos.Y - hs.Y), math.min(minV.Z, pos.Z - hs.Z))
				maxV = Vector3.new(math.max(maxV.X, pos.X + hs.X), math.max(maxV.Y, pos.Y + hs.Y), math.max(maxV.Z, pos.Z + hs.Z))
			end
			local mid = (minV + maxV) * 0.5
			if role:sub(1, 3) == "Leg" then
				pivots[role] = Vector3.new(mid.X, maxV.Y - (maxV.Y - minV.Y) * 0.15, mid.Z)
			elseif role == "EarL" or role == "EarR" then
				pivots[role] = Vector3.new(mid.X, minV.Y + (maxV.Y - minV.Y) * 0.15, mid.Z)
			elseif role == "Tail" or role == "Scarf" then
				pivots[role] = Vector3.new(mid.X, mid.Y, minV.Z)
			elseif role == "WingL" then
				pivots[role] = Vector3.new(maxV.X, mid.Y, mid.Z)
			elseif role == "WingR" then
				pivots[role] = Vector3.new(minV.X, mid.Y, mid.Z)
			else
				pivots[role] = mid
			end
		end
	end

	local entries: { PartRigEntry } = {}
	for _, p in ipairs(allParts) do
		local role = classifyPartRole(p.Name, p.Position)
		table.insert(entries, {
			Part = p,
			BaseCF = p.CFrame,
			Role = role,
			Pivot = pivots[role] or Vector3.zero,
		})
	end
	return entries
end

local function preparePig(participant: PigParticipant, side: number, floorY: number): PreparedPig?
	local source = resolveSourceModel(participant)
	if not source then
		return nil
	end
	local clone, extents, bottomY = PigPortrait3D.CloneVisualPig(source)
	if not clone then
		return nil
	end

	local coreExtents, coreMinZ = measureCoreExtents(clone, extents)
	local maxCoreDim = math.max(coreExtents.X, coreExtents.Y, coreExtents.Z, 0.5)
	local targetDim = 2.15
	local scaleFactor = targetDim / maxCoreDim
	clone:ScaleTo(clone:GetScale() * scaleFactor)

	local scaledExtents = coreExtents * scaleFactor
	local scaledBottomY = bottomY * scaleFactor
	local frontDist = math.abs(coreMinZ) * scaleFactor
	local yaw = if side < 0 then -math.rad(100) else math.rad(100)
	local dirX = math.abs(math.sin(yaw))
	local touchX = math.max(0.56, dirX * frontDist + 0.01)
	local startX = touchX + 1.45
	local restY = floorY - scaledBottomY
	local headY = restY + scaledExtents.Y * 0.24

	return {
		Model = clone,
		Extents = scaledExtents,
		BottomY = scaledBottomY,
		FrontDist = frontDist,
		HeadY = headY,
		RestY = restY,
		TouchX = touchX,
		StartX = startX,
		Yaw = yaw,
		Parts = buildPartRig(clone),
	}
end

local function buildMeadowStage(floorY: number): Model
	local stage = Instance.new("Model")
	stage.Name = "BreedingMeadow"

	local grass = Instance.new("Part")
	grass.Name = "GrassTop"
	grass.Shape = Enum.PartType.Cylinder
	grass.Material = Enum.Material.SmoothPlastic
	grass.Color = C(124, 214, 102)
	grass.Size = Vector3.new(0.24, 6.9, 4.5)
	grass.CFrame = CFrame.new(0, floorY - 0.12, 0) * CFrame.Angles(0, 0, math.rad(90))
	grass.Anchored = true
	grass.CanCollide = false
	grass.CanQuery = false
	grass.CastShadow = false
	grass.Parent = stage

	local rim = Instance.new("Part")
	rim.Name = "RomanticRim"
	rim.Shape = Enum.PartType.Cylinder
	rim.Material = Enum.Material.SmoothPlastic
	rim.Color = C(255, 166, 210)
	rim.Size = Vector3.new(0.18, 7.15, 4.75)
	rim.CFrame = CFrame.new(0, floorY - 0.24, 0) * CFrame.Angles(0, 0, math.rad(90))
	rim.Anchored = true
	rim.CanCollide = false
	rim.CanQuery = false
	rim.CastShadow = false
	rim.Parent = stage

	local wood = Instance.new("Part")
	wood.Name = "WoodBase"
	wood.Shape = Enum.PartType.Cylinder
	wood.Material = Enum.Material.SmoothPlastic
	wood.Color = C(124, 76, 46)
	wood.Size = Vector3.new(0.28, 6.8, 4.4)
	wood.CFrame = CFrame.new(0, floorY - 0.40, 0) * CFrame.Angles(0, 0, math.rad(90))
	wood.Anchored = true
	wood.CanCollide = false
	wood.CanQuery = false
	wood.CastShadow = false
	wood.Parent = stage

	return stage
end

type Heart3D = {
	Model: Model,
	Parts: { { Part: BasePart, BaseCF: CFrame, BaseSize: Vector3 } },
}

local function buildSculptedHeart3D(): Heart3D
	local model = Instance.new("Model")
	model.Name = "Heart3D"
	local heartPink = C(255, 56, 132)
	local shineCol = C(255, 228, 242)

	local specs = {
		{ cf = CFrame.new(-0.16, 0.12, 0), sz = Vector3.new(0.42, 0.42, 0.34), col = heartPink },
		{ cf = CFrame.new(0.16, 0.12, 0), sz = Vector3.new(0.42, 0.42, 0.34), col = heartPink },
		{ cf = CFrame.new(-0.085, -0.07, 0) * CFrame.Angles(0, 0, math.rad(38)), sz = Vector3.new(0.34, 0.58, 0.32), col = heartPink },
		{ cf = CFrame.new(0.085, -0.07, 0) * CFrame.Angles(0, 0, math.rad(-38)), sz = Vector3.new(0.34, 0.58, 0.32), col = heartPink },
		{ cf = CFrame.new(0, 0.03, 0), sz = Vector3.new(0.36, 0.36, 0.35), col = heartPink },
		{ cf = CFrame.new(-0.20, 0.20, 0.145), sz = Vector3.new(0.115, 0.115, 0.09), col = shineCol },
	}

	local entries = {}
	for i, sp in ipairs(specs) do
		local p = Instance.new("Part")
		p.Name = "HeartPiece" .. i
		p.Shape = Enum.PartType.Ball
		p.Material = Enum.Material.SmoothPlastic
		p.Color = sp.col
		p.Size = sp.sz
		p.CFrame = sp.cf
		p.Anchored = true
		p.CanCollide = false
		p.CanQuery = false
		p.CastShadow = false
		p.Transparency = 1
		p.Parent = model
		table.insert(entries, { Part = p, BaseCF = sp.cf, BaseSize = sp.sz })
	end
	return { Model = model, Parts = entries }
end

local function updateHeart3D(heart: Heart3D, worldCF: CFrame, scale: number, transparency: number)
	for _, item in ipairs(heart.Parts) do
		item.Part.Size = item.BaseSize * scale
		item.Part.CFrame = worldCF * CFrame.new(item.BaseCF.Position * scale) * item.BaseCF.Rotation
		item.Part.Transparency = transparency
	end
end

local function projectPointToViewport(camCF: CFrame, fovDeg: number, aspect: number, worldPos: Vector3): Vector2
	local rel = camCF:PointToObjectSpace(worldPos)
	local depth = math.max(0.1, -rel.Z)
	local tanHalfY = math.tan(math.rad(fovDeg * 0.5))
	local tanHalfX = tanHalfY * math.max(0.2, aspect)
	local ndcX = rel.X / (depth * tanHalfX)
	local ndcY = rel.Y / (depth * tanHalfY)
	return Vector2.new(0.5 + 0.5 * ndcX, 0.5 - 0.5 * ndcY)
end

local function participantDetails(participant: PigParticipant, lang: string): (string, string)
	local breed = if participant.BreedId then BreedRegistry.ById[participant.BreedId] else nil
	local breedName = if breed then (if lang == "en" then breed.DisplayName else breed.DisplayNameTH) else ""
	local name = participant.Name
	if type(name) ~= "string" or name == "" then
		name = if breedName ~= "" then breedName else "Piggy"
	end
	local sex = if participant.Gender == "Male" then " (M)" elseif participant.Gender == "Female" then " (F)" else ""
	return name .. sex, breedName
end

function PigBreedingAnimationUI.Close()
	if activeSession then
		local session = activeSession
		activeSession = nil
		session.Cleanup()
	end
end

function PigBreedingAnimationUI.Play(options: PlayOptions)
	PigBreedingAnimationUI.Close()

	local lang = if options.Language == "en" then "en" else "th"
	local player = Players.LocalPlayer
	local parentGui: BasePlayerGui = options.ParentGui or player:WaitForChild("PlayerGui")
	local duration = options.Duration or 4.6

	local screen = Instance.new("ScreenGui")
	screen.Name = "PigBreedingAnimation"
	screen.ResetOnSpawn = false
	screen.IgnoreGuiInset = true
	screen.DisplayOrder = 35
	screen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	screen.Parent = parentGui

	local backdrop = Instance.new("Frame")
	backdrop.Name = "Backdrop"
	backdrop.Size = UDim2.fromScale(1, 1)
	backdrop.BackgroundColor3 = C(10, 12, 24)
	backdrop.BackgroundTransparency = 1
	backdrop.BorderSizePixel = 0
	backdrop.Active = true
	backdrop.ZIndex = 1
	backdrop.Parent = screen

	-- [BreedPopup 2026-12-15] Owner design: one painted panel image (ribbon, pastel stage,
	-- grass platform, female/male plates, centre heart, pink button) + text/3D layered on top.
	local cardW, cardH = 600, 444
	local card = Instance.new("ImageLabel")
	card.Name = "Card"
	card.AnchorPoint = Vector2.new(0.5, 0.5)
	card.Position = UDim2.fromScale(0.5, 0.5)
	card.Size = UDim2.fromOffset(cardW, cardH)
	card.BackgroundTransparency = 1
	card.Image = ASSETS.Panel
	card.ScaleType = Enum.ScaleType.Stretch
	card.Active = true
	card.ZIndex = 2
	card.Parent = screen
	local aspectC = Instance.new("UIAspectRatioConstraint")
	aspectC.AspectRatio = 1.352
	aspectC.Parent = card

	local cardScale = Instance.new("UIScale")
	cardScale.Scale = 0.6
	cardScale.Parent = card

	local function rectFrame(name: string, r: { number }, z: number): Frame
		local f = Instance.new("Frame")
		f.Name = name
		f.Position = UDim2.fromScale(r[1], r[2])
		f.Size = UDim2.fromScale(r[3], r[4])
		f.BackgroundTransparency = 1
		f.BorderSizePixel = 0
		f.ZIndex = z
		f.Parent = card
		return f
	end

	-- Female stands on the purple (left) plate, male on the blue (right) plate.
	local leftP: PigParticipant = options.PigA
	local rightP: PigParticipant = options.PigB
	if options.PigA.Gender ~= "Female" and (options.PigA.Gender == "Male" or options.PigB.Gender == "Female") then
		leftP, rightP = options.PigB, options.PigA
	end

	local titleLbl = Instance.new("TextLabel")
	titleLbl.Name = "Title"
	titleLbl.Position = UDim2.fromScale(LAYOUT.Title[1], LAYOUT.Title[2])
	titleLbl.Size = UDim2.fromScale(LAYOUT.Title[3], LAYOUT.Title[4])
	titleLbl.BackgroundTransparency = 1
	titleLbl.Font = Enum.Font.GothamBlack
	titleLbl.TextSize = 26
	titleLbl.TextColor3 = Color3.new(1, 1, 1)
	titleLbl.Text = if lang == "en" then "Breeding Started!" else "ผสมพันธุ์สำเร็จ!"
	titleLbl.ZIndex = 6
	titleLbl.Parent = card
	fitText(titleLbl, 14, 26)
	addStroke(titleLbl, C(150, 22, 86), 2.6, Enum.ApplyStrokeMode.Contextual)

	-- Rarity flair: Epic+ pairs get the star badge + winged heart beside the ribbon
	local bestRank = 0
	for _, p in ipairs({ leftP, rightP }) do
		local info = if p.BreedId then BreedRegistry.ById[p.BreedId] else nil
		local rk = (info and RARITY_RANK[tostring(info.Rarity)]) or 0
		if rk > bestRank then bestRank = rk end
	end
	local flairIcons: { ImageLabel } = {}
	if bestRank >= RARITY_RANK.Epic then
		for _, spec in ipairs({
			{ "StarBadge", ASSETS.StarBadge, 0.175, 0.085 },
			{ "WingedHeart", ASSETS.WingedHeart, 0.825, 0.105 },
		}) do
			local ic = Instance.new("ImageLabel")
			ic.Name = spec[1]
			ic.AnchorPoint = Vector2.new(0.5, 0.5)
			ic.Position = UDim2.fromScale(spec[3], 0.115)
			ic.Size = UDim2.fromScale(spec[4], 0.115)
			ic.BackgroundTransparency = 1
			ic.Image = spec[2]
			ic.ScaleType = Enum.ScaleType.Fit
			ic.ZIndex = 7
			ic.Parent = card
			table.insert(flairIcons, ic)
		end
	end

	-- 3D stage (transparent: pigs stand on the painted grass platform)
	local stageFrame = rectFrame("Stage", LAYOUT.Stage, 4)
	stageFrame.ClipsDescendants = true

	local bigHeart = Instance.new("ImageLabel")
	bigHeart.Name = "BigHeart"
	bigHeart.AnchorPoint = Vector2.new(0.5, 0.5)
	bigHeart.Position = UDim2.fromScale(0.5, 0.30)
	bigHeart.Size = UDim2.fromScale(0.16, 0.40)
	bigHeart.BackgroundTransparency = 1
	bigHeart.Image = ASSETS.Heart
	bigHeart.ScaleType = Enum.ScaleType.Fit
	bigHeart.ImageTransparency = 1
	bigHeart.ZIndex = 4
	bigHeart.Parent = stageFrame

	local viewport = Instance.new("ViewportFrame")
	viewport.Name = "Viewport"
	viewport.Size = UDim2.fromScale(1, 1)
	viewport.BackgroundTransparency = 1
	viewport.Ambient = C(214, 200, 222)
	viewport.LightColor = C(255, 250, 238)
	viewport.LightDirection = Vector3.new(0.35, -0.5, 0.9)
	viewport.ZIndex = 5
	viewport.Parent = stageFrame

	local world = Instance.new("WorldModel")
	world.Name = "World"
	world.Parent = viewport

	local fov = 34
	local camStartPos = Vector3.new(0, 0.88, 6.95)
	local camEndPos = Vector3.new(0, 0.72, 6.18)
	local camLook = Vector3.new(0, 0.02, 0)
	local cam = Instance.new("Camera")
	cam.Name = "BreedingCamera"
	cam.FieldOfView = fov
	cam.CFrame = CFrame.lookAt(camStartPos, camLook)
	cam.Parent = viewport
	viewport.CurrentCamera = cam

	local floorY = -0.82
	local pigA = preparePig(leftP, -1, floorY)
	local pigB = preparePig(rightP, 1, floorY)
	if pigA then
		pigA.Model.Parent = world
	end
	if pigB then
		pigB.Model.Parent = world
	end

	local fxLayer = Instance.new("Frame")
	fxLayer.Name = "HeartFXLayer"
	fxLayer.Size = UDim2.fromScale(1, 1)
	fxLayer.BackgroundTransparency = 1
	fxLayer.ZIndex = 8
	fxLayer.Parent = stageFrame

	local stageAspect = (LAYOUT.Stage[3] * cardW) / (LAYOUT.Stage[4] * cardH)
	local headMeetY = if pigA and pigB
		then (pigA.HeadY + pigB.HeadY) * 0.5 + 0.30
		elseif pigA then pigA.HeadY + 0.30
		elseif pigB then pigB.HeadY + 0.30
		else 0.30
	local heartWorldBase = Vector3.new(0, headMeetY, 0.24)
	local endCamCF = CFrame.lookAt(camEndPos, camLook)
	local heartAnchor2D = projectPointToViewport(endCamCF, fov, stageAspect, heartWorldBase)

	local function makeRippleRing(color: Color3, thick: number): (Frame, UIStroke)
		local r = Instance.new("Frame")
		r.AnchorPoint = Vector2.new(0.5, 0.5)
		r.Position = UDim2.fromScale(heartAnchor2D.X, heartAnchor2D.Y)
		r.Size = UDim2.fromOffset(24, 24)
		r.BackgroundTransparency = 1
		r.BorderSizePixel = 0
		r.Visible = false
		r.ZIndex = 8
		r.Parent = fxLayer
		addCorner(r, 999)
		local st = addStroke(r, color, thick, Enum.ApplyStrokeMode.Border)
		return r, st
	end

	local ring1, ring1Stroke = makeRippleRing(C(255, 108, 174), 4)
	local ring2, ring2Stroke = makeRippleRing(C(255, 224, 134), 3)

	-- Name plates (painted plates already carry the female / male symbols)
	local function buildPlateText(participant: PigParticipant, r: { number })
		local titleTxt, breedTxt = participantDetails(participant, lang)
		local plate = rectFrame("Plate", r, 6)
		local nLbl = Instance.new("TextLabel")
		nLbl.Name = "PigName"
		nLbl.Position = UDim2.fromScale(0.02, 0.04)
		nLbl.Size = UDim2.fromScale(0.96, 0.56)
		nLbl.BackgroundTransparency = 1
		nLbl.Font = Enum.Font.GothamBlack
		nLbl.TextSize = 17
		nLbl.TextColor3 = C(255, 236, 150)
		nLbl.Text = titleTxt
		nLbl.TextTruncate = Enum.TextTruncate.AtEnd
		nLbl.ZIndex = 7
		nLbl.Parent = plate
		fitText(nLbl, 10, 18)
		addStroke(nLbl, C(40, 20, 50), 1.4, Enum.ApplyStrokeMode.Contextual)
		local bLbl = Instance.new("TextLabel")
		bLbl.Name = "BreedName"
		bLbl.Position = UDim2.fromScale(0.02, 0.58)
		bLbl.Size = UDim2.fromScale(0.96, 0.38)
		bLbl.BackgroundTransparency = 1
		bLbl.Font = Enum.Font.GothamBold
		bLbl.TextSize = 13
		bLbl.TextColor3 = C(236, 240, 252)
		bLbl.Text = breedTxt
		bLbl.TextTruncate = Enum.TextTruncate.AtEnd
		bLbl.ZIndex = 7
		bLbl.Parent = plate
		fitText(bLbl, 9, 14)
	end
	buildPlateText(leftP, LAYOUT.FemalePlate)
	buildPlateText(rightP, LAYOUT.MalePlate)

	local midHeart = Instance.new("ImageLabel")
	midHeart.Name = "MidHeart"
	midHeart.Position = UDim2.fromScale(LAYOUT.CenterHeart[1], LAYOUT.CenterHeart[2])
	midHeart.Size = UDim2.fromScale(LAYOUT.CenterHeart[3], LAYOUT.CenterHeart[4])
	midHeart.BackgroundTransparency = 1
	midHeart.Image = ASSETS.Heart
	midHeart.ScaleType = Enum.ScaleType.Fit
	midHeart.ImageTransparency = 1
	midHeart.ZIndex = 6
	midHeart.Parent = card
	local midHeartScale = Instance.new("UIScale")
	midHeartScale.Parent = midHeart

	local subLbl = Instance.new("TextLabel")
	subLbl.Name = "Subtitle"
	subLbl.Position = UDim2.fromScale(LAYOUT.Status[1], LAYOUT.Status[2])
	subLbl.Size = UDim2.fromScale(LAYOUT.Status[3], LAYOUT.Status[4])
	subLbl.BackgroundTransparency = 1
	subLbl.Font = Enum.Font.GothamBold
	subLbl.TextSize = 15
	subLbl.TextColor3 = C(255, 232, 246)
	subLbl.Text = if lang == "en"
		then "Pregnancy started! A new piglet is on the way!"
		else "เริ่มตั้งท้องแล้ว! รอน้องหมูน้อยเกิดได้เลย"
	subLbl.ZIndex = 6
	subLbl.Parent = card
	fitText(subLbl, 10, 16)
	addStroke(subLbl, C(48, 22, 70), 1.2, Enum.ApplyStrokeMode.Contextual)

	-- Transparent button over the painted pink button
	local okBtn = Instance.new("TextButton")
	okBtn.Name = "CloseBtn"
	okBtn.Position = UDim2.fromScale(LAYOUT.Button[1], LAYOUT.Button[2])
	okBtn.Size = UDim2.fromScale(LAYOUT.Button[3], LAYOUT.Button[4])
	okBtn.BackgroundTransparency = 1
	okBtn.BorderSizePixel = 0
	okBtn.AutoButtonColor = false
	okBtn.Font = Enum.Font.GothamBlack
	okBtn.TextSize = 20
	okBtn.TextColor3 = Color3.new(1, 1, 1)
	okBtn.Text = if lang == "en" then "Lovely!" else "น่ารักมาก!"
	okBtn.ZIndex = 7
	okBtn.Parent = card
	addStroke(okBtn, C(150, 22, 86), 2, Enum.ApplyStrokeMode.Contextual)
	fitText(okBtn, 12, 21)
	local okBtnScale = Instance.new("UIScale")
	okBtnScale.Parent = okBtn

	local progressTrack = Instance.new("Frame")
	progressTrack.Name = "TimerTrack"
	progressTrack.AnchorPoint = Vector2.new(0.5, 1)
	progressTrack.Position = UDim2.new(0.5, 0, 1, -6)
	progressTrack.Size = UDim2.new(0.78, 0, 0, 4)
	progressTrack.BackgroundColor3 = C(152, 34, 84)
	progressTrack.BackgroundTransparency = 0.35
	progressTrack.BorderSizePixel = 0
	progressTrack.ZIndex = 8
	progressTrack.Parent = okBtn
	addCorner(progressTrack, 2)

	local progressFill = Instance.new("Frame")
	progressFill.Name = "TimerFill"
	progressFill.Size = UDim2.fromScale(1, 1)
	progressFill.BackgroundColor3 = C(255, 236, 150)
	progressFill.BackgroundTransparency = 0.05
	progressFill.BorderSizePixel = 0
	progressFill.ZIndex = 9
	progressFill.Parent = progressTrack
	addCorner(progressFill, 2)

	-- Responsive: popup fits inside ~90% of the screen (phones 800x360 included)
	local baseScale = 1
	local function updateLayoutScale()
		local camMain = workspace.CurrentCamera
		local topInset, botInset = GuiService:GetGuiInset()
		local w = screen.AbsoluteSize.X
		local h = screen.AbsoluteSize.Y
		if (w < 40 or h < 40) and camMain then
			w = camMain.ViewportSize.X
			h = math.max(40, camMain.ViewportSize.Y - topInset.Y - botInset.Y)
		end
		if w < 40 or h < 40 then return end
		baseScale = math.clamp(math.min((w * 0.9) / cardW, (h * 0.9) / cardH), 0.36, 1.15)
		cardScale.Scale = baseScale
	end
	updateLayoutScale()
	cardScale.Scale = baseScale * 0.55

	-- Pop-In Tweens
	TweenService:Create(backdrop, TweenInfo.new(0.24, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
		BackgroundTransparency = 0.42,
	}):Play()
	TweenService:Create(cardScale, TweenInfo.new(0.36, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
		Scale = baseScale,
	}):Play()

	-- Floating Mini Heart & Sparkle Spawner
	local rng = Random.new()
	local fxIcons = { ASSETS.Heart, ASSETS.HeartCluster, ASSETS.Sparkle, ASSETS.Heart }
	local function spawnTwinkle()
		if not screen.Parent then return end
		local tw = Instance.new("ImageLabel")
		tw.AnchorPoint = Vector2.new(0.5, 0.5)
		tw.Position = UDim2.fromScale(rng:NextNumber(0.08, 0.92), rng:NextNumber(0.08, 0.55))
		local sz = rng:NextInteger(16, 28)
		tw.Size = UDim2.fromOffset(sz, sz)
		tw.BackgroundTransparency = 1
		tw.Image = ASSETS.Sparkle
		tw.ScaleType = Enum.ScaleType.Fit
		tw.ImageTransparency = 1
		tw.ZIndex = 9
		tw.Parent = fxLayer
		TweenService:Create(tw, TweenInfo.new(0.35, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { ImageTransparency = 0.05, Rotation = 25 }):Play()
		task.delay(0.45, function()
			if tw.Parent then
				TweenService:Create(tw, TweenInfo.new(0.5, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { ImageTransparency = 1, Rotation = 60 }):Play()
			end
		end)
		task.delay(1.0, function()
			if tw.Parent then tw:Destroy() end
		end)
	end
	local function spawnFloatingHearts(count: number, origin2D: Vector2)
		for i = 1, count do
			if not screen.Parent then return end
			local mini = Instance.new("ImageLabel")
			mini.AnchorPoint = Vector2.new(0.5, 0.5)
			local startOffX = rng:NextNumber(-0.08, 0.08)
			local startOffY = rng:NextNumber(-0.04, 0.04)
			mini.Position = UDim2.fromScale(origin2D.X + startOffX, origin2D.Y + startOffY)
			local sz = rng:NextInteger(22, 34)
			mini.Size = UDim2.fromOffset(sz, sz)
			mini.BackgroundTransparency = 1
			mini.Image = fxIcons[((i - 1) % #fxIcons) + 1]
			mini.ScaleType = Enum.ScaleType.Fit
			mini.Rotation = rng:NextNumber(-20, 20)
			mini.ZIndex = 9
			mini.Parent = fxLayer

			local endOffX = startOffX + rng:NextNumber(-0.18, 0.18)
			local endOffY = startOffY - rng:NextNumber(0.24, 0.44)
			local life = rng:NextNumber(1.0, 1.6)
			TweenService:Create(mini, TweenInfo.new(life, Enum.EasingStyle.Cubic, Enum.EasingDirection.Out), {
				Position = UDim2.fromScale(origin2D.X + endOffX, origin2D.Y + endOffY),
				ImageTransparency = 1,
				Rotation = mini.Rotation + rng:NextNumber(-28, 28),
			}):Play()
			task.delay(life + 0.05, function()
				if mini.Parent then
					mini:Destroy()
				end
			end)
		end
	end

	local function triggerRing(ring: Frame, st: UIStroke, maxPx: number, timeLen: number)
		ring.Visible = true
		ring.Size = UDim2.fromOffset(22, 22)
		st.Transparency = 0
		TweenService:Create(ring, TweenInfo.new(timeLen, Enum.EasingStyle.Cubic, Enum.EasingDirection.Out), {
			Size = UDim2.fromOffset(maxPx, maxPx),
		}):Play()
		TweenService:Create(st, TweenInfo.new(timeLen, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
			Transparency = 1,
		}):Play()
	end

	-- Animation State
	local cleaned = false
	local startTime = os.clock()
	local firstBoopTriggered = false
	local secondBoopTriggered = false
	local nextAmbientSparkle = 0.25
	local renderConn: RBXScriptConnection? = nil
	local sizeConn: RBXScriptConnection? = nil
	local keyConn: RBXScriptConnection? = nil

	local function cleanup()
		if cleaned then return end
		cleaned = true
		if renderConn then renderConn:Disconnect(); renderConn = nil end
		if sizeConn then sizeConn:Disconnect(); sizeConn = nil end
		if keyConn then keyConn:Disconnect(); keyConn = nil end
		if screen.Parent then screen:Destroy() end
		if activeSession and activeSession.Cleanup == cleanup then
			activeSession = nil
		end
		if options.OnClosed then
			task.spawn(options.OnClosed)
		end
	end

	local closingAnim = false
	local function closeWithFade()
		if cleaned or closingAnim then return end
		closingAnim = true
		TweenService:Create(backdrop, TweenInfo.new(0.20), { BackgroundTransparency = 1 }):Play()
		TweenService:Create(cardScale, TweenInfo.new(0.20, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
			Scale = baseScale * 0.86,
		}):Play()
		task.delay(0.21, cleanup)
	end

	activeSession = { Cleanup = cleanup }
	sizeConn = screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(updateLayoutScale)
	okBtn.Activated:Connect(closeWithFade)
	backdrop.InputBegan:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
			closeWithFade()
		end
	end)
	keyConn = UserInputService.InputBegan:Connect(function(input, processed)
		if processed then return end
		if input.KeyCode == Enum.KeyCode.Escape or input.KeyCode == Enum.KeyCode.ButtonB then
			closeWithFade()
		end
	end)

	local function posePig(p: PreparedPig?, side: number, t: number)
		if not p then return end

		-- Continuous smooth timeline (zero velocity snaps between phases)
		local approachU = smoother01((t - 0.22) / 0.90)
		local xBase = p.StartX + (p.TouchX - p.StartX) * approachU

		-- Anticipation dip -> Hop 1 -> Hop 2 -> Kiss 1 recoil -> Kiss 2 -> Cozy bob
		local crouch = -0.055 * bell(t, 0.04, 0.28)
		local hop1 = 0.42 * bell(t, 0.26, 0.72)
		local hop2 = 0.34 * bell(t, 0.70, 1.15)
		local kiss1RecoilX = 0.05 * bell(t, 1.20, 1.54)
		local kiss2LeanX = -0.03 * bell(t, 1.62, 1.94)
		local cozyWeight = smoother01((t - 1.95) / 0.45)
		local cozyBob = cozyWeight * (0.045 * (1 - math.cos((t - 1.95) * 4.2)) * 0.5)
		local cozyNuzzleX = cozyWeight * (0.025 * math.sin((t - 1.95) * 2.8))

		local x = side * (xBase + kiss1RecoilX + kiss2LeanX + cozyNuzzleX)
		local y = p.RestY + crouch + hop1 + hop2 + cozyBob

		-- Smooth pitch (dip on crouch, tilt forward into hops & nose-kisses, gentle lift on joy)
		local pitch = math.rad(5) * bell(t, 0.04, 0.28)
			+ math.rad(7) * math.sin(math.pi * 2 * math.clamp((t - 0.26) / 0.88, 0, 1)) * bell(t, 0.24, 1.16)
			+ math.rad(9) * bell(t, 1.06, 1.32)
			- math.rad(7) * bell(t, 1.28, 1.60)
			+ math.rad(8) * bell(t, 1.62, 1.94)
			+ cozyWeight * math.rad(3.5) * math.sin((t - 1.95) * 4.2)

		-- Affectionate head/body tilt toward camera during kisses & cozy sway
		local roll = side * (
			math.rad(6) * bell(t, 1.12, 1.56)
			+ math.rad(8) * bell(t, 1.58, 2.02)
			+ cozyWeight * math.rad(3.5) * math.sin((t - 1.95) * 2.1)
		)

		-- Articulated limb, ear, tail & wing motion
		local legSwingAmp = math.rad(28) * (bell(t, 0.24, 1.16) + 0.35 * bell(t, 1.54, 1.98))
		local legSwing = math.sin(t * 14.5) * legSwingAmp
		local earPerk = math.rad(16) * (bell(t, 1.14, 1.58) + bell(t, 1.64, 2.04)) + math.rad(5) * math.sin(t * 7.5 + side)
		local tailSpeed = if t >= 1.15 then 14.0 else 8.0
		local tailAmp = if t >= 1.15 then math.rad(22) else math.rad(12)
		local tailWag = math.sin(t * tailSpeed + side) * tailAmp
		local wingFlap = math.sin(t * 9.5) * math.rad(16 + 10 * bell(t, 1.10, 2.00))

		local modelCF = CFrame.new(x, y, 0)
			* CFrame.Angles(0, p.Yaw, 0)
			* CFrame.Angles(pitch, 0, roll)

		for _, entry in ipairs(p.Parts) do
			local role = entry.Role
			local animOffset = CFrame.identity
			if role == "LegFL" or role == "LegBR" then
				local pv = entry.Pivot
				animOffset = CFrame.new(pv) * CFrame.Angles(legSwing, 0, 0) * CFrame.new(-pv)
			elseif role == "LegFR" or role == "LegBL" then
				local pv = entry.Pivot
				animOffset = CFrame.new(pv) * CFrame.Angles(-legSwing, 0, 0) * CFrame.new(-pv)
			elseif role == "EarL" then
				local pv = entry.Pivot
				animOffset = CFrame.new(pv) * CFrame.Angles(earPerk * 0.5, 0, earPerk) * CFrame.new(-pv)
			elseif role == "EarR" then
				local pv = entry.Pivot
				animOffset = CFrame.new(pv) * CFrame.Angles(earPerk * 0.5, 0, -earPerk) * CFrame.new(-pv)
			elseif role == "Tail" or role == "Scarf" then
				local pv = entry.Pivot
				animOffset = CFrame.new(pv) * CFrame.Angles(0, tailWag, 0) * CFrame.new(-pv)
			elseif role == "WingL" then
				local pv = entry.Pivot
				animOffset = CFrame.new(pv) * CFrame.Angles(0, 0, wingFlap) * CFrame.new(-pv)
			elseif role == "WingR" then
				local pv = entry.Pivot
				animOffset = CFrame.new(pv) * CFrame.Angles(0, 0, -wingFlap) * CFrame.new(-pv)
			elseif role == "Aura" then
				animOffset = CFrame.new(0, math.sin(t * 3.4) * 0.05, 0)
			end
			entry.Part.CFrame = modelCF * animOffset * entry.BaseCF
		end
	end

	-- Set initial pose immediately
	posePig(pigA, -1, 0)
	posePig(pigB, 1, 0)

	renderConn = RunService.RenderStepped:Connect(function()
		if cleaned then return end
		local t = os.clock() - startTime

		-- Smooth cinematic camera push-in
		local camU = smoother01((t - 0.15) / 1.35)
		local camPos = camStartPos:Lerp(camEndPos, camU)
		local camCF = CFrame.lookAt(camPos, camLook)
		cam.CFrame = camCF

		posePig(pigA, -1, t)
		posePig(pigB, 1, t)

		local curHeart2D = projectPointToViewport(camCF, fov, stageAspect, heartWorldBase)

		if t >= 1.15 and not firstBoopTriggered then
			firstBoopTriggered = true
			triggerRing(ring1, ring1Stroke, 185, 0.65)
			triggerRing(ring2, ring2Stroke, 145, 0.52)
			spawnFloatingHearts(9, curHeart2D)
		end
		if t >= 1.72 and not secondBoopTriggered then
			secondBoopTriggered = true
			triggerRing(ring2, ring2Stroke, 160, 0.55)
			spawnFloatingHearts(7, curHeart2D)
		end

		-- Ambient twinkles across the stage from the start
		if t >= nextAmbientSparkle and t < duration - 0.6 then
			nextAmbientSparkle = t + 0.45
			spawnTwinkle()
			if t >= 1.15 then
				spawnFloatingHearts(2, curHeart2D)
			end
		end

		if t >= 1.15 then
			local ht = t - 1.15
			local pop = if ht < 0.42 then outBack(ht / 0.42) else 1.0
			local pulse = 1.0 + math.sin(ht * 5.2) * 0.08
			bigHeart.ImageTransparency = math.clamp(1 - ht / 0.25, 0, 1)
			bigHeart.Size = UDim2.fromScale(0.16 * pop * pulse, 0.40 * pop * pulse)
			bigHeart.Rotation = math.sin(ht * 2.2) * 6
			midHeart.ImageTransparency = math.clamp(1 - ht / 0.3, 0, 1)
			midHeartScale.Scale = 1.0 + math.sin(ht * 5.2 + 1.2) * 0.10
		end

		for i, ic in ipairs(flairIcons) do
			ic.Rotation = math.sin(t * 2.0 + i * 1.7) * 8
		end
		okBtnScale.Scale = 1.0 + math.sin(t * 4.0) * 0.025

		-- Bottom timer progress bar
		local remainRatio = math.clamp(1 - (t / duration), 0, 1)
		progressFill.Size = UDim2.fromScale(remainRatio, 1)

		if t >= duration then
			closeWithFade()
		end
	end)
end

return PigBreedingAnimationUI

