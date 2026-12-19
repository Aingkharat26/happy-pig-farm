--!nonstrict
--[[ [Cooking 2026-12-19] KitchenUI — หน้าครัวในสวน + มินิเกมทำอาหาร 3 ด่าน
  Studio path: StarterPlayer.StarterPlayerScripts.UI.KitchenUI (LocalScript)
  เปิดจาก ProximityPrompt "KitchenCookPrompt" ที่หม้อในครัวของฟาร์มตัวเอง
  แท็บ: ทำอาหาร (เลือกเมนู 30 เมนู) / ซื้อแป้ง-นม / ขายอาหารเสีย / ป้อนหมู (Bond)
  มินิเกม: 1) เตาไฟ หยุดเข็มในโซนเขียว 2) คนหม้อ แตะตามจังหวะ 3) ใส่วัตถุดิบ แตะเฉพาะของในสูตร
    เวลารวม = CookTime ของเมนู, server สุ่มแผนและคิดคะแนนเอง (CookingService)
  ไอคอน: อาหาร/วัตถุดิบ = รูปของ owner (MaterialRegistry.Icon). อาหารเสีย/ไอคอนครัว = ยังไม่มีรูป -> ตัวหนังสือ (ห้าม emoji)
  HudLayoutGuard: PANELS { "KitchenUI", "Window" }
  Studio test: player:SetAttribute("StudioKitchenTest", "OPEN" | "TAB:Cook|Shop|Sell|Feed" | "COOK:F001" | "CLOSE")
               player:SetAttribute("StudioKitchenAuto", "perfect" | "fail")  (Studio เท่านั้น: เล่นมินิเกมให้อัตโนมัติ)
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local ProximityPromptService = game:GetService("ProximityPromptService")
local Workspace = game:GetService("Workspace")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local ConfigFolder = Shared:WaitForChild("Config")
local RecipeConfig = require(ConfigFolder:WaitForChild("RecipeConfig"))
local MaterialRegistry = require(ConfigFolder:WaitForChild("MaterialRegistry"))
local ForageConfig = require(ConfigFolder:WaitForChild("ForageConfig"))
local okL10n, L10n = pcall(require, ConfigFolder:WaitForChild("Localization"))

local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local Action = Remotes:WaitForChild("CookingAction") :: RemoteFunction
local Event = Remotes:WaitForChild("CookingEvent") :: RemoteEvent

local ICON = ForageConfig.Icons or {}
local COIN_ICON = if ICON.Coin and ICON.Coin ~= "" then ICON.Coin else "rbxassetid://81893699488002"
local MG = RecipeConfig.Minigame

-- Cozy Valley palette
local CREAM_T = Color3.fromRGB(255, 246, 224)
local CREAM_B = Color3.fromRGB(246, 230, 198)
local TAN = Color3.fromRGB(226, 196, 150)
local WOOD = Color3.fromRGB(132, 74, 34)
local WOOD_DARK = Color3.fromRGB(72, 38, 16)
local TEXT2 = Color3.fromRGB(132, 86, 48)
local HONEY_T = Color3.fromRGB(246, 174, 52)
local HONEY_B = Color3.fromRGB(224, 128, 32)
local RED = Color3.fromRGB(224, 68, 76)
local RED_T = Color3.fromRGB(240, 100, 106)
local GREEN_T = Color3.fromRGB(132, 214, 92)
local GREEN_B = Color3.fromRGB(62, 168, 70)
local GREY_T = Color3.fromRGB(196, 186, 172)
local GREY_B = Color3.fromRGB(150, 140, 128)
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
local function matName(id: string): string
	local spec = MaterialRegistry[id]
	if not spec then return id end
	return if isEn() then spec.Name else spec.TH
end
local function matIcon(id: string): string
	local spec = MaterialRegistry[id]
	return spec and spec.Icon or ""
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
	local g = Instance.new("UIGradient"); g.Color = ColorSequence.new(a, b); g.Rotation = 90; g.Parent = p
	return g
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
	b.Text = "" -- UIGradient ย้อมสีตัวอักษรของปุ่มด้วย -> ใส่ตัวอักษรใน TextLabel ลูก (b.Label)
	b.Parent = parent
	corner(b, 12)
	vgrad(b, top or GREEN_T, bottom or GREEN_B)
	local s = stroke(b, WOOD_DARK, 2.5)
	s.Transparency = 0.2
	local l = Instance.new("TextLabel")
	l.Name = "Label"
	l.BackgroundTransparency = 1
	l.Size = UDim2.new(1, -8, 1, 0)
	l.Position = UDim2.fromOffset(4, 0)
	l.Font = Enum.Font.FredokaOne
	l.Text = text
	l.TextColor3 = WHITE
	l.TextSize = 18
	l.TextWrapped = true
	l.TextStrokeColor3 = WOOD_DARK
	l.TextStrokeTransparency = 0.35
	l.Parent = b
	return b
end
local function setButtonEnabled(b: TextButton, on: boolean)
	b.Active = on
	b.AutoButtonColor = on
	local g = b:FindFirstChildOfClass("UIGradient")
	if g then g.Color = if on then ColorSequence.new(GREEN_T, GREEN_B) else ColorSequence.new(GREY_T, GREY_B) end
end
-- ไอคอน: มีรูป -> รูป, ไม่มีรูป -> ตัวหนังสือ (owner จะส่งรูปมา; ห้าม emoji)
local function iconOrText(parent: Instance, name: string, img: string, fallback: string, size: UDim2, pos: UDim2?)
	if img and img ~= "" then
		return image(parent, name, img, size, pos)
	end
	local f = frame(parent, name, size, pos, TAN)
	corner(f, 10)
	stroke(f, WOOD, 2)
	local l = label(f, "Text", fallback, UDim2.new(1, -6, 1, -6), UDim2.fromOffset(3, 3), 14, WOOD_DARK)
	l.TextScaled = true
	local c = Instance.new("UITextSizeConstraint"); c.MaxTextSize = 18; c.Parent = l
	return f
end
local function scroller(parent: Instance, name: string, size: UDim2, pos: UDim2?): ScrollingFrame
	local s = Instance.new("ScrollingFrame")
	s.Name = name
	s.Size = size
	s.Position = pos or UDim2.new()
	s.BackgroundTransparency = 1
	s.BorderSizePixel = 0
	s.ScrollBarThickness = 8
	s.ScrollBarImageColor3 = WOOD
	s.AutomaticCanvasSize = Enum.AutomaticSize.Y
	s.CanvasSize = UDim2.new()
	s.ScrollingDirection = Enum.ScrollingDirection.Y
	s.Parent = parent
	return s
end

-- ------------------------------------------------------------ root gui
local gui = Instance.new("ScreenGui")
gui.Name = "KitchenUI"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = true
gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
gui.DisplayOrder = 13
gui.Parent = playerGui

local uiScale = Instance.new("UIScale")
uiScale.Parent = gui
local function rescale()
	local cam = Workspace.CurrentCamera
	if not cam then return end
	local v = cam.ViewportSize
	uiScale.Scale = math.clamp(math.min(v.X / 980, v.Y / 620), 0.5, 1.15)
end
rescale()
if Workspace.CurrentCamera then
	Workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(rescale)
end

local state: any = { Materials = {}, Coins = 0, BuyPrices = {}, CookedFoods = {} }
local function have(id: string): number
	return tonumber(state.Materials and state.Materials[id]) or 0
end
local function applyMaterials(m: any)
	if type(m) == "table" then state.Materials = m end
end
local function fetchState()
	local ok, success, data = pcall(function() return Action:InvokeServer("GetState") end)
	if ok and success and type(data) == "table" then state = data end
	return state
end

