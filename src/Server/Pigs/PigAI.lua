--!strict
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.PigConfig)
local Placement = require(script.Parent.PigPlacement)
local Machine = require(Shared.Modules.PigAnimationStateMachine)
local A = Config.AI
local HealthConfig=require(Shared.Config.PigGrowthConfig).Health
local CriticalNeed = require(Shared.Config.PigCareConfig).Critical
local Looks = require(Shared.Config.PigGrowthConfig).Looks

local function look(model: Model)
    return Looks[model:GetAttribute("GrowthStage")] or Looks.Adult
end
local Ground = require(Shared.Modules.PigGround)
local Route = require(script.Parent.PigRoute)
local Shower = require(Shared.Config.PigShowerConfig)
local V = Vector3.new

export type State = "Idle" | "Wandering" | "Walking" | "Eating" | "Sleeping" | "Playing" | "FollowingOwner" | "LyingDown" | "WakingUp" | "Stopping" | "GoingToShower" | "WaitingForShower" | "Bathing" | "Drying" | "Happy" | "LeavingShower"
export type Brain = {
    CareRoute: {Vector3}?, CareIndex: number?, CareFace: Vector3?, CareAction: string?,
    Model: Model,
    Root: BasePart,
    Pen: CFrame,
    Extent: Vector2,
    Ground: RaycastParams,
    Obstacles: RaycastParams,
    NextGroundWarning: number,
    Target: Vector3?,
    PendingAction: string?,
    NextAeroJet: number?,
    SleepAfterAeroJet: boolean?,
    AeroJetAfterWake: boolean?,
    Action: string?,
    ActionUntil: number,
    ActionStart: number?,
    ShowRunTarget: Vector3?,
    ShowerReserved: boolean?,
    ShowerRoute: {Vector3}?,
    ShowerIndex: number?,
    State: State,
    Until: number,
    Yaw: number,
    Speed: number,
    Trot: boolean,
    Velocity: number,
    MoveSpeed: number,
    BlockedFor: number,
    StuckFor: number?,
    Rerouted: boolean?,
    NextDecision: number,
    Random: Random,
}

local AI = {}
-- [Feeding fix 2026-12-09] ระยะ "ช่วงท้าย" ของ care route (คูณขนาดหมู) และขนาดสูงสุดของทรงกลมเช็กชนในช่วงนั้น
local CARE_FINAL_APPROACH = 3.5
local CARE_CAST_SCALE_MAX = 1.2
-- [Unstuck 2026-12-14] กันหมูเดินติดระหว่างไปกิน/ดื่ม/อาบน้ำ: เลี่ยงข้าง → คำนวณเส้นทางใหม่ → ขยับไป waypoint ถัดไป
local UNSTUCK_ANGLES = {30, -30, 55, -55, 80, -80, 105, -105}
local UNSTUCK_REROUTE = 0.8   -- วิ ที่ติดก่อนคำนวณเส้นทางใหม่
local UNSTUCK_SNAP = 2.0      -- วิ ที่ติดก่อนขยับไป waypoint ถัดไปตรงๆ

-- [Unstuck 2026-12-14] คำนวณเส้นทางตามขนาดหมูจริง (care: ช่วงท้ายใช้ทรงกลมเล็กเหมือน AI.Move)
local function findRoute(brain: Brain, from: Vector3, goal: Vector3, care: boolean)
    local scale = brain.Model:GetScale()
    if care then
        return Route.Find(brain.Pen, brain.Extent, from, goal, brain.Obstacles, scale, CARE_FINAL_APPROACH * scale, math.min(scale, CARE_CAST_SCALE_MAX))
    end
    return Route.Find(brain.Pen, brain.Extent, from, goal, brain.Obstacles, scale)
end

local function state(brain: Brain, nextState: State, untilTime: number)
    brain.State, brain.Until = nextState, untilTime
    brain.Model:SetAttribute("PigState", nextState)
    brain.Model:SetAttribute("PigStateSince", workspace:GetServerTimeNow())
end

local function setSpeed(brain: Brain, speed: number)
    if brain.MoveSpeed ~= speed then
        brain.MoveSpeed = speed
        brain.Model:SetAttribute("MoveSpeed", speed)
    end
end

local function idle(brain: Brain, now: number)
    brain.Target, brain.Velocity, brain.BlockedFor, brain.Trot = nil, 0, 0, false
    brain.Model:SetAttribute("Trotting", false)
    brain.PendingAction=nil
    setSpeed(brain, 0)
    state(brain, "Idle", now + brain.Random:NextNumber(A.IdleMin, A.IdleMax))
end

function AI.New(model: Model, root: BasePart, pen: CFrame, extent: Vector2, ground: RaycastParams, obstacles: RaycastParams, speed: number, now: number): Brain
    local brain: Brain = {
        Model=model, Root=root, Pen=pen, Extent=extent, Ground=ground, Obstacles=obstacles, NextGroundWarning=0, Target=nil, State="Idle", Trot=false, ActionUntil=0,
        Until=now, Yaw=0, Speed=speed * A.WalkSpeedFactor, Velocity=0, MoveSpeed=0,
        BlockedFor=0, NextDecision=now, Random=Random.new(),
    }
    idle(brain, now)
    return brain
end

