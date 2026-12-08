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
