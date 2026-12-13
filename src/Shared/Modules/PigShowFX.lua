--!nonstrict
--[[
	PigShowFX  [Limited FX+SFX 2026-12-09]
	ReplicatedStorage.Shared.Modules.PigShowFX
	ตัวเล่น "เสียง + VFX ตอนโชว์" แบบ data-driven ของหมู Limited (ข้อมูลอยู่ที่ Shared.Config.PigShowFXConfig)
	เรียกจาก ImportedPigSkin ทุกเฟรม (client):  PigShowFX.Step(skin, dt)  และตอนรีเซ็ต: PigShowFX.Reset(skin)
	  - อ่านคลิปที่กำลังเล่น (skin.currentName) + เวลาในคลิป (skin.currentTrack.TimePosition)
	  - ยิง Events (เสียง/Emit) ตามเวลา, เปิดปิด Windows (emitter/ไฟ), คุมเสียงวน Loops
	  - เสียงเป็น 3D ติดที่ตัวหมู (RootPart หรือ bone ตาม SoundBone) เล่นเฉพาะหมูที่อยู่ใน Workspace
	ปิดเสียง: Workspace.PigShowSounds = false   ปิด VFX: Workspace.PigSpecialEffects = false
]]

local Workspace = game:GetService("Workspace")
local ContentProvider = game:GetService("ContentProvider")
local Config = require(script.Parent.Parent.Config.PigShowFXConfig)

local ShowFX = {}
local TEX = Config.Textures
local preloaded: {[string]: boolean} = {}

local function fxOn(): boolean
	return Workspace:GetAttribute("PigSpecialEffects") ~= false
end
local function sfxOn(): boolean
	return Workspace:GetAttribute("PigShowSounds") ~= false
end
-- per-player volume from Settings (GameHUD sets Workspace.PigShowSfxVolume locally, 0..1)
local function userVol(): number
	local v = Workspace:GetAttribute("PigShowSfxVolume")
	return if type(v) == "number" then math.clamp(v, 0, 1) else 1
end
local function nseq(a: number, b: number, mid: number?): NumberSequence
	if mid then
		return NumberSequence.new({NumberSequenceKeypoint.new(0, a), NumberSequenceKeypoint.new(0.35, mid), NumberSequenceKeypoint.new(1, b)})
	end
	return NumberSequence.new(a, b)
end
local function clipMatch(c: any, name: string): boolean
	if type(c) == "table" then
		return table.find(c, name) ~= nil
	end
	return c == name
end

