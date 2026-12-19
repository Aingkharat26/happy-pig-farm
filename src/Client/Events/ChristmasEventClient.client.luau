--[[
    ChristmasEventClient (LocalScript, StarterPlayerScripts) — Santa sleigh event, client side. 2026-12-13
    - Timer card (top centre, tap to collapse) + warning banner + optional sounds (EventAssets.Sounds: JingleBells/HoHoHo/Collect)
    - Active: night lighting + aurora + snow, ChristmasLight-tagged parts glow; restored on Cleanup
    - Sleigh: local clone of EventAssets.SantaSleigh in CurrentCamera, constant-speed Catmull-Rom loop through
      Workspace.SleighWaypoints.Point1..N (45 s per lap, phase from server time so every player sees the same spot),
      banking from yaw rate, swoop-in at start, climb away on Cleanup. Reindeer gallop by Bone.Transform.
    - Pickup VFX from ItemCollectedVFX. Server: ServerScriptService.ChristmasEventServer.
]]

local CollectionService = game:GetService("CollectionService")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local player = Players.LocalPlayer
local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local StateRemote = Remotes:WaitForChild("EventStateChanged") :: RemoteEvent
local VFXRemote = Remotes:WaitForChild("ItemCollectedVFX") :: RemoteEvent
local Assets = ReplicatedStorage:WaitForChild("EventAssets")

local LAP_TIME = 45
local MAX_BANK = math.rad(32)
local SWOOP_TIME = 5
local LEAVE_TIME = 8
local PERIOD_MIN = 30

local current = {
	state = ReplicatedStorage:GetAttribute("SantaEvent_State") or "Waiting",
	eventStartsAt = ReplicatedStorage:GetAttribute("SantaEvent_EventStartsAt") or 0,
	phaseEndsAt = ReplicatedStorage:GetAttribute("SantaEvent_PhaseEndsAt") or 0,
	quota = ReplicatedStorage:GetAttribute("SantaEvent_Quota") or 20,
}

local function now(): number
	return Workspace:GetServerTimeNow()
end

local function fmt(seconds: number): string
	seconds = math.max(0, math.floor(seconds))
	local h, m, s = seconds // 3600, (seconds % 3600) // 60, seconds % 60
	if h > 0 then
		return string.format("%d:%02d:%02d", h, m, s)
	end
	return string.format("%02d:%02d", m, s)
end

local function playSound(name: string, volume: number?)
	local folder = Assets:FindFirstChild("Sounds")
	local s = folder and folder:FindFirstChild(name)
	if s and s:IsA("Sound") then
		local c = s:Clone()
		c.Volume = volume or c.Volume
		c.Parent = Workspace.CurrentCamera
		c:Play()
		c.Ended:Once(function()
			c:Destroy()
		end)
		return c
	end
	return nil
end

-- ================================================================== UI
local BANNER_IMAGE = "rbxassetid://132659231632749"
local SANTA_ICON_IMAGE = "rbxassetid://104403477386319"

local gui = Instance.new("ScreenGui")
gui.Name = "ChristmasEventUI"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = true -- card sits at the very top centre, beside the Roblox top bar buttons
-- [MobileLayout 2026-12-14] 21 = just under the HUD (22) and every shop/modal window (22+),
-- so the timer card no longer paints on top of open panels.
gui.DisplayOrder = 21
gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
gui.Parent = player:WaitForChild("PlayerGui")

local card = Instance.new("ImageButton")
card.Name = "TimerCard"
card.AutoButtonColor = false
card.AnchorPoint = Vector2.new(0.5, 0)
card.Position = UDim2.new(0.5, 0, 0, 6)
card.Size = UDim2.fromOffset(296, 104)
card.BackgroundTransparency = 1
card.Image = BANNER_IMAGE
card.ScaleType = Enum.ScaleType.Stretch
card.Parent = gui

