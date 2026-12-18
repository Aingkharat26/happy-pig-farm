--!strict
local Skin = {}
local bindSleigh: (Model, {[string]: Bone}, Instance?) -> any
local bindMechaTiger: (Model, {[string]: Bone}) -> any
local PigKeyframeTrack = require(script.Parent.PigKeyframeTrack)
local Looks = require(script.Parent.Parent.Config.PigGrowthConfig).Looks
local Registry = require(script.Parent.Parent.Config.PigBreedRegistry)
local ShowFX = require(script.Parent.PigShowFX) -- [Limited FX+SFX 2026-12-09] เสียง + VFX ตอนโชว์ (ตั้งค่าที่ Config.PigShowFXConfig)
local Workspace = game:GetService("Workspace")
local KeyframeSequenceProvider = game:GetService("KeyframeSequenceProvider")
local registeredIds: {[KeyframeSequence]: string} = setmetatable({}, {__mode = "k"})

local function resolveAnimId(inst: Instance): string?
    if inst:IsA("Animation") and inst.AnimationId ~= "" then
        return inst.AnimationId
    elseif inst:IsA("KeyframeSequence") then
        local cached = registeredIds[inst]
        if cached then return cached end
        local ok, id = pcall(function()
            return KeyframeSequenceProvider:RegisterKeyframeSequence(inst)
        end)
        if ok and type(id) == "string" and id ~= "" then
            registeredIds[inst] = id
            return id
        end
    end
    return nil
end

local function pickTrack(tracks: {[string]: AnimationTrack}, candidates: {string}): (string?, AnimationTrack?)
    for _, name in ipairs(candidates) do
        local tr = tracks[name]
        if tr then return name, tr end
    end
    return nil, nil
end

local function mapClipToCandidates(clip: string): {string}
    if clip == "Walk" or clip == "Turn" or clip == "Stop" then
        return {"02_Walk", "Walk_Base", "Walk_Battle"}
    elseif clip == "Run" or clip == "ShowerRun" then
        return {"03_NinjaRun", "03_Run", "Walk_Battle", "02_Walk", "Walk_Base"}
    elseif clip == "Eat" or clip == "Drink" then
        return {"07_HappyEat", "04_Eat", "01_Idle", "Idle_Base"}
    elseif clip == "Sleep" or clip == "LieDown" or clip == "Sit" then
        return {"08_HappySleep", "05_Sleep", "01_Idle", "Idle_Base"}
    elseif clip == "PowerPose" or clip == "Surprised" then
        return {"TransformToBattle", "04_NinjaSlash", "09_HappyJump", "06_HappyJump", "01_Idle", "Idle_Battle"}
    elseif clip == "RearPose" or clip == "PetReaction" then
        return {"TransformToBattle", "05_ShurikenThrow", "09_HappyJump", "06_HappyJump", "01_Idle", "Idle_Base"}
    elseif clip == "CelebrationFlip" or clip == "ShadowDash" then
        return {"TransformToBattle", "06_NinjaDashFlip", "09_HappyJump", "06_HappyJump", "01_Idle"}
    elseif clip == "Happy" or clip == "HappyBath" or clip == "Jump" or clip == "Excited" or clip == "SpinHop" or clip == "ShowDance" then
        return {"Happy", "09_HappyJump", "06_HappyJump", "01_Idle", "Idle_Base"}
    end
    return {"01_Idle", "Idle_Base", "Idle_Battle"}
end

local aeroClipNames = {
    Eat = "04_Eat",
    Drink = "05_Drink",
    Bathing = "06_Bathing",
    ShowerIdle = "06_Bathing",
    BodyShake = "07_BodyShake",
    DryOff = "07_BodyShake",
    Sleep = "08_Sleep",
    LieDown = "08_Sleep",
    Sit = "08_Sleep",
    TransformToJet = "10_TransformToJet",
    AeroJetTransform = "10_TransformToJet",
    JetIdle = "11_JetIdle",
    JetFly = "12_JetFly",
    JetBoost = "13_JetBoost",
    TransformToPig = "14_TransformToPig",
    JetLanding = "15_JetLanding",
}

local aeroJetSequence = {
    "10_TransformToJet", "11_JetIdle", "12_JetFly", "13_JetBoost",
    "15_JetLanding", "14_TransformToPig",
}

local aeroLandingIndex = #aeroJetSequence - 1

local function selectAeroClip(skin, clip: string, dt: number): string?
    local show = clip == "AeroJetShow"
    if show and not skin.aeroShowActive and not skin.aeroJetIndex then
        skin.aeroJetIndex, skin.aeroJetElapsed = 1, 0
    end
    skin.aeroShowActive = show

    local index = skin.aeroJetIndex
    if index then
        -- Finish the initial transformation if it has begun. If a higher
        -- priority action interrupts flight, shorten it by going to landing.
        if not show and index > 1 and index < aeroLandingIndex then
            index = aeroLandingIndex
            skin.aeroJetIndex, skin.aeroJetElapsed = index, 0
        end
        local name = aeroJetSequence[index]
        local track = skin.tracks[name]
        if track and track.Length > 0 and skin.currentTrack == track then
            skin.aeroJetElapsed += dt
            if skin.aeroJetElapsed >= track.Length then
                index = if not show and index == 1 then aeroLandingIndex else index + 1
                skin.aeroJetIndex, skin.aeroJetElapsed = if aeroJetSequence[index] then index else nil, 0
                name = aeroJetSequence[index]
            end
        end
        if name and skin.tracks[name] then return name end
        skin.aeroJetIndex = nil
    end
    return if show then "01_Idle" else aeroClipNames[clip]
end

local function updateAeroExhaust(skin, clip: string?)
    local boost = clip == "13_JetBoost"
    local active = (boost or clip == "12_JetFly") and Workspace:GetAttribute("PigSpecialEffects") ~= false
    local jets = skin.aeroExhaust
    if not jets then
        if not active then return end
        local root = skin.visual:FindFirstChild("RootPart")
        if not root or not root:IsA("BasePart") then return end

        local body = skin.bones.BodyCore
        if not body then return end
        jets = {}
        -- Jet-mode nozzle tips in the authored model space. Follow fuselage
        -- pitch and bank independently of the folding engine bones.
        for _, side in {"L", "R"} do
            local outlet = Vector3.new(if side == "L" then 0.44 else -0.44, 1.10, 1.80)
            local nozzle = Instance.new("Attachment")
            nozzle.Name = "AeroJetNozzle_" .. side
            nozzle.Parent = root
            local plume = Instance.new("ParticleEmitter")
            plume.Name = "AeroJetExhaust"
            plume.Enabled = false
            plume.Texture = "rbxasset://textures/particles/fire_main.dds"
            plume.EmissionDirection = Enum.NormalId.Front
            plume.Orientation = Enum.ParticleOrientation.VelocityParallel
            plume.LightEmission = 1
            plume.LightInfluence = 0
            plume.Color = ColorSequence.new(Color3.fromRGB(221, 254, 255), Color3.fromRGB(19, 120, 255))
            plume.Transparency = NumberSequence.new({
                NumberSequenceKeypoint.new(0, 0.12), NumberSequenceKeypoint.new(0.45, 0.3),
                NumberSequenceKeypoint.new(1, 1),
            })
            plume.Size = NumberSequence.new({
                NumberSequenceKeypoint.new(0, 0.38), NumberSequenceKeypoint.new(0.28, 0.65),
                NumberSequenceKeypoint.new(1, 0.18),
            })
            plume.SpreadAngle = Vector2.new(5, 5)
            plume.Lifetime = NumberRange.new(0.10, 0.19)
            plume.Parent = nozzle
            local tip = Instance.new("Attachment")
            tip.Name = "AeroJetTip_" .. side
            tip.Parent = root
            local flame = Instance.new("Beam")
            flame.Name = "AeroJetFlame"
            flame.Attachment0 = nozzle
            flame.Attachment1 = tip
            flame.FaceCamera = true
            flame.LightEmission = 1
            flame.LightInfluence = 0
            flame.Color = ColorSequence.new({
                ColorSequenceKeypoint.new(0, Color3.fromRGB(243, 255, 255)),
                ColorSequenceKeypoint.new(0.24, Color3.fromRGB(56, 235, 255)),
                ColorSequenceKeypoint.new(1, Color3.fromRGB(38, 100, 255)),
            })
            flame.Transparency = NumberSequence.new({
                NumberSequenceKeypoint.new(0, 0.02), NumberSequenceKeypoint.new(0.55, 0.18),
                NumberSequenceKeypoint.new(1, 1),
            })
            flame.Width1 = 0
            flame.Enabled = false
            flame.Parent = nozzle
            table.insert(jets, {root=root, body=body, outlet=outlet, nozzle=nozzle, plume=plume, tip=tip, flame=flame})
        end
        skin.aeroExhaust = jets
    end

    local mode = if not active then "Off" elseif boost then "Boost" else "Fly"
    for _, jet in jets do
        if active then
            local scale = skin.visual:GetScale()
            local outlet = jet.outlet * scale
            local localNozzle = CFrame.lookAt(outlet, outlet + Vector3.zAxis)
            local restNozzle = skin.visual:GetPivot() * localNozzle
            local animatedNozzle = jet.body.TransformedWorldCFrame * jet.body.WorldCFrame:ToObjectSpace(restNozzle)
            jet.nozzle.CFrame = jet.root.CFrame:ToObjectSpace(animatedNozzle)
            local length = (if boost then 3.8 else 1.65) * scale
            jet.tip.CFrame = jet.nozzle.CFrame * CFrame.new(0, 0, -length)
            jet.flame.Width0 = (if boost then 0.49 else 0.32) * scale
        end
        if skin.aeroExhaustMode ~= mode then
            jet.plume.Speed = if boost then NumberRange.new(13, 20) else NumberRange.new(7, 11)
            jet.plume.Rate = if boost then 58 else 32
            jet.plume.Enabled = active
            jet.flame.Enabled = active
        end
    end
    skin.aeroExhaustMode = mode
end

-- P025 Christmas Magic Sleigh Pig: two forms (P025_PigForm / P025_SleighForm) under one rig.
-- The visible form, magic rings and VFX follow the KeyframeMarkers of the playing clip
-- (SwapToSleigh / SwapToPig at the glow peak), same rules as SleighPigController.
local SLEIGH_SHOW_IN, SLEIGH_SHOW_OUT = 1.2, 0.6   -- Transform_ToSleigh / Transform_ToPig lengths
local SLEIGH_SHOW_TIME = 11.0                      -- PigAnimationConfig.Clips.SleighShow.Duration
local SLEIGH_FLY_END = 9.6                         -- Descend and land before Transform_ToPig begins
local SLEIGH_FLY_HEIGHT = 14.0                     -- Peak sky altitude in studs (at scale = 1)
local SLEIGH_FLY_RADIUS = 7.5                      -- Sky flight circle radius in studs (at scale = 1)