-- ------------------------------------------------------------ toast
local toastHolder = frame(gui, "Toasts", UDim2.fromOffset(440, 240), UDim2.new(0.5, -220, 1, -300))
toastHolder.ZIndex = 60
do
	local tl = Instance.new("UIListLayout")
	tl.VerticalAlignment = Enum.VerticalAlignment.Bottom
	tl.HorizontalAlignment = Enum.HorizontalAlignment.Center
	tl.Padding = UDim.new(0, 6)
	tl.Parent = toastHolder
end
local function toast(text: string, icon: string?, accent: Color3?)
	local f = frame(toastHolder, "Toast", UDim2.fromOffset(400, 52), nil, CREAM_T)
	f.ZIndex = 61
	corner(f, 14)
	stroke(f, accent or WOOD, 3)
	vgrad(f, CREAM_T, CREAM_B)
	local x = 12
	if icon and icon ~= "" then
		image(f, "Icon", icon, UDim2.fromOffset(40, 40), UDim2.fromOffset(8, 6)).ZIndex = 62
		x = 56
	end
	local l = label(f, "Text", text, UDim2.new(1, -x - 10, 1, 0), UDim2.fromOffset(x, 0), 17, WOOD_DARK)
	l.ZIndex = 62
	l.TextXAlignment = Enum.TextXAlignment.Left
	task.delay(2.6, function()
		if f.Parent then f:Destroy() end
	end)
end

local REASON = {
	NotEnough = { "วัตถุดิบไม่พอ", "Not enough ingredients" },
	NoCoins = { "เหรียญไม่พอ", "Not enough coins" },
	TooFar = { "เดินเข้าไปใกล้หม้อก่อนนะ", "Move closer to the pot" },
	NoKitchen = { "ต้องใช้ครัวในฟาร์มของตัวเอง", "Use the kitchen on your own farm" },
	Cooldown = { "รอสักครู่ก่อนนะ", "Please wait a moment" },
	PigAway = { "หมูตัวนี้ไม่อยู่ในฟาร์ม", "That pig is away" },
	Loading = { "กำลังโหลดข้อมูล...", "Loading..." },
}
local function reasonText(r: any): string
	local e = REASON[r]
	return if e then tr(e[1], e[2]) else tr("ทำไม่สำเร็จ ลองใหม่อีกครั้ง", "Something went wrong, try again")
end

-- ------------------------------------------------------------ window shell
local PANEL_W, PANEL_H = 940, 580
local window = Instance.new("TextButton")
window.Name = "Window"
window.Text = ""
window.AutoButtonColor = false
window.BackgroundColor3 = Color3.new(0, 0, 0)
window.BackgroundTransparency = 0.45
window.Size = UDim2.fromScale(1, 1)
window.Visible = false
window.ZIndex = 20
window.Parent = gui

local panel = frame(window, "Panel", UDim2.fromOffset(PANEL_W, PANEL_H), UDim2.new(0.5, -PANEL_W / 2, 0.5, -PANEL_H / 2), CREAM_T)
corner(panel, 22)
stroke(panel, WOOD, 5)
vgrad(panel, CREAM_T, CREAM_B)
local header = frame(panel, "Header", UDim2.new(1, 0, 0, 58), nil, HONEY_T)
corner(header, 22)
vgrad(header, HONEY_T, HONEY_B)
frame(header, "Fix", UDim2.new(1, 0, 0, 20), UDim2.new(0, 0, 1, -20), HONEY_B)
local titleLbl = label(header, "Title", "", UDim2.new(1, -330, 1, 0), UDim2.fromOffset(22, 0), 26, WHITE)
titleLbl.TextXAlignment = Enum.TextXAlignment.Left
do local s = Instance.new("UIStroke"); s.Color = WOOD_DARK; s.Thickness = 2; s.Parent = titleLbl end
local coinPill = frame(header, "Coins", UDim2.fromOffset(190, 40), UDim2.new(1, -258, 0, 9), CREAM_T)
corner(coinPill, 20)
stroke(coinPill, WOOD, 2)
image(coinPill, "Icon", COIN_ICON, UDim2.fromOffset(32, 32), UDim2.fromOffset(6, 4))
local coinLbl = label(coinPill, "Value", "0", UDim2.new(1, -48, 1, 0), UDim2.fromOffset(42, 0), 20, WOOD_DARK)
coinLbl.TextXAlignment = Enum.TextXAlignment.Left
local closeBtn = button(header, "Close", "X", UDim2.fromOffset(44, 44), UDim2.new(1, -56, 0, 7), RED_T, RED)
if ICON.Close and ICON.Close ~= "" then closeBtn.Label.Text = ""; image(closeBtn, "Icon", ICON.Close, UDim2.fromScale(0.8, 0.8), UDim2.fromScale(0.1, 0.1)) end

local body = frame(panel, "Body", UDim2.new(1, -28, 1, -76), UDim2.fromOffset(14, 66))
local tabBar = frame(body, "Tabs", UDim2.new(0, 150, 1, 0))
do
	local l = Instance.new("UIListLayout"); l.Padding = UDim.new(0, 8); l.SortOrder = Enum.SortOrder.LayoutOrder; l.Parent = tabBar
end
local content = frame(body, "Content", UDim2.new(1, -164, 1, 0), UDim2.fromOffset(164, 0), WHITE)
content.BackgroundTransparency = 0.35
corner(content, 16)
stroke(content, TAN, 2)

local pages: { [string]: Frame } = {}
local tabButtons: { [string]: TextButton } = {}
local currentTab = "Cook"
local TABS = {
	{ "Cook", "ทำอาหาร", "Cook" },
	{ "Shop", "ซื้อแป้ง/นม", "Buy Flour/Milk" },
	{ "Sell", "ขายอาหารเสีย", "Sell Failed" },
	{ "Feed", "ป้อนหมู", "Feed Pigs" },
}
local refreshers: { [string]: () -> () } = {}

local function showTab(id: string)
	currentTab = id
	for k, p in pairs(pages) do p.Visible = k == id end
	for k, b in pairs(tabButtons) do
		local g = b:FindFirstChildOfClass("UIGradient")
		if g then g.Color = if k == id then ColorSequence.new(HONEY_T, HONEY_B) else ColorSequence.new(Color3.fromRGB(214, 170, 112), WOOD) end
	end
	if refreshers[id] then refreshers[id]() end
end
for i, t in ipairs(TABS) do
	local b = button(tabBar, "Tab_" .. t[1], "", UDim2.new(1, 0, 0, 54), nil, HONEY_T, HONEY_B)
	b.LayoutOrder = i
	b.Label.TextSize = 18
	tabButtons[t[1]] = b
	local page = frame(content, "Page_" .. t[1], UDim2.new(1, -20, 1, -20), UDim2.fromOffset(10, 10))
	page.Visible = false
	pages[t[1]] = page
	b.Activated:Connect(function() showTab(t[1]) end)
end
local function relabel()
	titleLbl.Text = tr("ครัวของฉัน", "My Kitchen")
	for _, t in ipairs(TABS) do tabButtons[t[1]].Label.Text = tr(t[2], t[3]) end
end

local function refreshCoins()
	coinLbl.Text = fmt(tonumber(player:GetAttribute("Coins")) or state.Coins or 0)
end
player:GetAttributeChangedSignal("Coins"):Connect(refreshCoins)

-- ------------------------------------------------------------ COOK page
local cookPage = pages.Cook
local grid = scroller(cookPage, "Recipes", UDim2.new(1, -278, 1, 0))
do
	local g = Instance.new("UIGridLayout")
	g.CellSize = UDim2.fromOffset(102, 128)
	g.CellPadding = UDim2.fromOffset(8, 8)
	g.SortOrder = Enum.SortOrder.LayoutOrder
	g.Parent = grid
	local p = Instance.new("UIPadding"); p.PaddingTop = UDim.new(0, 4); p.PaddingLeft = UDim.new(0, 4); p.Parent = grid
