--[[
    ============================================================
    ADMIN ANNOUNCEMENT UI (2026-12-13) — every player
    ============================================================
    Location: StarterPlayer.StarterPlayerScripts.UI.AdminAnnouncementUI (LocalScript)
    Listens to Remotes.AdminAnnouncement (AdminServerOpsService):
      Broadcast      -> wooden/gold banner at the top (auto-hide ~8 s) + system chat line
      Reboot         -> red countdown banner "เซิร์ฟเวอร์จะรีบูตใน N วินาที"
      RebootStatus   -> banner text update (saving / moving)
      RebootDone     -> hide (Studio: no teleport)
    ReplicatedStorage attributes: AdminRebootEndsAt (late joiners see the countdown),
    AdminRebootHolding (reserved holding server -> full-screen "กำลังรีบูต" card)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local TextChatService = game:GetService("TextChatService")
local Workspace = game:GetService("Workspace")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")

local ICON_BROADCAST = "rbxassetid://136701058836668"
local ICON_REBOOT = "rbxassetid://70861554032354"

local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
local GOLD_L, GOLD, GOLD_D = rgb(255, 226, 140), rgb(255, 204, 92), rgb(196, 128, 40)
local CREAM, OUTLINE = rgb(255, 240, 214), rgb(48, 24, 8)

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

local screen = make("ScreenGui", {
	Name = "AdminAnnouncementUI",
	ResetOnSpawn = false,
	IgnoreGuiInset = true,
	ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	DisplayOrder = 70,
}, playerGui)

-- 760 x 118 design size, scaled down on phones
local holder = make("Frame", {
	Name = "Holder",
	AnchorPoint = Vector2.new(0.5, 0),
	Position = UDim2.new(0.5, 0, 0, -160),
	Size = UDim2.fromOffset(760, 118),
	BackgroundTransparency = 1,
	Visible = false,
}, screen)
local fit = make("UIScale", {}, holder)
local holdingScale: UIScale? = nil
local function refit()
	local cam = Workspace.CurrentCamera
	local vp = if cam then cam.ViewportSize else Vector2.new(1280, 720)
	local s = math.clamp(math.min(vp.X * 0.94 / 760, vp.Y * 0.22 / 118), 0.35, 1.15)
	fit.Scale = s
	if holdingScale and holdingScale.Parent then
		holdingScale.Scale = math.clamp(math.min(vp.X * 0.92 / 620, vp.Y * 0.65 / 200), 0.35, 1.15)
	end
end
refit()
screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(refit)
local function hookCam()
	local cam = Workspace.CurrentCamera
	if cam then
		cam:GetPropertyChangedSignal("ViewportSize"):Connect(refit)
	end
	refit()
end
Workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(hookCam)
hookCam()

local plate = make("Frame", {
	Name = "Plate",
	Size = UDim2.fromScale(1, 1),
	BackgroundColor3 = Color3.new(1, 1, 1),
	BorderSizePixel = 0,
}, holder)
make("UICorner", { CornerRadius = UDim.new(0, 20) }, plate)
local plateGrad = make("UIGradient", { Rotation = 90, Color = ColorSequence.new(rgb(126, 76, 36), rgb(80, 46, 20)) }, plate)
local plateStroke = make("UIStroke", { Thickness = 5, Color = Color3.new(1, 1, 1), ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, plate)
local strokeGrad = make("UIGradient", { Rotation = 90, Color = ColorSequence.new(GOLD_L, GOLD_D) }, plateStroke)
_ = strokeGrad
for _, x in ipairs({ 0, 1 }) do
	local rivet = make("Frame", {
		AnchorPoint = Vector2.new(x, 0.5),
		Position = UDim2.new(x, if x == 0 then 10 else -10, 0.5, 0),
		Size = UDim2.fromOffset(14, 14),
		BackgroundColor3 = GOLD,
		BorderSizePixel = 0,
	}, plate)
	make("UICorner", { CornerRadius = UDim.new(1, 0) }, rivet)
	make("UIStroke", { Thickness = 2, Color = OUTLINE }, rivet)
end

local iconBg = make("Frame", {
	Position = UDim2.fromOffset(26, 15),
	Size = UDim2.fromOffset(88, 88),
	BackgroundColor3 = rgb(62, 36, 16),
	BorderSizePixel = 0,
}, plate)
make("UICorner", { CornerRadius = UDim.new(1, 0) }, iconBg)
make("UIStroke", { Thickness = 3, Color = GOLD }, iconBg)
local iconImg = make("ImageLabel", {
	BackgroundTransparency = 1,
	Position = UDim2.fromOffset(8, 8),
	Size = UDim2.fromOffset(72, 72),
	Image = ICON_BROADCAST,
	ScaleType = Enum.ScaleType.Fit,
}, iconBg)

local title = make("TextLabel", {
	Name = "Title",
	BackgroundTransparency = 1,
	Position = UDim2.fromOffset(130, 10),
	Size = UDim2.new(1, -150, 0, 34),
	Font = Enum.Font.FredokaOne,
	TextSize = 28,
	TextColor3 = GOLD,
	TextXAlignment = Enum.TextXAlignment.Left,
	TextTruncate = Enum.TextTruncate.AtEnd,
	Text = "",
}, plate)
make("UIStroke", { Thickness = 2, Color = OUTLINE, ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual }, title)
local body = make("TextLabel", {
	Name = "Body",
	BackgroundTransparency = 1,
	Position = UDim2.fromOffset(130, 44),
	Size = UDim2.new(1, -150, 0, 64),
	Font = Enum.Font.GothamBold,
	TextSize = 22,
	TextScaled = false,
	TextWrapped = true,
	TextColor3 = CREAM,
	TextXAlignment = Enum.TextXAlignment.Left,
	TextYAlignment = Enum.TextYAlignment.Top,
	Text = "",
}, plate)
make("UIStroke", { Thickness = 1.5, Color = OUTLINE, ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual }, body)
make("UITextSizeConstraint", { MaxTextSize = 22, MinTextSize = 14 }, body)
body.TextScaled = true

local SHOWN = UDim2.new(0, 0, 0, 0)
local function setStyle(kind: string)
	if kind == "Reboot" then
		plateGrad.Color = ColorSequence.new(rgb(150, 44, 36), rgb(92, 22, 18))
		iconImg.Image = ICON_REBOOT
		title.TextColor3 = rgb(255, 222, 120)
	else
		plateGrad.Color = ColorSequence.new(rgb(126, 76, 36), rgb(80, 46, 20))
		iconImg.Image = ICON_BROADCAST
		title.TextColor3 = GOLD
	end
end

local showSeq = 0
local mode = "none" -- "broadcast" | "reboot"
local function slideIn()
	holder.Visible = true
	holder.Position = UDim2.new(0.5, 0, 0, -160)
	TweenService:Create(holder, TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
		Position = UDim2.new(0.5, 0, 0, 64),
	}):Play()
end
local function slideOut(seq: number)
	if seq ~= showSeq then
		return
	end
	local tw = TweenService:Create(holder, TweenInfo.new(0.3, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
		Position = UDim2.new(0.5, 0, 0, -160),
	})
	tw:Play()
	tw.Completed:Once(function()
		if seq == showSeq then
			holder.Visible = false
			mode = "none"
		end
	end)
end
_ = SHOWN

-- broadcast queue (reboot banner has priority)
local queue: { { [string]: any } } = {}
local showingBroadcast = false
local function pumpQueue()
	if showingBroadcast or mode == "reboot" then
		return
	end
	local item = table.remove(queue, 1)
	if not item then
		return
	end
	showingBroadcast = true
	mode = "broadcast"
	showSeq += 1
	local my = showSeq
	setStyle("Broadcast")
	title.Text = ("📢 ประกาศจากแอดมิน • %s%s"):format(tostring(item.By or "Admin"), if item.Scope == "All" then " (ทุกเซิร์ฟเวอร์)" else "")
	body.Text = tostring(item.Text or "")
	slideIn()
	task.delay(math.clamp(tonumber(item.Duration) or 8, 3, 20), function()
		if my == showSeq then
			slideOut(my)
		end
		task.wait(0.4)
		showingBroadcast = false
		pumpQueue()
	end)
end

local function escapeRich(s: string): string
	return (s:gsub("&", "&amp;"):gsub("<", "&lt;"):gsub(">", "&gt;"))
end

local function chatLine(text: string)
	pcall(function()
		local channels = TextChatService:FindFirstChild("TextChannels")
		local sys = channels and channels:FindFirstChild("RBXSystem")
		if sys and sys:IsA("TextChannel") then
			sys:DisplaySystemMessage(text)
		end
	end)
end

-- reboot countdown
local rebootEndsAt: number? = nil
local rebootStatus: string? = nil
local function rebootLoop()
	while rebootEndsAt do
		local left = math.max(0, math.ceil((rebootEndsAt :: number) - Workspace:GetServerTimeNow()))
		if left > 0 then
			body.Text = ("เซิร์ฟเวอร์จะรีบูตใน %d วินาที — ระบบจะบันทึกข้อมูลของคุณให้อัตโนมัติ"):format(left)
		else
			body.Text = rebootStatus or "กำลังบันทึกข้อมูล..."
		end
		task.wait(0.2)
	end
end
local function showReboot(endsAt: number, by: string?)
	local wasRunning = rebootEndsAt ~= nil
	rebootEndsAt = endsAt
	rebootStatus = nil
	mode = "reboot"
	showSeq += 1
	setStyle("Reboot")
	title.Text = "⚠ เซิร์ฟเวอร์กำลังจะรีบูต" .. (if by then (" • " .. by) else "")
	slideIn()
	if not wasRunning then
		task.spawn(rebootLoop)
	end
end
local function endReboot(text: string?)
	rebootStatus = text
	task.delay(4, function()
		rebootEndsAt = nil
		local my = showSeq
		slideOut(my)
		task.wait(0.5)
		pumpQueue()
	end)
end

-- reserved holding server card
local function showHolding()
	local cover = make("Frame", {
		Name = "Holding",
		BackgroundColor3 = rgb(38, 22, 12),
		BackgroundTransparency = 0.15,
		Size = UDim2.fromScale(1, 1),
		ZIndex = 50,
	}, screen)
	local c = make("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromOffset(620, 200),
		BackgroundColor3 = Color3.new(1, 1, 1),
		ZIndex = 51,
	}, cover)
	holdingScale = make("UIScale", {}, c)
	refit()
	make("UICorner", { CornerRadius = UDim.new(0, 20) }, c)
	make("UIGradient", { Rotation = 90, Color = ColorSequence.new(rgb(126, 76, 36), rgb(80, 46, 20)) }, c)
	make("UIStroke", { Thickness = 5, Color = GOLD }, c)
	make("TextLabel", {
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(20, 24),
		Size = UDim2.new(1, -40, 0, 44),
		Font = Enum.Font.FredokaOne,
		TextSize = 34,
		TextColor3 = GOLD,
		Text = "กำลังรีบูตเซิร์ฟเวอร์...",
		ZIndex = 52,
	}, c)
	make("TextLabel", {
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(20, 84),
		Size = UDim2.new(1, -40, 0, 90),
		Font = Enum.Font.GothamBold,
		TextSize = 22,
		TextWrapped = true,
		TextColor3 = CREAM,
		Text = "ข้อมูลของคุณถูกบันทึกแล้ว\nระบบจะพาคุณกลับเข้าเซิร์ฟเวอร์ใหม่อัตโนมัติในไม่กี่วินาที",
		ZIndex = 52,
	}, c)
end

local function onEvent(data: any)
	if type(data) ~= "table" then
		return
	end
	local kind = data.Kind
	if kind == "Broadcast" and type(data.Text) == "string" then
		table.insert(queue, data)
		pumpQueue()
		chatLine(('<font color="#FFCC5C"><b>[ประกาศ] %s:</b></font> %s'):format(escapeRich(tostring(data.By or "Admin")), escapeRich(data.Text)))
	elseif kind == "Reboot" and type(data.EndsAt) == "number" then
		showReboot(data.EndsAt, data.By)
		chatLine(('<font color="#FF6E5A"><b>[ระบบ] เซิร์ฟเวอร์จะรีบูตใน %d วินาที — ข้อมูลจะถูกบันทึกอัตโนมัติ</b></font>'):format(tonumber(data.Seconds) or 10))
	elseif kind == "RebootStatus" and type(data.Text) == "string" then
		rebootStatus = data.Text
	elseif kind == "RebootTeleport" then
		rebootStatus = "กำลังย้ายไปเซิร์ฟเวอร์ใหม่..."
	elseif kind == "RebootDone" then
		endReboot(if type(data.Text) == "string" then data.Text else "เสร็จแล้ว")
	end
end

task.spawn(function()
	local remotes = ReplicatedStorage:WaitForChild("Remotes", 30)
	local r = remotes and remotes:WaitForChild("AdminAnnouncement", 30)
	if r and r:IsA("RemoteEvent") then
		r.OnClientEvent:Connect(onEvent)
	end
end)

-- late joiners / holding server
if ReplicatedStorage:GetAttribute("AdminRebootHolding") == true then
	showHolding()
end
ReplicatedStorage:GetAttributeChangedSignal("AdminRebootHolding"):Connect(function()
	if ReplicatedStorage:GetAttribute("AdminRebootHolding") == true and not screen:FindFirstChild("Holding") then
		showHolding()
	end
end)
local pendingEnds = ReplicatedStorage:GetAttribute("AdminRebootEndsAt")
if type(pendingEnds) == "number" and pendingEnds > Workspace:GetServerTimeNow() then
	showReboot(pendingEnds, nil)
end
