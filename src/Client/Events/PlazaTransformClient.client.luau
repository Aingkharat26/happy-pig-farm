--!strict
--[[
	PlazaTransformClient (LocalScript, StarterPlayerScripts)

	Plays the plaza transformation Fountain <-> Christmas Tree on this client.
	  * join / late join : snap to Workspace attribute PlazaChristmasMode (no animation)
	  * ReplicatedStorage.Events.PlazaTransformEvent(isChristmas) : play the 4-stage animation
	      forward ~5.8 s (+ prop pop-in tail): fountain sinks -> trapdoor opens + golden vortex
	                       -> tree rises/spins/grows -> star burst, lights on, props pop in
	      reverse ~5.0 s : props pop out, lights off -> tree spins/shrinks/sinks -> fountain rises, water on
	Everything moved here is local only. The server (PlazaTransformService) parks hidden models 80 studs
	underground after each transition, which is exactly where this script leaves them, so nothing jumps.

	No leaks: every RenderStepped connection disconnects when its tween ends or when a newer transition
	starts (generation counter); temporary FX parts / sounds are cleaned with Debris; home pivots and
	scales are read from attributes / cached once, so repeated transitions never drift.
]]

local Debris = game:GetService("Debris")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local HIDE = Vector3.new(0, -80, 0)
local FOUNTAIN_SINK = 18
local TREE_SINK = 15
local TREE_MIN = 0.25
local PROP_MIN = 0.01
local SEG_DROP = 0.7 -- trapdoor segments sit this far below the paving when "hidden"
local SEG_OPEN = math.rad(105)
local RING_OUTER = 8.4

local sys = workspace:WaitForChild("PlazaEventSystem", 60)
if not sys then
	warn("[PlazaTransform] Workspace.PlazaEventSystem not found - client disabled")
	return
end
local centerInst = sys:WaitForChild("CenterPoint", 30)
if not (centerInst and centerInst:IsA("BasePart")) then
	warn("[PlazaTransform] PlazaEventSystem.CenterPoint missing - client disabled")
	return
end
local C: Vector3 = centerInst.Position
local CHome = CFrame.new(C)

local function child(name: string): Instance?
	local c = sys:WaitForChild(name, 15)
	if not c then
		warn("[PlazaTransform] PlazaEventSystem." .. name .. " missing")
	end
	return c
end
local treeInst = child("ChristmasTreeModel")
local ringInst = child("TrapdoorRing")
local propsInst = child("EventProps")
local fountainRef = child("FountainModel")
local extraRef = sys:FindFirstChild("FountainExtra")
local elfRef = sys:WaitForChild("EventNPC", 10) -- optional: event NPC (MerryTheElf) that comes with the tree
local tree: Model? = if treeInst and treeInst:IsA("Model") then treeInst else nil
local ring: Model? = if ringInst and ringInst:IsA("Model") then ringInst else nil

local function resolvePV(inst: Instance?): PVInstance?
	if inst == nil then
		return nil
	end
	if inst:IsA("ObjectValue") then
		local v = inst.Value
		return if v and v:IsA("PVInstance") then v else nil
	end
	return if inst:IsA("PVInstance") then inst else nil
end

local function folderOf(rootName: string): Instance?
	local r = ReplicatedStorage:FindFirstChild(rootName)
	local f = r and r:FindFirstChild("PlazaTransition")
	if not f then
		warn("[PlazaTransform] ReplicatedStorage." .. rootName .. ".PlazaTransition missing - no " .. rootName)
	end
	return f
end
local vfxFolder = folderOf("VFX")
local sfxFolder = folderOf("SFX")

local fxRoot = Instance.new("Folder")
fxRoot.Name = "PlazaTransitionFX_Local"
fxRoot.Parent = workspace

-- ============================================================ cached state (never re-derived from live CFrames)
local function pivotAttr(inst: Instance, attr: string, fallback: CFrame): CFrame
	local v = inst:GetAttribute(attr)
	return if typeof(v) == "CFrame" then v else fallback
end

local treeHome = if tree then pivotAttr(tree, "HomePivot", CHome) else CHome
local treeScale = if tree then tree:GetScale() else 1
local ringHome = if ring then pivotAttr(ring, "HomePivot", CHome) else CHome

