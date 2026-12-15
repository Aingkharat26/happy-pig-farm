--!strict
--[[
    [PigMarketRedesign 2026-12-15] Cozy Valley Farm Shop UI (Pig Shop & Food/Supplies)
    Studio path: StarterPlayer.StarterPlayerScripts.UI.PigMarketUI (LocalScript)
    ScreenGui.Name = "PigMarketUI" | Panel.Name = "Shop" (tracked by HudLayoutGuard) | DisplayOrder = 24
    Remotes.PigMarket contracts: "Open", "Inventory", "BuyPig" (command, id, qty, seq, gender), "BuyItem" (command, id, qty, seq)
    Server PigService enforces proximity per NPC:
      - Pippa (npcId == "PigShop") -> BuyPig
      - Lily  (npcId == "Lily")    -> BuyItem
    Both tabs remain visible in the tab bar; the opposite NPC's tab shows a lock badge and
    displays a helpful stall redirect toast instead of letting the player hit TooFar.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ProximityPromptService = game:GetService("ProximityPromptService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Remotes = ReplicatedStorage:WaitForChild("Remotes")

local L10n = require(Shared.Config.Localization)
local BreedRegistry = require(Shared.Config.PigBreedRegistry)
local ItemRegistry = require(Shared.Config.ItemRegistry)
local EconomyConfig = require(Shared.Config.PigEconomyConfig)
local CareConfig = require(Shared.Config.PigCareConfig)
local GameIcons = require(Shared.Config.GameIcons)
local PigPortrait3D = require(Shared.Modules.PigPortrait3D)
local okCoopCfg, CoopBoothConfig = pcall(function()
	return require(Shared.Config:WaitForChild("CoopBoothConfig", 5))
end)
local GENDER_ICONS = {
	Male = (okCoopCfg and type(CoopBoothConfig) == "table" and CoopBoothConfig.Icons and CoopBoothConfig.Icons.Male) or GameIcons.Pig,
	Female = (okCoopCfg and type(CoopBoothConfig) == "table" and CoopBoothConfig.Icons and CoopBoothConfig.Icons.Female) or GameIcons.Pig,
}

local rMarket = Remotes:WaitForChild("PigMarket", 30) :: RemoteFunction?

local BREED_DIAGRAM_ICON = "rbxassetid://103736501608348"
local SUPPLY_FOOD_IDS = { "I016", "I017", "I018", "I019", "I020", "I021", "I022", "I023", "I024", "I025" }
local SUPPLY_POTION_IDS = { "I002", "I004", "I007", "I008", "I010", "I011", "I012" }

-- Custom-illustrated 2D game-art Pig Rarity Badges (Roblox Cloud assets)
local RARITY_BADGE_IMAGES: { [string]: string } = {
	Common    = "rbxassetid://103888024511281",
	Uncommon  = "rbxassetid://73611875261556",
	Rare      = "rbxassetid://129198051865868",
	Epic      = "rbxassetid://139922164057130",
	Legendary = "rbxassetid://78703723400675",
	Legend    = "rbxassetid://78703723400675",
	Special   = "rbxassetid://85181414077741",
	Secret    = "rbxassetid://113855136748411",
	Limited   = "rbxassetid://125740558931352",
}

local RARITY_PILL_KEYS: { string } = { "Uncommon", "Rare", "Epic", "Legendary", "Special", "Secret" }

local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end

-- Cozy Valley Warm Wood & Cream Palette (GEMINI.md Rule 3)
local C = {
	Panel1 = rgb(255, 246, 224),
	Panel2 = rgb(246, 230, 198),
	Parchment = rgb(246, 230, 198),
	ParchmentDark = rgb(232, 212, 174),
	WoodStroke = rgb(132, 74, 34),
	Tan = rgb(184, 132, 78),
	CardTop = rgb(255, 253, 246),
	CardBot = rgb(249, 238, 214),
	Text = rgb(72, 38, 16),
	Text2 = rgb(132, 86, 48),
	Honey1 = rgb(246, 174, 52),
	Honey2 = rgb(224, 128, 32),
	HoneyStroke = rgb(168, 92, 24),
	Close = rgb(224, 68, 76),
	CloseStroke = rgb(150, 36, 44),
	Green1 = rgb(104, 206, 112),
	Green = rgb(46, 146, 84),
	GreenDark = rgb(30, 104, 56),
	GreenEdge = rgb(24, 84, 44),
	Gold1 = rgb(255, 214, 82),
	Gold2 = rgb(228, 148, 26),
	GoldDark = rgb(172, 104, 16),
	GoldEdge = rgb(134, 76, 12),
	Blue1 = rgb(98, 182, 250),
	Blue2 = rgb(52, 132, 220),
	BlueEdge = rgb(34, 92, 162),
	Pink1 = rgb(246, 122, 172),
	Pink2 = rgb(214, 68, 128),
	PinkEdge = rgb(154, 40, 88),
	Coral = rgb(212, 68, 62),
	Muted1 = rgb(226, 210, 184),
	Muted2 = rgb(198, 178, 148),
	MutedLip = rgb(150, 124, 96),
	MutedEdge = rgb(118, 92, 64),
	White = Color3.new(1, 1, 1),
}

local function isEn(): boolean
	return L10n.GetLanguage(player) == "en"
end

local function tx(th: string, en: string): string
	return if isEn() then en else th
end

local function fmt(n: number): string
	local v = math.floor(tonumber(n) or 0)
	local sign = if v < 0 then "-" else ""
	local s = tostring(math.abs(v))
	local out = s:reverse():gsub("(%d%d%d)", "%1,"):reverse()
	out = (out:gsub("^,", ""))
	return sign .. out
end

-- ============================================================ UI Helpers
-- Note: NEVER set TextWrapped = false after TextScaled = true (resets TextScaled to false).
-- Note: NEVER attach UIGradient directly on TextButton/TextLabel with white text; use child Bg Frame + Label.
local function corner(inst: Instance, r: number): UICorner
	local u = Instance.new("UICorner")
	u.CornerRadius = UDim.new(0, r)
	u.Parent = inst
	return u
end

local function borderStroke(inst: Instance, col: Color3, thickness: number): UIStroke
	local s = Instance.new("UIStroke")
	s.Color = col
	s.Thickness = thickness
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	s.Parent = inst
	return s
end

local function textStroke(inst: Instance, col: Color3, thickness: number): UIStroke
	local s = Instance.new("UIStroke")
	s.Color = col
	s.Thickness = thickness
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual
	s.Parent = inst
	return s
end

local function grad(inst: Instance, c0: Color3, c1: Color3, rot: number?): UIGradient
	local g = Instance.new("UIGradient")
	g.Color = ColorSequence.new(c0, c1)
	g.Rotation = rot or 90
	g.Parent = inst
	return g
end

local function pad(inst: Instance, t: number, b: number, l: number, r: number): UIPadding
	local p = Instance.new("UIPadding")
	p.PaddingTop = UDim.new(0, t)
	p.PaddingBottom = UDim.new(0, b)
	p.PaddingLeft = UDim.new(0, l)
	p.PaddingRight = UDim.new(0, r)
	p.Parent = inst
	return p
end

local function textLimit(inst: Instance, mn: number, mx: number): UITextSizeConstraint
	local lim = inst:FindFirstChildOfClass("UITextSizeConstraint") or Instance.new("UITextSizeConstraint")
	lim.MinTextSize = mn
	lim.MaxTextSize = math.max(mn, mx)
	lim.Parent = inst
	return lim
end

local function makeSheen(parent: Instance, radius: number?, zIdx: number?): Frame
	local s = Instance.new("Frame")
	s.Name = "Sheen"
	s.Position = UDim2.fromOffset(4, 3)
	s.Size = UDim2.new(1, -8, 0.36, 0)
	s.BackgroundColor3 = C.White
	s.BackgroundTransparency = 0.68
	s.BorderSizePixel = 0
	s.ZIndex = zIdx or 1
	s.Active = false
	s.Parent = parent
	corner(s, radius or 10)
	local g = Instance.new("UIGradient")
	g.Rotation = 90
	g.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.15),
		NumberSequenceKeypoint.new(1, 1),
	})
	g.Parent = s
	return s
end

local function makeLabel(
	parent: Instance,
	text: string,
	pos: UDim2,
	size: UDim2,
	maxTs: number,
	col: Color3?,
	xa: Enum.TextXAlignment?,
	minTs: number?
): TextLabel
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.Position = pos
	l.Size = size
	l.Text = text
	l.TextColor3 = col or C.Text
	l.Font = Enum.Font.GothamBold
	l.TextScaled = true
	l.TextWrapped = true
	l.TextTruncate = Enum.TextTruncate.AtEnd
	l.TextXAlignment = xa or Enum.TextXAlignment.Left
	textLimit(l, minTs or 10, maxTs)
	l.Parent = parent
	return l
end

local function makeIcon(parent: Instance, imageId: string, pos: UDim2, size: UDim2, anchor: Vector2?, zIdx: number?): ImageLabel
	local im = Instance.new("ImageLabel")
	im.BackgroundTransparency = 1
	im.Image = imageId
	im.Position = pos
	im.Size = size
	im.AnchorPoint = anchor or Vector2.zero
	im.ScaleType = Enum.ScaleType.Fit
	im.ZIndex = zIdx or 2
	im.Parent = parent
	return im
end

