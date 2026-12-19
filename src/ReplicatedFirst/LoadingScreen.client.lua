--!strict
--[[
    ============================================================
    HAPPY PIG FARM — ILLUSTRATED LOADING SCREEN + LANGUAGE PICKER
    ============================================================
    Features the custom Happy Pig Farm hero artwork, sunny meadow
    backdrop, smooth glossy progress bar, and instant TH/EN toggle.
]]

local Players = game:GetService("Players")
local ReplicatedFirst = game:GetService("ReplicatedFirst")
local TweenService = game:GetService("TweenService")
local ContentProvider = game:GetService("ContentProvider")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")

ReplicatedFirst:RemoveDefaultLoadingScreen()

local HERO_ART_ID = "rbxassetid://121079830963804"
local LOGO_ART_ID = "rbxassetid://130620569684857"
local SPARKLE_ICON_ID = "rbxassetid://123271059426343"

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")

if not player:GetAttribute("PigUILanguage") then
    player:SetAttribute("PigUILanguage", "th")
end

local TEXT = {
    th = {
        Steps = {
            "กำลังจัดเตรียมฟาร์มและหมู่บ้าน...",
            "กำลังปลุกน้องหมูในคอก...",
            "กำลังเปิดลานกิจกรรมและร้านค้า...",
            "พร้อมเข้าสู่ฟาร์มแล้ว! (กดปุ่มใดก็ได้ หรือ คลิกเพื่อเข้าเกม)",
        },
        Tips = {
            "เคล็ดลับ: กดที่รางอาหารด้านซ้ายเพื่อเลือกอาหารเกรดพรีเมียม เพิ่มน้ำหนักหมูพุ่งไว!",
            "เคล็ดลับ: กดปุ่มที่ดอกทานตะวันยักษ์เพื่อเรียกน้องหมูทุกตัวมาอาบน้ำพร้อมฟองสบู่!",
            "เคล็ดลับ: กดปุ่ม 'น้องหมู' มุมขวาล่างเพื่อดูรายชื่อหมูทั้งหมดและวาร์ปไปดูแลได้ทันที!",
            "เคล็ดลับ: จัดทีมหมู 3 ตัวลุยดันเจี้ยนสู้แม่มดเพื่อรับไอเทมหายากและหมูนินจา!",
        },
        Enter = "เข้าสู่ฟาร์มเลย!",
        Assets = "กำลังโหลดรูปภาพและ UI... %d/%d",
        GameLoad = "กำลังโหลดเกม... %d/%d",
    },
    en = {
        Steps = {
            "Preparing your farm and village...",
            "Waking up the pigs in the barn...",
            "Opening Community Plaza & shops...",
            "Ready! (Press any key or click anywhere to enter)",
        },
        Tips = {
            "Tip: Press E at the left trough to pick premium feed for faster pig weight gain!",
            "Tip: Press the button by the Giant Sunflower to call all your pigs for a bubble bath!",
            "Tip: Click 'My Pigs' at the bottom-right to check all your pigs and locate them!",
            "Tip: Form a 3-pig team in Adventure Dungeon to battle the Witch for rare loot!",
        },
        Enter = "Enter Farm!",
        Assets = "Loading images & UI... %d/%d",
        GameLoad = "Loading game... %d/%d",
    },
}

local function round(inst: Instance, r: number)
    local c = Instance.new("UICorner")
    c.CornerRadius = UDim.new(0, r)
    c.Parent = inst
end
local function stroke(inst: Instance, col: Color3, thick: number, mode: Enum.ApplyStrokeMode?)
    local s = Instance.new("UIStroke")
    s.Color = col
    s.Thickness = thick
    if mode then s.ApplyStrokeMode = mode end
    s.Parent = inst
    return s
end

local screen = Instance.new("ScreenGui")
screen.Name = "HappyPigLoadingScreen"
screen.IgnoreGuiInset = true
screen.ResetOnSpawn = false
screen.DisplayOrder = 100
screen.Parent = playerGui

-- Full-Screen Illustrated Cozy Pig Farm Background (edge-to-edge)
local bg = Instance.new("Frame")
bg.Name = "Backdrop"
bg.Size = UDim2.fromScale(1, 1)
bg.BorderSizePixel = 0
bg.BackgroundColor3 = Color3.fromRGB(118, 198, 242)
bg.Parent = screen

