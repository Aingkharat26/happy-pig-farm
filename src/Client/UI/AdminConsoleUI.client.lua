--[[
    ============================================================
    ADMIN CONSOLE UI — "ADMIN CONTROL PANEL" (redesign 2026-12-13)
    ============================================================
    - หน้าตาตาม AdminConsole/Mockup_Blank.png (กรอบไม้ + ริบบิ้นทอง + แถบเมนูซ้าย 6 แท็บ)
    - เปิดด้วย F2 หรือพิมพ์ /admin (Remotes.OpenAdminPanel) — เฉพาะผู้เล่นที่มี attribute IsGameAdmin
    - ทุกคำสั่งส่งผ่าน Remotes.AdminPanelAction (RewardsAndAdminService ตรวจสิทธิ์ isAdmin ฝั่ง server)
    - ปุ่มที่ยังไม่มีระบบหลังบ้าน = สีเทา + tooltip "ยังไม่มีระบบ"
    - หน้าเก่า (RewardsAndAdminUI.AdminModal) ถูกปิดด้วย USE_LEGACY_ADMIN_PANEL = false
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local BreedRegistry = require(Shared.Config.PigBreedRegistry)
local ItemRegistry = require(Shared.Config.ItemRegistry)

-- [AdminAutoItemList 2026-12-13] item lists are built from ItemRegistry at runtime:
-- every entry shows up automatically, except Legacy / Removed / Hidden = true (e.g. I001, I005).
-- ForSale=false alone still shows (reward-only items such as I013).
local ITEM_CATEGORY_ORDER: { [string]: number } = { Food = 1, Consumable = 2, Boost = 3, Bundle = 4, Prank = 5 }
local function isAdminItem(it: any): boolean
	return type(it) == "table" and it.Legacy ~= true and it.Removed ~= true and it.Hidden ~= true
end
local function adminItemIds(filter: ((any) -> boolean)?): { string }
	local ids = {}
	for id, it in pairs(ItemRegistry) do
		if type(id) == "string" and isAdminItem(it) and (filter == nil or filter(it)) then
			table.insert(ids, id)
		end
	end
	table.sort(ids, function(a, b)
		local ca = ITEM_CATEGORY_ORDER[tostring(ItemRegistry[a].Category)] or 99
		local cb = ITEM_CATEGORY_ORDER[tostring(ItemRegistry[b].Category)] or 99
		if ca ~= cb then
			return ca < cb
		end
		return a < b
	end)
	return ids
end

local rAdmin = Remotes:WaitForChild("AdminPanelAction", 15) :: RemoteFunction?
local rOpenAdmin = Remotes:WaitForChild("OpenAdminPanel", 15) :: RemoteEvent?

-- ปุ่ม JOIN (เข้าเซิร์ฟเวอร์ของผู้เล่น) — เปิดเมื่อ RewardsAndAdminService มี action "JoinPlayerServer"
local HAS_JOIN_ACTION = true

local ICON = {
	AdminBadge = "rbxassetid://114779219306872",
	Broadcast = "rbxassetid://136701058836668",
	CandyCane = "rbxassetid://105120959074194",
	Close = "rbxassetid://94163186664648",
	Coin = "rbxassetid://127907623685244",
	Fountain = "rbxassetid://90543279697341",
	Gem = "rbxassetid://125519451656831",
	Reboot = "rbxassetid://70861554032354",
	SaveData = "rbxassetid://71008235074715",
	Search = "rbxassetid://75519714912867",
	ServerSpeed = "rbxassetid://130392752008886",
	Sleigh = "rbxassetid://97131777793278",
	XmasTree = "rbxassetid://134751965091803",
	TabPlayers = "rbxassetid://130709020674917",
	TabPigSpawner = "rbxassetid://123061017597858",
	TabEconomy = "rbxassetid://97066258744354",
	TabEvents = "rbxassetid://109631644281686",
	TabServer = "rbxassetid://80652746248510",
	TabLogs = "rbxassetid://110066321460776",
	PigMascot = "rbxassetid://72375409549900",
}

local NO_SYSTEM = "ยังไม่มีระบบ"

local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end

local COL = {
	PanelTop = rgb(122, 76, 40),
	PanelBot = rgb(88, 52, 26),
	Plank = rgb(60, 34, 16),
	GoldLight = rgb(255, 226, 140),
	Gold = rgb(255, 204, 92),
	GoldDeep = rgb(196, 128, 40),
	Outline = rgb(48, 24, 8),
	CardTop = rgb(104, 64, 34),
	CardBot = rgb(84, 50, 24),
	CardStroke = rgb(156, 108, 58),
	SubCard = rgb(74, 44, 22),
	Field = rgb(56, 32, 14),
	FieldStroke = rgb(138, 94, 52),
	Cream = rgb(255, 240, 214),
	Muted = rgb(190, 160, 124),
	Green = rgb(62, 170, 66),
	GreenDark = rgb(40, 132, 52),
	Orange = rgb(236, 128, 36),
	Red = rgb(212, 58, 46),
	DarkRed = rgb(168, 36, 34),
	Yellow = rgb(240, 192, 46),
	Blue = rgb(44, 130, 218),
	Wood = rgb(140, 92, 50),
	WoodDark = rgb(104, 66, 34),
	Disabled = rgb(122, 108, 94),
	TabIdleTop = rgb(132, 86, 46),
	TabIdleBot = rgb(104, 64, 32),
	TabActTop = rgb(236, 176, 76),
	TabActBot = rgb(184, 118, 42),
}

local RARITY_ORDER = { "Common", "Uncommon", "Rare", "Epic", "Legendary", "Secret", "Special", "Limited" }
local RARITY_COLORS: { [string]: Color3 } = {
	Common = rgb(170, 178, 192),
	Uncommon = rgb(92, 204, 118),
	Rare = rgb(72, 166, 255),
	Epic = rgb(186, 102, 255),
	Legendary = rgb(255, 186, 52),
	Special = rgb(48, 214, 214),
	Secret = rgb(255, 86, 132),
	Limited = rgb(255, 128, 62),
}
local RARITY_RANK: { [string]: number } = {}
for i, r in ipairs(RARITY_ORDER) do
	RARITY_RANK[r] = i
end

local PANEL_W, PANEL_H = 1240, 664

-- ============================================================
-- SMALL UI HELPERS
-- ============================================================
local function make(className: string, props: { [string]: any }, parent: Instance?): any
	local inst = Instance.new(className)
	for k, v in pairs(props) do
		(inst :: any)[k] = v
	end
	if parent then
		inst.Parent = parent
	end
	return inst
end

local function corner(inst: Instance, r: number)
	make("UICorner", { CornerRadius = UDim.new(0, r) }, inst)
end

local function stroke(inst: Instance, col: Color3, th: number): UIStroke
	return make("UIStroke", { Color = col, Thickness = th, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, inst)
end

local function textStroke(inst: Instance, col: Color3?, th: number?)
	make("UIStroke", { Color = col or COL.Outline, Thickness = th or 1.5, ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual }, inst)
end

local function grad(inst: Instance, c0: Color3, c1: Color3, rot: number?): UIGradient
	return make("UIGradient", { Color = ColorSequence.new(c0, c1), Rotation = rot or 90 }, inst)
end

local function label(parent: Instance, text: string, x: number, y: number, w: number, h: number, size: number?, color: Color3?, font: Enum.Font?, align: Enum.TextXAlignment?): TextLabel
	return make("TextLabel", {
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(w, h),
		Text = text,
		TextSize = size or 18,
		TextColor3 = color or COL.Cream,
		Font = font or Enum.Font.GothamBold,
		TextXAlignment = align or Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
	}, parent)
end

local function icon(parent: Instance, id: string, x: number, y: number, s: number): ImageLabel
	return make("ImageLabel", {
		BackgroundTransparency = 1,
		Image = id,
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(s, s),
		ScaleType = Enum.ScaleType.Fit,
	}, parent)
end

local function card(parent: Instance, title: string?, x: number, y: number, w: number, h: number): Frame
	local c = make("Frame", {
		BackgroundColor3 = Color3.new(1, 1, 1),
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(w, h),
		BorderSizePixel = 0,
	}, parent)
	corner(c, 12)
	grad(c, COL.CardTop, COL.CardBot, 90)
	stroke(c, COL.CardStroke, 2)
	if title then
		local t = label(c, title, 16, 6, w - 32, 30, 24, COL.Gold, Enum.Font.FredokaOne)
		t.Name = "Title"
		textStroke(t, COL.Outline, 2)
	end
	return c
end

local function subCard(parent: Instance, x: number, y: number, w: number, h: number): Frame
	local c = make("Frame", {
		BackgroundColor3 = COL.SubCard,
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(w, h),
		BorderSizePixel = 0,
	}, parent)
	corner(c, 10)
	stroke(c, COL.CardStroke, 1.5)
	return c
end

local function field(parent: Instance, placeholder: string, x: number, y: number, w: number, h: number, rightPad: number?): (TextBox, Frame)
	local f = make("Frame", {
		BackgroundColor3 = COL.Field,
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(w, h),
		BorderSizePixel = 0,
	}, parent)
	corner(f, 8)
	stroke(f, COL.FieldStroke, 2)
	local tb = make("TextBox", {
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(12, 0),
		Size = UDim2.new(1, -(24 + (rightPad or 0)), 1, 0),
		Text = "",
		PlaceholderText = placeholder,
		PlaceholderColor3 = COL.Muted,
		TextColor3 = COL.Cream,
		Font = Enum.Font.GothamMedium,
		TextSize = 17,
		ClearTextOnFocus = false,
		TextXAlignment = Enum.TextXAlignment.Left,
		ClipsDescendants = true,
	}, f)
	return tb, f
end

-- ============================================================
-- ROOT
-- ============================================================
local screen = make("ScreenGui", {
	Name = "AdminConsoleUI",
	ResetOnSpawn = false,
	IgnoreGuiInset = true,
	ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	DisplayOrder = 60, -- above ChristmasEventUI (50)
	Enabled = false,
}, playerGui)

local backdrop = make("TextButton", {
	Name = "Backdrop",
	Text = "",
	AutoButtonColor = false,
	BackgroundColor3 = rgb(10, 6, 2),
	BackgroundTransparency = 0.45,
	Size = UDim2.fromScale(1, 1),
	BorderSizePixel = 0,
}, screen)

local canvas = make("Frame", {
	Name = "Canvas",
	AnchorPoint = Vector2.new(0.5, 0.5),
	Position = UDim2.fromScale(0.5, 0.5),
	Size = UDim2.fromOffset(1280, 720),
	BackgroundTransparency = 1,
}, screen)
local fitScale = make("UIScale", {}, canvas)

local function refit()
	local cam = Workspace.CurrentCamera
	local vp = if cam then cam.ViewportSize else Vector2.new(1280, 720)
	-- [MobileLayout 2026-12-14] keep the console below the Roblox top bar (inset) on every device
	local inset = game:GetService("GuiService"):GetGuiInset().Y
	fitScale.Scale = math.max(0.2, math.min(vp.X * 0.97 / 1280, (vp.Y - inset) * 0.97 / 720))
	canvas.Position = UDim2.new(0.5, 0, 0.5, math.floor(inset / 2))
end
refit()
local function hookCamera()
	local cam = Workspace.CurrentCamera
	if cam then
		cam:GetPropertyChangedSignal("ViewportSize"):Connect(refit)
	end
	refit()
end
Workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(hookCamera)
hookCamera()

local panel = make("Frame", {
	Name = "AdminPanel",
	Position = UDim2.fromOffset(20, 48),
	Size = UDim2.fromOffset(PANEL_W, PANEL_H),
	BackgroundColor3 = Color3.new(1, 1, 1),
	BorderSizePixel = 0,
	Active = true,
}, canvas)
corner(panel, 22)
grad(panel, COL.PanelTop, COL.PanelBot, 90)
local popScale = make("UIScale", {}, panel)
do
	local outer = stroke(panel, COL.Gold, 6)
	make("UIGradient", {
		Rotation = 90,
		Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, COL.GoldLight),
			ColorSequenceKeypoint.new(0.5, COL.GoldDeep),
			ColorSequenceKeypoint.new(1, COL.Gold),
		}),
	}, outer)
	-- plank lines (wood texture)
	for i = 1, 13 do
		make("Frame", {
			Name = "Plank",
			BackgroundColor3 = COL.Plank,
			BackgroundTransparency = 0.78,
			BorderSizePixel = 0,
			Position = UDim2.fromOffset(10, 48 * i),
			Size = UDim2.new(1, -20, 0, 2),
		}, panel)
	end
	-- inner bevel
	local bevel = make("Frame", {
		Name = "Bevel",
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(9, 9),
		Size = UDim2.new(1, -18, 1, -18),
	}, panel)
	corner(bevel, 16)
	stroke(bevel, COL.Outline, 2).Transparency = 0.3
	-- gold rivets
	for _, p in ipairs({ { 0, 0 }, { 1, 0 }, { 0, 1 }, { 1, 1 } }) do
		local r = make("Frame", {
			Name = "Rivet",
			AnchorPoint = Vector2.new(p[1], p[2]),
			Position = UDim2.new(p[1], if p[1] == 0 then 14 else -14, p[2], if p[2] == 0 then 14 else -14),
			Size = UDim2.fromOffset(20, 20),
			BackgroundColor3 = Color3.new(1, 1, 1),
			BorderSizePixel = 0,
			ZIndex = 3,
		}, panel)
		corner(r, 10)
		grad(r, COL.GoldLight, COL.GoldDeep, 45)
		stroke(r, COL.Outline, 2)
	end