type Seg = { part: BasePart, rel: CFrame, dir: Vector3, isCenter: boolean }
local segs: { Seg } = {}
local pit: BasePart? = nil
if ring then
	local piv = ring:GetPivot()
	for _, p in ring:GetChildren() do
		if p:IsA("BasePart") and p ~= ring.PrimaryPart then
			if p.Name == "Trapdoor_Pit" then
				pit = p
			else
				local rel = piv:ToObjectSpace(p.CFrame)
				local flat = Vector3.new(rel.Position.X, 0, rel.Position.Z)
				table.insert(segs, {
					part = p,
					rel = rel,
					dir = if flat.Magnitude > 0.05 then flat.Unit else Vector3.zero,
					isCenter = p.Name == "Trapdoor_Center",
				})
			end
		end
	end
end

type Item = { model: Model, home: CFrame, scale: number, group: string }
local items: { [string]: { Item } } = { SnowPiles = {}, BenchGarlands = {}, Gifts = {} }
if propsInst then
	for group, list in items do
		local g = propsInst:FindFirstChild(group)
		if g then
			local kids = g:GetChildren()
			table.sort(kids, function(a, b)
				return a.Name < b.Name
			end)
			for _, m in kids do
				if m:IsA("Model") then
					table.insert(list, { model = m, home = pivotAttr(m, "HomePivot", m:GetPivot()), scale = m:GetScale(), group = group })
				end
			end
		else
			warn("[PlazaTransform] EventProps." .. group .. " missing")
		end
	end
end
local POP_ORDER = { "SnowPiles", "BenchGarlands", "Gifts" }

-- ============================================================ event NPC (MerryTheElf)
-- Shown only in Christmas mode. Its home is the HomePivot attribute; the server parks it HIDE studs down.
-- Idle: the CharacterMesh bobs/sways relative to RootPart (RootPart itself is never moved locally,
-- so server moves replicate normally).
local ELF_POP_AT = 5.5
local elfBusy = false -- true while a pop tween owns the model scale/pivot
local function elfNow(): Model?
	if not elfRef or not elfRef:IsA("ObjectValue") then
		return nil
	end
	local v = elfRef.Value
	return if v and v:IsA("Model") then v else nil
end
local function elfHome(m: Model): CFrame
	return pivotAttr(m, "HomePivot", m:GetPivot())
end
local function placeElf(shown: boolean, s: number)
	local m = elfNow()
	if not m then
		return
	end
	m:ScaleTo(math.max(s, PROP_MIN))
	local h = elfHome(m)
	m:PivotTo(if shown then h else h + HIDE)
end

-- tree lights
type Bulb = { part: BasePart, on: Color3, off: Color3 }
local bulbs: { Bulb } = {}
local treeLights: { Light } = {}
local star: BasePart? = nil
local BULB_COLOURS: { [string]: Color3 } = {
	LightBulb_Warm = Color3.fromRGB(255, 196, 96),
	LightBulb_Red = Color3.fromRGB(255, 64, 64),
	LightBulb_Green = Color3.fromRGB(86, 255, 120),
	LightBulb_Blue = Color3.fromRGB(90, 150, 255),
}
if tree then
	local s = tree:FindFirstChild("StarTopper")
	if s and s:IsA("BasePart") then
		star = s
		table.insert(bulbs, { part = s, on = Color3.fromRGB(255, 205, 70), off = Color3.fromRGB(214, 170, 70) })
	else
		warn("[PlazaTransform] ChristmasTreeModel.StarTopper missing")
	end
	local lf = tree:FindFirstChild("Lights")
	if lf then
		for _, p in lf:GetChildren() do
			if p:IsA("BasePart") then
				local on = BULB_COLOURS[p.Name] or Color3.fromRGB(255, 220, 150)
				table.insert(bulbs, { part = p, on = on, off = on:Lerp(Color3.fromRGB(120, 120, 120), 0.55) })
			end
		end
	else
		warn("[PlazaTransform] ChristmasTreeModel.Lights missing")
	end
	for _, d in tree:GetDescendants() do
		if d:IsA("Light") then
			table.insert(treeLights, d)
		end
	end
end
-- star offset from the tree pivot (tree is at scale 1 here, wherever the server parked it)
local starRel: CFrame? = if tree and star then tree:GetPivot():ToObjectSpace(star.CFrame) else nil