-- [MobileLayout 2026-12-14] shrink the card on phones so it fits between the top-bar
-- buttons and the coin/candy pills; re-evaluated whenever the viewport changes.
local cardScale = Instance.new("UIScale")
cardScale.Parent = card
local function fitCard()
	local cam = Workspace.CurrentCamera
	if not cam then return end
	local vp = cam.ViewportSize
	local s = 1
	if vp.Y < 560 then
		s = math.clamp(vp.Y / 540, 0.62, 0.8)
	end
	-- never wider than 34% of the screen (leaves room for pills on the right / buttons on the left)
	s = math.min(s, (vp.X * 0.34) / 296)
	cardScale.Scale = math.max(s, 0.5)
end
fitCard()
if Workspace.CurrentCamera then
	Workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(fitCard)
end

local activeTint = Instance.new("Frame")
activeTint.Name = "ActiveTint"
activeTint.AnchorPoint = Vector2.new(0.5, 0.5)
activeTint.Position = UDim2.fromScale(0.5, 0.53)
activeTint.Size = UDim2.new(1, -24, 1, -24)
activeTint.BackgroundColor3 = Color3.fromRGB(22, 108, 56)
activeTint.BackgroundTransparency = 1
activeTint.BorderSizePixel = 0
activeTint.ZIndex = 1
activeTint.Parent = card
Instance.new("UICorner", activeTint).CornerRadius = UDim.new(0, 12)

local santaIcon = Instance.new("ImageLabel")
santaIcon.Name = "SantaIcon"
santaIcon.BackgroundTransparency = 1
santaIcon.AnchorPoint = Vector2.new(0, 0.5)
santaIcon.Position = UDim2.new(0, 15, 0.52, 0)
santaIcon.Size = UDim2.fromOffset(72, 72)
santaIcon.Image = SANTA_ICON_IMAGE
santaIcon.ScaleType = Enum.ScaleType.Fit
santaIcon.ZIndex = 3
santaIcon.Parent = card

local function mkLabel(name: string, y: number, h: number, color: Color3, font: Enum.Font): TextLabel
	local t = Instance.new("TextLabel")
	t.Name = name
	t.BackgroundTransparency = 1
	t.Position = UDim2.new(0, 88, 0, y)
	t.Size = UDim2.new(1, -104, 0, h)
	t.Font = font
	t.TextScaled = true
	t.TextColor3 = color
	t.Text = ""
	t.ZIndex = 3
	t.Parent = card
	local s = Instance.new("UIStroke", t)
	s.Thickness = 1.6
	s.Color = Color3.fromRGB(72, 12, 16)
	return t
end
local title = mkLabel("Title", 13, 19, Color3.fromRGB(255, 245, 220), Enum.Font.FredokaOne)
title.Text = "อีเว้นท์รถลากซานต้า"
local big = mkLabel("Count", 32, 38, Color3.fromRGB(255, 222, 92), Enum.Font.FredokaOne)
local sub = mkLabel("Sub", 71, 17, Color3.fromRGB(255, 238, 206), Enum.Font.GothamBold)

local collapsed = false
card.Activated:Connect(function()
	collapsed = not collapsed
	TweenService:Create(card, TweenInfo.new(0.25, Enum.EasingStyle.Quad), {
		Size = if collapsed then UDim2.fromOffset(176, 52) else UDim2.fromOffset(296, 104),
	}):Play()
	TweenService:Create(santaIcon, TweenInfo.new(0.25, Enum.EasingStyle.Quad), {
		Size = if collapsed then UDim2.fromOffset(34, 34) else UDim2.fromOffset(72, 72),
		Position = if collapsed then UDim2.new(0, 12, 0.52, 0) else UDim2.new(0, 15, 0.52, 0),
	}):Play()
	if collapsed then
		title.AnchorPoint = Vector2.new(0, 0.5)
		title.Position = UDim2.new(0, 48, 0.52, 0)
		title.Size = UDim2.new(1, -60, 0, 24)
	else
		title.AnchorPoint = Vector2.new(0, 0)
		title.Position = UDim2.new(0, 88, 0, 13)
		title.Size = UDim2.new(1, -104, 0, 19)
	end
	big.Visible = not collapsed
	sub.Visible = not collapsed
end)