end

local function designScale(): number
	local s = panel.AbsoluteSize.X / PANEL_W
	return if s > 0 then s else 1
end

local function relPos(gui: GuiObject): (Vector2, Vector2)
	local s = designScale()
	return (gui.AbsolutePosition - panel.AbsolutePosition) / s, gui.AbsoluteSize / s
end

-- ============================================================
-- TOAST + TOOLTIP + DROPDOWN LAYER
-- ============================================================
local toastFrame = make("Frame", {
	Name = "Toast",
	AnchorPoint = Vector2.new(0.5, 0),
	Position = UDim2.new(0.5, 0, 0, 72),
	Size = UDim2.fromOffset(560, 34),
	BackgroundColor3 = rgb(40, 22, 8),
	BackgroundTransparency = 0.05,
	BorderSizePixel = 0,
	Visible = false,
	ZIndex = 90,
}, panel)
corner(toastFrame, 17)
local toastStroke = stroke(toastFrame, COL.Green, 2)
local toastLbl = label(toastFrame, "", 14, 0, 532, 34, 16, COL.Cream, Enum.Font.GothamBold, Enum.TextXAlignment.Center)
toastLbl.ZIndex = 91

local toastSeq = 0
local function toast(msg: string, ok: boolean?)
	toastSeq += 1
	local my = toastSeq
	toastStroke.Color = if ok == false then COL.Red elseif ok == true then COL.Green else COL.Gold
	toastLbl.Text = msg
	toastFrame.Visible = true
	toastFrame.Position = UDim2.new(0.5, 0, 0, 64)
	TweenService:Create(toastFrame, TweenInfo.new(0.2, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
		Position = UDim2.new(0.5, 0, 0, 72),
	}):Play()
	task.delay(4, function()
		if toastSeq == my then
			toastFrame.Visible = false
		end
	end)
end

local tipFrame = make("Frame", {
	Name = "Tooltip",
	Size = UDim2.fromOffset(240, 30),
	AutomaticSize = Enum.AutomaticSize.X,
	BackgroundColor3 = rgb(30, 16, 6),
	BorderSizePixel = 0,
	Visible = false,
	ZIndex = 120,
}, panel)
corner(tipFrame, 8)
stroke(tipFrame, COL.Gold, 1.5)
make("UIPadding", { PaddingLeft = UDim.new(0, 10), PaddingRight = UDim.new(0, 10) }, tipFrame)
local tipLbl = make("TextLabel", {
	BackgroundTransparency = 1,
	Size = UDim2.fromScale(0, 1),
	AutomaticSize = Enum.AutomaticSize.X,
	Font = Enum.Font.GothamBold,
	TextSize = 15,
	TextColor3 = COL.Cream,
	Text = "",
	ZIndex = 121,
}, tipFrame)

local function showTip(gui: GuiObject, text: string)
	local pos, size = relPos(gui)
	tipLbl.Text = "⛔ " .. text
	tipFrame.Position = UDim2.fromOffset(math.clamp(pos.X, 8, PANEL_W - 260), math.max(4, pos.Y - 36))
	tipFrame.Visible = true
	_ = size
end
local function hideTip()
	tipFrame.Visible = false
end

local ddLayer = make("TextButton", {
	Name = "DropdownLayer",
	Text = "",
	AutoButtonColor = false,
	BackgroundTransparency = 1,
	Size = UDim2.fromScale(1, 1),
	Visible = false,
	ZIndex = 100,
}, panel)
local ddList = make("ScrollingFrame", {
	Name = "List",
	BackgroundColor3 = rgb(62, 36, 16),
	BorderSizePixel = 0,
	ScrollBarThickness = 6,
	ScrollBarImageColor3 = COL.Gold,
	CanvasSize = UDim2.new(),
	AutomaticCanvasSize = Enum.AutomaticSize.Y,
	ZIndex = 101,
}, ddLayer)
corner(ddList, 8)
stroke(ddList, COL.Gold, 2)
make("UIListLayout", { Padding = UDim.new(0, 2), SortOrder = Enum.SortOrder.LayoutOrder }, ddList)
make("UIPadding", {
	PaddingTop = UDim.new(0, 4),
	PaddingBottom = UDim.new(0, 4),
	PaddingLeft = UDim.new(0, 4),
	PaddingRight = UDim.new(0, 8),
}, ddList)

local function closeDropdown()
	ddLayer.Visible = false
end
ddLayer.Activated:Connect(closeDropdown)

type DDOption = { text: string, value: any, color: Color3?, image: string? }