-- fountain water (emitters / beams that were on in the editor)
local function fountainNow(): PVInstance?
	return resolvePV(fountainRef)
end
local function extraNow(): PVInstance?
	return resolvePV(extraRef)
end
local water: { ParticleEmitter | Beam } = {}
do
	local f = fountainNow()
	if f then
		for _, d in f:GetDescendants() do
			if (d:IsA("ParticleEmitter") or d:IsA("Beam")) and d.Enabled then
				table.insert(water, d)
			end
		end
	end
end
local function fountainHome(inst: PVInstance?): CFrame?
	if not inst then
		return nil
	end
	local v = inst:GetAttribute("PlazaHomePivot")
	return if typeof(v) == "CFrame" then v else nil
end

-- ============================================================ animation core
local gen = 0
local live: { RBXScriptConnection } = {}

local function stopAll(keepFx: boolean?)
	gen += 1
	for _, c in live do
		c:Disconnect()
	end
	table.clear(live)
	if not keepFx then
		fxRoot:ClearAllChildren()
	end
end

local function at(t0: number, fn: () -> ())
	local my = gen
	task.delay(t0, function()
		if my == gen then
			fn()
		end
	end)
end

-- run step(alpha 0..1) every RenderStepped for dur seconds, starting at t0
local function tween(t0: number, dur: number, step: (number) -> (), done: (() -> ())?)
	local my = gen
	task.delay(t0, function()
		if my ~= gen then
			return
		end
		local start = os.clock()
		local conn: RBXScriptConnection
		conn = RunService.RenderStepped:Connect(function()
			if my ~= gen then
				conn:Disconnect()
				return
			end
			local a = math.clamp((os.clock() - start) / dur, 0, 1)
			step(a)
			if a >= 1 then
				conn:Disconnect()
				local i = table.find(live, conn)
				if i then
					table.remove(live, i)
				end
				if done then
					done()
				end
			end
		end)
		table.insert(live, conn)
	end)
end

local function ease(a: number, style: Enum.EasingStyle, dir: Enum.EasingDirection): number
	return TweenService:GetValue(a, style, dir)
end
local Q, BK = Enum.EasingStyle.Quad, Enum.EasingStyle.Back
local IN, OUT, INOUT = Enum.EasingDirection.In, Enum.EasingDirection.Out, Enum.EasingDirection.InOut

-- ============================================================ FX helpers
local function fxPart(pos: Vector3, life: number): Part
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Transparency = 1
	p.Size = Vector3.new(1, 1, 1)
	p.CFrame = CFrame.new(pos)
	p.Parent = fxRoot
	Debris:AddItem(p, life)
	return p
end

local function burst(name: string, pos: Vector3, count: number, life: number?)
	local tpl = vfxFolder and vfxFolder:FindFirstChild(name)
	if not (tpl and tpl:IsA("ParticleEmitter")) then
		return
	end
	if game:GetService("Players").LocalPlayer:GetAttribute("SettingLowDetail") == true then
		count = math.max(1, math.floor(count * 0.3)) -- battery saver
	end
	local p = fxPart(pos, life or 4)
	local e = tpl:Clone()
	e.Parent = p
	e:Emit(count)
end

local function sound(name: string, pos: Vector3, pitch: number?, volume: number?)
	local tpl = sfxFolder and sfxFolder:FindFirstChild(name)
	if not (tpl and tpl:IsA("Sound")) or tpl.SoundId == "" then
		return
	end
	local p = fxPart(pos, 8)
	local s = tpl:Clone()
	s.PlaybackSpeed = pitch or s.PlaybackSpeed
	if volume then
		s.Volume = volume
	end
	s.RollOffMaxDistance = 220
	s.Parent = p
	s:Play()
end

local GOLD = Color3.fromRGB(255, 205, 90)

