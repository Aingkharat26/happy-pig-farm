-- EventBoardDisplay (LocalScript, put in StarterPlayerScripts)
-- Santa's Sleigh Event notice board: shows the event title, a countdown to the next sleigh flight
-- (or the time left while it is running) and turns the board's clock hands to the player's local time.
--
-- Board: the EventBoard.fbx import (MeshParts EventBoard, EventBoard_Screen, EventBoard_Header,
-- EventBoard_ClockHandHour, EventBoard_ClockHandMinute) inside a Model that has the CollectionService
-- tag "SantaEventBoard" (or is named "SantaSleighEventBoard"). Suggested spot: EventPlaza.EventNoticeBoard.
--
-- Schedule contract (set by the event server script, read here; all times = workspace:GetServerTimeNow() seconds):
--   ReplicatedStorage attribute "SantaEvent_Active"    : boolean  -- sleigh flight running now
--   ReplicatedStorage attribute "SantaEvent_NextStart" : number   -- next flight start
--   ReplicatedStorage attribute "SantaEvent_EndsAt"    : number   -- end of the running flight
-- With no attributes the board shows "เร็วๆ นี้" (coming soon); the clock still works.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local TAG = "SantaEventBoard"
-- The imported MeshParts keep a rotated CFrame, so the text face is picked at runtime: the face of the
-- screen part that points along the board model's pivot LookVector (the board front).
local SCREEN_FACE = Enum.NormalId.Front
local CLOCK_DIR = 1 -- set to -1 if the hands turn anticlockwise after import

local COLORS = {
	cream = Color3.fromRGB(255, 244, 220),
	gold = Color3.fromRGB(242, 201, 76),
	red = Color3.fromRGB(200, 35, 51),
}

local function label(parent: Instance, name: string, pos: UDim2, size: UDim2, color: Color3): TextLabel
	local t = Instance.new("TextLabel")
	t.Name = name
	t.BackgroundTransparency = 1
	t.Position = pos
	t.Size = size
	t.TextColor3 = color
	t.TextScaled = true
	t.Font = Enum.Font.FredokaOne
	t.Text = ""
	t.Parent = parent
	return t
end

local function faceToward(part: BasePart, dir: Vector3): Enum.NormalId
	local best, bestDot = SCREEN_FACE, -2
	for _, n in Enum.NormalId:GetEnumItems() do
		local d = part.CFrame:VectorToWorldSpace(Vector3.FromNormalId(n)):Dot(dir)
		if d > bestDot then
			best, bestDot = n, d
		end
	end
	return best
end

local function surface(part: BasePart, name: string, front: Vector3): SurfaceGui
	local old = part:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	local g = Instance.new("SurfaceGui")
	g.Name = name
	g.Face = faceToward(part, front)
	g.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	g.PixelsPerStud = 50
	g.LightInfluence = 0
	g.Brightness = 1.4
	g.Adornee = part
	g.Parent = part
	return g
end

local function fmt(seconds: number): string
	seconds = math.max(0, math.floor(seconds))
	local h, m, s = seconds // 3600, (seconds % 3600) // 60, seconds % 60
	if h > 0 then
		return string.format("%d:%02d:%02d", h, m, s)
	end
	return string.format("%02d:%02d", m, s)
end

type Board = {
	model: Model,
	title: TextLabel,
	line1: TextLabel,
	count: TextLabel,
	line3: TextLabel,
	hands: { { part: BasePart, rest: CFrame, front: Vector3, perTurn: number } },
}

local boards: { [Model]: Board } = {}

local function setup(model: Instance)
	if not model:IsA("Model") or boards[model] then
		return
	end
	local screen = model:WaitForChild("EventBoard_Screen", 10) :: BasePart?
	local header = model:WaitForChild("EventBoard_Header", 10) :: BasePart?
	if not screen or not header then
		warn("[EventBoardDisplay] screen/header part missing in", model:GetFullName())
		return
	end
	local front = (model :: Model):GetPivot().LookVector
	local hg = surface(header, "EventTitleGui", front)
	local title = label(hg, "Title", UDim2.fromScale(0.03, 0.05), UDim2.fromScale(0.94, 0.9), COLORS.red)
	title.Text = "อีเว้นท์รถลากซานต้า"
	local sg = surface(screen, "EventCountdownGui", front)
	local line1 = label(sg, "Line1", UDim2.fromScale(0.05, 0.06), UDim2.fromScale(0.9, 0.2), COLORS.cream)
	local count = label(sg, "Count", UDim2.fromScale(0.05, 0.3), UDim2.fromScale(0.9, 0.4), COLORS.gold)
	local line3 = label(sg, "Line3", UDim2.fromScale(0.05, 0.74), UDim2.fromScale(0.9, 0.18), COLORS.cream)

	-- clock hands: the mesh pivot (bbox centre) sits on the clock axis, rest pose = 12 o'clock
	local hands = {}
	for name, perTurn in { EventBoard_ClockHandHour = 12 * 3600, EventBoard_ClockHandMinute = 3600 } do
		local p = model:FindFirstChild(name, true)
		if p and p:IsA("BasePart") then
			table.insert(hands, { part = p, rest = p.CFrame, front = front, perTurn = perTurn })
		end
	end
	boards[model] = { model = model, title = title, line1 = line1, count = count, line3 = line3, hands = hands }
end

local function update(b: Board)
	local now = Workspace:GetServerTimeNow()
	local active = ReplicatedStorage:GetAttribute("SantaEvent_Active") == true
	local nextStart = ReplicatedStorage:GetAttribute("SantaEvent_NextStart")
	local endsAt = ReplicatedStorage:GetAttribute("SantaEvent_EndsAt")
	if active and typeof(endsAt) == "number" then
		b.line1.Text = "ซานต้ามาแล้ว! 🎅"
		b.count.Text = fmt(endsAt - now)
		b.line3.Text = "เก็บของขวัญที่หล่นลงมาเลย!"
	elseif typeof(nextStart) == "number" and nextStart > now then
		b.line1.Text = "ซานต้ามาในอีก"
		b.count.Text = fmt(nextStart - now)
		b.line3.Text = "รอบถัดไป " .. os.date("%H:%M", math.floor(nextStart)) .. " น."
	else
		b.line1.Text = "อีเว้นท์รถลากซานต้า"
		b.count.Text = "เร็วๆ นี้"
		b.line3.Text = "แจกของขวัญทั่วฟาร์ม!"
	end
	-- local wall-clock time on the hands
	local t = os.date("*t")
	local secs = (t.hour % 12) * 3600 + t.min * 60 + t.sec
	for _, h in b.hands do
		local angle = (secs % h.perTurn) / h.perTurn * 2 * math.pi
		local pivot = h.rest.Position
		local rot = CFrame.fromAxisAngle(h.front, -angle * CLOCK_DIR)
		h.part.CFrame = CFrame.new(pivot) * rot * (CFrame.new(-pivot) * h.rest)
	end
end

for _, m in CollectionService:GetTagged(TAG) do
	task.spawn(setup, m)
end
CollectionService:GetInstanceAddedSignal(TAG):Connect(setup)
CollectionService:GetInstanceRemovedSignal(TAG):Connect(function(m)
	boards[m :: Model] = nil
end)
task.spawn(function()
	local m = Workspace:FindFirstChild("SantaSleighEventBoard", true)
	if m then
		setup(m)
	end
end)

local acc = 0
RunService.Heartbeat:Connect(function(dt)
	acc += dt
	if acc < 0.25 then
		return
	end
	acc = 0
	for m, b in boards do
		if m.Parent then
			update(b)
		end
	end
end)