-- ===== ตั้งค่า emitter ตาม Preset (s = ขนาดหมู) =====
local function applyPreset(e: ParticleEmitter, def: any, s: number)
	local p = def.Preset
	e.Enabled = false
	e.LightInfluence = 0
	e.ZOffset = 0.5
	if p == "Ring" then
		e.Texture = TEX.Ring
		e.Orientation = Enum.ParticleOrientation.FacingCamera
		e.Rate = 0
		e.Speed = NumberRange.new(0)
		e.Lifetime = NumberRange.new(0.5, 0.6)
		e.Size = nseq(0.8 * s, 4.2 * s)
		e.Transparency = nseq(0.05, 1, 0.25)
		e.LightEmission = 1
		e.LockedToPart = true
		e.Color = ColorSequence.new(def.Color or Color3.fromRGB(90, 220, 255))
	elseif p == "Sparks" then
		e.Texture = TEX.Spark
		e.Orientation = Enum.ParticleOrientation.FacingCamera
		e.Rate = def.Rate or 20
		e.Speed = NumberRange.new(4 * s, 9 * s)
		e.Lifetime = NumberRange.new(0.2, 0.45)
		e.Size = nseq(0.16 * s, 0)
		e.Transparency = nseq(0, 1)
		e.SpreadAngle = Vector2.new(180, 180)
		e.Acceleration = Vector3.new(0, -18 * s, 0)
		e.Drag = 2
		e.LightEmission = 1
		e.Color = ColorSequence.new(def.Color or Color3.fromRGB(255, 236, 170), def.Color2 or Color3.fromRGB(110, 220, 255))
	elseif p == "Burst" then
		e.Texture = TEX.Burst
		e.Orientation = Enum.ParticleOrientation.FacingCamera
		e.Rate = 0
		e.Speed = NumberRange.new(0.1)
		e.Lifetime = NumberRange.new(0.32, 0.5)
		e.Size = nseq(1.0 * s, 5.5 * s)
		e.Transparency = nseq(0.1, 1)
		e.LightEmission = 1
		e.LockedToPart = true
		e.Color = ColorSequence.new(def.Color or Color3.fromRGB(150, 235, 255))
	elseif p == "Smoke" then
		e.Texture = TEX.Smoke
		e.Orientation = Enum.ParticleOrientation.FacingCamera
		e.EmissionDirection = Enum.NormalId.Front
		e.Rate = def.Rate or 16
		e.Speed = NumberRange.new(1.5 * s, 3 * s)
		e.Lifetime = NumberRange.new(0.8, 1.3)
		e.Size = nseq(0.35 * s, 1.8 * s)
		e.Transparency = nseq(0.55, 1)
		e.SpreadAngle = Vector2.new(10, 10)
		e.RotSpeed = NumberRange.new(-40, 40)
		e.Rotation = NumberRange.new(0, 360)
		e.LightEmission = 0
		e.LightInfluence = 1
		e.Color = ColorSequence.new(def.Color or Color3.fromRGB(225, 232, 240))
	elseif p == "Ignite" then
		e.Texture = TEX.Fire
		e.Orientation = Enum.ParticleOrientation.FacingCamera
		e.EmissionDirection = Enum.NormalId.Front
		e.Rate = 0
		e.Speed = NumberRange.new(5 * s, 10 * s)
		e.Lifetime = NumberRange.new(0.15, 0.3)
		e.Size = nseq(0.45 * s, 0.05 * s, 0.7 * s)
		e.Transparency = nseq(0, 1)
		e.SpreadAngle = Vector2.new(25, 25)
		e.LightEmission = 1
		e.Color = ColorSequence.new(def.Color or Color3.fromRGB(255, 190, 90), def.Color2 or Color3.fromRGB(70, 160, 255))
	elseif p == "Dust" then
		e.Texture = TEX.Smoke
		e.Orientation = Enum.ParticleOrientation.FacingCamera
		e.EmissionDirection = Enum.NormalId.Top
		e.Rate = 0
		e.Speed = NumberRange.new(3 * s, 6 * s)
		e.Lifetime = NumberRange.new(0.6, 1.1)
		e.Size = nseq(0.4 * s, 2.0 * s)
		e.Transparency = nseq(0.35, 1)
		e.SpreadAngle = Vector2.new(80, 80)
		e.Acceleration = Vector3.new(0, -3 * s, 0)
		e.Drag = 3
		e.RotSpeed = NumberRange.new(-30, 30)
		e.Rotation = NumberRange.new(0, 360)
		e.LightEmission = 0
		e.LightInfluence = 1
		e.Color = ColorSequence.new(def.Color or Color3.fromRGB(205, 190, 165))
	elseif p == "GroundRing" then
		e.Texture = TEX.Ring
		e.Orientation = Enum.ParticleOrientation.VelocityPerpendicular
		e.EmissionDirection = Enum.NormalId.Top
		e.Rate = 0
		e.Speed = NumberRange.new(0.05)
		e.Lifetime = NumberRange.new(0.5, 0.6)
		e.Size = nseq(0.8 * s, 5.5 * s)
		e.Transparency = nseq(0.15, 1)
		e.SpreadAngle = Vector2.new(0, 0)
		e.LightEmission = 1
		e.LockedToPart = true
		e.Color = ColorSequence.new(def.Color or Color3.fromRGB(200, 240, 255))
	end
end

-- จุดติด VFX: Bone → Attachment ลูกที่หันขึ้นฟ้า (เทียบกับตัวหมู), Attach → ใช้ Attachment ที่มีอยู่แล้ว
local function anchorsFor(skin: any, name: string, def: any, s: number): {Instance}?
	local out = {}
	if def.Attach then
		local list = if type(def.Attach) == "table" then def.Attach else {def.Attach}
		for _, an in ipairs(list) do
			local a = skin.visual:FindFirstChild(an, true)
			if not a then return nil end -- ยังไม่ถูกสร้าง (เช่นหัวฉีดเจ็ต) ลองใหม่เฟรมหน้า
			table.insert(out, a)
		end
		return out
	end
	local list = def.Bones or {def.Bone}
	local piv = skin.visual:GetPivot()
	for _, bn in ipairs(list) do
		local bone = skin.bones and skin.bones[bn]
		if bone then
			local att = Instance.new("Attachment")
			att.Name = "ShowFX_" .. name
			local offset = piv:VectorToWorldSpace((def.Offset or Vector3.zero) * s)
			att.CFrame = bone.WorldCFrame:ToObjectSpace(CFrame.new(bone.WorldPosition + offset) * piv.Rotation)
			att.Parent = bone
			table.insert(out, att)
		end
	end
	return if #out > 0 then out else nil
end