local function groundRing(t0: number)
	at(t0, function()
		for k = 0, 1 do
			local disc = Instance.new("Part")
			disc.Shape = Enum.PartType.Cylinder
			disc.Material = Enum.Material.Neon
			disc.Color = GOLD
			disc.Anchored = true
			disc.CanCollide = false
			disc.CanQuery = false
			disc.CanTouch = false
			disc.CastShadow = false
			disc.Transparency = 0.25
			disc.CFrame = CFrame.new(C + Vector3.new(0, 0.08 + k * 0.02, 0)) * CFrame.Angles(0, 0, math.pi / 2)
			disc.Size = Vector3.new(0.06, 4, 4)
			disc.Parent = fxRoot
			Debris:AddItem(disc, 2.2)
			tween(k * 0.35, 1.3, function(a)
				local d = 4 + 17 * ease(a, Q, OUT)
				disc.Size = Vector3.new(0.06, d, d)
				disc.Transparency = 0.25 + 0.75 * a
			end)
		end
	end)
end

-- three sparkle emitters spiralling up around the centre
local function vortex(t0: number, dur: number, rate: number)
	at(t0, function()
		local tpl = vfxFolder and vfxFolder:FindFirstChild("GoldenVortex")
		if not (tpl and tpl:IsA("ParticleEmitter")) then
			return
		end
		local p = fxPart(C, dur + 2.5)
		local atts: { Attachment } = {}
		local ems: { ParticleEmitter } = {}
		for k = 1, 3 do
			local a = Instance.new("Attachment")
			a.Parent = p
			local e = tpl:Clone()
			e.Rate = rate
			e.Enabled = true
			e.Parent = a
			table.insert(atts, a)
			table.insert(ems, e)
		end
		local light = Instance.new("PointLight")
		light.Color = GOLD
		light.Range = 22
		light.Brightness = 0
		light.Parent = p
		tween(0, dur, function(a)
			local t = a * dur
			for k, att in atts do
				local u = (t / 1.3 + k / 3) % 1
				local ang = t * 5 + k * (2 * math.pi / 3)
				local r = 7.5 - 4.5 * u
				att.Position = Vector3.new(math.cos(ang) * r, 1 + 26 * u, math.sin(ang) * r)
			end
			light.Brightness = 3 * math.sin(math.pi * a)
		end, function()
			for _, e in ems do
				e.Enabled = false
			end
		end)
	end)
end

-- ============================================================ state setters
local function setWater(on: boolean)
	for _, w in water do
		if w.Parent then
			w.Enabled = on
		end
	end
end

local function setLights(on: boolean)
	for _, b in bulbs do
		b.part.Material = if on then Enum.Material.Neon else Enum.Material.SmoothPlastic
		b.part.Color = if on then b.on else b.off
	end
	local saver = game:GetService("Players").LocalPlayer:GetAttribute("SettingLowDetail") == true
	for _, l in treeLights do
		-- battery saver (PerformanceModeClient) keeps lights off; remember the wanted state for later
		l:SetAttribute("PerfOrigEnabled", if saver then on else nil)
		l.Enabled = on and not saver
	end
end

local function placeFountain(dy: number)
	local f = fountainNow()
	local h = fountainHome(f)
	if f and h then
		f:PivotTo(h + Vector3.new(0, dy, 0))
	end
	local e = extraNow()
	local he = fountainHome(e)
	if e and he then
		e:PivotTo(he + Vector3.new(0, dy, 0))
	end
end

local function placeTree(dy: number, s: number, rot: number)
	if not tree then
		return
	end
	tree:ScaleTo(treeScale * math.max(s, 0.01))
	tree:PivotTo(treeHome * CFrame.new(0, dy, 0) * CFrame.Angles(0, rot, 0))
end

local function parkTree()
	if tree then
		tree:ScaleTo(treeScale)
		tree:PivotTo(treeHome + HIDE)
	end
end

-- open: 0 closed .. 1 open (may overshoot with Back); lift: 0 below paving .. 1 flush
local function setRing(open: number, lift: number, pitOn: boolean)
	if not ring then
		return
	end
	local piv = ringHome
	for _, s in segs do
		local base = piv * s.rel
		local y = (lift - 1) * SEG_DROP
		if s.isCenter then
			s.part.CFrame = base + Vector3.new(0, y - math.clamp(open, 0, 1) * 2.5, 0)
		else
			local hinge = C + s.dir * RING_OUTER
			hinge = Vector3.new(hinge.X, piv.Position.Y, hinge.Z)
			local axis = Vector3.yAxis:Cross(s.dir)
			local rot = CFrame.new(hinge) * CFrame.fromAxisAngle(axis, SEG_OPEN * open) * CFrame.new(-hinge)
			s.part.CFrame = (rot * base) + s.dir * (0.8 * open) + Vector3.new(0, y, 0)
		end
	end
	if pit then
		pit.LocalTransparencyModifier = if pitOn then 0 else 1
	end