function bindSleigh(visual: Model, bones: {[string]: Bone}, animSaves: Instance?)
    local meta = {}
    if animSaves then
        for _, kfs in ipairs(animSaves:GetChildren()) do
            if kfs:IsA("KeyframeSequence") then
                local list = {}
                for _, kf in ipairs(kfs:GetKeyframes()) do
                    for _, m in ipairs(kf:GetMarkers()) do
                        table.insert(list, {name = m.Name, time = kf.Time})
                    end
                end
                table.sort(list, function(a, b) return a.time < b.time end)
                meta[kfs.Name] = {start = kfs:GetAttribute("StartForm") or "Pig", markers = list}
            end
        end
    end
    local tc = bones.Transform_Center
    local fx: any = {flight = {}, lanterns = {}}
    if tc then
        fx.swirl, fx.burst = tc:FindFirstChild("MagicSwirl"), tc:FindFirstChild("MagicBurst")
        fx.snowBurst, fx.glow, fx.pillar = tc:FindFirstChild("SnowBurst"), tc:FindFirstChild("MagicGlow"), tc:FindFirstChild("MagicPillar")
    end
    fx.snow = bones.Snow_Emitter and bones.Snow_Emitter:FindFirstChild("SnowFall")
    for _, side in ipairs({"Left", "Right"}) do
        local t = bones["Trail_" .. side]
        if t then
            for _, n in ipairs({"IceTrail", "IceStreak", "FrostSparkle"}) do
                local x = t:FindFirstChild(n)
                if x then table.insert(fx.flight, x) end
            end
        end
        local l = bones["Lantern_" .. side]
        if l then table.insert(fx.lanterns, {light = l:FindFirstChild("LanternLight"), sparkle = l:FindFirstChild("LanternSparkle")}) end
    end
    local s: any = {
        meta = meta, fx = fx, form = "Pig", ringsOn = false, ringAlpha = 0, glowLevel = 0, flash = 0, clock = 0,
        flyHeight = 0, flyX = 0, flyZ = 0, flyYaw = 0, flyPitch = 0, flyRoll = 0,
        sleighMesh = visual:FindFirstChild("P025_SleighForm"), rings = visual:FindFirstChild("P025_FX_Rings"),
    }
    if s.sleighMesh then s.sleighMesh.Transparency = 1 end
    if s.rings then s.rings.Transparency = 1 end
    return s
end

local function sleighApplyForm(s: any, form: string)
    if s.form ~= form then
        s.flash = 1
        if Workspace:GetAttribute("PigSpecialEffects") ~= false then
            if s.fx.burst then s.fx.burst:Emit(45) end
            if s.fx.snowBurst then s.fx.snowBurst:Emit(30) end
        end
    end
    s.form = form
    local on = form == "Sleigh"
    local fxOn = Workspace:GetAttribute("PigSpecialEffects") ~= false
    if s.sleighMesh then s.sleighMesh.Transparency = if on then 0 else 1 end
    if s.fx.snow then s.fx.snow.Enabled = on and fxOn end
    for _, x in ipairs(s.fx.flight) do x.Enabled = on and fxOn end
    for _, l in ipairs(s.fx.lanterns) do
        if l.light then l.light.Enabled = on end
        if l.sparkle then l.sparkle.Enabled = on and fxOn end
    end
end

local function sleighClipFor(skin: any, clip: string, time: number): string
    local s = skin.sleigh
    if clip == "SleighShow" then
        if time < SLEIGH_SHOW_IN then return "Transform_ToSleigh" end
        if time < SLEIGH_FLY_END or s.flyHeight > 0.15 then return "Sleigh_Fly" end
        if s.form == "Sleigh" or skin.currentName == "Transform_ToPig" then return "Transform_ToPig" end
        return "Pig_Idle"
    end
    -- interrupted while flying high: descend back to ground first, then fold back to pig
    if s.flyHeight > 0.15 and s.form == "Sleigh" then return "Sleigh_Fly" end
    if s.form == "Sleigh" and skin.currentName ~= "Transform_ToPig" then return "Transform_ToPig" end
    if skin.currentName == "Transform_ToPig" and skin.currentTrack and skin.currentTrack.IsPlaying then return "Transform_ToPig" end
    if clip == "Walk" or clip == "Run" or clip == "ShowerRun" or clip == "Turn" or clip == "Stop"
        or clip == "Happy" or clip == "HappyBath" or clip == "Jump" or clip == "Excited"
        or clip == "SpinHop" or clip == "ShowDance" then
        return "Pig_Run"
    end
    return "Pig_Idle"
end

local function getSleighFarmBounds(inst: Instance): (number?, number?, number?, number?)
    local world = Workspace:FindFirstChild("World")
    local farmPlots = world and world:FindFirstChild("FarmPlots")
    if not farmPlots then return nil end
    local cur: Instance? = inst
    while cur and cur.Parent ~= farmPlots do
        cur = cur.Parent
    end
    if not cur then return nil end
    local cf, size
    if cur:IsA("Model") then
        cf, size = cur:GetBoundingBox()
    elseif cur:IsA("BasePart") then
        cf, size = cur.CFrame, cur.Size
    else
        return nil
    end
    local halfX = math.max(1, size.X * 0.5 - 10)
    local halfZ = math.max(1, size.Z * 0.5 - 10)
    return cf.Position.X - halfX, cf.Position.X + halfX, cf.Position.Z - halfZ, cf.Position.Z + halfZ
end

-- [Feeding fix 2026-12-09] ท่าก้มหัวเคี้ยวแบบ procedural สำหรับ rig ที่ไม่มีคลิป Eat/Drink (P025 Sleigh, P026/P030 Tiger)
-- เอียงลำตัว + ก้มหัวลงราง + ขยับปาก ซ้อนทับ Pig_Idle (หมุนรอบแกน "ขวาของหมู" จึงไม่ขึ้นกับแกนของ bone)
local EAT_BODY_BONES = {"BodyCore", "Chest_CTRL"}
local EAT_HEAD_BONES = {"Head", "Head_CTRL"}
local EAT_JAW_BONES = {"Mouth", "Jaw_CTRL"}
local function eatBone(bones: any, names: {string}): Bone?
    for _, n in ipairs(names) do
        local b = bones[n]
        if b then return b end
    end
    return nil
end
local function pitchBone(bone: Bone?, right: Vector3, angle: number)
    if not bone or math.abs(angle) < 1e-4 then return end
    local axis = bone.TransformedWorldCFrame:VectorToObjectSpace(right)
    if axis.Magnitude < 1e-3 then return end
    bone.Transform = bone.Transform * CFrame.fromAxisAngle(axis.Unit, angle)
end
local function applyEatPose(skin: any, clip: string, dt: number, pigForm: boolean)
    local eating = pigForm and (clip == "Eat" or clip == "Drink")
    local w = skin.eatPoseW or 0
    w += ((if eating then 1 else 0) - w) * math.min(1, dt * 6)
    if not eating and w < 0.01 then
        skin.eatPoseW = 0
        return
    end
    skin.eatPoseW = w
    local bones = skin.bones
    if not bones then return end
    local owner = skin.visual.Parent
    local base = if owner and owner:IsA("Model") and owner.PrimaryPart then owner.PrimaryPart.CFrame else skin.visual:GetPivot()
    local right = base.RightVector
    skin.eatClock = (skin.eatClock or 0) + dt
    local t = skin.eatClock
    pitchBone(eatBone(bones, EAT_BODY_BONES), right, -math.rad(8) * w)
    pitchBone(eatBone(bones, EAT_HEAD_BONES), right, -math.rad(32 + 6 * math.sin(t * 6.5)) * w)
    pitchBone(eatBone(bones, EAT_JAW_BONES), right, -math.rad(9) * (0.5 + 0.5 * math.sin(t * 12)) * w)
end

local function stepSleigh(skin: any, clip: string, speed: number?, time: number, dt: number)
    local s = skin.sleigh
    s.clock += dt
    local name = sleighClipFor(skin, clip, time or 0)
    local track = skin.tracks[name]
    if track and (skin.currentTrack ~= track or (not track.IsPlaying and track.Looped)) then
        if skin.currentTrack and skin.currentTrack ~= track then skin.currentTrack:Stop(0.12) end
        skin.currentTrack, skin.currentName = track, name
        track:Play(if name == "Transform_ToSleigh" or name == "Transform_ToPig" or name == "Sleigh_Fly" then 0.08 else 0.14)
    end
    local cur = skin.currentTrack
    if not cur then return end
    if skin.currentName == "Pig_Run" then
        local walk = clip == "Walk" or clip == "Turn" or clip == "Stop"
        cur:AdjustSpeed(if walk then math.clamp((speed or 2.2) / 4.0, 0.45, 1.0) else math.clamp((speed or 4.0) / 3.8, 0.75, 1.6))
    else
        cur:AdjustSpeed(1.0)
    end
    cur:Step(dt)
    -- High-altitude sky flight during SleighShow: climb high, soar/circle in the sky, and land before Transform_ToPig
    local scale = skin.visual:GetScale()
    local targetH, targetX, targetZ, targetYaw, targetPitch, targetRoll = 0, 0, 0, 0, 0, 0
    if clip == "SleighShow" and skin.currentName == "Sleigh_Fly" then
        local flyDur = SLEIGH_FLY_END - SLEIGH_SHOW_IN
        local u = math.clamp((time - SLEIGH_SHOW_IN) / flyDur, 0, 1)
        -- Climb (0..0.22), soar high (0.22..0.78), descend back to ground (0.78..1.0)
        local env
        if u < 0.22 then
            local k = u / 0.22
            env = k * k * (3 - 2 * k)
        elseif u > 0.78 then
            local k = 1 - (u - 0.78) / 0.22
            env = k * k * (3 - 2 * k)
        else
            env = 1
        end
        local bob = math.sin(u * math.pi * 4) * 1.1 * env
        targetH = (SLEIGH_FLY_HEIGHT * env + bob) * scale
        -- Smooth sky figure-loop returning cleanly to (0, 0) at u = 0 and u = 1
        local theta = u * math.pi * 2
        local r = SLEIGH_FLY_RADIUS * env * scale
        targetX = math.sin(theta) * r
        targetZ = (1 - math.cos(theta)) * r * 0.65
        if not s.farmBounds then
            local minX, maxX, minZ, maxZ = getSleighFarmBounds(skin.visual)
            if minX then
                s.farmBounds = { minX, maxX, minZ, maxZ }
            end
        end
        if s.farmBounds then
            local rootPart = skin.visual:FindFirstChild("RootPart")
            local rootPos = if rootPart and rootPart:IsA("BasePart") then rootPart.Position else skin.visual:GetPivot().Position
            local b = s.farmBounds
            targetX = math.clamp(rootPos.X + targetX, b[1], b[2]) - rootPos.X
            targetZ = math.clamp(rootPos.Z + targetZ, b[3], b[4]) - rootPos.Z
        end
        local dx = math.cos(theta)
        local dz = math.sin(theta) * 0.65
        targetYaw = math.atan2(-dx, -dz) * env
        if u < 0.22 then
            targetPitch = math.rad(18) * math.sin((u / 0.22) * math.pi)
        elseif u > 0.78 then
            targetPitch = math.rad(-14) * math.sin(((u - 0.78) / 0.22) * math.pi)
        else
            targetPitch = math.rad(4) * math.sin(u * math.pi * 4)
        end
        targetRoll = math.rad(-16) * env
    end
    local lerpRate = if clip == "SleighShow" then 6.5 else 9.0
    local alpha = math.min(1, dt * lerpRate)
    s.flyHeight += (targetH - s.flyHeight) * alpha
    s.flyX += (targetX - s.flyX) * alpha
    s.flyZ += (targetZ - s.flyZ) * alpha
    s.flyYaw += (targetYaw - s.flyYaw) * alpha
    s.flyPitch += (targetPitch - s.flyPitch) * alpha
    s.flyRoll += (targetRoll - s.flyRoll) * alpha
    if s.flyHeight < 0.02 and targetH == 0 then
        s.flyHeight, s.flyX, s.flyZ, s.flyYaw, s.flyPitch, s.flyRoll = 0, 0, 0, 0, 0, 0
    end
    local rootBone = skin.bones and skin.bones.Root
    if rootBone and (s.flyHeight > 0 or math.abs(s.flyX) > 0.001 or math.abs(s.flyZ) > 0.001) then
        -- Root bone carries Blender Z-up -> Roblox Y-up bind rotation; convert from upright RootPart space!
        local localOffset = rootBone.CFrame:VectorToObjectSpace(Vector3.new(s.flyX, s.flyHeight, s.flyZ))
        local worldRot = CFrame.Angles(0, s.flyYaw, 0) * CFrame.Angles(s.flyPitch, 0, s.flyRoll)
        local rootRot = rootBone.CFrame.Rotation
        local localRot = rootRot:Inverse() * worldRot * rootRot
        rootBone.Transform = CFrame.new(localOffset) * localRot * rootBone.Transform
    end
    applyEatPose(skin, clip, dt, s.form == "Pig" and s.flyHeight <= 0.15) -- [Feeding fix 2026-12-09]
    -- form + rings from the clip's markers
    local info = s.meta[skin.currentName]
    if info then
        local t = cur.TimePosition
        local form, rings = info.start, false
        for _, m in ipairs(info.markers) do
            if m.time <= t + 1e-4 then
                if m.name == "SwapToSleigh" then form = "Sleigh"
                elseif m.name == "SwapToPig" then form = "Pig"
                elseif m.name == "TransformStart" or m.name == "TransformBack" then rings = true
                elseif m.name == "TransformEnd" or m.name == "FlightStart" then rings = false end
            end
        end
        if form ~= s.form then sleighApplyForm(s, form) end
        if not cur.IsPlaying and not cur.Looped then rings = false end
        if rings ~= s.ringsOn then
            s.ringsOn = rings
            local fxOn = Workspace:GetAttribute("PigSpecialEffects") ~= false
            if s.fx.swirl then s.fx.swirl.Enabled = rings and fxOn end
            if s.fx.pillar then s.fx.pillar.Enabled = rings and fxOn end
        end
    end
    s.ringAlpha += ((if s.ringsOn then 1 else 0) - s.ringAlpha) * math.min(1, dt * 14)
    if s.rings then
        s.rings.Transparency = if s.ringAlpha < 0.02 then 1 else (1 - s.ringAlpha) * 0.9 + 0.05 * math.sin(s.clock * 30) ^ 2
    end
    s.flash = math.max(0, s.flash - dt * 2.6)
    s.glowLevel += ((if s.ringsOn then 1 else 0) - s.glowLevel) * math.min(1, dt * 8)
    if s.fx.glow then
        s.fx.glow.Brightness = s.glowLevel * 2.2 + s.flash * 9
        s.fx.glow.Range = (10 + s.flash * 10) * skin.visual:GetScale()
    end
    if s.form == "Sleigh" then
        for i, l in ipairs(s.fx.lanterns) do
            if l.light then l.light.Brightness = 1.6 + 0.35 * math.sin(s.clock * 9 + i * 1.7) + 0.15 * math.sin(s.clock * 23 + i) end
        end
    end
