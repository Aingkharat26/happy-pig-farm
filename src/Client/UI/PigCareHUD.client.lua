local Players = game:GetService("Players")
local Replicated = game:GetService("ReplicatedStorage")
local Collection = game:GetService("CollectionService")
local TweenService = game:GetService("TweenService")
local Debris = game:GetService("Debris")
local UserInputService = game:GetService("UserInputService")
local ProximityPromptService = game:GetService("ProximityPromptService")

local player = Players.LocalPlayer
local shared = Replicated.Shared
local tr = require(shared.Config.PigInformationText)
local Config = require(shared.Config.PigCareConfig)
local FoodPieces = require(shared.Modules.FoodPieces) -- [Feeding 2026-12-08] ชิ้นอาหารแยกตามชนิด
local Tag = require(shared.Config.PigConfig).Tag

local remotes = Replicated:WaitForChild("Remotes")
local remote = remotes:WaitForChild("PigCareStation") :: RemoteFunction
local feedback = remotes:WaitForChild("PigCareFeedback") :: RemoteEvent
local pourFxEvent = remotes:WaitForChild("PigTroughPourFX") :: RemoteEvent
local openUiEvent = remotes:WaitForChild("PigTroughOpenUI") :: RemoteEvent

local gui = player:WaitForChild("PlayerGui")

local function isOtherFarmPrompt(prompt: ProximityPrompt): boolean
    local pFarmId = prompt:GetAttribute("FarmId")
    if pFarmId == nil then return false end
    local myFarmId = player:GetAttribute("FarmId")
    return myFarmId == nil or pFarmId ~= myFarmId
end

ProximityPromptService.PromptShown:Connect(function(prompt)
    if isOtherFarmPrompt(prompt) then
        prompt.Enabled = false
    end
end)

local function syncFarmPromptVisibility()
    for _, inst in ipairs(workspace:GetDescendants()) do
        if inst:IsA("ProximityPrompt") and inst:GetAttribute("FarmId") ~= nil then
            if isOtherFarmPrompt(inst) then
                inst.Enabled = false
            elseif inst.Name == "OpenTroughUI" then
                inst.Enabled = true
            end
        end
    end
end
player:GetAttributeChangedSignal("FarmId"):Connect(syncFarmPromptVisibility)
task.defer(syncFarmPromptVisibility)
local C = Color3.fromRGB
local V, CF = Vector3.new, CFrame.new

local function isEn(): boolean
    return player:GetAttribute("PigUILanguage") == "en"
end
local function L(th: string, en: string): string
    return if isEn() then en else th
end
local function text(key: string): string
    return tr(key, player:GetAttribute("PigUILanguage") or "th")
end

local function corner(o: Instance, r: number)
    local c = Instance.new("UICorner")
    c.CornerRadius = UDim.new(0, r)
    c.Parent = o
end
local function applyLangFont(inst: Instance)
    if not (inst:IsA("TextLabel") or inst:IsA("TextButton") or inst:IsA("TextBox")) then return end
    local enName = inst:GetAttribute("_EnFont") :: string?
    if not enName then
        enName = inst.Font.Name
        inst:SetAttribute("_EnFont", enName)
    end
    if not isEn() then
        local thPref = inst:GetAttribute("_ThFont") :: string?
        inst.Font = if thPref == "GothamBlack" then Enum.Font.GothamBlack else Enum.Font.GothamBold
    elseif enName then
        local ok, f = pcall(function() return (Enum.Font :: any)[enName] end)
        if ok and f then inst.Font = f end
    end
end
local function fitText(lbl: TextLabel | TextButton, minSz: number, maxSz: number)
    lbl:SetAttribute("_BaseMin", minSz)
    lbl:SetAttribute("_BaseMax", maxSz)
    local isTh = not isEn()
    lbl.TextScaled = true
    local lim = lbl:FindFirstChildOfClass("UITextSizeConstraint")
    if not lim then
        lim = Instance.new("UITextSizeConstraint")
        lim.Parent = lbl
    end
    lim.MinTextSize = if isTh then math.min(maxSz, minSz + 1) else minSz
    lim.MaxTextSize = if isTh then math.round(maxSz * 1.2) else maxSz
end
local function addStroke(o: Instance, col: Color3, thick: number, mode: Enum.ApplyStrokeMode?)
    local s = Instance.new("UIStroke")
    s.Color = col
    s.Thickness = thick
    if mode then s.ApplyStrokeMode = mode end
    s.Parent = o
    return s
end

-- ============================================================================
-- 3D POURING ANIMATION SYSTEM (Blender Stylized Feed Bucket & Watering Can + 60fps Water Beams!)
-- ============================================================================
local RunService = game:GetService("RunService")
local fxFolder = Replicated:WaitForChild("PigShowerFX", 10)
local WATER_BEAM_TEX = "rbxassetid://81358746261101"
local BUBBLE_TEX = "rbxassetid://104774186898746"
local S_PROP = 1 / 0.28

local function getCareAnim()
    local ps = player:FindFirstChild("PlayerScripts")
    local ctrl = ps and ps:FindFirstChild("Controllers")
    local mod = ctrl and ctrl:FindFirstChild("CareAnimationController")
    if mod and mod:IsA("ModuleScript") then
        local ok, m = pcall(require, mod)
        if ok then return m end
    end
    return nil
end

local function clonePropMesh(modelName: string): MeshPart?
    if not fxFolder then return nil end
    local m = fxFolder:FindFirstChild(modelName)
    if not m then return nil end
    local mp = m:FindFirstChildWhichIsA("MeshPart", true)
    if not mp then return nil end
    local c = mp:Clone()
    c.Anchored = true
    c.CanCollide = false
    c.CanTouch = false
    c.CanQuery = false
    c.CastShadow = true
    return c
end

local function spawnWaterRipple(part: BasePart, offset: Vector3?)
    local pos = part.Position + (offset or V(0, 0.16, 0))
    local care = getCareAnim()
    if care and care.SpawnRipple then
        care.SpawnRipple(pos, 0.24, 1.35, 0.58)
        return
    end
    local ring = Instance.new("Part")
    ring.Name = "LocalWaterRipple"
    ring.Shape = Enum.PartType.Cylinder
    ring.Size = V(0.03, 0.45, 0.45)
    ring.Color = C(196, 242, 255)
    ring.Material = Enum.Material.Neon
    ring.Transparency = 0.35
    ring.Anchored = true
    ring.CanCollide = false
    ring.CanTouch = false
    ring.CanQuery = false
    ring.CastShadow = false
    ring.CFrame = CF(pos) * CFrame.Angles(0, 0, math.pi / 2)
    ring.Parent = workspace
    TweenService:Create(ring, TweenInfo.new(0.55, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
        Size = V(0.02, 2.8, 2.8),
        Transparency = 1,
    }):Play()
    Debris:AddItem(ring, 0.58)
end

local function playSoundAt(pos: Vector3, soundId: string, vol: number, speed: number?)
    local anchor = Instance.new("Part")
    anchor.Size = V(0.2, 0.2, 0.2)
    anchor.CFrame = CF(pos)
    anchor.Anchored = true
    anchor.Transparency = 1
    anchor.CanCollide = false
    anchor.CanQuery = false
    anchor.Parent = workspace
    local s = Instance.new("Sound")
    s.SoundId = soundId
    s.Volume = vol
    s.PlaybackSpeed = speed or 1
    s.RollOffMaxDistance = 55
    s.Parent = anchor
    s:Play()
    Debris:AddItem(anchor, 2.2)
end

