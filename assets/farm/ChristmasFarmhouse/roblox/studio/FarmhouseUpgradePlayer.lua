-- FarmhouseUpgradePlayer: shows the Christmas Farmhouse at a level and replays the Blender
-- construction clips (Farmhouse_Upgrade_LV0X_LV0Y) with CFrame math, plus idle motion
-- (LV5 windmill, Christmas bells), lights, neon windows, glass and chimney smoke.
--
--   local FH = require(ReplicatedStorage.ChristmasFarmhouse.FarmhouseUpgradePlayer)
--   FH.setLevel(model, 3)          -- instant (server and client)
--   FH.upgrade(model, 3, 4)        -- animated, yields until done (client)
--   FH.stepIdle(model, t)          -- call every frame on the client for windmill / bells
--
-- `model` holds one MeshPart per component (Farmhouse_AllParts import) and the part
-- "FarmhouseOrigin" (Blender origin, front = +Z). Each part carries the attribute "BaseLocal"
-- (its CFrame relative to FarmhouseOrigin as imported); FarmhouseData deltas apply to that:
--   part.CFrame = origin * CFrame(p, q) * BaseLocal
-- Clip keys use the same form on top of the target level's delta.

local RunService = game:GetService("RunService")
local Data = require(script.Parent:WaitForChild("FarmhouseData"))

local FH = {}

type Rec = { part: BasePart, info: any, base: CFrame, size: Vector3, t: number }
type State = { origin: BasePart, recs: { [string]: Rec }, byComp: { [string]: { Rec } }, lights: { [string]: { PointLight } }, smoke: ParticleEmitter?, level: number, busy: boolean }

local states: { [Instance]: State } = setmetatable({}, { __mode = "k" }) :: any

local function v3(t: { number }): Vector3
	return Vector3.new(t[1], t[2], t[3])
end

-- data is minified: a missing p means no move, a missing q means no rotation
local function delta(d: any): CFrame
	local p, q = d.p, d.q
	if p and q then
		return CFrame.new(p[1], p[2], p[3], q[1], q[2], q[3], q[4])
	elseif p then
		return CFrame.new(p[1], p[2], p[3])
	elseif q then
		return CFrame.new(0, 0, 0, q[1], q[2], q[3], q[4])
	end
	return CFrame.identity
end

local function sineInOut(a: number): number
	return (1 - math.cos(math.pi * a)) / 2
end