local function endAction(brain: Brain)
    brain.Action,brain.ActionUntil=nil,0
    brain.ActionStart,brain.ShowRunTarget=nil,nil
    brain.Model:SetAttribute("PigActionEnd",0)
    brain.Model:SetAttribute("PigAction",nil)
end

local function playAction(brain: Brain, action: string, duration: number, now: number)
    local timestamp=workspace:GetServerTimeNow()
    brain.Action,brain.ActionUntil=action, now+duration
    brain.ActionStart,brain.ShowRunTarget=now,nil
    if action == "AeroJetShow" or action == "SleighShow" or action == "TigerShow" then
        local cd = if action == "SleighShow" and A.SleighShowCooldown then A.SleighShowCooldown else A.AeroJetCooldown -- [EconomyBalance 2026-12-13]
        brain.NextAeroJet = brain.ActionUntil + brain.Random:NextNumber(cd.Min, cd.Max)
    end
    brain.Model:SetAttribute("PigActionStart",timestamp)
    brain.Model:SetAttribute("PigActionEnd",timestamp+duration)
    brain.Model:SetAttribute("PigAction",action)
end

function AI.RequestAction(brain: Brain, action: string, destination: Vector3?, now: number): boolean
    if brain.ShowerReserved then return false end
    -- [Feeding fix 2026-12-09] หมูที่อยู่ในคิวกินอาหาร (FeedHold) ห้ามเริ่มโชว์แปลงร่าง (Sleigh / AeroJet / Tiger)
    if (brain :: any).FeedHold and (action == "AeroJetShow" or action == "SleighShow" or action == "TigerShow") then return false end
    if (action == "AeroJetShow" or action == "SleighShow" or action == "TigerShow") and brain.Action == action and now < brain.ActionUntil then
        return true
    end
    local duration=Machine.Action(action,brain.Action)
    if not duration or brain.State=="Sleeping" or brain.State=="LyingDown" or brain.State=="WakingUp" then
        return false
    end
    if destination then
        local point=brain.Pen:PointToObjectSpace(destination)
        if point.X~=point.X or point.Z~=point.Z or math.abs(point.X)>brain.Extent.X or math.abs(point.Z)>brain.Extent.Y then return false end
        endAction(brain)
        brain.PendingAction,brain.Target,brain.Trot=action,V(point.X,0,point.Z),false
        brain.Model:SetAttribute("Trotting",false)
        state(brain,"Walking",now)
    else
        idle(brain,now)
        playAction(brain,action,duration,now)
    end
    return true
end

function AI.CancelAction(brain: Brain,now: number)
    if brain.Action or brain.PendingAction then
        endAction(brain)
        idle(brain,now)
    end
end

local function pigScale(root: BasePart): number
    local scale=root.Parent and root.Parent:GetAttribute("RigScale")
    return if type(scale)=="number" and scale>0 then scale else 1
end

local function targetNearNeighbor(root: BasePart, worldPoint: Vector3, neighbors: {BasePart}?): boolean
    if not neighbors then return false end
    local scale = pigScale(root)
    for _, other in neighbors do
        if other == root then continue end
        local dx = other.Position.X - worldPoint.X
        local dz = other.Position.Z - worldPoint.Z
        local minGap = A.Separation * 0.9 * (scale + pigScale(other)) * 0.5
        if dx * dx + dz * dz < minGap * minGap then
            return true
        end
    end
    return false
end

