--!nocheck
-- ExpeditionUI (StarterPlayer.StarterPlayerScripts.UI.ExpeditionUI)
-- [Expeditions 2026-12-17] Airship Dock window (Solo / Co-op / Trips / Relics), travel preview strip
-- (painted scene per zone, airship carrying our + friends' pigs, progress bar, time, theme bonus,
-- collapsible to a pill, closable without cancelling), incident popup, chest reward popup,
-- resting badges over pen pigs, owner-only chest prompts.
-- Every icon is a generated image (assets/ui/expeditions_2026-12-17) - never emoji.
-- Opened by GameHUD through ReplicatedStorage.Shared.ExpeditionUIOpen:Fire("Dock" | "Coop").

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CollectionService = game:GetService("CollectionService")
local TweenService = game:GetService("TweenService")
local RunService = game:GetService("RunService")
local MarketplaceService = game:GetService("MarketplaceService")
local Workspace = game:GetService("Workspace")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Remotes = ReplicatedStorage:WaitForChild("Remotes")

local L10n = require(Shared.Config.Localization)
local Config = require(Shared.Config.ExpeditionConfig)
local Calc = require(Shared.Modules.ExpeditionCalculator)
local BreedRegistry = require(Shared.Config.PigBreedRegistry)
local MaterialRegistry = require(Shared.Config.MaterialRegistry)
local ItemRegistry = require(Shared.Config.ItemRegistry)
local PigTag = require(Shared.Config.PigConfig).Tag
local PigPortrait3D = require(Shared.Modules.PigPortrait3D)
local okIEI, ItemEffectInfo = pcall(require, Shared.Modules.ItemEffectInfo)

local rAction = Remotes:WaitForChild("ExpeditionAction", 30)
local rEvent = Remotes:WaitForChild("ExpeditionEvent", 30)
local openSignal = Shared:WaitForChild("ExpeditionUIOpen", 30)

local A = Config.Assets
local COIN_ICON = if okIEI and ItemEffectInfo and ItemEffectInfo.Icons then ItemEffectInfo.Icons.CoinCost else A.ui_power

local C = {
	Cream = Color3.fromRGB(255, 248, 232),
	Parchment = Color3.fromRGB(246, 231, 202),
	Wood = Color3.fromRGB(98, 60, 38),
	WoodLight = Color3.fromRGB(150, 102, 68),
	Green = Color3.fromRGB(58, 160, 90),
	Blue = Color3.fromRGB(56, 140, 214),
	Coral = Color3.fromRGB(226, 92, 80),
	Gold = Color3.fromRGB(240, 176, 48),
	Grey = Color3.fromRGB(168, 162, 154),
	White = Color3.new(1, 1, 1),
	Night = Color3.fromRGB(34, 42, 70),
	Bar = Color3.fromRGB(58, 40, 30),
}

local function isEn(): boolean
	return L10n.GetLanguage(player) == "en"
end
local function tx(th: string, en: string): string
	return if isEn() then en else th
end
local function now(): number
	return Workspace:GetServerTimeNow()
end

-- ============================================================ widgets
local function corner(o, r)
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, r or 10)
	c.Parent = o
	return c
end
local function stroke(o, col, th)
	local s = Instance.new("UIStroke")
	s.Color = col
	s.Thickness = th or 2
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	s.Parent = o
	return s
end
local function frame(parent, name, pos, size, col, tr)
	local f = Instance.new("Frame")
	f.Name = name
	f.Position = pos
	f.Size = size
	f.BackgroundColor3 = col or C.Cream
	f.BackgroundTransparency = tr or 0
	f.BorderSizePixel = 0
	f.Parent = parent
	return f
end
local function label(parent, name, pos, size, text, ts, col, font, xa)
	local l = Instance.new("TextLabel")
	l.Name = name
	l.Position = pos
	l.Size = size
	l.BackgroundTransparency = 1
	l.Text = text or ""
	l.TextColor3 = col or C.Wood
	l.Font = font or Enum.Font.BuilderSansBold
	l.TextXAlignment = xa or Enum.TextXAlignment.Left
	l.TextYAlignment = Enum.TextYAlignment.Center
	l.TextWrapped = true
	l.TextScaled = true
	local c = Instance.new("UITextSizeConstraint")
	c.MaxTextSize = ts or 16
	c.MinTextSize = math.max(7, math.floor((ts or 16) * 0.55))
	c.Parent = l
	l.Parent = parent
	return l
end
local function image(parent, name, pos, size, img, z)
	local i = Instance.new("ImageLabel")
	i.Name = name
	i.Position = pos
	i.Size = size
	i.BackgroundTransparency = 1
	i.Image = img or ""
	i.ScaleType = Enum.ScaleType.Fit
	if z then i.ZIndex = z end
	i.Parent = parent
	return i
end
local function button(parent, name, pos, size, text, col, ts)
	local b = Instance.new("TextButton")
	b.Name = name
	b.Position = pos
	b.Size = size
	b.BackgroundColor3 = col or C.Green
	b.BorderSizePixel = 0
	b.AutoButtonColor = true
	b.Text = text or ""
	b.TextColor3 = C.White
	b.Font = Enum.Font.FredokaOne
	b.TextScaled = true
	local c = Instance.new("UITextSizeConstraint")
	c.MaxTextSize = ts or 16
	c.MinTextSize = 7
	c.Parent = b
	local p = Instance.new("UIPadding")
	p.PaddingLeft = UDim.new(0, 6)
	p.PaddingRight = UDim.new(0, 6)
	p.PaddingTop = UDim.new(0, 3)
	p.PaddingBottom = UDim.new(0, 3)
	p.Parent = b
	corner(b, 10)
	local s = stroke(b, Color3.new(0, 0, 0), 1.5)
	s.Transparency = 0.7
	b.Parent = parent
	return b
end
local function imageButton(parent, name, pos, size, img)
	local b = Instance.new("ImageButton")
	b.Name = name
	b.Position = pos
	b.Size = size
	b.BackgroundTransparency = 1
	b.Image = img
	b.ScaleType = Enum.ScaleType.Fit
	b.Parent = parent
	return b
end
local function clear(o)
	for _, c in ipairs(o:GetChildren()) do
		if not (c:IsA("UIListLayout") or c:IsA("UIGridLayout") or c:IsA("UIPadding") or c:IsA("UICorner") or c:IsA("UIStroke")) then
			c:Destroy()
		end
	end
end
local function scroller(parent, name, pos, size, horizontal)
	local s = Instance.new("ScrollingFrame")
	s.Name = name
	s.Position = pos
	s.Size = size
	s.BackgroundTransparency = 1
	s.BorderSizePixel = 0
	s.ScrollBarThickness = 6
	s.ScrollBarImageColor3 = C.WoodLight
	s.CanvasSize = UDim2.new()
	s.AutomaticCanvasSize = if horizontal then Enum.AutomaticSize.X else Enum.AutomaticSize.Y
	s.ScrollingDirection = if horizontal then Enum.ScrollingDirection.X else Enum.ScrollingDirection.Y
	s.Parent = parent
	local l = Instance.new("UIListLayout")
	l.FillDirection = if horizontal then Enum.FillDirection.Horizontal else Enum.FillDirection.Vertical
	l.Padding = UDim.new(0, 6)
	l.SortOrder = Enum.SortOrder.LayoutOrder
	l.Parent = s
	local p = Instance.new("UIPadding")
	p.PaddingTop = UDim.new(0, 3)
	p.PaddingLeft = UDim.new(0, 3)
	p.PaddingRight = UDim.new(0, 8)
	p.PaddingBottom = UDim.new(0, 3)
	p.Parent = s
	return s
end

-- UIScale that keeps a design-size frame inside the screen (phones 667x375 / 800x360 included)
local scalers = {}
local function fitScale(obj, designW, designH, marginW, marginH, maxScale)
	local sc = Instance.new("UIScale")
	sc.Parent = obj
	table.insert(scalers, function(vp)
		sc.Scale = math.clamp(math.min((vp.X - marginW) / designW, (vp.Y - marginH) / designH), 0.35, maxScale or 1)
	end)
	return sc
end
local function updateScalers()
	local cam = Workspace.CurrentCamera
	if not cam then return end
	local vp = cam.ViewportSize
	for _, f in ipairs(scalers) do f(vp) end
end

local function pigPortrait(container, breedId, angle, fill)
	local previews = Shared:FindFirstChild("PigPreviews")
	local src = previews and previews:FindFirstChild(tostring(breedId or "C001"))
	if src and src:IsA("Model") then
		local vp = Instance.new("ViewportFrame")
		vp.Name = "Pig"
		vp.Size = UDim2.fromScale(1, 1)
		vp.BackgroundTransparency = 1
		vp.ZIndex = container.ZIndex
		vp.Parent = container
		local ok, res = pcall(PigPortrait3D.Mount, vp, src, { ShowPedestal = false, InitialAngle = angle or -0.52, Pitch = 0.16, FOV = 32, FillFactor = fill or 1.92 })
		if ok and res ~= nil then return vp end
		vp:Destroy()
	end
	return image(container, "PigIcon", UDim2.fromScale(0.1, 0.1), UDim2.fromScale(0.8, 0.8), A.state_ready, container.ZIndex)
end

local function zoneName(z)
	return if isEn() then z.Name else z.NameTH
end
local function tierOf(idOrIndex)
	if type(idOrIndex) == "number" then return Config.Tiers[idOrIndex] end
	return Config.Tiers[Config.TierIndex[idOrIndex or "Bronze"] or 1]
end

-- ============================================================ messages (Thai / English)
local MSG = {
	ZoneLocked = { "ด่านนี้ยังล็อก: เคลียร์ด่านก่อนหน้าให้ได้ระดับเงินขึ้นไป", "Zone locked: clear the previous zone with Silver or better" },
	MaxExpeditions = { "ช่องเรือเหาะเต็มแล้ว", "All airship slots are busy" },
	NeedTeam = { "เลือกหมูก่อน", "Pick your pigs first" },
	LowPower = { "พลังทีมไม่พอ (ต้องได้อย่างน้อย 25% ของพลังแนะนำ)", "Team too weak (needs 25% of the recommended power)" }, -- [ExpeditionsChests 2026-12-18] Wood tier
	Resting = { "หมูตัวนี้กำลังพักฟื้น", "This pig is resting" },
	OnExpedition = { "หมูตัวนี้กำลังออกสำรวจ", "This pig is on an expedition" },
	NotAdult = { "ต้องเป็นหมูโตเต็มวัย", "Adult pigs only" },
	Sick = { "หมูป่วยอยู่ รักษาก่อน", "This pig is sick" },
	Hungry = { "หมูหิวอยู่ ให้อาหารก่อน", "This pig is hungry" },
	InStorage = { "หมูอยู่ในโกดัง", "This pig is in storage" },
	BreedReserved = { "หมูกำลังผสมพันธุ์ / ตั้งท้อง", "This pig is breeding" },
	TutorialLocked = { "หมูของบทเรียน", "Tutorial pig" },
	Locked = { "หมูถูกล็อกไว้", "This pig is locked" },
	NotReady = { "ยังไม่ถึงเวลา", "Not ready yet" },
	NoItem = { "ไม่มีตั๋วเร่งเวลา", "You have no Speed-up Ticket" },
	RoomFull = { "ห้องเต็มแล้ว", "Room is full" },
	FriendsOnly = { "ห้องนี้สำหรับเพื่อนเท่านั้น", "Friends only" },
	OwnerOnly = { "เฉพาะหัวห้องเท่านั้น", "Host only" },
	NeedPlayers = { "ต้องมีผู้เล่นอย่างน้อย 2 คน", "Needs at least 2 players" },
	NotAllReady = { "ยังมีคนไม่กดพร้อม", "Not everyone is ready" },
	PartyPigsFull = { "ช่องหมูของปาร์ตี้เต็ม (รวม 4 ตัว)", "Party pig slots are full (4 in total)" },
	NeedThemePig = { "ต้องมีหมูตรงธีมโซนในทีม", "Needs a theme pig in the team" },
	MemberLeft = { "มีสมาชิกออกจากเกม", "A member left" },
	MemberNoSlot = { "สมาชิกไม่มีช่องเรือว่าง", "A member has no free slot" },
	Wait = { "รอสักครู่...", "Please wait..." },
	Unavailable = { "ยังใช้ไม่ได้ตอนนี้", "Not available right now" },
	Invalid = { "คำสั่งไม่ถูกต้อง", "Invalid request" },
}
local function msg(code): string
	code = tostring(code or "Unavailable")
	local base, who = code:match("^([^:]+):(.+)$")
	local m = MSG[base or code]
	local s = if m then (if isEn() then m[2] else m[1]) else code
	if who then s ..= " (" .. who .. ")" end
	return s