local function state(model: Instance): State?
	local st = states[model]
	if st and st.origin.Parent then
		-- pick up parts that streamed in since the last call
		for _, d in model:GetChildren() do
			if d:IsA("BasePart") and not st.recs[d.Name] and Data.parts[d.Name] then
				local info = Data.parts[d.Name]
				local rec = { part = d, info = info, base = d:GetAttribute("BaseLocal") or CFrame.identity, size = d.Size, t = d:GetAttribute("BaseTransparency") or d.Transparency }
				st.recs[d.Name] = rec
				st.byComp[info.comp] = st.byComp[info.comp] or {}
				table.insert(st.byComp[info.comp], rec)
			end
		end
		return st
	end
	local origin = model:FindFirstChild(Data.origin)
	if not origin or not origin:IsA("BasePart") then
		return nil
	end
	st = { origin = origin, recs = {}, byComp = {}, lights = {}, smoke = nil, level = 0, busy = false }
	states[model] = st
	-- lights + smoke live on attachments under the origin part (created locally if missing)
	for lv, arr in Data.lights do
		st.lights[lv] = {}
		for i, L in arr do
			local name = ("Light_LV%s_%d"):format(lv, i)
			local att = origin:FindFirstChild(name) :: Attachment?
			if not att then
				att = Instance.new("Attachment")
				att.Name = name
				att.Position = v3(L.pos)
				local pl = Instance.new("PointLight")
				pl.Brightness = L.brightness
				pl.Range = L.range
				pl.Color = Color3.fromRGB(L.color[1], L.color[2], L.color[3])
				pl.Shadows = false
				pl.Enabled = false
				pl.Parent = att
				att.Parent = origin
			end
			local pl = att:FindFirstChildWhichIsA("PointLight") :: PointLight
			pl:SetAttribute("Comp", L.comp)
			table.insert(st.lights[lv], pl)
		end
	end
	local smokeAtt = origin:FindFirstChild("ChimneySmoke") :: Attachment?
	if not smokeAtt then
		local S = Data.smoke
		local cfg = S.particleEmitter
		smokeAtt = Instance.new("Attachment")
		smokeAtt.Name = "ChimneySmoke"
		smokeAtt.Position = v3(S.pos)
		local pe = Instance.new("ParticleEmitter")
		pe.Texture = cfg.Texture
		local ck = {}
		for _, k in cfg.Color do
			table.insert(ck, ColorSequenceKeypoint.new(k[1], Color3.fromRGB(k[2][1], k[2][2], k[2][3])))
		end
		pe.Color = ColorSequence.new(ck)
		local function ns(arr)
			local o = {}
			for _, k in arr do
				table.insert(o, NumberSequenceKeypoint.new(k[1], k[2]))
			end
			return NumberSequence.new(o)
		end
		pe.Size = ns(cfg.Size)
		pe.Transparency = ns(cfg.Transparency)
		pe.LightEmission = cfg.LightEmission
		pe.LightInfluence = cfg.LightInfluence
		pe.Lifetime = NumberRange.new(cfg.Lifetime[1], cfg.Lifetime[2])
		pe.Rate = cfg.Rate
		pe.Speed = NumberRange.new(cfg.Speed[1], cfg.Speed[2])
		pe.SpreadAngle = Vector2.new(cfg.SpreadAngle[1], cfg.SpreadAngle[2])
		pe.Acceleration = v3(cfg.Acceleration)
		pe.RotSpeed = NumberRange.new(cfg.RotSpeed[1], cfg.RotSpeed[2])
		pe.Rotation = NumberRange.new(cfg.Rotation[1], cfg.Rotation[2])
		pe.Drag = cfg.Drag
		pe.EmissionDirection = Enum.NormalId.Top
		pe.Enabled = false
		pe.Parent = smokeAtt
		smokeAtt.Parent = origin
	end
	st.smoke = smokeAtt:FindFirstChildWhichIsA("ParticleEmitter")
	return state(model)
end

local function setLights(st: State, level: number, onlyComps: { [string]: boolean }?)
	for lv, arr in st.lights do
		for _, pl in arr do
			pl.Enabled = (tonumber(lv) == level) and (onlyComps == nil or onlyComps[pl:GetAttribute("Comp")] == true)
		end
	end
end

local function place(st: State, rec: Rec, d: CFrame?)
	if d == nil then
		rec.part.Transparency = 1
		rec.part.CanQuery = false
		return
	end
	rec.part.Transparency = rec.t
	rec.part.CanQuery = true
	rec.part.CFrame = st.origin.CFrame * d * rec.base
end

-- Instant level change (works on server and client).
function FH.setLevel(model: Instance, level: number)
	local st = state(model)
	if not st then
		return
	end
	level = math.clamp(level, 1, Data.maxLevel)
	local key = tostring(level)
	for _, rec in st.recs do
		local d = rec.info.levels[key]
		place(st, rec, d and delta(d) or nil)
		rec.part.Size = rec.size
	end
	setLights(st, level, nil)
	if st.smoke then
		st.smoke.Enabled = table.find(Data.smoke.levels, level) ~= nil
	end
	st.level = level
	model:SetAttribute("ShownLevel", level)
end

local function sample(keys: { any }, t: number): (CFrame, { number }?)
	local n = #keys
	local cf = delta
	if t <= keys[1].t then
		return cf(keys[1]), keys[1].s
	end
	if t >= keys[n].t then
		return cf(keys[n]), keys[n].s
	end
	for i = 1, n - 1 do
		local a, b = keys[i], keys[i + 1]
		if t < b.t then
			local f = (t - a.t) / math.max(b.t - a.t, 1e-6)
			if a.e == nil then
				f = sineInOut(f) -- BEZIER in Blender = sine in-out
			elseif a.e == "C" then
				f = 0
			end
			local s = nil
			if a.s or b.s then
				local sa, sb = a.s or { 1, 1, 1 }, b.s or { 1, 1, 1 }
				s = { sa[1] + (sb[1] - sa[1]) * f, sa[2] + (sb[2] - sa[2]) * f, sa[3] + (sb[3] - sa[3]) * f }
			end
			return cf(a):Lerp(cf(b), f), s
		end
	end
	return CFrame.identity, nil