local function getFx(skin: any, st: any, name: string): any
	local built = st.fx[name]
	if built then return built end
	local def = st.cfg.Emitters and st.cfg.Emitters[name]
	if not def then return nil end
	local s = skin.visual:GetScale()
	local anchors = anchorsFor(skin, name, def, s)
	if not anchors then return nil end
	built = {def = def, emitters = {}, lights = {}, level = 0}
	for _, a in ipairs(anchors) do
		if def.Preset == "Light" then
			local l = Instance.new("PointLight")
			l.Name = "ShowFX_" .. name
			l.Color = def.Color or Color3.fromRGB(120, 220, 255)
			l.Brightness = 0
			l.Range = (def.Range or 10) * s
			l.Shadows = false
			l.Parent = a
			table.insert(built.lights, l)
		else
			local e = Instance.new("ParticleEmitter")
			e.Name = "ShowFX_" .. name
			applyPreset(e, def, s)
			e.Parent = a
			table.insert(built.emitters, e)
		end
	end
	st.fx[name] = built
	return built
end

-- ===== เสียง =====
local function soundParent(skin: any, st: any): Instance?
	local bn = st.cfg.SoundBone
	if bn and skin.bones and skin.bones[bn] then return skin.bones[bn] end
	local root = skin.visual:FindFirstChild("RootPart")
	if root then return root end
	local owner = skin.model
	return owner and owner.PrimaryPart
end

local function makeSound(def: any, key: string, parent: Instance): Sound
	local snd = Instance.new("Sound")
	snd.Name = "ShowSFX_" .. key
	snd.SoundId = "rbxassetid://" .. tostring(def.Id)
	snd.RollOffMode = Enum.RollOffMode.InverseTapered
	snd.RollOffMinDistance = Config.RollOffMin
	snd.RollOffMaxDistance = Config.RollOffMax
	snd.Looped = def.Looped == true
	snd.Parent = parent
	return snd
end

-- สร้าง Sound ล่วงหน้าตอนหมูโผล่ (Sound ที่สร้างตอนจะเล่นต้องรอโหลด ~0.3–0.5 วิ เสียงจะช้ากว่าภาพ)
-- one-shot ได้ 2 ตัวต่อเสียง (เล่นซ้อนกันได้), เสียงวนได้ 1 ตัว
local function ensurePool(skin: any, st: any): boolean
	if st.pool then return true end
	local parent = soundParent(skin, st)
	if not parent then return false end
	local loopKeys = {}
	for _, lp in ipairs(st.cfg.Loops or {}) do loopKeys[lp.Sound] = true end
	st.pool = {}
	for key, def in pairs(st.cfg.Sounds or {}) do
		local list = {}
		for i = 1, (if loopKeys[key] or def.Looped then 1 else 2) do
			local snd = makeSound(def, key, parent)
			snd.Volume = 0
			table.insert(list, snd)
		end
		st.pool[key] = list
	end
	return true
end

local function playOneShot(skin: any, st: any, key: string, ev: any)
	local def = st.cfg.Sounds and st.cfg.Sounds[key]
	local list = st.pool and st.pool[key]
	if not def or not list then return end
	local snd = list[1]
	for _, s in ipairs(list) do
		if not s.IsPlaying then snd = s break end
		if s.TimePosition > snd.TimePosition then snd = s end -- ทุกตัวกำลังเล่น: ใช้ตัวที่เล่นมานานสุด
	end
	snd.Volume = (ev.Volume or def.Volume or 0.5) * Config.MasterVolume * userVol()
	snd.PlaybackSpeed = ev.Speed or def.Speed or 1
	snd.TimePosition = def.StartAt or 0
	snd:Play()
end

local function preload(cfg: any, id: string)
	if preloaded[id] then return end
	preloaded[id] = true
	local list = {} -- ใช้ Sound instance (ถ้าส่งเป็น string จะถูกโหลดแบบรูปภาพแล้วขึ้นเตือน asset type)
	for _, def in pairs(cfg.Sounds or {}) do
		local snd = Instance.new("Sound")
		snd.SoundId = "rbxassetid://" .. tostring(def.Id)
		table.insert(list, snd)
	end
	task.spawn(function()
		pcall(function() ContentProvider:PreloadAsync(list) end)
	end)
end

local function state(skin: any): any
	local st = skin.showFx
	if st ~= nil then return st end
	local id = skin.model and skin.model:GetAttribute("BreedId")
	local cfg = if type(id) == "string" then Config.Breeds[id] else nil
	if not cfg then
		skin.showFx = false
		return false
	end
	preload(cfg, id)
	st = {cfg = cfg, fx = {}, loops = {}, pool = nil, fired = {}, clip = nil, track = nil, lastT = 0}
	skin.showFx = st
	return st
end