-- ท่าเทแบบเดิม (ถังตัก + เม็ดอาหาร 26 เม็ด) — ใช้เมื่ออาหารไม่มี FoodVisual
local function playFoodPour3DLegacy(foodPart: BasePart, tierId: string)
    -- [Feeding 2026-12-08] รองรับอาหาร 10 ชนิด (Config.FoodMenu) + tier เดิม
    local tier = (Config.FoodMenu and Config.FoodMenu[tierId]) or Config.FeedTiers[tierId] or Config.FeedTiers.Standard
    local fxModel = Instance.new("Model")
    fxModel.Name = "FoodPourFX"
    fxModel.Parent = workspace

    -- Hover above the trough side facing the farm center, using our Blender-sculpted SM_FeedScoopBucket!
    local hoverCF = foodPart.CFrame * CF(0, 4.1, -1.7)
    local bucket = clonePropMesh("FeedScoopBucket")
    local pivot: BasePart
    if bucket then
        bucket.Name = "StylizedFeedBucket"
        bucket.Size = bucket.Size * (S_PROP * 0.95)
        bucket.CFrame = hoverCF * CF(0, 1.5, 0)
        bucket.Parent = fxModel
        pivot = bucket
    else
        local fallback = Instance.new("Part")
        fallback.Name = "BucketPivot"
        fallback.Shape = Enum.PartType.Cylinder
        fallback.Size = V(2.0, 1.85, 1.85)
        fallback.Color = C(176, 114, 62)
        fallback.Material = Enum.Material.WoodPlanks
        fallback.Anchored = true
        fallback.CanCollide = false
        fallback.CanQuery = false
        fallback.CFrame = hoverCF * CF(0, 1.5, 0) * CFrame.Angles(0, 0, math.pi / 2)
        fallback.Parent = fxModel
        pivot = fallback
    end

    playSoundAt(foodPart.Position, "rbxasset://sounds/volume_slider.ogg", 0.38, 1.15)

    -- 1) Swoop in & tilt smoothly forward (+X rotation tips +Y top toward +Z trough!)
    local pourCF = hoverCF * CFrame.Angles(math.rad(72), 0, 0)
    TweenService:Create(pivot, TweenInfo.new(0.26, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
        CFrame = pourCF,
    }):Play()

    -- 2) Cascade 26 true-gravity parabolic tumbling 3D feed pellets + sparkle puff!
    task.spawn(function()
        task.wait(0.20)
        local rng = Random.new()
        local spark = Instance.new("ParticleEmitter")
        spark.Texture = "rbxasset://textures/particles/sparkles_main.dds"
        spark.Color = ColorSequence.new(tier.Color, tier.PelletColor)
        spark.Rate = if tier.Glow then 52 else 28
        spark.Speed = NumberRange.new(2.5, 5.5)
        spark.Lifetime = NumberRange.new(0.35, 0.72)
        spark.Size = NumberSequence.new(0.38, 0.05)
        spark.LightEmission = if tier.Glow then 0.8 else 0.25
        spark.Parent = foodPart
        Debris:AddItem(spark, 1.15)

        -- Subtle double-shake on the bucket while pouring
        task.spawn(function()
            local t0 = os.clock()
            while os.clock() - t0 < 0.78 and pivot.Parent do
                local u = (os.clock() - t0) / 0.78
                local tap = math.sin(u * math.pi * 5)
                pivot.CFrame = hoverCF * CF(math.sin(u * math.pi * 2) * 0.55, tap * 0.16, 0)
                    * CFrame.Angles(math.rad(72 + tap * 10), 0, math.rad(tap * 7))
                RunService.RenderStepped:Wait()
            end
        end)

        for i = 1, 26 do
            if not foodPart.Parent then break end
            local pellet = Instance.new("Part")
            pellet.Name = "PourPelletFX"
            pellet.Shape = if i % 3 == 0 then Enum.PartType.Block else Enum.PartType.Ball
            local d = rng:NextNumber(0.30, 0.52)
            pellet.Size = V(d, d * 0.82, d)
            pellet.Color = if i % 2 == 0 then tier.Color else tier.PelletColor
            pellet.Material = if tier.Glow then Enum.Material.Neon else Enum.Material.SmoothPlastic
            pellet.Anchored = true
            pellet.CanCollide = false
            pellet.CanQuery = false
            pellet.CastShadow = false

            local startPos = (pivot.CFrame * CF(rng:NextNumber(-0.35, 0.35), 0.75, rng:NextNumber(-0.25, 0.25))).Position
            local endPos = (foodPart.CFrame * CF(rng:NextNumber(-3.2, 3.2), 0.24, rng:NextNumber(-1.15, 1.15))).Position
            local midPos = startPos:Lerp(endPos, 0.45) + V(0, rng:NextNumber(0.7, 1.3), 0)
            pellet.CFrame = CF(startPos)
            pellet.Parent = workspace

            -- Smooth quadratic Bezier gravity arc + tumbling spin!
            task.spawn(function()
                local pDur = rng:NextNumber(0.30, 0.40)
                local pt0 = os.clock()
                local rx, ry, rz = rng:NextNumber(-12, 12), rng:NextNumber(-12, 12), rng:NextNumber(-12, 12)
                while pellet.Parent do
                    local a = math.clamp((os.clock() - pt0) / pDur, 0, 1)
                    local inv = 1 - a
                    local pos = inv * inv * startPos + 2 * inv * a * midPos + a * a * endPos
                    pellet.CFrame = CF(pos) * CFrame.Angles(rx * a, ry * a, rz * a)
                    if a >= 1 then break end
                    RunService.RenderStepped:Wait()
                end
                if pellet.Parent then pellet:Destroy() end
            end)
            Debris:AddItem(pellet, 0.52)
            task.wait(0.03)
        end

        -- 3) Tilt upright & glide away cleanly
        task.wait(0.14)
        if pivot.Parent then
            TweenService:Create(pivot, TweenInfo.new(0.28, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
                CFrame = hoverCF * CF(0, 1.9, 0),
                Transparency = 1,
            }):Play()
        end
        task.wait(0.32)
        if fxModel.Parent then fxModel:Destroy() end
    end)
    Debris:AddItem(fxModel, 2.5)
end

-- [Feeding 2026-12-08] ท่าเทแยกตามชนิดอาหาร (Config.FoodVisual[foodId].PourStyle)
--   Scoop   = ถังตักเดิม เทเม็ดเล็ก ๆ เยอะ ๆ (รำข้าว/อาหารเม็ด)
--   Basket  = ตะกร้าสาน เอียงแรง โยนผักโค้งสูง (กะหล่ำ/ข้าวโพด/แครอท)
--   Place   = ลังไม้ลดต่ำ วางทีละลูกเบา ๆ เด้งเล็กน้อย (ฟักทอง/แอปเปิ้ล/มันเทศ)
--   Sparkle = กล่องกำมะหยี่ ชิ้นอาหารมีประกายวิบวับ (เห็ดทรัฟเฟิล)
--   Golden  = ไม่มีภาชนะ แอปเปิ้ลทองหล่นจากฟ้า + แสงทองระเบิด (แอปเปิ้ลทองคำ)
local POUR_STYLES = {
    Scoop   = { Tilt = 72,  Arc = { 0.7, 1.3 }, Dur = { 0.30, 0.40 }, Gap = 0.03, Shake = 1.0, Hover = CF(0, 4.1, -1.7) },
    Basket  = { Tilt = 108, Arc = { 1.6, 2.6 }, Dur = { 0.45, 0.62 }, Gap = 0.07, Shake = 0.6, Hover = CF(0, 4.4, -1.9) },
    Place   = { Tilt = 36,  Arc = { 0.15, 0.35 }, Dur = { 0.50, 0.60 }, Gap = 0.17, Shake = 0.0, Hover = CF(0, 2.5, -1.1), Bounce = true },
    Sparkle = { Tilt = 62,  Arc = { 1.0, 1.6 }, Dur = { 0.45, 0.55 }, Gap = 0.10, Shake = 0.3, Hover = CF(0, 3.8, -1.6), PieceSparkle = true },
    Golden  = { Tilt = 0,   Arc = { 0, 0 },     Dur = { 0.55, 0.70 }, Gap = 0.14, Shake = 0.0, Hover = CF(0, 6.0, 0), Burst = true },
}

local function makePourContainer(style: string, hoverCF: CFrame, fxModel: Model): BasePart
    if style == "Scoop" then
        local bucket = clonePropMesh("FeedScoopBucket")
        if bucket then
            bucket.Name = "StylizedFeedBucket"
            bucket.Size = bucket.Size * (S_PROP * 0.95)
            bucket.CFrame = hoverCF * CF(0, 1.5, 0)
            bucket.Parent = fxModel
            return bucket
        end
    end
    local p = Instance.new("Part")
    p.Anchored = true
    p.CanCollide = false
    p.CanQuery = false
    p.CanTouch = false
    p.CFrame = hoverCF * CF(0, 1.5, 0)
    if style == "Basket" then
        p.Name = "WickerBasket"
        p.Size = V(2.6, 1.5, 2.0)
        p.Color = C(196, 150, 90)
        p.Material = Enum.Material.WoodPlanks
    elseif style == "Place" then
        p.Name = "WoodenCrate"
        p.Size = V(2.6, 0.9, 1.8)
        p.Color = C(160, 110, 62)
        p.Material = Enum.Material.WoodPlanks
    elseif style == "Sparkle" then
        p.Name = "VelvetBox"
        p.Size = V(1.7, 0.9, 1.3)
        p.Color = C(72, 36, 96)
        p.Material = Enum.Material.Fabric
        local fx = Instance.new("ParticleEmitter")
        fx.Texture = "rbxasset://textures/particles/sparkles_main.dds"
        fx.Color = ColorSequence.new(C(220, 180, 255))
        fx.Rate = 18
        fx.Lifetime = NumberRange.new(0.4, 0.8)
        fx.Size = NumberSequence.new(0.3, 0)
        fx.LightEmission = 0.8
        fx.Parent = p
    elseif style == "Golden" then
        p.Name = "GoldenPivot"
        p.Size = V(0.2, 0.2, 0.2)
        p.Transparency = 1
    else
        p.Name = "BucketPivot"
        p.Shape = Enum.PartType.Cylinder
        p.Size = V(2.0, 1.85, 1.85)
        p.Color = C(176, 114, 62)
        p.Material = Enum.Material.WoodPlanks
    end
    p.Parent = fxModel
    return p
end

