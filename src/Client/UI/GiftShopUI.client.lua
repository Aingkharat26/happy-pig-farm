--!strict
--[[
    [GiftSystem 2026-12-13] GIFT SHOP UI (กล่องของขวัญ)
    - opened by GameHUD gift-box buttons through BindableEvent LocalPlayer.OpenGiftUI (arg: giftKey or nil)
    - step 1: pick a gift (GiftConfig)  step 2: pick a recipient (players in this server, or search any username)
    - "Buy as gift" -> Remotes.GiftRequest:InvokeServer("Request", giftKey, userId); the server prompts the purchase
    - Remotes.GiftNotify -> result toast for the buyer
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local MarketplaceService = game:GetService("MarketplaceService")
local TweenService = game:GetService("TweenService")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local GiftConfig = require(Shared.Config.GiftConfig)
local L10n = require(Shared.Config.Localization)

local rGift = Remotes:WaitForChild("GiftRequest", 30) :: RemoteFunction?
local rGiftNotify = Remotes:WaitForChild("GiftNotify", 30) :: RemoteEvent?

local ASSETS = {
	Bg = "rbxassetid://97821083359670", -- 1024x669 (aspect 1.530643)
	Robux = "rbxassetid://132301715525457",
	SearchingPiggy = "rbxassetid://137713074249049",
	UserPlaceholder = "rbxassetid://110530300305388",
}

local GIFT_ICONS: { [string]: string } = {
	VIPPass = "rbxassetid://75558664476012",
	PotionLv4 = "rbxassetid://136646937437578",
	Potion3Pack = "rbxassetid://115933964472598",
	Potion5Pack = "rbxassetid://124973266195733",
}

local PANEL_W = 860
local PANEL_H = 562
local PANEL_ASPECT = 1024 / 669

local function isEn(): boolean
	return L10n.GetLanguage(player) == "en"
end
local function tr(th: string, en: string): string
	return if isEn() then en else th
end
local function errText(code: any): string
	local key = tostring(code or "Unavailable")
	local ok, s = pcall(L10n.Get, key, L10n.GetLanguage(player))
	if ok and type(s) == "string" and s ~= "" and s ~= key then return s end
	return tr("ยังไม่พร้อมใช้งานในขณะนี้", "Not available right now")
end

local C = {
	Cream = Color3.fromRGB(255, 248, 232),
	Ivory = Color3.fromRGB(255, 253, 245),
	Parch = Color3.fromRGB(246, 231, 202),
	IconBg = Color3.fromRGB(248, 236, 210),
	IconBgSel = Color3.fromRGB(255, 238, 178),
	CardBorder = Color3.fromRGB(216, 195, 160),
	GoldBorder = Color3.fromRGB(212, 148, 40),
	GoldGradTop = Color3.fromRGB(255, 247, 206),
	GoldGradBot = Color3.fromRGB(245, 200, 96),
	ScrollGold = Color3.fromRGB(212, 162, 86),
	Wood = Color3.fromRGB(78, 45, 24),
	WoodLight = Color3.fromRGB(142, 100, 68),
	BuyStroke = Color3.fromRGB(122, 59, 14),
	Pink = Color3.fromRGB(236, 72, 120),
	Green = Color3.fromRGB(30, 142, 74),
	GreenSoft = Color3.fromRGB(224, 246, 232),
	GreenBorder = Color3.fromRGB(162, 220, 182),
	Coral = Color3.fromRGB(218, 72, 68),
	Muted = Color3.fromRGB(165, 146, 126),
	White = Color3.new(1, 1, 1),
}

local function corner(i: Instance, r: number)
	local u = Instance.new("UICorner")
	u.CornerRadius = UDim.new(0, r)
	u.Parent = i
end

local function stroke(i: Instance, col: Color3, t: number, mode: Enum.ApplyStrokeMode?)
	local s = Instance.new("UIStroke")
	s.Color = col
	s.Thickness = t
	s.ApplyStrokeMode = mode or Enum.ApplyStrokeMode.Border
	s.Parent = i
end

local function applyGoldGradient(i: Instance)
	local grad = Instance.new("UIGradient")
	grad.Color = ColorSequence.new({
		ColorSequenceKeypoint.new(0, C.GoldGradTop),
		ColorSequenceKeypoint.new(1, C.GoldGradBot),
	})
	grad.Rotation = 18
	grad.Parent = i
end

local function label(parent: Instance, text: string, pos: UDim2, size: UDim2, ts: number, col: Color3?): TextLabel
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.Position = pos
	l.Size = size
	l.Font = Enum.Font.FredokaOne
	l.TextSize = ts
	l.TextColor3 = col or C.Wood
	l.TextXAlignment = Enum.TextXAlignment.Left
	l.TextWrapped = true
	l.Text = text
	l.Parent = parent
	return l
end

-- ===== ScreenGui =====
local screen = Instance.new("ScreenGui")
screen.Name = "GiftShopUI"
screen.ResetOnSpawn = false
-- [MobileLayout 2026-12-14] false = panel stays below the Roblox top-bar buttons on phones
screen.IgnoreGuiInset = false
screen.DisplayOrder = 60
screen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
screen.Enabled = false
screen.Parent = playerGui

local backdrop = Instance.new("TextButton")
backdrop.Name = "Backdrop"
backdrop.Size = UDim2.fromScale(1, 1)
backdrop.BackgroundColor3 = Color3.fromRGB(16, 12, 22)
backdrop.BackgroundTransparency = 1
backdrop.BorderSizePixel = 0
backdrop.Text = ""
backdrop.AutoButtonColor = false
backdrop.Parent = screen

local panel = Instance.new("ImageLabel")
panel.Name = "Panel"
panel.AnchorPoint = Vector2.new(0.5, 0.5)
panel.Position = UDim2.fromScale(0.5, 0.5)
panel.Size = UDim2.fromOffset(PANEL_W, PANEL_H)
panel.BackgroundTransparency = 1
panel.BorderSizePixel = 0
panel.Image = ASSETS.Bg
panel.ScaleType = Enum.ScaleType.Stretch
panel.Active = true
panel.Parent = screen

local aspect = Instance.new("UIAspectRatioConstraint")
aspect.AspectRatio = PANEL_ASPECT
aspect.DominantAxis = Enum.DominantAxis.Width
aspect.AspectType = Enum.AspectType.FitWithinMaxSize
aspect.Parent = panel

local uiScale = Instance.new("UIScale")
uiScale.Parent = panel
local function fitScale()
	local cam = workspace.CurrentCamera
	if not cam then return end
	local vp = cam.ViewportSize
	-- fit inside the area under the top bar (screen.AbsoluteSize excludes the inset)
	local area = screen.AbsoluteSize
	if area.X < 10 or area.Y < 10 then
		area = Vector2.new(vp.X, vp.Y - game:GetService("GuiService"):GetGuiInset().Y)
	end
	uiScale.Scale = math.clamp(math.min((area.X - 24) / PANEL_W, (area.Y - 16) / PANEL_H), 0.3, 1.25)
end
fitScale()
if workspace.CurrentCamera then
	workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(fitScale)
end
screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(fitScale)
screen:GetPropertyChangedSignal("Enabled"):Connect(fitScale)

-- Close button (transparent hit area over painted red X)
local closeBtn = Instance.new("TextButton")
closeBtn.Name = "CloseBtn"
closeBtn.Position = UDim2.fromScale(0.91211, 0.02541)
closeBtn.Size = UDim2.fromScale(0.06934, 0.09567)
closeBtn.BackgroundTransparency = 1
closeBtn.BorderSizePixel = 0
closeBtn.Text = ""
closeBtn.AutoButtonColor = false
closeBtn.Parent = panel

-- Left: gift list (inside left parchment box)
local giftList = Instance.new("ScrollingFrame")
giftList.Name = "GiftList"
giftList.Position = UDim2.fromScale(0.04492, 0.21674)
giftList.Size = UDim2.fromScale(0.40723, 0.58146)
giftList.BackgroundTransparency = 1
giftList.BorderSizePixel = 0
giftList.ClipsDescendants = true
giftList.ScrollBarThickness = 6
giftList.ScrollBarImageColor3 = C.ScrollGold
giftList.ScrollBarImageTransparency = 0.15
giftList.VerticalScrollBarInset = Enum.ScrollBarInset.ScrollBar
giftList.AutomaticCanvasSize = Enum.AutomaticSize.Y
giftList.CanvasSize = UDim2.new()
giftList.Parent = panel

local gll = Instance.new("UIListLayout")
gll.Padding = UDim.new(0, 7)
gll.SortOrder = Enum.SortOrder.LayoutOrder
gll.Parent = giftList

local glp = Instance.new("UIPadding")
glp.PaddingTop = UDim.new(0, 6)
glp.PaddingLeft = UDim.new(0, 5)
glp.PaddingRight = UDim.new(0, 6)
glp.PaddingBottom = UDim.new(0, 6)
glp.Parent = giftList

-- Right: search input (transparent over white pill, past faint Roblox icon)
local searchBox = Instance.new("TextBox")
searchBox.Name = "Search"
searchBox.Position = UDim2.fromScale(0.51855, 0.21375)
searchBox.Size = UDim2.fromScale(0.29102, 0.06577)
searchBox.BackgroundTransparency = 1
searchBox.BorderSizePixel = 0
searchBox.ClipsDescendants = true
searchBox.Font = Enum.Font.FredokaOne
searchBox.TextSize = 16
searchBox.TextColor3 = C.Wood
searchBox.PlaceholderColor3 = C.Muted
searchBox.TextXAlignment = Enum.TextXAlignment.Left
searchBox.ClearTextOnFocus = false
searchBox.Text = ""
searchBox.Parent = panel

-- Search button (transparent hit area over painted green 3D Search button)
local searchBtn = Instance.new("TextButton")
searchBtn.Name = "SearchBtn"
searchBtn.Position = UDim2.fromScale(0.82422, 0.20777)
searchBtn.Size = UDim2.fromScale(0.13965, 0.07773)
searchBtn.BackgroundTransparency = 1
searchBtn.BorderSizePixel = 0
searchBtn.Text = ""
searchBtn.AutoButtonColor = false
searchBtn.Parent = panel

local searchDim = Instance.new("Frame")
searchDim.Name = "BusyDim"
searchDim.Size = UDim2.fromScale(1, 1)
searchDim.BackgroundColor3 = Color3.fromRGB(20, 60, 30)
searchDim.BackgroundTransparency = 0.65
searchDim.BorderSizePixel = 0
searchDim.Visible = false
searchDim.Parent = searchBtn
corner(searchDim, 10)

-- Right: recipient list (inside right cream box)
local playerList = Instance.new("ScrollingFrame")
playerList.Name = "PlayerList"
playerList.Position = UDim2.fromScale(0.48438, 0.31241)
playerList.Size = UDim2.fromScale(0.47070, 0.51121)
playerList.BackgroundTransparency = 1
playerList.BorderSizePixel = 0
playerList.ClipsDescendants = true
playerList.ScrollBarThickness = 6
playerList.ScrollBarImageColor3 = C.ScrollGold
playerList.ScrollBarImageTransparency = 0.15
playerList.VerticalScrollBarInset = Enum.ScrollBarInset.ScrollBar
playerList.AutomaticCanvasSize = Enum.AutomaticSize.Y
playerList.CanvasSize = UDim2.new()
playerList.Parent = panel

local pll = Instance.new("UIListLayout")
pll.Padding = UDim.new(0, 7)
pll.SortOrder = Enum.SortOrder.LayoutOrder
pll.Parent = playerList

local plp = Instance.new("UIPadding")
plp.PaddingTop = UDim.new(0, 10)
plp.PaddingLeft = UDim.new(0, 12)
plp.PaddingRight = UDim.new(0, 12)
plp.PaddingBottom = UDim.new(0, 10)
plp.Parent = playerList

-- Bottom-left: summary text (to the right of painted mailbox+gift icon)
local summary = label(
	panel,
	"",
	UDim2.fromScale(0.07031, 0.86697),
	UDim2.fromScale(0.55957, 0.05381),
	15,
	C.Wood
)
summary.Name = "Summary"
summary.TextYAlignment = Enum.TextYAlignment.Center
summary.TextScaled = true
local summaryTsc = Instance.new("UITextSizeConstraint")
summaryTsc.MaxTextSize = 15
summaryTsc.MinTextSize = 10
summaryTsc.Parent = summary

-- Bottom-right: buy button (transparent over painted gold ribbon button)
local buyBtn = Instance.new("TextButton")
buyBtn.Name = "BuyBtn"
buyBtn.Position = UDim2.fromScale(0.66113, 0.83707)
buyBtn.Size = UDim2.fromScale(0.30664, 0.11061)
buyBtn.BackgroundTransparency = 1
buyBtn.BorderSizePixel = 0
buyBtn.Text = ""
buyBtn.AutoButtonColor = false
buyBtn.Parent = panel

local buyDim = Instance.new("Frame")
buyDim.Name = "DisabledDim"
buyDim.Size = UDim2.fromScale(1, 1)
buyDim.BackgroundColor3 = Color3.fromRGB(64, 36, 14)
buyDim.BackgroundTransparency = 0.72
buyDim.BorderSizePixel = 0
buyDim.ZIndex = 2
buyDim.Visible = false
buyDim.Parent = buyBtn
corner(buyDim, 14)

local buyLbl = Instance.new("TextLabel")
buyLbl.Name = "BuyText"
buyLbl.Position = UDim2.fromScale(0.30573, 0.10811)
buyLbl.Size = UDim2.fromScale(1 - 0.30573 - 0.06051, 1 - 0.10811 - 0.13514)
buyLbl.BackgroundTransparency = 1
buyLbl.Font = Enum.Font.FredokaOne
buyLbl.TextColor3 = C.White
buyLbl.TextXAlignment = Enum.TextXAlignment.Center
buyLbl.TextYAlignment = Enum.TextYAlignment.Center
buyLbl.TextScaled = true
buyLbl.ZIndex = 3
buyLbl.Text = ""
buyLbl.Parent = buyBtn
stroke(buyLbl, C.BuyStroke, 2.2, Enum.ApplyStrokeMode.Contextual)
local buyTsc = Instance.new("UITextSizeConstraint")
buyTsc.MaxTextSize = 21
buyTsc.MinTextSize = 11
buyTsc.Parent = buyLbl

-- toast
local toast = Instance.new("TextLabel")
toast.Name = "GiftToast"
toast.AnchorPoint = Vector2.new(0.5, 0)
toast.Position = UDim2.new(0.5, 0, 0, 70)
toast.Size = UDim2.fromOffset(520, 48)
toast.BackgroundColor3 = C.Cream
toast.Font = Enum.Font.FredokaOne
toast.TextSize = 18
toast.TextColor3 = C.Wood
toast.TextWrapped = true
toast.Visible = false
toast.ZIndex = 50
corner(toast, 12)
stroke(toast, C.GoldBorder, 3)

local toastGui = Instance.new("ScreenGui")
toastGui.Name = "GiftToastUI"
toastGui.ResetOnSpawn = false
toastGui.DisplayOrder = 61
toastGui.Parent = playerGui
toast.Parent = toastGui

local toastSeq = 0
local function showToast(text: string, col: Color3?)
	toastSeq += 1
	local my = toastSeq
	toast.Text = text
	local ts = toast:FindFirstChildOfClass("UIStroke")
	if ts then ts.Color = col or C.GoldBorder end
	toast.Visible = true
	task.delay(4, function()
		if my == toastSeq then toast.Visible = false end
	end)
end

-- ===== state =====
local selectedKey: string? = nil
local selectedTarget: { UserId: number, Name: string, DisplayName: string }? = nil
local searchResult: { UserId: number, Name: string, DisplayName: string }? = nil
local priceCache: { [number]: number } = {}
local busy = false

local function giftPrice(g: any): number
	return priceCache[g.ProductId] or g.Price
end

local function headshot(userId: number): string
	return ("rbxthumb://type=AvatarHeadShot&id=%d&w=150&h=150"):format(userId)
end

local refresh: () -> ()

local function drawGifts()
	for _, ch in ipairs(giftList:GetChildren()) do
		if ch:IsA("GuiObject") then ch:Destroy() end
	end
	for i, g in ipairs(GiftConfig.Ordered) do
		if g.ProductId <= 0 then continue end
		local sel = selectedKey == g.Key
		local row = Instance.new("TextButton")
		row.Name = g.Key
		row.LayoutOrder = i
		row.Size = UDim2.new(1, 0, 0, 70)
		row.BackgroundColor3 = if sel then C.White else C.Ivory
		row.BorderSizePixel = 0
		row.Text = ""
		row.AutoButtonColor = false
		row.Parent = giftList
		corner(row, 11)
		if sel then
			applyGoldGradient(row)
			stroke(row, C.GoldBorder, 2.5)
		else
			stroke(row, C.CardBorder, 1.5)
		end

		local iconBox = Instance.new("Frame")
		iconBox.Name = "IconBox"
		iconBox.Position = UDim2.fromOffset(7, 6)
		iconBox.Size = UDim2.fromOffset(58, 58)
		iconBox.BackgroundColor3 = if sel then C.IconBgSel else C.IconBg
		iconBox.BorderSizePixel = 0
		iconBox.Parent = row
		corner(iconBox, 9)
		stroke(iconBox, if sel then C.GoldBorder else C.CardBorder, 1.5)

		local ico = Instance.new("ImageLabel")
		ico.Name = "Icon"
		ico.AnchorPoint = Vector2.new(0.5, 0.5)
		ico.Position = UDim2.fromScale(0.5, 0.5)
		ico.Size = UDim2.fromScale(0.92, 0.92)
		ico.BackgroundTransparency = 1
		ico.ScaleType = Enum.ScaleType.Fit
		ico.Image = GIFT_ICONS[g.Key] or g.Icon
		ico.Parent = iconBox

		local nm = label(
			row,
			if isEn() then g.NameEN else g.NameTH,
			UDim2.fromOffset(73, 6),
			UDim2.new(1, -165, 1, -12),
			15,
			C.Wood
		)
		nm.TextScaled = true
		local tsc = Instance.new("UITextSizeConstraint")
		tsc.MaxTextSize = 15
		tsc.MinTextSize = 10
		tsc.Parent = nm

		local priceBox = Instance.new("Frame")
		priceBox.Name = "PriceBox"
		priceBox.AnchorPoint = Vector2.new(1, 0.5)
		priceBox.Position = UDim2.new(1, -10, 0.5, 0)
		priceBox.Size = UDim2.fromOffset(82, 26)
		priceBox.BackgroundTransparency = 1
		priceBox.Parent = row

		local priceLayout = Instance.new("UIListLayout")
		priceLayout.FillDirection = Enum.FillDirection.Horizontal
		priceLayout.HorizontalAlignment = Enum.HorizontalAlignment.Right
		priceLayout.VerticalAlignment = Enum.VerticalAlignment.Center
		priceLayout.Padding = UDim.new(0, 4)
		priceLayout.SortOrder = Enum.SortOrder.LayoutOrder
		priceLayout.Parent = priceBox

		local robuxIco = Instance.new("ImageLabel")
		robuxIco.Name = "RobuxIcon"
		robuxIco.LayoutOrder = 1
		robuxIco.Size = UDim2.fromOffset(18, 18)
		robuxIco.BackgroundTransparency = 1
		robuxIco.ScaleType = Enum.ScaleType.Fit
		robuxIco.Image = ASSETS.Robux
		robuxIco.Parent = priceBox

		local pr = Instance.new("TextLabel")
		pr.Name = "Price"
		pr.LayoutOrder = 2
		pr.AutomaticSize = Enum.AutomaticSize.X
		pr.Size = UDim2.new(0, 0, 1, 0)
		pr.BackgroundTransparency = 1
		pr.Font = Enum.Font.FredokaOne
		pr.TextSize = 17
		pr.TextColor3 = C.Green
		pr.TextXAlignment = Enum.TextXAlignment.Right
		pr.Text = ("%d R$"):format(giftPrice(g))
		pr.Parent = priceBox

		row.Activated:Connect(function()
			selectedKey = g.Key
			refresh()
		end)
	end
end

local function playerRow(parent: Instance, order: number, info: { UserId: number, Name: string, DisplayName: string }, tag: string?)
	local sel = selectedTarget ~= nil and selectedTarget.UserId == info.UserId
	local row = Instance.new("TextButton")
	row.Name = "P_" .. tostring(info.UserId)
	row.LayoutOrder = order
	row.Size = UDim2.new(1, 0, 0, 62)
	row.BackgroundColor3 = if sel then C.White else C.Ivory
	row.BorderSizePixel = 0
	row.Text = ""
	row.AutoButtonColor = false
	row.Parent = parent
	corner(row, 11)
	if sel then
		applyGoldGradient(row)
		stroke(row, C.GoldBorder, 2.5)
	else
		stroke(row, C.CardBorder, 1.5)
	end

	local avWrap = Instance.new("Frame")
	avWrap.Name = "AvatarWrap"
	avWrap.Position = UDim2.fromOffset(8, 7)
	avWrap.Size = UDim2.fromOffset(48, 48)
	avWrap.BackgroundColor3 = C.Parch
	avWrap.BorderSizePixel = 0
	avWrap.ClipsDescendants = true
	avWrap.Parent = row
	corner(avWrap, 24)
	stroke(avWrap, if sel then C.GoldBorder else C.CardBorder, 1.5)

	local avFallback = Instance.new("ImageLabel")
	avFallback.Name = "Fallback"
	avFallback.Size = UDim2.fromScale(1, 1)
	avFallback.BackgroundTransparency = 1
	avFallback.ScaleType = Enum.ScaleType.Fit
	avFallback.Image = ASSETS.UserPlaceholder
	avFallback.ZIndex = 1
	avFallback.Parent = avWrap

	local av = Instance.new("ImageLabel")
	av.Name = "Headshot"
	av.Size = UDim2.fromScale(1, 1)
	av.BackgroundTransparency = 1
	av.Image = headshot(info.UserId)
	av.ZIndex = 2
	av.Parent = avWrap
	corner(av, 24)

	local dn = label(row, info.DisplayName, UDim2.fromOffset(66, 9), UDim2.new(1, -158, 0, 23), 16, C.Wood)
	dn.TextTruncate = Enum.TextTruncate.AtEnd
	local un = label(row, "@" .. info.Name, UDim2.fromOffset(66, 33), UDim2.new(1, -158, 0, 20), 13, C.WoodLight)
	un.TextTruncate = Enum.TextTruncate.AtEnd

	if tag then
		local pill = Instance.new("TextLabel")
		pill.Name = "StatusPill"
		pill.AnchorPoint = Vector2.new(1, 0.5)
		pill.Position = UDim2.new(1, -10, 0.5, 0)
		pill.Size = UDim2.fromOffset(74, 24)
		pill.BackgroundColor3 = C.GreenSoft
		pill.BorderSizePixel = 0
		pill.Font = Enum.Font.FredokaOne
		pill.TextSize = 12
		pill.TextColor3 = C.Green
		pill.TextXAlignment = Enum.TextXAlignment.Center
		pill.Text = tag
		pill.Parent = row
		corner(pill, 12)
		stroke(pill, C.GreenBorder, 1)
	end

	row.Activated:Connect(function()
		selectedTarget = info
		refresh()
	end)
end

local function drawPlayers()
	for _, ch in ipairs(playerList:GetChildren()) do
		if ch:IsA("GuiObject") then ch:Destroy() end
	end
	local order = 0
	if searchResult then
		order += 1
		playerRow(playerList, order, searchResult, tr("ผลค้นหา", "Search"))
	end
	for _, p in ipairs(Players:GetPlayers()) do
		if p ~= player and not (searchResult and searchResult.UserId == p.UserId) then
			order += 1
			playerRow(
				playerList,
				order,
				{ UserId = p.UserId, Name = p.Name, DisplayName = p.DisplayName },
				tr("ในเซิร์ฟ", "In server")
			)
		end
	end
	if order == 0 then
		local emptyBox = Instance.new("Frame")
		emptyBox.Name = "EmptyState"
		emptyBox.LayoutOrder = 1
		emptyBox.Size = UDim2.new(1, 0, 0, 248)
		emptyBox.BackgroundTransparency = 1
		emptyBox.Parent = playerList

		local el = Instance.new("UIListLayout")
		el.FillDirection = Enum.FillDirection.Vertical
		el.HorizontalAlignment = Enum.HorizontalAlignment.Center
		el.VerticalAlignment = Enum.VerticalAlignment.Center
		el.Padding = UDim.new(0, 8)
		el.SortOrder = Enum.SortOrder.LayoutOrder
		el.Parent = emptyBox

		local piggy = Instance.new("ImageLabel")
		piggy.Name = "SearchingPiggy"
		piggy.LayoutOrder = 1
		piggy.Size = UDim2.fromOffset(108, 108)
		piggy.BackgroundTransparency = 1
		piggy.ScaleType = Enum.ScaleType.Fit
		piggy.Image = ASSETS.SearchingPiggy
		piggy.Parent = emptyBox

		local e = label(
			emptyBox,
			tr(
				"ยังไม่มีผู้เล่นคนอื่นในเซิร์ฟ —\nพิมพ์ชื่อผู้ใช้ Roblox ด้านบนแล้วกดค้นหา",
				"No other players in server —\ntype a Roblox username above and press Search"
			),
			UDim2.new(),
			UDim2.new(0.94, 0, 0, 52),
			15,
			C.Wood
		)
		e.LayoutOrder = 2
		e.TextXAlignment = Enum.TextXAlignment.Center
		e.TextYAlignment = Enum.TextYAlignment.Top
	end
end

refresh = function()
	searchBox.PlaceholderText = tr("ชื่อผู้ใช้ Roblox", "Roblox username")
	drawGifts()
	drawPlayers()
	local g = if selectedKey then GiftConfig.Gifts[selectedKey] else nil
	local ready = g ~= nil and selectedTarget ~= nil and not busy
	if g and selectedTarget then
		summary.Text = tr("ส่ง %s ให้ %s (@%s)", "Send %s to %s (@%s)"):format(
			if isEn() then g.NameEN else g.NameTH,
			selectedTarget.DisplayName,
			selectedTarget.Name
		)
	elseif g then
		summary.Text = tr("เลือกผู้รับของขวัญทางขวา", "Pick a recipient on the right")
	else
		summary.Text = tr(
			"เลือกของขวัญทางซ้าย — ของจะเข้ากล่องจดหมายของผู้รับ",
			"Pick a gift on the left — it goes to the recipient's mailbox"
		)
	end
	if busy then
		buyLbl.Text = "..."
	elseif g then
		buyLbl.Text = (tr("ซื้อเป็นของขวัญ • %d R$", "Buy as Gift • %d R$")):format(giftPrice(g))
	else
		buyLbl.Text = tr("ซื้อเป็นของขวัญ", "Buy as Gift")
	end
	buyDim.Visible = not ready
	buyLbl.TextTransparency = if ready then 0 else 0.18
	buyBtn.Active = ready
end

local function open(giftKey: any)
	if type(giftKey) == "string" and GiftConfig.Gifts[giftKey] then
		selectedKey = giftKey
	elseif not selectedKey then
		for _, g in ipairs(GiftConfig.Ordered) do
			if g.ProductId > 0 then
				selectedKey = g.Key
				break
			end
		end
	end
	screen.Enabled = true
	fitScale()
	refresh()
	panel.Position = UDim2.fromScale(0.5, 0.55)
	TweenService:Create(panel, TweenInfo.new(0.2, Enum.EasingStyle.Back), { Position = UDim2.fromScale(0.5, 0.5) }):Play()
	-- fetch real prices once
	task.spawn(function()
		local changed = false
		for _, g in ipairs(GiftConfig.Ordered) do
			if g.ProductId > 0 and not priceCache[g.ProductId] then
				local ok, info = pcall(function()
					return MarketplaceService:GetProductInfo(g.ProductId, Enum.InfoType.Product)
				end)
				if ok and type(info) == "table" and tonumber(info.PriceInRobux) then
					priceCache[g.ProductId] = tonumber(info.PriceInRobux) :: number
					changed = true
				end
			end
		end
		if changed and screen.Enabled then refresh() end
	end)
end

local function close()
	screen.Enabled = false
end

closeBtn.Activated:Connect(close)
backdrop.Activated:Connect(close)

local function doSearch()
	if busy or not rGift then return end
	local text = searchBox.Text
	if #text < 3 then
		showToast(tr("พิมพ์ชื่อผู้ใช้อย่างน้อย 3 ตัวอักษร", "Type at least 3 characters"), C.Coral)
		return
	end
	busy = true
	searchDim.Visible = true
	local ok, sok, res = pcall(function()
		return (rGift :: RemoteFunction):InvokeServer("Lookup", text)
	end)
	busy = false
	searchDim.Visible = false
	if ok and sok and type(res) == "table" then
		if res.IsSelf then
			showToast(errText("GiftSelf"), C.Coral)
		else
			searchResult = { UserId = res.UserId, Name = res.Name, DisplayName = res.DisplayName }
			selectedTarget = searchResult
		end
	else
		showToast(errText(if ok then res else "Unavailable"), C.Coral)
	end
	refresh()
end
searchBtn.Activated:Connect(doSearch)
searchBox.FocusLost:Connect(function(enter)
	if enter then doSearch() end
end)

buyBtn.Activated:Connect(function()
	if busy or not rGift then return end
	local g = if selectedKey then GiftConfig.Gifts[selectedKey] else nil
	if not g or not selectedTarget then return end
	busy = true
	buyLbl.Text = "..."
	buyDim.Visible = true
	local ok, sok, res = pcall(function()
		return (rGift :: RemoteFunction):InvokeServer("Request", g.Key, (selectedTarget :: any).UserId)
	end)
	busy = false
	if not (ok and sok) then
		showToast(errText(if ok then res else "Unavailable"), C.Coral)
	end
	refresh()
end)

Players.PlayerAdded:Connect(function()
	if screen.Enabled then refresh() end
end)
Players.PlayerRemoving:Connect(function(p)
	if selectedTarget and selectedTarget.UserId == p.UserId and not (searchResult and searchResult.UserId == p.UserId) then
		-- still giftable (goes to their inbox), keep the selection as a search result
		searchResult = selectedTarget
	end
	if screen.Enabled then task.defer(refresh) end
end)
player:GetAttributeChangedSignal("PigUILanguage"):Connect(function()
	if screen.Enabled then refresh() end
end)

if rGiftNotify then
	rGiftNotify.OnClientEvent:Connect(function(data: any)
		if type(data) ~= "table" then return end
		local g = GiftConfig.Gifts[data.GiftKey]
		local gName = if g then (if isEn() then g.NameEN else g.NameTH) else "?"
		local who = tostring(data.TargetName or "?")
		if data.Status == "Sent" then
			showToast(
				tr("🎁 ส่ง %s ให้ %s เรียบร้อย! เข้ากล่องจดหมายแล้ว", "🎁 Sent %s to %s! It's in their mailbox"):format(gName, who),
				C.Green
			)
			close()
		elseif data.Status == "Queued" then
			showToast(
				tr("🎁 ส่ง %s ให้ %s แล้ว! จะได้รับเมื่อเข้าเกม", "🎁 Sent %s to %s! They'll get it when they join"):format(gName, who),
				C.Green
			)
			close()
		else
			showToast(
				tr("🎁 ของขวัญ %s กลับเข้ากล่องจดหมายของคุณ (ดูเหตุผลในจดหมาย)", "🎁 %s came back to your mailbox (see the mail)"):format(gName),
				C.Coral
			)
			close()
		end
	end)
end

local openEvent = player:FindFirstChild("OpenGiftUI")
if not openEvent then
	openEvent = Instance.new("BindableEvent")
	openEvent.Name = "OpenGiftUI"
	openEvent.Parent = player
end
(openEvent :: BindableEvent).Event:Connect(open)