end

-- P026 Transforming Robotic Pig <-> Robotic White Tiger:
-- Unified 97-bone mechanical rig with dynamic TigerArmor & TigerPawsFangs reveal, glowing Neon EnergyCore,
-- and native Roblox icy-blue electrical sparks, steam, shockwave rings, and Tiger Run trails.
local TIGER_IN_END = 5.0        -- Transform_Pig_To_Tiger (5.0s)
local TIGER_ROAR_END = 7.0      -- Tiger_Roar (2.0s)
local TIGER_RUN_END = 10.2      -- Tiger_Run (3.2s = 4 full cycles w/ blue speed trails)
local TIGER_IDLE_END = 11.5     -- Tiger_Idle (1.3s)

function bindMechaTiger(visual: Model, bones: {[string]: Bone})
    local root = visual:FindFirstChild("RootPart")
    local tigerArmor = visual:FindFirstChild("P026_TigerArmor_Mesh")
    local tigerPaws = visual:FindFirstChild("P026_TigerPawsFangs_Mesh")
    local energyCore = visual:FindFirstChild("P026_EnergyCore_Mesh")
    if tigerArmor and tigerArmor:IsA("BasePart") then tigerArmor.Transparency = 1 end
    if tigerPaws and tigerPaws:IsA("BasePart") then tigerPaws.Transparency = 1 end
    if energyCore and energyCore:IsA("BasePart") then
        energyCore.Material = Enum.Material.Neon
        energyCore.Color = Color3.fromRGB(45, 220, 255)
    end

    local fx: any = { trails = {} }
    if root and root:IsA("BasePart") then
        local center = Instance.new("Attachment")
        center.Name = "MechaTigerFXCenter"
        center.Position = Vector3.new(0, 1.8, 0)
        center.Parent = root

        local ground = Instance.new("Attachment")
        ground.Name = "MechaTigerFXGround"
        ground.Position = Vector3.new(0, 0.12, 0)
        ground.Parent = root

        local light = Instance.new("PointLight")
        light.Name = "MechaTigerCoreLight"
        light.Color = Color3.fromRGB(55, 220, 255)
        light.Brightness = 0.7
        light.Range = 8
        light.Parent = center
        fx.light = light

        local sparks = Instance.new("ParticleEmitter")
        sparks.Name = "MechaTigerSparks"
        sparks.Enabled = false
        sparks.LightEmission = 1
        sparks.LightInfluence = 0
        sparks.Color = ColorSequence.new(Color3.fromRGB(220, 252, 255), Color3.fromRGB(30, 185, 255))
        sparks.Size = NumberSequence.new({
            NumberSequenceKeypoint.new(0, 0.14),
            NumberSequenceKeypoint.new(0.4, 0.24),
            NumberSequenceKeypoint.new(1, 0),
        })
        sparks.Transparency = NumberSequence.new({
            NumberSequenceKeypoint.new(0, 0.05),
            NumberSequenceKeypoint.new(0.7, 0.3),
            NumberSequenceKeypoint.new(1, 1),
        })
        sparks.Lifetime = NumberRange.new(0.22, 0.45)
        sparks.Speed = NumberRange.new(4, 11)
        sparks.SpreadAngle = Vector2.new(180, 180)
        sparks.Rate = 48
        sparks.Parent = center
        fx.sparks = sparks

        local steam = Instance.new("ParticleEmitter")
        steam.Name = "MechaTigerSteam"
        steam.Enabled = false
        steam.LightEmission = 0.35
        steam.Color = ColorSequence.new(Color3.fromRGB(215, 240, 255))
        steam.Size = NumberSequence.new({
            NumberSequenceKeypoint.new(0, 0.25),
            NumberSequenceKeypoint.new(0.5, 0.75),
            NumberSequenceKeypoint.new(1, 1.2),
        })
        steam.Transparency = NumberSequence.new({
            NumberSequenceKeypoint.new(0, 0.65),
            NumberSequenceKeypoint.new(0.6, 0.82),
            NumberSequenceKeypoint.new(1, 1),
        })
        steam.Lifetime = NumberRange.new(0.35, 0.65)
        steam.Speed = NumberRange.new(1.5, 3.8)
        steam.SpreadAngle = Vector2.new(70, 70)
        steam.Rate = 18
        steam.Parent = center
        fx.steam = steam

        local shock = Instance.new("ParticleEmitter")
        shock.Name = "MechaTigerShockwave"
        shock.Enabled = false
        shock.LightEmission = 1
        shock.LightInfluence = 0
        shock.Orientation = Enum.ParticleOrientation.VelocityPerpendicular
        shock.Color = ColorSequence.new(Color3.fromRGB(160, 242, 255), Color3.fromRGB(25, 165, 255))
        shock.Size = NumberSequence.new({
            NumberSequenceKeypoint.new(0, 0.6),
            NumberSequenceKeypoint.new(0.5, 4.8),
            NumberSequenceKeypoint.new(1, 7.6),
        })
        shock.Transparency = NumberSequence.new({
            NumberSequenceKeypoint.new(0, 0.12),
            NumberSequenceKeypoint.new(0.55, 0.45),
            NumberSequenceKeypoint.new(1, 1),
        })
        shock.Lifetime = NumberRange.new(0.45, 0.65)
        shock.Speed = NumberRange.new(0.05, 0.1)
        shock.EmissionDirection = Enum.NormalId.Top
        shock.Rate = 0
        shock.Parent = ground
        fx.shock = shock

        for _, side in ipairs({-1, 1}) do
            local a0 = Instance.new("Attachment")
            a0.Name = "TigerTrailStart_" .. (if side < 0 then "L" else "R")
            a0.Position = Vector3.new(side * 1.15, 1.9, -0.4)
            a0.Parent = root
            local a1 = Instance.new("Attachment")
            a1.Name = "TigerTrailEnd_" .. (if side < 0 then "L" else "R")
            a1.Position = Vector3.new(side * 1.45, 2.0, 5.2)
            a1.Parent = root
            local beam = Instance.new("Beam")
            beam.Name = "TigerRunTrail"
            beam.Attachment0 = a0
            beam.Attachment1 = a1
            beam.FaceCamera = true
            beam.LightEmission = 1
            beam.LightInfluence = 0
            beam.Color = ColorSequence.new(Color3.fromRGB(185, 248, 255), Color3.fromRGB(25, 165, 255))
            beam.Transparency = NumberSequence.new({
                NumberSequenceKeypoint.new(0, 0.12),
                NumberSequenceKeypoint.new(0.5, 0.45),
                NumberSequenceKeypoint.new(1, 1),
            })
            beam.Width0 = 0.48
            beam.Width1 = 0.04
            beam.Enabled = false
            beam.Parent = a0
            table.insert(fx.trails, beam)
        end
    end

    return {
        tigerArmor = if tigerArmor and tigerArmor:IsA("BasePart") then tigerArmor else nil,
        tigerPaws = if tigerPaws and tigerPaws:IsA("BasePart") then tigerPaws else nil,
        energyCore = if energyCore and energyCore:IsA("BasePart") then energyCore else nil,
        fx = fx,
        form = "Pig",
        armorAlpha = 0,
        pawsAlpha = 0,
        flash = 0,
        lockFired = false,
        roarFired = false,
        clock = 0,
    }
end

local function mechaTigerClipFor(skin: any, clip: string, time: number): string
    local mt = skin.mechaTiger
    if clip == "TigerShow" then
        if time < TIGER_IN_END then return "Transform_Pig_To_Tiger" end
        if time < TIGER_ROAR_END then return "Tiger_Roar" end
        if time < TIGER_RUN_END then return "Tiger_Run" end
        if time < TIGER_IDLE_END then return "Tiger_Idle" end
        if mt.form ~= "Pig" or skin.currentName == "Transform_Tiger_To_Pig" then
            return "Transform_Tiger_To_Pig"
        end
        return "Pig_Idle"
    end
    -- If interrupted mid-TigerShow, smoothly transform back into Pig before resuming locomotion
    if mt.form ~= "Pig" and skin.currentName ~= "Transform_Tiger_To_Pig" then
        return "Transform_Tiger_To_Pig"
    end
    if skin.currentName == "Transform_Tiger_To_Pig" and skin.currentTrack and skin.currentTrack.IsPlaying then
        return "Transform_Tiger_To_Pig"
    end
    if clip == "Run" or clip == "ShowerRun" or clip == "Happy" or clip == "Jump" or clip == "Excited" then
        return "Pig_Run"
    elseif clip == "Walk" or clip == "Turn" or clip == "Stop" then
        return "Pig_Walk"
    end
    return "Pig_Idle"
end