local banner = Instance.new("ImageLabel")
banner.Name = "WarningBanner"
banner.AnchorPoint = Vector2.new(0.5, 0)
banner.Position = UDim2.new(0.5, 0, 0, 114)
banner.Size = UDim2.fromOffset(540, 54)
banner.BackgroundColor3 = Color3.fromRGB(132, 24, 34)
banner.BackgroundTransparency = 0.08
banner.BorderSizePixel = 0
banner.ClipsDescendants = true
banner.Image = BANNER_IMAGE
banner.ScaleType = Enum.ScaleType.Stretch
banner.Visible = false
banner.Parent = gui
local bannerCorner = Instance.new("UICorner")
bannerCorner.CornerRadius = UDim.new(0, 14)
bannerCorner.Parent = banner
local bannerBorder = Instance.new("UIStroke")
bannerBorder.Color = Color3.fromRGB(246, 198, 92)
bannerBorder.Thickness = 2.2
bannerBorder.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
bannerBorder.Parent = banner
local bannerScale = Instance.new("UIScale")
bannerScale.Parent = banner
-- keep the warning banner directly under the (scaled) timer card and inside the screen width
local function fitBanner()
	local cam = Workspace.CurrentCamera
	if not cam then return end
	local vp = cam.ViewportSize
	bannerScale.Scale = math.clamp(math.min(1, (vp.X - 40) / 540, cardScale.Scale + 0.1), 0.5, 1)
	banner.Position = UDim2.new(0.5, 0, 0, 6 + math.ceil(104 * cardScale.Scale) + 6)
end
fitBanner()
cardScale:GetPropertyChangedSignal("Scale"):Connect(fitBanner)

local bannerText = Instance.new("TextLabel")
bannerText.Name = "BannerText"
bannerText.BackgroundTransparency = 1
bannerText.Position = UDim2.fromOffset(22, 6)
bannerText.Size = UDim2.new(1, -44, 1, -12)
bannerText.TextColor3 = Color3.fromRGB(255, 246, 224)
bannerText.Font = Enum.Font.FredokaOne
bannerText.TextScaled = true
bannerText.TextWrapped = true
bannerText.Text = ""
bannerText.ZIndex = 2
bannerText.Parent = banner
local bannerSizeLimit = Instance.new("UITextSizeConstraint")
bannerSizeLimit.MinTextSize = 12
bannerSizeLimit.MaxTextSize = 22
bannerSizeLimit.Parent = bannerText
local bannerStroke = Instance.new("UIStroke", bannerText)
bannerStroke.Thickness = 1.6
bannerStroke.Color = Color3.fromRGB(72, 12, 16)

local bannerSeq = 0
local function showBanner(text: string, seconds: number)
	bannerSeq += 1
	local mySeq = bannerSeq
	bannerText.Text = text
	banner.Visible = true
	banner.BackgroundTransparency = 0.08
	banner.ImageTransparency = 0
	bannerBorder.Transparency = 0
	bannerText.TextTransparency = 0
	bannerStroke.Transparency = 0
	task.delay(seconds, function()
		if bannerSeq == mySeq then
			TweenService:Create(banner, TweenInfo.new(0.6), { BackgroundTransparency = 1, ImageTransparency = 1 }):Play()
			TweenService:Create(bannerBorder, TweenInfo.new(0.6), { Transparency = 1 }):Play()
			TweenService:Create(bannerText, TweenInfo.new(0.6), { TextTransparency = 1 }):Play()
			TweenService:Create(bannerStroke, TweenInfo.new(0.6), { Transparency = 1 }):Play()
			task.delay(0.6, function()
				if bannerSeq == mySeq then
					banner.Visible = false
				end
			end)
		end
	end)
end

local function updateCard()
	local t = now()
	local st = current.state
	if st == "Active" then
		local got = player:GetAttribute("SantaEvent_Collected") or 0
		big.Text = fmt(current.phaseEndsAt - t)
		sub.Text = ("เก็บแล้ว %d/%d · เวลาที่เหลือ"):format(got, current.quota)
		activeTint.BackgroundTransparency = 0.28
		card.ImageColor3 = Color3.fromRGB(245, 255, 245)
	else
		local nextStart = ReplicatedStorage:GetAttribute("SantaEvent_NextStart")
		if typeof(nextStart) == "number" and nextStart > t then
			big.Text = fmt(nextStart - t)
			sub.Text = ("มาถึงเวลา %s น. · ทุก %d นาที"):format(os.date("%H:%M", math.floor(nextStart)), PERIOD_MIN)
		else
			big.Text = "--:--"
			sub.Text = ("ทุก %d นาที"):format(PERIOD_MIN)
		end
		activeTint.BackgroundTransparency = 1
		card.ImageColor3 = if st == "Warning" then Color3.fromRGB(255, 238, 198) else Color3.fromRGB(255, 255, 255)
	end
	if collapsed then
		title.Text = big.Text
	else
		title.Text = "อีเว้นท์รถลากซานต้า"
	end