local heroImg = Instance.new("ImageLabel")
heroImg.Name = "FullScreenArt"
heroImg.Size = UDim2.fromScale(1, 1)
heroImg.BackgroundTransparency = 1
heroImg.Image = HERO_ART_ID
heroImg.ScaleType = Enum.ScaleType.Crop
heroImg.ZIndex = 1
heroImg.Parent = bg

pcall(function()
    ContentProvider:PreloadAsync({ heroImg })
end)

-- Subtle bottom & top scrims so text & progress bar stay crisp over the illustration
local bottomScrim = Instance.new("Frame")
bottomScrim.Name = "BottomScrim"
bottomScrim.AnchorPoint = Vector2.new(0, 1)
bottomScrim.Position = UDim2.fromScale(0, 1)
bottomScrim.Size = UDim2.fromScale(1, 0.34)
bottomScrim.BackgroundColor3 = Color3.fromRGB(16, 28, 14)
bottomScrim.BackgroundTransparency = 0
bottomScrim.BorderSizePixel = 0
bottomScrim.ZIndex = 2
bottomScrim.Parent = bg
local scrimGrad = Instance.new("UIGradient")
scrimGrad.Rotation = 90
scrimGrad.Transparency = NumberSequence.new({
    NumberSequenceKeypoint.new(0, 1),
    NumberSequenceKeypoint.new(0.45, 0.72),
    NumberSequenceKeypoint.new(1, 0.38),
})
scrimGrad.Parent = bottomScrim

-- Compact Top-Right Language Switcher Pills
local langRow = Instance.new("Frame")
langRow.Name = "LangRow"
langRow.AnchorPoint = Vector2.new(1, 0)
langRow.Position = UDim2.new(1, -22, 0, 20)
langRow.Size = UDim2.fromOffset(252, 42)
langRow.BackgroundTransparency = 1
langRow.ZIndex = 12
langRow.Parent = bg

local function makeLangBtn(name: string, label: string, xOffset: number, flagId: string, textSize: number): TextButton
    local btn = Instance.new("TextButton")
    btn.Name = name
    btn.Position = UDim2.fromOffset(xOffset, 0)
    btn.Size = UDim2.fromOffset(120, 40)
    btn.Font = Enum.Font.FredokaOne
    btn.TextSize = textSize
    btn.Text = "     " .. label
    btn.BorderSizePixel = 0
    btn.ZIndex = 13
    btn.Parent = langRow
    round(btn, 20)
    stroke(btn, Color3.fromRGB(255, 255, 255), 2, Enum.ApplyStrokeMode.Border)
    local fl = Instance.new("ImageLabel")
    fl.AnchorPoint = Vector2.new(0, 0.5)
    fl.Position = UDim2.new(0, 12, 0.5, 0)
    fl.Size = UDim2.fromOffset(24, 17)
    fl.BackgroundTransparency = 1
    fl.Image = flagId
    fl.ScaleType = Enum.ScaleType.Fit
    fl.ZIndex = 14
    fl.Parent = btn
    return btn
end

local btnTH = makeLangBtn("BtnTH", "ไทย", 0, "rbxassetid://84371641229656", 24)
local btnEN = makeLangBtn("BtnEN", "EN", 132, "rbxassetid://115450673412178", 19)

-- Top-Center Lively Illustrated "Happy Pig Farm" Barn Logo (with halo, sparkles, and animations!)
local titlePlaque = Instance.new("Frame")
titlePlaque.Name = "LogoContainer"
titlePlaque.AnchorPoint = Vector2.new(0.5, 0)
titlePlaque.Position = UDim2.new(0.5, 0, 0, 12)
titlePlaque.Size = UDim2.fromOffset(440, 296)
titlePlaque.BackgroundTransparency = 1
titlePlaque.ZIndex = 6
titlePlaque.Parent = bg

local titleScale = Instance.new("UIScale")
titleScale.Scale = 0.25
titleScale.Parent = titlePlaque

local logoHalo = Instance.new("Frame")
logoHalo.Name = "LogoHalo"
logoHalo.AnchorPoint = Vector2.new(0.5, 0.5)
logoHalo.Position = UDim2.fromScale(0.5, 0.52)
logoHalo.Size = UDim2.fromOffset(330, 220)
logoHalo.BackgroundColor3 = Color3.fromRGB(210, 240, 255)
logoHalo.BackgroundTransparency = 0.72
logoHalo.BorderSizePixel = 0
logoHalo.ZIndex = 5
logoHalo.Parent = titlePlaque
round(logoHalo, 165)