local function stepMechaTiger(skin: any, clip: string, speed: number?, time: number, dt: number)
    local mt = skin.mechaTiger
    mt.clock += dt
    local name = mechaTigerClipFor(skin, clip, time or 0)
    local track = skin.tracks[name]
    if track and (skin.currentTrack ~= track or (not track.IsPlaying and track.Looped)) then
        if skin.currentTrack and skin.currentTrack ~= track then skin.currentTrack:Stop(0.10) end
        skin.currentTrack, skin.currentName = track, name
        track:Play(if name == "Transform_Pig_To_Tiger" or name == "Transform_Tiger_To_Pig" then 0.08 else 0.14)
        if name == "Transform_Pig_To_Tiger" then mt.lockFired = false end
        if name == "Tiger_Roar" then mt.roarFired = false end
    end
    local cur = skin.currentTrack
    if not cur then return end
    if skin.currentName == "Pig_Walk" then
        cur:AdjustSpeed(math.clamp((speed or 2.2) / 2.6, 0.55, 1.65))
    elseif skin.currentName == "Pig_Run" then
        cur:AdjustSpeed(math.clamp((speed or 4.0) / 3.8, 0.75, 1.65))
    else
        cur:AdjustSpeed(1.0)
    end
    cur:Step(dt)
    applyEatPose(skin, clip, dt, mt.form == "Pig") -- [Feeding fix 2026-12-09]

    -- Compute exact target TigerArmor & TigerPawsFangs alpha + VFX states
    local curName = skin.currentName
    local tPos = cur.TimePosition
    local targetArmor, targetPaws = 0, 0
    local sparksOn, steamOn, trailsOn = false, false, false
    local fxOn = Workspace:GetAttribute("PigSpecialEffects") ~= false

    if curName == "Transform_Pig_To_Tiger" then
        mt.form = "Transforming"
        targetPaws = math.clamp((tPos - 0.8) / 1.0, 0, 1)
        targetArmor = math.clamp((tPos - 2.2) / 1.5, 0, 1)
        sparksOn = tPos >= 0.25 and tPos <= 4.75
        steamOn = tPos >= 1.1 and tPos <= 3.6
        if tPos >= 4.45 and not mt.lockFired then
            mt.lockFired = true
            mt.flash = 1.0
            if fxOn then
                if mt.fx.sparks then mt.fx.sparks:Emit(45) end
                if mt.fx.shock then mt.fx.shock:Emit(2) end
            end
        end
        if tPos >= 4.85 then mt.form = "Tiger" end
    elseif curName == "Tiger_Roar" then
        mt.form = "Tiger"
        targetArmor, targetPaws = 1, 1
        sparksOn = tPos >= 0.35 and tPos <= 1.35
        if tPos >= 0.55 and not mt.roarFired then
            mt.roarFired = true
            mt.flash = 1.0
            if fxOn then
                if mt.fx.sparks then mt.fx.sparks:Emit(50) end
                if mt.fx.shock then mt.fx.shock:Emit(3) end
            end
        end
    elseif curName == "Tiger_Run" then
        mt.form = "Tiger"
        targetArmor, targetPaws = 1, 1
        trailsOn = true
    elseif curName == "Tiger_Idle" or curName == "Tiger_Walk" then
        mt.form = "Tiger"
        targetArmor, targetPaws = 1, 1
    elseif curName == "Transform_Tiger_To_Pig" then
        mt.form = if tPos >= 4.85 or not cur.IsPlaying then "Pig" else "Transforming"
        targetArmor = 1 - math.clamp((tPos - 1.0) / 1.6, 0, 1)
        targetPaws = 1 - math.clamp((tPos - 2.6) / 1.2, 0, 1)
        sparksOn = tPos >= 0.2 and tPos <= 4.4
        steamOn = tPos >= 1.2 and tPos <= 3.6
    else
        mt.form = "Pig"
        targetArmor, targetPaws = 0, 0
    end

    mt.armorAlpha += (targetArmor - mt.armorAlpha) * math.min(1, dt * 14)
    mt.pawsAlpha += (targetPaws - mt.pawsAlpha) * math.min(1, dt * 14)
    if mt.tigerArmor then mt.tigerArmor.Transparency = if mt.armorAlpha < 0.02 then 1 else 1 - mt.armorAlpha end
    if mt.tigerPaws then mt.tigerPaws.Transparency = if mt.pawsAlpha < 0.02 then 1 else 1 - mt.pawsAlpha end

    mt.flash = math.max(0, mt.flash - dt * 2.4)
    local pulse = 0.5 + 0.5 * math.sin(mt.clock * (if sparksOn then 16 else 3.2))
    local glowBoost = (if sparksOn then 0.65 else 0) + mt.flash
    if mt.energyCore then
        mt.energyCore.Color = Color3.fromRGB(45, 220, 255):Lerp(Color3.fromRGB(220, 252, 255), math.clamp(glowBoost * 0.7 + pulse * 0.12, 0, 1))
    end
    if mt.fx.light then
        mt.fx.light.Brightness = 0.65 + pulse * 0.25 + (if sparksOn then 1.8 else 0) + mt.flash * 4.5
        mt.fx.light.Range = (8 + (if sparksOn then 6 else 0) + mt.flash * 10) * skin.visual:GetScale()
    end
    if mt.fx.sparks then mt.fx.sparks.Enabled = sparksOn and fxOn end
    if mt.fx.steam then mt.fx.steam.Enabled = steamOn and fxOn end
    for _, b in ipairs(mt.fx.trails) do
        b.Enabled = trailsOn and fxOn
    end
end

-- P030 Mecha Pig <-> White Tiger V2 (template attribute MechaTigerVersion = 2):
-- 3 skinned meshes (P030_Shared / P030_PigOnly / P030_TigerOnly). Roblox bones cannot scale, so the parts the
-- Blender rig scales between the forms live in PigOnly / TigerOnly and cross-fade at the TransformAmount = 0.5
-- moment (SwapToTiger / SwapToPig attributes), hidden by the energy burst. VFX instances are built into the template.
local V2_TO_TIGER_END = 5.0     -- Transform_Pig_To_Tiger
local V2_ROAR_END = 7.0         -- Tiger_Roar
local V2_RUN_END = 9.0          -- Tiger_Run
local V2_JUMP_END = 10.2        -- Tiger_Jump (1.2 s)
local V2_IDLE_END = 11.5        -- Tiger_Idle, then Transform_Tiger_To_Pig (5.0 s) -> 16.5 s

local function bindMechaTigerV2(visual: Model, bones: {[string]: Bone})
    local function find(name: string): any
        return visual:FindFirstChild(name, true)
    end
    local pigOnly = visual:FindFirstChild("P030_PigOnly")
    local tigerOnly = visual:FindFirstChild("P030_TigerOnly")
    if pigOnly and pigOnly:IsA("BasePart") then pigOnly.Transparency = 0 end
    if tigerOnly and tigerOnly:IsA("BasePart") then tigerOnly.Transparency = 1 end
    local looks = {}
    for _, mp in ipairs(visual:GetChildren()) do
        if mp:IsA("MeshPart") then
            local sa = mp:FindFirstChildOfClass("SurfaceAppearance")
            if sa then table.insert(looks, sa) end
        end
    end
    local shield = find("P030_HexShield")
    local burstSphere = find("P030_BurstSphere")
    if shield then shield.Transparency = 1 end
    if burstSphere then burstSphere.Transparency = 1 end
    return {
        v2 = true,
        pigOnly = if pigOnly and pigOnly:IsA("BasePart") then pigOnly else nil,
        tigerOnly = if tigerOnly and tigerOnly:IsA("BasePart") then tigerOnly else nil,
        looks = looks,
        swapIn = visual:GetAttribute("SwapToTiger") or 2.133,
        swapOut = visual:GetAttribute("SwapToPig") or 2.867,
        fx = {
            light = find("P030_CoreLight"), sparks = find("P030_Sparks"), steam = find("P030_Steam"),
            motes = find("P030_Motes"), sigil = find("P030_Sigil"), shock = find("P030_Shock"),
            burst = find("P030_Burst"), burstSparks = find("P030_BurstSparks"), roar = find("P030_RoarRings"),
            pillar = find("P030_Pillar"), eyeL = find("P030_EyeFlare_L"), eyeR = find("P030_EyeFlare_R"),
            trails = {find("P030_Trail_FL"), find("P030_Trail_FR"), find("P030_Trail_RL"), find("P030_Trail_RR"), find("P030_Trail_Tail")},
            shield = shield, burstSphere = burstSphere,
        },
        form = "Pig",
        tigerAlpha = 0,       -- 0 = PigOnly shown, 1 = TigerOnly shown
        shieldAlpha = 0,
        eyeAlpha = 0,
        flash = 0,
        burstT = 99,
        fired = {},
        clock = 0,
    }
end

local function v2Fire(mt: any, key: string, cond: boolean, fn: () -> ())
    if cond and not mt.fired[key] then
        mt.fired[key] = true
        fn()
    end
end

local function mechaTigerV2ClipFor(skin: any, clip: string, time: number): string
    local mt = skin.mechaTiger
    if clip == "TigerShow" then
        if time < V2_TO_TIGER_END then return "Transform_Pig_To_Tiger" end
        if time < V2_ROAR_END then return "Tiger_Roar" end
        if time < V2_RUN_END then return "Tiger_Run" end
        if time < V2_JUMP_END then return "Tiger_Jump" end
        if time < V2_IDLE_END then return "Tiger_Idle" end
        if mt.form ~= "Pig" or skin.currentName == "Transform_Tiger_To_Pig" then
            return "Transform_Tiger_To_Pig"
        end
        return "Pig_Idle"
    end
    if mt.form ~= "Pig" and skin.currentName ~= "Transform_Tiger_To_Pig" then
        return "Transform_Tiger_To_Pig"
    end
    if skin.currentName == "Transform_Tiger_To_Pig" and skin.currentTrack and skin.currentTrack.IsPlaying then
        return "Transform_Tiger_To_Pig"
    end
    if clip == "Happy" or clip == "Jump" or clip == "Excited" or clip == "SpinHop" then
        return "Pig_Jump"
    elseif clip == "Run" or clip == "ShowerRun" then
        return "Pig_Run"
    elseif clip == "Walk" or clip == "Turn" or clip == "Stop" then
        return "Pig_Walk"
    end
    return "Pig_Idle"
end

