-- Copy of the P021 block added to ReplicatedStorage.Shared.Modules.ImportedPigSkin (2026-12-09, TeamCreate v490).
-- Inserted right above `local function bindKeyframeRig`, plus two one-line hooks:
--   in bindKeyframeRig's return table:   celestial = bindCelestialAura(visual, bones),
--   in Skin.Step after activeTrack:Step(dt):   if skin.celestial then stepCelestialAura(skin, dt) end
-- Original module: ServerStorage.Backups.P021Install_2026-12-09.ImportedPigSkin

-- [P021 Celestial Aura 2026-12-09] หมู P021 Celestial Star Princess: หมุนวงโคจร/ดาว/วงเวทย์บนพื้น ที่ skin กับ bone Aura_*
-- แกนหมุน (แกนของ bone = แกน Blender) มาจาก P021_Export.json ; turns = ทิศหมุน
local CELESTIAL_SPIN = {
    Aura_Ring_A = {Vector3.new(0.18994, -0.40674, 0.89358), 0.20},
    Aura_Ring_B = {Vector3.new(0.53039, -0.61227, 0.58635), -0.20},
    Aura_Ring_C = {Vector3.new(-0.68678, -0.40090, 0.60631), 0.20},
    Aura_Ring_D = {Vector3.new(-0.10324, -0.15643, 0.98228), -0.14},
    Aura_Stars = {Vector3.new(0, 0, 1), 0.05},
    Aura_Ground = {Vector3.new(0, 0, 1), 0.10},
} -- {แกน, รอบต่อวินาที}

local function bindCelestialAura(visual: Model, bones: {[string]: Bone})
    if not bones.Aura_Ring_A then return nil end
    local spin = {}
    for name, v in pairs(CELESTIAL_SPIN) do
        if bones[name] then table.insert(spin, {bone = bones[name], axis = v[1].Unit, rate = v[2] * math.pi * 2}) end
    end
    local consts = {}
    for i = 0, 3 do
        local b = bones["Aura_Const_" .. i]
        if b then table.insert(consts, {bone = b, phase = i * 1.3}) end
    end
    local auraParts, emitters = {}, {}
    for _, d in ipairs(visual:GetDescendants()) do
        if d:IsA("BasePart") and (d:GetAttribute("P021Aura") or d.Name == "P021_AuraVolume") then
            d.CanQuery = false
            if d:GetAttribute("P021Aura") then table.insert(auraParts, {part = d, base = d.Transparency}) end
        elseif d:IsA("ParticleEmitter") and d.Name:match("^P021_") then
            table.insert(emitters, d)
        end
    end
    local vol = visual:FindFirstChild("P021_AuraVolume")
    return {
        t = math.random() * 10, spin = spin, consts = consts, auraParts = auraParts, emitters = emitters,
        light = vol and vol:FindFirstChildOfClass("PointLight"), on = true,
    }
end

local function stepCelestialAura(skin, dt: number)
    local ca = skin.celestial
    ca.t += dt
    local on = Workspace:GetAttribute("PigSpecialEffects") ~= false
    if on ~= ca.on then
        ca.on = on
        for _, item in ipairs(ca.auraParts) do item.part.Transparency = if on then item.base else 1 end
        for _, e in ipairs(ca.emitters) do e.Enabled = on end
        if ca.light then ca.light.Enabled = on end
    end
    if not on then return end
    local t = ca.t
    for _, s in ipairs(ca.spin) do
        s.bone.Transform = CFrame.fromAxisAngle(s.axis, t * s.rate)
    end
    local scale = skin.visual:GetScale()
    for _, c in ipairs(ca.consts) do
        c.bone.Transform = CFrame.new(0, 0, math.sin(t * 1.6 + c.phase) * 0.08 * scale)
    end
    if ca.light then
        ca.light.Brightness = 1.6 + 0.4 * math.sin(t * 2.6)
    end
end