local function openDropdown(anchor: GuiObject, options: { DDOption }, onPick: (any, DDOption) -> (), minWidth: number?)
	for _, ch in ipairs(ddList:GetChildren()) do
		if ch:IsA("GuiObject") then
			ch:Destroy()
		end
	end
	local pos, size = relPos(anchor)
	local w = math.max(size.X, minWidth or 0)
	local rows = math.min(#options, 8)
	local h = math.max(1, rows) * 34 + 8
	local y = pos.Y + size.Y + 4
	if y + h > PANEL_H - 8 then
		y = pos.Y - h - 4
	end
	ddList.Position = UDim2.fromOffset(math.min(pos.X, PANEL_W - w - 8), y)
	ddList.Size = UDim2.fromOffset(w, h)
	ddList.CanvasPosition = Vector2.zero
	if #options == 0 then
		local l = label(ddList, "  (ไม่พบผลลัพธ์)", 0, 0, w - 12, 32, 16, COL.Muted)
		l.ZIndex = 102
	end
	for i, opt in ipairs(options) do
		local row = make("TextButton", {
			Name = "Opt" .. i,
			LayoutOrder = i,
			Size = UDim2.new(1, 0, 0, 32),
			BackgroundColor3 = rgb(86, 52, 24),
			BackgroundTransparency = 0.2,
			AutoButtonColor = true,
			Text = "",
			BorderSizePixel = 0,
			ZIndex = 102,
		}, ddList)
		corner(row, 6)
		local tx = 10
		if opt.image then
			local im = icon(row, opt.image, 4, 2, 28)
			im.ZIndex = 103
			tx = 38
		end
		if opt.color then
			local bar = make("Frame", {
				BackgroundColor3 = opt.color,
				BorderSizePixel = 0,
				Position = UDim2.fromOffset(tx - 6, 6),
				Size = UDim2.fromOffset(4, 20),
				ZIndex = 103,
			}, row)
			corner(bar, 2)
		end
		local l = label(row, opt.text, tx + 2, 0, w - tx - 20, 32, 16, COL.Cream)
		l.ZIndex = 103
		row.Activated:Connect(function()
			closeDropdown()
			onPick(opt.value, opt)
		end)
	end
	ddLayer.Visible = true
end

-- ============================================================
-- BUTTONS
-- ============================================================
local disabledTips: { [GuiObject]: string } = {}

type BtnOpts = {
	icon: string?,
	textSize: number?,
	radius: number?,
	font: Enum.Font?,
	textColor: Color3?,
	align: Enum.TextXAlignment?,
}

local function setBtnColor(b: GuiObject, color: Color3)
	local fill = b:FindFirstChild("Fill")
	local shadow = b:FindFirstChild("Shadow") :: Frame?
	if fill then
		local g = fill:FindFirstChildOfClass("UIGradient")
		if g then
			g.Color = ColorSequence.new(color:Lerp(Color3.new(1, 1, 1), 0.28), color:Lerp(Color3.new(0, 0, 0), 0.12))
		end
	end
	if shadow then
		shadow.BackgroundColor3 = color:Lerp(Color3.new(0, 0, 0), 0.55)
	end
	local lbl = b:FindFirstChild("Label")
	if lbl then
		local s = lbl:FindFirstChildOfClass("UIStroke")
		if s then
			s.Color = color:Lerp(Color3.new(0, 0, 0), 0.62)
		end
	end
end

local function button(parent: Instance, text: string, x: number, y: number, w: number, h: number, color: Color3, opts: BtnOpts?): TextButton
	local o: BtnOpts = opts or {}
	local radius = o.radius or 8
	local b = make("TextButton", {
		Name = (string.gsub(text, "[^%w]", "")),
		BackgroundTransparency = 1,
		Text = "",
		AutoButtonColor = false,
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(w, h),
	}, parent)
	local shadow = make("Frame", {
		Name = "Shadow",
		BackgroundColor3 = color,
		Position = UDim2.fromOffset(0, 3),
		Size = UDim2.fromScale(1, 1),
		BorderSizePixel = 0,
		ZIndex = 1,
	}, b)
	corner(shadow, radius)
	local fill = make("Frame", {
		Name = "Fill",
		BackgroundColor3 = Color3.new(1, 1, 1),
		Size = UDim2.fromScale(1, 1),
		BorderSizePixel = 0,
		ZIndex = 2,
	}, b)
	corner(fill, radius)
	grad(fill, color, color, 90)
	stroke(fill, COL.Outline, 2)
	local sheen = make("Frame", {
		Name = "Sheen",
		BackgroundColor3 = Color3.new(1, 1, 1),
		BackgroundTransparency = 0.82,
		Position = UDim2.new(0, 4, 0, 2),
		Size = UDim2.new(1, -8, 0.42, 0),
		BorderSizePixel = 0,
		ZIndex = 3,
	}, b)
	corner(sheen, math.max(2, radius - 2))
	local tx = 0
	if o.icon then
		local s = h - 8
		local im = icon(b, o.icon, 8, 4, s)
		im.Name = "Icon"
		im.ZIndex = 4
		tx = s + 8
	end
	local lbl = make("TextLabel", {
		Name = "Label",
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(tx + 4, 0),
		Size = UDim2.new(1, -(tx + 8), 1, 0),
		Text = text,
		TextSize = o.textSize or 18,
		Font = o.font or Enum.Font.FredokaOne,
		TextColor3 = o.textColor or Color3.new(1, 1, 1),
		TextXAlignment = o.align or Enum.TextXAlignment.Center,
		TextTruncate = Enum.TextTruncate.AtEnd,
		ZIndex = 4,
	}, b)
	textStroke(lbl, COL.Outline, 1.6)
	setBtnColor(b, color)
	b.MouseEnter:Connect(function()
		local tip = disabledTips[b]
		if tip then
			showTip(b, tip)
		else
			fill.BackgroundColor3 = rgb(232, 232, 232)
		end
	end)
	b.MouseLeave:Connect(function()
		fill.BackgroundColor3 = Color3.new(1, 1, 1)
		hideTip()
	end)
	b.MouseButton1Down:Connect(function()
		if not disabledTips[b] then
			fill.BackgroundColor3 = rgb(200, 200, 200)
		end
	end)
	b.MouseButton1Up:Connect(function()
		fill.BackgroundColor3 = Color3.new(1, 1, 1)
	end)
	b.Activated:Connect(function()
		local tip = disabledTips[b]
		if tip then
			toast("⛔ " .. tip, false)
		end
	end)
	return b
end

local function disable(b: GuiObject, tip: string?)
	disabledTips[b] = tip or NO_SYSTEM
	setBtnColor(b, COL.Disabled)
	local lbl = b:FindFirstChild("Label") :: TextLabel?
	if lbl then
		lbl.TextTransparency = 0.3
	end
	local im = b:FindFirstChild("Icon") :: ImageLabel?
	if im then
		im.ImageTransparency = 0.35
	end
	b:SetAttribute("NoBackend", true)
end

local function onClick(b: TextButton, fn: () -> ())
	b.Activated:Connect(function()
		if disabledTips[b] then
			return
		end
		fn()
	end)
end

local function selectBox(parent: Instance, text: string, x: number, y: number, w: number, h: number): (TextButton, TextLabel)
	local b = make("TextButton", {
		BackgroundColor3 = COL.Field,
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.fromOffset(w, h),
		Text = "",
		AutoButtonColor = true,
		BorderSizePixel = 0,
	}, parent)
	corner(b, 8)
	stroke(b, COL.FieldStroke, 2)
	local l = label(b, text, 12, 0, w - 40, h, 16, COL.Cream)
	local arrow = label(b, "▼", w - 28, 0, 20, h, 14, COL.Gold, Enum.Font.GothamBold, Enum.TextXAlignment.Center)
	arrow.Name = "Arrow"
	return b, l
end

-- ============================================================
-- STATE + ADMIN INVOKE + LOGS
-- ============================================================
local selectedId: number = player.UserId
local selectedName: string = player.DisplayName

type LogRow = { t: string, action: string, target: string, ok: boolean, msg: string }
local logRows: { LogRow } = {}
local refreshLogs: () -> () = function() end

local function pushLog(action: string, targetName: string, ok: boolean, msg: string)
	table.insert(logRows, 1, { t = os.date("%H:%M:%S"), action = action, target = targetName, ok = ok, msg = msg })
	while #logRows > 200 do
		table.remove(logRows)
	end
	refreshLogs()
end

local function invoke(action: string, param: any?, qty: number?, silent: boolean?): (boolean, any)
	if not rAdmin then
		if not silent then
			toast("✕ ไม่พบ AdminPanelAction remote", false)
		end
		return false, "NoRemote"
	end
	if not silent then
		toast("⏳ กำลังส่งคำสั่ง " .. action .. "...", nil)
	end
	local cok, sok, res = pcall(function()
		return (rAdmin :: RemoteFunction):InvokeServer(action, selectedId, param, qty)
	end)
	local ok = cok and sok == true
	local msg = if cok then tostring(res) else tostring(sok)
	if not silent then
		toast((if ok then "✓ " else "✕ ") .. msg, ok)
		pushLog(action, selectedName, ok, msg)
	end
	return ok, res
end

local function fmtNum(n: number): string
	if n >= 1_000_000 then
		return (string.gsub(string.format("%.1fM", n / 1_000_000), "%.0M", "M"))
	elseif n >= 1000 then
		return (string.gsub(string.format("%.1fK", n / 1000), "%.0K", "K"))
	end
	return tostring(n)
end

-- ============================================================
-- HEADER: RIBBON + MASCOT + CLOSE + LOGGED IN
-- ============================================================
do
	local ribbon = make("Frame", {
		Name = "Ribbon",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, -10, 0, -38),
		Size = UDim2.fromOffset(640, 104),
		BackgroundColor3 = Color3.new(1, 1, 1),
		BorderSizePixel = 0,
		ZIndex = 6,
	}, panel)
	corner(ribbon, 24)
	grad(ribbon, rgb(126, 76, 36), rgb(80, 46, 20), 90)
	local rs = stroke(ribbon, COL.Gold, 5)
	grad(rs, COL.GoldLight, COL.GoldDeep, 90)
	for _, side in ipairs({ -1, 1 }) do
		local tail = make("Frame", {
			Name = "Tail",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.new(0.5, side * 330 - 10, 0, 26),
			Size = UDim2.fromOffset(96, 64),
			Rotation = side * 10,
			BackgroundColor3 = Color3.new(1, 1, 1),
			BorderSizePixel = 0,
			ZIndex = 5,
		}, panel)
		corner(tail, 10)
		grad(tail, rgb(102, 60, 26), rgb(70, 40, 16), 90)
		local ts = stroke(tail, COL.Gold, 4)
		grad(ts, COL.GoldLight, COL.GoldDeep, 90)
	end
	for _, xx in ipairs({ 0, 1 }) do
		for _, yy in ipairs({ 0, 1 }) do
			local nail = make("Frame", {
				AnchorPoint = Vector2.new(xx, yy),
				Position = UDim2.new(xx, if xx == 0 then 14 else -14, yy, if yy == 0 then 12 else -12),
				Size = UDim2.fromOffset(10, 10),
				BackgroundColor3 = COL.Gold,
				BorderSizePixel = 0,
				ZIndex = 7,
			}, ribbon)
			corner(nail, 5)
		end
	end
	local title = label(ribbon, "ADMIN CONTROL PANEL", 110, 6, 510, 58, 46, Color3.new(1, 1, 1), Enum.Font.FredokaOne, Enum.TextXAlignment.Center)
	title.ZIndex = 8
	make("UIGradient", {
		Rotation = 90,
		Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, rgb(255, 240, 160)),
			ColorSequenceKeypoint.new(0.55, rgb(255, 204, 80)),
			ColorSequenceKeypoint.new(1, rgb(232, 150, 40)),
		}),
	}, title)
	textStroke(title, rgb(52, 26, 6), 3)
	local sub = label(ribbon, "Raise a Piggy! • Staff & Developer Tools", 110, 62, 510, 30, 22, rgb(246, 210, 128), Enum.Font.FredokaOne, Enum.TextXAlignment.Center)
	sub.ZIndex = 8
	textStroke(sub, rgb(52, 26, 6), 2)

	local mascot = make("Frame", {
		Name = "Mascot",
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(-46, -20),
		Size = UDim2.fromOffset(150, 150),
		ZIndex = 9,
	}, ribbon)
	local pig = icon(mascot, ICON.PigMascot, 0, 0, 140)
	pig.ZIndex = 9
	local badge = icon(mascot, ICON.AdminBadge, 84, 78, 64)
	badge.ZIndex = 10
end

local closeBtn = make("ImageButton", {
	Name = "Close",
	BackgroundTransparency = 1,
	Image = ICON.Close,
	AnchorPoint = Vector2.new(0.5, 0.5),
	Position = UDim2.new(1, -18, 0, 14),
	Size = UDim2.fromOffset(78, 78),
	ZIndex = 20,
}, panel)
local closeScale = make("UIScale", {}, closeBtn)
closeBtn.MouseEnter:Connect(function()
	TweenService:Create(closeScale, TweenInfo.new(0.12), { Scale = 1.08 }):Play()
end)
closeBtn.MouseLeave:Connect(function()
	TweenService:Create(closeScale, TweenInfo.new(0.12), { Scale = 1 }):Play()
end)

local function roleName(): string
	if game.CreatorType == Enum.CreatorType.User and player.UserId == game.CreatorId then
		return "Owner"
	elseif RunService:IsStudio() then
		return "Studio Dev"
	end
	return "Admin"
end

local loggedLbl = make("TextLabel", {
	Name = "LoggedInAs",
	BackgroundTransparency = 1,
	AnchorPoint = Vector2.new(1, 0),
	Position = UDim2.new(1, -64, 0, 52),
	Size = UDim2.fromOffset(300, 52),
	Font = Enum.Font.FredokaOne,
	TextSize = 20,
	TextColor3 = COL.Cream,
	TextXAlignment = Enum.TextXAlignment.Right,
	TextYAlignment = Enum.TextYAlignment.Top,
	Text = ("Logged in as:\n%s • %s"):format(player.DisplayName, roleName()),
	ZIndex = 6,
}, panel)
textStroke(loggedLbl, COL.Outline, 2)

-- ============================================================
-- SIDEBAR + CONTENT + FOOTER
-- ============================================================
local CONTENT_X, CONTENT_Y, CONTENT_W, CONTENT_H = 292, 116, 932, 490

local sidebar = make("Frame", {
	Name = "Sidebar",
	Position = UDim2.fromOffset(16, CONTENT_Y),
	Size = UDim2.fromOffset(262, CONTENT_H),
	BackgroundColor3 = rgb(72, 42, 20),
	BackgroundTransparency = 0.25,
	BorderSizePixel = 0,
	ZIndex = 2,
}, panel)
corner(sidebar, 12)
stroke(sidebar, COL.Outline, 2).Transparency = 0.3

local content = make("Frame", {
	Name = "Content",
	Position = UDim2.fromOffset(CONTENT_X, CONTENT_Y),
	Size = UDim2.fromOffset(CONTENT_W, CONTENT_H),
	BackgroundTransparency = 1,
	ClipsDescendants = true,
	ZIndex = 2,
}, panel)

local footer = make("Frame", {
	Name = "Footer",
	Position = UDim2.fromOffset(16, 612),
	Size = UDim2.fromOffset(PANEL_W - 32, 42),
	BackgroundColor3 = rgb(62, 36, 16),
	BackgroundTransparency = 0.35,
	BorderSizePixel = 0,
	ZIndex = 2,
}, panel)
corner(footer, 10)
local footerLbl = label(footer, "Server: #---- • FPS: -- • Ping: -- ms • Players: -- / --", 16, 0, 700, 42, 19, COL.Cream, Enum.Font.FredokaOne)
textStroke(footerLbl, COL.Outline, 1.5)
local rebootBtn = button(footer, "REBOOT SERVER", PANEL_W - 32 - 476, 3, 222, 36, COL.DarkRed, { icon = ICON.Reboot, textSize = 18 })
local saveBtn = button(footer, "FORCE SAVE ALL DATA", PANEL_W - 32 - 246, 3, 240, 36, COL.Green, { icon = ICON.SaveData, textSize = 18 })
disable(saveBtn, NO_SYSTEM .. " (บังคับเซฟข้อมูลทุกคน — ระบบเซฟอัตโนมัติยังทำงานปกติ)")

-- ============================================================
-- [2026-12-13] REBOOT SERVER (confirm modal) + BROADCAST helpers
-- backend: AdminServerOpsService via AdminPanelAction "RebootServer" / "Broadcast"
-- ============================================================
local REBOOT_SECONDS = 10
local confirmLayer = make("TextButton", {
	Name = "RebootConfirm",
	Text = "",
	AutoButtonColor = false,
	BackgroundColor3 = rgb(10, 6, 2),
	BackgroundTransparency = 0.35,
	Size = UDim2.fromScale(1, 1),
	Visible = false,
	ZIndex = 110,
}, panel)
corner(confirmLayer, 22)
local confirmCard = card(confirmLayer, "⚠ ยืนยันรีบูตเซิร์ฟเวอร์?", PANEL_W / 2 - 300, PANEL_H / 2 - 120, 600, 240)
confirmCard.ZIndex = 111
local confirmText = label(confirmCard, "", 20, 46, 560, 110, 17, COL.Cream, Enum.Font.GothamMedium)
confirmText.TextWrapped = true
confirmText.TextTruncate = Enum.TextTruncate.None
confirmText.TextYAlignment = Enum.TextYAlignment.Top
confirmText.Text = ("ผู้เล่นทุกคนจะเห็นป้ายนับถอยหลัง %d วินาที แล้วระบบจะบันทึกข้อมูลทุกคน และย้ายทุกคนไปเซิร์ฟเวอร์ใหม่ (soft shutdown)\nใน Studio: นับถอยหลัง + เซฟเท่านั้น ไม่ย้ายเซิร์ฟเวอร์"):format(REBOOT_SECONDS)
local confirmYes = button(confirmCard, "ยืนยันรีบูต", 20, 172, 270, 48, COL.DarkRed, { icon = ICON.Reboot, textSize = 20 })
local confirmNo = button(confirmCard, "ยกเลิก", 310, 172, 270, 48, COL.Wood, { textSize = 20 })
confirmCard.Name = "ConfirmCard"
confirmYes.Name = "ConfirmYes"
confirmNo.Name = "ConfirmNo"
local function askReboot()
	confirmLayer.Visible = true