local function stepMechaTigerV2(skin: any, clip: string, speed: number?, time: number, dt: number)
    local mt = skin.mechaTiger
    mt.clock += dt
    local name = mechaTigerV2ClipFor(skin, clip, time or 0)
    local track = skin.tracks[name]
    local restart = track and not track.IsPlaying and (track.Looped or name == "Pig_Jump")
    if track and (skin.currentTrack ~= track or restart) then
        if skin.currentTrack and skin.currentTrack ~= track then skin.currentTrack:Stop(0.10) end
        skin.currentTrack, skin.currentName = track, name
        track:Play(if name == "Transform_Pig_To_Tiger" or name == "Transform_Tiger_To_Pig" then 0.08 else 0.14)
        mt.fired = {}
    end
    local cur = skin.currentTrack
    if not cur then return end
    if skin.currentName == "Pig_Walk" then
        cur:AdjustSpeed(math.clamp((speed or 2.2) / 2.6, 0.55, 1.65))
    elseif skin.currentName == "Pig_Run" then
        cur:AdjustSpeed(math.clamp((speed or 4.0) / 3.8, 0.75, 1.65))
    else
        cur:AdjustSpeed(1.0)
    end
    cur:Step(dt)
    applyEatPose(skin, clip, dt, mt.form == "Pig") -- [Feeding fix 2026-12-09]

    local fx = mt.fx
    local fxOn = Workspace:GetAttribute("PigSpecialEffects") ~= false
    local curName = skin.currentName
    local t = cur.TimePosition
    local targetTiger, targetShield, targetEye = 0, 0, 0
    local pillarOn, motesOn, sparksOn, steamOn, trailsOn = false, false, false, false, false
    local surge = 0
    local function burst()
        mt.flash = 1
        mt.burstT = 0
        if fxOn then
            if fx.burst then fx.burst:Emit(3) end
            if fx.burstSparks then fx.burstSparks:Emit(60) end
            if fx.shock then fx.shock:Emit(2) end
        end
    end

    if curName == "Transform_Pig_To_Tiger" then
        mt.form = if t >= 4.85 then "Tiger" else "Transforming"
        v2Fire(mt, "sigil", true, function() if fxOn and fx.sigil then fx.sigil:Emit(1) end end)
        v2Fire(mt, "swap", t >= mt.swapIn - 0.05, burst)
        v2Fire(mt, "lock", t >= 4.45, function()
            mt.flash = math.max(mt.flash, 0.8)
            if fxOn then
                if fx.shock then fx.shock:Emit(2) end
                if fx.sparks then fx.sparks:Emit(40) end
            end
        end)
        targetTiger = if t >= mt.swapIn then 1 else 0
        targetShield = if t >= 0.2 and t < 3.8 then 1 else 0
        targetEye = if t >= 4.2 then 1 else 0
        pillarOn = t < 4.3
        motesOn = t < 4.4
        sparksOn = t >= 0.25 and t <= 4.75
        steamOn = t >= 1.1 and t <= 3.6
        surge = math.clamp(t / 0.6, 0, 1) * (1 - math.clamp((t - 4.4) / 0.6, 0, 1))
    elseif curName == "Tiger_Roar" then
        mt.form = "Tiger"
        targetTiger, targetEye = 1, 1
        for i, at in ipairs({0.55, 0.78, 1.0}) do
            v2Fire(mt, "ring" .. i, t >= at, function()
                if fxOn and fx.roar then fx.roar:Emit(1) end
                if i == 1 then
                    mt.flash = math.max(mt.flash, 0.7)
                    if fxOn and fx.shock then fx.shock:Emit(2) end
                end
            end)
        end
        sparksOn = t >= 0.4 and t <= 1.5
        surge = if t >= 0.45 and t <= 1.6 then 1 else 0.3
    elseif curName == "Tiger_Run" or curName == "Tiger_Sprint" then
        mt.form = "Tiger"
        targetTiger, targetEye = 1, 1
        trailsOn = true
        surge = 0.35
    elseif curName == "Tiger_Jump" then
        mt.form = "Tiger"
        targetTiger, targetEye = 1, 1
        trailsOn = t > 0.25 and t < 1.0
        v2Fire(mt, "land", t >= 0.95, function() if fxOn and fx.shock then fx.shock:Emit(1) end end)
    elseif curName == "Tiger_Idle" or curName == "Tiger_Walk" then
        mt.form = "Tiger"
        targetTiger, targetEye = 1, 1
    elseif curName == "Transform_Tiger_To_Pig" then
        mt.form = if t >= 4.85 or not cur.IsPlaying then "Pig" else "Transforming"
        v2Fire(mt, "sigil", true, function() if fxOn and fx.sigil then fx.sigil:Emit(1) end end)
        v2Fire(mt, "swap", t >= mt.swapOut - 0.05, burst)
        targetTiger = if t >= mt.swapOut then 0 else 1
        targetShield = if t >= 0.3 and t < 3.9 then 1 else 0
        targetEye = if t >= mt.swapOut then 0 else 1
        pillarOn = t < 4.0
        motesOn = t < 4.2
        sparksOn = t >= 0.2 and t <= 4.4
        steamOn = t >= 1.2 and t <= 3.6
        surge = math.clamp(t / 0.4, 0, 1) * (1 - math.clamp((t - 4.0) / 0.8, 0, 1))
    else
        mt.form = "Pig"
    end

    -- PigOnly / TigerOnly cross-fade (fast: it happens inside the burst flash)
    mt.tigerAlpha += (targetTiger - mt.tigerAlpha) * math.min(1, dt * 18)
    if math.abs(mt.tigerAlpha - targetTiger) < 0.02 then mt.tigerAlpha = targetTiger end
    if mt.tigerOnly then mt.tigerOnly.Transparency = 1 - mt.tigerAlpha end
    if mt.pigOnly then mt.pigOnly.Transparency = mt.tigerAlpha end

    local scale = skin.visual:GetScale()
    mt.flash = math.max(0, mt.flash - dt * 2.4)
    mt.burstT += dt
    if fx.burstSphere then
        local k = mt.burstT / 0.45
        if k < 1 and fxOn then
            local e = 1 - (1 - k) ^ 3
            fx.burstSphere.Size = Vector3.one * (0.6 + 8.5 * e) * scale
            fx.burstSphere.Transparency = 0.15 + 0.85 * k
        else
            fx.burstSphere.Transparency = 1
        end
    end
    mt.shieldAlpha += ((if fxOn then targetShield else 0) - mt.shieldAlpha) * math.min(1, dt * 5)
    if fx.shield then
        fx.shield.Transparency = if mt.shieldAlpha < 0.02 then 1 else 1 - mt.shieldAlpha * (0.55 + 0.08 * math.sin(mt.clock * 7))
    end
    mt.eyeAlpha += (targetEye - mt.eyeAlpha) * math.min(1, dt * 6)
    local eyeW = (0.10 + 0.10 * mt.eyeAlpha + 0.35 * mt.flash + 0.2 * surge) * scale * mt.eyeAlpha
    for _, b in ipairs({fx.eyeL, fx.eyeR}) do
        if b then
            b.Enabled = fxOn and mt.eyeAlpha > 0.03
            b.Width0, b.Width1 = eyeW, eyeW
        end
    end
    local pulse = 0.5 + 0.5 * math.sin(mt.clock * (if sparksOn then 14 else 3))
    local glow = 1.4 + 0.4 * pulse + 2.4 * surge + 4 * mt.flash
    for _, sa in ipairs(mt.looks) do
        pcall(function() sa.EmissiveStrength = glow end)
    end
    if fx.light then
        fx.light.Brightness = 0.6 + 0.3 * pulse + 1.8 * surge + 5 * mt.flash
        fx.light.Range = (8 + 6 * surge + 10 * mt.flash) * scale
    end
    if fx.pillar then fx.pillar.Enabled = pillarOn and fxOn end
    if fx.motes then fx.motes.Enabled = motesOn and fxOn end
    if fx.sparks then fx.sparks.Enabled = sparksOn and fxOn end
    if fx.steam then fx.steam.Enabled = steamOn and fxOn end
    for _, tr in ipairs(fx.trails) do
        if tr then tr.Enabled = trailsOn and fxOn end
    end
end

local function resetMechaTigerV2(mt: any)
    mt.form, mt.tigerAlpha, mt.shieldAlpha, mt.eyeAlpha, mt.flash, mt.burstT = "Pig", 0, 0, 0, 0, 99
    mt.fired = {}
    if mt.pigOnly then mt.pigOnly.Transparency = 0 end
    if mt.tigerOnly then mt.tigerOnly.Transparency = 1 end
    local fx = mt.fx
    if fx.shield then fx.shield.Transparency = 1 end
    if fx.burstSphere then fx.burstSphere.Transparency = 1 end
    for _, k in ipairs({"pillar", "motes", "sparks", "steam", "eyeL", "eyeR"}) do
        if fx[k] then fx[k].Enabled = false end
    end
    for _, tr in ipairs(fx.trails) do
        if tr then tr.Enabled = false end
    end
end

-- SP003 uses the shared embedded Blender tracks. Keep its effects client-side.
-- SP003 crystal highlights. Offsets are in unscaled bone space (studs).
local frostLighting = game:GetService("Lighting")
local function bindFrostLights(visual: Model, bones: {[string]: Bone})
    local mesh = visual:FindFirstChild("FrostQueenPig", true)
    if not (mesh and mesh:IsA("MeshPart")) then return nil end
    local rig: any = {mesh=mesh, nodes={}, visible=false}
    local function pin(name: string, bone: string, offset: Vector3, tint: Color3, radius: number, power: number, phase: number)
        local source = bones[bone]
        if not source then return end
        local id = "FrostPin_" .. name
        local anchor = mesh:FindFirstChild(id) :: Attachment?
        if not anchor then
            anchor = Instance.new("Attachment")
            anchor.Name = id
            anchor.Parent = mesh
        end
        local node: any = {anchor=anchor, bone=source, offset=offset, radius=radius, power=power, phase=phase}
        if power > 0 then
            local light = anchor:FindFirstChildOfClass("PointLight") or Instance.new("PointLight")
            light.Name = "IceLight"
            light.Color = tint
            light.Shadows = false
            light.Enabled = false
            light.Parent = anchor
            node.light = light
        else
            local flare = anchor:FindFirstChildOfClass("ParticleEmitter") or Instance.new("ParticleEmitter")
            flare.Name = "IceGlint"
            flare.Texture = "rbxasset://textures/glow.png"
            flare.Color = ColorSequence.new(tint)
            flare.LightEmission = 1
            flare.LightInfluence = 0
            flare.LockedToPart = true
            flare.Speed = NumberRange.new(0)
            flare.Lifetime = NumberRange.new(.54)
            flare.Rate = 5
            flare.Rotation = NumberRange.new(-18,18)
            flare.RotSpeed = NumberRange.new(-28,28)
            flare.ZOffset = .07
            flare.Transparency = NumberSequence.new({
                NumberSequenceKeypoint.new(0,1), NumberSequenceKeypoint.new(.45,.16), NumberSequenceKeypoint.new(1,1)
            })
            flare.Enabled = false
            flare.Parent = anchor
            node.flare = flare
        end
        table.insert(rig.nodes, node)
    end
    local ice = Color3.fromRGB(148,227,255)
    pin("Pearl", "Head", Vector3.new(0,-1.83,1.32), Color3.fromRGB(219,242,255), 3.18, .68, 0)
    pin("Rim", "Lift", Vector3.new(0,1.42,1.92), Color3.fromRGB(125,193,255), 3.6, 1.09, 1.6)
    pin("Tiara", "Head", Vector3.new(0,-.79,1.765), Color3.fromRGB(208,249,255), 1.05, 0, 0)
    pin("Left", "Wing_L", Vector3.new(1.17,.71,1.45), ice, .88, 0, 1.3)
    pin("Right", "Wing_R", Vector3.new(-1.17,.71,1.45), ice, .88, 0, 1.3)
    pin("Tail", "Tail", Vector3.new(.972,1.092,.132), Color3.fromRGB(174,245,255), .85, 0, 2.6)
    return rig
end

local function stepFrostLights(skin: any, enabled: boolean, lift: number, clipTime: number)
    local fx = skin.frost
    local rig = fx.lights
    if not rig then return end
    local camera = Workspace.CurrentCamera
    local distance = if camera then (camera.CFrame.Position - rig.mesh.Position).Magnitude else 0
    local near = math.clamp((65 - distance)/20, 0, 1)
    local visible = enabled and near > 0
    if not visible and not rig.visible then return end
    local hour = frostLighting.ClockTime
    local daylight = math.clamp((6 - math.abs(hour-12)) / 1.7, 0, 1)
    local scale = skin.visual:GetScale()
    local hop = if skin.currentName=="06_HappyJump" then math.max(0, 1 - math.abs(clipTime-1.62)/.72) else 0
    local energy = .52*lift*lift + .33*hop*hop
    for _, node in rig.nodes do
        if visible then
            local point = node.bone.TransformedWorldCFrame:PointToWorldSpace(node.offset * scale)
            node.anchor.Position = rig.mesh.CFrame:PointToObjectSpace(point)
            local pulse = math.sin(fx.time*2.6 + node.phase)
            if node.light then
                if scale~=rig.scale then node.light.Range=node.radius*scale end
                node.light.Brightness = node.power*(1 + .085*pulse + energy)*near*(1 - .74*daylight)
            else
                if scale~=rig.scale then node.flare.Size=NumberSequence.new(node.radius*scale) end
                node.flare.Brightness = (.72 + .22*pulse + .68*energy)*near
            end
        end
        if visible~=rig.visible then
            if node.light then
                node.light.Enabled=visible
            else
                node.flare.Enabled=visible
                if not visible then node.flare:Clear() end
            end
        end
    end
    rig.visible=visible
    if visible then rig.scale=scale end
end