end
-- ================================================================== atmosphere (night + aurora + snow + lights)
local saved: any = nil
local auroraPart: BasePart? = nil
local snowPart: BasePart? = nil
local atmoTweenInfo = TweenInfo.new(5, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut)

local function snowEmitters(): { ParticleEmitter }
	local list = {}
	for _, e in CollectionService:GetTagged("ChristmasSnow") do
		if e:IsA("ParticleEmitter") then
			table.insert(list, e)
		end
	end
	if #list == 0 then
		for _, e in Workspace:GetDescendants() do
			if e:IsA("ParticleEmitter") and e.Name:lower():find("snow") then
				table.insert(list, e)
			end
		end
	end
	return list
end

local function makeAurora(): BasePart
	local p = Instance.new("Part")
	p.Name = "SantaAurora"
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Transparency = 1
	p.Size = Vector3.one
	p.CFrame = CFrame.new(-10, 190, 13)
	local colors = {
		ColorSequence.new({
			ColorSequenceKeypoint.new(0, Color3.fromRGB(80, 255, 170)),
			ColorSequenceKeypoint.new(0.5, Color3.fromRGB(90, 200, 255)),
			ColorSequenceKeypoint.new(1, Color3.fromRGB(190, 110, 255)),
		}),
		ColorSequence.new({
			ColorSequenceKeypoint.new(0, Color3.fromRGB(190, 110, 255)),
			ColorSequenceKeypoint.new(1, Color3.fromRGB(80, 255, 170)),
		}),
	}
	for i = 1, 4 do
		local a0 = Instance.new("Attachment")
		a0.Position = Vector3.new(-420, (i - 2) * 18, -260 + i * 55)
		a0.Parent = p
		local a1 = Instance.new("Attachment")
		a1.Position = Vector3.new(420, (i - 2) * 18 + 30, -300 + i * 70)
		a1.Parent = p
		local b = Instance.new("Beam")
		b.Attachment0 = a0
		b.Attachment1 = a1
		b.Color = colors[(i % 2) + 1]
		b.LightEmission = 1
		b.LightInfluence = 0
		b.Width0 = 90
		b.Width1 = 130
		b.CurveSize0 = 160 * (if i % 2 == 0 then 1 else -1)
		b.CurveSize1 = -120
		b.Segments = 40
		b.FaceCamera = false
		b.Texture = "rbxasset://textures/particles/smoke_main.dds"
		b.TextureMode = Enum.TextureMode.Stretch
		b.TextureSpeed = 0.15
		b.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.25, 0.35),
			NumberSequenceKeypoint.new(0.75, 0.4),
			NumberSequenceKeypoint.new(1, 1),
		})
		b.Parent = p
	end
	p.Parent = Workspace.CurrentCamera
	return p
end

-- Heavy snowfall during the event: a big emitter slab that follows the camera (falls from 45 studs above it)
-- plus a closer layer of larger flakes. Rates are set in enterNight / leaveNight.
local SNOW_RATE = { Snow = 450, SnowNear = 140 }
local function snowLayer(p: BasePart, name: string, size: NumberSequence, speed: NumberRange, life: NumberRange)
	local e = Instance.new("ParticleEmitter")
	e.Name = name
	e.Texture = "rbxasset://textures/particles/smoke_main.dds"
	e.Color = ColorSequence.new(Color3.fromRGB(255, 255, 255))
	e.LightEmission = 0.6
	e.LightInfluence = 0
	e.Size = size
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.08, 0.05),
		NumberSequenceKeypoint.new(0.85, 0.1),
		NumberSequenceKeypoint.new(1, 1),
	})
	e.Lifetime = life
	e.Speed = speed
	e.SpreadAngle = Vector2.new(18, 18)
	e.EmissionDirection = Enum.NormalId.Bottom
	e.Acceleration = Vector3.new(2.5, 0, 1)
	e.Rotation = NumberRange.new(0, 360)
	e.RotSpeed = NumberRange.new(-40, 40)
	e.Rate = 0
	e.Parent = p
	CollectionService:AddTag(e, "SantaLocalSnow")