end
local detail = frame(cookPage, "Detail", UDim2.new(0, 268, 1, 0), UDim2.new(1, -268, 0, 0), CREAM_T)
corner(detail, 16)
stroke(detail, WOOD, 3)
local dIcon = image(detail, "Icon", "", UDim2.fromOffset(120, 120), UDim2.new(0.5, -60, 0, 8))
local dName = label(detail, "Name", "", UDim2.new(1, -16, 0, 30), UDim2.fromOffset(8, 128), 21, WOOD_DARK)
local dInfo = label(detail, "Info", "", UDim2.new(1, -16, 0, 22), UDim2.fromOffset(8, 158), 15, TEXT2, false)
local dIngs = frame(detail, "Ingredients", UDim2.new(1, -16, 0, 176), UDim2.fromOffset(8, 184))
do
	local l = Instance.new("UIListLayout"); l.Padding = UDim.new(0, 4); l.Parent = dIngs
end
local startBtn = button(detail, "Start", "", UDim2.new(1, -24, 0, 52), UDim2.new(0, 12, 1, -62))
local selectedRecipe = "F001"

local function canCook(r): boolean
	for id, need in pairs(r.Ingredients) do
		if have(id) < need then return false end
	end
	return true
end

local recipeCards: { [string]: TextButton } = {}
local function refreshDetail()
	local r = RecipeConfig.Recipes[selectedRecipe]
	if not r then return end
	local tier = RecipeConfig.TierInfo[r.Tier]
	dIcon.Image = r.Icon
	dName.Text = if isEn() then r.Name else r.TH
	dInfo.Text = tr(("ระดับ%s  •  %d วินาที  •  ทำแล้ว %d"):format(tier.TH, r.CookTime, tonumber(state.CookedFoods and state.CookedFoods[r.Id]) or 0),
		("%s  •  %ds  •  cooked %d"):format(tier.EN, r.CookTime, tonumber(state.CookedFoods and state.CookedFoods[r.Id]) or 0))
	for _, c in ipairs(dIngs:GetChildren()) do if c:IsA("Frame") then c:Destroy() end end
	local ids = {}
	for id in pairs(r.Ingredients) do table.insert(ids, id) end
	table.sort(ids)
	for _, id in ipairs(ids) do
		local need = r.Ingredients[id]
		local row = frame(dIngs, "Ing_" .. id, UDim2.new(1, 0, 0, 38), nil, WHITE)
		row.BackgroundTransparency = 0.3
		corner(row, 10)
		image(row, "Icon", matIcon(id), UDim2.fromOffset(34, 34), UDim2.fromOffset(4, 2))
		local n = label(row, "Name", matName(id), UDim2.new(1, -110, 1, 0), UDim2.fromOffset(44, 0), 15, WOOD_DARK, false)
		n.TextXAlignment = Enum.TextXAlignment.Left
		local ok = have(id) >= need
		local q = label(row, "Qty", ("%d/%d"):format(have(id), need), UDim2.fromOffset(60, 38), UDim2.new(1, -64, 0, 0), 17, if ok then GREEN_B else RED)
		q.TextXAlignment = Enum.TextXAlignment.Right
	end
	local ready = canCook(r)
	startBtn.Label.Text = if ready then tr("เริ่มทำอาหาร", "Start Cooking") else tr("วัตถุดิบไม่พอ", "Missing ingredients")
	setButtonEnabled(startBtn, ready)
end

local function buildRecipeGrid()
	for _, c in ipairs(grid:GetChildren()) do if c:IsA("GuiObject") then c:Destroy() end end
	table.clear(recipeCards)
	for i, id in ipairs(RecipeConfig.Order) do
		local r = RecipeConfig.Recipes[id]
		local tier = RecipeConfig.TierInfo[r.Tier]
		local card = Instance.new("TextButton")
		card.Name = id
		card.Text = ""
		card.LayoutOrder = i
		card.AutoButtonColor = true
		card.BackgroundColor3 = WHITE
		card.Parent = grid
		corner(card, 12)
		local st = stroke(card, tier.Accent, 3)
		st.Name = "Border"
		local strip = frame(card, "Tier", UDim2.new(1, -8, 0, 6), UDim2.fromOffset(4, 4), tier.Accent)
		corner(strip, 3)
		image(card, "Icon", r.Icon, UDim2.fromOffset(78, 78), UDim2.new(0.5, -39, 0, 10))
		local n = label(card, "Name", if isEn() then r.Name else r.TH, UDim2.new(1, -8, 0, 34), UDim2.fromOffset(4, 90), 13, WOOD_DARK, false)
		n.TextTruncate = Enum.TextTruncate.None
		n.TextScaled = true
		local c = Instance.new("UITextSizeConstraint"); c.MaxTextSize = 14; c.Parent = n
		card.Activated:Connect(function()
			selectedRecipe = id
			for k, b in pairs(recipeCards) do
				local s = b:FindFirstChild("Border")
				if s then s.Thickness = if k == id then 5 else 3 end
			end
			refreshDetail()
		end)
		recipeCards[id] = card
	end
end

refreshers.Cook = function()
	for id, card in pairs(recipeCards) do
		local r = RecipeConfig.Recipes[id]
		local ok = canCook(r)
		card.BackgroundColor3 = if ok then WHITE else Color3.fromRGB(236, 228, 216)
		local ic = card:FindFirstChild("Icon")
		if ic then ic.ImageTransparency = if ok then 0 else 0.45 end
		local s = card:FindFirstChild("Border")
		if s then s.Thickness = if id == selectedRecipe then 5 else 3 end
	end
	refreshDetail()
end

-- ------------------------------------------------------------ SHOP page (แป้ง/นม)
local shopPage = pages.Shop
local shopRows = frame(shopPage, "Rows", UDim2.new(1, 0, 1, -40))
do
	local l = Instance.new("UIListLayout"); l.Padding = UDim.new(0, 12); l.Parent = shopRows
end
local shopHint = label(shopPage, "Hint", "", UDim2.new(1, 0, 0, 34), UDim2.new(0, 0, 1, -34), 15, TEXT2, false)
local function buy(id: string, qty: number)
	local ok, success, data = pcall(function() return Action:InvokeServer("Buy", id, qty) end)
	if ok and success then
		applyMaterials(data.Materials)
		toast(tr(("ซื้อ %s x%d (-%s เหรียญ)"):format(matName(id), qty, fmt(data.Cost)), ("Bought %s x%d (-%s coins)"):format(matName(id), qty, fmt(data.Cost))), matIcon(id), GREEN_B)
	else
		toast(reasonText(if ok then data else nil), nil, RED)
	end
	if refreshers[currentTab] then refreshers[currentTab]() end
end
refreshers.Shop = function()
	for _, c in ipairs(shopRows:GetChildren()) do if c:IsA("Frame") then c:Destroy() end end
	for _, id in ipairs(RecipeConfig.BuyableBase) do
		local price = tonumber(state.BuyPrices and state.BuyPrices[id]) or (ForageConfig.Ingredients[id] and ForageConfig.Ingredients[id].BuyPrice) or 0
		local row = frame(shopRows, "Buy_" .. id, UDim2.new(1, 0, 0, 120), nil, CREAM_T)
		corner(row, 16)
		stroke(row, WOOD, 3)
		image(row, "Icon", matIcon(id), UDim2.fromOffset(96, 96), UDim2.fromOffset(12, 12))
		local n = label(row, "Name", matName(id), UDim2.new(0, 260, 0, 34), UDim2.fromOffset(120, 14), 22, WOOD_DARK)
		n.TextXAlignment = Enum.TextXAlignment.Left
		local p = frame(row, "Price", UDim2.fromOffset(200, 32), UDim2.fromOffset(120, 50))
		image(p, "Coin", COIN_ICON, UDim2.fromOffset(28, 28), UDim2.fromOffset(0, 2))
		local pl = label(p, "Value", tr(fmt(price) .. " / ชิ้น", fmt(price) .. " each"), UDim2.new(1, -34, 1, 0), UDim2.fromOffset(34, 0), 18, HONEY_B)
		pl.TextXAlignment = Enum.TextXAlignment.Left
		local o = label(row, "Owned", tr("มีอยู่ ", "Owned ") .. fmt(have(id)), UDim2.fromOffset(200, 26), UDim2.fromOffset(120, 84), 16, TEXT2, false)
		o.TextXAlignment = Enum.TextXAlignment.Left
		for i, q in ipairs({ 1, 5, 10 }) do
			local b = button(row, "Buy" .. q, ("+%d"):format(q), UDim2.fromOffset(96, 46), UDim2.new(1, -(4 - i) * 106 - 4, 0.5, -23), HONEY_T, HONEY_B)
			b.Label.TextSize = 20
			b.Activated:Connect(function() buy(id, q) end)
		end
	end
	shopHint.Text = tr("แป้งและนมใช้ในหลายเมนู ซื้อได้ที่ครัวเท่านั้น", "Flour and milk are used in many recipes. Buy them here.")