local function bindFrostAura(visual: Model, bones: {[string]: Bone})
    if not visual:GetAttribute("FrostAura") then return nil end
    local state: any = {time=0, particles={}, beams={}, fired=false}
    for _, obj in visual:GetDescendants() do
        if obj.Name == "SP003_Spin" and obj:IsA("Motor6D") then state.spin=obj
        elseif obj.Name == "SP003_Runes" and obj:IsA("ImageLabel") then state.runes=obj
        elseif obj.Name == "SP003_Aurora" and obj:IsA("PointLight") then state.light=obj
        elseif obj.Name == "SP003_Ribbon" and obj:IsA("Beam") then table.insert(state.beams,obj)
        elseif obj:IsA("ParticleEmitter") and obj.Name:match("^SP003_") then
            if obj.Name=="SP003_Hearts" then state.hearts=obj end
            table.insert(state.particles,obj)
        end
    end
    state.lights = bindFrostLights(visual, bones)
    return state
end

local function stepFrostAura(skin: any, dt: number, reset: boolean?)
    local fx=skin.frost
    local on=not reset and Workspace:GetAttribute("PigSpecialEffects")~=false
    if on~=fx.enabled then
        fx.enabled=on
        for _,p in fx.particles do
            p.Enabled=on
            if not on then p:Clear() end
        end
        for _,beam in fx.beams do beam.Enabled=on end
        if fx.light then fx.light.Enabled=on end
        if fx.runes then fx.runes.ImageTransparency=if on then .12 else 1 end
    end
    if not on then
        stepFrostLights(skin, false, 0, 0)
        fx.fired=false
        if fx.spin then fx.spin.Transform=CFrame.identity end
        return
    end
    fx.time+=dt
    local t=if skin.currentTrack then skin.currentTrack.TimePosition else 0
    local lift=if skin.currentName=="01_Idle" then math.max(0,1-math.abs(t-3.1)/1.14) else 0
    stepFrostLights(skin, true, lift, t)
    if fx.spin then fx.spin.Transform=CFrame.Angles(0,fx.time*.33+.16*lift,0) end
    if fx.light then fx.light.Brightness=.69+.13*math.sin(fx.time*3)+lift*.72 end
    if fx.runes then fx.runes.ImageTransparency=.17+.05*math.sin(fx.time*3)-lift*.1 end
    local play=skin.currentName=="06_HappyJump" and t>=.68
    if play and not fx.fired and fx.hearts then fx.hearts:Emit(3) end
    fx.fired=play
end

local function bindKeyframeRig(model: Model, visual: Model)
    local ac = visual:FindFirstChildOfClass("AnimationController")
    if not ac then
        ac = Instance.new("AnimationController")
        ac.Parent = visual
    end
    local animator = ac:FindFirstChildOfClass("Animator")
    if not animator then
        animator = Instance.new("Animator")
        animator.Parent = ac
    end

    local bones: {[string]: Bone} = {}
    for _, desc in ipairs(visual:GetDescendants()) do
        if desc:IsA("Bone") then bones[desc.Name] = desc end
    end

    local tracks: {[string]: any} = {}
    local animSaves = visual:FindFirstChild("AnimSaves")
    local embedded = next(bones) ~= nil
    if animSaves then
        for _, child in ipairs(animSaves:GetChildren()) do
            if embedded and child:IsA("KeyframeSequence") then
                tracks[child.Name] = PigKeyframeTrack.new(child, bones, visual)
                continue
            end
            local animId = resolveAnimId(child)
            if animId then
                local anim = Instance.new("Animation")
                anim.Name = child.Name
                anim.AnimationId = animId
                local ok, tr = pcall(function()
                    return animator:LoadAnimation(anim)
                end)
                if ok and tr then
                    tr.Looped = if child:IsA("KeyframeSequence") then child.Loop else true
                    tr.Priority = Enum.AnimationPriority.Action
                    tracks[child.Name] = tr
                end
            end
        end
    end

    if not next(tracks) and not next(bones) then
        return nil
    end

    return {
        isKeyframeRig = true,
        model = model,
        visual = visual,
        animator = animator,
        embedded = embedded,
        tracks = tracks,
        bones = bones,
        currentName = "",
        currentTrack = nil :: any,
        phase = 0,
        amount = 0,
        faceTime = 0,
        frost = bindFrostAura(visual, bones),
        sleigh = if tracks["Transform_ToSleigh"] and tracks["Sleigh_Fly"] then bindSleigh(visual, bones, animSaves) else nil,
        mechaTiger = if tracks["Transform_Pig_To_Tiger"] and tracks["Transform_Tiger_To_Pig"] then (if visual:GetAttribute("MechaTigerVersion") == 2 then bindMechaTigerV2(visual, bones) else bindMechaTiger(visual, bones)) else nil,
    }
end
local names = {"FrontLegLeft","BackLegLeft","FrontLegRight","BackLegRight"}
local phases = {0,.25,.5,.75}
local colors = {
    Hearts=Color3.fromRGB(246,129,184), Embers=Color3.fromRGB(255,146,84),
    Snow=Color3.fromRGB(191,231,255), CrystalSparkle=Color3.fromRGB(184,147,255),
    GoldSparkle=Color3.fromRGB(255,222,124),
}

local function createEffect(mesh: MeshPart, profile: string?): ParticleEmitter?
    local color=profile and colors[profile]
    if not color then return nil end
    local anchor=Instance.new("Attachment")
    anchor.Name="BreedEffect"
    anchor.Position=Vector3.new(0,mesh.Size.Y*.29,0)
    anchor.Parent=mesh
    local effect=Instance.new("ParticleEmitter")
    effect.Enabled=false
    effect.Color=ColorSequence.new(color)
    if profile=="GoldSparkle" then
        effect.Rate=10
        effect.Lifetime=NumberRange.new(.55,1.15)
        effect.Speed=NumberRange.new(.32,.85)
        effect.Size=NumberSequence.new({
            NumberSequenceKeypoint.new(0,0),
            NumberSequenceKeypoint.new(.3,.22),
            NumberSequenceKeypoint.new(1,0),
        })
        effect.Transparency=NumberSequence.new({
            NumberSequenceKeypoint.new(0,1),
            NumberSequenceKeypoint.new(.2,.1),
            NumberSequenceKeypoint.new(1,1),
        })
        effect.SpreadAngle=Vector2.new(180,180)
        effect.LightEmission=.9
        if not mesh:FindFirstChild("GoldAuraLight") then
            local light=Instance.new("PointLight")
            light.Name="GoldAuraLight"
            light.Color=Color3.fromRGB(255,210,80)
            light.Brightness=1.2
            light.Range=9
            light.Parent=mesh
        end
    else
        effect.Rate=if profile=="Embers" then 3 else 2
        effect.Lifetime=NumberRange.new(.32,.58)
        effect.Speed=NumberRange.new(.18,.49)
        effect.Size=NumberSequence.new(.12)
        effect.Transparency=NumberSequence.new(.28,1)
        effect.SpreadAngle=Vector2.new(28,28)
        effect.LightEmission=.35
    end
    effect.Parent=anchor
    return effect
end

local function bindCustomVisual(model: Model, visual: Model)
    local root = model.PrimaryPart
    local pigBody = visual:FindFirstChild("Pig_Body", true)
    if not root or not pigBody or not pigBody:IsA("BasePart") then return nil end
    local bodyCF = pigBody.CFrame
    local baseOffset = root.CFrame:ToObjectSpace(bodyCF)
    local staticParts, wingLParts, wingRParts, legParts, auraParts = {}, {}, {}, {}, {}
    local haloPart = nil
    local wingLShoulder = Vector3.new(-0.85, 0.12, 0.22)
    local wingRShoulder = Vector3.new(0.85, 0.12, 0.22)
    local wingLArch = visual:FindFirstChild("Wing_L_Arch", true)
    if wingLArch and wingLArch:IsA("BasePart") then
        local p = bodyCF:PointToObjectSpace(wingLArch.Position)
        wingLShoulder = Vector3.new(p.X * 0.72, p.Y, p.Z)
    end
    local wingRArch = visual:FindFirstChild("Wing_R_Arch", true)
    if wingRArch and wingRArch:IsA("BasePart") then
        local p = bodyCF:PointToObjectSpace(wingRArch.Position)
        wingRShoulder = Vector3.new(p.X * 0.72, p.Y, p.Z)
    end
    for _, d in visual:GetDescendants() do
        if d:IsA("BasePart") and d ~= pigBody then
            local relCF = bodyCF:ToObjectSpace(d.CFrame)
            local n = d.Name
            if n:match("^Wing_L_") then
                table.insert(wingLParts, { part = d, relCF = relCF })
            elseif n:match("^Wing_R_") then
                table.insert(wingRParts, { part = d, relCF = relCF })
            elseif n:match("^Pig_Leg_") then
                local hipPos = Vector3.new(relCF.Position.X, relCF.Position.Y + d.Size.Y * 0.35, relCF.Position.Z)
                table.insert(legParts, { part = d, relCF = relCF, hipPos = hipPos, name = n })
            elseif n == "Pig_Aura_Halo" then
                haloPart = { part = d, relCF = relCF }
            elseif n:match("^Aura_Star_") or n:match("^Aura_Orb_") then
                table.insert(auraParts, {
                    part = d, relCF = relCF,
                    phase = math.random() * math.pi * 2,
                    speed = 0.7 + math.random() * 0.6,
                    bobAmp = 0.12 + math.random() * 0.15,
                })
            else
                table.insert(staticParts, { part = d, relCF = relCF })
            end
        end
    end
    return {
        isCustom = true, model = model, visual = visual, pigBody = pigBody,
        baseOffset = baseOffset, wingLShoulder = wingLShoulder, wingRShoulder = wingRShoulder,
        staticParts = staticParts, wingLParts = wingLParts, wingRParts = wingRParts,
        legParts = legParts, haloPart = haloPart, auraParts = auraParts,
        amount = 0, phase = 0, wingTime = 0, faceTime = 0,
    }
end

local function bindMotorCustomVisual(model: Model, visual: Model)
    local bodyMotor = visual:FindFirstChild("Pig_BodyMotor6D", true)
    if not bodyMotor or not bodyMotor:IsA("Motor6D") then return nil end

    local wingLMotor = visual:FindFirstChild("Wing_L_Motor6D", true)
    local wingRMotor = visual:FindFirstChild("Wing_R_Motor6D", true)
    local haloMotor = visual:FindFirstChild("Pig_Aura_HaloMotor6D", true)

    local legMotors = {}
    for _, tag in ipairs({"FL", "FR", "BL", "BR"}) do
        local m = visual:FindFirstChild("Pig_Leg_" .. tag .. "Motor6D", true)
        if m and m:IsA("Motor6D") then
            table.insert(legMotors, {
                motor = m,
                diagA = (tag == "FL" or tag == "BR"),
            })
        end
    end

    local auraMotors = {}
    for _, d in ipairs(visual:GetDescendants()) do
        if d:IsA("Motor6D") and (d.Name:match("^Aura_Star_") or d.Name:match("^Aura_Orb_")) then
            table.insert(auraMotors, {
                motor = d,
                phase = math.random() * math.pi * 2,
                speed = 0.8 + math.random() * 0.6,
                bobAmp = 0.09 + math.random() * 0.11,
            })
        end
    end

    local effect = nil
    local bodyPart = visual:FindFirstChild("Pig_Body", true)
    if bodyPart then
        effect = bodyPart:FindFirstChildWhichIsA("ParticleEmitter", true)
    end

    return {
        isMotorCustom = true,
        model = model,
        visual = visual,
        bodyMotor = bodyMotor,
        wingLMotor = if wingLMotor and wingLMotor:IsA("Motor6D") then wingLMotor else nil,
        wingRMotor = if wingRMotor and wingRMotor:IsA("Motor6D") then wingRMotor else nil,
        haloMotor = if haloMotor and haloMotor:IsA("Motor6D") then haloMotor else nil,
        legMotors = legMotors,
        auraMotors = auraMotors,
        effect = effect,
        amount = 0,
        phase = 0,
        wingTime = 0,
        faceTime = 0,
    }
