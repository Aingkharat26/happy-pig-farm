--!strict
--[[ [PlayerBirth 2026-12-19] คลอดลูกหมูเอง (ฝั่ง client)
    แม่หมูที่ครบกำหนดคลอด (เซิร์ฟเวอร์ตั้ง attribute ReadyToBirth=true) จะไม่คลอดเองอีกแล้ว
    - ป้าย BillboardGui ไอคอน GameIcons.BirthReady เด้งดึ๋งข้างการ์ด "พร้อมคลอด! กดที่หมู" (การ์ดมาจาก PigCareHUD)
    - ProximityPrompt "BirthPrompt" (เฉพาะหมูของเรา สร้างฝั่ง client คนอื่นจะไม่เห็น)
    - แตะ/คลิกที่ตัวหมูหรือป้าย: PigInspectController.hit() เรียก PickReadyAt(ตำแหน่งจอ) -> Request(model) แทนการเปิดหน้าข้อมูล
    - ปุ่ม BreedAction ในหน้าข้อมูลหมูกลายเป็น "คลอดลูกหมู" เมื่อพร้อมคลอด
    - ส่ง Remotes.PigInspect:InvokeServer("Deliver", pigId, farmId) -> เซิร์ฟเวอร์คลอด + ยิง Remotes.PigBirth เหมือนเดิม
]]
local Players = game:GetService("Players")
local Collection = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Run = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local PigConfig = require(Shared.Config.PigConfig) :: any
local GameIcons = require(Shared.Config.GameIcons) :: any
local Localization = require(Shared.Config.Localization) :: any

local M = {}

local player = Players.LocalPlayer
local started = false
local busy = false
local entries: { [Model]: { Badge: BillboardGui?, Icon: ImageLabel?, Prompt: ProximityPrompt?, Conns: { RBXScriptConnection } } } = {}
local toastGui: ScreenGui? = nil
local toastVersion = 0

local function lang(): string
	return if (player:GetAttribute("PigUILanguage") or "th") == "en" then "en" else "th"
end

local function T(key: string): string
	return Localization.Get(key, lang())
end

local function isMine(m: Model): boolean
	return m.Parent ~= nil and m:IsDescendantOf(workspace)
		and m:GetAttribute("OwnerUserId") == player.UserId
		and m:GetAttribute("FarmId") == player:GetAttribute("FarmId")
		and type(m:GetAttribute("PigId")) == "string"
end

function M.IsReady(m: Model?): boolean
	return m ~= nil and m:IsA("Model") and m:GetAttribute("ReadyToBirth") == true and isMine(m)
end

local function rootOf(m: Model): BasePart?
	local p = m.PrimaryPart or m:FindFirstChild("HumanoidRootPart") or m:FindFirstChildWhichIsA("BasePart", true)
	return if p and p:IsA("BasePart") then p else nil
end

local function toast(text: string)
	local gui = player:FindFirstChildOfClass("PlayerGui")
	if not gui then return end
	if not toastGui or not toastGui.Parent then
		local sg = Instance.new("ScreenGui")
		sg.Name = "PlayerBirthToast"
		sg.ResetOnSpawn = false
		sg.DisplayOrder = 30
		local frame = Instance.new("Frame")
		frame.Name = "Toast"
		frame.AnchorPoint = Vector2.new(0.5, 0)
		frame.Position = UDim2.fromScale(0.5, 0.13)
		frame.Size = UDim2.new(0.8, 0, 0, 50)
		frame.BackgroundColor3 = Color3.fromRGB(255, 246, 224)
		frame.Visible = false
		frame.Parent = sg
		local lim = Instance.new("UISizeConstraint")
		lim.MaxSize = Vector2.new(460, 50)
		lim.Parent = frame
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0, 14)
		corner.Parent = frame
		local stroke = Instance.new("UIStroke")
		stroke.Color = Color3.fromRGB(208, 78, 138)
		stroke.Thickness = 2.4
		stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
		stroke.Parent = frame
		local icon = Instance.new("ImageLabel")
		icon.Name = "Icon"
		icon.BackgroundTransparency = 1
		icon.Image = GameIcons.BirthBundle
		icon.Size = UDim2.fromOffset(42, 42)
		icon.Position = UDim2.fromOffset(6, 4)
		icon.Parent = frame
		local label = Instance.new("TextLabel")
		label.Name = "Text"
		label.BackgroundTransparency = 1
		label.Position = UDim2.fromOffset(54, 0)
		label.Size = UDim2.new(1, -60, 1, 0)
		label.Font = Enum.Font.GothamBold
		label.TextColor3 = Color3.fromRGB(92, 50, 24)
		label.TextScaled = true
		label.TextWrapped = true
		label.Parent = frame
		local tsc = Instance.new("UITextSizeConstraint")
		tsc.MaxTextSize = 18
		tsc.MinTextSize = 10
		tsc.Parent = label
		sg.Parent = gui
		toastGui = sg
	end
	local frame = (toastGui :: ScreenGui):FindFirstChild("Toast") :: Frame
	(frame:FindFirstChild("Text") :: TextLabel).Text = text
	frame.Visible = true
	toastVersion += 1
	local v = toastVersion
	task.delay(3.5, function()
		if toastVersion == v then frame.Visible = false end
	end)