end

local pitRel: CFrame? = if ring and pit then ring:GetPivot():ToObjectSpace(pit.CFrame) else nil
local function placePit()
	if pit and pitRel then
		pit.CFrame = ringHome * pitRel
	end
end

local function parkRing()
	if ring then
		ring:PivotTo(ringHome + HIDE)
	end
end

local function showRing(open: number, lift: number, pitOn: boolean)
	if not ring then
		return
	end
	placePit()
	setRing(open, lift, pitOn)
end

local function placeItem(it: Item, shown: boolean, s: number)
	it.model:ScaleTo(it.scale * math.max(s, PROP_MIN))
	it.model:PivotTo(if shown then it.home else it.home + HIDE)
end

local function eachItemInOrder(fn: (Item, number) -> ())
	local i = 0
	for _, g in POP_ORDER do
		for _, it in items[g] do
			fn(it, i)
			i += 1
		end
	end
end

-- ============================================================ snaps (late join / fallback)
local function snapNormal(keepFx: boolean?)
	stopAll(keepFx)
	placeFountain(0)
	setWater(true)
	parkTree()
	setLights(false)
	parkRing()
	eachItemInOrder(function(it)
		placeItem(it, false, 1)
	end)
	elfBusy = false
	placeElf(false, 1)
end

local function snapChristmas(keepFx: boolean?)
	stopAll(keepFx)
	placeFountain(HIDE.Y)
	setWater(false)
	placeTree(0, 1, 0)
	setLights(true)
	if ring then
		ring:PivotTo(ringHome)
		showRing(0, 1, false)
	end
	eachItemInOrder(function(it)
		placeItem(it, true, 1)
	end)
	elfBusy = false
	placeElf(true, 1)
end

-- ============================================================ forward: fountain -> tree
local function playForward()
	snapNormal() -- clean start, bumps the generation
	local starPos = if starRel then (treeHome * starRel).Position else C + Vector3.new(0, 30, 0)

	-- trapdoor waits flush below the paving, pit hidden
	if ring then
		ring:PivotTo(ringHome)
		showRing(0, 0, false)
	end

	-- Stage 1 (0.0 - 1.8): fountain retracts
	setWater(false)
	burst("WaterSplash", C + Vector3.new(0, 7, 0), 90)
	burst("WaterSplash", C + Vector3.new(0, 2, 0), 60)
	sound("StoneRumble", C)
	tween(0, 1.8, function(a)
		placeFountain(-FOUNTAIN_SINK * ease(a, Q, IN))
	end, function()
		placeFountain(HIDE.Y)
	end)

	-- Stage 2 (1.4 - 2.6): trapdoor opens, golden ring + vortex
	at(1.0, function()
		showRing(0, 0, true)
	end)
	at(1.4, function()
		sound("MagicChime", C)
	end)
	groundRing(1.4)
	vortex(1.4, 3.0, 70)
	tween(1.4, 1.2, function(a)
		local lift = math.clamp(a / 0.25, 0, 1)
		local open = ease(math.clamp((a - 0.15) / 0.85, 0, 1), BK, OUT)
		setRing(open, lift, true)
	end)

	-- Stage 3 (2.2 - 4.4): tree ascends, spins 360, grows 0.25 -> 1
	at(2.2, function()
		placeTree(-TREE_SINK, TREE_MIN, 0)
		sound("TreeWhoosh", C + Vector3.new(0, 8, 0))
	end)
	tween(2.2, 2.2, function(a)
		local e = ease(a, BK, OUT)
		placeTree(-TREE_SINK * (1 - e), TREE_MIN + (1 - TREE_MIN) * e, 2 * math.pi * e)
	end, function()
		placeTree(0, 1, 0)
	end)
	tween(3.8, 0.6, function(a)
		setRing(1 - ease(a, Q, INOUT), 1, true)
	end, function()
		setRing(0, 1, false)
	end)

	-- Stage 4 (4.4 - 5.8+): star burst, lights on, staggered prop pop-in
	at(4.4, function()
		setLights(true)
		burst("StarBurst", starPos, 130, 4)
		burst("PopSparkle", starPos, 40, 3)
		sound("FestiveBell", starPos)
	end)
	eachItemInOrder(function(it, i)
		local t0 = 4.5 + i * 0.06
		at(t0, function()
			placeItem(it, true, PROP_MIN)
			burst("PopSparkle", it.home.Position + Vector3.new(0, 1.2, 0), 14, 2)
			if i % 2 == 0 then
				sound("PopSfx", it.home.Position, 0.9 + (i % 5) * 0.1)
			end
		end)
		tween(t0, 0.45, function(a)
			it.model:ScaleTo(it.scale * math.max(PROP_MIN + (1 - PROP_MIN) * ease(a, BK, OUT), PROP_MIN))
			it.model:PivotTo(it.home)
		end)
	end)
	-- event NPC pops in last, next to the tree
	at(ELF_POP_AT, function()
		local m = elfNow()
		if not m then
			return
		end
		elfBusy = true
		placeElf(true, PROP_MIN)
		local p = elfHome(m).Position
		burst("PopSparkle", p + Vector3.new(0, 1.5, 0), 40, 3)
		burst("StarBurst", p + Vector3.new(0, 2.5, 0), 30, 3)
		sound("FestiveBell", p, 1.25, 0.5)
	end)
	tween(ELF_POP_AT, 0.55, function(a)
		local m = elfNow()
		if m then
			m:ScaleTo(math.max(PROP_MIN + (1 - PROP_MIN) * ease(a, BK, OUT), PROP_MIN))
			m:PivotTo(elfHome(m))
		end
	end, function()
		placeElf(true, 1)
		elfBusy = false
	end)
	local total = 4.5 + 26 * 0.06 + 0.6
	at(math.max(total, 6.8), function()
		snapChristmas(true)
	end) -- authoritative end pose