end

function Skin.Bind(model: Model)
    local custom = model:FindFirstChild("CustomPigVisual")
    if not custom then
        for _, child in ipairs(model:GetChildren()) do
            if child:IsA("Model") and child:GetAttribute("CustomPigVisual") == true then
                custom = child
                break
            end
        end
    end
    if custom and custom:IsA("Model") then
        if custom:FindFirstChild("Pig_BodyMotor6D", true) then
            return bindMotorCustomVisual(model, custom)
        end
        return bindCustomVisual(model, custom)
    end
    -- Support new Blender GLB skinned-bone pig models (P001, P021, etc.) with AnimSaves / Bone rigs!
    for _, child in ipairs(model:GetChildren()) do
        if child:IsA("Model") and (child:FindFirstChild("AnimSaves") or child:FindFirstChildWhichIsA("Bone", true)) then
            local bound = bindKeyframeRig(model, child)
            if bound then return bound end
        end
    end
    local mesh = model:FindFirstChild("BlenderSkin")
    if not mesh or not mesh:IsA("MeshPart") then return nil end
    local bones = {}
    local axes = {}
    for _, node in mesh:GetDescendants() do
        if node:IsA("Bone") then
            bones[node.Name] = node
            axes[node.Name] = node.WorldCFrame.Rotation:ToObjectSpace(mesh.CFrame.Rotation)
        end
    end
    local upper,shin=bones.FrontLegLeft,bones.ShinFrontLegLeft
    if not upper or not shin then return nil end
    local scale=(upper.WorldPosition-shin.WorldPosition).Magnitude/.32
    if scale<=0 then return nil end
    local id=model:GetAttribute("BreedId")
    local breed=if type(id)=="string" then Registry.ById[id] else nil
    local effect=createEffect(mesh,if breed then breed.SpecialEffects else nil)
    local lidOpenings={}
    for _,side in {"L","R"} do
        local top,bottom=bones["UpperEyelid_"..side],bones["LowerEyelid_"..side]
        if top and bottom then
            lidOpenings[side]=mesh.CFrame:VectorToObjectSpace(top.WorldPosition-bottom.WorldPosition).Y
        end
    end
    local blinkRandom=Random.new()
    return {mesh=mesh,bones=bones,axes=axes,baseScale=scale,baseHeight=mesh.Size.Y,model=model,amount=0,phase=0,wingTime=0,
        breed=id,effect=effect,lidOpenings=lidOpenings,faceTime=0,
        blinkRandom=blinkRandom,nextBlink=blinkRandom:NextNumber(1.4,5.7)}
end

function Skin.Reset(skin)
    if not skin then return end
    if skin.isMotorCustom then
        skin.bodyMotor.Transform = CFrame.identity
        if skin.wingLMotor then skin.wingLMotor.Transform = CFrame.identity end
        if skin.wingRMotor then skin.wingRMotor.Transform = CFrame.identity end
        if skin.haloMotor then skin.haloMotor.Transform = CFrame.identity end
        for _, item in ipairs(skin.legMotors) do item.motor.Transform = CFrame.identity end
        for _, item in ipairs(skin.auraMotors) do item.motor.Transform = CFrame.identity end
        if skin.effect then skin.effect.Enabled = false end
        skin.amount, skin.phase = 0, 0
        return
    end
    if skin.isKeyframeRig then
        if skin.currentTrack then
            skin.currentTrack:Stop(0.1)
            skin.currentTrack = nil
        end
        skin.currentName = ""
        if skin.frost then stepFrostAura(skin, 0, true) end
        skin.aeroJetIndex, skin.aeroShowActive = nil, nil
        if skin.sleigh then
            sleighApplyForm(skin.sleigh, "Pig")
            skin.sleigh.flash, skin.sleigh.ringsOn, skin.sleigh.ringAlpha = 0, false, 0
            skin.sleigh.flyHeight, skin.sleigh.flyX, skin.sleigh.flyZ, skin.sleigh.flyYaw, skin.sleigh.flyPitch, skin.sleigh.flyRoll = 0, 0, 0, 0, 0, 0
            if skin.sleigh.rings then skin.sleigh.rings.Transparency = 1 end
        end
        if skin.mechaTiger and skin.mechaTiger.v2 then
            resetMechaTigerV2(skin.mechaTiger)
        elseif skin.mechaTiger then
            local mt = skin.mechaTiger
            mt.form, mt.armorAlpha, mt.pawsAlpha, mt.flash = "Pig", 0, 0, 0
            mt.lockFired, mt.roarFired = false, false
            if mt.tigerArmor then mt.tigerArmor.Transparency = 1 end
            if mt.tigerPaws then mt.tigerPaws.Transparency = 1 end
            if mt.energyCore then mt.energyCore.Color = Color3.fromRGB(45, 220, 255) end
            if mt.fx.sparks then mt.fx.sparks.Enabled = false end
            if mt.fx.steam then mt.fx.steam.Enabled = false end
            for _, b in ipairs(mt.fx.trails) do b.Enabled = false end
        end
        updateAeroExhaust(skin, nil)
        ShowFX.Reset(skin) -- [Limited FX+SFX 2026-12-09]
        for _, bone in pairs(skin.bones) do
            bone.Transform = CFrame.identity
        end
        skin.amount, skin.phase = 0, 0
        return
    end
    if skin.isCustom then
        local root = skin.model.PrimaryPart
        if root then
            local bodyCF = root.CFrame * skin.baseOffset
            skin.pigBody.CFrame = bodyCF
            for _, list in {skin.staticParts, skin.wingLParts, skin.wingRParts, skin.legParts, skin.auraParts} do
                for _, item in list do item.part.CFrame = bodyCF * item.relCF end
            end
            if skin.haloPart then skin.haloPart.part.CFrame = bodyCF * skin.haloPart.relCF end
        end
        skin.amount, skin.phase = 0, 0
        return
    end
    for _, bone in skin.bones do bone.Transform = CFrame.identity end
    if skin.effect then skin.effect.Enabled=false end
    skin.amount, skin.phase = 0, 0
end

local function transform(skin, name, rotation, up, forward)
    local bone = skin.bones[name]
    local basis = skin.axes[name]
    if bone and basis then
        bone.Transform = CFrame.new(basis:VectorToWorldSpace(Vector3.new(0,up or 0,-(forward or 0))))
            * basis * rotation * basis:Inverse()
    end
end

local function easeLid(value: number): number
    local t=math.clamp(value,0,1)
    return t*t*(3-2*t)
end

local function lidAmount(clip: string, t: number, blinkTime: number): number
    if clip=="Sleep" then return 1 end
    if clip=="LieDown" or clip=="SleepEyes" then return easeLid(t/.60) end
    if clip=="WakeUp" then return 1-easeLid(t/.51) end
    if clip=="HappyEyes" or clip=="Happy" then
        return easeLid(t/.19)*(1-easeLid((t-.46)/.25))
    end
    if clip=="SlowBlink" then
        return easeLid(t/.46)*(1-easeLid((t-.60)/.40))
    end
    local elapsed=if clip=="Blink" then t else blinkTime
    return easeLid(elapsed/.13)*(1-easeLid((elapsed-.15)/.17))
end