end

-- ============================================================ gui root
local old = playerGui:FindFirstChild("ExpeditionUI")
if old then old:Destroy() end
local gui = Instance.new("ScreenGui")
gui.Name = "ExpeditionUI"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = true
gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
gui.DisplayOrder = 25
gui.Parent = playerGui

local badgeFolder = playerGui:FindFirstChild("ExpeditionBadges") or Instance.new("Folder")
badgeFolder.Name = "ExpeditionBadges"
badgeFolder.Parent = playerGui

-- toast
local toast = frame(gui, "Toast", UDim2.new(0.5, 0, 0, 70), UDim2.fromOffset(440, 46), C.Cream)
toast.AnchorPoint = Vector2.new(0.5, 0)
toast.Visible = false
toast.ZIndex = 80
corner(toast, 12)
stroke(toast, C.Wood, 2)
local toastLbl = label(toast, "T", UDim2.fromOffset(12, 3), UDim2.new(1, -24, 1, -6), "", 17, C.Wood, nil, Enum.TextXAlignment.Center)
toastLbl.ZIndex = 81
fitScale(toast, 460, 60, 24, 0)
local toastSeq = 0
local function showToast(text: string, col: Color3?)
	toastSeq += 1
	local my = toastSeq
	toast.BackgroundColor3 = (col or C.Cream):Lerp(C.Cream, 0.78)
	toastLbl.Text = text
	toast.Visible = true
	task.delay(3.4, function()
		if toastSeq == my then toast.Visible = false end
	end)
end

-- ============================================================ state
local data = nil -- snapshot from GetData
local pigById = {}
local tab = "Solo"
local selZone = Config.Zones[1].Id
local selPigs = {} -- ordered pig ids
local coopState = { Rooms = {}, MyRoom = nil }
local coopPrivacy = "Public"
local stripRunId = nil
local stripMode = "Hidden" -- Hidden | Full | Pill
local stripDismissed = {} -- runId -> true (closed by the player, re-opens on the next event)
local seenIncident = {}
local renderWindow -- forward
local renderStrip -- forward

local function invoke(...)
	if not rAction then return false, "Unavailable" end
	local ok, a, b = pcall(rAction.InvokeServer, rAction, ...)
	if not ok then return false, "Unavailable" end
	return a, b
end

local function refresh(): boolean
	local ok, snap = invoke("GetData")
	if ok and type(snap) == "table" then
		data = snap
		pigById = {}
		for _, p in ipairs(snap.Pigs or {}) do pigById[p.Id] = p end
		-- keep only still-valid selections
		local keep = {}
		for _, id in ipairs(selPigs) do
			local p = pigById[id]
			if p and not p.Block then table.insert(keep, id) end
		end
		selPigs = keep
		return true
	end
	return false
end

local function zoneState(z)
	local zs = data and data.Zones and data.Zones[z.Id]
	if zs then return zs end
	return { Unlocked = z.Order == 1, Best = 0 }
end

local function travellingRuns()
	local list = {}
	for _, r in ipairs((data and data.Runs) or {}) do
		if not r.Returned then table.insert(list, r) end
	end
	table.sort(list, function(a, b) return (a.EndsAt or 0) < (b.EndsAt or 0) end)
	return list
end

local function runById(id)
	for _, r in ipairs((data and data.Runs) or {}) do
		if r.Id == id then return r end
	end
	return nil
end

-- ============================================================ DOCK WINDOW
local DW, DH = 780, 432
local window = frame(gui, "Window", UDim2.fromScale(0.5, 0.5), UDim2.fromOffset(DW, DH), C.Cream)
window.AnchorPoint = Vector2.new(0.5, 0.5)
window.Visible = false
window.ZIndex = 10
corner(window, 18)
stroke(window, C.Wood, 3)
fitScale(window, DW, DH, 12, 12)

local header = frame(window, "Header", UDim2.fromOffset(0, 0), UDim2.new(1, 0, 0, 52), C.Wood)
corner(header, 18)
frame(header, "Cover", UDim2.new(0, 0, 1, -18), UDim2.new(1, 0, 0, 18), C.Wood)
image(header, "DockIcon", UDim2.fromOffset(10, 3), UDim2.fromOffset(46, 46), A.ui_dock)
local titleLbl = label(header, "Title", UDim2.fromOffset(62, 5), UDim2.new(1, -290, 0, 42), "", 24, C.Cream, Enum.Font.FredokaOne)
local slotsLbl = label(header, "Slots", UDim2.new(1, -236, 0, 9), UDim2.fromOffset(176, 34), "", 17, C.Cream, nil, Enum.TextXAlignment.Right)
local closeBtn = imageButton(header, "Close", UDim2.new(1, -50, 0, 5), UDim2.fromOffset(42, 42), A.ui_close)

local tabRow = frame(window, "Tabs", UDim2.fromOffset(12, 58), UDim2.new(1, -24, 0, 36), C.Cream, 1)
local tabLayout = Instance.new("UIListLayout")
tabLayout.FillDirection = Enum.FillDirection.Horizontal
tabLayout.Padding = UDim.new(0, 8)
tabLayout.SortOrder = Enum.SortOrder.LayoutOrder
tabLayout.Parent = tabRow
local TABS = {
	{ Id = "Solo", TH = "สำรวจเดี่ยว", EN = "Solo", Icon = A.ui_airship },
	{ Id = "Coop", TH = "ปาร์ตี้", EN = "Co-op", Icon = A.ui_party },
	{ Id = "Trips", TH = "เรือที่กำลังบิน", EN = "Trips", Icon = A.ui_clock },
	{ Id = "Relics", TH = "โบราณวัตถุ", EN = "Relics", Icon = A.ui_relic_book },
}
local tabButtons = {}
for i, t in ipairs(TABS) do
	local b = button(tabRow, "Tab_" .. t.Id, UDim2.new(), UDim2.fromOffset(176, 36), "", C.WoodLight, 17)
	b.LayoutOrder = i
	local ic = image(b, "Icon", UDim2.new(0, -2, 0.5, -15), UDim2.fromOffset(30, 30), t.Icon)
	ic.ZIndex = b.ZIndex + 1
	local pad = b:FindFirstChildOfClass("UIPadding")
	if pad then pad.PaddingLeft = UDim.new(0, 32) end
	tabButtons[t.Id] = { Btn = b, Spec = t }
end

local body = frame(window, "Body", UDim2.fromOffset(10, 100), UDim2.new(1, -20, 1, -110), C.Cream, 1)

local function setTitle()
	titleLbl.Text = tx("ท่าเรือเหาะสำรวจ", "Airship Dock")
	if data and data.Slots then
		slotsLbl.Text = (tx("ช่องเรือ %d/%d", "Slots %d/%d")):format(data.Slots.Used or 0, data.Slots.Max or Config.FreeSlots)
	else
		slotsLbl.Text = ""
	end
	for id, t in pairs(tabButtons) do
		t.Btn.Text = if isEn() then t.Spec.EN else t.Spec.TH
		t.Btn.BackgroundColor3 = if id == tab then C.Green else C.WoodLight
	end
end

-- ------------------------------------------------------------ shared: tier meter
local function tierMeter(parent, pos, width, ratio, tierIdx)
	local holder = frame(parent, "Meter", pos, UDim2.fromOffset(width, 34), C.Cream, 1)
	local bar = frame(holder, "Bar", UDim2.fromOffset(0, 4), UDim2.new(1, 0, 0, 14), C.Bar)
	corner(bar, 7)
	local maxR = 1.8
	local t = tierOf(tierIdx or 1)
	local fill = frame(bar, "Fill", UDim2.new(), UDim2.new(math.clamp(ratio / maxR, 0, 1), 0, 1, 0), if tierIdx then t.Color else C.Coral)
	corner(fill, 7)
	-- [ExpeditionsChests 2026-12-18] 5 tiers (Wood..Rainbow), owner chest pictures under each mark; current tier drawn bigger
	for i, tt in ipairs(Config.Tiers) do
		local x = tt.Min / maxR
		local mk = frame(bar, "Mark_" .. tt.Id, UDim2.new(x, -1, 0, -2), UDim2.new(0, 2, 1, 4), C.White, 0.2)
		mk.ZIndex = bar.ZIndex + 2
		local cur = tierIdx == i
		local sz = if cur then 22 else 17
		local ic = image(holder, "Tier_" .. tt.Id, UDim2.new(x, -sz / 2, 0, 17), UDim2.fromOffset(sz, sz), tt.Icon)
		if tierIdx and not cur then ic.ImageTransparency = 0.35 end
	end
	return holder
end

-- ------------------------------------------------------------ pig card (solo + co-op picker)
local function pigCard(parent, p, zone, selected, order, onClick)
	local card = Instance.new("TextButton")
	card.Name = "Pig_" .. p.Id
	card.Size = UDim2.fromOffset(104, 132)
	card.BackgroundColor3 = if selected then Color3.fromRGB(226, 248, 226) else C.White
	card.AutoButtonColor = true
	card.Text = ""
	card.LayoutOrder = order
	card.Parent = parent
	corner(card, 12)
	stroke(card, if selected then C.Green else C.Parchment, if selected then 3 else 1.6)
	local por = frame(card, "Portrait", UDim2.fromOffset(4, 4), UDim2.new(1, -8, 0, 70), Color3.fromRGB(200, 232, 255))
	corner(por, 10)
	pigPortrait(por, p.BreedId, -0.9)
	local score, _, _, _, kind = Calc.PigScore(p, zone)
	local nm = label(card, "Name", UDim2.fromOffset(5, 76), UDim2.new(1, -10, 0, 18), tostring(p.Name), 14, C.Wood)
	nm.TextTruncate = Enum.TextTruncate.AtEnd
	image(card, "PwrIcon", UDim2.fromOffset(4, 96), UDim2.fromOffset(16, 16), A.ui_power)
	label(card, "Power", UDim2.fromOffset(22, 95), UDim2.new(1, -26, 0, 18), (tx("คะแนน %d", "Score %d")):format(score), 13, C.WoodLight)
	if kind == "Theme" or kind == "Secret" then
		local th = image(card, "Theme", UDim2.new(1, -28, 0, 6), UDim2.fromOffset(24, 24), A.ui_theme)
		th.ZIndex = por.ZIndex + 3
	end
	if p.Block then
		card.BackgroundColor3 = Color3.fromRGB(236, 232, 226)
		local icon = if p.Block == "Resting" then A.state_resting elseif p.Block == "OnExpedition" then A.state_expedition else A.ui_lock
		local bi = image(card, "BlockIcon", UDim2.fromOffset(4, 6), UDim2.fromOffset(24, 24), icon)
		bi.ZIndex = por.ZIndex + 3
		local txt = msg(p.Block)
		if p.Block == "Resting" then
			txt = tx("พัก ", "Rest ") .. Calc.FormatTime((p.RestUntil or 0) - now())
		end
		local bl = label(card, "Block", UDim2.fromOffset(4, 113), UDim2.new(1, -8, 0, 17), txt, 12, C.Coral)
		bl.Name = "Block"
		bl:SetAttribute("RestUntil", if p.Block == "Resting" then p.RestUntil else nil)
	else
		label(card, "Ready", UDim2.fromOffset(4, 113), UDim2.new(1, -8, 0, 17), if selected then tx("เลือกแล้ว", "Selected") else tx("พร้อม", "Ready"), 12, if selected then C.Green else C.WoodLight)
	end
	card.Activated:Connect(function()
		if p.Block then
			showToast(msg(p.Block), C.Coral)
			return
		end
		onClick(p)
	end)
	return card