end

-- ============================================================ reverse: tree -> fountain
local function playReverse()
	snapChristmas()

	-- Stage 1 (0.0 - 1.2): props pop out, lights off, event NPC poofs away first
	setLights(false)
	do
		local m = elfNow()
		if m then
			elfBusy = true
			burst("PopSparkle", elfHome(m).Position + Vector3.new(0, 1.5, 0), 30, 2)
		end
	end
	tween(0, 0.35, function(a)
		local m = elfNow()
		if m then
			m:ScaleTo(math.max(1 - (1 - PROP_MIN) * ease(a, BK, IN), PROP_MIN))
			m:PivotTo(elfHome(m))
		end
	end, function()
		placeElf(false, 1)
		elfBusy = false
	end)
	eachItemInOrder(function(it, i)
		local t0 = i * 0.04
		tween(t0, 0.3, function(a)
			it.model:ScaleTo(it.scale * math.max(1 - (1 - PROP_MIN) * ease(a, BK, IN), PROP_MIN))
			it.model:PivotTo(it.home)
		end, function()
			placeItem(it, false, 1)
		end)
		if i % 3 == 0 then
			at(t0 + 0.25, function()
				burst("PopSparkle", it.home.Position + Vector3.new(0, 1, 0), 8, 2)
			end)
		end
	end)

	-- Stage 2 (1.0 - 3.0): trapdoor opens, subtle vortex, tree spins down and shrinks
	at(1.0, function()
		sound("MagicChime", C, 0.85)
	end)
	tween(1.0, 0.5, function(a)
		setRing(ease(a, BK, OUT), 1, true)
	end)
	vortex(1.0, 2.0, 35)
	tween(1.0, 2.0, function(a)
		local e = ease(a, Q, IN)
		placeTree(-TREE_SINK * e, 1 - (1 - TREE_MIN) * e, -2 * math.pi * e)
	end, function()
		parkTree()
	end)
	at(1.2, function()
		sound("TreeWhoosh", C + Vector3.new(0, 8, 0), 0.8)
	end)

	-- Stage 3 (2.8 - 5.0): fountain rises, trapdoor closes and drops, water back on
	at(2.8, function()
		placeFountain(-FOUNTAIN_SINK)
		sound("StoneRumble", C)
	end)
	tween(2.8, 2.2, function(a)
		placeFountain(-FOUNTAIN_SINK * (1 - ease(a, BK, OUT)))
	end, function()
		placeFountain(0)
	end)
	tween(3.6, 0.6, function(a)
		setRing(1 - ease(a, Q, INOUT), 1, a < 0.7)
	end)
	tween(4.2, 0.5, function(a)
		setRing(0, 1 - a, false)
	end, function()
		parkRing()
	end)
	at(5.0, function()
		setWater(true)
		burst("WaterSplash", C + Vector3.new(0, 8, 0), 100)
		sound("FestiveBell", C + Vector3.new(0, 6, 0), 1.1, 0.4)
	end)
	at(5.6, function()
		snapNormal(true)
	end)