end

local REASON_KEYS = { FarmFull = "BirthFarmFull", BirthNotReady = "BirthNotReady" }

-- คืน true เมื่อหมูตัวนี้พร้อมคลอดและระบบรับคำสั่งแล้ว (ผู้เรียกไม่ต้องเปิดหน้าข้อมูลหมู)
function M.Request(m: Model?): boolean
	if not M.IsReady(m) then return false end
	local model = m :: Model
	if busy then return true end
	busy = true
	task.spawn(function()
		local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("PigInspect") :: RemoteFunction
		local okCall, ok, value = pcall(function()
			return remote:InvokeServer("Deliver", model:GetAttribute("PigId"), model:GetAttribute("FarmId"))
		end)
		busy = false
		if okCall and ok == true then return end
		local reason = if okCall and type(value) == "string" then value else "Unavailable"
		if reason == "Wait" then return end
		local key = REASON_KEYS[reason]
		toast(if key then T(key) else Localization.Get(reason, lang()))
	end)
	return true
end

-- หมูอยู่ collision group "FarmPig" ซึ่ง raycast ปกติ (group Default) ยิงไม่โดน จึงเลือกแม่หมูจากตำแหน่งบนจอแทน:
-- แตะใกล้ตัวหมู (รัศมีตามขนาดตัวบนจอ) หรือแตะที่ป้ายไอคอนเหนือหัว = เลือกแม่หมูตัวนั้น (ตัวที่ใกล้ที่สุด)
function M.PickReadyAt(position: Vector2): Model?
	local cam = workspace.CurrentCamera
	if not cam then return nil end
	local best: Model? = nil
	local bestDist = math.huge
	for m, e in entries do
		if M.IsReady(m) then
			local root = rootOf(m)
			if root then
				local size = Vector3.new(3, 3, 3)
				pcall(function() size = m:GetExtentsSize() end)
				local centre = root.Position + Vector3.new(0, size.Y * 0.25, 0)
				local sp, on = cam:WorldToScreenPoint(centre)
				if on and sp.Z > 0 then
					local edge = cam:WorldToScreenPoint(centre + cam.CFrame.RightVector * math.max(size.X, size.Z) * 0.55)
					local radius = math.clamp((Vector2.new(edge.X, edge.Y) - Vector2.new(sp.X, sp.Y)).Magnitude, 36, 220)
					local d = (Vector2.new(sp.X, sp.Y) - position).Magnitude
					if d <= radius and d < bestDist then
						best, bestDist = m, d
					end
				end
				local badge = e.Badge
				if badge and badge.Parent then
					-- ป้ายไอคอนเด้งดึ๋ง (BillboardGui ขนาด 84x110 เลื่อนขวาด้วย SizeOffset)
					local bp, bon = cam:WorldToScreenPoint(root.Position + badge.StudsOffsetWorldSpace)
					if bon and bp.Z > 0 then
						local c = Vector2.new(bp.X + badge.SizeOffset.X * 84, bp.Y + 10)
						local d = (c - position).Magnitude
						if d <= 50 and d < bestDist then best, bestDist = m, d end
					end
				end
			end
		end
	end
	return best
end

local function clear(m: Model)
	local e = entries[m]
	if not e then return end
	if e.Badge then e.Badge:Destroy() end
	if e.Prompt then e.Prompt:Destroy() end
	e.Badge, e.Icon, e.Prompt = nil, nil, nil
end

