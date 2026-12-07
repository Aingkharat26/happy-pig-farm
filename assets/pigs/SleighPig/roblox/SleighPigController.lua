--[[
SleighPigController (P025 Christmas Magic Sleigh Pig)

Plays the P025 KeyframeSequences from <model>.AnimSaves on its Bones (same player as the farm,
PigKeyframeTrack), fires the animation markers, and drives the form swap + Roblox VFX:

  TransformStart / TransformBack : magic rings + gold pillar + swirl on, glow ramps up
  SwapToSleigh                   : glow peak flash, sleigh form shown, lanterns / snow / ice trail on
  FlightStart                    : rings off (sleigh is flying)
  SwapToPig                      : glow peak flash, sleigh form hidden, flight VFX off
  TransformEnd                   : rings off

Usage (client, on a visible clone of ServerStorage.AssetTemplates.Pigs.Limited.P025_SleighPig):
  local Ctrl = require(ReplicatedStorage.Shared.Modules.SleighPigController)
  local c = Ctrl.new(model)      -- starts in Pig form playing Pig_Idle
  c:Start()                      -- steps on RunService (or call c:Step(dt) yourself)
  c:SetState("Run")              -- "Idle" | "Run" | "AirRun" | "Fly" | "Showcase"
  c:TransformToSleigh()          -- Transform_ToSleigh -> Sleigh_Fly
  c:TransformToPig()             -- Transform_ToPig -> Pig_Idle
  c.MarkerReached.Event:Connect(function(name) end)
  c.FormChanged.Event:Connect(function(form) end)   -- "Pig" | "Sleigh"
Workspace attribute PigSpecialEffects = false turns particles/trails/beams off (same switch as the farm).
]]
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")
local PigKeyframeTrack = require(script.Parent:WaitForChild("PigKeyframeTrack"))

local Controller = {}
Controller.__index = Controller

local NEXT_CLIP = {Transform_ToSleigh = "Sleigh_Fly", Transform_ToPig = "Pig_Idle"}
local STATE_CLIP = {Idle = "Pig_Idle", Run = "Pig_Run", AirRun = "Pig_AirRun", Fly = "Sleigh_Fly", Showcase = "Full_Transform_Loop"}

local function collectMarkers(kfs)
	local list = {}
	for _, kf in ipairs(kfs:GetKeyframes()) do
		for _, m in ipairs(kf:GetMarkers()) do
			table.insert(list, {name = m.Name, time = kf.Time})
		end
	end
	table.sort(list, function(a, b) return a.time < b.time end)
	return list
end

function Controller.new(model: Model)
	local self = setmetatable({}, Controller)
	self.model = model
	self.bones = {}
	for _, d in ipairs(model:GetDescendants()) do
		if d:IsA("Bone") then self.bones[d.Name] = d end
	end
	self.tracks, self.markers = {}, {}
	local saves = model:WaitForChild("AnimSaves")
	for _, kfs in ipairs(saves:GetChildren()) do
		if kfs:IsA("KeyframeSequence") then
			self.tracks[kfs.Name] = PigKeyframeTrack.new(kfs, self.bones, model)
			self.markers[kfs.Name] = collectMarkers(kfs)
		end
	end
	self.pig = model:FindFirstChild("P025_PigForm")
	self.sleigh = model:FindFirstChild("P025_SleighForm")
	self.rings = model:FindFirstChild("P025_FX_Rings")
	local b = self.bones
	local tc = b.Transform_Center
	self.fx = {
		snow = b.Snow_Emitter and b.Snow_Emitter:FindFirstChild("SnowFall"),
		swirl = tc and tc:FindFirstChild("MagicSwirl"),
		burst = tc and tc:FindFirstChild("MagicBurst"),
		snowBurst = tc and tc:FindFirstChild("SnowBurst"),
		glow = tc and tc:FindFirstChild("MagicGlow"),
		pillar = tc and tc:FindFirstChild("MagicPillar"),
		flight = {}, lanterns = {},
	}
	for _, side in ipairs({"Left", "Right"}) do
		local t = b["Trail_" .. side]
		if t then
			for _, n in ipairs({"IceTrail", "IceStreak", "FrostSparkle"}) do
				local x = t:FindFirstChild(n)
				if x then table.insert(self.fx.flight, x) end
			end
		end
		local l = b["Lantern_" .. side]
		if l then
			table.insert(self.fx.lanterns, {light = l:FindFirstChild("LanternLight"), sparkle = l:FindFirstChild("LanternSparkle")})
		end
	end
	self.MarkerReached = Instance.new("BindableEvent")
	self.FormChanged = Instance.new("BindableEvent")
	self.form = "Pig"
	self.ringsOn = false
	self.ringAlpha = 0
	self.glowLevel = 0
	self.flash = 0
	self.clock = 0
	self:_applyForm("Pig", true)
	self:Play("Pig_Idle", 0)
	return self
end

function Controller:_fxOn(): boolean
	return Workspace:GetAttribute("PigSpecialEffects") ~= false
end

function Controller:_applyForm(form: string, silent: boolean?)
	local changed = self.form ~= form
	self.form = form
	local sleigh = form == "Sleigh"
	if self.sleigh then self.sleigh.Transparency = if sleigh then 0 else 1 end
	local fx = self:_fxOn()
	if self.fx.snow then self.fx.snow.Enabled = sleigh and fx end
	for _, x in ipairs(self.fx.flight) do x.Enabled = sleigh and fx end
	for _, l in ipairs(self.fx.lanterns) do
		if l.light then l.light.Enabled = sleigh end
		if l.sparkle then l.sparkle.Enabled = sleigh and fx end
	end
	self.model:SetAttribute("TransformForm", form)
	if changed and not silent then self.FormChanged:Fire(form) end
