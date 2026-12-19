--!strict
-- HudLayoutGuard  [MobileLayout 2026-12-14]
-- Keeps the top-centre banners (Farmer Ben tutorial card) from sitting on top of the
-- Christmas timer card, the left icon grid and the coin/candy pills. Works on desktop,
-- phones and tablets; re-evaluated on viewport, timer and HUD changes.

local Players = game:GetService("Players")
local GuiService = game:GetService("GuiService")
local Workspace = game:GetService("Workspace")

local player = Players.LocalPlayer
local pg = player:WaitForChild("PlayerGui")

local GAP = 8
local BANNER_H = 108
local BANNER_MAX_W = 600

local function visibleChain(o: Instance?): boolean
	if not o then return false end
	local sg = o:FindFirstAncestorWhichIsA("ScreenGui")
	if not sg or not sg.Enabled then return false end
	local cur: Instance? = o
	while cur and cur:IsA("GuiObject") do
		if not cur.Visible then return false end
		cur = cur.Parent
	end
	return true
end

-- AbsolutePosition of every ScreenGui is measured from below the top-bar inset,
-- so all rects below are in the same "inset space" regardless of IgnoreGuiInset.
local function rect(o: GuiObject)
	local p, s = o.AbsolutePosition, o.AbsoluteSize
	return p.X, p.Y, p.X + s.X, p.Y + s.Y
end

local function find(path: { string }): GuiObject?
	local cur: Instance? = pg
	for _, n in ipairs(path) do
		cur = cur and cur:FindFirstChild(n)
	end
	if cur and cur:IsA("GuiObject") then return cur end
	return nil
end