function AI.Decide(brain: Brain, now: number, neighbors: {BasePart}?)
    if brain.ShowerReserved then
        if brain.State=="WakingUp" and now>=brain.Until then state(brain,if brain.ShowerRoute then "GoingToShower" else "WaitingForShower",now) end
        return
    end
    if brain.Action then
        if now < brain.ActionUntil then return end
        endAction(brain)
        idle(brain,now)
    end
    if brain.SleepAfterAeroJet and not (brain :: any).FeedHold then
        brain.SleepAfterAeroJet = nil
        state(brain, "LyingDown", now + 0.85)
        return
    end
    if now < brain.Until or brain.State == "Walking" or brain.State == "Eating" or brain.State == "FollowingOwner" then
        return
    end
    -- [Feeding Queue 2026-12-08] หมูที่อยู่ในคิวกินอาหาร (FeedingManager ตั้ง brain.FeedHold) หยุดเดินเล่น/นอน/โชว์
    -- ยืนรออยู่กับที่จนกว่าจะถึงคิว แล้ว FeedingManager จะคืนการควบคุมให้ PigAI ตามปกติ
    if (brain :: any).FeedHold then
        brain.SleepAfterAeroJet, brain.AeroJetAfterWake = nil, nil -- [Feeding fix 2026-12-09] ทิ้งโชว์/นอนที่ค้างไว้หลังโชว์
        if brain.State == "LyingDown" or brain.State == "Sleeping" then
            state(brain, "WakingUp", now + .92)
        elseif brain.State ~= "Idle" then
            idle(brain, now)
        end
        return
    end
    local showBreed = brain.Model:GetAttribute("BreedId")
    local showAction = if showBreed == "LM001" then "AeroJetShow" elseif showBreed == "LM002" then "SleighShow" elseif showBreed == "LM003" then "TigerShow" else nil
    if brain.State == "Idle" and showAction
        and not brain.CareRoute and not brain.CareAction and not brain.PendingAction then
        if not brain.NextAeroJet then
            brain.NextAeroJet = now + brain.Random:NextNumber(A.AeroJetFirstDelay.Min, A.AeroJetFirstDelay.Max)
        elseif now >= brain.NextAeroJet
            and (brain.Model:GetAttribute("Health") or 100) >= HealthConfig.Warning
            and (brain.Model:GetAttribute("Fullness") or 100) > CriticalNeed
            and (brain.Model:GetAttribute("Hydration") or 100) > CriticalNeed
            and AI.RequestAction(brain, showAction, nil, now) then
            return
        end
    end
    if brain.State=="LyingDown" then
        state(brain,"Sleeping",now+brain.Random:NextNumber(A.SleepMin,A.SleepMax))
    elseif brain.State=="Sleeping" then
        state(brain,"WakingUp",now+0.92)
    elseif brain.State=="WakingUp" or brain.State=="Playing" or brain.State=="Stopping" then
        idle(brain,now)
        if brain.AeroJetAfterWake then
            brain.AeroJetAfterWake = nil
            local bId = brain.Model:GetAttribute("BreedId")
            AI.RequestAction(brain, if bId == "LM002" then "SleighShow" elseif bId == "LM003" then "TigerShow" else "AeroJetShow", nil, now)
        end
    elseif brain.State == "Wandering" then
                local origin=brain.Pen:PointToObjectSpace(brain.Root.Position)
        local start=V(origin.X,0,origin.Z)
        local target: Vector3?=nil
        for _=1,12 do
            local heading=brain.Random:NextNumber(0,2*math.pi)
            local distance=brain.Random:NextNumber(A.RoamMin,A.RoamMax)
            local x=start.X+math.cos(heading)*distance
            local z=start.Z+math.sin(heading)*distance
            if math.abs(x)>brain.Extent.X or math.abs(z)>brain.Extent.Y then continue end
            local point=V(x,0,z)
            local world=brain.Pen:PointToWorldSpace(point)
            if Route.Clear(brain.Root.Position,world,brain.Obstacles,brain.Model:GetScale()) and Ground.Sample(brain.Ground,world,world.Y)
                and not targetNearNeighbor(brain.Root, world, neighbors) then
                target=point
                break
            end
        end
        if not target then idle(brain,now);return end
        brain.Target=target
        brain.Trot=(target-start).Magnitude>10 and brain.Random:NextNumber()<0.30
brain.Model:SetAttribute("Trotting", brain.Trot)
        state(brain, "Walking", now)
    else
        local roll = brain.Random:NextNumber()
        local sleepChance=A.SleepChance*(if (brain.Model:GetAttribute("Health") or 100)<HealthConfig.Warning then 1.3 else 1)*(if brain.Model:GetAttribute("GrowthStage")=="Baby" then 1.25 else 1)
        if roll < sleepChance then
            state(brain,"LyingDown",now+0.85)
        elseif roll < sleepChance + A.PlayChance * look(brain.Model).Play then
            state(brain, "Playing", now + A.PlayDuration)
        else
            state(brain, "Wandering", now)
        end
    end
end

function AI.WakeForCare(brain: Brain,now: number)
    if not brain.ShowerReserved and (brain.State=="Sleeping" or brain.State=="LyingDown") then
        state(brain,"WakingUp",now+.92)
    end
end

function AI.RequestAeroPet(brain: Brain, now: number): (boolean, boolean)
    if brain.ShowerReserved or (brain :: any).FeedHold then return false, false end -- [Feeding fix 2026-12-09] ไม่โชว์ระหว่างเข้าคิวกิน
    if brain.State == "Sleeping" or brain.State == "LyingDown" or brain.State == "WakingUp" then
        brain.AeroJetAfterWake = true
        AI.WakeForCare(brain, now)
        return true, true
    end
    local bId = brain.Model:GetAttribute("BreedId")
    return AI.RequestAction(brain, if bId == "LM003" then "TigerShow" elseif bId == "LM002" then "SleighShow" else "AeroJetShow", nil, now), false
end

function AI.ForceSleep(brain: Brain,now: number)
    if brain.ShowerReserved then return false end
    if (brain.Action == "AeroJetShow" or brain.Action == "SleighShow" or brain.Action == "TigerShow") and now < brain.ActionUntil then
        brain.SleepAfterAeroJet = true
        return true
    end
    AI.CancelAction(brain,now)
    idle(brain,now)
    state(brain,"LyingDown",now+.85)
    return true
end

function AI.SeekCare(brain: Brain,action: string,goal: Vector3,face: Vector3,now: number): boolean
    if brain.ShowerReserved or brain.Action or brain.PendingAction or brain.State=="Sleeping"
       or brain.State=="LyingDown" or brain.State=="WakingUp" then return false end
    local point=brain.Pen:PointToObjectSpace(goal)
    if math.abs(point.X)>brain.Extent.X or math.abs(point.Z)>brain.Extent.Y then return false end
    local route=findRoute(brain,brain.Root.Position,goal,true)
    if not route then return false end
    idle(brain,now)
    brain.CareRoute,brain.CareIndex,brain.CareFace,brain.CareAction=route,1,face,action
    brain.StuckFor,brain.Rerouted=0,nil
    state(brain,"Walking",now)
    return true
end