local logoImg = Instance.new("ImageLabel")
logoImg.Name = "LogoArt"
logoImg.AnchorPoint = Vector2.new(0.5, 0.5)
logoImg.Position = UDim2.fromScale(0.5, 0.5)
logoImg.Size = UDim2.fromScale(1, 1)
logoImg.BackgroundTransparency = 1
logoImg.Image = LOGO_ART_ID
logoImg.ScaleType = Enum.ScaleType.Fit
logoImg.Rotation = 0
logoImg.ZIndex = 7
logoImg.Parent = titlePlaque

local sparkleSpecs = {
    { pos = UDim2.fromScale(0.10, 0.24), sz = 32, delay = 0.0 },
    { pos = UDim2.fromScale(0.90, 0.18), sz = 28, delay = 0.35 },
    { pos = UDim2.fromScale(0.06, 0.76), sz = 24, delay = 0.70 },
    { pos = UDim2.fromScale(0.95, 0.78), sz = 30, delay = 1.05 },
}
local logoSparkles: { ImageLabel } = {}
for i, sp in ipairs(sparkleSpecs) do
    local sImg = Instance.new("ImageLabel")
    sImg.Name = "Sparkle" .. i
    sImg.AnchorPoint = Vector2.new(0.5, 0.5)
    sImg.Position = sp.pos
    sImg.Size = UDim2.fromOffset(sp.sz, sp.sz)
    sImg.BackgroundTransparency = 1
    sImg.Image = SPARKLE_ICON_ID
    sImg.ScaleType = Enum.ScaleType.Fit
    sImg.ZIndex = 9
    sImg.Parent = titlePlaque
    local sScale = Instance.new("UIScale")
    sScale.Scale = 0.6
    sScale.Parent = sImg
    table.insert(logoSparkles, sImg)
end

local logoHit = Instance.new("TextButton")
logoHit.Name = "LogoHit"
logoHit.Size = UDim2.fromScale(1, 1)
logoHit.BackgroundTransparency = 1
logoHit.Text = ""
logoHit.ZIndex = 10
logoHit.Parent = titlePlaque

pcall(function()
    ContentProvider:PreloadAsync({ logoImg })
end)

-- Bottom-Center Cozy Loading Dock (cleanly over the open bottom meadow!)
local dock = Instance.new("Frame")
dock.Name = "LoadingDock"
dock.AnchorPoint = Vector2.new(0.5, 1)
dock.Position = UDim2.new(0.5, 0, 1, -20)
dock.Size = UDim2.new(0.92, 0, 0, 178)
dock.BackgroundTransparency = 1
dock.ZIndex = 8
dock.Parent = bg

local dockLimit = Instance.new("UISizeConstraint")
dockLimit.MaxSize = Vector2.new(740, 178)
dockLimit.Parent = dock

local dockScale = Instance.new("UIScale")
dockScale.Scale = 1
dockScale.Parent = dock

local function updateResponsiveLayout()
    local cam = workspace.CurrentCamera
    if not cam then return end
    local vp = cam.ViewportSize
    if vp.X < 40 or vp.Y < 40 then return end
    local s = math.clamp(math.min(vp.X / 960, vp.Y / 620), 0.58, 1.05)
    titleScale.Scale = s
    dockScale.Scale = math.clamp(s, 0.82, 1.05)
    titlePlaque.Position = UDim2.new(0.5, 0, 0, if vp.Y < 520 then 8 else 16)
end
workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(function()
    local cam = workspace.CurrentCamera
    if cam then
        cam:GetPropertyChangedSignal("ViewportSize"):Connect(updateResponsiveLayout)
    end
    updateResponsiveLayout()
end)
if workspace.CurrentCamera then
    workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(updateResponsiveLayout)
end
updateResponsiveLayout()

-- Glossy Capsule Progress Bar
local barBg = Instance.new("Frame")
barBg.Name = "BarBg"
barBg.Position = UDim2.fromOffset(0, 0)
barBg.Size = UDim2.new(1, 0, 0, 38)
barBg.BackgroundColor3 = Color3.fromRGB(28, 36, 52)
barBg.BackgroundTransparency = 0.14
barBg.BorderSizePixel = 0
barBg.ClipsDescendants = true
barBg.ZIndex = 8
barBg.Parent = dock
round(barBg, 19)
stroke(barBg, Color3.fromRGB(255, 224, 96), 3, Enum.ApplyStrokeMode.Border)

