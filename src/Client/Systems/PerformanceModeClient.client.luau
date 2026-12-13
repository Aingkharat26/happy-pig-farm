--!strict
--[[
	PerformanceModeClient (LocalScript, StarterPlayerScripts)

	The real work behind Settings > "โหมดประหยัดแบต / ลดเอฟเฟกต์" (Battery Saver).
	GameHUD sets LocalPlayer attribute SettingLowDetail; while it is true, on THIS client only:
	  * every ParticleEmitter in Workspace runs at 25 % of its rate - also emitters that stream in later,
	    are cloned by scripts (event snow, sleigh FX...) or get their Rate changed by a script later
	  * every PointLight / SpotLight / SurfaceLight in Workspace is switched off (also ones that scripts
	    switch on later); Neon parts still glow, so lamps and Christmas lights still read as lit
	  * Beams use at most 3 segments
	  * terrain water waves / reflections are turned off
	  (GameHUD additionally forces Global Shadows and Bloom / colour-correction off in this mode)
	Turning the mode off restores the original values exactly.

	Other client scripts can read the same attribute (SettingLowDetail) to emit fewer burst particles.
	A script that wants to change a light's "real" state while the mode is on can set the attribute
	PerfOrigEnabled on the light; it is used when the mode is turned off.
]]

local Players = game:GetService("Players")

local player = Players.LocalPlayer
local PARTICLE_FACTOR = 0.25
local BEAM_SEGMENTS = 3

local low = false
local conns: { [Instance]: { RBXScriptConnection } } = {}

local terrain = workspace.Terrain
local terrainOrig = {
	WaterWaveSize = terrain.WaterWaveSize,
	WaterWaveSpeed = terrain.WaterWaveSpeed,
	WaterReflectance = terrain.WaterReflectance,
}

-- ---------------------------------------------------------------- particles
local function lowerEmitter(e: ParticleEmitter)
	local cur = e.Rate
	local set = e:GetAttribute("PerfSetRate")
	if typeof(set) == "number" and math.abs(cur - set) < 1e-4 then
		return -- already ours
	end
	e:SetAttribute("PerfOrigRate", cur)
	local nr = cur * PARTICLE_FACTOR
	e:SetAttribute("PerfSetRate", nr)
	e.Rate = nr
end

local function restoreEmitter(e: ParticleEmitter)
	local orig = e:GetAttribute("PerfOrigRate")
	local set = e:GetAttribute("PerfSetRate")
	if typeof(orig) == "number" and typeof(set) == "number" and math.abs(e.Rate - set) < 1e-4 then
		e.Rate = orig
	end
	e:SetAttribute("PerfOrigRate", nil)
	e:SetAttribute("PerfSetRate", nil)
end

-- ---------------------------------------------------------------- lights
local function lowerLight(l: Light)
	if l.Enabled then
		l:SetAttribute("PerfOrigEnabled", true)
		l.Enabled = false
	elseif l:GetAttribute("PerfOrigEnabled") == nil then
		l:SetAttribute("PerfOrigEnabled", false)
	end
end

local function restoreLight(l: Light)
	local orig = l:GetAttribute("PerfOrigEnabled")
	if orig == true then
		l.Enabled = true
	end
	l:SetAttribute("PerfOrigEnabled", nil)
end

-- ---------------------------------------------------------------- beams
local function lowerBeam(b: Beam)
	if b:GetAttribute("PerfOrigSegments") == nil then
		b:SetAttribute("PerfOrigSegments", b.Segments)
	end
	if b.Segments > BEAM_SEGMENTS then
		b.Segments = BEAM_SEGMENTS
	end
end

local function restoreBeam(b: Beam)
	local orig = b:GetAttribute("PerfOrigSegments")
	if typeof(orig) == "number" then
		b.Segments = orig
	end
	b:SetAttribute("PerfOrigSegments", nil)
end

-- ---------------------------------------------------------------- tracking
local function untrack(inst: Instance)
	local list = conns[inst]
	if list then
		for _, c in list do
			c:Disconnect()
		end
		conns[inst] = nil
	end
end

local function track(inst: Instance)
	if conns[inst] then
		return
	end
	local list: { RBXScriptConnection } = {}
	if inst:IsA("ParticleEmitter") then
		table.insert(list, inst:GetPropertyChangedSignal("Rate"):Connect(function()
			if low then
				lowerEmitter(inst)
			end
		end))
		if low then
			lowerEmitter(inst)
		end
	elseif inst:IsA("Light") then
		table.insert(list, inst:GetPropertyChangedSignal("Enabled"):Connect(function()
			if low and inst.Enabled then
				inst:SetAttribute("PerfOrigEnabled", true)
				inst.Enabled = false
			end
		end))
		if low then
			lowerLight(inst)
		end
	elseif inst:IsA("Beam") then
		if low then
			lowerBeam(inst)
		end
	else
		return
	end
	table.insert(list, inst.AncestryChanged:Connect(function()
		if not inst:IsDescendantOf(workspace) then
			untrack(inst)
		end
	end))
	conns[inst] = list
end

local function setLow(on: boolean)
	if on == low then
		return
	end
	low = on
	for inst in conns do
		if inst:IsA("ParticleEmitter") then
			if on then lowerEmitter(inst) else restoreEmitter(inst) end
		elseif inst:IsA("Light") then
			if on then lowerLight(inst) else restoreLight(inst) end
		elseif inst:IsA("Beam") then
			if on then lowerBeam(inst) else restoreBeam(inst) end
		end
	end
	if on then
		terrain.WaterWaveSize = 0
		terrain.WaterWaveSpeed = 0
		terrain.WaterReflectance = 0
	else
		terrain.WaterWaveSize = terrainOrig.WaterWaveSize
		terrain.WaterWaveSpeed = terrainOrig.WaterWaveSpeed
		terrain.WaterReflectance = terrainOrig.WaterReflectance
	end
end

-- hook everything that exists now (in small batches so a big map never freezes the client)
local all = workspace:GetDescendants()
for i, d in all do
	track(d)
	if i % 4000 == 0 then
		task.wait()
	end
end
workspace.DescendantAdded:Connect(track)

player:GetAttributeChangedSignal("SettingLowDetail"):Connect(function()
	setLow(player:GetAttribute("SettingLowDetail") == true)
end)
setLow(player:GetAttribute("SettingLowDetail") == true)