end

local function makeSnow(): BasePart
	local p = Instance.new("Part")
	p.Name = "SantaSnowfall"
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Transparency = 1
	p.Size = Vector3.new(220, 1, 220)
	snowLayer(p, "Snow", NumberSequence.new(0.45), NumberRange.new(9, 13), NumberRange.new(4, 6))
	local near = Instance.new("Part")
	near.Name = "SantaSnowNear"
	near.Anchored = true
	near.CanCollide = false
	near.CanQuery = false
	near.CanTouch = false
	near.Transparency = 1
	near.Size = Vector3.new(70, 1, 70)
	snowLayer(near, "SnowNear", NumberSequence.new(0.5), NumberRange.new(6, 9), NumberRange.new(3, 5))
	near.Parent = p
	p.Parent = Workspace.CurrentCamera
	return p
end

RunService.RenderStepped:Connect(function()
	local p = snowPart
	if p and p.Parent then
		local c = Workspace.CurrentCamera.CFrame.Position
		p.CFrame = CFrame.new(c + Vector3.new(0, 45, 0))
		local near = p:FindFirstChild("SantaSnowNear") :: BasePart?
		if near then
			near.CFrame = CFrame.new(c + Vector3.new(0, 28, 0))
		end
	end
end)

local function setSnowRate(p: BasePart?, on: boolean)
	if not p then
		return
	end
	for _, e in p:GetDescendants() do
		if e:IsA("ParticleEmitter") then
			e.Rate = if on then (SNOW_RATE[e.Name] or 0) else 0
		end
	end
end

-- The game's DayNightService (server) writes Lighting ~10x per second, so a plain tween would be undone.
-- Instead the client remembers the latest server values and blends towards night every frame;
-- when the blend returns to 0 the server values simply take over again (= restore).
local nightBlend = Instance.new("NumberValue")
local overrides: { { inst: Instance, prop: string, night: any, base: any } } = {}
local writing = false
local function track(inst: Instance?, prop: string, night: any)
	if not inst then
		return
	end
	local o = { inst = inst, prop = prop, night = night, base = (inst :: any)[prop] }
	table.insert(overrides, o)
	inst:GetPropertyChangedSignal(prop):Connect(function()
		if not writing then
			o.base = (inst :: any)[prop]
		end
	end)
end
track(Lighting, "ClockTime", 21.5)
track(Lighting, "Ambient", Color3.fromRGB(96, 110, 165))
track(Lighting, "OutdoorAmbient", Color3.fromRGB(120, 138, 200))
track(Lighting, "Brightness", 2)
local atmoInst = Lighting:FindFirstChildOfClass("Atmosphere")
track(atmoInst, "Density", 0.32)
track(atmoInst, "Color", Color3.fromRGB(150, 170, 230))
track(atmoInst, "Decay", Color3.fromRGB(60, 70, 130))
track(atmoInst, "Glare", 0.2)
track(atmoInst, "Haze", 1.2)

local overriding = false
RunService.RenderStepped:Connect(function()
	local b = nightBlend.Value
	if b <= 0.001 then
		if overriding then
			overriding = false
			writing = true
			for _, o in overrides do
				(o.inst :: any)[o.prop] = o.base
			end
			writing = false
		end
		return
	end
	overriding = true
	writing = true
	for _, o in overrides do
		local v
		if typeof(o.base) == "Color3" then
			v = (o.base :: Color3):Lerp(o.night, b)
		else
			v = o.base + (o.night - o.base) * b
		end
		(o.inst :: any)[o.prop] = v
	end
	writing = false
end)