local barFill = Instance.new("Frame")
barFill.Name = "Fill"
barFill.Size = UDim2.fromScale(0.1, 1)
barFill.BackgroundColor3 = Color3.fromRGB(255, 255, 255)
barFill.BorderSizePixel = 0
barFill.ZIndex = 9
barFill.Parent = barBg
round(barFill, 19)
local barGrad = Instance.new("UIGradient")
barGrad.Color = ColorSequence.new({
    ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 212, 54)),
    ColorSequenceKeypoint.new(0.55, Color3.fromRGB(132, 226, 76)),
    ColorSequenceKeypoint.new(1, Color3.fromRGB(48, 204, 108)),
})
barGrad.Parent = barFill

local statusLbl = Instance.new("TextLabel")
statusLbl.Name = "Status"
statusLbl.Position = UDim2.fromOffset(16, 0)
statusLbl.Size = UDim2.new(1, -32, 1, 0)
statusLbl.BackgroundTransparency = 1
statusLbl.TextColor3 = Color3.fromRGB(255, 255, 255)
statusLbl.Font = Enum.Font.FredokaOne
statusLbl.TextSize = 24
statusLbl.TextScaled = true
statusLbl.ZIndex = 10
statusLbl.Parent = barBg
stroke(statusLbl, Color3.fromRGB(18, 24, 34), 2)
local statusConstraint = Instance.new("UITextSizeConstraint")
statusConstraint.MinTextSize = 14
statusConstraint.MaxTextSize = 24
statusConstraint.Parent = statusLbl

local tipLbl = Instance.new("TextLabel")
tipLbl.Name = "Tip"
tipLbl.Position = UDim2.fromOffset(8, 44)
tipLbl.Size = UDim2.new(1, -16, 0, 56)
tipLbl.BackgroundTransparency = 1
tipLbl.TextColor3 = Color3.fromRGB(255, 252, 232)
tipLbl.Font = Enum.Font.FredokaOne
tipLbl.TextSize = 23
tipLbl.TextScaled = true
tipLbl.TextWrapped = true
tipLbl.ZIndex = 9
tipLbl.Parent = dock
stroke(tipLbl, Color3.fromRGB(24, 52, 20), 2)
local tipConstraint = Instance.new("UITextSizeConstraint")
tipConstraint.MinTextSize = 14
tipConstraint.MaxTextSize = 23
tipConstraint.Parent = tipLbl

-- Big Juicy Enter Farm Button
local enterBtn = Instance.new("TextButton")
enterBtn.Name = "EnterButton"
enterBtn.AnchorPoint = Vector2.new(0.5, 0)
enterBtn.Position = UDim2.new(0.5, 0, 0, 108)
enterBtn.Size = UDim2.fromOffset(276, 56)
enterBtn.BackgroundColor3 = Color3.fromRGB(54, 198, 96)
enterBtn.TextColor3 = Color3.fromRGB(255, 255, 255)
enterBtn.Font = Enum.Font.FredokaOne
enterBtn.TextSize = 28
enterBtn.TextScaled = true
enterBtn.BorderSizePixel = 0
enterBtn.Visible = false
enterBtn.ZIndex = 10
enterBtn.Parent = dock
round(enterBtn, 18)
local enterConstraint = Instance.new("UITextSizeConstraint")
enterConstraint.MinTextSize = 18
enterConstraint.MaxTextSize = 28
enterConstraint.Parent = enterBtn
local enterPad = Instance.new("UIPadding")
enterPad.PaddingLeft = UDim.new(0, 14)
enterPad.PaddingRight = UDim.new(0, 14)
enterPad.Parent = enterBtn
stroke(enterBtn, Color3.fromRGB(255, 244, 152), 3, Enum.ApplyStrokeMode.Border)
stroke(enterBtn, Color3.fromRGB(18, 54, 24), 2)
local enterGrad = Instance.new("UIGradient")
enterGrad.Rotation = 90
enterGrad.Color = ColorSequence.new({
    ColorSequenceKeypoint.new(0, Color3.fromRGB(92, 232, 118)),
    ColorSequenceKeypoint.new(1, Color3.fromRGB(32, 156, 72)),
})
enterGrad.Parent = enterBtn