local function playFoodPour3D(foodPart: BasePart, foodId: string)
    local vis = Config.FoodVisual and Config.FoodVisual[foodId]
    local food = (Config.FoodMenu and Config.FoodMenu[foodId])
    if not vis or not food then
        playFoodPour3DLegacy(foodPart, foodId)
        return
    end
    local style = POUR_STYLES[vis.PourStyle] or POUR_STYLES.Scoop
    local fxModel = Instance.new("Model")
    fxModel.Name = "FoodPourFX"
    fxModel.Parent = workspace
    local hoverCF = foodPart.CFrame * style.Hover
    local pivot = makePourContainer(vis.PourStyle, hoverCF, fxModel)
    playSoundAt(foodPart.Position, "rbxasset://sounds/volume_slider.ogg", 0.38, if style.Burst then 1.4 else 1.15)

    if style.Tilt > 0 then
        TweenService:Create(pivot, TweenInfo.new(0.26, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
            CFrame = hoverCF * CFrame.Angles(math.rad(style.Tilt), 0, 0),
        }):Play()
    end

    task.spawn(function()
        task.wait(0.20)
        local rng = Random.new()
        local count = vis.PieceCount or 12
        local total = count * style.Gap + style.Dur[2]

        local spark = Instance.new("ParticleEmitter")
        spark.Texture = "rbxasset://textures/particles/sparkles_main.dds"
        spark.Color = ColorSequence.new(vis.PieceColor, vis.PieceColor2 or vis.PieceColor)
        spark.Rate = if vis.Glow then 60 elseif vis.Sparkle then 40 else 18
        spark.Speed = NumberRange.new(2.5, 5.5)
        spark.Lifetime = NumberRange.new(0.35, 0.72)
        spark.Size = NumberSequence.new(if vis.Glow then 0.55 else 0.38, 0.05)
        spark.LightEmission = if vis.Glow or vis.Sparkle then 0.85 else 0.25
        spark.Parent = foodPart
        Debris:AddItem(spark, total + 0.4)

        if style.Shake > 0 then
            task.spawn(function()
                local t0 = os.clock()
                local len = math.max(0.6, count * style.Gap)
                while os.clock() - t0 < len and pivot.Parent do
                    local u = (os.clock() - t0) / len
                    local tap = math.sin(u * math.pi * 5) * style.Shake
                    pivot.CFrame = hoverCF * CF(math.sin(u * math.pi * 2) * 0.55 * style.Shake, tap * 0.16, 0)
                        * CFrame.Angles(math.rad(style.Tilt + tap * 10), 0, math.rad(tap * 7))
                    RunService.RenderStepped:Wait()
                end
            end)
        end

        for i = 1, count do
            if not foodPart.Parent then break end
            local size = (vis.PieceSize or 0.4) * rng:NextNumber(0.85, 1.15) * (Config.FoodVisualScale and Config.FoodVisualScale.Pour or 1)
            local piece = FoodPieces.Build(vis.PieceShape, size, vis, rng)
            piece.Name = "PourPieceFX"
            local startPos = if style.Burst
                then (foodPart.CFrame * CF(rng:NextNumber(-2.6, 2.6), 6.0, rng:NextNumber(-0.9, 0.9))).Position
                else (pivot.CFrame * CF(rng:NextNumber(-0.35, 0.35), 0.75, rng:NextNumber(-0.25, 0.25))).Position
            local endPos = (foodPart.CFrame * CF(rng:NextNumber(-3.0, 3.0), 0.24 + size * 0.25, rng:NextNumber(-1.05, 1.05))).Position
            local midPos = startPos:Lerp(endPos, 0.45) + V(0, rng:NextNumber(style.Arc[1], style.Arc[2]), 0)
            piece:PivotTo(CF(startPos))
            if style.PieceSparkle or vis.Glow then
                local pfx = Instance.new("ParticleEmitter")
                pfx.Texture = "rbxasset://textures/particles/sparkles_main.dds"
                pfx.Color = ColorSequence.new(vis.PieceColor2 or vis.PieceColor)
                pfx.Rate = 24
                pfx.Lifetime = NumberRange.new(0.25, 0.5)
                pfx.Size = NumberSequence.new(0.22, 0)
                pfx.LightEmission = 0.9
                pfx.Parent = piece.PrimaryPart
            end
            piece.Parent = fxModel
            local spin = if style.Bounce then 2 else 12
            local dur = rng:NextNumber(style.Dur[1], style.Dur[2])
            task.spawn(function()
                local pt0 = os.clock()
                local rx, ry, rz = rng:NextNumber(-spin, spin), rng:NextNumber(-spin, spin), rng:NextNumber(-spin, spin)
                while piece.Parent do
                    local a = math.clamp((os.clock() - pt0) / dur, 0, 1)
                    local e = if style.Burst then a * a else a
                    local inv = 1 - e
                    local pos = inv * inv * startPos + 2 * inv * e * midPos + e * e * endPos
                    piece:PivotTo(CF(pos) * CFrame.Angles(rx * e, ry * e, rz * e))
                    if a >= 1 then break end
                    RunService.RenderStepped:Wait()
                end
                if style.Bounce and piece.Parent then
                    -- เด้งเบา ๆ ตอนวางลงราง
                    local b0 = os.clock()
                    while piece.Parent and os.clock() - b0 < 0.18 do
                        local u = (os.clock() - b0) / 0.18
                        piece:PivotTo(CF(endPos + V(0, math.sin(u * math.pi) * 0.35, 0)) * CFrame.Angles(rx, ry, rz))
                        RunService.RenderStepped:Wait()
                    end
                end
                if piece.Parent then piece:Destroy() end
            end)
            Debris:AddItem(piece, dur + 0.45)
            task.wait(style.Gap)
        end

        if style.Burst and foodPart.Parent then
            -- แสงทองระเบิดตอนแอปเปิ้ลทองลงราง
            task.wait(style.Dur[1])
            local burst = Instance.new("ParticleEmitter")
            burst.Texture = "rbxasset://textures/particles/sparkles_main.dds"
            burst.Color = ColorSequence.new(C(255, 236, 140), C(255, 190, 40))
            burst.Speed = NumberRange.new(6, 12)
            burst.Lifetime = NumberRange.new(0.5, 0.9)
            burst.Size = NumberSequence.new(0.7, 0)
            burst.SpreadAngle = Vector2.new(180, 180)
            burst.LightEmission = 1
            burst.Rate = 0
            burst.Parent = foodPart
            burst:Emit(60)
            Debris:AddItem(burst, 1.2)
            local light = Instance.new("PointLight")
            light.Color = C(255, 214, 90)
            light.Range = 16
            light.Brightness = 6
            light.Parent = foodPart
            TweenService:Create(light, TweenInfo.new(0.9), { Brightness = 0 }):Play()
            Debris:AddItem(light, 1.0)
        end

        task.wait(0.14)
        if pivot.Parent and pivot.Transparency < 1 then
            TweenService:Create(pivot, TweenInfo.new(0.28, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
                CFrame = hoverCF * CF(0, 1.9, 0),
                Transparency = 1,
            }):Play()
        end
        task.wait(0.6)
        if fxModel.Parent then fxModel:Destroy() end
    end)
    Debris:AddItem(fxModel, 6)
end

