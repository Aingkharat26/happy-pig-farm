-- Shows each Christmas Pork Factory at its farm's level and plays the upgrade animation
-- (Upgrade_LV0X_to_LV0Y from Blender) when the level goes up. Runs locally for smooth motion.
local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Upgrade = require(ReplicatedStorage:WaitForChild("ChristmasFactory"):WaitForChild("FactoryUpgradePlayer"))

local TAG = "ChristmasPorkFactory"
local state: { [Instance]: { shown: number, busy: boolean } } = {}
local fans: { [BasePart]: CFrame } = {}

local function modelOf(factory: Instance): Instance?
	return factory:FindFirstChild("ChristmasPorkFactory")
end

local function levelOf(factory: Instance): number
	return math.clamp(math.floor(tonumber(factory:GetAttribute("FactoryLevel")) or 1), 1, 5)
end

local function sync(factory: Instance)
	local model = modelOf(factory)
	local st = state[factory]
	if not model or not st or st.busy then
		return
	end
	local target = levelOf(factory)
	if target == st.shown then
		return
	end
	if target == st.shown + 1 then
		st.busy = true
		task.spawn(function()
			Upgrade.upgrade(model, st.shown, target)
			st.shown = target
			st.busy = false
			factory:SetAttribute("ClientShownLevel", target)
			sync(factory) -- catch a change that came in while animating
		end)
	else
		Upgrade.setLevel(model, target)
		st.shown = target
		factory:SetAttribute("ClientShownLevel", target)
	end
end

local function add(factory: Instance)
	local model = modelOf(factory) or factory:WaitForChild("ChristmasPorkFactory", 10)
	if not model or state[factory] then
		return
	end
	local level = levelOf(factory)
	Upgrade.setLevel(model, level)
	state[factory] = { shown = level, busy = false }
	factory:SetAttribute("ClientShownLevel", level)
	for _, d in model:GetChildren() do
		if d:IsA("BasePart") and d.Name:match("^FX_LV05_Fan") then
			fans[d] = d.CFrame
		end
	end
	factory:GetAttributeChangedSignal("FactoryLevel"):Connect(function()
		sync(factory)
	end)
end

local function remove(factory: Instance)
	state[factory] = nil
	for fan in fans do
		if not fan:IsDescendantOf(game) or fan:IsDescendantOf(factory) then
			fans[fan] = nil
		end
	end
end

for _, f in CollectionService:GetTagged(TAG) do
	task.spawn(add, f)
end
CollectionService:GetInstanceAddedSignal(TAG):Connect(add)
CollectionService:GetInstanceRemovedSignal(TAG):Connect(remove)

-- Spin the cold-storage fans (LV5) around their thinnest axis.
local angle = 0
RunService.RenderStepped:Connect(function(dt)
	angle += dt * 6
	for fan, cf in fans do
		if fan.Transparency < 1 then
			local s = fan.Size
			local spin = if s.X <= s.Y and s.X <= s.Z then CFrame.Angles(angle, 0, 0)
				elseif s.Y <= s.Z then CFrame.Angles(0, angle, 0)
				else CFrame.Angles(0, 0, angle)
			fan.CFrame = cf * spin
		end
	end
end)