local currentStep = 1
local currentTip = math.random(1, 4)
local dismissed = false
local readyToEnter = false
local anyInputConn: RBXScriptConnection? = nil
-- UIAssetPreloader progress (step 3 shows "loaded/total")
local assetLoaded = 0
local assetTotal = 0
-- real game download progress (ContentProvider queue), shown on step 1
local gameDone = 0
local gameTotal = 0

local function applyLanguage(lang: string)
    player:SetAttribute("PigUILanguage", lang)
    local isEN = (lang == "en")
    local dict = TEXT[lang] or TEXT.th
    if currentStep == 1 and gameTotal > 0 then
        statusLbl.Text = string.format(dict.GameLoad, math.min(gameDone, gameTotal), gameTotal)
    elseif currentStep == 3 and assetTotal > 0 then
        statusLbl.Text = string.format(dict.Assets, math.min(assetLoaded, assetTotal), assetTotal)
    else
        statusLbl.Text = dict.Steps[currentStep] or dict.Steps[1]
    end
    tipLbl.Text = dict.Tips[currentTip] or dict.Tips[1]
    enterBtn.Text = dict.Enter

    statusConstraint.MaxTextSize = if isEN then 19 else 24
    tipConstraint.MaxTextSize = if isEN then 18 else 23
    enterConstraint.MaxTextSize = if isEN then 23 else 28

    btnTH.Font = Enum.Font.GothamBlack
    statusLbl.Font = if isEN then Enum.Font.FredokaOne else Enum.Font.GothamBold
    tipLbl.Font = if isEN then Enum.Font.FredokaOne else Enum.Font.GothamBold
    enterBtn.Font = if isEN then Enum.Font.FredokaOne else Enum.Font.GothamBlack

    local activeBg = Color3.fromRGB(255, 196, 46)
    local activeTxt = Color3.fromRGB(48, 28, 12)
    local idleBg = Color3.fromRGB(26, 34, 52)
    local idleTxt = Color3.fromRGB(242, 246, 255)

    btnTH.BackgroundColor3 = if not isEN then activeBg else idleBg
    btnTH.TextColor3 = if not isEN then activeTxt else idleTxt
    btnEN.BackgroundColor3 = if isEN then activeBg else idleBg
    btnEN.TextColor3 = if isEN then activeTxt else idleTxt
end

btnTH.Activated:Connect(function() applyLanguage("th") end)
btnEN.Activated:Connect(function() applyLanguage("en") end)
applyLanguage(player:GetAttribute("PigUILanguage") or "th")

-- Lively Pop-In + Heartbeat Bounce + Tilt + Sparkle Shimmer for the Happy Pig Farm Logo!
local logoImgScale = Instance.new("UIScale")
logoImgScale.Scale = 1
logoImgScale.Parent = logoImg

local function playLogoBounce()
    TweenService:Create(logoImgScale, TweenInfo.new(0.14, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1.12 }):Play()
    TweenService:Create(logoImg, TweenInfo.new(0.14, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Rotation = 3.5 }):Play()
    task.delay(0.16, function()
        if dismissed or not screen.Parent then return end
        TweenService:Create(logoImgScale, TweenInfo.new(0.28, Enum.EasingStyle.Elastic, Enum.EasingDirection.Out), { Scale = 1.0 }):Play()
        TweenService:Create(logoImg, TweenInfo.new(0.28, Enum.EasingStyle.Elastic, Enum.EasingDirection.Out), { Rotation = 0 }):Play()
    end)
end

local closeLoading: () -> ()
logoHit.MouseEnter:Connect(playLogoBounce)
logoHit.Activated:Connect(function()
    if readyToEnter then
        closeLoading()
    else
        playLogoBounce()
    end
end)