local function playWaterPour3D(waterPart: BasePart)
    local fxModel = Instance.new("Model")
    fxModel.Name = "WaterPourFX"
    fxModel.Parent = workspace

    -- Hover over the water trough using our Blender-sculpted SM_WateringCan!
    -- In Roblox glTF space, spout points along +Z -> default orientation aims straight into +Z water trough!
    local hoverCF = waterPart.CFrame * CF(0, 4.1, -2.0)
    local can = clonePropMesh("WateringCan")
    local pivot: BasePart
    if can then
        can.Name = "StylizedWateringCan"
        can.Size = can.Size * (S_PROP * 0.92)
        can.CFrame = hoverCF * CF(0, 1.5, 0)
        can.Parent = fxModel
        pivot = can
    else
        local fallback = Instance.new("Part")
        fallback.Name = "CanPivot"
        fallback.Shape = Enum.PartType.Cylinder
        fallback.Size = V(2.0, 1.8, 1.8)
        fallback.Color = C(58, 192, 248)
        fallback.Material = Enum.Material.SmoothPlastic
        fallback.Anchored = true
        fallback.CanCollide = false
        fallback.CanQuery = false
        fallback.CFrame = hoverCF * CF(0, 1.5, 0)
        fallback.Parent = fxModel
        pivot = fallback
    end

    playSoundAt(waterPart.Position, "rbxasset://sounds/impact_water.mp3", 0.44, 1.08)

    local pourBaseCF = hoverCF * CFrame.Angles(math.rad(46), 0, 0)
    TweenService:Create(pivot, TweenInfo.new(0.24, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
        CFrame = pourBaseCF,
    }):Play()

    task.spawn(function()
        task.wait(0.18)
        if not waterPart.Parent or not pivot.Parent then return end

        -- 5 silky-smooth 60fps curved scrolling water Beams pouring straight from the brass rose into the trough!
        local beamHost = Instance.new("Part")
        beamHost.Name = "WaterCanStreams"
        beamHost.Size = V(0.2, 0.2, 0.2)
        beamHost.CFrame = CF(waterPart.Position)
        beamHost.Anchored = true
        beamHost.Transparency = 1
        beamHost.CanCollide = false
        beamHost.CanQuery = false
        beamHost.Parent = fxModel

        local function axisCF(pos: Vector3, xAxis: Vector3): CFrame
            local x = xAxis.Unit
            local refUp = if math.abs(x.Y) < 0.92 then Vector3.yAxis else Vector3.zAxis
            local z = x:Cross(refUp).Unit
            local y = z:Cross(x).Unit
            return CFrame.fromMatrix(pos, x, y, z)
        end

        local beams: { { A0: Attachment, A1: Attachment, B: Beam, Off: Vector3, LandOff: Vector3 } } = {}
        local offsets = {
            V(0, 0, 0), V(-0.22, 0.08, 0), V(0.22, 0.08, 0), V(-0.14, -0.1, 0), V(0.14, -0.1, 0)
        }
        for i, off in ipairs(offsets) do
            local a0 = Instance.new("Attachment")
            a0.Parent = beamHost
            local a1 = Instance.new("Attachment")
            a1.Parent = beamHost

            local b = Instance.new("Beam")
            b.Attachment0 = a0
            b.Attachment1 = a1
            b.Texture = WATER_BEAM_TEX
            b.TextureMode = Enum.TextureMode.Wrap
            b.TextureLength = 2.4
            b.TextureSpeed = 3.2 + (i % 3) * 0.25
            b.FaceCamera = true
            b.Segments = 14
            b.CurveSize0 = 1.65
            b.CurveSize1 = -1.25
            b.LightEmission = 0.35
            b.LightInfluence = 0.45
            b.Color = ColorSequence.new(C(220, 250, 255), C(116, 224, 255))
            b.Transparency = NumberSequence.new({
                NumberSequenceKeypoint.new(0, 0.45),
                NumberSequenceKeypoint.new(0.15, 0.14),
                NumberSequenceKeypoint.new(0.85, 0.20),
                NumberSequenceKeypoint.new(1, 0.85),
            })
            b.Width0 = 0.22
            b.Width1 = 0.42
            b.Parent = beamHost

            table.insert(beams, {
                A0 = a0, A1 = a1, B = b,
                Off = off,
                LandOff = V(off.X * 2.8, 0.16, off.Y * 2.2),
            })
        end

        -- Sparkling splash mist & droplets on the water surface
        local drops = Instance.new("ParticleEmitter")
        drops.Texture = BUBBLE_TEX
        drops.Color = ColorSequence.new(C(200, 246, 255), C(255, 255, 255))
        drops.Rate = 48
        drops.Speed = NumberRange.new(3.2, 6.2)
        drops.SpreadAngle = Vector2.new(55, 55)
        drops.Acceleration = V(0, -18, 0)
        drops.Lifetime = NumberRange.new(0.32, 0.58)
        drops.Size = NumberSequence.new(0.28, 0.06)
        drops.LightEmission = 0.35
        drops.Parent = waterPart
        Debris:AddItem(drops, 1.15)

        -- Animate watering can gentle side-to-side sweep + 60fps beam tracking + ripples!
        local pourDur = 0.96
        local t0 = os.clock()
        local nextRip = 0
        while os.clock() - t0 < pourDur and pivot.Parent and waterPart.Parent do
            local elapsed = os.clock() - t0
            local u = elapsed / pourDur
            local flow = math.clamp(math.min(u / 0.16, (1 - u) / 0.18), 0, 1)
            local sweepX = math.sin(u * math.pi * 2) * 1.85
            pivot.CFrame = hoverCF * CF(sweepX, math.sin(u * math.pi * 4) * 0.10, 0)
                * CFrame.Angles(math.rad(48 + 6 * flow), 0, math.rad(math.cos(u * math.pi * 2) * 8))

            -- Brass rose nozzle tip in world space (local +Z/+Y of WateringCan)
            local roseWorld = pivot.CFrame:PointToWorldSpace(V(0, 0.65, 2.05))
            local launchDir = (pivot.CFrame:VectorToWorldSpace(V(0, -0.35, 1))).Unit
            local landCenter = (waterPart.CFrame * CF(sweepX * 0.9, 0.16, 0.0)).Position

            for _, s in ipairs(beams) do
                local p0 = roseWorld + pivot.CFrame:VectorToWorldSpace(s.Off)
                local p1 = p0:Lerp(landCenter + s.LandOff, 1 - (1 - flow) * (1 - flow))
                s.A0.WorldCFrame = axisCF(p0, launchDir)
                s.A1.WorldCFrame = axisCF(p1, V(0, -1, 0))
                s.B.Width0 = 0.22 * flow
                s.B.Width1 = 0.42 * flow
                s.B.CurveSize0 = 1.65 * flow
                s.B.CurveSize1 = -1.25 * flow
            end

            if elapsed >= nextRip and flow > 0.5 then
                nextRip = elapsed + 0.15
                spawnWaterRipple(waterPart, V(sweepX * 0.85, 0.16, (math.random() - 0.5) * 0.9))
            end
            RunService.RenderStepped:Wait()
        end

        beamHost:Destroy()
        if pivot.Parent then
            TweenService:Create(pivot, TweenInfo.new(0.28, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
                CFrame = hoverCF * CF(0, 1.9, 0),
                Transparency = 1,
            }):Play()
        end
        task.wait(0.32)
        if fxModel.Parent then fxModel:Destroy() end
    end)
    Debris:AddItem(fxModel, 2.6)
end

pourFxEvent.OnClientEvent:Connect(function(targetFarmId: number, kind: string, tierId: string?)
    local world = workspace:FindFirstChild("World")
    local farms = world and world:FindFirstChild("FarmPlots")
    local farm = farms and farms:FindFirstChild("Farm " .. tostring(targetFarmId))
    local obstacles = farm and farm:FindFirstChild("FarmObstacles")
    local st = obstacles and obstacles:FindFirstChild("FoodAndWaterStation")
    if not st then return end
    if kind == "Food" or kind == "Both" then
        local fp = st:FindFirstChild("FoodCompartment", true)
        if fp and fp:IsA("BasePart") then playFoodPour3D(fp, tierId or "Standard") end
    end
    if kind == "Water" or kind == "Both" then
        local wp = st:FindFirstChild("DrinkingWaterCompartment", true)
        if wp and wp:IsA("BasePart") then playWaterPour3D(wp) end
    end
end)

-- ============================================================================
-- GLOSSY FEED TYPE & WATER SELECTOR MODAL (Opens when pressing E at the Trough!)
-- ============================================================================
local screen = Instance.new("ScreenGui")
screen.Name = "FarmCareStation"
screen.ResetOnSpawn = false
screen.DisplayOrder = 25
screen.Parent = gui
screen.DescendantAdded:Connect(applyLangFont)

local panel = Instance.new("Frame")
panel.Name = "Trough"
panel.AnchorPoint = Vector2.new(0.5, 0.5)
panel.Size = UDim2.fromOffset(720, 540)
panel.Position = UDim2.fromScale(0.5, 0.5)
panel.BackgroundColor3 = C(255, 246, 224)
panel.BackgroundTransparency = 0
panel.Active = true
panel.Visible = false
panel.Parent = screen
corner(panel, 20)
addStroke(panel, C(132, 74, 34), 3.2, Enum.ApplyStrokeMode.Border)
local pGrad = Instance.new("UIGradient")
pGrad.Rotation = 90
pGrad.Color = ColorSequence.new({
    ColorSequenceKeypoint.new(0, C(255, 249, 234)),
    ColorSequenceKeypoint.new(1, C(246, 230, 198)),
})
pGrad.Parent = panel

local panelScale = Instance.new("UIScale")
panelScale.Scale = 1
panelScale.Parent = panel
local function updatePanelScale()
    local cam = workspace.CurrentCamera
    if not cam then return end
    local vp = cam.ViewportSize
    if vp.X < 40 or vp.Y < 40 then return end
    -- [MobileLayout 2026-12-14] fit the area UNDER the top bar (screen.AbsoluteSize excludes the inset);
    -- the old vp.Y-based fit let the food trough run under the top bar / off the bottom on phones.
    local area = screen.AbsoluteSize
    if area.X < 40 or area.Y < 40 then
        area = Vector2.new(vp.X, vp.Y - game:GetService("GuiService"):GetGuiInset().Y)
    end
    panelScale.Scale = math.clamp(math.min((area.X - 24) / 720, (area.Y - 16) / 540), 0.4, 1)
end
screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(updatePanelScale)
local camConn: RBXScriptConnection? = nil
local function watchCam()
    if camConn then camConn:Disconnect() end
    local cam = workspace.CurrentCamera
    if cam then
        camConn = cam:GetPropertyChangedSignal("ViewportSize"):Connect(updatePanelScale)
    end
    updatePanelScale()
end
workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(watchCam)
watchCam()

-- Header bar (Cozy Valley Warm Honey-Orange)
local headerBar = Instance.new("Frame")
headerBar.Name = "HeaderBar"
headerBar.Position = UDim2.fromOffset(0, 0)
headerBar.Size = UDim2.new(1, 0, 0, 52)
headerBar.BackgroundColor3 = C(240, 152, 42)
headerBar.BorderSizePixel = 0
headerBar.Parent = panel
corner(headerBar, 20)
local hGrad = Instance.new("UIGradient")
hGrad.Rotation = 90
hGrad.Color = ColorSequence.new({
    ColorSequenceKeypoint.new(0, C(246, 174, 52)),
    ColorSequenceKeypoint.new(1, C(224, 128, 32)),
})
hGrad.Parent = headerBar

local headerCover = Instance.new("Frame")
headerCover.Name = "BottomCover"
headerCover.Position = UDim2.new(0, 0, 1, -16)
headerCover.Size = UDim2.new(1, 0, 0, 16)
headerCover.BackgroundColor3 = C(224, 128, 32)
headerCover.BorderSizePixel = 0
headerCover.Parent = headerBar

local heading = Instance.new("TextLabel")
heading.Name = "Title"
heading.Position = UDim2.fromOffset(20, 8)
heading.Size = UDim2.new(1, -80, 0, 36)
heading.BackgroundTransparency = 1
heading.Font = Enum.Font.FredokaOne
heading.TextSize = 26
heading.TextColor3 = C(255, 252, 240)
heading.TextXAlignment = Enum.TextXAlignment.Left
heading.Text = "รางอาหารและน้ำ"
heading.ZIndex = 2
heading.Parent = headerBar
heading:SetAttribute("_ThFont", "GothamBlack")
applyLangFont(heading)
fitText(heading, 16, 26)
addStroke(heading, C(116, 58, 18), 2.2)