end

-- ------------------------------------------------------------ SELL page (อาหารเสีย)
local sellPage = pages.Sell
local sellRows = scroller(sellPage, "Rows", UDim2.new(1, 0, 1, -40))
do
	local l = Instance.new("UIListLayout"); l.Padding = UDim.new(0, 10); l.Parent = sellRows
end
local sellHint = label(sellPage, "Hint", "", UDim2.new(1, 0, 0, 34), UDim2.new(0, 0, 1, -34), 15, TEXT2, false)
local function sellFailed(id: string, qty: number)
	if qty <= 0 then return end
	local ok, success, data = pcall(function() return Action:InvokeServer("SellFailed", id, qty) end)
	if ok and success then
		applyMaterials(data.Materials)
		toast(tr(("ขายอาหารเสีย x%d ได้ %s เหรียญ"):format(qty, fmt(data.Coins)), ("Sold failed dish x%d for %s coins"):format(qty, fmt(data.Coins))), COIN_ICON, HONEY_B)
	else
		toast(reasonText(if ok then data else nil), nil, RED)
	end
	if refreshers[currentTab] then refreshers[currentTab]() end
end
refreshers.Sell = function()
	for _, c in ipairs(sellRows:GetChildren()) do if c:IsA("Frame") then c:Destroy() end end
	for i, id in ipairs(RecipeConfig.FailedOrder) do
		local f = RecipeConfig.FailedDishes[id]
		local n = have(id)
		local row = frame(sellRows, id, UDim2.new(1, -10, 0, 92), nil, CREAM_T)
		row.LayoutOrder = i
		corner(row, 14)
		stroke(row, WOOD, 2)
		iconOrText(row, "Icon", f.Icon, tr("อาหารเสีย", "FAILED"), UDim2.fromOffset(76, 76), UDim2.fromOffset(8, 8))
		local nm = label(row, "Name", if isEn() then f.Name else f.TH, UDim2.new(0, 300, 0, 30), UDim2.fromOffset(96, 10), 19, WOOD_DARK)
		nm.TextXAlignment = Enum.TextXAlignment.Left
		local pr = frame(row, "Price", UDim2.fromOffset(240, 28), UDim2.fromOffset(96, 48))
		image(pr, "Coin", COIN_ICON, UDim2.fromOffset(26, 26), UDim2.fromOffset(0, 1))
		local pl = label(pr, "Value", tr(fmt(f.SellPrice) .. " / ชิ้น   •   มี " .. n, fmt(f.SellPrice) .. " each   •   own " .. n), UDim2.new(1, -32, 1, 0), UDim2.fromOffset(32, 0), 16, HONEY_B)
		pl.TextXAlignment = Enum.TextXAlignment.Left
		local b1 = button(row, "Sell1", tr("ขาย 1", "Sell 1"), UDim2.fromOffset(100, 44), UDim2.new(1, -224, 0.5, -22), HONEY_T, HONEY_B)
		local bAll = button(row, "SellAll", tr("ขายทั้งหมด", "Sell all"), UDim2.fromOffset(112, 44), UDim2.new(1, -118, 0.5, -22), HONEY_T, HONEY_B)
		setButtonEnabled(b1, n > 0); setButtonEnabled(bAll, n > 0)
		b1.Activated:Connect(function() if n > 0 then sellFailed(id, 1) end end)
		bAll.Activated:Connect(function() if n > 0 then sellFailed(id, math.min(n, RecipeConfig.MaxSellPerRequest)) end end)
	end
	sellHint.Text = tr("อาหารที่ทำพลาดใช้ป้อนหมูไม่ได้ ขายทิ้งได้อย่างเดียว", "Failed dishes can't be fed to pigs. Sell them here.")
end

-- ------------------------------------------------------------ FEED page (ป้อนหมู)
local feedPage = pages.Feed
local pigList = scroller(feedPage, "Pigs", UDim2.new(0, 330, 1, 0))
do
	local l = Instance.new("UIListLayout"); l.Padding = UDim.new(0, 6); l.SortOrder = Enum.SortOrder.LayoutOrder; l.Parent = pigList
end
local dishPane = frame(feedPage, "Dishes", UDim2.new(1, -342, 1, 0), UDim2.fromOffset(342, 0), CREAM_T)
corner(dishPane, 14)
stroke(dishPane, WOOD, 2)
local feedTitle = label(dishPane, "Title", "", UDim2.new(1, -16, 0, 50), UDim2.fromOffset(8, 4), 16, WOOD_DARK)
local dishGrid = scroller(dishPane, "Grid", UDim2.new(1, -12, 1, -62), UDim2.fromOffset(6, 58))
do
	local g = Instance.new("UIGridLayout")
	g.CellSize = UDim2.fromOffset(92, 112)
	g.CellPadding = UDim2.fromOffset(6, 6)
	g.SortOrder = Enum.SortOrder.LayoutOrder
	g.Parent = dishGrid
end
local pigs: { any } = {}
local selectedPig: string? = nil

local function pigById(id: string?)
	for _, p in ipairs(pigs) do if p.Id == id then return p end end
	return nil
end

local refreshFeed
local function feed(dishId: string)
	local p = pigById(selectedPig)
	if p then p.Name = tostring(p.Name or "") end
	if not p then toast(tr("เลือกหมูก่อน", "Pick a pig first"), nil, RED) return end
	local ok, success, data = pcall(function() return Action:InvokeServer("Feed", p.Id, dishId) end)
	if ok and success then
		applyMaterials(data.Materials)
		if data.Favorite then
			local msg = tr("อาหารโปรด! +%d Bond  +%s เหรียญ", "FAVORITE! +%d Bond  +%s coins"):format(data.BondGained, fmt((data.Coins or 0) + (data.FirstBonus or 0)))
			toast(msg, COIN_ICON, GOLD)
			if data.FirstDiscovery then toast(tr("ค้นพบอาหารโปรดของสายพันธุ์นี้แล้ว!", "Favorite food discovered!"), matIcon(dishId), GOLD) end
		else
			toast(tr(("%s กินอร่อย! +%d Bond"):format(p.Name, data.BondGained), ("%s loved it! +%d Bond"):format(p.Name, data.BondGained)), matIcon(dishId), GREEN_B)
		end
		if data.BondGained == 0 then toast(tr("Bond ยังติดคูลดาวน์ (บัฟโตยังได้)", "Bond on cooldown (growth buff still applied)"), nil, WOOD) end
		if data.LevelUp then toast(tr(("ความสนิทเลเวล %d!"):format(data.BondLevel), ("Bond level %d!"):format(data.BondLevel)), nil, GOLD) end
	else
		toast(reasonText(if ok then data else nil), nil, RED)
	end
	refreshFeed(true)