task.spawn(function()
    updateResponsiveLayout()
    local targetScale = titleScale.Scale
    titleScale.Scale = 0.2
    TweenService:Create(titleScale, TweenInfo.new(0.55, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = targetScale }):Play()
    TweenService:Create(logoImg, TweenInfo.new(0.55, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Rotation = 0 }):Play()
    task.wait(0.6)

    for i, sImg in ipairs(logoSparkles) do
        local sc = sImg:FindFirstChildOfClass("UIScale")
        if sc then
            task.spawn(function()
                task.wait(sparkleSpecs[i].delay)
                while not dismissed and screen.Parent do
                    TweenService:Create(sc, TweenInfo.new(0.55, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), { Scale = 1.25 }):Play()
                    TweenService:Create(sImg, TweenInfo.new(0.55, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), { Rotation = 25, ImageTransparency = 0 }):Play()
                    task.wait(0.55)
                    if dismissed or not screen.Parent then break end
                    TweenService:Create(sc, TweenInfo.new(0.55, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), { Scale = 0.55 }):Play()
                    TweenService:Create(sImg, TweenInfo.new(0.55, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), { Rotation = -15, ImageTransparency = 0.35 }):Play()
                    task.wait(0.55)
                end
            end)
        end
    end

    local step = 0
    while not dismissed and screen.Parent do
        step += 1
        local tilt = if step % 2 == 1 then 2.4 else -2.4
        TweenService:Create(logoImg, TweenInfo.new(0.85, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), { Rotation = tilt }):Play()
        TweenService:Create(logoImgScale, TweenInfo.new(0.42, Enum.EasingStyle.Sine, Enum.EasingDirection.Out), { Scale = 1.05 }):Play()
        TweenService:Create(logoHalo, TweenInfo.new(0.85, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), { BackgroundTransparency = 0.55 }):Play()
        task.wait(0.42)
        if dismissed or not screen.Parent then break end
        TweenService:Create(logoImgScale, TweenInfo.new(0.43, Enum.EasingStyle.Sine, Enum.EasingDirection.In), { Scale = 0.99 }):Play()
        TweenService:Create(logoHalo, TweenInfo.new(0.43, Enum.EasingStyle.Sine, Enum.EasingDirection.In), { BackgroundTransparency = 0.78 }):Play()
        task.wait(0.43)
    end
end)

-- Christmas Falling Snow Effect (smooth 60fps pure UI snowflakes — no Unicode tofu boxes!)
local snowLayer = Instance.new("Frame")
snowLayer.Name = "ChristmasSnowLayer"
snowLayer.Size = UDim2.fromScale(1, 1)
snowLayer.BackgroundTransparency = 1
snowLayer.ClipsDescendants = true
snowLayer.ZIndex = 4
snowLayer.Parent = bg

local logoSnowLayer = Instance.new("Frame")
logoSnowLayer.Name = "LogoSnowLayer"
logoSnowLayer.Size = UDim2.fromScale(1.22, 1.18)
logoSnowLayer.AnchorPoint = Vector2.new(0.5, 0.5)
logoSnowLayer.Position = UDim2.fromScale(0.5, 0.5)
logoSnowLayer.BackgroundTransparency = 1
logoSnowLayer.ClipsDescendants = true
logoSnowLayer.ZIndex = 9
logoSnowLayer.Parent = titlePlaque

type SnowFlake = {
    node: Frame,
    x: number,
    y: number,
    vy: number,
    vx: number,
    swayAmp: number,
    swayFreq: number,
    phase: number,
    isCrystal: boolean,
    rotSpeed: number,
}
local snowFlakes: { SnowFlake } = {}