end

-- ============================================================ event NPC idle (procedural: no rig on this mesh NPC)
do
	type ElfPose = { model: Model, root: BasePart, body: Model?, bodyRel: CFrame?, hat: BasePart?, hatRel: CFrame? }
	local pose: ElfPose? = nil
	local function buildPose(): ElfPose?
		local m = elfNow()
		local root = m and m.PrimaryPart
		if not (m and root) then
			return nil
		end
		if math.abs(m:GetScale() - 1) > 1e-3 then
			return nil
		end
		local body = m:FindFirstChild("CharacterMesh")
		local b: Model? = if body and body:IsA("Model") then body else nil
		local hat = b and b:FindFirstChild("Elf_Hat")
		local h: BasePart? = if hat and hat:IsA("BasePart") then hat else nil
		return {
			model = m,
			root = root,
			body = b,
			bodyRel = if b then root.CFrame:ToObjectSpace(b:GetPivot()) else nil,
			hat = h,
			hatRel = if b and h then b:GetPivot():ToObjectSpace(h.CFrame) else nil,
		}
	end
	local t0 = os.clock()
	RunService.RenderStepped:Connect(function()
		if elfBusy then
			return
		end
		if not pose or pose.model ~= elfNow() or not pose.root.Parent then
			pose = buildPose()
			if not pose then
				return
			end
		end
		local ps = pose :: ElfPose
		if not (ps.body and ps.bodyRel) or math.abs(ps.model:GetScale() - 1) > 1e-3 then
			return
		end
		local home = elfHome(ps.model)
		if (ps.root.Position - home.Position).Magnitude > 2 then
			return -- parked underground
		end
		local t = os.clock() - t0
		local bob = math.abs(math.sin(t * 2.2)) * 0.18 -- little hop-bob
		local sway = math.sin(t * 1.1) * math.rad(6) -- look around
		local tilt = math.sin(t * 2.2) * math.rad(3) -- side-to-side rock
		local bodyCf = ps.root.CFrame * ps.bodyRel * CFrame.new(0, bob, 0) * CFrame.Angles(0, sway, tilt)
		ps.body:PivotTo(bodyCf)
		if ps.hat and ps.hatRel then
			-- floppy hat lags behind
			ps.hat.CFrame = bodyCf * ps.hatRel * CFrame.Angles(0, 0, math.sin(t * 2.2 - 0.6) * math.rad(7))
		end
	end)
end

-- ============================================================ wiring
local lastPlayed: boolean? = nil

local function onTransform(isChristmas: boolean)
	lastPlayed = isChristmas
	if isChristmas then
		playForward()
	else
		playReverse()
	end
end

local events = ReplicatedStorage:WaitForChild("Events", 30)
local remote = events and events:WaitForChild("PlazaTransformEvent", 30)
if remote and remote:IsA("RemoteEvent") then
	remote.OnClientEvent:Connect(function(isChristmas: any)
		onTransform(isChristmas == true)
	end)
else
	warn("[PlazaTransform] ReplicatedStorage.Events.PlazaTransformEvent missing - snapping only")
end

-- late join: snap without animation
local initial = workspace:GetAttribute("PlazaChristmasMode") == true
lastPlayed = initial
if initial then
	snapChristmas()
else
	snapNormal()
end

-- fallback: if the attribute changes but no remote arrives (e.g. it fired while we were loading), snap
workspace:GetAttributeChangedSignal("PlazaChristmasMode"):Connect(function()
	local want = workspace:GetAttribute("PlazaChristmasMode") == true
	task.delay(1.5, function()
		if lastPlayed ~= want and (workspace:GetAttribute("PlazaChristmasMode") == true) == want then
			lastPlayed = want
			if want then
				snapChristmas()
			else
				snapNormal()
			end
		end
	end)
end)