-- Glossy 3D button with separate Bg Frame (for UIGradient) + Label TextLabel (pure crisp text)
local function make3DBtn(
	parent: Instance,
	name: string,
	pos: UDim2,
	size: UDim2,
	topCol: Color3,
	botCol: Color3,
	lipCol: Color3,
	edgeCol: Color3,
	text: string,
	maxTs: number,
	txtCol: Color3?,
	strokeCol: Color3?
): (Frame, TextButton, Frame, TextLabel)
	local wrap = Instance.new("Frame")
	wrap.Name = name
	wrap.Position = pos
	wrap.Size = size
	wrap.BackgroundColor3 = lipCol
	wrap.BorderSizePixel = 0
	wrap.Parent = parent
	corner(wrap, 12)
	borderStroke(wrap, edgeCol, 1.8)

	local face = Instance.new("TextButton")
	face.Name = "Face"
	face.Size = UDim2.new(1, 0, 1, -4)
	face.BackgroundTransparency = 1
	face.BorderSizePixel = 0
	face.Text = ""
	face.AutoButtonColor = false
	face.Parent = wrap

	local bg = Instance.new("Frame")
	bg.Name = "Bg"
	bg.Size = UDim2.fromScale(1, 1)
	bg.BackgroundColor3 = C.White
	bg.BorderSizePixel = 0
	bg.ZIndex = 1
	bg.Active = false
	bg.Parent = face
	corner(bg, 11)
	grad(bg, topCol, botCol, 90)
	makeSheen(bg, 9, 2)

	local hover = Instance.new("Frame")
	hover.Name = "HoverShade"
	hover.Size = UDim2.fromScale(1, 1)
	hover.BackgroundColor3 = Color3.new(0, 0, 0)
	hover.BackgroundTransparency = 1
	hover.BorderSizePixel = 0
	hover.ZIndex = 3
	hover.Active = false
	hover.Parent = face
	corner(hover, 11)

	local label = makeLabel(face, text, UDim2.fromScale(0, 0), UDim2.fromScale(1, 1), maxTs, txtCol or C.White, Enum.TextXAlignment.Center, 12)
	label.Name = "Label"
	label.Font = Enum.Font.GothamBlack
	label.ZIndex = 4
	pad(label, 2, 2, 6, 6)
	if strokeCol then
		textStroke(label, strokeCol, 1.4)
	end

	face.MouseEnter:Connect(function()
		hover.BackgroundTransparency = 0.92
	end)
	face.MouseLeave:Connect(function()
		hover.BackgroundTransparency = 1
		face.Position = UDim2.fromOffset(0, 0)
	end)
	face.MouseButton1Down:Connect(function()
		hover.BackgroundTransparency = 0.84
		face.Position = UDim2.fromOffset(0, 2)
	end)
	face.MouseButton1Up:Connect(function()
		hover.BackgroundTransparency = 0.92
		face.Position = UDim2.fromOffset(0, 0)
	end)

	return wrap, face, bg, label
end

-- Flat pill button with separate Bg Frame + Label TextLabel (safe for toggles/tabs)
local function makePillBtn(
	parent: Instance,
	name: string,
	pos: UDim2,
	size: UDim2,
	text: string,
	maxTs: number,
	iconId: string?,
	iconPx: number?
): (TextButton, Frame, UIStroke, TextLabel, UIGradient, ImageLabel?)
	local b = Instance.new("TextButton")
	b.Name = name
	b.Position = pos
	b.Size = size
	b.BackgroundTransparency = 1
	b.BorderSizePixel = 0
	b.Text = ""
	b.AutoButtonColor = false
	b.Parent = parent

	local bg = Instance.new("Frame")
	bg.Name = "Bg"
	bg.Size = UDim2.fromScale(1, 1)
	bg.BackgroundColor3 = C.White
	bg.BorderSizePixel = 0
	bg.ZIndex = 1
	bg.Active = false
	bg.Parent = b
	corner(bg, 11)
	local st = borderStroke(bg, C.Tan, 1.6)
	local gr = grad(bg, C.CardTop, C.CardBot, 90)
	makeSheen(bg, 9, 2)

	local content = Instance.new("Frame")
	content.Name = "Content"
	content.Size = UDim2.fromScale(1, 1)
	content.BackgroundTransparency = 1
	content.ZIndex = 3
	content.Active = false
	content.Parent = b

	local label: TextLabel
	local ico: ImageLabel? = nil
	if iconId and iconId ~= "" then
		pad(content, 2, 2, 6, 6)
		local ll = Instance.new("UIListLayout")
		ll.FillDirection = Enum.FillDirection.Horizontal
		ll.HorizontalAlignment = Enum.HorizontalAlignment.Center
		ll.VerticalAlignment = Enum.VerticalAlignment.Center
		ll.Padding = UDim.new(0, 6)
		ll.SortOrder = Enum.SortOrder.LayoutOrder
		ll.Parent = content

		local sz = iconPx or 22
		local im = Instance.new("ImageLabel")
		im.Name = "Icon"
		im.LayoutOrder = 1
		im.BackgroundTransparency = 1
		im.Image = iconId
		im.Size = UDim2.fromOffset(sz, sz)
		im.ScaleType = Enum.ScaleType.Fit
		im.ZIndex = 3
		im.Active = false
		im.Parent = content
		ico = im

		label = Instance.new("TextLabel")
		label.Name = "Label"
		label.LayoutOrder = 2
		label.BackgroundTransparency = 1
		label.Size = UDim2.fromOffset(0, sz + 6)
		label.AutomaticSize = Enum.AutomaticSize.X
		label.Text = text
		label.TextColor3 = C.Text
		label.Font = Enum.Font.GothamBlack
		label.TextScaled = false
		label.TextSize = math.max(12, maxTs - 2)
		label.TextWrapped = false
		label.TextTruncate = Enum.TextTruncate.AtEnd
		label.TextXAlignment = Enum.TextXAlignment.Left
		label.ZIndex = 3
		label.Active = false
		label.Parent = content
	else
		label = makeLabel(content, text, UDim2.fromScale(0, 0), UDim2.fromScale(1, 1), maxTs, C.Text, Enum.TextXAlignment.Center, 11)
		label.Name = "Label"
		label.Font = Enum.Font.GothamBlack
		label.ZIndex = 3
		pad(label, 2, 2, 4, 4)
	end
	local tSt = textStroke(label, C.WoodStroke, 0)
	tSt.Transparency = 1

	b.MouseButton1Down:Connect(function()
		bg.Position = UDim2.fromOffset(0, 1)
		content.Position = UDim2.fromOffset(0, 1)
	end)
	b.MouseButton1Up:Connect(function()
		bg.Position = UDim2.fromOffset(0, 0)
		content.Position = UDim2.fromOffset(0, 0)
	end)
	b.MouseLeave:Connect(function()
		bg.Position = UDim2.fromOffset(0, 0)
		content.Position = UDim2.fromOffset(0, 0)
	end)

	return b, bg, st, label, gr, ico
end

-- ============================================================ ScreenGui & Panel
local screen = Instance.new("ScreenGui")
screen.Name = "PigMarketUI"
screen.ResetOnSpawn = false
screen.IgnoreGuiInset = false
screen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
screen.DisplayOrder = 24
screen.Parent = playerGui

-- Active Frame blocks world clicks behind the shop without darkening the screen or auto-closing on backdrop click
local backdrop = Instance.new("Frame")
backdrop.Name = "Backdrop"
backdrop.Size = UDim2.fromScale(1, 1)
backdrop.BackgroundColor3 = rgb(40, 24, 12)
backdrop.BackgroundTransparency = 1
backdrop.BorderSizePixel = 0
backdrop.Active = true
backdrop.Visible = false
backdrop.ZIndex = 10
backdrop.Parent = screen

local HEADER_H = 54
local TAB_H = 46
local BODY_TOP_NO_TAB = 10 + HEADER_H + 8
local BODY_TOP_WITH_TAB = BODY_TOP_NO_TAB + TAB_H + 8

local panel = Instance.new("Frame")
panel.Name = "Shop"
panel.AnchorPoint = Vector2.new(0.5, 0.5)
panel.Position = UDim2.fromScale(0.5, 0.5)
panel.Size = UDim2.fromOffset(860, 560)
panel.BackgroundColor3 = C.White
panel.BorderSizePixel = 0
panel.Active = true
panel.Visible = false
panel.ZIndex = 12
panel.Parent = screen
corner(panel, 22)
borderStroke(panel, C.WoodStroke, 3.5)
grad(panel, C.Panel1, C.Panel2, 90)

local panelScale = Instance.new("UIScale")
panelScale.Name = "FitScale"
panelScale.Scale = 1
panelScale.Parent = panel

do
	local inner = Instance.new("Frame")
	inner.Name = "InnerLine"
	inner.Position = UDim2.fromOffset(5, 5)
	inner.Size = UDim2.new(1, -10, 1, -10)
	inner.BackgroundTransparency = 1
	inner.Active = false
	inner.ZIndex = 13
	inner.Parent = panel
	corner(inner, 18)
	local s = borderStroke(inner, C.Tan, 1.4)
	s.Transparency = 0.45
end

-- Header bar
local header = Instance.new("Frame")
header.Name = "Header"
header.Position = UDim2.fromOffset(10, 10)
header.Size = UDim2.new(1, -20, 0, HEADER_H)
header.BackgroundColor3 = C.White
header.BorderSizePixel = 0
header.ZIndex = 14
header.Parent = panel
corner(header, 14)
borderStroke(header, C.HoneyStroke, 2)
grad(header, C.Honey1, C.Honey2, 90)
makeSheen(header, 10, 1)