function ShowFX.Step(skin: any, dt: number)
	local st = state(skin)
	if not st then return end
	local cfg = st.cfg
	local name = skin.currentName or ""
	local track = skin.currentTrack
	local t = if track then (track.TimePosition or 0) else 0
	if name ~= st.clip or track ~= st.track then
		st.clip, st.track, st.fired, st.lastT = name, track, {}, -1
	elseif t + 0.05 < st.lastT then
		-- คลิปวนกลับต้น: ยิงซ้ำเฉพาะ event ที่ EveryLoop
		for i, ev in ipairs(cfg.Events or {}) do
			if ev.EveryLoop then st.fired[i] = nil end
		end
	end
	st.lastT = t

	local inWorld = skin.visual:IsDescendantOf(Workspace)
	local sound, fx = inWorld and sfxOn(), fxOn()
	if sound and not ensurePool(skin, st) then sound = false end

	-- Events
	for i, ev in ipairs(cfg.Events or {}) do
		if not st.fired[i] and clipMatch(ev.Clip, name) then
			local at = ev.At
			if ev.AtAttr then
				local v = skin.visual:GetAttribute(ev.AtAttr)
				at = (if type(v) == "number" then v else (ev.Default or 0)) + (ev.AtOffset or 0)
			end
			if t >= (at or 0) then
				st.fired[i] = true
				if ev.Sound and sound then playOneShot(skin, st, ev.Sound, ev) end
				if ev.Emit and fx then
					local b = getFx(skin, st, ev.Emit)
					if b then
						for _, e in ipairs(b.emitters) do e:Emit(ev.Count or 1) end
						if #b.lights > 0 then b.level = 1 end
					end
				end
			end
		end
	end

	-- Windows (เปิด emitter / ไฟ ตามช่วงเวลา)
	local want = {}
	for _, w in ipairs(cfg.Windows or {}) do
		if clipMatch(w.Clip, name) and t >= (w.From or 0) and t <= (w.To or math.huge) then
			want[w.Enable] = true
		end
	end
	for _, w in ipairs(cfg.Windows or {}) do
		local key = w.Enable
		local b = st.fx[key]
		if not b and want[key] and fx then b = getFx(skin, st, key) end
		if b and not b.done then
			b.done = true -- อัปเดตครั้งเดียวต่อเฟรมต่อ emitter
			local on = want[key] == true and fx
			for _, e in ipairs(b.emitters) do
				if e.Enabled ~= on then e.Enabled = on end
			end
			if #b.lights > 0 then
				b.level += ((if on then 1 else 0) - b.level) * math.min(1, dt * 6)
				local flicker = 0.85 + 0.15 * math.sin(os.clock() * 18)
				for _, l in ipairs(b.lights) do
					l.Brightness = (b.def.Brightness or 2) * b.level * flicker
					l.Enabled = b.level > 0.02
				end
			end
		end
	end
	for _, b in pairs(st.fx) do b.done = nil end

	-- Loops (เสียงวนตามคลิป + เฟดเข้าออก)
	for i, lp in ipairs(cfg.Loops or {}) do
		local target = lp.Clips and lp.Clips[name]
		local L = st.loops[i]
		if not L and target and sound then
			local def = cfg.Sounds[lp.Sound]
			local list = st.pool and st.pool[lp.Sound]
			if def and list then
				local snd = list[1]
				snd.Looped = true
				snd.Volume = 0
				L = {snd = snd, def = def, vol = 0}
				st.loops[i] = L
			end
		end
		if L then
			local tv = if target and sound then (target.Volume or 1) else 0
			local fade = lp.Fade or 2
			L.vol += (tv - L.vol) * math.min(1, dt * fade)
			if tv == 0 and L.vol < 0.01 then L.vol = 0 end
			L.snd.Volume = L.vol * (L.def.Volume or 0.5) * Config.MasterVolume * userVol()
			local ts = if target then (target.Speed or 1) * (L.def.Speed or 1) else L.snd.PlaybackSpeed
			L.snd.PlaybackSpeed += (ts - L.snd.PlaybackSpeed) * math.min(1, dt * 3)
			if L.vol > 0 and not L.snd.IsPlaying then
				L.snd:Play()
			elseif L.vol == 0 and L.snd.IsPlaying then
				L.snd:Stop()
			end
		end
	end
end

function ShowFX.Reset(skin: any)
	local st = skin and skin.showFx
	if not st then return end
	st.fired, st.clip, st.track, st.lastT = {}, nil, nil, 0
	for _, L in pairs(st.loops) do
		L.vol = 0
		L.snd.Volume = 0
		L.snd:Stop()
	end
	for _, list in pairs(st.pool or {}) do
		for _, snd in ipairs(list) do snd:Stop() end
	end
	for _, b in pairs(st.fx) do
		for _, e in ipairs(b.emitters) do e.Enabled = false end
		for _, l in ipairs(b.lights) do l.Enabled = false; l.Brightness = 0 end
		b.level = 0
	end
end

return ShowFX