function Skin.Step(skin, clip, pose, speed, time, dt, seed, level)
    if not skin then return end
    if skin.isMotorCustom then
        local sd = seed or 0
        local run = clip == "Run" or clip == "ShowerRun"
        local moving = run or clip == "Walk" or clip == "Turn" or clip == "Stop" or (speed and speed > 0.35)
        local spd = speed or 0
        local weight = if moving then math.clamp(spd / 0.9, 0, 1) else 0
        skin.amount += (weight - skin.amount) * (1 - math.exp(-13 * dt))
        skin.phase = (skin.phase + (if moving then math.max(spd, 1.2) * 0.68 / 0.36 else 0) * dt) % 1
        skin.faceTime += dt

        if skin.effect then
            skin.effect.Enabled = Workspace:GetAttribute("PigSpecialEffects") ~= false
        end

        local hoverLift = if run or clip == "Happy" then 0.38 + math.sin(skin.faceTime * 3.4) * 0.14
            elseif moving then math.abs(math.sin(skin.phase * math.pi * 2)) * 0.08
            else math.sin(skin.faceTime * 2.2 + sd) * 0.06
        local pitch = if run then math.rad(-6) else math.sin(skin.faceTime * 2.2 + sd) * math.rad(2.2)
        skin.bodyMotor.Transform = CFrame.new(0, hoverLift, 0) * CFrame.Angles(pitch, 0, 0)

        local flapRate = if run or clip == "Happy" then 12.0 elseif moving then 7.5 else 4.5
        local flapAmp = if run or clip == "Happy" then math.rad(26) elseif moving then math.rad(16) else math.rad(10)
        skin.wingTime += dt * flapRate
        local flap = math.sin(skin.wingTime) * flapAmp
        if skin.wingLMotor then
            local sgn = if skin.wingLMotor.C0.Position.X >= 0 then 1 else -1
            skin.wingLMotor.Transform = CFrame.Angles(0, 0, sgn * flap)
        end
        if skin.wingRMotor then
            local sgn = if skin.wingRMotor.C0.Position.X >= 0 then 1 else -1
            skin.wingRMotor.Transform = CFrame.Angles(0, 0, sgn * flap)
        end

        for _, item in ipairs(skin.legMotors) do
            local gaitSign = if item.diagA then 1 else -1
            local swing = math.sin(skin.phase * math.pi * 2) * math.rad(26) * gaitSign * skin.amount
            item.motor.Transform = CFrame.Angles(swing, 0, 0)
        end

        if skin.haloMotor then
            skin.haloMotor.Transform = CFrame.new(0, math.sin(skin.faceTime * 2.4 + sd) * 0.05, 0)
                * CFrame.Angles(0, 0, math.sin(skin.faceTime * 1.4 + sd) * math.rad(6))
        end

        for _, item in ipairs(skin.auraMotors) do
            local bob = math.sin(skin.faceTime * 2.2 * item.speed + item.phase) * item.bobAmp
            local spin = skin.faceTime * 1.1 * item.speed + item.phase
            item.motor.Transform = CFrame.new(0, bob, 0) * CFrame.Angles(0, spin, 0)
        end
        return
    end
    if skin.isKeyframeRig then
        local run = clip == "Run" or clip == "ShowerRun"
        local moving = run or clip == "Walk" or clip == "Turn" or clip == "Stop" or (speed and speed > 0.35)
        local effectiveClip = if moving and not run and clip == "Idle" then "Walk" else clip
        if skin.sleigh then
            stepSleigh(skin, effectiveClip, speed, time, dt)
            ShowFX.Step(skin, dt) -- [Limited FX+SFX 2026-12-09]
            return
        end
        if skin.mechaTiger then
            if skin.mechaTiger.v2 then
                stepMechaTigerV2(skin, effectiveClip, speed, time, dt)
                ShowFX.Step(skin, dt) -- [Limited FX+SFX 2026-12-09]
                return
            end
            stepMechaTiger(skin, effectiveClip, speed, time, dt)
            ShowFX.Step(skin, dt) -- [Limited FX+SFX 2026-12-09]
            return
        end
        if next(skin.tracks) then
            -- If a one-shot action (like NinjaSlash/ShurikenThrow/DashFlip) is actively playing, let it finish cleanly!
            local cur = skin.currentTrack
            local isAero = skin.tracks["10_TransformToJet"] ~= nil
            local aeroName = if isAero then selectAeroClip(skin, effectiveClip, dt) else nil
            local holdingOneShot = not isAero and cur and cur.IsPlaying and not cur.Looped and not moving
            if not holdingOneShot then
                local chosenName, chosenTrack = pickTrack(skin.tracks,
                    if aeroName then {aeroName, "01_Idle"} elseif skin.embedded and skin.tracks[effectiveClip]
                    then {effectiveClip} else mapClipToCandidates(effectiveClip))
                if chosenTrack and chosenName then
                    if skin.currentTrack ~= chosenTrack or not chosenTrack.IsPlaying then
                        if skin.currentTrack and skin.currentTrack ~= chosenTrack then
                            skin.currentTrack:Stop(0.16)
                        end
                        skin.currentTrack = chosenTrack
                        skin.currentName = chosenName
                        chosenTrack:Play(0.14)
                    end
                    -- Scale Walk/Run playback speed smoothly to match actual farm movement speed!
                    if chosenName == "02_Walk" then
                        chosenTrack:AdjustSpeed(math.clamp((speed or 2.2) / 2.6, 0.55, 1.85))
                    elseif chosenName == "03_Run" or chosenName == "03_NinjaRun" then
                        chosenTrack:AdjustSpeed(math.clamp((speed or 4.0) / 3.8, 0.75, 1.85))
                    else
                        chosenTrack:AdjustSpeed(1.0)
                    end
                end
            end
            local activeTrack = skin.currentTrack
            if type(activeTrack) == "table" then activeTrack:Step(dt) end
            if skin.frost then stepFrostAura(skin, dt) end
            if isAero then updateAeroExhaust(skin, skin.currentName) end
            ShowFX.Step(skin, dt) -- [Limited FX+SFX 2026-12-09]
            return
        end
        -- Procedural Bone fallback (works even in published live servers without uploaded Animation IDs!)
        local weight = if moving then math.clamp((speed or 0) / 0.8, 0, 1) else 0
        skin.amount += (weight - skin.amount) * (1 - math.exp(-13 * dt))
        skin.phase = (skin.phase + (if moving then math.max(speed or 1.5, 1.2) * 0.65 else 0) * dt) % 1
        skin.faceTime += dt
        local tPhase = skin.phase * math.pi * 2
        local bBody = skin.bones.Body
        if bBody then
            local bob = if moving then math.abs(math.sin(tPhase)) * 0.08 * skin.amount else math.sin(skin.faceTime * 3.0 + seed) * 0.025
            bBody.Transform = CFrame.new(0, bob, 0) * CFrame.Angles(0, 0, math.sin(tPhase) * math.rad(4) * skin.amount)
        end
        local swing = math.sin(tPhase) * math.rad(if run then 44 else 32) * skin.amount
        if skin.bones.Leg_FL then skin.bones.Leg_FL.Transform = CFrame.Angles(swing, 0, 0) end
        if skin.bones.Leg_BR then skin.bones.Leg_BR.Transform = CFrame.Angles(swing, 0, 0) end
        if skin.bones.Leg_FR then skin.bones.Leg_FR.Transform = CFrame.Angles(-swing, 0, 0) end
        if skin.bones.Leg_BL then skin.bones.Leg_BL.Transform = CFrame.Angles(-swing, 0, 0) end
        if skin.bones.Tail then skin.bones.Tail.Transform = CFrame.Angles(0, math.sin(skin.faceTime * 8 + seed) * math.rad(20), 0) end
        return
    end
    if skin.isCustom then
        local root = skin.model.PrimaryPart
        if not root then return end
        local run = clip == "Run" or clip == "ShowerRun"
        local moving = run or clip == "Walk" or clip == "Turn" or clip == "Stop"
        local weight = if moving then math.clamp(speed / 0.9, 0, 1) else 0
        skin.amount += (weight - skin.amount) * (1 - math.exp(-13 * dt))
        skin.phase = (skin.phase + (if moving then speed * 0.68 / 0.36 else 0) * dt) % 1
        skin.faceTime += dt

        local hoverLift = if run or clip == "Happy" then 0.55 + math.sin(skin.faceTime * 3.2) * 0.16
            elseif moving then math.abs(math.sin(skin.phase * math.pi * 2)) * 0.10
            else math.sin(skin.faceTime * 2.2 + seed) * 0.08
        local pitch = if run then math.rad(-7) else math.sin(skin.faceTime * 2.2 + seed) * math.rad(2.5)
        local bodyCF = root.CFrame * skin.baseOffset * CFrame.new(0, hoverLift, 0) * CFrame.Angles(pitch, 0, 0)
        skin.pigBody.CFrame = bodyCF

        for _, item in skin.staticParts do
            item.part.CFrame = bodyCF * item.relCF
        end

        local flapRate = if run or clip == "Happy" then 12.0 elseif moving then 7.5 else 4.5
        local flapAmp = if run or clip == "Happy" then math.rad(30) elseif moving then math.rad(18) else math.rad(10)
        skin.wingTime += dt * flapRate
        local flap = math.sin(skin.wingTime) * flapAmp
        local leftPivot = CFrame.new(skin.wingLShoulder) * CFrame.Angles(0, 0, -flap) * CFrame.new(-skin.wingLShoulder)
        local rightPivot = CFrame.new(skin.wingRShoulder) * CFrame.Angles(0, 0, flap) * CFrame.new(-skin.wingRShoulder)
        for _, item in skin.wingLParts do item.part.CFrame = bodyCF * leftPivot * item.relCF end
        for _, item in skin.wingRParts do item.part.CFrame = bodyCF * rightPivot * item.relCF end

        for _, item in skin.legParts do
            local diagA = item.name == "Pig_Leg_FL" or item.name == "Pig_Leg_BR"
            local gaitSign = if diagA then 1 else -1
            local swing = math.sin(skin.phase * math.pi * 2) * math.rad(24) * gaitSign * skin.amount
            local legPivot = CFrame.new(item.hipPos) * CFrame.Angles(swing, 0, 0) * CFrame.new(-item.hipPos)
            item.part.CFrame = bodyCF * legPivot * item.relCF
        end

        if skin.haloPart then
            local haloRot = CFrame.Angles(0, 0, math.sin(skin.faceTime * 1.4) * math.rad(6))
            skin.haloPart.part.CFrame = bodyCF * haloRot * skin.haloPart.relCF
        end

        for _, item in skin.auraParts do
            local orbitYaw = skin.faceTime * 0.45 * item.speed + item.phase * 0.1
            local bob = math.sin(skin.faceTime * 2.2 * item.speed + item.phase) * item.bobAmp
            local orbitCF = CFrame.new(0, bob, 0) * CFrame.Angles(0, orbitYaw, 0)
            item.part.CFrame = bodyCF * orbitCF * item.relCF
            item.part.Transparency = 0.05 + 0.35 * (0.5 + 0.5 * math.sin(skin.faceTime * 4.5 + item.phase))
        end
        return
    end
    if skin.effect then
        local quality=UserSettings().GameSettings.SavedQualityLevel.Value
        local isGold=skin.breed=="P020"
        skin.effect.Enabled=(isGold or level==3) and Workspace:GetAttribute("PigSpecialEffects")~=false
            and (quality==0 or quality>=4 or isGold)
    end
    local run = clip=="Run" or clip=="ShowerRun"
    local moving = run or clip=="Walk" or clip=="Turn" or clip=="Stop"
    local ratio = skin.mesh.Size.Y / skin.baseHeight
    local scale = skin.baseScale * ratio
    local look = Looks[skin.model:GetAttribute("GrowthStage")] or Looks.Adult
    local weight = if moving then math.clamp(speed/.9,0,1) else 0
    skin.amount += (weight-skin.amount)*(1-math.exp(-13*dt))
    local length = .32*scale
    local stride = (if run then .50 else .36)*scale
    local stance = if run then .56 else .68
    skin.phase = (skin.phase + (if moving then speed*stance/stride else 0)*dt)%1
    local poseY=math.clamp(pose.Body.Position.Y*skin.model:GetScale(),-.40*scale,.12*scale)
    local baseDrop=math.max(0,-poseY)
    local drop=(if run then .060 else .037)*scale*skin.amount+baseDrop
    local air=math.max(0,pose.Air)*skin.model:GetScale()
    for i,name in names do
        local offset = if run then (if i==1 or i==4 then 0 else .5) else phases[i]
        local step = (skin.phase+offset)%1
        local z, lift
        if step<stance then
            z=stride*(step/stance-.5)
            lift=0
        else
            local t=(step-stance)/(1-stance)
            z=stride*(.5-t*t*(3-2*t))
            lift=(if run then .20 else .12)*scale*math.sin(math.pi*t)^2
        end
        z*=skin.amount
        lift*=skin.amount
        local down=math.max(length*.40,2*length-drop-lift)
        local bend=(if i==1 or i==3 then -1 else 1)*2*math.acos(math.clamp(math.sqrt(z*z+down*down)/(2*length),0,1))
        local hip=math.atan2(-z,down)-bend/2
        transform(skin,name,CFrame.Angles(hip,0,0),air-drop)
        transform(skin,"Shin"..name,CFrame.Angles(bend,0,0))
        transform(skin,"Hoof"..name,CFrame.Angles(-hip-bend,0,0))
    end
    local beat=math.sin(skin.phase*math.pi*4)
    transform(skin,"Spine",CFrame.identity,air+poseY+.012*beat*skin.amount)
    transform(skin,"Body",pose.Body.Rotation)
    transform(skin,"Head",pose.Head.Rotation*CFrame.Angles(.034*beat*skin.amount,0,0))
    if next(skin.lidOpenings) then
        skin.faceTime += dt
        local blinkTime=skin.faceTime-skin.nextBlink
        if blinkTime>.32 then
            skin.nextBlink=skin.faceTime+skin.blinkRandom:NextNumber(3.2,7.2)
        end
        local closed=lidAmount(clip,time,blinkTime)
        for side, aperture in skin.lidOpenings do
            local advance=.139*scale*closed
            aperture *= ratio
            transform(skin,"UpperEyelid_"..side,CFrame.identity,-aperture*.63*closed,advance)
            transform(skin,"LowerEyelid_"..side,CFrame.identity,aperture*.42*closed,advance)
        end
    end
    transform(skin,"TailCurl",pose.Tail.Rotation*CFrame.Angles(.075*math.sin(time*4*look.Tail+seed),0,0))
    if skin.bones.WingLeft and skin.bones.WingRight then
        local bee=skin.breed=="P016"
        local golden=skin.breed=="P020"
        if golden then
            local rate=if run or clip=="Happy" then 11.5 elseif moving then 7.5 else 4.5
            local amp=if run or clip=="Happy" then .44 elseif moving then .30 else .18
            skin.wingTime += dt*rate
            local flap=math.sin(skin.wingTime)*amp
            transform(skin,"WingLeft",CFrame.Angles(0,0,flap))
            transform(skin,"WingRight",CFrame.Angles(0,0,-flap))
        else
            skin.wingTime += dt*(if bee then 28 elseif clip=="Happy" then 12 else 5)
            local flap=math.sin(skin.wingTime)*(if bee then .34 elseif clip=="Happy" then .38 else .15)
            transform(skin,"WingLeft",CFrame.Angles(0,0,flap))
            transform(skin,"WingRight",CFrame.Angles(0,0,-flap))
        end
    end
    local twitch=if clip=="EarTwitch" then .24*math.sin(time*18) else .045*math.sin(time*2.9+seed)
    if skin.breed=="P008" then
        twitch += .12*skin.amount*math.sin(skin.phase*math.pi*2)
    end
    transform(skin,"EarLeft",CFrame.Angles(twitch,0,.4*twitch))
    transform(skin,"EarRight",CFrame.Angles(-twitch,0,.4*twitch))
    if clip=="Eat" or clip=="Drink" or clip=="Bathing" then
        transform(skin,"Jaw",CFrame.Angles(.12*math.sin(time*10),0,0))
    else
        transform(skin,"Jaw",CFrame.identity)
    end
end

return Skin
