--!strict
--[[ [CoopBooth 2026-12-15] Co-op Breeding Booth UI (ซุ้มยืมพ่อแม่พันธุ์)
  - กด E ที่ซุ้ม (ProximityPrompt ที่มี attribute CoopBoothFarmId) -> เจ้าของเปิด Host GUI / คนอื่นเปิด Guest GUI
  - ตัวเลขทุกอย่าง (โอกาส/ราคา/เงื่อนไข) มาจาก Server (Remotes.CoopBooth.*) ไม่คำนวณเอง
  - ธีม Cozy Valley (ครีม + ขอบไม้ + หัวส้มน้ำผึ้ง) ตาม GEMINI.md, FitScale UIScale (logical 760x500)
  - ไทยเป็นค่าเริ่มต้น / อังกฤษตาม PigUILanguage
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ProximityPromptService = game:GetService("ProximityPromptService")
local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local HttpService = game:GetService("HttpService")
local SoundService = game:GetService("SoundService")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"):WaitForChild("CoopBoothConfig"))
local Registry = require(Shared.Config:WaitForChild("PigBreedRegistry"))
local RarityColors = require(Shared.Config:WaitForChild("PigRarityConfig"))
local okPortrait, PigPortrait3D = pcall(require, Shared:WaitForChild("Modules"):WaitForChild("PigPortrait3D"))

local RemotesRoot = ReplicatedStorage:WaitForChild("Remotes")
local Folder = RemotesRoot:WaitForChild("CoopBooth", 60)
if not Folder then
	return
end
local R = {
	GetBoothInfo = Folder:WaitForChild("GetBoothInfo") :: RemoteFunction,
	OpenBooth = Folder:WaitForChild("OpenBooth") :: RemoteFunction,
	CloseBooth = Folder:WaitForChild("CloseBooth") :: RemoteFunction,
	GetCoopChances = Folder:WaitForChild("GetCoopChances") :: RemoteFunction,
	RequestCoopBreed = Folder:WaitForChild("RequestCoopBreed") :: RemoteFunction,
	BoothUpdated = Folder:WaitForChild("BoothUpdated") :: RemoteEvent,
	CoopBreedResult = Folder:WaitForChild("CoopBreedResult") :: RemoteEvent,
}

-- ===================================================================== helpers
local rgb = Color3.fromRGB
local C = {
	Panel = rgb(255, 246, 224), Panel2 = rgb(246, 230, 198), Wood = rgb(132, 74, 34), Tan = rgb(184, 132, 78),
	Text = rgb(72, 38, 16), Text2 = rgb(132, 86, 48), White = rgb(255, 255, 255), Head1 = rgb(246, 174, 52),
	Head2 = rgb(224, 128, 32), Red = rgb(224, 68, 76), Green = rgb(88, 178, 72), Green2 = rgb(62, 146, 52),
	Grey = rgb(190, 176, 156), Sel = rgb(255, 226, 150),
}
local ORDER = { "Common", "Uncommon", "Rare", "Epic", "Legend", "Special", "Secret" }

-- ไอคอนเป็นรูปที่เจนเองทั้งหมด (ห้ามใช้ Emoji ในเกม) -> Config.Icons
local ICON: { [string]: string } = Config.Icons or {}
local function icon(parent: Instance, key: string, pos: UDim2, size: UDim2, anchor: Vector2?): ImageLabel
	local im = Instance.new("ImageLabel")
	im.Name = "Icon"
	im.BackgroundTransparency = 1
	im.Image = ICON[key] or ""
	im.ScaleType = Enum.ScaleType.Fit
	im.AnchorPoint = anchor or Vector2.zero
	im.Position = pos
	im.Size = size
	im.ZIndex = 3
	im.Parent = parent
	return im
end
-- ป้าย = ไอคอนเล็กด้านซ้าย + ข้อความ (ใช้แทน "emoji + ข้อความ")
local function setIcon(holder: Instance, key: string?)
	local im = holder:FindFirstChild("Icon") :: ImageLabel?
	if im then
		im.Image = if key then (ICON[key] or "") else ""
		im.Visible = key ~= nil
	end
end

local function isEn(): boolean
	return player:GetAttribute("PigUILanguage") == "en"
end
local function T(th: string, en: string): string
	return if isEn() then en else th
end
local function comma(n: number?): string
	local s = tostring(math.floor(tonumber(n) or 0))
	local k
	repeat
		s, k = s:gsub("^(-?%d+)(%d%d%d)", "%1,%2")
	until k == 0
	return s
end
local function mmss(sec: number?): string
	local s = math.max(0, math.floor(tonumber(sec) or 0))
	return ("%02d:%02d"):format(s // 60, s % 60)
end
local function rarityColor(r: string?): Color3
	local key = if r == "Legend" then "Legendary" else r
	return (RarityColors :: any)[key or "Common"] or RarityColors.Common
end
local function rarityName(r: string?): string
	return if r == "Legend" then "Legendary" else (r or "Common")
end
local function breedName(breedId: string?): string
	local b = breedId and Registry.ById[breedId]
	if not b then
		return breedId or "?"
	end
	return if isEn() then (b.DisplayName or breedId) else (b.DisplayNameTH or b.DisplayName or breedId)
end

local REASONS: { [string]: { string } } = {
	BreedOwner = { "เลือกหมูของคุณในฟาร์ม", "Choose your own pig in your farm" },
	BreedStorage = { "หมูอยู่ในโกดัง", "Pig is in storage" },
	OnExpedition = { "หมูกำลังออกสำรวจ", "Pig is on an expedition" },
	BreedUnavailable = { "สายพันธุ์นี้ผสมไม่ได้", "This breed can't breed" },
	BreedReserved = { "หมูกำลังตั้งท้อง/รอคลอด", "Pig is reserved for a pregnancy" },
	BreedCooldown = { "หมูกำลังพักหลังผสมพันธุ์", "Breeding cooldown" },
	BreedAdult = { "ต้องโตเต็มวัย", "Must be an adult" },
	BreedSex = { "ต้องเป็นหมูต่างเพศกับหมูในซุ้ม", "Must be the opposite sex of the booth pig" },
	BreedHealth = { "สุขภาพต้องอย่างน้อย 80", "Health must be at least 80" },
	BreedCare = { "ดูแลอาหาร น้ำ ความสะอาด และความสุขก่อน", "Improve food, water, cleanliness and happiness" },
	BreedSamePig = { "เลือกหมูคนละตัว", "Choose a different pig" },
	BoothLocked = { "หมูตัวนี้ตั้งอยู่ที่ซุ้มของคุณ", "This pig is in your booth" },
	LimitedNoBreed = { "หมู Limited ผสมผ่านซุ้มไม่ได้", "Limited pigs can't co-op breed" },
	RarityGap = { "หมูของคุณมีระดับต่ำเกินไปที่จะรับยีนจากหมูตัวนี้", "Your pig's rarity is too low for this pig's genes" },
	NoStamina = { "ซุ้มหมดพลังงาน รอพักผ่อน", "Booth is out of stamina" },
	GuestCooldown = { "ใช้ซุ้มนี้ได้อีกครั้งใน", "You can use this booth again in" },
	FarmFull = { "คอกเต็ม ย้ายหมูเข้าโกดังก่อน", "Your pen is full" },
	NoGeneVial = { "ไม่มีน้ำยายีนระดับนี้", "You don't have this gene potion" },
	Insufficient = { "เหรียญไม่พอ", "Not enough coins" },
	BoothClosed = { "ซุ้มปิดอยู่", "The booth is closed" },
	HostLeft = { "เจ้าของซุ้มออกจากเกมแล้ว", "The owner left the game" },
	StaleRevision = { "ซุ้มเปลี่ยนราคา/หมู โหลดใหม่แล้ว ลองอีกครั้ง", "The booth changed. Reloaded — try again" },
	OwnBooth = { "นี่คือซุ้มของคุณเอง", "This is your own booth" },
	Showcase = { "หมู Limited โชว์อย่างเดียว ผสมไม่ได้", "Limited pig: showcase only" },
	CoopLocked = { "ปลดล็อกเมื่อผสมในฟาร์มครบ 5 ครั้ง หรือฟาร์ม Lv.3", "Unlocks after 5 home breeds or Farm Lv.3" },
	HostPigUnavailable = { "หมูในซุ้มไม่พร้อม", "The booth pig is unavailable" },
	SelectPig = { "เลือกหมูของคุณก่อน", "Select your pig first" },
	TooFar = { "เดินเข้าใกล้ซุ้มก่อน", "Move closer to the booth" },
	Wait = { "กรุณารอสักครู่", "Please wait" },
	Busy = { "มีผู้เล่นกำลังผสมอยู่ ลองใหม่อีกครั้ง", "Someone is breeding right now, try again" },
	FeeOutOfRange = { "ค่าบริการเกินเพดาน", "Host fee is out of range" },
	PigNotInFarm = { "หมูต้องอยู่ในฟาร์ม", "The pig must be in your farm" },
	Denied = { "ทำไม่ได้", "Not allowed" },
	Invalid = { "ข้อมูลไม่ถูกต้อง", "Invalid request" },
	Unavailable = { "ยังไม่พร้อมใช้งาน", "Currently unavailable" },
}
local function reasonText(code: string?, extra: any?): string
	if not code then
		return ""
	end
	local r = REASONS[code]
	local txt = if r then T(r[1], r[2]) else code
	if code == "GuestCooldown" and extra then
		txt ..= " " .. mmss(extra)
	end
	return txt
end

local function corner(i: Instance, r: number)
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, r)
	c.Parent = i
end
local function stroke(i: Instance, col: Color3, th: number)
	local s = Instance.new("UIStroke")
	s.Color = col
	s.Thickness = th
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	s.Parent = i
	return s
end
local function padding(i: Instance, l: number, r: number, t: number, b: number)
	local p = Instance.new("UIPadding")
	p.PaddingLeft, p.PaddingRight, p.PaddingTop, p.PaddingBottom = UDim.new(0, l), UDim.new(0, r), UDim.new(0, t), UDim.new(0, b)
	p.Parent = i
end
local function frame(parent: Instance, name: string, pos: UDim2, size: UDim2, color: Color3?, r: number?): Frame
	local f = Instance.new("Frame")
	f.Name = name
	f.Position = pos
	f.Size = size
	f.BackgroundColor3 = color or C.Panel2
	f.BackgroundTransparency = if color then 0 else 1
	f.BorderSizePixel = 0
	f.Parent = parent
	if r then
		corner(f, r)
	end
	return f
end
local function label(parent: Instance, name: string, text: string, pos: UDim2, size: UDim2, color: Color3?, font: Enum.Font?, maxSize: number?, align: Enum.TextXAlignment?): TextLabel
	local l = Instance.new("TextLabel")
	l.Name = name
	l.BackgroundTransparency = 1
	l.Position = pos
	l.Size = size
	l.Text = text
	l.TextColor3 = color or C.Text
	l.Font = font or Enum.Font.GothamBold
	l.TextScaled = true
	l.TextWrapped = true
	l.TextTruncate = Enum.TextTruncate.AtEnd
	l.TextXAlignment = align or Enum.TextXAlignment.Left
	local c = Instance.new("UITextSizeConstraint")
	c.MaxTextSize = maxSize or 16
	c.MinTextSize = 8
	c.Parent = l
	l.Parent = parent
	return l
end
local function button(parent: Instance, name: string, text: string, pos: UDim2, size: UDim2, color: Color3, maxSize: number?, iconKey: string?): TextButton
	local b = Instance.new("TextButton")
	b.Name = name
	b.Position = pos
	b.Size = size
	b.BackgroundColor3 = color
	b.AutoButtonColor = true
	b.BorderSizePixel = 0
	b.Text = text
	b.TextColor3 = C.White
	b.Font = Enum.Font.GothamBlack
	b.TextScaled = true
	b.TextTruncate = Enum.TextTruncate.AtEnd
	local c = Instance.new("UITextSizeConstraint")
	c.MaxTextSize = maxSize or 18
	c.MinTextSize = 8
	c.Parent = b
	corner(b, 10)
	stroke(b, C.Wood, 2)
	if iconKey then
		-- ไอคอนอยู่ในช่อง padding ซ้าย (UIPadding มีผลกับลูกทุกตัว จึงวางค่าลบ)
		local h = math.max(24, size.Y.Offset)
		local s = math.floor(h * 0.7)
		padding(b, s + 10, 6, 3, 3)
		icon(b, iconKey, UDim2.new(0, -(s + 4), 0.5, 0), UDim2.fromOffset(s, s), Vector2.new(0, 0.5))
	else
		padding(b, 6, 6, 3, 3)
	end
	b.Parent = parent
	return b
end
-- ข้อความที่มีไอคอนนำหน้า (ไอคอนสูงเท่าป้าย)
local function iconLabel(parent: Instance, name: string, key: string?, text: string, pos: UDim2, size: UDim2, color: Color3?, font: Enum.Font?, maxSize: number?, align: Enum.TextXAlignment?): TextLabel
	local h = math.max(14, size.Y.Offset)
	local l = label(parent, name, text, pos, size, color, font, maxSize, align)
	local p = Instance.new("UIPadding")
	p.PaddingLeft = UDim.new(0, h + 4)
	p.Parent = l
	local im = icon(l, key or "Pig", UDim2.new(0, -(h + 4), 0.5, 0), UDim2.fromOffset(h, h), Vector2.new(0, 0.5))
	im.Visible = key ~= nil
	return l
end
local function clear(parent: Instance)
	for _, ch in parent:GetChildren() do
		if ch:IsA("GuiObject") then
			ch:Destroy()
		end
	end
end

-- ===================================================================== sound + toast
local function playSoft()
	local s = Instance.new("Sound")
	s.SoundId = Config.SuccessSoundId
	s.Volume = 0.45
	s.Parent = SoundService
	s:Play()
	s.Ended:Once(function()
		s:Destroy()
	end)
	task.delay(5, function()
		if s.Parent then
			s:Destroy()
		end
	end)
end

local toastGui = Instance.new("ScreenGui")
toastGui.Name = "CoopBoothToast"
toastGui.ResetOnSpawn = false
toastGui.DisplayOrder = 64
toastGui.Parent = playerGui
local toastHolder = frame(toastGui, "Holder", UDim2.new(0.5, 0, 0, 64), UDim2.new(0.92, 0, 0, 220))
toastHolder.AnchorPoint = Vector2.new(0.5, 0)
local holderLimit = Instance.new("UISizeConstraint")
holderLimit.MaxSize = Vector2.new(460, 220)
holderLimit.Parent = toastHolder
local holderList = Instance.new("UIListLayout")
holderList.Padding = UDim.new(0, 6)
holderList.HorizontalAlignment = Enum.HorizontalAlignment.Center
holderList.SortOrder = Enum.SortOrder.LayoutOrder
holderList.Parent = toastHolder
local toastOrder = 0

local function toast(text: string, accent: Color3?, seconds: number?, iconKey: string?)
	toastOrder += 1
	local card = frame(toastHolder, "Toast", UDim2.new(), UDim2.new(1, 0, 0, 54), C.Panel, 12)
	card.LayoutOrder = toastOrder
	stroke(card, accent or C.Wood, 3)
	padding(card, if iconKey then 52 else 12, 12, 6, 6)
	if iconKey then
		icon(card, iconKey, UDim2.new(0, -44, 0.5, 0), UDim2.fromOffset(38, 38), Vector2.new(0, 0.5))
	end
	local l = label(card, "Text", text, UDim2.new(), UDim2.fromScale(1, 1), C.Text, Enum.Font.GothamBold, 17, Enum.TextXAlignment.Center)
	l.TextTruncate = Enum.TextTruncate.None
	task.delay(seconds or 5, function()
		local tw = TweenService:Create(card, TweenInfo.new(0.3), { BackgroundTransparency = 1 })
		tw:Play()
		tw.Completed:Wait()
		card:Destroy()
	end)
end

-- ===================================================================== window
local gui = Instance.new("ScreenGui")
gui.Name = "CoopBoothUI"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = false
gui.ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets
gui.DisplayOrder = 40
gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
gui.Enabled = false
gui.Parent = playerGui

local W, H = 760, 500
local panel = frame(gui, "Panel", UDim2.fromScale(0.5, 0.5), UDim2.fromOffset(W, H), C.Panel, 16)
panel.AnchorPoint = Vector2.new(0.5, 0.5)
stroke(panel, C.Wood, 4)
local grad = Instance.new("UIGradient")
grad.Color = ColorSequence.new(C.Panel, C.Panel2)
grad.Rotation = 90
grad.Parent = panel
local fit = Instance.new("UIScale")
fit.Name = "FitScale"
fit.Parent = panel
local function refit()
	local a = gui.AbsoluteSize
	if a.X < 2 then
		return
	end
	fit.Scale = math.clamp(math.min((a.X - 16) / W, (a.Y - 12) / H), 0.4, 1.15)
end
refit()
gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(refit)

local header = frame(panel, "Header", UDim2.new(), UDim2.new(1, 0, 0, 50), C.Head1, 16)
local hg = Instance.new("UIGradient")
hg.Color = ColorSequence.new(C.Head1, C.Head2)
hg.Rotation = 90
hg.Parent = header
local headerFix = frame(header, "Fix", UDim2.new(0, 0, 1, -16), UDim2.new(1, 0, 0, 16), C.Head2)
headerFix.ZIndex = 0
icon(header, "Booth", UDim2.fromOffset(10, 3), UDim2.fromOffset(44, 44))
local title = label(header, "Title", "", UDim2.fromOffset(60, 6), UDim2.new(1, -120, 1, -12), C.White, Enum.Font.FredokaOne, 24)
local titleStroke = Instance.new("UIStroke")
titleStroke.Color = C.Wood
titleStroke.Thickness = 1.5
titleStroke.Parent = title
local closeBtn = button(header, "Close", "X", UDim2.new(1, -48, 0, 7), UDim2.fromOffset(38, 36), C.Red, 20)

local body = frame(panel, "Body", UDim2.fromOffset(12, 58), UDim2.new(1, -24, 1, -68))

-- ===================================================================== state
local state = {
	FarmId = 0,
	Info = nil :: any,
	SelectedPig = nil :: string?,
	Potion = 0,
	HostFee = 0,
	ChancesSeq = 0,
	Busy = false,
}
local render: () -> () = function() end

local function fetchInfo(): boolean
	local ok, info = pcall(function()
		return R.GetBoothInfo:InvokeServer(state.FarmId)
	end)
	if ok and type(info) == "table" then
		state.Info = info
		return true
	end
	return false
end

local function close()
	gui.Enabled = false
	state.Info = nil
end
closeBtn.Activated:Connect(close)

local function pigListRow(parent: Instance, row: any, selected: boolean, onPick: () -> ()): TextButton
	local b = Instance.new("TextButton")
	b.Name = "Pig_" .. tostring(row.Id)
	b.Size = UDim2.new(1, 0, 0, 50)
	b.BackgroundColor3 = if selected then C.Sel else C.White
	b.AutoButtonColor = row.Reason == nil
	b.Text = ""
	b.BorderSizePixel = 0
	corner(b, 10)
	stroke(b, if selected then C.Head2 else C.Tan, if selected then 3 else 1.5)
	b.Parent = parent
	local chip = frame(b, "Chip", UDim2.fromOffset(6, 6), UDim2.fromOffset(6, 38), rarityColor(row.Rarity), 3)
	local gIcon = if row.Gender == "Male" then "Male" elseif row.Gender == "Female" then "Female" else nil
	iconLabel(b, "Name", gIcon, tostring(row.Name or "Pig"), UDim2.fromOffset(18, 4), UDim2.new(0.6, -18, 0, 22), C.Text, Enum.Font.GothamBlack, 16)
	iconLabel(b, "Rarity", if row.Limited then nil else "Gene", rarityName(row.Rarity) .. (if row.Limited then "" else (" " .. tostring(row.Gene))), UDim2.new(0.6, 0, 0, 4), UDim2.new(0.4, -8, 0, 22), rarityColor(row.Rarity), Enum.Font.GothamBlack, 14, Enum.TextXAlignment.Left)
	local sub = if row.Reason
		then (if row.Reason == "BreedReserved" and row.Gender == "Male"
			then (if isEn() then "Recently bred (mate pregnant)" else "เพิ่งผสมพันธุ์ (รอคู่คลอด)")
			else reasonText(row.Reason))
		else breedName(row.BreedId)
	if (row.Reason == "BreedCooldown" or (row.Reason == "BreedReserved" and row.Gender == "Male")) and row.Cooldown and row.Cooldown > 0 then
		sub ..= " " .. mmss(row.Cooldown)
	end
	label(b, "Sub", sub, UDim2.fromOffset(18, 26), UDim2.new(1, -26, 0, 18), if row.Reason then C.Red else C.Text2, Enum.Font.GothamBold, 13)
	if row.Reason and not selected then
		b.BackgroundColor3 = rgb(238, 228, 210)
	end
	chip.ZIndex = 2
	b.Activated:Connect(onPick)
	return b
end

local function scrollList(parent: Instance, name: string, pos: UDim2, size: UDim2): ScrollingFrame
	local s = Instance.new("ScrollingFrame")
	s.Name = name
	s.Position = pos
	s.Size = size
	s.BackgroundColor3 = C.Panel2
	s.BorderSizePixel = 0
	s.ScrollBarThickness = 6
	s.ScrollBarImageColor3 = C.Tan
	s.CanvasSize = UDim2.new()
	s.AutomaticCanvasSize = Enum.AutomaticSize.Y
	s.ScrollingDirection = Enum.ScrollingDirection.Y
	corner(s, 12)
	stroke(s, C.Tan, 2)
	padding(s, 6, 14, 6, 6)
	local l = Instance.new("UIListLayout")
	l.Padding = UDim.new(0, 5)
	l.SortOrder = Enum.SortOrder.LayoutOrder
	l.Parent = s
	s.Parent = parent
	return s
end

-- ===================================================================== GUEST
local guestRefs: any = {}

local function refreshChances()
	local info = state.Info
	if not info or not info.Booth or info.IsOwner then
		return
	end
	state.ChancesSeq += 1
	local seq = state.ChancesSeq
	local ok, res = pcall(function()
		return R.GetCoopChances:InvokeServer({ HostUserId = info.OwnerUserId, GuestPigId = state.SelectedPig, Potion = state.Potion })
	end)
	if seq ~= state.ChancesSeq or not gui.Enabled or not guestRefs.Bars then
		return
	end
	if not ok or type(res) ~= "table" then
		return
	end
	if res.Revision and info.Booth and res.Revision ~= info.Booth.Revision then
		fetchInfo()
		render()
		return
	end
	local chances = res.Chances or {}
	for _, r in ORDER do
		local bar = guestRefs.Bars[r]
		if bar then
			local pct = tonumber(chances[r]) or 0
			bar.Fill.Size = UDim2.new(math.clamp(pct / 100, 0, 1), 0, 1, 0)
			bar.Pct.Text = if pct <= 0 then "—" elseif pct < 10 then ("%.2f%%"):format(pct) else ("%.1f%%"):format(pct)
		end
	end
	guestRefs.GeneLine.Text = ("(%d + %s) ÷ 2 + %d = %s   •   %s ×%.2f"):format(
		res.GuestGene or 0, ("%g"):format(res.BorrowedGene or 0), res.PotionBonus or 0, ("%g"):format(res.TotalGene or 0),
		T("โชค", "Luck"), res.Luck or 1)
	guestRefs.Fees.Text = ("%s %s   •   %s %s"):format(T("ค่าระบบ", "System Fee"), comma(res.SystemFee), T("ค่าเจ้าของ", "Host Fee"), comma(res.HostFee))
	guestRefs.Total.Text = ("%s %s Coins   (%s %s)"):format(T("รวม", "Total"), comma(res.Total), T("มี", "You have"), comma(res.Coins))
	local st = res.Stamina or {}
	if (st.Value or 0) > 0 then
		guestRefs.Stamina.Text = ("Stamina %d/%d"):format(st.Value or 0, st.Max or 5)
		setIcon(guestRefs.Stamina, "Stamina")
	else
		guestRefs.Stamina.Text = ("%s %s"):format(T("พักผ่อน", "Resting"), mmss(st.NextIn))
		setIcon(guestRefs.Stamina, "Rest")
	end
	local reason = res.Reason
	local btn: TextButton = guestRefs.Breed
	if reason then
		btn.BackgroundColor3 = C.Grey
		btn.AutoButtonColor = false
		btn.Text = reasonText(reason, res.GuestCooldown)
		setIcon(btn, if reason == "GuestCooldown" or reason == "NoStamina" then "Rest" else "Lock")
		btn:SetAttribute("Blocked", true)
	else
		btn.BackgroundColor3 = C.Green
		btn.AutoButtonColor = true
		btn.Text = ("%s — %s"):format(T("ผสมพันธุ์", "BREED"), comma(res.Total))
		setIcon(btn, "Heart")
		btn:SetAttribute("Blocked", false)
	end
end

local function doBreed()
	local info = state.Info
	if state.Busy or not info or not info.Booth then
		return
	end
	if guestRefs.Breed and guestRefs.Breed:GetAttribute("Blocked") then
		return
	end
	state.Busy = true
	guestRefs.Breed.Text = T("กำลังผสมพันธุ์...", "Breeding...")
	local requestId = HttpService:GenerateGUID(false)
	local ok, res = pcall(function()
		return R.RequestCoopBreed:InvokeServer({
			HostUserId = info.OwnerUserId,
			GuestPigId = state.SelectedPig,
			Potion = state.Potion,
			Revision = info.Booth.Revision,
			RequestId = requestId,
		})
	end)
	state.Busy = false
	if not ok or type(res) ~= "table" then
		toast(reasonText("Unavailable"), C.Red, nil, "Warning")
	elseif not res.Ok then
		toast(reasonText(res.Code), C.Red, nil, "Warning")
		if res.Code == "StaleRevision" or res.Code == "BoothClosed" or res.Code == "HostLeft" then
			fetchInfo()
		end
	end
	if gui.Enabled then
		fetchInfo()
		state.SelectedPig = nil
		state.Potion = 0
		render()
	end
end

local function renderGuest(info: any)
	guestRefs = {}
	local booth = info.Booth
	title.Text = T("ซุ้มยืมพ่อแม่พันธุ์ • ", "CO-OP BREEDING • ") .. tostring(info.OwnerName)
	if not booth then
		local card = frame(body, "Closed", UDim2.fromScale(0.15, 0.25), UDim2.fromScale(0.7, 0.4), C.White, 14)
		stroke(card, C.Tan, 2)
		padding(card, 16, 16, 12, 12)
		label(card, "Msg", T("ซุ้มนี้ยังไม่เปิด เจ้าของฟาร์มต้องเลือกหมูมาตั้งก่อน", "This booth is closed. The farm owner hasn't put a pig up yet."),
			UDim2.new(), UDim2.fromScale(1, 1), C.Text, Enum.Font.GothamBold, 20, Enum.TextXAlignment.Center)
		return
	end
	-- ซ้าย: หมูในซุ้ม + รายชื่อหมูเรา
	local left = frame(body, "Left", UDim2.new(), UDim2.new(0, 300, 1, 0))
	local hostCard = frame(left, "HostCard", UDim2.new(), UDim2.new(1, 0, 0, 150), C.White, 12)
	stroke(hostCard, rarityColor(booth.Rarity), 3)
	local vp = Instance.new("ViewportFrame")
	vp.Name = "Portrait"
	vp.BackgroundColor3 = C.Panel2
	vp.Position = UDim2.fromOffset(8, 8)
	vp.Size = UDim2.fromOffset(110, 134)
	corner(vp, 10)
	vp.Parent = hostCard
	label(hostCard, "Tag", T("หมูในซุ้ม", "HOST PIG"), UDim2.fromOffset(126, 6), UDim2.new(1, -134, 0, 18), C.Text2, Enum.Font.GothamBlack, 13)
	label(hostCard, "Rarity", string.upper(rarityName(booth.Rarity)) .. " PIGGY", UDim2.fromOffset(126, 24), UDim2.new(1, -134, 0, 24), rarityColor(booth.Rarity), Enum.Font.FredokaOne, 20)
	iconLabel(hostCard, "Name", if booth.Gender == "Male" then "Male" else "Female", tostring(booth.PigName), UDim2.fromOffset(126, 50), UDim2.new(1, -134, 0, 20), C.Text, Enum.Font.GothamBlack, 15)
	label(hostCard, "Owner", T("เจ้าของ: ", "Owner: ") .. tostring(info.OwnerName), UDim2.fromOffset(126, 72), UDim2.new(1, -134, 0, 18), C.Text2, Enum.Font.GothamBold, 13)
	iconLabel(hostCard, "Gene", "Gene", ("Gene: %d → %s"):format(booth.Gene, ("%g"):format(booth.BorrowedGene)), UDim2.fromOffset(126, 92), UDim2.new(1, -134, 0, 20), C.Text, Enum.Font.GothamBold, 15)
	guestRefs.Stamina = iconLabel(hostCard, "Stamina", "Stamina", "", UDim2.fromOffset(126, 116), UDim2.new(1, -134, 0, 20), C.Text, Enum.Font.GothamBold, 15)
	if okPortrait then
		local b = workspace:FindFirstChild("World") and workspace.World:FindFirstChild("FarmPlots")
		local fm = b and b:FindFirstChild("Farm " .. tostring(info.FarmId))
		local display = fm and fm:FindFirstChild("CoopBooth") and fm.CoopBooth:FindFirstChild("DisplayPig")
		if display then
			pcall(PigPortrait3D.Mount, vp, display, { RotateSpeed = 0.6, SpinSafe = true })
		end
	end
	label(left, "YourPig", T("เลือกหมูของคุณ (ต่างเพศ โตเต็มวัย)", "YOUR PIG (opposite sex, adult)"), UDim2.fromOffset(4, 156), UDim2.new(1, -8, 0, 20), C.Text2, Enum.Font.GothamBlack, 14)
	local list = scrollList(left, "MyPigs", UDim2.fromOffset(0, 178), UDim2.new(1, 0, 1, -178))
	for i, row in info.Pigs or {} do
		local r = pigListRow(list, row, state.SelectedPig == row.Id, function()
			if row.Reason then
				toast(reasonText(row.Reason), C.Red, 3, "Warning")
				return
			end
			state.SelectedPig = row.Id
			render()
		end)
		r.LayoutOrder = i
	end
	if #(info.Pigs or {}) == 0 then
		label(list, "Empty", T("ไม่มีหมูในฟาร์ม", "No pigs in your farm"), UDim2.new(), UDim2.new(1, 0, 0, 30), C.Text2)
	end

	-- ขวา: น้ำยา / โอกาส / ค่าใช้จ่าย / ปุ่มผสม
	local right = frame(body, "Right", UDim2.fromOffset(312, 0), UDim2.new(1, -312, 1, 0))
	label(right, "PotionTitle", T("น้ำยายีน (ไม่บังคับ)", "Gene Potion (optional)"), UDim2.new(), UDim2.new(1, 0, 0, 20), C.Text2, Enum.Font.GothamBlack, 14)
	local potions = info.Potions or {}
	for lv = 0, 3 do
		local owned = tonumber(potions[tostring(lv)]) or 0
		local txt = if lv == 0 then T("ไม่ใช้", "None") else ("Lv.%d (x%d)"):format(lv, owned)
		local selected = state.Potion == lv
		local col = if selected then C.Head2 elseif lv > 0 and owned <= 0 then C.Grey else C.Tan
		local b = button(right, "Potion" .. lv, txt, UDim2.new(lv * 0.25, 2, 0, 22), UDim2.new(0.25, -4, 0, 34), col, 15, if lv > 0 then "PotionLv" .. lv else nil)
		b.Activated:Connect(function()
			if lv > 0 and owned <= 0 then
				toast(reasonText("NoGeneVial"), C.Red, 3, "Warning")
				return
			end
			state.Potion = lv
			render()
		end)
	end
	local chanceBox = frame(right, "Chances", UDim2.fromOffset(0, 62), UDim2.new(1, 0, 0, 214), C.White, 12)
	stroke(chanceBox, C.Tan, 2)
	padding(chanceBox, 10, 10, 6, 6)
	label(chanceBox, "Head", T("โอกาสได้ลูกหมูแต่ละระดับ (คำนวณจาก Server)", "Offspring chances (from server)"), UDim2.new(), UDim2.new(1, 0, 0, 18), C.Text2, Enum.Font.GothamBlack, 13)
	guestRefs.Bars = {}
	for i, r in ORDER do
		local y = 20 + (i - 1) * 22
		label(chanceBox, "N" .. r, rarityName(r), UDim2.fromOffset(0, y), UDim2.new(0, 92, 0, 20), rarityColor(r), Enum.Font.GothamBlack, 14)
		local track = frame(chanceBox, "T" .. r, UDim2.fromOffset(96, y + 4), UDim2.new(1, -160, 0, 12), C.Panel2, 6)
		local fill = frame(track, "Fill", UDim2.new(), UDim2.new(0, 0, 1, 0), rarityColor(r), 6)
		local pct = label(chanceBox, "P" .. r, "—", UDim2.new(1, -60, 0, y), UDim2.fromOffset(60, 20), C.Text, Enum.Font.GothamBold, 14, Enum.TextXAlignment.Right)
		guestRefs.Bars[r] = { Fill = fill, Pct = pct }
	end
	guestRefs.GeneLine = iconLabel(chanceBox, "Gene", "Gene", "", UDim2.fromOffset(0, 178), UDim2.new(1, 0, 0, 20), C.Text, Enum.Font.GothamBold, 13)
	local feeBox = frame(right, "FeeBox", UDim2.fromOffset(0, 282), UDim2.new(1, 0, 0, 66), C.White, 12)
	stroke(feeBox, C.Tan, 2)
	padding(feeBox, 10, 10, 6, 6)
	guestRefs.Fees = label(feeBox, "Fees", "", UDim2.new(), UDim2.new(1, 0, 0, 22), C.Text2, Enum.Font.GothamBold, 14)
	guestRefs.Total = iconLabel(feeBox, "Total", "Coin", "", UDim2.fromOffset(0, 24), UDim2.new(1, 0, 0, 28), C.Text, Enum.Font.GothamBlack, 17)
	local breedBtn = button(right, "Breed", T("กำลังคำนวณ...", "Loading..."), UDim2.new(0, 0, 1, -66), UDim2.new(1, 0, 0, 60), C.Grey, 22, "Lock")
	breedBtn:SetAttribute("Blocked", true)
	guestRefs.Breed = breedBtn
	breedBtn.Activated:Connect(doBreed)
	if info.Unlocked == false then
		local note = label(right, "Unlock", ("%s (%d/%d • Lv.%d/%d)"):format(reasonText("CoopLocked"), info.HomeBreeds or 0, info.NeedHomeBreeds or 5, info.FarmLevel or 1, info.NeedFarmLevel or 3),
			UDim2.new(0, 0, 1, -92), UDim2.new(1, 0, 0, 22), C.Red, Enum.Font.GothamBold, 13)
		note.TextXAlignment = Enum.TextXAlignment.Center
	end
	task.spawn(refreshChances)
end

-- ===================================================================== HOST
local hostRefs: any = {}

local function hostCalc()
	local info = state.Info
	if not info or not hostRefs.Summary then
		return
	end
	local row = nil
	for _, r in info.Pigs or {} do
		if r.Id == state.SelectedPig then
			row = r
		end
	end
	if not row then
		hostRefs.Summary.Text = T("เลือกหมูโตเต็มวัย 1 ตัวจากรายชื่อด้านซ้าย", "Pick one adult pig from the list")
		hostRefs.Detail.Text = ""
		return
	end
	if row.Limited then
		hostRefs.Summary.Text = T("Limited: ตั้งโชว์ได้อย่างเดียว (Showcase) ไม่มีปุ่มผสมและไม่รับค่าบริการ", "Limited: showcase only (no breeding, no fee)")
		hostRefs.Detail.Text = ""
		hostRefs.FeeBox.Text = "0"
		return
	end
	local fee = (info.Fees or {})[row.Rarity] or { SystemFee = 0, HostFeeMax = 0 }
	state.HostFee = math.clamp(math.floor(state.HostFee), 0, fee.HostFeeMax)
	hostRefs.FeeBox.Text = tostring(state.HostFee)
	local total = fee.SystemFee + state.HostFee
	local net = math.floor(state.HostFee * (1 - (info.Tax or 0.1)))
	hostRefs.Summary.Text = ("%s %s • %s 0–%s"):format(T("ค่าระบบ", "System Fee"), comma(fee.SystemFee), T("เพดานค่าเจ้าของ", "Host Fee cap"), comma(fee.HostFeeMax))
	hostRefs.Detail.Text = ("%s %s • %s %s (%s 10%%)"):format(T("คนยืมจ่าย", "Guest pays"), comma(total), T("คุณได้", "You get"), comma(net), T("หักภาษี", "after tax"))
end

local function renderHost(info: any)
	hostRefs = {}
	title.Text = T("ซุ้มของฉัน • ยืมพ่อแม่พันธุ์", "MY CO-OP BOOTH")
	local booth = info.Booth
	if not state.SelectedPig and booth then
		state.SelectedPig = booth.PigId
		state.HostFee = booth.HostFee
	end
	local left = frame(body, "Left", UDim2.new(), UDim2.new(0, 330, 1, 0))
	label(left, "Head", T("เลือกหมูที่จะตั้งที่ซุ้ม (โตเต็มวัย)", "Choose a pig for your booth (adult)"), UDim2.new(), UDim2.new(1, 0, 0, 20), C.Text2, Enum.Font.GothamBlack, 14)
	local list = scrollList(left, "Pigs", UDim2.fromOffset(0, 24), UDim2.new(1, 0, 1, -24))
	for i, row in info.Pigs or {} do
		local r = pigListRow(list, row, state.SelectedPig == row.Id, function()
			if row.Reason then
				toast(reasonText(row.Reason), C.Red, 3, "Warning")
				return
			end
			state.SelectedPig = row.Id
			render()
		end)
		r.LayoutOrder = i
		if booth and booth.PigId == row.Id then
			local tag = label(r, "InBooth", T("อยู่ในซุ้ม", "IN BOOTH"), UDim2.new(1, -96, 0, 26), UDim2.fromOffset(88, 18), C.Green2, Enum.Font.GothamBlack, 12, Enum.TextXAlignment.Right)
			tag.ZIndex = 3
		end
	end

	local right = frame(body, "Right", UDim2.fromOffset(342, 0), UDim2.new(1, -342, 1, 0))
	local status = frame(right, "Status", UDim2.new(), UDim2.new(1, 0, 0, 92), C.White, 12)
	stroke(status, if booth then rarityColor(booth.Rarity) else C.Tan, 2)
	padding(status, 10, 10, 6, 6)
	local st = info.Stamina or {}
	local resting = (st.Value or 0) <= 0 and (st.NextIn or 0) > 0
	local stText = if not resting then ("Stamina %d/%d"):format(st.Value or 0, st.Max or 5)
		else ("%s %s"):format(T("พักผ่อน", "Resting"), mmss(st.NextIn))
	if (st.Value or 0) < (st.Max or 5) and (st.NextIn or 0) > 0 then
		stText ..= ("  (+1 %s %s)"):format(T("ใน", "in"), mmss(st.NextIn))
	end
	iconLabel(status, "State", if booth then "Check" else "Stop", if booth then ("%s: %s (%s)"):format(T("เปิดอยู่", "OPEN"), tostring(booth.PigName), rarityName(booth.Rarity))
		else T("ซุ้มปิดอยู่", "Booth closed"), UDim2.new(), UDim2.new(1, 0, 0, 24), C.Text, Enum.Font.GothamBlack, 16)
	iconLabel(status, "Stamina", if resting then "Rest" else "Stamina", stText, UDim2.fromOffset(0, 26), UDim2.new(1, 0, 0, 20), C.Text, Enum.Font.GothamBold, 14)
	iconLabel(status, "Pop", "Star", ("%s %d  •  %s %d/%d / Lv.%d/%d"):format(T("ชื่อเสียงซุ้ม", "Popularity"), info.Popularity or 0, T("ปลดล็อก", "Unlock"), info.HomeBreeds or 0, info.NeedHomeBreeds or 5, info.FarmLevel or 1, info.NeedFarmLevel or 3),
		UDim2.fromOffset(0, 50), UDim2.new(1, 0, 0, 20), C.Text2, Enum.Font.GothamBold, 13)

	local feeCard = frame(right, "FeeCard", UDim2.fromOffset(0, 100), UDim2.new(1, 0, 0, 176), C.White, 12)
	stroke(feeCard, C.Tan, 2)
	padding(feeCard, 10, 10, 8, 8)
	label(feeCard, "Head", T("ตั้งค่าเจ้าของ (Host Fee)", "Set Host Fee"), UDim2.new(), UDim2.new(1, 0, 0, 20), C.Text2, Enum.Font.GothamBlack, 14)
	local minus = button(feeCard, "Minus", "−", UDim2.fromOffset(0, 26), UDim2.fromOffset(44, 40), C.Tan, 22)
	local box = Instance.new("TextBox")
	box.Name = "Fee"
	box.Position = UDim2.fromOffset(50, 26)
	box.Size = UDim2.new(1, -204, 0, 40)
	box.BackgroundColor3 = C.Panel
	box.TextColor3 = C.Text
	box.Font = Enum.Font.GothamBlack
	box.TextScaled = true
	box.ClearTextOnFocus = false
	box.Text = tostring(state.HostFee)
	corner(box, 8)
	stroke(box, C.Tan, 2)
	local bc = Instance.new("UITextSizeConstraint")
	bc.MaxTextSize = 20
	bc.Parent = box
	box.Parent = feeCard
	hostRefs.FeeBox = box
	local plus = button(feeCard, "Plus", "+", UDim2.new(1, -148, 0, 26), UDim2.fromOffset(44, 40), C.Tan, 22)
	local zero = button(feeCard, "Zero", "0", UDim2.new(1, -98, 0, 26), UDim2.fromOffset(44, 40), C.Head2, 18)
	local maxB = button(feeCard, "Max", "MAX", UDim2.new(1, -48, 0, 26), UDim2.fromOffset(48, 40), C.Head2, 16)
	hostRefs.Summary = label(feeCard, "Summary", "", UDim2.fromOffset(0, 74), UDim2.new(1, 0, 0, 40), C.Text2, Enum.Font.GothamBold, 14)
	hostRefs.Detail = label(feeCard, "Detail", "", UDim2.fromOffset(0, 116), UDim2.new(1, 0, 0, 40), C.Text, Enum.Font.GothamBlack, 15)
	local function capOf(): number
		for _, r in info.Pigs or {} do
			if r.Id == state.SelectedPig then
				local f = (info.Fees or {})[r.Rarity]
				return if f then f.HostFeeMax else 0
			end
		end
		return 0
	end
	local function step(): number
		local cap = capOf()
		return if cap >= 40000 then 5000 elseif cap >= 10000 then 1000 elseif cap >= 2000 then 250 else 50
	end
	minus.Activated:Connect(function()
		state.HostFee = math.max(0, state.HostFee - step())
		hostCalc()
	end)
	plus.Activated:Connect(function()
		state.HostFee = math.min(capOf(), state.HostFee + step())
		hostCalc()
	end)
	zero.Activated:Connect(function()
		state.HostFee = 0
		hostCalc()
	end)
	maxB.Activated:Connect(function()
		state.HostFee = capOf()
		hostCalc()
	end)
	box.FocusLost:Connect(function()
		local n = tonumber((box.Text:gsub("[^%d]", "")))
		state.HostFee = n or 0
		hostCalc()
	end)

	local openBtn = button(right, "Open", if booth then T("อัปเดตซุ้ม", "Update Booth") else T("เปิดซุ้ม", "Open Booth"),
		UDim2.new(0, 0, 1, -60), UDim2.new(if booth then 0.58 else 1, if booth then -4 else 0, 0, 56), C.Green, 20, if booth then "Refresh" else "Check")
	openBtn.Activated:Connect(function()
		if state.Busy then
			return
		end
		if not state.SelectedPig then
			toast(reasonText("SelectPig"), C.Red, 3, "Warning")
			return
		end
		state.Busy = true
		local ok, success, res = pcall(function()
			return R.OpenBooth:InvokeServer({ PigId = state.SelectedPig, HostFee = state.HostFee })
		end)
		state.Busy = false
		if ok and success and type(res) == "table" then
			state.Info = res
			toast(T("เปิดซุ้มแล้ว! หมูของคุณขึ้นโชว์ที่ซุ้ม", "Booth open! Your pig is on display"), C.Green, 3, "Check")
			playSoft()
		else
			toast(reasonText(if ok then res else "Unavailable"), C.Red, nil, "Warning")
			fetchInfo()
		end
		render()
	end)
	if booth then
		local closeB = button(right, "CloseBooth", T("ปิดซุ้ม", "Close Booth"), UDim2.new(0.58, 4, 1, -60), UDim2.new(0.42, -4, 0, 56), C.Red, 20, "Stop")
		closeB.Activated:Connect(function()
			if state.Busy then
				return
			end
			state.Busy = true
			local ok, success, res = pcall(function()
				return R.CloseBooth:InvokeServer()
			end)
			state.Busy = false
			if ok and success and type(res) == "table" then
				state.Info = res
				state.SelectedPig = nil
				toast(T("ปิดซุ้มแล้ว หมูกลับมาใช้งานได้ตามปกติ", "Booth closed. Your pig is free again"), C.Wood, 3, "Stop")
			else
				toast(reasonText(if ok then res else "Unavailable"), C.Red, nil, "Warning")
			end
			render()
		end)
	end
	if info.Unlocked == false then
		local lock = frame(right, "Locked", UDim2.new(0, 0, 1, -60), UDim2.new(1, 0, 0, 56), C.Grey, 10)
		lock.ZIndex = 5
		local l = iconLabel(lock, "Text", "Lock", ("%s (%d/%d • Lv.%d/%d)"):format(reasonText("CoopLocked"), info.HomeBreeds or 0, info.NeedHomeBreeds or 5, info.FarmLevel or 1, info.NeedFarmLevel or 3),
			UDim2.fromOffset(8, 4), UDim2.new(1, -16, 1, -8), C.White, Enum.Font.GothamBlack, 15, Enum.TextXAlignment.Center)
		l.ZIndex = 6
	end
	hostCalc()
end

render = function()
	clear(body)
	local info = state.Info
	if not info then
		return
	end
	if info.Empty then
		title.Text = T("ซุ้มยืมพ่อแม่พันธุ์", "CO-OP BREEDING")
		label(body, "Empty", T("ฟาร์มนี้ยังไม่มีเจ้าของ", "This farm has no owner yet"), UDim2.fromScale(0, 0.4), UDim2.fromScale(1, 0.15), C.Text, Enum.Font.GothamBold, 20, Enum.TextXAlignment.Center)
		return
	end
	if info.IsOwner then
		renderHost(info)
	else
		renderGuest(info)
	end
end

local function open(farmId: number)
	if state.Busy then
		return
	end
	state.FarmId = farmId
	state.SelectedPig = nil
	state.Potion = 0
	state.HostFee = 0
	if not fetchInfo() then
		toast(reasonText("Wait"), C.Red, 2, "Rest")
		return
	end
	gui.Enabled = true
	refit()
	render()
end

ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt, who: Player)
	if who ~= player then
		return
	end
	local farmId = prompt:GetAttribute("CoopBoothFarmId")
	if type(farmId) == "number" then
		open(farmId)
	end
end)