local function enterNight()
	if saved then
		return
	end
	saved = {
		snow = {},
		lights = {},
	}
	TweenService:Create(nightBlend, atmoTweenInfo, { Value = 1 }):Play()
	for _, e in snowEmitters() do
		saved.snow[e] = e.Rate
		e.Rate = 250
	end
	for _, part in CollectionService:GetTagged("ChristmasLight") do
		if part:IsA("BasePart") then
			saved.lights[part] = part.Material
			part.Material = Enum.Material.Neon
			for _, l in part:GetDescendants() do
				if l:IsA("Light") then
					l:SetAttribute("SantaWasEnabled", l.Enabled)
					l.Enabled = true
				end
			end
		end
	end
	auroraPart = makeAurora()
	snowPart = makeSnow()
	setSnowRate(snowPart, true)
end

local function leaveNight()
	if not saved then
		return
	end
	local s = saved
	saved = nil
	TweenService:Create(nightBlend, atmoTweenInfo, { Value = 0 }):Play()
	for e, rate in s.snow do
		if e.Parent then
			e.Rate = rate
		end
	end
	for part, mat in s.lights do
		if part.Parent then
			part.Material = mat
			for _, l in part:GetDescendants() do
				if l:IsA("Light") and l:GetAttribute("SantaWasEnabled") ~= nil then
					l.Enabled = l:GetAttribute("SantaWasEnabled")
					l:SetAttribute("SantaWasEnabled", nil)
				end
			end
		end
	end
	if snowPart then
		setSnowRate(snowPart, false)
		local sp = snowPart
		snowPart = nil
		task.delay(9, function()
			sp:Destroy()
		end)
	end
	if auroraPart then
		local ap = auroraPart
		auroraPart = nil
		for _, b in ap:GetChildren() do
			if b:IsA("Beam") then
				TweenService:Create(b, TweenInfo.new(4), { Width0 = 0, Width1 = 0 }):Play()
			end
		end
		task.delay(4.2, function()
			ap:Destroy()
		end)
	end
end

-- ================================================================== sleigh path (constant-speed Catmull-Rom)
local path: { pts: { Vector3 }, cum: { number }, total: number }? = nil