function AI.CancelCare(brain: Brain,now: number)
    local moving=brain.CareRoute~=nil
    local action=brain.Action=="Eating" or brain.Action=="Drinking"
    brain.CareRoute,brain.CareIndex,brain.CareFace,brain.CareAction=nil,nil,nil,nil
    if not brain.ShowerReserved and (moving or action) then
        if action then endAction(brain) end
        idle(brain,now)
    end
end

function AI.ReserveShower(brain: Brain,now: number)
    brain.SleepAfterAeroJet = nil
    brain.AeroJetAfterWake = nil
    AI.CancelCare(brain,now)
    local waking=brain.State=="Sleeping" or brain.State=="LyingDown" or brain.State=="WakingUp"
    endAction(brain)
    idle(brain,now)
    brain.ShowerReserved=true
    brain.Model:SetAttribute("ShowerActive",true)
    state(brain,if waking then "WakingUp" else "WaitingForShower",now+Shower.WakeDuration)
end

function AI.ShowerRoute(brain: Brain,destination: Vector3,now: number,leaving: boolean?): boolean
    if not brain.ShowerReserved then return false end
    local localGoal=brain.Pen:PointToObjectSpace(destination)
    if math.abs(localGoal.X)>brain.Extent.X or math.abs(localGoal.Z)>brain.Extent.Y then return false end
    local route=findRoute(brain,brain.Root.Position,destination,false)
    if not route then return false end
    brain.ShowerRoute,brain.ShowerIndex=route,1
    brain.BlockedFor=0
    brain.StuckFor,brain.Rerouted=0,nil
    if leaving or brain.State~="WakingUp" then
        state(brain,if leaving then "LeavingShower" else "GoingToShower",now)
    end
    return true
end

function AI.ShowerPose(brain: Brain,pose: State,now: number)
    brain.ShowerRoute,brain.ShowerIndex=nil,nil
    brain.Velocity=0
    setSpeed(brain,0)
    state(brain,pose,now)
end

function AI.ReleaseShower(brain: Brain,now: number)
    brain.ShowerReserved,brain.ShowerRoute,brain.ShowerIndex=nil,nil,nil
    brain.Model:SetAttribute("ShowerActive",false)
    idle(brain,now)
end

local function computeAvoidance(brain: Brain, worldPoint: Vector3, toGoalDir: Vector3, neighbors: {BasePart}, sepFactor: number): Vector3
    if sepFactor <= 0 then return Vector3.zero end
    local scale = pigScale(brain.Root)
    local avoidWorld = Vector3.zero
    for _, other in neighbors do
        if other == brain.Root then continue end
        local toOther = V(other.Position.X - worldPoint.X, 0, other.Position.Z - worldPoint.Z)
        local dist = toOther.Magnitude
        local clearance = A.Separation * sepFactor * (scale + pigScale(other)) * 0.5
        local lookAhead = clearance * 1.75
        if dist > 0.01 and dist < lookAhead then
            local toOtherLocal = brain.Pen:VectorToObjectSpace(toOther)
            local toOtherHoriz = V(toOtherLocal.X, 0, toOtherLocal.Z)
            local horizDist = toOtherHoriz.Magnitude
            if horizDist > 0.01 then
                local dirToOther = toOtherHoriz / horizDist
                local forwardDot = toGoalDir:Dot(dirToOther)
                if dist < clearance * 1.08 or forwardDot > 0.12 then
                    local denom = math.max(0.5, lookAhead - clearance * 0.5)
                    local strength = math.clamp((lookAhead - dist) / denom, 0, 1.5)
                    -- Repel away + consistent right-hand passing bias so head-on pigs curve past each other.
                    local passSide = V(-dirToOther.Z, 0, dirToOther.X)
                    avoidWorld += (-dirToOther + passSide * 0.85) * strength
                end
            end
        end
    end
    return avoidWorld
end

local function overlaps(root: BasePart, nextPoint: Vector3, neighbors: {BasePart}, sepFactor: number?): boolean
    local factor = sepFactor or 1
    if factor <= 0 then return false end
    local scale=pigScale(root)
    for _, other in neighbors do
        if root == other then continue end
        local separation = other.Position - nextPoint
        local previous = other.Position - root.Position
        local gap = separation.X * separation.X + separation.Z * separation.Z
        local oldGap = previous.X * previous.X + previous.Z * previous.Z
        local clearance=A.Separation*factor*(scale+pigScale(other))*0.5
        if gap < clearance*clearance and gap < oldGap then
            return true
        end
    end
    return false
end

function AI.StepAway(brain: Brain, awayFrom: Vector3, now: number): boolean
    if brain.ShowerReserved or brain.Action or brain.CareRoute then return false end
    local origin = brain.Pen:PointToObjectSpace(brain.Root.Position)
    local fromLocal = brain.Pen:PointToObjectSpace(awayFrom)
    local awayVec = V(origin.X - fromLocal.X, 0, origin.Z - fromLocal.Z)
    local baseAngle = if awayVec.Magnitude > 0.1 then math.atan2(awayVec.Z, awayVec.X) else brain.Random:NextNumber(0, 2 * math.pi)
    for _ = 1, 10 do
        local heading = baseAngle + brain.Random:NextNumber(-1.05, 1.05)
        local dist = brain.Random:NextNumber(6.5, 12.5)
        local x = origin.X + math.cos(heading) * dist
        local z = origin.Z + math.sin(heading) * dist
        if math.abs(x) > brain.Extent.X or math.abs(z) > brain.Extent.Y then continue end
        local point = V(x, 0, z)
        local world = brain.Pen:PointToWorldSpace(point)
        if Route.Clear(brain.Root.Position, world, brain.Obstacles, brain.Model:GetScale()) and Ground.Sample(brain.Ground, world, world.Y) then
            brain.Target = point
            brain.Trot = false
            brain.Model:SetAttribute("Trotting", false)
            state(brain, "Walking", now)
            return true
        end
    end
    return false