end

function Controller:_setRings(on: boolean)
	self.ringsOn = on
	local fx = self:_fxOn()
	if self.fx.swirl then self.fx.swirl.Enabled = on and fx end
	if self.fx.pillar then self.fx.pillar.Enabled = on and fx end
end

function Controller:_peak()
	self.flash = 1
	if self:_fxOn() then
		if self.fx.burst then self.fx.burst:Emit(45) end
		if self.fx.snowBurst then self.fx.snowBurst:Emit(30) end
	end
end

function Controller:_onMarker(name: string)
	if name == "TransformStart" or name == "TransformBack" then
		self:_setRings(true)
	elseif name == "SwapToSleigh" then
		self:_peak()
		self:_applyForm("Sleigh")
	elseif name == "SwapToPig" then
		self:_peak()
		self:_applyForm("Pig")
	elseif name == "FlightStart" or name == "TransformEnd" then
		self:_setRings(false)
	end
	self.MarkerReached:Fire(name)
end

function Controller:_fire(name: string, a: number, b: number, includeA: boolean)
	for _, m in ipairs(self.markers[name] or {}) do
		if (m.time > a or (includeA and m.time >= a)) and m.time <= b then
			self:_onMarker(m.name)
		end
	end
end

function Controller:Play(name: string, fade: number?)
	local tr = self.tracks[name]
	if not tr then
		warn("SleighPigController: missing clip", name)
		return
	end
	if self.current and self.current ~= tr then self.current:Stop() end
	self.current, self.currentName = tr, name
	self.queue = NEXT_CLIP[name]
	tr:Play(fade or 0.12)
	local start = tr.sequence:GetAttribute("StartForm")
	if start and start ~= self.form then self:_applyForm(start) end
	if name ~= "Transform_ToSleigh" and name ~= "Transform_ToPig" and name ~= "Full_Transform_Loop" then
		self:_setRings(false)
	end
	self.lastTime, self.fresh = 0, true
end

function Controller:TransformToSleigh()
	if self.form == "Sleigh" and self.currentName ~= "Transform_ToPig" then return end
	self:Play("Transform_ToSleigh", 0.1)
end

function Controller:TransformToPig()
	if self.form == "Pig" and self.currentName ~= "Transform_ToSleigh" then return end
	self:Play("Transform_ToPig", 0.1)
end

function Controller:Toggle()
	if self.form == "Pig" then self:TransformToSleigh() else self:TransformToPig() end
end

function Controller:SetState(state: string)
	if state == "Fly" then
		if self.form == "Pig" then self:TransformToSleigh() else self:Play("Sleigh_Fly") end
		return
	end
	if state ~= "Showcase" and self.form == "Sleigh" then
		self:TransformToPig()
		self.queue = STATE_CLIP[state] or "Pig_Idle"
		return
	end
	local clip = STATE_CLIP[state]
	if clip and clip ~= self.currentName then self:Play(clip) end
end

function Controller:Step(dt: number)
	self.clock += dt
	local tr = self.current
	if tr then
		local before = if self.fresh then 0 else tr.TimePosition
		tr:Step(dt)
		local now = tr.TimePosition
		if now < before then        -- looped
			self:_fire(self.currentName, before, tr.Length, false)
			self:_fire(self.currentName, 0, now, true)
		else
			self:_fire(self.currentName, before, now, self.fresh)
		end
		self.fresh = false
		if not tr.IsPlaying and self.queue then
			local q = self.queue
			self.queue = nil
			self:Play(q, 0)
		end
	end
	-- rings fade, magic glow, lantern flicker
	self.ringAlpha += ((if self.ringsOn then 1 else 0) - self.ringAlpha) * math.min(1, dt * 14)
	if self.rings then
		self.rings.Transparency = if self.ringAlpha < 0.02 then 1 else (1 - self.ringAlpha) * 0.9 + 0.05 * math.sin(self.clock * 30) ^ 2
	end
	self.flash = math.max(0, self.flash - dt * 2.6)
	self.glowLevel += ((if self.ringsOn then 1 else 0) - self.glowLevel) * math.min(1, dt * 8)
	if self.fx.glow then
		self.fx.glow.Brightness = self.glowLevel * 2.2 + self.flash * 9
		self.fx.glow.Range = 10 + self.flash * 10
	end
	if self.fx.pillar then
		self.fx.pillar.Width0 = 2.2 + self.flash * 2.4
	end
	if self.form == "Sleigh" then
		for i, l in ipairs(self.fx.lanterns) do
			if l.light then
				l.light.Brightness = 1.6 + 0.35 * math.sin(self.clock * 9 + i * 1.7) + 0.15 * math.sin(self.clock * 23 + i)
			end
		end
	end
end

function Controller:Start()
	if self.conn then return end
	local signal = if RunService:IsClient() then RunService.RenderStepped else RunService.Heartbeat
	self.conn = signal:Connect(function(dt) self:Step(dt) end)
end

function Controller:Stop()
	if self.conn then self.conn:Disconnect(); self.conn = nil end
end

function Controller:Destroy()
	self:Stop()
	if self.current then self.current:Stop() end
	for _, bone in pairs(self.bones) do bone.Transform = CFrame.identity end
	self.MarkerReached:Destroy()
	self.FormChanged:Destroy()
end

return Controller