local closeBtn = Instance.new("TextButton")
closeBtn.Name = "Close"
closeBtn.Position = UDim2.new(1, -46, 0, 8)
closeBtn.Size = UDim2.fromOffset(36, 36)
closeBtn.BackgroundColor3 = C(224, 68, 76)
closeBtn.TextColor3 = C(255, 255, 255)
closeBtn.Font = Enum.Font.FredokaOne
closeBtn.TextSize = 20
closeBtn.Text = "×"
closeBtn.BorderSizePixel = 0
closeBtn.ZIndex = 2
closeBtn.Parent = headerBar
corner(closeBtn, 10)
addStroke(closeBtn, C(148, 34, 42), 1.8, Enum.ApplyStrokeMode.Border)

-- Dual Live Stock Meters (Food Bar + Water Bar)
local function makeMeter(name: string, xPos: UDim2, fillCol: Color3): (TextLabel, Frame)
    local box = Instance.new("Frame")
    box.Name = name
    box.Position = xPos
    box.Size = UDim2.new(0.5, -24, 0, 38)
    box.BackgroundColor3 = C(236, 218, 188)
    box.BorderSizePixel = 0
    box.Parent = panel
    corner(box, 11)
    addStroke(box, C(184, 132, 78), 1.8, Enum.ApplyStrokeMode.Border)

    local bar = Instance.new("Frame")
    bar.Name = "Fill"
    bar.Size = UDim2.fromScale(1, 1)
    bar.BackgroundColor3 = fillCol
    bar.BackgroundTransparency = 0.12
    bar.BorderSizePixel = 0
    bar.Parent = box
    corner(bar, 10)

    local lbl = Instance.new("TextLabel")
    lbl.Name = "Text"
    lbl.Size = UDim2.fromScale(1, 1)
    lbl.BackgroundTransparency = 1
    lbl.Font = Enum.Font.FredokaOne
    lbl.TextSize = 17
    lbl.TextColor3 = C(255, 255, 255)
    lbl.Text = ""
    lbl.ZIndex = 3
    lbl.Parent = box
    fitText(lbl, 12, 17)
    addStroke(lbl, C(78, 42, 16), 1.8)
    return lbl, bar
end

local foodLbl, foodBar = makeMeter("FoodMeter", UDim2.fromOffset(18, 60), C(236, 162, 42))
local waterLbl, waterBar = makeMeter("WaterMeter", UDim2.new(0.5, 6, 0, 60), C(56, 178, 238))

-- Section label
local pickTitle = Instance.new("TextLabel")
pickTitle.Name = "PickTitle"
pickTitle.Position = UDim2.fromOffset(20, 104)
pickTitle.Size = UDim2.new(1, -40, 0, 24)
pickTitle.BackgroundTransparency = 1
pickTitle.Font = Enum.Font.FredokaOne
pickTitle.TextSize = 17
pickTitle.TextColor3 = C(72, 38, 16)
pickTitle.TextXAlignment = Enum.TextXAlignment.Left
pickTitle.Parent = panel
fitText(pickTitle, 13, 17)

-- [Feeding 2026-12-08] ตารางเลือกอาหาร 10 ชนิด (Cozy Valley Parchment Box + UIPadding so strokes never clip)
local tierGrid = Instance.new("ScrollingFrame")
tierGrid.Name = "FeedTierGrid"
tierGrid.Position = UDim2.fromOffset(18, 132)
tierGrid.Size = UDim2.new(1, -36, 0, 268)
tierGrid.BackgroundColor3 = C(246, 230, 198)
tierGrid.BackgroundTransparency = 0
tierGrid.BorderSizePixel = 0
tierGrid.ScrollBarThickness = 7
tierGrid.ScrollBarImageColor3 = C(172, 120, 68)
tierGrid.ScrollingDirection = Enum.ScrollingDirection.Y
tierGrid.AutomaticCanvasSize = Enum.AutomaticSize.Y
tierGrid.CanvasSize = UDim2.new()
tierGrid.Parent = panel
corner(tierGrid, 14)
addStroke(tierGrid, C(184, 132, 78), 2, Enum.ApplyStrokeMode.Border)

local gridPad = Instance.new("UIPadding")
gridPad.PaddingTop = UDim.new(0, 8)
gridPad.PaddingBottom = UDim.new(0, 8)
gridPad.PaddingLeft = UDim.new(0, 8)
gridPad.PaddingRight = UDim.new(0, 14)
gridPad.Parent = tierGrid

local gLayout = Instance.new("UIGridLayout")
gLayout.CellSize = UDim2.new(0.5, -6, 0, 92)
gLayout.CellPadding = UDim2.fromOffset(10, 10)
gLayout.SortOrder = Enum.SortOrder.LayoutOrder
gLayout.Parent = tierGrid

local FOOD_ORDER = Config.FoodOrder or Config.FeedOrder
local function foodDef(id: string?): any
    if not id then return nil end
    return (Config.FoodMenu and Config.FoodMenu[id]) or Config.FeedTiers[id]
end
local selectedTier = FOOD_ORDER[1]
local ownedFood: { [string]: number } = {}
local tierCards: { [string]: { Btn: TextButton, Stroke: UIStroke, Title: TextLabel, Desc: TextLabel, Badge: TextLabel, Price: TextLabel } } = {}

-- จำนวนถุงอาหารที่มี (จาก InventoryQuery เดิม; I001 นับเป็นรำข้าว)
local function refreshOwned()
    local inv = remotes:FindFirstChild("InventoryQuery")
    if not inv then return end
    local ok, sok, snap = pcall(function() return (inv :: RemoteFunction):InvokeServer() end)
    if not (ok and sok and type(snap) == "table") then return end
    local items = snap.Items or {}
    for _, fid in ipairs(FOOD_ORDER) do
        local f = foodDef(fid)
        local n = if f and f.ItemId then (tonumber(items[f.ItemId]) or 0) else 0
        if f and f.LegacyItemIds then
            for _, lid in ipairs(f.LegacyItemIds) do n += tonumber(items[lid]) or 0 end
        end
        ownedFood[fid] = n
    end
    if (ownedFood[selectedTier] or 0) <= 0 then
        for _, fid in ipairs(FOOD_ORDER) do
            if (ownedFood[fid] or 0) > 0 then
                selectedTier = fid
                break
            end
        end
    end
end

local function updateTierSelection()
    for _, id in ipairs(FOOD_ORDER) do
        local tier = foodDef(id)
        local card = tierCards[id]
        if card and tier then
            local active = (selectedTier == id)
            card.Btn.BackgroundColor3 = if active then tier.Color:Lerp(C(255, 248, 224), 0.72) else C(255, 255, 255)
            card.Stroke.Color = if active then C(236, 152, 32) else C(208, 178, 138)
            card.Stroke.Thickness = if active then 2.8 else 1.6
        end
    end
end