local pending = false
local function layoutTutorial()
	local card = find({ "FarmerBenTutorial", "TutorialBanner" })
	local cam = Workspace.CurrentCamera
	if not card or not cam then return end
	local sg = card:FindFirstAncestorWhichIsA("ScreenGui")
	if not sg then return end
	local W = sg.AbsoluteSize.X
	if W <= 0 then return end
	local vp = cam.ViewportSize
	local compact = vp.Y < 560
	local k = if compact then 0.8 else 1

	local sc = card:FindFirstChild("FitScale") :: UIScale?
	if not sc then
		local n = Instance.new("UIScale")
		n.Name = "FitScale"
		n.Parent = card
		sc = n
	end

	-- top: below the timer card when it is showing
	local top = 14
	local timer = find({ "ChristmasEventUI", "TimerCard" })
	if timer and visibleChain(timer) then
		local _, _, _, ty2 = rect(timer)
		top = math.max(top, math.ceil(ty2) + 6)
	end
	local warnBanner = find({ "ChristmasEventUI", "WarningBanner" })
	if warnBanner and visibleChain(warnBanner) then
		local _, _, _, wy2 = rect(warnBanner)
		top = math.max(top, math.ceil(wy2) + 6)
	end
	local h = BANNER_H * k
	local y1, y2 = top, top + h

	-- horizontal room: between the left icon column and the right pills (only those that
	-- vertically overlap the banner's band)
	local left, right = GAP, W - GAP
	local function considerLeft(o: GuiObject?)
		if o and visibleChain(o) then
			local x1, oy1, x2, oy2 = rect(o)
			if oy2 > y1 and oy1 < y2 and x2 > 0 and x1 < W / 2 then left = math.max(left, x2 + GAP) end
		end
	end
	local function considerRight(o: GuiObject?)
		if o and visibleChain(o) then
			local x1, oy1, x2, oy2 = rect(o)
			if oy2 > y1 and oy1 < y2 and x1 < W and x2 > W / 2 then right = math.min(right, x1 - GAP) end
		end
	end
	considerLeft(find({ "HappyPigGameHUD", "LeftIconMenu" }))
	considerLeft(find({ "HappyPigGameHUD", "LeftCollapseWrap" }))
	considerLeft(find({ "RewardsAndAdminUI", "CodesAndMailRow" }))
	considerLeft(find({ "NewSystemsUI", "LoginOrdersRow" }))
	considerRight(find({ "HappyPigGameHUD", "RightResourceBars" }))

	-- prefer a centred card; fall back to the free gap's centre if centring is too narrow
	local cx = W / 2
	local half = math.min(cx - left, right - cx)
	local width = 2 * half
	if width / k < 340 then
		cx = (left + right) / 2
		width = right - left
	end
	local designW = math.clamp(width / k, 300, BANNER_MAX_W)
	local halfW = (designW * k) / 2
	if W - GAP - halfW >= GAP + halfW then
		cx = math.clamp(cx, GAP + halfW, W - GAP - halfW)
	else
		cx = W / 2
	end
	;(sc :: UIScale).Scale = k
	card.AnchorPoint = Vector2.new(0.5, 0)
	card.Size = UDim2.fromOffset(designW, BANNER_H)
	card.Position = UDim2.fromOffset(math.floor(cx), top)
end

-- ---------------------------------------------------------------- open panels hide the HUD chrome
-- Big windows (shops, food trough, mail, rewards, collection ...) used to open UNDER the side icons,
-- coin pills and timer card, so those icons sat on top of the window. While any of these windows is
-- open the chrome is hidden, and it comes back when the last one closes.
local PANELS: { { string } } = {
	{ "HappyPigGameHUD", "Modal" },
	{ "HappyPigGameHUD", "RobuxShopWoodFrame" },
	{ "PigMarketUI", "Shop" },
	{ "PiggyCollectionUI", "PiggyCollectionFrame" },
	{ "RewardsAndAdminUI", "RewardsModal" },
	{ "RewardsAndAdminUI", "MailModal" },
	{ "RewardsAndAdminUI", "AdminModal" },
	{ "NewSystemsUI", "Window" },
	{ "FarmCareStation", "Trough" },
	{ "FarmLevelUI", "InfoPanel" }, -- [FarmLevel 2026-12-15]
	{ "ExpeditionUI", "Window" }, -- [Expeditions 2026-12-17] airship dock
	{ "ExpeditionUI", "IncidentPopup" }, -- [Expeditions 2026-12-17]
	{ "ExpeditionUI", "RewardPopup" }, -- [Expeditions 2026-12-17] chest rewards
	{ "ForageUI", "ZoneModal" }, -- [Forage 2026-12-19] zone picker
	{ "ForageUI", "ShopModal" }, -- [Forage 2026-12-19] forage buyer
	{ "KitchenUI", "Window" }, -- [Cooking 2026-12-19] farm kitchen + minigame
}
local PANEL_GUIS = { "PigInformation", "GiftShopUI", "CandyCaneExchangeShopGui", "AdminConsoleUI", "VillageDialogue", "CoopBoothUI" } -- [CoopBooth 2026-12-15] +CoopBoothUI
local CHROME: { { string } } = {
	{ "HappyPigGameHUD", "LeftIconMenu" },
	{ "HappyPigGameHUD", "LeftCollapseWrap" },
	{ "HappyPigGameHUD", "RightResourceBars" },
	{ "HappyPigGameHUD", "BottomRightIcons" },
	{ "HappyPigGameHUD", "RightCollapseWrap" },
	{ "HappyPigGameHUD", "SettingsBtnWrap" },
	{ "RewardsAndAdminUI", "CodesAndMailRow" },
	{ "NewSystemsUI", "LoginOrdersRow" },
	{ "ChristmasEventUI", "TimerCard" },
	{ "ChristmasEventUI", "WarningBanner" },
	{ "FarmerBenTutorial", "TutorialBanner" },
	{ "FarmLevelUI", "HudWidget" }, -- [FarmLevel 2026-12-15]
	{ "ExpeditionUI", "TravelStrip" }, -- [Expeditions 2026-12-19] hide while any modal is open
	{ "ExpeditionUI", "TravelPill" }, -- [Expeditions 2026-12-19] hide while any modal is open
	{ "ForageUI", "HudButton" }, -- [Forage 2026-12-19] hide while any modal is open
}
local hiddenByGuard: { [GuiObject]: boolean } = {}
local applying = false

local function anyPanelOpen(): boolean
	for _, p in ipairs(PANELS) do
		local o = find(p)
		if o and visibleChain(o) then return true end
	end
	for _, n in ipairs(PANEL_GUIS) do
		local g = pg:FindFirstChild(n)
		if g and g:IsA("ScreenGui") and g.Enabled then
			for _, c in ipairs(g:GetChildren()) do
				if c:IsA("GuiObject") and c.Visible then return true end
			end
		end
	end
	return false
end

local function applyChrome()
	applying = true
	if anyPanelOpen() then
		for _, p in ipairs(CHROME) do
			local o = find(p)
			if o and o.Visible then
				o.Visible = false
				hiddenByGuard[o] = true
			end
		end
	else
		for o in pairs(hiddenByGuard) do
			if o.Parent then o.Visible = true end
		end
		table.clear(hiddenByGuard)
	end
	applying = false
end

-- ---------------------------------------------------------------- visiting bar vs bottom-right icons
local visitOrig: { Size: UDim2, Position: UDim2 }? = nil
local function layoutVisitBar()
	local bar = find({ "HappyPigGameHUD", "VisitBar" })
	local cam = Workspace.CurrentCamera
	if not bar or not cam then return end
	if not visitOrig then visitOrig = { Size = bar.Size, Position = bar.Position } end
	local sc = bar:FindFirstChild("FitScale") :: UIScale?
	if not sc then
		local n = Instance.new("UIScale")
		n.Name = "FitScale"
		n.Parent = bar
		sc = n
	end
	local sg = bar:FindFirstAncestorWhichIsA("ScreenGui")
	if not sg or not bar.Visible then return end
	local W = sg.AbsoluteSize.X
	local vp = cam.ViewportSize
	local k = if vp.Y < 560 then 0.66 else 1
	local left, right = GAP, W - GAP
	local tg = pg:FindFirstChild("TouchGui")
	local ts = tg and tg:FindFirstChild("ThumbstickStart", true)
	if ts and ts:IsA("GuiObject") and visibleChain(ts) then
		left = math.max(left, ts.AbsolutePosition.X + ts.AbsoluteSize.X + GAP)
	end
	for _, n in ipairs({ "RightCollapseWrap", "BottomRightIcons" }) do
		local o = find({ "HappyPigGameHUD", n })
		if o and o.Visible and o.AbsolutePosition.X < W and o.AbsolutePosition.X > W * 0.3 then
			right = math.min(right, o.AbsolutePosition.X - GAP)
		end
	end
	local origW = (visitOrig :: any).Size.X.Scale * W + (visitOrig :: any).Size.X.Offset
	if left <= (W - origW) / 2 and right >= (W + origW) / 2 and k == 1 then
		(sc :: UIScale).Scale = 1
		bar.Size = (visitOrig :: any).Size
		bar.Position = (visitOrig :: any).Position
		return
	end
	;(sc :: UIScale).Scale = k
	bar.Size = UDim2.fromOffset(math.max(200, (right - left) / k), 84)
	bar.Position = UDim2.new(0, math.floor((left + right) / 2), 1, -10)
end

local function schedule()
	if pending then return end
	pending = true
	task.delay(0.05, function()
		pending = false
		local ok, err = pcall(applyChrome)
		if not ok then warn("[HudLayoutGuard] chrome", err) end
		ok, err = pcall(layoutTutorial)
		if not ok then warn("[HudLayoutGuard]", err) end
		ok, err = pcall(layoutVisitBar)
		if not ok then warn("[HudLayoutGuard] visit", err) end
	end)
end

local hooked: { [Instance]: boolean } = {}
local function hook(o: Instance)
	if hooked[o] then return end
	local watch = {
		TutorialBanner = true, TimerCard = true, WarningBanner = true, LeftIconMenu = true, LeftCollapseWrap = true,
		CodesAndMailRow = true, LoginOrdersRow = true, RightResourceBars = true,
		BottomRightIcons = true, RightCollapseWrap = true, SettingsBtnWrap = true, VisitBar = true,
		Modal = true, RobuxShopWoodFrame = true, Shop = true, PiggyCollectionFrame = true,
		RewardsModal = true, MailModal = true, AdminModal = true, Window = true, Trough = true,
		HudWidget = true, InfoPanel = true, -- [FarmLevel 2026-12-15]
		IncidentPopup = true, RewardPopup = true, -- [Expeditions 2026-12-17] (Window already watched)
		ZoneModal = true, ShopModal = true, HudButton = true, -- [Forage 2026-12-19]
	}
	local parentGui = o:FindFirstAncestorWhichIsA("ScreenGui")
	local panelGuiChild = false
	if parentGui and o.Parent == parentGui and table.find(PANEL_GUIS, parentGui.Name) then panelGuiChild = true end
	if o:IsA("GuiObject") and (watch[o.Name] or panelGuiChild) then
		hooked[o] = true
		o:GetPropertyChangedSignal("AbsolutePosition"):Connect(schedule)
		o:GetPropertyChangedSignal("AbsoluteSize"):Connect(schedule)
		o:GetPropertyChangedSignal("Visible"):Connect(schedule)
		schedule()
	elseif o:IsA("ScreenGui") and (o.Name == "FarmerBenTutorial" or o.Name == "ChristmasEventUI" or table.find(PANEL_GUIS, o.Name)) then
		hooked[o] = true
		o:GetPropertyChangedSignal("Enabled"):Connect(schedule)
		schedule()
	end
end

for _, d in ipairs(pg:GetDescendants()) do hook(d) end
pg.DescendantAdded:Connect(hook)
local function hookCam()
	local cam = Workspace.CurrentCamera
	if cam then cam:GetPropertyChangedSignal("ViewportSize"):Connect(schedule) end
end
hookCam()
Workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(hookCam)
GuiService:GetPropertyChangedSignal("TopbarInset"):Connect(schedule)
schedule()