local function refresh(m: Model)
	local e = entries[m]
	if not e then return end
	if not M.IsReady(m) then
		clear(m)
		return
	end
	local root = rootOf(m)
	if not root then return end
	if e.Badge and e.Badge.Parent and e.Badge.Adornee == root and e.Prompt and e.Prompt.Parent == root then
		e.Prompt.ActionText = T("BirthAction")
		local hint = e.Badge:FindFirstChild("Hint") :: TextLabel?
		if hint then hint.Text = T("BirthReadyHint") end
		return
	end
	clear(m)
	local pg = player:FindFirstChildOfClass("PlayerGui")
	if not pg then return end
	local gui = pg:FindFirstChild("PlayerBirthBadges")
	if not gui then
		local sg = Instance.new("ScreenGui")
		sg.Name = "PlayerBirthBadges"
		sg.ResetOnSpawn = false
		sg.Parent = pg
		gui = sg
	end
	local height = 3
	pcall(function() height = m:GetExtentsSize().Y end)

	local badge = Instance.new("BillboardGui")
	badge.Name = "BirthReadyBadge"
	badge.Adornee = root
	badge.AlwaysOnTop = false -- เหมือนป้ายหมูอื่น ๆ (FarmCareStation.PigStageBadge)
	badge.LightInfluence = 0
	badge.MaxDistance = 140
	badge.Size = UDim2.fromOffset(84, 110)
	-- วางข้างขวาของการ์ด "พร้อมคลอด! กดที่หมู" ของ PigCareHUD (การ์ดกว้าง 172px ที่ความสูงเดียวกัน)
	badge.SizeOffset = Vector2.new(1.55, 0)
	badge.StudsOffsetWorldSpace = Vector3.new(0, math.max(2.8, height * 0.95 + 1.25), 0)
	badge.ResetOnSpawn = false
	local icon = Instance.new("ImageLabel")
	icon.Name = "Icon"
	icon.BackgroundTransparency = 1
	icon.Image = GameIcons.BirthReady
	icon.AnchorPoint = Vector2.new(0.5, 0.5)
	icon.Size = UDim2.fromOffset(72, 72)
	icon.Position = UDim2.new(0.5, 0, 0.5, 10)
	icon.Parent = badge
	badge.Parent = gui

	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "BirthPrompt"
	prompt.ActionText = T("BirthAction")
	prompt.ObjectText = tostring(m:GetAttribute("PigDisplayName") or "")
	prompt.HoldDuration = 0.5
	prompt.MaxActivationDistance = 14
	prompt.RequiresLineOfSight = false
	prompt.KeyboardKeyCode = Enum.KeyCode.E
	prompt.UIOffset = Vector2.new(0, 40)
	prompt.Triggered:Connect(function()
		M.Request(m)
	end)
	prompt.Parent = root

	e.Badge, e.Icon, e.Prompt = badge, icon, prompt
end

local function track(m: Instance)
	if not m:IsA("Model") or entries[m] then return end
	local model = m :: Model
	local e = { Conns = {} }
	entries[model] = e :: any
	for _, key in { "ReadyToBirth", "OwnerUserId", "FarmId", "PigId" } do
		table.insert(e.Conns, model:GetAttributeChangedSignal(key):Connect(function() refresh(model) end))
	end
	table.insert(e.Conns, model.AncestryChanged:Connect(function()
		if model:IsDescendantOf(workspace) then refresh(model) else clear(model) end
	end))
	refresh(model)
end

local function untrack(m: Instance)
	local e = entries[m :: Model]
	if not e then return end
	clear(m :: Model)
	for _, c in e.Conns do c:Disconnect() end
	entries[m :: Model] = nil
end

function M.Start()
	if started then return end
	started = true
	local tag = PigConfig.Tag or "FarmPig"
	for _, m in Collection:GetTagged(tag) do track(m) end
	Collection:GetInstanceAddedSignal(tag):Connect(track)
	Collection:GetInstanceRemovedSignal(tag):Connect(untrack)
	local function refreshAll()
		for m in entries do refresh(m) end
	end
	player:GetAttributeChangedSignal("FarmId"):Connect(refreshAll)
	player:GetAttributeChangedSignal("PigUILanguage"):Connect(refreshAll)
	-- ป้ายเด้งดึ๋ง (bounce) + หายใจเบา ๆ
	local clock = 0
	Run.RenderStepped:Connect(function(dt)
		clock += dt
		local bounce = math.abs(math.sin(clock * 4)) * 14
		local pulse = 1 + math.sin(clock * 8) * 0.04
		for _, e in entries do
			local icon = e.Icon
			if icon then
				icon.Position = UDim2.new(0.5, 0, 0.5, 10 - bounce)
				icon.Size = UDim2.fromOffset(72 * pulse, 72 * pulse)
			end
		end
	end)
	-- preload ไอคอนใหม่
	task.spawn(function()
		pcall(function()
			local a = Instance.new("ImageLabel"); a.Image = GameIcons.BirthReady
			local b = Instance.new("ImageLabel"); b.Image = GameIcons.BirthBundle
			game:GetService("ContentProvider"):PreloadAsync({ a, b })
		end)
	end)
end

return M