local headerIcon = makeIcon(header, GameIcons.Pig, UDim2.new(0, 12, 0.5, 0), UDim2.fromOffset(32, 32), Vector2.new(0, 0.5), 15)
headerIcon.Name = "TitleIcon"

local headerTitle = makeLabel(header, "", UDim2.fromOffset(50, 0), UDim2.new(1, -320, 1, 0), 32, C.White, Enum.TextXAlignment.Left, 10)
headerTitle.Name = "Title"
headerTitle.Font = Enum.Font.GothamBlack
headerTitle.ZIndex = 15
textStroke(headerTitle, rgb(120, 60, 16), 2)
pad(headerTitle, 4, 4, 0, 4)

-- Spacious Live Coin Pill (14px clear gap to CloseButtonWrap; never truncates 1,924,192+)
local coinPill = Instance.new("Frame")
coinPill.Name = "CoinPill"
coinPill.AnchorPoint = Vector2.new(1, 0.5)
coinPill.Position = UDim2.new(1, -66, 0.5, 0)
coinPill.Size = UDim2.fromOffset(192, 38)
coinPill.BackgroundColor3 = rgb(255, 248, 228)
coinPill.BorderSizePixel = 0
coinPill.ZIndex = 15
coinPill.Parent = header
corner(coinPill, 19)
borderStroke(coinPill, C.HoneyStroke, 2)

local coinIcon = makeIcon(coinPill, GameIcons.Coin, UDim2.new(0, 8, 0.5, 0), UDim2.fromOffset(24, 24), Vector2.new(0, 0.5), 16)
coinIcon.Name = "CoinIcon"

local coinLbl = Instance.new("TextLabel")
coinLbl.Name = "CoinAmount"
coinLbl.Position = UDim2.fromOffset(34, 0)
coinLbl.Size = UDim2.new(1, -44, 1, 0)
coinLbl.BackgroundTransparency = 1
coinLbl.Font = Enum.Font.GothamBlack
coinLbl.TextColor3 = C.Text
coinLbl.TextWrapped = false
coinLbl.TextScaled = true
coinLbl.TextXAlignment = Enum.TextXAlignment.Right
coinLbl.Text = "0"
coinLbl.ZIndex = 16
coinLbl.Parent = coinPill
textLimit(coinLbl, 10, 23)
pad(coinLbl, 3, 3, 0, 2)

-- Close X button (separate Bg + Label so gradient/color never tints text)
local closeWrap = Instance.new("Frame")
closeWrap.Name = "CloseButtonWrap"
closeWrap.AnchorPoint = Vector2.new(1, 0.5)
closeWrap.Position = UDim2.new(1, -8, 0.5, 0)
closeWrap.Size = UDim2.fromOffset(44, 42)
closeWrap.BackgroundColor3 = C.CloseStroke
closeWrap.BorderSizePixel = 0
closeWrap.ZIndex = 15
closeWrap.Parent = header
corner(closeWrap, 11)
borderStroke(closeWrap, rgb(118, 24, 30), 1.8)

local closeBtn = Instance.new("TextButton")
closeBtn.Name = "CloseButton"
closeBtn.Size = UDim2.new(1, 0, 1, -3)
closeBtn.BackgroundColor3 = C.Close
closeBtn.BorderSizePixel = 0
closeBtn.Text = ""
closeBtn.AutoButtonColor = false
closeBtn.ZIndex = 16
closeBtn.Parent = closeWrap
corner(closeBtn, 10)
makeSheen(closeBtn, 8, 17)

local closeLbl = makeLabel(closeBtn, "X", UDim2.fromScale(0, 0), UDim2.fromScale(1, 1), 24, C.White, Enum.TextXAlignment.Center, 12)
closeLbl.Font = Enum.Font.GothamBlack
closeLbl.ZIndex = 18
textStroke(closeLbl, rgb(120, 24, 32), 1.4)

-- 2-Tab Pill Bar right below header
local tabBar = Instance.new("Frame")
tabBar.Name = "TabBar"
tabBar.Position = UDim2.fromOffset(14, 10 + HEADER_H + 8)
tabBar.Size = UDim2.new(1, -28, 0, TAB_H)
tabBar.BackgroundColor3 = C.ParchmentDark
tabBar.BorderSizePixel = 0
tabBar.ZIndex = 14
tabBar.Parent = panel
corner(tabBar, 13)
borderStroke(tabBar, C.Tan, 1.6)
pad(tabBar, 4, 4, 4, 4)

local foodTabBtn, foodTabBg, foodTabStroke, foodTabLbl, foodTabGrad, foodTabIco =
	makePillBtn(tabBar, "FoodTab", UDim2.fromOffset(0, 0), UDim2.new(0.5, -3, 1, 0), "", 22, GameIcons.Wheat, 24)
foodTabBtn.ZIndex = 15

local potionsTabBtn, potionsTabBg, potionsTabStroke, potionsTabLbl, potionsTabGrad, potionsTabIco =
	makePillBtn(tabBar, "PotionsTab", UDim2.new(0.5, 3, 0, 0), UDim2.new(0.5, -3, 1, 0), "", 22, GameIcons.Medicine, 24)
potionsTabBtn.ZIndex = 15

-- Body container
local body = Instance.new("Frame")
body.Name = "Body"
body.Position = UDim2.fromOffset(14, BODY_TOP_NO_TAB)
body.Size = UDim2.new(1, -28, 1, -(BODY_TOP_NO_TAB + 12))
body.BackgroundTransparency = 1
body.ZIndex = 14
body.Parent = panel

-- Toast inside PigMarketUI
local toast = Instance.new("Frame")
toast.Name = "Toast"
toast.AnchorPoint = Vector2.new(0.5, 0)
toast.Position = UDim2.new(0.5, 0, 0, 12)
toast.Size = UDim2.new(0.9, 0, 0, 48)
toast.BackgroundColor3 = C.Panel1
toast.BorderSizePixel = 0
toast.Visible = false
toast.ZIndex = 60
toast.Parent = screen
corner(toast, 12)
local toastStroke = borderStroke(toast, C.WoodStroke, 2.4)
do
	local m = Instance.new("UISizeConstraint")
	m.MaxSize = Vector2.new(460, 48)
	m.Parent = toast
end
local toastLbl = makeLabel(toast, "", UDim2.fromScale(0, 0), UDim2.fromScale(1, 1), 20, C.Text, Enum.TextXAlignment.Center, 11)
toastLbl.ZIndex = 61
pad(toastLbl, 4, 4, 12, 12)

local toastSeq = 0
local function showToast(msg: string, isError: boolean?)
	toastSeq += 1
	local mySeq = toastSeq
	toast.BackgroundColor3 = if isError then rgb(255, 236, 232) else rgb(238, 252, 234)
	toastStroke.Color = if isError then C.Coral else C.GreenDark
	toastLbl.TextColor3 = if isError then rgb(138, 34, 30) else C.GreenDark
	toastLbl.Text = msg
	toast.Visible = true
	task.delay(3.2, function()
		if toastSeq == mySeq then
			toast.Visible = false
		end
	end)
end

-- ============================================================ State & Data
local activeTab: "Pigs" | "Supplies" = "Pigs"
local lockedTab: ("Pigs" | "Supplies")? = nil -- enforced by server PigService NPC proximity check
local suppliesCategory: "Food" | "PotionsGenes" = "Food"
local selectedGender: "Male" | "Female" = "Female"
local featuredPigId = if BreedRegistry.ById["C001"] then "C001" elseif BreedRegistry.ById["P001"] then "P001" else "C001"

local shopState = {
	Coins = tonumber(player:GetAttribute("Coins")) or 0,
	PigCount = tonumber(player:GetAttribute("PigCount")) or 0,
	FarmCapacity = tonumber(player:GetAttribute("FarmCapacity")) or EconomyConfig.FarmCapacity or 5,
	Sequence = 0,
	Prices = {} :: { [string]: number },
	Items = {} :: { [string]: number },
}

local narrow = false
local panelK = 1
local busyBuy = false

local LAND = { MinW = 640, MinH = 440, MaxW = 860, MaxH = 560 }
local PORT = { MinW = 340, MinH = 560, MaxW = 440, MaxH = 720 }

local function invokeMarket(command: string, id: string?, qty: number?, gender: string?): (boolean, any)
	if not rMarket then
		return false, "Unavailable"
	end
	local seq = (shopState.Sequence or 0) + 1
	local ok, first, second = pcall(function()
		return (rMarket :: RemoteFunction):InvokeServer(command, id, qty, seq, gender)
	end)
	if not ok then
		return false, tostring(first or "Unavailable")
	end
	if type(first) == "boolean" then
		return first, second
	end
	if type(first) == "table" then
		return true, first
	end
	return false, first
end