end
confirmLayer.Activated:Connect(function()
	confirmLayer.Visible = false
end)
onClick(confirmNo, function()
	confirmLayer.Visible = false
end)
onClick(confirmYes, function()
	confirmLayer.Visible = false
	invoke("RebootServer", REBOOT_SECONDS)
end)
onClick(rebootBtn, askReboot)

-- set by the Players page (announcement textbox); the Server page BROADCAST button jumps there
local focusAnnouncement: () -> () = function() end

-- reboot progress + broadcasts from the server -> Command Logs
task.spawn(function()
	local r = Remotes:WaitForChild("AdminAnnouncement", 30)
	if not (r and r:IsA("RemoteEvent")) then
		return
	end
	r.OnClientEvent:Connect(function(data: any)
		if type(data) ~= "table" or not screen then
			return
		end
		if data.Kind == "RebootStatus" and type(data.Text) == "string" then
			pushLog("RebootServer", "server", data.Ok ~= false, data.Text)
			if screen.Enabled then
				toast((if data.Ok ~= false then "✓ " else "✕ ") .. data.Text, data.Ok ~= false)
			end
		elseif data.Kind == "Broadcast" and data.Scope == "All" and data.By ~= player.DisplayName then
			pushLog("Broadcast", "all servers", true, tostring(data.By) .. ": " .. tostring(data.Text))
		end
	end)
end)

-- Sidebar target mini card
local targetCard = make("Frame", {
	Name = "TargetCard",
	Position = UDim2.fromOffset(10, CONTENT_H - 84),
	Size = UDim2.fromOffset(242, 74),
	BackgroundColor3 = COL.SubCard,
	BorderSizePixel = 0,
	ZIndex = 3,
}, sidebar)
corner(targetCard, 10)
stroke(targetCard, COL.CardStroke, 1.5)
local tcTitle = label(targetCard, "TARGET PLAYER", 66, 8, 170, 20, 14, COL.Gold, Enum.Font.FredokaOne)
tcTitle.ZIndex = 4
local tcName = label(targetCard, "", 66, 30, 170, 34, 19, COL.Cream, Enum.Font.FredokaOne)
tcName.ZIndex = 4
local tcAvatar = make("ImageLabel", {
	BackgroundColor3 = COL.Field,
	Position = UDim2.fromOffset(8, 9),
	Size = UDim2.fromOffset(54, 54),
	ZIndex = 4,
	BorderSizePixel = 0,
}, targetCard)
corner(tcAvatar, 10)

-- ============================================================
-- TABS
-- ============================================================
local TABS = {
	{ id = "Players", text = "PLAYERS", icon = ICON.TabPlayers },
	{ id = "PigSpawner", text = "PIG SPAWNER", icon = ICON.TabPigSpawner },
	{ id = "Economy", text = "ECONOMY & ITEMS", icon = ICON.TabEconomy },
	{ id = "Events", text = "EVENT CONTROLS", icon = ICON.TabEvents },
	{ id = "Server", text = "SERVER SETTINGS", icon = ICON.TabServer },
	{ id = "Logs", text = "COMMAND LOGS", icon = ICON.TabLogs },
}
local pages: { [string]: Frame } = {}
local tabButtons: { [string]: TextButton } = {}
local activeTab = "Players"
local pageBuilders: { [string]: (Frame) -> () } = {}
local pageOnShow: { [string]: () -> () } = {}

local function styleTab(id: string)
	local b = tabButtons[id]
	if not b then
		return
	end
	local isAct = id == activeTab
	local fill = b:FindFirstChild("Fill") :: Frame
	local g = fill:FindFirstChildOfClass("UIGradient") :: UIGradient
	local s = fill:FindFirstChildOfClass("UIStroke") :: UIStroke
	local arrow = b:FindFirstChild("Arrow") :: Frame
	if isAct then
		g.Color = ColorSequence.new(COL.TabActTop, COL.TabActBot)
		s.Color = COL.GoldLight
		s.Thickness = 2.5
	else
		g.Color = ColorSequence.new(COL.TabIdleTop, COL.TabIdleBot)
		s.Color = COL.Outline
		s.Thickness = 2
	end
	arrow.Visible = isAct
	b.Size = UDim2.fromOffset(if isAct then 252 else 242, 58)
end

local function showTab(id: string)
	activeTab = id
	for tid, _ in pairs(tabButtons) do
		styleTab(tid)
	end
	for pid, pg in pairs(pages) do
		pg.Visible = pid == id
	end
	if not pages[id] then
		local pg = make("Frame", {
			Name = "Page_" .. id,
			BackgroundTransparency = 1,
			Size = UDim2.fromScale(1, 1),
		}, content)
		pages[id] = pg
		local builder = pageBuilders[id]
		if builder then
			builder(pg)
		end
	end
	local onShow = pageOnShow[id]
	if onShow then
		onShow()
	end
	closeDropdown()
	hideTip()
end

for i, tab in ipairs(TABS) do
	local b = make("TextButton", {
		Name = "Tab_" .. tab.id,
		Text = "",
		AutoButtonColor = false,
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(10, 10 + (i - 1) * 66),
		Size = UDim2.fromOffset(242, 58),
		ZIndex = 3,
	}, sidebar)
	local arrow = make("Frame", {
		Name = "Arrow",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.new(1, -4, 0.5, 0),
		Size = UDim2.fromOffset(40, 40),
		Rotation = 45,
		BackgroundColor3 = Color3.new(1, 1, 1),
		BorderSizePixel = 0,
		ZIndex = 3,
		Visible = false,
	}, b)
	corner(arrow, 6)
	grad(arrow, COL.TabActTop, COL.TabActBot, 45)
	stroke(arrow, COL.GoldLight, 2.5)
	local fill = make("Frame", {
		Name = "Fill",
		BackgroundColor3 = Color3.new(1, 1, 1),
		Size = UDim2.fromScale(1, 1),
		BorderSizePixel = 0,
		ZIndex = 4,
	}, b)
	corner(fill, 10)
	grad(fill, COL.TabIdleTop, COL.TabIdleBot, 90)
	stroke(fill, COL.Outline, 2)
	local im = icon(b, tab.icon, 8, 6, 46)
	im.ZIndex = 5
	local l = label(b, tab.text, 60, 0, 180, 58, 19, COL.Cream, Enum.Font.FredokaOne)
	l.ZIndex = 5
	textStroke(l, COL.Outline, 1.8)
	tabButtons[tab.id] = b
	b.Activated:Connect(function()
		showTab(tab.id)
	end)
	b.MouseEnter:Connect(function()
		if activeTab ~= tab.id then
			fill.BackgroundColor3 = rgb(255, 236, 210)
		end
	end)
	b.MouseLeave:Connect(function()
		fill.BackgroundColor3 = Color3.new(1, 1, 1)
	end)
end

-- ============================================================
-- TARGET SELECTION (shared by every tab)
-- ============================================================
local targetListeners: { () -> () } = {}
local thumbCache: { [number]: string } = {}

local function setAvatar(img: ImageLabel, userId: number)
	local cached = thumbCache[userId]
	if cached then
		img.Image = cached
		return
	end
	img.Image = ""
	task.spawn(function()
		local ok, url = pcall(function()
			return Players:GetUserThumbnailAsync(userId, Enum.ThumbnailType.HeadShot, Enum.ThumbnailSize.Size100x100)
		end)
		if ok and type(url) == "string" then
			thumbCache[userId] = url
			if selectedId == userId then
				img.Image = url
			end
		end
	end)
end

local function setTarget(p: Player)
	selectedId = p.UserId
	selectedName = p.DisplayName
	for _, fn in ipairs(targetListeners) do
		task.spawn(fn)
	end
end

local function targetLabel(): string
	local p = Players:GetPlayerByUserId(selectedId)
	if not p then
		return "No Player Selected [Choose Player]"
	end
	local self = if p == player then "  (You)" else ""
	return ("%s (@%s)%s"):format(p.DisplayName, p.Name, self)
end

table.insert(targetListeners, function()
	tcName.Text = selectedName
	setAvatar(tcAvatar, selectedId)
end)

Players.PlayerRemoving:Connect(function(p)
	if p.UserId == selectedId then
		setTarget(player)
		toast("ผู้เล่นเป้าหมายออกจากเซิร์ฟเวอร์ — กลับมาเลือกตัวเอง", nil)
	end
end)

-- Plaza state sync (Players tab + Events tab toggles)
local plazaIsTree: boolean? = nil
local plazaListeners: { () -> () } = {}
local function setPlazaState(v: boolean?)
	plazaIsTree = v
	for _, fn in ipairs(plazaListeners) do
		fn()
	end
end
local function refreshPlaza()
	task.spawn(function()
		local ok, res = invoke("PlazaGet", nil, nil, true)
		if ok and type(res) == "boolean" then
			setPlazaState(res)
		end
	end)
end
local function requestPlaza(isTree: boolean)
	local ok = invoke("PlazaSet", isTree)
	if ok then
		setPlazaState(isTree)
	end
end

local function makePlazaToggle(parent: Instance, x: number, y: number, w: number, h: number)
	local half = math.floor(w / 2)
	local fBtn = button(parent, "FOUNTAIN", x, y, half, h, COL.Wood, { icon = ICON.Fountain, textSize = 17 })
	local tBtn = button(parent, "CHRISTMAS TREE", x + half, y, w - half, h, COL.Wood, { icon = ICON.XmasTree, textSize = 17 })
	local function paint()
		local fLbl = fBtn:FindFirstChild("Label") :: TextLabel
		local tLbl = tBtn:FindFirstChild("Label") :: TextLabel
		if plazaIsTree == true then
			setBtnColor(fBtn, COL.Wood)
			setBtnColor(tBtn, COL.Green)
			fLbl.Text = "FOUNTAIN"
			tLbl.Text = "CHRISTMAS TREE (ACTIVE)"
		elseif plazaIsTree == false then
			setBtnColor(fBtn, COL.Green)
			setBtnColor(tBtn, COL.Wood)
			fLbl.Text = "FOUNTAIN (ACTIVE)"
			tLbl.Text = "CHRISTMAS TREE"
		else
			setBtnColor(fBtn, COL.Wood)
			setBtnColor(tBtn, COL.Wood)
			fLbl.Text = "FOUNTAIN"
			tLbl.Text = "CHRISTMAS TREE"
		end
	end
	table.insert(plazaListeners, paint)
	paint()
	onClick(fBtn, function()
		requestPlaza(false)
	end)
	onClick(tBtn, function()
		requestPlaza(true)
	end)
end

-- Santa event state (read from ReplicatedStorage attributes published by ChristmasEventServer)
local function santaState(): (string, number?)
	local st = ReplicatedStorage:GetAttribute("SantaEvent_State")
	local endsAt = ReplicatedStorage:GetAttribute("SantaEvent_PhaseEndsAt")
	return (if type(st) == "string" then st else "Unknown"), (if type(endsAt) == "number" then endsAt else nil)
end
local function santaIsOn(): boolean
	local st = santaState()
	return st == "Active" or st == "Warning"
end

local liveUpdaters: { () -> () } = {}