local function createSnowflake(parentLayer: Frame, isLogoFlake: boolean, idx: number)
    local isCrystal = (idx % 4 == 0)
    local sz = if isLogoFlake
        then (6 + (idx % 4) * 3)
        else (4 + (idx % 5) * 3)

    local node = Instance.new("Frame")
    node.Name = "Snow_" .. idx
    node.AnchorPoint = Vector2.new(0.5, 0.5)
    node.Size = UDim2.fromOffset(sz, sz)
    node.BorderSizePixel = 0
    node.ZIndex = parentLayer.ZIndex
    node.Parent = parentLayer

    if isCrystal then
        -- 6-point crystal star built from 3 thin crossed white bars
        node.BackgroundTransparency = 1
        local barSz = math.max(sz + 4, 10)
        node.Size = UDim2.fromOffset(barSz, barSz)
        for _, deg in ipairs({ 0, 60, 120 }) do
            local bar = Instance.new("Frame")
            bar.AnchorPoint = Vector2.new(0.5, 0.5)
            bar.Position = UDim2.fromScale(0.5, 0.5)
            bar.Size = UDim2.new(1, 0, 0, 2)
            bar.Rotation = deg
            bar.BackgroundColor3 = Color3.fromRGB(242, 250, 255)
            bar.BackgroundTransparency = if isLogoFlake then 0.12 else 0.22
            bar.BorderSizePixel = 0
            bar.ZIndex = parentLayer.ZIndex
            bar.Parent = node
            round(bar, 2)
        end
    else
        -- Soft glowing circular snow puff
        node.BackgroundColor3 = if idx % 3 == 0 then Color3.fromRGB(224, 244, 255) else Color3.fromRGB(255, 255, 255)
        node.BackgroundTransparency = if isLogoFlake then (0.12 + (idx % 3) * 0.14) else (0.14 + (idx % 4) * 0.16)
        local c = Instance.new("UICorner")
        c.CornerRadius = UDim.new(1, 0)
        c.Parent = node
        if sz >= 10 then
            local glow = Instance.new("UIStroke")
            glow.Color = Color3.fromRGB(210, 238, 255)
            glow.Thickness = 2
            glow.Transparency = 0.65
            glow.Parent = node
        end
    end

    local startX = ((idx * 37 + (if isLogoFlake then 17 else 11)) % 96 + 2) / 100
    local startY = ((idx * 23) % 108 - 4) / 100
    node.Position = UDim2.fromScale(startX, startY)

    table.insert(snowFlakes, {
        node = node,
        x = startX,
        y = startY,
        vy = if isLogoFlake then (0.18 + (idx % 3) * 0.06) else (0.07 + (idx % 5) * 0.032),
        vx = if isLogoFlake then 0.015 else (0.012 + (idx % 3) * 0.008),
        swayAmp = if isLogoFlake then 0.025 else (0.012 + (idx % 3) * 0.006),
        swayFreq = 1.2 + (idx % 4) * 0.35,
        phase = idx * 1.13,
        isCrystal = isCrystal,
        rotSpeed = ((idx % 2) * 2 - 1) * (32 + (idx % 3) * 18),
    })
end

for i = 1, 38 do
    createSnowflake(snowLayer, false, i)
end
for i = 1, 10 do
    createSnowflake(logoSnowLayer, true, i)
end

local snowT0 = os.clock()
local snowConn: RBXScriptConnection? = RunService.RenderStepped:Connect(function(dt)
    if dismissed or not screen.Parent then
        if snowConn then snowConn:Disconnect(); snowConn = nil end
        return
    end
    local stepDt = math.min(dt, 0.05)
    local elapsed = os.clock() - snowT0
    for _, sf in ipairs(snowFlakes) do
        sf.y += sf.vy * stepDt
        sf.x += sf.vx * stepDt
        if sf.y > 1.06 then
            sf.y = -0.06
            sf.x = ((sf.x * 100 + 31) % 96 + 2) / 100
        end
        if sf.x > 1.06 then
            sf.x = -0.04
        end
        local drawX = sf.x + math.sin(elapsed * sf.swayFreq + sf.phase) * sf.swayAmp
        sf.node.Position = UDim2.fromScale(drawX, sf.y)
        if sf.isCrystal then
            sf.node.Rotation = (sf.node.Rotation + sf.rotSpeed * stepDt) % 360
        end
    end
end)

closeLoading = function()
    if dismissed then return end
    dismissed = true
    if snowConn then
        snowConn:Disconnect()
        snowConn = nil
    end
    if anyInputConn then
        anyInputConn:Disconnect()
        anyInputConn = nil
    end
    TweenService:Create(bg, TweenInfo.new(0.45, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
        BackgroundTransparency = 1,
    }):Play()
    for _, d in ipairs(screen:GetDescendants()) do
        if d:IsA("TextLabel") or d:IsA("TextButton") then
            TweenService:Create(d, TweenInfo.new(0.32), { TextTransparency = 1, BackgroundTransparency = 1 }):Play()
        elseif d:IsA("ImageLabel") then
            TweenService:Create(d, TweenInfo.new(0.32), { ImageTransparency = 1 }):Play()
        elseif d:IsA("Frame") then
            TweenService:Create(d, TweenInfo.new(0.35), { BackgroundTransparency = 1 }):Play()
        elseif d:IsA("UIStroke") then
            TweenService:Create(d, TweenInfo.new(0.3), { Transparency = 1 }):Play()
        end
    end
    task.wait(0.48)
    if screen.Parent then
        screen:Destroy()
    end
end

enterBtn.Activated:Connect(closeLoading)