local ERR_MAP: { [string]: { string } } = {
	InsufficientCoins = { "เหรียญไม่พอ!", "Not enough coins!" },
	Insufficient = { "เหรียญไม่พอ!", "Not enough coins!" },
	NotEnoughCoins = { "เหรียญไม่พอ!", "Not enough coins!" },
	FarmFull = { "คอกหมูเต็มแล้ว! อัปเกรดฟาร์มหรือเก็บเข้าคลังก่อน", "Your farm is full! Upgrade your farm or store a pig first." },
	CapacityReached = { "คอกหมูเต็มแล้ว! อัปเกรดฟาร์มหรือเก็บเข้าคลังก่อน", "Your farm is full! Upgrade your farm or store a pig first." },
	Full = { "คอกหมูเต็มแล้ว!", "Farm is full!" },
	MaxStack = { "ไอเทมเต็มจำนวนสูงสุดแล้ว", "Maximum stack reached." },
	Invalid = { "ไม่สามารถซื้อรายการนี้ได้", "This item is not available." },
	Denied = { "ไม่สามารถซื้อที่นี่ได้", "Not allowed here." },
	SpawnFailed = { "สร้างหมูไม่สำเร็จ กรุณาลองใหม่", "Could not spawn pig. Please try again." },
	Busy = { "กำลังทำรายการอยู่ กรุณารอสักครู่", "Please wait a moment." },
	Cooldown = { "กรุณารอสักครู่", "Please wait a moment." },
	Unavailable = { "ร้านค้ายังไม่พร้อม กรุณาลองใหม่", "Shop is temporarily unavailable." },
}

local function formatError(code: any): string
	local key = tostring(code or "Unavailable")
	if key == "TooFar" then
		if activeTab == "Pigs" then
			return tx("กรุณาเข้าใกล้ร้านขายหมู (Pippa) เพื่อซื้อหมู!", "Stand near Pippa's Pig Shop to buy pigs!")
		end
		return tx("กรุณาเข้าใกล้ร้านอาหารและยา (Lily) เพื่อซื้อไอเทม!", "Stand near Lily's stall to buy supplies!")
	end
	local pair = ERR_MAP[key]
	if pair then
		return tx(pair[1], pair[2])
	end
	local ok, localized = pcall(L10n.Get, key, L10n.GetLanguage(player))
	if ok and type(localized) == "string" and localized ~= "" and localized ~= key then
		return localized
	end
	return tx("ทำรายการไม่สำเร็จ (" .. key .. ")", "Purchase failed (" .. key .. ")")
end

local function updateCoinAndCapacityFromAttributes()
	local cAttr = tonumber(player:GetAttribute("Coins"))
	if cAttr ~= nil then
		shopState.Coins = cAttr
	end
	local pAttr = tonumber(player:GetAttribute("PigCount"))
	if pAttr ~= nil then
		shopState.PigCount = pAttr
	end
	local capAttr = tonumber(player:GetAttribute("FarmCapacity"))
	if capAttr ~= nil and capAttr > 0 then
		shopState.FarmCapacity = capAttr
	end
	coinLbl.Text = fmt(shopState.Coins)
end

local function applyOpenPayload(data: any)
	if type(data) ~= "table" then
		return
	end
	if type(data.Sequence) == "number" then
		shopState.Sequence = data.Sequence
	end
	if type(data.Coins) == "number" then
		shopState.Coins = data.Coins
	end
	if type(data.PigCount) == "number" then
		shopState.PigCount = data.PigCount
	end
	if type(data.FarmCapacity) == "number" and data.FarmCapacity > 0 then
		shopState.FarmCapacity = data.FarmCapacity
	end
	if type(data.Prices) == "table" then
		shopState.Prices = data.Prices
	end
	if type(data.Items) == "table" then
		shopState.Items = data.Items
	elseif type(data.Inventory) == "table" then
		shopState.Items = data.Inventory
	end
	if type(data.FeaturedPigId) == "string" and BreedRegistry.ById[data.FeaturedPigId] then
		featuredPigId = data.FeaturedPigId
	end
	coinLbl.Text = fmt(shopState.Coins)
end

local function applyInventoryPayload(data: any)
	if type(data) ~= "table" then
		return
	end
	if type(data.Sequence) == "number" then
		shopState.Sequence = data.Sequence
	end
	if type(data.Coins) == "number" then
		shopState.Coins = data.Coins
	end
	if type(data.Items) == "table" then
		shopState.Items = data.Items
	else
		shopState.Items = data
	end
end

local function getPigPrice(breedId: string): number
	local p = shopState.Prices[breedId]
	if type(p) == "number" and p > 0 then
		return p
	end
	local ep = EconomyConfig.PigPrices and EconomyConfig.PigPrices[breedId]
	if type(ep) == "number" and ep > 0 then
		return ep
	end
	return 200
end

local function getItemPrice(itemId: string): number
	local p = shopState.Prices[itemId]
	if type(p) == "number" and p > 0 then
		return p
	end
	local spec = ItemRegistry[itemId]
	if spec and type(spec.Price) == "number" then
		return spec.Price
	end
	return 0
end

local function itemDisplayName(itemId: string): string
	local spec = ItemRegistry[itemId]
	if not spec then
		return itemId
	end
	return if isEn() then tostring(spec.Name or itemId) else tostring(spec.TH or spec.Name or itemId)
end

local function getFoodEntryByItemId(itemId: string): any?
	for _, foodKey in ipairs(CareConfig.FoodOrder or {}) do
		local entry = CareConfig.FoodMenu and CareConfig.FoodMenu[foodKey]
		if entry and entry.ItemId == itemId then
			return entry
		end
	end
	return nil
end

local ITEM_TAG_META: { [string]: { th: string, en: string, col: Color3 } } = {
	I002 = { th = "ยารักษา", en = "Cure", col = rgb(216, 68, 82) },
	I004 = { th = "เร่งโต 5น.", en = "+5m Grow", col = rgb(62, 168, 92) },
	I007 = { th = "เร่งโต 20น.", en = "+20m Grow", col = rgb(44, 158, 186) },
	I008 = { th = "เร่งโต 1ชม.", en = "+1h Grow", col = rgb(124, 82, 212) },
	I010 = { th = "ยีน Lv.1", en = "Gene Lv.1", col = rgb(44, 172, 128) },
	I011 = { th = "ยีน Lv.2", en = "Gene Lv.2", col = rgb(164, 68, 208) },
	I012 = { th = "ยีน Lv.3", en = "Gene Lv.3", col = rgb(224, 132, 26) },
}

-- ============================================================ Responsive Fit
local function fitPanelToScreen()
	local sz = screen.AbsoluteSize
	if sz.X < 2 or sz.Y < 2 then
		return
	end
	local availW = sz.X * 0.94
	local availH = sz.Y * 0.92
	narrow = availW < 540
	local L = if narrow then PORT else LAND
	local k = math.min(1, availW / L.MinW, availH / L.MinH)
	k = math.max(k, 0.5)
	panelK = k
	panel.Size = UDim2.fromOffset(
		math.floor(math.min(L.MaxW, availW / k)),
		math.floor(math.min(L.MaxH, availH / k))
	)
	if panel.Visible then
		panelScale.Scale = k
	end

	-- Spacious live coin pill with 14px gap to CloseButtonWrap + dynamic header title width (never collides with CoinPill)
	local closeMargin = if narrow then 6 else 8
	local closeW = if narrow then 38 else 44
	local closeH = if narrow then 38 else 42
	local pillGap = 14
	local pillW = if narrow then 128 else 192
	local pillH = if narrow then 34 else 38
	local iconX = if narrow then 10 else 12
	local iconSz = if narrow then 28 else 32
	local titleX = iconX + iconSz + 6

	closeWrap.Position = UDim2.new(1, -closeMargin, 0.5, 0)
	closeWrap.Size = UDim2.fromOffset(closeW, closeH)
	coinPill.Position = UDim2.new(1, -(closeMargin + closeW + pillGap), 0.5, 0)
	coinPill.Size = UDim2.fromOffset(pillW, pillH)
	coinIcon.Size = UDim2.fromOffset(if narrow then 20 else 24, if narrow then 20 else 24)
	headerIcon.Position = UDim2.new(0, iconX, 0.5, 0)
	headerIcon.Size = UDim2.fromOffset(iconSz, iconSz)

	local rightReserved = closeMargin + closeW + pillGap + pillW + 12
	headerTitle.Position = UDim2.fromOffset(titleX, 0)
	headerTitle.Size = UDim2.new(1, -(titleX + rightReserved), 1, 0)
end

-- ============================================================ Render Tabs & Body
local renderShop: () -> ()

local function paintTabPill(
	bg: Frame,
	st: UIStroke,
	lbl: TextLabel,
	gr: UIGradient,
	text: string,
	isActive: boolean
)
	lbl.Text = text
	local tSt = lbl:FindFirstChildOfClass("UIStroke")
	if isActive then
		gr.Color = ColorSequence.new(C.Honey1, C.Honey2)
		st.Color = C.HoneyStroke
		st.Thickness = 2
		lbl.TextColor3 = C.White
		if tSt then
			tSt.Transparency = 0
			tSt.Thickness = 1.4
		end
	else
		gr.Color = ColorSequence.new(C.CardTop, C.CardBot)
		st.Color = C.Tan
		st.Thickness = 1.5
		lbl.TextColor3 = C.Text
		if tSt then
			tSt.Transparency = 1
		end
	end
	bg.BackgroundTransparency = 0
end