end

local function warnGround(brain: Brain, now: number, point: Vector3)
    if now < brain.NextGroundWarning then return end
    brain.NextGroundWarning = now + 8
    warn(("[PigGround] No walkable surface for %s at (%.2f, %.2f). Standing still.")
        :format(brain.Model:GetFullName(), point.X, point.Z))
end

-- Shows whose clip timeline has a real run (seconds from the action start). The clip is played in place by the
-- client skin, so the server moves the pig forward at the clip's stride speed (studs/s at scale 1, x model scale).
-- LM003 Tiger_Run stance feet slide back at 7.5 studs/s, so Speed 7.5 keeps the paws planted.
local SHOW_RUN: {[string]: {Action: string, Start: number, RunEnd: number, Stop: number, Speed: number, JumpSpeed: number}} = {
    LM003 = {Action="TigerShow", Start=7.0, RunEnd=9.0, Stop=10.2, Speed=7.5, JumpSpeed=6.0},
}

local function showRun(brain: Brain)
    local breed = brain.Model:GetAttribute("BreedId")
    local run = if type(breed) == "string" then SHOW_RUN[breed] else nil
    if not run or brain.Action ~= run.Action or not brain.ActionStart then return nil end
    return run
end

function AI.ShowRunning(brain: Brain, now: number): boolean
    local run = showRun(brain)
    if not run then return false end
    local t = now - (brain.ActionStart :: number)
    return t >= run.Start - 0.05 and t < run.Stop + 0.3
end

local function pickShowRunTarget(brain: Brain, point: Vector3, distance: number): Vector3?
    local margin = 2.5 * brain.Model:GetScale()
    local edgeX, edgeZ = math.max(0, brain.Extent.X - margin), math.max(0, brain.Extent.Y - margin)
    for _, frac in {1, 0.65, 0.4} do
        for _, deg in {0, 25, -25, 50, -50, 80, -80, 115, -115, 150, -150, 180} do
            local heading = brain.Yaw + math.rad(deg)
            local dir = V(-math.sin(heading), 0, -math.cos(heading))
            local candidate = point + dir * distance * frac
            if math.abs(candidate.X) <= edgeX and math.abs(candidate.Z) <= edgeZ then
                local world = brain.Pen:PointToWorldSpace(candidate)
                if Route.Clear(brain.Root.Position, world, brain.Obstacles, brain.Model:GetScale())
                    and Ground.Sample(brain.Ground, world, world.Y) then
                    return candidate
                end
            end
        end
    end
    return nil
end

local function showRunMove(brain: Brain, run: {Start: number, RunEnd: number, Stop: number, Speed: number, JumpSpeed: number}, elapsed: number, now: number, neighbors: {BasePart})
    local t = now - (brain.ActionStart :: number)
    if t < run.Start or t >= run.Stop then
        brain.ShowRunTarget, brain.Velocity = nil, 0
        setSpeed(brain, 0)
        return
    end
    local worldPoint = brain.Root.Position
    local localPoint = brain.Pen:PointToObjectSpace(worldPoint)
    local point = V(localPoint.X, 0, localPoint.Z)
    local scale = brain.Model:GetScale()
    local speed = (if t < run.RunEnd then run.Speed else run.JumpSpeed) * scale
    local target = brain.ShowRunTarget
    if not target or (target - point).Magnitude < 2 * scale then
        target = pickShowRunTarget(brain, point, math.clamp(speed * (run.Stop - t), 6 * scale, 36 * scale))
        brain.ShowRunTarget = target
    end
    if not target then
        brain.Velocity = 0
        setSpeed(brain, 0)
        return
    end
    local delta = target - point
    local goalDir = if delta.Magnitude > 0.01 then delta.Unit else V(-math.sin(brain.Yaw), 0, -math.cos(brain.Yaw))
    local desired = math.atan2(-goalDir.X, -goalDir.Z)
    local headingError = (desired - brain.Yaw + math.pi) % (2 * math.pi) - math.pi
    brain.Yaw += math.clamp(headingError, -3.4 * elapsed, 3.4 * elapsed)
    local forward = V(-math.sin(brain.Yaw), 0, -math.cos(brain.Yaw))
    local desiredSpeed = speed * math.clamp(forward:Dot(goalDir), 0.35, 1)
    brain.Velocity += math.clamp(desiredSpeed - brain.Velocity, -40 * elapsed, 30 * elapsed)
    local distance = math.min(brain.Velocity * elapsed, delta.Magnitude)
    local nextPoint = point + forward * distance
    nextPoint = V(math.clamp(nextPoint.X, -brain.Extent.X, brain.Extent.X), 0, math.clamp(nextPoint.Z, -brain.Extent.Y, brain.Extent.Y))
    local horizontal = brain.Pen:PointToWorldSpace(nextPoint)
    local rotation = brain.Pen.Rotation * CFrame.Angles(0, brain.Yaw, 0)
    local support = Placement.Resolve(brain.Model, brain.Ground, horizontal, rotation, worldPoint.Y)
    local blocked = not support or math.abs(support.Pivot.Position.Y - worldPoint.Y) > Config.Ground.MaxStep
        or overlaps(brain.Root, horizontal, neighbors, 0.8)
    local stepDirection = V(horizontal.X - worldPoint.X, 0, horizontal.Z - worldPoint.Z)
    if not blocked and stepDirection.Magnitude > 0.002 then
        blocked = workspace:Spherecast(worldPoint + V(0, 1.42 * scale, 0), 1.22 * scale, stepDirection, brain.Obstacles) ~= nil
    end
    if blocked then
        -- Turn toward a new open line next frame instead of running into the fence or another pig.
        brain.ShowRunTarget, brain.Velocity = nil, brain.Velocity * 0.5
        local turnSupport = Placement.Resolve(brain.Model, brain.Ground, worldPoint, rotation, worldPoint.Y)
        if turnSupport then Placement.Apply(brain.Model, turnSupport) end
        return
    end
    setSpeed(brain, math.round(distance / math.max(elapsed, 1e-3) * 10) / 10)
    Placement.Apply(brain.Model, assert(support))