local function buildPath()
	local folder = Workspace:WaitForChild("SleighWaypoints", 30)
	if not folder then
		return nil
	end
	local ctrl = {}
	local i = 1
	while true do
		local p = folder:FindFirstChild("Point" .. i) or folder:WaitForChild("Point" .. i, 2)
		if not p then
			break
		end
		table.insert(ctrl, (p :: BasePart).Position)
		i += 1
	end
	local n = #ctrl
	if n < 4 then
		return nil
	end
	local function cr(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, t: number): Vector3
		local t2, t3 = t * t, t * t * t
		return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
	end
	local pts, cum = {}, { 0 }
	local STEPS = 40
	for k = 1, n do
		local p0, p1, p2, p3 = ctrl[(k - 2) % n + 1], ctrl[k], ctrl[k % n + 1], ctrl[(k + 1) % n + 1]
		for s = 0, STEPS - 1 do
			table.insert(pts, cr(p0, p1, p2, p3, s / STEPS))
		end
	end
	table.insert(pts, pts[1])
	for k = 2, #pts do
		cum[k] = cum[k - 1] + (pts[k] - pts[k - 1]).Magnitude
	end
	return { pts = pts, cum = cum, total = cum[#cum] }
end

local function samplePath(d: number): Vector3
	local p = path :: any
	d = d % p.total
	local lo, hi = 1, #p.cum
	while hi - lo > 1 do
		local mid = (lo + hi) // 2
		if p.cum[mid] <= d then
			lo = mid
		else
			hi = mid
		end
	end
	local seg = p.cum[hi] - p.cum[lo]
	local a = if seg > 0 then (d - p.cum[lo]) / seg else 0
	return p.pts[lo]:Lerp(p.pts[hi], a)
end

-- ================================================================== sleigh model + animation
local sleigh: Model? = nil
local bones: { [string]: Bone } = {}
local bank = 0
local lastYaw: number? = nil
local leaving: { t0: number, cf: CFrame }? = nil

local function spawnSleigh()
	if sleigh then
		return
	end
	local tpl = Assets:FindFirstChild("SantaSleigh")
	if not tpl then
		warn("[ChristmasEvent] EventAssets.SantaSleigh missing")
		return
	end
	local m = tpl:Clone() :: Model
	table.clear(bones)
	for _, b in m:GetDescendants() do
		if b:IsA("Bone") then
			bones[b.Name] = b
		end
	end
	m.Parent = Workspace.CurrentCamera
	sleigh = m
	bank = 0
	lastYaw = nil
	leaving = nil
	playSound("HoHoHo", 0.8)
end

local function removeSleigh()
	if sleigh then
		sleigh:Destroy()
		sleigh = nil
	end
	leaving = nil
end

local function animateBones(t: number)
	local g = t * math.pi * 2 * 2.2 -- gallop cycles per second
	local function rot(name: string, x: number, y: number?, z: number?)
		local b = bones[name]
		if b then
			b.Transform = CFrame.Angles(x, y or 0, z or 0)
		end
	end
	rot("Leg_FL", math.sin(g) * 0.75)
	rot("Leg_FR", math.sin(g + 0.5) * 0.75)
	rot("Leg_BL", math.sin(g + math.pi) * 0.7)
	rot("Leg_BR", math.sin(g + math.pi + 0.5) * 0.7)
	rot("R_Body", math.sin(g) * 0.06)
	rot("R_Neck", math.sin(g + 1) * 0.1)
	rot("R_Head", math.sin(g + 1.6) * 0.12)
	rot("R_Tail", math.sin(t * 9) * 0.35, 0, math.sin(t * 6) * 0.3)
	rot("Arm_R", 0, 0, math.sin(t * 7) * 0.6) -- Santa wave (only if a rigged Santa is used)
end

local function flyTarget(t: number): CFrame?
	if not path then
		return nil
	end
	local p = path :: any
	local speed = p.total / LAP_TIME
	local d = (t - current.eventStartsAt) * speed
	local pos = samplePath(d)
	local ahead = samplePath(d + 6)
	local cf = CFrame.lookAt(pos, ahead)
	-- swoop in from high above during the first seconds
	local since = t - current.eventStartsAt
	if since < SWOOP_TIME then
		local k = 1 - since / SWOOP_TIME
		k = k * k
		cf = cf + Vector3.new(0, 140 * k, 0) - cf.LookVector * 120 * k
	end
	return cf
end

RunService.RenderStepped:Connect(function(dt)
	updateCard()
	local m = sleigh
	if not m then
		return
	end
	local t = now()
	local cf: CFrame?
	if leaving then
		local L = leaving :: any
		local k = (t - L.t0) / LEAVE_TIME
		if k >= 1 then
			removeSleigh()
			return
		end
		local speed = ((path :: any).total / LAP_TIME)
		local fwd = L.cf.LookVector
		local pos = L.cf.Position + fwd * speed * (t - L.t0) + Vector3.new(0, 160 * k * k, 0)
		cf = CFrame.lookAt(pos, pos + fwd + Vector3.new(0, 0.5 + k, 0))
	else
		cf = flyTarget(t)
	end
	if not cf then
		return
	end
	-- banking from yaw rate
	local look = cf.LookVector
	local yaw = math.atan2(-look.X, -look.Z)
	local yawRate = 0
	if lastYaw and dt > 0 then
		local dy = (yaw - lastYaw + math.pi) % (2 * math.pi) - math.pi
		yawRate = dy / dt
	end
	lastYaw = yaw
	local targetBank = math.clamp(yawRate * 1.1, -MAX_BANK, MAX_BANK)
	bank += (targetBank - bank) * math.min(1, dt * 3)
	local bob = math.sin(t * 2.6) * 0.8
	m:PivotTo(cf * CFrame.new(0, bob, 0) * CFrame.Angles(0, 0, bank))
	animateBones(t)
end)

-- ================================================================== drops: gentle spin on this client
local spinT = 0
RunService.Heartbeat:Connect(function(dt)
	spinT += dt
	if spinT < 1 / 30 then
		return
	end
	local step = spinT
	spinT = 0
	local folder = Workspace:FindFirstChild("ChristmasEventDrops")
	if not folder then
		return
	end
	for _, item in folder:GetChildren() do
		if item:IsA("Model") then
			local mesh = item:FindFirstChild("Mesh") :: BasePart?
			if mesh then
				mesh.CFrame = mesh.CFrame * CFrame.Angles(0, step * 1.4, 0)
			end
		end
	end
end)

-- ================================================================== pickup VFX
VFXRemote.OnClientEvent:Connect(function(position: Vector3, reward: number)
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Transparency = 1
	p.Size = Vector3.one
	p.Position = position
	local a = Instance.new("Attachment", p)
	local e = Instance.new("ParticleEmitter")
	e.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	e.Color = ColorSequence.new(Color3.fromRGB(255, 220, 110), Color3.fromRGB(255, 90, 90))
	e.LightEmission = 1
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.4), NumberSequenceKeypoint.new(1, 0) })
	e.Lifetime = NumberRange.new(0.6, 1.1)
	e.Speed = NumberRange.new(10, 18)
	e.SpreadAngle = Vector2.new(180, 180)
	e.Acceleration = Vector3.new(0, -20, 0)
	e.Rate = 0
	e.Parent = a
	local bb = Instance.new("BillboardGui")
	bb.Size = UDim2.fromOffset(140, 50)
	bb.StudsOffset = Vector3.new(0, 2, 0)
	bb.AlwaysOnTop = true
	bb.Adornee = p
	local tl = Instance.new("TextLabel")
	tl.BackgroundTransparency = 1
	tl.Size = UDim2.fromScale(1, 1)
	tl.Font = Enum.Font.FredokaOne
	tl.TextScaled = true
	tl.TextColor3 = Color3.fromRGB(255, 224, 110)
	tl.Text = ("+%d 🍬"):format(reward)
	local s = Instance.new("UIStroke", tl)
	s.Thickness = 2
	s.Color = Color3.fromRGB(120, 20, 30)
	tl.Parent = bb
	bb.Parent = p
	p.Parent = Workspace.CurrentCamera
	e:Emit(30)
	TweenService:Create(bb, TweenInfo.new(1.2, Enum.EasingStyle.Quad), { StudsOffset = Vector3.new(0, 7, 0) }):Play()
	TweenService:Create(tl, TweenInfo.new(1.2, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { TextTransparency = 1 }):Play()
	TweenService:Create(s, TweenInfo.new(1.2, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Transparency = 1 }):Play()
	playSound("Collect", 0.6)
	task.delay(1.4, function()
		p:Destroy()
	end)
end)

