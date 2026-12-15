--!strict
--[[ [FarmLevel 2026-12-15] FarmLevelUI — เลเวลฟาร์มของผู้เล่น (Cozy Valley: cream panel + wood stroke ตาม GEMINI.md)
  - HudWidget : ป้ายเลเวล + แถบ EXP ใต้แถบเหรียญ/ลูกอม/ฟาร์ม (RightResourceBars) มุมขวาบน — กดเพื่อเปิด InfoPanel
  - ป้าย "+N EXP" ลอยขึ้นพร้อมไอคอนแหล่งที่มา
  - LevelUpPopup : ฉลองเลเวลอัป (แสงแฉก + เลเวลใหม่ + รางวัล)
  - InfoPanel : เลเวล/ฉายา, EXP ที่ต้องใช้, วิธีได้ EXP, รางวัลเลเวลถัดไป
  ข้อมูล: attribute FarmExpLevel / FarmExp / FarmExpToNext (server: FarmLevelService), Remotes.FarmLevelEvent
  HudLayoutGuard: CHROME {FarmLevelUI, HudWidget} / PANELS {FarmLevelUI, InfoPanel}
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local ConfigFolder = Shared:WaitForChild("Config")
local Cfg = require(ConfigFolder:WaitForChild("FarmLevelConfig"))
local okItems, ItemRegistry = pcall(require, ConfigFolder:WaitForChild("ItemRegistry"))
local okL10n, L10n = pcall(require, ConfigFolder:WaitForChild("Localization"))

local ICON = Cfg.Icons
local COIN_ICON = "rbxassetid://104597690185667"
local CREAM_T = Color3.fromRGB(255, 248, 230)
local CREAM_B = Color3.fromRGB(246, 230, 198)
local WOOD = Color3.fromRGB(132, 74, 34)
local WOOD_DARK = Color3.fromRGB(72, 38, 16)
local TEXT_BROWN = Color3.fromRGB(88, 48, 20)
local BAR_BG = Color3.fromRGB(226, 202, 166)
local BAR_T = Color3.fromRGB(150, 228, 96)
local BAR_B = Color3.fromRGB(62, 168, 70)
local GOLD = Color3.fromRGB(255, 214, 72)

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

-- ------------------------------------------------------------------ builders
local function corner(p: Instance, r: number)
	local c = Instance.new("UICorner"); c.CornerRadius = UDim.new(0, r); c.Parent = p
	return c
end
local function stroke(p: Instance, color: Color3, t: number, border: boolean?)
	local s = Instance.new("UIStroke"); s.Color = color; s.Thickness = t
	if border then s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border end
	s.Parent = p
	return s
end
local function vgrad(p: Instance, a: Color3, b: Color3)
	local g = Instance.new("UIGradient"); g.Color = ColorSequence.new(a, b); g.Rotation = 90; g.Parent = p
	return g
end
local function text(parent: Instance, props: { [string]: any }): TextLabel
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.Font = Enum.Font.GothamBold
	l.TextColor3 = TEXT_BROWN
	l.TextScaled = true
	l.TextWrapped = true -- TextWrapped=false ปิด TextScaled เองใน Studio ปัจจุบัน → ตัวหนังสือเล็ก 8px
	for k, v in pairs(props) do
		if k ~= "MaxText" then (l :: any)[k] = v end
	end
	if props.MaxText then
		local c = Instance.new("UITextSizeConstraint"); c.MaxTextSize = props.MaxText; c.MinTextSize = 8; c.Parent = l
	end
	l.Parent = parent
	return l
end
local function image(parent: Instance, img: string, size: UDim2, pos: UDim2, anchor: Vector2?): ImageLabel
	local i = Instance.new("ImageLabel")
	i.BackgroundTransparency = 1
	i.Image = img
	i.Size = size
	i.Position = pos
	i.AnchorPoint = anchor or Vector2.zero
	i.ScaleType = Enum.ScaleType.Fit
	i.Parent = parent
	return i
end
local function panelFrame(parent: Instance, name: string, size: UDim2): Frame
	local f = Instance.new("Frame")
	f.Name = name
	f.Size = size
	f.BackgroundColor3 = CREAM_T
	f.BorderSizePixel = 0
	corner(f, 18)
	stroke(f, WOOD, 4, true)
	vgrad(f, CREAM_T, CREAM_B)
	f.Parent = parent
	return f
end
local function makeBar(parent: Instance, size: UDim2, pos: UDim2): (Frame, Frame, TextLabel)
	local bar = Instance.new("Frame")
	bar.Name = "ExpBar"
	bar.Size = size
	bar.Position = pos
	bar.BackgroundColor3 = BAR_BG
	bar.BorderSizePixel = 0
	bar.ClipsDescendants = false
	corner(bar, 8)
	stroke(bar, WOOD, 2, true)
	bar.Parent = parent
	local fill = Instance.new("Frame")
	fill.Name = "Fill"
	fill.Size = UDim2.fromScale(0, 1)
	fill.BackgroundColor3 = BAR_T
	fill.BorderSizePixel = 0
	corner(fill, 8)
	vgrad(fill, BAR_T, BAR_B)
	fill.Parent = bar
	local shine = Instance.new("Frame")
	shine.Name = "Shine"
	shine.Size = UDim2.new(1, -6, 0.32, 0)
	shine.Position = UDim2.fromOffset(3, 2)
	shine.BackgroundColor3 = Color3.new(1, 1, 1)
	shine.BackgroundTransparency = 0.6
	shine.BorderSizePixel = 0
	corner(shine, 6)
	shine.Parent = fill
	local lbl = text(bar, {
		Name = "Value", Size = UDim2.fromScale(1, 1), Text = "", ZIndex = 3,
		TextColor3 = Color3.new(1, 1, 1), Font = Enum.Font.GothamBlack, MaxText = 14,
	})
	stroke(lbl, WOOD_DARK, 2)
	return bar, fill, lbl
end

-- ------------------------------------------------------------------ screen
local old = playerGui:FindFirstChild("FarmLevelUI")
if old then old:Destroy() end
local screen = Instance.new("ScreenGui")
screen.Name = "FarmLevelUI"
screen.ResetOnSpawn = false
screen.DisplayOrder = 22
screen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
screen.Parent = playerGui

-- popups above every window (level up / +EXP)
local fxScreen = Instance.new("ScreenGui")
fxScreen.Name = "FarmLevelFX"
fxScreen.ResetOnSpawn = false
fxScreen.DisplayOrder = 70
fxScreen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
fxScreen.Parent = playerGui

-- ------------------------------------------------------------------ HUD widget
local W, H = 232, 58
local widget = Instance.new("TextButton")
widget.Name = "HudWidget"
widget.Text = ""
widget.AutoButtonColor = false
widget.AnchorPoint = Vector2.new(1, 0)
widget.Size = UDim2.fromOffset(W, H)
widget.Position = UDim2.new(1, -18, 0, 200)
widget.BackgroundTransparency = 1
widget.Parent = screen
local widgetScale = Instance.new("UIScale")
widgetScale.Parent = widget

local shell = Instance.new("Frame")
shell.Name = "Shell"
shell.Size = UDim2.new(1, -26, 1, -6)
shell.Position = UDim2.fromOffset(26, 3)
shell.BackgroundColor3 = CREAM_T
shell.BorderSizePixel = 0
corner(shell, 16)
stroke(shell, Color3.fromRGB(164, 118, 78), 2.4, true)
vgrad(shell, CREAM_T, CREAM_B)
shell.Parent = widget

local titleLbl = text(shell, {
	Name = "Title", Size = UDim2.new(1, -50, 0, 20), Position = UDim2.fromOffset(44, 4),
	TextXAlignment = Enum.TextXAlignment.Left, Font = Enum.Font.GothamBlack, MaxText = 15, Text = "",
})
local _, hudFill, hudValue = makeBar(shell, UDim2.new(1, -54, 0, 20), UDim2.fromOffset(44, 26))

local badge = image(widget, ICON.Badge, UDim2.fromOffset(64, 64), UDim2.fromOffset(-6, -5))
badge.Name = "Badge"
badge.ZIndex = 4
local badgeNum = text(badge, {
	Name = "Num", Size = UDim2.fromOffset(40, 22), Position = UDim2.new(0.5, 0, 1, -12), AnchorPoint = Vector2.new(0.5, 0.5),
	Text = "1", TextColor3 = Color3.new(1, 1, 1), Font = Enum.Font.GothamBlack, MaxText = 20, ZIndex = 5,
})
stroke(badgeNum, WOOD_DARK, 2.6)
local badgeScale = Instance.new("UIScale")
badgeScale.Parent = badge

-- follow the coin/candy/farm pills (top-right) so the widget sits right under them on every screen
local function hudAnchor(): GuiObject?
	local hud = playerGui:FindFirstChild("HappyPigGameHUD")
	local r = hud and hud:FindFirstChild("RightResourceBars")
	return if r and r:IsA("GuiObject") then r else nil
end
local hooked: GuiObject? = nil
local function layoutWidget()
	local r = hudAnchor()
	if not r then return end
	local sc = r:FindFirstChildWhichIsA("UIScale")
	local k = if sc then sc.Scale else 1
	widgetScale.Scale = k
	local p, s = r.AbsolutePosition, r.AbsoluteSize
	-- same inset space as HappyPigGameHUD (IgnoreGuiInset=false)
	local hud = r:FindFirstAncestorWhichIsA("ScreenGui")
	screen.IgnoreGuiInset = if hud then hud.IgnoreGuiInset else false
	widget.Position = UDim2.fromOffset(math.floor(p.X + s.X), math.floor(p.Y + s.Y + 8 * k))
end
local function hookAnchor()
	local r = hudAnchor()
	if not r or r == hooked then return end
	hooked = r
	r:GetPropertyChangedSignal("AbsolutePosition"):Connect(layoutWidget)
	r:GetPropertyChangedSignal("AbsoluteSize"):Connect(layoutWidget)
	local sc = r:FindFirstChildWhichIsA("UIScale")
	if sc then sc:GetPropertyChangedSignal("Scale"):Connect(layoutWidget) end
	layoutWidget()
end
task.spawn(function()
	for _ = 1, 120 do
		hookAnchor()
		if hooked then break end
		task.wait(1)
	end
end)
screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(layoutWidget)

-- ------------------------------------------------------------------ state + refresh
local shownLevel = 0
local function readState()
	local lv = tonumber(player:GetAttribute("FarmExpLevel")) or 1
	local xp = tonumber(player:GetAttribute("FarmExp")) or 0
	local need = tonumber(player:GetAttribute("FarmExpToNext")) or Cfg.ExpToNext(lv)
	return lv, xp, need
end
local function ratio(xp: number, need: number): number
	if need <= 0 then return 1 end
	return math.clamp(xp / need, 0, 1)
end
local function valueText(lv: number, xp: number, need: number): string
	if lv >= Cfg.MaxLevel then return "MAX" end
	return ("%s / %s EXP"):format(fmt(xp), fmt(need))
end

local infoRefresh: (() -> ())? = nil
local function refreshHud(animate: boolean?)
	local lv, xp, need = readState()
	titleLbl.Text = tr("เลเวลฟาร์ม ", "Farm Level ") .. lv
	badgeNum.Text = tostring(lv)
	hudValue.Text = valueText(lv, xp, need)
	local goal = UDim2.fromScale(ratio(xp, need), 1)
	if animate then
		if lv > shownLevel and shownLevel > 0 then
			hudFill.Size = UDim2.fromScale(0, 1)
		end
		TweenService:Create(hudFill, TweenInfo.new(0.45, Enum.EasingStyle.Quad), { Size = goal }):Play()
	else
		hudFill.Size = goal
	end
	shownLevel = lv
	if infoRefresh then infoRefresh() end
end
refreshHud(false)
for _, a in ipairs({ "FarmExpLevel", "FarmExp", "FarmExpToNext" }) do
	player:GetAttributeChangedSignal(a):Connect(function() refreshHud(true) end)
end
player:GetAttributeChangedSignal("Language"):Connect(function() refreshHud(false) end)

local function pulse(obj: UIScale, peak: number)
	obj.Scale = 1
	local up = TweenService:Create(obj, TweenInfo.new(0.12, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Scale = peak })
	up:Play()
	up.Completed:Connect(function()
		TweenService:Create(obj, TweenInfo.new(0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
	end)
end

-- ------------------------------------------------------------------ +EXP popups
local popupSlot = 0
local function showExpPopup(info: { [string]: any })
	local amount = tonumber(info.Amount) or 0
	if amount <= 0 then return end
	popupSlot = (popupSlot + 1) % 4
	local wPos, wSize = widget.AbsolutePosition, widget.AbsoluteSize
	fxScreen.IgnoreGuiInset = screen.IgnoreGuiInset -- same space as the widget
	local holder = Instance.new("Frame")
	holder.Name = "ExpPopup"
	holder.BackgroundTransparency = 1
	holder.AnchorPoint = Vector2.new(1, 0)
	holder.Size = UDim2.fromOffset(150, 34)
	local startY = wPos.Y + wSize.Y + 4 + popupSlot * 8
	holder.Position = UDim2.fromOffset(wPos.X + wSize.X - 4, startY)
	holder.Parent = fxScreen
	local sc = Instance.new("UIScale"); sc.Scale = 0.6; sc.Parent = holder
	local iconImg = image(holder, ICON[info.Icon] or ICON.ExpOrb, UDim2.fromOffset(32, 32), UDim2.new(1, -150, 0, 1))
	local lbl = text(holder, {
		Size = UDim2.new(1, -36, 1, 0), Position = UDim2.fromOffset(36, 0), TextXAlignment = Enum.TextXAlignment.Left,
		Text = ("+%d EXP"):format(amount), TextColor3 = GOLD, Font = Enum.Font.GothamBlack, MaxText = 24,
	})
	local st = stroke(lbl, WOOD_DARK, 2.6)
	TweenService:Create(sc, TweenInfo.new(0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
	pulse(badgeScale, 1.18)
	task.delay(0.55, function()
		local ti = TweenInfo.new(1.0, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
		TweenService:Create(holder, ti, { Position = UDim2.fromOffset(wPos.X + wSize.X - 4, startY + 40) }):Play()
		TweenService:Create(lbl, ti, { TextTransparency = 1 }):Play()
		TweenService:Create(st, ti, { Transparency = 1 }):Play()
		TweenService:Create(iconImg, ti, { ImageTransparency = 1 }):Play()
		task.delay(1.05, function() holder:Destroy() end)
	end)
end

-- ------------------------------------------------------------------ level-up celebration
local function itemInfo(id: string): (string, string)
	local it = okItems and ItemRegistry[id]
	if type(it) == "table" then
		return (it.Icon ~= nil and it.Icon ~= "" and it.Icon or ICON.RewardChest), tr(it.TH or it.Name or id, it.Name or id)
	end
	return ICON.RewardChest, id
end

local function rewardChip(parent: Instance, img: string, label: string, order: number)
	local chip = Instance.new("Frame")
	chip.Name = "Chip"
	chip.LayoutOrder = order
	chip.Size = UDim2.fromOffset(84, 92)
	chip.BackgroundColor3 = Color3.fromRGB(255, 252, 242)
	chip.BorderSizePixel = 0
	corner(chip, 14)
	stroke(chip, Color3.fromRGB(196, 150, 100), 2, true)
	chip.Parent = parent
	image(chip, img, UDim2.fromOffset(54, 54), UDim2.new(0.5, 0, 0, 6), Vector2.new(0.5, 0))
	text(chip, { Size = UDim2.new(1, -6, 0, 24), Position = UDim2.new(0, 3, 1, -28), Text = label,
		Font = Enum.Font.GothamBlack, MaxText = 16 })
	return chip
end

local levelQueue: { { [string]: any } } = {}
local levelBusy = false
local fanfare: Sound? = nil
local function playFanfare()
	if not fanfare then
		-- ใช้เสียงที่มีอยู่ในเกมถ้ามี (SoundService.LevelUp / UI.LevelUp) ไม่มีก็เงียบ
		local s = SoundService:FindFirstChild("LevelUp", true)
		if s and s:IsA("Sound") then fanfare = s end
	end
	if fanfare then pcall(function() SoundService:PlayLocalSound(fanfare :: Sound) end) end
end

local function loadingVisible(): boolean
	local g = playerGui:FindFirstChild("HappyPigLoadingScreen")
	if not g or not g:IsA("ScreenGui") or not g.Enabled then return false end
	for _, child in g:GetChildren() do
		if child:IsA("GuiObject") and child.Visible then return true end
	end
	return false
end

local function showLevelUp(info: { [string]: any }, done: () -> ())
	-- รอให้ผ่านหน้า Loading ก่อน (ไม่งั้นป้ายจะซ่อนอยู่ใต้หน้า Loading)
	local waitStart = os.clock()
	while loadingVisible() and os.clock() - waitStart < 300 do task.wait(0.5) end
	local lv = tonumber(info.Level) or 1
	local dim = Instance.new("TextButton")
	dim.Name = "LevelUpPopup"
	dim.Text = ""
	dim.AutoButtonColor = false
	dim.Size = UDim2.new(1, 0, 1, 80)
	dim.Position = UDim2.fromOffset(0, -80) -- cover the top-bar inset too
	dim.BackgroundColor3 = Color3.fromRGB(30, 16, 6)
	dim.BackgroundTransparency = 1
	dim.Parent = fxScreen
	TweenService:Create(dim, TweenInfo.new(0.25), { BackgroundTransparency = 0.45 }):Play()

	local root = Instance.new("Frame")
	root.Name = "Root"
	root.AnchorPoint = Vector2.new(0.5, 0.5)
	root.Position = UDim2.new(0.5, 0, 0.5, 40)
	root.Size = UDim2.fromOffset(440, 470)
	root.BackgroundTransparency = 1
	root.Parent = dim
	local rootScale = Instance.new("UIScale"); rootScale.Scale = 0.3; rootScale.Parent = root
	local function fit()
		local vs = fxScreen.AbsoluteSize
		return math.clamp(math.min(vs.X / 470, vs.Y / 500), 0.55, 1)
	end
	local target = fit()
	TweenService:Create(rootScale, TweenInfo.new(0.45, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = target }):Play()

	local burst = image(root, ICON.LevelUpBurst, UDim2.fromOffset(340, 340), UDim2.new(0.5, 0, 0, 110), Vector2.new(0.5, 0.5))
	burst.ZIndex = 1
	local burstScale = Instance.new("UIScale"); burstScale.Parent = burst
	local t0 = os.clock()
	local spin: RBXScriptConnection? = RunService.RenderStepped:Connect(function()
		burstScale.Scale = 1 + 0.05 * math.sin((os.clock() - t0) * 4)
	end)

	local card = panelFrame(root, "Card", UDim2.fromOffset(420, 270))
	card.AnchorPoint = Vector2.new(0.5, 0)
	card.Position = UDim2.new(0.5, 0, 0, 190)
	card.ZIndex = 2
	local bigBadge = image(root, ICON.Badge, UDim2.fromOffset(150, 150), UDim2.new(0.5, 0, 0, 120), Vector2.new(0.5, 0.5))
	bigBadge.ZIndex = 3
	local num = text(bigBadge, { Size = UDim2.fromOffset(80, 40), Position = UDim2.new(0.5, 0, 1, -24), AnchorPoint = Vector2.new(0.5, 0.5),
		Text = tostring(lv), TextColor3 = Color3.new(1, 1, 1), Font = Enum.Font.GothamBlack, MaxText = 36, ZIndex = 4 })
	stroke(num, WOOD_DARK, 3.5)
	local head = text(root, { Size = UDim2.fromOffset(400, 48), Position = UDim2.new(0.5, 0, 0, 0), AnchorPoint = Vector2.new(0.5, 0),
		Text = "LEVEL UP!", TextColor3 = GOLD, Font = Enum.Font.FredokaOne, MaxText = 46, ZIndex = 4 })
	stroke(head, WOOD_DARK, 4)

	text(card, { Size = UDim2.new(1, -24, 0, 30), Position = UDim2.fromOffset(12, 14), Text = tr("เลเวลฟาร์ม ", "Farm Level ") .. lv,
		Font = Enum.Font.GothamBlack, MaxText = 26, ZIndex = 3 })
	local sub = if info.NewTitle then tr("ฉายาใหม่: ", "New title: ") .. tr(info.TitleTH or "", info.TitleEN or "")
		else tr("รางวัลเลเวลอัป", "Level-up rewards")
	text(card, { Size = UDim2.new(1, -24, 0, 22), Position = UDim2.fromOffset(12, 46), Text = sub,
		TextColor3 = Color3.fromRGB(150, 96, 50), MaxText = 18, ZIndex = 3 })

	local row = Instance.new("Frame")
	row.Name = "Rewards"
	row.BackgroundTransparency = 1
	row.Size = UDim2.new(1, -24, 0, 96)
	row.Position = UDim2.fromOffset(12, 76)
	row.ZIndex = 3
	row.Parent = card
	local list = Instance.new("UIListLayout")
	list.FillDirection = Enum.FillDirection.Horizontal
	list.HorizontalAlignment = Enum.HorizontalAlignment.Center
	list.Padding = UDim.new(0, 8)
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Parent = row
	rewardChip(row, COIN_ICON, "+" .. fmt(tonumber(info.Coins) or 0), 0)
	local order = 1
	if type(info.Items) == "table" then
		for id, qty in pairs(info.Items) do
			local img = itemInfo(id)
			rewardChip(row, img, "x" .. tostring(qty), order)
			order += 1
		end
	end

	local btn = Instance.new("TextButton")
	btn.Name = "Claim"
	btn.AnchorPoint = Vector2.new(0.5, 1)
	btn.Position = UDim2.new(0.5, 0, 1, -14)
	btn.Size = UDim2.fromOffset(200, 50)
	btn.BackgroundColor3 = Color3.fromRGB(96, 196, 84)
	btn.Text = tr("เยี่ยมเลย!", "Awesome!")
	btn.Font = Enum.Font.GothamBlack
	btn.TextScaled = true
	btn.TextColor3 = Color3.new(1, 1, 1)
	btn.ZIndex = 4
	corner(btn, 25)
	stroke(btn, Color3.fromRGB(46, 110, 40), 3, true)
	vgrad(btn, Color3.fromRGB(140, 226, 104), Color3.fromRGB(64, 168, 64))
	local bl = Instance.new("UITextSizeConstraint"); bl.MaxTextSize = 24; bl.Parent = btn
	local bp = Instance.new("UIPadding"); bp.PaddingTop = UDim.new(0, 8); bp.PaddingBottom = UDim.new(0, 8); bp.Parent = btn
	btn.Parent = card

	playFanfare()
	pulse(badgeScale, 1.35)

	local closed = false
	local function close()
		if closed then return end
		closed = true
		if spin then spin:Disconnect(); spin = nil end
		local t = TweenService:Create(rootScale, TweenInfo.new(0.2), { Scale = 0.2 })
		TweenService:Create(dim, TweenInfo.new(0.2), { BackgroundTransparency = 1 }):Play()
		t:Play()
		t.Completed:Wait()
		dim:Destroy()
		done()
	end
	btn.Activated:Connect(close)
	task.delay(if #levelQueue > 0 then 3.5 else 8, close) -- หลายเลเวลพร้อมกัน → ปิดเองเร็วขึ้น
end

local function pumpLevelQueue()
	if levelBusy then return end
	local nextInfo = table.remove(levelQueue, 1)
	if not nextInfo then return end
	levelBusy = true
	showLevelUp(nextInfo, function()
		levelBusy = false
		pumpLevelQueue()
	end)
end

-- ------------------------------------------------------------------ info panel
local info = panelFrame(screen, "InfoPanel", UDim2.fromOffset(460, 470))
info.AnchorPoint = Vector2.new(0.5, 0.5)
info.Position = UDim2.fromScale(0.5, 0.52)
info.Visible = false
info.ZIndex = 10
local infoScale = Instance.new("UIScale"); infoScale.Parent = info
local function fitInfo()
	local vs = screen.AbsoluteSize
	infoScale.Scale = math.clamp(math.min((vs.X - 20) / 460, (vs.Y - 20) / 470), 0.5, 1)
end
fitInfo()
screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(fitInfo)

local header = Instance.new("Frame")
header.Name = "Header"
header.Size = UDim2.new(1, 0, 0, 104)
header.BackgroundColor3 = Color3.fromRGB(214, 150, 88)
header.BorderSizePixel = 0
corner(header, 18)
vgrad(header, Color3.fromRGB(226, 166, 102), Color3.fromRGB(190, 122, 64))
header.Parent = info
local infoBadge = image(header, ICON.Badge, UDim2.fromOffset(92, 92), UDim2.fromOffset(10, 6))
local infoNum = text(infoBadge, { Size = UDim2.fromOffset(50, 28), Position = UDim2.new(0.5, 0, 1, -16), AnchorPoint = Vector2.new(0.5, 0.5),
	Text = "1", TextColor3 = Color3.new(1, 1, 1), Font = Enum.Font.GothamBlack, MaxText = 26 })
stroke(infoNum, WOOD_DARK, 3)
local infoTitle = text(header, { Size = UDim2.new(1, -170, 0, 32), Position = UDim2.fromOffset(110, 10), Text = "",
	TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = Color3.new(1, 1, 1), Font = Enum.Font.GothamBlack, MaxText = 26 })
stroke(infoTitle, WOOD_DARK, 2.6)
local infoRank = text(header, { Size = UDim2.new(1, -170, 0, 20), Position = UDim2.fromOffset(110, 42), Text = "",
	TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = Color3.fromRGB(255, 244, 214), MaxText = 17 })
local _, infoFill, infoValue = makeBar(header, UDim2.new(1, -130, 0, 22), UDim2.fromOffset(110, 70))

local closeBtn = Instance.new("TextButton")
closeBtn.Name = "Close"
closeBtn.AnchorPoint = Vector2.new(1, 0)
closeBtn.Position = UDim2.new(1, 10, 0, -10)
closeBtn.Size = UDim2.fromOffset(44, 44)
closeBtn.Text = "X"
closeBtn.Font = Enum.Font.GothamBlack
closeBtn.TextScaled = true
closeBtn.TextColor3 = Color3.new(1, 1, 1)
closeBtn.BackgroundColor3 = Color3.fromRGB(232, 84, 72)
closeBtn.ZIndex = 12
corner(closeBtn, 22)
stroke(closeBtn, Color3.fromRGB(130, 36, 30), 3, true)
local cp = Instance.new("UIPadding"); cp.PaddingTop = UDim.new(0, 9); cp.PaddingBottom = UDim.new(0, 9); cp.Parent = closeBtn
closeBtn.Parent = info

local toNextLbl = text(info, { Size = UDim2.new(1, -28, 0, 22), Position = UDim2.fromOffset(14, 110), Text = "",
	TextColor3 = Color3.fromRGB(150, 96, 50), MaxText = 17 })

local scroll = Instance.new("ScrollingFrame")
scroll.Name = "Body"
scroll.Size = UDim2.new(1, -20, 1, -146)
scroll.Position = UDim2.fromOffset(10, 136)
scroll.BackgroundTransparency = 1
scroll.BorderSizePixel = 0
scroll.ScrollBarThickness = 6
scroll.ScrollBarImageColor3 = WOOD
scroll.AutomaticCanvasSize = Enum.AutomaticSize.Y
scroll.CanvasSize = UDim2.new()
scroll.Parent = info
local bodyList = Instance.new("UIListLayout")
bodyList.Padding = UDim.new(0, 6)
bodyList.SortOrder = Enum.SortOrder.LayoutOrder
bodyList.Parent = scroll
local bodyPad = Instance.new("UIPadding")
bodyPad.PaddingTop = UDim.new(0, 6)
bodyPad.PaddingBottom = UDim.new(0, 10)
bodyPad.PaddingLeft = UDim.new(0, 6)
bodyPad.PaddingRight = UDim.new(0, 14)
bodyPad.Parent = scroll

-- หัวข้อ: ไอคอนรูปที่เจนเอง (ไม่ใช้ emoji) + ข้อความ
local function section(textTH: string, textEN: string, order: number, iconImage: string?)
	local holder = Instance.new("Frame")
	holder.LayoutOrder = order
	holder.Size = UDim2.new(1, 0, 0, 28)
	holder.BackgroundTransparency = 1
	holder.Parent = scroll
	local pad = 0
	if iconImage then
		local ic = Instance.new("ImageLabel")
		ic.BackgroundTransparency = 1
		ic.Size = UDim2.fromOffset(26, 26)
		ic.Position = UDim2.new(0, 0, 0.5, 0)
		ic.AnchorPoint = Vector2.new(0, 0.5)
		ic.Image = iconImage
		ic.ScaleType = Enum.ScaleType.Fit
		ic.Parent = holder
		pad = 32
	end
	local l = text(holder, { Size = UDim2.new(1, -pad, 1, 0), Position = UDim2.fromOffset(pad, 0), Text = tr(textTH, textEN),
		TextXAlignment = Enum.TextXAlignment.Left, Font = Enum.Font.GothamBlack, MaxText = 20 })
	return l
end
local function row(order: number, img: string, title: string, detail: string, right: string?)
	local f = Instance.new("Frame")
	f.LayoutOrder = order
	f.Size = UDim2.new(1, 0, 0, 52)
	f.BackgroundColor3 = Color3.fromRGB(255, 252, 242)
	f.BorderSizePixel = 0
	corner(f, 12)
	stroke(f, Color3.fromRGB(214, 176, 130), 1.6, true)
	f.Parent = scroll
	image(f, img, UDim2.fromOffset(42, 42), UDim2.fromOffset(6, 5))
	text(f, { Size = UDim2.new(1, if right then -150 else -60, 0, 22), Position = UDim2.fromOffset(54, 5), Text = title,
		TextXAlignment = Enum.TextXAlignment.Left, Font = Enum.Font.GothamBlack, MaxText = 17 })
	text(f, { Size = UDim2.new(1, if right then -150 else -60, 0, 18), Position = UDim2.fromOffset(54, 28), Text = detail,
		TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = Color3.fromRGB(140, 100, 64), MaxText = 14 })
	if right then
		text(f, { Size = UDim2.fromOffset(90, 40), Position = UDim2.new(1, -96, 0, 6), Text = right,
			TextXAlignment = Enum.TextXAlignment.Right, TextColor3 = Color3.fromRGB(58, 140, 52), Font = Enum.Font.GothamBlack, MaxText = 18 })
	end
	return f
end

local function buildInfo()
	for _, c in ipairs(scroll:GetChildren()) do
		if c:IsA("GuiObject") then c:Destroy() end
	end
	local lv, xp, need = readState()
	infoNum.Text = tostring(lv)
	infoTitle.Text = tr("เลเวลฟาร์ม ", "Farm Level ") .. lv
	local title = Cfg.TitleFor(lv)
	infoRank.Text = tr("ฉายา: ", "Title: ") .. tr(title.TH, title.EN)
	infoValue.Text = valueText(lv, xp, need)
	infoFill.Size = UDim2.fromScale(ratio(xp, need), 1)
	toNextLbl.Text = if lv >= Cfg.MaxLevel then tr("ถึงเลเวลสูงสุดแล้ว!", "Max level reached!")
		else tr(("อีก %s EXP จะถึงเลเวล %d"):format(fmt(need - xp), lv + 1), ("%s EXP to level %d"):format(fmt(need - xp), lv + 1))

	local order = 1
	-- upcoming rewards (next 3 levels + next milestone)
	section("รางวัลเลเวลถัดไป", "Upcoming rewards", order, Cfg.Icons.RewardChest); order += 1
	local shown = 0
	local milestoneShown = false
	for L = lv + 1, Cfg.MaxLevel do
		local reward = Cfg.RewardFor(L)
		local isMilestone = reward.Items ~= nil
		if shown < 3 or (isMilestone and not milestoneShown) then
			local parts = { ("%s %s"):format(fmt(reward.Coins), tr("เหรียญ", "coins")) }
			if reward.Items then
				for id, qty in pairs(reward.Items) do
					local _, name = itemInfo(id)
					table.insert(parts, ("%s x%d"):format(name, qty))
				end
			end
			row(order, if isMilestone then ICON.RewardChest else COIN_ICON, tr("เลเวล ", "Level ") .. L,
				table.concat(parts, " • "), nil)
			order += 1
			shown += 1
			if isMilestone then milestoneShown = true end
		end
		if shown >= 3 and milestoneShown then break end
	end
	-- how to earn
	section("วิธีได้ EXP", "How to earn EXP", order, Cfg.Icons.ExpOrb); order += 1
	for _, key in ipairs(Cfg.HowToOrder) do
		local src = Cfg.Sources[key]
		if src and src.HowTH then
			row(order, ICON[src.Icon] or ICON.ExpOrb, tr(src.TH, src.EN), tr(src.HowTH, src.HowEN), nil)
			order += 1
		end
	end
	local capNote = text(scroll, { Size = UDim2.new(1, 0, 0, 34), LayoutOrder = order, TextWrapped = true,
		Text = tr(("* ให้อาหาร/น้ำ/อาบน้ำ/ลูบ/ตีบอส รวมได้สูงสุด %s EXP ต่อวัน • หมูตัวเดิมทำซ้ำถี่ ๆ ไม่ได้ EXP"):format(fmt(Cfg.DailyCareCap)),
			("* Feed/water/bath/pet/boss hits give up to %s EXP per day • repeating on the same pig too fast gives no EXP"):format(fmt(Cfg.DailyCareCap))),
		TextColor3 = Color3.fromRGB(150, 110, 74), MaxText = 13 })
	capNote.TextXAlignment = Enum.TextXAlignment.Left
end

local function setInfoOpen(open: boolean)
	if open then
		buildInfo()
		info.Visible = true
		infoScale.Scale = infoScale.Scale * 0.85
		fitInfo()
	else
		info.Visible = false
	end
end
infoRefresh = function()
	if info.Visible then
		local lv, xp, need = readState()
		infoNum.Text = tostring(lv)
		infoValue.Text = valueText(lv, xp, need)
		infoFill.Size = UDim2.fromScale(ratio(xp, need), 1)
	end
end
widget.Activated:Connect(function() setInfoOpen(not info.Visible) end)
closeBtn.Activated:Connect(function() setInfoOpen(false) end)

-- ------------------------------------------------------------------ remote
task.spawn(function()
	local remotes = ReplicatedStorage:WaitForChild("Remotes", 60)
	local ev = remotes and remotes:WaitForChild("FarmLevelEvent", 60)
	if not ev or not ev:IsA("RemoteEvent") then return end
	ev.OnClientEvent:Connect(function(kind: string, data: any)
		if type(data) ~= "table" then return end
		if kind == "Exp" then
			showExpPopup(data)
		elseif kind == "LevelUp" then
			table.insert(levelQueue, data)
			task.delay(0.6, pumpLevelQueue)
		end
	end)
end)