-- ============================================================
-- PAGE: PLAYERS (main dashboard = mockup)
-- ============================================================
pageBuilders.Players = function(pg: Frame)
	-- PLAYER MANAGEMENT ----------------------------------------
	local pm = card(pg, "PLAYER MANAGEMENT", 0, 0, 462, 380)
	local searchBox, searchField = field(pm, "Search Player Username or UserID...", 14, 42, 434, 38, 34)
	local sIcon = icon(searchField, ICON.Search, 434 - 36, 4, 30)
	sIcon.Name = "SearchIcon"

	local selRow = make("TextButton", {
		Name = "SelectedPlayer",
		Text = "",
		AutoButtonColor = true,
		BackgroundColor3 = COL.SubCard,
		Position = UDim2.fromOffset(14, 88),
		Size = UDim2.fromOffset(434, 46),
		BorderSizePixel = 0,
	}, pm)
	corner(selRow, 10)
	stroke(selRow, COL.CardStroke, 1.5)
	local selAvatar = make("ImageLabel", {
		BackgroundColor3 = COL.Field,
		Position = UDim2.fromOffset(6, 4),
		Size = UDim2.fromOffset(38, 38),
		BorderSizePixel = 0,
	}, selRow)
	corner(selAvatar, 8)
	local selLbl = label(selRow, "", 54, 0, 370, 46, 18, COL.Cream, Enum.Font.FredokaOne)
	textStroke(selLbl, COL.Outline, 1.2)

	local function playerOptions(q: string): { DDOption }
		local out: { DDOption } = {}
		local ql = string.lower(q)
		for _, p in ipairs(Players:GetPlayers()) do
			local hay = string.lower(p.Name .. " " .. p.DisplayName .. " " .. tostring(p.UserId))
			if ql == "" or string.find(hay, ql, 1, true) then
				table.insert(out, {
					text = ("%s (@%s) • %d%s"):format(p.DisplayName, p.Name, p.UserId, if p == player then " • You" else ""),
					value = p,
				})
			end
		end
		return out
	end
	local function openPlayerPicker()
		openDropdown(searchField, playerOptions(searchBox.Text), function(p)
			if typeof(p) == "Instance" and p:IsA("Player") and p.Parent == Players then
				setTarget(p)
				toast("✓ เลือกเป้าหมาย: " .. p.DisplayName, true)
			end
		end)
	end
	searchBox.Focused:Connect(openPlayerPicker)
	searchBox:GetPropertyChangedSignal("Text"):Connect(function()
		if searchBox:IsFocused() then
			openPlayerPicker()
		end
	end)
	searchBox.FocusLost:Connect(function(enter)
		if enter then
			local opts = playerOptions(searchBox.Text)
			if #opts == 1 then
				closeDropdown()
				setTarget(opts[1].value)
				toast("✓ เลือกเป้าหมาย: " .. opts[1].value.DisplayName, true)
			end
		end
	end)
	selRow.Activated:Connect(function()
		searchBox.Text = ""
		openDropdown(searchField, playerOptions(""), function(p)
			if typeof(p) == "Instance" and p:IsA("Player") and p.Parent == Players then
				setTarget(p)
			end
		end)
	end)
	table.insert(targetListeners, function()
		selLbl.Text = targetLabel()
		setAvatar(selAvatar, selectedId)
	end)

	-- moderation buttons
	local mods = {
		{ "TP TO", COL.Green, "วาร์ปไปหาผู้เล่น" },
		{ "BRING", COL.Orange, "ดึงผู้เล่นมาหา" },
		{ "KICK", COL.Red, "เตะผู้เล่น" },
		{ "BAN", COL.DarkRed, "แบนผู้เล่น" },
		{ "FREEZE", COL.Yellow, "แช่แข็งผู้เล่น" },
	}
	if HAS_JOIN_ACTION then
		table.insert(mods, { "JOIN", COL.Blue, "" })
	end
	local n = #mods
	local gap = 8
	local bw = math.floor((434 - gap * (n - 1)) / n)
	for i, m in ipairs(mods) do
		local b = button(pm, m[1], 14 + (i - 1) * (bw + gap), 142, bw, 34, m[2], { textSize = if n > 5 then 15 else 18 })
		if m[1] == "JOIN" then
			onClick(b, function()
				local q = string.match(searchBox.Text, "^%s*(.-)%s*$") or ""
				if q == "" then
					local p = Players:GetPlayerByUserId(selectedId)
					q = if p then p.Name else ""
				end
				if q == "" then
					toast("✕ พิมพ์ชื่อผู้เล่นหรือ UserId ในช่องค้นหาก่อน", false)
					return
				end
				invoke("JoinPlayerServer", tonumber(q) or q)
			end)
		else
			disable(b, NO_SYSTEM .. " (" .. m[3] .. ")")
		end
	end

	-- Resource giver
	local rg = subCard(pm, 14, 184, 434, 188)
	local rgT = label(rg, "Resource Giver", 12, 4, 300, 24, 20, COL.Gold, Enum.Font.FredokaOne)
	textStroke(rgT, COL.Outline, 1.5)

	local function resourceRow(y: number, iconId: string, title: string, color: Color3, presets: { number }, onGive: ((number) -> ())?, tip: string?)
		icon(rg, iconId, 10, y - 1, 22)
		local t = label(rg, title, 36, y, 300, 20, 17, COL.Cream, Enum.Font.FredokaOne)
		textStroke(t, COL.Outline, 1.2)
		local box, boxField = field(rg, "0", 10, y + 22, 124, 32)
		box.Text = ""
		local btns = {}
		for i, amt in ipairs(presets) do
			local b = button(rg, "+" .. fmtNum(amt), 142 + (i - 1) * 56, y + 22, 52, 32, color, { textSize = 16 })
			table.insert(btns, b)
			onClick(b, function()
				local cur = tonumber(box.Text) or 0
				box.Text = tostring(math.floor(cur + amt))
			end)
		end
		local give = button(rg, "GIVE", 312, y + 22, 112, 32, color, { textSize = 18 })
		table.insert(btns, give)
		if onGive then
			onClick(give, function()
				local v = tonumber(box.Text)
				if not v or v < 1 then
					toast("✕ ใส่จำนวนที่ถูกต้องก่อน (หรือกดปุ่ม +)", false)
					return
				end
				onGive(math.floor(v))
				box.Text = ""
			end)
		else
			for _, b in ipairs(btns) do
				disable(b, tip)
			end
			box.TextEditable = false
			box.PlaceholderText = "--"
			boxField.BackgroundTransparency = 0.4
		end
	end
	resourceRow(32, ICON.Coin, "Coins:", COL.Green, { 10_000, 100_000, 1_000_000 }, function(v)
		invoke("GiveCoins", v)
	end)
	resourceRow(84, ICON.Gem, "Gems:", COL.Blue, { 1_000, 10_000, 50_000 }, nil, NO_SYSTEM .. " (เกมยังไม่มีสกุลเงิน Gems)")
	resourceRow(136, ICON.CandyCane, "Candy Canes (CC):", COL.Red, { 100, 1_000, 5_000 }, function(v)
		invoke("GiveCandyCanes", v)
	end)

	-- QUICK SPAWN ------------------------------------------------
	local qs = card(pg, "QUICK SPAWN (PIGGIES & ITEMS)", 472, 0, 460, 186)
	label(qs, "Select Pig Breed...", 16, 36, 200, 18, 15, COL.Cream, Enum.Font.FredokaOne)
	label(qs, "Select Rarity...", 224, 36, 140, 18, 15, COL.Cream, Enum.Font.FredokaOne)
	label(qs, "Set Level:", 372, 36, 76, 18, 15, COL.Cream, Enum.Font.FredokaOne)

	local qsRarity = "All"
	local qsBreed: string? = nil
	local qsQty = 1

	local breedBtn, breedLbl = selectBox(qs, "", 14, 56, 202, 32)
	local rarBtn, rarLbl = selectBox(qs, "All Rarities", 222, 56, 142, 32)
	local lvlBox, lvlField = field(qs, "--", 370, 56, 76, 32)
	lvlBox.TextEditable = false
	lvlField.BackgroundTransparency = 0.4
	lvlField.Active = true
	lvlField.MouseEnter:Connect(function()
		showTip(lvlField, NO_SYSTEM .. " (ระบบส่งหมูยังกำหนดเลเวลไม่ได้)")
	end)
	lvlField.MouseLeave:Connect(hideTip)

	local function breedsFor(r: string): { string }
		local ids = {}
		for _, id in ipairs(BreedRegistry.OrderedIds) do
			local b = BreedRegistry.ById[id]
			if b and (r == "All" or b.Rarity == r) then
				table.insert(ids, id)
			end
		end
		table.sort(ids, function(a, b)
			local ra = RARITY_RANK[BreedRegistry.ById[a].Rarity] or 99
			local rb = RARITY_RANK[BreedRegistry.ById[b].Rarity] or 99
			if ra ~= rb then
				return ra < rb
			end
			return a < b
		end)
		return ids
	end
	local function breedText(id: string): string
		local b = BreedRegistry.ById[id]
		return ("[%s] %s"):format(id, tostring(b and b.DisplayName or id))
	end
	local function paintQS()
		local list = breedsFor(qsRarity)
		if not qsBreed or not table.find(list, qsBreed) then
			qsBreed = list[1]
		end
		breedLbl.Text = if qsBreed then breedText(qsBreed) else "(none)"
		rarLbl.Text = if qsRarity == "All" then "All Rarities" else qsRarity
		local rc = RARITY_COLORS[qsRarity]
		rarLbl.TextColor3 = rc or COL.Cream
	end
	paintQS()
	breedBtn.Activated:Connect(function()
		local opts: { DDOption } = {}
		for _, id in ipairs(breedsFor(qsRarity)) do
			local b = BreedRegistry.ById[id]
			table.insert(opts, { text = breedText(id), value = id, color = RARITY_COLORS[b.Rarity] })
		end
		openDropdown(breedBtn, opts, function(v)
			qsBreed = v
			paintQS()
		end, 300)
	end)
	rarBtn.Activated:Connect(function()
		local opts: { DDOption } = { { text = "All Rarities", value = "All" } }
		local present: { [string]: boolean } = {}
		for _, id in ipairs(BreedRegistry.OrderedIds) do
			local b = BreedRegistry.ById[id]
			if b then
				present[b.Rarity] = true
			end
		end
		for _, r in ipairs(RARITY_ORDER) do
			if present[r] then
				table.insert(opts, { text = r, value = r, color = RARITY_COLORS[r] })
			end
		end
		openDropdown(rarBtn, opts, function(v)
			qsRarity = v
			paintQS()
		end, 180)
	end)

	local minus = button(qs, "−", 14, 96, 34, 32, COL.Wood, { textSize = 24 })
	local qtyBox, _ = field(qs, "1", 54, 96, 52, 32)
	qtyBox.Text = "1"
	qtyBox.TextXAlignment = Enum.TextXAlignment.Center
	local plus = button(qs, "+", 112, 96, 34, 32, COL.Wood, { textSize = 24 })
	local function setQty(v: number)
		qsQty = math.clamp(math.floor(v), 1, 5)
		qtyBox.Text = tostring(qsQty)
	end
	onClick(minus, function()
		setQty(qsQty - 1)
	end)
	onClick(plus, function()
		setQty(qsQty + 1)
	end)
	qtyBox.FocusLost:Connect(function()
		setQty(tonumber(qtyBox.Text) or 1)
	end)
	local spawnBtn = button(qs, "SPAWN PIG TO PLAYER", 156, 94, 290, 36, COL.Yellow, { textSize = 20 })
	onClick(spawnBtn, function()
		if not qsBreed then
			toast("✕ เลือกสายพันธุ์หมูก่อน", false)
			return
		end
		local b = BreedRegistry.ById[qsBreed]
		invoke("GivePig", { BreedId = qsBreed, Gender = if b and b.FixedGender ~= "None" then "Random" else "None" }, qsQty)
	end)

	label(qs, "Potion Spawner: (×จำนวนจากช่องด้านบน)", 16, 134, 430, 16, 14, COL.Cream, Enum.Font.FredokaOne)
	local pGrowth = button(qs, "Give Growth Potion Lv.3", 14, 152, 160, 28, COL.Wood, { textSize = 14, font = Enum.Font.GothamBold })
	local pGene = button(qs, "Give Gene Potion", 180, 152, 130, 28, COL.Wood, { textSize = 14, font = Enum.Font.GothamBold })
	local pFood = button(qs, "Give All Food", 316, 152, 130, 28, COL.Wood, { textSize = 14, font = Enum.Font.GothamBold })
	if not isAdminItem(ItemRegistry.I008) then
		disable(pGrowth, "I008 ถูกลบออกจากเกมแล้ว")
	end
	if not isAdminItem(ItemRegistry.I012) then
		disable(pGene, "I012 ถูกลบออกจากเกมแล้ว")
	end
	onClick(pGrowth, function()
		invoke("GiveItem", "I008", qsQty)
	end)
	onClick(pGene, function()
		invoke("GiveItem", "I012", qsQty)
	end)
	onClick(pFood, function()
		local ids = adminItemIds(function(it)
			return it.Category == "Food"
		end)
		local okCount = 0
		for _, id in ipairs(ids) do
			local ok = invoke("GiveItem", id, qsQty, true)
			if ok then
				okCount += 1
			end
		end
		local msg = ("Sent All Food ×%d (%d/%d items) mail -> %s"):format(qsQty, okCount, #ids, selectedName)
		toast((if okCount > 0 then "✓ " else "✕ ") .. msg, okCount > 0)
		pushLog("GiveItem(AllFood)", selectedName, okCount > 0, msg)
	end)

	-- EVENT & WORLD CONTROLS --------------------------------------
	local ew = card(pg, "EVENT & WORLD CONTROLS", 472, 196, 460, 184)
	label(ew, "Christmas Event (Santa run):", 16, 38, 280, 24, 16, COL.Cream, Enum.Font.FredokaOne)
	local offL = label(ew, "OFF", 330, 38, 34, 24, 16, COL.Muted, Enum.Font.FredokaOne, Enum.TextXAlignment.Right)
	local track = make("TextButton", {
		Name = "XmasToggle",
		Text = "",
		AutoButtonColor = false,
		BackgroundColor3 = COL.Field,
		Position = UDim2.fromOffset(370, 38),
		Size = UDim2.fromOffset(46, 24),
		BorderSizePixel = 0,
	}, ew)
	corner(track, 12)
	stroke(track, COL.FieldStroke, 2)
	local knob = make("Frame", {
		BackgroundColor3 = rgb(210, 170, 120),
		Position = UDim2.fromOffset(2, 2),
		Size = UDim2.fromOffset(20, 20),
		BorderSizePixel = 0,
	}, track)
	corner(knob, 10)
	local onL = label(ew, "ON", 420, 38, 34, 24, 16, COL.Muted, Enum.Font.FredokaOne)
	disabledTips[track] = NO_SYSTEM .. " (สวิตช์เปิด/ปิดอีเวนต์ทั้งหมด) — แสดงสถานะรอบเลื่อนซานต้าเท่านั้น"
	track.MouseEnter:Connect(function()
		showTip(track, disabledTips[track])
	end)
	track.MouseLeave:Connect(hideTip)
	track.Activated:Connect(function()
		toast("⛔ " .. disabledTips[track], false)
	end)
	table.insert(liveUpdaters, function()
		local on = santaIsOn()
		knob.Position = UDim2.fromOffset(if on then 24 else 2, 2)
		knob.BackgroundColor3 = if on then COL.Green else rgb(210, 170, 120)
		onL.TextColor3 = if on then COL.Gold else COL.Muted
		offL.TextColor3 = if on then COL.Muted else COL.Gold
	end)

	local startBtn = button(ew, "FORCE START SANTA SLEIGH", 14, 70, 262, 34, COL.Red, { icon = ICON.Sleigh, textSize = 17 })
	local stopBtn = button(ew, "STOP SLEIGH", 284, 70, 162, 34, COL.Orange, { textSize = 18 })
	onClick(startBtn, function()
		invoke("SantaEventStart", 180)
	end)
	onClick(stopBtn, function()
		invoke("SantaEventStop")
	end)

	label(ew, "Plaza:", 16, 112, 70, 32, 16, COL.Cream, Enum.Font.FredokaOne)
	makePlazaToggle(ew, 74, 112, 372, 32)

	local bl = label(ew, "Boosters:", 16, 150, 90, 26, 16, COL.Cream, Enum.Font.FredokaOne)
	_ = bl
	icon(ew, ICON.ServerSpeed, 96, 150, 26)
	local b1 = button(ew, "--x Coins", 128, 150, 130, 26, COL.Wood, { textSize = 15, font = Enum.Font.GothamBold })
	local b2 = button(ew, "--x Growth Speed", 266, 150, 180, 26, COL.Wood, { textSize = 15, font = Enum.Font.GothamBold })
	disable(b1, NO_SYSTEM .. " (บูสเตอร์เหรียญทั้งเซิร์ฟ)")
	disable(b2, NO_SYSTEM .. " (บูสเตอร์ความเร็วโต)")

	-- SERVER ANNOUNCEMENT ------------------------------------------
	local an = card(pg, "SERVER ANNOUNCEMENT", 0, 390, 932, 100)
	local annBox, annField = field(an, "Type server-wide broadcast message here...", 14, 46, 590, 42)
	an.Name = "AnnCard"
	annField.Name = "AnnField"
	annBox.Name = "AnnouncementBox"
	local bc = button(an, "BROADCAST MESSAGE TO ALL", 616, 45, 302, 42, COL.Orange, { icon = ICON.Broadcast, textSize = 18 })
	-- [2026-12-13] wired: AdminPanelAction "Broadcast" (filtered server-side, 200 chars, 1 per 5 s)
	local counter = label(an, "0/200", 470, 10, 130, 26, 14, COL.Muted, Enum.Font.GothamBold, Enum.TextXAlignment.Right)
	local allServers = false
	local allBtn = make("TextButton", {
		Name = "AllServersToggle",
		Position = UDim2.fromOffset(616, 8),
		Size = UDim2.fromOffset(302, 30),
		BackgroundColor3 = COL.Field,
		AutoButtonColor = true,
		BorderSizePixel = 0,
		Text = "",
	}, an)
	corner(allBtn, 8)
	stroke(allBtn, COL.FieldStroke, 1.5)
	local allLbl = label(allBtn, "", 10, 0, 284, 30, 15, COL.Cream, Enum.Font.GothamBold)
	local function refreshAll()
		allLbl.Text = if allServers then "☑ ส่งทุกเซิร์ฟเวอร์ (All servers)" else "☐ ทุกเซิร์ฟเวอร์ (ตอนนี้: เซิร์ฟนี้เท่านั้น)"
		allLbl.TextColor3 = if allServers then COL.Gold else COL.Cream
	end
	refreshAll()
	allBtn.Activated:Connect(function()
		allServers = not allServers
		refreshAll()
	end)
	annBox:GetPropertyChangedSignal("Text"):Connect(function()
		local n = utf8.len(annBox.Text) or #annBox.Text
		counter.Text = ("%d/200"):format(n)
		counter.TextColor3 = if n > 200 then COL.Red else COL.Muted
	end)
	local sending = false
	local function sendBroadcast()
		if sending then
			return
		end
		local text = string.match(annBox.Text, "^%s*(.-)%s*$") or ""
		if text == "" then
			toast("✕ พิมพ์ข้อความก่อนกดประกาศ", false)
			return
		end
		sending = true
		local ok = invoke("Broadcast", { Text = text, AllServers = allServers })
		if ok then
			annBox.Text = ""
		end
		sending = false
	end
	onClick(bc, sendBroadcast)
	annBox.FocusLost:Connect(function(enterPressed)
		if enterPressed then
			sendBroadcast()
		end
	end)
	focusAnnouncement = function()
		showTab("Players")
		task.defer(function()
			annBox:CaptureFocus()
		end)
	end

	pageOnShow.Players = function()
		selLbl.Text = targetLabel()
		setAvatar(selAvatar, selectedId)
	end
end

-- ============================================================
-- PAGE: PIG SPAWNER (every breed, gender, qty)
-- ============================================================
pageBuilders.PigSpawner = function(pg: Frame)
	local top = card(pg, "PIG SPAWNER", 0, 0, CONTENT_W, 92)
	local search = field(top, "Search breed / ID (e.g. P021, Legendary)...", 14, 44, 330, 38)
	local gender = "Random"
	local qty = 1
	local rarity = "All"
	local list = make("ScrollingFrame", {
		Name = "List",
		Position = UDim2.fromOffset(0, 102),
		Size = UDim2.fromOffset(CONTENT_W, CONTENT_H - 102),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 8,
		ScrollBarImageColor3 = COL.Gold,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
	}, pg)
	make("UIPadding", { PaddingTop = UDim.new(0, 6), PaddingLeft = UDim.new(0, 6), PaddingRight = UDim.new(0, 12), PaddingBottom = UDim.new(0, 8) }, list)
	local gridLayout = make("UIGridLayout", {
		CellSize = UDim2.new(0.333, -8, 0, 70),
		CellPadding = UDim2.fromOffset(10, 10),
		SortOrder = Enum.SortOrder.LayoutOrder,
	}, list)
	_ = gridLayout

	local chipRefs: { [string]: TextButton } = {}
	local renderList: () -> ()
	local function chip(text: string, x: number, w: number, key: string, onPick: () -> ())
		local b = button(top, text, x, 46, w, 34, COL.Wood, { textSize = 15 })
		chipRefs[key] = b
		onClick(b, function()
			onPick()
			renderList()
		end)
	end
	local function paintChips()
		for key, b in pairs(chipRefs) do
			local kind, val = string.match(key, "^(%a+):(.+)$")
			local on = (kind == "g" and val == gender) or (kind == "q" and tonumber(val) == qty)
			setBtnColor(b, if on then COL.Yellow else COL.Wood)
		end
	end
	chip("Random", 356, 82, "g:Random", function()
		gender = "Random"
	end)
	chip("♂ Male", 442, 74, "g:Male", function()
		gender = "Male"
	end)
	chip("♀ Female", 520, 84, "g:Female", function()
		gender = "Female"
	end)
	chip("×1", 616, 46, "q:1", function()
		qty = 1
	end)
	chip("×3", 666, 46, "q:3", function()
		qty = 3
	end)
	chip("×5", 716, 46, "q:5", function()
		qty = 5
	end)
	local rarSel, rarSelLbl = selectBox(top, "All Rarities", 772, 46, 146, 34)
	rarSel.Activated:Connect(function()
		local opts: { DDOption } = { { text = "All Rarities", value = "All" } }
		for _, r in ipairs(RARITY_ORDER) do
			table.insert(opts, { text = r, value = r, color = RARITY_COLORS[r] })
		end
		openDropdown(rarSel, opts, function(v)
			rarity = v
			rarSelLbl.Text = if v == "All" then "All Rarities" else v
			renderList()
		end, 180)
	end)

	renderList = function()
		paintChips()
		for _, ch in ipairs(list:GetChildren()) do
			if ch:IsA("GuiObject") then
				ch:Destroy()
			end
		end
		local q = string.lower(search.Text)
		local order = 0
		local ids = table.clone(BreedRegistry.OrderedIds)
		table.sort(ids, function(a, b)
			local ra = RARITY_RANK[BreedRegistry.ById[a].Rarity] or 99
			local rb = RARITY_RANK[BreedRegistry.ById[b].Rarity] or 99
			if ra ~= rb then
				return ra < rb
			end
			return a < b
		end)
		for _, id in ipairs(ids) do
			local b = BreedRegistry.ById[id]
			if not b then
				continue
			end
			if rarity ~= "All" and b.Rarity ~= rarity then
				continue
			end
			local hay = string.lower(id .. " " .. tostring(b.DisplayName) .. " " .. tostring(b.DisplayNameTH) .. " " .. tostring(b.Rarity))
			if q ~= "" and not string.find(hay, q, 1, true) then
				continue
			end
			order += 1
			local c = make("Frame", {
				LayoutOrder = order,
				BackgroundColor3 = Color3.new(1, 1, 1),
				BorderSizePixel = 0,
			}, list)
			corner(c, 10)
			grad(c, COL.CardTop, COL.CardBot, 90)
			stroke(c, COL.CardStroke, 1.5)
			local bar = make("Frame", {
				BackgroundColor3 = RARITY_COLORS[b.Rarity] or COL.Gold,
				BorderSizePixel = 0,
				Position = UDim2.fromOffset(8, 8),
				Size = UDim2.new(0, 6, 1, -16),
			}, c)
			corner(bar, 3)
			local hasGender = b.FixedGender ~= "None"
			local nm = make("TextLabel", {
				BackgroundTransparency = 1,
				Position = UDim2.fromOffset(22, 6),
				Size = UDim2.new(1, -112, 0, 24),
				Font = Enum.Font.FredokaOne,
				TextSize = 17,
				TextColor3 = COL.Cream,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				Text = ("[%s] %s"):format(id, tostring(b.DisplayName)),
			}, c)
			textStroke(nm, COL.Outline, 1.2)
			make("TextLabel", {
				BackgroundTransparency = 1,
				Position = UDim2.fromOffset(22, 32),
				Size = UDim2.new(1, -112, 0, 30),
				Font = Enum.Font.GothamBold,
				TextSize = 13,
				TextColor3 = RARITY_COLORS[b.Rarity] or COL.Muted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				Text = ("%s • ★%d • ⚡%d%s"):format(tostring(b.Rarity), b.Stars or 1, b.BasePower or 0, if hasGender then "" else " • no gender"),
			}, c)
			local sb = make("TextButton", {
				Text = "",
				BackgroundTransparency = 1,
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -8, 0.5, 0),
				Size = UDim2.fromOffset(86, 36),
			}, c)
			local inner = button(sb, "SPAWN ×" .. qty, 0, 0, 86, 34, COL.Yellow, { textSize = 15 })
			onClick(inner, function()
				invoke("GivePig", { BreedId = id, Gender = if hasGender then gender else "None" }, qty)
			end)
		end
	end
	search:GetPropertyChangedSignal("Text"):Connect(renderList)
	renderList()