local function refreshChromeTexts()
	local isSupplies = activeTab == "Supplies"
	tabBar.Visible = isSupplies
	local top = if isSupplies then BODY_TOP_WITH_TAB else BODY_TOP_NO_TAB
	body.Position = UDim2.fromOffset(14, top)
	body.Size = UDim2.new(1, -28, 1, -(top + 12))

	if isSupplies then
		headerTitle.Text = tx("ร้านอาหารและยา", "Food & Medicine")
		headerIcon.Image = GameIcons.Bag
		local tabTs = if narrow then 14 else 20
		local tabIconSz = if narrow then 20 else 24
		foodTabLbl.TextSize = tabTs
		potionsTabLbl.TextSize = tabTs
		if foodTabIco then foodTabIco.Size = UDim2.fromOffset(tabIconSz, tabIconSz) end
		if potionsTabIco then potionsTabIco.Size = UDim2.fromOffset(tabIconSz, tabIconSz) end
		paintTabPill(foodTabBg, foodTabStroke, foodTabLbl, foodTabGrad, tx("อาหารหมู", "Pig Food"), suppliesCategory == "Food")
		paintTabPill(potionsTabBg, potionsTabStroke, potionsTabLbl, potionsTabGrad, tx("ยา & ยีน", "Potions & Meds"), suppliesCategory == "PotionsGenes")
	else
		headerTitle.Text = tx("ร้านขายหมู", "Pig Shop")
		headerIcon.Image = GameIcons.Pig
	end
	coinLbl.Text = fmt(shopState.Coins)
end

local function buildFeaturedPigCard(parent: Instance, size: UDim2, pos: UDim2)
	local breed = BreedRegistry.ById[featuredPigId]
	local rarity = tostring((breed and breed.Rarity) or "Common")
	local pigName = if breed
		then (if isEn() then tostring(breed.DisplayName or featuredPigId) else tostring(breed.DisplayNameTH or breed.DisplayName or featuredPigId))
		else tx("หมูชมพู", "Pink Pig")
	local price = getPigPrice(featuredPigId)
	local isFull = shopState.PigCount >= shopState.FarmCapacity
	local canAfford = shopState.Coins >= price

	local card = Instance.new("Frame")
	card.Name = "FeaturedPigCard"
	card.Position = pos
	card.Size = size
	card.BackgroundColor3 = C.White
	card.BorderSizePixel = 0
	card.ZIndex = 15
	card.Parent = parent
	corner(card, 16)
	borderStroke(card, C.Tan, 2)
	grad(card, C.CardTop, C.CardBot, 90)
	makeSheen(card, 12, 1)

	-- Top row: Illustrated Rarity badge + Farm Capacity pill
	local badge = Instance.new("ImageLabel")
	badge.Name = "RarityBadge"
	badge.Position = UDim2.fromOffset(8, 6)
	badge.Size = UDim2.fromOffset(108, 42)
	badge.BackgroundTransparency = 1
	badge.Image = RARITY_BADGE_IMAGES[rarity] or RARITY_BADGE_IMAGES.Common
	badge.ScaleType = Enum.ScaleType.Fit
	badge.ZIndex = 17
	badge.Parent = card

	local capPill = Instance.new("Frame")
	capPill.Name = "CapacityPill"
	capPill.AnchorPoint = Vector2.new(1, 0)
	capPill.Position = UDim2.new(1, -10, 0, 10)
	capPill.Size = UDim2.fromOffset(106, 34)
	capPill.BackgroundColor3 = if isFull then rgb(255, 228, 224) else rgb(238, 248, 232)
	capPill.BorderSizePixel = 0
	capPill.ZIndex = 17
	capPill.Parent = card
	corner(capPill, 10)
	borderStroke(capPill, if isFull then C.Coral else C.Green, 1.5)
	local capIco = makeIcon(capPill, GameIcons.Pig, UDim2.new(0, 7, 0.5, 0), UDim2.fromOffset(22, 22), Vector2.new(0, 0.5), 18)
	capIco.Name = "PigIcon"
	local capLbl = makeLabel(
		capPill,
		("%d/%d"):format(shopState.PigCount, shopState.FarmCapacity),
		UDim2.fromOffset(31, 0),
		UDim2.new(1, -37, 1, 0),
		19,
		if isFull then C.Coral else C.GreenDark,
		Enum.TextXAlignment.Center,
		11
	)
	capLbl.Font = Enum.Font.GothamBlack
	capLbl.ZIndex = 18
	pad(capLbl, 2, 2, 2, 2)

	-- 3D Portrait Showcase Box
	local portraitBox = Instance.new("Frame")
	portraitBox.Name = "PortraitBox"
	portraitBox.AnchorPoint = Vector2.new(0.5, 0)
	portraitBox.Position = UDim2.new(0.5, 0, 0, 50)
	portraitBox.Size = UDim2.new(1, -24, 0.37, 0)
	portraitBox.BackgroundColor3 = C.White
	portraitBox.BorderSizePixel = 0
	portraitBox.ClipsDescendants = true
	portraitBox.ZIndex = 16
	portraitBox.Parent = card
	corner(portraitBox, 14)
	borderStroke(portraitBox, rgb(144, 192, 138), 1.8)
	local pGrad = Instance.new("UIGradient")
	pGrad.Rotation = 90
	pGrad.Color = ColorSequence.new({
		ColorSequenceKeypoint.new(0, rgb(146, 222, 255)),
		ColorSequenceKeypoint.new(0.58, rgb(206, 246, 222)),
		ColorSequenceKeypoint.new(1, rgb(138, 210, 126)),
	})
	pGrad.Parent = portraitBox

	local mounted = false
	local previewFolder = Shared:FindFirstChild("PigPreviews")
	local previewModel = previewFolder and previewFolder:FindFirstChild(featuredPigId)
	if previewModel and previewModel:IsA("Model") then
		local vp = Instance.new("ViewportFrame")
		vp.Name = "PigViewport"
		vp.Size = UDim2.fromScale(1, 1)
		vp.BackgroundTransparency = 1
		vp.ZIndex = 17
		vp.Parent = portraitBox
		local okMount, resMount = pcall(function()
			return PigPortrait3D.Mount(vp, previewModel, {
				ShowPedestal = false,
				InitialAngle = -0.52,
				Pitch = 0.22,
				FOV = 30,
				FillFactor = 1.85,
				RotateSpeed = 0.45,
			})
		end)
		mounted = okMount and resMount ~= nil
	end
	if not mounted then
		makeIcon(portraitBox, GameIcons.Pig, UDim2.fromScale(0.5, 0.5), UDim2.fromOffset(72, 72), Vector2.new(0.5, 0.5), 17)
	end

	-- Pig Name (growth time label removed; vertical layout rebalanced)
	local nameLbl = makeLabel(card, pigName, UDim2.new(0, 12, 0.515, 0), UDim2.new(1, -24, 0.115, 0), 29, C.Text, Enum.TextXAlignment.Center, 14)
	nameLbl.Name = "PigName"
	nameLbl.Font = Enum.Font.GothamBlack
	nameLbl.ZIndex = 17

	-- Gender Toggle Row (Male / Female with separate Bg + Label)
	local genderRow = Instance.new("Frame")
	genderRow.Name = "GenderRow"
	genderRow.Position = UDim2.new(0, 12, 0.642, 0)
	genderRow.Size = UDim2.new(1, -24, 0.145, 0)
	genderRow.BackgroundTransparency = 1
	genderRow.ZIndex = 17
	genderRow.Parent = card

	local gIconSz = if narrow then 18 else 22
	local gTs = if narrow then 16 else 20
	local maleBtn, maleBg, maleSt, maleLbl, maleGrad =
		makePillBtn(genderRow, "MaleBtn", UDim2.fromOffset(0, 0), UDim2.new(0.5, -4, 1, 0), tx("ตัวผู้", "Male"), gTs, GENDER_ICONS.Male, gIconSz)
	maleLbl.TextSize = gTs
	maleBtn.ZIndex = 18
	local femaleBtn, femaleBg, femaleSt, femaleLbl, femaleGrad =
		makePillBtn(genderRow, "FemaleBtn", UDim2.new(0.5, 4, 0, 0), UDim2.new(0.5, -4, 1, 0), tx("ตัวเมีย", "Female"), gTs, GENDER_ICONS.Female, gIconSz)
	femaleLbl.TextSize = gTs
	femaleBtn.ZIndex = 18

	local function paintGenderBtns()
		local isM = selectedGender == "Male"
		local mSt = maleLbl:FindFirstChildOfClass("UIStroke")
		if isM then
			maleGrad.Color = ColorSequence.new(C.Blue1, C.Blue2)
			maleSt.Color = C.BlueEdge
			maleSt.Thickness = 2
			maleLbl.TextColor3 = C.White
			if mSt then
				mSt.Color = C.BlueEdge
				mSt.Thickness = 1.2
				mSt.Transparency = 0
			end
		else
			maleGrad.Color = ColorSequence.new(C.CardTop, C.Parchment)
			maleSt.Color = C.Tan
			maleSt.Thickness = 1.4
			maleLbl.TextColor3 = C.Text2
			if mSt then
				mSt.Transparency = 1
			end
		end
		maleBg.BackgroundTransparency = 0

		local isF = selectedGender == "Female"
		local fSt = femaleLbl:FindFirstChildOfClass("UIStroke")
		if isF then
			femaleGrad.Color = ColorSequence.new(C.Pink1, C.Pink2)
			femaleSt.Color = C.PinkEdge
			femaleSt.Thickness = 2
			femaleLbl.TextColor3 = C.White
			if fSt then
				fSt.Color = C.PinkEdge
				fSt.Thickness = 1.2
				fSt.Transparency = 0
			end
		else
			femaleGrad.Color = ColorSequence.new(C.CardTop, C.Parchment)
			femaleSt.Color = C.Tan
			femaleSt.Thickness = 1.4
			femaleLbl.TextColor3 = C.Text2
			if fSt then
				fSt.Transparency = 1
			end
		end
		femaleBg.BackgroundTransparency = 0
	end
	paintGenderBtns()

	maleBtn.Activated:Connect(function()
		selectedGender = "Male"
		paintGenderBtns()
	end)
	femaleBtn.Activated:Connect(function()
		selectedGender = "Female"
		paintGenderBtns()
	end)

	-- 3D Buy Pig Button
	local buyText = if isFull
		then tx("คอกเต็ม (" .. shopState.PigCount .. "/" .. shopState.FarmCapacity .. ")", "Farm Full")
		else tx("ซื้อ  " .. fmt(price) .. " เหรียญ", "Buy  •  " .. fmt(price))
	local topCol, botCol, lipCol, edgeCol = C.Gold1, C.Gold2, C.GoldDark, C.GoldEdge
	if isFull or not canAfford then
		topCol, botCol, lipCol, edgeCol = C.Muted1, C.Muted2, C.MutedLip, C.MutedEdge
	end
	local buyWrap, buyFace, _, buyLbl = make3DBtn(
		card,
		"BuyPigBtn",
		UDim2.new(0.5, 0, 0.968, 0),
		UDim2.new(1, -24, 0.158, 0),
		topCol,
		botCol,
		lipCol,
		edgeCol,
		buyText,
		25,
		C.White,
		if isFull or not canAfford then C.MutedEdge else C.WoodStroke
	)
	buyWrap.AnchorPoint = Vector2.new(0.5, 1)
	buyWrap.ZIndex = 17
	if not isFull then
		local cIco = makeIcon(buyFace, GameIcons.Coin, UDim2.new(0, 10, 0.5, 0), UDim2.fromOffset(26, 26), Vector2.new(0, 0.5), 5)
		cIco.Name = "CoinIcon"
		pad(buyLbl, 2, 2, 36, 8)
	end

	buyFace.Activated:Connect(function()
		if busyBuy then
			return
		end
		if isFull then
			showToast(formatError("FarmFull"), true)
			return
		end
		if not canAfford then
			showToast(formatError("InsufficientCoins"), true)
			return
		end
		busyBuy = true
		local ok, res = invokeMarket("BuyPig", featuredPigId, 1, selectedGender)
		busyBuy = false
		if ok then
			if type(res) == "table" then
				applyOpenPayload(res)
			end
			local invOk, invRes = invokeMarket("Inventory")
			if invOk then
				applyInventoryPayload(invRes)
			end
			updateCoinAndCapacityFromAttributes()
			local gTxt = if selectedGender == "Male" then tx("ตัวผู้", "Male") else tx("ตัวเมีย", "Female")
			showToast(tx(("ซื้อ %s (%s) สำเร็จ!"):format(pigName, gTxt), ("Bought %s (%s)!"):format(pigName, gTxt)), false)
			renderShop()
		else
			local invOk, invRes = invokeMarket("Inventory")
			if invOk then
				applyInventoryPayload(invRes)
			end
			showToast(formatError(res), true)
		end
	end)