local function setProgress(step: number, frac: number)
    currentStep = step
    applyLanguage(player:GetAttribute("PigUILanguage") or "th")
    TweenService:Create(barFill, TweenInfo.new(0.42, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
        Size = UDim2.fromScale(frac, 1),
    }):Play()
end

-- Fallback when the preloader module is missing: the original short fake progress.
local function legacyProgress()
    if not game:IsLoaded() then
        game.Loaded:Wait()
    end
    task.wait(0.45)
    setProgress(2, 0.62)
    task.wait(0.5)
    setProgress(3, 0.88)
    task.wait(0.45)
end

-- Wait until the images & UI assets the player will see are downloaded
-- (UIAssetPreloader has its own hard timeout, so entry is never blocked forever).
local function preloadAssets(): boolean
    -- (no game.Loaded wait here: the preloader itself tracks the real game download)
    local shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared", 30)
    local modules = shared and shared:WaitForChild("Modules", 10)
    local mod = modules and modules:WaitForChild("UIAssetPreloader", 10)
    if not (mod and mod:IsA("ModuleScript")) then
        return false
    end
    local okReq, Preloader = pcall(require, mod)
    if not okReq or type(Preloader) ~= "table" then
        warn("[LoadingScreen] UIAssetPreloader require failed: " .. tostring(Preloader))
        return false
    end

    local phase = "game"
    local running = true
    -- Throttled UI updater (callbacks can fire hundreds of times)
    task.spawn(function()
        local lastText = ""
        while running and not dismissed and screen.Parent do
            local key = phase .. ":" .. gameDone .. "/" .. gameTotal .. ":" .. assetLoaded .. "/" .. assetTotal
            if key ~= lastText then
                lastText = key
                if phase == "game" then
                    local gf = if gameTotal > 0 then math.clamp(gameDone / gameTotal, 0, 1) else 0
                    setProgress(1, 0.05 + 0.45 * gf)
                elseif phase == "ui" then
                    setProgress(2, 0.52)
                else
                    local frac = if assetTotal > 0 then math.clamp(assetLoaded / assetTotal, 0, 1) else 1
                    setProgress(3, 0.52 + 0.46 * frac)
                end
            end
            task.wait(0.15)
        end
    end)

    local okRun, result = pcall(Preloader.run, {
        excludeGui = screen.Name,
        onProgress = function(loaded: number, total: number, ph: string)
            if ph == "game" then
                gameDone = loaded
                gameTotal = total
            else
                assetLoaded = loaded
                assetTotal = total
            end
            if ph == "game" or ph == "ui" or ph == "assets" then
                phase = ph
            end
        end,
    })
    running = false
    if okRun and type(result) == "table" then
        player:SetAttribute("UIPreloadTotal", result.total)
        player:SetAttribute("UIPreloadLoaded", result.loaded)
        player:SetAttribute("UIPreloadFailed", result.failed)
        player:SetAttribute("UIPreloadTimedOut", result.timedOut)
        player:SetAttribute("UIPreloadSeconds", math.floor(result.elapsed * 10 + 0.5) / 10)
    else
        warn("[LoadingScreen] UIAssetPreloader.run error: " .. tostring(result))
    end
    return true
end

task.spawn(function()
    setProgress(1, 0.05)
    if not preloadAssets() then
        legacyProgress()
    end
    setProgress(4, 1.0)
    enterBtn.Visible = true
    readyToEnter = true

    anyInputConn = UserInputService.InputBegan:Connect(function(input, _gameProcessed)
        if not readyToEnter or dismissed then return end
        local ut = input.UserInputType
        if ut == Enum.UserInputType.Keyboard
            or ut == Enum.UserInputType.MouseButton1
            or ut == Enum.UserInputType.MouseButton2
            or ut == Enum.UserInputType.Touch
            or ut == Enum.UserInputType.Gamepad1 then
            -- Don't dismiss if the player is clicking the TH/EN language toggle buttons
            if ut == Enum.UserInputType.MouseButton1 or ut == Enum.UserInputType.Touch then
                local objs = playerGui:GetGuiObjectsAtPosition(input.Position.X, input.Position.Y)
                for _, obj in ipairs(objs) do
                    if obj == btnTH or obj == btnEN or obj:IsDescendantOf(langRow) then
                        return
                    end
                end
            end
            closeLoading()
        end
    end)
end)