end

local function sortedPigs(zone)
	local list = {}
	for _, p in ipairs((data and data.Pigs) or {}) do table.insert(list, p) end
	table.sort(list, function(a, b)
		local ab, bb = a.Block and 1 or 0, b.Block and 1 or 0
		if ab ~= bb then return ab < bb end
		return (Calc.PigScore(a, zone)) > (Calc.PigScore(b, zone))
	end)
	return list
end

-- ------------------------------------------------------------ SOLO tab
local function renderSolo()
	local zone = Config.ZonesById[selZone] or Config.Zones[1]
	-- zone list
	local list = scroller(body, "Zones", UDim2.fromOffset(0, 0), UDim2.new(0, 244, 1, 0), false)
	for _, z in ipairs(Config.Zones) do
		local zs = zoneState(z)
		local c = Instance.new("TextButton")
		c.Name = "Zone_" .. z.Id
		c.Size = UDim2.new(1, -6, 0, 62)
		c.LayoutOrder = z.Order
		c.Text = ""
		c.AutoButtonColor = true
		c.BackgroundColor3 = if z.Id == selZone then z.Accent:Lerp(C.White, 0.55) else z.Accent:Lerp(C.White, 0.82)
		c.Parent = list
		corner(c, 12)
		stroke(c, if z.Id == selZone then z.Accent else C.Parchment, if z.Id == selZone then 3 else 1.5)
		local th = image(c, "Thumb", UDim2.fromOffset(5, 5), UDim2.fromOffset(52, 52), z.Thumb)
		corner(th, 10)
		label(c, "Name", UDim2.fromOffset(62, 4), UDim2.new(1, -96, 0, 26), ("%d. %s"):format(z.Order, zoneName(z)), 15, C.Wood)
		label(c, "Info", UDim2.fromOffset(62, 31), UDim2.new(1, -96, 0, 24), (tx("%d นาที | พลัง %d", "%d min | Pwr %d")):format(z.Minutes, z.RecommendedPower), 13, C.WoodLight)
		if not zs.Unlocked then
			image(c, "Lock", UDim2.new(1, -34, 0.5, -15), UDim2.fromOffset(30, 30), A.ui_lock)
		elseif (zs.Best or 0) > 0 then
			image(c, "Best", UDim2.new(1, -34, 0.5, -15), UDim2.fromOffset(30, 30), tierOf(zs.Best).Icon)
		end
		c.Activated:Connect(function()
			selZone = z.Id
			renderWindow()
		end)
	end

	-- right side
	local right = frame(body, "Right", UDim2.fromOffset(252, 0), UDim2.new(1, -252, 1, 0), C.Cream, 1)
	local zs = zoneState(zone)
	local banner = image(right, "Banner", UDim2.fromOffset(0, 0), UDim2.new(1, 0, 0, 92), zone.Scene)
	banner.ScaleType = Enum.ScaleType.Crop
	corner(banner, 12)
	local shade = frame(banner, "Shade", UDim2.new(0, 0, 0.42, 0), UDim2.new(1, 0, 0.58, 0), Color3.new(0, 0, 0), 0.45)
	corner(shade, 12)
	local zt = label(banner, "ZoneName", UDim2.fromOffset(10, 40), UDim2.new(1, -200, 0, 26), zoneName(zone), 20, C.White, Enum.Font.FredokaOne)
	zt.ZIndex = shade.ZIndex + 1
	local zd = label(banner, "ZoneDesc", UDim2.fromOffset(10, 66), UDim2.new(1, -20, 0, 22), if isEn() then zone.Desc else zone.DescTH, 13, Color3.fromRGB(255, 240, 210))
	zd.ZIndex = shade.ZIndex + 1
	local chip = frame(banner, "ThemeChip", UDim2.new(1, -186, 0, 8), UDim2.fromOffset(178, 30), Color3.new(0, 0, 0), 0.35)
	corner(chip, 15)
	image(chip, "I", UDim2.fromOffset(4, 3), UDim2.fromOffset(24, 24), A.ui_theme)
	label(chip, "T", UDim2.fromOffset(30, 2), UDim2.new(1, -34, 1, -4), tx("ธีม: ", "Theme: ") .. table.concat(zone.Tags, ", ") .. " +25%", 13, C.White)

	if not zs.Unlocked then
		local lockCard = frame(right, "Locked", UDim2.fromOffset(0, 100), UDim2.new(1, 0, 1, -100), C.Parchment)
		corner(lockCard, 12)
		image(lockCard, "Lock", UDim2.new(0.5, -40, 0, 30), UDim2.fromOffset(80, 80), A.ui_lock)
		local prev = Config.Zones[zone.Order - 1]
		label(lockCard, "Why", UDim2.fromOffset(20, 120), UDim2.new(1, -40, 0, 60),
			(tx("ปลดล็อกเมื่อเคลียร์ \"%s\" ได้ระดับเงินขึ้นไป", "Unlocks after clearing \"%s\" with Silver or better")):format(if prev then zoneName(prev) else "?"), 18, C.Wood, nil, Enum.TextXAlignment.Center)
		return
	end

	-- pig picker
	label(right, "PickHead", UDim2.fromOffset(2, 96), UDim2.new(1, -4, 0, 20),
		(tx("เลือกหมูขึ้นเรือ (%d/%d) • คะแนนรวมโบนัสน้ำหนักและธีมแล้ว", "Pick pigs (%d/%d) • Score includes weight and theme bonuses")):format(#selPigs, Config.MaxTeamSize), 14, C.Wood)
	local picker = scroller(right, "Picker", UDim2.fromOffset(0, 116), UDim2.new(1, 0, 0, 142), true)
	local pigs = sortedPigs(zone)
	if #pigs == 0 then
		label(picker, "Empty", UDim2.new(), UDim2.fromOffset(400, 120), tx("ยังไม่มีหมูในฟาร์ม", "No pigs on your farm yet"), 16, C.WoodLight)
	end
	for i, p in ipairs(pigs) do
		if i > 60 then break end
		local selected = table.find(selPigs, p.Id) ~= nil
		pigCard(picker, p, zone, selected, i, function(pp)
			local idx = table.find(selPigs, pp.Id)
			if idx then
				table.remove(selPigs, idx)
			elseif #selPigs < Config.MaxTeamSize then
				table.insert(selPigs, pp.Id)
			else
				showToast(tx("ขึ้นเรือได้สูงสุด 4 ตัว", "Max 4 pigs per airship"), C.Coral)
				return
			end
			local keep = picker.CanvasPosition
			renderWindow()
			local np = body:FindFirstChild("Right") and body.Right:FindFirstChild("Picker")
			if np then np.CanvasPosition = keep end
		end)
	end

	-- team preview + launch
	local team = {}
	for _, id in ipairs(selPigs) do
		local p = pigById[id]
		if p then table.insert(team, p) end
	end
	local bottom = frame(right, "Bottom", UDim2.new(0, 0, 1, -64), UDim2.new(1, 0, 0, 64), C.Parchment)
	corner(bottom, 12)
	local calc = Calc.Team(team, zone, 1, data and data.Buffs)
	local tIdx = calc.Tier
	image(bottom, "TierIcon", UDim2.fromOffset(6, 8), UDim2.fromOffset(48, 48), if tIdx then tierOf(tIdx).Icon else A.ui_lock)
	local relicBonus = calc.TeamScore - calc.RawScore
	local scoreText = if relicBonus > 0
		then (tx("%d (รวมโบนัสเซ็ต +%d)", "%d (incl. set +%d)")):format(calc.TeamScore, relicBonus)
		else tostring(calc.TeamScore)
	label(bottom, "Score", UDim2.fromOffset(60, 3), UDim2.fromOffset(234, 22),
		(tx("คะแนนทีม %s / %d  %s", "Team %s / %d  %s")):format(scoreText, zone.RecommendedPower,
			if tIdx then ("(" .. (if isEn() then tierOf(tIdx).EN else tierOf(tIdx).TH) .. ")") else tx("(ไม่พอ)", "(too low)")), 14, C.Wood)
	tierMeter(bottom, UDim2.fromOffset(60, 26), 230, calc.Ratio, tIdx)
	image(bottom, "Clock", UDim2.fromOffset(298, 6), UDim2.fromOffset(22, 22), A.ui_clock)
	label(bottom, "Dur", UDim2.fromOffset(322, 5), UDim2.fromOffset(84, 24), if #team > 0 then Calc.FormatTime(calc.Duration) else Calc.FormatTime(zone.Minutes * 60), 14, C.Wood)
	image(bottom, "ThemeI", UDim2.fromOffset(298, 34), UDim2.fromOffset(22, 22), A.ui_theme)
	label(bottom, "ThemeN", UDim2.fromOffset(322, 33), UDim2.fromOffset(84, 24), (tx("ธีม %d ตัว", "Theme x%d")):format(calc.ThemeCount), 13, C.WoodLight)
	local launch = button(bottom, "Launch", UDim2.new(1, -96, 0, 7), UDim2.fromOffset(90, 50), tx("ออกเดินทาง", "Launch"), if tIdx and #team > 0 then C.Green else C.Grey, 18)
	launch.Activated:Connect(function()
		if #selPigs == 0 then showToast(msg("NeedTeam"), C.Coral) return end
		launch.Text = "..."
		local ok, res = invoke("Launch", selZone, selPigs)
		if ok then
			selPigs = {}
			refresh()
			stripRunId = type(res) == "table" and res.Id or nil
			if stripRunId then stripDismissed[stripRunId] = nil end
			stripMode = "Full"
			window.Visible = false
			showToast(tx("เรือเหาะออกเดินทางแล้ว!", "The airship has set sail!"), C.Green)
			renderStrip()
		else
			showToast(msg(res), C.Coral)
			renderWindow()
		end
	end)
end

-- ------------------------------------------------------------ TRIPS tab
local function renderTrips()
	local list = scroller(body, "Trips", UDim2.fromOffset(0, 0), UDim2.new(1, 0, 1, -40), false)
	local runs = (data and data.Runs) or {}
	if #runs == 0 then
		label(list, "Empty", UDim2.new(), UDim2.new(1, -10, 0, 60), tx("ยังไม่มีเรือเหาะออกเดินทาง", "No airship is out right now"), 18, C.WoodLight, nil, Enum.TextXAlignment.Center)
	end
	for i, r in ipairs(runs) do
		local z = Config.ZonesById[r.ZoneId] or Config.Zones[1]
		local card = frame(list, "Run_" .. i, UDim2.new(), UDim2.new(1, -8, 0, 74), C.White)
		card.LayoutOrder = i
		corner(card, 12)
		stroke(card, z.Accent, 2)
		local th = image(card, "Thumb", UDim2.fromOffset(6, 6), UDim2.fromOffset(62, 62), z.Thumb)
		corner(th, 10)
		image(card, "Tier", UDim2.fromOffset(46, 44), UDim2.fromOffset(28, 28), tierOf(r.LootTier).Icon)
		local modeTxt = if r.Mode == "Coop" then (tx("ปาร์ตี้ %d คน", "Party x%d")):format(r.PlayerCount or 2) else tx("เดี่ยว", "Solo")
		label(card, "Name", UDim2.fromOffset(78, 4), UDim2.new(1, -330, 0, 24), zoneName(z) .. "  |  " .. modeTxt, 16, C.Wood)
		local bar = frame(card, "Bar", UDim2.fromOffset(78, 34), UDim2.new(1, -330, 0, 14), C.Bar)
		corner(bar, 7)
		local frac = if r.Returned then 1 else math.clamp((now() - (r.StartedAt or 0)) / math.max(1, (r.EndsAt or 0) - (r.StartedAt or 0)), 0, 1)
		local fill = frame(bar, "Fill", UDim2.new(), UDim2.new(frac, 0, 1, 0), z.Accent)
		corner(fill, 7)
		local st = if r.Returned then tx("กลับถึงแล้ว - หีบรออยู่หน้าฟาร์มของคุณ", "Back home - your chest waits at your farm")
			else (tx("เหลือ %s", "%s left")):format(Calc.FormatTime((r.EndsAt or 0) - now()))
		label(card, "State", UDim2.fromOffset(78, 50), UDim2.new(1, -330, 0, 20), st, 13, if r.Returned then C.Green else C.WoodLight)
		if not r.Returned then
			local view = button(card, "View", UDim2.new(1, -244, 0.5, -22), UDim2.fromOffset(112, 44), tx("ดูการบิน", "Watch"), C.Blue, 15)
			view.Activated:Connect(function()
				stripRunId = r.Id
				stripDismissed[r.Id] = nil
				stripMode = "Full"
				window.Visible = false
				renderStrip()
			end)
			local tickets = (data and data.Items and data.Items.Ticket) or 0
			local sp = button(card, "Speed", UDim2.new(1, -124, 0.5, -22), UDim2.fromOffset(116, 44), (tx("ตั๋วเร่ง (%d)", "Ticket (%d)")):format(tickets), if tickets > 0 then C.Gold else C.Grey, 15)
			sp.Activated:Connect(function()
				if tickets <= 0 then
					showToast(tx("ตั๋วเร่งเวลาคราฟได้ที่โต๊ะคราฟ หรือดรอปจากโซน 8 / 10", "Craft Speed-up Tickets at the crafting table, or find them in zones 8 / 10"), C.Coral)
					return
				end
				local ok, res = invoke("SpeedUp", r.Id)
				if ok then
					refresh()
					showToast(tx("เรือกลับถึงฟาร์มแล้ว! ไปเปิดหีบหน้าฟาร์มได้เลย", "Back already! Open the chest at your farm"), C.Green)
				else
					showToast(msg(res), C.Coral)
				end
				renderWindow()
			end)
		else
			image(card, "Chest", UDim2.new(1, -74, 0.5, -32), UDim2.fromOffset(64, 64), tierOf(r.LootTier).Chest)
		end
	end
	local foot = label(body, "SlotsInfo", UDim2.new(0, 4, 1, -36), UDim2.new(1, -8, 0, 32),
		(tx("ช่องเรือเหาะ: ใช้ %d จาก %d (ฟรี %d ช่อง, ช่องที่ 3 จากเกมพาส) | ยาฟื้นพลัง %d | ตั๋วเร่ง %d", "Airship slots: %d of %d used (%d free, 3rd slot via Game Pass) | Tonic %d | Ticket %d")):format(
			data and data.Slots and data.Slots.Used or 0, data and data.Slots and data.Slots.Max or Config.FreeSlots, Config.FreeSlots,
			data and data.Items and data.Items.Tonic or 0, data and data.Items and data.Items.Ticket or 0), 14, C.WoodLight)
	foot.TextWrapped = true
	if (Config.InstantReturnProductId or 0) > 0 and #travellingRuns() > 0 then
		local ir = button(body, "InstantReturn", UDim2.new(1, -170, 1, -38), UDim2.fromOffset(166, 34), tx("กลับทันที (Robux)", "Instant Return (R$)"), C.Coral, 14)
		ir.Activated:Connect(function()
			pcall(function() MarketplaceService:PromptProductPurchase(player, Config.InstantReturnProductId) end)
		end)
	end
end

-- ------------------------------------------------------------ RELICS tab
-- [ExpeditionsRelics 2026-12-18] owner set pictures; each of the 3 pieces = the set picture + number badge,
-- pieces not found yet are a dark silhouette
local SILHOUETTE = Color3.fromRGB(58, 50, 44)
local function pieceBadge(parent: GuiObject, k: number, owned: boolean, sz: number, z: number?)
	local b = frame(parent, "Badge", UDim2.new(1, -sz + 3, 1, -sz + 3), UDim2.fromOffset(sz, sz), if owned then C.Gold else Color3.fromRGB(150, 140, 130))
	corner(b, sz)
	stroke(b, C.White, 1.5)
	local t = label(b, "N", UDim2.new(), UDim2.fromScale(1, 1), tostring(k), sz - 3, C.White, Enum.Font.FredokaOne, Enum.TextXAlignment.Center)
	if z then b.ZIndex = z t.ZIndex = z + 1 end
	return b
end
local function renderRelics()
	local grid = Instance.new("ScrollingFrame")
	grid.Name = "Relics"
	grid.Size = UDim2.fromScale(1, 1)
	grid.BackgroundTransparency = 1
	grid.BorderSizePixel = 0
	grid.ScrollBarThickness = 6
	grid.AutomaticCanvasSize = Enum.AutomaticSize.Y
	grid.CanvasSize = UDim2.new()
	grid.Parent = body
	local gl = Instance.new("UIGridLayout")
	gl.CellSize = UDim2.fromOffset(146, 150)
	gl.CellPadding = UDim2.fromOffset(6, 6)
	gl.SortOrder = Enum.SortOrder.LayoutOrder
	gl.Parent = grid
	local relics = (data and data.Relics) or {}
	for i, r in ipairs(Config.Relics) do
		local z = Config.ZonesById[r.Zone]
		local set = relics[r.Zone] or {}
		local n = 0
		for k = 1, Config.RelicPieces do if set["p" .. k] then n += 1 end end
		local done = n >= Config.RelicPieces
		local card = frame(grid, "Relic_" .. r.Zone, UDim2.new(), UDim2.new(), if done then Color3.fromRGB(232, 250, 228) else C.White)
		card.LayoutOrder = i
		corner(card, 12)
		stroke(card, if done then C.Green else C.Parchment, if done then 3 else 1.5)
		local ic = image(card, "Icon", UDim2.new(0.5, -29, 0, 3), UDim2.fromOffset(58, 58), z and z.Relic or "")
		if n == 0 then ic.ImageColor3 = SILHOUETTE ic.ImageTransparency = 0.25 end
		label(card, "Name", UDim2.fromOffset(4, 60), UDim2.new(1, -8, 0, 18), if isEn() then r.EN else r.TH, 14, C.Wood, nil, Enum.TextXAlignment.Center)
		for k = 1, Config.RelicPieces do
			local owned = set["p" .. k] == true
			local p = image(card, "P" .. k, UDim2.new(0.5, -47 + (k - 1) * 34, 0, 80), UDim2.fromOffset(26, 26), z and z.Relic or "")
			if not owned then p.ImageColor3 = SILHOUETTE p.ImageTransparency = 0.35 end
			pieceBadge(p, k, owned, 13)
		end
		label(card, "Buff", UDim2.fromOffset(4, 110), UDim2.new(1, -8, 0, 38), if isEn() then r.BuffEN else r.BuffTH, 12, if done then C.Green else C.WoodLight, nil, Enum.TextXAlignment.Center)
	end
end

-- ------------------------------------------------------------ CO-OP tab
local function coopRefresh()
	local ok, res = invoke("CoopList")
	if ok and type(res) == "table" then coopState = res end
end

local function renderCoopRoom(room)
	local zone = Config.ZonesById[room.ZoneId] or Config.Zones[1]
	local head = image(body, "RoomBanner", UDim2.fromOffset(0, 0), UDim2.new(1, 0, 0, 58), zone.Scene)
	head.ScaleType = Enum.ScaleType.Crop
	corner(head, 12)
	local sh = frame(head, "Shade", UDim2.new(), UDim2.fromScale(1, 1), Color3.new(0, 0, 0), 0.5)
	corner(sh, 12)
	local hl = label(head, "T", UDim2.fromOffset(10, 4), UDim2.new(1, -20, 0, 28), ("%s  |  %s  |  %s %d/%d"):format(zoneName(zone),
		if room.Privacy == "Friends" then tx("เพื่อนเท่านั้น", "Friends only") else tx("สาธารณะ", "Public"),
		tx("สมาชิก", "Members"), room.MemberCount or 1, Config.Coop.MaxPlayers), 18, C.White, Enum.Font.FredokaOne)
	hl.ZIndex = sh.ZIndex + 1
	local tIdx = room.Tier
	local hs = label(head, "S", UDim2.fromOffset(10, 32), UDim2.new(1, -20, 0, 22), (tx("คะแนนปาร์ตี้ %d / %d  |  โบนัสปาร์ตี้ +%d%%  |  เวลา %s  |  ระดับ %s", "Party %d / %d  |  Party bonus +%d%%  |  Time %s  |  Tier %s")):format(
		room.TeamScore or 0, zone.RecommendedPower, math.floor((room.PartyBonus or 0) * 100 + 0.5), Calc.FormatTime(room.Duration or zone.Minutes * 60),
		if tIdx then (if isEn() then tierOf(tIdx).EN else tierOf(tIdx).TH) else "-"), 14, Color3.fromRGB(255, 236, 200))
	hs.ZIndex = sh.ZIndex + 1

	-- members
	local mrow = frame(body, "Members", UDim2.fromOffset(0, 64), UDim2.new(1, 0, 0, 96), C.Cream, 1)
	local ml = Instance.new("UIListLayout")
	ml.FillDirection = Enum.FillDirection.Horizontal
	ml.Padding = UDim.new(0, 6)
	ml.Parent = mrow
	for i, m in ipairs(room.Members or {}) do
		local mc = frame(mrow, "M" .. i, UDim2.new(), UDim2.new(0.25, -5, 1, 0), if m.Ready then Color3.fromRGB(226, 248, 226) else C.White)
		mc.LayoutOrder = i
		corner(mc, 12)
		stroke(mc, if m.Ready then C.Green else C.Parchment, 2)
		label(mc, "N", UDim2.fromOffset(6, 2), UDim2.new(1, -12, 0, 20), (if m.IsHost then tx("[หัวห้อง] ", "[Host] ") else "") .. tostring(m.Name), 14, C.Wood)
		label(mc, "R", UDim2.fromOffset(6, 74), UDim2.new(1, -12, 0, 18), if m.Ready then tx("พร้อมแล้ว", "Ready") else tx("ยังไม่พร้อม", "Not ready"), 13, if m.Ready then C.Green else C.WoodLight)
		for k, pg in ipairs(m.Pigs or {}) do
			local pf = frame(mc, "Pig" .. k, UDim2.fromOffset(6 + (k - 1) * 56, 22), UDim2.fromOffset(52, 50), Color3.fromRGB(200, 232, 255))
			corner(pf, 8)
			pigPortrait(pf, pg.BreedId, -0.9)
		end
	end

	-- my pigs (max 2)
	local myMember = nil
	for _, m in ipairs(room.Members or {}) do
		if m.UserId == player.UserId then myMember = m end
	end
	local mine = {}
	for _, pg in ipairs((myMember and myMember.Pigs) or {}) do mine[pg.Id] = true end
	label(body, "MyHead", UDim2.fromOffset(2, 164), UDim2.new(1, -4, 0, 18), (tx("หมูของฉันในปาร์ตี้ (สูงสุด %d ตัว)", "My pigs in the party (max %d)")):format(Config.Coop.MaxPigsPerPlayer), 14, C.Wood)
	local picker = scroller(body, "CoopPicker", UDim2.fromOffset(0, 182), UDim2.new(1, -200, 1, -182), true)
	for i, p in ipairs(sortedPigs(zone)) do
		if i > 40 then break end
		pigCard(picker, p, zone, mine[p.Id] == true, i, function(pp)
			local ids = {}
			for id in pairs(mine) do if id ~= pp.Id then table.insert(ids, id) end end
			if not mine[pp.Id] then
				if #ids >= Config.Coop.MaxPigsPerPlayer then
					showToast(msg("PartyPigsFull"), C.Coral)
					return
				end
				table.insert(ids, pp.Id)
			end
			local ok, res = invoke("CoopPigs", ids)
			if ok then coopState.MyRoom = res else showToast(msg(res), C.Coral) end
			renderWindow()
		end)
	end
	local col = frame(body, "Actions", UDim2.new(1, -192, 0, 182), UDim2.new(0, 192, 1, -182), C.Cream, 1)
	local ready = myMember and myMember.Ready
	local rb = button(col, "Ready", UDim2.fromOffset(0, 0), UDim2.new(1, 0, 0, 40), if ready then tx("ยกเลิกพร้อม", "Unready") else tx("กดพร้อม", "Ready"), if ready then C.WoodLight else C.Green, 16)
	rb.Activated:Connect(function()
		local ok, res = invoke("CoopReady", not ready)
		if ok then coopState.MyRoom = res else showToast(msg(res), C.Coral) end
		renderWindow()
	end)
	if room.IsHost then
		local lb = button(col, "Launch", UDim2.fromOffset(0, 46), UDim2.new(1, 0, 0, 40), tx("ออกเดินทาง!", "Launch!"), C.Blue, 16)
		lb.Activated:Connect(function()
			local ok, res = invoke("CoopLaunch")
			if ok then
				coopState.MyRoom = nil
				refresh()
				window.Visible = false
				stripMode = "Full"
				renderStrip()
				showToast(tx("ปาร์ตี้ออกเดินทางแล้ว!", "The party has set sail!"), C.Green)
			else
				showToast(msg(res), C.Coral)
				renderWindow()
			end
		end)
	end
	local lv = button(col, "Leave", UDim2.new(0, 0, 1, -40), UDim2.new(1, 0, 0, 38), tx("ออกจากห้อง", "Leave"), C.Coral, 15)
	lv.Activated:Connect(function()
		local ok, res = invoke("CoopLeave")
		if ok and type(res) == "table" then coopState = res end
		renderWindow()
	end)
end

local function renderCoopLobby()
	local zone = Config.ZonesById[selZone] or Config.Zones[1]
	local top = frame(body, "Create", UDim2.fromOffset(0, 0), UDim2.new(1, 0, 0, 120), C.Parchment)
	corner(top, 12)
	image(top, "Party", UDim2.fromOffset(8, 8), UDim2.fromOffset(56, 56), A.ui_party)
	label(top, "Info", UDim2.fromOffset(70, 4), UDim2.new(1, -80, 0, 40),
		tx("ชวนเพื่อน 2-4 คน รวมหมูได้ 4 ตัว (คนละไม่เกิน 2) โบนัส +10% ต่อเพื่อน (สูงสุด +30%) ทุกคนได้หีบของตัวเองหน้าฟาร์ม",
			"Team up with 2-4 players, 4 pigs in total (max 2 each), +10% per friend (max +30%). Everyone gets their own chest at their farm."), 14, C.Wood)
	local zchips = scroller(top, "ZoneChips", UDim2.fromOffset(70, 46), UDim2.new(1, -80, 0, 30), true)
	for _, z in ipairs(Config.Zones) do
		if zoneState(z).Unlocked then
			local zb = button(zchips, "Z_" .. z.Id, UDim2.new(), UDim2.fromOffset(150, 26), zoneName(z), if z.Id == selZone then C.Green else C.WoodLight, 13)
			zb.LayoutOrder = z.Order
			zb.Activated:Connect(function()
				selZone = z.Id
				renderWindow()
			end)
		end
	end
	local pv = button(top, "Privacy", UDim2.fromOffset(70, 82), UDim2.fromOffset(170, 32), if coopPrivacy == "Friends" then tx("เพื่อนเท่านั้น", "Friends only") else tx("สาธารณะ", "Public"), C.WoodLight, 14)
	pv.Activated:Connect(function()
		coopPrivacy = if coopPrivacy == "Friends" then "Public" else "Friends"
		renderWindow()
	end)
	local cb = button(top, "CreateRoom", UDim2.fromOffset(248, 82), UDim2.fromOffset(250, 32), (tx("สร้างห้อง: %s", "Create room: %s")):format(zoneName(zone)), C.Blue, 14)
	cb.Activated:Connect(function()
		local ok, res = invoke("CoopCreate", selZone, coopPrivacy)
		if ok then coopState.MyRoom = res else showToast(msg(res), C.Coral) end
		renderWindow()
	end)
	local rf = button(top, "RefreshRooms", UDim2.new(1, -122, 0, 82), UDim2.fromOffset(112, 32), tx("รีเฟรช", "Refresh"), C.Gold, 14)
	rf.Activated:Connect(function()
		coopRefresh()
		renderWindow()
	end)

	local list = scroller(body, "Rooms", UDim2.fromOffset(0, 126), UDim2.new(1, 0, 1, -126), false)
	local rooms = coopState.Rooms or {}
	if #rooms == 0 then
		label(list, "Empty", UDim2.new(), UDim2.new(1, -10, 0, 50), tx("ยังไม่มีห้องปาร์ตี้ในเซิร์ฟเวอร์นี้ - สร้างห้องแล้วชวนเพื่อนได้เลย", "No party rooms on this server yet - create one and invite friends"), 16, C.WoodLight, nil, Enum.TextXAlignment.Center)
	end
	for i, r in ipairs(rooms) do
		local z = Config.ZonesById[r.ZoneId] or Config.Zones[1]
		local card = frame(list, "Room" .. i, UDim2.new(), UDim2.new(1, -8, 0, 60), C.White)
		card.LayoutOrder = i
		corner(card, 12)
		stroke(card, z.Accent, 2)
		local th = image(card, "Thumb", UDim2.fromOffset(5, 5), UDim2.fromOffset(50, 50), z.Thumb)
		corner(th, 8)
		label(card, "N", UDim2.fromOffset(62, 4), UDim2.new(1, -200, 0, 26), ("%s  |  %s"):format(zoneName(z), tostring(r.HostName)), 16, C.Wood)
		label(card, "S", UDim2.fromOffset(62, 32), UDim2.new(1, -200, 0, 22), (tx("สมาชิก %d/%d  |  หมู %d/%d  |  %s", "Members %d/%d  |  Pigs %d/%d  |  %s")):format(r.MemberCount or 1, Config.Coop.MaxPlayers, r.TotalPigs or 0, Config.Coop.SharedPigSlots,
			if r.Privacy == "Friends" then tx("เพื่อนเท่านั้น", "Friends only") else tx("สาธารณะ", "Public")), 13, C.WoodLight)
		local jb = button(card, "Join", UDim2.new(1, -124, 0.5, -20), UDim2.fromOffset(116, 40), tx("เข้าร่วม", "Join"), C.Green, 16)
		jb.Activated:Connect(function()
			local ok, res = invoke("CoopJoin", r.Id)
			if ok then coopState.MyRoom = res else showToast(msg(res), C.Coral) end
			renderWindow()
		end)
	end
end

local function renderCoop()
	if coopState.MyRoom then renderCoopRoom(coopState.MyRoom) else renderCoopLobby() end
end

renderWindow = function()
	setTitle()
	clear(body)
	if not data then
		label(body, "Loading", UDim2.new(), UDim2.fromScale(1, 1), tx("กำลังโหลด...", "Loading..."), 20, C.WoodLight, nil, Enum.TextXAlignment.Center)
		return
	end
	if tab == "Solo" then renderSolo()
	elseif tab == "Coop" then renderCoop()
	elseif tab == "Trips" then renderTrips()
	else renderRelics() end
end

for id, t in pairs(tabButtons) do
	t.Btn.Activated:Connect(function()
		tab = id
		if id == "Coop" then coopRefresh() end
		renderWindow()
	end)
end
closeBtn.Activated:Connect(function()
	window.Visible = false
end)

local function openWindow(which)
	if which == "Coop" then tab = "Coop" elseif which == "Trips" then tab = "Trips" elseif which == "Dock" and tab ~= "Coop" then tab = tab end
	window.Visible = true
	data = data -- keep old view while loading
	renderWindow()
	task.spawn(function()
		refresh()
		if tab == "Coop" then coopRefresh() end
		if window.Visible then renderWindow() end
	end)
end

-- ============================================================ TRAVEL STRIP (preview while flying)
-- [ExpeditionsArt 2026-12-18] rebuilt around the owner's paintings: a 21:9 zone scene that pans left -> right
-- with the trip progress (the destination landmark on the right comes into view on arrival) plus a slow drift,
-- the owner's airship at ~60% of the scene height moving X 0.08 -> 0.78, pigs standing on its open deck
-- (PigDeck), only controls over the scene (collapse chevron, incident, run switch), and a brighter bottom bar
-- (gold zone name + theme badge, cream-stroked progress bar with the % on the bar, loot-tier chest at its end).
-- ZIndex: scene 1, airship 2, pigs 3, controls 10.
local SW, SCH, BH = 560, 180, 60 -- strip width, scene height, bottom bar height
local SH = SCH + BH
local PAN_W = 660 -- scene image is wider than the window so it can pan (21:9 kept)
local PAN_H = math.floor(PAN_W * 1280 / 2986 + 0.5)
local PAN_RANGE = PAN_W - SW - 16 -- 8 px drift margin on both sides
local SHIP_H = math.floor(SCH * 0.65 + 0.5) -- 55-65% of the scene height ([ExpeditionsArt 2026-12-18] deck fix: 65% so the pigs can be bigger)
local SHIP_W = math.floor(SHIP_H * 1024 / 578 + 0.5) -- owner airship (cropped) aspect
local GOLD_TXT = Color3.fromRGB(255, 213, 79) -- #FFD54F

local strip = frame(gui, "TravelStrip", UDim2.new(0.5, 0, 1, -10), UDim2.fromOffset(SW, SH), C.Night)
strip.AnchorPoint = Vector2.new(0.5, 1)
strip.Visible = false
strip.ZIndex = 5
corner(strip, 16)
fitScale(strip, SW, SH, 300, 180)

-- [ExpeditionsArt 2026-12-18] CanvasGroup clips the panning 21:9 scene image cleanly to the 16 px rounded
-- corners of TravelStrip (Frame.ClipsDescendants only clips to a rectangle). Kept separate from sceneFg so
-- Airship/PigDeck ViewportFrames stay outside the CanvasGroup, and a top-Z BorderOverlay draws the crisp stroke.
local sceneClip = Instance.new("CanvasGroup")
sceneClip.Name = "SceneClip"
sceneClip.Size = UDim2.fromScale(1, 1)
sceneClip.BackgroundTransparency = 1
sceneClip.BorderSizePixel = 0
sceneClip.ZIndex = 1
sceneClip.Parent = strip
corner(sceneClip, 16)

local scene = frame(sceneClip, "Scene", UDim2.fromOffset(0, 0), UDim2.fromOffset(SW, SCH), C.Night)
scene.ClipsDescendants = true
scene.ZIndex = 1
local scenePan = image(scene, "Pan", UDim2.fromOffset(-8, -math.floor((PAN_H - SCH) * 0.45)), UDim2.fromOffset(PAN_W, PAN_H), "", 1)
scenePan.ScaleType = Enum.ScaleType.Crop

-- soft wind streaks drifting past (plain UI shapes, no art) so the scene never looks frozen
local streaks = {}
for i = 1, 6 do
	local st = frame(scene, "Wind" .. i, UDim2.fromOffset(0, 0), UDim2.fromOffset(26 + (i % 3) * 10, 3), C.White, 0.55)
	st.ZIndex = 1
	corner(st, 2)
	streaks[i] = { F = st, Y = 18 + ((i * 37) % (SCH - 50)), Speed = 38 + (i % 4) * 14, X0 = (i * 131) % SW }
end

local sceneFg = frame(strip, "SceneFg", UDim2.fromOffset(0, 0), UDim2.fromOffset(SW, SCH), C.Night, 1)
sceneFg.ClipsDescendants = true
sceneFg.ZIndex = 2

local borderOverlay = frame(strip, "BorderOverlay", UDim2.new(), UDim2.fromScale(1, 1), C.Night, 1)
borderOverlay.ZIndex = 20
corner(borderOverlay, 16)
stroke(borderOverlay, C.Wood, 3)

local ship = frame(sceneFg, "Airship", UDim2.new(0.25, 0, 0.5, 0), UDim2.fromOffset(SHIP_W, SHIP_H), C.White, 1)
ship.AnchorPoint = Vector2.new(0.5, 0.5)
ship.ZIndex = 2
local shipImg = image(ship, "Ship", UDim2.new(), UDim2.fromScale(1, 1), A.airship_owner or A.airship_back, 2)
-- [ExpeditionsArt 2026-12-18] deck fix (owner: "pigs are floating"). Measured on the airship image (1024x578):
-- balloon bottom y~291, gunwale (top edge of the hull) in the open mid-ship deck y~413 (0.715) for x~379-558.
-- PigDeck bottom sits below the gunwale (y 0.75) so the pigs stand inside the hull, and HullFront (the same
-- image cropped to x 300-680, y 295-480, pixel-aligned) is drawn over the pigs: rail, hull and ropes hide their
-- feet, so they read as standing on the deck. Both are children of the ship, so the pigs bob with it.
local DECK_X0, DECK_X1 = 379 / 1024, 558 / 1024
local DECK_TOP, DECK_BOTTOM = 0.46, 0.75
local deck = frame(ship, "PigDeck", UDim2.fromScale(DECK_X0, DECK_TOP), UDim2.fromScale(DECK_X1 - DECK_X0, DECK_BOTTOM - DECK_TOP), C.White, 1)
deck.ZIndex = 3
local HF_X, HF_Y, HF_W, HF_H = 300, 295, 380, 185
local hullFront = image(ship, "HullFront", UDim2.fromScale(HF_X / 1024, HF_Y / 578), UDim2.fromScale(HF_W / 1024, HF_H / 578), A.airship_owner or A.airship_back, 4)
hullFront.ScaleType = Enum.ScaleType.Stretch
hullFront.ImageRectOffset = Vector2.new(HF_X, HF_Y)
hullFront.ImageRectSize = Vector2.new(HF_W, HF_H)

local runSwitch = frame(sceneFg, "RunSwitch", UDim2.fromOffset(10, 10), UDim2.fromOffset(118, 28), Color3.new(0, 0, 0), 0.4)
runSwitch.ZIndex = 10
corner(runSwitch, 14)
local prevRunBtn = button(runSwitch, "Prev", UDim2.fromOffset(2, 2), UDim2.fromOffset(28, 24), "<", C.WoodLight, 14)
prevRunBtn.ZIndex = 10
local runIdxLbl = label(runSwitch, "Idx", UDim2.fromOffset(32, 0), UDim2.fromOffset(54, 28), "1/1", 14, C.White, nil, Enum.TextXAlignment.Center)
runIdxLbl.ZIndex = 10
local nextRunBtn = button(runSwitch, "Next", UDim2.new(1, -30, 0, 2), UDim2.fromOffset(28, 24), ">", C.WoodLight, 14)
nextRunBtn.ZIndex = 10

-- co-op party names: small pill bottom-left (info only, kept away from the landmark on the right)
local partyTag = frame(sceneFg, "PartyTag", UDim2.new(0, 10, 1, -36), UDim2.fromOffset(200, 26), Color3.new(0, 0, 0), 0.45)
partyTag.ZIndex = 10
corner(partyTag, 13)
local ptIcon = image(partyTag, "I", UDim2.fromOffset(3, 2), UDim2.fromOffset(22, 22), A.ui_party, 10)
local ptLbl = label(partyTag, "T", UDim2.fromOffset(28, 1), UDim2.new(1, -32, 1, -2), "", 13, C.White)
ptLbl.ZIndex = 10

-- controls: collapse (chevron) 12 px from the corner; the incident button sits left of it.
-- There is no cancel-expedition action, so no corner X at all (the old X only hid the strip and read like "cancel").
local collapseBtn = imageButton(sceneFg, "Collapse", UDim2.new(1, -52, 0, 12), UDim2.fromOffset(40, 40), A.ui_collapse)
collapseBtn.ZIndex = 10
local incBtn = imageButton(sceneFg, "IncidentBtn", UDim2.new(1, -102, 0, 10), UDim2.fromOffset(44, 44), A.inc_storm)
incBtn.ZIndex = 10
incBtn.Visible = false

-- bottom bar: row 1 = zone name + theme badge + time, row 2 = progress bar (% on the bar) + loot chest
local barArea = frame(strip, "BottomBar", UDim2.fromOffset(0, SCH), UDim2.fromOffset(SW, BH), C.Night, 1)
barArea.ZIndex = 6
image(barArea, "Dock", UDim2.fromOffset(8, 8), UDim2.fromOffset(44, 44), A.ui_dock_gold or A.ui_dock, 7)
local zoneLbl = label(barArea, "Zone", UDim2.fromOffset(58, 0), UDim2.fromOffset(198, 32), "", 22, GOLD_TXT, Enum.Font.FredokaOne)
-- fixed size (TextScaled shrinks Thai glyphs a lot); ~25% larger than the old 15-16 px
zoneLbl.TextScaled = false
zoneLbl.TextWrapped = false
zoneLbl.TextSize = 20
zoneLbl.TextTruncate = Enum.TextTruncate.AtEnd
zoneLbl.ZIndex = 7
local themeChip = frame(barArea, "Theme", UDim2.fromOffset(260, 4), UDim2.fromOffset(166, 24), Color3.fromRGB(96, 66, 22))
themeChip.ZIndex = 7
corner(themeChip, 12)
local themeStroke = stroke(themeChip, GOLD_TXT, 1.5)
themeStroke.Transparency = 0.2
image(themeChip, "I", UDim2.fromOffset(3, 1), UDim2.fromOffset(22, 22), A.ui_theme, 8)
local themeLbl = label(themeChip, "T", UDim2.fromOffset(27, -1), UDim2.new(1, -31, 1, 2), "", 19, GOLD_TXT, Enum.Font.FredokaOne)
themeLbl.TextScaled = false
themeLbl.TextWrapped = false
themeLbl.TextSize = 16
themeLbl.ZIndex = 8
image(barArea, "Clock", UDim2.new(1, -128, 0, 5), UDim2.fromOffset(22, 22), A.ui_clock, 7)
local timeLbl = label(barArea, "Time", UDim2.new(1, -104, 0, 3), UDim2.fromOffset(98, 26), "", 19, C.White, Enum.Font.FredokaOne)
timeLbl.ZIndex = 7
local pBar = frame(barArea, "Progress", UDim2.fromOffset(58, 33), UDim2.new(1, -112, 0, 20), Color3.fromRGB(44, 34, 30))
pBar.ZIndex = 7
corner(pBar, 10)
local pStroke = stroke(pBar, Color3.fromRGB(255, 240, 210), 2)
pStroke.Transparency = 0.25
local pFill = frame(pBar, "Fill", UDim2.new(), UDim2.new(0, 0, 1, 0), Color3.fromRGB(255, 196, 40))
pFill.ZIndex = 8
corner(pFill, 10)
local pGrad = Instance.new("UIGradient")
pGrad.Color = ColorSequence.new(Color3.fromRGB(255, 226, 90), Color3.fromRGB(120, 214, 80))
pGrad.Parent = pFill
local pPct = label(pBar, "Pct", UDim2.fromScale(0, 0), UDim2.fromScale(1, 1), "", 15, C.White, Enum.Font.FredokaOne, Enum.TextXAlignment.Center)
pPct.ZIndex = 9
local pctStroke = Instance.new("UIStroke")
pctStroke.Color = Color3.fromRGB(40, 24, 12)
pctStroke.Thickness = 1.5
pctStroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual
pctStroke.Parent = pPct
local chestIcon = image(barArea, "LootChest", UDim2.new(1, -54, 0, 19), UDim2.fromOffset(44, 44), A.owner_chest_bronze, 10) -- [ExpeditionsChests 2026-12-18] owner chest art
-- kept so older code paths that set the status text keep working (shown in the pill / time slot instead)
local flyLbl = { Text = "" }

-- pill (collapsed)
local PW, PH = 230, 46
local pill = Instance.new("TextButton")
pill.Name = "TravelPill"
pill.AnchorPoint = Vector2.new(0.5, 1)
pill.Position = UDim2.new(0.5, 0, 1, -10)
pill.Size = UDim2.fromOffset(PW, PH)
pill.BackgroundColor3 = C.Night
pill.Text = ""
pill.Visible = false
pill.ZIndex = 5
pill.Parent = gui
corner(pill, 23)
stroke(pill, C.Wood, 3)
fitScale(pill, PW, PH, 300, 120)
image(pill, "Ship", UDim2.fromOffset(6, 3), UDim2.fromOffset(40, 40), A.ui_airship, 6)
local pillLbl = label(pill, "T", UDim2.fromOffset(50, 4), UDim2.new(1, -92, 1, -8), "", 17, C.White, Enum.Font.FredokaOne)
pillLbl.ZIndex = 6
image(pill, "Expand", UDim2.new(1, -40, 0.5, -17), UDim2.fromOffset(34, 34), A.ui_expand, 6)

local shownRunId = nil
local shownBreeds = ""

local function buildDeck(run)
	local breeds = {}
	if run.Mode == "Coop" and #(run.PartyPigs or {}) > 0 then
		for _, pp in ipairs(run.PartyPigs) do table.insert(breeds, pp.BreedId or "C001") end
	else
		for _, b in ipairs(run.PigBreeds or {}) do table.insert(breeds, b) end
	end
	local key = run.Id .. ":" .. table.concat(breeds, ",")
	if key == shownBreeds then return end
	shownBreeds = key
	clear(deck)
	-- [ExpeditionsArt 2026-12-18] 1-4 pigs standing side by side on the deck (feet on the deck bottom, slight overlap
	-- when crowded), never taller than the deck so they stay under the balloon
	local n = math.clamp(#breeds, 1, 4)
	for i, b in ipairs(breeds) do
		if i > 4 then break end
		local slot = frame(deck, "Pig" .. i, UDim2.fromScale((i - 0.5) / n, 1), UDim2.fromScale(1, if n >= 4 then 0.86 else 1), C.White, 1)
		slot.AnchorPoint = Vector2.new(0.5, 1)
		slot.ZIndex = 3 + (n - i) -- front pig (towards the bow) drawn first, pigs behind overlap less
		local ar = Instance.new("UIAspectRatioConstraint")
		ar.AspectRatio = 1
		ar.DominantAxis = Enum.DominantAxis.Height
		ar.Parent = slot
		pigPortrait(slot, b, 1.35, 1.45)
	end
end

local function currentStripRun()
	local runs = travellingRuns()
	if stripRunId then
		local r = runById(stripRunId)
		if r then return r, runs end
	end
	return runs[1], runs
end

local MODAL_PANELS = {
	{ "HappyPigGameHUD", "Modal" },
	{ "HappyPigGameHUD", "RobuxShopWoodFrame" },
	{ "PigMarketUI", "Shop" },
	{ "PiggyCollectionUI", "PiggyCollectionFrame" },
	{ "RewardsAndAdminUI", "RewardsModal" },
	{ "RewardsAndAdminUI", "MailModal" },
	{ "RewardsAndAdminUI", "AdminModal" },
	{ "NewSystemsUI", "Window" },
	{ "FarmCareStation", "Trough" },
	{ "FarmLevelUI", "InfoPanel" },
}
local MODAL_GUIS = { "PigInformation", "GiftShopUI", "CandyCaneExchangeShopGui", "AdminConsoleUI", "VillageDialogue", "CoopBoothUI" }
local function anyOtherModalOpen(): boolean
	for _, p in ipairs(MODAL_PANELS) do
		local g = playerGui:FindFirstChild(p[1])
		local f = g and g:FindFirstChild(p[2])
		if f and f:IsA("GuiObject") and f.Visible and (not g:IsA("ScreenGui") or g.Enabled) then
			return true
		end
	end
	for _, n in ipairs(MODAL_GUIS) do
		local g = playerGui:FindFirstChild(n)
		if g and g:IsA("ScreenGui") and g.Enabled then
			for _, c in ipairs(g:GetChildren()) do
				if c:IsA("GuiObject") and c.Visible then return true end
			end
		end
	end
	return false
end

renderStrip = function()
	local run, runs = currentStripRun()
	if not run or stripMode == "Hidden" or (run and stripDismissed[run.Id]) then
		strip.Visible = false
		pill.Visible = false
		return
	end
	stripRunId = run.Id
	local z = Config.ZonesById[run.ZoneId] or Config.Zones[1]
	if shownRunId ~= run.Id then
		shownRunId = run.Id
		scenePan.Image = z.Scene
	end
	local tier = tierOf(run.LootTier)
	chestIcon.Image = tier.Chest or A.owner_chest_bronze
	buildDeck(run)
	local idx = table.find(runs, run) or 1
	runSwitch.Visible = #runs > 1
	runIdxLbl.Text = ("%d/%d"):format(idx, #runs)
	if run.Mode == "Coop" then
		partyTag.Visible = true
		local names = {}
		for _, pp in ipairs(run.PartyPigs or {}) do
			if pp.OwnerName and not table.find(names, pp.OwnerName) then table.insert(names, pp.OwnerName) end
		end
		ptLbl.Text = tx("ปาร์ตี้: ", "Party: ") .. table.concat(names, ", ")
	else
		partyTag.Visible = false
	end
	flyLbl.Text = if run.Returned then tx("ถึงฟาร์มแล้ว!", "Back home!") else tx("กำลังบินสำรวจ...", "Exploring...")
	zoneLbl.Text = zoneName(z)
	if (run.ThemeCount or 0) > 0 then
		themeChip.Visible = true
		themeLbl.Text = tx("ธีมตรงด่าน +25%", "Theme +25%")
	else
		themeChip.Visible = false
	end
	local inc = run.Incident
	if inc and not inc.Resolved and not run.Returned then
		local spec = Config.IncidentsById[inc.Id]
		incBtn.Image = spec and spec.Icon or A.inc_storm
		incBtn.Visible = true
	else
		incBtn.Visible = false
	end
	local blocked = window.Visible or anyOtherModalOpen()
	strip.Visible = stripMode == "Full" and not blocked
	pill.Visible = stripMode == "Pill" and not blocked
end

-- legacy name kept for the test hook below; the strip has no close X any more
local stripCloseBtn = nil

local function prevNext(d)
	local runs = travellingRuns()
	if #runs <= 1 then return end
	local cur = 1
	for i, r in ipairs(runs) do if r.Id == stripRunId then cur = i end end
	cur = ((cur - 1 + d) % #runs) + 1
	stripRunId = runs[cur].Id
	renderStrip()
end
prevRunBtn.Activated:Connect(function() prevNext(-1) end)
nextRunBtn.Activated:Connect(function() prevNext(1) end)
collapseBtn.Activated:Connect(function()
	stripMode = "Pill"
	renderStrip()
end)
pill.Activated:Connect(function()
	stripMode = "Full"
	renderStrip()
end)

-- ============================================================ INCIDENT POPUP
local IW, IH = 460, 270
local incPop = frame(gui, "IncidentPopup", UDim2.fromScale(0.5, 0.5), UDim2.fromOffset(IW, IH), C.Cream)
incPop.AnchorPoint = Vector2.new(0.5, 0.5)
incPop.Visible = false
incPop.ZIndex = 40
corner(incPop, 18)
stroke(incPop, C.Wood, 3)
fitScale(incPop, IW, IH, 16, 16)

local function openIncident(run)
	local inc = run and run.Incident
	if not inc or inc.Resolved then return end
	local spec = Config.IncidentsById[inc.Id]
	if not spec then return end
	clear(incPop)
	local z = Config.ZonesById[run.ZoneId] or Config.Zones[1]
	image(incPop, "Icon", UDim2.fromOffset(14, 14), UDim2.fromOffset(84, 84), spec.Icon, 41)
	label(incPop, "Title", UDim2.fromOffset(106, 14), UDim2.new(1, -120, 0, 34), if isEn() then spec.EN else spec.TH, 22, C.Wood, Enum.Font.FredokaOne).ZIndex = 41
	label(incPop, "Zone", UDim2.fromOffset(106, 48), UDim2.new(1, -120, 0, 20), zoneName(z), 14, C.WoodLight).ZIndex = 41
	label(incPop, "Desc", UDim2.fromOffset(16, 104), UDim2.new(1, -32, 0, 58), if isEn() then spec.DescEN else spec.DescTH, 16, C.Wood).ZIndex = 41
	local n = #spec.Choices
	for i, ch in ipairs(spec.Choices) do
		local w = (IW - 32 - (n - 1) * 10) / n
		local disabled = ch.NeedTheme and (run.ThemeCount or 0) <= 0
		local b = button(incPop, "Choice_" .. ch.Id, UDim2.fromOffset(16 + (i - 1) * (w + 10), 172), UDim2.fromOffset(w, 48), if isEn() then ch.EN else ch.TH,
			if disabled then C.Grey elseif ch.Safe then C.WoodLight else C.Green, 17)
		b.ZIndex = 41
		b.Activated:Connect(function()
			if disabled then showToast(msg("NeedThemePig"), C.Coral) return end
			local ok, res = invoke("Incident", run.Id, ch.Id)
			incPop.Visible = false
			if ok then
				local RES = {
					RareBonus = { "สำเร็จ! ได้วัตถุดิบหายากเพิ่ม", "Success! An extra rare material" },
					CoinLoss = { "พลาด! เหรียญจากรอบนี้ลดลง 15%", "Oops! This trip's coins -15%" },
					Saved = { "เกือบไป! หมู VIT สูงช่วยไว้ได้", "Close call! Your high-VIT pigs saved it" },
					Faster = { "หมูนำทางฝ่าพายุ เวลาที่เหลือ -15%", "Guided through the storm: -15% time left" },
					Harvest = { "เก็บเกี่ยวแล้ว! วัตถุดิบ +2 (เวลา +10%)", "Harvested! +2 materials (+10% time)" },
					Safe = { "เดินทางต่ออย่างปลอดภัย", "Sailing on safely" },
				}
				local m = RES[tostring(res)]
				showToast(if m then (if isEn() then m[2] else m[1]) else tostring(res), C.Green)
				refresh()
				renderStrip()
			else
				showToast(msg(res), C.Coral)
			end
		end)
	end
	local later = button(incPop, "Later", UDim2.new(0.5, -110, 1, -42), UDim2.fromOffset(220, 32), tx("ตัดสินใจทีหลัง (ไม่ตอบ = ทางปลอดภัย)", "Decide later (no answer = safe)"), C.Grey, 13)
	later.ZIndex = 41
	later.Activated:Connect(function() incPop.Visible = false end)
	incPop.Visible = true
end
incBtn.Activated:Connect(function()
	local run = currentStripRun()
	if run then openIncident(run) end
end)

-- ============================================================ CHEST REWARD POPUP
local RW, RH = 500, 330
local rewardPop = frame(gui, "RewardPopup", UDim2.fromScale(0.5, 0.5), UDim2.fromOffset(RW, RH), C.Cream)
rewardPop.AnchorPoint = Vector2.new(0.5, 0.5)
rewardPop.Visible = false
rewardPop.ZIndex = 45
corner(rewardPop, 18)
stroke(rewardPop, C.Gold, 4)
fitScale(rewardPop, RW, RH, 16, 16)

local function rewardIcon(r)
	if r.Icon and r.Icon ~= "" then return r.Icon end
	if r.Kind == "Coins" then return COIN_ICON end
	if r.Kind == "Material" then local s = MaterialRegistry[r.Id] return s and s.Icon or "" end
	if r.Kind == "Item" then local s = ItemRegistry[r.Id] return s and s.Icon or "" end
	return ""
end

local function showRewards(payload)
	clear(rewardPop)
	local tier = tierOf(payload.Tier)
	local z = Config.ZonesById[payload.ZoneId] or Config.Zones[1]
	local chest = image(rewardPop, "Chest", UDim2.fromOffset(14, 10), UDim2.fromOffset(110, 110), tier.ChestOpen, 46)
	chest.Size = UDim2.fromOffset(40, 40)
	TweenService:Create(chest, TweenInfo.new(0.45, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Size = UDim2.fromOffset(110, 110) }):Play()
	label(rewardPop, "Title", UDim2.fromOffset(134, 14), UDim2.new(1, -148, 0, 36), tx("เปิดหีบสำรวจแล้ว!", "Chest opened!"), 24, C.Wood, Enum.Font.FredokaOne).ZIndex = 46
	label(rewardPop, "Sub", UDim2.fromOffset(134, 50), UDim2.new(1, -148, 0, 24), ("%s  |  %s %s"):format(zoneName(z), tx("ระดับ", "Tier"), if isEn() then tier.EN else tier.TH), 15, C.WoodLight).ZIndex = 46
	image(rewardPop, "TierIcon", UDim2.fromOffset(134, 76), UDim2.fromOffset(36, 36), tier.Icon, 46)
	if payload.Great then
		local g = label(rewardPop, "Great", UDim2.fromOffset(176, 78), UDim2.new(1, -190, 0, 30), tx("สำเร็จยอดเยี่ยม! รางวัล x2", "Great Success! Rewards x2"), 17, C.Coral, Enum.Font.FredokaOne)
		g.ZIndex = 46
	end
	local grid = Instance.new("ScrollingFrame")
	grid.Name = "Grid"
	grid.Position = UDim2.fromOffset(14, 126)
	grid.Size = UDim2.new(1, -28, 0, 136)
	grid.BackgroundTransparency = 1
	grid.BorderSizePixel = 0
	grid.ScrollBarThickness = 5
	grid.AutomaticCanvasSize = Enum.AutomaticSize.Y
	grid.CanvasSize = UDim2.new()
	grid.ZIndex = 46
	grid.Parent = rewardPop
	local gl = Instance.new("UIGridLayout")
	gl.CellSize = UDim2.fromOffset(86, 64)
	gl.CellPadding = UDim2.fromOffset(6, 6)
	gl.SortOrder = Enum.SortOrder.LayoutOrder
	gl.Parent = grid
	for i, r in ipairs(payload.Rewards or {}) do
		local cell = frame(grid, "R" .. i, UDim2.new(), UDim2.new(), C.White)
		cell.LayoutOrder = i
		cell.ZIndex = 46
		corner(cell, 10)
		local rar = r.Rarity
		stroke(cell, if r.Kind == "Relic" then C.Gold elseif rar == "Legendary" or rar == "Epic" then Color3.fromRGB(170, 100, 230) elseif rar == "Rare" then C.Blue else C.Parchment, 2)
		local ri = image(cell, "I", UDim2.new(0.5, -20, 0, 2), UDim2.fromOffset(40, 40), rewardIcon(r), 47)
		if r.Kind == "Relic" and tonumber(r.Piece) then pieceBadge(ri, tonumber(r.Piece) :: number, true, 16, 48) end -- [ExpeditionsRelics 2026-12-18]
		local nm = if r.Kind == "Coins" then tx("เหรียญ", "Coins") else (if isEn() then (r.Name or r.Id) else (r.TH or r.Name or r.Id))
		local ql = label(cell, "Q", UDim2.fromOffset(2, 42), UDim2.new(1, -4, 0, 20), ("%s x%d"):format(nm, r.Qty or 1), 12, C.Wood, nil, Enum.TextXAlignment.Center)
		ql.ZIndex = 47
		ql.TextTruncate = Enum.TextTruncate.AtEnd
	end
	local hint = label(rewardPop, "Hint", UDim2.new(0, 14, 1, -60), UDim2.new(1, -170, 0, 50), tx("วัตถุดิบไปคราฟยา/น้ำยารีสเตตัสที่โต๊ะคราฟ หมูกลับฟาร์มแล้วกำลังพักฟื้น", "Use materials at the crafting table for potions and Re-stat Potions. Your pigs are home, resting."), 13, C.WoodLight)
	hint.ZIndex = 46
	local ok = button(rewardPop, "OK", UDim2.new(1, -150, 1, -56), UDim2.fromOffset(136, 44), tx("เยี่ยม!", "Great!"), C.Green, 18)
	ok.ZIndex = 46
	ok.Activated:Connect(function() rewardPop.Visible = false end)
	rewardPop.Visible = true
end

-- ============================================================ chest prompts: only the owner sees theirs
local function guardPrompt(p)
	if not p:IsA("ProximityPrompt") then return end
	local owner = p:GetAttribute("OwnerUserId")
	if owner ~= nil and owner ~= player.UserId then
		p.Enabled = false
		local body = p.Parent
		local cd = body and body:FindFirstChildOfClass("ClickDetector")
		if cd then cd.MaxActivationDistance = 0 end
	end
end
for _, p in ipairs(CollectionService:GetTagged("ExpeditionChestPrompt")) do guardPrompt(p) end
CollectionService:GetInstanceAddedSignal("ExpeditionChestPrompt"):Connect(guardPrompt)

-- ============================================================ resting badges over my pen pigs
local badges = {}
local function updateBadges()
	local t = now()
	local alive = {}
	for _, m in ipairs(CollectionService:GetTagged(PigTag)) do
		if m:IsA("Model") and m:GetAttribute("OwnerUserId") == player.UserId and m.PrimaryPart then
			local untilT = tonumber(m:GetAttribute("ExpRestUntil")) or 0
			if untilT > t then
				alive[m] = true
				local b = badges[m]
				if not b or not b.Gui.Parent then
					local bb = Instance.new("BillboardGui")
					bb.Name = "ExpRest_" .. tostring(m:GetAttribute("PigId") or m.Name)
					bb.Adornee = m.PrimaryPart
					bb.Size = UDim2.fromOffset(112, 34)
					bb.StudsOffsetWorldSpace = Vector3.new(0, 4.6, 0)
					bb.AlwaysOnTop = true
					bb.MaxDistance = 60
					bb.Parent = badgeFolder
					local bg = frame(bb, "Bg", UDim2.new(), UDim2.fromScale(1, 1), Color3.fromRGB(60, 80, 130), 0.15)
					corner(bg, 17)
					image(bg, "I", UDim2.fromOffset(2, 1), UDim2.fromOffset(32, 32), A.state_resting)
					local l = label(bg, "T", UDim2.fromOffset(36, 2), UDim2.new(1, -40, 1, -4), "", 15, C.White, Enum.Font.FredokaOne)
					b = { Gui = bb, Lbl = l }
					badges[m] = b
				end
				b.Lbl.Text = Calc.FormatTime(untilT - t)
			end
		end
	end
	for m, b in pairs(badges) do
		if not alive[m] then
			b.Gui:Destroy()
			badges[m] = nil
		end
	end
end

-- ============================================================ live ticker (progress, timers)
-- [ExpeditionsArt 2026-12-18] per-frame motion is only a handful of property writes and runs only while the strip is open
local stripFrac = 0
local shownFrac = 0
local SHIP_HALF = SHIP_W / 2 / SW
local function animateStrip(dt)
	if not strip.Visible then return end
	shownFrac += (stripFrac - shownFrac) * math.min(1, dt * 3) -- ease toward the real progress (smooth jumps)
	local t = os.clock()
	-- scene pans left -> right with the progress, plus a slow drift so it never looks static
	local drift = math.sin(t * 0.35) * 6
	scenePan.Position = UDim2.fromOffset(math.floor(-8 - PAN_RANGE * shownFrac + drift), scenePan.Position.Y.Offset)
	-- airship: left edge at X 0.08 at 0%, centre at X 0.78 on arrival; gentle bob and sway
	local cx = (0.08 + SHIP_HALF) + (0.78 - 0.08 - SHIP_HALF) * shownFrac
	ship.Position = UDim2.new(cx, 0, 0.5, math.sin(t * 2.0) * 4)
	-- no Rotation: a rotated ancestor stops ViewportFrames (the pig portraits) from rendering
	for _, st in ipairs(streaks) do
		local x = (st.X0 - t * st.Speed) % (SW + 60) - 40
		st.F.Position = UDim2.fromOffset(x, st.Y + math.sin(t * 0.8 + st.X0) * 3)
	end
end

local function tick()
	if strip.Visible or pill.Visible then
		local run = currentStripRun()
		if run then
			local t = now()
			local span = math.max(1, (run.EndsAt or 0) - (run.StartedAt or 0))
			local frac = if run.Returned then 1 else math.clamp((t - (run.StartedAt or t)) / span, 0, 1)
			if RunService:IsStudio() and type(Workspace:GetAttribute("ExpeditionUIProgress")) == "number" then
				frac = math.clamp(Workspace:GetAttribute("ExpeditionUIProgress"), 0, 1) -- Studio-only visual test override
			end
			stripFrac = frac
			pFill.Size = UDim2.new(frac, 0, 1, 0)
			pPct.Text = ("%d%%"):format(math.floor(frac * 100))
			local left = math.max(0, (run.EndsAt or 0) - t)
			timeLbl.Text = if run.Returned then tx("ถึงแล้ว", "Home") else Calc.FormatTime(left)
			pillLbl.Text = if run.Returned then tx("ถึงแล้ว!", "Home!") else (zoneName(Config.ZonesById[run.ZoneId] or Config.Zones[1]) .. " " .. Calc.FormatTime(left))
		end
	end
	if window.Visible and tab == "Solo" then
		local right = body:FindFirstChild("Right")
		local picker = right and right:FindFirstChild("Picker")
		if picker then
			for _, card in ipairs(picker:GetChildren()) do
				local bl = card:FindFirstChild("Block")
				local ru = bl and bl:GetAttribute("RestUntil")
				if ru then bl.Text = tx("พัก ", "Rest ") .. Calc.FormatTime(ru - now()) end
			end
		end
	end
end

-- ============================================================ server events
if rEvent then
	rEvent.OnClientEvent:Connect(function(kind, payload)
		if kind == "Launched" then
			refresh()
			if type(payload) == "table" then
				stripRunId = payload.Id
				stripDismissed[payload.Id] = nil
			end
			stripMode = "Full"
			renderStrip()
			if window.Visible then renderWindow() end
		elseif kind == "Incident" then
			refresh()
			renderStrip()
			if type(payload) == "table" and payload.Incident and not payload.Incident.Resolved and not seenIncident[payload.Id] then
				seenIncident[payload.Id] = true
				if not window.Visible and not rewardPop.Visible then openIncident(payload) end
			end
		elseif kind == "Returned" then
			refresh()
			if type(payload) == "table" then
				local z = Config.ZonesById[payload.ZoneId] or Config.Zones[1]
				showToast((tx("เรือเหาะกลับจาก %s แล้ว! หีบรออยู่หน้าฟาร์ม", "The airship is back from %s! A chest waits at your farm")):format(zoneName(z)), C.Green)
				if stripRunId == payload.Id then
					local nextRun = travellingRuns()[1]
					stripRunId = nextRun and nextRun.Id or nil
				end
			end
			renderStrip()
			if window.Visible then renderWindow() end
		elseif kind == "ChestOpened" then
			if type(payload) == "table" then showRewards(payload) end
			task.spawn(function()
				refresh()
				if window.Visible then renderWindow() end
			end)
		elseif kind == "Coop" then
			coopState.MyRoom = payload
			if window.Visible and tab == "Coop" then
				if payload == nil then coopRefresh() end
				renderWindow()
			end
		elseif kind == "Toast" then
			showToast(msg(payload), C.Coral)
		end
	end)
end

if openSignal then
	openSignal.Event:Connect(function(which)
		openWindow(which)
	end)
end

-- keep the strip hidden while the dock window is open
window:GetPropertyChangedSignal("Visible"):Connect(function()
	renderStrip()
end)

-- Studio test hook: workspace attribute ExpeditionUITest = "open:Solo" | "open:Coop" | "open:Trips" | "open:Relics" | "strip" | "pill" | "close"
if RunService:IsStudio() then
	Workspace:GetAttributeChangedSignal("ExpeditionUITest"):Connect(function()
		local v = tostring(Workspace:GetAttribute("ExpeditionUITest") or "")
		local what = v:match("^open:(%a+)")
		if what then
			tab = what
			openWindow(what)
		elseif v == "strip" then
			window.Visible = false
			stripMode = "Full"
			stripDismissed = {}
			refresh()
			renderStrip()
		elseif v == "pill" then
			stripMode = "Pill"
			renderStrip()
		elseif v == "close" then
			window.Visible = false
			renderStrip()
		elseif v == "incident" then
			local run = currentStripRun()
			if run then openIncident(run) end
		end
	end)
end

-- initial load: show the strip if a run is already travelling (e.g. after rejoin)
task.spawn(function()
	task.wait(3)
	updateScalers()
	if refresh() and #travellingRuns() > 0 then
		stripMode = "Pill"
		renderStrip()
	end
end)

local acc, acc2 = 0, 0
RunService.Heartbeat:Connect(function(dt)
	animateStrip(dt)
	acc += dt
	acc2 += dt
	if acc >= 0.1 then
		acc = 0
		tick()
	end
	if acc2 >= 1 then
		acc2 = 0
		updateScalers()
		updateBadges()
		-- refresh data while something is travelling and has passed its end time (wait for the server return)
		local run = currentStripRun()
		if run and not run.Returned and now() > (run.EndsAt or 0) + 3 and (strip.Visible or pill.Visible) then
			task.spawn(function()
				refresh()
				renderStrip()
			end)
		end
	end
end)
updateScalers()