end

-- ============================================================
-- PAGE: ECONOMY & ITEMS
-- ============================================================
pageBuilders.Economy = function(pg: Frame)
	-- Coins
	local c1 = card(pg, "COINS (sent to Mailbox)", 0, 0, 458, 136)
	icon(c1, ICON.Coin, 410, 6, 34)
	for i, amt in ipairs({ 1_000, 10_000, 100_000, 1_000_000 }) do
		local b = button(c1, "+" .. fmtNum(amt), 14 + (i - 1) * 108, 42, 100, 36, COL.Green, { textSize = 18 })
		onClick(b, function()
			invoke("GiveCoins", amt)
		end)
	end
	local cBox = field(c1, "Custom amount...", 14, 88, 300, 36)
	local cSend = button(c1, "SEND", 322, 88, 122, 36, COL.Green)
	onClick(cSend, function()
		local v = tonumber(cBox.Text)
		if v and v >= 1 then
			invoke("GiveCoins", math.floor(v))
		else
			toast("✕ ใส่จำนวนเหรียญที่ถูกต้อง", false)
		end
	end)

	-- Candy canes
	local c2 = card(pg, "CANDY CANES (direct)", 474, 0, 458, 136)
	icon(c2, ICON.CandyCane, 410, 6, 34)
	for i, amt in ipairs({ 100, 1_000, 5_000, 10_000 }) do
		local b = button(c2, "+" .. fmtNum(amt), 14 + (i - 1) * 108, 42, 100, 36, COL.Red, { textSize = 18 })
		onClick(b, function()
			invoke("GiveCandyCanes", amt)
		end)
	end
	local ccBox = field(c2, "Custom amount...", 14, 88, 300, 36)
	local ccSend = button(c2, "SEND", 322, 88, 122, 36, COL.Red)
	onClick(ccSend, function()
		local v = tonumber(ccBox.Text)
		if v and v >= 1 then
			invoke("GiveCandyCanes", math.floor(v))
		else
			toast("✕ ใส่จำนวน Candy Canes ที่ถูกต้อง", false)
		end
	end)

	-- Gifts & passes
	local c3 = card(pg, "GIFTS & PASSES (Mailbox)", 0, 146, CONTENT_W, 96)
	local gm = button(c3, "Gift Mail (+1K & Box)", 14, 46, 200, 38, COL.Blue, { textSize = 16 })
	onClick(gm, function()
		invoke("SendGiftMail")
	end)
	local vip = button(c3, "Send VIP Farm Pass", 222, 46, 190, 38, rgb(132, 78, 186), { textSize = 16 })
	onClick(vip, function()
		invoke("SendPassMail", "VIP Farm Pass")
	end)
	local passBox = field(c3, "Custom pass name...", 422, 46, 340, 38)
	local passSend = button(c3, "SEND PASS", 770, 46, 148, 38, rgb(132, 78, 186), { textSize = 16 })
	onClick(passSend, function()
		local name = string.match(passBox.Text, "^%s*(.-)%s*$") or ""
		invoke("SendPassMail", if name ~= "" then name else "VIP Farm Pass")
	end)

	-- Items
	local c4 = card(pg, "ITEMS (Mailbox)", 0, 252, CONTENT_W, CONTENT_H - 252)
	local itemQty = 5
	local search = field(c4, "Search item (name / ID)...", 260, 6, 330, 32)
	local qtyBtns: { [number]: TextButton } = {}
	local renderItems: () -> ()
	for i, q in ipairs({ 1, 5, 10, 25, 50 }) do
		local b = button(c4, "×" .. q, 600 + (i - 1) * 64, 6, 58, 32, COL.Wood, { textSize = 16 })
		qtyBtns[q] = b
		onClick(b, function()
			itemQty = q
			renderItems()
		end)
	end
	local list = make("ScrollingFrame", {
		Position = UDim2.fromOffset(10, 46),
		Size = UDim2.new(1, -20, 1, -54),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 8,
		ScrollBarImageColor3 = COL.Gold,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
	}, c4)
	make("UIPadding", { PaddingTop = UDim.new(0, 6), PaddingBottom = UDim.new(0, 8), PaddingLeft = UDim.new(0, 6), PaddingRight = UDim.new(0, 12) }, list)
	make("UIGridLayout", {
		CellSize = UDim2.new(0.25, -8, 0, 54),
		CellPadding = UDim2.fromOffset(8, 8),
		SortOrder = Enum.SortOrder.LayoutOrder,
	}, list)
	local itemIds: { string } = adminItemIds()
	renderItems = function()
		for q, b in pairs(qtyBtns) do
			setBtnColor(b, if q == itemQty then COL.Yellow else COL.Wood)
		end
		for _, ch in ipairs(list:GetChildren()) do
			if ch:IsA("GuiObject") then
				ch:Destroy()
			end
		end
		local q = string.lower(search.Text)
		for i, id in ipairs(itemIds) do
			local it = ItemRegistry[id]
			local hay = string.lower(id .. " " .. tostring(it.Name) .. " " .. tostring(it.TH))
			if q ~= "" and not string.find(hay, q, 1, true) then
				continue
			end
			local cell = make("Frame", {
				LayoutOrder = i,
				BackgroundColor3 = COL.SubCard,
				BorderSizePixel = 0,
			}, list)
			corner(cell, 8)
			stroke(cell, COL.CardStroke, 1)
			if type(it.Icon) == "string" then
				icon(cell, it.Icon, 4, 5, 44)
			end
			make("TextLabel", {
				BackgroundTransparency = 1,
				Position = UDim2.fromOffset(52, 4),
				Size = UDim2.new(1, -112, 0, 22),
				Font = Enum.Font.GothamBold,
				TextSize = 13,
				TextColor3 = COL.Cream,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				Text = tostring(it.Name),
			}, cell)
			make("TextLabel", {
				BackgroundTransparency = 1,
				Position = UDim2.fromOffset(52, 26),
				Size = UDim2.new(1, -112, 0, 20),
				Font = Enum.Font.GothamMedium,
				TextSize = 12,
				TextColor3 = COL.Muted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				Text = id,
			}, cell)
			local holder = make("Frame", {
				BackgroundTransparency = 1,
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -6, 0.5, 0),
				Size = UDim2.fromOffset(54, 34),
			}, cell)
			local gb = button(holder, "+" .. itemQty, 0, 0, 54, 32, rgb(132, 78, 186), { textSize = 15 })
			onClick(gb, function()
				invoke("GiveItem", id, itemQty)
			end)
		end
	end
	search:GetPropertyChangedSignal("Text"):Connect(renderItems)
	renderItems()
