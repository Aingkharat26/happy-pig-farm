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
	Parch = Color3.fromRGB(246, 231, 202),
	Wood = Color3.fromRGB(98, 60, 38),
	WoodLight = Color3.fromRGB(150, 102, 68),
	Pink = Color3.fromRGB(236, 72, 120),
	PinkSoft = Color3.fromRGB(255, 222, 234),
	Green = Color3.fromRGB(46, 146, 84),
	Coral = Color3.fromRGB(218, 72, 68),
	Muted = Color3.fromRGB(170, 150, 130),
	White = Color3.new(1, 1, 1),
}

local function corner(i: Instance, r: number)
	local u = Instance.new("UICorner"); u.CornerRadius = UDim.new(0, r); u.Parent = i
end
local function stroke(i: Instance, col: Color3, t: number)
	local s = Instance.new("UIStroke"); s.Color = col; s.Thickness = t
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	s.Parent = i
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
local function button(parent: Instance, text: string, pos: UDim2, size: UDim2, col: Color3, ts: number): TextButton
	local b = Instance.new("TextButton")
	b.Position = pos
	b.Size = size
	b.BackgroundColor3 = col
	b.BorderSizePixel = 0
	b.Font = Enum.Font.FredokaOne
	b.TextSize = ts
	b.TextColor3 = C.White
	b.Text = text
	b.AutoButtonColor = true
	b.Parent = parent
	corner(b, 10)
	return b
end

-- ===== ScreenGui =====
local screen = Instance.new("ScreenGui")
screen.Name = "GiftShopUI"
screen.ResetOnSpawn = false
screen.IgnoreGuiInset = true
screen.DisplayOrder = 60
screen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
screen.Enabled = false
screen.Parent = playerGui

local backdrop = Instance.new("TextButton")
backdrop.Name = "Backdrop"
backdrop.Size = UDim2.fromScale(1, 1)
backdrop.BackgroundColor3 = Color3.fromRGB(16, 12, 22)
backdrop.BackgroundTransparency = 0.45
backdrop.Text = ""
backdrop.AutoButtonColor = false
backdrop.Parent = screen

local panel = Instance.new("Frame")
panel.Name = "Panel"
panel.AnchorPoint = Vector2.new(0.5, 0.5)
panel.Position = UDim2.fromScale(0.5, 0.5)
panel.Size = UDim2.fromOffset(720, 470)
panel.BackgroundColor3 = C.Cream
panel.BorderSizePixel = 0
panel.Active = true
panel.Parent = screen
corner(panel, 18)
stroke(panel, Color3.fromRGB(150, 92, 48), 4)
local uiScale = Instance.new("UIScale")
uiScale.Parent = panel
local function fitScale()
	local cam = workspace.CurrentCamera
	if not cam then return end
	local vp = cam.ViewportSize
	uiScale.Scale = math.clamp(math.min((vp.X - 20) / 720, (vp.Y - 20) / 470), 0.45, 1.25)
end
fitScale()
if workspace.CurrentCamera then
	workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(fitScale)
end

local header = Instance.new("Frame")
header.Size = UDim2.new(1, 0, 0, 54)
header.BackgroundColor3 = C.Pink
header.BorderSizePixel = 0
header.Parent = panel
corner(header, 18)
local headerFill = Instance.new("Frame") -- square off the bottom corners of the header
headerFill.Position = UDim2.new(0, 0, 1, -18)
headerFill.Size = UDim2.new(1, 0, 0, 18)
headerFill.BackgroundColor3 = C.Pink
headerFill.BorderSizePixel = 0
headerFill.Parent = header
local titleLbl = label(header, "", UDim2.fromOffset(20, 0), UDim2.new(1, -90, 1, 0), 26, C.White)
local closeBtn = button(header, "X", UDim2.new(1, -50, 0, 8), UDim2.fromOffset(40, 38), C.Coral, 22)
stroke(closeBtn, C.White, 2)

-- left: gift list
local leftTitle = label(panel, "", UDim2.fromOffset(18, 62), UDim2.fromOffset(300, 26), 18)
local giftList = Instance.new("ScrollingFrame")
giftList.Name = "GiftList"
giftList.Position = UDim2.fromOffset(16, 92)
giftList.Size = UDim2.fromOffset(310, 290)
giftList.BackgroundColor3 = C.Parch
giftList.BorderSizePixel = 0
giftList.ScrollBarThickness = 6
giftList.AutomaticCanvasSize = Enum.AutomaticSize.Y
giftList.CanvasSize = UDim2.new()
giftList.Parent = panel
corner(giftList, 12)
local gll = Instance.new("UIListLayout")
gll.Padding = UDim.new(0, 6)
gll.SortOrder = Enum.SortOrder.LayoutOrder
gll.Parent = giftList
local glp = Instance.new("UIPadding")
glp.PaddingTop = UDim.new(0, 6); glp.PaddingLeft = UDim.new(0, 6); glp.PaddingRight = UDim.new(0, 10); glp.PaddingBottom = UDim.new(0, 6)
glp.Parent = giftList