end

local function buildBreedToUnlockCard(parent: Instance, size: UDim2, pos: UDim2)
	local card = Instance.new("Frame")
	card.Name = "BreedToUnlockCard"
	card.Position = pos
	card.Size = size
	card.BackgroundColor3 = C.White
	card.BorderSizePixel = 0
	card.ZIndex = 15
	card.Parent = parent
	corner(card, 16)
	borderStroke(card, C.Tan, 2)
	grad(card, rgb(255, 250, 236), rgb(246, 232, 202), 90)
	makeSheen(card, 12, 1)

	local title = makeLabel(
		card,
		tx("วิธีหาหมูระดับหายาก", "How to Get Rare Pigs"),
		UDim2.new(0, 12, 0.020, 0),
		UDim2.new(1, -24, 0.102, 0),
		28,
		rgb(154, 62, 28),
		Enum.TextXAlignment.Center,
		14
	)
	title.Name = "GuideTitle"
	title.Font = Enum.Font.GothamBlack
	title.ZIndex = 17

	-- 3-Step Guide Strip (warm cream step pills + subtle arrows)
	local stepStrip = Instance.new("Frame")
	stepStrip.Name = "StepStrip"
	stepStrip.Position = UDim2.new(0, 10, 0.130, 0)
	stepStrip.Size = UDim2.new(1, -20, 0.132, 0)
	stepStrip.BackgroundTransparency = 1
	stepStrip.ZIndex = 16
	stepStrip.Parent = card
	pad(stepStrip, 1, 1, 0, 0)

	local steps = {
		tx("1. ซื้อหมูตัวผู้ + ตัวเมีย", "1. Buy Male + Female"),
		tx("2. เลี้ยงให้โตเต็มวัย", "2. Grow to Adult"),
		tx("3. ผสมพันธุ์ในฟาร์ม!", "3. Breed on Farm!"),
	}
	for i, stepText in ipairs(steps) do
		local xPos = (i - 1) * 0.344
		local stepPill = Instance.new("Frame")
		stepPill.Name = "Step" .. tostring(i)
		stepPill.Position = UDim2.fromScale(xPos, 0)
		stepPill.Size = UDim2.fromScale(0.312, 1)
		stepPill.BackgroundColor3 = C.White
		stepPill.BorderSizePixel = 0
		stepPill.ZIndex = 17
		stepPill.Parent = stepStrip
		corner(stepPill, 8)
		borderStroke(stepPill, C.Tan, 1.5)
		grad(stepPill, C.CardTop, C.Parchment, 90)

		local sLbl = makeLabel(stepPill, stepText, UDim2.fromScale(0, 0), UDim2.fromScale(1, 1), 20, C.Text, Enum.TextXAlignment.Center, 10)
		sLbl.Font = Enum.Font.GothamBlack
		sLbl.ZIndex = 18
		pad(sLbl, 2, 2, 4, 4)

		if i < #steps then
			local arrow = makeLabel(
				stepStrip,
				"→",
				UDim2.fromScale(xPos + 0.312, 0),
				UDim2.fromScale(0.032, 1),
				22,
				C.Tan,
				Enum.TextXAlignment.Center,
				12
			)
			arrow.Name = "Arrow" .. tostring(i)
			arrow.Font = Enum.Font.GothamBlack
			arrow.ZIndex = 17
		end
	end

	local diagramWrap = Instance.new("Frame")
	diagramWrap.Name = "DiagramWrap"
	diagramWrap.AnchorPoint = Vector2.new(0.5, 0)
	diagramWrap.Position = UDim2.new(0.5, 0, 0.275, 0)
	diagramWrap.Size = UDim2.new(1, -24, 0.232, 0)
	diagramWrap.BackgroundColor3 = rgb(255, 248, 230)
	diagramWrap.BorderSizePixel = 0
	diagramWrap.ZIndex = 16
	diagramWrap.Parent = card
	corner(diagramWrap, 12)
	borderStroke(diagramWrap, C.Tan, 1.4)
	pad(diagramWrap, 6, 6, 8, 8)

	local diagImg = makeIcon(diagramWrap, BREED_DIAGRAM_ICON, UDim2.fromScale(0.5, 0.5), UDim2.fromScale(1, 1), Vector2.new(0.5, 0.5), 17)
	diagImg.Name = "BreedDiagram"

	-- Clear 1-line caption clarifying breeding-only rarities
	local rarityCaption = makeLabel(
		card,
		tx("ระดับที่มีโอกาสออกจากการผสมพันธุ์เท่านั้น", "Obtained by breeding only (not sold in shop)"),
		UDim2.new(0, 12, 0.515, 0),
		UDim2.new(1, -24, 0.078, 0),
		20,
		C.Text2,
		Enum.TextXAlignment.Center,
		11
	)
	rarityCaption.Name = "RarityCaption"
	rarityCaption.Font = Enum.Font.GothamBold
	rarityCaption.ZIndex = 17

	-- 6 illustrated rarity badges in 3x2 grid with UIPadding
	local gridWrap = Instance.new("Frame")
	gridWrap.Name = "RarityGrid"
	gridWrap.Position = UDim2.new(0, 10, 0.598, 0)
	gridWrap.Size = UDim2.new(1, -20, 0.378, 0)
	gridWrap.BackgroundTransparency = 1
	gridWrap.ZIndex = 16
	gridWrap.Parent = card
	pad(gridWrap, 2, 6, 4, 4)

	local gl = Instance.new("UIGridLayout")
	gl.CellSize = UDim2.new(1 / 3, -6, 0.5, -3)
	gl.CellPadding = UDim2.fromOffset(8, 6)
	gl.SortOrder = Enum.SortOrder.LayoutOrder
	gl.Parent = gridWrap

	for i, key in ipairs(RARITY_PILL_KEYS) do
		local pill = Instance.new("ImageLabel")
		pill.Name = "Rarity_" .. key
		pill.LayoutOrder = i
		pill.BackgroundTransparency = 1
		pill.Image = RARITY_BADGE_IMAGES[key]
		pill.ScaleType = Enum.ScaleType.Fit
		pill.ZIndex = 17
		pill.Parent = gridWrap
	end
end

