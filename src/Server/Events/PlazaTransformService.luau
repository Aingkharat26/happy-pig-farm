--!strict
--[[
	PlazaTransformService (ModuleScript, child of ServerScriptService.PlazaTransformServer)

	Server authority for the plaza centrepiece: Fountain (normal) <-> Christmas Tree (event).
	The server never animates. It:
	  1. keeps the authoritative state in Workspace attributes
	       PlazaChristmasMode   : boolean  (late joiners snap to this)
	       PlazaTransitioning   : boolean  (debounce, true while clients play the ~6 s transition)
	       PlazaTransitionStartedAt : number (server time of the last transition start)
	  2. pushes players standing within PUSH_INNER studs of CenterPoint out to PUSH_OUTER studs,
	  3. turns collisions off during the transition and back on for the active centrepiece/props after,
	  4. fires ReplicatedStorage.Events.PlazaTransformEvent:FireAllClients(isChristmas),
	  5. after the transition, moves the models to their final layout (hidden models are parked
	     HIDE_DEPTH studs underground) so streaming / late joiners always match what clients show.

	Hierarchy (missing pieces only warn):
	  Workspace.PlazaEventSystem
	    CenterPoint            Part at the plaza ground centre
	    FountainModel          Model, or ObjectValue -> the existing fountain model
	    FountainExtra          (optional) ObjectValue -> extra decor that moves with the fountain
	    ChristmasTreeModel     Model, PrimaryPart at bottom centre, attribute HomePivot
	    TrapdoorRing           Model, attribute HomePivot
	    EventProps/{Gifts, SnowPiles, BenchGarlands}/<item Model with attribute HomePivot>
    EventNPC               (optional) ObjectValue -> event NPC model (MerryTheElf) shown only in Christmas
                           mode; attribute HomePivot on the NPC; its ProximityPrompts/BillboardGuis follow the state
	  Parts with attribute PlazaCollide = true collide while their group is active.

	API:
	  Service.Init()                              -- once, from the bootstrap script
	  Service.SetPlazaState(isChristmas) -> boolean  -- true if a transition was started or queued
	  Service.GetState() -> boolean
	  Service.IsTransitioning() -> boolean
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local PUSH_INNER = 14
local PUSH_OUTER = 16
local PUSH_TIME = 0.35
local HIDE_DEPTH = 80
local FORWARD_TIME = 5.8 + 0.9 -- forward anim incl. staggered prop pop-in tail
local REVERSE_TIME = 5.0
local FINALIZE_PAD = 0.4

local Service = {}

type Refs = {
	sys: Instance?,
	center: BasePart?,
	fountain: PVInstance?,
	extra: PVInstance?,
	tree: Model?,
	ring: Model?,
	props: Instance?,
	elf: PVInstance?,
	remote: RemoteEvent?,
}

local refs: Refs = {}
local initialised = false
local busy = false
local desired: boolean? = nil
local fountainParts: { BasePart } = {}

local function warnMissing(what: string)
	warn("[PlazaTransform] missing " .. what .. " - that part of the plaza transformation is skipped")
end

local function resolvePV(inst: Instance?): PVInstance?
	if inst == nil then
		return nil
	end
	if inst:IsA("ObjectValue") then
		local v = inst.Value
		if v and v:IsA("PVInstance") then
			return v
		end
		return nil
	end
	if inst:IsA("PVInstance") then
		return inst
	end
	return nil
end

local function homeOf(inst: PVInstance, attr: string): CFrame
	local v = inst:GetAttribute(attr)
	if typeof(v) == "CFrame" then
		return v
	end
	local cf = inst:GetPivot()
	inst:SetAttribute(attr, cf)
	return cf
end

local function eachItem(fn: (Model) -> ())
	local props = refs.props
	if not props then
		return
	end
	for _, d in props:GetDescendants() do
		if d:IsA("Model") and typeof(d:GetAttribute("HomePivot")) == "CFrame" then
			fn(d)
		end
	end
end

local function eachEventPart(fn: (BasePart) -> ())
	for _, root in { refs.tree :: Instance?, refs.ring :: Instance?, refs.props } do
		if root then
			for _, d in root:GetDescendants() do
				if d:IsA("BasePart") then
					fn(d)
				end
			end
		end
	end
end

local function resolveRefs()
	local sys = workspace:FindFirstChild("PlazaEventSystem")
	refs.sys = sys
	if not sys then
		warnMissing("Workspace.PlazaEventSystem")
		return
	end
	local c = sys:FindFirstChild("CenterPoint")
	refs.center = if c and c:IsA("BasePart") then c else nil
	if not refs.center then
		warnMissing("PlazaEventSystem.CenterPoint")
	end
	refs.fountain = resolvePV(sys:FindFirstChild("FountainModel"))
	if not refs.fountain then
		warnMissing("PlazaEventSystem.FountainModel")
	end
	refs.extra = resolvePV(sys:FindFirstChild("FountainExtra"))
	local t = sys:FindFirstChild("ChristmasTreeModel")
	refs.tree = if t and t:IsA("Model") then t else nil
	if not refs.tree then
		warnMissing("PlazaEventSystem.ChristmasTreeModel")
	end
	local r = sys:FindFirstChild("TrapdoorRing")
	refs.ring = if r and r:IsA("Model") then r else nil
	if not refs.ring then
		warnMissing("PlazaEventSystem.TrapdoorRing")
	end
	refs.props = sys:FindFirstChild("EventProps")
	if not refs.props then
		warnMissing("PlazaEventSystem.EventProps")
	end
	refs.elf = resolvePV(sys:FindFirstChild("EventNPC"))
	local events = ReplicatedStorage:FindFirstChild("Events")
	local remote = events and events:FindFirstChild("PlazaTransformEvent")
	refs.remote = if remote and remote:IsA("RemoteEvent") then remote else nil
	if not refs.remote then
		warnMissing("ReplicatedStorage.Events.PlazaTransformEvent (clients will only snap, no animation)")
	end
	local vfx = ReplicatedStorage:FindFirstChild("VFX")
	if not (vfx and vfx:FindFirstChild("PlazaTransition")) then
		warnMissing("ReplicatedStorage.VFX.PlazaTransition")
	end
	local sfx = ReplicatedStorage:FindFirstChild("SFX")
	if not (sfx and sfx:FindFirstChild("PlazaTransition")) then
		warnMissing("ReplicatedStorage.SFX.PlazaTransition")
	end
end

-- Event NPC shop prompt + name tag follow the plaza state (off while hidden or transitioning).
local function setElfInteractive(on: boolean)
	local elf = refs.elf
	if not elf then
		return
	end
	for _, d in elf:GetDescendants() do
		if d:IsA("ProximityPrompt") or d:IsA("BillboardGui") then
			d.Enabled = on
		end
	end
end

-- Final, authoritative layout. Hidden groups are parked HIDE_DEPTH studs underground.
local function applyLayout(isChristmas: boolean)
	local down = Vector3.new(0, -HIDE_DEPTH, 0)
	local elf = refs.elf
	if elf then
		local home = homeOf(elf, "HomePivot")
		if elf:IsA("Model") then
			elf:ScaleTo(1)
		end
		elf:PivotTo(if isChristmas then home else home + down)
		setElfInteractive(isChristmas)
	end
	local f = refs.fountain
	if f then
		local home = homeOf(f, "PlazaHomePivot")
		f:PivotTo(if isChristmas then home + down else home)
	end
	local e = refs.extra
	if e then
		local home = homeOf(e, "PlazaHomePivot")
		e:PivotTo(if isChristmas then home + down else home)
	end
	for _, m in { refs.tree, refs.ring } do
		if m then
			local home = homeOf(m, "HomePivot")
			m:PivotTo(if isChristmas then home else home + down)
		end
	end
	eachItem(function(m: Model)
		local home = m:GetAttribute("HomePivot") :: CFrame
		m:PivotTo(if isChristmas then home else home + down)
	end)
end

local function applyCollisions(isChristmas: boolean, transitioning: boolean)
	eachEventPart(function(p: BasePart)
		local solid = p:GetAttribute("PlazaCollide") == true
		p.CanCollide = isChristmas and solid and not transitioning
		p.CanQuery = isChristmas and not transitioning
		p.CanTouch = false
	end)
	for _, p in fountainParts do
		local orig = p:GetAttribute("PlazaOrigCollide") == true
		p.CanCollide = orig and not isChristmas and not transitioning
		p.CanQuery = (p:GetAttribute("PlazaOrigQuery") ~= false) and not isChristmas
	end
end

local function isFree(pos: Vector3, ignore: { Instance }): boolean
	local op = OverlapParams.new()
	op.FilterType = Enum.RaycastFilterType.Exclude
	op.FilterDescendantsInstances = ignore
	op.RespectCanCollide = true
	local hits = workspace:GetPartBoundsInBox(CFrame.new(pos), Vector3.new(2.5, 4.5, 2.5), op)
	return #hits == 0
end

-- Push every character within PUSH_INNER studs (flat distance) of the centre out to PUSH_OUTER studs,
-- keeping its height. Moves are smoothed over PUSH_TIME seconds.
local function pushPlayers()
	local center = refs.center
	if not center then
		return
	end
	local c = center.Position
	type Move = { model: Model, from: CFrame, to: CFrame }
	local moves: { Move } = {}
	local ignore: { Instance } = {}
	for _, plr in Players:GetPlayers() do
		if plr.Character then
			table.insert(ignore, plr.Character)
		end
	end
	for _, root in { refs.tree :: Instance?, refs.ring :: Instance?, refs.props, refs.fountain :: Instance?, refs.extra :: Instance?, refs.elf :: Instance? } do
		if root then
			table.insert(ignore, root)
		end
	end
	for _, plr in Players:GetPlayers() do
		local char = plr.Character
		local hrp = char and char:FindFirstChild("HumanoidRootPart")
		if char and hrp and hrp:IsA("BasePart") then
			local off = hrp.Position - c
			local flat = Vector3.new(off.X, 0, off.Z)
			if flat.Magnitude < PUSH_INNER and math.abs(off.Y) < 40 then
				local base = if flat.Magnitude > 0.05 then flat.Unit else Vector3.new(0, 0, 1)
				local target: Vector3? = nil
				for _, deg in { 0, 20, -20, 40, -40, 60, -60, 90, -90, 135, -135, 180 } do
					local dir = CFrame.Angles(0, math.rad(deg), 0):VectorToWorldSpace(base)
					local p = Vector3.new(c.X + dir.X * PUSH_OUTER, hrp.Position.Y, c.Z + dir.Z * PUSH_OUTER)
					if isFree(p, ignore) then
						target = p
						break
					end
				end
				local to = target or Vector3.new(c.X + base.X * PUSH_OUTER, hrp.Position.Y, c.Z + base.Z * PUSH_OUTER)
				local from = char:GetPivot()
				table.insert(moves, { model = char, from = from, to = CFrame.new(to + (from.Position - hrp.Position)) * from.Rotation })
			end
		end
	end
	if #moves == 0 then
		return
	end
	local t0 = os.clock()
	while true do
		local a = math.clamp((os.clock() - t0) / PUSH_TIME, 0, 1)
		local e = 1 - (1 - a) * (1 - a) -- Quad out
		for _, m in moves do
			if m.model.Parent then
				m.model:PivotTo(m.from:Lerp(m.to, e))
				local hrp = m.model:FindFirstChild("HumanoidRootPart")
				if hrp and hrp:IsA("BasePart") then
					hrp.AssemblyLinearVelocity = Vector3.zero
				end
			end
		end
		if a >= 1 then
			break
		end
		RunService.Heartbeat:Wait()
	end
end

local function transition(target: boolean)
	busy = true
	workspace:SetAttribute("PlazaTransitioning", true)
	setElfInteractive(false)
	applyCollisions(not target, true)
	pushPlayers()
	workspace:SetAttribute("PlazaChristmasMode", target)
	workspace:SetAttribute("PlazaTransitionStartedAt", workspace:GetServerTimeNow())
	if refs.remote then
		refs.remote:FireAllClients(target)
	end
	task.wait((if target then FORWARD_TIME else REVERSE_TIME) + FINALIZE_PAD)
	applyLayout(target)
	pushPlayers() -- anyone who walked in during the animation
	applyCollisions(target, false)
	workspace:SetAttribute("PlazaTransitioning", false)
	busy = false
end

local function pump()
	while desired ~= nil and desired ~= Service.GetState() do
		local target = desired :: boolean
		local ok, err = pcall(transition, target)
		if not ok then
			warn("[PlazaTransform] transition failed: " .. tostring(err))
			busy = false
			workspace:SetAttribute("PlazaTransitioning", false)
			break
		end
	end
	desired = nil
end

function Service.GetState(): boolean
	return workspace:GetAttribute("PlazaChristmasMode") == true
end

function Service.IsTransitioning(): boolean
	return busy
end

-- Request a state. Returns true if a transition was started or queued (the latest request wins
-- and runs right after the current one), false if the plaza is already in that state.
function Service.SetPlazaState(isChristmas: boolean): boolean
	if not initialised then
		Service.Init()
	end
	if busy then
		desired = isChristmas
		return true
	end
	if Service.GetState() == isChristmas then
		return false
	end
	desired = isChristmas
	task.spawn(pump)
	return true
end

function Service.Init()
	if initialised then
		return
	end
	initialised = true
	resolveRefs()
	local f = refs.fountain
	if f then
		homeOf(f, "PlazaHomePivot")
		-- 2026-12-14: the plaza was moved/rotated once without PlazaEventSystem, leaving the tree and all
		-- transition FX off-centre and under the paving. Warn loudly if the centre and fountain drift apart.
		local center = refs.center
		if center then
			local fp = (f:GetAttribute("PlazaHomePivot") :: CFrame).Position
			local d = Vector3.new(fp.X - center.Position.X, 0, fp.Z - center.Position.Z).Magnitude
			if d > 1 then
				warn(("[PlazaTransform] CenterPoint is %.1f studs from the fountain - move Workspace.PlazaEventSystem with the plaza (and its HomePivot attributes)"):format(d))
			end
		end
		for _, d in f:GetDescendants() do
			if d:IsA("BasePart") then
				if d:GetAttribute("PlazaOrigCollide") == nil then
					d:SetAttribute("PlazaOrigCollide", d.CanCollide)
					d:SetAttribute("PlazaOrigQuery", d.CanQuery)
				end
				table.insert(fountainParts, d)
			end
		end
		if f:IsA("Model") then
			f.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
		end
	end
	if refs.extra then
		homeOf(refs.extra :: PVInstance, "PlazaHomePivot")
	end
	for _, m in { refs.tree, refs.ring } do
		if m then
			homeOf(m, "HomePivot")
		end
	end
	if refs.elf then
		homeOf(refs.elf :: PVInstance, "HomePivot")
		if (refs.elf :: Instance):IsA("Model") then
			(refs.elf :: Model).ModelStreamingMode = Enum.ModelStreamingMode.Persistent
		end
	end
	if workspace:GetAttribute("PlazaChristmasMode") == nil then
		workspace:SetAttribute("PlazaChristmasMode", false)
	end
	workspace:SetAttribute("PlazaTransitioning", false)
	local state = Service.GetState()
	applyLayout(state)
	applyCollisions(state, false)
end

return Service