for idx, id in ipairs(FOOD_ORDER) do
    local tier = foodDef(id)
    local cardBtn = Instance.new("TextButton")
    cardBtn.Name = "Tier_" .. id
    cardBtn.LayoutOrder = idx
    cardBtn.BackgroundColor3 = C(255, 255, 255)
    cardBtn.BorderSizePixel = 0
    cardBtn.Text = ""
    cardBtn.AutoButtonColor = false
    cardBtn.Parent = tierGrid
    corner(cardBtn, 12)
    local st = addStroke(cardBtn, C(208, 178, 138), 1.6, Enum.ApplyStrokeMode.Border)

    local icoBox = Instance.new("Frame")
    icoBox.Name = "FoodIconBox"
    icoBox.Position = UDim2.fromOffset(10, 16)
    icoBox.Size = UDim2.fromOffset(60, 60)
    icoBox.BackgroundColor3 = tier.Color:Lerp(C(255, 255, 255), 0.78)
    icoBox.BorderSizePixel = 0
    icoBox.Parent = cardBtn
    corner(icoBox, 12)
    addStroke(icoBox, tier.Color, 1.5, Enum.ApplyStrokeMode.Border)

    local icoImg = Instance.new("ImageLabel")
    icoImg.Name = "FoodIcon"
    icoImg.AnchorPoint = Vector2.new(0.5, 0.5)
    icoImg.Position = UDim2.fromScale(0.5, 0.5)
    icoImg.Size = UDim2.fromOffset(48, 48)
    icoImg.BackgroundTransparency = 1
    icoImg.Image = tier.Icon or ""
    icoImg.ScaleType = Enum.ScaleType.Fit
    icoImg.Parent = icoBox

    local tLbl = Instance.new("TextLabel")
    tLbl.Position = UDim2.fromOffset(80, 10)
    tLbl.Size = UDim2.new(1, -162, 0, 26)
    tLbl.BackgroundTransparency = 1
    tLbl.Font = Enum.Font.FredokaOne
    tLbl.TextSize = 19
    tLbl.TextColor3 = C(72, 38, 16)
    tLbl.TextXAlignment = Enum.TextXAlignment.Left
    tLbl.TextTruncate = Enum.TextTruncate.AtEnd
    tLbl.Parent = cardBtn
    fitText(tLbl, 13, 19)

    local badge = Instance.new("TextLabel")
    badge.Position = UDim2.new(1, -76, 0, 10)
    badge.Size = UDim2.fromOffset(66, 24)
    badge.BackgroundColor3 = tier.Color:Lerp(C(255, 255, 255), 0.15)
    badge.Font = Enum.Font.FredokaOne
    badge.TextSize = 15
    badge.TextColor3 = C(255, 255, 255)
    badge.Text = if tier.WeightGainKg then ("+%s kg"):format(tostring(tier.WeightGainKg)) else tier.WeightMultText
    badge.Parent = cardBtn
    corner(badge, 7)
    addStroke(badge, C(96, 52, 18), 1.3)

    -- [FoodHappiness 2026-12-14] ป้าย +N ความสุข (ใต้ป้าย +kg)
    local hBadge = Instance.new("TextLabel")
    hBadge.Name = "HappyBadge"
    hBadge.Position = UDim2.new(1, -86, 0, 38)
    hBadge.Size = UDim2.fromOffset(76, 20)
    hBadge.BackgroundColor3 = C(255, 226, 240)
    hBadge.Font = Enum.Font.FredokaOne
    hBadge.TextSize = 13
    hBadge.TextColor3 = C(214, 56, 132)
    hBadge.Text = ("+%d ความสุข"):format(tonumber(tier.Happiness) or 0)
    hBadge.Visible = (tonumber(tier.Happiness) or 0) > 0
    hBadge.Parent = cardBtn
    corner(hBadge, 6)
    addStroke(hBadge, C(236, 132, 182), 1.2, Enum.ApplyStrokeMode.Border)
    fitText(hBadge, 10, 13)

    local dLbl = Instance.new("TextLabel")
    dLbl.Position = UDim2.fromOffset(80, 38)
    dLbl.Size = UDim2.new(1, -172, 0, 22)
    dLbl.BackgroundTransparency = 1
    dLbl.Font = Enum.Font.GothamBold
    dLbl.TextSize = 15
    dLbl.TextColor3 = C(132, 86, 48)
    dLbl.TextXAlignment = Enum.TextXAlignment.Left
    dLbl.TextTruncate = Enum.TextTruncate.AtEnd
    dLbl.Parent = cardBtn
    fitText(dLbl, 12, 15)

    local pLbl = Instance.new("TextLabel")
    pLbl.Position = UDim2.fromOffset(80, 62)
    pLbl.Size = UDim2.new(1, -90, 0, 22)
    pLbl.BackgroundTransparency = 1
    pLbl.Font = Enum.Font.FredokaOne
    pLbl.TextSize = 15
    pLbl.TextColor3 = C(168, 96, 22)
    pLbl.TextXAlignment = Enum.TextXAlignment.Left
    pLbl.TextTruncate = Enum.TextTruncate.AtEnd
    pLbl.Parent = cardBtn
    fitText(pLbl, 12, 15)

    tierCards[id] = { Btn = cardBtn, Stroke = st, Title = tLbl, Desc = dLbl, Badge = badge, Price = pLbl, Happy = hBadge }
    cardBtn.Activated:Connect(function()
        selectedTier = id
        updateTierSelection()
    end)
end
updateTierSelection()

-- Feedback message line
local message = Instance.new("TextLabel")
message.Name = "Feedback"
message.Position = UDim2.fromOffset(18, 406)
message.Size = UDim2.new(1, -36, 0, 24)
message.BackgroundTransparency = 1
message.Font = Enum.Font.FredokaOne
message.TextSize = 16
message.TextColor3 = C(34, 138, 66)
message.TextXAlignment = Enum.TextXAlignment.Center
message.Text = ""
message.Parent = panel
fitText(message, 12, 16)

-- Action Buttons Row (Pour Food | Pour Water | Pour Both!)
local function makeActionBtn(name: string, pos: UDim2, size: UDim2, topCol: Color3, borderCol: Color3): TextButton
    local b = Instance.new("TextButton")
    b.Name = name
    b.Position = pos
    b.Size = size
    b.BackgroundColor3 = topCol
    b.TextColor3 = C(255, 255, 255)
    b.Font = Enum.Font.FredokaOne
    b.TextSize = 17
    b.TextScaled = true
    b.BorderSizePixel = 0
    b.Parent = panel
    fitText(b, 12, 17)
    corner(b, 11)
    addStroke(b, borderCol, 2, Enum.ApplyStrokeMode.Border)
    addStroke(b, C(12, 14, 22), 1.6)
    return b
end

local btnFood = makeActionBtn("RefillFood", UDim2.fromOffset(18, 434), UDim2.new(0.5, -24, 0, 44), C(228, 152, 34), C(255, 224, 126))
local btnWater = makeActionBtn("RefillWater", UDim2.new(0.5, 6, 0, 434), UDim2.new(0.5, -24, 0, 44), C(36, 166, 232), C(132, 232, 255))
local btnBoth = makeActionBtn("RefillBoth", UDim2.fromOffset(18, 486), UDim2.new(1, -36, 0, 44), C(36, 186, 112), C(132, 255, 188))

local station: Instance? = nil
local farmId: number? = nil
local notice: string? = nil
local expires = 0
local busy = false

local function display(reason: string?)
    notice = reason
    expires = os.clock() + 3.0
end

local function invokePour(kind: string)
    if busy or not farmId then return end
    busy = true
    local called, ok, reason = pcall(function()
        return remote:InvokeServer(farmId, kind, selectedTier)
    end)
    busy = false
    task.spawn(refreshOwned)
    if called and ok then
        local care = getCareAnim()
        if care and care.PlayPlayerAction and station then
            local targetPart = if kind == "Water"
                then station:FindFirstChild("DrinkingWaterCompartment", true)
                else station:FindFirstChild("FoodCompartment", true)
            local pos = if targetPart and targetPart:IsA("BasePart") then targetPart.Position else nil
            care.PlayPlayerAction(if kind == "Water" then "PourWater" else "PourFood", pos)
        end
    end
    display(if called then tostring(reason) else "Wait")
end

btnFood.Activated:Connect(function() invokePour("Food") end)
btnWater.Activated:Connect(function() invokePour("Water") end)
btnBoth.Activated:Connect(function() invokePour("Both") end)
closeBtn.Activated:Connect(function() panel.Visible = false end)
UserInputService.InputBegan:Connect(function(input)
    if input.KeyCode == Enum.KeyCode.Escape or input.KeyCode == Enum.KeyCode.ButtonB then
        panel.Visible = false
    end
end)

openUiEvent.OnClientEvent:Connect(function(id: number, _requiredBags: number?)
    farmId = id
    task.spawn(refreshOwned)
    panel.Visible = true
    panel.Position = UDim2.fromScale(0.5, 0.56)
    TweenService:Create(panel, TweenInfo.new(0.22, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
        Position = UDim2.fromScale(0.5, 0.52),
    }):Play()
end)

feedback.OnClientEvent:Connect(function(_, reason, id)
    if id == farmId then display(reason) end
    if type(reason) == "string" and reason:sub(1, 9) == "FeedDone:" then task.spawn(refreshOwned) end
end)

-- ============================================================================
-- FLOATING PIG STAGE, GROWTH BAR & LIVE ACTIVITY BADGES ABOVE PIGS' HEADS
-- ============================================================================
local badges: { [Model]: BillboardGui } = {}
local sickBadges: { [Model]: BillboardGui } = {}
local STAGE_STYLES = {
    Baby = {
        LabelTH = "ลูกหมู", LabelEN = "Baby",
        Bg = C(44, 30, 52), Border = C(255, 148, 194), Fill = C(255, 142, 192), TextCol = C(255, 224, 238),
    },
    Juvenile = {
        LabelTH = "หมูวัยรุ่น", LabelEN = "Juvenile",
        Bg = C(24, 46, 38), Border = C(92, 228, 138), Fill = C(88, 224, 134), TextCol = C(214, 255, 228),
    },
    Adult = {
        LabelTH = "โตเต็มวัย", LabelEN = "Adult",
        Bg = C(54, 40, 18), Border = C(255, 212, 68), Fill = C(255, 206, 56), TextCol = C(255, 242, 178),
    },
}

local PREGNANT_PIG_ICON = "rbxassetid://102991825323949"