local function renderPigsTab()
	if narrow then
		local sf = Instance.new("ScrollingFrame")
		sf.Name = "PigsScroll"
		sf.Size = UDim2.fromScale(1, 1)
		sf.BackgroundTransparency = 1
		sf.BorderSizePixel = 0
		sf.ScrollBarThickness = 6
		sf.ScrollBarImageColor3 = C.Tan
		sf.ScrollingDirection = Enum.ScrollingDirection.Y
		sf.AutomaticCanvasSize = Enum.AutomaticSize.Y
		sf.CanvasSize = UDim2.new()
		sf.ElasticBehavior = Enum.ElasticBehavior.WhenScrollable
		sf.ZIndex = 15
		sf.Parent = body
		pad(sf, 8, 12, 8, 14)

		local ll = Instance.new("UIListLayout")
		ll.Padding = UDim.new(0, 12)
		ll.SortOrder = Enum.SortOrder.LayoutOrder
		ll.Parent = sf

		local leftHolder = Instance.new("Frame")
		leftHolder.LayoutOrder = 1
		leftHolder.Size = UDim2.new(1, 0, 0, 350)
		leftHolder.BackgroundTransparency = 1
		leftHolder.Parent = sf
		buildFeaturedPigCard(leftHolder, UDim2.fromScale(1, 1), UDim2.new())

		local rightHolder = Instance.new("Frame")
		rightHolder.LayoutOrder = 2
		rightHolder.Size = UDim2.new(1, 0, 0, 340)
		rightHolder.BackgroundTransparency = 1
		rightHolder.Parent = sf
		buildBreedToUnlockCard(rightHolder, UDim2.fromScale(1, 1), UDim2.new())
	else
		local wrap = Instance.new("Frame")
		wrap.Name = "PigsColumns"
		wrap.Size = UDim2.fromScale(1, 1)
		wrap.BackgroundTransparency = 1
		wrap.ZIndex = 15
		wrap.Parent = body
		pad(wrap, 4, 4, 4, 4)

		buildFeaturedPigCard(wrap, UDim2.new(0.40, -6, 1, 0), UDim2.new(0, 0, 0, 0))
		buildBreedToUnlockCard(wrap, UDim2.new(0.60, -6, 1, 0), UDim2.new(0.40, 6, 0, 0))
	end
end

local function buildSupplyItemList(): { { Id: string, IsFood: boolean, Spec: any } }
	local out: { { Id: string, IsFood: boolean, Spec: any } } = {}
	if suppliesCategory == "Food" then
		for _, id in ipairs(SUPPLY_FOOD_IDS) do
			local spec = ItemRegistry[id]
			if spec and spec.ForSale ~= false then
				table.insert(out, { Id = id, IsFood = true, Spec = spec })
			end
		end
	else
		for _, id in ipairs(SUPPLY_POTION_IDS) do
			local spec = ItemRegistry[id]
			if spec and spec.ForSale ~= false then
				table.insert(out, { Id = id, IsFood = false, Spec = spec })
			end
		end
	end
	return out
end

local function renderSuppliesTab()
	-- Scrollable Supply Grid (UIPadding 8/8/8/14 prevents UIStroke clipping)
	local sf = Instance.new("ScrollingFrame")
	sf.Name = "SuppliesScroll"
	sf.Position = UDim2.fromOffset(0, 0)
	sf.Size = UDim2.fromScale(1, 1)
	sf.BackgroundTransparency = 1
	sf.BorderSizePixel = 0
	sf.ScrollBarThickness = 6
	sf.ScrollBarImageColor3 = C.Tan
	sf.ScrollingDirection = Enum.ScrollingDirection.Y
	sf.AutomaticCanvasSize = Enum.AutomaticSize.Y
	sf.CanvasSize = UDim2.new()
	sf.ElasticBehavior = Enum.ElasticBehavior.WhenScrollable
	sf.ZIndex = 15
	sf.Parent = body
	pad(sf, 8, 14, 8, 14)

	local gl = Instance.new("UIGridLayout")
	local cols = if narrow then 2 else 3
	local gap = if narrow then 8 else 10
	local cardH = if narrow then 186 else 182
	gl.CellSize = UDim2.new(1 / cols, -math.ceil(gap * (cols - 1) / cols), 0, cardH)
	gl.CellPadding = UDim2.fromOffset(gap, gap)
	gl.SortOrder = Enum.SortOrder.LayoutOrder
	gl.Parent = sf

	local list = buildSupplyItemList()
	for idx, entry in ipairs(list) do
		local id = entry.Id
		local spec = entry.Spec
		local price = getItemPrice(id)
		local owned = tonumber(shopState.Items[id]) or 0
		local foodInfo = if entry.IsFood then getFoodEntryByItemId(id) else nil
		local tagMeta = ITEM_TAG_META[id]

		local tagText = ""
		local tagCol = C.Green
		if foodInfo and foodInfo.WeightGainKg then
			tagText = ("+%s kg"):format(tostring(foodInfo.WeightGainKg))
			tagCol = rgb(72, 152, 68)
		elseif tagMeta then
			tagText = tx(tagMeta.th, tagMeta.en)
			tagCol = tagMeta.col
		else
			tagText = tx("ไอเทม", "Item")
		end

		local card = Instance.new("Frame")
		card.Name = "ItemCard_" .. id
		card.LayoutOrder = idx
		card.BackgroundColor3 = C.White
		card.BorderSizePixel = 0
		card.ZIndex = 16
		card.Parent = sf
		corner(card, 14)
		borderStroke(card, C.Tan, 1.6)
		grad(card, C.CardTop, C.CardBot, 90)
		makeSheen(card, 10, 1)

		-- Top-left Tag Pill
		local tPill = Instance.new("Frame")
		tPill.Name = "TagPill"
		tPill.Position = UDim2.fromOffset(7, 7)
		tPill.Size = UDim2.fromOffset(if narrow then 68 else 88, 24)
		tPill.BackgroundColor3 = tagCol
		tPill.BorderSizePixel = 0
		tPill.ZIndex = 17
		tPill.Parent = card
		corner(tPill, 8)
		local tLbl = makeLabel(tPill, tagText, UDim2.fromScale(0, 0), UDim2.fromScale(1, 1), 15, C.White, Enum.TextXAlignment.Center, 9)
		tLbl.Font = Enum.Font.GothamBlack
		tLbl.ZIndex = 18
		pad(tLbl, 1, 1, 3, 3)

		-- Top-right Owned Pill
		local oPill = Instance.new("Frame")
		oPill.Name = "OwnedPill"
		oPill.AnchorPoint = Vector2.new(1, 0)
		oPill.Position = UDim2.new(1, -7, 0, 7)
		oPill.Size = UDim2.fromOffset(if narrow then 50 else 62, 24)
		oPill.BackgroundColor3 = if owned > 0 then rgb(232, 246, 224) else C.Parchment
		oPill.BorderSizePixel = 0
		oPill.ZIndex = 17
		oPill.Parent = card
		corner(oPill, 8)
		borderStroke(oPill, if owned > 0 then C.Green else C.Tan, 1.2)
		local oLbl = makeLabel(
			oPill,
			"×" .. fmt(owned),
			UDim2.fromScale(0, 0),
			UDim2.fromScale(1, 1),
			15,
			if owned > 0 then C.GreenDark else C.Text2,
			Enum.TextXAlignment.Center,
			9
		)
		oLbl.Font = Enum.Font.GothamBlack
		oLbl.ZIndex = 18
		pad(oLbl, 1, 1, 3, 3)

		-- Icon Pedestal
		local ped = Instance.new("Frame")
		ped.Name = "IconFrame"
		ped.AnchorPoint = Vector2.new(0.5, 0)
		ped.Position = UDim2.new(0.5, 0, 0, 34)
		ped.Size = UDim2.fromOffset(44, 44)
		ped.BackgroundColor3 = tagCol:Lerp(C.White, 0.82)
		ped.BorderSizePixel = 0
		ped.ZIndex = 17
		ped.Parent = card
		corner(ped, 12)
		borderStroke(ped, tagCol:Lerp(C.White, 0.4), 1.3)
		makeIcon(ped, tostring(spec.Icon or GameIcons.Coin), UDim2.fromScale(0.5, 0.5), UDim2.fromOffset(36, 36), Vector2.new(0.5, 0.5), 18)

		-- Item Name (no clipping, TextScaled + UITextSizeConstraint)
		local nLbl = makeLabel(
			card,
			itemDisplayName(id),
			UDim2.fromOffset(6, 80),
			UDim2.new(1, -12, 0, 26),
			20,
			C.Text,
			Enum.TextXAlignment.Center,
			11
		)
		nLbl.Name = "ItemName"
		nLbl.Font = Enum.Font.GothamBlack
		nLbl.ZIndex = 18

		-- Price Row
		local priceRow = Instance.new("Frame")
		priceRow.Name = "PriceRow"
		priceRow.Position = UDim2.fromOffset(8, 108)
		priceRow.Size = UDim2.new(1, -16, 0, 22)
		priceRow.BackgroundTransparency = 1
		priceRow.ZIndex = 17
		priceRow.Parent = card
		local prLayout = Instance.new("UIListLayout")
		prLayout.FillDirection = Enum.FillDirection.Horizontal
		prLayout.HorizontalAlignment = Enum.HorizontalAlignment.Center
		prLayout.VerticalAlignment = Enum.VerticalAlignment.Center
		prLayout.Padding = UDim.new(0, 4)
		prLayout.Parent = priceRow
		local pIco = makeIcon(priceRow, GameIcons.Coin, UDim2.new(), UDim2.fromOffset(18, 18), nil, 18)
		pIco.LayoutOrder = 1
		local pLbl = Instance.new("TextLabel")
		pLbl.Name = "PriceText"
		pLbl.LayoutOrder = 2
		pLbl.BackgroundTransparency = 1
		pLbl.Size = UDim2.fromOffset(0, 22)
		pLbl.AutomaticSize = Enum.AutomaticSize.X
		pLbl.Font = Enum.Font.GothamBlack
		pLbl.TextSize = 18
		pLbl.TextColor3 = C.HoneyStroke
		pLbl.TextXAlignment = Enum.TextXAlignment.Left
		pLbl.Text = fmt(price)
		pLbl.ZIndex = 18
		pLbl.Parent = priceRow

		-- Bottom Buy Buttons: x1 (green) and x5 (gold)
		local btnRow = Instance.new("Frame")
		btnRow.Name = "BuyRow"
		btnRow.AnchorPoint = Vector2.new(0.5, 1)
		btnRow.Position = UDim2.new(0.5, 0, 1, -8)
		btnRow.Size = UDim2.new(1, -14, 0, 36)
		btnRow.BackgroundTransparency = 1
		btnRow.ZIndex = 17
		btnRow.Parent = card

		local can1 = shopState.Coins >= price
		local can5 = shopState.Coins >= price * 5

		local _, b1Face = make3DBtn(
			btnRow,
			"Buy1",
			UDim2.fromOffset(0, 0),
			UDim2.new(0.5, -3, 1, 0),
			if can1 then C.Green1 else C.Muted1,
			if can1 then C.Green else C.Muted2,
			if can1 then C.GreenDark else C.MutedLip,
			if can1 then C.GreenEdge else C.MutedEdge,
			"×1",
			20,
			C.White,
			if can1 then C.GreenEdge else C.MutedEdge
		)

		local _, b5Face = make3DBtn(
			btnRow,
			"Buy5",
			UDim2.new(0.5, 3, 0, 0),
			UDim2.new(0.5, -3, 1, 0),
			if can5 then C.Gold1 else C.Muted1,
			if can5 then C.Gold2 else C.Muted2,
			if can5 then C.GoldDark else C.MutedLip,
			if can5 then C.GoldEdge else C.MutedEdge,
			"×5",
			20,
			C.White,
			if can5 then C.GoldEdge else C.MutedEdge
		)

		local function buyQty(qty: number)
			if busyBuy then
				return
			end
			if shopState.Coins < price * qty then
				showToast(formatError("InsufficientCoins"), true)
				return
			end
			busyBuy = true
			local ok, res = invokeMarket("BuyItem", id, qty)
			busyBuy = false
			if ok then
				if type(res) == "table" then
					applyOpenPayload(res)
				end
				local invOk, invRes = invokeMarket("Inventory")
				if invOk then
					applyInventoryPayload(invRes)
				else
					shopState.Items[id] = (tonumber(shopState.Items[id]) or 0) + qty
				end
				updateCoinAndCapacityFromAttributes()
				showToast(tx(("ซื้อ %s ×%d สำเร็จ!"):format(itemDisplayName(id), qty), ("Bought %s ×%d!"):format(itemDisplayName(id), qty)), false)
				renderShop()
			else
				local invOk, invRes = invokeMarket("Inventory")
				if invOk then
					applyInventoryPayload(invRes)
				end
				showToast(formatError(res), true)
			end
		end

		b1Face.Activated:Connect(function()
			buyQty(1)
		end)
		b5Face.Activated:Connect(function()
			buyQty(5)
		end)
	end