-- ซุ้มที่เปิดหน้าต่างอยู่เปลี่ยน (ราคา / ปิด / พลังงาน) -> โหลดใหม่ ไม่ใช้ค่าเก่า
R.BoothUpdated.OnClientEvent:Connect(function(farmId: number)
	if gui.Enabled and farmId == state.FarmId and not state.Busy then
		local prevRev = state.Info and state.Info.Booth and state.Info.Booth.Revision
		if fetchInfo() then
			local newRev = state.Info.Booth and state.Info.Booth.Revision
			if not state.Info.IsOwner and prevRev and prevRev ~= newRev then
				toast(reasonText("StaleRevision"), C.Head2, 3, "Refresh")
			end
			render()
		end
	end
end)

R.CoopBreedResult.OnClientEvent:Connect(function(res: any)
	if type(res) ~= "table" then
		return
	end
	if res.Kind == "Guest" and res.Ok and res.Child then
		local ch = res.Child
		toast(("%s %s (%s)! %s %s"):format(T("ผสมติดแล้ว! ได้ลูกหมู", "Success! New piglet"), breedName(ch.BreedId), rarityName(ch.Rarity),
			T("จ่าย", "Paid"), comma(res.Paid)), rarityColor(ch.Rarity), 6, "Heart")
		playSoft()
	elseif res.Kind == "HostIncome" then
		if (res.Amount or 0) > 0 then
			local txt = if res.Offline then T("รายได้จากซุ้มที่ค้างอยู่ +", "Pending booth income +") .. comma(res.Amount) .. " Coins"
				else T("มีผู้เล่นยืมหมูของคุณผสมพันธุ์ +", "A player bred with your pig +") .. comma(res.Amount) .. " Coins"
			toast(txt, C.Green, 6, "Bell")
		else
			toast(T("มีผู้เล่นยืมหมูของคุณผสมพันธุ์ (ฟรี)", "A player bred with your pig (free)"), C.Green, 5, "Bell")
		end
		if type(res.Milestone) == "table" then
			toast(("%s %d %s: %s"):format(T("ชื่อเสียงซุ้มครบ", "Booth popularity"), res.Milestone.Count or 0, T("ครั้ง", "breeds"), T(res.Milestone.TH or "", res.Milestone.EN or "")), C.Head2, 7, "Star")
		end
		playSoft()
	elseif res.Kind == "Announce" then
		toast(T(res.TextTH or "", res.TextEN or ""), rarityColor(res.Rarity), 7, "Celebrate")
	end
end)

