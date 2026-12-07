--!strict
--[[
	Farmhouse_AnimationController (ModuleScript)
	Happy Pig Farm - Christmas Farmhouse LV.1-LV.5

	Plays the construction upgrades with TweenService-style CFrame math driven by
	Farmhouse_UpgradeData (generated from the .blend), and runs the idle effects
	(windmill, Christmas bells, chimney smoke, lights, neon windows, glass).

	Setup
	  ReplicatedStorage/Farmhouse/
	    Farmhouse_AnimationController   (this ModuleScript)
	    Farmhouse_UpgradeData           (generated ModuleScript)
	    Levels/Farmhouse_LV01..LV05     (Models imported from Farmhouse_LV0N.fbx, untouched part names)

	Usage (server)
	  local Farmhouse = require(ReplicatedStorage.Farmhouse.Farmhouse_AnimationController)
	  local fh = Farmhouse.new({
	  	origin = slotCFrame,                    -- ground centre of the farmhouse slot, facing = front (+Z of the CFrame looks toward the plot)
	  	levels = ReplicatedStorage.Farmhouse.Levels,
	  	parent = plot.FarmObstacles,
	  })
	  fh:SetLevel(1)                            -- instant
	  fh:PlayUpgrade(2)                         -- plays LV1 -> LV2 (4.2 s); yields until finished
	  fh:PlayUpgrade(3, false)                  -- non-yielding

	Delta convention (same as the data file):
	  part.CFrame = origin * CFrame(p, q) * localFinalCFrame
	  where localFinalCFrame is the part's CFrame in the farmhouse frame at the clip's target level
	  (or at the source level for parts that get removed).
]]

local RunService = game:GetService("RunService")

local Data = require(script.Parent:WaitForChild("Farmhouse_UpgradeData")) :: any

local Controller = {}
Controller.__index = Controller

export type Options = {
	origin: CFrame,
	levels: Instance,
	parent: Instance,
	enableIdle: boolean?,
}

local function levelName(lv: number): string
	return string.format("Farmhouse_LV%02d", lv)
end

local function compOf(partName: string): (number?, string?)
	local lv, rest = string.match(partName, "^LV0(%d)_(.+)$")
	if not lv or not rest then
		return nil, nil
	end
	local comp = string.gsub(rest, "_Glow$", "")
	return tonumber(lv), comp
end

local function v3(t: { number }): Vector3
	return Vector3.new(t[1], t[2], t[3])
end

local function sineInOut(a: number): number
	return (1 - math.cos(math.pi * a)) / 2
end

-- Origin of an imported template, recovered from the reference part's known centre.
local function templateOrigin(template: Model, lv: number): CFrame
	local refName = string.format("LV0%d_%s", lv, Data.reference.part)
	local ref = template:FindFirstChild(refName, true) :: BasePart?
	local info = Data.staticParts[refName]
	if ref and info then
		local rot = ref.CFrame - ref.CFrame.Position
		return CFrame.new(ref.Position) * rot * CFrame.new(-v3(info.center))
	end
	return template:GetPivot()
end

type PartRec = { part: BasePart, localCF: CFrame, size: Vector3, transparency: number, comp: string }

function Controller.new(opts: Options)
	local self = setmetatable({}, Controller)
	self.origin = opts.origin
	self.levels = opts.levels
	self.parent = opts.parent
	self.enableIdle = opts.enableIdle ~= false
	self.level = 0
	self.model = nil :: Model?
	self.records = {} :: { PartRec }
	self.idleConn = nil :: RBXScriptConnection?
	self.busy = false
	return self
end

-- Clone a level template and index its parts in the farmhouse frame.
function Controller:_spawn(lv: number, name: string?): (Model, { PartRec })
	local template = self.levels:FindFirstChild(levelName(lv)) :: Model
	assert(template, "missing level template " .. levelName(lv))
	local o = templateOrigin(template, lv)
	local clone = template:Clone()
	clone.Name = name or levelName(lv)
	local recs = {}
	for _, d in clone:GetDescendants() do
		if d:IsA("BasePart") then
			local _, comp = compOf(d.Name)
			local localCF = o:ToObjectSpace(d.CFrame)
			d.Anchored = true
			d.CFrame = self.origin * localCF
			table.insert(recs, { part = d, localCF = localCF, size = d.Size, transparency = d.Transparency, comp = comp or d.Name })
		end
	end
	clone:SetAttribute("FarmhouseLevel", lv)
	return clone, recs
end

function Controller:_applyRuntime(model: Model, lv: number, lightsOn: boolean)
	local rt = Data.runtime
	local key = tostring(lv)
	for _, n in rt.neonParts[key] or {} do
		local p = model:FindFirstChild(n, true) :: BasePart?
		if p then
			p.Material = Enum.Material.Neon
		end
	end
	for _, n in rt.glassParts[key] or {} do
		local p = model:FindFirstChild(n, true) :: BasePart?
		if p then
			p.Material = Enum.Material.Glass
			p.Transparency = math.max(p.Transparency, rt.glassTransparency)
		end
	end
	if lightsOn then
		for _, L in rt.pointLights[key] or {} do
			self:_addLight(model, L)
		end
	end
	local smoke = rt.smoke
	if table.find(smoke.levels, lv) then
		self:_addSmoke(model, smoke)
	end