end

renderShop = function()
	if not panel.Visible then
		return
	end
	refreshChromeTexts()
	for _, ch in ipairs(body:GetChildren()) do
		ch:Destroy()
	end
	if activeTab == "Pigs" then
		renderPigsTab()
	else
		renderSuppliesTab()
	end
end

-- ============================================================ Open / Close & Wiring
local internalVisGuard = false

local function closeShop()
	internalVisGuard = true
	panel.Visible = false
	backdrop.Visible = false
	internalVisGuard = false
end

local function openShop(defaultTab: ("Pigs" | "Supplies")?, lockNpcTab: ("Pigs" | "Supplies")?)
	lockedTab = lockNpcTab
	activeTab = lockNpcTab or defaultTab or "Pigs"
	updateCoinAndCapacityFromAttributes()

	local wasVisible = panel.Visible
	internalVisGuard = true
	panel.Visible = true
	backdrop.Visible = true
	internalVisGuard = false
	fitPanelToScreen()
	if not wasVisible then
		panelScale.Scale = 0.88 * panelK
		TweenService:Create(panelScale, TweenInfo.new(0.22, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = panelK }):Play()
	end
	renderShop()

	task.spawn(function()
		local ok, res = invokeMarket("Open")
		if ok then
			applyOpenPayload(res)
		end
		local invOk, invRes = invokeMarket("Inventory")
		if invOk then
			applyInventoryPayload(invRes)
		end
		updateCoinAndCapacityFromAttributes()
		if panel.Visible then
			renderShop()
		end
	end)
end

closeBtn.Activated:Connect(closeShop)
closeBtn.MouseButton1Down:Connect(function()
	closeBtn.Position = UDim2.fromOffset(0, 2)
end)
closeBtn.MouseButton1Up:Connect(function()
	closeBtn.Position = UDim2.fromOffset(0, 0)
end)
closeBtn.MouseLeave:Connect(function()
	closeBtn.Position = UDim2.fromOffset(0, 0)
end)

foodTabBtn.Activated:Connect(function()
	if suppliesCategory ~= "Food" then
		suppliesCategory = "Food"
		renderShop()
	end
end)

potionsTabBtn.Activated:Connect(function()
	if suppliesCategory ~= "PotionsGenes" then
		suppliesCategory = "PotionsGenes"
		renderShop()
	end
end)

UserInputService.InputBegan:Connect(function(input: InputObject, gp: boolean)
	if gp or not panel.Visible then
		return
	end
	if input.KeyCode == Enum.KeyCode.Escape or input.KeyCode == Enum.KeyCode.ButtonB then
		closeShop()
	end
end)

-- Detect VillageDialogue ProximityPrompts for Lily & PigShop (Pippa)
local function resolvePromptNpcId(prompt: ProximityPrompt): string?
	local cur: Instance? = prompt
	while cur and cur ~= workspace do
		local id = cur:GetAttribute("NPCId")
		if type(id) == "string" and id ~= "" then
			return id
		end
		cur = cur.Parent
	end
	return nil
end

ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt, who: Player)
	if who ~= player then
		return
	end
	local npcId = resolvePromptNpcId(prompt)
	if prompt.Name == "VillageDialogue" or npcId == "Lily" or npcId == "PigShop" then
		if npcId == "PigShop" then
			openShop("Pigs", "Pigs")
		elseif npcId == "Lily" then
			openShop("Supplies", "Supplies")
		end
	end
end)

-- Support external callers (e.g. NPCInteractionController setting attributes or firing BindableEvent)
local function readRequestedMode(): ("Pigs" | "Supplies")?
	local mode = screen:GetAttribute("ShopMode") or panel:GetAttribute("ShopMode") or screen:GetAttribute("DefaultTab") or panel:GetAttribute("DefaultTab")
	if mode == "Pigs" then
		return "Pigs"
	elseif mode == "Supplies" or mode == "Items" then
		return "Supplies"
	end
	return nil
end

panel:GetPropertyChangedSignal("Visible"):Connect(function()
	if internalVisGuard then
		return
	end
	if panel.Visible then
		local reqMode = readRequestedMode()
		openShop(reqMode or activeTab, reqMode)
	else
		backdrop.Visible = false
	end
end)

local function hookOpenBindable(ev: Instance?)
	if ev and ev:IsA("BindableEvent") then
		ev.Event:Connect(function(mode: any)
			if mode == "Pigs" then
				openShop("Pigs", "Pigs")
			elseif mode == "Supplies" or mode == "Items" then
				openShop("Supplies", "Supplies")
			else
				openShop(nil, nil)
			end
		end)
	end
end
hookOpenBindable(player:FindFirstChild("OpenPigMarket"))
player.ChildAdded:Connect(function(ch)
	if ch.Name == "OpenPigMarket" then
		hookOpenBindable(ch)
	end
end)

-- Live attribute & screen resize listeners
player:GetAttributeChangedSignal("Coins"):Connect(function()
	updateCoinAndCapacityFromAttributes()
	if panel.Visible then
		renderShop()
	end
end)
player:GetAttributeChangedSignal("PigCount"):Connect(function()
	updateCoinAndCapacityFromAttributes()
	if panel.Visible and activeTab == "Pigs" then
		renderShop()
	end
end)
player:GetAttributeChangedSignal("FarmCapacity"):Connect(function()
	updateCoinAndCapacityFromAttributes()
	if panel.Visible and activeTab == "Pigs" then
		renderShop()
	end
end)
player:GetAttributeChangedSignal("PigUILanguage"):Connect(function()
	if panel.Visible then
		renderShop()
	end
end)

local refitQueued = false
screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
	if refitQueued then
		return
	end
	refitQueued = true
	task.defer(function()
		refitQueued = false
		fitPanelToScreen()
		if panel.Visible then
			renderShop()
		end
	end)
end)

fitPanelToScreen()