local function badge(model: Model): BillboardGui
    local bill = Instance.new("BillboardGui")
    bill.Name = "PigStageBadge"
    bill.Size = UDim2.fromOffset(172, 42)
    bill.MaxDistance = 60
    bill.AlwaysOnTop = false
    bill.Adornee = model.PrimaryPart
    bill.Parent = screen

    -- Dedicated Pregnancy Pill with custom Mama Pig + Baby Piglet in Belly icon!
    local pregCard = Instance.new("Frame")
    pregCard.Name = "PregnantCard"
    pregCard.AnchorPoint = Vector2.new(0.5, 0.5)
    pregCard.Position = UDim2.fromScale(0.5, 0.5)
    pregCard.Size = UDim2.fromOffset(162, 34)
    pregCard.BackgroundColor3 = C(172, 42, 102)
    pregCard.BackgroundTransparency = 0.06
    pregCard.BorderSizePixel = 0
    pregCard.Visible = false
    pregCard.Parent = bill
    corner(pregCard, 12)
    addStroke(pregCard, C(255, 178, 214), 2.0, Enum.ApplyStrokeMode.Border)

    local pregIco = Instance.new("ImageLabel")
    pregIco.Name = "PregIcon"
    pregIco.AnchorPoint = Vector2.new(0, 0.5)
    pregIco.Position = UDim2.new(0, 3, 0.5, 0)
    pregIco.Size = UDim2.fromOffset(32, 32)
    pregIco.BackgroundTransparency = 1
    pregIco.Image = PREGNANT_PIG_ICON
    pregIco.ScaleType = Enum.ScaleType.Fit
    pregIco.Parent = pregCard

    local pregTxt = Instance.new("TextLabel")
    pregTxt.Name = "PregText"
    pregTxt.Position = UDim2.fromOffset(37, 0)
    pregTxt.Size = UDim2.new(1, -42, 1, 0)
    pregTxt.BackgroundTransparency = 1
    pregTxt.Font = Enum.Font.FredokaOne
    pregTxt.TextSize = 15
    pregTxt.TextColor3 = C(255, 238, 246)
    pregTxt.TextXAlignment = Enum.TextXAlignment.Left
    pregTxt.Text = ""
    pregTxt.Parent = pregCard
    fitText(pregTxt, 11, 15)
    addStroke(pregTxt, C(68, 16, 40), 1.5)

    -- Top live activity / weight gain pill (e.g. กำลังกินข้าว, โตขึ้นแล้ว, +1.5 kg)
    local act = Instance.new("TextLabel")
    act.Name = "Activity"
    act.AnchorPoint = Vector2.new(0.5, 0)
    act.Position = UDim2.new(0.5, 0, 0, 35)
    act.Size = UDim2.fromOffset(148, 22)
    act.BackgroundColor3 = C(22, 26, 42)
    act.BackgroundTransparency = 0.08
    act.TextColor3 = C(255, 234, 96)
    act.Font = Enum.Font.FredokaOne
    act.TextSize = 13
    act.Text = ""
    act.Visible = false
    act.Parent = bill
    corner(act, 10)
    addStroke(act, C(255, 214, 88), 1.5, Enum.ApplyStrokeMode.Border)

    -- Main always-visible Growth Stage + Progress Bar Pill
    local card = Instance.new("Frame")
    card.Name = "StageCard"
    card.AnchorPoint = Vector2.new(0.5, 1)
    card.Position = UDim2.new(0.5, 0, 1, 0)
    card.Size = UDim2.fromOffset(142, 36)
    card.BackgroundColor3 = C(44, 30, 52)
    card.BackgroundTransparency = 0.08
    card.BorderSizePixel = 0
    card.Parent = bill
    corner(card, 11)
    local cardStroke = addStroke(card, C(255, 148, 194), 2.0, Enum.ApplyStrokeMode.Border)
    cardStroke.Name = "StageStroke"

    local stageLbl = Instance.new("TextLabel")
    stageLbl.Name = "StageLabel"
    stageLbl.Position = UDim2.fromOffset(6, 2)
    stageLbl.Size = UDim2.new(1, -12, 0, 20)
    stageLbl.BackgroundTransparency = 1
    stageLbl.Font = Enum.Font.FredokaOne
    stageLbl.TextSize = 13
    stageLbl.TextColor3 = C(255, 255, 255)
    stageLbl.Text = ""
    stageLbl.Parent = card
    addStroke(stageLbl, C(12, 14, 22), 1.4)

    local barBg = Instance.new("Frame")
    barBg.Name = "BarBg"
    barBg.Position = UDim2.fromOffset(8, 24)
    barBg.Size = UDim2.new(1, -16, 0, 7)
    barBg.BackgroundColor3 = C(18, 20, 30)
    barBg.BorderSizePixel = 0
    barBg.Parent = card
    corner(barBg, 4)

    local barFill = Instance.new("Frame")
    barFill.Name = "Fill"
    barFill.Size = UDim2.fromScale(0.1, 1)
    barFill.BackgroundColor3 = C(255, 142, 192)
    barFill.BorderSizePixel = 0
    barFill.Parent = barBg
    corner(barFill, 4)

    badges[model] = bill
    return bill
end

local function sickBadge(model: Model): BillboardGui
    local bill = Instance.new("BillboardGui")
    bill.Name = "PigSickBadge"
    bill.Size = UDim2.fromScale(1.15, 1.15)
    bill.MaxDistance = 65
    bill.AlwaysOnTop = false
    bill.Adornee = model.PrimaryPart
    bill.Parent = screen

    local outer = Instance.new("Frame")
    outer.Name = "Ring"
    outer.Size = UDim2.fromScale(1, 1)
    outer.BackgroundColor3 = C(228, 74, 82)
    outer.BackgroundTransparency = 0.08
    outer.BorderSizePixel = 0
    outer.Parent = bill
    corner(outer, 999)

    local inner = Instance.new("Frame")
    inner.Name = "Body"
    inner.AnchorPoint = Vector2.new(0.5, 0.5)
    inner.Position = UDim2.fromScale(0.5, 0.5)
    inner.Size = UDim2.fromScale(0.84, 0.84)
    inner.BackgroundColor3 = C(30, 38, 28)
    inner.BackgroundTransparency = 0.08
    inner.BorderSizePixel = 0
    inner.Parent = outer
    corner(inner, 999)

    local ico = Instance.new("ImageLabel")
    ico.Name = "Icon"
    ico.AnchorPoint = Vector2.new(0.5, 0.5)
    ico.Position = UDim2.fromScale(0.5, 0.5)
    ico.Size = UDim2.fromScale(0.84, 0.84)
    ico.BackgroundTransparency = 1
    ico.Image = "rbxassetid://93129572611146"
    ico.ScaleType = Enum.ScaleType.Fit
    ico.Parent = inner

    sickBadges[model] = bill
    return bill
end

local needs = { Fullness = "HungryNeed", Hydration = "ThirstyNeed", Cleanliness = "DirtyNeed", Happiness = "SadNeed" }
Collection:GetInstanceRemovedSignal(Tag):Connect(function(model)
    local old = badges[model]
    if old then old:Destroy(); badges[model] = nil end
    local oldSick = sickBadges[model]
    if oldSick then oldSick:Destroy(); sickBadges[model] = nil end
end)

local function formatFeedback(raw: string): string
    -- [Feeding 2026-12-08] ข้อความจาก FeedingManager
    local parts = string.split(raw, ":")
    local head = parts[1]
    local fd = foodDef(parts[2])
    local fTH, fEN = (fd and fd.NameTH) or "อาหาร", (fd and fd.NameEN) or "Food"
    if raw:sub(1, 10) == "WaterOnly|" then
        return L("เติมน้ำแล้ว แต่ ", "Water poured, but ") .. formatFeedback(raw:sub(11))
    elseif head == "FeedStarted" then
        local n = tonumber(parts[3]) or 0
        return L(("เท%s %d ถุงแล้ว! หมูกำลังเข้าคิวกิน"):format(fTH, n), ("Poured %d bags of %s! Pigs are lining up"):format(n, fEN))
    elseif head == "NotEnoughFood" then
        local have, need = tonumber(parts[3]) or 0, tonumber(parts[4]) or 0
        return L(("%sไม่พอ! มี %d ต้องใช้ %d ถุง (ซื้อที่ร้านลิลี่)"):format(fTH, have, need), ("Not enough %s: have %d, need %d (buy at Lily's shop)"):format(fEN, have, need))
    elseif head == "FeedDone" then
        return L(("ให้อาหารเสร็จ! หมูกิน %s/%s ตัว"):format(parts[3] or "0", parts[4] or "0"), ("Feeding done! %s/%s pigs ate"):format(parts[3] or "0", parts[4] or "0"))
    elseif raw == "FeedingBusy" then
        return L("หมูกำลังกินอยู่ รอให้กินเสร็จก่อนนะ!", "Pigs are still eating, wait until they finish!")
    elseif raw == "NoPigs" then
        return L("ยังไม่มีหมูในคอก", "No pigs in your pen")
    elseif raw == "AllPigsFull" then
        return L("น้องหมูทุกตัวยังอิ่มอยู่ (ความอิ่ม > 50%)", "All pigs are still full (> 50%)")
    elseif raw == "InvalidFood" then
        return L("ไม่รู้จักอาหารชนิดนี้", "Unknown food")
    elseif raw == "WaterFull" then
        return L("น้ำเต็มรางแล้ว", "Water is already full")
    end
    if raw:sub(1, 13) == "BothRefilled:" then
        local tid = raw:sub(14)
        local t = foodDef(tid)
        return L("เทน้ำ + " .. (t and t.NameTH or "อาหาร") .. " แล้ว!", "Poured Water + " .. (t and t.NameEN or "Feed") .. "!")
    elseif raw:sub(1, 13) == "FoodRefilled:" then
        local tid = raw:sub(14)
        local t = Config.FeedTiers[tid]
        return L("เท " .. (t and t.NameTH or "อาหาร") .. " แล้ว! (น้ำหนัก +" .. tostring(t and t.WeightBonus or 0.5) .. " kg/มื้อ)",
            "Poured " .. (t and t.NameEN or "Feed") .. "! (+" .. tostring(t and t.WeightBonus or 0.5) .. " kg/meal)")
    elseif raw == "WaterRefilled" then
        return L("เติมน้ำสะอาดเต็มรางแล้ว!", "Poured fresh water!")
    elseif raw == "Insufficient" then
        return L("เหรียญไม่พอสำหรับอาหารชนิดนี้!", "Not enough coins for this feed!")
    end
    return text(raw)
end