-- right: recipient
local rightTitle = label(panel, "", UDim2.fromOffset(342, 62), UDim2.fromOffset(360, 26), 18)
local searchBox = Instance.new("TextBox")
searchBox.Name = "Search"
searchBox.Position = UDim2.fromOffset(342, 92)
searchBox.Size = UDim2.fromOffset(250, 38)
searchBox.BackgroundColor3 = C.White
searchBox.BorderSizePixel = 0
searchBox.Font = Enum.Font.FredokaOne
searchBox.TextSize = 17
searchBox.TextColor3 = C.Wood
searchBox.PlaceholderColor3 = C.Muted
searchBox.ClearTextOnFocus = false
searchBox.Text = ""
searchBox.Parent = panel
corner(searchBox, 10)
stroke(searchBox, C.WoodLight, 2)
local searchBtn = button(panel, "", UDim2.fromOffset(600, 92), UDim2.fromOffset(104, 38), C.Green, 17)

local playerList = Instance.new("ScrollingFrame")
playerList.Name = "PlayerList"
playerList.Position = UDim2.fromOffset(342, 138)
playerList.Size = UDim2.fromOffset(362, 244)
playerList.BackgroundColor3 = C.Parch
playerList.BorderSizePixel = 0
playerList.ScrollBarThickness = 6
playerList.AutomaticCanvasSize = Enum.AutomaticSize.Y
playerList.CanvasSize = UDim2.new()
playerList.Parent = panel
corner(playerList, 12)
local pll = Instance.new("UIListLayout")
pll.Padding = UDim.new(0, 6)
pll.SortOrder = Enum.SortOrder.LayoutOrder
pll.Parent = playerList
local plp = Instance.new("UIPadding")
plp.PaddingTop = UDim.new(0, 6); plp.PaddingLeft = UDim.new(0, 6); plp.PaddingRight = UDim.new(0, 10); plp.PaddingBottom = UDim.new(0, 6)
plp.Parent = playerList

-- bottom: summary + buy
local summary = label(panel, "", UDim2.fromOffset(18, 392), UDim2.fromOffset(450, 64), 17)
local buyBtn = button(panel, "", UDim2.fromOffset(478, 396), UDim2.fromOffset(226, 56), C.Pink, 20)
stroke(buyBtn, C.White, 2.4)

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
stroke(toast, C.Pink, 3)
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
	if ts then ts.Color = col or C.Pink end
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
		row.Size = UDim2.new(1, 0, 0, 62)
		row.BackgroundColor3 = if sel then C.PinkSoft else C.White
		row.BorderSizePixel = 0
		row.Text = ""
		row.AutoButtonColor = true
		row.Parent = giftList
		corner(row, 10)
		stroke(row, if sel then C.Pink else Color3.fromRGB(220, 196, 160), if sel then 3 else 1.5)
		local ico = Instance.new("ImageLabel")
		ico.BackgroundTransparency = 1
		ico.Position = UDim2.fromOffset(6, 5)
		ico.Size = UDim2.fromOffset(52, 52)
		ico.ScaleType = Enum.ScaleType.Fit
		ico.Image = g.Icon
		ico.Parent = row
		local nm = label(row, if isEn() then g.NameEN else g.NameTH, UDim2.fromOffset(64, 4), UDim2.new(1, -140, 1, -8), 15)
		nm.TextScaled = true
		local tsc = Instance.new("UITextSizeConstraint"); tsc.MaxTextSize = 16; tsc.MinTextSize = 10; tsc.Parent = nm
		local pr = label(row, ("%d R$"):format(giftPrice(g)), UDim2.new(1, -74, 0, 0), UDim2.new(0, 70, 1, 0), 17, C.Green)
		pr.TextXAlignment = Enum.TextXAlignment.Right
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
	row.Size = UDim2.new(1, 0, 0, 58)
	row.BackgroundColor3 = if sel then C.PinkSoft else C.White
	row.BorderSizePixel = 0
	row.Text = ""
	row.Parent = parent
	corner(row, 10)
	stroke(row, if sel then C.Pink else Color3.fromRGB(220, 196, 160), if sel then 3 else 1.5)
	local av = Instance.new("ImageLabel")
	av.BackgroundColor3 = C.Parch
	av.Position = UDim2.fromOffset(5, 4)
	av.Size = UDim2.fromOffset(50, 50)
	av.Image = headshot(info.UserId)
	av.Parent = row
	corner(av, 25)
	local dn = label(row, info.DisplayName, UDim2.fromOffset(64, 6), UDim2.new(1, -150, 0, 24), 17)
	dn.TextTruncate = Enum.TextTruncate.AtEnd
	local un = label(row, "@" .. info.Name, UDim2.fromOffset(64, 30), UDim2.new(1, -150, 0, 20), 14, C.WoodLight)
	un.TextTruncate = Enum.TextTruncate.AtEnd
	if tag then
		local t = label(row, tag, UDim2.new(1, -86, 0, 0), UDim2.new(0, 80, 1, 0), 13, C.Green)
		t.TextXAlignment = Enum.TextXAlignment.Right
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
	local others = 0
	for _, p in ipairs(Players:GetPlayers()) do
		if p ~= player and not (searchResult and searchResult.UserId == p.UserId) then
			order += 1
			others += 1
			playerRow(playerList, order, { UserId = p.UserId, Name = p.Name, DisplayName = p.DisplayName }, tr("ในเซิร์ฟ", "In server"))
		end
	end
	if order == 0 then
		local e = label(playerList, tr("ยังไม่มีผู้เล่นคนอื่นในเซิร์ฟ — พิมพ์ชื่อผู้ใช้ Roblox ด้านบนแล้วกดค้นหา",
			"No other players here — type a Roblox username above and press Search"), UDim2.new(), UDim2.new(1, 0, 0, 70), 15, C.WoodLight)
		e.TextXAlignment = Enum.TextXAlignment.Center
	end