end

function AI.Move(brain: Brain, elapsed: number, now: number, neighbors: {BasePart})
    local run = showRun(brain)
    if run then
        if AI.ShowRunning(brain, now) then
            showRunMove(brain, run, elapsed, now, neighbors)
            return
        end
        if brain.ShowRunTarget then brain.ShowRunTarget = nil; setSpeed(brain, 0) end
    end
    local worldPoint = brain.Root.Position
    local localPoint = brain.Pen:PointToObjectSpace(worldPoint)
    local point = V(localPoint.X, 0, localPoint.Z)
    local edgeX, edgeZ = brain.Extent.X, brain.Extent.Y
    local inside = V(math.clamp(point.X, -edgeX, edgeX), 0, math.clamp(point.Z, -edgeZ, edgeZ))
    local outside = (point - inside).Magnitude > 0.03
    local traveling=brain.State=="GoingToShower" or brain.State=="LeavingShower"
    if outside and not brain.ShowerReserved and brain.State ~= "Walking" then state(brain, "Walking", now) end
    local caring=brain.CareRoute~=nil
    local path=if caring then brain.CareRoute else brain.ShowerRoute
    local waypoint=if caring and path then path[brain.CareIndex or 1] elseif traveling and path then path[brain.ShowerIndex or 1] else nil
    local localWaypoint=if waypoint then brain.Pen:PointToObjectSpace(waypoint) else nil
    local target=if localWaypoint then V(localWaypoint.X,0,localWaypoint.Z) elseif brain.ShowerReserved then nil
        elseif outside then inside*0.76 elseif brain.State=="Walking" then brain.Target else nil
    if not target then
        local support = Placement.Resolve(brain.Model, brain.Ground, worldPoint, brain.Root.CFrame.Rotation, worldPoint.Y)
        if support then
            if math.abs(support.Pivot.Position.Y-worldPoint.Y) <= Config.Ground.MaxStep then
                Placement.Apply(brain.Model,support)
            end
        else
            warnGround(brain,now,worldPoint)
        end
        if brain.State == "Walking" then idle(brain, now) end
        return
    end

    local delta = target - point
    local remaining = delta.Magnitude
    local arrival=if caring then .38 elseif traveling then Shower.ArrivalRadius else A.ArrivalRadius
    if remaining<=arrival then
        if caring then
            local n=(brain.CareIndex or 1)+1
            if path and path[n] then brain.CareIndex=n; return end
            local face=brain.Pen:PointToObjectSpace(assert(brain.CareFace))-point
            local desired=math.atan2(-face.X,-face.Z)
            local errorAngle=(desired-brain.Yaw+math.pi)%(2*math.pi)-math.pi
            brain.Yaw+=math.clamp(errorAngle,-A.TurnSpeed*elapsed,A.TurnSpeed*elapsed)
            setSpeed(brain,0)
            local rotation=brain.Pen.Rotation*CFrame.Angles(0,brain.Yaw,0)
            local support=Placement.Resolve(brain.Model,brain.Ground,worldPoint,rotation,worldPoint.Y)
            if not support then AI.CancelCare(brain,now); return end
            Placement.Apply(brain.Model,support)
            if math.abs(errorAngle)<.13 then
                local action=assert(brain.CareAction)
                brain.CareRoute,brain.CareIndex,brain.CareFace,brain.CareAction=nil,nil,nil,nil
                idle(brain,now)
                local duration=Machine.Action(action,nil)
                if duration then playAction(brain,action,duration,now) end
            end
            return
        end
        if traveling then
            local index=(brain.ShowerIndex or 1)+1
            if path and path[index] then brain.ShowerIndex=index
            else AI.ShowerPose(brain,"WaitingForShower",now) end
            return
        end
        local queued=brain.PendingAction
        idle(brain,now)
        if queued and not outside then
            local duration=Machine.Action(queued,nil)
            if duration then playAction(brain,queued,duration,now) end
        else
            state(brain,"Stopping",now+0.55)
        end
        return
    end

    local finalGoalWorld = if caring and path and #path > 0 then path[#path] else nil
    local distToFinal = if finalGoalWorld then V(finalGoalWorld.X - worldPoint.X, 0, finalGoalWorld.Z - worldPoint.Z).Magnitude else math.huge
    local isEatingCare = caring and (brain.CareAction == "Eating" or brain.FeedHold == true)
    local sepFactor = if isEatingCare or traveling then 0 elseif caring then (if distToFinal <= 2.6 then 0 else 0.5) else 1.0

    local goalDir = delta / remaining
    local avoidLocal = computeAvoidance(brain, worldPoint, goalDir, neighbors, sepFactor)
    local steerVec = goalDir + avoidLocal * 1.6
    local steerDir = if steerVec.Magnitude > 0.05 then steerVec.Unit else goalDir
    local desired = math.atan2(-steerDir.X, -steerDir.Z)
    local headingError = (desired - brain.Yaw + math.pi) % (2 * math.pi) - math.pi
    brain.Yaw += math.clamp(headingError, -A.TurnSpeed * elapsed, A.TurnSpeed * elapsed)
    local forward = V(-math.sin(brain.Yaw), 0, -math.cos(brain.Yaw))
    local rigScale = brain.Model:GetScale()
    -- [Feeding fix 2026-12-09] ช่วงท้ายของการเดินไปราง/จุดรอคิว ใช้ทรงกลมเช็กชนขนาดปกติ (ไม่ขยายตามตัว)
    -- หมูตัวใหญ่ (LM002 ×2.8, LM001 ×2) ทรงกลมกว้างจนชนตัวรางก่อนถึงจุดกิน → ยืนนิ่งจนถูกข้ามคิว
    local castScale = if caring and distToFinal <= CARE_FINAL_APPROACH * rigScale then math.min(rigScale, CARE_CAST_SCALE_MAX) else rigScale
    local curveSpeed = math.min(brain.Speed * rigScale * look(brain.Model).Pace * (if not traveling and (brain.Model:GetAttribute("Health") or 100)<HealthConfig.Warning then HealthConfig.SlowPace else 1) * (if traveling then Shower.RunMultiplier elseif brain.Trot then 1.36 else 1), math.sqrt(2 * A.Deceleration * math.max(0, remaining - arrival)))
    local desiredSpeed = curveSpeed * math.max(0, forward:Dot(steerDir)) ^ 2
    brain.Velocity += math.clamp(desiredSpeed - brain.Velocity, -A.Deceleration * elapsed, A.Acceleration * elapsed)
    local distance = math.min(brain.Velocity * elapsed, remaining)
    local nextPoint = point + forward * distance
    if not outside then
        nextPoint = V(math.clamp(nextPoint.X, -edgeX, edgeX), 0, math.clamp(nextPoint.Z, -edgeZ, edgeZ))
    end

    local horizontal = brain.Pen:PointToWorldSpace(nextPoint)
    -- Passing uses multi-angle steering detours so pigs smoothly flow around crowds instead of deadlocking.
    if sepFactor > 0 and overlaps(brain.Root, horizontal, neighbors, sepFactor) then
        local stepMag = math.max(distance, brain.Speed * rigScale * elapsed * 0.85, 0.08)
        local steered = false
        for _, deg in { 38, -38, 68, -68, 96, -96, 128, -128 } do
            local rad = math.rad(deg)
            local cosA, sinA = math.cos(rad), math.sin(rad)
            local dir = V(forward.X * cosA - forward.Z * sinA, 0, forward.X * sinA + forward.Z * cosA)
            local detour = point + dir * stepMag
            if math.abs(detour.X) <= edgeX and math.abs(detour.Z) <= edgeZ then
                local candidate = brain.Pen:PointToWorldSpace(detour)
                if not overlaps(brain.Root, candidate, neighbors, sepFactor)
                    and Route.Clear(worldPoint, candidate, brain.Obstacles, if caring then castScale else nil)
                then
                    nextPoint, horizontal = detour, candidate
                    local detourDesired = math.atan2(-dir.X, -dir.Z)
                    local detourErr = (detourDesired - brain.Yaw + math.pi) % (2 * math.pi) - math.pi
                    brain.Yaw += math.clamp(detourErr, -A.TurnSpeed * elapsed * 2, A.TurnSpeed * elapsed * 2)
                    steered = true
                    break
                end
            end
        end
        -- If still crowded while seeking trough, allow tighter squeeze so hungry pigs don't deadlock.
        if not steered and caring and not overlaps(brain.Root, horizontal, neighbors, 0.28) then
            sepFactor = 0.28
        end
    end
    local rotation = brain.Pen.Rotation*CFrame.Angles(0,brain.Yaw,0)
    local support = Placement.Resolve(brain.Model,brain.Ground,horizontal,rotation,worldPoint.Y,outside)
    if not support then warnGround(brain,now,horizontal) end
    local pigOverlap = overlaps(brain.Root,horizontal,neighbors,sepFactor)
    local blocked = not support or math.abs(support.Pivot.Position.Y-worldPoint.Y) > Config.Ground.MaxStep
        or pigOverlap
    local stepDirection = V(horizontal.X - worldPoint.X, 0, horizontal.Z - worldPoint.Z)
    if not blocked and stepDirection.Magnitude > 0.002 then
        blocked = workspace:Spherecast(worldPoint + V(0, 1.42 * castScale, 0), 1.22 * castScale, stepDirection, brain.Obstacles) ~= nil
    end
    -- [Unstuck 2026-12-14] เดินไปราง/อาบน้ำแล้วชนสิ่งกีดขวาง (ไม่ใช่ชนหมูตัวอื่น) → ลองเลี่ยงข้างก่อน
    if blocked and (caring or traveling) and path and not pigOverlap then
        local stepMag = math.max(distance, brain.Speed * rigScale * elapsed * 0.85, 0.08)
        for _, deg in UNSTUCK_ANGLES do
            local rad = math.rad(deg)
            local cosA, sinA = math.cos(rad), math.sin(rad)
            local dir = V(forward.X * cosA - forward.Z * sinA, 0, forward.X * sinA + forward.Z * cosA)
            if dir:Dot(goalDir) < -0.2 then continue end -- ไม่ถอยหลังออกจากเป้าหมาย
            local detour = point + dir * stepMag
            if math.abs(detour.X) > edgeX or math.abs(detour.Z) > edgeZ then continue end
            local candidate = brain.Pen:PointToWorldSpace(detour)
            if overlaps(brain.Root, candidate, neighbors, sepFactor) then continue end
            local slideDir = V(candidate.X - worldPoint.X, 0, candidate.Z - worldPoint.Z)
            if workspace:Spherecast(worldPoint + V(0, 1.42 * castScale, 0), 1.22 * castScale, slideDir, brain.Obstacles) then continue end
            local slideSupport = Placement.Resolve(brain.Model, brain.Ground, candidate, rotation, worldPoint.Y)
            if slideSupport and math.abs(slideSupport.Pivot.Position.Y - worldPoint.Y) <= Config.Ground.MaxStep then
                brain.StuckFor = (brain.StuckFor or 0) + elapsed * 0.5 -- ยังนับว่าติดอยู่ครึ่งหนึ่ง กันไถลวนไม่จบ
                setSpeed(brain, math.round(stepMag / math.max(elapsed, 1e-3) * 10) / 10)
                Placement.Apply(brain.Model, slideSupport)
                return
            end
        end
    end
    if blocked and (caring or traveling) and path and not pigOverlap then
        brain.StuckFor = (brain.StuckFor or 0) + elapsed
        local stuck = brain.StuckFor :: number
        local index = if caring then (brain.CareIndex or 1) else (brain.ShowerIndex or 1)
        local goalWorld = path[#path]
        -- 1) ติดเกิน UNSTUCK_REROUTE วิ → คำนวณเส้นทางใหม่จากจุดที่ยืนอยู่ (ครั้งเดียวต่อการติดหนึ่งครั้ง)
        if stuck >= UNSTUCK_REROUTE and not brain.Rerouted then
            brain.Rerouted = true
            local route = findRoute(brain, worldPoint, goalWorld, caring)
            if route and #route > 0 then
                if caring then brain.CareRoute, brain.CareIndex = route, 1 else brain.ShowerRoute, brain.ShowerIndex = route, 1 end
                brain.Velocity = 0
                setSpeed(brain, 0)
                return
            end
        end
        -- 2) ติดเกิน UNSTUCK_SNAP วิ → ขยับหมูไปที่ waypoint ถัดไปตรงๆ (กันค้างถาวร/ถูกข้ามคิว)
        if stuck >= UNSTUCK_SNAP then
            local snapWorld = path[math.min(index, #path)]
            local snapLocal = brain.Pen:PointToObjectSpace(snapWorld)
            local snapPoint = V(math.clamp(snapLocal.X, -edgeX, edgeX), 0, math.clamp(snapLocal.Z, -edgeZ, edgeZ))
            local snapHorizontal = brain.Pen:PointToWorldSpace(snapPoint)
            local snapSupport = Placement.Resolve(brain.Model, brain.Ground, snapHorizontal, rotation, snapWorld.Y, true)
                or Placement.Resolve(brain.Model, brain.Ground, snapHorizontal, rotation, worldPoint.Y, true)
            if snapSupport and not overlaps(brain.Root, snapHorizontal, neighbors, 0.28) then
                Placement.Apply(brain.Model, snapSupport)
                brain.StuckFor, brain.Rerouted, brain.BlockedFor, brain.Velocity = 0, nil, 0, 0
                brain.Model:SetAttribute("UnstuckCount", (brain.Model:GetAttribute("UnstuckCount") or 0) + 1)
                setSpeed(brain, 0)
                return
            end
        end
    end
    if blocked then
        brain.BlockedFor += elapsed
        brain.Velocity = 0
        setSpeed(brain, 0)
        local blockLimit = if caring then math.max(A.BlockTimeout, 4.5, UNSTUCK_SNAP + 2) elseif pigOverlap then 0.4 else A.BlockTimeout
        if not traveling and brain.BlockedFor>=blockLimit then
            if caring then AI.CancelCare(brain,now) else idle(brain,now) end
        end
        return
    end

    brain.BlockedFor = 0
    brain.StuckFor, brain.Rerouted = 0, nil
    setSpeed(brain, math.round((nextPoint - point).Magnitude / elapsed * 10) / 10)
    Placement.Apply(brain.Model,assert(support))
end

return AI