end

refreshFeed = function(refetch: boolean?)
	if refetch or #pigs == 0 then
		local ok, success, data = pcall(function() return Action:InvokeServer("Pigs") end)
		if ok and success and type(data) == "table" then pigs = data.Pigs or {} end
	end
	for _, c in ipairs(pigList:GetChildren()) do if c:IsA("GuiObject") then c:Destroy() end end
	if not pigById(selectedPig) then selectedPig = nil end
	for _, p in ipairs(pigs) do
		if not p.Away and not selectedPig then selectedPig = p.Id end
	end
	for i, p in ipairs(pigs) do
		local row = Instance.new("TextButton")
		row.Name = p.Id
		row.Text = ""
		row.LayoutOrder = i
		row.Size = UDim2.new(1, -10, 0, 70)
		row.BackgroundColor3 = if p.Id == selectedPig then Color3.fromRGB(255, 232, 170) else WHITE
		row.AutoButtonColor = true
		row.Parent = pigList
		corner(row, 12)
		stroke(row, if p.Id == selectedPig then HONEY_B else TAN, 2)
		local nm = label(row, "Name", ("%s  [%s]"):format(tostring(p.Name), tostring(p.Rarity)), UDim2.new(1, -16, 0, 24), UDim2.fromOffset(10, 4), 16, WOOD_DARK)
		nm.TextXAlignment = Enum.TextXAlignment.Left
		local favText = if p.Favorite then matName(p.Favorite) else "???"
		local info = label(row, "Info", tr(("ความสนิท Lv%d (%d)  •  ของโปรด: %s"):format(p.BondLevel, p.BondXP, favText), ("Bond Lv%d (%d)  •  Fav: %s"):format(p.BondLevel, p.BondXP, favText)), UDim2.new(1, -16, 0, 20), UDim2.fromOffset(10, 28), 13, TEXT2, false)
		info.TextXAlignment = Enum.TextXAlignment.Left
		local buff = if p.Away then tr("ไม่อยู่ในฟาร์ม", "Away") elseif (p.BuffLeft or 0) > 0 then tr(("บัฟโต %s เหลือ %d:%02d"):format(if p.FavBuff then "+15%" else "+5%", p.BuffLeft // 60, p.BuffLeft % 60), ("Growth %s %d:%02d left"):format(if p.FavBuff then "+15%" else "+5%", p.BuffLeft // 60, p.BuffLeft % 60)) else ""
		local bl = label(row, "Buff", buff, UDim2.new(1, -16, 0, 18), UDim2.fromOffset(10, 48), 13, if p.FavBuff then HONEY_B else GREEN_B, false)
		bl.TextXAlignment = Enum.TextXAlignment.Left
		row.Activated:Connect(function()
			selectedPig = p.Id
			refreshFeed(false)
		end)
	end
	if #pigs == 0 then
		label(pigList, "Empty", tr("ยังไม่มีหมูในฟาร์ม", "No pigs on your farm"), UDim2.new(1, -10, 0, 60), nil, 16, TEXT2, false)
	end
	-- dish grid
	for _, c in ipairs(dishGrid:GetChildren()) do if c:IsA("GuiObject") then c:Destroy() end end
	local sp = pigById(selectedPig)
	if sp then sp.Name = tostring(sp.Name or "") end
	feedTitle.Text = if sp then tr(("เลือกอาหารให้ %s (กินซ้ำ = รีเซ็ตเวลาบัฟ ไม่ซ้อน)"):format(sp.Name), ("Pick a dish for %s (re-feeding resets the buff timer)"):format(sp.Name)) else tr("เลือกหมูทางซ้ายก่อน", "Pick a pig on the left")
	local shown = 0
	for i, id in ipairs(RecipeConfig.Order) do
		local n = have(id)
		if n > 0 then
			shown += 1
			local b = Instance.new("TextButton")
			b.Name = id
			b.Text = ""
			b.LayoutOrder = i
			b.BackgroundColor3 = WHITE
			b.AutoButtonColor = true
			b.Parent = dishGrid
			corner(b, 12)
			stroke(b, if sp and sp.Favorite == id then GOLD else TAN, if sp and sp.Favorite == id then 4 else 2)
			image(b, "Icon", matIcon(id), UDim2.fromOffset(66, 66), UDim2.new(0.5, -33, 0, 4))
			local nl = label(b, "Name", matName(id), UDim2.new(1, -6, 0, 26), UDim2.fromOffset(3, 70), 12, WOOD_DARK, false)
			nl.TextScaled = true
			local c = Instance.new("UITextSizeConstraint"); c.MaxTextSize = 13; c.Parent = nl
			label(b, "Qty", "x" .. n, UDim2.fromOffset(40, 18), UDim2.new(1, -42, 0, 2), 14, HONEY_B)
			b.Activated:Connect(function() feed(id) end)
		end
	end
	if shown == 0 then
		local e = label(dishGrid, "Empty", tr("ยังไม่มีอาหารที่ทำเสร็จ ไปทำอาหารที่แท็บ \"ทำอาหาร\" ก่อนนะ", "No cooked dishes yet. Cook some first!"), UDim2.new(1, -10, 0, 80), nil, 16, TEXT2, false)
		e.Size = UDim2.fromOffset(500, 80)
	end
end
refreshers.Feed = function() refreshFeed(true) end

-- ------------------------------------------------------------ MINIGAME
local mgFrame = frame(panel, "Minigame", UDim2.new(1, -28, 1, -76), UDim2.fromOffset(14, 66), CREAM_T)
mgFrame.Visible = false
mgFrame.ZIndex = 30
corner(mgFrame, 16)
stroke(mgFrame, WOOD, 3)
local gTop = frame(mgFrame, "Top", UDim2.new(1, -20, 0, 70), UDim2.fromOffset(10, 8))
local gIcon = image(gTop, "Dish", "", UDim2.fromOffset(64, 64), UDim2.fromOffset(0, 3))
local gStage = label(gTop, "Stage", "", UDim2.new(1, -250, 0, 34), UDim2.fromOffset(74, 0), 24, WOOD_DARK)
gStage.TextXAlignment = Enum.TextXAlignment.Left
local gHint = label(gTop, "Hint", "", UDim2.new(1, -250, 0, 26), UDim2.fromOffset(74, 36), 15, TEXT2, false)
gHint.TextXAlignment = Enum.TextXAlignment.Left
local giveUp = button(gTop, "GiveUp", "", UDim2.fromOffset(150, 44), UDim2.new(1, -150, 0, 12), RED_T, RED)
local timeBar = frame(mgFrame, "TimeBar", UDim2.new(1, -20, 0, 14), UDim2.fromOffset(10, 82), Color3.fromRGB(230, 214, 186))
corner(timeBar, 7)
local timeFill = frame(timeBar, "Fill", UDim2.fromScale(0, 1), nil, HONEY_T)
corner(timeFill, 7)
local arena = frame(mgFrame, "Arena", UDim2.new(1, -20, 1, -186), UDim2.fromOffset(10, 104))
local actionBtn = button(mgFrame, "Action", "", UDim2.fromOffset(300, 66), UDim2.new(0.5, -150, 1, -76), HONEY_T, HONEY_B)
actionBtn.Label.TextSize = 28
local feedback = label(mgFrame, "Feedback", "", UDim2.fromOffset(300, 40), UDim2.new(0.5, -150, 0, 110), 28, GREEN_B)
feedback.ZIndex = 40
do local s = Instance.new("UIStroke"); s.Color = WHITE; s.Thickness = 2; s.Parent = feedback end

-- result overlay
local result = frame(mgFrame, "Result", UDim2.fromScale(1, 1), nil, CREAM_T)
result.Visible = false
result.ZIndex = 50
corner(result, 16)
local rTitle = label(result, "Title", "", UDim2.new(1, -40, 0, 50), UDim2.fromOffset(20, 24), 34, GREEN_B)
rTitle.ZIndex = 51
local rIconHolder = frame(result, "IconHolder", UDim2.fromOffset(170, 170), UDim2.new(0.5, -85, 0, 84))
rIconHolder.ZIndex = 51
local rName = label(result, "Name", "", UDim2.new(1, -40, 0, 34), UDim2.fromOffset(20, 262), 24, WOOD_DARK)
rName.ZIndex = 51
local rScore = label(result, "Score", "", UDim2.new(1, -40, 0, 56), UDim2.fromOffset(20, 300), 17, TEXT2, false)
rScore.ZIndex = 51
local rOk = button(result, "Ok", "", UDim2.fromOffset(220, 56), UDim2.new(0.5, -110, 1, -76))
rOk.ZIndex = 52

local mg: any = nil -- running minigame state

local function flash(text: string, color: Color3)
	feedback.Text = text
	feedback.TextColor3 = color
	feedback.TextTransparency = 0
	local token = os.clock()
	feedback:SetAttribute("Token", token)
	task.delay(0.6, function()
		if feedback:GetAttribute("Token") == token then feedback.Text = "" end
	end)
end

local function clearArena()
	for _, c in ipairs(arena:GetChildren()) do c:Destroy() end
end

local function prefersKeyboard(): boolean
	local ok, pref = pcall(function() return (UserInputService :: any).PreferredInput end)
	if ok and pref ~= nil then return pref == Enum.PreferredInput.KeyboardAndMouse end
	return UserInputService.KeyboardEnabled and not UserInputService.TouchEnabled
end

local function setStageText(stage: number)
	local names = {
		{ "ด่าน 1/3: คุมไฟเตา", "Stage 1/3: Heat the stove", "กดหยุดตอนเข็มอยู่ในโซนเขียว", "Stop the needle inside the green zone" },
		{ "ด่าน 2/3: คนหม้อ", "Stage 2/3: Stir the pot", "แตะตอนวงแหวนหดมาทับวงหม้อพอดี", "Tap when the ring meets the pot" },
		{ "ด่าน 3/3: ใส่วัตถุดิบ", "Stage 3/3: Add ingredients", "แตะเฉพาะวัตถุดิบที่อยู่ในสูตร ของหลอกห้ามแตะ", "Tap only ingredients in the recipe" },
	}
	local n = names[stage]
	gStage.Text = tr(n[1], n[2])
	local key = if prefersKeyboard() and stage < 3 then tr("  (หรือกด Space)", "  (or press Space)") else ""
	gHint.Text = tr(n[3], n[4]) .. key
end

-- stage 1: heat needle
local function runHeat(plan)
	clearArena()
	local bar = frame(arena, "HeatBar", UDim2.new(0.8, 0, 0, 56), UDim2.new(0.1, 0, 0.3, 0), Color3.fromRGB(240, 120, 80))
	corner(bar, 14)
	stroke(bar, WOOD_DARK, 3)
	vgrad(bar, Color3.fromRGB(255, 196, 120), Color3.fromRGB(226, 92, 60))
	local zone = frame(bar, "Zone", UDim2.new(plan.ZoneWidth, 0, 1, 0), UDim2.new(plan.ZoneCenter - plan.ZoneWidth / 2, 0, 0, 0), GREEN_T)
	vgrad(zone, GREEN_T, GREEN_B)
	stroke(zone, WHITE, 2)
	local needle = frame(bar, "Needle", UDim2.new(0, 8, 1, 24), UDim2.new(0, 0, 0, -12), WOOD_DARK)
	needle.AnchorPoint = Vector2.new(0.5, 0)
	corner(needle, 4)
	local count = label(arena, "Count", "", UDim2.new(1, 0, 0, 40), UDim2.new(0, 0, 0.3, 70), 24, WOOD_DARK)
	local hits = 0
	local function upd()
		count.Text = tr(("ไฟพอดี %d/%d"):format(hits, plan.Required), ("Perfect heat %d/%d"):format(hits, plan.Required))
	end
	upd()
	mg.OnTap = function(t)
		if t - (mg.LastHeatTap or -1) < 0.2 then return end
		mg.LastHeatTap = t
		table.insert(mg.Report.Heat, t)
		local x = RecipeConfig.NeedleAt(t, plan.Period, plan.Phase)
		if math.abs(x - plan.ZoneCenter) <= plan.ZoneWidth / 2 then
			hits += 1
			flash(tr("ไฟพอดี!", "Perfect!"), GREEN_B)
		else
			flash(tr("พลาด!", "Miss!"), RED)
		end
		upd()
	end
	mg.OnFrame = function(t)
		needle.Position = UDim2.new(RecipeConfig.NeedleAt(t, plan.Period, plan.Phase), 0, 0, -12)
		-- Studio auto-play
		if mg.Auto == "perfect" and hits < plan.Required then
			local x = RecipeConfig.NeedleAt(t, plan.Period, plan.Phase)
			if math.abs(x - plan.ZoneCenter) < plan.ZoneWidth * 0.3 then mg.OnTap(t) end
		end
	end
	actionBtn.Label.Text = tr("หยุด!", "STOP!")
end

-- stage 2: stir rhythm
local function runStir(plan)
	clearArena()
	local center = frame(arena, "Center", UDim2.fromOffset(0, 0), UDim2.fromScale(0.5, 0.45))
	local potRing = frame(center, "Pot", UDim2.fromOffset(140, 140), UDim2.fromOffset(-70, -70), Color3.fromRGB(70, 72, 86))
	corner(potRing, 70)
	stroke(potRing, WOOD_DARK, 4)
	local soup = frame(potRing, "Soup", UDim2.fromOffset(110, 110), UDim2.fromOffset(15, 15), Color3.fromRGB(255, 176, 74))
	corner(soup, 55)
	local spoon = frame(soup, "Spoon", UDim2.fromOffset(10, 52), UDim2.fromOffset(50, 4), WOOD)
	corner(spoon, 5)
	local ring = frame(center, "Ring", UDim2.fromOffset(140, 140), UDim2.fromOffset(-70, -70))
	corner(ring, 200)
	local rs = stroke(ring, GOLD, 6)
	ring.Visible = false
	local count = label(arena, "Count", "", UDim2.new(1, 0, 0, 36), UDim2.new(0, 0, 0.45, 96), 22, WOOD_DARK)
	local used: { [number]: boolean } = {}
	local hits = 0
	local function upd() count.Text = tr(("คนถูกจังหวะ %d/%d"):format(hits, #plan.Beats), ("On beat %d/%d"):format(hits, #plan.Beats)) end
	upd()
	local LEAD = 0.8
	mg.OnTap = function(t)
		table.insert(mg.Report.Stir, t)
		local best, bestD = nil, math.huge
		for i, b in ipairs(plan.Beats) do
			local d = math.abs(t - b)
			if not used[i] and d <= plan.Tolerance and d < bestD then best, bestD = i, d end
		end
		if best then
			used[best] = true
			hits += 1
			flash(if bestD < plan.Tolerance * 0.45 then tr("เยี่ยม!", "Great!") else tr("ดี!", "Good!"), GREEN_B)
			spoon.Rotation += 45
		else
			flash(tr("ผิดจังหวะ", "Off beat"), RED)
		end
		upd()
	end
	mg.OnFrame = function(t)
		-- วงแหวนของจังหวะถัดไปที่ยังไม่กด
		local nextBeat = nil
		for i, b in ipairs(plan.Beats) do
			if not used[i] and t <= b + plan.Tolerance then nextBeat = b; break end
		end
		if nextBeat and t >= nextBeat - LEAD then
			ring.Visible = true
			local k = math.clamp((nextBeat - t) / LEAD, 0, 1)
			local size = 140 + 160 * k
			ring.Size = UDim2.fromOffset(size, size)
			ring.Position = UDim2.fromOffset(-size / 2, -size / 2)
			rs.Color = if math.abs(nextBeat - t) <= plan.Tolerance then GREEN_B else GOLD
			if mg.Auto == "perfect" and math.abs(nextBeat - t) < 0.03 then mg.OnTap(t) end
		else
			ring.Visible = false
		end
		soup.Rotation = t * 60
	end
	actionBtn.Label.Text = tr("คน!", "STIR!")
end

-- stage 3: catch ingredients
local function runCatch(plan, recipe)
	clearArena()
	local hint = frame(arena, "Need", UDim2.new(1, 0, 0, 48))
	local hl = Instance.new("UIListLayout")
	hl.FillDirection = Enum.FillDirection.Horizontal
	hl.HorizontalAlignment = Enum.HorizontalAlignment.Center
	hl.Padding = UDim.new(0, 8)
	hl.Parent = hint
	local lbl = label(hint, "A", tr("ใส่:", "Add:"), UDim2.fromOffset(60, 44), nil, 20, WOOD_DARK)
	lbl.LayoutOrder = 0
	local ids = {}
	for id in pairs(recipe.Ingredients) do table.insert(ids, id) end
	table.sort(ids)
	for i, id in ipairs(ids) do
		local ic = image(hint, id, matIcon(id), UDim2.fromOffset(44, 44))
		ic.LayoutOrder = i
	end
	local lanes = frame(arena, "Lanes", UDim2.new(1, 0, 1, -56), UDim2.fromOffset(0, 54))
	local pot = frame(lanes, "Pot", UDim2.fromOffset(110, 70), UDim2.new(0.5, -55, 1, -72), Color3.fromRGB(70, 72, 86))
	corner(pot, 18)
	stroke(pot, WOOD_DARK, 3)
	local buttons: { [number]: ImageButton } = {}
	local got = 0
	local total = 0
	for _, it in ipairs(plan.Items) do if it.Good then total += 1 end end
	local count = label(arena, "Count", "", UDim2.fromOffset(200, 30), UDim2.new(1, -206, 0, 50), 18, WOOD_DARK)
	local function upd() count.Text = tr(("ใส่แล้ว %d/%d"):format(got, total), ("Added %d/%d"):format(got, total)) end
	upd()
	mg.OnTap = nil
	mg.OnFrame = function(t)
		for i, it in ipairs(plan.Items) do
			local alive = t >= it.T and t <= it.T + plan.Window
			local b = buttons[i]
			if alive and not b and not mg.CatchDone[i] then
				b = Instance.new("ImageButton")
				b.Name = "Item" .. i
				b.BackgroundColor3 = WHITE
				b.BackgroundTransparency = 0.15
				b.Image = matIcon(it.Id)
				b.ScaleType = Enum.ScaleType.Fit
				b.Size = UDim2.fromOffset(78, 78)
				b.Parent = lanes
				corner(b, 39)
				stroke(b, TAN, 3)
				buttons[i] = b
				b.Activated:Connect(function()
					if mg.CatchDone[i] then return end
					local tt = os.clock() - mg.StageStart
					mg.CatchDone[i] = true
					table.insert(mg.Report.Catch, { i, tt })
					if it.Good then
						got += 1
						flash(tr("ลงหม้อ!", "In the pot!"), GREEN_B)
						TweenService:Create(b, TweenInfo.new(0.25), { Position = pot.Position, Size = UDim2.fromOffset(20, 20), ImageTransparency = 1 }):Play()
						task.delay(0.26, function() b:Destroy() end)
					else
						flash(tr("ไม่ใช่ของในสูตร!", "Not in the recipe!"), RED)
						b:Destroy()
					end
					upd()
				end)
			end
			if b and b.Parent and not mg.CatchDone[i] then
				if not alive then
					b:Destroy()
				else
					local k = (t - it.T) / plan.Window
					local laneY = 0.08 + (it.Lane - 1) * 0.22
					b.Position = UDim2.new(1.02 - 1.12 * k, -39, laneY, 0)
					if mg.Auto == "perfect" and it.Good and k > 0.3 then b:SetAttribute("AutoTap", true); mg.CatchDone[i] = true; table.insert(mg.Report.Catch, { i, t }); got += 1; upd(); b:Destroy() end
				end
			end
		end
	end
	actionBtn.Label.Text = ""
end

local finishCook

local function startMinigame(sessionId: string, recipe, plan)
	mg = { SessionId = sessionId, Recipe = recipe, Plan = plan, Report = { Heat = {}, Stir = {}, Catch = {} }, CatchDone = {} }
	if RunService:IsStudio() then
		local a = player:GetAttribute("StudioKitchenAuto")
		if type(a) == "string" and a ~= "" then mg.Auto = a end
	end
	mgFrame.Visible = true
	result.Visible = false
	body.Visible = false
	closeBtn.Visible = false
	gIcon.Image = recipe.Icon
	giveUp.Label.Text = tr("ยอมแพ้", "Give up")
	clearArena()
	gStage.Text = if isEn() then recipe.Name else recipe.TH
	gHint.Text = tr("เตรียมตัว...", "Get ready...")
	actionBtn.Visible = false
	timeFill.Size = UDim2.fromScale(0, 1)
	local lead = plan.Lead or MG.StartLead
	task.wait(lead)
	if not mg or mg.SessionId ~= sessionId then return end
	local stages = {
		{ Run = function() runHeat(plan.Heat) end, Dur = plan.Heat.Duration, Tap = true },
		{ Run = function() runStir(plan.Stir) end, Dur = plan.Stir.Duration, Tap = true },
		{ Run = function() runCatch(plan.Catch, recipe) end, Dur = plan.Catch.Duration, Tap = false },
	}
	local cookStart = os.clock()
	local total = plan.CookTime
	for si, st in ipairs(stages) do
		if not mg or mg.SessionId ~= sessionId then return end
		setStageText(si)
		mg.Stage = si
		mg.StageStart = os.clock()
		mg.OnTap, mg.OnFrame = nil, nil
		st.Run()
		actionBtn.Visible = st.Tap
		while mg and mg.SessionId == sessionId do
			local t = os.clock() - mg.StageStart
			if t >= st.Dur then break end
			if mg.OnFrame then mg.OnFrame(t) end
			timeFill.Size = UDim2.fromScale(math.clamp((os.clock() - cookStart) / total, 0, 1), 1)
			RunService.RenderStepped:Wait()
		end
	end
	if mg and mg.SessionId == sessionId then
		actionBtn.Visible = false
		mg.OnTap, mg.OnFrame = nil, nil
		finishCook()
	end
end

local function tapAction()
	if mg and mg.OnTap and mg.StageStart then
		mg.OnTap(os.clock() - mg.StageStart)
	end
end
actionBtn.Activated:Connect(tapAction)
UserInputService.InputBegan:Connect(function(input, processed)
	if processed then return end
	if input.KeyCode == Enum.KeyCode.Space and mgFrame.Visible and mg then tapAction() end
end)

local function showResult(data)
	result.Visible = true
	for _, c in ipairs(rIconHolder:GetChildren()) do c:Destroy() end
	local passed = data and data.Passed
	local itemId = data and data.ItemId or ""
	rTitle.Text = if passed then tr("ทำสำเร็จ!", "Success!") else tr("ทำพลาด...", "Oops, it failed...")
	rTitle.TextColor3 = if passed then GREEN_B else RED
	local spec = MaterialRegistry[itemId]
	iconOrText(rIconHolder, "Icon", spec and spec.Icon or "", tr("อาหารเสีย", "FAILED"), UDim2.fromScale(1, 1)).ZIndex = 52
	rName.Text = if spec then (if isEn() then spec.Name else spec.TH) else ""
	if data and data.Stages then
		rScore.Text = tr(("คะแนน %d%%   (เตา %d • คน %d • ใส่ของ %d)"):format(data.Score, data.Stages.Heat, data.Stages.Stir, data.Stages.Catch),
			("Score %d%%   (Heat %d • Stir %d • Add %d)"):format(data.Score, data.Stages.Heat, data.Stages.Stir, data.Stages.Catch))
	else
		rScore.Text = ""
	end
	if not passed then
		rScore.Text ..= "\n" .. tr("วัตถุดิบหายไป ได้อาหารเสียไว้ขายทิ้งที่แท็บ \"ขายอาหารเสีย\"", "Ingredients lost. Sell the failed dish in the Sell tab.")
	else
		rScore.Text ..= "\n" .. tr("อาหารเข้ากระเป๋าแล้ว ใช้ป้อนหมูได้ที่แท็บ \"ป้อนหมู\"", "The dish is in your bag. Feed it in the Feed tab.")
	end
	rOk.Label.Text = tr("ตกลง", "OK")
end

local function endMinigame()
	mg = nil
	mgFrame.Visible = false
	body.Visible = true
	closeBtn.Visible = true
	clearArena()
	if refreshers[currentTab] then refreshers[currentTab]() end
end

finishCook = function()
	local m = mg
	if not m then return end
	gStage.Text = tr("กำลังเสิร์ฟ...", "Plating...")
	local ok, success, data = pcall(function() return Action:InvokeServer("FinishCook", m.SessionId, m.Report) end)
	if ok and success and type(data) == "table" then
		applyMaterials(data.Materials)
		showResult(data)
	else
		toast(reasonText(if ok then data else nil), nil, RED)
		endMinigame()
	end
end

rOk.Activated:Connect(endMinigame)
giveUp.Activated:Connect(function()
	local m = mg
	if not m then return end
	mg = nil
	local ok, success, data = pcall(function() return Action:InvokeServer("Cancel", m.SessionId) end)
	if ok and success and type(data) == "table" then
		applyMaterials(data.Materials)
		mg = { SessionId = "done" }
		showResult(data)
	else
		endMinigame()
	end
end)

local function startCook(recipeId: string)
	local r = RecipeConfig.Recipes[recipeId]
	if not r then return end
	setButtonEnabled(startBtn, false)
	local ok, success, data = pcall(function() return Action:InvokeServer("StartCook", recipeId) end)
	if ok and success and type(data) == "table" then
		applyMaterials(data.Materials)
		task.spawn(startMinigame, data.SessionId, r, data.Plan)
	else
		toast(reasonText(if ok then data else nil), nil, RED)
		refreshDetail()
	end
end
startBtn.Activated:Connect(function()
	if startBtn.Active then startCook(selectedRecipe) end
end)

-- ------------------------------------------------------------ open / close
local function openKitchen(tab: string?)
	if mg and result.Visible then endMinigame() end -- ผลการทำอาหารค้างจากรอบก่อน
	relabel()
	fetchState()
	refreshCoins()
	buildRecipeGrid()
	window.Visible = true
	showTab(tab or currentTab)
end
local function closeKitchen()
	if mg then return end -- ระหว่างมินิเกมต้องกด "ยอมแพ้"
	window.Visible = false
end
closeBtn.Activated:Connect(closeKitchen)

local function ownsKitchen(prompt: ProximityPrompt): boolean
	local node: Instance? = prompt
	while node and node ~= Workspace do
		local owner = node:GetAttribute("OwnerUserId")
		if owner ~= nil then return owner == player.UserId end
		node = node.Parent
	end
	return false
end

ProximityPromptService.PromptTriggered:Connect(function(prompt, who)
	if who ~= player or prompt.Name ~= "KitchenCookPrompt" then return end
	if not ownsKitchen(prompt) then
		toast(tr("นี่คือครัวของเจ้าของฟาร์ม ใช้ครัวในฟาร์มตัวเองนะ", "This kitchen belongs to the farm owner"), nil, RED)
		return
	end
	openKitchen()
end)

-- ------------------------------------------------------------ feeding VFX (ทุกคนเห็น)
local pigModelCache: { [string]: Model } = {}
local function findPigModel(pigId: string): Model?
	local cached = pigModelCache[pigId]
	if cached and cached.Parent then return cached end
	for _, m in ipairs(Workspace:GetDescendants()) do
		if m:IsA("Model") and m:GetAttribute("PigId") == pigId then
			pigModelCache[pigId] = m
			return m
		end
	end
	return nil
end

Event.OnClientEvent:Connect(function(kind, data)
	if kind ~= "Fed" or type(data) ~= "table" then return end
	local model = findPigModel(data.PigId)
	local adornee = model and (model.PrimaryPart or model:FindFirstChildWhichIsA("BasePart", true))
	if not adornee then return end
	local bb = Instance.new("BillboardGui")
	bb.Name = "FedFX"
	bb.Size = UDim2.fromOffset(220, 120)
	bb.StudsOffsetWorldSpace = Vector3.new(0, 5, 0)
	bb.AlwaysOnTop = true
	bb.LightInfluence = 0
	bb.MaxDistance = 120
	bb.Adornee = adornee
	bb.Parent = gui
	local txt = label(bb, "Text", if data.Favorite then "FAVORITE!" else tr("อร่อย!", "Yummy!"), UDim2.new(1, 0, 0, 44), UDim2.fromOffset(0, 40), if data.Favorite then 34 else 26, if data.Favorite then GOLD else GREEN_B)
	local s = Instance.new("UIStroke"); s.Color = WOOD_DARK; s.Thickness = 3; s.Parent = txt
	local dish = image(bb, "Dish", matIcon(data.DishId), UDim2.fromOffset(44, 44), UDim2.new(0.5, -22, 0, 0))
	if data.Favorite and (data.Coins or 0) > 0 then
		for i = 1, 8 do
			local c = image(bb, "Coin", COIN_ICON, UDim2.fromOffset(26, 26), UDim2.new(0.5, -13, 0, 50))
			local ang = (i / 8) * math.pi * 2
			TweenService:Create(c, TweenInfo.new(0.7, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
				Position = UDim2.new(0.5, -13 + math.cos(ang) * 90, 0, 50 + math.sin(ang) * 50), ImageTransparency = 1,
			}):Play()
		end
	end
	local snd = Instance.new("Sound")
	snd.SoundId = "rbxassetid://9118666839"
	snd.Volume = 0.6
	snd.PlaybackSpeed = if data.Favorite then 1.25 else 1.6
	snd.RollOffMaxDistance = 80
	snd.Parent = adornee
	snd:Play()
	TweenService:Create(bb, TweenInfo.new(1.6), { StudsOffsetWorldSpace = Vector3.new(0, 8, 0) }):Play()
	task.delay(1.2, function()
		TweenService:Create(txt, TweenInfo.new(0.4), { TextTransparency = 1 }):Play()
		TweenService:Create(dish, TweenInfo.new(0.4), { ImageTransparency = 1 }):Play()
	end)
	task.delay(1.7, function() bb:Destroy(); snd:Destroy() end)
end)

-- ------------------------------------------------------------ Studio test hook
player:GetAttributeChangedSignal("StudioKitchenTest"):Connect(function()
	if not RunService:IsStudio() then return end
	local v = player:GetAttribute("StudioKitchenTest")
	if type(v) ~= "string" or v == "" then return end
	player:SetAttribute("StudioKitchenTest", nil)
	if v == "OPEN" then
		openKitchen("Cook")
	elseif v == "CLOSE" then
		closeKitchen()
	elseif v:sub(1, 4) == "TAB:" then
		openKitchen(v:sub(5))
	elseif v:sub(1, 5) == "COOK:" then
		if not window.Visible then openKitchen("Cook") end
		selectedRecipe = v:sub(6)
		refreshDetail()
		startCook(selectedRecipe)
	end
end)

relabel()