end

function Controller:_holder(model: Model, name: string, localPos: Vector3): BasePart
	local h = Instance.new("Part")
	h.Name = name
	h.Size = Vector3.new(0.2, 0.2, 0.2)
	h.Transparency = 1
	h.CanCollide = false
	h.CanQuery = false
	h.CanTouch = false
	h.Anchored = true
	h.CFrame = self.origin * CFrame.new(localPos)
	h.Parent = model
	return h
end

function Controller:_addLight(model: Model, L: any)
	local name = "Light_" .. L.comp
	if model:FindFirstChild(name, true) then
		return
	end
	local host = self:_holder(model, name, v3(L.pos))
	local pl = Instance.new("PointLight")
	pl.Brightness = L.brightness
	pl.Range = L.range
	pl.Color = Color3.fromRGB(L.color[1], L.color[2], L.color[3])
	pl.Shadows = false
	pl.Parent = host
end

function Controller:_addSmoke(model: Model, S: any)
	if model:FindFirstChild("ChimneySmoke", true) then
		return
	end
	local host = self:_holder(model, "ChimneySmoke", v3(S.pos))
	local cfg = S.particleEmitter
	local pe = Instance.new("ParticleEmitter")
	pe.Texture = cfg.Texture
	local ck = {}
	for _, k in cfg.Color do
		table.insert(ck, ColorSequenceKeypoint.new(k[1], Color3.fromRGB(k[2][1], k[2][2], k[2][3])))
	end
	pe.Color = ColorSequence.new(ck)
	local function ns(arr: { { number } })
		local out = {}
		for _, k in arr do
			table.insert(out, NumberSequenceKeypoint.new(k[1], k[2]))
		end
		return NumberSequence.new(out)
	end
	pe.Size = ns(cfg.Size)
	pe.Transparency = ns(cfg.Transparency)
	pe.LightEmission = cfg.LightEmission
	pe.LightInfluence = cfg.LightInfluence
	pe.Lifetime = NumberRange.new(cfg.Lifetime[1], cfg.Lifetime[2])
	pe.Rate = cfg.Rate
	pe.Speed = NumberRange.new(cfg.Speed[1], cfg.Speed[2])
	pe.SpreadAngle = Vector2.new(cfg.SpreadAngle[1], cfg.SpreadAngle[2])
	pe.Acceleration = self.origin:VectorToWorldSpace(v3(cfg.Acceleration))
	pe.RotSpeed = NumberRange.new(cfg.RotSpeed[1], cfg.RotSpeed[2])
	pe.Rotation = NumberRange.new(cfg.Rotation[1], cfg.Rotation[2])
	pe.Drag = cfg.Drag
	pe.EmissionDirection = Enum.NormalId[cfg.EmissionDirection]
	pe.Parent = host
end

-- ------------------------------------------------------------------ idle
function Controller:_startIdle()
	self:_stopIdle()
	if not self.enableIdle or not self.model then
		return
	end
	local lv = self.level
	local idle = Data.idle
	local groups = {}
	local function collect(def: any, kind: string)
		if not table.find(def.levels, lv) then
			return
		end
		for _, rec in self.records do
			if table.find(def.parts, rec.comp) then
				table.insert(groups, { rec = rec, def = def, kind = kind })
			end
		end
	end
	collect(idle.Farmhouse_Idle_Windmill, "windmill")
	collect(idle.Farmhouse_Idle_ChristmasBells, "bells")
	if #groups == 0 then
		return
	end
	local t0 = os.clock()
	self.idleConn = RunService.Heartbeat:Connect(function()
		local t = os.clock() - t0
		for _, g in groups do
			local def, rec = g.def, g.rec
			local rot: CFrame
			local piv: Vector3
			if g.kind == "windmill" then
				piv = v3(def.pivot)
				-- clockwise seen from the front (+Z): negative angle about +Z
				rot = CFrame.fromAxisAngle(v3(def.axis), -2 * math.pi * (t / def.periodSeconds % 1))
			else
				piv = v3(def.pivots[rec.comp])
				local ph = def.phaseSeconds[rec.comp] or 0
				local a = math.rad(def.amplitudeDeg) * math.sin(2 * math.pi * (t + ph) / def.periodSeconds)
				rot = CFrame.fromAxisAngle(v3(def.axis), a)
			end
			rec.part.CFrame = self.origin * CFrame.new(piv) * rot * CFrame.new(-piv) * rec.localCF
		end
	end)
end

function Controller:_stopIdle()
	if self.idleConn then
		self.idleConn:Disconnect()
		self.idleConn = nil
	end