-- หมูโชว์ที่ซุ้ม: หันซ้ายขวาช้า ๆ ฝั่ง client (idle) เฉพาะตัวที่อยู่ใกล้กล้อง
local basePivot: { [Model]: CFrame } = {}
CollectionService:GetInstanceRemovedSignal("CoopBoothDisplay"):Connect(function(m)
	basePivot[m :: Model] = nil
end)
RunService.RenderStepped:Connect(function()
	local cam = workspace.CurrentCamera
	if not cam then
		return
	end
	local t = os.clock()
	for _, inst in CollectionService:GetTagged("CoopBoothDisplay") do
		if inst:IsA("Model") and inst.Parent then
			local base = basePivot[inst]
			if not base then
				base = inst:GetPivot()
				basePivot[inst] = base
			end
			if (base.Position - cam.CFrame.Position).Magnitude < 90 then
				inst:PivotTo(base * CFrame.Angles(0, math.sin(t * 0.7) * 0.35, 0))
			end
		end
	end
end)

-- [Studio test hook] เปิดหน้าต่างจาก command bar: workspace:SetAttribute("CoopBoothOpenFarm", farmId)
if RunService:IsStudio() then
	workspace:GetAttributeChangedSignal("CoopBoothOpenFarm"):Connect(function()
		local id = workspace:GetAttribute("CoopBoothOpenFarm")
		if type(id) == "number" and id > 0 then
			open(id)
		end
	end)
end