end

refresh = function()
	titleLbl.Text = tr("🎁 ส่งของขวัญให้เพื่อน", "🎁 Send a Gift")
	leftTitle.Text = tr("1. เลือกของขวัญ", "1. Pick a gift")
	rightTitle.Text = tr("2. เลือกผู้รับ", "2. Pick who gets it")
	searchBox.PlaceholderText = tr("ชื่อผู้ใช้ Roblox", "Roblox username")
	searchBtn.Text = tr("ค้นหา", "Search")
	drawGifts()
	drawPlayers()
	local g = if selectedKey then GiftConfig.Gifts[selectedKey] else nil
	local ready = g ~= nil and selectedTarget ~= nil and not busy
	if g and selectedTarget then
		summary.Text = tr("ส่ง %s ให้ %s (@%s)", "Send %s to %s (@%s)"):format(if isEn() then g.NameEN else g.NameTH, selectedTarget.DisplayName, selectedTarget.Name)
	elseif g then
		summary.Text = tr("เลือกผู้รับของขวัญทางขวา", "Pick a recipient on the right")
	else
		summary.Text = tr("เลือกของขวัญทางซ้าย — ของจะเข้ากล่องจดหมายของผู้รับ", "Pick a gift on the left — it goes to the recipient's mailbox")
	end
	buyBtn.Text = if g then (tr("🎁 ซื้อเป็นของขวัญ • %d R$", "🎁 Buy as Gift • %d R$")):format(giftPrice(g)) else tr("🎁 ซื้อเป็นของขวัญ", "🎁 Buy as Gift")
	buyBtn.BackgroundColor3 = if ready then C.Pink else C.Muted
	buyBtn.Active = ready
end

local function open(giftKey: any)
	if type(giftKey) == "string" and GiftConfig.Gifts[giftKey] then
		selectedKey = giftKey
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
	searchBtn.Text = "..."
	local ok, sok, res = pcall(function() return (rGift :: RemoteFunction):InvokeServer("Lookup", text) end)
	busy = false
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
	buyBtn.Text = "..."
	local ok, sok, res = pcall(function()
		return (rGift :: RemoteFunction):InvokeServer("Request", g.Key, (selectedTarget :: any).UserId)
	end)
	busy = false
	if not (ok and sok) then
		showToast(errText(if ok then res else "Unavailable"), C.Coral)
	end
	refresh()
end)

Players.PlayerAdded:Connect(function() if screen.Enabled then refresh() end end)
Players.PlayerRemoving:Connect(function(p)
	if selectedTarget and selectedTarget.UserId == p.UserId and not (searchResult and searchResult.UserId == p.UserId) then
		-- still giftable (goes to their inbox), keep the selection as a search result
		searchResult = selectedTarget
	end
	if screen.Enabled then task.defer(refresh) end
end)
player:GetAttributeChangedSignal("PigUILanguage"):Connect(function() if screen.Enabled then refresh() end end)

if rGiftNotify then
	rGiftNotify.OnClientEvent:Connect(function(data: any)
		if type(data) ~= "table" then return end
		local g = GiftConfig.Gifts[data.GiftKey]
		local gName = if g then (if isEn() then g.NameEN else g.NameTH) else "?"
		local who = tostring(data.TargetName or "?")
		if data.Status == "Sent" then
			showToast(tr("🎁 ส่ง %s ให้ %s เรียบร้อย! เข้ากล่องจดหมายแล้ว", "🎁 Sent %s to %s! It's in their mailbox"):format(gName, who), C.Green)
			close()
		elseif data.Status == "Queued" then
			showToast(tr("🎁 ส่ง %s ให้ %s แล้ว! จะได้รับเมื่อเข้าเกม", "🎁 Sent %s to %s! They'll get it when they join"):format(gName, who), C.Green)
			close()
		else
			showToast(tr("🎁 ของขวัญ %s กลับเข้ากล่องจดหมายของคุณ (ดูเหตุผลในจดหมาย)", "🎁 %s came back to your mailbox (see the mail)"):format(gName), C.Coral)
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
