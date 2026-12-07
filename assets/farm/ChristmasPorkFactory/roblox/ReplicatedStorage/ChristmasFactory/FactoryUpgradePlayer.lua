-- FactoryUpgradePlayer: replays the Blender upgrade clips on an imported factory model with TweenService.
-- Put this ModuleScript next to FactoryUpgradeData (generated from Christmas_Pork_Factory.blend).
--
--   local Player = require(path.FactoryUpgradePlayer)
--   Player.setLevel(model, 1)                        -- show LV1 only
--   Player.play(model, "Upgrade_LV01_to_LV02")      -- animates LV1 -> LV2 (about 4.2 s)
--   Player.upgrade(model, 1, 2)                      -- same, then snaps to the final LV2 state
--
-- `model` must contain the LV5 import (all parts); parts are found by name, so keep the Blender names.
-- Positions in the data are studs in the model's own space (front = +Z). The space is the part
-- "FactoryOrigin" when present, otherwise it is derived from LV01_Foundation.
-- Meant to run on the client: changes stay local, so every player sees a smooth animation.

local TweenService = game:GetService("TweenService")
local Data = require(script.Parent:WaitForChild("FactoryUpgradeData"))

local Player = {}

local function v3(t: { number }): Vector3
	return Vector3.new(t[1], t[2], t[3])
end

-- Level of a part from its Blender name: LV03_Something -> 3, FX_LV05_Fan_01 -> 5.
function Player.levelOf(name: string): number?
	local lv = name:match("^LV0(%d)_") or name:match("^FX_LV0(%d)")
	return lv and tonumber(lv)
end

local function partsOf(inst: Instance): { BasePart }
	local list = {}
	if inst:IsA("BasePart") then
		table.insert(list, inst)
	end
	for _, d in inst:GetDescendants() do
		if d:IsA("BasePart") then
			table.insert(list, d)
		end
	end
	return list
end

local base: { [BasePart]: { t: number, c: boolean, q: boolean } } = setmetatable({}, { __mode = "k" }) :: any

local function setVisible(inst: Instance, visible: boolean)
	for _, p in partsOf(inst) do
		local b = base[p]
		if not b then
			-- prefer the values stamped at edit time, so a part that is already hidden is never captured as hidden
			local t = p:GetAttribute("BaseTransparency")
			local c = p:GetAttribute("BaseCollide")
			local q = p:GetAttribute("BaseQuery")
			b = {
				t = if type(t) == "number" then t else p.Transparency,
				c = if type(c) == "boolean" then c else p.CanCollide,
				q = if type(q) == "boolean" then q else p.CanQuery,
			}
			base[p] = b
		end
		p.Transparency = if visible then b.t else 1
		p.CanCollide = visible and b.c
		p.CanQuery = visible and b.q
		for _, fx in p:GetDescendants() do
			if fx:IsA("Light") or fx:IsA("ParticleEmitter") then
				fx.Enabled = visible
			end
		end
	end
end

local function getPivot(inst: Instance): CFrame
	if inst:IsA("BasePart") then
		return inst.CFrame
	end
	return (inst :: Model):GetPivot()
end

local function setPivot(inst: Instance, cf: CFrame)
	if inst:IsA("BasePart") then
		inst.CFrame = cf
	else
		(inst :: Model):PivotTo(cf)
	end
end

-- CFrame of the Blender world origin inside Roblox (rotation = model rotation, front = +Z).
function Player.getOrigin(model: Instance): CFrame
	local o = model:FindFirstChild("FactoryOrigin", true)
	if o and o:IsA("BasePart") then
		return o.CFrame
	end
	local ref = model:FindFirstChild(Data.reference.name, true)
	assert(ref, "reference part " .. Data.reference.name .. " not found")
	return getPivot(ref) * CFrame.new(-v3(Data.reference.center))
end

function Player.setLevel(model: Instance, level: number)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			local lv = Player.levelOf(d.Name)
			if lv then
				setVisible(d, lv <= level)
			end
		end
	end
end

local function lerpRun(duration: number, style: Enum.EasingStyle, dir: Enum.EasingDirection, step: (number) -> ())
	local alpha = Instance.new("NumberValue")
	local conn = alpha.Changed:Connect(step)
	local tw = TweenService:Create(alpha, TweenInfo.new(duration, style, dir), { Value = 1 })
	tw:Play()
	tw.Completed:Once(function()
		step(1)
		conn:Disconnect()
		alpha:Destroy()
	end)