end

-- ------------------------------------------------------------------ levels
function Controller:SetLevel(lv: number)
	assert(lv >= 1 and lv <= 5, "level must be 1-5")
	self:_stopIdle()
	if self.model then
		self.model:Destroy()
	end
	local model, recs = self:_spawn(lv)
	self:_applyRuntime(model, lv, true)
	model.Parent = self.parent
	self.model, self.records, self.level = model, recs, lv
	self:_startIdle()
	return model
end

function Controller:GetModel(): Model?
	return self.model
end

local function sampleKeys(keys: { any }, t: number): (CFrame, { number }?)
	local n = #keys
	if t <= keys[1].t then
		local k = keys[1]
		return CFrame.new(k.p[1], k.p[2], k.p[3], k.q[1], k.q[2], k.q[3], k.q[4]), k.s
	end
	if t >= keys[n].t then
		local k = keys[n]
		return CFrame.new(k.p[1], k.p[2], k.p[3], k.q[1], k.q[2], k.q[3], k.q[4]), k.s
	end
	for i = 1, n - 1 do
		local a, b = keys[i], keys[i + 1]
		if t >= a.t and t < b.t then
			local f = (t - a.t) / math.max(b.t - a.t, 1e-6)
			if a.ease == "BEZIER" then
				f = sineInOut(f)
			elseif a.ease == "CONSTANT" then
				f = 0
			end
			local ca = CFrame.new(a.p[1], a.p[2], a.p[3], a.q[1], a.q[2], a.q[3], a.q[4])
			local cb = CFrame.new(b.p[1], b.p[2], b.p[3], b.q[1], b.q[2], b.q[3], b.q[4])
			local s: { number }? = nil
			if a.s or b.s then
				local sa = a.s or { 1, 1, 1 }
				local sb = b.s or { 1, 1, 1 }
				s = { sa[1] + (sb[1] - sa[1]) * f, sa[2] + (sb[2] - sa[2]) * f, sa[3] + (sb[3] - sa[3]) * f }
			end
			return ca:Lerp(cb, f), s
		end
	end
	return CFrame.identity, nil
end

-- Plays the upgrade from the current level to `toLevel` (must be current + 1).
function Controller:PlayUpgrade(toLevel: number, yield: boolean?)
	local from = self.level
	assert(toLevel == from + 1, "upgrades go one level at a time")
	assert(not self.busy, "upgrade already playing")
	local clip = Data.clips[string.format("Farmhouse_Upgrade_LV%02d_LV%02d", from, toLevel)]
	assert(clip, "no clip for this upgrade")
	self.busy = true
	self:_stopIdle()

	-- working model = target level + parts of the old level that get removed
	local work, recs = self:_spawn(toLevel, "Farmhouse_Upgrading")
	self:_applyRuntime(work, toLevel, false)
	local oldModel, oldRecs = self.model, self.records
	if oldModel then
		for _, rec in oldRecs do
			local c = clip.comps[rec.comp]
			if c and c.toLevel == nil then
				rec.part.Parent = work
				table.insert(recs, rec)
			end
		end
	end

	-- per part: tween track + visibility window
	local tracks = {}
	for _, rec in recs do
		local c = clip.comps[rec.comp]
		if c then
			table.insert(tracks, { rec = rec, c = c })
		end
	end
	local events = clip.events
	local nextEvent = 1
	local length = clip.length
	local done = Instance.new("BindableEvent")

	local function apply(t: number)
		for _, tr in tracks do
			local rec, c = tr.rec, tr.c
			local hidden = (c.appear ~= nil and t < c.appear) or (c.hide ~= nil and t >= c.hide)
			rec.part.Transparency = hidden and 1 or rec.transparency
			if not hidden then
				local d, s = sampleKeys(c.keys, t)
				rec.part.CFrame = self.origin * d * rec.localCF
				if s then
					rec.part.Size = rec.size * Vector3.new(s[1], s[2], s[3]) -- already in Roblox axes
				end
			end
		end
		while nextEvent <= #events and events[nextEvent].t <= t do
			local e = events[nextEvent]
			nextEvent += 1
			if e.event == "light_on" then
				for _, L in Data.runtime.pointLights[tostring(toLevel)] or {} do
					if L.comp == e.target then
						self:_addLight(work, L)
					end
				end
			end
		end
	end

	apply(0)
	if oldModel then
		oldModel:Destroy()
	end
	work.Parent = self.parent
	self.model, self.records = nil, {}

	local t0 = os.clock()
	local conn: RBXScriptConnection
	conn = RunService.Heartbeat:Connect(function()
		local t = os.clock() - t0
		apply(math.min(t, length))
		if t >= length then
			conn:Disconnect()
			work:Destroy()
			self.busy = false
			self:SetLevel(toLevel) -- "swap_to_static"
			done:Fire()
		end
	end)
	if yield ~= false then
		done.Event:Wait()
	end
	return done
end

return Controller