local lastLanguage, lastWater
task.spawn(function()
    while task.wait(0.24) do
        local root = player.Character and player.Character.PrimaryPart
        local id = player:GetAttribute("FarmId")
        if id ~= farmId or not station or not station.Parent then
            farmId = id
            local world = workspace:FindFirstChild("World")
            local farms = world and world:FindFirstChild("FarmPlots")
            local farm = farms and id and farms:FindFirstChild("Farm " .. tostring(id))
            local obstacles = farm and farm:FindFirstChild("FarmObstacles")
            station = obstacles and obstacles:FindFirstChild("FoodAndWaterStation")
            lastLanguage, lastWater = nil, nil
        end

        -- Auto-close modal if player walks far away from the trough
        local basePart = station and (station:FindFirstChild("CradledBase", true) or station:FindFirstChild("FoodCompartment", true))
        if panel.Visible and (not root or not basePart or (root.Position - (basePart :: BasePart).Position).Magnitude > Config.InteractionDistance + 12) then
            panel.Visible = false
        end

        if station and lastLanguage ~= player:GetAttribute("PigUILanguage") then
            lastLanguage = player:GetAttribute("PigUILanguage") or "th"
            for _, d in ipairs(screen:GetDescendants()) do applyLangFont(d) end
            for _, lbl in ipairs({ heading, foodLbl, waterLbl, pickTitle, message, btnFood, btnWater, btnBoth }) do
                local lim = lbl:FindFirstChildOfClass("UITextSizeConstraint")
                if lim then
                    local baseMax = lbl:GetAttribute("_BaseMax") or lim.MaxTextSize
                    local baseMin = lbl:GetAttribute("_BaseMin") or lim.MinTextSize
                    local th = lastLanguage ~= "en"
                    lim.MinTextSize = if th then math.min(baseMax, baseMin + 1) else baseMin
                    lim.MaxTextSize = if th then math.round(baseMax * 1.2) else baseMax
                end
            end
            for _, card in pairs(tierCards) do
                for _, lbl in ipairs({ card.Title, card.Desc, card.Price }) do
                    local lim = lbl:FindFirstChildOfClass("UITextSizeConstraint")
                    if lim then
                        local baseMax = lbl:GetAttribute("_BaseMax") or lim.MaxTextSize
                        local baseMin = lbl:GetAttribute("_BaseMin") or lim.MinTextSize
                        local th = lastLanguage ~= "en"
                        lim.MinTextSize = if th then math.min(baseMax, baseMin + 1) else baseMin
                        lim.MaxTextSize = if th then math.round(baseMax * 1.2) else baseMax
                    end
                end
            end
            local openPrompt = station:FindFirstChild("OpenTroughUI", true)
            if openPrompt and openPrompt:IsA("ProximityPrompt") then
                openPrompt.ActionText = L("ให้อาหาร / เติมน้ำ", "Feed / Water Pigs")
                openPrompt.ObjectText = text("Trough")
            end
        end

        if station then
            local current = station:GetAttribute("WaterAmount")
            local waterPart = station:FindFirstChild("DrinkingWaterCompartment", true)
            if root and waterPart and waterPart:IsA("BasePart") and current and lastWater and current > 0 and current < lastWater
                and (root.Position - waterPart.Position).Magnitude <= 36 then
                spawnWaterRipple(waterPart)
            end
            lastWater = current
        end

        if panel.Visible and station then
            local fAmt = tonumber(station:GetAttribute("FoodAmount")) or 0
            local wAmt = tonumber(station:GetAttribute("WaterAmount")) or 0
            -- [Feeding 2026-12-08] แสดงสถานะรอบให้อาหาร + จำนวนถุงที่ต้องใช้ (N = จำนวนหมูในคอก)
            local curTier = foodDef(tostring(station:GetAttribute("FeedFoodId") or station:GetAttribute("FeedTier") or "RiceBran")) or Config.FeedTiers.Standard
            local feeding = station:GetAttribute("IsFeeding") == true
            local need = tonumber(player:GetAttribute("FeedRequiredBags")) or 0
            heading.Text = L("รางอาหารและน้ำ", "Feed & Water")
            if feeding then
                local rem = tonumber(station:GetAttribute("FoodRemaining")) or 0
                local tot = tonumber(station:GetAttribute("FoodTotal")) or 0
                foodLbl.Text = L(("กำลังให้%s เหลือ %d/%d"):format(curTier.NameTH, rem, tot), ("Feeding %s: %d/%d left"):format(curTier.NameEN, rem, tot))
                foodBar.Size = UDim2.fromScale(if tot > 0 then math.clamp(rem / tot, 0, 1) else 0, 1)
            else
                foodLbl.Text = L("รางอาหารว่าง พร้อมเท", "Trough empty, ready")
                foodBar.Size = UDim2.fromScale(math.clamp(fAmt / Config.Food.Capacity, 0, 1), 1)
            end
            waterLbl.Text = ("%s  %d / %d"):format(L("น้ำสะอาด", "Water"), wAmt, Config.Water.Capacity)
            waterBar.Size = UDim2.fromScale(math.clamp(wAmt / Config.Water.Capacity, 0, 1), 1)
            pickTitle.Text = L(("หมูในคอก %d ตัว → ใช้อาหารชนิดเดียวกัน %d ถุง"):format(need, need), ("%d pigs in pen → needs %d bags of one food"):format(need, need))

            for _, tid in ipairs(FOOD_ORDER) do
                local t = foodDef(tid)
                local c = tierCards[tid]
                if t and c then
                    local own = ownedFood[tid] or 0
                    c.Title.Text = L(t.NameTH, t.NameEN)
                    c.Desc.Text = L(("มี %d ถุง"):format(own), ("Own %d bags"):format(own))
                    c.Desc.TextColor3 = if own >= need and need > 0 then C(36, 148, 68) else C(196, 62, 62)
                    c.Price.Text = L(("%s เหรียญ/ถุง"):format(tostring(t.Price or t.Cost or 0)), ("%s coins/bag"):format(tostring(t.Price or t.Cost or 0)))
                    if c.Happy then -- [FoodHappiness 2026-12-14]
                        local hp = tonumber(t.Happiness) or 0
                        c.Happy.Text = L(("+%d ความสุข"):format(hp), ("+%d Happy"):format(hp))
                    end
                end
            end

            local sel = foodDef(selectedTier) or Config.FeedTiers.Standard
            btnFood.Text = if feeding then L("หมูกำลังกิน… รอสักครู่", "Pigs eating… wait") else L(("เท%s %d ถุง"):format(sel.NameTH, need), ("Pour %d %s"):format(need, sel.NameEN))
            btnWater.Text = L("เทน้ำสะอาด (ฟรี)", "Pour Water (Free)")
            btnBoth.Text = L(("เทน้ำ + %s %d ถุง"):format(sel.NameTH, need), ("Water + %d %s"):format(need, sel.NameEN))
            message.Text = if notice and os.clock() < expires then formatFeedback(notice) else ""
        end

        for _, model in Collection:GetTagged(Tag) do
            if not model:IsA("Model") or not model.PrimaryPart then continue end
            local isOwner = model:GetAttribute("OwnerUserId") == player.UserId
            local near = root and (root.Position - model.PrimaryPart.Position).Magnitude <= 56
            if not near or model:GetAttribute("StudioTestPig") then
                if badges[model] then badges[model].Enabled = false end
                if sickBadges[model] then sickBadges[model].Enabled = false end
                continue
            end

            local bill = badges[model] or badge(model)
            local extY = model:GetExtentsSize().Y
            bill.StudsOffsetWorldSpace = V(0, math.max(2.8, extY * 0.95 + 1.25), 0)

            -- Hide StageCard and Activity pills above pigs; only show PregnantCard when pregnant!
            local card = bill:FindFirstChild("StageCard") :: Frame?
            if card then
                card.Visible = false
            end

            local isPreg = model:GetAttribute("IsPregnant") == true
            local pregRem = tonumber(model:GetAttribute("PregnancyRemaining")) or 0
            local pregCard = bill:FindFirstChild("PregnantCard") :: Frame?
            if pregCard then
                pregCard.Position = UDim2.fromScale(0.5, 0.5)
                pregCard.Visible = isPreg
                if isPreg then
                    local pm = math.floor(pregRem / 60)
                    local ps = math.floor(pregRem % 60)
                    local pTxt = pregCard:FindFirstChild("PregText") :: TextLabel?
                    if pTxt then
                        if pregRem <= 0 then -- [PlayerBirth 2026-12-19]
                            pTxt.Text = L("พร้อมคลอด! กดที่หมู", "Ready! Tap the pig")
                        else
                            pTxt.Text = L(("ตั้งท้อง • %02d:%02d"):format(pm, ps), ("Pregnant • %02d:%02d"):format(pm, ps))
                        end
                    end
                end
            end

            local act = bill:FindFirstChild("Activity") :: TextLabel?
            if act then
                act.Visible = false
            end
            bill.Enabled = isPreg

            local isSick = model:GetAttribute("IsSick") == true
                or model:GetAttribute("IsPoisoned") == true
                or model:GetAttribute("PigState") == "Sick"
            if isSick then
                local sb = sickBadges[model] or sickBadge(model)
                sb.StudsOffsetWorldSpace = V(0, math.max(2.2, extY * 0.95 + (if isPreg then 2.55 else 0.85)), 0)
                sb.Enabled = true
            elseif sickBadges[model] then
                sickBadges[model].Enabled = false
            end
        end
    end
end)