end

-- Animated upgrade from -> to (one level per clip). Yields until finished.
function FH.upgrade(model: Instance, from: number, to: number)
	local st = state(model)
	if not st then
		return
	end
	if st.busy then
		return
	end
	st.busy = true
	for lv = from, to - 1 do
		local clip = Data.clips[("Farmhouse_Upgrade_LV%02d_LV%02d"):format(lv, lv + 1)]
		if not clip then
			continue
		end
		FH.setLevel(model, lv)
		local toKey, fromKey = tostring(lv + 1), tostring(lv)
		-- lights that switch on with an event start off
		local evLights, initial = {}, {}
		for _, e in clip.events do
			if e.event == "light_on" then
				evLights[e.target] = true
			end
		end
		for _, L in Data.lights[toKey] or {} do
			if not evLights[L.comp] then
				initial[L.comp] = true
			end
		end
		setLights(st, lv + 1, initial)
		local nextEv = 1
		local t0 = os.clock()
		local length = clip.length
		while true do
			local t = math.min(os.clock() - t0, length)
			for _, rec in st.recs do
				if not rec.part.Parent then
					continue
				end
				local c = clip.comps[rec.info.comp]
				if c then
					local hidden = (c.appear ~= nil and t < c.appear) or (c.hide ~= nil and t >= c.hide)
					local baseKey = c.toLevel and toKey or fromKey
					local bd = rec.info.levels[baseKey]
					if hidden or not bd then
						place(st, rec, nil)
					else
						local k, s = sample(c.keys, t)
						place(st, rec, k * delta(bd))
						rec.part.Size = s and rec.size * v3(s) or rec.size
					end
				else
					local d = rec.info.levels[toKey]
					place(st, rec, d and delta(d) or nil)
				end
			end
			while nextEv <= #clip.events and clip.events[nextEv].t <= t do
				local e = clip.events[nextEv]
				nextEv += 1
				if e.event == "light_on" then
					initial[e.target] = true
					setLights(st, lv + 1, initial)
				end
			end
			if t >= length then
				break
			end
			RunService.Heartbeat:Wait()
		end
		FH.setLevel(model, lv + 1)
		task.wait(0.1)
	end
	st.busy = false
end

-- Idle motion; call every frame on the client with the running time in seconds.
function FH.stepIdle(model: Instance, t: number)
	local st = states[model]
	if not st or st.busy or st.level == 0 then
		return
	end
	local key = tostring(st.level)
	local W = Data.idle.Farmhouse_Idle_Windmill
	if table.find(W.levels, st.level) then
		local rot = CFrame.fromAxisAngle(v3(W.axis), -2 * math.pi * ((t / W.periodSeconds) % 1))
		local piv = v3(W.pivot)
		local spin = CFrame.new(piv) * rot * CFrame.new(-piv)
		for _, comp in W.parts do
			for _, rec in st.byComp[comp] or {} do
				local d = rec.info.levels[key]
				if d and rec.part.Parent then
					rec.part.CFrame = st.origin.CFrame * spin * delta(d) * rec.base
				end
			end
		end
	end
	local Bl = Data.idle.Farmhouse_Idle_ChristmasBells
	if table.find(Bl.levels, st.level) then
		for _, comp in Bl.parts do
			local piv = Bl.pivots[comp]
			for _, rec in st.byComp[comp] or {} do
				local d = rec.info.levels[key]
				if d and piv and rec.part.Parent then
					-- pivots are given at LV1; follow the bell if a level moved it
					local d1 = rec.info.levels["1"]
					local back = d1 and delta(d1):Inverse() or CFrame.identity
					local pw = (delta(d) * back * CFrame.new(v3(piv))).Position
					local a = math.rad(Bl.amplitudeDeg) * math.sin(2 * math.pi * (t + (Bl.phaseSeconds[comp] or 0)) / Bl.periodSeconds)
					local sw = CFrame.new(pw) * CFrame.fromAxisAngle(v3(Bl.axis), a) * CFrame.new(-pw)
					rec.part.CFrame = st.origin.CFrame * sw * delta(d) * rec.base
				end
			end
		end
	end
end

function FH.isBusy(model: Instance): boolean
	local st = states[model]
	return st ~= nil and st.busy
end

return FH