-- ================================================================== state handling
local lastState = nil
local function applyState(st: string, info: any?)
	if info then
		current.eventStartsAt = info.eventStartsAt or current.eventStartsAt
		current.phaseEndsAt = info.phaseEndsAt or current.phaseEndsAt
		current.quota = info.quota or current.quota
	end
	current.state = st
	if st == lastState then
		return
	end
	local prev = lastState
	lastState = st
	if st == "Warning" then
		showBanner("🔔 รถลากซานต้ากำลังจะมา! ไปรอที่ลานกลางหมู่บ้าน", 8)
		playSound("JingleBells", 0.5)
	elseif st == "Active" then
		if not path then
			path = buildPath()
		end
		showBanner("🎅 ซานต้ามาแล้ว! เก็บของขวัญที่ตกลงมาที่ลานกลาง", 6)
		enterNight()
		spawnSleigh()
	elseif st == "Cleanup" then
		leaveNight()
		if sleigh then
			local m = sleigh :: Model
			leaving = { t0 = now(), cf = m:GetPivot() }
		end
		if prev == "Active" then
			showBanner("✨ ซานต้ากลับบ้านแล้ว แล้วพบกันรอบหน้า!", 5)
		end
	else
		leaveNight()
		removeSleigh()
	end
end

StateRemote.OnClientEvent:Connect(applyState)
task.spawn(function()
	path = buildPath()
	local st = ReplicatedStorage:GetAttribute("SantaEvent_State")
	if st then
		applyState(st, {
			eventStartsAt = ReplicatedStorage:GetAttribute("SantaEvent_EventStartsAt"),
			phaseEndsAt = ReplicatedStorage:GetAttribute("SantaEvent_PhaseEndsAt"),
			quota = ReplicatedStorage:GetAttribute("SantaEvent_Quota"),
		})
	end
end)
