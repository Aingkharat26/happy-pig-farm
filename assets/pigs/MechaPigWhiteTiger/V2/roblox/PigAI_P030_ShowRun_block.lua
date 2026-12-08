-- Copy of the block added to ServerScriptService.Pigs.PigAI (TeamCreate v437), inserted right before AI.Move.
-- Also in PigAI: Brain type gains `ActionStart: number?` and `ShowRunTarget: Vector3?`;
-- playAction sets `brain.ActionStart, brain.ShowRunTarget = now, nil`; endAction clears both.
-- PigService heartbeat: `if due or ... or AI.ShowRunning(brain, now) then AI.Move(...) end`.

-- Shows whose clip timeline has a real run (seconds from the action start). The clip is played in place by the
-- client skin, so the server moves the pig forward at the clip's stride speed (studs/s at scale 1, x model scale).
-- P030 Tiger_Run stance feet slide back at 7.5 studs/s, so Speed 7.5 keeps the paws planted.
local SHOW_RUN: {[string]: {Action: string, Start: number, RunEnd: number, Stop: number, Speed: number, JumpSpeed: number}} = {
    P030 = {Action="TigerShow", Start=7.0, RunEnd=9.0, Stop=10.2, Speed=7.5, JumpSpeed=6.0},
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

-- At the top of AI.Move:
--     local run = showRun(brain)
--     if run then
--         if AI.ShowRunning(brain, now) then
--             showRunMove(brain, run, elapsed, now, neighbors)
--             return
--         end
--         if brain.ShowRunTarget then brain.ShowRunTarget = nil; setSpeed(brain, 0) end
--     end
