--!nonstrict
--[[ [Forage 2026-12-19] ForageUI — หาของป่า / วาร์ปโซน + คัตซีนบิน / ร้านรับซื้อของป่า
  Studio path: StarterPlayer.StarterPlayerScripts.UI.ForageUI (LocalScript)
  - ปุ่ม HUD "หาของป่า" (อยู่ในโซน = "กลับฟาร์ม")  +  ป้าย ForageWarpPrompt ที่ลาน
  - หน้าต่างเลือกโซน 4 โซน + เลือกหมูติดตาม (โบนัส +1 ชิ้น 20%)
  - คัตซีนบินตอนวาร์ป (ภาพชั่วคราว — owner จะส่งรูปใหม่: ใส่ id ใน ForageConfig.Warp.Cutscene)
  - ซ่อนจุดเก็บที่เราเก็บแล้วเฉพาะในจอเรา (คนอื่นยังเห็น) + เวลานับถอยหลัง
  - จุดวิบวับ: แสงทอง + ประกาย, หมูติดตามขึ้น "!" เมื่อเข้าใกล้
  - ร้านรับซื้อของป่า (ForageShopPrompt): Hot Item ประจำชั่วโมง x1.5–2.0, ขายทีละชิ้น/ทั้งหมด
  ธีม Cozy Valley (ครีม + ขอบไม้ + หัวส้มน้ำผึ้ง) • ห้าม emoji — ไอคอนเป็นรูป (ForageConfig.Icons / MaterialRegistry)
  HudLayoutGuard: CHROME {ForageUI, HudButton} / PANELS {ForageUI, ZoneModal}, {ForageUI, ShopModal}
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local RunService = game:GetService("RunService")
local CollectionService = game:GetService("CollectionService")
local ProximityPromptService = game:GetService("ProximityPromptService")
local Workspace = game:GetService("Workspace")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local ConfigFolder = Shared:WaitForChild("Config")
local Cfg = require(ConfigFolder:WaitForChild("ForageConfig"))
local MaterialRegistry = require(ConfigFolder:WaitForChild("MaterialRegistry"))
local okL10n, L10n = pcall(require, ConfigFolder:WaitForChild("Localization"))

local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local Action = Remotes:WaitForChild("ForageAction") :: RemoteFunction
local Event = Remotes:WaitForChild("ForageEvent") :: RemoteEvent

local ICON = Cfg.Icons
local COIN_ICON = if ICON.Coin ~= "" then ICON.Coin else "rbxassetid://81893699488002"

-- Cozy Valley palette (GEMINI.md)
local CREAM_T = Color3.fromRGB(255, 246, 224)
local CREAM_B = Color3.fromRGB(246, 230, 198)
local PARCH = Color3.fromRGB(246, 230, 198)
local TAN = Color3.fromRGB(184, 132, 78)
local WOOD = Color3.fromRGB(132, 74, 34)
local WOOD_DARK = Color3.fromRGB(72, 38, 16)
local TEXT2 = Color3.fromRGB(132, 86, 48)
local HONEY_T = Color3.fromRGB(246, 174, 52)
local HONEY_B = Color3.fromRGB(224, 128, 32)
local RED = Color3.fromRGB(224, 68, 76)
local GREEN_T = Color3.fromRGB(132, 214, 92)
local GREEN_B = Color3.fromRGB(62, 168, 70)
local GOLD = Color3.fromRGB(255, 206, 60)
local WHITE = Color3.new(1, 1, 1)

local function isEn(): boolean
	return okL10n and L10n.GetLanguage and L10n.GetLanguage(player) == "en" or false
end
local function tr(th: string, en: string): string
	return if isEn() then en else th
end
local function fmt(n: number): string
	local s = tostring(math.floor(n))
	local out = s:reverse():gsub("(%d%d%d)", "%1,"):reverse()
	if out:sub(1, 1) == "," then out = out:sub(2) end
	return out
end
local function mmss(sec: number): string
	sec = math.max(0, math.floor(sec))
	return string.format("%d:%02d", sec // 60, sec % 60)
end
local function serverNow(): number
	return Workspace:GetServerTimeNow()
end

-- ------------------------------------------------------------ builders
local function corner(p: Instance, r: number)
	local c = Instance.new("UICorner"); c.CornerRadius = UDim.new(0, r); c.Parent = p
end
local function stroke(p: Instance, color: Color3, t: number)
	local s = Instance.new("UIStroke"); s.Color = color; s.Thickness = t
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	s.Parent = p
	return s
end
local function vgrad(p: Instance, a: Color3, b: Color3)
	local g = Instance.new("UIGradient")
	g.Color = ColorSequence.new(a, b)
	g.Rotation = 90
	g.Parent = p
end
local function pad(p: Instance, l: number, r: number?, t: number?, b: number?)
	local u = Instance.new("UIPadding")
	u.PaddingLeft = UDim.new(0, l); u.PaddingRight = UDim.new(0, r or l)
	u.PaddingTop = UDim.new(0, t or l); u.PaddingBottom = UDim.new(0, b or t or l)
	u.Parent = p
end
local function frame(parent: Instance, name: string, size: UDim2, pos: UDim2?, color: Color3?): Frame
	local f = Instance.new("Frame")
	f.Name = name
	f.Size = size
	f.Position = pos or UDim2.new()
	f.BackgroundColor3 = color or WHITE
	f.BackgroundTransparency = if color then 0 else 1
	f.BorderSizePixel = 0
	f.Parent = parent
	return f
end
local function label(parent: Instance, name: string, text: string, size: UDim2, pos: UDim2?, ts: number?, color: Color3?, bold: boolean?): TextLabel
	local l = Instance.new("TextLabel")
	l.Name = name
	l.BackgroundTransparency = 1
	l.Size = size
	l.Position = pos or UDim2.new()
	l.Font = if bold == false then Enum.Font.GothamMedium else Enum.Font.FredokaOne
	l.Text = text
	l.TextColor3 = color or WOOD_DARK
	l.TextSize = ts or 18
	l.TextWrapped = true
	l.TextTruncate = Enum.TextTruncate.AtEnd
	l.Parent = parent
	return l
end
local function image(parent: Instance, name: string, img: string, size: UDim2, pos: UDim2?): ImageLabel
	local i = Instance.new("ImageLabel")
	i.Name = name
	i.BackgroundTransparency = 1
	i.Size = size
	i.Position = pos or UDim2.new()
	i.Image = img or ""
	i.ScaleType = Enum.ScaleType.Fit
	i.Parent = parent
	return i
end
local function button(parent: Instance, name: string, text: string, size: UDim2, pos: UDim2?, top: Color3?, bottom: Color3?): TextButton
	local b = Instance.new("TextButton")
	b.Name = name
	b.Size = size
	b.Position = pos or UDim2.new()
	b.AutoButtonColor = true
	b.BackgroundColor3 = WHITE
	b.Font = Enum.Font.FredokaOne
	b.Text = text
	b.TextColor3 = WHITE
	b.TextSize = 18
	b.TextWrapped = true
	b.Parent = parent
	corner(b, 12)
	vgrad(b, top or GREEN_T, bottom or GREEN_B)
	local s = stroke(b, WOOD_DARK, 2.5)
	s.Transparency = 0.2
	local ts = Instance.new("UIStroke") -- เส้นขอบตัวอักษร (บาง ๆ ให้อ่านภาษาไทยออก)
	ts.Name = "TextStroke"
	ts.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual
	ts.Color = WOOD_DARK
	ts.Thickness = 1
	ts.Parent = b
	return b
end

local function matIcon(id: string): string
	local spec = MaterialRegistry[id]
	return spec and spec.Icon or ""
end
local function matName(id: string): string
	local spec = MaterialRegistry[id]
	if not spec then return id end
	return if isEn() then spec.Name else spec.TH
end

-- ------------------------------------------------------------ root gui
local gui = Instance.new("ScreenGui")
gui.Name = "ForageUI"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = true
gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
gui.DisplayOrder = 12
gui.Parent = playerGui

local cutGui = Instance.new("ScreenGui")
cutGui.Name = "ForageCutscene"
cutGui.ResetOnSpawn = false
cutGui.IgnoreGuiInset = true
cutGui.DisplayOrder = 200
cutGui.Enabled = false
cutGui.Parent = playerGui

local uiScale = Instance.new("UIScale")
uiScale.Parent = gui
local function rescale()
	local cam = Workspace.CurrentCamera
	if not cam then return end
	local v = cam.ViewportSize
	uiScale.Scale = math.clamp(math.min(v.X / 980, v.Y / 640), 0.55, 1.15)
end
rescale()
if Workspace.CurrentCamera then
	Workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(rescale)
end

local state: any = nil
local function fetchState()
	local ok, success, data = pcall(function() return Action:InvokeServer("GetState") end)
	if ok and success and type(data) == "table" then
		state = data
	end
	return state
end

-- ------------------------------------------------------------ toast
local toastHolder = frame(gui, "Toasts", UDim2.fromOffset(420, 260), UDim2.new(0.5, -210, 1, -330))
local tl = Instance.new("UIListLayout")
tl.VerticalAlignment = Enum.VerticalAlignment.Bottom
tl.HorizontalAlignment = Enum.HorizontalAlignment.Center
tl.Padding = UDim.new(0, 6)
tl.Parent = toastHolder

local function toast(text: string, icon: string?, accent: Color3?)
	local f = frame(toastHolder, "Toast", UDim2.fromOffset(380, 52), nil, CREAM_T)
	corner(f, 14)
	stroke(f, accent or WOOD, 3)
	vgrad(f, CREAM_T, CREAM_B)
	local x = 12
	if icon and icon ~= "" then
		image(f, "Icon", icon, UDim2.fromOffset(40, 40), UDim2.fromOffset(8, 6))
		x = 56
	end
	local l = label(f, "Text", text, UDim2.new(1, -x - 10, 1, 0), UDim2.fromOffset(x, 0), 18, WOOD_DARK)
	l.TextXAlignment = Enum.TextXAlignment.Left
	f.BackgroundTransparency = 0
	task.delay(2.6, function()
		if f.Parent then
			TweenService:Create(f, TweenInfo.new(0.35), { BackgroundTransparency = 1 }):Play()
			for _, d in ipairs(f:GetDescendants()) do
				if d:IsA("TextLabel") then TweenService:Create(d, TweenInfo.new(0.35), { TextTransparency = 1 }):Play() end
				if d:IsA("ImageLabel") then TweenService:Create(d, TweenInfo.new(0.35), { ImageTransparency = 1 }):Play() end
				if d:IsA("UIStroke") then TweenService:Create(d, TweenInfo.new(0.35), { Transparency = 1 }):Play() end
			end
			task.wait(0.4)
			f:Destroy()
		end
	end)
end

local REASON = {
	Locked = { "โซนนี้ยังไม่ปลดล็อก", "This zone is locked" },
	Cooldown = { "รอสักครู่ก่อนนะ", "Please wait a moment" },
	NotEnough = { "ของไม่พอขาย", "Not enough to sell" },
	Empty = { "ไม่มีของป่าให้ขาย", "No forage items to sell" },
	NoCharacter = { "ตัวละครยังไม่พร้อม", "Character not ready" },
}
local function reasonText(r: any): string
	local e = REASON[r]
	return if e then tr(e[1], e[2]) else tr("ทำไม่สำเร็จ ลองใหม่อีกครั้ง", "Something went wrong, try again")
end

-- ------------------------------------------------------------ modal shell
local function modal(name: string, title: string, w: number, h: number)
	local dim = Instance.new("TextButton")
	dim.Name = name
	dim.Text = ""
	dim.AutoButtonColor = false
	dim.BackgroundColor3 = Color3.new(0, 0, 0)
	dim.BackgroundTransparency = 0.45
	dim.Size = UDim2.fromScale(1, 1)
	dim.Visible = false
	dim.ZIndex = 20
	dim.Parent = gui
	local panel = frame(dim, "Panel", UDim2.fromOffset(w, h), UDim2.new(0.5, -w / 2, 0.5, -h / 2), CREAM_T)
	panel.ZIndex = 21
	corner(panel, 22)
	stroke(panel, WOOD, 5)
	vgrad(panel, CREAM_T, CREAM_B)
	local header = frame(panel, "Header", UDim2.new(1, 0, 0, 56), nil, HONEY_T)
	corner(header, 22)
	vgrad(header, HONEY_T, HONEY_B)
	local hfix = frame(header, "Fix", UDim2.new(1, 0, 0, 20), UDim2.new(0, 0, 1, -20), HONEY_B)
	local _ = hfix
	local t = label(header, "Title", title, UDim2.new(1, -120, 1, 0), UDim2.fromOffset(20, 0), 26, WHITE)
	t.TextXAlignment = Enum.TextXAlignment.Left
	local ts = Instance.new("UIStroke"); ts.Color = WOOD_DARK; ts.Thickness = 2; ts.Parent = t
	local close = button(header, "Close", "X", UDim2.fromOffset(42, 42), UDim2.new(1, -52, 0, 7), Color3.fromRGB(240, 100, 106), RED)
	if ICON.Close and ICON.Close ~= "" then close.Text = ""; image(close, "Icon", ICON.Close, UDim2.fromScale(0.8, 0.8), UDim2.fromScale(0.1, 0.1)) end
	close.MouseButton1Click:Connect(function() dim.Visible = false end)
	local body = frame(panel, "Body", UDim2.new(1, -28, 1, -72), UDim2.fromOffset(14, 64))
	return dim, panel, body, t
end

-- ------------------------------------------------------------ cutscene (placeholder art)
local cut = frame(cutGui, "Root", UDim2.fromScale(1, 1), nil, Color3.fromRGB(150, 214, 255))
vgrad(cut, Color3.fromRGB(120, 196, 255), Color3.fromRGB(255, 226, 196))
local cutBg = image(cut, "Background", Cfg.Warp.Cutscene.BackgroundImage, UDim2.fromScale(1, 1))
cutBg.ScaleType = Enum.ScaleType.Crop
local cloudLayer = frame(cut, "Clouds", UDim2.fromScale(1, 1))
local vehicle = frame(cut, "Vehicle", UDim2.fromOffset(260, 260), UDim2.new(0.5, -130, 0.5, -150))
local vehicleImg = image(vehicle, "Art", "", UDim2.fromScale(1, 1))
local placeholder = frame(vehicle, "Placeholder", UDim2.fromScale(1, 1))
do -- บอลลูนบล็อกชั่วคราว (ไม่ใช่ emoji) จะถูกแทนด้วยรูปของ owner
	local envelope = frame(placeholder, "Envelope", UDim2.fromScale(0.62, 0.6), UDim2.fromScale(0.19, 0.02), Color3.fromRGB(246, 120, 96))
	corner(envelope, 200); stroke(envelope, WOOD_DARK, 4)
	local stripe = frame(envelope, "Stripe", UDim2.fromScale(0.24, 1), UDim2.fromScale(0.38, 0), Color3.fromRGB(255, 226, 120))
	corner(stripe, 200)
	local basket = frame(placeholder, "Basket", UDim2.fromScale(0.26, 0.18), UDim2.fromScale(0.37, 0.78), Color3.fromRGB(176, 120, 70))
	corner(basket, 10); stroke(basket, WOOD_DARK, 4)
	for _, x in ipairs({ 0.4, 0.58 }) do
		frame(placeholder, "Rope", UDim2.new(0, 3, 0.18, 0), UDim2.fromScale(x, 0.61), WOOD_DARK)
	end
end
local cutTitle = label(cut, "Title", "", UDim2.new(1, -40, 0, 60), UDim2.new(0, 20, 0.78, 0), 40, WHITE)
local ctStroke = Instance.new("UIStroke"); ctStroke.Color = WOOD_DARK; ctStroke.Thickness = 3; ctStroke.Parent = cutTitle
local cutSub = label(cut, "Sub", "", UDim2.new(1, -40, 0, 34), UDim2.new(0, 20, 0.78, 58), 24, WHITE)
local csStroke = Instance.new("UIStroke"); csStroke.Color = WOOD_DARK; csStroke.Thickness = 2; csStroke.Parent = cutSub
local fader = frame(cutGui, "Fader", UDim2.fromScale(1, 1), nil, Color3.new(1, 1, 1))
fader.ZIndex = 10

local cutscenePlaying = false
local function spawnCloud(speed: number)
	local cloudImg = if Cfg.Warp.Cutscene.CloudImage ~= "" then Cfg.Warp.Cutscene.CloudImage else ICON.CutsceneCloud
	local w = math.random(180, 360)
	local y = math.random(5, 85) / 100
	local c
	if cloudImg and cloudImg ~= "" then
		c = image(cloudLayer, "Cloud", cloudImg, UDim2.fromOffset(w, w * 0.55), UDim2.new(1.05, 0, y, 0))
	else
		c = frame(cloudLayer, "Cloud", UDim2.fromOffset(w, w * 0.4), UDim2.new(1.05, 0, y, 0), WHITE)
		c.BackgroundTransparency = 0.15
		corner(c, 200)
	end
	local tw = TweenService:Create(c, TweenInfo.new(speed, Enum.EasingStyle.Linear), { Position = UDim2.new(-0.45, 0, y, 0) })
	tw:Play()
	tw.Completed:Connect(function() c:Destroy() end)
end

local function playCutscene(titleText: string, subText: string, zoneId: string?, onCovered: (() -> ())?)
	if cutscenePlaying then return end
	cutscenePlaying = true
	local c = Cfg.Warp.Cutscene
	local art = (zoneId and c.ZoneArt[zoneId]) or ""
	cutBg.Image = if art ~= "" then art else c.BackgroundImage
	local veh = c.VehicleImage ~= "" and c.VehicleImage or ICON.CutsceneVehiclePlaceholder
	vehicleImg.Image = veh or ""
	placeholder.Visible = not veh or veh == ""
	cutTitle.Text = titleText
	cutSub.Text = subText
	for _, ch in ipairs(cloudLayer:GetChildren()) do ch:Destroy() end
	cutGui.Enabled = true
	fader.BackgroundTransparency = 1
	TweenService:Create(fader, TweenInfo.new(c.FadeIn), { BackgroundTransparency = 0 }):Play()
	task.wait(c.FadeIn)
	cut.Visible = true
	if onCovered then task.spawn(onCovered) end
	TweenService:Create(fader, TweenInfo.new(0.3), { BackgroundTransparency = 1 }):Play()
	-- บิน: พาหนะลอยขึ้นลง + เมฆวิ่งผ่าน
	local t0 = os.clock()
	local conn = RunService.RenderStepped:Connect(function()
		local t = os.clock() - t0
		vehicle.Position = UDim2.new(0.5, -130 + math.sin(t * 1.6) * 18, 0.5, -150 + math.sin(t * 2.4) * 12)
		vehicle.Rotation = math.sin(t * 2) * 4
	end)
	for i = 1, 4 do spawnCloud(1.2 + i * 0.25) end
	local spawner = task.spawn(function()
		while true do
			task.wait(0.22)
			spawnCloud(math.random(90, 160) / 100)
		end
	end)
	task.wait(c.Fly)
	TweenService:Create(fader, TweenInfo.new(c.FadeOut * 0.5), { BackgroundTransparency = 0 }):Play()
	task.wait(c.FadeOut * 0.5)
	task.cancel(spawner)
	conn:Disconnect()
	cut.Visible = false
	TweenService:Create(fader, TweenInfo.new(c.FadeOut), { BackgroundTransparency = 1 }):Play()
	task.wait(c.FadeOut)
	cutGui.Enabled = false
	cutscenePlaying = false
end

-- ------------------------------------------------------------ warp + return
local selectedCompanion: any = nil -- pigId string | false (ไม่พา)
local zoneModal, zoneBody, zoneTitle
local function zoneName(z: any): string
	return if isEn() then z.NameEN else z.NameTH
end

local function warpTo(zone: any)
	if cutscenePlaying then return end
	local ok, success, res = pcall(function() return Action:InvokeServer("Warp", zone.Id, selectedCompanion) end)
	if not ok or not success then
		toast(reasonText(if ok then res else "Error"), ICON.Lock, RED)
		return
	end
	if zoneModal then zoneModal.Visible = false end
	task.spawn(playCutscene, tr("กำลังบินไป", "Flying to"), zoneName(zone), zone.Id)
end

local function returnHome()
	if cutscenePlaying then return end
	local ok, success, res = pcall(function() return Action:InvokeServer("Return") end)
	if not ok or not success then
		toast(reasonText(if ok then res else "Error"), nil, RED)
		return
	end
	task.spawn(playCutscene, tr("กำลังบินกลับ", "Flying back"), tr("ฟาร์มของเรา", "Your farm"), nil)
end

-- ------------------------------------------------------------ zone picker
local zoneModalPanel
zoneModal, zoneModalPanel, zoneBody, zoneTitle = modal("ZoneModal", "หาของป่า", 860, 560)

local function renderZoneModal()
	zoneTitle.Text = tr("ออกหาของป่า", "Go Foraging")
	for _, ch in ipairs(zoneBody:GetChildren()) do ch:Destroy() end
	local s = state or {}
	-- แถวเลือกหมูติดตาม
	local compRow = frame(zoneBody, "Companion", UDim2.new(1, 0, 0, 92), nil, PARCH)
	corner(compRow, 14); stroke(compRow, TAN, 2)
	if ICON.Companion ~= "" then image(compRow, "Icon", ICON.Companion, UDim2.fromOffset(52, 52), UDim2.fromOffset(10, 20)) end
	local cl = label(compRow, "Label", tr("พาหมูไปด้วย (โอกาส +1 ชิ้น 20%)", "Bring a pig (20% chance of +1)"), UDim2.new(0, 190, 1, 0), UDim2.fromOffset(68, 0), 17, WOOD_DARK)
	cl.TextXAlignment = Enum.TextXAlignment.Left
	local scroll = Instance.new("ScrollingFrame")
	scroll.Name = "Pigs"
	scroll.BackgroundTransparency = 1
	scroll.Size = UDim2.new(1, -272, 1, -8)
	scroll.Position = UDim2.fromOffset(264, 4)
	scroll.ScrollingDirection = Enum.ScrollingDirection.X
	scroll.AutomaticCanvasSize = Enum.AutomaticSize.X
	scroll.CanvasSize = UDim2.new()
	scroll.ScrollBarThickness = 6
	scroll.ScrollBarImageColor3 = TAN
	scroll.Parent = compRow
	pad(scroll, 6, 6, 6, 12)
	local ll = Instance.new("UIListLayout")
	ll.FillDirection = Enum.FillDirection.Horizontal
	ll.Padding = UDim.new(0, 8)
	ll.Parent = scroll
	if selectedCompanion == nil then selectedCompanion = s.CompanionPigId or false end
	local options = { { Id = false, Name = tr("ไม่พา", "None") } }
	for _, p in ipairs(s.Pigs or {}) do table.insert(options, p) end
	for i, p in ipairs(options) do
		local sel = selectedCompanion == p.Id
		local b = button(scroll, "Pig" .. i, tostring(p.Name), UDim2.fromOffset(130, 58), nil,
			if sel then HONEY_T else WHITE, if sel then HONEY_B else CREAM_B)
		b.LayoutOrder = i
		b.TextColor3 = if sel then WHITE else WOOD_DARK
		b.TextSize = 16
		if not sel then b.TextStroke:Destroy() end -- ตัวอักษรสีเข้มบนพื้นขาว ไม่ต้องมีขอบ
		b.MouseButton1Click:Connect(function()
			selectedCompanion = p.Id
			renderZoneModal()
		end)
	end

	-- การ์ดโซน 2x2
	local grid = frame(zoneBody, "Zones", UDim2.new(1, 0, 1, -104), UDim2.fromOffset(0, 104))
	local gl = Instance.new("UIGridLayout")
	gl.CellSize = UDim2.new(0.5, -6, 0.5, -6)
	gl.CellPadding = UDim2.fromOffset(12, 12)
	gl.SortOrder = Enum.SortOrder.LayoutOrder
	gl.Parent = grid
	for _, z in ipairs(Cfg.Zones) do
		local info = s.Zones and s.Zones[z.Id] or {}
		local unlocked = info.Unlocked ~= false and (s.FarmLevel or 1) >= z.UnlockFarmLevel
		local card = frame(grid, z.Id, UDim2.new(), nil, WHITE)
		card.LayoutOrder = z.Order
		corner(card, 16)
		stroke(card, if unlocked then WOOD else TAN, 3)
		pad(card, 10)
		local zi = ICON["Zone_" .. z.Id]
		local textX = 0
		if zi and zi ~= "" then image(card, "Icon", zi, UDim2.fromOffset(64, 64)); textX = 72 end
		local name = label(card, "Name", string.format("%d. %s", z.Order, zoneName(z)), UDim2.new(1, -textX, 0, 28), UDim2.fromOffset(textX, 0), 20, WOOD_DARK)
		name.TextXAlignment = Enum.TextXAlignment.Left
		local sub = label(card, "Cooldown", tr(("เก็บซ้ำได้ทุก %d วินาที"):format(z.Cooldown), ("Regrows every %ds"):format(z.Cooldown)),
			UDim2.new(1, -textX, 0, 22), UDim2.fromOffset(textX, 30), 15, TEXT2, false)
		sub.TextXAlignment = Enum.TextXAlignment.Left
		-- ไอคอนวัตถุดิบของโซน
		local row = frame(card, "Ings", UDim2.new(1, 0, 0, 44), UDim2.fromOffset(0, 72))
		local rl = Instance.new("UIListLayout")
		rl.FillDirection = Enum.FillDirection.Horizontal
		rl.Padding = UDim.new(0, 6)
		rl.Parent = row
		for _, id in ipairs(Cfg.IngredientOrder) do
			local ing = Cfg.Ingredients[id]
			if ing.Zone == z.Order then
				local chip = frame(row, id, UDim2.fromOffset(84, 44), nil, if ing.Rare then Color3.fromRGB(255, 240, 190) else CREAM_T)
				corner(chip, 10); stroke(chip, if ing.Rare then GOLD else TAN, 2)
				local ic = matIcon(id)
				local lx = 4
				if ic ~= "" then image(chip, "Icon", ic, UDim2.fromOffset(34, 34), UDim2.fromOffset(4, 5)); lx = 40 end
				local nl = label(chip, "Name", matName(id), UDim2.new(1, -lx - 2, 1, 0), UDim2.fromOffset(lx, 0), 12, WOOD_DARK, false)
				nl.TextScaled = true
			end
		end
		local go = button(card, "Go", if unlocked then tr("บินไปเลย", "Fly there") else tr(("ปลดล็อกที่เลเวลฟาร์ม %d"):format(z.UnlockFarmLevel), ("Unlocks at Farm Lv.%d"):format(z.UnlockFarmLevel)),
			UDim2.new(1, 0, 0, 44), UDim2.new(0, 0, 1, -44), if unlocked then GREEN_T else Color3.fromRGB(200, 186, 166), if unlocked then GREEN_B else Color3.fromRGB(160, 140, 120))
		if not unlocked and ICON.Lock ~= "" then image(go, "Lock", ICON.Lock, UDim2.fromOffset(30, 30), UDim2.fromOffset(8, 7)) end
		go.MouseButton1Click:Connect(function()
			if unlocked then warpTo(z) else toast(reasonText("Locked"), ICON.Lock, RED) end
		end)
	end
end

local function openZoneModal()
	fetchState()
	renderZoneModal()
	zoneModal.Visible = true
end

-- ------------------------------------------------------------ sell shop
local shopModal, _shopPanel, shopBody, shopTitle = modal("ShopModal", "ร้านรับซื้อของป่า", 760, 560)
local hotCountdownLabel: TextLabel? = nil

local function sell(id: string?, qty: number?)
	local ok, success, res
	if id then
		ok, success, res = pcall(function() return Action:InvokeServer("Sell", id, qty) end)
	else
		ok, success, res = pcall(function() return Action:InvokeServer("SellAll") end)
	end
	if not ok or not success then
		toast(reasonText(if ok then res else "Error"), nil, RED)
		return
	end
	if state and type(res) == "table" and res.Materials then state.Materials = res.Materials end
	toast(tr("ขายได้ ", "Sold for ") .. fmt(res.Coins or 0) .. tr(" เหรียญ", " coins"), COIN_ICON, GOLD)
	return true
end

local renderShop
renderShop = function()
	shopTitle.Text = tr("ร้านรับซื้อของป่า", "Forage Buyer")
	for _, ch in ipairs(shopBody:GetChildren()) do ch:Destroy() end
	local s = state or {}
	local hot = s.Hot or {}
	local prices = s.Prices or {}
	local mats = s.Materials or {}

	-- ป้าย Hot Item
	local banner = frame(shopBody, "Hot", UDim2.new(1, 0, 0, 74), nil, Color3.fromRGB(255, 232, 200))
	corner(banner, 14); stroke(banner, Color3.fromRGB(236, 110, 60), 3)
	local bx = 10
	if ICON.Hot ~= "" then image(banner, "HotIcon", ICON.Hot, UDim2.fromOffset(54, 54), UDim2.fromOffset(10, 10)); bx = 72 end
	local hi = matIcon(hot.Id or "")
	if hi ~= "" then image(banner, "ItemIcon", hi, UDim2.fromOffset(54, 54), UDim2.fromOffset(bx, 10)); bx += 62 end
	local ht = label(banner, "Text", tr("Hot Item ชั่วโมงนี้: ", "Hot Item this hour: ") .. matName(hot.Id or "") .. ("  x%.2f"):format(hot.Mult or 1),
		UDim2.new(1, -bx - 150, 0, 40), UDim2.fromOffset(bx, 6), 20, Color3.fromRGB(176, 60, 30))
	ht.TextXAlignment = Enum.TextXAlignment.Left
	local hs = label(banner, "Sub", tr("ราคารับซื้อพิเศษ เปลี่ยนทุกชั่วโมง (ตรงกันทุกเซิร์ฟ)", "Special price, changes every hour"),
		UDim2.new(1, -bx - 150, 0, 22), UDim2.fromOffset(bx, 44), 14, TEXT2, false)
	hs.TextXAlignment = Enum.TextXAlignment.Left
	local cdl = label(banner, "Countdown", "", UDim2.fromOffset(130, 40), UDim2.new(1, -140, 0, 17), 22, WOOD_DARK)
	hotCountdownLabel = cdl

	-- รายการ
	local list = Instance.new("ScrollingFrame")
	list.Name = "List"
	list.BackgroundColor3 = PARCH
	list.Size = UDim2.new(1, 0, 1, -150)
	list.Position = UDim2.fromOffset(0, 84)
	list.AutomaticCanvasSize = Enum.AutomaticSize.Y
	list.CanvasSize = UDim2.new()
	list.ScrollBarThickness = 8
	list.ScrollBarImageColor3 = TAN
	list.Parent = shopBody
	corner(list, 14); stroke(list, TAN, 2)
	pad(list, 8, 16, 8, 8)
	local ll = Instance.new("UIListLayout")
	ll.Padding = UDim.new(0, 6)
	ll.SortOrder = Enum.SortOrder.LayoutOrder
	ll.Parent = list
	local totalValue, shown = 0, 0
	for order, id in ipairs(Cfg.IngredientOrder) do
		local ing = Cfg.Ingredients[id]
		local qty = tonumber(mats[id]) or 0
		if ing.Source == "Forage" and qty > 0 then
			shown += 1
			local price = prices[id] or ing.SellPrice
			totalValue += price * qty
			local isHot = hot.Id == id
			local row = frame(list, id, UDim2.new(1, 0, 0, 62), nil, if isHot then Color3.fromRGB(255, 244, 222) else WHITE)
			row.LayoutOrder = if isHot then 0 else order
			corner(row, 12); stroke(row, if isHot then Color3.fromRGB(236, 110, 60) else TAN, 2)
			local ic = matIcon(id)
			local x = 10
			if ic ~= "" then image(row, "Icon", ic, UDim2.fromOffset(48, 48), UDim2.fromOffset(8, 7)); x = 64 end
			local nm = label(row, "Name", matName(id) .. "  x" .. fmt(qty), UDim2.new(1, -x - 330, 0, 30), UDim2.fromOffset(x, 4), 18, WOOD_DARK)
			nm.TextXAlignment = Enum.TextXAlignment.Left
			local pl = label(row, "Price", tr("ราคา ", "Price ") .. fmt(price) .. tr(" / ชิ้น", " each") .. (if isHot then "  (Hot)" else ""),
				UDim2.new(1, -x - 330, 0, 22), UDim2.fromOffset(x, 34), 15, if isHot then Color3.fromRGB(196, 70, 30) else TEXT2, false)
			pl.TextXAlignment = Enum.TextXAlignment.Left
			local b1 = button(row, "Sell1", tr("ขาย 1", "Sell 1"), UDim2.fromOffset(100, 44), UDim2.new(1, -318, 0, 9), HONEY_T, HONEY_B)
			b1.MouseButton1Click:Connect(function() if sell(id, 1) then renderShop() end end)
			local ba = button(row, "SellAll", tr("ขายหมด ", "All ") .. fmt(price * qty), UDim2.fromOffset(200, 44), UDim2.new(1, -210, 0, 9))
			if ICON.Coin ~= "" or COIN_ICON ~= "" then
				ba.Text = "     " .. ba.Text
				image(ba, "Coin", COIN_ICON, UDim2.fromOffset(28, 28), UDim2.fromOffset(10, 8))
			end
			ba.MouseButton1Click:Connect(function() if sell(id, qty) then renderShop() end end)
		end
	end
	if shown == 0 then
		local e = label(list, "Empty", tr("ยังไม่มีของป่าในกระเป๋า ออกไปหาของป่าก่อนนะ", "No forage items yet. Go foraging first!"),
			UDim2.new(1, 0, 0, 120), nil, 18, TEXT2)
		local _ = e
	end
	local all = button(shopBody, "SellEverything", tr("ขายของป่าทั้งหมด  ", "Sell all forage  ") .. fmt(totalValue) .. tr(" เหรียญ", " coins"),
		UDim2.new(1, 0, 0, 54), UDim2.new(0, 0, 1, -56), HONEY_T, HONEY_B)
	all.TextSize = 22
	all.MouseButton1Click:Connect(function()
		if totalValue > 0 and sell(nil, nil) then renderShop() end
	end)
end

local function openShop()
	fetchState()
	renderShop()
	shopModal.Visible = true
end

-- ------------------------------------------------------------ HUD button
local hudBtn = Instance.new("ImageButton")
hudBtn.Name = "HudButton"
hudBtn.Size = UDim2.fromOffset(84, 84)
hudBtn.Position = UDim2.new(1, -96, 0.5, 40)
hudBtn.BackgroundColor3 = CREAM_T
hudBtn.Image = ICON.Forage
hudBtn.Parent = gui
corner(hudBtn, 20)
stroke(hudBtn, WOOD, 3)
vgrad(hudBtn, CREAM_T, CREAM_B)
local hudLbl = label(hudBtn, "Label", "", UDim2.new(1, 8, 0, 24), UDim2.new(0, -4, 1, -16), 15, WHITE)
local hs = Instance.new("UIStroke"); hs.Color = WOOD_DARK; hs.Thickness = 2; hs.Parent = hudLbl
local hudFallback = label(hudBtn, "Fallback", "", UDim2.new(1, -8, 1, -24), UDim2.fromOffset(4, 4), 16, WOOD_DARK)

local function refreshHud()
	local inZone = player:GetAttribute("ForageZone") ~= nil
	hudBtn.Image = if inZone then ICON.ReturnHome else ICON.Forage
	hudLbl.Text = if inZone then tr("กลับฟาร์ม", "Go Home") else tr("หาของป่า", "Forage")
	-- ยังไม่มีรูปไอคอน (รอ owner ส่ง) -> แสดงชื่อปุ่มกลางปุ่มแทน
	hudFallback.Visible = hudBtn.Image == ""
	hudFallback.Text = hudLbl.Text
	hudLbl.Visible = hudBtn.Image ~= ""
end
refreshHud()

-- จัดตำแหน่งปุ่มตามวิดเจ็ตเลเวลฟาร์ม (FarmLevelUI.HudWidget) ไม่ให้ทับกัน
--   มือถือ: วางซ้ายมือของวิดเจ็ต (ขวาล่างมีปุ่มกระโดด)   คอม: วางใต้วิดเจ็ต
local UserInputService = game:GetService("UserInputService")
local function layoutHudButton()
	local s = uiScale.Scale
	local flu = playerGui:FindFirstChild("FarmLevelUI")
	local widget = flu and flu:FindFirstChild("HudWidget", true)
	local hasWidget = widget and widget:IsA("GuiObject") and widget.AbsoluteSize.Y > 0
	if hasWidget and UserInputService.TouchEnabled then
		local x = widget.AbsolutePosition.X - hudBtn.AbsoluteSize.X - 8
		local y = widget.AbsolutePosition.Y + (widget.AbsoluteSize.Y - hudBtn.AbsoluteSize.Y) / 2
		hudBtn.Position = UDim2.new(0, (x - gui.AbsolutePosition.X) / s, 0, (y - gui.AbsolutePosition.Y) / s)
		return
	end
	local wantY = gui.AbsolutePosition.Y + gui.AbsoluteSize.Y * 0.5 + 40 * s
	if hasWidget then
		wantY = math.max(wantY, widget.AbsolutePosition.Y + widget.AbsoluteSize.Y + 8)
	end
	hudBtn.Position = UDim2.new(1, -96, 0, (wantY - gui.AbsolutePosition.Y) / s)
end
task.spawn(function()
	while gui.Parent do
		pcall(layoutHudButton)
		task.wait(1)
	end
end)
player:GetAttributeChangedSignal("ForageZone"):Connect(refreshHud)
player:GetAttributeChangedSignal("Language"):Connect(refreshHud)
hudBtn.MouseButton1Click:Connect(function()
	if player:GetAttribute("ForageZone") ~= nil then returnHome() else openZoneModal() end
end)

-- ------------------------------------------------------------ prompts
ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt, who: Player)
	if who ~= player then return end
	if prompt.Name == "ForageWarpPrompt" then
		openZoneModal()
	elseif prompt.Name == "ForageShopPrompt" then
		openShop()
	elseif prompt.Name == "ForageReturnPrompt" then
		returnHome()
	end
end)

-- แปลป้าย prompt เป็นภาษาอังกฤษเฉพาะในจอเรา
local function localizePrompt(pr: ProximityPrompt)
	if not isEn() then return end
	if pr.Name == "ForagePrompt" then
		pr.ActionText = "Gather"
		local node = pr:FindFirstAncestorWhichIsA("Model")
		local nt = node and node:GetAttribute("NodeType")
		local names = nt and Cfg.NodeNames[nt]
		if names then pr.ObjectText = names.EN end
	elseif pr.Name == "ForageWarpPrompt" then pr.ActionText = "Choose a zone"; pr.ObjectText = "Go Foraging"
	elseif pr.Name == "ForageShopPrompt" then pr.ActionText = "Sell forage"; pr.ObjectText = "Forage Buyer"
	elseif pr.Name == "ForageReturnPrompt" then pr.ActionText = "Warp home"; pr.ObjectText = "Back to farm"
	end
end
ProximityPromptService.PromptShown:Connect(function(pr) localizePrompt(pr) end)

-- ------------------------------------------------------------ per-player node hiding
local hidden: { [string]: { Node: Instance, ReadyAt: number, Board: BillboardGui? } } = {}

local function nodeById(id: string): Instance?
	for _, n in ipairs(CollectionService:GetTagged(Cfg.NodeTag)) do
		if n:GetAttribute("NodeId") == id then return n end
	end
	return nil
end

local function setNodeVisible(node: Instance, visible: boolean)
	for _, d in ipairs(node:GetDescendants()) do
		if d:IsA("BasePart") and d.Name ~= "Hit" then
			d.LocalTransparencyModifier = if visible then 0 else 0.85
		elseif d:IsA("ProximityPrompt") then
			d.Enabled = visible
		end
	end
end

local function hideNode(id: string, readyAt: number)
	local node = nodeById(id)
	if not node then return end
	setNodeVisible(node, false)
	local old = hidden[id]
	if old and old.Board then old.Board:Destroy() end
	local anchor = if node:IsA("Model") then node.PrimaryPart else node
	local bb = Instance.new("BillboardGui")
	bb.Name = "ForageRegrow"
	bb.Size = UDim2.fromOffset(120, 36)
	bb.StudsOffset = Vector3.new(0, 4.5, 0)
	bb.AlwaysOnTop = false
	bb.MaxDistance = 60
	bb.Adornee = anchor
	bb.Parent = gui
	local bg = frame(bb, "Bg", UDim2.fromScale(1, 1), nil, CREAM_T)
	corner(bg, 12); stroke(bg, WOOD, 2)
	local x = 6
	if ICON.Timer ~= "" then image(bg, "Icon", ICON.Timer, UDim2.fromOffset(26, 26), UDim2.fromOffset(6, 5)); x = 36 end
	label(bg, "T", "", UDim2.new(1, -x - 4, 1, 0), UDim2.fromOffset(x, 0), 17, WOOD_DARK)
	hidden[id] = { Node = node, ReadyAt = readyAt, Board = bb }
end

task.spawn(function()
	while true do
		task.wait(0.5)
		local t = serverNow()
		for id, h in pairs(hidden) do
			if t >= h.ReadyAt or not h.Node.Parent then
				if h.Node.Parent then setNodeVisible(h.Node, true) end
				if h.Board then h.Board:Destroy() end
				hidden[id] = nil
			elseif h.Board then
				local lbl = h.Board:FindFirstChild("Bg") and h.Board.Bg:FindFirstChild("T")
				if lbl then lbl.Text = mmss(h.ReadyAt - t) end
			end
		end
	end
end)

-- ------------------------------------------------------------ sparkle visuals
local sparkleFx: { [Instance]: { Instance } } = {}
local function applySparkle(node: Instance)
	local on = node:GetAttribute("Sparkling") == true
	local fx = sparkleFx[node]
	if on and not fx then
		local anchor = if node:IsA("Model") then node.PrimaryPart else node
		if not anchor then return end
		local list = {}
		local hl = Instance.new("Highlight")
		hl.FillColor = GOLD
		hl.FillTransparency = 0.6
		hl.OutlineColor = Color3.fromRGB(255, 240, 150)
		hl.DepthMode = Enum.HighlightDepthMode.Occluded
		hl.Adornee = node
		hl.Parent = node
		table.insert(list, hl)
		local sp = Instance.new("Sparkles")
		sp.SparkleColor = GOLD
		sp.Parent = anchor
		table.insert(list, sp)
		local bb = Instance.new("BillboardGui")
		bb.Name = "ForageSparkle"
		bb.Size = UDim2.fromOffset(150, 40)
		bb.StudsOffset = Vector3.new(0, 6, 0)
		bb.MaxDistance = 220
		bb.AlwaysOnTop = true
		bb.Adornee = anchor
		bb.Parent = gui
		local bg = frame(bb, "Bg", UDim2.fromScale(1, 1), nil, Color3.fromRGB(255, 236, 160))
		corner(bg, 14); stroke(bg, Color3.fromRGB(210, 150, 30), 2)
		local x = 6
		if ICON.Sparkle ~= "" then image(bg, "Icon", ICON.Sparkle, UDim2.fromOffset(30, 30), UDim2.fromOffset(5, 5)); x = 38 end
		label(bg, "T", tr("วิบวับ x3!", "Sparkling x3!"), UDim2.new(1, -x - 4, 1, 0), UDim2.fromOffset(x, 0), 18, Color3.fromRGB(150, 80, 10))
		table.insert(list, bb)
		sparkleFx[node] = list
	elseif not on and fx then
		for _, i in ipairs(fx) do i:Destroy() end
		sparkleFx[node] = nil
	end
end
local function watchNode(node: Instance)
	applySparkle(node)
	node:GetAttributeChangedSignal("Sparkling"):Connect(function() applySparkle(node) end)
end
for _, n in ipairs(CollectionService:GetTagged(Cfg.NodeTag)) do watchNode(n) end
CollectionService:GetInstanceAddedSignal(Cfg.NodeTag):Connect(watchNode)
CollectionService:GetInstanceRemovedSignal(Cfg.NodeTag):Connect(function(n)
	local fx = sparkleFx[n]
	if fx then for _, i in ipairs(fx) do i:Destroy() end end
	sparkleFx[n] = nil
end)

-- ------------------------------------------------------------ companion "!" alert
local alertBoard: BillboardGui? = nil
task.spawn(function()
	while true do
		task.wait(0.4)
		local show = false
		local model = nil
		if player:GetAttribute("HasCompanionPig") == true then
			local world = Workspace:FindFirstChild("World")
			local folder = world and world:FindFirstChild(Cfg.WorldFolderName)
			model = folder and folder:FindFirstChild("ForageCompanion_" .. player.UserId)
			if model then
				local pos = model:GetPivot().Position
				for node in pairs(sparkleFx) do
					local anchor = if node:IsA("Model") then node.PrimaryPart else node
					if anchor and (anchor.Position - pos).Magnitude <= Cfg.CompanionAlertRadius then
						local id = node:GetAttribute("NodeId")
						if not (id and hidden[id]) then show = true break end
					end
				end
			end
		end
		if show and model then
			if not alertBoard or alertBoard.Adornee ~= model then
				if alertBoard then alertBoard:Destroy() end
				local bb = Instance.new("BillboardGui")
				bb.Name = "CompanionAlert"
				bb.Size = UDim2.fromOffset(52, 52)
				bb.StudsOffset = Vector3.new(0, 4, 0)
				bb.AlwaysOnTop = true
				bb.Adornee = model
				bb.Parent = gui
				if ICON.Alert ~= "" then
					image(bb, "Icon", ICON.Alert, UDim2.fromScale(1, 1))
				else
					local bg = frame(bb, "Bg", UDim2.fromScale(1, 1), nil, GOLD)
					corner(bg, 26); stroke(bg, WOOD_DARK, 3)
					label(bg, "T", "!", UDim2.fromScale(1, 1), nil, 34, WOOD_DARK)
				end
				alertBoard = bb
				local up = TweenService:Create(bb, TweenInfo.new(0.45, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), { StudsOffset = Vector3.new(0, 5, 0) })
				up:Play()
			end
		elseif alertBoard then
			alertBoard:Destroy()
			alertBoard = nil
		end
	end
end)

-- ------------------------------------------------------------ server events
Event.OnClientEvent:Connect(function(kind: string, data: any)
	if kind == "Collected" and type(data) == "table" then
		hideNode(data.NodeId, data.ReadyAt)
		local text = "+" .. tostring(data.Amount) .. " " .. matName(data.ItemId)
		if data.Sparkle then text ..= tr("  (วิบวับ!)", "  (Sparkling!)") end
		if data.CompanionBonus then text ..= tr("  หมูช่วยหา +1", "  Pig found +1") end
		local spec = MaterialRegistry[data.ItemId]
		toast(text, matIcon(data.ItemId), if spec and spec.Rarity == "Rare" then GOLD else nil)
		if state and state.Materials then
			state.Materials[data.ItemId] = (state.Materials[data.ItemId] or 0) + data.Amount
		end
	elseif kind == "Hot" and type(data) == "table" then
		if state then
			state.Hot = data
			fetchState()
		end
		if shopModal.Visible then renderShop() end
	elseif kind == "Sparkle" then
		toast(tr("มีจุดวิบวับเกิดขึ้นในโซนหาของป่า!", "Sparkling spots appeared in the forage zones!"), ICON.Sparkle, GOLD)
	end
end)

-- Hot countdown ticker
task.spawn(function()
	while true do
		task.wait(1)
		if shopModal.Visible and hotCountdownLabel and state and state.Hot then
			local left = math.floor((state.Hot.EndsAt or 0) - serverNow())
			if left <= 0 then
				fetchState()
				renderShop()
			else
				hotCountdownLabel.Text = string.format("%d:%02d:%02d", left // 3600, (left % 3600) // 60, left % 60)
			end
		end
	end
end)

-- โหลดคูลดาวน์ค้าง (rejoin ในเซิร์ฟเดิม)
task.defer(function()
	local s = fetchState()
	if s and s.Cooldowns then
		for id, readyAt in pairs(s.Cooldowns) do hideNode(id, readyAt) end
	end
end)