end

local function rotAbout(origin: CFrame, pivotW: Vector3, euler: { number }, k: number): CFrame
	local r = CFrame.fromEulerAnglesXYZ(math.rad(euler[1]) * k, math.rad(euler[2]) * k, math.rad(euler[3]) * k)
	local worldRot = origin.Rotation * r * origin.Rotation:Inverse()
	return CFrame.new(pivotW) * worldRot * CFrame.new(-pivotW)
end

-- Plays one clip. Returns the clip length in seconds. Objects added by the clip start hidden.
function Player.play(model: Instance, clipName: string): number
	local entries = Data.clips[clipName]
	assert(entries, "unknown clip " .. clipName)
	local origin = Player.getOrigin(model)
	for _, e in entries do
		local inst = model:FindFirstChild(e.name, true)
		if not inst then
			continue
		end
		local final = getPivot(inst)
		local pivotW = origin:PointToWorldSpace(v3(e.pivot))
		local finalSizes: { [BasePart]: Vector3 } = {}
		for _, p in partsOf(inst) do
			finalSizes[p] = p.Size
		end
		if e.appears then
			setVisible(inst, false)
		end
		task.delay(e.start, function()
			if not inst.Parent then
				return
			end
			if e.kind == "swing" then
				local axisIdx = ({ X = 1, Y = 2, Z = 3 })[e.axis]
				lerpRun(e.dur, Enum.EasingStyle.Linear, Enum.EasingDirection.Out, function(a)
					local eul = { 0, 0, 0 }
					eul[axisIdx] = e.amp * (1 - a) * math.sin(a * math.pi * 2 * e.cycles / 2)
					setPivot(inst, rotAbout(origin, pivotW, eul, 1) * final)
				end)
				return
			end
			local offW = origin:VectorToWorldSpace(v3(e.offset or { 0, 0, 0 }))
			local rot = e.rot or { 0, 0, 0 }
			if e.kind == "door_open_then_close" then
				rot = { 0, e.openDeg, 0 }
			end
			local function at(a: number): CFrame
				return (CFrame.new(offW * (1 - a)) * rotAbout(origin, pivotW, rot, 1 - a)) * final
			end
			setPivot(inst, at(0))
			setVisible(inst, true)
			local style = (e.settle and e.settle > 0) and Enum.EasingStyle.Back or Enum.EasingStyle.Quad
			local dir = (e.settle and e.settle > 0) and Enum.EasingDirection.Out or Enum.EasingDirection.InOut
			lerpRun(e.dur, style, dir, function(a)
				if e.kind == "door_open_then_close" then
					setPivot(inst, CFrame.new(offW * (1 - a)) * rotAbout(origin, pivotW, rot, 1) * final)
				else
					setPivot(inst, at(a))
				end
				if e.scaleFrom then
					for p, s in finalSizes do
						local f = v3(e.scaleFrom)
						p.Size = s * (f + (Vector3.one - f) * math.clamp(a, 0, 1.2))
					end
				end
			end)
			if e.kind == "door_open_then_close" then
				task.delay(e.closeStart - e.start, function()
					lerpRun(e.closeEnd - e.closeStart, Enum.EasingStyle.Back, Enum.EasingDirection.Out, function(a)
						setPivot(inst, rotAbout(origin, pivotW, rot, 1 - a) * final)
					end)
				end)
			end
		end)
	end
	return Data.clipLength
end

-- Animates from level `from` to `to` (one step at a time), then snaps every part to the final state.
function Player.upgrade(model: Instance, from: number, to: number)
	Player.setLevel(model, from)
	for lv = from, to - 1 do
		local clip = ("Upgrade_LV%02d_to_LV%02d"):format(lv, lv + 1)
		if Data.clips[clip] then
			Player.setLevel(model, lv)
			-- parts of the new level without a clip entry appear at the end
			for _, d in model:GetDescendants() do
				if d:IsA("BasePart") and Player.levelOf(d.Name) == lv + 1 then
					setVisible(d, false)
				end
			end
			task.wait(Player.play(model, clip) + 0.15)
		end
	end
	Player.setLevel(model, to)
end

return Player