end

-- ============================================================
-- PAGE: EVENT CONTROLS
-- ============================================================
pageBuilders.Events = function(pg: Frame)
	local c1 = card(pg, "SANTA SLEIGH EVENT", 0, 0, CONTENT_W, 220)
	icon(c1, ICON.Sleigh, CONTENT_W - 86, 4, 70)
	local stLbl = label(c1, "State: --", 16, 40, 700, 26, 19, COL.Cream, Enum.Font.FredokaOne)
	textStroke(stLbl, COL.Outline, 1.2)
	table.insert(liveUpdaters, function()
		local st, endsAt = santaState()
		local now = Workspace:GetServerTimeNow()
		local rem = if endsAt then math.max(0, math.floor(endsAt - now)) else nil
		local nextStart = ReplicatedStorage:GetAttribute("SantaEvent_NextStart")
		local nextTxt = ""
		if type(nextStart) == "number" and st == "Waiting" then
			local s = math.max(0, math.floor(nextStart - now))
			nextTxt = ("  •  next run in %d:%02d"):format(s // 60, s % 60)
		end
		stLbl.Text = ("State: %s%s%s"):format(st, if rem then (" (%d:%02d left)"):format(rem // 60, rem % 60) else "", nextTxt)
		stLbl.TextColor3 = if santaIsOn() then COL.Gold else COL.Cream
	end)
	label(c1, "Force start now (duration):", 16, 72, 400, 22, 16, COL.Cream, Enum.Font.FredokaOne)
	for i, d in ipairs({ 60, 180, 300, 600 }) do
		local b = button(c1, ("START %d MIN"):format(d // 60), 14 + (i - 1) * 150, 98, 142, 38, COL.Red, { icon = ICON.Sleigh, textSize = 16 })
		onClick(b, function()
			invoke("SantaEventStart", d)
		end)
	end
	local stop = button(c1, "STOP SLEIGH", 614, 98, 160, 38, COL.Orange)
	onClick(stop, function()
		invoke("SantaEventStop")
	end)
	label(c1, "Schedule next run in (minutes):", 16, 146, 320, 22, 16, COL.Cream, Enum.Font.FredokaOne)
	local minBox = field(c1, "e.g. 5", 16, 172, 120, 36)
	local durBox = field(c1, "duration sec (180)", 144, 172, 190, 36)
	local sch = button(c1, "SCHEDULE", 342, 172, 160, 36, COL.Blue)
	onClick(sch, function()
		local m = tonumber(minBox.Text)
		if not m or m < 0 then
			toast("✕ ใส่จำนวนนาทีที่ถูกต้อง", false)
			return
		end
		invoke("SantaEventSchedule", m, tonumber(durBox.Text))
	end)

	local c2 = card(pg, "PLAZA STATE", 0, 230, 458, 120)
	makePlazaToggle(c2, 14, 54, 430, 44)

	local c3 = card(pg, "CHRISTMAS EVENT & BOOSTERS", 474, 230, 458, 120)
	local t1 = button(c3, "EVENT ON / OFF", 14, 48, 210, 36, COL.Green, { icon = ICON.XmasTree, textSize = 16 })
	disable(t1, NO_SYSTEM .. " (สวิตช์เปิด/ปิดอีเวนต์ทั้งหมด)")
	local t2 = button(c3, "SERVER BOOSTERS", 232, 48, 212, 36, COL.Yellow, { icon = ICON.ServerSpeed, textSize = 16 })
	disable(t2, NO_SYSTEM .. " (บูสเตอร์ทั้งเซิร์ฟ)")
	label(c3, "รอบซานต้าเปิดอัตโนมัติทุก 30 นาที (ChristmasEventServer)", 16, 90, 430, 20, 13, COL.Muted)

	local c4 = card(pg, "CHAT COMMANDS (still available)", 0, 360, CONTENT_W, 130)
	local help = label(c4, "", 16, 38, CONTENT_W - 32, 86, 14, COL.Cream, Enum.Font.GothamMedium)
	help.TextWrapped = true
	help.TextYAlignment = Enum.TextYAlignment.Top
	help.TextTruncate = Enum.TextTruncate.None
	help.Text = "/admin (F2)  •  /santaevent [sec]  •  /santaevent stop  •  /santaevent in <min> [sec]  •  /plaza on | off | toggle\n"
		.. "!givecoins [player] <amount>  •  !givepig [player] <BreedId> [qty]  •  !giveitem [player] <ItemId> [qty]  •  !sendpass [player] <name>  •  !birth [player]"

	pageOnShow.Events = refreshPlaza
end

-- ============================================================
-- PAGE: SERVER SETTINGS (farm tools for target + balance report)
-- ============================================================
pageBuilders.Server = function(pg: Frame)
	local c1 = card(pg, "FARM TOOLS (target player)", 0, 0, CONTENT_W, 170)
	local tools = {
		{ "GROW ALL PIGS ADULT", "GrowAllAdult", COL.Orange },
		{ "FULL CARE & HEAL ALL", "FullCareAll", COL.Green },
		{ "INSTANT PIGLET BIRTH", "InstantBirth", rgb(220, 80, 140) },
		{ "RUSH EXPEDITIONS", "RushExpeditions", rgb(30, 160, 186) },
		{ "RUSH CO-OP / BOSS", "RushCoop", rgb(132, 78, 210) },
		{ "RESET FARM COOLDOWNS", "ResetCooldowns", COL.Red },
	}
	for i, t in ipairs(tools) do
		local col = (i - 1) % 3
		local row = (i - 1) // 3
		local b = button(c1, t[1], 14 + col * 304, 44 + row * 58, 296, 48, t[3], { textSize = 18 })
		onClick(b, function()
			invoke(t[2])
		end)
	end

	local c2 = card(pg, "GAME BALANCE REPORT", 0, 180, 610, 310)
	local load = button(c2, "LOAD REPORT", 440, 6, 156, 32, COL.Blue, { textSize = 16 })
	local defs = {
		{ "Pigs", "Total Pigs" },
		{ "Power", "Median / Max Power" },
		{ "Sink", "Sink Ratio %" },
		{ "Coins", "Coins + / -" },
		{ "Act", "Exp / Reroll / Breed" },
		{ "Note", "Status" },
	}
	local vals: { [string]: TextLabel } = {}
	for i, d in ipairs(defs) do
		local col = (i - 1) % 3
		local row = (i - 1) // 3
		local tile = subCard(c2, 14 + col * 196, 46 + row * 76, 188, 68)
		label(tile, d[2], 10, 6, 170, 18, 13, COL.Gold, Enum.Font.GothamBold)
		local v = label(tile, "—", 10, 26, 170, 34, 20, COL.Cream, Enum.Font.FredokaOne)
		vals[d[1]] = v
	end
	local rec = label(c2, "กด LOAD REPORT เพื่อดูรายงานสมดุลเกมล่าสุด", 16, 204, 578, 96, 14, COL.Cream, Enum.Font.GothamMedium)
	rec.TextWrapped = true
	rec.TextYAlignment = Enum.TextYAlignment.Top
	rec.TextTruncate = Enum.TextTruncate.None
	local function fetch()
		local ok, rep = invoke("BalanceReport", nil, nil, true)
		if ok and type(rep) == "table" then
			vals.Pigs.Text = tostring(rep.TotalPigs or 0)
			vals.Power.Text = ("%d / %d"):format(rep.MedianPower or 0, rep.MaxPower or 0)
			vals.Sink.Text = ("%.1f%%"):format(rep.SinkRatioPct or 0)
			vals.Coins.Text = ("+%s / -%s"):format(fmtNum(rep.CoinsEarned or 0), fmtNum(rep.CoinsSunk or 0))
			vals.Act.Text = ("%d / %d / %d"):format(rep.ExpeditionsStarted or 0, rep.RerollsCount or 0, rep.BreedsBorn or 0)
			vals.Note.Text = "Live OK"
			rec.Text = "• "
				.. (if type(rep.Recommendations) == "table" and #rep.Recommendations > 0 then table.concat(rep.Recommendations, "\n• ") else "สมดุลปกติ ไม่มีคำเตือน")
			pushLog("BalanceReport", "-", true, "loaded")
		else
			vals.Note.Text = "Error"
			toast("✕ โหลดรายงานไม่สำเร็จ", false)
		end
	end
	onClick(load, fetch)

	local c3 = card(pg, "SERVER CONTROL", 620, 180, 312, 310)
	local infoLbl = label(c3, "", 16, 40, 280, 100, 14, COL.Cream, Enum.Font.GothamMedium)
	infoLbl.TextWrapped = true
	infoLbl.TextYAlignment = Enum.TextYAlignment.Top
	infoLbl.TextTruncate = Enum.TextTruncate.None
	infoLbl.Text = ("JobId: %s\nPlaceId: %d • v%d\nRole: %s"):format(
		if game.JobId ~= "" then game.JobId else "Studio",
		game.PlaceId,
		game.PlaceVersion,
		roleName()
	)
	local r1 = button(c3, "REBOOT SERVER", 16, 148, 280, 36, COL.DarkRed, { icon = ICON.Reboot, textSize = 17 })
	local r2 = button(c3, "FORCE SAVE ALL", 16, 192, 280, 36, COL.Green, { icon = ICON.SaveData, textSize = 17 })
	local r3 = button(c3, "BROADCAST", 16, 236, 280, 36, COL.Orange, { icon = ICON.Broadcast, textSize = 17 })
	onClick(r1, askReboot)
	disable(r2, NO_SYSTEM .. " (บังคับเซฟข้อมูลทุกคน)")
	onClick(r3, function()
		showTab("Players")
		focusAnnouncement()
	end)
end

-- ============================================================
-- PAGE: COMMAND LOGS (client session log)
-- ============================================================
pageBuilders.Logs = function(pg: Frame)
	local c = card(pg, "COMMAND LOGS (this session)", 0, 0, CONTENT_W, CONTENT_H)
	local clear = button(c, "CLEAR", CONTENT_W - 130, 6, 114, 32, COL.Wood, { textSize = 16 })
	local list = make("ScrollingFrame", {
		Position = UDim2.fromOffset(12, 46),
		Size = UDim2.new(1, -24, 1, -56),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 8,
		ScrollBarImageColor3 = COL.Gold,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
	}, c)
	make("UIListLayout", { Padding = UDim.new(0, 4), SortOrder = Enum.SortOrder.LayoutOrder }, list)
	make("UIPadding", { PaddingTop = UDim.new(0, 6), PaddingBottom = UDim.new(0, 8), PaddingLeft = UDim.new(0, 6), PaddingRight = UDim.new(0, 12) }, list)
	refreshLogs = function()
		for _, ch in ipairs(list:GetChildren()) do
			if ch:IsA("GuiObject") then
				ch:Destroy()
			end
		end
		if #logRows == 0 then
			label(list, "ยังไม่มีคำสั่งในรอบนี้ — คำสั่งที่ส่งจากแผงนี้จะแสดงที่นี่ (เก็บเฉพาะในเครื่อง)", 8, 0, 860, 30, 15, COL.Muted)
			return
		end
		for i, r in ipairs(logRows) do
			local row = make("Frame", {
				LayoutOrder = i,
				Size = UDim2.new(1, 0, 0, 30),
				BackgroundColor3 = if i % 2 == 0 then COL.SubCard else rgb(84, 52, 26),
				BorderSizePixel = 0,
			}, list)
			corner(row, 6)
			label(row, r.t, 8, 0, 70, 30, 14, COL.Muted, Enum.Font.GothamBold)
			label(row, if r.ok then "✓" else "✕", 80, 0, 20, 30, 16, if r.ok then COL.Green else COL.Red, Enum.Font.GothamBold)
			label(row, r.action, 104, 0, 190, 30, 14, COL.Gold, Enum.Font.GothamBold)
			label(row, r.target, 298, 0, 150, 30, 14, COL.Cream, Enum.Font.GothamBold)
			label(row, r.msg, 452, 0, 420, 30, 13, COL.Cream, Enum.Font.GothamMedium)
		end
	end
	onClick(clear, function()
		table.clear(logRows)
		refreshLogs()
	end)
	refreshLogs()
end

-- ============================================================
-- OPEN / CLOSE
-- ============================================================
local function isAdmin(): boolean
	return player:GetAttribute("IsGameAdmin") == true
end

local function closeOthers()
	local legacy = playerGui:FindFirstChild("RewardsAndAdminUI")
	if legacy then
		for _, n in ipairs({ "MailModal", "RewardsModal", "AdminModal" }) do
			local m = legacy:FindFirstChild(n)
			if m and m:IsA("GuiObject") then
				m.Visible = false
			end
		end
	end
end

local function openConsole()
	if not isAdmin() then
		return
	end
	closeOthers()
	refit()
	screen.Enabled = true
	popScale.Scale = 0.9
	TweenService:Create(popScale, TweenInfo.new(0.22, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
	loggedLbl.Text = ("Logged in as:\n%s • %s"):format(player.DisplayName, roleName())
	if not Players:GetPlayerByUserId(selectedId) then
		setTarget(player)
	end
	showTab(activeTab)
	for _, fn in ipairs(targetListeners) do
		task.spawn(fn)
	end
	refreshPlaza()
end

local function closeConsole()
	screen.Enabled = false
	closeDropdown()
	hideTip()
end

closeBtn.Activated:Connect(closeConsole)

UserInputService.InputBegan:Connect(function(input, gp)
	if input.KeyCode == Enum.KeyCode.F2 then
		if gp and UserInputService:GetFocusedTextBox() then
			return
		end
		if screen.Enabled then
			closeConsole()
		else
			openConsole()
		end
	elseif input.KeyCode == Enum.KeyCode.Escape and screen.Enabled then
		if ddLayer.Visible then
			closeDropdown()
		else
			closeConsole()
		end
	end
end)

if rOpenAdmin then
	rOpenAdmin.OnClientEvent:Connect(openConsole)
end

player:GetAttributeChangedSignal("IsGameAdmin"):Connect(function()
	if not isAdmin() then
		closeConsole()
	end
end)

ReplicatedStorage:GetAttributeChangedSignal("SantaEvent_State"):Connect(function()
	if screen.Enabled then
		task.delay(1.5, refreshPlaza)
	end
end)

-- ============================================================
-- LIVE FOOTER (Server • FPS • Ping • Players)
-- ============================================================
local frames = 0
RunService.Heartbeat:Connect(function()
	frames += 1
end)

local function playersText(): string
	local slots = ReplicatedStorage:FindFirstChild("ServerSlots")
	if slots then
		local st = slots:GetAttribute("StatusText")
		if type(st) == "string" and st ~= "" then
			return st
		end
	end
	return ("Players: %d / %d"):format(#Players:GetPlayers(), Players.MaxPlayers)
end

task.spawn(function()
	local last = os.clock()
	while true do
		task.wait(0.5)
		local now = os.clock()
		local fps = math.floor(frames / math.max(0.001, now - last) + 0.5)
		frames = 0
		last = now
		if screen.Enabled then
			local ping = 0
			pcall(function()
				ping = math.floor(player:GetNetworkPing() * 1000 + 0.5)
			end)
			local jid = if game.JobId ~= "" then string.sub(game.JobId, 1, 6) else "Studio"
			footerLbl.Text = ("Server: #%s  •  FPS: %d  •  Ping: %d ms  •  %s"):format(jid, fps, ping, playersText())
			for _, fn in ipairs(liveUpdaters) do
				pcall(fn)
			end
		end
	end
end)

for _, fn in ipairs(targetListeners) do
	task.spawn(fn)
end
