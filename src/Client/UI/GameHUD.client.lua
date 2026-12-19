--!strict
--[[
    ============================================================
    HAPPY PIG FARM — UNIFIED GAME HUD & CORE SYSTEM MODALS
    ============================================================
    Includes:
    - TopBar HUD (Farm Lv, Pig Count, Quick Teleport, Language Toggle TH/EN)
    - 2.1 Farm Upgrade & Processing Factory Modal
    - 2.2 Pigdex (Collection Book — active breeds in BreedRegistry)
    - 2.3 Social Visit, Help & Prank / Revenge Modal + Visiting Action Bar
    - 2.3 Festival Mystery Pig Gacha Modal (Mr. Celebration)
    - 2.4 Adventure / Dungeon Battle Modal (Team of 3 vs Monsters & Witch)
    - Live Toast Notifications
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CollectionService = game:GetService("CollectionService")
local ProximityPromptService = game:GetService("ProximityPromptService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local Lighting = game:GetService("Lighting")
local MarketplaceService = game:GetService("MarketplaceService")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Remotes = ReplicatedStorage:WaitForChild("Remotes")

local L10n = require(Shared.Config.Localization)
local GameConfig = require(Shared.Config.GameConfig)
local BreedRegistry = require(Shared.Config.PigBreedRegistry)
local EconomyConfig = require(Shared.Config.PigEconomyConfig)
local AdventureConfig = require(Shared.Config.AdventureConfig)
local ExpeditionConfig = require(Shared.Config.ExpeditionConfig)
local MaterialRegistry = require(Shared.Config.MaterialRegistry)
local FactoryRecipeConfig = require(Shared.Config.FactoryRecipeConfig)
local DailyQuestConfig = require(Shared.Config.DailyQuestConfig)
local LeaderboardConfig = require(Shared.Config.LeaderboardConfig)
local CoopConfig = require(Shared.Config.CoopConfig)
local LiveOpsConfig = require(Shared.Config.LiveOpsConfig)
local PigTag = require(Shared.Config.PigConfig).Tag
local PigPortrait3D = require(Shared.Modules.PigPortrait3D)
local PigInspectController = require((script.Parent.Parent :: Instance):WaitForChild("Controllers"):WaitForChild("PigInspectController") :: any)

local rUpgrade = Remotes:WaitForChild("FarmUpgrade", 15) :: RemoteFunction?
local rFactory = Remotes:WaitForChild("FarmFactory", 15) :: RemoteFunction?
local rPigdex = Remotes:WaitForChild("PigdexQuery", 15) :: RemoteFunction?
local rSocial = Remotes:WaitForChild("SocialAction", 15) :: RemoteFunction?
local rSocialNotify = Remotes:WaitForChild("SocialNotify", 15) :: RemoteEvent?
local rGacha = Remotes:WaitForChild("FestivalGacha", 15) :: RemoteFunction?
local rAdventure = Remotes:WaitForChild("AdventureAction", 15) :: RemoteFunction?
local rExpedition = Remotes:WaitForChild("ExpeditionAction", 15) :: RemoteFunction?
local rDailyQuest = Remotes:WaitForChild("DailyQuestAction", 15) :: RemoteFunction?
local rLeaderboard = Remotes:WaitForChild("LeaderboardQuery", 15) :: RemoteFunction?
local rCoopBoss = Remotes:WaitForChild("CoopBossAction", 15) :: RemoteFunction?
local rAdminPanel = Remotes:FindFirstChild("AdminPanelAction") :: RemoteFunction?
local rStorage = Remotes:WaitForChild("PigStorageAction", 15) :: RemoteFunction?

-- Cozy Valley Palette
local C = {
    Cream = Color3.fromRGB(255, 248, 232),
    Parchment = Color3.fromRGB(246, 231, 202),
    Wood = Color3.fromRGB(98, 60, 38),
    WoodLight = Color3.fromRGB(150, 102, 68),
    Green = Color3.fromRGB(58, 138, 84),
    GreenDark = Color3.fromRGB(44, 108, 66),
    Coral = Color3.fromRGB(206, 82, 74),
    Purple = Color3.fromRGB(124, 76, 168),
    Gold = Color3.fromRGB(224, 162, 48),
    Blue = Color3.fromRGB(64, 128, 178),
    White = Color3.fromRGB(255, 252, 244),
}

local RARITY_COLORS = {
    Common = Color3.fromRGB(145, 138, 125),
    Uncommon = Color3.fromRGB(72, 152, 92),
    Rare = Color3.fromRGB(62, 126, 198),
    Epic = Color3.fromRGB(148, 78, 196),
    Legendary = Color3.fromRGB(222, 158, 38),
    Special = Color3.fromRGB(205, 42, 54),
    Secret = Color3.fromRGB(108, 86, 175),
    Limited = Color3.fromRGB(239, 137, 183),
}

local function lang(): string
    return L10n.GetLanguage(player)
end
local function T(key: string): string
    return L10n.Get(key, lang())
end
local function TF(key: string, ...: any): string
    return L10n.Format(key, lang(), ...)
end

-- UI Builders
local function corner(inst: Instance, r: number)
    local u = Instance.new("UICorner")
    u.CornerRadius = UDim.new(0, r)
    u.Parent = inst
end
local function stroke(inst: Instance, color: Color3, thickness: number)
    local s = Instance.new("UIStroke")
    s.Color = color
    s.Thickness = thickness
    s.Parent = inst
end
local function borderStroke(inst: Instance, color: Color3, thickness: number)
    local s = Instance.new("UIStroke")
    s.Color = color
    s.Thickness = thickness
    s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
    s.Parent = inst
end
local fittedLabels: { TextLabel | TextButton } = {}
local function applyFitSize(lbl: TextLabel | TextButton, minSz: number, maxSz: number)
    local isTh = lang() ~= "en"
    local effMin = if isTh then math.min(maxSz, minSz + 1) else minSz
    local effMax = if isTh then math.round(maxSz * 1.22) else maxSz
    lbl.TextScaled = true
    local lim = lbl:FindFirstChildOfClass("UITextSizeConstraint")
    if not lim then
        lim = Instance.new("UITextSizeConstraint")
        lim.Parent = lbl
    end
    lim.MinTextSize = effMin
    lim.MaxTextSize = effMax
end
local function applyLangFont(inst: Instance)
    if not (inst:IsA("TextLabel") or inst:IsA("TextButton") or inst:IsA("TextBox")) then return end
    local enName = inst:GetAttribute("_EnFont") :: string?
    if not enName then
        enName = inst.Font.Name
        inst:SetAttribute("_EnFont", enName)
    end
    if lang() ~= "en" then
        local thPref = inst:GetAttribute("_ThFont") :: string?
        if thPref == "GothamBlack" then
            inst.Font = Enum.Font.GothamBlack
        else
            inst.Font = Enum.Font.GothamBold
        end
    elseif enName then
        local ok, f = pcall(function() return (Enum.Font :: any)[enName] end)
        if ok and f then inst.Font = f end
    end
end
local function fitText(lbl: TextLabel | TextButton, minSz: number, maxSz: number)
    lbl:SetAttribute("_FitMin", minSz)
    lbl:SetAttribute("_FitMax", maxSz)
    applyFitSize(lbl, minSz, maxSz)
    if not table.find(fittedLabels, lbl) then
        table.insert(fittedLabels, lbl)
        lbl.Destroying:Connect(function()
            local idx = table.find(fittedLabels, lbl)
            if idx then table.remove(fittedLabels, idx) end
        end)
    end
end
local function makeBtn(parent: Instance, name: string, size: UDim2, bg: Color3, textSize: number?, hoverScale: number?): TextButton
    local hScale = hoverScale or 1.05
    local b = Instance.new("TextButton")
    b.Name = name
    b.Size = size
    b.BackgroundColor3 = bg
    b.TextColor3 = Color3.fromRGB(255, 255, 255)
    b.TextStrokeTransparency = 1
    b.Font = Enum.Font.FredokaOne
    b.TextSize = (textSize or 16) + 2
    b.BorderSizePixel = 0
    b.AutoButtonColor = false
    b.ClipsDescendants = true
    b.Parent = parent
    corner(b, 12)
    -- Soft top glossy sheen (never puts UIGradient directly on TextButton so text stays 100% pure bright white!)
    local sheen = Instance.new("Frame")
    sheen.Name = "Sheen"
    sheen.Position = UDim2.fromOffset(3, 2)
    sheen.Size = UDim2.new(1, -6, 0.44, 0)
    sheen.BackgroundColor3 = Color3.fromRGB(255, 255, 255)
    sheen.BackgroundTransparency = 0.80
    sheen.BorderSizePixel = 0
    sheen.ZIndex = 0
    sheen.Parent = b
    corner(sheen, 9)
    local st = Instance.new("UIStroke")
    st.Name = "BorderStroke"
    st.Color = Color3.fromRGB(48, 26, 12)
    st.Thickness = 2.0
    st.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
    st.Parent = b
    local txtSt = Instance.new("UIStroke")
    txtSt.Name = "TextOutline"
    txtSt.Color = Color3.fromRGB(28, 16, 10)
    txtSt.Thickness = 0.6
    txtSt.Transparency = 0.48
    txtSt.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual
    txtSt.Parent = b
    local sc = Instance.new("UIScale")
    sc.Scale = 1
    sc.Parent = b
    b.MouseEnter:Connect(function()
        TweenService:Create(sc, TweenInfo.new(0.12, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = hScale }):Play()
    end)
    b.MouseLeave:Connect(function()
        TweenService:Create(sc, TweenInfo.new(0.12, Enum.EasingStyle.Quad), { Scale = 1 }):Play()
    end)
    b.MouseButton1Down:Connect(function()
        TweenService:Create(sc, TweenInfo.new(0.07), { Scale = 0.96 }):Play()
    end)
    b.MouseButton1Up:Connect(function()
        TweenService:Create(sc, TweenInfo.new(0.12, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = math.max(1, hScale - 0.01) }):Play()
    end)
    return b
end
local function makeLbl(parent: Instance, name: string, pos: UDim2, size: UDim2, textSize: number, bold: boolean?, color: Color3?): TextLabel
    local l = Instance.new("TextLabel")
    l.Name = name
    l.Position = pos
    l.Size = size
    l.BackgroundTransparency = 1
    l.TextColor3 = color or C.Wood
    l.Font = if bold then Enum.Font.BuilderSansBold else Enum.Font.BuilderSansMedium
    l.TextSize = textSize + 2
    l.TextXAlignment = Enum.TextXAlignment.Left
    l.TextWrapped = true
    l.Parent = parent
    return l
end

-- Root ScreenGui
local screen = Instance.new("ScreenGui")
screen.Name = "HappyPigGameHUD"
screen.ResetOnSpawn = false
screen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
screen.DisplayOrder = 22
screen.Parent = playerGui

-- ============================================================
-- AAA GLOSSY ICON ASSETS (Custom 3D Icons uploaded to Roblox)
-- ============================================================
local ICONS = require(Shared.Config.GameIcons)

local function makeIcon(parent: Instance, imageId: string, pxSize: number, pos: UDim2, anchor: Vector2?, zIdx: number?): ImageLabel
    local img = Instance.new("ImageLabel")
    img.Name = "IconArt"
    img.AnchorPoint = anchor or Vector2.new(0, 0.5)
    img.Position = pos
    img.Size = UDim2.fromOffset(pxSize, pxSize)
    img.BackgroundTransparency = 1
    img.Image = imageId
    img.ScaleType = Enum.ScaleType.Fit
    img.ZIndex = zIdx or 4
    img.Parent = parent
    return img
end

local function attachBtnIcon(btn: GuiObject, imageId: string, pxSize: number?, padLeft: number?)
    local s = pxSize or 20
    return makeIcon(btn, imageId, s, UDim2.new(0, padLeft or 10, 0.5, 0), Vector2.new(0, 0.5), btn.ZIndex + 1)
end

local function mountMiniPigPortrait(container: Frame, breedId: string?, pigId: string?, fallbackStrokeCol: Color3?)
    local bId = tostring(breedId or "P001")
    local grad = Instance.new("UIGradient")
    grad.Rotation = 90
    grad.Color = ColorSequence.new({
        ColorSequenceKeypoint.new(0, Color3.fromRGB(112, 210, 255)),
        ColorSequenceKeypoint.new(0.55, Color3.fromRGB(190, 242, 214)),
        ColorSequenceKeypoint.new(1, Color3.fromRGB(118, 200, 108)),
    })
    grad.Parent = container
    if fallbackStrokeCol then
        local st = Instance.new("UIStroke")
        st.Color = fallbackStrokeCol
        st.Thickness = 2
        st.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
        st.Parent = container
    end

    local sourceModel: Model? = nil
    if pigId and pigId ~= "" then
        for _, m in ipairs(CollectionService:GetTagged(PigTag)) do
            if m:IsA("Model") and m:GetAttribute("PigId") == pigId and m.PrimaryPart then
                sourceModel = m
                break
            end
        end
    end
    if not sourceModel then
        local previews = Shared:FindFirstChild("PigPreviews")
        local cand = previews and previews:FindFirstChild(bId)
        if cand and cand:IsA("Model") then
            sourceModel = cand
        end
    end
    if not sourceModel then
        for _, m in ipairs(CollectionService:GetTagged(PigTag)) do
            if m:IsA("Model") and m:GetAttribute("BreedId") == bId and m.PrimaryPart then
                sourceModel = m
                break
            end
        end
    end

    local mounted = false
    if sourceModel then
        local vp = Instance.new("ViewportFrame")
        vp.Size = UDim2.fromScale(1, 1)
        vp.BackgroundTransparency = 1
        vp.ZIndex = container.ZIndex + 1
        vp.Parent = container
        mounted = PigPortrait3D.Mount(vp, sourceModel, {
            ShowPedestal = false,
            InitialAngle = -0.52,
            Pitch = 0.22,
            FOV = 32,
            FillFactor = 1.92,
        }) ~= nil
    end
    if not mounted then
        makeIcon(container, ICONS.Pig, math.floor(math.max(24, container.Size.X.Offset * 0.78)), UDim2.fromScale(0.5, 0.5), Vector2.new(0.5, 0.5), container.ZIndex + 1)
    end
end

local function formatNumber(n: number): string
    local s = tostring(math.floor(n))
    local out = s:reverse():gsub("(%d%d%d)", "%1,"):reverse()
    if out:sub(1, 1) == "," then out = out:sub(2) end
    return out
end

local function addHoverBounce(btn: GuiButton, target: Instance)
    local sc = Instance.new("UIScale")
    sc.Scale = 1
    sc.Parent = target
    btn.MouseEnter:Connect(function()
        TweenService:Create(sc, TweenInfo.new(0.14, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1.07 }):Play()
    end)
    btn.MouseLeave:Connect(function()
        TweenService:Create(sc, TweenInfo.new(0.14, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Scale = 1.0 }):Play()
    end)
    btn.MouseButton1Down:Connect(function()
        TweenService:Create(sc, TweenInfo.new(0.08, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Scale = 0.94 }):Play()
    end)
    btn.MouseButton1Up:Connect(function()
        TweenService:Create(sc, TweenInfo.new(0.14, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1.06 }):Play()
    end)
end

-- Cute Pastel Cozy Cartoon 3D Icon Tile (clean single-border 3D lip, zero overlapping strokes)
local function makeGlossyIconTile(
    parent: Instance,
    name: string,
    iconId: string,
    topCol: Color3,
    botCol: Color3,
    borderCol: Color3,
    tileSize: number?
): (TextButton, TextLabel)
    local sz = tileSize or 78
    local lipH = 4
    local wrap = Instance.new("Frame")
    wrap.Name = name .. "Wrap"
    wrap.Size = UDim2.fromOffset(sz, sz + lipH)
    wrap.BackgroundColor3 = botCol:Lerp(borderCol, 0.34)
    wrap.BorderSizePixel = 0
    wrap.ClipsDescendants = true
    wrap.Parent = parent
    corner(wrap, 18)
    local wrapStroke = Instance.new("UIStroke")
    wrapStroke.Color = borderCol
    wrapStroke.Thickness = 2.4
    wrapStroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
    wrapStroke.Parent = wrap

    local btn = Instance.new("TextButton")
    btn.Name = name
    btn.Position = UDim2.fromOffset(0, 0)
    btn.Size = UDim2.new(1, 0, 1, -lipH)
    btn.BackgroundColor3 = Color3.fromRGB(255, 255, 255)
    btn.BorderSizePixel = 0
    btn.Text = ""
    btn.AutoButtonColor = false
    btn.ClipsDescendants = true
    btn.ZIndex = 2
    btn.Parent = wrap
    corner(btn, 16)

    local grad = Instance.new("UIGradient")
    grad.Rotation = 90
    grad.Color = ColorSequence.new({
        ColorSequenceKeypoint.new(0, topCol),
        ColorSequenceKeypoint.new(0.7, botCol),
        ColorSequenceKeypoint.new(1, botCol:Lerp(borderCol, 0.12)),
    })
    grad.Parent = btn

    local sheen = Instance.new("Frame")
    sheen.Name = "Sheen"
    sheen.Position = UDim2.fromOffset(5, 3)
    sheen.Size = UDim2.new(1, -10, 0.34, 0)
    sheen.BackgroundColor3 = Color3.fromRGB(255, 255, 255)
    sheen.BackgroundTransparency = 0.62
    sheen.BorderSizePixel = 0
    sheen.ZIndex = 3
    sheen.Parent = btn
    corner(sheen, 12)
    local sheenGrad = Instance.new("UIGradient")
    sheenGrad.Rotation = 90
    sheenGrad.Transparency = NumberSequence.new({
        NumberSequenceKeypoint.new(0, 0.15),
        NumberSequenceKeypoint.new(1, 1),
    })
    sheenGrad.Parent = sheen

    -- Big crisp icon image
    local iconImg = Instance.new("ImageLabel")
    iconImg.Name = "Icon"
    iconImg.AnchorPoint = Vector2.new(0.5, 0.5)
    iconImg.Position = UDim2.new(0.5, 0, 0.38, 0)
    iconImg.Size = UDim2.fromOffset(math.floor(sz * 0.56), math.floor(sz * 0.56))
    iconImg.BackgroundTransparency = 1
    iconImg.Image = iconId
    iconImg.ScaleType = Enum.ScaleType.Fit
    iconImg.ZIndex = 6
    iconImg.Parent = btn

    -- Dark espresso brown text with crisp white outline
    local lbl = Instance.new("TextLabel")
    lbl.Name = "Label"
    lbl.AnchorPoint = Vector2.new(0.5, 1)
    lbl.Position = UDim2.new(0.5, 0, 1, -3)
    lbl.Size = UDim2.new(1, -4, 0, 22)
    lbl.BackgroundTransparency = 1
    lbl.Font = Enum.Font.FredokaOne
    lbl.TextColor3 = Color3.fromRGB(68, 34, 16)
    lbl.TextSize = 19
    lbl.TextScaled = true
    lbl.TextTruncate = Enum.TextTruncate.AtEnd
    lbl.Text = ""
    lbl.ZIndex = 7
    lbl.Parent = btn
    lbl:SetAttribute("_ThFont", "GothamBlack")
    fitText(lbl, 10, 18)
    local lblStroke = Instance.new("UIStroke")
    lblStroke.Color = Color3.fromRGB(255, 255, 255)
    lblStroke.Thickness = 2.4
    lblStroke.Transparency = 0
    lblStroke.Parent = lbl

    addHoverBounce(btn, wrap)
    btn.MouseButton1Down:Connect(function()
        TweenService:Create(btn, TweenInfo.new(0.06, Enum.EasingStyle.Quad), { Position = UDim2.fromOffset(0, 2) }):Play()
    end)
    btn.MouseButton1Up:Connect(function()
        TweenService:Create(btn, TweenInfo.new(0.10, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = UDim2.fromOffset(0, 0) }):Play()
    end)
    btn.MouseLeave:Connect(function()
        TweenService:Create(btn, TweenInfo.new(0.10, Enum.EasingStyle.Quad), { Position = UDim2.fromOffset(0, 0) }):Play()
    end)
    return btn, lbl
end

-- Bright Pastel Cream Resource Pill Bar (clean single-border 3D lip)
local function makeResourcePill(
    parent: Instance,
    name: string,
    iconId: string,
    accentCol: Color3,
    accentDark: Color3,
    textCol: Color3,
    onPlusClick: () -> ()
): TextLabel
    local row = Instance.new("Frame")
    row.Name = name
    row.Size = UDim2.fromOffset(232, 48)
    row.BackgroundTransparency = 1
    row.Parent = parent

    local pillShell = Instance.new("Frame")
    pillShell.Name = "Shell"
    pillShell.Position = UDim2.fromOffset(18, 4)
    pillShell.Size = UDim2.fromOffset(198, 42)
    pillShell.BackgroundColor3 = Color3.fromRGB(218, 188, 148)
    pillShell.BorderSizePixel = 0
    pillShell.ClipsDescendants = true
    pillShell.ZIndex = 1
    pillShell.Parent = row
    corner(pillShell, 20)
    local shellStroke = Instance.new("UIStroke")
    shellStroke.Color = Color3.fromRGB(164, 118, 78)
    shellStroke.Thickness = 2.4
    shellStroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
    shellStroke.Parent = pillShell

    -- Main bright warm cream capsule bar
    local pill = Instance.new("Frame")
    pill.Name = "Capsule"
    pill.Position = UDim2.fromOffset(0, 0)
    pill.Size = UDim2.new(1, 0, 1, -4)
    pill.BackgroundColor3 = Color3.fromRGB(255, 255, 255)
    pill.BorderSizePixel = 0
    pill.ZIndex = 2
    pill.Parent = pillShell
    corner(pill, 19)

    local pGrad = Instance.new("UIGradient")
    pGrad.Rotation = 90
    pGrad.Color = ColorSequence.new({
        ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 252, 242)),
        ColorSequenceKeypoint.new(0.65, Color3.fromRGB(252, 242, 218)),
        ColorSequenceKeypoint.new(1, Color3.fromRGB(244, 226, 192)),
    })
    pGrad.Parent = pill

    -- Oversized glossy icon overlapping the left edge cleanly
    local iconImg = Instance.new("ImageLabel")
    iconImg.Name = "Icon"
    iconImg.AnchorPoint = Vector2.new(0.5, 0.5)
    iconImg.Position = UDim2.fromOffset(22, 23)
    iconImg.Size = UDim2.fromOffset(52, 52)
    iconImg.BackgroundTransparency = 1
    iconImg.Image = iconId
    iconImg.ScaleType = Enum.ScaleType.Fit
    iconImg.ZIndex = 6
    iconImg.Parent = row

    -- Crisp dark espresso brown value text centered inside capsule
    local valLbl = Instance.new("TextLabel")
    valLbl.Name = "Value"
    valLbl.Position = UDim2.fromOffset(36, 0)
    valLbl.Size = UDim2.new(1, -56, 1, 0)
    valLbl.BackgroundTransparency = 1
    valLbl.Font = Enum.Font.FredokaOne
    valLbl.TextColor3 = Color3.fromRGB(68, 34, 16)
    valLbl.TextSize = 20
    valLbl.TextXAlignment = Enum.TextXAlignment.Center
    valLbl.Text = "0"
    valLbl.ZIndex = 5
    valLbl.Parent = pill
    local vStroke = Instance.new("UIStroke")
    vStroke.Color = Color3.fromRGB(255, 255, 255)
    vStroke.Thickness = 1.8
    vStroke.Parent = valLbl

    -- Circular bright green '+' action button overlapping the right edge
    local plusBtn = Instance.new("TextButton")
    plusBtn.Name = "PlusBtn"
    plusBtn.AnchorPoint = Vector2.new(0.5, 0.5)
    plusBtn.Position = UDim2.fromOffset(214, 23)
    plusBtn.Size = UDim2.fromOffset(30, 30)
    plusBtn.BackgroundColor3 = Color3.fromRGB(255, 255, 255)
    plusBtn.BorderSizePixel = 0
    plusBtn.Text = "+"
    plusBtn.Font = Enum.Font.FredokaOne
    plusBtn.TextSize = 21
    plusBtn.TextColor3 = Color3.fromRGB(255, 255, 255)
    plusBtn.AutoButtonColor = false
    plusBtn.ZIndex = 7
    plusBtn.Parent = row
    corner(plusBtn, 15)
    local plusGrad = Instance.new("UIGradient")
    plusGrad.Rotation = 90
    plusGrad.Color = ColorSequence.new({
        ColorSequenceKeypoint.new(0, Color3.fromRGB(118, 216, 74)),
        ColorSequenceKeypoint.new(1, Color3.fromRGB(62, 164, 36)),
    })
    plusGrad.Parent = plusBtn
    local plusBorder = Instance.new("UIStroke")
    plusBorder.Color = Color3.fromRGB(142, 92, 48)
    plusBorder.Thickness = 2.0
    plusBorder.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
    plusBorder.Parent = plusBtn
    local plusTxtStroke = Instance.new("UIStroke")
    plusTxtStroke.Color = Color3.fromRGB(68, 34, 16)
    plusTxtStroke.Thickness = 1.8
    plusTxtStroke.Parent = plusBtn
    addHoverBounce(plusBtn, plusBtn)
    plusBtn.Activated:Connect(onPlusClick)

    -- Cute 3-ray golden cartoon sparkle accent on top-right corner
    local rays = Instance.new("Frame")
    rays.Name = "SparkleRays"
    rays.Position = UDim2.fromOffset(206, -4)
    rays.Size = UDim2.fromOffset(22, 22)
    rays.BackgroundTransparency = 1
    rays.ZIndex = 8
    rays.Parent = row
    for idx, spec in ipairs({ { x = 2, y = 2, rot = -32, w = 10 }, { x = 8, y = 7, rot = -12, w = 12 }, { x = 10, y = 14, rot = 10, w = 10 } }) do
        local ray = Instance.new("Frame")
        ray.Position = UDim2.fromOffset(spec.x, spec.y)
        ray.Size = UDim2.fromOffset(spec.w, 4)
        ray.Rotation = spec.rot
        ray.BackgroundColor3 = Color3.fromRGB(255, 206, 46)
        ray.BorderSizePixel = 0
        ray.ZIndex = 8
        ray.Parent = rays
        corner(ray, 2)
        stroke(ray, Color3.fromRGB(255, 255, 255), 1.4)
    end

    return valLbl
end

-- ============================================================
-- TOAST NOTIFICATION BANNER (Clean Top Center — unobstructed!)
-- ============================================================
local toast = Instance.new("Frame")
toast.Name = "Toast"
toast.AnchorPoint = Vector2.new(0.5, 0)
toast.Position = UDim2.new(0.5, 0, 0, 18)
toast.Size = UDim2.new(0.9, 0, 0, 48)
toast.BackgroundColor3 = Color3.fromRGB(255, 246, 224)
toast.Visible = false
toast.ZIndex = 50
toast.Parent = screen
corner(toast, 14)
stroke(toast, Color3.fromRGB(132, 74, 34), 2.5)
local toastLim = Instance.new("UISizeConstraint")
toastLim.MaxSize = Vector2.new(480, 48)
toastLim.Parent = toast

local toastLbl = makeLbl(toast, "Text", UDim2.fromOffset(14, 0), UDim2.new(1, -28, 1, 0), 16, true, Color3.fromRGB(72, 38, 16))
toastLbl.Font = Enum.Font.FredokaOne
toastLbl.TextXAlignment = Enum.TextXAlignment.Center
toastLbl.ZIndex = 51
fitText(toastLbl, 12, 17)

local toastSeq = 0
local function showToast(msg: string, color: Color3?)
    toastSeq += 1
    local mySeq = toastSeq
    toast.BackgroundColor3 = if color then color:Lerp(Color3.fromRGB(255, 246, 224), 0.72) else Color3.fromRGB(255, 246, 224)
    toastLbl.Text = msg
    toast.Visible = true
    toast.Position = UDim2.new(0.5, 0, 0, 6)
    TweenService:Create(toast, TweenInfo.new(0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
        Position = UDim2.new(0.5, 0, 0, 18),
    }):Play()
    task.delay(3.4, function()
        if toastSeq == mySeq then
            toast.Visible = false
        end
    end)
end

-- ============================================================
-- 1. LEFT-SIDE GLOSSY ICON MENU GRID (Cozy 3D Chunky 2x3 Tiles)
-- ============================================================
local leftPanel = Instance.new("Frame")
leftPanel.Name = "LeftIconMenu"
leftPanel.AnchorPoint = Vector2.new(0, 0.5)
leftPanel.Position = UDim2.new(0, 16, 0.42, 0)
leftPanel.Size = UDim2.fromOffset(166, 265)
leftPanel.BackgroundTransparency = 1
leftPanel.Parent = screen

local leftGrid = Instance.new("UIGridLayout")
leftGrid.CellSize = UDim2.fromOffset(78, 83)
leftGrid.CellPadding = UDim2.fromOffset(10, 8)
leftGrid.SortOrder = Enum.SortOrder.LayoutOrder
leftGrid.FillDirection = Enum.FillDirection.Horizontal
leftGrid.FillDirectionMaxCells = 2
leftGrid.Parent = leftPanel

local navButtons: { [string]: TextButton } = {}
local navLabels: { [string]: TextLabel } = {}
local navDefs = {
    { id = "MyFarm",     key = "NavMyFarm",     icon = ICONS.MyFarm,    top = Color3.fromRGB(255, 251, 238), bot = Color3.fromRGB(248, 234, 202), border = Color3.fromRGB(164, 118, 78) },
    { id = "Plaza",      key = "NavPlaza",      icon = ICONS.Plaza,     top = Color3.fromRGB(255, 251, 238), bot = Color3.fromRGB(248, 234, 202), border = Color3.fromRGB(164, 118, 78) },
    { id = "Upgrade",    key = "NavUpgrade",    icon = ICONS.Upgrade,   top = Color3.fromRGB(255, 251, 238), bot = Color3.fromRGB(248, 234, 202), border = Color3.fromRGB(164, 118, 78) },
    { id = "Pigdex",     key = "NavPigdex",     icon = ICONS.Pigdex,    top = Color3.fromRGB(255, 251, 238), bot = Color3.fromRGB(248, 234, 202), border = Color3.fromRGB(164, 118, 78) },
    { id = "Adventure",  key = "NavAdventure",  icon = ICONS.Adventure,  top = Color3.fromRGB(255, 251, 238), bot = Color3.fromRGB(248, 234, 202), border = Color3.fromRGB(164, 118, 78) },
    { id = "Shop",       key = "NavShop",       icon = ICONS.RobuxShop,  top = Color3.fromRGB(255, 251, 238), bot = Color3.fromRGB(248, 234, 202), border = Color3.fromRGB(164, 118, 78) },
}
for i, def in ipairs(navDefs) do
    local b, lbl = makeGlossyIconTile(leftPanel, def.id, def.icon, def.top, def.bot, def.border, 78)
    if b.Parent then (b.Parent :: Frame).LayoutOrder = i end
    navButtons[def.id] = b
    navLabels[def.id] = lbl
end

-- ============================================================
-- 2. BOTTOM-LEFT SETTINGS BUTTON & RESOURCE PILL BARS (Cartoon Farm Wood)
-- ============================================================
local settingsWrap = Instance.new("Frame")
settingsWrap.Name = "SettingsBtnWrap"
settingsWrap.AnchorPoint = Vector2.new(0, 1)
settingsWrap.Position = UDim2.new(0, 16, 1, -18)
settingsWrap.Size = UDim2.fromOffset(52, 54)
settingsWrap.BackgroundTransparency = 1
settingsWrap.Parent = screen

local settingsCard = Instance.new("Frame")
settingsCard.Name = "Card"
settingsCard.Size = UDim2.fromOffset(52, 54)
settingsCard.BackgroundColor3 = Color3.fromRGB(218, 188, 148)
settingsCard.BorderSizePixel = 0
settingsCard.ClipsDescendants = true
settingsCard.ZIndex = 1
settingsCard.Parent = settingsWrap
corner(settingsCard, 15)
local settingsStroke = Instance.new("UIStroke")
settingsStroke.Color = Color3.fromRGB(164, 118, 78)
settingsStroke.Thickness = 2.4
settingsStroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
settingsStroke.Parent = settingsCard

local settingsBtn = Instance.new("TextButton")
settingsBtn.Name = "SettingsButton"
settingsBtn.Position = UDim2.fromOffset(0, 0)
settingsBtn.Size = UDim2.new(1, 0, 1, -4)
settingsBtn.BackgroundColor3 = Color3.fromRGB(255, 255, 255)
settingsBtn.BorderSizePixel = 0
settingsBtn.Text = ""
settingsBtn.AutoButtonColor = false
settingsBtn.ClipsDescendants = true
settingsBtn.ZIndex = 2
settingsBtn.Parent = settingsCard
corner(settingsBtn, 13)

local sBtnGrad = Instance.new("UIGradient")
sBtnGrad.Rotation = 90
sBtnGrad.Color = ColorSequence.new({
    ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 252, 242)),
    ColorSequenceKeypoint.new(0.68, Color3.fromRGB(252, 242, 218)),
    ColorSequenceKeypoint.new(1, Color3.fromRGB(244, 226, 192)),
})
sBtnGrad.Parent = settingsBtn

local sSheen = Instance.new("Frame")
sSheen.Position = UDim2.fromOffset(5, 3)
sSheen.Size = UDim2.new(1, -10, 0.34, 0)
sSheen.BackgroundColor3 = Color3.fromRGB(255, 255, 255)
sSheen.BackgroundTransparency = 0.62
sSheen.BorderSizePixel = 0
sSheen.ZIndex = 3
sSheen.Parent = settingsBtn
corner(sSheen, 8)
local sSheenGrad = Instance.new("UIGradient")
sSheenGrad.Rotation = 90
sSheenGrad.Transparency = NumberSequence.new({
    NumberSequenceKeypoint.new(0, 0.15),
    NumberSequenceKeypoint.new(1, 1),
})
sSheenGrad.Parent = sSheen

local settingsGearImg = Instance.new("ImageLabel")
settingsGearImg.Name = "GearIcon"
settingsGearImg.AnchorPoint = Vector2.new(0.5, 0.5)
settingsGearImg.Position = UDim2.fromScale(0.5, 0.5)
settingsGearImg.Size = UDim2.fromOffset(30, 30)
settingsGearImg.BackgroundTransparency = 1
settingsGearImg.Image = ICONS.Settings
settingsGearImg.ScaleType = Enum.ScaleType.Fit
settingsGearImg.ZIndex = 5
settingsGearImg.Parent = settingsBtn

local settingsLbl = Instance.new("TextLabel")
settingsLbl.Name = "Label"
settingsLbl.Visible = false
settingsLbl.Position = UDim2.fromOffset(32, 0)
settingsLbl.Size = UDim2.new(1, -38, 1, 0)
settingsLbl.BackgroundTransparency = 1
settingsLbl.Font = Enum.Font.FredokaOne
settingsLbl.TextColor3 = Color3.fromRGB(68, 34, 16)
settingsLbl.TextSize = 17
settingsLbl.Text = "ตั้งค่า"
settingsLbl.ZIndex = 5
settingsLbl.Parent = settingsBtn
settingsLbl:SetAttribute("_ThFont", "GothamBlack")
fitText(settingsLbl, 12, 18)
stroke(settingsLbl, Color3.fromRGB(255, 255, 255), 2.2)
addHoverBounce(settingsBtn, settingsCard)
settingsBtn.MouseButton1Down:Connect(function()
    TweenService:Create(settingsBtn, TweenInfo.new(0.06, Enum.EasingStyle.Quad), { Position = UDim2.fromOffset(0, 2) }):Play()
end)
settingsBtn.MouseButton1Up:Connect(function()
    TweenService:Create(settingsBtn, TweenInfo.new(0.10, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = UDim2.fromOffset(0, 0) }):Play()
end)
settingsBtn.MouseLeave:Connect(function()
    TweenService:Create(settingsBtn, TweenInfo.new(0.10, Enum.EasingStyle.Quad), { Position = UDim2.fromOffset(0, 0) }):Play()
end)

local rightStack = Instance.new("Frame")
rightStack.Name = "RightResourceBars"
rightStack.AnchorPoint = Vector2.new(1, 0)
rightStack.Position = UDim2.new(1, -18, 0, 14)
rightStack.Size = UDim2.fromOffset(232, 170)
rightStack.BackgroundTransparency = 1
rightStack.Parent = screen

local rightList = Instance.new("UIListLayout")
rightList.FillDirection = Enum.FillDirection.Vertical
rightList.HorizontalAlignment = Enum.HorizontalAlignment.Right
rightList.SortOrder = Enum.SortOrder.LayoutOrder
rightList.Padding = UDim.new(0, 14)
rightList.Parent = rightStack

local openUpgradeCallback: (() -> ())? = nil
local coinValueLbl = makeResourcePill(
    rightStack,
    "CoinsPill",
    ICONS.Coin,
    Color3.fromRGB(255, 206, 46),
    Color3.fromRGB(196, 118, 12),
    Color3.fromRGB(255, 246, 204),
    function()
        if openUpgradeCallback then openUpgradeCallback() end
    end
)
local coinPillRow = rightStack:FindFirstChild("CoinsPill")
if coinPillRow and coinPillRow:IsA("Frame") then coinPillRow.LayoutOrder = 1 end

local statPill = makeResourcePill(
    rightStack,
    "FarmStatsPill",
    ICONS.Pig,
    Color3.fromRGB(58, 206, 255),
    Color3.fromRGB(16, 112, 186),
    Color3.fromRGB(238, 250, 255),
    function()
        if openUpgradeCallback then openUpgradeCallback() end
    end
)
local statPillRow = rightStack:FindFirstChild("FarmStatsPill")
if statPillRow and statPillRow:IsA("Frame") then statPillRow.LayoutOrder = 3 end

-- [CandyCanes 2026-12-13] Santa event currency (saved in player data), shown under Coins
local candyValueLbl = makeResourcePill(
    rightStack,
    "CandyCanesPill",
    "rbxassetid://88554641552680",
    Color3.fromRGB(255, 92, 104),
    Color3.fromRGB(178, 28, 44),
    Color3.fromRGB(255, 236, 238),
    function() end
)
local candyPillRow = rightStack:FindFirstChild("CandyCanesPill")
if candyPillRow and candyPillRow:IsA("Frame") then
    candyPillRow.LayoutOrder = 2
    local plus = candyPillRow:FindFirstChild("PlusBtn", true)
    if plus and plus:IsA("GuiObject") then plus.Visible = false end -- nothing to buy yet
end

-- ============================================================
-- 3. BOTTOM-RIGHT CORE ACTION TILES (Ranks, Bag, My Pigs, Social)
-- ============================================================
local bottomRight = Instance.new("Frame")
bottomRight.Name = "BottomRightIcons"
bottomRight.AnchorPoint = Vector2.new(1, 1)
bottomRight.Position = UDim2.new(1, -18, 1, -18)
bottomRight.Size = UDim2.fromOffset(350, 84)
bottomRight.BackgroundTransparency = 1
bottomRight.Parent = screen

local brLayout = Instance.new("UIListLayout")
brLayout.FillDirection = Enum.FillDirection.Horizontal
brLayout.HorizontalAlignment = Enum.HorizontalAlignment.Right
brLayout.VerticalAlignment = Enum.VerticalAlignment.Bottom
brLayout.SortOrder = Enum.SortOrder.LayoutOrder
brLayout.Padding = UDim.new(0, 10)
brLayout.Parent = bottomRight

local lbBtn, lbLbl = makeGlossyIconTile(
    bottomRight,
    "Leaderboard",
    ICONS.Leaderboard,
    Color3.fromRGB(255, 246, 198),
    Color3.fromRGB(255, 222, 136),
    Color3.fromRGB(184, 134, 52),
    78
)
if lbBtn.Parent then (lbBtn.Parent :: Frame).LayoutOrder = 0 end
navButtons.Leaderboard = lbBtn
navLabels.Leaderboard = lbLbl

local bagBtn, bagLbl = makeGlossyIconTile(
    bottomRight,
    "Bag",
    ICONS.Bag,
    Color3.fromRGB(214, 244, 255),
    Color3.fromRGB(154, 218, 255),
    Color3.fromRGB(82, 144, 198),
    78
)
if bagBtn.Parent then (bagBtn.Parent :: Frame).LayoutOrder = 1 end
navButtons.Bag = bagBtn
navLabels.Bag = bagLbl

local myPigsBtn, myPigsLbl = makeGlossyIconTile(
    bottomRight,
    "MyPigs",
    ICONS.Pig,
    Color3.fromRGB(255, 226, 236),
    Color3.fromRGB(255, 190, 212),
    Color3.fromRGB(196, 102, 136),
    78
)
if myPigsBtn.Parent then (myPigsBtn.Parent :: Frame).LayoutOrder = 2 end
navButtons.MyPigs = myPigsBtn
navLabels.MyPigs = myPigsLbl

local socialBtn, socialLbl = makeGlossyIconTile(
    bottomRight,
    "Social",
    ICONS.Social,
    Color3.fromRGB(214, 252, 216),
    Color3.fromRGB(162, 238, 174),
    Color3.fromRGB(86, 154, 98),
    78
)
if socialBtn.Parent then (socialBtn.Parent :: Frame).LayoutOrder = 3 end
navButtons.Social = socialBtn
navLabels.Social = socialLbl

-- ============================================================
-- 3B. COLLAPSIBLE LEFT & RIGHT HUD TOGGLE TABS
-- ============================================================
local leftCollapsed = false
local rightCollapsed = false
player:SetAttribute("HudLeftCollapsed", false)
player:SetAttribute("HudRightCollapsed", false)

local function makeCollapseTab(name: string, initialArrow: string): (Frame, TextButton, TextLabel, Frame)
    local wrap = Instance.new("Frame")
    wrap.Name = name .. "Wrap"
    wrap.Size = UDim2.fromOffset(30, 60)
    wrap.BackgroundTransparency = 1
    wrap.ZIndex = 8
    wrap.Parent = screen

    local card = Instance.new("Frame")
    card.Name = "Card"
    card.Size = UDim2.fromOffset(30, 60)
    card.BackgroundColor3 = Color3.fromRGB(218, 188, 148)
    card.BorderSizePixel = 0
    card.ClipsDescendants = true
    card.ZIndex = 1
    card.Parent = wrap
    corner(card, 12)
    local bStroke = Instance.new("UIStroke")
    bStroke.Color = Color3.fromRGB(164, 118, 78)
    bStroke.Thickness = 2.4
    bStroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
    bStroke.Parent = card

    local btn = Instance.new("TextButton")
    btn.Name = name .. "Btn"
    btn.Position = UDim2.fromOffset(0, 0)
    btn.Size = UDim2.new(1, 0, 1, -4)
    btn.BackgroundColor3 = Color3.fromRGB(255, 255, 255)
    btn.BorderSizePixel = 0
    btn.Text = ""
    btn.AutoButtonColor = false
    btn.ClipsDescendants = true
    btn.ZIndex = 2
    btn.Parent = card
    corner(btn, 10)

    local grad = Instance.new("UIGradient")
    grad.Rotation = 90
    grad.Color = ColorSequence.new({
        ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 252, 242)),
        ColorSequenceKeypoint.new(0.68, Color3.fromRGB(252, 242, 218)),
        ColorSequenceKeypoint.new(1, Color3.fromRGB(244, 226, 192)),
    })
    grad.Parent = btn

    local sheen = Instance.new("Frame")
    sheen.Name = "Sheen"
    sheen.Position = UDim2.fromOffset(4, 3)
    sheen.Size = UDim2.new(1, -8, 0.34, 0)
    sheen.BackgroundColor3 = Color3.fromRGB(255, 255, 255)
    sheen.BackgroundTransparency = 0.62
    sheen.BorderSizePixel = 0
    sheen.ZIndex = 3
    sheen.Parent = btn
    corner(sheen, 8)
    local sheenGrad = Instance.new("UIGradient")
    sheenGrad.Rotation = 90
    sheenGrad.Transparency = NumberSequence.new({
        NumberSequenceKeypoint.new(0, 0.15),
        NumberSequenceKeypoint.new(1, 1),
    })
    sheenGrad.Parent = sheen

    local arrowLbl = Instance.new("TextLabel")
    arrowLbl.Name = "Arrow"
    arrowLbl.Size = UDim2.fromScale(1, 1)
    arrowLbl.BackgroundTransparency = 1
    arrowLbl.Font = Enum.Font.FredokaOne
    arrowLbl.Text = initialArrow
    arrowLbl.TextSize = 18
    arrowLbl.TextColor3 = Color3.fromRGB(68, 34, 16)
    arrowLbl.ZIndex = 5
    arrowLbl.Parent = btn
    stroke(arrowLbl, Color3.fromRGB(255, 255, 255), 1.6)

    local dot = Instance.new("Frame")
    dot.Name = "NotifyDot"
    dot.AnchorPoint = Vector2.new(1, 0)
    dot.Position = UDim2.new(1, 3, 0, -3)
    dot.Size = UDim2.fromOffset(12, 12)
    dot.BackgroundColor3 = Color3.fromRGB(242, 46, 58)
    dot.BorderSizePixel = 0
    dot.Visible = false
    dot.ZIndex = 9
    dot.Parent = wrap
    corner(dot, 6)
    stroke(dot, Color3.new(1, 1, 1), 1.8)

    addHoverBounce(btn, card)
    btn.MouseButton1Down:Connect(function()
        TweenService:Create(btn, TweenInfo.new(0.06, Enum.EasingStyle.Quad), { Position = UDim2.fromOffset(0, 2) }):Play()
    end)
    btn.MouseButton1Up:Connect(function()
        TweenService:Create(btn, TweenInfo.new(0.10, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = UDim2.fromOffset(0, 0) }):Play()
    end)
    btn.MouseLeave:Connect(function()
        TweenService:Create(btn, TweenInfo.new(0.10, Enum.EasingStyle.Quad), { Position = UDim2.fromOffset(0, 0) }):Play()
    end)

    return wrap, btn, arrowLbl, dot
end

local leftToggleWrap, leftToggleBtn, leftToggleArrow, leftToggleDot = makeCollapseTab("LeftCollapse", "◀")
leftToggleWrap.AnchorPoint = Vector2.new(0, 0.5)
leftToggleWrap.Position = UDim2.new(0, 190, 0.42, 44)

local rightToggleWrap, rightToggleBtn, rightToggleArrow, _ = makeCollapseTab("RightCollapse", "▶")
rightToggleWrap.AnchorPoint = Vector2.new(1, 0.5)
rightToggleWrap.Position = UDim2.new(1, -370, 1, -59)

local function updateLeftToggleDot()
    local unread = tonumber(player:GetAttribute("UnreadMailCount")) or 0
    leftToggleDot.Visible = leftCollapsed and unread > 0
end

-- ============================================================
-- VISITING FRIEND ACTION BAR (BOTTOM CENTER — Sleek Dark Glossy Theme)
-- ============================================================
local visitBar = Instance.new("Frame")
visitBar.Name = "VisitBar"
visitBar.AnchorPoint = Vector2.new(0.5, 1)
visitBar.Position = UDim2.new(0.5, 0, 1, -18)
visitBar.Size = UDim2.new(0.94, 0, 0, 84)
visitBar.BackgroundColor3 = Color3.new(1, 1, 1)
visitBar.BackgroundTransparency = 0.02
visitBar.Visible = false
visitBar.Parent = screen
corner(visitBar, 16)
stroke(visitBar, Color3.fromRGB(132, 74, 34), 2.5)
local visitGrad = Instance.new("UIGradient")
visitGrad.Color = ColorSequence.new(Color3.fromRGB(255, 246, 224), Color3.fromRGB(246, 230, 198))
visitGrad.Rotation = 90
visitGrad.Parent = visitBar
local visitMax = Instance.new("UISizeConstraint")
visitMax.MaxSize = Vector2.new(620, 84)
visitMax.Parent = visitBar

local visitTitle = makeLbl(visitBar, "Title", UDim2.fromOffset(14, 6), UDim2.new(1, -28, 0, 26), 16, true, Color3.fromRGB(72, 38, 16))
visitTitle.Font = Enum.Font.FredokaOne
visitTitle.TextXAlignment = Enum.TextXAlignment.Center
fitText(visitTitle, 12, 17)

local visitRow = Instance.new("Frame")
visitRow.Position = UDim2.fromOffset(10, 35)
visitRow.Size = UDim2.new(1, -20, 0, 40)
visitRow.BackgroundTransparency = 1
visitRow.Parent = visitBar
local vLayout = Instance.new("UIListLayout")
vLayout.FillDirection = Enum.FillDirection.Horizontal
vLayout.HorizontalAlignment = Enum.HorizontalAlignment.Center
vLayout.Padding = UDim.new(0, 6)
vLayout.Parent = visitRow

local btnHelpFeed = makeBtn(visitRow, "HelpFeed", UDim2.new(0.25, -5, 0, 38), C.Green, 14)
local btnHelpCure = makeBtn(visitRow, "HelpCure", UDim2.new(0.25, -5, 0, 38), C.GreenDark, 14)
local btnHelpCheer = makeBtn(visitRow, "HelpCheer", UDim2.new(0.25, -5, 0, 38), C.Purple, 14)
local btnBackHome = makeBtn(visitRow, "BackHome", UDim2.new(0.25, -5, 0, 38), C.Wood, 14)
for _, vb in ipairs({ btnHelpFeed, btnHelpCure, btnHelpCheer, btnBackHome }) do
    fitText(vb, 11, 16)
end

local visitingTargetUserId: number? = nil
local visitingTargetName: string = ""
local visitingFarmId: number = 0

-- ============================================================
-- SHARED MODAL CONTAINER (AAA COZY WOODEN-GOLD RIBBON STYLE)
-- ============================================================
local modalBackdrop = Instance.new("Frame")
modalBackdrop.Name = "ModalBackdrop"
modalBackdrop.Position = UDim2.fromOffset(-40, -100)
modalBackdrop.Size = UDim2.new(1, 80, 1, 140)
modalBackdrop.BorderSizePixel = 0
modalBackdrop.BackgroundColor3 = Color3.fromRGB(16, 12, 22)
modalBackdrop.BackgroundTransparency = 0.48
modalBackdrop.Active = true
modalBackdrop.Visible = false
modalBackdrop.ZIndex = 18
modalBackdrop.Parent = screen

local modal = Instance.new("Frame")
modal.Name = "Modal"
modal.AnchorPoint = Vector2.new(0.5, 0.5)
modal.Position = UDim2.fromScale(0.5, 0.52)
modal.Size = UDim2.new(0.92, 0, 0.84, 0)
modal.BackgroundColor3 = Color3.fromRGB(196, 134, 84)
modal.BorderSizePixel = 0
modal.Visible = false
modal.Active = true
modal.ZIndex = 20
modal.Parent = screen
corner(modal, 24)
stroke(modal, Color3.fromRGB(116, 66, 30), 4.2)

local mGrad = Instance.new("UIGradient")
mGrad.Rotation = 90
mGrad.Color = ColorSequence.new({
    ColorSequenceKeypoint.new(0, Color3.fromRGB(204, 142, 92)),
    ColorSequenceKeypoint.new(1, Color3.fromRGB(168, 108, 62)),
})
mGrad.Parent = modal

local modalInner = Instance.new("Frame")
modalInner.Name = "CreamPanel"
modalInner.Position = UDim2.fromOffset(10, 68)
modalInner.Size = UDim2.new(1, -20, 1, -78)
modalInner.BackgroundColor3 = Color3.fromRGB(255, 249, 234)
modalInner.BorderSizePixel = 0
modalInner.ZIndex = 21
modalInner.Parent = modal
corner(modalInner, 18)
stroke(modalInner, Color3.fromRGB(142, 86, 44), 2.2)

local modalScale = Instance.new("UIScale")
modalScale.Scale = 1
modalScale.Parent = modal

-- [MobilePanels 2026-12-14] On short (phone) screens the shared modal (My Pigs, Bag, shops...) kept its
-- desktop-sized cards but got only ~170px of body height, so the content was cut off. When the screen is
-- too short, the modal is laid out at a fixed logical size (same card layout as desktop) and shrunk with
-- modalScale to fit the area under the top bar. Large screens (PC/tablet) keep fitK = 1 (unchanged).
local MODAL_MIN_LOGICAL_H = 400
local MODAL_MIN_LOGICAL_W = 640
local modalFitK = 1
local function fitModalToScreen()
    local sz = screen.AbsoluteSize
    if sz.X < 2 or sz.Y < 2 then return end
    local availW = sz.X * 0.94
    local availH = sz.Y * 0.92
    local k = math.min(1, availH / MODAL_MIN_LOGICAL_H, availW / MODAL_MIN_LOGICAL_W)
    k = math.max(k, 0.5)
    modalFitK = k
    if k < 0.999 then
        modal.Position = UDim2.fromScale(0.5, 0.5)
        modal.Size = UDim2.fromOffset(math.floor(math.min(860, availW / k)), math.floor(math.min(610, availH / k)))
    else
        modal.Position = UDim2.fromScale(0.5, 0.52)
        modal.Size = UDim2.new(0.92, 0, 0.84, 0)
    end
    if modal.Visible then
        modalScale.Scale = k
    end
end
fitModalToScreen()
screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(fitModalToScreen)

modal:GetPropertyChangedSignal("Visible"):Connect(function()
    local vis = modal.Visible
    modalBackdrop.Visible = vis
    leftPanel.Visible = not vis
    bottomRight.Visible = not vis
    rightStack.Visible = not vis
    settingsWrap.Visible = not vis
    leftToggleWrap.Visible = not vis
    rightToggleWrap.Visible = not vis
    if vis then
        fitModalToScreen()
        modalScale.Scale = 0.88 * modalFitK
        TweenService:Create(modalScale, TweenInfo.new(0.22, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = modalFitK }):Play()
    end
end)

local modalMax = Instance.new("UISizeConstraint")
modalMax.MaxSize = Vector2.new(860, 610)
modalMax.Parent = modal

local modalHeader = Instance.new("Frame")
modalHeader.Position = UDim2.fromOffset(10, 8)
modalHeader.Size = UDim2.new(1, -20, 0, 54)
modalHeader.BackgroundColor3 = Color3.new(1, 1, 1)
modalHeader.BorderSizePixel = 0
modalHeader.ZIndex = 22
modalHeader.Parent = modal
corner(modalHeader, 18)
stroke(modalHeader, Color3.fromRGB(116, 66, 30), 2.4)
local mhGrad = Instance.new("UIGradient")
mhGrad.Rotation = 90
mhGrad.Color = ColorSequence.new({
    ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 212, 84)),
    ColorSequenceKeypoint.new(1, Color3.fromRGB(234, 152, 36)),
})
mhGrad.Parent = modalHeader

local mhSheen = Instance.new("Frame")
mhSheen.Size = UDim2.new(1, -12, 0, 20)
mhSheen.Position = UDim2.fromOffset(6, 4)
mhSheen.BackgroundColor3 = Color3.new(1, 1, 1)
mhSheen.BackgroundTransparency = 0.72
mhSheen.BorderSizePixel = 0
mhSheen.Parent = modalHeader
corner(mhSheen, 10)

-- Cute red-white gingham corner ribbon & daisy accent on modal header
local ginghamRibbon = Instance.new("Frame")
ginghamRibbon.Name = "GinghamRibbon"
ginghamRibbon.Position = UDim2.fromOffset(-6, 4)
ginghamRibbon.Size = UDim2.fromOffset(42, 16)
ginghamRibbon.Rotation = -35
ginghamRibbon.BackgroundColor3 = Color3.fromRGB(232, 82, 82)
ginghamRibbon.BorderSizePixel = 0
ginghamRibbon.ZIndex = 23
ginghamRibbon.ClipsDescendants = true
ginghamRibbon.Parent = modalHeader
corner(ginghamRibbon, 4)
for gx = 0, 5 do
    for gy = 0, 1 do
        if (gx + gy) % 2 == 0 then
            local sq = Instance.new("Frame")
            sq.Position = UDim2.fromOffset(gx * 8, gy * 8)
            sq.Size = UDim2.fromOffset(8, 8)
            sq.BackgroundColor3 = Color3.fromRGB(255, 248, 240)
            sq.BorderSizePixel = 0
            sq.ZIndex = 23
            sq.Parent = ginghamRibbon
        end
    end
end

local daisyCorner = Instance.new("Frame")
daisyCorner.Name = "DaisyCorner"
daisyCorner.Position = UDim2.new(1, -84, 0, 6)
daisyCorner.Size = UDim2.fromOffset(28, 28)
daisyCorner.BackgroundTransparency = 1
daisyCorner.ZIndex = 24
daisyCorner.Visible = false
for pIdx = 1, 6 do
    local ang = (pIdx - 1) * math.pi / 3
    local pet = Instance.new("Frame")
    pet.AnchorPoint = Vector2.new(0.5, 0.5)
    pet.Position = UDim2.fromOffset(14 + math.cos(ang) * 7, 14 + math.sin(ang) * 7)
    pet.Size = UDim2.fromOffset(9, 9)
    pet.BackgroundColor3 = Color3.fromRGB(255, 252, 244)
    pet.BorderSizePixel = 0
    pet.ZIndex = 24
    pet.Parent = daisyCorner
    corner(pet, 5)
end
local daisyCore = Instance.new("Frame")
daisyCore.AnchorPoint = Vector2.new(0.5, 0.5)
daisyCore.Position = UDim2.fromOffset(14, 14)
daisyCore.Size = UDim2.fromOffset(9, 9)
daisyCore.BackgroundColor3 = Color3.fromRGB(255, 206, 46)
daisyCore.BorderSizePixel = 0
daisyCore.ZIndex = 25
daisyCore.Parent = daisyCorner
corner(daisyCore, 5)

local pigMascotWrap = Instance.new("Frame")
pigMascotWrap.Name = "PigMascot"
pigMascotWrap.Position = UDim2.fromOffset(-12, -12)
pigMascotWrap.Size = UDim2.fromOffset(64, 64)
pigMascotWrap.BackgroundColor3 = Color3.fromRGB(255, 248, 232)
pigMascotWrap.BorderSizePixel = 0
pigMascotWrap.Rotation = -8
pigMascotWrap.ZIndex = 26
pigMascotWrap.Parent = modalHeader
corner(pigMascotWrap, 32)
stroke(pigMascotWrap, Color3.fromRGB(116, 66, 30), 2.8)
local pigMascotImg = Instance.new("ImageLabel")
pigMascotImg.AnchorPoint = Vector2.new(0.5, 0.5)
pigMascotImg.Position = UDim2.fromScale(0.5, 0.5)
pigMascotImg.Size = UDim2.fromScale(0.88, 0.88)
pigMascotImg.BackgroundTransparency = 1
pigMascotImg.Image = ICONS.Pig
pigMascotImg.ScaleType = Enum.ScaleType.Fit
pigMascotImg.ZIndex = 27
pigMascotImg.Parent = pigMascotWrap

local modalTitle = makeLbl(modalHeader, "Title", UDim2.fromOffset(62, 6), UDim2.new(1, -120, 0, 42), 28, true, Color3.new(1, 1, 1))
modalTitle.Font = Enum.Font.FredokaOne
modalTitle:SetAttribute("_ThFont", "GothamBlack")
modalTitle.ZIndex = 24
fitText(modalTitle, 18, 28)
stroke(modalTitle, Color3.fromRGB(84, 42, 14), 2.6)

local modalClose = makeBtn(modalHeader, "Close", UDim2.fromOffset(42, 42), Color3.fromRGB(238, 76, 82), 24)
modalClose.Position = UDim2.new(1, -48, 0, 6)
modalClose.ZIndex = 25
modalClose.Text = "×"
corner(modalClose, 21)

local modalBody = Instance.new("ScrollingFrame")
modalBody.Name = "Body"
modalBody.Position = UDim2.fromOffset(10, 8)
modalBody.Size = UDim2.new(1, -20, 1, -16)
modalBody.BackgroundTransparency = 1
modalBody.BorderSizePixel = 0
modalBody.ScrollBarThickness = 6
modalBody.CanvasSize = UDim2.new()
modalBody.AutomaticCanvasSize = Enum.AutomaticSize.Y
modalBody.ZIndex = 22
modalBody.Parent = modalInner

local bodyPad = Instance.new("UIPadding")
bodyPad.PaddingTop = UDim.new(0, 4)
bodyPad.PaddingBottom = UDim.new(0, 6)
bodyPad.PaddingLeft = UDim.new(0, 4)
bodyPad.PaddingRight = UDim.new(0, 10)
bodyPad.Parent = modalBody

local bodyLayout = Instance.new("UIListLayout")
bodyLayout.Padding = UDim.new(0, 8)
bodyLayout.SortOrder = Enum.SortOrder.LayoutOrder
bodyLayout.Parent = modalBody

local activeModal: string? = nil
local modalRenderSeq = 0
local upgradeModalTab: "Upgrade" | "Factory" = "Upgrade"
local closeRobuxShopModal: (() -> ())? = nil

local function clearBody()
    for _, child in ipairs(modalBody:GetChildren()) do
        if not child:IsA("UIListLayout") and not child:IsA("UIPadding") then
            child:Destroy()
        end
    end
    modalBody.CanvasPosition = Vector2.zero
end

local HEADER_THEMES = {
    Gold   = { Color3.fromRGB(255, 212, 84), Color3.fromRGB(234, 152, 36) },
    Orange = { Color3.fromRGB(255, 162, 74), Color3.fromRGB(224, 108, 38) },
    Blue   = { Color3.fromRGB(124, 210, 255), Color3.fromRGB(68, 152, 224) },
    Wood   = { Color3.fromRGB(178, 118, 68), Color3.fromRGB(134, 82, 42) },
}

local function beginModal(name: string, titleText: string, headerTheme: string?): number
    if closeRobuxShopModal then
        closeRobuxShopModal()
    end
    modalRenderSeq += 1
    activeModal = name
    modal.Visible = true
    modalTitle.Text = titleText
    local pal = HEADER_THEMES[headerTheme or "Gold"] or HEADER_THEMES.Gold
    mhGrad.Color = ColorSequence.new({
        ColorSequenceKeypoint.new(0, pal[1]),
        ColorSequenceKeypoint.new(1, pal[2]),
    })
    ginghamRibbon.Visible = (name == "Upgrade" or name == "Factory")
    clearBody()
    return modalRenderSeq
end

local function isRenderCurrent(seq: number, expectedModal: string): boolean
    return seq == modalRenderSeq and modal.Visible and activeModal == expectedModal
end

local function closeModal()
    if closeRobuxShopModal then
        closeRobuxShopModal()
    end
    modalRenderSeq += 1
    modal.Visible = false
    activeModal = nil
end

local function makeCard(height: number, bg: Color3?): Frame
    local f = Instance.new("Frame")
    f.Size = UDim2.new(1, 0, 0, height)
    f.BackgroundColor3 = bg or C.Parchment
    f.BorderSizePixel = 0
    f.Parent = modalBody
    corner(f, 12)
    return f
end

-- ============================================================
-- MODAL 1: FARM UPGRADE & PROCESSING FACTORY (2.1 — Tabbed)
-- ============================================================
local openMyPigsCallback: (() -> ())? = nil

local function openCraftingModal()
    if not rFactory then return end
    local isEn = lang() == "en"
    local myModal = "Crafting"
    local mySeq = beginModal(myModal, if isEn then "Crafting Table" else "โต๊ะคราฟวัตถุดิบ")
    local coins = tonumber(player:GetAttribute("Coins")) or 0
    local cokCraft, sokCraft, craftData = pcall(function() return rFactory:InvokeServer("CraftList") end)
    if not isRenderCurrent(mySeq, myModal) then return end
    if cokCraft and sokCraft and type(craftData) == "table" then
        local ItemReg = require(Shared.Config.ItemRegistry)
        local mats = craftData.Materials or {}
        local ownedItems = craftData.Items or {}
        local craftHead = makeCard(40, Color3.fromRGB(224, 242, 232))
        makeIcon(craftHead, ICONS.Factory, 22, UDim2.new(0, 12, 0.5, 0))
        local chLbl = makeLbl(craftHead, "CH", UDim2.fromOffset(40, 8), UDim2.new(1, -54, 0, 24), 15, true, C.Wood)
        chLbl.Text = if isEn then "Material Crafting Workshop (Expedition → Items)" else "โรงงานแปรรูปวัตถุดิบ (วัตถุดิบ → ไอเทมฟาร์ม)"
        fitText(chLbl, 12, 17)

        for _, recipe in ipairs(craftData.Recipes or FactoryRecipeConfig.Recipes) do
            local outSpec = ItemReg[recipe.OutputItemId]
            local outName = if outSpec then (if isEn then outSpec.Name else outSpec.TH) else (if isEn then recipe.Name else recipe.NameTH)
            local outIconId = (outSpec and outSpec.Icon ~= "" and outSpec.Icon) or ICONS.Medicine
            local outOwned = tonumber(ownedItems[recipe.OutputItemId]) or 0

            local canCraft = (coins >= (recipe.CoinCost or 0))
            for _, ing in ipairs(recipe.Ingredients) do
                local have = tonumber(mats[ing.MaterialId]) or 0
                if have < ing.Qty then
                    canCraft = false
                end
            end

            local rCard = makeCard(80, if canCraft then Color3.fromRGB(246, 253, 244) else C.White)
            stroke(rCard, if canCraft then C.Green else Color3.fromRGB(208, 174, 126), if canCraft then 2.2 else 1.6)

            local ingChip = Instance.new("Frame")
            ingChip.Position = UDim2.fromOffset(10, 8)
            ingChip.Size = UDim2.new(0.42, -16, 1, -16)
            ingChip.BackgroundColor3 = Color3.fromRGB(250, 240, 220)
            ingChip.BorderSizePixel = 0
            ingChip.ClipsDescendants = true
            ingChip.Parent = rCard
            corner(ingChip, 10)
            stroke(ingChip, Color3.fromRGB(214, 182, 134), 1.4)

            local ingRow = Instance.new("Frame")
            ingRow.Size = UDim2.new(1, -10, 1, -6)
            ingRow.Position = UDim2.fromOffset(5, 3)
            ingRow.BackgroundTransparency = 1
            ingRow.Parent = ingChip
            local ingLay = Instance.new("UIListLayout")
            ingLay.FillDirection = Enum.FillDirection.Horizontal
            ingLay.HorizontalAlignment = Enum.HorizontalAlignment.Center
            ingLay.VerticalAlignment = Enum.VerticalAlignment.Center
            ingLay.Padding = UDim.new(0, 3)
            ingLay.SortOrder = Enum.SortOrder.LayoutOrder
            ingLay.Parent = ingRow

            local ingOrd = 0
            local function addPlus()
                ingOrd += 1
                local plusLbl = makeLbl(ingRow, "Plus", UDim2.new(), UDim2.fromOffset(10, 44), 13, true, C.Wood)
                plusLbl.LayoutOrder = ingOrd
                plusLbl.Text = "+"
                plusLbl.TextXAlignment = Enum.TextXAlignment.Center
            end

            for idxIng, ing in ipairs(recipe.Ingredients) do
                if idxIng > 1 then
                    addPlus()
                end
                ingOrd += 1
                local mSpec = MaterialRegistry[ing.MaterialId]
                local have = tonumber(mats[ing.MaterialId]) or 0
                local hasEnough = have >= ing.Qty
                local tile = Instance.new("Frame")
                tile.LayoutOrder = ingOrd
                tile.Size = UDim2.fromOffset(44, 50)
                tile.BackgroundColor3 = if hasEnough then Color3.fromRGB(242, 252, 238) else Color3.fromRGB(255, 245, 242)
                tile.BorderSizePixel = 0
                tile.Parent = ingRow
                corner(tile, 8)
                stroke(tile, if hasEnough then Color3.fromRGB(130, 188, 114) else Color3.fromRGB(218, 160, 148), 1.2)
                if mSpec and mSpec.Icon then
                    makeIcon(tile, mSpec.Icon, 26, UDim2.new(0.5, 0, 0, 3), Vector2.new(0.5, 0), 2)
                end
                local cnt = makeLbl(tile, "Cnt", UDim2.new(0, 2, 1, -18), UDim2.new(1, -4, 0, 17), 13, true, if hasEnough then C.GreenDark else Color3.fromRGB(178, 56, 48))
                cnt.Text = ("%d/%d"):format(have, ing.Qty)
                cnt.TextXAlignment = Enum.TextXAlignment.Center
                fitText(cnt, 10, 14)
            end

            if (recipe.CoinCost or 0) > 0 then
                if #recipe.Ingredients > 0 then
                    addPlus()
                end
                ingOrd += 1
                local hasCoins = coins >= recipe.CoinCost
                local cTile = Instance.new("Frame")
                cTile.LayoutOrder = ingOrd
                cTile.Size = UDim2.fromOffset(42, 50)
                cTile.BackgroundColor3 = if hasCoins then Color3.fromRGB(255, 249, 224) else Color3.fromRGB(255, 245, 242)
                cTile.BorderSizePixel = 0
                cTile.Parent = ingRow
                corner(cTile, 8)
                stroke(cTile, if hasCoins then Color3.fromRGB(218, 174, 72) else Color3.fromRGB(218, 160, 148), 1.2)
                makeIcon(cTile, ICONS.Coin, 22, UDim2.new(0.5, 0, 0, 5), Vector2.new(0.5, 0), 2)
                local cLbl = makeLbl(cTile, "CC", UDim2.new(0, 2, 1, -18), UDim2.new(1, -4, 0, 17), 13, true, if hasCoins then C.Wood else Color3.fromRGB(178, 56, 48))
                -- [CraftPriceCompact 2026-12-18] the 42px coin tile cut 2500/25000 to "250" on phones -> 2.5k / 25k / 1.2M
                local cc = recipe.CoinCost
                cLbl.Text = if cc >= 1000000 then (string.format("%.1f", cc / 1000000):gsub("%.0$", "") .. "M")
                    elseif cc >= 1000 then (string.format("%.1f", cc / 1000):gsub("%.0$", "") .. "k")
                    else tostring(cc)
                cLbl.TextXAlignment = Enum.TextXAlignment.Center
                fitText(cLbl, 10, 14)
            end
            -- [CraftPriceCompact 2026-12-18] long recipes (Cap Reroll: 6 materials + coins) were clipped at both ends
            -- on small phones (667x375): shrink the whole ingredient row to fit its chip
            task.defer(function()
                task.wait()
                if not ingRow.Parent then return end
                local need = ingLay.AbsoluteContentSize.X
                local room = ingChip.AbsoluteSize.X - 8
                if need > 0 and room > 0 and need > room then
                    local k = math.max(0.5, room / need)
                    local sc = Instance.new("UIScale")
                    sc.Scale = k
                    sc.Parent = ingRow
                    ingRow.AnchorPoint = Vector2.new(0.5, 0.5)
                    ingRow.Position = UDim2.fromScale(0.5, 0.5)
                    ingRow.Size = UDim2.fromScale(1 / k, 1 / k)
                    for _, c in ipairs(ingRow:GetDescendants()) do
                        if c:IsA("UITextSizeConstraint") then
                            c.MinTextSize = math.max(6, math.floor(c.MinTextSize * k)) -- let "0/15" / "25k" fit the smaller tiles
                        end
                    end
                end
            end)

            local flowArrow = makeLbl(rCard, "Arr", UDim2.fromScale(0.42, 0), UDim2.new(0.06, 0, 1, 0), 22, true, Color3.fromRGB(234, 152, 24))
            flowArrow.TextXAlignment = Enum.TextXAlignment.Center
            flowArrow.Text = "→"

            local outChip = Instance.new("Frame")
            outChip.Position = UDim2.fromScale(0.48, 0) + UDim2.fromOffset(0, 8)
            outChip.Size = UDim2.new(0.30, -8, 1, -16)
            outChip.BackgroundColor3 = Color3.fromRGB(255, 242, 198)
            outChip.BorderSizePixel = 0
            outChip.Parent = rCard
            corner(outChip, 10)
            stroke(outChip, Color3.fromRGB(224, 168, 56), 1.6)
            makeIcon(outChip, outIconId, 34, UDim2.new(0, 6, 0.5, 0))
            local rTitle = makeLbl(outChip, "RT", UDim2.fromOffset(44, 4), UDim2.new(1, -50, 1, -8), 15, true, C.Wood)
            rTitle.TextXAlignment = Enum.TextXAlignment.Left
            rTitle.Text = ("%s ×%d\n(%s %d)"):format(outName, recipe.OutputQty or 1, if isEn then "Have:" else "มี:", outOwned)
            fitText(rTitle, 11, 16)

            local cBtn = makeBtn(rCard, "CraftBtn", UDim2.new(0.22, -12, 0, 46), if canCraft then Color3.fromRGB(64, 186, 86) else Color3.fromRGB(168, 156, 142), 15)
            cBtn.Position = UDim2.new(0.78, 2, 0.5, -23)
            cBtn.Text = if canCraft then (if isEn then "Craft" else "แปรรูป") else (if isEn then "Need Mats" else "วัตถุดิบไม่พอ")
            cBtn.Active = canCraft
            fitText(cBtn, 12, 16)

            local crafting = false
            cBtn.Activated:Connect(function()
                if crafting or not canCraft then return end
                crafting = true
                cBtn.Text = "..."
                local cok, sok2, res = pcall(function() return rFactory:InvokeServer("Craft", recipe.Id) end)
                crafting = false
                if cok and sok2 then
                    showToast((if isEn then ("Crafted %s!"):format(outName) else ("แปรรูป %s สำเร็จ!"):format(outName)), C.Green)
                    if modal.Visible and activeModal == "Crafting" then
                        openCraftingModal()
                    end
                else
                    showToast(T(tostring(res or "MissingMaterials")), C.Coral)
                    if isRenderCurrent(mySeq, myModal) then
                        openCraftingModal()
                    end
                end
            end)
        end
    end
end

local function openUpgradeModal(requestedTab: ("Upgrade" | "Factory")?)
    if requestedTab == "Upgrade" or requestedTab == "Factory" then
        upgradeModalTab = requestedTab
    end
    local tab = upgradeModalTab
    local isFactory = (tab == "Factory")
    local myModal = if isFactory then "Factory" else "Upgrade"
    local isEn = lang() == "en"
    local mySeq = beginModal(myModal, if isFactory then T("FactoryTitle") else T("UpgradeTitle"))

    -- Segmented Tab Switcher Bar
    local tabWrap = Instance.new("Frame")
    tabWrap.Name = "UpgradeFactoryTabs"
    tabWrap.Size = UDim2.new(1, 0, 0, 52)
    tabWrap.BackgroundColor3 = Color3.fromRGB(236, 218, 188)
    tabWrap.BorderSizePixel = 0
    tabWrap.Parent = modalBody
    corner(tabWrap, 14)
    stroke(tabWrap, Color3.fromRGB(192, 152, 102), 1.8)

    local tabPad = Instance.new("UIPadding")
    tabPad.PaddingTop = UDim.new(0, 4)
    tabPad.PaddingBottom = UDim.new(0, 4)
    tabPad.PaddingLeft = UDim.new(0, 4)
    tabPad.PaddingRight = UDim.new(0, 4)
    tabPad.Parent = tabWrap

    local tabLayout = Instance.new("UIListLayout")
    tabLayout.FillDirection = Enum.FillDirection.Horizontal
    tabLayout.SortOrder = Enum.SortOrder.LayoutOrder
    tabLayout.Padding = UDim.new(0, 6)
    tabLayout.Parent = tabWrap

    local tabUpgradeBtn = makeBtn(tabWrap, "TabUpgrade", UDim2.new(0.5, -3, 1, 0),
        if not isFactory then Color3.fromRGB(255, 208, 72) else Color3.fromRGB(246, 228, 196), 17)
    tabUpgradeBtn.LayoutOrder = 1
    tabUpgradeBtn.TextColor3 = Color3.fromRGB(68, 34, 16)
    do local ts = tabUpgradeBtn:FindFirstChild("TextOutline") :: UIStroke?; if ts then ts.Color = Color3.new(1, 1, 1); ts.Thickness = 1.4 end end
    tabUpgradeBtn.Text = T("TabFarmUpgrade")
    fitText(tabUpgradeBtn, 13, 18)
    tabUpgradeBtn.Activated:Connect(function()
        if upgradeModalTab ~= "Upgrade" then
            openUpgradeModal("Upgrade")
        end
    end)

    local tabFactoryBtn = makeBtn(tabWrap, "TabFactory", UDim2.new(0.5, -3, 1, 0),
        if isFactory then Color3.fromRGB(255, 208, 72) else Color3.fromRGB(246, 228, 196), 17)
    tabFactoryBtn.LayoutOrder = 2
    tabFactoryBtn.TextColor3 = Color3.fromRGB(68, 34, 16)
    do local ts = tabFactoryBtn:FindFirstChild("TextOutline") :: UIStroke?; if ts then ts.Color = Color3.new(1, 1, 1); ts.Thickness = 1.4 end end
    tabFactoryBtn.Text = T("TabFactory")
    fitText(tabFactoryBtn, 13, 18)
    tabFactoryBtn.Activated:Connect(function()
        if upgradeModalTab ~= "Factory" then
            openUpgradeModal("Factory")
        end
    end)

    if not isFactory then
        -- TAB A: FARM EXPANSION
        if not rUpgrade then return end
        local ok, sok, data = pcall(function() return rUpgrade:InvokeServer("Get") end)
        if not isRenderCurrent(mySeq, myModal) then return end
        if not ok or not sok or type(data) ~= "table" then return end

        local lv = tonumber(data.Level) or 1
        local maxLv = tonumber(data.MaxLevel) or #EconomyConfig.FarmUpgrades
        local cap = tonumber(data.Capacity) or 10
        local coins = tonumber(data.Coins) or tonumber(player:GetAttribute("Coins")) or 0
        local pigCount = tonumber(player:GetAttribute("PigCount")) or 0

        -- Hero Status & Visual Before/After Comparison Card
        local hero = makeCard(234, Color3.new(1, 1, 1))
        stroke(hero, Color3.fromRGB(214, 156, 52), 2.4)
        local heroGrad = Instance.new("UIGradient")
        heroGrad.Rotation = 90
        heroGrad.Color = ColorSequence.new({
            ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 252, 240)),
            ColorSequenceKeypoint.new(1, Color3.fromRGB(250, 234, 198)),
        })
        heroGrad.Parent = hero

        -- Top Title + Coins Pill
        makeIcon(hero, ICONS.MyFarm, 24, UDim2.new(0, 14, 0, 22))
        local titleLbl = makeLbl(hero, "HeroTitle", UDim2.fromOffset(42, 10), UDim2.new(1, -188, 0, 28), 20, true, C.Wood)
        titleLbl.Font = Enum.Font.GothamBlack
        titleLbl.Text = if isEn then ("Farm Level %d / %d"):format(lv, maxLv) else ("ระดับฟาร์มปัจจุบัน: Lv.%d / %d"):format(lv, maxLv)
        fitText(titleLbl, 14, 21)

        local coinPill = Instance.new("Frame")
        coinPill.Name = "CoinPill"
        coinPill.AnchorPoint = Vector2.new(1, 0)
        coinPill.Position = UDim2.new(1, -14, 0, 10)
        coinPill.Size = UDim2.fromOffset(132, 26)
        coinPill.BackgroundColor3 = Color3.fromRGB(255, 248, 228)
        coinPill.BorderSizePixel = 0
        coinPill.Parent = hero
        corner(coinPill, 13)
        borderStroke(coinPill, Color3.fromRGB(184, 128, 62), 1.8)
        local coinIcon = Instance.new("ImageLabel")
        coinIcon.Position = UDim2.fromOffset(5, 3)
        coinIcon.Size = UDim2.fromOffset(20, 20)
        coinIcon.BackgroundTransparency = 1
        coinIcon.Image = ICONS.Coin
        coinIcon.ScaleType = Enum.ScaleType.Fit
        coinIcon.Parent = coinPill
        local coinNum = makeLbl(coinPill, "Num", UDim2.fromOffset(28, 0), UDim2.new(1, -36, 1, 0), 16, true, Color3.fromRGB(68, 34, 16))
        coinNum.Font = Enum.Font.FredokaOne
        coinNum.TextXAlignment = Enum.TextXAlignment.Right
        coinNum.Text = formatNumber(coins)
        fitText(coinNum, 12, 17)

        -- Visual Before -> After Farm Expansion Comparison Row
        local FARM_LEVEL_IMAGES = {
            -- Christmas Farmhouse LV1-5 cards (ChristmasFarmhouse/Lv1.png - Lv5.png)
            [1] = "rbxassetid://112724363788714",
            [2] = "rbxassetid://72372039557270",
            [3] = "rbxassetid://91440318762229",
            [4] = "rbxassetid://110689142129525",
            [5] = "rbxassetid://75689187749604",
        }
        local curImgId = FARM_LEVEL_IMAGES[math.clamp(lv, 1, 5)] or FARM_LEVEL_IMAGES[1]
        local nextLv = math.clamp(if data.NextCapacity then (lv + 1) else lv, 1, 5)
        local nextImgId = FARM_LEVEL_IMAGES[nextLv] or FARM_LEVEL_IMAGES[5]

        local compRow = Instance.new("Frame")
        compRow.Position = UDim2.fromOffset(14, 42)
        compRow.Size = UDim2.new(1, -226, 0, 132)
        compRow.BackgroundTransparency = 1
        compRow.Parent = hero

        local beforeBox = Instance.new("Frame")
        beforeBox.Size = UDim2.new(0.44, 0, 1, 0)
        beforeBox.BackgroundColor3 = Color3.fromRGB(232, 246, 212)
        beforeBox.BorderSizePixel = 0
        beforeBox.Parent = compRow
        corner(beforeBox, 14)
        stroke(beforeBox, Color3.fromRGB(168, 134, 84), 2.0)
        local bFence = Instance.new("Frame")
        bFence.AnchorPoint = Vector2.new(0.5, 0)
        bFence.Position = UDim2.new(0.5, 0, 0, 6)
        bFence.Size = UDim2.new(1, -16, 0, 94)
        bFence.BackgroundColor3 = Color3.fromRGB(192, 234, 156)
        bFence.BorderSizePixel = 0
        bFence.ClipsDescendants = true
        bFence.Parent = beforeBox
        corner(bFence, 8)
        stroke(bFence, Color3.fromRGB(164, 114, 62), 2.0)
        local bRatio = Instance.new("UIAspectRatioConstraint")
        bRatio.AspectRatio = 2.05
        bRatio.AspectType = Enum.AspectType.FitWithinMaxSize
        bRatio.DominantAxis = Enum.DominantAxis.Width
        bRatio.Parent = bFence
        local bFarmImg = Instance.new("ImageLabel")
        bFarmImg.Name = "FarmImg"
        bFarmImg.Size = UDim2.fromScale(1, 1)
        bFarmImg.BackgroundTransparency = 1
        bFarmImg.Image = curImgId
        bFarmImg.ScaleType = Enum.ScaleType.Fit
        bFarmImg.Parent = bFence
        corner(bFarmImg, 8)
        local bTxt = makeLbl(beforeBox, "BT", UDim2.fromOffset(6, 101), UDim2.new(1, -12, 0, 28), 14, true, C.Wood)
        bTxt.TextXAlignment = Enum.TextXAlignment.Center
        bTxt.Text = if isEn then ("Lv.%d  •  %d/%d pigs"):format(lv, pigCount, cap) else ("Lv.%d ปัจจุบัน  •  %d/%d ตัว"):format(lv, pigCount, cap)
        fitText(bTxt, 11, 15)

        local arrowLbl = makeLbl(compRow, "Arrow", UDim2.fromScale(0.44, 0), UDim2.fromScale(0.12, 1), 28, true, Color3.fromRGB(234, 152, 24))
        arrowLbl.TextXAlignment = Enum.TextXAlignment.Center
        arrowLbl.Text = "→"

        local afterBox = Instance.new("Frame")
        afterBox.Position = UDim2.fromScale(0.56, 0)
        afterBox.Size = UDim2.new(0.44, 0, 1, 0)
        afterBox.BackgroundColor3 = Color3.fromRGB(224, 248, 224)
        afterBox.BorderSizePixel = 0
        afterBox.Parent = compRow
        corner(afterBox, 14)
        stroke(afterBox, C.Green, 2.2)
        local aFence = Instance.new("Frame")
        aFence.AnchorPoint = Vector2.new(0.5, 0)
        aFence.Position = UDim2.new(0.5, 0, 0, 6)
        aFence.Size = UDim2.new(1, -16, 0, 94)
        aFence.BackgroundColor3 = Color3.fromRGB(178, 228, 148)
        aFence.BorderSizePixel = 0
        aFence.ClipsDescendants = true
        aFence.Parent = afterBox
        corner(aFence, 8)
        stroke(aFence, Color3.fromRGB(142, 94, 48), 2.0)
        local aRatio = Instance.new("UIAspectRatioConstraint")
        aRatio.AspectRatio = 2.05
        aRatio.AspectType = Enum.AspectType.FitWithinMaxSize
        aRatio.DominantAxis = Enum.DominantAxis.Width
        aRatio.Parent = aFence
        local aFarmImg = Instance.new("ImageLabel")
        aFarmImg.Name = "FarmImg"
        aFarmImg.Size = UDim2.fromScale(1, 1)
        aFarmImg.BackgroundTransparency = 1
        aFarmImg.Image = nextImgId
        aFarmImg.ScaleType = Enum.ScaleType.Fit
        aFarmImg.Parent = aFence
        corner(aFarmImg, 8)
        local aTxt = makeLbl(afterBox, "AT", UDim2.fromOffset(6, 101), UDim2.new(1, -12, 0, 28), 14, true, C.GreenDark)
        aTxt.TextXAlignment = Enum.TextXAlignment.Center
        aTxt.Text = if data.NextCapacity
            then (if isEn then ("Lv.%d  •  %d pigs"):format(lv + 1, data.NextCapacity) else ("Lv.%d ใหม่  •  จุ %d ตัว"):format(lv + 1, data.NextCapacity))
            else (if isEn then "MAX Level!" else "สูงสุดแล้ว!")
        fitText(aTxt, 11, 15)

        -- Subtle Divider Line
        local div = Instance.new("Frame")
        div.Position = UDim2.fromOffset(14, 180)
        div.Size = UDim2.new(1, -28, 0, 2)
        div.BackgroundColor3 = Color3.fromRGB(232, 206, 162)
        div.BorderSizePixel = 0
        div.Parent = hero

        if data.NextCost then
            local nextCost = tonumber(data.NextCost) or 0
            local canAfford = coins >= nextCost

            local nextTitle = makeLbl(hero, "Next", UDim2.fromOffset(14, 184), UDim2.new(1, -220, 0, 24), 15, true, C.Wood)
            nextTitle.Text = if isEn
                then ("Capacity: %d → %d pigs"):format(cap, data.NextCapacity)
                else ("ความจุคอกหมู: %d → %d ตัว"):format(cap, data.NextCapacity)
            fitText(nextTitle, 12, 16)

            local track = Instance.new("Frame")
            track.Position = UDim2.fromOffset(14, 210)
            track.Size = UDim2.new(1, -220, 0, 12)
            track.BackgroundColor3 = Color3.fromRGB(228, 210, 178)
            track.BorderSizePixel = 0
            track.Parent = hero
            corner(track, 6)

            local fill = Instance.new("Frame")
            fill.Size = UDim2.fromScale(math.clamp(coins / math.max(1, nextCost), 0.04, 1), 1)
            fill.BackgroundColor3 = if canAfford then C.Green else C.Gold
            fill.BorderSizePixel = 0
            fill.Parent = track
            corner(fill, 6)

            local upBtn = makeBtn(hero, "UpgradeBtn", UDim2.fromOffset(194, 58), if canAfford then Color3.fromRGB(64, 186, 86) else Color3.fromRGB(168, 134, 98), 16)
            upBtn.Position = UDim2.new(1, -206, 0, 76)
            local btnText = ("%s\n(%s %s)"):format(if isEn then "Upgrade" else "อัปเกรด", formatNumber(nextCost), T("Coins"))
            upBtn.Text = btnText
            fitText(upBtn, 12, 17)

            local upgrading = false
            upBtn.Activated:Connect(function()
                if upgrading then return end
                upgrading = true
                upBtn.Text = "..."
                local cok, sok2, res = pcall(function() return rUpgrade:InvokeServer("Upgrade") end)
                upgrading = false
                if cok and sok2 and res then
                    showToast(TF("UpgradeSuccess", res.Capacity), C.Green)
                    if modal.Visible and activeModal == "Upgrade" then
                        openUpgradeModal("Upgrade")
                    end
                else
                    showToast(T(tostring(res or "Insufficient")), C.Coral)
                    if isRenderCurrent(mySeq, myModal) then
                        upBtn.Text = btnText
                    end
                end
            end)
        else
            local maxBanner = Instance.new("Frame")
            maxBanner.Position = UDim2.fromOffset(14, 184)
            maxBanner.Size = UDim2.new(1, -28, 0, 42)
            maxBanner.BackgroundColor3 = Color3.fromRGB(255, 240, 186)
            maxBanner.BorderSizePixel = 0
            maxBanner.Parent = hero
            corner(maxBanner, 12)
            stroke(maxBanner, C.Gold, 2)
            local maxLbl = makeLbl(maxBanner, "Max", UDim2.fromOffset(12, 0), UDim2.new(1, -24, 1, 0), 17, true, Color3.fromRGB(142, 84, 16))
            maxLbl.TextXAlignment = Enum.TextXAlignment.Center
            maxLbl.Text = T("MaxLevelReached")
            fitText(maxLbl, 13, 18)
        end

        -- Farm Expansion Tiers Roadmap
        local roadHead = makeCard(38, Color3.fromRGB(238, 214, 180))
        makeIcon(roadHead, ICONS.Pigdex, 22, UDim2.new(0, 12, 0.5, 0))
        local rhLbl = makeLbl(roadHead, "RH", UDim2.fromOffset(40, 7), UDim2.new(1, -54, 0, 24), 16, true, C.Wood)
        rhLbl.Text = T("RoadmapTitle")
        fitText(rhLbl, 12, 17)

        for tierLv, spec in ipairs(EconomyConfig.FarmUpgrades) do
            local isDone = tierLv < lv
            local isCur = tierLv == lv
            local isNext = tierLv == lv + 1
            local bgCol = if isCur then Color3.fromRGB(255, 246, 214)
                elseif isDone then Color3.fromRGB(236, 250, 238)
                elseif isNext then C.White
                else Color3.fromRGB(242, 232, 214)
            local row = makeCard(50, bgCol)
            stroke(row,
                if isCur then C.Gold elseif isDone then C.Green elseif isNext then Color3.fromRGB(198, 164, 116) else Color3.fromRGB(216, 202, 178),
                if isCur then 2.2 else 1.4)

            local lvBadge = Instance.new("TextLabel")
            lvBadge.Position = UDim2.fromOffset(10, 10)
            lvBadge.Size = UDim2.fromOffset(60, 30)
            lvBadge.BackgroundColor3 = if isCur then C.Gold elseif isDone then C.Green elseif isNext then C.Blue else C.WoodLight
            lvBadge.TextColor3 = Color3.new(1, 1, 1)
            lvBadge.Font = Enum.Font.FredokaOne
            lvBadge.TextSize = 15
            lvBadge.Text = ("Lv.%d"):format(tierLv)
            lvBadge.BorderSizePixel = 0
            lvBadge.Parent = row
            corner(lvBadge, 8)
            fitText(lvBadge, 11, 15)

            makeIcon(row, ICONS.Pig, 24, UDim2.new(0, 76, 0.5, 0))
            local specLbl = makeLbl(row, "Spec", UDim2.fromOffset(106, 6), UDim2.new(1, -248, 0, 38), 15, isCur or isNext, C.Wood)
            specLbl.Text = TF("CapacityLabel", spec.Capacity)
            fitText(specLbl, 12, 16)

            local stBadge = Instance.new("TextLabel")
            stBadge.AnchorPoint = Vector2.new(1, 0.5)
            stBadge.Position = UDim2.new(1, -10, 0.5, 0)
            stBadge.Size = UDim2.fromOffset(126, 32)
            stBadge.BorderSizePixel = 0
            stBadge.Font = Enum.Font.GothamBold
            stBadge.TextSize = 14
            stBadge.Parent = row
            corner(stBadge, 8)
            fitText(stBadge, 11, 15)
            if isDone then
                stBadge.BackgroundColor3 = Color3.fromRGB(212, 242, 218)
                stBadge.TextColor3 = C.GreenDark
                stBadge.Text = if isEn then "✓ Unlocked" else "✓ ปลดล็อกแล้ว"
            elseif isCur then
                stBadge.BackgroundColor3 = Color3.fromRGB(255, 224, 132)
                stBadge.TextColor3 = Color3.fromRGB(132, 74, 12)
                stBadge.Text = if isEn then "★ Current" else "★ ปัจจุบัน"
            elseif isNext then
                stBadge.BackgroundColor3 = Color3.fromRGB(232, 244, 255)
                stBadge.TextColor3 = C.Blue
                stBadge.Text = ("%s Coins"):format(formatNumber(spec.Cost))
            else
                stBadge.BackgroundColor3 = Color3.fromRGB(228, 216, 196)
                stBadge.TextColor3 = C.WoodLight
                stBadge.Text = ("%s Coins"):format(formatNumber(spec.Cost))
            end
        end
    else
        -- TAB B: PROCESSING FACTORY (With Independent Factory Upgrade!)
        if not rFactory then return end
        local iok, isok, facInfo = pcall(function() return rFactory:InvokeServer("GetInfo") end)
        if not isRenderCurrent(mySeq, myModal) then return end
        local ok, sok, adults = pcall(function() return rFactory:InvokeServer("List") end)
        if not isRenderCurrent(mySeq, myModal) then return end

        local adultList = if ok and sok and type(adults) == "table" then adults else {}
        tabFactoryBtn.Text = ("%s (%d)"):format(T("TabFactory"), #adultList)

        local infoTbl = if iok and isok and type(facInfo) == "table" then facInfo else {}
        local facLv = tonumber(infoTbl.Level) or tonumber(player:GetAttribute("FactoryLevel")) or 1
        local facMaxLv = tonumber(infoTbl.MaxLevel) or #EconomyConfig.FactoryUpgrades
        local bonusPct = tonumber(infoTbl.BonusPct) or tonumber(player:GetAttribute("FactoryBonusPct")) or 0
        local processSec = tonumber(infoTbl.ProcessSeconds) or 20
        local maxSlots = tonumber(infoTbl.MaxSlots) or 1
        local nextBonusPct = tonumber(infoTbl.NextBonusPct)
        local nextProcessSec = tonumber(infoTbl.NextProcessSeconds)
        local nextMaxSlots = tonumber(infoTbl.NextMaxSlots)
        local activeJobs: { any } = if type(infoTbl.ActiveJobs) == "table" then infoTbl.ActiveJobs :: { any } else {}
        local activeCount = #activeJobs
        local freeSlots = math.max(0, maxSlots - activeCount)
        local coins = tonumber(infoTbl.Coins) or tonumber(player:GetAttribute("Coins")) or 0
        local totalPigCount = tonumber(player:GetAttribute("PigCount")) or 0

        -- Factory Hero & Independent Upgrade Card
        local facHero = makeCard(266, Color3.new(1, 1, 1))
        stroke(facHero, Color3.fromRGB(214, 128, 36), 2.4)
        local fhGrad = Instance.new("UIGradient")
        fhGrad.Rotation = 90
        fhGrad.Color = ColorSequence.new({
            ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 247, 230)),
            ColorSequenceKeypoint.new(1, Color3.fromRGB(246, 222, 184)),
        })
        fhGrad.Parent = facHero

        makeIcon(facHero, ICONS.Factory, 24, UDim2.new(0, 14, 0, 22))
        local fhTitle = makeLbl(facHero, "H", UDim2.fromOffset(42, 10), UDim2.new(1, -188, 0, 28), 20, true, C.Wood)
        fhTitle.Font = Enum.Font.GothamBlack
        fhTitle.Text = if isEn then ("Factory Level %d / %d"):format(facLv, facMaxLv) else ("ระดับโรงงานแปรรูป: Lv.%d / %d"):format(facLv, facMaxLv)
        fitText(fhTitle, 14, 21)

        local facCoinPill = Instance.new("Frame")
        facCoinPill.Name = "CoinPill"
        facCoinPill.AnchorPoint = Vector2.new(1, 0)
        facCoinPill.Position = UDim2.new(1, -14, 0, 10)
        facCoinPill.Size = UDim2.fromOffset(132, 26)
        facCoinPill.BackgroundColor3 = Color3.fromRGB(255, 248, 228)
        facCoinPill.BorderSizePixel = 0
        facCoinPill.Parent = facHero
        corner(facCoinPill, 13)
        borderStroke(facCoinPill, Color3.fromRGB(184, 128, 62), 1.8)
        local fcIcon = Instance.new("ImageLabel")
        fcIcon.Position = UDim2.fromOffset(5, 3)
        fcIcon.Size = UDim2.fromOffset(20, 20)
        fcIcon.BackgroundTransparency = 1
        fcIcon.Image = ICONS.Coin
        fcIcon.ScaleType = Enum.ScaleType.Fit
        fcIcon.Parent = facCoinPill
        local fcNum = makeLbl(facCoinPill, "Num", UDim2.fromOffset(28, 0), UDim2.new(1, -36, 1, 0), 16, true, Color3.fromRGB(68, 34, 16))
        fcNum.Font = Enum.Font.FredokaOne
        fcNum.TextXAlignment = Enum.TextXAlignment.Right
        fcNum.Text = formatNumber(coins)
        fitText(fcNum, 12, 17)

        local FACTORY_LEVEL_IMAGES = {
            -- Christmas Pork Factory LV1-5 cards v3 (custom illustrated winter factory cards)
            [1] = "rbxassetid://121493899453443",
            [2] = "rbxassetid://89821349745411",
            [3] = "rbxassetid://129699296543621",
            [4] = "rbxassetid://112260378045252",
            [5] = "rbxassetid://122325883233756",
        }
        local curFacImgId = FACTORY_LEVEL_IMAGES[math.clamp(facLv, 1, 5)] or FACTORY_LEVEL_IMAGES[1]
        local nextFacLv = math.clamp(if infoTbl.NextBonusPct then (facLv + 1) else facLv, 1, 5)
        local nextFacImgId = FACTORY_LEVEL_IMAGES[nextFacLv] or FACTORY_LEVEL_IMAGES[5]

        local facCompRow = Instance.new("Frame")
        facCompRow.Position = UDim2.fromOffset(14, 42)
        facCompRow.Size = UDim2.new(1, -226, 0, 132)
        facCompRow.BackgroundTransparency = 1
        facCompRow.Parent = facHero

        local facBeforeBox = Instance.new("Frame")
        facBeforeBox.Size = UDim2.new(0.44, 0, 1, 0)
        facBeforeBox.BackgroundColor3 = Color3.fromRGB(255, 245, 224)
        facBeforeBox.BorderSizePixel = 0
        facBeforeBox.Parent = facCompRow
        corner(facBeforeBox, 14)
        stroke(facBeforeBox, Color3.fromRGB(184, 136, 78), 2.0)
        local fbFrame = Instance.new("Frame")
        fbFrame.AnchorPoint = Vector2.new(0.5, 0)
        fbFrame.Position = UDim2.new(0.5, 0, 0, 6)
        fbFrame.Size = UDim2.new(1, -16, 0, 94)
        fbFrame.BackgroundColor3 = Color3.fromRGB(238, 224, 198)
        fbFrame.BorderSizePixel = 0
        fbFrame.ClipsDescendants = true
        fbFrame.Parent = facBeforeBox
        corner(fbFrame, 8)
        stroke(fbFrame, Color3.fromRGB(164, 114, 62), 2.0)
        local fbRatio = Instance.new("UIAspectRatioConstraint")
        fbRatio.AspectRatio = 2.13
        fbRatio.AspectType = Enum.AspectType.FitWithinMaxSize
        fbRatio.DominantAxis = Enum.DominantAxis.Width
        fbRatio.Parent = fbFrame
        local fbImg = Instance.new("ImageLabel")
        fbImg.Name = "FactoryImg"
        fbImg.Size = UDim2.fromScale(1, 1)
        fbImg.BackgroundTransparency = 1
        fbImg.Image = curFacImgId
        fbImg.ScaleType = Enum.ScaleType.Fit
        fbImg.Parent = fbFrame
        corner(fbImg, 8)
        local fbTxt = makeLbl(facBeforeBox, "BT", UDim2.fromOffset(4, 100), UDim2.new(1, -8, 0, 30), 13, true, C.Wood)
        fbTxt.TextXAlignment = Enum.TextXAlignment.Center
        fbTxt.Text = if isEn
            then ("Lv.%d • +%d%% • %ds • %d slots"):format(facLv, bonusPct, processSec, maxSlots)
            else ("Lv.%d • +%d%% • %dวิ • %d ช่อง"):format(facLv, bonusPct, processSec, maxSlots)
        fitText(fbTxt, 10, 14)

        local fArrowLbl = makeLbl(facCompRow, "Arrow", UDim2.fromScale(0.44, 0), UDim2.fromScale(0.12, 1), 28, true, Color3.fromRGB(234, 152, 24))
        fArrowLbl.TextXAlignment = Enum.TextXAlignment.Center
        fArrowLbl.Text = "→"

        local facAfterBox = Instance.new("Frame")
        facAfterBox.Position = UDim2.fromScale(0.56, 0)
        facAfterBox.Size = UDim2.new(0.44, 0, 1, 0)
        facAfterBox.BackgroundColor3 = Color3.fromRGB(224, 248, 224)
        facAfterBox.BorderSizePixel = 0
        facAfterBox.Parent = facCompRow
        corner(facAfterBox, 14)
        stroke(facAfterBox, C.Green, 2.2)
        local faFrame = Instance.new("Frame")
        faFrame.AnchorPoint = Vector2.new(0.5, 0)
        faFrame.Position = UDim2.new(0.5, 0, 0, 6)
        faFrame.Size = UDim2.new(1, -16, 0, 94)
        faFrame.BackgroundColor3 = Color3.fromRGB(218, 238, 208)
        faFrame.BorderSizePixel = 0
        faFrame.ClipsDescendants = true
        faFrame.Parent = facAfterBox
        corner(faFrame, 8)
        stroke(faFrame, Color3.fromRGB(142, 94, 48), 2.0)
        local faRatio = Instance.new("UIAspectRatioConstraint")
        faRatio.AspectRatio = 2.13
        faRatio.AspectType = Enum.AspectType.FitWithinMaxSize
        faRatio.DominantAxis = Enum.DominantAxis.Width
        faRatio.Parent = faFrame
        local faImg = Instance.new("ImageLabel")
        faImg.Name = "FactoryImg"
        faImg.Size = UDim2.fromScale(1, 1)
        faImg.BackgroundTransparency = 1
        faImg.Image = nextFacImgId
        faImg.ScaleType = Enum.ScaleType.Fit
        faImg.Parent = faFrame
        corner(faImg, 8)
        local faTxt = makeLbl(facAfterBox, "AT", UDim2.fromOffset(4, 100), UDim2.new(1, -8, 0, 30), 13, true, C.GreenDark)
        faTxt.TextXAlignment = Enum.TextXAlignment.Center
        faTxt.Text = if nextBonusPct
            then (if isEn
                then ("Lv.%d • +%d%% • %ds • %d slots"):format(facLv + 1, nextBonusPct, nextProcessSec or processSec, nextMaxSlots or maxSlots)
                else ("Lv.%d • +%d%% • %dวิ • %d ช่อง"):format(facLv + 1, nextBonusPct, nextProcessSec or processSec, nextMaxSlots or maxSlots))
            else (if isEn then "MAX Level!" else "สูงสุดแล้ว!")
        fitText(faTxt, 10, 14)

        local cntChip = Instance.new("Frame")
        cntChip.Position = UDim2.new(1, -206, 0, 44)
        cntChip.Size = UDim2.fromOffset(194, 48)
        cntChip.BackgroundColor3 = if #adultList > 0 then Color3.fromRGB(234, 250, 238) else Color3.fromRGB(244, 236, 222)
        cntChip.BorderSizePixel = 0
        cntChip.Parent = facHero
        corner(cntChip, 10)
        stroke(cntChip, if #adultList > 0 then C.Green else C.WoodLight, 1.5)
        local cntTitle = makeLbl(cntChip, "T", UDim2.fromOffset(8, 3), UDim2.new(1, -16, 0, 20), 12, true, if #adultList > 0 then C.GreenDark else C.WoodLight)
        cntTitle.Text = if isEn
            then ("Ready: %d  •  Slots: %d/%d"):format(#adultList, activeCount, maxSlots)
            else ("พร้อม: %d  •  ช่องทำงาน: %d/%d"):format(#adultList, activeCount, maxSlots)
        fitText(cntTitle, 10, 13)
        local cntVal = makeLbl(cntChip, "V", UDim2.fromOffset(8, 23), UDim2.new(1, -16, 0, 22), 14, true, C.Wood)
        cntVal.Text = if isEn
            then ("Speed: %ds  •  Bonus: +%d%%"):format(processSec, bonusPct)
            else ("เร็ว: %dวิ  •  โบนัส: +%d%%"):format(processSec, bonusPct)
        fitText(cntVal, 10, 15)

        local fDiv = Instance.new("Frame")
        fDiv.Position = UDim2.fromOffset(14, 180)
        fDiv.Size = UDim2.new(1, -28, 0, 2)
        fDiv.BackgroundColor3 = Color3.fromRGB(232, 206, 162)
        fDiv.BorderSizePixel = 0
        fDiv.Parent = facHero

        if infoTbl.NextCost then
            local nextFacCost = tonumber(infoTbl.NextCost) or 0
            local canAffordFac = coins >= nextFacCost

            local fNextTitle = makeLbl(facHero, "Next", UDim2.fromOffset(14, 186), UDim2.new(1, -220, 0, 24), 14, true, C.Wood)
            fNextTitle.Text = if isEn
                then ("Next Lv.%d: +%d%% Bonus • %ds • %d Slots"):format(facLv + 1, nextBonusPct or bonusPct, nextProcessSec or processSec, nextMaxSlots or maxSlots)
                else ("อัปเกรด Lv.%d: โบนัส +%d%% • %dวิ • %d ช่อง"):format(facLv + 1, nextBonusPct or bonusPct, nextProcessSec or processSec, nextMaxSlots or maxSlots)
            fitText(fNextTitle, 11, 15)

            local fTrack = Instance.new("Frame")
            fTrack.Position = UDim2.fromOffset(14, 214)
            fTrack.Size = UDim2.new(1, -220, 0, 12)
            fTrack.BackgroundColor3 = Color3.fromRGB(228, 210, 178)
            fTrack.BorderSizePixel = 0
            fTrack.Parent = facHero
            corner(fTrack, 6)

            local fFill = Instance.new("Frame")
            fFill.Size = UDim2.fromScale(math.clamp(coins / math.max(1, nextFacCost), 0.04, 1), 1)
            fFill.BackgroundColor3 = if canAffordFac then C.Green else C.Gold
            fFill.BorderSizePixel = 0
            fFill.Parent = fTrack
            corner(fFill, 6)

            local fReadyLbl = makeLbl(facHero, "Ready", UDim2.fromOffset(14, 232), UDim2.new(1, -220, 0, 24), 14, true, if canAffordFac then C.GreenDark else C.Coral)
            fReadyLbl.Text = if canAffordFac
                then (if isEn then "✓ Enough coins! Upgrade factory now" else "✓ เหรียญพร้อมแล้ว อัปเกรดโรงงานได้เลย!")
                else (if isEn then ("Need %s more coins"):format(formatNumber(nextFacCost - coins)) else ("ต้องการอีก %s เหรียญ"):format(formatNumber(nextFacCost - coins)))
            fitText(fReadyLbl, 11, 15)

            local upFacBtn = makeBtn(facHero, "UpgradeFactoryBtn", UDim2.fromOffset(194, 58), if canAffordFac then C.Green else Color3.fromRGB(168, 134, 98), 16)
            upFacBtn.Position = UDim2.new(1, -206, 0, 100)
            local facBtnText = ("%s (%s %s)"):format(if isEn then "Upgrade" else "อัปเกรด", formatNumber(nextFacCost), T("Coins"))
            upFacBtn.Text = facBtnText
            fitText(upFacBtn, 12, 17)

            local upgradingFac = false
            upFacBtn.Activated:Connect(function()
                if upgradingFac then return end
                upgradingFac = true
                upFacBtn.Text = "..."
                local cok, sok2, res = pcall(function() return rFactory:InvokeServer("Upgrade") end)
                upgradingFac = false
                if cok and sok2 and res then
                    showToast(TF("FactoryUpgradeSuccess", res.BonusPct), C.Green)
                    if modal.Visible and activeModal == "Factory" then
                        openUpgradeModal("Factory")
                    end
                else
                    showToast(T(tostring(res or "Insufficient")), C.Coral)
                    if isRenderCurrent(mySeq, myModal) then
                        upFacBtn.Text = facBtnText
                    end
                end
            end)
        else
            local maxFacBanner = Instance.new("Frame")
            maxFacBanner.Position = UDim2.fromOffset(14, 190)
            maxFacBanner.Size = UDim2.new(1, -28, 0, 50)
            maxFacBanner.BackgroundColor3 = Color3.fromRGB(255, 240, 186)
            maxFacBanner.BorderSizePixel = 0
            maxFacBanner.Parent = facHero
            corner(maxFacBanner, 12)
            stroke(maxFacBanner, C.Gold, 2)
            local maxFacLbl = makeLbl(maxFacBanner, "Max", UDim2.fromOffset(12, 0), UDim2.new(1, -24, 1, 0), 17, true, Color3.fromRGB(142, 84, 16))
            maxFacLbl.TextXAlignment = Enum.TextXAlignment.Center
            maxFacLbl.Text = T("FactoryMaxLevelReached")
            fitText(maxFacLbl, 13, 18)
        end

        -- Active Processing Queue (Live Countdowns when ActiveJobs > 0)
        if activeCount > 0 then
            local queueHead = makeCard(38, Color3.fromRGB(224, 240, 255))
            stroke(queueHead, C.Blue, 1.6)
            makeIcon(queueHead, ICONS.Factory, 22, UDim2.new(0, 12, 0.5, 0))
            local qhLbl = makeLbl(queueHead, "QH", UDim2.fromOffset(40, 7), UDim2.new(1, -54, 0, 24), 15, true, C.Blue)
            qhLbl.Text = if isEn
                then ("Active Processing Queue (%d / %d slots)"):format(activeCount, maxSlots)
                else ("คิวกำลังแปรรูปในโรงงาน (%d / %d ช่อง)"):format(activeCount, maxSlots)
            fitText(qhLbl, 12, 16)

            local fetchedAt = os.clock()
            local jobTimers: { { lbl: TextLabel, fill: Frame, endsAt: number?, remInit: number?, totalSec: number } } = {}

            for _, job in ipairs(activeJobs) do
                if type(job) == "table" then
                    local jCard = makeCard(68, Color3.fromRGB(246, 251, 255))
                    stroke(jCard, C.Blue, 1.8)
                    makeIcon(jCard, ICONS.Pig, 34, UDim2.new(0, 14, 0.5, 0))

                    local jName = tostring(job.Name or job.BreedName or "Pig")
                    local jWeight = tonumber(job.Weight)
                    local jPayout = tonumber(job.Payout) or 0
                    local jTitle = makeLbl(jCard, "JT", UDim2.fromOffset(56, 8), UDim2.new(1, -286, 0, 24), 15, true, C.Wood)
                    jTitle.Text = if jWeight
                        then ("%s  •  %.1f %s"):format(jName, jWeight, if isEn then "kg" else "กก.")
                        else jName
                    jTitle.TextTruncate = Enum.TextTruncate.AtEnd
                    fitText(jTitle, 12, 16)

                    makeIcon(jCard, ICONS.Coin, 16, UDim2.fromOffset(56, 46))
                    local jPayLbl = makeLbl(jCard, "JP", UDim2.fromOffset(76, 36), UDim2.new(1, -306, 0, 22), 14, true, C.GreenDark)
                    jPayLbl.Text = ("+%s %s"):format(formatNumber(jPayout), T("Coins"))
                    fitText(jPayLbl, 11, 15)

                    local remLbl = makeLbl(jCard, "Rem", UDim2.new(1, -222, 0, 8), UDim2.fromOffset(128, 24), 15, true, C.Blue)
                    remLbl.TextXAlignment = Enum.TextXAlignment.Right
                    fitText(remLbl, 11, 16)

                    local pTrack = Instance.new("Frame")
                    pTrack.Position = UDim2.new(1, -222, 0, 38)
                    pTrack.Size = UDim2.fromOffset(128, 12)
                    pTrack.BackgroundColor3 = Color3.fromRGB(214, 228, 244)
                    pTrack.BorderSizePixel = 0
                    pTrack.Parent = jCard
                    corner(pTrack, 6)

                    local pFill = Instance.new("Frame")
                    pFill.Size = UDim2.fromScale(0.1, 1)
                    pFill.BackgroundColor3 = C.Blue
                    pFill.BorderSizePixel = 0
                    pFill.Parent = pTrack
                    corner(pFill, 6)

                    local cancelJobBtn = makeBtn(jCard, "CancelJob", UDim2.fromOffset(74, 40), C.Coral, 14)
                    cancelJobBtn.Position = UDim2.new(1, -84, 0.5, -20)
                    cancelJobBtn.Text = if isEn then "Cancel" else "ยกเลิก"
                    fitText(cancelJobBtn, 11, 15)
                    local cancelling = false
                    cancelJobBtn.Activated:Connect(function()
                        if cancelling or not rFactory or not job.JobId then return end
                        cancelling = true
                        cancelJobBtn.Text = "..."
                        local cok, sok2, res2 = pcall(function() return rFactory:InvokeServer("Cancel", job.JobId) end)
                        cancelling = false
                        if cok and sok2 and res2 then
                            local stored = type(res2) == "table" and res2.Stored == true
                            showToast(if isEn
                                then (if stored then ("Cancelled %s (returned to storage)"):format(jName) else ("Cancelled %s (returned to farm)"):format(jName))
                                else (if stored then ("ยกเลิก %s แล้ว (ส่งเข้าคลัง)"):format(jName) else ("ยกเลิก %s แล้ว (คืนเข้าฟาร์ม)"):format(jName)), C.Wood)
                            if modal.Visible and activeModal == "Factory" then
                                openUpgradeModal("Factory")
                            end
                        else
                            showToast(T(tostring(res2 or "Unavailable")), C.Coral)
                            if isRenderCurrent(mySeq, myModal) then
                                cancelJobBtn.Text = if isEn then "Cancel" else "ยกเลิก"
                            end
                        end
                    end)

                    table.insert(jobTimers, {
                        lbl = remLbl,
                        fill = pFill,
                        endsAt = tonumber(job.EndsAt),
                        remInit = tonumber(job.Remaining),
                        totalSec = tonumber(job.Duration) or tonumber(job.TotalSeconds) or processSec,
                    })
                end
            end

            if #jobTimers > 0 then
                task.spawn(function()
                    local didAutoRefresh = false
                    while isRenderCurrent(mySeq, myModal) do
                        local anyRemaining = false
                        local elapsed = os.clock() - fetchedAt
                        for _, entry in ipairs(jobTimers) do
                            local rem = 0
                            if entry.remInit ~= nil then
                                rem = math.max(0, entry.remInit - elapsed)
                            elseif entry.endsAt ~= nil then
                                rem = math.max(0, entry.endsAt - os.time())
                            end
                            if rem <= 0 then
                                entry.lbl.Text = if isEn then "✓ Finishing..." else "✓ กำลังเสร็จ..."
                                entry.lbl.TextColor3 = C.GreenDark
                                entry.fill.BackgroundColor3 = C.Green
                                entry.fill.Size = UDim2.fromScale(1, 1)
                            else
                                anyRemaining = true
                                entry.lbl.Text = if isEn then ("%ds left"):format(math.ceil(rem)) else ("อีก %d วิ"):format(math.ceil(rem))
                                local pct = math.clamp(1 - (rem / math.max(1, entry.totalSec)), 0.05, 1)
                                entry.fill.Size = UDim2.fromScale(pct, 1)
                            end
                        end
                        if not anyRemaining and not didAutoRefresh then
                            didAutoRefresh = true
                            task.delay(0.6, function()
                                if isRenderCurrent(mySeq, myModal) then
                                    openUpgradeModal("Factory")
                                end
                            end)
                            break
                        end
                        task.wait(0.25)
                    end
                end)
            end
        end

        -- Section Header for Adult Pigs Ready for Processing
        local listHead = makeCard(40, Color3.fromRGB(238, 214, 180))
        makeIcon(listHead, ICONS.Pig, 22, UDim2.new(0, 12, 0.5, 0))
        local lhLbl = makeLbl(listHead, "LH", UDim2.fromOffset(40, 8), UDim2.new(1, -54, 0, 24), 15, true, C.Wood)
        lhLbl.Text = T("FactorySubtitle")
        fitText(lhLbl, 12, 17)

        if #adultList > 0 then
            if totalPigCount <= 1 then
                local warnCard = makeCard(42, Color3.fromRGB(255, 238, 216))
                stroke(warnCard, C.Gold, 1.5)
                makeIcon(warnCard, ICONS.Shield, 22, UDim2.new(0, 10, 0.5, 0))
                local wLbl = makeLbl(warnCard, "W", UDim2.fromOffset(38, 7), UDim2.new(1, -50, 0, 28), 14, true, Color3.fromRGB(156, 84, 18))
                wLbl.Text = T("LastPig")
                fitText(wLbl, 11, 16)
            end

            -- Multi-select Batch Processing Bar
            local maxSelectable = math.min(freeSlots, math.max(0, totalPigCount - 1), #adultList)
            local selectedMap: { [string]: boolean } = {}
            local rowCheckboxes: { { id: string, payout: number, btn: TextButton } } = {}

            local batchBar = makeCard(52, Color3.fromRGB(255, 246, 224))
            stroke(batchBar, C.Gold, 1.8)
            local selInfoLbl = makeLbl(batchBar, "SelInfo", UDim2.fromOffset(12, 6), UDim2.new(1, -296, 0, 40), 14, true, C.Wood)
            fitText(selInfoLbl, 11, 15)

            local selMaxBtn = makeBtn(batchBar, "SelMax", UDim2.fromOffset(110, 36), C.Blue, 14)
            selMaxBtn.Position = UDim2.new(1, -276, 0.5, -18)
            fitText(selMaxBtn, 11, 15)

            local batchBtn = makeBtn(batchBar, "BatchProc", UDim2.fromOffset(154, 36), Color3.fromRGB(168, 152, 132), 14)
            batchBtn.Position = UDim2.new(1, -162, 0.5, -18)
            fitText(batchBtn, 11, 15)

            local function updateBatchUI()
                local selCount = 0
                local selPayout = 0
                for _, item in ipairs(rowCheckboxes) do
                    local isSel = selectedMap[item.id] == true
                    if isSel then
                        selCount += 1
                        selPayout += item.payout
                    end
                    item.btn.BackgroundColor3 = if isSel then C.Green else Color3.fromRGB(244, 234, 214)
                    item.btn.Text = if isSel then "✓" else ""
                end

                if freeSlots <= 0 then
                    selInfoLbl.Text = if isEn
                        then ("Queue full (%d/%d slots)"):format(activeCount, maxSlots)
                        else ("ช่องโรงงานเต็ม (%d/%d ช่อง)"):format(activeCount, maxSlots)
                else
                    selInfoLbl.Text = if isEn
                        then ("Selected: %d / %d  •  +%s %s"):format(selCount, maxSelectable, formatNumber(selPayout), T("Coins"))
                        else ("เลือก: %d / %d ตัว  •  +%s %s"):format(selCount, maxSelectable, formatNumber(selPayout), T("Coins"))
                end

                selMaxBtn.Text = if selCount > 0
                    then (if isEn then "Clear" else "ล้างที่เลือก")
                    else (if isEn then ("Select %d"):format(maxSelectable) else ("เลือก %d ตัว"):format(maxSelectable))

                local canBatch = selCount > 0 and freeSlots > 0
                batchBtn.BackgroundColor3 = if canBatch then C.Green else Color3.fromRGB(168, 152, 132)
                batchBtn.Text = if isEn
                    then ("Process (%d)"):format(selCount)
                    else ("แปรรูป (%d ตัว)"):format(selCount)
            end

            selMaxBtn.Activated:Connect(function()
                local anySel = false
                for _, item in ipairs(rowCheckboxes) do
                    if selectedMap[item.id] then anySel = true; break end
                end
                table.clear(selectedMap)
                if not anySel then
                    local added = 0
                    for _, item in ipairs(rowCheckboxes) do
                        if added >= maxSelectable then break end
                        selectedMap[item.id] = true
                        added += 1
                    end
                end
                updateBatchUI()
            end)

            local batchProcessing = false
            batchBtn.Activated:Connect(function()
                if batchProcessing then return end
                local ids: { string } = {}
                for _, item in ipairs(rowCheckboxes) do
                    if selectedMap[item.id] then
                        table.insert(ids, item.id)
                    end
                end
                if #ids == 0 then
                    showToast(if isEn then "Select at least 1 pig first!" else "กรุณาเลือกหมูอย่างน้อย 1 ตัวก่อน!", C.Wood)
                    return
                end
                if freeSlots <= 0 then
                    showToast(if isEn then "Factory queue is full!" else "ช่องโรงงานเต็มแล้ว รอสักครู่!", C.Coral)
                    return
                end
                batchProcessing = true
                batchBtn.Text = "..."
                local cok, sok2, res = pcall(function() return rFactory:InvokeServer("Process", ids) end)
                batchProcessing = false
                if cok and sok2 and res then
                    showToast(if isEn
                        then ("Queued %d pigs (%ds)!"):format(#ids, processSec)
                        else ("ส่งหมู %d ตัวเข้าโรงงานแล้ว (%d วิ)!"):format(#ids, processSec), C.Green)
                    if modal.Visible and activeModal == "Factory" then
                        openUpgradeModal("Factory")
                    end
                else
                    showToast(T(tostring(res or "Unavailable")), C.Coral)
                    if isRenderCurrent(mySeq, myModal) then
                        updateBatchUI()
                    end
                end
            end)

            -- Map live world models by PigId for 3D portraits
            local modelsById: { [string]: Model } = {}
            for _, m in ipairs(CollectionService:GetTagged(PigTag)) do
                if m:IsA("Model") and m:GetAttribute("OwnerUserId") == player.UserId then
                    local pid = m:GetAttribute("PigId")
                    if type(pid) == "string" then
                        modelsById[pid] = m
                    end
                end
            end

            for _, pig in ipairs(adultList) do
                local rCol = RARITY_COLORS[pig.Rarity] or C.WoodLight
                local row = makeCard(94, C.White)
                stroke(row, rCol, 2)

                local chkBtn = makeBtn(row, "SelectChk", UDim2.fromOffset(28, 28), Color3.fromRGB(244, 234, 214), 16)
                chkBtn.Position = UDim2.fromOffset(10, 33)
                chkBtn.Text = ""
                corner(chkBtn, 8)
                table.insert(rowCheckboxes, { id = tostring(pig.Id), payout = tonumber(pig.Payout) or 0, btn = chkBtn })

                chkBtn.Activated:Connect(function()
                    local pid = tostring(pig.Id)
                    if selectedMap[pid] then
                        selectedMap[pid] = nil
                    else
                        local curCount = 0
                        for _ in pairs(selectedMap) do curCount += 1 end
                        if curCount >= maxSelectable then
                            showToast(if isEn
                                then ("Max %d pigs can be selected!"):format(maxSelectable)
                                else ("เลือกได้สูงสุด %d ตัว!"):format(maxSelectable), C.Wood)
                            return
                        end
                        selectedMap[pid] = true
                    end
                    updateBatchUI()
                end)

                -- Left 3D Portrait
                local icoBg = Instance.new("Frame")
                icoBg.Position = UDim2.fromOffset(46, 15)
                icoBg.Size = UDim2.fromOffset(62, 62)
                icoBg.BackgroundColor3 = Color3.new(1, 1, 1)
                icoBg.ClipsDescendants = true
                icoBg.Parent = row
                corner(icoBg, 12)
                stroke(icoBg, rCol, 2)
                local pGrad = Instance.new("UIGradient")
                pGrad.Rotation = 90
                pGrad.Color = ColorSequence.new({
                    ColorSequenceKeypoint.new(0, Color3.fromRGB(112, 210, 255)),
                    ColorSequenceKeypoint.new(0.55, Color3.fromRGB(190, 242, 214)),
                    ColorSequenceKeypoint.new(1, Color3.fromRGB(118, 200, 108)),
                })
                pGrad.Parent = icoBg

                local worldModel = modelsById[pig.Id]
                local previewSource = worldModel
                if not previewSource then
                    local bId = tostring(pig.BreedId or "C001")
                    local assetsFolder = ReplicatedStorage:FindFirstChild("Assets")
                    local breedModels = assetsFolder and assetsFolder:FindFirstChild("BreedModels")
                    local cand = breedModels and breedModels:FindFirstChild(bId)
                    if cand and cand:IsA("Model") then
                        previewSource = cand
                    else
                        for _, m in ipairs(CollectionService:GetTagged(PigTag)) do
                            if m:IsA("Model") and m:GetAttribute("BreedId") == bId then
                                previewSource = m
                                break
                            end
                        end
                    end
                end
                local mounted = false
                if previewSource then
                    local vp = Instance.new("ViewportFrame")
                    vp.Size = UDim2.fromScale(1, 1)
                    vp.BackgroundTransparency = 1
                    vp.Parent = icoBg
                    mounted = PigPortrait3D.Mount(vp, previewSource, {
                        ShowPedestal = false,
                        InitialAngle = -0.52,
                        Pitch = 0.22,
                        FOV = 32,
                        FillFactor = 1.92,
                    }) ~= nil
                end
                if not mounted then
                    local ico = Instance.new("ImageLabel")
                    ico.AnchorPoint = Vector2.new(0.5, 0.5)
                    ico.Position = UDim2.fromScale(0.5, 0.5)
                    ico.Size = UDim2.fromOffset(42, 42)
                    ico.BackgroundTransparency = 1
                    ico.Image = ICONS.Pig
                    ico.ScaleType = Enum.ScaleType.Fit
                    ico.Parent = icoBg
                end

                local isPregnant = (pig.IsPregnant == true) or (worldModel ~= nil and worldModel:GetAttribute("IsPregnant") == true)
                local bName = if isEn then pig.BreedName else pig.BreedNameTH
                local fn = makeLbl(row, "N", UDim2.fromOffset(118, 8), UDim2.new(1, -286, 0, 24), 17, true, C.Wood)
                fn.Font = Enum.Font.GothamBlack
                fn.Text = pig.Name .. " (" .. bName .. ")" .. (if isPregnant then (if isEn then "  [Pregnant]" else "  [ตั้งท้องอยู่]") else "")
                fn.TextTruncate = Enum.TextTruncate.AtEnd
                fitText(fn, 13, 18)

                local weightKg = tonumber(pig.Weight) or 0
                local weightMult = tonumber(pig.WeightMult) or 1
                local rarityMult = tonumber(pig.RarityMult) or 1
                local rLbl = makeLbl(row, "R", UDim2.fromOffset(118, 34), UDim2.new(1, -286, 0, 22), 13, true, if isPregnant then Color3.fromRGB(216, 68, 126) else rCol)
                rLbl.Text = ("%s (×%.2f)  •  %.1f %s (×%.2f)%s"):format(
                    pig.Rarity,
                    rarityMult,
                    weightKg,
                    if isEn then "kg" else "กก.",
                    weightMult,
                    if isPregnant then (if isEn then "  •  Pregnant" else "  •  กำลังตั้งท้อง") else ""
                )
                fitText(rLbl, 10, 14)

                makeIcon(row, ICONS.Coin, 18, UDim2.fromOffset(118, 71))
                local payLbl = makeLbl(row, "Pay", UDim2.fromOffset(140, 61), UDim2.new(1, -308, 0, 22), 15, true, C.GreenDark)
                payLbl.Text = ("+%s %s"):format(formatNumber(pig.Payout), T("Coins"))
                fitText(payLbl, 12, 16)

                local canSingleProc = totalPigCount > 1 and freeSlots > 0
                local pBtn = makeBtn(row, "Proc", UDim2.fromOffset(148, 46), if canSingleProc then C.Gold else Color3.fromRGB(162, 148, 132), 16)
                pBtn.Position = UDim2.new(1, -160, 0.5, -23)
                local procText = ("+%s %s"):format(formatNumber(pig.Payout), T("Coins"))
                pBtn.Text = procText
                fitText(pBtn, 12, 17)

                local processing = false
                pBtn.Activated:Connect(function()
                    if processing then return end
                    processing = true
                    pBtn.Text = "..."
                    local cok, sok2, res = pcall(function() return rFactory:InvokeServer("Process", pig.Id) end)
                    processing = false
                    if cok and sok2 and res then
                        if type(res) == "table" and res.Payout and not res.Queued and not res.EndsAt and not res.Remaining then
                            showToast(TF("FactoryProcessed", res.Name or pig.Name, res.Payout), C.Green)
                        else
                            showToast(if isEn
                                then ("Queued %s (%ds)!"):format(pig.Name, processSec)
                                else ("ส่ง %s เข้าโรงงานแล้ว (%d วิ)!"):format(pig.Name, processSec), C.Green)
                        end
                        if modal.Visible and activeModal == "Factory" then
                            openUpgradeModal("Factory")
                        end
                    else
                        showToast(T(tostring(res or "Unavailable")), C.Coral)
                        if isRenderCurrent(mySeq, myModal) then
                            pBtn.Text = procText
                        end
                    end
                end)
            end

            updateBatchUI()
        else
            local empty = makeCard(166, C.White)
            stroke(empty, C.Parchment, 2)
            makeIcon(empty, ICONS.Factory, 40, UDim2.new(0.5, -22, 0, 30), Vector2.new(0.5, 0.5))
            local empPigIco = makeIcon(empty, ICONS.Pig, 38, UDim2.new(0.5, 22, 0, 30), Vector2.new(0.5, 0.5))
            local eTitle = makeLbl(empty, "Title", UDim2.fromOffset(16, 54), UDim2.new(1, -32, 0, 26), 17, true, C.Wood)
            eTitle.TextXAlignment = Enum.TextXAlignment.Center
            eTitle.Text = T("FactoryNoAdults")
            fitText(eTitle, 13, 18)
            local eHint = makeLbl(empty, "Hint", UDim2.fromOffset(16, 82), UDim2.new(1, -32, 0, 28), 14, false, C.WoodLight)
            eHint.TextXAlignment = Enum.TextXAlignment.Center
            eHint.Text = if isEn
                then "Raise your pigs to Adult stage or use a Growth Potion!"
                else "เลี้ยงน้องหมูให้โตเต็มวัย หรือใช้โพชันเร่งโต เพื่อส่งเข้าโรงงาน!"
            fitText(eHint, 11, 15)
            local goPigs = makeBtn(empty, "GoPigs", UDim2.fromOffset(210, 42), C.Blue, 15)
            goPigs.Position = UDim2.new(0.5, -105, 1, -50)
            attachBtnIcon(goPigs, ICONS.Pig, 20, 12)
            goPigs.Text = if isEn then "   View My Pigs" else "   ไปดูน้องหมูของฉัน"
            fitText(goPigs, 12, 17)
            goPigs.Activated:Connect(function()
                if openMyPigsCallback then openMyPigsCallback() end
            end)
        end
    end
end

-- ============================================================
-- MODAL 2: PIG ALBUM & SECRET RECIPES (2.2 + P4)
-- ============================================================
local pigdexTab: "Album" | "Recipes" = "Album"

local function openPigdex()
    local mySeq = beginModal("Pigdex", T("PigdexTitle"))
    local isEn = lang() == "en"

    local discovered: { [string]: boolean } = {}
    local owned: { [string]: number } = {}
    local bestPower: { [string]: number } = {}
    local highestGen: { [string]: number } = {}
    local claimedMilestones: { [string]: boolean } = {}
    local milestones: { any } = {}
    local secretRecipes: { any } = {}

    if rPigdex then
        local ok, sok, data = pcall(function() return rPigdex:InvokeServer("Query") end)
        if not isRenderCurrent(mySeq, "Pigdex") then return end
        if ok and sok and type(data) == "table" then
            discovered = data.Discovered or {}
            owned = data.Owned or {}
            bestPower = data.BestPower or {}
            highestGen = data.HighestGen or {}
            claimedMilestones = data.ClaimedMilestones or {}
            milestones = data.Milestones or {}
            secretRecipes = data.SecretRecipes or {}
        end
    end

    local orderedIds = BreedRegistry.OrderedIds
    if not orderedIds then
        orderedIds = {}
        for id in pairs(BreedRegistry.ById) do
            table.insert(orderedIds, id)
        end
        table.sort(orderedIds)
    end

    local total, found = #orderedIds, 0
    for _, id in ipairs(orderedIds) do
        if discovered[id] or (owned[id] and owned[id] > 0) then
            found += 1
        end
    end

    -- Progress Banner + Progress Bar
    local banner = makeCard(62, Color3.fromRGB(238, 214, 180))
    stroke(banner, C.WoodLight, 1.4)
    local prog = makeLbl(banner, "Prog", UDim2.fromOffset(14, 6), UDim2.new(1, -28, 0, 26), 17, true)
    prog.Text = TF("PigdexProgress", found, total) .. ("  (%d%%)"):format(math.floor(found / math.max(1, total) * 100))
    fitText(prog, 13, 18)

    local track = Instance.new("Frame")
    track.Position = UDim2.fromOffset(14, 37)
    track.Size = UDim2.new(1, -28, 0, 14)
    track.BackgroundColor3 = Color3.fromRGB(210, 186, 152)
    track.BorderSizePixel = 0
    track.Parent = banner
    corner(track, 7)
    local fill = Instance.new("Frame")
    fill.Size = UDim2.new(math.clamp(found / math.max(1, total), 0, 1), 0, 1, 0)
    fill.BackgroundColor3 = C.Green
    fill.BorderSizePixel = 0
    fill.Parent = track
    corner(fill, 7)

    -- Collection Milestones Row
    if #milestones > 0 then
        local msCard = makeCard(84, Color3.fromRGB(246, 232, 206))
        stroke(msCard, C.Gold, 1.4)
        local msRow = Instance.new("Frame")
        msRow.Position = UDim2.fromOffset(8, 6)
        msRow.Size = UDim2.new(1, -16, 1, -12)
        msRow.BackgroundTransparency = 1
        msRow.Parent = msCard
        local msLay = Instance.new("UIListLayout")
        msLay.FillDirection = Enum.FillDirection.Horizontal
        msLay.SortOrder = Enum.SortOrder.LayoutOrder
        msLay.Padding = UDim.new(0, 6)
        msLay.Parent = msRow

        for idx, m in ipairs(milestones) do
            local key = tostring(m.Count)
            local claimed = claimedMilestones[key] == true
            local reached = found >= (m.Count or 0)
            local box = Instance.new("Frame")
            box.LayoutOrder = idx
            box.Size = UDim2.new(1 / math.max(1, #milestones), -5, 1, 0)
            box.BackgroundColor3 = if claimed then Color3.fromRGB(224, 240, 224) elseif reached then Color3.fromRGB(255, 244, 206) else C.White
            box.BorderSizePixel = 0
            box.Parent = msRow
            corner(box, 10)
            stroke(box, if reached and not claimed then C.Gold else C.WoodLight, 1.4)

            local tLbl = makeLbl(box, "T", UDim2.fromOffset(8, 4), UDim2.new(1, -16, 0, 20), 13, true)
            tLbl.Text = ("%d/%d  +%d Coins"):format(m.Count, total, m.Coins or 0)
            fitText(tLbl, 10, 14)

            local bLbl = makeLbl(box, "R", UDim2.fromOffset(8, 25), UDim2.new(1, -16, 0, 17), 12, false, C.Purple)
            bLbl.Text = if m.ItemId then ("+ " .. m.ItemId .. " ×" .. tostring(m.ItemQty or 1)) else ""
            fitText(bLbl, 10, 13)

            local cBtn = makeBtn(box, "Claim", UDim2.new(1, -12, 0, 24), if claimed then C.WoodLight elseif reached then C.Green else Color3.fromRGB(165, 156, 142), 13)
            cBtn.Position = UDim2.new(0, 6, 1, -28)
            cBtn.Active = reached and not claimed
            cBtn.Text = if claimed then T("PigdexMilestoneDone") elseif reached then T("PigdexMilestoneClaim") else (found .. "/" .. m.Count)
            fitText(cBtn, 10, 14)
            cBtn.Activated:Connect(function()
                if not reached or claimed or not rPigdex then return end
                cBtn.Active = false
                local okC, sokC, resC = pcall(function() return rPigdex:InvokeServer("ClaimMilestone", m.Count) end)
                if okC and sokC and type(resC) == "table" then
                    showToast(TF("PigdexMilestoneClaimed", resC.Coins or 0), C.Green)
                    openPigdex()
                else
                    openPigdex()
                end
            end)
        end
    end

    -- Tabs Row: Album vs Secret Recipes
    local tabBar = Instance.new("Frame")
    tabBar.Name = "PigdexTabs"
    tabBar.Size = UDim2.new(1, 0, 0, 50)
    tabBar.BackgroundColor3 = Color3.fromRGB(236, 218, 188)
    tabBar.BorderSizePixel = 0
    tabBar.Parent = modalBody
    corner(tabBar, 12)
    local tbPad = Instance.new("UIPadding")
    tbPad.PaddingTop = UDim.new(0, 4); tbPad.PaddingBottom = UDim.new(0, 4)
    tbPad.PaddingLeft = UDim.new(0, 4); tbPad.PaddingRight = UDim.new(0, 4)
    tbPad.Parent = tabBar
    local tbLay = Instance.new("UIListLayout")
    tbLay.FillDirection = Enum.FillDirection.Horizontal
    tbLay.Padding = UDim.new(0, 6)
    tbLay.Parent = tabBar

    local bAlbum = makeBtn(tabBar, "TabAlbum", UDim2.new(0.5, -3, 1, 0), if pigdexTab == "Album" then C.Green else C.WoodLight, 16)
    bAlbum.Text = TF("PigdexTabAlbum", total)
    fitText(bAlbum, 13, 18)
    bAlbum.Activated:Connect(function()
        if pigdexTab ~= "Album" then
            pigdexTab = "Album"
            openPigdex()
        end
    end)

    local bRecipes = makeBtn(tabBar, "TabRecipes", UDim2.new(0.5, -3, 1, 0), if pigdexTab == "Recipes" then C.Purple else C.WoodLight, 16)
    bRecipes.Text = TF("PigdexTabRecipes", #secretRecipes)
    fitText(bRecipes, 13, 18)
    bRecipes.Activated:Connect(function()
        if pigdexTab ~= "Recipes" then
            pigdexTab = "Recipes"
            openPigdex()
        end
    end)

    if pigdexTab == "Recipes" then
        for _, rec in ipairs(secretRecipes) do
            local target = BreedRegistry.ById[rec.ResultBreedId]
            local pA = BreedRegistry.ById[rec.ParentA]
            local pB = BreedRegistry.ById[rec.ParentB]
            local unlocked = rec.Unlocked == true
            local card = makeCard(76, if unlocked then C.White else Color3.fromRGB(238, 228, 212))
            stroke(card, if unlocked and target then (RARITY_COLORS[target.Rarity] or C.Purple) else C.WoodLight, if unlocked then 2 else 1.4)

            local titleText = if unlocked and target
                then ((if isEn then target.DisplayName else target.DisplayNameTH) .. " (" .. target.Rarity .. ")")
                else (if isEn then rec.Name else rec.NameTH)
            makeIcon(card, if unlocked then ICONS.Sparkles else ICONS.Lock, 24, UDim2.new(0, 10, 0, 17))
            local rTitle = makeLbl(card, "Title", UDim2.fromOffset(40, 6), UDim2.new(1, -148, 0, 26), 16, true)
            rTitle.Text = titleText
            fitText(rTitle, 12, 17)

            local pairText = if unlocked and pA and pB
                then ("%s ✕ %s  →  %d%% (%d%% Gene)"):format(
                    if isEn then pA.DisplayName else pA.DisplayNameTH,
                    if isEn then pB.DisplayName else pB.DisplayNameTH,
                    math.round((rec.BaseChance or 0) * 100),
                    math.round((rec.GeneChance or 0) * 100)
                )
                else (if isEn then (rec.HintEN or "Discover via special breeding!") else (rec.HintTH or "ค้นพบได้จากการผสมพันธุ์พิเศษ!"))
            local rSub = makeLbl(card, "Sub", UDim2.fromOffset(40, 34), UDim2.new(1, -148, 0, 36), 14, false, C.WoodLight)
            rSub.Text = pairText
            fitText(rSub, 11, 15)

            local rBadge = makeLbl(card, "Badge", UDim2.new(1, -106, 0.5, -14), UDim2.fromOffset(94, 28), 14, true, if unlocked then C.GreenDark else C.WoodLight)
            rBadge.TextXAlignment = Enum.TextXAlignment.Right
            rBadge.Text = if unlocked then (if isEn then "✓ Unlocked" else "✓ ค้นพบแล้ว") else "Secret"
            fitText(rBadge, 11, 15)
        end
        return
    end

    for _, id in ipairs(orderedIds) do
        local breed = BreedRegistry.ById[id]
        if not breed then continue end
        local isFound = discovered[id] or (owned[id] and owned[id] > 0)
        local rCol = RARITY_COLORS[breed.Rarity] or C.WoodLight
        local row = makeCard(84, if isFound then C.White else Color3.fromRGB(235, 226, 210))
        stroke(row, rCol, if isFound then 2.2 else 1.4)

        local icoBox = Instance.new("Frame")
        icoBox.Position = UDim2.fromOffset(10, 13)
        icoBox.Size = UDim2.fromOffset(58, 58)
        icoBox.BackgroundColor3 = if isFound then Color3.new(1, 1, 1) else Color3.fromRGB(220, 208, 188)
        icoBox.ClipsDescendants = true
        icoBox.BorderSizePixel = 0
        icoBox.ZIndex = 3
        icoBox.Parent = row
        corner(icoBox, 12)
        if isFound then
            mountMiniPigPortrait(icoBox, id, nil, rCol)
        else
            stroke(icoBox, C.WoodLight, 1.5)
            makeIcon(icoBox, ICONS.Lock, 32, UDim2.fromScale(0.5, 0.5), Vector2.new(0.5, 0.5), 4)
        end

        local stars = string.rep("★", breed.Stars or 1)
        local displayName = if isFound then (if isEn then breed.DisplayName else breed.DisplayNameTH) else T("LockedBreed")
        local pdName = makeLbl(row, "Name", UDim2.fromOffset(78, 8), UDim2.new(1, -176, 0, 26), 17, true)
        pdName.Text = ("[%s] %s"):format(id, displayName)
        pdName.TextTruncate = Enum.TextTruncate.AtEnd
        fitText(pdName, 13, 18)

        local bestStr = if (bestPower[id] or 0) > 0 then (" • Best Pwr " .. tostring(bestPower[id]) .. " Gen " .. tostring(highestGen[id] or 0)) else ""
        local methodStr = if breed.ObtainMethod then (" • " .. tostring(breed.ObtainMethod)) else ""
        local subText = ("%s  %s  •  Base %d%s%s"):format(breed.Rarity, stars, breed.BasePower or 20, bestStr, methodStr)
        local pdSub = makeLbl(row, "Sub", UDim2.fromOffset(78, 36), UDim2.new(1, -176, 0, 40), 13, false, rCol)
        pdSub.Text = subText
        fitText(pdSub, 10, 14)

        local cntLbl = makeLbl(row, "Cnt", UDim2.new(1, -96, 0.5, -14), UDim2.fromOffset(84, 28), 15, true, if isFound then C.GreenDark else C.WoodLight)
        cntLbl.TextXAlignment = Enum.TextXAlignment.Right
        cntLbl.Text = if (owned[id] or 0) > 0 then ("×" .. owned[id]) else (if isFound then (if isEn then "✓ Saved" else "✓ เคยได้") else (if isEn then "Locked" else "ล็อก"))
        fitText(cntLbl, 12, 16)
    end
end

-- ============================================================
-- MODAL 2B: MULTI-CATEGORY LEADERBOARDS (P5)
-- ============================================================
local lbCategory: string = "Power"

local function openLeaderboard(requestedCat: string?, doRefresh: boolean?)
    if type(requestedCat) == "string" and LeaderboardConfig.ById[requestedCat] then
        lbCategory = requestedCat
    end
    local mySeq = beginModal("Leaderboard", T("LeaderboardTitle"))
    local isEn = lang() == "en"

    local boardData: any = nil
    if rLeaderboard then
        local actionName = if doRefresh then "Refresh" else "GetBoard"
        local ok, sok, res = pcall(function() return rLeaderboard:InvokeServer(actionName, lbCategory) end)
        if not isRenderCurrent(mySeq, "Leaderboard") then return end
        if ok and sok and type(res) == "table" then
            boardData = res
        elseif ok and not sok and doRefresh then
            showToast(T(tostring(res or "Wait")), C.Gold)
            local ok2, sok2, res2 = pcall(function() return rLeaderboard:InvokeServer("GetBoard", lbCategory) end)
            if not isRenderCurrent(mySeq, "Leaderboard") then return end
            if ok2 and sok2 and type(res2) == "table" then
                boardData = res2
            end
        end
    end

    local catSpec = LeaderboardConfig.ById[lbCategory] or LeaderboardConfig.Categories[1]
    local season = (boardData and boardData.Season) or LiveOpsConfig.GetCurrentSeason()
    local myScores = (boardData and boardData.MyScores) or {}
    local myRank = boardData and boardData.MyRank
    local myScore = (boardData and boardData.MyScore) or (myScores[catSpec.Id] or 0)

    -- 0. Monthly Season Banner (P7)
    local seasonCard = makeCard(44, Color3.fromRGB(224, 240, 255))
    stroke(seasonCard, C.Blue, 1.5)
    local seaLbl = makeLbl(seasonCard, "Season", UDim2.fromOffset(40, 8), UDim2.new(1, -54, 0, 28), 15, true, C.Blue)
    makeIcon(seasonCard, ICONS.Daily, 22, UDim2.new(0, 12, 0.5, 0))
    seaLbl.Text = if isEn
        then ("Monthly Season %s  •  Resets in %d day(s)"):format(season.Label or "", season.DaysLeft or 1)
        else ("ฤดูกาลประจำเดือน %s  •  รีเซ็ตอันดับในอีก %d วัน"):format(season.Label or "", season.DaysLeft or 1)
    fitText(seaLbl, 12, 16)

    -- 1. Summary Card (All 4 Playstyle Scores + Your Rank + Refresh)
    local sumCard = makeCard(102, Color3.fromRGB(238, 214, 180))
    stroke(sumCard, catSpec.Accent, 1.8)
    local rankStr = if myRank then ("#" .. tostring(myRank)) else T("LeaderboardUnranked")
    makeIcon(sumCard, catSpec.Icon, 24, UDim2.new(0, 12, 0, 19))
    local sTop = makeLbl(sumCard, "RankLine", UDim2.fromOffset(40, 6), UDim2.new(1, -176, 0, 26), 18, true, C.Wood)
    sTop.Text = ("%s  •  %s"):format(if isEn then catSpec.TitleEN else catSpec.TitleTH, TF("LeaderboardYourRank", rankStr, formatNumber(myScore)))
    fitText(sTop, 13, 18)

    local sAll = makeLbl(sumCard, "AllScores", UDim2.fromOffset(14, 34), UDim2.new(1, -152, 0, 24), 14, true, C.GreenDark)
    sAll.Text = ("Power %s  •  Album %s  •  Style %s  •  Farm %s"):format(
        formatNumber(myScores.Power or 0),
        formatNumber(myScores.Collector or 0),
        formatNumber(myScores.Style or 0),
        formatNumber(myScores.Farm or 0)
    )
    fitText(sAll, 12, 15)

    local sDesc = makeLbl(sumCard, "CatDesc", UDim2.fromOffset(14, 60), UDim2.new(1, -28, 0, 34), 14, false, C.WoodLight)
    sDesc.Text = if isEn then catSpec.DescEN else catSpec.DescTH
    fitText(sDesc, 11, 15)

    local refBtn = makeBtn(sumCard, "RefreshBtn", UDim2.fromOffset(124, 40), C.Blue, 15)
    refBtn.Position = UDim2.new(1, -136, 0, 8)
    refBtn.Text = T("LeaderboardRefresh")
    fitText(refBtn, 12, 17)
    refBtn.Activated:Connect(function()
        openLeaderboard(lbCategory, true)
    end)

    -- 2. Category Tabs Bar
    local tabWrap = Instance.new("Frame")
    tabWrap.Name = "LeaderboardTabs"
    tabWrap.Size = UDim2.new(1, 0, 0, 50)
    tabWrap.BackgroundColor3 = Color3.fromRGB(236, 218, 188)
    tabWrap.BorderSizePixel = 0
    tabWrap.Parent = modalBody
    corner(tabWrap, 12)
    local tPad = Instance.new("UIPadding")
    tPad.PaddingTop = UDim.new(0, 4); tPad.PaddingBottom = UDim.new(0, 4)
    tPad.PaddingLeft = UDim.new(0, 4); tPad.PaddingRight = UDim.new(0, 4)
    tPad.Parent = tabWrap
    local tLay = Instance.new("UIListLayout")
    tLay.FillDirection = Enum.FillDirection.Horizontal
    tLay.SortOrder = Enum.SortOrder.LayoutOrder
    tLay.Padding = UDim.new(0, 6)
    tLay.Parent = tabWrap

    for idx, spec in ipairs(LeaderboardConfig.Categories) do
        local isSel = (spec.Id == lbCategory)
        local tBtn = makeBtn(tabWrap, "Tab_" .. spec.Id, UDim2.new(0.25, -5, 1, 0),
            if isSel then Color3.fromRGB(255, 208, 72) else Color3.fromRGB(246, 228, 196), 16)
        tBtn.LayoutOrder = idx
        tBtn.TextColor3 = Color3.fromRGB(68, 34, 16)
        do local ts = tBtn:FindFirstChild("TextOutline") :: UIStroke?; if ts then ts.Color = Color3.new(1, 1, 1); ts.Thickness = 1.4 end end
        attachBtnIcon(tBtn, spec.Icon, 20, 6)
        tBtn.Text = ("   %s"):format(if isEn then spec.TitleEN else spec.TitleTH)
        fitText(tBtn, 11, 16)
        tBtn.Activated:Connect(function()
            if lbCategory ~= spec.Id then
                openLeaderboard(spec.Id, false)
            end
        end)
    end

    -- 3. Leaderboard Entries
    local entries = (boardData and boardData.Entries) or {}
    if #entries == 0 then
        local empty = makeCard(64, C.White)
        stroke(empty, C.Parchment, 1.5)
        local eLbl = makeLbl(empty, "Empty", UDim2.fromOffset(14, 0), UDim2.new(1, -28, 1, 0), 16, true, C.WoodLight)
        eLbl.TextXAlignment = Enum.TextXAlignment.Center
        eLbl.Text = T("LeaderboardNoData")
        fitText(eLbl, 13, 18)
    else
        for _, row in ipairs(entries) do
            local rnk = tonumber(row.Rank) or 0
            local isSelf = row.IsSelf == true
            local cardBg = if isSelf then Color3.fromRGB(236, 250, 232) elseif rnk == 1 then Color3.fromRGB(255, 246, 214) else C.White
            local card = makeCard(54, cardBg)
            stroke(card, if rnk == 1 then C.Gold elseif isSelf then C.Green else C.Parchment, if rnk <= 3 or isSelf then 2 else 1.4)

            if rnk <= 3 then
                local mId = if rnk == 1 then ICONS.GoldMedal elseif rnk == 2 then ICONS.SilverMedal else ICONS.BronzeMedal
                makeIcon(card, mId, 32, UDim2.new(0, 20, 0.5, 0))
            else
                local rLbl = makeLbl(card, "Rank", UDim2.fromOffset(10, 10), UDim2.fromOffset(52, 34), 18, true, C.Wood)
                rLbl.TextXAlignment = Enum.TextXAlignment.Center
                rLbl.Text = "#" .. tostring(rnk)
            end

            local nLbl = makeLbl(card, "Player", UDim2.fromOffset(66, 12), UDim2.new(1, -196, 0, 30), 17, true, if isSelf then C.GreenDark else C.Wood)
            nLbl.Text = tostring(row.DisplayName or "Farmer") .. (if isSelf then (if isEn then " (You)" else " (คุณ)") else "")
            nLbl.TextTruncate = Enum.TextTruncate.AtEnd
            fitText(nLbl, 13, 18)

            local vLbl = makeLbl(card, "Score", UDim2.new(1, -124, 0, 12), UDim2.fromOffset(112, 30), 17, true, catSpec.Accent)
            vLbl.TextXAlignment = Enum.TextXAlignment.Right
            vLbl.Text = formatNumber(tonumber(row.Score) or 0)
            fitText(vLbl, 13, 18)
        end
    end
end

-- ============================================================
-- MODAL 3: SOCIAL, CO-OP EXPEDITION & WORLD BOSS (2.3 + P6)
-- ============================================================
local socialTab: "Friends" | "Coop" | "Boss" = "Friends"
local coopZoneSel: string = CoopConfig.CoopZones[1].Id
local coopPigSel: { [string]: boolean } = {}
local bossPigSel: { [string]: boolean } = {}

local function startVisiting(targetUserId: number, targetName: string, farmId: number)
    visitingTargetUserId = targetUserId
    visitingTargetName = targetName
    visitingFarmId = farmId
    visitTitle.Text = TF("VisitingBanner", targetName, farmId)
    visitBar.Visible = true
    modal.Visible = false
    activeModal = nil
end

local function openSocial()
    local mySeq = beginModal("Social", T("SocialTitle"))
    local isEn = lang() == "en"

    -- Top Tabs Bar: Friends | Party Raid | World Boss
    local tabBar = Instance.new("Frame")
    tabBar.Name = "SocialTabs"
    tabBar.Size = UDim2.new(1, 0, 0, 56)
    tabBar.BackgroundColor3 = Color3.fromRGB(236, 218, 188)
    tabBar.BorderSizePixel = 0
    tabBar.Parent = modalBody
    corner(tabBar, 14)
    local tPad = Instance.new("UIPadding")
    tPad.PaddingTop = UDim.new(0, 6); tPad.PaddingBottom = UDim.new(0, 6)
    tPad.PaddingLeft = UDim.new(0, 6); tPad.PaddingRight = UDim.new(0, 6)
    tPad.Parent = tabBar
    local tLay = Instance.new("UIListLayout")
    tLay.FillDirection = Enum.FillDirection.Horizontal
    tLay.SortOrder = Enum.SortOrder.LayoutOrder
    tLay.Padding = UDim.new(0, 10)
    tLay.Parent = tabBar

    local tabDefs = {
        { id = "Friends", icon = ICONS.Social, th = "   เยี่ยมฟาร์มเพื่อน", en = "   Visit Friends", col = C.Blue },
        { id = "Coop",    icon = ICONS.CoopHandshake, th = "   ปาร์ตี้สำรวจ",    en = "   Party Raid",    col = C.Green },
        { id = "Boss",    icon = ICONS.Ninja, th = "   บอสประจำโลก",    en = "   World Boss",    col = C.Coral },
    }
    for idx, td in ipairs(tabDefs) do
        local isSel = (socialTab == td.id)
        local tb = makeBtn(tabBar, "Tab_" .. td.id, UDim2.new(1 / 3, -7, 1, 0), if isSel then td.col else C.WoodLight, 15, 1.02)
        tb.LayoutOrder = idx
        attachBtnIcon(tb, td.icon, 20, 8)
        tb.Text = if isEn then td.en else td.th
        fitText(tb, 12, 17)
        tb.Activated:Connect(function()
            if socialTab ~= td.id then
                socialTab = td.id :: any
                openSocial()
            end
        end)
    end

    local tabGap = Instance.new("Frame")
    tabGap.Size = UDim2.new(1, 0, 0, 2)
    tabGap.BackgroundTransparency = 1
    tabGap.Parent = modalBody

    -- ========================================
    -- TAB 2 & 3: CO-OP EXPEDITION / WORLD BOSS
    -- ========================================
    if socialTab == "Coop" or socialTab == "Boss" then
        if not rCoopBoss then return end
        local ok, sok, state = pcall(function() return rCoopBoss:InvokeServer("GetState") end)
        if not isRenderCurrent(mySeq, "Social") then return end
        if not ok or not sok or type(state) ~= "table" then return end

        local pigs = state.Pigs or {}
        if socialTab == "Boss" then
            local boss = state.Boss or {}
            local hp = tonumber(boss.HP) or 0
            local maxHP = math.max(1, tonumber(boss.MaxHP) or 5000)
            local cd = tonumber(boss.AttackCooldown) or 0

            local bCard = makeCard(134, Color3.fromRGB(252, 234, 232))
            stroke(bCard, C.Coral, 2.2)
            makeIcon(bCard, ICONS.Ninja, 26, UDim2.new(0, 12, 0, 21))
            local bTitle = makeLbl(bCard, "BT", UDim2.fromOffset(42, 8), UDim2.new(1, -56, 0, 30), 18, true, C.Coral)
            bTitle.Text = ("%s  •  HP %s / %s"):format(if isEn then (boss.Name or "World Boss") else (boss.NameTH or "บอสโลก"), formatNumber(hp), formatNumber(maxHP))
            fitText(bTitle, 14, 19)

            local hpTrack = Instance.new("Frame")
            hpTrack.Position = UDim2.fromOffset(14, 42)
            hpTrack.Size = UDim2.new(1, -28, 0, 16)
            hpTrack.BackgroundColor3 = Color3.fromRGB(214, 184, 184)
            hpTrack.BorderSizePixel = 0
            hpTrack.Parent = bCard
            corner(hpTrack, 8)
            local hpFill = Instance.new("Frame")
            hpFill.Size = UDim2.new(math.clamp(hp / maxHP, 0, 1), 0, 1, 0)
            hpFill.BackgroundColor3 = C.Coral
            hpFill.BorderSizePixel = 0
            hpFill.Parent = hpTrack
            corner(hpFill, 8)

            local bInfo = makeLbl(bCard, "BI", UDim2.fromOffset(14, 64), UDim2.new(1, -184, 0, 58), 15, true, C.Wood)
            bInfo.Text = (if isEn then "Your Dmg: %s • Boss Reward: +%d Coins & MVP Item • Kills: %d"
                else "ดาเมจของคุณ: %s • รางวัลปราบบอส: +%d เหรียญ + ของแรร์ MVP • ถูกปราบ %d ครั้ง"):format(
                formatNumber(boss.MyDamage or 0), boss.KillBonusCoins or 0, boss.KillCount or 0
            )
            bInfo.TextWrapped = true
            fitText(bInfo, 12, 16)

            local atkBtn = makeBtn(bCard, "AttackBoss", UDim2.fromOffset(158, 46), if hp > 0 and cd == 0 then C.Coral else C.WoodLight, 15)
            atkBtn.Position = UDim2.new(1, -170, 0, 70)
            local respIn = tonumber(boss.RespawnIn) or 0
            local function syncBossBtn(curCd: number, curResp: number)
                if hp <= 0 then
                    atkBtn.Text = if curResp > 0
                        then (if isEn then ("Respawn " .. tostring(curResp) .. "s") else ("เกิดใหม่ " .. tostring(curResp) .. " วิ"))
                        else (if isEn then "Ready! Refresh" else "เกิดใหม่แล้ว! กดรีเฟรช")
                    atkBtn.BackgroundColor3 = if curResp > 0 then C.WoodLight else C.Green
                    atkBtn.Active = (curResp <= 0)
                elseif curCd > 0 then
                    atkBtn.Text = if isEn then ("Cooldown %ds"):format(curCd) else ("รอคูลดาวน์ %d วิ"):format(curCd)
                    atkBtn.BackgroundColor3 = C.WoodLight
                    atkBtn.Active = false
                else
                    atkBtn.Text = if isEn then "Attack Boss!" else "โจมตีบอส!"
                    atkBtn.BackgroundColor3 = C.Coral
                    atkBtn.Active = true
                end
            end
            syncBossBtn(cd, respIn)
            if (hp <= 0 and respIn > 0) or cd > 0 then
                task.spawn(function()
                    local remCd = cd
                    local remResp = respIn
                    while isRenderCurrent(mySeq, "Social") and socialTab == "Boss" and (remCd > 0 or (hp <= 0 and remResp > 0)) do
                        task.wait(1)
                        if not isRenderCurrent(mySeq, "Social") or socialTab ~= "Boss" then break end
                        if remCd > 0 then remCd -= 1 end
                        if hp <= 0 and remResp > 0 then remResp -= 1 end
                        syncBossBtn(remCd, remResp)
                    end
                end)
            end
            fitText(atkBtn, 13, 17)
            atkBtn.Activated:Connect(function()
                if hp <= 0 then
                    if not atkBtn.Active then return end
                    openSocial()
                    return
                end
                if not atkBtn.Active then return end
                local team = {}
                for _, p in ipairs(pigs) do
                    if bossPigSel[p.Id] and p.Eligible then table.insert(team, p.Id) end
                end
                if #team == 0 then
                    for _, p in ipairs(pigs) do
                        if p.Eligible and #team < 3 then table.insert(team, p.Id); bossPigSel[p.Id] = true end
                    end
                end
                if #team == 0 then
                    showToast(T("BattleNeedTeam"), C.Coral)
                    return
                end
                atkBtn.Active = false
                local aOk, aSok, res = pcall(function() return rCoopBoss:InvokeServer("AttackBoss", team) end)
                if aOk and aSok and type(res) == "table" then
                    local msg = if res.Killed
                        then (if isEn then ("BOSS DEFEATED! Dmg %d • +%d Coins + Kill Bonus!"):format(res.Damage, res.HitCoins + (res.KillBonusCoins or 0))
                            else ("ปราบบอสสำเร็จ! ดาเมจ %d • รับ +%d เหรียญ + โบนัส!"):format(res.Damage, res.HitCoins + (res.KillBonusCoins or 0)))
                        else (if isEn then ("Hit Boss for %d dmg%s (+%d Coins)"):format(res.Damage, if res.Crit then " CRIT!" else "", res.HitCoins)
                            else ("ตีบอส %d ดาเมจ%s (+%d เหรียญ)"):format(res.Damage, if res.Crit then " (CRIT!)" else "", res.HitCoins))
                    showToast(msg, if res.Killed then C.Gold else C.Green)
                else
                    showToast(T(tostring(res or "Unavailable")), C.Coral)
                end
                openSocial()
            end)

            -- Team Picker (up to 3 pigs)
            local pHead = makeCard(42, Color3.fromRGB(238, 214, 180))
            local pHeadLbl = makeLbl(pHead, "H", UDim2.fromOffset(12, 6), UDim2.new(1, -24, 0, 30), 16, true)
            pHeadLbl.Text = if isEn then "Select 1–3 Pigs for Raid (auto-picks best if none selected)" else "เลือกทีมหมู 1–3 ตัวลุยบอส (ไม่เลือกจะจัดตัวเก่งให้อัตโนมัติ)"
            fitText(pHeadLbl, 13, 17)
            for i = 1, math.min(6, #pigs) do
                local p = pigs[i]
                local sel = bossPigSel[p.Id] == true
                local row = makeCard(54, if sel then Color3.fromRGB(252, 232, 230) else C.White)
                stroke(row, if sel then C.Coral else C.Parchment, if sel then 2 else 1.2)
                local bRowLbl = makeLbl(row, "N", UDim2.fromOffset(12, 12), UDim2.new(1, -138, 0, 30), 16, true)
                bRowLbl.Text = (if isEn then "%s (%s) • Power %d" else "%s (%s) • พลัง %d"):format(p.Name, if isEn then p.BreedName else p.BreedNameTH, p.Power or 0)
                fitText(bRowLbl, 13, 17)
                local pb = makeBtn(row, "Pick", UDim2.fromOffset(106, 36), if sel then C.Coral elseif p.Eligible then C.Blue else C.WoodLight, 15)
                pb.Position = UDim2.new(1, -118, 0.5, -18)
                pb.Active = p.Eligible
                pb.Text = if not p.Eligible then (p.BlockReason or (if isEn then "Busy" else "ไม่ว่าง")) elseif sel then (if isEn then "✓ Selected" else "✓ เลือกแล้ว") else (if isEn then "Select" else "เลือก")
                fitText(pb, 12, 16)
                pb.Activated:Connect(function()
                    if not p.Eligible then return end
                    if bossPigSel[p.Id] then bossPigSel[p.Id] = nil else
                        local c = 0; for _ in pairs(bossPigSel) do c += 1 end
                        if c < 3 then bossPigSel[p.Id] = true end
                    end
                    openSocial()
                end)
            end

            -- Boss Damage Ranking
            local dHead = makeCard(42, Color3.fromRGB(238, 214, 180))
            local dHeadLbl = makeLbl(dHead, "DH", UDim2.fromOffset(12, 6), UDim2.new(1, -24, 0, 30), 16, true)
            dHeadLbl.Text = if isEn then "Damage Contributors" else "อันดับดาเมจบอส (MVP ได้ไอเทมแรร์!)"
            fitText(dHeadLbl, 13, 17)
            for idx, c in ipairs(boss.TopContributors or {}) do
                local r = makeCard(48, if c.IsSelf then Color3.fromRGB(236, 250, 232) else C.White)
                local cn = makeLbl(r, "N", UDim2.fromOffset(12, 9), UDim2.new(1, -154, 0, 30), 16, true)
                cn.Text = ("#%d  %s"):format(idx, c.DisplayName)
                fitText(cn, 13, 17)
                local dl = makeLbl(r, "D", UDim2.new(1, -144, 0, 9), UDim2.fromOffset(132, 30), 16, true, C.Coral)
                dl.TextXAlignment = Enum.TextXAlignment.Right
                dl.Text = (if isEn then "Dmg " else "ดาเมจ ") .. formatNumber(c.Damage or 0)
                fitText(dl, 13, 17)
            end
            return
        end

        -- TAB 2: PARTY EXPEDITION ROOMS
        local hero = makeCard(124, Color3.fromRGB(230, 248, 237))
        stroke(hero, C.Green, 1.8)
        local zRow = Instance.new("Frame")
        zRow.Position = UDim2.fromOffset(14, 12); zRow.Size = UDim2.new(1, -28, 0, 44); zRow.BackgroundTransparency = 1; zRow.Parent = hero
        local zLay = Instance.new("UIListLayout"); zLay.FillDirection = Enum.FillDirection.Horizontal; zLay.Padding = UDim.new(0, 12); zLay.Parent = zRow
        for _, z in ipairs(CoopConfig.CoopZones) do
            local isZ = (z.Id == coopZoneSel)
            local zb = makeBtn(zRow, "Z_" .. z.Id, UDim2.new(0.5, -6, 1, 0), if isZ then C.Green else C.WoodLight, 15, 1.02)
            attachBtnIcon(zb, if type(z.Icon) == "string" and z.Icon:find("rbxassetid://") then z.Icon else ICONS.CoopHandshake, 20, 10)
            local pwrReq = if z.MinTeamPower > 0 then (if isEn then (" | Pwr " .. z.MinTeamPower) else (" | พลัง " .. z.MinTeamPower .. "+")) else ""
            zb.Text = ("    %s (%d%s)"):format(if isEn then z.Name else z.NameTH, z.BaseCoins, pwrReq)
            fitText(zb, 12, 16)
            zb.Activated:Connect(function() coopZoneSel = z.Id; openSocial() end)
        end
        local createBtn = makeBtn(hero, "CreateCoop", UDim2.new(1, -28, 0, 44), C.Blue, 15, 1.015)
        createBtn.AnchorPoint = Vector2.new(0.5, 0)
        createBtn.Position = UDim2.new(0.5, 0, 0, 68)
        attachBtnIcon(createBtn, ICONS.CoopHandshake, 20, 12)
        createBtn.Text = if isEn then "   Create Party Room (+35% bonus per teammate!)" else "   สร้างห้องปาร์ตี้สำรวจ (+35% รางวัลต่อเพื่อนที่ร่วมทีม!)"
        fitText(createBtn, 13, 17)
        createBtn.Activated:Connect(function()
            local team = {}
            for _, p in ipairs(pigs) do
                if coopPigSel[p.Id] and p.Eligible and #team < CoopConfig.MaxPigsPerPlayer then table.insert(team, p.Id) end
            end
            if #team == 0 then
                for _, p in ipairs(pigs) do
                    if p.Eligible and #team < CoopConfig.MaxPigsPerPlayer then table.insert(team, p.Id); coopPigSel[p.Id] = true end
                end
            end
            if #team == 0 then showToast(T("BattleNeedTeam"), C.Coral) return end
            local cOk, cSok, res = pcall(function() return rCoopBoss:InvokeServer("CreateCoopRoom", coopZoneSel, team) end)
            if cOk and cSok then
                table.clear(coopPigSel)
                showToast(if isEn then "Party Room Created!" else "สร้างห้องปาร์ตี้แล้ว!", C.Green)
                openSocial()
            else
                showToast(T(tostring(res or "Unavailable")), C.Coral)
            end
        end)

        -- Active Party Rooms
        local rooms = state.Rooms or {}
        if #rooms == 0 then
            local emptyR = makeCard(62, C.White)
            stroke(emptyR, C.Parchment, 1.4)
            local emR = makeLbl(emptyR, "ER", UDim2.fromOffset(16, 13), UDim2.new(1, -32, 0, 36), 16, true, C.WoodLight)
            emR.TextXAlignment = Enum.TextXAlignment.Center
            emR.Text = if isEn then "No active party rooms yet — create one above!" else "ยังไม่มีห้องปาร์ตี้ออนไลน์ — กดปุ่ม 'สร้างห้องปาร์ตี้สำรวจ' ด้านบนได้เลย!"
            fitText(emR, 13, 18)
        end
        local runningRoomTimers: { { lbl: TextLabel, rem: number } } = {}
        for _, rm in ipairs(rooms) do
            local rCard = makeCard(104, if rm.IsMember then Color3.fromRGB(234, 250, 238) else C.White)
            stroke(rCard, if rm.IsReadyToClaim then C.Gold elseif rm.IsMember then C.Green else C.Parchment, 1.8)
            local rTitle = makeLbl(rCard, "RT", UDim2.fromOffset(12, 8), UDim2.new(1, -174, 0, 28), 17, true)
            rTitle.Text = (if isEn then "%s  •  Members %d/%d  •  Power %d" else "%s  •  สมาชิก %d/%d  •  พลัง %d"):format(if isEn then rm.ZoneName else rm.ZoneNameTH, rm.MemberCount, rm.MaxMembers, rm.TotalPower)
            fitText(rTitle, 13, 18)

            local stTxt = if rm.Status == "Recruiting" then (if isEn then ("Host: " .. rm.HostName .. " (Recruiting)") else ("หัวหน้าห้อง: " .. rm.HostName .. " (รอเพื่อนเข้าร่วม)"))
                elseif rm.IsReadyToClaim then (if isEn then "✓ Ready to Claim!" else "✓ สำรวจปาร์ตี้เสร็จแล้ว!")
                else (formatClockHMS(rm.Remaining or 0))
            local stLbl = makeLbl(rCard, "RS", UDim2.fromOffset(12, 38), UDim2.new(1, -174, 0, 26), 15, false, C.WoodLight)
            stLbl.Text = stTxt
            fitText(stLbl, 12, 16)
            if rm.Status == "Running" and not rm.IsReadyToClaim and (rm.Remaining or 0) > 0 then
                table.insert(runningRoomTimers, { lbl = stLbl, rem = tonumber(rm.Remaining) or 0 })
            end

            local bonusPct = math.max(0, rm.MemberCount - 1) * 35
            local rbLbl = makeLbl(rCard, "RB", UDim2.fromOffset(12, 68), UDim2.new(1, -174, 0, 26), 14, true, C.GreenDark)
            rbLbl.Text = if isEn then ("Party Bonus: +%d%%"):format(bonusPct) else ("โบนัสทีมปาร์ตี้: +%d%%"):format(bonusPct)
            fitText(rbLbl, 12, 16)

            if rm.Status == "Recruiting" and not rm.IsMember then
                local jBtn = makeBtn(rCard, "Join", UDim2.fromOffset(146, 44), C.Green, 15)
                jBtn.Position = UDim2.new(1, -158, 0.5, -22)
                jBtn.Text = if isEn then "Join Party" else "เข้าร่วมทีม"
                fitText(jBtn, 13, 17)
                jBtn.Activated:Connect(function()
                    local team = {}
                    for _, p in ipairs(pigs) do
                        if coopPigSel[p.Id] and p.Eligible and #team < CoopConfig.MaxPigsPerPlayer then table.insert(team, p.Id) end
                    end
                    if #team == 0 then
                        for _, p in ipairs(pigs) do
                            if p.Eligible and #team < CoopConfig.MaxPigsPerPlayer then table.insert(team, p.Id) end
                        end
                    end
                    if #team == 0 then showToast(T("BattleNeedTeam"), C.Coral) return end
                    local jOk, jSok, jRes = pcall(function() return rCoopBoss:InvokeServer("JoinCoopRoom", rm.Id, team) end)
                    if jOk and jSok then
                        table.clear(coopPigSel)
                        showToast(if isEn then "Joined Party Room!" else "เข้าร่วมทีมปาร์ตี้แล้ว!", C.Green)
                        openSocial()
                    else
                        showToast(T(tostring(jRes or "Unavailable")), C.Coral)
                    end
                end)
            elseif rm.Status == "Recruiting" and rm.IsHost then
                local lBtn = makeBtn(rCard, "Launch", UDim2.fromOffset(146, 44), C.Gold, 15)
                lBtn.Position = UDim2.new(1, -158, 0.5, -22)
                lBtn.Text = if isEn then "Start Now" else "ออกลุยเลย"
                fitText(lBtn, 13, 17)
                lBtn.Activated:Connect(function()
                    local lOk, lSok, lRes = pcall(function() return rCoopBoss:InvokeServer("LaunchCoopRoom", rm.Id) end)
                    if not (lOk and lSok) then
                        showToast(T(tostring(lRes or "Unavailable")), C.Coral)
                    end
                    openSocial()
                end)
            elseif rm.IsReadyToClaim and rm.IsMember and not rm.HasClaimed then
                local cBtn = makeBtn(rCard, "Claim", UDim2.fromOffset(146, 44), C.Green, 15)
                cBtn.Position = UDim2.new(1, -158, 0.5, -22)
                cBtn.Text = if isEn then "Claim!" else "รับรางวัล!"
                fitText(cBtn, 13, 17)
                cBtn.Activated:Connect(function()
                    local clOk, clSok, clRes = pcall(function() return rCoopBoss:InvokeServer("ClaimCoop", rm.Id) end)
                    if clOk and clSok and type(clRes) == "table" then
                        showToast((if isEn then "Party Raid +%d Coins (+%d%%)!" else "รางวัลปาร์ตี้ +%d เหรียญ (+%d%%)!"):format(clRes.Coins or 0, clRes.CoopBonusPct or 0), C.Green)
                    else
                        showToast(T(tostring(clRes or "Unavailable")), C.Coral)
                    end
                    openSocial()
                end)
            elseif rm.Status == "Running" and player:GetAttribute("IsGameAdmin") == true then
                local rushB = makeBtn(rCard, "Rush", UDim2.fromOffset(140, 36), C.Purple, 12)
                rushB.Position = UDim2.new(1, -152, 0.5, -18)
                rushB.Text = "Admin Rush"
                rushB.Activated:Connect(function()
                    local adm = rAdminPanel or (Remotes:FindFirstChild("AdminPanelAction") :: RemoteFunction?)
                    if adm then pcall(function() adm:InvokeServer("RushCoop", player.UserId) end) end
                    openSocial()
                end)
            end
        end
        if #runningRoomTimers > 0 then
            task.spawn(function()
                while isRenderCurrent(mySeq, "Social") and socialTab == "Coop" do
                    task.wait(1)
                    if not isRenderCurrent(mySeq, "Social") or socialTab ~= "Coop" then break end
                    local anyDone = false
                    for _, rt in ipairs(runningRoomTimers) do
                        rt.rem = math.max(0, rt.rem - 1)
                        if rt.rem <= 0 then
                            rt.lbl.Text = if isEn then "✓ Ready to Claim!" else "✓ สำรวจปาร์ตี้เสร็จแล้ว!"
                            anyDone = true
                        else
                            rt.lbl.Text = formatClockHMS(rt.rem)
                        end
                    end
                    if anyDone then
                        openSocial()
                        break
                    end
                end
            end)
        end
        return
    end

    -- ========================================
    -- TAB 1: PEACEFUL FRIEND VISITS & HELP LOG
    -- ========================================
    if not rSocial then return end
    local peaceCard = makeCard(48, Color3.fromRGB(228, 248, 236))
    stroke(peaceCard, C.Green, 1.4)
    makeIcon(peaceCard, ICONS.Shield, 22, UDim2.new(0, 12, 0.5, 0))
    local pLbl = makeLbl(peaceCard, "Peace", UDim2.fromOffset(40, 8), UDim2.new(1, -54, 0, 32), 16, true, C.GreenDark)
    pLbl.Text = if isEn then "Peaceful Mode Active — Farm Stealing & Pranks Disabled" else "โหมดฟาร์มสงบเปิดอยู่ — เยี่ยมช่วยเพื่อนได้อย่างปลอดภัย 100%"
    fitText(pLbl, 13, 18)

    local ok, sok, list = pcall(function() return rSocial:InvokeServer("ListPlayers") end)
    if not isRenderCurrent(mySeq, "Social") then return end
    local others = 0
    if ok and sok and type(list) == "table" then
        for _, p in ipairs(list) do
            if p.IsSelf then continue end
            others += 1
            local row = makeCard(72, C.White)
            stroke(row, C.Parchment, 1.5)
            local sn = makeLbl(row, "N", UDim2.fromOffset(14, 7), UDim2.new(1, -162, 0, 30), 17, true)
            sn.Text = ("%s (Farm %s)"):format(p.DisplayName, tostring(p.FarmId or "?"))
            sn.TextTruncate = Enum.TextTruncate.AtEnd
            fitText(sn, 14, 19)
            local sub = if isEn
                then ("Pigs %d  •  %s  •  Peaceful"):format(p.PigCount or 0, if (p.SickCount or 0) > 0 then ("Sick: " .. p.SickCount) else "✓ Healthy")
                else ("หมู %d ตัว  •  %s  •  โหมดสงบ"):format(p.PigCount or 0, if (p.SickCount or 0) > 0 then ("ป่วย " .. p.SickCount .. " ตัว") else "✓ สุขภาพดี")
            local ss = makeLbl(row, "S", UDim2.fromOffset(14, 38), UDim2.new(1, -162, 0, 26), 15, false, C.WoodLight)
            ss.Text = sub
            fitText(ss, 12, 16)

            local vBtn = makeBtn(row, "Visit", UDim2.fromOffset(132, 42), C.Blue, 15)
            vBtn.Position = UDim2.new(1, -144, 0.5, -21)
            vBtn.Text = T("VisitFarm")
            fitText(vBtn, 13, 17)
            vBtn.Activated:Connect(function()
                local cok, sokV, res = pcall(function() return rSocial:InvokeServer("VisitFarm", p.UserId) end)
                if cok and sokV then
                    startVisiting(p.UserId, p.DisplayName, (res and res.FarmId) or p.FarmId or 0)
                end
            end)
        end
    end
    if others == 0 then
        local empty = makeCard(56, C.White)
        local emLbl = makeLbl(empty, "E", UDim2.fromOffset(14, 10), UDim2.new(1, -28, 0, 36), 16, true, C.WoodLight)
        emLbl.Text = T("NoOtherPlayers")
        fitText(emLbl, 13, 18)
    end

    -- Helpful Visits Log Section (No Steal / Revenge!)
    local logHead = makeCard(48, Color3.fromRGB(228, 246, 232))
    makeIcon(logHead, ICONS.CoopHandshake, 22, UDim2.new(0, 12, 0.5, 0))
    local lhLbl = makeLbl(logHead, "LH", UDim2.fromOffset(40, 8), UDim2.new(1, -54, 0, 32), 16, true, C.GreenDark)
    lhLbl.Text = T("TabRevenge")
    fitText(lhLbl, 14, 18)

    local lok, lsok, logs = pcall(function() return rSocial:InvokeServer("GetHelpLog") end)
    if not isRenderCurrent(mySeq, "Social") then return end
    if lok and lsok and type(logs) == "table" and #logs > 0 then
        for _, entry in ipairs(logs) do
            if entry.Kind == "PrankPoison" or entry.Kind == "PrankSteal" then continue end
            local row = makeCard(58, Color3.fromRGB(234, 250, 238))
            local logIco = if entry.Kind == "HelpCheer" then ICONS.Heart elseif entry.Kind == "HelpCure" then ICONS.Medicine else ICONS.Wheat
            makeIcon(row, logIco, 22, UDim2.new(0, 12, 0.5, 0))
            local dLbl = makeLbl(row, "D", UDim2.fromOffset(42, 9), UDim2.new(1, -54, 0, 40), 16, true, C.GreenDark)
            dLbl.Text = TF("SocialAlertHelped", entry.ActorName)
            fitText(dLbl, 13, 17)
        end
    else
        local empty = makeCard(54, C.White)
        local elLbl = makeLbl(empty, "EL", UDim2.fromOffset(14, 10), UDim2.new(1, -28, 0, 34), 16, true, C.WoodLight)
        elLbl.Text = T("NoLogsYet")
        fitText(elLbl, 13, 18)
    end
end

-- ============================================================
-- MODAL 4: FESTIVAL MYSTERY PIG GACHA (2.3)
-- ============================================================
local function openGacha()
    local mySeq = beginModal("Gacha", T("GachaTitle"))

    local boxes, cost = 0, 350
    if rGacha then
        local ok, sok, st = pcall(function() return rGacha:InvokeServer("Status") end)
        if not isRenderCurrent(mySeq, "Gacha") then return end
        if ok and sok and type(st) == "table" then
            boxes = st.Boxes or 0
            cost = st.Cost or 350
        end
    end

    local hero = makeCard(152, Color3.fromRGB(246, 228, 255))
    stroke(hero, C.Purple, 2)
    makeIcon(hero, ICONS.Ninja, 24, UDim2.new(0, 14, 0, 25))
    local gSub = makeLbl(hero, "Sub", UDim2.fromOffset(42, 10), UDim2.new(1, -58, 0, 30), 18, true, C.Purple)
    gSub.Text = T("GachaSubtitle")
    fitText(gSub, 13, 19)
    local gRates = makeLbl(hero, "Rates", UDim2.fromOffset(16, 44), UDim2.new(1, -32, 0, 36), 15, false, C.Wood)
    gRates.Text = T("GachaRates")
    fitText(gRates, 12, 16)

    local resultLbl = makeLbl(hero, "Res", UDim2.fromOffset(16, 86), UDim2.new(1, -32, 0, 56), 18, true, C.GreenDark)
    resultLbl.Text = ""
    fitText(resultLbl, 13, 19)

    local btnRow = makeCard(66, C.Cream)
    local bCoins = makeBtn(btnRow, "RollCoins", UDim2.new(0.5, -18, 0, 50), C.Purple, 17)
    bCoins.Position = UDim2.fromOffset(12, 8)
    bCoins.Text = T("GachaRoll1")
    fitText(bCoins, 13, 18)

    local bBox = makeBtn(btnRow, "RollBox", UDim2.new(0.5, -18, 0, 50), C.Gold, 17)
    bBox.Position = UDim2.new(0.5, 6, 0, 8)
    bBox.Text = TF("GachaUseBox", boxes)
    fitText(bBox, 13, 18)

    local rolling = false
    local function doRoll(mode: string)
        if rolling or not rGacha then return end
        rolling = true
        local cok, sok, res = pcall(function() return rGacha:InvokeServer(mode) end)
        rolling = false
        if cok and sok and res then
            local bName = if lang() == "en" then res.Name else res.NameTH
            local msg = TF("GachaWon", bName, res.Rarity .. " " .. string.rep("★", res.Stars or 3))
            resultLbl.Text = msg
            resultLbl.TextColor3 = RARITY_COLORS[res.Rarity] or C.GreenDark
            bBox.Text = TF("GachaUseBox", res.Boxes or 0)
            showToast(msg, RARITY_COLORS[res.Rarity] or C.Purple)
        else
            showToast(T(tostring(res or "Insufficient")), C.Coral)
        end
    end

    bCoins.Activated:Connect(function() doRoll("RollCoins") end)
    bBox.Activated:Connect(function() doRoll("RollBox") end)
end

-- ============================================================
-- MODAL 5: ADVENTURE / DUNGEON BATTLE (2.4)
-- ============================================================
local selectedTeam: { [string]: boolean } = {}
local selectedStage: number = 1
local openExpedition: () -> ()
local openAdventure: () -> ()

openAdventure = function()
    local isEn = lang() == "en"
    local mySeq = beginModal("Adventure", if isEn then "Adventure & Expedition" else "ผจญภัย & สำรวจ", "Orange")

    if not rAdventure then return end
    local ok, sok, data = pcall(function() return rAdventure:InvokeServer("GetData") end)
    if not isRenderCurrent(mySeq, "Adventure") then return end
    if not ok or not sok or type(data) ~= "table" then return end

    local dqSnap: any = nil
    if rDailyQuest then
        local qOk, qSok, qRes = pcall(function() return rDailyQuest:InvokeServer("Get") end)
        if not isRenderCurrent(mySeq, "Adventure") then return end
        if qOk and qSok and type(qRes) == "table" then dqSnap = qRes end
    end

    -- Unified 3 Tabs: Adventure | Expedition | Daily Quests
    local advTabWrap = Instance.new("Frame")
    advTabWrap.Name = "AdvUnifiedTabs"
    advTabWrap.Size = UDim2.new(1, 0, 0, 50)
    advTabWrap.BackgroundColor3 = Color3.fromRGB(236, 218, 188)
    advTabWrap.BorderSizePixel = 0
    advTabWrap.Parent = modalBody
    corner(advTabWrap, 12)
    local atPad = Instance.new("UIPadding")
    atPad.PaddingTop = UDim.new(0, 4); atPad.PaddingBottom = UDim.new(0, 4)
    atPad.PaddingLeft = UDim.new(0, 4); atPad.PaddingRight = UDim.new(0, 4)
    atPad.Parent = advTabWrap
    local atLay = Instance.new("UIListLayout")
    atLay.FillDirection = Enum.FillDirection.Horizontal
    atLay.SortOrder = Enum.SortOrder.LayoutOrder
    atLay.Padding = UDim.new(0, 6)
    atLay.Parent = advTabWrap

    for idx, tSpec in ipairs({
        { id = "Adventure", icon = ICONS.Adventure, th = "   ผจญภัย (Adventure)", en = "   Adventure", act = true },
        { id = "Explore",   icon = ICONS.Expedition, th = "   สำรวจ (Expedition)", en = "   Expedition", act = false },
        { id = "Quests",    icon = ICONS.QuestScroll, th = "   ภารกิจรายวัน",       en = "   Daily Quests", act = false },
    }) do
        local tb = makeBtn(advTabWrap, "Tab_" .. tSpec.id, UDim2.new(1 / 3, -4, 1, 0),
            if tSpec.act then Color3.fromRGB(255, 208, 72) else Color3.fromRGB(246, 228, 196), 15)
        tb.LayoutOrder = idx
        tb.TextColor3 = Color3.fromRGB(68, 34, 16)
        do local ts = tb:FindFirstChild("TextOutline") :: UIStroke?; if ts then ts.Color = Color3.new(1, 1, 1); ts.Thickness = 1.4 end end
        attachBtnIcon(tb, tSpec.icon, 20, 6)
        tb.Text = if isEn then tSpec.en else tSpec.th
        fitText(tb, 11, 16)
        tb.Activated:Connect(function()
            if tSpec.id == "Explore" then
                expModalTab = "Explore"
                openExpedition()
            elseif tSpec.id == "Quests" then
                expModalTab = "Quests"
                openExpedition()
            end
        end)
    end

    local pigs = data.Pigs or {}

    -- Clean up stale selectedTeam IDs & auto-pick top 3 if none selected
    local validSet: { [string]: boolean } = {}
    for _, p in ipairs(pigs) do validSet[p.Id] = true end
    local selCount = 0
    for id in pairs(selectedTeam) do
        if not validSet[id] then
            selectedTeam[id] = nil
        else
            selCount += 1
        end
    end
    if selCount == 0 then
        for i = 1, math.min(3, #pigs) do
            selectedTeam[pigs[i].Id] = true
            selCount += 1
        end
    end

    local teamPower = 0
    local teamPigs = {}
    for _, p in ipairs(pigs) do
        if selectedTeam[p.Id] then
            teamPower += p.Power
            table.insert(teamPigs, p)
        end
    end

    -- Split Main Row: Left Scrollable Stage Cards (65%, with < / > buttons + MouseWheel X) | Right Team & Battle Card (35%)
    local splitRow = Instance.new("Frame")
    splitRow.Name = "AdvSplitRow"
    splitRow.Size = UDim2.new(1, 0, 0, 184)
    splitRow.BackgroundTransparency = 1
    splitRow.Parent = modalBody

    local stageShelf = Instance.new("Frame")
    stageShelf.Name = "StageShelf"
    stageShelf.Size = UDim2.new(0.65, -6, 1, 0)
    stageShelf.BackgroundTransparency = 1
    stageShelf.Parent = splitRow

    local scrollLeftBtn = makeBtn(stageShelf, "ScrollLeft", UDim2.fromOffset(26, 62), Color3.fromRGB(238, 178, 74), 16)
    scrollLeftBtn.AnchorPoint = Vector2.new(0, 0.5)
    scrollLeftBtn.Position = UDim2.new(0, 0, 0.5, -4)
    scrollLeftBtn.ZIndex = 7
    scrollLeftBtn.Text = "<"

    local scrollRightBtn = makeBtn(stageShelf, "ScrollRight", UDim2.fromOffset(26, 62), Color3.fromRGB(238, 178, 74), 16)
    scrollRightBtn.AnchorPoint = Vector2.new(1, 0.5)
    scrollRightBtn.Position = UDim2.new(1, 0, 0.5, -4)
    scrollRightBtn.ZIndex = 7
    scrollRightBtn.Text = ">"

    local stageScroll = Instance.new("ScrollingFrame")
    stageScroll.Name = "StageScroll"
    stageScroll.Position = UDim2.fromOffset(32, 0)
    stageScroll.Size = UDim2.new(1, -64, 1, 0)
    stageScroll.BackgroundTransparency = 1
    stageScroll.BorderSizePixel = 0
    stageScroll.ScrollingDirection = Enum.ScrollingDirection.X
    stageScroll.ElasticBehavior = Enum.ElasticBehavior.WhenScrollable
    stageScroll.ScrollBarThickness = 7
    stageScroll.ScrollBarImageColor3 = Color3.fromRGB(168, 120, 68)
    stageScroll.AutomaticCanvasSize = Enum.AutomaticSize.X
    stageScroll.CanvasSize = UDim2.new()
    stageScroll.ClipsDescendants = true
    stageScroll.Parent = stageShelf

    local sgPad = Instance.new("UIPadding")
    sgPad.PaddingLeft = UDim.new(0, 4)
    sgPad.PaddingRight = UDim.new(0, 10)
    sgPad.PaddingBottom = UDim.new(0, 8)
    sgPad.Parent = stageScroll

    local sgLayout = Instance.new("UIListLayout")
    sgLayout.FillDirection = Enum.FillDirection.Horizontal
    sgLayout.SortOrder = Enum.SortOrder.LayoutOrder
    sgLayout.Padding = UDim.new(0, 8)
    sgLayout.Parent = stageScroll

    local function nudgeStages(deltaX: number)
        local maxScrollX = math.max(0, stageScroll.AbsoluteCanvasSize.X - stageScroll.AbsoluteWindowSize.X)
        local targetX = math.clamp(stageScroll.CanvasPosition.X + deltaX, 0, maxScrollX)
        TweenService:Create(stageScroll, TweenInfo.new(0.18, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
            CanvasPosition = Vector2.new(targetX, 0),
        }):Play()
    end
    scrollLeftBtn.Activated:Connect(function() nudgeStages(-164) end)
    scrollRightBtn.Activated:Connect(function() nudgeStages(164) end)
    stageScroll.InputChanged:Connect(function(inp)
        if inp.UserInputType == Enum.UserInputType.MouseWheel then
            local maxScrollX = math.max(0, stageScroll.AbsoluteCanvasSize.X - stageScroll.AbsoluteWindowSize.X)
            local nx = math.clamp(stageScroll.CanvasPosition.X - inp.Position.Z * 96, 0, maxScrollX)
            stageScroll.CanvasPosition = Vector2.new(nx, 0)
        end
    end)

    local biomeColors = {
        { banner = "rbxassetid://131679029984593" },
        { banner = "rbxassetid://102113900638934" },
        { banner = "rbxassetid://80168753223394" },
        { banner = "rbxassetid://128669187957576" },
    }
    for i = 1, #AdventureConfig.Stages do
        local st = AdventureConfig.Stages[i]
        local isSel = selectedStage == i
        local bio = biomeColors[i] or biomeColors[1]

        local card = Instance.new("TextButton")
        card.Name = "StageCard_" .. i
        card.LayoutOrder = i
        card.Size = UDim2.fromOffset(152, 166)
        card.BackgroundColor3 = if isSel then Color3.fromRGB(255, 250, 232) else Color3.fromRGB(252, 244, 226)
        card.Text = ""
        card.AutoButtonColor = false
        card.BorderSizePixel = 0
        card.Parent = stageScroll
        corner(card, 14)
        stroke(card, if isSel then C.Green else Color3.fromRGB(196, 162, 114), if isSel then 3 else 1.6)

        local biomeBanner = Instance.new("Frame")
        biomeBanner.Position = UDim2.fromOffset(6, 6)
        biomeBanner.Size = UDim2.new(1, -12, 0, 66)
        biomeBanner.BackgroundColor3 = Color3.fromRGB(240, 230, 212)
        biomeBanner.BorderSizePixel = 0
        biomeBanner.ClipsDescendants = true
        biomeBanner.Parent = card
        corner(biomeBanner, 10)
        local bioImg = Instance.new("ImageLabel")
        bioImg.Name = "BannerImg"
        bioImg.Size = UDim2.fromScale(1, 1)
        bioImg.BackgroundTransparency = 1
        bioImg.Image = bio.banner
        bioImg.ScaleType = Enum.ScaleType.Crop
        bioImg.ZIndex = 2
        bioImg.Parent = biomeBanner
        corner(bioImg, 10)

        if isSel then
            local chk = Instance.new("TextLabel")
            chk.AnchorPoint = Vector2.new(1, 0)
            chk.Position = UDim2.new(1, -4, 0, 4)
            chk.Size = UDim2.fromOffset(24, 24)
            chk.BackgroundColor3 = C.Green
            chk.TextColor3 = Color3.new(1, 1, 1)
            chk.Font = Enum.Font.FredokaOne
            chk.TextSize = 14
            chk.Text = "✓"
            chk.BorderSizePixel = 0
            chk.ZIndex = 4
            chk.Parent = card
            corner(chk, 12)
        end

        local stN = makeLbl(card, "N", UDim2.fromOffset(6, 70), UDim2.new(1, -12, 0, 40), 15, true, C.Wood)
        stN.TextXAlignment = Enum.TextXAlignment.Center
        stN.Text = T(st.NameKey)
        fitText(stN, 12, 16)

        local stP = makeLbl(card, "P", UDim2.fromOffset(6, 111), UDim2.new(1, -12, 0, 22), 13, true, C.WoodLight)
        stP.TextXAlignment = Enum.TextXAlignment.Center
        stP.Text = TF("EnemyPower", st.EnemyPower)
        fitText(stP, 11, 14)

        local rRow = Instance.new("Frame")
        rRow.Position = UDim2.fromOffset(6, 134)
        rRow.Size = UDim2.new(1, -12, 0, 24)
        rRow.BackgroundTransparency = 1
        rRow.Parent = card
        makeIcon(rRow, ICONS.Coin, 18, UDim2.new(0.5, -24, 0.5, 0), Vector2.new(1, 0.5), 3)
        local stR = makeLbl(rRow, "R", UDim2.new(0.5, -18, 0, 0), UDim2.new(0.5, 18, 1, 0), 15, true, Color3.fromRGB(186, 112, 18))
        stR.TextXAlignment = Enum.TextXAlignment.Left
        stR.Text = ("+%d"):format(st.RewardCoins)
        fitText(stR, 11, 15)

        addHoverBounce(card, card)
        card.Activated:Connect(function()
            selectedStage = i
            openAdventure()
        end)
    end

    -- Right Panel: Team of 3 Slots + Power + Fight Button
    local teamCard = Instance.new("Frame")
    teamCard.Position = UDim2.new(0.65, 4, 0, 0)
    teamCard.Size = UDim2.new(0.35, -4, 1, 0)
    teamCard.BackgroundColor3 = Color3.fromRGB(255, 248, 234)
    teamCard.BorderSizePixel = 0
    teamCard.Parent = splitRow
    corner(teamCard, 16)
    stroke(teamCard, Color3.fromRGB(196, 152, 102), 2.0)

    local teamHdr = makeLbl(teamCard, "TH", UDim2.fromOffset(8, 6), UDim2.new(1, -16, 0, 24), 17, true, C.Wood)
    teamHdr.Font = Enum.Font.FredokaOne
    teamHdr.TextXAlignment = Enum.TextXAlignment.Center
    teamHdr.Text = if isEn then ("Team (%d/3)"):format(selCount) else ("ทีมหมู (%d/3)"):format(selCount)
    fitText(teamHdr, 13, 18)

    local slotsRow = Instance.new("Frame")
    slotsRow.Position = UDim2.fromOffset(8, 32)
    slotsRow.Size = UDim2.new(1, -16, 0, 56)
    slotsRow.BackgroundTransparency = 1
    slotsRow.Parent = teamCard
    for sIdx = 1, 3 do
        local tp = teamPigs[sIdx]
        local slotCircle = Instance.new("Frame")
        slotCircle.AnchorPoint = Vector2.new(0.5, 0.5)
        slotCircle.Position = UDim2.fromScale((sIdx - 0.5) / 3, 0.5)
        slotCircle.Size = UDim2.fromOffset(54, 54)
        slotCircle.BackgroundColor3 = if tp then Color3.new(1, 1, 1) else Color3.fromRGB(238, 224, 198)
        slotCircle.ClipsDescendants = true
        slotCircle.BorderSizePixel = 0
        slotCircle.ZIndex = 3
        slotCircle.Parent = slotsRow
        corner(slotCircle, 27)
        stroke(slotCircle, if tp then (RARITY_COLORS[tp.Rarity] or Color3.fromRGB(196, 102, 136)) else Color3.fromRGB(184, 152, 112), 2.2)
        if tp then
            mountMiniPigPortrait(slotCircle, tp.BreedId, tp.Id)
        else
            local emp = makeLbl(slotCircle, "E", UDim2.fromOffset(0, 0), UDim2.fromScale(1, 1), 18, true, C.WoodLight)
            emp.TextXAlignment = Enum.TextXAlignment.Center
            emp.Text = "+"
        end
    end

    local powerLbl = makeLbl(teamCard, "Pow", UDim2.fromOffset(8, 94), UDim2.new(1, -16, 0, 26), 16, true, C.Wood)
    powerLbl.TextXAlignment = Enum.TextXAlignment.Center
    powerLbl.Text = TF("TeamPower", teamPower)
    fitText(powerLbl, 12, 17)

    local fightBtn = makeBtn(teamCard, "Fight", UDim2.new(1, -18, 0, 46), C.Coral, 17)
    fightBtn.Position = UDim2.new(0, 9, 1, -54)
    attachBtnIcon(fightBtn, ICONS.Adventure, 22, 12)
    fightBtn.Text = "   " .. T("StartBattle")
    fitText(fightBtn, 13, 18)
    fightBtn.Activated:Connect(function()
        local ids = {}
        for id in pairs(selectedTeam) do table.insert(ids, id) end
        if #ids == 0 then
            showToast(T("BattleNeedTeam"), C.Coral)
            return
        end
        local cok, sok2, res = pcall(function() return rAdventure:InvokeServer("Battle", selectedStage, ids) end)
        if cok and sok2 and res then
            if res.Victory then
                local dropStr = ""
                if res.DropName then
                    local dn = if lang() == "en" then res.DropName else (res.DropNameTH or res.DropName)
                    dropStr = (" + %s ×%d"):format(dn, res.DropQty or 1)
                end
                showToast(TF("BattleVictory", res.RewardCoins, dropStr), C.Green)
            else
                showToast(T("BattleDefeat"), C.Coral)
            end
        else
            local err = tostring(res or "Unavailable")
            if string.sub(err, 1, 9) == "Cooldown:" then
                showToast(TF("BattleCooldown", tonumber(string.sub(err, 10)) or 5), C.Wood)
            elseif err == "AdventureDailyLimit" then -- [EconomyBalance 2026-12-13]
                showToast(TF("AdventureDailyLimit", 40), C.Wood)
            else
                showToast(T(err), C.Coral)
            end
        end
    end)

    -- Daily Quest Progress Strip right below Split Row
    local quests = (dqSnap and dqSnap.Quests) or {}
    local firstQ = quests[1]
    if firstQ then
        local qBar = makeCard(52, Color3.fromRGB(255, 248, 232))
        stroke(qBar, Color3.fromRGB(208, 174, 126), 1.8)
        local curP = math.min(tonumber(firstQ.Progress) or 0, tonumber(firstQ.Target) or 1)
        local tgtP = math.max(1, tonumber(firstQ.Target) or 1)
        local qTxt = makeLbl(qBar, "QT", UDim2.fromOffset(12, 0), UDim2.new(0.42, -12, 1, 0), 15, true, C.Wood)
        local qTitle = if isEn then (firstQ.TitleEN or firstQ.Title or "Quest") else (firstQ.TitleTH or firstQ.Title or "ภารกิจ")
        qTxt.Text = ("%s: %d/%d"):format(tostring(qTitle), curP, tgtP)
        fitText(qTxt, 11, 16)

        local qTrack = Instance.new("Frame")
        qTrack.Position = UDim2.new(0.43, 0, 0.5, -8)
        qTrack.Size = UDim2.new(0.36, 0, 0, 16)
        qTrack.BackgroundColor3 = Color3.fromRGB(228, 212, 182)
        qTrack.BorderSizePixel = 0
        qTrack.Parent = qBar
        corner(qTrack, 8)
        local qFill = Instance.new("Frame")
        qFill.Size = UDim2.fromScale(math.clamp(curP / tgtP, 0.04, 1), 1)
        qFill.BackgroundColor3 = Color3.fromRGB(78, 198, 86)
        qFill.BorderSizePixel = 0
        qFill.Parent = qTrack
        corner(qFill, 8)

        local claimable = firstQ.Completed == true and firstQ.Claimed ~= true
        local qBtn = makeBtn(qBar, "QBtn", UDim2.new(0.19, -8, 0, 36), if claimable then Color3.fromRGB(246, 178, 42) else C.Gold, 14)
        qBtn.Position = UDim2.new(0.81, 0, 0.5, -18)
        qBtn.Text = if claimable then (if isEn then "Claim!" else "รับรางวัล!") elseif firstQ.Claimed then (if isEn then "Done" else "รับแล้ว") else (if isEn then "Quests" else "ดูทั้งหมด")
        fitText(qBtn, 11, 15)
        qBtn.Activated:Connect(function()
            if claimable and rDailyQuest then
                local cok, sok2 = pcall(function() return rDailyQuest:InvokeServer("Claim", firstQ.Id) end)
                if cok and sok2 then
                    showToast(if isEn then "Quest reward claimed!" else "รับรางวัลภารกิจสำเร็จ!", C.Green)
                    openAdventure()
                    return
                end
            end
            expModalTab = "Quests"
            openExpedition()
        end)
    end

    -- Pig Team Selector
    local tmHead = makeCard(38, C.Parchment)
    makeIcon(tmHead, ICONS.Pig, 22, UDim2.new(0, 12, 0.5, 0))
    local tmHeadLbl = makeLbl(tmHead, "TH", UDim2.fromOffset(40, 7), UDim2.new(1, -54, 0, 24), 16, true)
    tmHeadLbl.Text = TF("SelectTeam", selCount)
    fitText(tmHeadLbl, 12, 17)

    for _, p in ipairs(pigs) do
        local isIn = selectedTeam[p.Id] == true
        local row = makeCard(62, if isIn then Color3.fromRGB(232, 250, 236) else C.White)
        local rCol = RARITY_COLORS[p.Rarity] or C.Wood
        stroke(row, if isIn then C.Green else C.Parchment, if isIn then 2 else 1)

        local pBox = Instance.new("Frame")
        pBox.Position = UDim2.fromOffset(8, 8)
        pBox.Size = UDim2.fromOffset(46, 46)
        pBox.BackgroundColor3 = Color3.new(1, 1, 1)
        pBox.ClipsDescendants = true
        pBox.BorderSizePixel = 0
        pBox.ZIndex = 3
        pBox.Parent = row
        corner(pBox, 10)
        mountMiniPigPortrait(pBox, p.BreedId, p.Id, rCol)

        local bName = if lang() == "en" then p.BreedName else p.BreedNameTH
        local tmN = makeLbl(row, "N", UDim2.fromOffset(62, 7), UDim2.new(1, -164, 0, 24), 15, true)
        tmN.Text = ("%s (%s) • %s"):format(p.Name, bName, p.Stage)
        tmN.TextTruncate = Enum.TextTruncate.AtEnd
        fitText(tmN, 12, 16)
        local tmP = makeLbl(row, "P", UDim2.fromOffset(62, 32), UDim2.new(1, -164, 0, 22), 14, false, rCol)
        tmP.Text = ("%s  %s  •  Power %d"):format(p.Rarity, string.rep("★", p.Stars or 1), p.Power)
        fitText(tmP, 11, 15)
        local toggle = makeBtn(row, "Tog", UDim2.fromOffset(88, 34), if isIn then C.Green else C.WoodLight, 14)
        toggle.Position = UDim2.new(1, -100, 0.5, -17)
        toggle.Text = if isIn then "✓ IN" else "+ ADD"
        fitText(toggle, 11, 15)
        toggle.Activated:Connect(function()
            if selectedTeam[p.Id] then
                selectedTeam[p.Id] = nil
            else
                local c = 0
                for _ in pairs(selectedTeam) do c += 1 end
                if c < AdventureConfig.MaxTeamSize then
                    selectedTeam[p.Id] = true
                end
            end
            openAdventure()
        end)
    end
end

-- ============================================================
-- MODAL 5B: P1 EXPEDITION (ZONE + 1-3 PIGS + OFFLINE TIMER + LOOT)
-- ============================================================
local expSelectedZone: string = ExpeditionConfig.Zones[1].Id
local expSelectedDuration: string = ExpeditionConfig.Durations[1].Id
local expSelectedTeam: { [string]: boolean } = {}
local expModalTab: "Explore" | "Quests" = "Explore"

local function formatClockHMS(sec: number): string
    local s = math.max(0, math.floor(sec))
    local h = math.floor(s / 3600)
    local m = math.floor((s % 3600) / 60)
    local r = s % 60
    return ("%02d:%02d:%02d"):format(h, m, r)
end

openExpedition = function()
    local isEn = lang() == "en"
    local mySeq = beginModal("Expedition", if isEn then "Adventure & Expedition" else "ผจญภัย & สำรวจ", "Orange")

    local dqSnap: any = nil
    if rDailyQuest then
        local qOk, qSok, qRes = pcall(function() return rDailyQuest:InvokeServer("Get") end)
        if not isRenderCurrent(mySeq, "Expedition") then return end
        if qOk and qSok and type(qRes) == "table" then
            dqSnap = qRes
        end
    end
    local claimableQuests = (dqSnap and tonumber(dqSnap.ClaimableCount)) or 0

    -- Unified 3 Tabs: Adventure | Explore | Daily Quests
    local subTabWrap = Instance.new("Frame")
    subTabWrap.Name = "ExpSubTabs"
    subTabWrap.Size = UDim2.new(1, 0, 0, 50)
    subTabWrap.BackgroundColor3 = Color3.fromRGB(236, 218, 188)
    subTabWrap.BorderSizePixel = 0
    subTabWrap.Parent = modalBody
    corner(subTabWrap, 12)
    local stPad = Instance.new("UIPadding")
    stPad.PaddingTop = UDim.new(0, 4); stPad.PaddingBottom = UDim.new(0, 4)
    stPad.PaddingLeft = UDim.new(0, 4); stPad.PaddingRight = UDim.new(0, 4)
    stPad.Parent = subTabWrap
    local stLay = Instance.new("UIListLayout")
    stLay.FillDirection = Enum.FillDirection.Horizontal
    stLay.SortOrder = Enum.SortOrder.LayoutOrder
    stLay.Padding = UDim.new(0, 6)
    stLay.Parent = subTabWrap

    local tAdvBtn = makeBtn(subTabWrap, "TabAdv", UDim2.new(1 / 3, -4, 1, 0), Color3.fromRGB(246, 228, 196), 15)
    tAdvBtn.LayoutOrder = 1
    tAdvBtn.TextColor3 = Color3.fromRGB(68, 34, 16)
    do local ts = tAdvBtn:FindFirstChild("TextOutline") :: UIStroke?; if ts then ts.Color = Color3.new(1, 1, 1); ts.Thickness = 1.4 end end
    attachBtnIcon(tAdvBtn, ICONS.Adventure, 20, 6)
    tAdvBtn.Text = if isEn then "   Adventure" else "   ผจญภัย (Adventure)"
    fitText(tAdvBtn, 11, 16)
    tAdvBtn.Activated:Connect(function()
        openAdventure()
    end)

    local tExpBtn = makeBtn(subTabWrap, "TabExplore", UDim2.new(1 / 3, -4, 1, 0),
        if expModalTab == "Explore" then Color3.fromRGB(255, 208, 72) else Color3.fromRGB(246, 228, 196), 15)
    tExpBtn.LayoutOrder = 2
    tExpBtn.TextColor3 = Color3.fromRGB(68, 34, 16)
    do local ts = tExpBtn:FindFirstChild("TextOutline") :: UIStroke?; if ts then ts.Color = Color3.new(1, 1, 1); ts.Thickness = 1.4 end end
    attachBtnIcon(tExpBtn, ICONS.Expedition, 20, 6)
    tExpBtn.Text = if isEn then "   Expedition" else "   สำรวจ (Expedition)"
    fitText(tExpBtn, 11, 16)
    tExpBtn.Activated:Connect(function()
        expModalTab = "Explore"
        openExpedition()
    end)

    local tQuestBtn = makeBtn(subTabWrap, "TabQuests", UDim2.new(1 / 3, -4, 1, 0),
        if expModalTab == "Quests" then Color3.fromRGB(255, 208, 72) else Color3.fromRGB(246, 228, 196), 15)
    tQuestBtn.LayoutOrder = 3
    tQuestBtn.TextColor3 = Color3.fromRGB(68, 34, 16)
    do local ts = tQuestBtn:FindFirstChild("TextOutline") :: UIStroke?; if ts then ts.Color = Color3.new(1, 1, 1); ts.Thickness = 1.4 end end
    attachBtnIcon(tQuestBtn, ICONS.QuestScroll, 20, 6)
    local qBase = if isEn then "   Daily Quests" else "   ภารกิจรายวัน"
    tQuestBtn.Text = if claimableQuests > 0 then ("%s (%d)"):format(qBase, claimableQuests) else qBase
    fitText(tQuestBtn, 11, 16)
    tQuestBtn.Activated:Connect(function()
        expModalTab = "Quests"
        openExpedition()
    end)

    if expModalTab == "Quests" then
        local qHead = makeCard(44, Color3.fromRGB(255, 242, 206))
        stroke(qHead, C.Gold, 1.6)
        local qhLbl = makeLbl(qHead, "QH", UDim2.fromOffset(40, 0), UDim2.new(1, -54, 1, 0), 15, true, C.Wood)
        makeIcon(qHead, ICONS.QuestScroll, 22, UDim2.new(0, 12, 0.5, 0))
        qhLbl.Text = if isEn
            then ("Daily Expedition & Factory Quests (%s UTC)"):format(dqSnap and dqSnap.DayKey or "")
            else ("ภารกิจรายวันเชื่อมสำรวจ & โรงงาน (%s)"):format(dqSnap and dqSnap.DayKey or "")
        fitText(qhLbl, 12, 16)

        local quests = (dqSnap and dqSnap.Quests) or {}
        local ItemReg = require(Shared.Config.ItemRegistry)
        for _, q in ipairs(quests) do
            local r = q.Reward or {}
            local rParts = {}
            if r.Coins and r.Coins > 0 then
                table.insert(rParts, ("%d Coins"):format(r.Coins))
            end
            if r.Materials then
                for matId, qty in pairs(r.Materials) do
                    local m = MaterialRegistry[matId]
                    table.insert(rParts, ("%s ×%d"):format(m and (if isEn then m.Name else m.TH) or matId, qty))
                end
            end
            if r.Items then
                for itemId, qty in pairs(r.Items) do
                    local it = ItemReg[itemId]
                    table.insert(rParts, ("%s ×%d"):format(it and (if isEn then it.Name else it.TH) or itemId, qty))
                end
            end

            local bgCol = if q.Claimed then Color3.fromRGB(236, 234, 228) elseif q.CanClaim then Color3.fromRGB(232, 252, 236) else C.White
            local qCard = makeCard(82, bgCol)
            stroke(qCard, if q.CanClaim then C.Green elseif q.Claimed then C.Parchment else C.Gold, if q.CanClaim then 2.4 else 1.4)

            makeIcon(qCard, if type(q.Icon) == "string" and q.Icon:find("rbxassetid://") then q.Icon else ICONS.QuestScroll, 28, UDim2.new(0, 12, 0.5, 0))
            local qTitle = makeLbl(qCard, "QT", UDim2.fromOffset(48, 6), UDim2.new(1, -210, 0, 26), 16, true, C.Wood)
            qTitle.Text = ("%s  (%d / %d)"):format(if isEn then q.Title else q.TitleTH, q.Progress or 0, q.Target or 1)
            fitText(qTitle, 12, 17)

            local qRew = makeLbl(qCard, "QR", UDim2.fromOffset(48, 34), UDim2.new(1, -210, 0, 40), 14, false, C.WoodLight)
            qRew.Text = (if isEn then "Reward: " else "รางวัล: ") .. table.concat(rParts, "  •  ")
            qRew.TextWrapped = true
            fitText(qRew, 11, 15)

            local qBtn = makeBtn(qCard, "QClaim", UDim2.fromOffset(146, 44),
                if q.Claimed then Color3.fromRGB(142, 148, 156) elseif q.CanClaim then C.Green else C.WoodLight, 15)
            qBtn.Position = UDim2.new(1, -158, 0.5, -22)
            qBtn.Text = if q.Claimed then (if isEn then "✓ Claimed" else "✓ รับแล้ว")
                elseif q.CanClaim then (if isEn then "Claim!" else "รับรางวัล!")
                else ("%d / %d"):format(q.Progress or 0, q.Target or 1)
            qBtn.Active = q.CanClaim == true
            fitText(qBtn, 12, 16)

            local qBusy = false
            qBtn.Activated:Connect(function()
                if qBusy or not q.CanClaim or not rDailyQuest then return end
                qBusy = true
                qBtn.Text = "..."
                local cok, ok2, res = pcall(function() return rDailyQuest:InvokeServer("Claim", q.Id) end)
                qBusy = false
                if cok and ok2 then
                    showToast(if isEn then "Daily quest reward claimed!" else "รับรางวัลภารกิจรายวันเรียบร้อย!", C.Green)
                    openExpedition()
                else
                    showToast(T(tostring(res or "Unavailable")), C.Coral)
                    if isRenderCurrent(mySeq, "Expedition") then openExpedition() end
                end
            end)
        end
        return
    end

    if not rExpedition then return end
    local ok, sok, data = pcall(function() return rExpedition:InvokeServer("GetData") end)
    if not isRenderCurrent(mySeq, "Expedition") then return end
    if not ok or not sok or type(data) ~= "table" then return end

    local pigs = data.Pigs or {}
    local activeExps = data.Expeditions or {}
    local serverOffset = (tonumber(data.ServerTime) or os.time()) - os.time()

    -- Keep only currently eligible pigs in expSelectedTeam
    local eligibleSet: { [string]: boolean } = {}
    for _, p in ipairs(pigs) do
        if p.Eligible then
            eligibleSet[p.Id] = true
        end
    end
    local selCount = 0
    for pid in pairs(expSelectedTeam) do
        if not eligibleSet[pid] then
            expSelectedTeam[pid] = nil
        else
            selCount += 1
        end
    end

    local liveOps = data.LiveOps or {}
    local weeklyZone, weeklyLeft = liveOps.WeeklyZone, tonumber(liveOps.WeeklyRemaining) or 0
    if not weeklyZone then
        weeklyZone, weeklyLeft = LiveOpsConfig.GetCurrentWeeklyZone()
    end
    local activeEvent = liveOps.Event or LiveOpsConfig.GetCurrentEvent()

    local selZone = ExpeditionConfig.ZonesById[expSelectedZone]
        or (if weeklyZone and weeklyZone.Id == expSelectedZone then weeklyZone else nil)
        or ExpeditionConfig.Zones[1]
    local selDur = ExpeditionConfig.DurationsById[expSelectedDuration] or ExpeditionConfig.Durations[1]

    local teamCombatPower = 0
    local teamAGI = 0
    local teamLUK = 0
    for _, p in ipairs(pigs) do
        if expSelectedTeam[p.Id] then
            teamCombatPower += tonumber(p.CombatPower) or 10
            local st = p.Stats or {}
            teamAGI += math.max(0, tonumber(st.AGI) or 0)
            teamLUK += math.max(0, tonumber(st.LUK) or 0)
        end
    end
    local agiRed = math.min(0.45, teamAGI * 0.003)
    local lukBoostPct = math.round(math.min(1.50, teamLUK * 0.015) * 100)
    local agiRedPct = math.round(agiRed * 100)
    local effectiveSec = math.max(60, math.floor(selDur.Seconds * (1 - agiRed)))
    local minPower = selZone.MinCombatPower or 0
    local meetsPower = teamCombatPower >= minPower

    -- 0. Active Festival Event Banner (P7 Live Ops)
    if activeEvent then
        local evCard = makeCard(52, activeEvent.Accent:Lerp(Color3.new(1, 1, 1), 0.85))
        stroke(evCard, activeEvent.Accent, 1.8)
        local evIcon = if type(activeEvent.Icon) == "string" and activeEvent.Icon:find("rbxassetid://") then activeEvent.Icon else ICONS.Sparkles
        makeIcon(evCard, evIcon, 28, UDim2.new(0, 10, 0.5, 0))
        local evLbl = makeLbl(evCard, "EvLbl", UDim2.fromOffset(44, 4), UDim2.new(1, -56, 0, 22), 15, true, C.Wood)
        evLbl.Text = if isEn then activeEvent.Name else activeEvent.NameTH
        fitText(evLbl, 12, 16)
        local evSub = makeLbl(evCard, "EvSub", UDim2.fromOffset(44, 26), UDim2.new(1, -56, 0, 22), 13, true, activeEvent.Accent)
        evSub.Text = if isEn then activeEvent.DescEN else activeEvent.DescTH
        fitText(evSub, 11, 14)
    end

    -- 1. Top Dispatch Summary Bar
    local topCard = makeCard(96, if selCount > 0 and not meetsPower then Color3.fromRGB(255, 232, 228) else Color3.fromRGB(224, 248, 238))
    stroke(topCard, if selCount > 0 and not meetsPower then C.Coral else Color3.fromRGB(42, 168, 128), 2.2)
    local subLbl = makeLbl(topCard, "Sub", UDim2.fromOffset(14, 8), UDim2.new(1, -200, 0, 28), 14, true, if selCount > 0 and not meetsPower then C.Coral else C.Wood)
    subLbl.Text = if isEn
        then ("Power %d/%d  •  AGI -%d%% time  •  LUK +%d%% rare"):format(teamCombatPower, minPower, agiRedPct, lukBoostPct)
        else ("พลังทีม %d/%d  •  AGI ลดเวลา -%d%%  •  LUK ดรอปแรร์ +%d%%"):format(teamCombatPower, minPower, agiRedPct, lukBoostPct)
    fitText(subLbl, 11, 15)

    local infoLbl = makeLbl(topCard, "Info", UDim2.fromOffset(14, 40), UDim2.new(1, -200, 0, 44), 16, true, Color3.fromRGB(22, 118, 88))
    local zLabel = if isEn then selZone.Name else selZone.NameTH
    local feeStr = if (selZone.EntryCoins or 0) > 0 then ("  •  -%d Coins"):format(selZone.EntryCoins) else ""
    infoLbl.Text = ("%s  •  %s%s  •  %d/%d"):format(zLabel, formatClockHMS(effectiveSec), feeStr, selCount, ExpeditionConfig.MaxTeamSize)
    fitText(infoLbl, 12, 17)

    local sendBtn = makeBtn(topCard, "SendExp", UDim2.fromOffset(172, 52), if selCount > 0 and not meetsPower then C.Coral else Color3.fromRGB(38, 164, 118), 17)
    sendBtn.Position = UDim2.new(1, -184, 0.5, -26)
    attachBtnIcon(sendBtn, ICONS.Expedition, 22, 10)
    sendBtn.Text = if selCount > 0 and not meetsPower
        then (if isEn then "   Low Power" else "   พลังทีมไม่พอ")
        elseif isEn then "   Dispatch!" else "   ส่งออกสำรวจ"
    fitText(sendBtn, 12, 17)

    local dispatching = false
    sendBtn.Activated:Connect(function()
        if dispatching then return end
        local ids = {}
        for pid in pairs(expSelectedTeam) do
            table.insert(ids, pid)
        end
        if #ids == 0 then
            showToast(if isEn then "Select 1-3 eligible pigs first!" else "กรุณาเลือกหมูที่พร้อม 1-3 ตัวก่อน!", C.Coral)
            return
        end
        dispatching = true
        sendBtn.Text = "..."
        local cok, ok2, res = pcall(function()
            return rExpedition:InvokeServer("Start", selZone.Id, selDur.Id, ids)
        end)
        dispatching = false
        if cok and ok2 then
            table.clear(expSelectedTeam)
            showToast(if isEn
                then ("Dispatched %d pig(s) to %s!"):format(#ids, selZone.Name)
                else ("ส่งหมู %d ตัวไป %s แล้ว!"):format(#ids, selZone.NameTH), C.Green)
            openExpedition()
        else
            local err = tostring(res or "Unavailable")
            local errMsg = if err == "NotAdult" then (if isEn then "Pig must be Adult!" else "หมูต้องโตเต็มวัยเท่านั้น!")
                elseif err == "Hungry" then (if isEn then "Feed hungry pigs first!" else "หมูกำลังหิว กรุณาให้อาหารก่อน!")
                elseif err == "Sick" then (if isEn then "Cure sick pigs first!" else "หมูกำลังป่วย กรุณารักษาก่อน!")
                elseif err == "LowPower" then (if isEn then ("Team Combat Power too low! Need %d+ (STR+VIT)"):format(minPower) else ("พลังทีม (STR+VIT) ไม่พอ! โซนนี้ต้องการ %d+"):format(minPower))
                elseif err == "MaxExpeditions" then (if isEn then "Max active expeditions reached!" else "ส่งสำรวจพร้อมกันเต็มจำนวนแล้ว!")
                else T(err)
            showToast(errMsg, C.Coral)
            if isRenderCurrent(mySeq, "Expedition") then
                openExpedition()
            end
        end
    end)

    -- 2. Active & Completed Expeditions (with live countdown!)
    if #activeExps > 0 then
        local actHead = makeCard(38, Color3.fromRGB(218, 242, 232))
        makeIcon(actHead, ICONS.Expedition, 22, UDim2.new(0, 12, 0.5, 0))
        local ahLbl = makeLbl(actHead, "AH", UDim2.fromOffset(40, 7), UDim2.new(1, -54, 0, 24), 16, true, C.Wood)
        ahLbl.Text = if isEn then ("Active Expeditions (%d)"):format(#activeExps) else ("ขบวนสำรวจของคุณ (%d)"):format(#activeExps)
        fitText(ahLbl, 12, 17)

        local timerEntries: { { endsAt: number, lbl: TextLabel, btn: TextButton } } = {}
        for _, exp in ipairs(activeExps) do
            local zName = if isEn then exp.ZoneName else exp.ZoneNameTH
            local expRow = makeCard(68, if exp.IsReady then Color3.fromRGB(232, 252, 236) else C.White)
            stroke(expRow, if exp.IsReady then C.Green else Color3.fromRGB(168, 204, 192), if exp.IsReady then 2.4 else 1.6)

            local isAdmin = player:GetAttribute("IsGameAdmin") == true
            local zIcoId = if type(exp.ZoneIcon) == "string" and exp.ZoneIcon:find("rbxassetid://") then exp.ZoneIcon else ICONS.Expedition
            makeIcon(expRow, zIcoId, 26, UDim2.new(0, 12, 0.5, 0))
            local eTitle = makeLbl(expRow, "ET", UDim2.fromOffset(44, 6), UDim2.new(1, if isAdmin and not exp.IsReady then -286 else -204, 0, 26), 16, true, C.Wood)
            eTitle.Text = ("%s  •  %s"):format(zName, table.concat(exp.PigNames or {}, ", "))
            eTitle.TextTruncate = Enum.TextTruncate.AtEnd
            fitText(eTitle, 12, 17)

            local eTime = makeLbl(expRow, "TM", UDim2.fromOffset(44, 34), UDim2.new(1, if isAdmin and not exp.IsReady then -286 else -204, 0, 26), 15, true, if exp.IsReady then C.GreenDark else C.Blue)
            fitText(eTime, 12, 16)

            local claimBtn = makeBtn(expRow, "Claim", UDim2.fromOffset(152, 42), if exp.IsReady then C.Green else C.WoodLight, 15)
            claimBtn.Position = UDim2.new(1, -164, 0.5, -21)
            fitText(claimBtn, 12, 16)

            if isAdmin and not exp.IsReady then
                local rushBtn = makeBtn(expRow, "AdminRush", UDim2.fromOffset(74, 42), Color3.fromRGB(232, 136, 36), 14)
                rushBtn.Position = UDim2.new(1, -244, 0.5, -21)
                rushBtn.Text = "Rush"
                fitText(rushBtn, 11, 15)
                local rushing = false
                rushBtn.Activated:Connect(function()
                    if rushing then return end
                    local admRem = rAdminPanel or (Remotes:FindFirstChild("AdminPanelAction") :: RemoteFunction?)
                    if not admRem then return end
                    rushing = true
                    rushBtn.Text = "..."
                    local cok, ok2, res = pcall(function()
                        return admRem:InvokeServer("RushExpeditions", player.UserId, exp.Id)
                    end)
                    rushing = false
                    if cok and ok2 then
                        showToast(if isEn then "Admin rushed expedition!" else "เร่งเวลาสำรวจเสร็จสิ้นแล้ว!", C.Gold)
                        openExpedition()
                    else
                        showToast(T(tostring(res or "Unavailable")), C.Coral)
                        if isRenderCurrent(mySeq, "Expedition") then openExpedition() end
                    end
                end)
            end

            local function syncRow(rem: number)
                if rem <= 0 then
                    eTime.Text = if isEn then "✓ Returned! Ready to claim rewards!" else "✓ กลับมาแล้ว! กดรับรางวัลได้เลย"
                    eTime.TextColor3 = C.GreenDark
                    claimBtn.BackgroundColor3 = C.Green
                    claimBtn.Text = if isEn then "Claim Loot" else "รับรางวัล!"
                    claimBtn.Active = true
                else
                    eTime.Text = (if isEn then "Returning in: " else "เหลือเวลา: ") .. formatClockHMS(rem)
                    eTime.TextColor3 = C.Blue
                    claimBtn.BackgroundColor3 = Color3.fromRGB(132, 140, 156)
                    claimBtn.Text = if isEn then "Exploring..." else "กำลังสำรวจ"
                    claimBtn.Active = false
                end
            end

            syncRow(math.max(0, (tonumber(exp.EndsAt) or os.time()) - (os.time() + serverOffset)))
            table.insert(timerEntries, { endsAt = tonumber(exp.EndsAt) or os.time(), lbl = eTime, btn = claimBtn })

            local claiming = false
            claimBtn.Activated:Connect(function()
                if claiming or not claimBtn.Active then return end
                claiming = true
                claimBtn.Text = "..."
                local cok, ok2, res = pcall(function() return rExpedition:InvokeServer("Claim", exp.Id) end)
                claiming = false
                if cok and ok2 and type(res) == "table" then
                    local parts = {}
                    for _, mat in ipairs(res.Materials or {}) do
                        table.insert(parts, ("%s ×%d"):format(if isEn then mat.Name else mat.TH, mat.Qty or 1))
                    end
                    local lootTxt = if #parts > 0 then (" + " .. table.concat(parts, ", ")) else ""
                    showToast((if isEn
                        then ("Claimed +%d Coins%s!"):format(res.Coins or 0, lootTxt)
                        else ("รับรางวัล +%d เหรียญ%s!"):format(res.Coins or 0, lootTxt)), C.Green)
                    openExpedition()
                else
                    showToast(T(tostring(res or "NotReady")), C.Coral)
                    if isRenderCurrent(mySeq, "Expedition") then
                        openExpedition()
                    end
                end
            end)
        end

        task.spawn(function()
            while isRenderCurrent(mySeq, "Expedition") do
                local nowServer = os.time() + serverOffset
                for _, entry in ipairs(timerEntries) do
                    local rem = math.max(0, entry.endsAt - nowServer)
                    if rem <= 0 then
                        entry.lbl.Text = if isEn then "✓ Returned! Ready to claim rewards!" else "✓ กลับมาแล้ว! กดรับรางวัลได้เลย"
                        entry.lbl.TextColor3 = C.GreenDark
                        entry.btn.BackgroundColor3 = C.Green
                        entry.btn.Text = if isEn then "Claim Loot" else "รับรางวัล!"
                        entry.btn.Active = true
                    else
                        entry.lbl.Text = (if isEn then "Returning in: " else "เหลือเวลา: ") .. formatClockHMS(rem)
                    end
                end
                task.wait(1)
            end
        end)
    end

    -- 3. Zone Selector (ทุ่งหญ้า / ป่าเห็ด / ถ้ำ + โซนหมุนเวียนประจำสัปดาห์ P7)
    local zHead = makeCard(38, C.Parchment)
    makeIcon(zHead, ICONS.Expedition, 22, UDim2.new(0, 12, 0.5, 0))
    local zHeadLbl = makeLbl(zHead, "ZH", UDim2.fromOffset(40, 7), UDim2.new(1, -54, 0, 24), 16, true, C.Wood)
    zHeadLbl.Text = if isEn then "1. Select Expedition Zone" else "1. เลือกโซนสำรวจ"
    fitText(zHeadLbl, 12, 17)

    local zonesToShow = {}
    for _, z in ipairs(ExpeditionConfig.Zones) do
        table.insert(zonesToShow, z)
    end
    if weeklyZone then
        table.insert(zonesToShow, weeklyZone)
    end

    for _, zone in ipairs(zonesToShow) do
        local isSel = (expSelectedZone == zone.Id)
        local dropItems = {}
        local totalW = 0
        for _, d in ipairs(zone.Drops) do totalW += d.Weight end
        for _, d in ipairs(zone.Drops) do
            local mat = MaterialRegistry[d.MaterialId]
            local pct = if totalW > 0 then math.round((d.Weight / totalW) * 100) else 0
            if mat then
                table.insert(dropItems, ("%s (%d%%)"):format(if isEn then mat.Name else mat.TH, pct))
            end
        end

        local zCard = makeCard(if zone.IsWeekly then 86 else 78, if isSel then zone.Accent:Lerp(Color3.new(1, 1, 1), 0.84) else C.White)
        stroke(zCard, if isSel then zone.Accent else C.Parchment, if isSel or zone.IsWeekly then 2.4 else 1.5)

        local zIconId = if type(zone.Icon) == "string" and zone.Icon:find("rbxassetid://") then zone.Icon else ICONS.HerbLeaf
        makeIcon(zCard, zIconId, 34, UDim2.new(0, 12, 0.5, 0))

        local zTitle = makeLbl(zCard, "ZT", UDim2.fromOffset(54, 6), UDim2.new(1, -166, 0, 26), 16, true, C.Wood)
        local reqTxt = if (zone.MinCombatPower or 0) > 0
            then (if isEn then ("Min %d (Rec %d)"):format(zone.MinCombatPower, zone.RecommendedPower) else ("ขั้นต่ำ %d (แนะนำ %d)"):format(zone.MinCombatPower, zone.RecommendedPower))
            else (if isEn then ("Open (Rec %d)"):format(zone.RecommendedPower) else ("เริ่มต้น (แนะนำ %d)"):format(zone.RecommendedPower))
        local feeTag = if (zone.EntryCoins or 0) > 0 then (" • Fee %d"):format(zone.EntryCoins) else ""
        local wTag = if zone.IsWeekly then (if isEn then (" [WEEKLY • " .. math.max(1, math.ceil(weeklyLeft / 86400)) .. "d]") else (" [ประจำสัปดาห์ • " .. math.max(1, math.ceil(weeklyLeft / 86400)) .. " วัน]")) else ""
        zTitle.Text = ("%s%s  •  %s%s  •  +%d Coins"):format(if isEn then zone.Name else zone.NameTH, wTag, reqTxt, feeTag, zone.BaseCoins)
        fitText(zTitle, 12, 17)

        local zDrop = makeLbl(zCard, "ZD", UDim2.fromOffset(54, 34), UDim2.new(1, -166, 0, 38), 14, false, C.WoodLight)
        zDrop.Text = (if isEn then "Drops: " else "ดรอป: ") .. table.concat(dropItems, " • ")
        zDrop.TextWrapped = true
        fitText(zDrop, 11, 15)

        local pickZ = makeBtn(zCard, "PickZ", UDim2.fromOffset(96, 38), if isSel then zone.Accent else C.WoodLight, 15)
        pickZ.Position = UDim2.new(1, -108, 0.5, -19)
        pickZ.Text = if isSel then "✓" else (if isEn then "Select" else "เลือก")
        fitText(pickZ, 12, 16)
        pickZ.Activated:Connect(function()
            expSelectedZone = zone.Id
            openExpedition()
        end)
    end

    -- 4. Duration Selector (5 นาที - 8 ชม.)
    local dHead = makeCard(38, C.Parchment)
    makeIcon(dHead, ICONS.Daily, 22, UDim2.new(0, 12, 0.5, 0))
    local dHeadLbl = makeLbl(dHead, "DH", UDim2.fromOffset(40, 7), UDim2.new(1, -54, 0, 24), 16, true, C.Wood)
    dHeadLbl.Text = if isEn then "2. Select Duration (5m - 8h)" else "2. เลือกระยะเวลา (5 นาที – 8 ชม.)"
    fitText(dHeadLbl, 12, 17)

    local durWrap = makeCard(56, C.Cream)
    local dPad = Instance.new("UIPadding")
    dPad.PaddingTop = UDim.new(0, 6)
    dPad.PaddingBottom = UDim.new(0, 6)
    dPad.PaddingLeft = UDim.new(0, 6)
    dPad.PaddingRight = UDim.new(0, 6)
    dPad.Parent = durWrap
    local dLayout = Instance.new("UIListLayout")
    dLayout.FillDirection = Enum.FillDirection.Horizontal
    dLayout.SortOrder = Enum.SortOrder.LayoutOrder
    dLayout.Padding = UDim.new(0, 6)
    dLayout.Parent = durWrap

    for idx, dur in ipairs(ExpeditionConfig.Durations) do
        local isSel = (expSelectedDuration == dur.Id)
        local db = makeBtn(durWrap, "Dur_" .. dur.Id, UDim2.new(0.25, -5, 1, 0),
            if isSel then Color3.fromRGB(38, 158, 118) else C.WoodLight, 15)
        db.LayoutOrder = idx
        db.Text = ("%s (×%.1f)"):format(if isEn then dur.Label else dur.LabelTH, dur.RewardMult)
        fitText(db, 11, 16)
        db.Activated:Connect(function()
            expSelectedDuration = dur.Id
            openExpedition()
        end)
    end

    -- 5. Pig Selector (1-3 Eligible Adult Healthy Pigs)
    local pHead = makeCard(38, C.Parchment)
    makeIcon(pHead, ICONS.Pig, 22, UDim2.new(0, 12, 0.5, 0))
    local pHeadLbl = makeLbl(pHead, "PH", UDim2.fromOffset(40, 7), UDim2.new(1, -54, 0, 24), 16, true, C.Wood)
    pHeadLbl.Text = if isEn then ("3. Select Pigs (%d / %d)"):format(selCount, ExpeditionConfig.MaxTeamSize)
        else ("3. เลือกหมูออกสำรวจ (%d / %d ตัว)"):format(selCount, ExpeditionConfig.MaxTeamSize)
    fitText(pHeadLbl, 12, 17)

    for _, p in ipairs(pigs) do
        local isIn = expSelectedTeam[p.Id] == true
        local rowBg = if isIn then Color3.fromRGB(224, 248, 232) elseif p.Eligible then C.White else Color3.fromRGB(242, 236, 224)
        local row = makeCard(62, rowBg)
        local rCol = RARITY_COLORS[p.Rarity] or C.Wood
        stroke(row, if isIn then C.Green elseif p.Eligible then C.Parchment else Color3.fromRGB(210, 196, 174), if isIn then 2.2 else 1.3)

        local epBox = Instance.new("Frame")
        epBox.Position = UDim2.fromOffset(8, 8)
        epBox.Size = UDim2.fromOffset(46, 46)
        epBox.BackgroundColor3 = Color3.new(1, 1, 1)
        epBox.ClipsDescendants = true
        epBox.BorderSizePixel = 0
        epBox.ZIndex = 3
        epBox.Parent = row
        corner(epBox, 10)
        mountMiniPigPortrait(epBox, p.BreedId, p.Id, rCol)

        local bName = if isEn then p.BreedName else p.BreedNameTH
        local pTitle = makeLbl(row, "N", UDim2.fromOffset(62, 7), UDim2.new(1, -166, 0, 24), 15, true, C.Wood)
        pTitle.Text = ("%s (%s)  •  %s  •  Pwr %d"):format(p.Name, bName, p.Stage, p.Power or 10)
        pTitle.TextTruncate = Enum.TextTruncate.AtEnd
        fitText(pTitle, 12, 16)

        local pSub = makeLbl(row, "S", UDim2.fromOffset(62, 32), UDim2.new(1, -166, 0, 22), 14, false, if p.Eligible then rCol else C.Coral)
        if p.Eligible then
            local st = p.Stats or {}
            pSub.Text = ("%s ★%d  •  STR %d | VIT %d | LUK %d | AGI %d"):format(p.Rarity, p.Potential or 1, st.STR or 0, st.VIT or 0, st.LUK or 0, st.AGI or 0)
        else
            local br = p.BlockReason
            local reasonText = if br == "NotAdult" then (if isEn then "Requires Adult stage" else "ต้องโตเต็มวัย (Adult) ก่อน")
                elseif br == "Hungry" then (if isEn then "Pig is hungry! Feed first" else "หมูกำลังหิว! ให้อาหารก่อน")
                elseif br == "Sick" then (if isEn then "Pig is sick! Cure first" else "หมูกำลังป่วย! รักษาก่อน")
                elseif br == "OnExpedition" then (if isEn then "Currently on expedition" else "กำลังออกสำรวจอยู่")
                elseif br == "InStorage" then (if isEn then "Stored in warehouse" else "อยู่ในคลังเก็บหมู")
                elseif br == "BreedReserved" then (if isEn then "Pregnant / breeding" else "กำลังตั้งท้อง")
                else T(tostring(br or "Unavailable"))
            pSub.Text = "[!] " .. reasonText
        end
        fitText(pSub, 11, 15)

        local tog = makeBtn(row, "Tog", UDim2.fromOffset(92, 36),
            if isIn then C.Green elseif p.Eligible then C.WoodLight else Color3.fromRGB(168, 162, 152), 14)
        tog.Position = UDim2.new(1, -104, 0.5, -18)
        tog.Text = if isIn then "✓ IN" elseif p.Eligible then "+ ADD" else "---"
        tog.Active = p.Eligible == true
        fitText(tog, 11, 15)
        tog.Activated:Connect(function()
            if not p.Eligible then return end
            if expSelectedTeam[p.Id] then
                expSelectedTeam[p.Id] = nil
            else
                local c = 0
                for _ in pairs(expSelectedTeam) do c += 1 end
                if c < ExpeditionConfig.MaxTeamSize then
                    expSelectedTeam[p.Id] = true
                else
                    showToast(if isEn then "Team full (max 3 pigs)" else "เลือกได้สูงสุด 3 ตัวต่อขบวน", C.Gold)
                    return
                end
            end
            openExpedition()
        end)
    end
end

-- ============================================================
-- 2.5 MY PIGS & PIG STORAGE MODAL (Farm Roster + Frozen Storage!)
-- ============================================================
local myPigsTab: "Farm" | "Storage" = "Farm"

local function polishSmallBtn(btn: TextButton)
    btn.Font = Enum.Font.GothamBold
    btn.TextStrokeTransparency = 1
    for _, ch in ipairs(btn:GetChildren()) do
        if ch:IsA("UIStroke") and ch.ApplyStrokeMode == Enum.ApplyStrokeMode.Contextual then
            ch:Destroy()
        end
    end
end

local function openMyPigs(requestedTab: ("Farm" | "Storage")?)
    if requestedTab == "Farm" or requestedTab == "Storage" then
        myPigsTab = requestedTab
    end
    local isEn = lang() == "en"
    local cap = tonumber(player:GetAttribute("FarmCapacity")) or 10
    local owned: { Model } = {}
    for _, m in ipairs(CollectionService:GetTagged(PigTag)) do
        if m:IsA("Model") and m:GetAttribute("OwnerUserId") == player.UserId and m.PrimaryPart then
            table.insert(owned, m)
        end
    end
    table.sort(owned, function(a, b)
        local wa = tonumber(a:GetAttribute("CurrentWeight")) or 0
        local wb = tonumber(b:GetAttribute("CurrentWeight")) or 0
        return wa > wb
    end)

    local cachedStoredCount = tonumber(player:GetAttribute("StoredPigCount")) or 0
    local mySeq = beginModal("MyPigs", if isEn
        then ("My Pigs (%d / %d)"):format(#owned, cap)
        else ("น้องหมูของฉัน (%d / %d ตัว)"):format(#owned, cap))

    local storageData: any = nil
    if rStorage then
        local ok, sok, res = pcall(function() return rStorage:InvokeServer("List") end)
        if not isRenderCurrent(mySeq, "MyPigs") then return end
        if ok and sok and type(res) == "table" then
            storageData = res
        end
    end
    local storedList: { any } = if storageData and type(storageData.Stored) == "table" then storageData.Stored else {}
    local storedCount = if storageData then (tonumber(storageData.StoredCount) or #storedList) else cachedStoredCount
    local availableSlots = if storageData then (tonumber(storageData.Available) or math.max(0, cap - #owned)) else math.max(0, cap - #owned)

    -- Segmented 2-Tab Switcher (In Farm / Pig Storage)
    local tabWrap = Instance.new("Frame")
    tabWrap.Name = "MyPigsTabs"
    tabWrap.LayoutOrder = 1
    tabWrap.Size = UDim2.new(1, 0, 0, 52)
    tabWrap.BackgroundColor3 = Color3.fromRGB(236, 218, 188)
    tabWrap.BorderSizePixel = 0
    tabWrap.Parent = modalBody
    corner(tabWrap, 14)
    stroke(tabWrap, Color3.fromRGB(192, 152, 102), 1.8)

    local tabPad = Instance.new("UIPadding")
    tabPad.PaddingTop = UDim.new(0, 4)
    tabPad.PaddingBottom = UDim.new(0, 4)
    tabPad.PaddingLeft = UDim.new(0, 4)
    tabPad.PaddingRight = UDim.new(0, 4)
    tabPad.Parent = tabWrap

    local tabLayout = Instance.new("UIListLayout")
    tabLayout.FillDirection = Enum.FillDirection.Horizontal
    tabLayout.SortOrder = Enum.SortOrder.LayoutOrder
    tabLayout.Padding = UDim.new(0, 6)
    tabLayout.Parent = tabWrap

    local isStorageTab = (myPigsTab == "Storage")
    local tabFarmBtn = makeBtn(tabWrap, "TabFarm", UDim2.new(0.5, -3, 1, 0),
        if not isStorageTab then Color3.fromRGB(218, 128, 22) else Color3.fromRGB(122, 86, 58), 18)
    tabFarmBtn.LayoutOrder = 1
    attachBtnIcon(tabFarmBtn, ICONS.MyFarm, 22, 12)
    tabFarmBtn.Text = if isEn then ("   In Farm (%d/%d)"):format(#owned, cap) else ("   ในฟาร์ม (%d/%d)"):format(#owned, cap)
    polishSmallBtn(tabFarmBtn)
    tabFarmBtn.Font = Enum.Font.FredokaOne
    fitText(tabFarmBtn, 14, 19)
    tabFarmBtn.Activated:Connect(function()
        if myPigsTab ~= "Farm" then openMyPigs("Farm") end
    end)

    local tabStoreBtn = makeBtn(tabWrap, "TabStorage", UDim2.new(0.5, -3, 1, 0),
        if isStorageTab then Color3.fromRGB(58, 134, 198) else Color3.fromRGB(122, 86, 58), 18)
    tabStoreBtn.LayoutOrder = 2
    attachBtnIcon(tabStoreBtn, ICONS.Bag, 22, 12)
    tabStoreBtn.Text = if isEn then ("   Pig Storage (%d)"):format(storedCount) else ("   คลังเก็บหมู (%d)"):format(storedCount)
    polishSmallBtn(tabStoreBtn)
    tabStoreBtn.Font = Enum.Font.FredokaOne
    fitText(tabStoreBtn, 14, 19)
    tabStoreBtn.Activated:Connect(function()
        if myPigsTab ~= "Storage" then openMyPigs("Storage") end
    end)

    local GrowthConfig = require(Shared.Config.PigGrowthConfig)
    local stageText = {
        Baby = if isEn then "Baby" else "ลูกหมู",
        Juvenile = if isEn then "Juvenile" else "หมูรุ่น",
        Adult = if isEn then "Adult" else "โตเต็มวัย",
    }
    local function formatEta(st: string, prog: number, juvSec: number, adultSec: number, rate: number?): string
        if st == "Adult" or prog >= 1 then
            return if isEn then "Fully Grown ✓" else "โตเต็มวัยแล้ว ✓"
        end
        if rate == 0 then
            return if isEn then "Paused (0%)" else "หยุดโต (0%)"
        end
        local effRate = if type(rate) == "number" and rate > 0 then rate else 1
        local function fmtDur(sec: number): string
            local totalMins = math.max(1, math.ceil(sec / 60))
            local hrs = math.floor(totalMins / 60)
            local mins = totalMins % 60
            if hrs > 0 then
                return if isEn then ("%dh %dm"):format(hrs, mins) else ("%d ชม. %d นาที"):format(hrs, mins)
            end
            return if isEn then ("%dm"):format(totalMins) else ("%d นาที"):format(totalMins)
        end
        local elapsedSec = prog * adultSec
        local remAdult = math.max(1, (adultSec - elapsedSec) / effRate)
        if st == "Baby" and elapsedSec < juvSec then
            local remJuv = math.max(1, (juvSec - elapsedSec) / effRate)
            return if isEn
                then ("Juv %s • Adult %s"):format(fmtDur(remJuv), fmtDur(remAdult))
                else ("วัยรุ่น %s • โตเต็มวัย %s"):format(fmtDur(remJuv), fmtDur(remAdult))
        end
        return if isEn
            then ("Adult in %s"):format(fmtDur(remAdult))
            else ("โตเต็มวัยในอีก %s"):format(fmtDur(remAdult))
    end

    local function addPigCardTitle(card: Frame, pName: string, gender: string, breedName: string, stars: number)
        local isMale = gender == "Male"
        local isNone = gender == "None"
        if not isNone then
            local sexBadge = Instance.new("Frame")
            sexBadge.Name = "SexBadge"
            sexBadge.Position = UDim2.fromOffset(122, 9)
            sexBadge.Size = UDim2.fromOffset(32, 30)
            sexBadge.BackgroundColor3 = if isMale then Color3.fromRGB(48, 146, 232) else Color3.fromRGB(234, 76, 142)
            sexBadge.BorderSizePixel = 0
            sexBadge.ZIndex = 4
            sexBadge.Parent = card
            corner(sexBadge, 9)
            stroke(sexBadge, if isMale then Color3.fromRGB(26, 98, 174) else Color3.fromRGB(168, 36, 92), 1.8)

            local sexLbl = Instance.new("TextLabel")
            sexLbl.Name = "Symbol"
            sexLbl.Size = UDim2.fromScale(1, 1)
            sexLbl.BackgroundTransparency = 1
            sexLbl.Font = Enum.Font.FredokaOne
            sexLbl.TextSize = 18
            sexLbl.TextColor3 = Color3.new(1, 1, 1)
            sexLbl.Text = if isMale then "♂" else "♀"
            sexLbl.ZIndex = 5
            sexLbl.Parent = sexBadge
        end

        local titleX = if isNone then 122 else 160
        local titleWOff = if isNone then -300 else -338
        local titleLine = makeLbl(card, "Title", UDim2.fromOffset(titleX, 10), UDim2.new(1, titleWOff, 0, 28), 21, true, C.Wood)
        titleLine.Font = Enum.Font.FredokaOne
        titleLine.Text = ("%s  •  %s  (%s)"):format(pName, breedName, string.rep("★", stars))
        fitText(titleLine, 15, 21)
    end

    if isStorageTab then
        -- Top Storage Summary & Freeze Notice
        local topBox = Instance.new("Frame")
        topBox.LayoutOrder = 2
        topBox.Size = UDim2.new(1, 0, 0, 68)
        topBox.BackgroundColor3 = Color3.fromRGB(238, 248, 255)
        topBox.Parent = modalBody
        corner(topBox, 12)
        stroke(topBox, Color3.fromRGB(88, 152, 212), 1.8)
        local sumLbl = makeLbl(topBox, "Sum", UDim2.fromOffset(14, 6), UDim2.new(1, -196, 1, -12), 16, true, Color3.fromRGB(36, 74, 114))
        sumLbl.Text = if isEn
            then ("All timers & needs (growth, pregnancy, hunger) are frozen while stored!\nFree farm slots: %d"):format(availableSlots)
            else ("หมูในคลังจะหยุดเวลาและสถานะทั้งหมด (โต, ตั้งท้อง, หิว/น้ำ/ป่วย) จนกว่าจะนำออก\nช่องว่างในฟาร์ม: %d ตัว"):format(availableSlots)
        fitText(sumLbl, 12, 16)

        local upBtn = makeBtn(topBox, "GoUpgrade", UDim2.fromOffset(166, 44), Color3.fromRGB(218, 128, 22), 17)
        upBtn.Position = UDim2.new(1, -178, 0.5, -22)
        upBtn.Text = if isEn then "Expand Barn" else "ขยายคอกหมู"
        polishSmallBtn(upBtn)
        upBtn.Font = Enum.Font.FredokaOne
        fitText(upBtn, 13, 17)
        upBtn.Activated:Connect(function()
            openUpgradeModal("Upgrade")
        end)

        if #storedList == 0 then
            local emptyCard = makeCard(80, C.White)
            emptyCard.LayoutOrder = 3
            stroke(emptyCard, C.Parchment, 1.8)
            local empty = makeLbl(emptyCard, "Empty", UDim2.fromOffset(18, 8), UDim2.new(1, -36, 1, -16), 17, true, C.WoodLight)
            empty.TextXAlignment = Enum.TextXAlignment.Center
            empty.Text = if isEn
                then "Pig Storage is empty! You can store pigs from the 'In Farm' tab to pause their timers and free up space."
                else "ยังไม่มีน้องหมูในคลังเก็บหมู สามารถกด 'เก็บเข้าคลัง' ที่แท็บ 'ในฟาร์ม' เพื่อหยุดเวลาและเพิ่มที่ว่างได้เลย!"
            fitText(empty, 13, 17)
            return
        end

        local previewFolder = Shared:FindFirstChild("PigPreviews")
        for idx, sp in ipairs(storedList) do
            local breedId = tostring(sp.BreedId or "P001")
            local breed = BreedRegistry.ById[breedId]
            local rarity = tostring(sp.Rarity or (breed and breed.Rarity) or "Common")
            local stars = tonumber(sp.Stars) or (breed and breed.Stars) or 1
            local rCol = RARITY_COLORS[rarity] or C.WoodLight

            local pName = tostring(sp.Name or "Pig")
            local breedName = if breed then (if isEn then breed.DisplayName else breed.DisplayNameTH) else breedId
            local gender = tostring(sp.Gender or "Female")
            local stage = tostring(sp.Stage or "Baby")
            local weight = tonumber(sp.CurrentWeight) or 0
            local progress = math.clamp(tonumber(sp.Progress) or 0, 0, 1)
            local rarityDurations = GrowthConfig.ForRarity(rarity)
            local adultSec = tonumber(sp.AdultSeconds) or rarityDurations.AdultSeconds
            local juvSec = tonumber(sp.JuvenileSeconds) or rarityDurations.JuvenileSeconds
            local etaStr = formatEta(stage, progress, juvSec, adultSec)

            local isPreg = sp.IsPregnant == true
            local pregRem = tonumber(sp.PregnancyRemaining) or 0
            local isSick = sp.IsSick == true or sp.IsPoisoned == true
            local needsSlots = tonumber(sp.NeedsSlots) or 1
            local canWithdraw = availableSlots >= needsSlots

            local card = Instance.new("Frame")
            card.Name = "StoredPigCard_" .. idx
            card.LayoutOrder = 2 + idx
            card.Size = UDim2.new(1, 0, 0, 128)
            card.BackgroundColor3 = if isSick then Color3.fromRGB(238, 252, 226) else Color3.fromRGB(246, 251, 255)
            card.Parent = modalBody
            corner(card, 14)
            stroke(card, if isSick then Color3.fromRGB(82, 186, 62) else Color3.fromRGB(98, 162, 218), 2.2)

            local icoBg = Instance.new("Frame")
            icoBg.Position = UDim2.fromOffset(12, 16)
            icoBg.Size = UDim2.fromOffset(96, 96)
            icoBg.BackgroundColor3 = Color3.new(1, 1, 1)
            icoBg.ClipsDescendants = true
            icoBg.Parent = card
            corner(icoBg, 14)
            stroke(icoBg, rCol, 2.2)
            local icoGrad = Instance.new("UIGradient")
            icoGrad.Rotation = 90
            icoGrad.Color = ColorSequence.new({
                ColorSequenceKeypoint.new(0, Color3.fromRGB(112, 210, 255)),
                ColorSequenceKeypoint.new(0.55, Color3.fromRGB(190, 242, 214)),
                ColorSequenceKeypoint.new(1, Color3.fromRGB(118, 200, 108)),
            })
            icoGrad.Parent = icoBg

            local previewSource = previewFolder and previewFolder:FindFirstChild(breedId)
            local mounted = false
            if previewSource and previewSource:IsA("Model") then
                local vp = Instance.new("ViewportFrame")
                vp.Size = UDim2.fromScale(1, 1)
                vp.BackgroundTransparency = 1
                vp.Parent = icoBg
                mounted = PigPortrait3D.Mount(vp, previewSource, {
                    ShowPedestal = false,
                    InitialAngle = -0.52,
                    Pitch = 0.22,
                    FOV = 32,
                    FillFactor = 1.92,
                }) ~= nil
            end
            if not mounted then
                local ico = Instance.new("ImageLabel")
                ico.AnchorPoint = Vector2.new(0.5, 0.5)
                ico.Position = UDim2.fromScale(0.5, 0.5)
                ico.Size = UDim2.fromOffset(58, 58)
                ico.BackgroundTransparency = 1
                ico.Image = ICONS.Pig
                ico.ScaleType = Enum.ScaleType.Fit
                ico.Parent = icoBg
            end

            if isPreg then
                local pregCorner = Instance.new("Frame")
                pregCorner.Position = UDim2.fromOffset(76, 4)
                pregCorner.Size = UDim2.fromOffset(40, 40)
                pregCorner.BackgroundColor3 = Color3.fromRGB(255, 226, 240)
                pregCorner.ZIndex = 8
                pregCorner.Parent = card
                corner(pregCorner, 20)
                stroke(pregCorner, Color3.fromRGB(206, 56, 122), 2.0)
                local pIco = Instance.new("ImageLabel")
                pIco.AnchorPoint = Vector2.new(0.5, 0.5)
                pIco.Position = UDim2.fromScale(0.5, 0.5)
                pIco.Size = UDim2.fromOffset(36, 36)
                pIco.BackgroundTransparency = 1
                pIco.Image = ICONS.PregnantPig
                pIco.ScaleType = Enum.ScaleType.Fit
                pIco.ZIndex = 9
                pIco.Parent = pregCorner
            end

            local pregBadge = ""
            if isPreg then
                local pm, ps = math.floor(pregRem / 60), math.floor(pregRem % 60)
                pregBadge = if isEn then ("  •  Pregnant %02d:%02d"):format(pm, ps) else ("  •  ตั้งท้อง %02d:%02d"):format(pm, ps)
            end

            addPigCardTitle(card, pName, gender, breedName, stars)

            local metaLine = makeLbl(card, "Meta", UDim2.fromOffset(122, 40), UDim2.new(1, -300, 0, 24), 16, true, Color3.fromRGB(54, 108, 168))
            local sickWarn = if isSick then (if isEn then "  [SICK]" else "  [ป่วย]") else ""
            metaLine.Text = ("%s  •  %s  •  %.1f kg  •  %s%s%s"):format(
                if isEn then "Paused" else "หยุดเวลา",
                stageText[stage] or stage,
                weight,
                etaStr,
                pregBadge,
                sickWarn
            )
            fitText(metaLine, 12, 16)

            local gTrack = Instance.new("Frame")
            gTrack.Position = UDim2.fromOffset(122, 68)
            gTrack.Size = UDim2.new(1, -304, 0, 13)
            gTrack.BackgroundColor3 = Color3.fromRGB(220, 232, 246)
            gTrack.BorderSizePixel = 0
            gTrack.Parent = card
            corner(gTrack, 6)
            local gFill = Instance.new("Frame")
            gFill.Size = UDim2.fromScale(math.clamp(progress, 0.03, 1), 1)
            gFill.BackgroundColor3 = Color3.fromRGB(82, 152, 214)
            gFill.BorderSizePixel = 0
            gFill.Parent = gTrack
            corner(gFill, 6)

            local statsLine = makeLbl(card, "Stats", UDim2.fromOffset(122, 86), UDim2.new(1, -300, 0, 28), 16, true, C.Wood)
            statsLine.Text = if isEn
                then ("Food %d%%   Water %d%%   Clean %d%%   HP %d%%   Grow %d%%"):format(sp.Hunger or 100, sp.Thirst or 100, sp.Cleanliness or 100, sp.Health or 100, math.floor(progress * 100))
                else ("อิ่ม %d%%  น้ำ %d%%  สะอาด %d%%  เลือด %d%%  โต %d%%"):format(sp.Hunger or 100, sp.Thirst or 100, sp.Cleanliness or 100, sp.Health or 100, math.floor(progress * 100))
            fitText(statsLine, 12, 16)

            local outBtn = makeBtn(card, "Withdraw", UDim2.fromOffset(156, 50),
                if canWithdraw then Color3.fromRGB(46, 158, 86) else Color3.fromRGB(162, 146, 130), 18)
            outBtn.Position = UDim2.new(1, -168, 0.5, -25)
            outBtn.Text = if isEn then "Take Out" else "นำเข้าฟาร์ม"
            polishSmallBtn(outBtn)
            outBtn.Font = Enum.Font.FredokaOne
            fitText(outBtn, 14, 18)

            local busyWithdraw = false
            outBtn.Activated:Connect(function()
                if busyWithdraw or not rStorage then return end
                busyWithdraw = true
                outBtn.Text = "..."
                local cok, sok2, res2 = pcall(function() return rStorage:InvokeServer("Withdraw", sp.Id) end)
                busyWithdraw = false
                if cok and sok2 then
                    showToast(if isEn
                        then ("%s returned to your farm! Timers resumed."):format(pName)
                        else ("นำ %s กลับเข้าฟาร์มแล้ว (เวลาเดินต่อ)"):format(pName), C.Green)
                    openMyPigs("Storage")
                else
                    showToast(T(tostring(res2 or "Unavailable")), C.Coral)
                    if isRenderCurrent(mySeq, "MyPigs") then
                        openMyPigs("Storage")
                    end
                end
            end)
        end
        return
    end

    -- Top summary bar + Quick Upgrade Capacity button (In Farm tab)
    local topBox = Instance.new("Frame")
    topBox.LayoutOrder = 2
    topBox.Size = UDim2.new(1, 0, 0, 62)
    topBox.BackgroundColor3 = C.Parchment
    topBox.Parent = modalBody
    corner(topBox, 12)
    stroke(topBox, C.WoodLight, 1.5)
    local sumLbl = makeLbl(topBox, "Sum", UDim2.fromOffset(14, 6), UDim2.new(1, -196, 1, -12), 17, true, C.Wood)
    sumLbl.Text = if isEn
        then ("In Farm: %d / %d  •  Store pigs to freeze all timers & free space"):format(#owned, cap)
        else ("หมูในฟาร์ม: %d / %d ตัว  •  เก็บเข้าคลังเพื่อหยุดเวลาได้"):format(#owned, cap)
    fitText(sumLbl, 13, 17)
    local upBtn = makeBtn(topBox, "GoUpgrade", UDim2.fromOffset(166, 44), Color3.fromRGB(218, 128, 22), 17)
    upBtn.Position = UDim2.new(1, -178, 0.5, -22)
    upBtn.Text = if isEn then "Expand Barn" else "ขยายคอกหมู"
    polishSmallBtn(upBtn)
    upBtn.Font = Enum.Font.FredokaOne
    fitText(upBtn, 13, 17)
    upBtn.Activated:Connect(function()
        openUpgradeModal("Upgrade")
    end)

    if #owned == 0 then
        local emptyCard = makeCard(80, C.White)
        emptyCard.LayoutOrder = 3
        stroke(emptyCard, C.Parchment, 1.8)
        local empty = makeLbl(emptyCard, "Empty", UDim2.fromOffset(18, 8), UDim2.new(1, -36, 1, -16), 17, true, C.WoodLight)
        empty.TextXAlignment = Enum.TextXAlignment.Center
        empty.Text = if isEn
            then (if storedCount > 0 then "No pigs in your farm right now! Check the 'Pig Storage' tab to bring one out." else "You don't have any pigs yet! Visit Lily's Shop to adopt one.")
            else (if storedCount > 0 then "ตอนนี้ไม่มีหมูอยู่ในฟาร์ม กดแท็บ 'คลังเก็บหมู' เพื่อนำน้องหมูออกมาได้นะ!" else "ยังไม่มีน้องหมูในฟาร์มเลย! แวะไปซื้อที่ร้านลิลี่ได้เลย")
        fitText(empty, 13, 17)
        return
    end

    for idx, pigModel in ipairs(owned) do
        local pigId = tostring(pigModel:GetAttribute("PigId") or "")
        local breedId = tostring(pigModel:GetAttribute("BreedId") or "P001")
        local breed = BreedRegistry.ById[breedId]
        local rarity = (breed and breed.Rarity) or "Common"
        local stars = (breed and breed.Stars) or 1
        local rCol = RARITY_COLORS[rarity] or C.WoodLight

        local pName = tostring(pigModel:GetAttribute("PigDisplayName") or pigModel.Name)
        local breedName = if breed then (if isEn then breed.DisplayName else breed.DisplayNameTH) else breedId
        local sex = tostring(pigModel:GetAttribute("Sex") or "Female")
        local stage = tostring(pigModel:GetAttribute("GrowthStage") or "Baby")
        local weight = tonumber(pigModel:GetAttribute("CurrentWeight")) or 0
        local hunger = tonumber(pigModel:GetAttribute("Fullness")) or 100
        local thirst = tonumber(pigModel:GetAttribute("Hydration")) or 100
        local clean = tonumber(pigModel:GetAttribute("Cleanliness")) or 100
        local health = tonumber(pigModel:GetAttribute("Health")) or 100
        local isSick = pigModel:GetAttribute("IsSick") == true or pigModel:GetAttribute("IsPoisoned") == true

        local card = Instance.new("Frame")
        card.Name = "PigCard_" .. idx
        card.LayoutOrder = 2 + idx
        card.Size = UDim2.new(1, 0, 0, 128)
        card.BackgroundColor3 = if isSick then Color3.fromRGB(238, 252, 226) else C.White
        card.Parent = modalBody
        corner(card, 14)
        stroke(card, if isSick then Color3.fromRGB(82, 186, 62) else rCol, 2.2)

        -- Left Live 3D Pig Portrait Box (renders the actual 3D pig model!)
        local icoBg = Instance.new("Frame")
        icoBg.Position = UDim2.fromOffset(12, 16)
        icoBg.Size = UDim2.fromOffset(96, 96)
        icoBg.BackgroundColor3 = Color3.new(1, 1, 1)
        icoBg.ClipsDescendants = true
        icoBg.Parent = card
        corner(icoBg, 14)
        stroke(icoBg, rCol, 2.2)
        local icoGrad = Instance.new("UIGradient")
        icoGrad.Rotation = 90
        icoGrad.Color = ColorSequence.new({
            ColorSequenceKeypoint.new(0, Color3.fromRGB(112, 210, 255)),
            ColorSequenceKeypoint.new(0.55, Color3.fromRGB(190, 242, 214)),
            ColorSequenceKeypoint.new(1, Color3.fromRGB(118, 200, 108)),
        })
        icoGrad.Parent = icoBg

        local cardVp = Instance.new("ViewportFrame")
        cardVp.Size = UDim2.fromScale(1, 1)
        cardVp.BackgroundTransparency = 1
        cardVp.Parent = icoBg
        local mountedCard = PigPortrait3D.Mount(cardVp, pigModel, {
            ShowPedestal = false,
            InitialAngle = -0.52,
            Pitch = 0.22,
            FOV = 32,
            FillFactor = 1.92,
        })
        if not mountedCard then
            local ico = Instance.new("ImageLabel")
            ico.AnchorPoint = Vector2.new(0.5, 0.5)
            ico.Position = UDim2.fromScale(0.5, 0.5)
            ico.Size = UDim2.fromOffset(58, 58)
            ico.BackgroundTransparency = 1
            ico.Image = ICONS.Pig
            ico.ScaleType = Enum.ScaleType.Fit
            ico.Parent = icoBg
        end

        local progress = math.clamp(tonumber(pigModel:GetAttribute("GrowthProgress")) or 0, 0, 1)
        local rarityDurations = GrowthConfig.ForRarity(breed and breed.Rarity or "Common")
        local adultSec = tonumber(pigModel:GetAttribute("GrowthDurationAdult")) or rarityDurations.AdultSeconds
        local juvSec = tonumber(pigModel:GetAttribute("GrowthDurationJuvenile")) or rarityDurations.JuvenileSeconds
        local growthRate = tonumber(pigModel:GetAttribute("GrowthRate"))
        local etaStr = formatEta(stage, progress, juvSec, adultSec, growthRate)

        local isPreg = pigModel:GetAttribute("IsPregnant") == true
        local pregRem = tonumber(pigModel:GetAttribute("PregnancyRemaining")) or 0
        local pregBadge = ""
        if isPreg then
            local pm, ps = math.floor(pregRem / 60), math.floor(pregRem % 60)
            pregBadge = if isEn then ("  •  Pregnant %02d:%02d"):format(pm, ps) else ("  •  ตั้งท้อง %02d:%02d"):format(pm, ps)
            local pregCorner = Instance.new("Frame")
            pregCorner.Position = UDim2.fromOffset(76, 4)
            pregCorner.Size = UDim2.fromOffset(40, 40)
            pregCorner.BackgroundColor3 = Color3.fromRGB(255, 226, 240)
            pregCorner.ZIndex = 8
            pregCorner.Parent = card
            corner(pregCorner, 20)
            stroke(pregCorner, Color3.fromRGB(206, 56, 122), 2.2)
            local pIco = Instance.new("ImageLabel")
            pIco.AnchorPoint = Vector2.new(0.5, 0.5)
            pIco.Position = UDim2.fromScale(0.5, 0.5)
            pIco.Size = UDim2.fromOffset(36, 36)
            pIco.BackgroundTransparency = 1
            pIco.Image = ICONS.PregnantPig
            pIco.ScaleType = Enum.ScaleType.Fit
            pIco.ZIndex = 9
            pIco.Parent = pregCorner
        end

        addPigCardTitle(card, pName, sex, breedName, stars)

        local metaLine = makeLbl(card, "Meta", UDim2.fromOffset(122, 40), UDim2.new(1, -300, 0, 24), 16, true, if isPreg then Color3.fromRGB(196, 48, 118) else rCol:Lerp(C.Wood, 0.25))
        local sickWarn = if isSick then (if isEn then "  [SICK!]" else "  [ป่วย!]") else ""
        metaLine.Text = ("%s  •  %.1f kg  •  %s%s%s"):format(stageText[stage] or stage, weight, etaStr, pregBadge, sickWarn)
        fitText(metaLine, 12, 16)

        local gTrack = Instance.new("Frame")
        gTrack.Position = UDim2.fromOffset(122, 68)
        gTrack.Size = UDim2.new(1, -304, 0, 13)
        gTrack.BackgroundColor3 = C.Parchment
        gTrack.BorderSizePixel = 0
        gTrack.Parent = card
        corner(gTrack, 6)
        local gFill = Instance.new("Frame")
        gFill.Size = UDim2.fromScale(math.clamp(progress, 0.03, 1), 1)
        gFill.BackgroundColor3 = Color3.fromRGB(64, 168, 96)
        gFill.BorderSizePixel = 0
        gFill.Parent = gTrack
        corner(gFill, 6)

        local statsLine = makeLbl(card, "Stats", UDim2.fromOffset(122, 86), UDim2.new(1, -300, 0, 28), 15, true, C.Wood)
        local speedPct = math.round((growthRate or 1) * 100)
        local speedSuffix = if stage ~= "Adult" and progress < 1
            then (if speedPct > 150
                then (if isEn
                    then ("  •  Speed %d%% (Care max 150%% × VIP 1.5x)"):format(speedPct)
                    else ("  •  โตไว %d%% (ดูแลดีสูงสุด 150%% × VIP 1.5x)"):format(speedPct))
                else (if isEn
                    then ("  •  Speed %d%% (Great care max 150%% • VIP ×1.5)"):format(speedPct)
                    else ("  •  โตไว %d%% (เลี้ยงดีๆ โตไวสุด 150%% • VIP ×1.5)"):format(speedPct)))
            else ""
        statsLine.Text = (if isEn
            then ("Food %d%%  Water %d%%  Clean %d%%  HP %d%%  Grow %d%%"):format(hunger, thirst, clean, health, math.floor(progress * 100))
            else ("อิ่ม %d%%  น้ำ %d%%  สะอาด %d%%  เลือด %d%%  โต %d%%"):format(hunger, thirst, clean, health, math.floor(progress * 100))) .. speedSuffix
        fitText(statsLine, 10, 15)

        -- Right Buttons: Top row (Info + Go), Bottom row (Store into Storage)
        local infoBtn = makeBtn(card, "Info", UDim2.fromOffset(75, 42), Color3.fromRGB(48, 138, 214), 16)
        infoBtn.Position = UDim2.new(1, -168, 0, 14)
        infoBtn.Text = if isEn then "Info" else "ข้อมูล"
        polishSmallBtn(infoBtn)
        infoBtn.Font = Enum.Font.FredokaOne
        fitText(infoBtn, 12, 16)
        infoBtn.Activated:Connect(function()
            if PigInspectController.Open(pigModel, { AllowRemote = true }) then
                closeModal()
            else
                showToast(T("Unavailable"), C.Coral)
            end
        end)

        local goBtn = makeBtn(card, "Locate", UDim2.fromOffset(75, 42), Color3.fromRGB(46, 158, 86), 16)
        goBtn.Position = UDim2.new(1, -87, 0, 14)
        goBtn.Text = if isEn then "Go" else "ไปหา"
        polishSmallBtn(goBtn)
        goBtn.Font = Enum.Font.FredokaOne
        fitText(goBtn, 12, 16)
        goBtn.Activated:Connect(function()
            local char = player.Character
            if char and char.PrimaryPart and pigModel.Parent and pigModel.PrimaryPart then
                local targetPos = pigModel.PrimaryPart.Position
                char:PivotTo(CFrame.lookAt(targetPos + Vector3.new(0, 3, -5.5), targetPos))
                closeModal()
            end
        end)

        local storeBtn = makeBtn(card, "Store", UDim2.fromOffset(156, 46), Color3.fromRGB(204, 120, 38), 17)
        storeBtn.Position = UDim2.new(1, -168, 0, 66)
        storeBtn.Text = if isEn then "Store Pig" else "เก็บเข้าคลัง"
        polishSmallBtn(storeBtn)
        storeBtn.Font = Enum.Font.FredokaOne
        fitText(storeBtn, 13, 17)

        local busyStore = false
        storeBtn.Activated:Connect(function()
            if busyStore or not rStorage or pigId == "" then return end
            busyStore = true
            storeBtn.Text = "..."
            local cok, sok2, res2 = pcall(function() return rStorage:InvokeServer("Store", pigId) end)
            busyStore = false
            if cok and sok2 then
                showToast(if isEn
                    then ("Stored %s! All timers & needs are paused."):format(pName)
                    else ("เก็บ %s เข้าคลังแล้ว (หยุดเวลาทุกอย่าง)"):format(pName), C.Green)
                openMyPigs("Farm")
            else
                showToast(T(tostring(res2 or "Unavailable")), C.Coral)
                if isRenderCurrent(mySeq, "MyPigs") then
                    openMyPigs("Farm")
                end
            end
        end)
    end
end

-- ============================================================
-- 2.6 PLAYER BACKPACK / INVENTORY MODAL (Cozy Valley 3D Showcase + Direct Use)
-- ============================================================
local bagCategory = "All"
local bagSelectedId = "I001"
local bagUsePickerOpen = false
-- Short, human-friendly item blurbs { EN, TH }
local BAG_SHORT_DESC: { [string]: { string } } = {
    I001 = { "Refills your food trough (+40 units).", "ใช้เติมรางอาหารหมู (+40 หน่วย)" },
    I002 = { "Cures sick or poisoned pigs right away.", "รักษาหมูป่วยหรือหมูติดพิษให้หายทันที" },
    I003 = { "Prank a friend's pig to lower its weight & price.", "แกล้งหมูฟาร์มเพื่อน ลดน้ำหนักและราคาขาย" },
    I004 = { "Speeds up pig growth by 5 min.", "ช่วยให้หมูโตเร็วขึ้น 5 นาที" },
    I005 = { "Legacy breeding charm.", "เครื่องรางผสมพันธุ์แบบเก่า" },
    I007 = { "Speeds up pig growth by 20 min.", "ช่วยให้หมูโตเร็วขึ้น 20 นาที" },
    I008 = { "Speeds up pig growth by 1 hr.", "ช่วยให้หมูโตเร็วขึ้น 1 ชั่วโมง" },
    I009 = { "Grows a pig to Adult right away.", "ทำให้หมูโตเต็มวัยทันที" },
    I010 = { "Use when breeding: +15 Gene Score (Rare–Secret luck x1.3).", "ใช้ตอนผสมพันธุ์ เพิ่มคะแนนยีน +15 (โชค Rare–Secret x1.3)" },
    I011 = { "Use when breeding: +35 Gene Score (Rare–Secret luck x1.7).", "ใช้ตอนผสมพันธุ์ เพิ่มคะแนนยีน +35 (โชค Rare–Secret x1.7)" },
    I012 = { "Use when breeding: +70 Gene Score (Rare–Secret luck x2.4).", "ใช้ตอนผสมพันธุ์ เพิ่มคะแนนยีน +70 (โชค Rare–Secret x2.4)" },
    I013 = { "Rerolls a pig's stats.", "สุ่มค่าพลังของหมูใหม่" },
}

local function openInventory()
    local isEn = lang() == "en"
    local ItemRegistry = require(Shared.Config.ItemRegistry)
    local rInv = Remotes:FindFirstChild("InventoryQuery") :: RemoteFunction?
    local rExtra = Remotes:FindFirstChild("PigActionExtra") :: RemoteFunction?

    local mySeq = beginModal("Bag", if isEn then "My Backpack" else "กระเป๋าของฉัน")

    local items: { [string]: number } = {}
    local materials: { [string]: number } = {}
    local looseFeed = 0
    if rInv then
        local ok, sok, snap = pcall(function() return rInv:InvokeServer() end)
        if not isRenderCurrent(mySeq, "Bag") then return end
        if ok and sok and type(snap) == "table" then
            items = snap.Items or {}
            materials = snap.Materials or {}
            looseFeed = tonumber(snap.LooseFeed) or 0
        end
    end

    local itemMeta = {
        I001 = { icon = ICONS.Wheat, cat = "Food",  tagTH = "อาหาร",  tagEN = "Food",   col = Color3.fromRGB(232, 162, 46) },
        I002 = { icon = ICONS.Medicine, cat = "Care",  tagTH = "รักษา",  tagEN = "Cure",   col = Color3.fromRGB(224, 72, 86) },
        I004 = { icon = ICONS.Sparkles, cat = "Care",  tagTH = "เร่งโต 1", tagEN = "Grow 1", col = Color3.fromRGB(74, 196, 102) },
        I007 = { icon = ICONS.Sparkles, cat = "Care",  tagTH = "เร่งโต 2", tagEN = "Grow 2", col = Color3.fromRGB(46, 188, 206) },
        I008 = { icon = ICONS.Sparkles, cat = "Care",  tagTH = "เร่งโต 3", tagEN = "Grow 3", col = Color3.fromRGB(132, 92, 236) },
        I009 = { icon = ICONS.Lightning, cat = "Care",  tagTH = "โตทันที", tagEN = "Max",    col = Color3.fromRGB(246, 176, 36) },
        I010 = { icon = ICONS.GemCrystal, cat = "Boost", tagTH = "ยีน Lv.1", tagEN = "Gene 1", col = Color3.fromRGB(46, 198, 148) },
        I011 = { icon = ICONS.GemCrystal, cat = "Boost", tagTH = "ยีน Lv.2", tagEN = "Gene 2", col = Color3.fromRGB(178, 72, 228) },
        I012 = { icon = ICONS.GemCrystal, cat = "Boost", tagTH = "ยีน Lv.3", tagEN = "Gene 3", col = Color3.fromRGB(244, 152, 34) },
        I013 = { icon = ICONS.Medicine, cat = "Boost", tagTH = "รีสเตตัส", tagEN = "Reroll", col = Color3.fromRGB(78, 178, 242) },
        I005 = { icon = ICONS.Clover, cat = "Boost", tagTH = "บูสต์",  tagEN = "Charm",  col = Color3.fromRGB(58, 184, 108) },
        I006 = { icon = ICONS.RedeemCode, cat = "Boost", tagTH = "กาชา",   tagEN = "Gacha",  col = Color3.fromRGB(64, 134, 234) },
        I003 = { icon = ICONS.PrankMask, cat = "Prank", tagTH = "ป่วน",   tagEN = "Prank",  col = Color3.fromRGB(162, 72, 214) },
    }
    -- [Feeding 2026-12-08] ถุงอาหารหมู 10 ชนิด (I016-I025) ในกระเป๋า หมวด "อาหาร"
    local FOOD_BAG_IDS = { "I016", "I017", "I018", "I019", "I020", "I021", "I022", "I023", "I024", "I025" }
    for _, fid in ipairs(FOOD_BAG_IDS) do
        local fspec = ItemRegistry[fid]
        if fspec then
            itemMeta[fid] = { icon = fspec.Icon or ICONS.Wheat, cat = "Food", tagTH = "อาหาร", tagEN = "Food", col = fspec.Accent or Color3.fromRGB(232, 162, 46) }
        end
    end
    local allOrder = { "I001", "I016", "I017", "I018", "I019", "I020", "I021", "I022", "I023", "I024", "I025", "I002", "I004", "I007", "I008", "I009", "I010", "I011", "I012", "I013" }
    -- [ExpeditionsItems 2026-12-18] expedition items I033-I037 (owner icons from ItemRegistry) were counted but never listed
    local EXP_BAG_TAGS = {
        I033 = { "ยา (ฟื้นพลังสำรวจ)", "Vitality Tonic" }, I034 = { "ยา (รีสเตตัสเจาะจง)", "Focus Re-stat" },
        I035 = { "ยา (รีสเตตัสพรีเมียม)", "Prime Re-stat" }, I036 = { "ยา (รีเพดาน)", "Cap Reroll" }, I037 = { "ตั๋วเร่งเรือเหาะ", "Speed Ticket" },
    }
    for _, eid in ipairs({ "I033", "I034", "I035", "I036", "I037" }) do
        local espec = ItemRegistry[eid]
        if espec then
            itemMeta[eid] = { icon = espec.Icon, cat = "Medicine", tagTH = EXP_BAG_TAGS[eid][1], tagEN = EXP_BAG_TAGS[eid][2], col = espec.Accent or Color3.fromRGB(96, 200, 110) }
            table.insert(allOrder, eid)
        end
    end

    -- Compute category totals
    local totalOwned = 0
    local totalMaterials = 0
    for matId in pairs(MaterialRegistry) do
        totalMaterials += tonumber(materials[matId]) or 0
    end
    local catOwned = { All = 0, Food = 0, Care = 0, Boost = 0, Prank = 0, Materials = totalMaterials }
    for _, id in ipairs(allOrder) do
        local cnt = tonumber(items[id]) or 0
        local meta = itemMeta[id]
        totalOwned += cnt
        catOwned.All += cnt
        if meta and catOwned[meta.cat] ~= nil then
            catOwned[meta.cat] += cnt
        end
    end

    local function attachItemGraphic(parent: Instance, spec: any, meta: any, pxSize: number, dimmed: boolean)
        local iconUrl = if spec and type(spec.Icon) == "string" and spec.Icon ~= "" then spec.Icon else (meta and meta.icon or ICONS.Bag)
        local img = Instance.new("ImageLabel")
        img.Name = "ItemArt"
        img.AnchorPoint = Vector2.new(0.5, 0.5)
        img.Position = UDim2.fromScale(0.5, 0.5)
        img.Size = UDim2.fromOffset(pxSize, pxSize)
        img.BackgroundTransparency = 1
        img.Image = iconUrl
        img.ScaleType = Enum.ScaleType.Fit
        img.ImageTransparency = if dimmed then 0.45 else 0
        img.ZIndex = 4
        img.Parent = parent
    end

    -- 1. Top Summary Strip + Quick Shop Teleport
    local sumBar = Instance.new("Frame")
    sumBar.Name = "BagSummary"
    sumBar.LayoutOrder = 1
    sumBar.Size = UDim2.new(1, 0, 0, 48)
    sumBar.BackgroundColor3 = Color3.fromRGB(255, 250, 238)
    sumBar.BorderSizePixel = 0
    sumBar.Parent = modalBody
    corner(sumBar, 14)
    stroke(sumBar, Color3.fromRGB(212, 174, 120), 1.8)

    makeIcon(sumBar, ICONS.Bag, 24, UDim2.new(0, 12, 0.5, 0))
    local sumText = makeLbl(sumBar, "Summary", UDim2.fromOffset(42, 0), UDim2.new(1, -252, 1, 0), 16, true, C.Wood)
    local feedHint = if looseFeed > 0
        then (if isEn then ("  •  Reserve Feed: +%d units"):format(looseFeed) else ("  •  อาหารสำรอง: +%d หน่วย"):format(looseFeed))
        else ""
    sumText.Text = (if isEn
        then ("Owned Items: %d%s"):format(totalOwned, feedHint)
        else ("ไอเทมในกระเป๋า: %d ชิ้น%s"):format(totalOwned, feedHint))
    fitText(sumText, 12, 17)

    local shopJump = makeBtn(sumBar, "GoLilyShop", UDim2.fromOffset(198, 36), Color3.fromRGB(58, 152, 92), 15)
    shopJump.Position = UDim2.new(1, -206, 0.5, -18)
    shopJump.Text = if isEn then "Buy at Plaza Shop" else "ไปซื้อของที่ร้านลิลี่"
    fitText(shopJump, 12, 16)
    shopJump.Activated:Connect(function()
        closeModal()
        if rSocial then pcall(function() rSocial:InvokeServer("TeleportFoodShop") end) end
    end)

    -- 2. Segmented Category Tabs (Fixed SortOrder = LayoutOrder!)
    local categories = {
        { id = "All",       th = "ทั้งหมด",   en = "All" },
        { id = "Food",      th = "อาหาร",     en = "Food" },
        { id = "Care",      th = "ยา / ดูแล", en = "Medicine" },
        { id = "Boost",     th = "บูสต์",    en = "Boost" },
        { id = "Materials", th = "วัตถุดิบ", en = "Materials" },
    }

    local tabWrap = Instance.new("Frame")
    tabWrap.Name = "BagTabs"
    tabWrap.LayoutOrder = 2
    tabWrap.Size = UDim2.new(1, 0, 0, 52)
    tabWrap.BackgroundColor3 = Color3.fromRGB(236, 218, 188)
    tabWrap.BorderSizePixel = 0
    tabWrap.Parent = modalBody
    corner(tabWrap, 14)
    stroke(tabWrap, Color3.fromRGB(192, 152, 102), 1.8)

    local tabPad = Instance.new("UIPadding")
    tabPad.PaddingTop = UDim.new(0, 4)
    tabPad.PaddingBottom = UDim.new(0, 4)
    tabPad.PaddingLeft = UDim.new(0, 4)
    tabPad.PaddingRight = UDim.new(0, 4)
    tabPad.Parent = tabWrap

    local tLayout = Instance.new("UIListLayout")
    tLayout.FillDirection = Enum.FillDirection.Horizontal
    tLayout.SortOrder = Enum.SortOrder.LayoutOrder
    tLayout.Padding = UDim.new(0, 5)
    tLayout.Parent = tabWrap

    for idx, cat in ipairs(categories) do
        local isAct = (bagCategory == cat.id)
        local cCount = catOwned[cat.id] or 0
        local tb = makeBtn(tabWrap, "Tab_" .. cat.id, UDim2.new(1 / #categories, -4, 1, 0),
            if isAct then Color3.fromRGB(255, 208, 72) else Color3.fromRGB(246, 228, 196), 16)
        tb.LayoutOrder = idx
        tb.TextColor3 = Color3.fromRGB(68, 34, 16)
        do local ts = tb:FindFirstChild("TextOutline") :: UIStroke?; if ts then ts.Color = Color3.new(1, 1, 1); ts.Thickness = 1.4 end end
        local baseLbl = if isEn then cat.en else cat.th
        tb.Text = if cCount > 0 then ("%s (%d)"):format(baseLbl, cCount) else baseLbl
        fitText(tb, 12, 17)
        tb.Activated:Connect(function()
            bagCategory = cat.id
            bagUsePickerOpen = false
            openInventory()
        end)
    end

    if bagCategory == "Materials" then
        -- [RemoveLegacyMats 2026-12-18] only the expedition materials M101-M120 (old M001-M006 removed)
        local matOrder = {}
        for mi = 101, 120 do table.insert(matOrder, "M" .. mi) end
        -- [Forage 2026-12-19] วัตถุดิบหาของป่า/ทำอาหาร ING_* (ลำดับตาม ForageConfig.IngredientOrder)
        local okForage, ForageCfg = pcall(require, Shared.Config.ForageConfig)
        if okForage and ForageCfg then
            for _, ingId in ipairs(ForageCfg.IngredientOrder) do table.insert(matOrder, ingId) end
        end
        -- [Cooking 2026-12-19] อาหารทำเอง F001-F030 + อาหารเสีย FAILED_DISH_T1..T4
        local okRecipe, RecipeCfg = pcall(require, Shared.Config.RecipeConfig)
        if okRecipe and RecipeCfg then
            for _, dishId in ipairs(RecipeCfg.Order) do table.insert(matOrder, dishId) end
            for _, dishId in ipairs(RecipeCfg.FailedOrder) do table.insert(matOrder, dishId) end
        end
        local shownMats = 0
        for _, matId in ipairs(matOrder) do
            local spec = MaterialRegistry[matId]
            if not spec then continue end
            local qty = tonumber(materials[matId]) or 0
            if qty <= 0 then continue end
            shownMats += 1
            local mRow = makeCard(70, C.White)
            mRow.LayoutOrder = 2 + shownMats
            stroke(mRow, spec.Accent, 2)

            if spec.FailedDish and (type(spec.Icon) ~= "string" or spec.Icon == "") then
                -- [Cooking 2026-12-19] อาหารเสียยังไม่มีรูป (owner จะส่งมา) -> แสดงตัวหนังสือแทนไอคอน
                local ph = makeLbl(mRow, "FailedIconText", UDim2.new(0, 8, 0.5, -26), UDim2.fromOffset(60, 52), 13, true, C.WoodLight)
                ph.Text = if isEn then "FAILED" else "อาหารเสีย"
                ph.TextXAlignment = Enum.TextXAlignment.Center
                ph.TextWrapped = true
            else
                makeIcon(mRow, if type(spec.Icon) == "string" and spec.Icon ~= "" then spec.Icon else ICONS.HerbLeaf, 40, UDim2.new(0, 14, 0.5, 0))
            end

            local mName = makeLbl(mRow, "MN", UDim2.fromOffset(66, 8), UDim2.new(1, -176, 0, 26), 17, true, C.Wood)
            mName.Text = ("%s  •  [%s]"):format(if isEn then spec.Name else spec.TH, spec.Rarity)
            fitText(mName, 13, 18)

            local mDesc = makeLbl(mRow, "MD", UDim2.fromOffset(66, 36), UDim2.new(1, -176, 0, 26), 14, false, C.WoodLight)
            mDesc.Text = if isEn then spec.Desc else spec.DescTH
            fitText(mDesc, 11, 15)

            local qtyLbl = makeLbl(mRow, "Qty", UDim2.new(1, -98, 0, 0), UDim2.fromOffset(84, 70), 20, true, spec.Accent)
            qtyLbl.Text = "×" .. tostring(qty)
            qtyLbl.TextXAlignment = Enum.TextXAlignment.Right
        end
        if shownMats == 0 then
            local emptyLbl = makeLbl(modalBody, "EmptyMats", UDim2.new(), UDim2.new(1, 0, 0, 200), 20, true, C.WoodLight)
            emptyLbl.LayoutOrder = 3
            emptyLbl.TextXAlignment = Enum.TextXAlignment.Center
            emptyLbl.Text = if isEn then "You don't have any materials yet." else "ยังไม่มีวัตถุดิบในกระเป๋า"
        end
        return
    end

    -- Filter items for active category
    local filtered = {}
    for _, id in ipairs(allOrder) do
        local meta = itemMeta[id]
        local owned = (tonumber(items[id]) or 0) > 0 or (id == "I001" and looseFeed > 0)
        if owned and ItemRegistry[id] and meta and (bagCategory == "All" or meta.cat == bagCategory) then
            table.insert(filtered, id)
        end
    end

    local selValid = false
    for _, id in ipairs(filtered) do
        if id == bagSelectedId then selValid = true; break end
    end
    if not selValid and #filtered > 0 then
        bagSelectedId = filtered[1]
        bagUsePickerOpen = false
    end

    -- 3. Cozy Valley 5-Column Scrollable Pastel Item Grid (matches Image 2!)
    local cols = 5
    local cellH = 114
    local gridWrap = Instance.new("ScrollingFrame")
    gridWrap.Name = "ItemGrid"
    gridWrap.LayoutOrder = 3
    gridWrap.Size = UDim2.new(1, 0, 0, 244)
    gridWrap.BackgroundColor3 = Color3.fromRGB(246, 230, 198)
    gridWrap.BorderSizePixel = 0
    gridWrap.ScrollBarThickness = 5
    gridWrap.CanvasSize = UDim2.new()
    gridWrap.AutomaticCanvasSize = Enum.AutomaticSize.Y
    gridWrap.Parent = modalBody
    corner(gridWrap, 16)
    stroke(gridWrap, Color3.fromRGB(184, 132, 78), 2)

    local pad = Instance.new("UIPadding")
    pad.PaddingTop = UDim.new(0, 10)
    pad.PaddingBottom = UDim.new(0, 10)
    pad.PaddingLeft = UDim.new(0, 10)
    pad.PaddingRight = UDim.new(0, 12)
    pad.Parent = gridWrap

    local gLayout = Instance.new("UIGridLayout")
    gLayout.CellSize = UDim2.new(1 / cols, -8, 0, cellH)
    gLayout.CellPadding = UDim2.fromOffset(10, 10)
    gLayout.SortOrder = Enum.SortOrder.LayoutOrder
    gLayout.Parent = gridWrap

    if #filtered == 0 then
        gLayout:Destroy()
        local emptyLbl = makeLbl(gridWrap, "Empty", UDim2.new(), UDim2.new(1, 0, 0, 200), 20, true, C.WoodLight)
        emptyLbl.TextXAlignment = Enum.TextXAlignment.Center
        emptyLbl.Text = if isEn then "Your bag is empty.\nBuy items in the shop!" else "กระเป๋าว่างเปล่า\nไปซื้อของในร้านค้ากันเถอะ!"
    end

    for idx, id in ipairs(filtered) do
        local spec = ItemRegistry[id]
        local meta = itemMeta[id]
        local count = tonumber(items[id]) or 0
        local hasAny = count > 0 or (id == "I001" and looseFeed > 0)
        local isSel = (id == bagSelectedId)

        local slot = Instance.new("TextButton")
        slot.Name = "Slot_" .. id
        slot.LayoutOrder = idx
        slot.BackgroundColor3 = Color3.new(1, 1, 1)
        slot.Text = ""
        slot.AutoButtonColor = false
        slot.BorderSizePixel = 0
        slot.ClipsDescendants = true
        slot.Parent = gridWrap
        corner(slot, 14)

        local slotGrad = Instance.new("UIGradient")
        slotGrad.Rotation = 90
        if isSel then
            slotGrad.Color = ColorSequence.new({
                ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 252, 236)),
                ColorSequenceKeypoint.new(1, meta.col:Lerp(Color3.fromRGB(255, 244, 214), 0.72)),
            })
        elseif hasAny then
            slotGrad.Color = ColorSequence.new({
                ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 253, 246)),
                ColorSequenceKeypoint.new(1, Color3.fromRGB(248, 238, 218)),
            })
        else
            slotGrad.Color = ColorSequence.new({
                ColorSequenceKeypoint.new(0, Color3.fromRGB(240, 230, 212)),
                ColorSequenceKeypoint.new(1, Color3.fromRGB(224, 210, 188)),
            })
        end
        slotGrad.Parent = slot

        stroke(slot,
            if isSel then Color3.fromRGB(255, 192, 42) elseif hasAny then meta.col else Color3.fromRGB(196, 172, 138),
            if isSel then 3 else 1.8)

        -- Subtle top gloss highlight
        local sheen = Instance.new("Frame")
        sheen.Position = UDim2.fromOffset(4, 3)
        sheen.Size = UDim2.new(1, -8, 0, 28)
        sheen.BackgroundColor3 = Color3.new(1, 1, 1)
        sheen.BackgroundTransparency = if isSel or hasAny then 0.68 else 0.84
        sheen.BorderSizePixel = 0
        sheen.ZIndex = 1
        sheen.Parent = slot
        corner(sheen, 10)

        -- Top-right quantity badge (clean 5-col card without top-left clutter)
        local qtyPill = Instance.new("TextLabel")
        qtyPill.AnchorPoint = Vector2.new(1, 0)
        qtyPill.Position = UDim2.new(1, -7, 0, 6)
        qtyPill.Size = UDim2.fromOffset(48, 22)
        qtyPill.BackgroundColor3 = if count > 0 then meta.col elseif hasAny then Color3.fromRGB(112, 168, 86) else Color3.fromRGB(168, 152, 132)
        qtyPill.TextColor3 = Color3.new(1, 1, 1)
        qtyPill.Font = Enum.Font.FredokaOne
        qtyPill.TextSize = 14
        qtyPill.Text = "×" .. tostring(count)
        qtyPill.BorderSizePixel = 0
        qtyPill.ZIndex = 5
        qtyPill.Parent = slot
        corner(qtyPill, 8)
        fitText(qtyPill, 11, 15)
        local qStroke = Instance.new("UIStroke")
        qStroke.Color = Color3.fromRGB(28, 22, 18)
        qStroke.Thickness = 1.4
        qStroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual
        qStroke.Parent = qtyPill

        -- Center icon showcase pedestal
        local ped = Instance.new("Frame")
        ped.AnchorPoint = Vector2.new(0.5, 0.5)
        ped.Position = UDim2.new(0.5, 0, 0.39, 0)
        ped.Size = UDim2.fromOffset(50, 50)
        ped.BackgroundColor3 = if hasAny then meta.col:Lerp(Color3.new(1, 1, 1), 0.78) else Color3.fromRGB(222, 210, 190)
        ped.BorderSizePixel = 0
        ped.ZIndex = 2
        ped.Parent = slot
        corner(ped, 14)
        stroke(ped, if hasAny then meta.col:Lerp(Color3.new(1, 1, 1), 0.35) else Color3.fromRGB(192, 178, 156), 1.4)

        attachItemGraphic(ped, spec, meta, 42, not hasAny)

        -- Bottom item name
        local nameLbl = Instance.new("TextLabel")
        nameLbl.AnchorPoint = Vector2.new(0.5, 1)
        nameLbl.Position = UDim2.new(0.5, 0, 1, -4)
        nameLbl.Size = UDim2.new(1, -10, 0, 32)
        nameLbl.BackgroundTransparency = 1
        nameLbl.TextColor3 = if hasAny or isSel then C.Wood else C.WoodLight
        nameLbl.Font = if isSel then Enum.Font.GothamBlack else Enum.Font.GothamBold
        nameLbl.TextSize = 14
        nameLbl.TextWrapped = true
        nameLbl.Text = if isEn then spec.Name else spec.TH
        nameLbl.ZIndex = 5
        nameLbl.Parent = slot
        fitText(nameLbl, 11, 15)

        addHoverBounce(slot, slot)
        slot.Activated:Connect(function()
            bagSelectedId = id
            bagUsePickerOpen = false
            openInventory()
        end)
    end

    -- 4. Rich Selected Item Inspector & Direct-Use Card
    local selSpec = ItemRegistry[bagSelectedId]
    local selMeta = itemMeta[bagSelectedId]
    if #filtered > 0 and selSpec and selMeta then
        local selCount = tonumber(items[bagSelectedId]) or 0
        local selHas = selCount > 0 or (bagSelectedId == "I001" and looseFeed > 0)
        local extraStr = if bagSelectedId == "I001" and looseFeed > 0
            then (if isEn then (" (+%d units)"):format(looseFeed) else (" (+%d หน่วย)"):format(looseFeed))
            else ""

        local infoCard = Instance.new("Frame")
        infoCard.Name = "InspectorCard"
        infoCard.LayoutOrder = 4
        infoCard.Size = UDim2.new(1, 0, 0, 130)
        infoCard.BackgroundColor3 = Color3.new(1, 1, 1)
        infoCard.BorderSizePixel = 0
        infoCard.Parent = modalBody
        corner(infoCard, 16)
        stroke(infoCard, selMeta.col, 2.4)

        local icGrad = Instance.new("UIGradient")
        icGrad.Rotation = 90
        icGrad.Color = ColorSequence.new({
            ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 253, 246)),
            ColorSequenceKeypoint.new(1, selMeta.col:Lerp(Color3.fromRGB(255, 246, 228), 0.85)),
        })
        icGrad.Parent = infoCard

        local icoBg = Instance.new("Frame")
        icoBg.Position = UDim2.fromOffset(14, 22)
        icoBg.Size = UDim2.fromOffset(86, 86)
        icoBg.BackgroundColor3 = selMeta.col:Lerp(Color3.new(1, 1, 1), 0.72)
        icoBg.BorderSizePixel = 0
        icoBg.Parent = infoCard
        corner(icoBg, 18)
        stroke(icoBg, selMeta.col, 2)
        attachItemGraphic(icoBg, selSpec, selMeta, 72, not selHas)

        local sName = makeLbl(infoCard, "SN", UDim2.fromOffset(114, 10), UDim2.new(1, -304, 0, 28), 21, true, C.Wood)
        sName.Font = Enum.Font.GothamBlack
        sName.Text = ("%s  •  ×%d%s"):format(if isEn then selSpec.Name else selSpec.TH, selCount, extraStr)
        fitText(sName, 14, 21)

        -- Price & Category Info Pill
        local priceChip = Instance.new("TextLabel")
        priceChip.Position = UDim2.fromOffset(114, 42)
        priceChip.Size = UDim2.new(1, -310, 0, 26)
        priceChip.BackgroundColor3 = Color3.fromRGB(255, 242, 206)
        priceChip.TextColor3 = Color3.fromRGB(142, 84, 22)
        priceChip.Font = Enum.Font.GothamBold
        priceChip.TextSize = 15
        local isRobuxSpec = type(selSpec.RobuxPrice) == "number" and selSpec.RobuxPrice > 0
        priceChip.Text = if isRobuxSpec
            then (if isEn
                then ("  %s  •  Price: %d R$ (Robux)"):format(selMeta.tagEN, selSpec.RobuxPrice)
                else ("  หมวด: %s  •  ราคา %d R$ (Robux)"):format(selMeta.tagTH, selSpec.RobuxPrice))
            else (if isEn
                then ("  %s  •  Shop Price: %d Coins"):format(selMeta.tagEN, selSpec.Price or 0)
                else ("  หมวด: %s  •  ราคา %d เหรียญ"):format(selMeta.tagTH, selSpec.Price or 0))
        priceChip.TextXAlignment = Enum.TextXAlignment.Left
        priceChip.BorderSizePixel = 0
        priceChip.Parent = infoCard
        corner(priceChip, 8)
        stroke(priceChip, Color3.fromRGB(226, 182, 92), 1.3)
        fitText(priceChip, 12, 15)

        local sDesc = makeLbl(infoCard, "SD", UDim2.fromOffset(114, 72), UDim2.new(1, -304, 0, 50), 15, false, C.WoodLight)
        local short = BAG_SHORT_DESC[bagSelectedId]
        if short then
            sDesc.Text = if isEn then short[1] else short[2]
        elseif selMeta.tagEN == "Food" and selSpec.WeightGainKg then
            local kg = tostring(selSpec.WeightGainKg)
            sDesc.Text = if isEn then ("Pig food (+%s kg per pig)"):format(kg) else ("อาหารหมู เพิ่มน้ำหนัก +%s กก./ตัว"):format(kg)
        elseif selMeta.tagEN == "Food" then
            sDesc.Text = if isEn then "Pig food. Feed it to a hungry pig." else "อาหารหมู ให้หมูที่หิว"
        else
            sDesc.Text = if isEn then (selSpec.Desc or "") else (selSpec.DescTH or "")
        end
        fitText(sDesc, 12, 16)

        local actBtn = makeBtn(infoCard, "UseSel", UDim2.fromOffset(172, 52), if selHas then C.Green else C.Blue, 16)
        actBtn.Position = UDim2.new(1, -184, 0.5, -26)
        fitText(actBtn, 12, 17)

        if not selHas and bagSelectedId ~= "I005" then
            if isRobuxSpec then
                actBtn.BackgroundColor3 = Color3.fromRGB(26, 168, 86)
                actBtn.Text = if isEn then ("Buy %d R$"):format(selSpec.RobuxPrice) else ("ซื้อ %d R$"):format(selSpec.RobuxPrice)
                actBtn.Activated:Connect(function()
                    local prodId = tonumber(selSpec.DevProductId) or 0
                    if prodId > 0 then
                        pcall(function()
                            game:GetService("MarketplaceService"):PromptProductPurchase(player, prodId)
                        end)
                    else
                        showToast(if isEn
                            then ("Developer Product ID (%d R$) not set in ItemRegistry.%s yet"):format(selSpec.RobuxPrice or 0, tostring(bagSelectedId))
                            else ("ยังไม่ได้ตั้งค่า Developer Product ID (%d R$) ใน ItemRegistry.%s"):format(selSpec.RobuxPrice or 0, tostring(bagSelectedId)), C.Coral)
                    end
                end)
            else
                actBtn.BackgroundColor3 = C.Blue
                actBtn.Text = if isEn then "Buy at Shop" else "ซื้อที่ร้านลิลี่"
                actBtn.Activated:Connect(function()
                    closeModal()
                    if rSocial then pcall(function() rSocial:InvokeServer("TeleportFoodShop") end) end
                end)
            end
        elseif bagSelectedId == "I002" then
            actBtn.BackgroundColor3 = Color3.fromRGB(46, 168, 92)
            actBtn.Text = if bagUsePickerOpen
                then (if isEn then "▲ Hide Pigs" else "▲ ซ่อนรายการหมู")
                else (if isEn then "Select Pig" else "เลือกรักษาหมู")
            actBtn.Activated:Connect(function()
                bagUsePickerOpen = not bagUsePickerOpen
                openInventory()
            end)
        elseif bagSelectedId == "I004" or bagSelectedId == "I007" or bagSelectedId == "I008" or bagSelectedId == "I009" then
            actBtn.BackgroundColor3 = selMeta.col
            actBtn.Text = if bagUsePickerOpen
                then (if isEn then "▲ Hide Pigs" else "▲ ซ่อนรายการหมู")
                else (if isEn then "Select Pig" else "เลือกเร่งโตหมู")
            actBtn.Activated:Connect(function()
                bagUsePickerOpen = not bagUsePickerOpen
                openInventory()
            end)
        elseif bagSelectedId == "I013" then
            actBtn.BackgroundColor3 = selMeta.col
            actBtn.Text = if bagUsePickerOpen
                then (if isEn then "▲ Hide Pigs" else "▲ ซ่อนรายการหมู")
                else (if isEn then "Select Pig" else "เลือกหมูรีสเตตัส")
            actBtn.Activated:Connect(function()
                bagUsePickerOpen = not bagUsePickerOpen
                openInventory()
            end)
        elseif bagSelectedId == "I010" or bagSelectedId == "I011" or bagSelectedId == "I012" then
            actBtn.BackgroundColor3 = selMeta.col
            actBtn.Text = if isEn then "Open My Pigs" else "ไปผสมพันธุ์หมู"
            actBtn.Activated:Connect(function()
                openMyPigs("Farm")
                showToast(if isEn then "Select an Adult pig and press Breed to apply this Gene Vial!" else "เลือกน้องหมูโตเต็มวัยแล้วกด ผสมพันธุ์ เพื่อใช้ขวดยีนนี้ได้เลย!", selMeta.col)
            end)
        elseif bagSelectedId == "I003" then
            actBtn.BackgroundColor3 = C.Coral
            actBtn.Text = if isEn then "Visit Friend" else "ไปฟาร์มเพื่อน"
            actBtn.Activated:Connect(openSocial)
        elseif bagSelectedId == "I001" or (ItemRegistry[bagSelectedId] and ItemRegistry[bagSelectedId].Category == "Food") then
            actBtn.BackgroundColor3 = Color3.fromRGB(218, 142, 34)
            actBtn.Text = if isEn then "Go to Trough" else "กลับฟาร์มเติมราง"
            actBtn.Activated:Connect(function()
                closeModal()
                if rSocial then pcall(function() rSocial:InvokeServer("TeleportHome") end) end
            end)
        else
            actBtn.BackgroundColor3 = Color3.fromRGB(72, 164, 108)
            actBtn.Text = if isEn then "✓ Auto-Active" else "✓ ใช้อัตโนมัติ"
            actBtn.Activated:Connect(function()
                showToast(if isEn then "Lucky Breed Charm activates automatically when breeding!" else "เครื่องรางแรร์จะทำงานอัตโนมัติทันทีตอนผสมพันธุ์!", C.Green)
            end)
        end

        -- 5. Inline Quick-Use Pig Picker (for I002 Medicine, Growth Potions, & I013 Stat Reroll)
        local isGrowthItem = (bagSelectedId == "I004" or bagSelectedId == "I007" or bagSelectedId == "I008" or bagSelectedId == "I009")
        local isRerollItem = (bagSelectedId == "I013")
        if bagUsePickerOpen and selCount > 0 and (bagSelectedId == "I002" or isGrowthItem or isRerollItem) then
            local ownedPigs: { Model } = {}
            for _, m in ipairs(CollectionService:GetTagged(PigTag)) do
                if m:IsA("Model") and m:GetAttribute("OwnerUserId") == player.UserId and m.PrimaryPart then
                    if isGrowthItem then
                        local st = tostring(m:GetAttribute("GrowthStage") or "Baby")
                        if st ~= "Adult" and m:GetAttribute("IsMature") ~= true then
                            table.insert(ownedPigs, m)
                        end
                    else
                        table.insert(ownedPigs, m)
                    end
                end
            end
            table.sort(ownedPigs, function(a, b)
                if bagSelectedId == "I002" then
                    local sa = (a:GetAttribute("IsSick") == true or a:GetAttribute("IsPoisoned") == true) and 1 or 0
                    local sb = (b:GetAttribute("IsSick") == true or b:GetAttribute("IsPoisoned") == true) and 1 or 0
                    if sa ~= sb then return sa > sb end
                    return (tonumber(a:GetAttribute("Health")) or 100) < (tonumber(b:GetAttribute("Health")) or 100)
                else
                    return (tonumber(a:GetAttribute("GrowthProgress")) or 0) < (tonumber(b:GetAttribute("GrowthProgress")) or 0)
                end
            end)

            local pickHead = makeCard(40, Color3.fromRGB(238, 214, 180))
            pickHead.LayoutOrder = 5
            local phLbl = makeLbl(pickHead, "PH", UDim2.fromOffset(14, 8), UDim2.new(1, -28, 0, 24), 16, true, C.Wood)
            phLbl.Text = if bagSelectedId == "I002"
                then (if isEn then "Choose a pig to cure right now:" else "เลือกน้องหมูที่ต้องการรักษาทันที:")
                elseif isRerollItem then (if isEn then "Choose a pig to reroll stats:" else "เลือกน้องหมูที่ต้องการรีสเตตัส:")
                else (if isEn then "Choose a growing pig to boost:" else "เลือกน้องหมูที่ต้องการเร่งโตทันที:")
            fitText(phLbl, 12, 17)

            if #ownedPigs == 0 then
                local noPigCard = makeCard(58, C.White)
                noPigCard.LayoutOrder = 6
                stroke(noPigCard, C.Parchment, 1.8)
                local np = makeLbl(noPigCard, "NP", UDim2.fromOffset(14, 0), UDim2.new(1, -28, 1, 0), 16, true, C.WoodLight)
                np.TextXAlignment = Enum.TextXAlignment.Center
                np.Text = if isGrowthItem
                    then (if isEn then "All your pigs are already Adult!" else "น้องหมูทุกตัวโตเต็มวัย (Adult) แล้ว!")
                    else (if isEn then "You don't have any pigs on your farm yet." else "ยังไม่มีน้องหมูในฟาร์ม")
                fitText(np, 12, 16)
            else
                for pIdx, pigM in ipairs(ownedPigs) do
                    local pId = tostring(pigM:GetAttribute("PigId") or "")
                    local pName = tostring(pigM:GetAttribute("PigDisplayName") or pigM.Name)
                    local bId = tostring(pigM:GetAttribute("BreedId") or "P001")
                    local br = BreedRegistry.ById[bId]
                    local bName = if br then (if isEn then br.DisplayName else br.DisplayNameTH) else bId
                    local isSick = pigM:GetAttribute("IsSick") == true or pigM:GetAttribute("IsPoisoned") == true
                    local hp = math.floor(tonumber(pigM:GetAttribute("Health")) or 100)
                    local st = tostring(pigM:GetAttribute("GrowthStage") or "Baby")
                    local prog = math.floor(math.clamp(tonumber(pigM:GetAttribute("GrowthProgress")) or 0, 0, 1) * 100)

                    local pRow = makeCard(64, if isSick then Color3.fromRGB(238, 252, 226) else C.White)
                    pRow.LayoutOrder = 5 + pIdx
                    stroke(pRow, if isSick then Color3.fromRGB(82, 186, 62) else selMeta.col, 1.8)

                    local pTitle = makeLbl(pRow, "N", UDim2.fromOffset(14, 6), UDim2.new(1, -176, 0, 26), 16, true, C.Wood)
                    pTitle.Text = ("%s (%s)"):format(pName, bName)
                    fitText(pTitle, 12, 17)

                    local pSub = makeLbl(pRow, "S", UDim2.fromOffset(14, 34), UDim2.new(1, -176, 0, 24), 14, false, if isSick then C.Coral else C.WoodLight)
                    if bagSelectedId == "I002" then
                        local cond = if isSick then (if isEn then "[SICK / POISONED]" else "[ป่วย / โดนพิษ!]") else (if isEn then "✓ Healthy" else "✓ ปกติดี")
                        pSub.Text = ("%s  •  HP %d%%"):format(cond, hp)
                    elseif isRerollItem then
                        local pStr = tonumber(pigM:GetAttribute("StatSTR")) or 0
                        local pVit = tonumber(pigM:GetAttribute("StatVIT")) or 0
                        local pLuk = tonumber(pigM:GetAttribute("StatLUK")) or 0
                        local pAgi = tonumber(pigM:GetAttribute("StatAGI")) or 0
                        local pPow = tonumber(pigM:GetAttribute("Power")) or 0
                        pSub.Text = ("Power %d  •  STR %d | VIT %d | LUK %d | AGI %d"):format(pPow, pStr, pVit, pLuk, pAgi)
                    else
                        pSub.Text = ("%s  •  Growth %d%%"):format(st, prog)
                    end
                    fitText(pSub, 11, 15)

                    local useNow = makeBtn(pRow, "UseNow", UDim2.fromOffset(148, 40), if bagSelectedId == "I002" then C.Green elseif isRerollItem then selMeta.col else C.Gold, 15)
                    useNow.Position = UDim2.new(1, -160, 0.5, -20)
                    useNow.Text = if bagSelectedId == "I002"
                        then (if isEn then "Cure Now" else "รักษาทันที")
                        elseif isRerollItem then (if isEn then "Reroll (100 Coins)" else "รีค่า (100 เหรียญ)")
                        else (if isEn then "Boost Now" else "เร่งโตทันที")
                    fitText(useNow, 12, 16)

                    local usingNow = false
                    useNow.Activated:Connect(function()
                        if usingNow or not rExtra or pId == "" then return end
                        usingNow = true
                        useNow.Text = "..."
                        local actName = if bagSelectedId == "I002" then "Cure" elseif isRerollItem then "RerollStats" else "GrowthPotion"
                        local cok, sok2, res = pcall(function()
                            if actName == "GrowthPotion" then
                                return rExtra:InvokeServer(actName, pId, bagSelectedId)
                            end
                            return rExtra:InvokeServer(actName, pId)
                        end)
                        usingNow = false
                        if cok and sok2 then
                            if isRerollItem and type(res) == "table" and type(res.Stats) == "table" then
                                local s = res.Stats
                                showToast((if isEn
                                    then ("Rerolled! STR %d VIT %d LUK %d AGI %d (Pwr %d)"):format(s.STR, s.VIT, s.LUK, s.AGI, res.Power or 0)
                                    else ("รีสเตตัสสำเร็จ! STR %d VIT %d LUK %d AGI %d (พลัง %d)"):format(s.STR, s.VIT, s.LUK, s.AGI, res.Power or 0)), C.Green)
                            else
                                showToast(T(tostring(res or (if bagSelectedId == "I002" then "CureSuccess" else "GrowthPotionUsed"))), C.Green)
                            end
                            openInventory()
                        else
                            showToast(T(tostring(res or "Unavailable")), C.Coral)
                            if isRenderCurrent(mySeq, "Bag") then
                                openInventory()
                            end
                        end
                    end)
                end
            end
        end
    end
end

-- ============================================================
-- WIRE BUTTONS, PROMPTS & LANGUAGE SYNC
-- ============================================================
openUpgradeCallback = function()
    openUpgradeModal("Upgrade")
end
openMyPigsCallback = function()
    openMyPigs("Farm")
end

local function refreshHudStats()
    local coins = tonumber(player:GetAttribute("Coins")) or 0
    local lv = tonumber(player:GetAttribute("FarmLevel")) or 1
    local pc = tonumber(player:GetAttribute("PigCount")) or 0
    local cap = tonumber(player:GetAttribute("FarmCapacity")) or 10
    coinValueLbl.Text = formatNumber(coins)
    candyValueLbl.Text = formatNumber(tonumber(player:GetAttribute("CandyCanes")) or 0)
    statPill.Text = ("Lv.%d • %d/%d"):format(lv, pc, cap)
end

-- Animate subtle soft float, gentle breathing scale & corner twinkles on all visible VIP Overhead Tags
RunService.RenderStepped:Connect(function()
    local tagged = CollectionService:GetTagged("VIPOverheadTag")
    if #tagged == 0 then return end
    local t = os.clock()
    local floatYScale = math.sin(t * 2.4) * 0.04
    local breath = 1 + 0.018 * math.sin(t * 2.2)
    local tw1 = 0.15 + 0.75 * (0.5 + 0.5 * math.sin(t * 3.6))
    local tw2 = 0.15 + 0.75 * (0.5 + 0.5 * math.sin(t * 3.6 + 2.4))

    for _, bb in ipairs(tagged) do
        if not bb:IsDescendantOf(workspace) then continue end
        local badge = bb:FindFirstChild("Badge")
        if badge and badge:IsA("GuiObject") then
            badge.Position = UDim2.fromScale(0.5, 0.5 + floatYScale)
            local ps = badge:FindFirstChild("PulseScale") :: UIScale?
            if ps then ps.Scale = breath end
            local s1 = badge:FindFirstChild("Sparkle1") :: TextLabel?
            if s1 then
                s1.TextTransparency = tw1
                s1.Rotation = (t * 35) % 360
            end
            local s2 = badge:FindFirstChild("Sparkle2") :: TextLabel?
            if s2 then
                s2.TextTransparency = tw2
                s2.Rotation = (-t * 28) % 360
            end
        end
    end
end)

-- ============================================================
-- SETTINGS & CHILL FARM BGM AUDIO CONTROLLER
-- ============================================================
local BGM_TRACKS = {
    { id = "BGM_EasyDays", nameTH = "Easy Days (จังหวะสนุกชิวๆ)", nameEN = "Easy Days (Upbeat Chill)" },
    { id = "BGM_SunsetCruise", nameTH = "Sunset Cruise (อะคูสติกสบายๆ)", nameEN = "Sunset Cruise (Cozy Acoustic)" },
}

local userSettings = {
    bgmEnabled = true,
    bgmVolume = 0.45,
    bgmMode = "Auto", -- "Auto" | "BGM_EasyDays" | "BGM_SunsetCruise"
    ambienceEnabled = true,
    ambienceVolume = 0.20,
    sfxEnabled = true,
    sfxVolume = 0.70,
    lightingFX = true,
    shadows = true,
    lowDetail = false,
    limitedPigSfx = true, -- [LimitedPigSfx 2026-12-13]
    limitedPigSfxVolume = 0.6,
    cameraFOV = 70,
    showBadges = true,
}

-- [PerfSettings 2026-12-13] settings survive rejoin (ServerScriptService.PlayerSettingsService)
local SETTINGS_KEYS = {
    bgmEnabled = "boolean", bgmVolume = "number", bgmMode = "string", ambienceEnabled = "boolean",
    ambienceVolume = "number", sfxEnabled = "boolean", sfxVolume = "number", lightingFX = "boolean",
    shadows = "boolean", lowDetail = "boolean", cameraFOV = "number", showBadges = "boolean",
    limitedPigSfx = "boolean", limitedPigSfxVolume = "number",
}
local settingsHadSave = false
local settingsAutoChecked = false
local settingsReady = false
local settingsSaveQueued = false
local lastSentSettings = ""

local function loadSavedSettings()
    local t0 = os.clock()
    while player:GetAttribute("SettingsLoaded") ~= true and os.clock() - t0 < 6 do
        task.wait(0.1)
    end
    local raw = player:GetAttribute("SavedSettingsJSON")
    if type(raw) == "string" and raw ~= "" then
        local ok, data = pcall(function()
            return game:GetService("HttpService"):JSONDecode(raw)
        end)
        if ok and type(data) == "table" then
            settingsHadSave = true
            for k, ty in pairs(SETTINGS_KEYS) do
                if typeof(data[k]) == ty then
                    (userSettings :: any)[k] = data[k]
                end
            end
            settingsAutoChecked = data.autoChecked == true
        end
    end
    settingsReady = true
end

local function queueSaveSettings()
    if not settingsReady or settingsSaveQueued then
        return
    end
    settingsSaveQueued = true
    task.delay(1.5, function()
        settingsSaveQueued = false
        local out = {}
        for k in pairs(SETTINGS_KEYS) do
            out[k] = (userSettings :: any)[k]
        end
        out.autoChecked = settingsAutoChecked
        local ok, json = pcall(function()
            return game:GetService("HttpService"):JSONEncode(out)
        end)
        if ok and json ~= lastSentSettings then
            lastSentSettings = json
            local ev = ReplicatedStorage:FindFirstChild("Events")
            local r = ev and ev:FindFirstChild("SaveSettings")
            if r and r:IsA("RemoteEvent") then
                r:FireServer(out)
            end
        end
    end)
end

local currentTrackIndex = 1
local activeBgmSound: Sound? = nil
local bgmPlaylistSeq = 0

local function getBgmSound(name: string): Sound?
    local s = SoundService:FindFirstChild(name)
    return if s and s:IsA("Sound") then s else nil
end

local function applyAudioSettings()
    for i, tr in ipairs(BGM_TRACKS) do
        local s = getBgmSound(tr.id)
        if s then
            if s == activeBgmSound and userSettings.bgmEnabled then
                s.Volume = userSettings.bgmVolume
            else
                s.Volume = 0
                if not userSettings.bgmEnabled and s.IsPlaying then
                    s:Pause()
                end
            end
        end
    end
    if userSettings.bgmEnabled and activeBgmSound and not activeBgmSound.IsPlaying then
        activeBgmSound.Volume = userSettings.bgmVolume
        activeBgmSound:Resume()
    end

    local birds = getBgmSound("Ambience_MorningBirds")
    if birds then
        birds.Looped = true
        birds.Volume = if userSettings.ambienceEnabled then userSettings.ambienceVolume else 0
        if userSettings.ambienceEnabled and not birds.IsPlaying then
            birds:Play()
        elseif not userSettings.ambienceEnabled and birds.IsPlaying then
            birds:Pause()
        end
    end

    player:SetAttribute("SettingSFXEnabled", userSettings.sfxEnabled)
    player:SetAttribute("SettingSFXVolume", userSettings.sfxVolume)
    -- Limited pig show sounds (PigShowFX reads these local Workspace attributes)
    workspace:SetAttribute("PigShowSounds", userSettings.limitedPigSfx and userSettings.limitedPigSfxVolume > 0)
    workspace:SetAttribute("PigShowSfxVolume", userSettings.limitedPigSfxVolume)
    queueSaveSettings()
end

local function playBgmTrack(idx: number)
    bgmPlaylistSeq += 1
    local mySeq = bgmPlaylistSeq
    currentTrackIndex = ((idx - 1) % #BGM_TRACKS) + 1
    local tr = BGM_TRACKS[currentTrackIndex]
    local target = getBgmSound(tr.id)

    for _, other in ipairs(BGM_TRACKS) do
        local s = getBgmSound(other.id)
        if s and s ~= target and s.IsPlaying then
            s:Stop()
        end
    end

    activeBgmSound = target
    if target then
        target.Looped = (userSettings.bgmMode ~= "Auto")
        target.Volume = if userSettings.bgmEnabled then userSettings.bgmVolume else 0
        if userSettings.bgmEnabled then
            target.TimePosition = 0
            target:Play()
        end
        target.Ended:Once(function()
            if bgmPlaylistSeq == mySeq and userSettings.bgmMode == "Auto" then
                playBgmTrack(currentTrackIndex + 1)
            end
        end)
    end
end

local function applyVisualAndGameplaySettings()
    for _, effName in ipairs({ "ValleyBloom", "ValleyColorCorrection", "Phase323WarmDay" }) do
        local eff = Lighting:FindFirstChild(effName)
        if eff and eff:IsA("PostEffect") then
            eff.Enabled = userSettings.lightingFX and not userSettings.lowDetail
        end
    end
    Lighting.GlobalShadows = userSettings.shadows and not userSettings.lowDetail

    local cam = workspace.CurrentCamera
    if cam then
        cam.FieldOfView = userSettings.cameraFOV
    end

    player:SetAttribute("SettingLowDetail", userSettings.lowDetail)
    player:SetAttribute("SettingShowBadges", userSettings.showBadges)

    for _, desc in ipairs(workspace:GetDescendants()) do
        if desc:IsA("BillboardGui") then
            desc.Enabled = userSettings.showBadges
        end
    end
    -- particles / lights / beams / water: StarterPlayerScripts.PerformanceModeClient (reads SettingLowDetail)
    queueSaveSettings()
end

-- Start chill upbeat farm music & morning birds on join
local function autoDetectLowEnd()
    -- first visit on a touch device: if it runs under 30 FPS, turn Battery Saver on once
    local UIS = game:GetService("UserInputService")
    local okPref, isTouch = pcall(function()
        return UIS.PreferredInput == Enum.PreferredInput.Touch
    end)
    if not okPref then
        isTouch = UIS.TouchEnabled and not UIS.KeyboardEnabled
    end
    if not isTouch then
        return
    end
    task.wait(12)
    if not userSettings.lowDetail then
        local frames, t0 = 0, os.clock()
        local conn = game:GetService("RunService").RenderStepped:Connect(function()
            frames += 1
        end)
        task.wait(15)
        conn:Disconnect()
        local fps = frames / math.max(os.clock() - t0, 0.1)
        if fps < 30 and not userSettings.lowDetail then
            userSettings.lowDetail = true
            applyVisualAndGameplaySettings()
            showToast(if lang() == "en" then "Battery Saver is on for smoother play (change it in Settings)" else "เปิดโหมดประหยัดแบตให้อัตโนมัติ เพื่อให้เล่นลื่นขึ้น (ปิดได้ที่ตั้งค่า)", C.Green)
        end
    end
    settingsAutoChecked = true
    queueSaveSettings()
end

task.defer(function()
    loadSavedSettings()
    task.wait(0.2)
    playBgmTrack(1)
    applyAudioSettings()
    applyVisualAndGameplaySettings()
    if not settingsHadSave and not settingsAutoChecked then
        task.spawn(autoDetectLowEnd)
    end
end)

local function openSettings()
    local isEn = (lang() == "en")
    beginModal("Settings", if isEn then "Game Settings" else "ตั้งค่าเกม", "Wood")

    local function makeSectionHeader(order: number, titleText: string, iconId: string?)
        local hdr = Instance.new("Frame")
        hdr.Size = UDim2.new(1, 0, 0, 40)
        hdr.BackgroundColor3 = Color3.fromRGB(238, 214, 174)
        hdr.BorderSizePixel = 0
        hdr.LayoutOrder = order
        hdr.Parent = modalBody
        corner(hdr, 10)
        if iconId and iconId ~= "" then
            makeIcon(hdr, iconId, 24, UDim2.new(0, 12, 0.5, 0))
        end
        local lbl = makeLbl(hdr, "Hdr", UDim2.fromOffset(if iconId then 42 else 12, 0), UDim2.new(1, -54, 1, 0), 17, true, C.Wood)
        lbl.Font = Enum.Font.FredokaOne
        lbl.Text = titleText
        fitText(lbl, 13, 18)
    end

    local function makeToggleRow(order: number, titleText: string, subText: string, getVal: () -> boolean, onToggle: (boolean) -> ())
        local row = Instance.new("Frame")
        row.Size = UDim2.new(1, 0, 0, 64)
        row.BackgroundColor3 = Color3.fromRGB(255, 250, 238)
        row.BorderSizePixel = 0
        row.LayoutOrder = order
        row.Parent = modalBody
        corner(row, 12)
        stroke(row, Color3.fromRGB(218, 192, 152), 1.8)

        local tLbl = makeLbl(row, "Title", UDim2.fromOffset(14, 6), UDim2.new(1, -132, 0, 26), 17, true, C.Wood)
        tLbl.Font = Enum.Font.FredokaOne
        tLbl.Text = titleText
        fitText(tLbl, 13, 18)
        local sLbl = makeLbl(row, "Sub", UDim2.fromOffset(14, 34), UDim2.new(1, -132, 0, 24), 13, false, C.WoodLight)
        sLbl.Text = subText
        fitText(sLbl, 11, 15)

        local btn = makeBtn(row, "Toggle", UDim2.fromOffset(96, 38), if getVal() then C.Green else C.Coral, 15)
        btn.AnchorPoint = Vector2.new(1, 0.5)
        btn.Position = UDim2.new(1, -12, 0.5, 0)
        btn.Text = if getVal() then (if isEn then "ON" else "เปิด") else (if isEn then "OFF" else "ปิด")
        fitText(btn, 12, 16)
        btn.Activated:Connect(function()
            local nextV = not getVal()
            onToggle(nextV)
            btn.BackgroundColor3 = if nextV then C.Green else C.Coral
            btn.Text = if nextV then (if isEn then "ON" else "เปิด") else (if isEn then "OFF" else "ปิด")
        end)
    end

    local function makeVolumeRow(order: number, titleText: string, getEnabled: () -> boolean, getVol: () -> number, onChange: (boolean, number) -> ())
        local row = Instance.new("Frame")
        row.Size = UDim2.new(1, 0, 0, 68)
        row.BackgroundColor3 = Color3.fromRGB(255, 250, 238)
        row.BorderSizePixel = 0
        row.LayoutOrder = order
        row.Parent = modalBody
        corner(row, 12)
        stroke(row, Color3.fromRGB(218, 192, 152), 1.8)

        makeIcon(row, ICONS.Speaker, 24, UDim2.new(0, 12, 0.5, 0))
        local tLbl = makeLbl(row, "Title", UDim2.fromOffset(42, 6), UDim2.new(0.40, -34, 0, 26), 16, true, C.Wood)
        tLbl.Font = Enum.Font.FredokaOne
        tLbl.Text = titleText
        fitText(tLbl, 12, 16)

        local pctBox = Instance.new("TextBox")
        pctBox.Name = "PctBox"
        pctBox.Position = UDim2.fromOffset(42, 35)
        pctBox.Size = UDim2.fromOffset(48, 24)
        pctBox.BackgroundColor3 = Color3.fromRGB(255, 253, 246)
        pctBox.BorderSizePixel = 0
        pctBox.Font = Enum.Font.FredokaOne
        pctBox.TextSize = 15
        pctBox.TextColor3 = C.GreenDark
        pctBox.ClearTextOnFocus = false
        pctBox.TextXAlignment = Enum.TextXAlignment.Center
        pctBox.Parent = row
        corner(pctBox, 6)
        stroke(pctBox, Color3.fromRGB(204, 174, 128), 1.4)

        local pctSuffix = makeLbl(row, "PctSuffix", UDim2.fromOffset(94, 35), UDim2.fromOffset(90, 24), 14, true, C.WoodLight)
        pctSuffix.Text = "%"
        fitText(pctSuffix, 11, 15)

        local sliderWrap = Instance.new("Frame")
        sliderWrap.Name = "SliderWrap"
        sliderWrap.Position = UDim2.new(0.42, 0, 0.5, -14)
        sliderWrap.Size = UDim2.new(0.58, -198, 0, 28)
        sliderWrap.BackgroundTransparency = 1
        sliderWrap.Parent = row

        local barTrack = Instance.new("Frame")
        barTrack.Position = UDim2.new(0, 0, 0.5, -6)
        barTrack.Size = UDim2.new(1, 0, 0, 12)
        barTrack.ClipsDescendants = true
        barTrack.BackgroundColor3 = Color3.fromRGB(228, 212, 182)
        barTrack.BorderSizePixel = 0
        barTrack.Parent = sliderWrap
        corner(barTrack, 6)
        local barFill = Instance.new("Frame")
        barFill.Size = UDim2.fromScale(math.clamp(getVol(), 0, 1), 1)
        barFill.BackgroundColor3 = Color3.new(1, 1, 1)
        barFill.BorderSizePixel = 0
        barFill.Parent = barTrack
        corner(barFill, 6)
        local bGrad = Instance.new("UIGradient")
        bGrad.Color = ColorSequence.new({
            ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 168, 214)),
            ColorSequenceKeypoint.new(0.5, Color3.fromRGB(142, 224, 255)),
            ColorSequenceKeypoint.new(1, Color3.fromRGB(255, 218, 124)),
        })
        bGrad.Parent = barFill

        local knob = Instance.new("Frame")
        knob.Name = "Knob"
        knob.AnchorPoint = Vector2.new(0.5, 0.5)
        knob.Position = UDim2.new(math.clamp(getVol(), 0, 1), 0, 0.5, 0)
        knob.Size = UDim2.fromOffset(18, 18)
        knob.BackgroundColor3 = Color3.fromRGB(255, 250, 236)
        knob.BorderSizePixel = 0
        knob.ZIndex = 3
        knob.Parent = sliderWrap
        corner(knob, 9)
        stroke(knob, C.Wood, 2)

        local hitBtn = Instance.new("TextButton")
        hitBtn.Name = "Hit"
        hitBtn.Size = UDim2.fromScale(1, 1)
        hitBtn.BackgroundTransparency = 1
        hitBtn.Text = ""
        hitBtn.ZIndex = 4
        hitBtn.Parent = sliderWrap

        local ctrl = Instance.new("Frame")
        ctrl.AnchorPoint = Vector2.new(1, 0.5)
        ctrl.Position = UDim2.new(1, -12, 0.5, 0)
        ctrl.Size = UDim2.fromOffset(174, 34)
        ctrl.BackgroundTransparency = 1
        ctrl.Parent = row

        local minusBtn = makeBtn(ctrl, "Minus", UDim2.fromOffset(34, 34), C.WoodLight, 18)
        minusBtn.Text = "-"
        local plusBtn = makeBtn(ctrl, "Plus", UDim2.fromOffset(34, 34), C.WoodLight, 18)
        plusBtn.Position = UDim2.fromOffset(38, 0)
        plusBtn.Text = "+"
        local muteBtn = makeBtn(ctrl, "Mute", UDim2.fromOffset(96, 36), C.Green, 15)
        muteBtn.Position = UDim2.fromOffset(78, 0)
        fitText(muteBtn, 12, 16)

        local function syncUI()
            local en = getEnabled()
            local v = math.clamp(getVol(), 0, 1)
            local pct = math.round(v * 100)
            barFill.Visible = en and pct > 0
            barFill.Size = UDim2.fromScale(if pct > 0 then math.clamp(v, 0.02, 1) else 0, 1)
            knob.Position = UDim2.new(if en then v else 0, 0, 0.5, 0)
            knob.BackgroundColor3 = if en then Color3.fromRGB(255, 250, 236) else Color3.fromRGB(218, 206, 186)
            if not pctBox:IsFocused() then
                pctBox.Text = tostring(pct)
            end
            pctBox.TextColor3 = if en then C.GreenDark else C.Coral
            pctSuffix.Text = if en then "%" else (if isEn then "% (Muted)" else "% (ปิดเสียง)")
            pctSuffix.TextColor3 = if en then C.WoodLight else C.Coral
            muteBtn.BackgroundColor3 = if en then C.Green else C.Coral
            muteBtn.Text = if en then (if isEn then "ON" else "เปิด") else (if isEn then "OFF" else "ปิด")
        end
        syncUI()

        local dragging = false
        local function applyFromX(screenX: number)
            local w = math.max(1, barTrack.AbsoluteSize.X)
            local rel = math.clamp((screenX - barTrack.AbsolutePosition.X) / w, 0, 1)
            local pct = math.clamp(math.round(rel * 100), 0, 100)
            onChange(pct > 0, pct / 100)
            syncUI()
        end

        hitBtn.InputBegan:Connect(function(input)
            if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
                dragging = true
                applyFromX(input.Position.X)
            end
        end)

        local moveConn = UserInputService.InputChanged:Connect(function(input)
            if not dragging then return end
            if input.UserInputType == Enum.UserInputType.MouseMovement or input.UserInputType == Enum.UserInputType.Touch then
                applyFromX(input.Position.X)
            end
        end)
        local endConn = UserInputService.InputEnded:Connect(function(input)
            if dragging and (input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch) then
                dragging = false
            end
        end)
        row.AncestryChanged:Connect(function(_, parent)
            if not parent then
                dragging = false
                moveConn:Disconnect()
                endConn:Disconnect()
            end
        end)

        pctBox.FocusLost:Connect(function()
            local num = tonumber(pctBox.Text:match("%d+"))
            if num then
                local pct = math.clamp(math.round(num), 0, 100)
                onChange(pct > 0, pct / 100)
            end
            syncUI()
        end)

        minusBtn.Activated:Connect(function()
            local pct = math.max(0, math.round(getVol() * 100) - 1)
            onChange(pct > 0, pct / 100)
            syncUI()
        end)
        plusBtn.Activated:Connect(function()
            local pct = math.min(100, math.round(getVol() * 100) + 1)
            onChange(true, pct / 100)
            syncUI()
        end)
        muteBtn.Activated:Connect(function()
            onChange(not getEnabled(), getVol())
            syncUI()
        end)
    end

    -- 1. AUDIO SECTION
    makeSectionHeader(1, if isEn then "Audio & Farm Music" else "เสียงและเพลงประกอบฟาร์ม", ICONS.MusicNote)
    makeVolumeRow(2, if isEn then "Background Music (BGM)" else "เสียงเพลงประกอบ (BGM)", function() return userSettings.bgmEnabled end, function() return userSettings.bgmVolume end, function(en, vol)
        userSettings.bgmEnabled = en
        userSettings.bgmVolume = vol
        applyAudioSettings()
    end)

    -- Music Track Selector + Skip
    local trackRow = Instance.new("Frame")
    trackRow.Size = UDim2.new(1, 0, 0, 66)
    trackRow.BackgroundColor3 = Color3.fromRGB(255, 250, 238)
    trackRow.BorderSizePixel = 0
    trackRow.LayoutOrder = 3
    trackRow.Parent = modalBody
    corner(trackRow, 12)
    stroke(trackRow, Color3.fromRGB(218, 192, 152), 1.8)

    makeIcon(trackRow, ICONS.MusicNote, 26, UDim2.new(0, 12, 0.5, 0))
    local nowPlayingLbl = makeLbl(trackRow, "NowPlaying", UDim2.fromOffset(44, 6), UDim2.new(1, -310, 0, 54), 15, true, C.Wood)
    fitText(nowPlayingLbl, 12, 16)
    local function refreshTrackLabel()
        local cur = BGM_TRACKS[currentTrackIndex]
        local tName = if isEn then cur.nameEN else cur.nameTH
        nowPlayingLbl.Text = (if isEn then "Track: " else "เพลง: ") .. tName
    end
    refreshTrackLabel()

    local modeBtn = makeBtn(trackRow, "Mode", UDim2.fromOffset(136, 38), C.Blue, 14)
    modeBtn.AnchorPoint = Vector2.new(1, 0.5)
    modeBtn.Position = UDim2.new(1, -126, 0.5, 0)
    attachBtnIcon(modeBtn, ICONS.LoopMode, 18, 8)
    modeBtn.Text = if userSettings.bgmMode == "Auto" then (if isEn then "     Auto" else "     สลับอัตโนมัติ") else (if isEn then "     Loop 1" else "     เล่นซ้ำเพลงนี้")
    fitText(modeBtn, 11, 15)
    modeBtn.Activated:Connect(function()
        userSettings.bgmMode = if userSettings.bgmMode == "Auto" then "Loop" else "Auto"
        if activeBgmSound then
            activeBgmSound.Looped = (userSettings.bgmMode ~= "Auto")
        end
        modeBtn.Text = if userSettings.bgmMode == "Auto" then (if isEn then "     Auto" else "     สลับอัตโนมัติ") else (if isEn then "     Loop 1" else "     เล่นซ้ำเพลงนี้")
    end)

    local skipBtn = makeBtn(trackRow, "Skip", UDim2.fromOffset(108, 38), C.Gold, 14)
    skipBtn.AnchorPoint = Vector2.new(1, 0.5)
    skipBtn.Position = UDim2.new(1, -12, 0.5, 0)
    attachBtnIcon(skipBtn, ICONS.NextTrack, 18, 8)
    skipBtn.Text = if isEn then "     Next" else "     เปลี่ยนเพลง"
    fitText(skipBtn, 11, 15)
    skipBtn.Activated:Connect(function()
        playBgmTrack(currentTrackIndex + 1)
        applyAudioSettings()
        refreshTrackLabel()
    end)

    makeVolumeRow(4, if isEn then "Farm Ambience (Morning Birds)" else "เสียงธรรมชาติ (นกร้องยามเช้า)", function() return userSettings.ambienceEnabled end, function() return userSettings.ambienceVolume end, function(en, vol)
        userSettings.ambienceEnabled = en
        userSettings.ambienceVolume = vol
        applyAudioSettings()
    end)
    makeVolumeRow(5, if isEn then "Sound Effects (SFX)" else "เสียงเอฟเฟกต์ UI / เกม (SFX)", function() return userSettings.sfxEnabled end, function() return userSettings.sfxVolume end, function(en, vol)
        userSettings.sfxEnabled = en
        userSettings.sfxVolume = vol
        applyAudioSettings()
    end)
    makeVolumeRow(6, if isEn then "Limited Pig Sound FX" else "เสียงเอฟเฟกต์หมู Limited (หุ่นยนต์/เลื่อน/เสือ)", function() return userSettings.limitedPigSfx end, function() return userSettings.limitedPigSfxVolume end, function(en, vol)
        userSettings.limitedPigSfx = en
        userSettings.limitedPigSfxVolume = vol
        applyAudioSettings()
    end)

    -- 2. GRAPHICS SECTION
    makeSectionHeader(10, if isEn then "Graphics & Performance" else "กราฟิกและประสิทธิภาพ", ICONS.Sparkles)
    makeToggleRow(11, if isEn then "Lighting & Bloom Effects" else "แสงสีและเอฟเฟกต์ (Bloom & Warm Day)", if isEn then "Turn off for better FPS on mobile" else "ปิดได้หากต้องการความลื่นไหลบนมือถือ", function() return userSettings.lightingFX end, function(v)
        userSettings.lightingFX = v
        applyVisualAndGameplaySettings()
    end)
    makeToggleRow(12, if isEn then "World Shadows" else "เงาในฉาก (Global Shadows)", if isEn then "Dynamic sunlight shadows across the farm" else "แสดงเงาต้นไม้ โรงนา และน้องหมู", function() return userSettings.shadows end, function(v)
        userSettings.shadows = v
        applyVisualAndGameplaySettings()
    end)
    makeToggleRow(13, if isEn then "Battery Saver / Low Particles" else "โหมดประหยัดแบต / ลดเอฟเฟกต์", if isEn then "Fewer particles, decorative lights, shadows & bloom off - smoother on phones" else "ลดอนุภาค ปิดไฟประดับ เงา และแสงฟุ้ง ให้มือถือลื่นขึ้น", function() return userSettings.lowDetail end, function(v)
        userSettings.lowDetail = v
        applyVisualAndGameplaySettings()
    end)

    -- 3. GAMEPLAY & DISPLAY SECTION
    makeSectionHeader(20, if isEn then "Gameplay & Display" else "เกมเพลย์และหน้าจอ", ICONS.Gamepad)

    -- Language Row
    local langRow = Instance.new("Frame")
    langRow.Size = UDim2.new(1, 0, 0, 56)
    langRow.BackgroundColor3 = Color3.fromRGB(255, 250, 238)
    langRow.BorderSizePixel = 0
    langRow.LayoutOrder = 21
    langRow.Parent = modalBody
    corner(langRow, 12)
    stroke(langRow, Color3.fromRGB(218, 192, 152), 1.8)
    local lTitle = makeLbl(langRow, "Title", UDim2.fromOffset(14, 0), UDim2.new(0.45, 0, 1, 0), 17, true, C.Wood)
    lTitle.Font = Enum.Font.FredokaOne
    lTitle.Text = if isEn then "Language / ภาษา" else "ภาษา (Language)"
    fitText(lTitle, 13, 18)
    local btnTH = makeBtn(langRow, "TH", UDim2.fromOffset(96, 38), if not isEn then C.Green else C.WoodLight, 15)
    btnTH.AnchorPoint = Vector2.new(1, 0.5)
    btnTH.Position = UDim2.new(1, -114, 0.5, 0)
    attachBtnIcon(btnTH, ICONS.FlagTH, 22, 10)
    btnTH.Text = "    ไทย"
    fitText(btnTH, 12, 16)
    btnTH.Activated:Connect(function() L10n.SetLanguage(player, "th") end)
    local btnEN = makeBtn(langRow, "EN", UDim2.fromOffset(96, 38), if isEn then C.Green else C.WoodLight, 15)
    btnEN.AnchorPoint = Vector2.new(1, 0.5)
    btnEN.Position = UDim2.new(1, -12, 0.5, 0)
    attachBtnIcon(btnEN, ICONS.FlagEN, 22, 10)
    btnEN.Text = "    EN"
    fitText(btnEN, 12, 16)
    btnEN.Activated:Connect(function() L10n.SetLanguage(player, "en") end)

    -- Camera FOV Row
    local fovRow = Instance.new("Frame")
    fovRow.Size = UDim2.new(1, 0, 0, 58)
    fovRow.BackgroundColor3 = Color3.fromRGB(255, 250, 238)
    fovRow.BorderSizePixel = 0
    fovRow.LayoutOrder = 22
    fovRow.Parent = modalBody
    corner(fovRow, 12)
    stroke(fovRow, Color3.fromRGB(218, 192, 152), 1.8)
    local fTitle = makeLbl(fovRow, "Title", UDim2.fromOffset(14, 0), UDim2.new(0.45, 0, 1, 0), 17, true, C.Wood)
    fTitle.Font = Enum.Font.FredokaOne
    fTitle.Text = if isEn then "Camera FOV" else "มุมมองกล้อง (FOV)"
    fitText(fTitle, 13, 18)
    local fovChoices = { 60, 70, 82 }
    local fovBtns: { [number]: TextButton } = {}
    for idx, fv in ipairs(fovChoices) do
        local fb = makeBtn(fovRow, "FOV" .. tostring(fv), UDim2.fromOffset(66, 38), if userSettings.cameraFOV == fv then C.Blue else C.WoodLight, 15)
        fb.AnchorPoint = Vector2.new(1, 0.5)
        fb.Position = UDim2.new(1, -12 - (3 - idx) * 72, 0.5, 0)
        fb.Text = tostring(fv) .. "°"
        fitText(fb, 12, 16)
        fovBtns[fv] = fb
        fb.Activated:Connect(function()
            userSettings.cameraFOV = fv
            applyVisualAndGameplaySettings()
            for k, b in pairs(fovBtns) do
                b.BackgroundColor3 = if k == fv then C.Blue else C.WoodLight
            end
        end)
    end

    makeToggleRow(23, if isEn then "Show Overhead Badges" else "แสดงป้ายชื่อ / สถานะบนหัว", if isEn then "Toggle VIP / Pig / NPC overhead labels" else "เปิด-ปิดป้ายชื่อบนหัวตัวละคร น้องหมู และ NPC", function() return userSettings.showBadges end, function(v)
        userSettings.showBadges = v
        applyVisualAndGameplaySettings()
    end)

    -- Reset Button
    local resetBtn = makeBtn(modalBody, "ResetSettings", UDim2.new(1, 0, 0, 48), C.Coral, 16)
    resetBtn.LayoutOrder = 30
    attachBtnIcon(resetBtn, ICONS.LoopMode, 20, 14)
    resetBtn.Text = if isEn then "Reset All Settings to Default" else "คืนค่าการตั้งค่าเริ่มต้นทั้งหมด"
    fitText(resetBtn, 12, 17)
    resetBtn.Activated:Connect(function()
        userSettings.bgmEnabled = true
        userSettings.bgmVolume = 0.45
        userSettings.bgmMode = "Auto"
        userSettings.ambienceEnabled = true
        userSettings.ambienceVolume = 0.20
        userSettings.sfxEnabled = true
        userSettings.sfxVolume = 0.70
        userSettings.lightingFX = true
        userSettings.shadows = true
        userSettings.lowDetail = false
        userSettings.limitedPigSfx = true
        userSettings.limitedPigSfxVolume = 0.6
        userSettings.cameraFOV = 70
        userSettings.showBadges = true
        applyAudioSettings()
        applyVisualAndGameplaySettings()
        openSettings()
        showToast(if isEn then "Settings reset to default!" else "คืนค่าการตั้งค่าเริ่มต้นเรียบร้อย!", C.Green)
    end)
end

local openRobuxShop: () -> ()
do
local ROBUX_SHOP_ICONS = {
    VIPPass = "rbxassetid://122827243175357",
    Potion1x = "rbxassetid://130147743497257",
    Potion3x = "rbxassetid://70607747247542",
    Potion5x = "rbxassetid://73732373516182",
}

local ROBUX_BTN_GREEN = "rbxassetid://97911977949297"
local ROBUX_FRAME_IMAGES = {
    Passes = "rbxassetid://95602951640149",
    Potions = "rbxassetid://110742375045530",
    Coins = "rbxassetid://134537444576305",
}

local function makeGlossyBtn(parent: Instance, name: string, pos: UDim2, size: UDim2, text: string, textSize: number, z: number): ImageButton
    local btn = Instance.new("ImageButton")
    btn.Name = name
    btn.Position = pos
    btn.Size = size
    btn.BackgroundTransparency = 1
    btn.Image = ROBUX_BTN_GREEN
    btn.ScaleType = Enum.ScaleType.Fit
    btn.ZIndex = z
    btn.Parent = parent
    local lbl = makeLbl(btn, "Txt", UDim2.fromScale(0.08, 0.08), UDim2.fromScale(0.84, 0.80), textSize, true, Color3.new(1, 1, 1))
    lbl.Font = Enum.Font.FredokaOne
    lbl.TextXAlignment = Enum.TextXAlignment.Center
    lbl.Text = text
    lbl.ZIndex = z + 1
    fitText(lbl, math.max(9, textSize - 4), textSize)
    stroke(lbl, Color3.fromRGB(24, 92, 42), 2.2)
    return btn
end

local robuxShopTab: "Passes" | "Potions" | "Coins" = "Passes"
local robuxBackdrop = Instance.new("Frame")
robuxBackdrop.Name = "RobuxShopBackdrop"
robuxBackdrop.Position = UDim2.fromOffset(-40, -100)
robuxBackdrop.Size = UDim2.new(1, 80, 1, 140)
robuxBackdrop.BackgroundColor3 = Color3.fromRGB(16, 12, 22)
robuxBackdrop.BackgroundTransparency = 0.45
robuxBackdrop.BorderSizePixel = 0
robuxBackdrop.Active = true
robuxBackdrop.Visible = false
robuxBackdrop.ZIndex = 20
robuxBackdrop.Parent = screen

local robuxWoodFrame = Instance.new("Frame")
robuxWoodFrame.Name = "RobuxShopWoodFrame"
robuxWoodFrame.AnchorPoint = Vector2.new(0.5, 0.5)
robuxWoodFrame.Position = UDim2.fromScale(0.5, 0.50)
robuxWoodFrame.Size = UDim2.new(0.86, 0, 0.86, 0)
robuxWoodFrame.BackgroundTransparency = 1
robuxWoodFrame.Active = true
robuxWoodFrame.Visible = false
robuxWoodFrame.ZIndex = 21
robuxWoodFrame.Parent = screen
local rwAspect = Instance.new("UIAspectRatioConstraint")
rwAspect.AspectRatio = 1024 / 753
rwAspect.AspectType = Enum.AspectType.FitWithinMaxSize
rwAspect.Parent = robuxWoodFrame
local rwSize = Instance.new("UISizeConstraint")
rwSize.MinSize = Vector2.new(360, 265)
rwSize.MaxSize = Vector2.new(900, 662)
rwSize.Parent = robuxWoodFrame

local rwBgLayers: { [string]: ImageLabel } = {}
for k, imgId in pairs(ROBUX_FRAME_IMAGES) do
    local bg = Instance.new("ImageLabel")
    bg.Name = "Bg_" .. k
    bg.Size = UDim2.fromScale(1, 1)
    bg.BackgroundTransparency = 1
    bg.Image = imgId
    bg.ScaleType = Enum.ScaleType.Fit
    bg.Visible = (k == "Passes")
    bg.ZIndex = 21
    bg.Parent = robuxWoodFrame
    rwBgLayers[k] = bg
end

task.spawn(function()
    local cp = game:GetService("ContentProvider")
    pcall(function()
        cp:PreloadAsync({
            ROBUX_FRAME_IMAGES.Passes,
            ROBUX_FRAME_IMAGES.Potions,
            ROBUX_FRAME_IMAGES.Coins,
            ROBUX_BTN_GREEN,
            ROBUX_SHOP_ICONS.VIPPass,
            ROBUX_SHOP_ICONS.Potion1x,
            ROBUX_SHOP_ICONS.Potion3x,
            ROBUX_SHOP_ICONS.Potion5x,
        })
    end)
end)

-- Invisible hitboxes aligned to artwork's Close X and 3 Tabs
local rwClose = Instance.new("TextButton")
rwClose.Name = "Close"
rwClose.Position = UDim2.fromScale(0.910, 0.072)
rwClose.Size = UDim2.fromScale(0.068, 0.090)
rwClose.BackgroundTransparency = 1
rwClose.Text = ""
rwClose.ZIndex = 28
rwClose.Parent = robuxWoodFrame

local rwTabPasses = Instance.new("TextButton")
rwTabPasses.Name = "PassesTab"
rwTabPasses.Position = UDim2.fromScale(0.122, 0.205)
rwTabPasses.Size = UDim2.fromScale(0.228, 0.068)
rwTabPasses.BackgroundTransparency = 1
rwTabPasses.Text = ""
rwTabPasses.ZIndex = 26
rwTabPasses.Parent = robuxWoodFrame

local rwTabPotions = Instance.new("TextButton")
rwTabPotions.Name = "PotionsTab"
rwTabPotions.Position = UDim2.fromScale(0.371, 0.205)
rwTabPotions.Size = UDim2.fromScale(0.228, 0.068)
rwTabPotions.BackgroundTransparency = 1
rwTabPotions.Text = ""
rwTabPotions.ZIndex = 26
rwTabPotions.Parent = robuxWoodFrame

local rwTabCoins = Instance.new("TextButton")
rwTabCoins.Name = "CoinsTab"
rwTabCoins.Position = UDim2.fromScale(0.620, 0.205)
rwTabCoins.Size = UDim2.fromScale(0.228, 0.068)
rwTabCoins.BackgroundTransparency = 1
rwTabCoins.Text = ""
rwTabCoins.ZIndex = 26
rwTabCoins.Parent = robuxWoodFrame

local rwSlotLayer = Instance.new("Frame")
rwSlotLayer.Name = "SlotLayer"
rwSlotLayer.Size = UDim2.fromScale(1, 1)
rwSlotLayer.BackgroundTransparency = 1
rwSlotLayer.ZIndex = 24
rwSlotLayer.Parent = robuxWoodFrame

local ROBUX_SLOTS = {
    { x = 0.086, y = 0.325, w = 0.236, h = 0.239 },
    { x = 0.366, y = 0.325, w = 0.237, h = 0.239 },
    { x = 0.646, y = 0.325, w = 0.237, h = 0.239 },
    { x = 0.086, y = 0.632, w = 0.236, h = 0.238 },
    { x = 0.366, y = 0.632, w = 0.237, h = 0.238 },
    { x = 0.646, y = 0.632, w = 0.237, h = 0.238 },
}

closeRobuxShopModal = function()
    robuxBackdrop.Visible = false
    robuxWoodFrame.Visible = false
end

rwClose.Activated:Connect(function()
    if closeRobuxShopModal then closeRobuxShopModal() end
    activeModal = nil
end)

openRobuxShop = function()
    local isEn = lang() == "en"
    modalRenderSeq += 1
    local mySeq = modalRenderSeq
    modal.Visible = false
    activeModal = "RobuxShop"
    robuxBackdrop.Visible = true
    robuxWoodFrame.Visible = true
    for k, bg in pairs(rwBgLayers) do
        bg.Visible = (k == robuxShopTab)
    end

    for _, ch in ipairs(rwSlotLayer:GetChildren()) do
        ch:Destroy()
    end

    if robuxShopTab == "Passes" then
        local vipCfg = GameConfig.VIP
        if vipCfg and type(vipCfg.GamePassId) == "number" and vipCfg.GamePassId > 0 then
            local ownsVip = player:GetAttribute("IsVIP") == true
            if not ownsVip then
                local okOwn, resOwn = pcall(function()
                    return MarketplaceService:UserOwnsGamePassAsync(player.UserId, vipCfg.GamePassId)
                end)
                if okOwn and resOwn then ownsVip = true end
            end
            local vipPriceText = if isEn then "Buy Pass" else "ซื้อ VIP"
            local okInfo, gpInfo = pcall(function()
                return MarketplaceService:GetProductInfo(vipCfg.GamePassId, Enum.InfoType.GamePass)
            end)
            if okInfo and type(gpInfo) == "table" and tonumber(gpInfo.PriceInRobux) and gpInfo.PriceInRobux > 0 then
                vipPriceText = ("%d R$"):format(gpInfo.PriceInRobux)
            end
            if activeModal ~= "RobuxShop" or mySeq ~= modalRenderSeq then return end

            local s = ROBUX_SLOTS[1]
            local card = Instance.new("Frame")
            card.Name = "VIPPassCard"
            card.Position = UDim2.fromScale(s.x, s.y)
            card.Size = UDim2.fromScale(s.w, s.h)
            card.BackgroundColor3 = Color3.fromRGB(255, 238, 152)
            card.BorderSizePixel = 0
            card.ZIndex = 24
            card.Parent = rwSlotLayer
            corner(card, 14)
            stroke(card, Color3.fromRGB(230, 168, 28), 2.4)
            local cg = Instance.new("UIGradient")
            cg.Rotation = 90
            cg.Color = ColorSequence.new({
                ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 246, 186)),
                ColorSequenceKeypoint.new(1, Color3.fromRGB(246, 206, 86)),
            })
            cg.Parent = card

            local vipPill = Instance.new("Frame")
            vipPill.AnchorPoint = Vector2.new(1, 0)
            vipPill.Position = UDim2.new(1, -6, 0, 6)
            vipPill.Size = UDim2.fromOffset(42, 18)
            vipPill.BackgroundColor3 = Color3.fromRGB(224, 148, 24)
            vipPill.BorderSizePixel = 0
            vipPill.ZIndex = 26
            vipPill.Parent = card
            corner(vipPill, 999)
            local vpLbl = makeLbl(vipPill, "VIP", UDim2.fromOffset(0, 0), UDim2.fromScale(1, 1), 11, true, Color3.new(1, 1, 1))
            vpLbl.Font = Enum.Font.FredokaOne
            vpLbl.TextXAlignment = Enum.TextXAlignment.Center
            vpLbl.Text = "VIP"
            vpLbl.ZIndex = 27

            local iconImg = Instance.new("ImageLabel")
            iconImg.AnchorPoint = Vector2.new(0.5, 0)
            iconImg.Position = UDim2.fromScale(0.5, 0.05)
            iconImg.Size = UDim2.fromScale(0.46, 0.44)
            iconImg.BackgroundTransparency = 1
            iconImg.Image = ROBUX_SHOP_ICONS.VIPPass
            iconImg.ScaleType = Enum.ScaleType.Fit
            iconImg.ZIndex = 25
            iconImg.Parent = card

            local vTitle = makeLbl(card, "Title", UDim2.fromScale(0.06, 0.50), UDim2.fromScale(0.88, 0.16), 15, true, Color3.fromRGB(98, 56, 18))
            vTitle.Font = Enum.Font.FredokaOne
            vTitle.TextXAlignment = Enum.TextXAlignment.Center
            vTitle.Text = "VIP Pass"
            vTitle.ZIndex = 25
            fitText(vTitle, 11, 16)

            if ownsVip then
                local ownedBtn = makeGlossyBtn(card, "Owned", UDim2.fromScale(0.5, 0.94), UDim2.fromScale(0.84, 0.25), if isEn then "✓ Owned" else "✓ มีแล้ว", 14, 26)
                ownedBtn.AnchorPoint = Vector2.new(0.5, 1)
            else
                local buyGpBtn = makeGlossyBtn(card, "BuyVIP", UDim2.fromScale(0.5, 0.94), UDim2.fromScale(0.84, 0.25), vipPriceText, 15, 26)
                buyGpBtn.AnchorPoint = Vector2.new(0.5, 1)
                buyGpBtn.Activated:Connect(function()
                    pcall(function()
                        MarketplaceService:PromptGamePassPurchase(player, vipCfg.GamePassId)
                    end)
                end)
            end
        end
    elseif robuxShopTab == "Potions" then
        local ItemReg = require(Shared.Config.ItemRegistry)
        local potionOrder = { "I009", "I014", "I015", "I003" }
        local slotIdx = 0
        for _, id in ipairs(potionOrder) do
            local item = ItemReg[id]
            if type(item) ~= "table" or item.ForSale == false then continue end
            local rPrice = tonumber(item.RobuxPrice) or 0
            if rPrice <= 0 then continue end
            slotIdx += 1
            local s = ROBUX_SLOTS[slotIdx]
            if not s then break end

            local card = Instance.new("Frame")
            card.Name = id
            card.Position = UDim2.fromScale(s.x, s.y)
            card.Size = UDim2.fromScale(s.w, s.h)
            card.BackgroundTransparency = 1
            card.ZIndex = 24
            card.Parent = rwSlotLayer

            local badgeText = if isEn then (item.BadgeEN or "") else (item.BadgeTH or "")
            local hasBadge = badgeText ~= ""
            if hasBadge then
                local badgeBg = Instance.new("Frame")
                badgeBg.Name = "Badge"
                badgeBg.AnchorPoint = Vector2.new(0.5, 0)
                badgeBg.Position = UDim2.fromScale(0.5, 0.04)
                badgeBg.Size = UDim2.fromScale(0.90, 0.13)
                badgeBg.BackgroundColor3 = if item.DiscountPct and item.DiscountPct >= 20
                    then Color3.fromRGB(238, 120, 28)
                    else Color3.fromRGB(246, 152, 36)
                badgeBg.BorderSizePixel = 0
                badgeBg.ZIndex = 26
                badgeBg.Parent = card
                corner(badgeBg, 999)
                local badgeLbl = makeLbl(badgeBg, "Text", UDim2.fromOffset(4, 0), UDim2.new(1, -8, 1, 0), 10, true, C.White)
                badgeLbl.Font = Enum.Font.FredokaOne
                badgeLbl.TextXAlignment = Enum.TextXAlignment.Center
                badgeLbl.Text = badgeText
                badgeLbl.ZIndex = 27
                fitText(badgeLbl, 8, 11)
            end

            local iconImg = Instance.new("ImageLabel")
            iconImg.AnchorPoint = Vector2.new(0.5, 0)
            iconImg.Position = UDim2.fromScale(0.5, if hasBadge then 0.18 else 0.07)
            iconImg.Size = UDim2.fromScale(0.46, if hasBadge then 0.35 else 0.42)
            iconImg.BackgroundTransparency = 1
            iconImg.Image = if id == "I009" then ROBUX_SHOP_ICONS.Potion1x elseif id == "I014" then ROBUX_SHOP_ICONS.Potion3x elseif id == "I015" then ROBUX_SHOP_ICONS.Potion5x else (item.Icon or "")
            iconImg.ScaleType = Enum.ScaleType.Fit
            iconImg.ZIndex = 25
            iconImg.Parent = card

            local iTitle = makeLbl(card, "Title", UDim2.fromScale(0.05, if hasBadge then 0.54 else 0.50), UDim2.fromScale(0.90, 0.15), 13, true, C.Wood)
            iTitle.Font = Enum.Font.FredokaOne
            iTitle.TextXAlignment = Enum.TextXAlignment.Center
            iTitle.Text = if isEn then item.Name else item.TH
            iTitle.ZIndex = 25
            fitText(iTitle, 9, 13)

            local buyBtn = makeGlossyBtn(card, "BuyRobux", UDim2.fromScale(0.5, 0.96), UDim2.fromScale(0.82, 0.22), ("%d R$"):format(rPrice), 14, 26)
            buyBtn.AnchorPoint = Vector2.new(0.5, 1)
            buyBtn.Activated:Connect(function()
                local prodId = tonumber(item.DevProductId) or 0
                if prodId > 0 then
                    pcall(function()
                        MarketplaceService:PromptProductPurchase(player, prodId)
                    end)
                else
                    showToast(if isEn
                        then ("This pack (%d R$) is coming soon!"):format(rPrice)
                        else ("แพ็คนี้ (%d R$) กำลังเตรียมเปิดขายเร็วๆ นี้"):format(rPrice), C.Coral)
                end
            end)
        end
    else
        local soonLbl = makeLbl(rwSlotLayer, "Soon", UDim2.fromScale(0.20, 0.52), UDim2.fromScale(0.60, 0.14), 22, true, C.WoodLight)
        soonLbl.Font = Enum.Font.FredokaOne
        soonLbl.TextXAlignment = Enum.TextXAlignment.Center
        soonLbl.Text = if isEn then "Coin Packs Coming Soon!" else "แพ็คเหรียญกำลังเตรียมเปิดขายเร็วๆ นี้!"
        soonLbl.ZIndex = 26
        fitText(soonLbl, 14, 22)
    end
end

rwTabPasses.Activated:Connect(function()
    if robuxShopTab ~= "Passes" then
        robuxShopTab = "Passes"
        openRobuxShop()
    end
end)
rwTabPotions.Activated:Connect(function()
    if robuxShopTab ~= "Potions" then
        robuxShopTab = "Potions"
        openRobuxShop()
    end
end)
rwTabCoins.Activated:Connect(function()
    if robuxShopTab ~= "Coins" then
        robuxShopTab = "Coins"
        openRobuxShop()
    end
end)
end

local function refreshTexts()
    refreshHudStats()

    for _, lbl in ipairs(fittedLabels) do
        local fMin = lbl:GetAttribute("_FitMin")
        local fMax = lbl:GetAttribute("_FitMax")
        if type(fMin) == "number" and type(fMax) == "number" and lbl.Parent then
            applyFitSize(lbl, fMin, fMax)
        end
    end

    for _, def in ipairs(navDefs) do
        local lbl = navLabels[def.id]
        if lbl then
            lbl.Text = T(def.key)
        end
    end
    navLabels.Leaderboard.Text = T("NavLeaderboard")
    navLabels.Bag.Text = if lang() == "en" then "Bag" else "กระเป๋า"
    navLabels.MyPigs.Text = if lang() == "en" then "My Pigs" else "น้องหมู"
    navLabels.Social.Text = T("NavSocial")
    settingsLbl.Text = if lang() == "en" then "Settings" else "ตั้งค่า"

    btnHelpFeed.Text = T("HelpFeedBtn")
    btnHelpCure.Text = T("HelpCureBtn")
    btnHelpCheer.Text = T("HelpCheerBtn")
    btnBackHome.Text = T("BackHomeBtn")
    if visitingTargetUserId then
        visitTitle.Text = TF("VisitingBanner", visitingTargetName, visitingFarmId)
    end

    if modal.Visible and activeModal then
        if activeModal == "Upgrade" then openUpgradeModal("Upgrade")
        elseif activeModal == "Factory" then openUpgradeModal("Factory")
        elseif activeModal == "Pigdex" then openPigdex()
        elseif activeModal == "Leaderboard" then openLeaderboard(lbCategory, false)
        elseif activeModal == "Social" then openSocial()
        elseif activeModal == "Adventure" then openAdventure()
        elseif activeModal == "Expedition" then openExpedition()
        elseif activeModal == "MyPigs" then openMyPigs(myPigsTab)
        elseif activeModal == "Bag" then openInventory()
        elseif activeModal == "Settings" then openSettings()
        elseif activeModal == "RobuxShop" then openRobuxShop()
        end
    end
end

navButtons.MyFarm.Activated:Connect(function()
    visitBar.Visible = false
    visitingTargetUserId = nil
    if rSocial then pcall(function() rSocial:InvokeServer("TeleportHome") end) end
end)
navButtons.Plaza.Activated:Connect(function()
    visitBar.Visible = false
    visitingTargetUserId = nil
    if rSocial then pcall(function() rSocial:InvokeServer("TeleportPlaza") end) end
end)
navButtons.Upgrade.Activated:Connect(function()
    openUpgradeModal("Upgrade")
end)
navButtons.Pigdex.Activated:Connect(openPigdex)
navButtons.Leaderboard.Activated:Connect(function()
    openLeaderboard(lbCategory, false)
end)
navButtons.Bag.Activated:Connect(openInventory)
navButtons.MyPigs.Activated:Connect(function()
    openMyPigs("Farm")
end)
navButtons.Social.Activated:Connect(openSocial)
navButtons.Adventure.Activated:Connect(openAdventure)
navButtons.Shop.Activated:Connect(openRobuxShop)

settingsBtn.Activated:Connect(openSettings)

-- Responsive Mobile Landscape Scaler & Collapsible Left/Right HUD Panels
local leftScale = Instance.new("UIScale"); leftScale.Parent = leftPanel
local rightScale = Instance.new("UIScale"); rightScale.Parent = rightStack
local setScale = Instance.new("UIScale"); setScale.Parent = settingsWrap
local brScale = Instance.new("UIScale"); brScale.Parent = bottomRight
local leftToggleScale = Instance.new("UIScale"); leftToggleScale.Parent = leftToggleWrap
local rightToggleScale = Instance.new("UIScale"); rightToggleScale.Parent = rightToggleWrap

-- [MobileLayout 2026-12-14] touch-safe zones: keep HUD icons clear of the Roblox jump button,
-- the thumbstick and the top bar on phones/tablets (re-evaluated on viewport / touch-control changes).
local function getTouchZones(vp: Vector2)
    local touch = UserInputService.TouchEnabled
    local hudH = screen.AbsoluteSize.Y
    if hudH <= 0 then hudH = vp.Y - game:GetService("GuiService"):GetGuiInset().Y end
    local small = math.min(vp.X, vp.Y) <= 500
    -- defaults match Roblox's TouchGui layout (small: 70px jump at -95/-90, large: 120px at -170/-210)
    local jumpRight = if small then 95 else 170
    local jumpTop = hudH - (if small then 90 else 210)
    local thumbTop = hudH - (if small then 96 else 190)
    local pg = player:FindFirstChild("PlayerGui")
    local tg = pg and pg:FindFirstChild("TouchGui")
    if tg and tg:IsA("ScreenGui") and tg.Enabled then
        local jb = tg:FindFirstChild("JumpButton", true)
        if jb and jb:IsA("GuiObject") and jb.AbsoluteSize.X > 0 then
            jumpRight = math.max(0, math.floor(screen.AbsoluteSize.X - jb.AbsolutePosition.X))
            jumpTop = jb.AbsolutePosition.Y
        end
        local ts = tg:FindFirstChild("ThumbstickStart", true) or tg:FindFirstChild("ThumbstickFrame", true)
        if ts and ts:IsA("GuiObject") and ts.AbsoluteSize.Y > 0 and ts.AbsolutePosition.Y > hudH * 0.4 then
            thumbTop = math.min(thumbTop, ts.AbsolutePosition.Y)
        end
    end
    return touch, jumpRight, jumpTop, thumbTop, small
end

local function applyHUDLayout(animate: boolean?)
    local cam = workspace.CurrentCamera
    if not cam then return end
    local vp = cam.ViewportSize
    local compact = vp.Y >= 100 and vp.Y < 560
    local touch, jumpRight, _jumpTop, thumbTop = getTouchZones(vp)
    local GuiServiceL = game:GetService("GuiService")
    local tb = GuiServiceL.TopbarInset
    -- settings button: on touch it lives in the free top-bar strip (bottom-left is the thumbstick)
    local function placeSettingsTouch()
        local barH = math.max(tb.Height, 36)
        setScale.Scale = math.clamp((barH - 12) / 54, 0.55, 0.85)
        settingsWrap.AnchorPoint = Vector2.new(0, 0.5)
        settingsWrap.Position = UDim2.new(0, math.max(tb.Min.X, 120) + 6, 0, -math.floor(GuiServiceL:GetGuiInset().Y / 2))
    end

    local leftPos: UDim2
    local leftTogglePos: UDim2
    local rightPos: UDim2
    local brPos: UDim2
    local rightTogglePos: UDim2

    if compact then
        local s = math.clamp(vp.Y / 580, 0.64, 0.84)
        if touch then
            -- left column (icon grid 266 + codes/login rows 84) must end above the thumbstick
            s = math.clamp(math.min(s, (thumbTop - 18) / 350), 0.5, 0.84)
        end
        local ts = math.min(0.92, s + 0.08)
        leftScale.Scale = s
        leftPanel.AnchorPoint = Vector2.new(0, 0)
        leftPos = if leftCollapsed then UDim2.fromOffset(-math.ceil(180 * s) - 24, 10) else UDim2.fromOffset(10, 10)

        leftToggleScale.Scale = ts
        local leftMidY = 10 + math.floor(175 * s)
        leftTogglePos = if leftCollapsed then UDim2.fromOffset(6, leftMidY) else UDim2.fromOffset(math.floor(10 + 166 * s + 6), leftMidY)

        rightScale.Scale = math.min(0.86, s + 0.08)
        rightPos = if rightCollapsed then UDim2.new(1, 260, 0, 10) else UDim2.new(1, -12, 0, 10)

        -- touch: bottom-right icon row sits LEFT of the jump button instead of under it
        local brRight = if touch then jumpRight + 8 else 12
        brScale.Scale = s
        brPos = if rightCollapsed then UDim2.new(1, 380, 1, -10) else UDim2.new(1, -brRight, 1, -10)

        rightToggleScale.Scale = s
        local brMidY = -(10 + math.floor(41 * s))
        local brLeftX = -(brRight + math.floor(342 * s) + 8)
        rightTogglePos = if rightCollapsed then UDim2.new(1, -brRight, 1, brMidY) else UDim2.new(1, brLeftX, 1, brMidY)

        if touch then
            placeSettingsTouch()
        else
            setScale.Scale = math.min(0.90, s + 0.06)
            settingsWrap.AnchorPoint = Vector2.new(0, 1)
            settingsWrap.Position = UDim2.new(0, 10, 1, -10)
        end
    else
        -- touch tablets: lift the left column (grid + codes/login rows end at 0.42H+222) above the thumbstick
        local dy = 0
        if touch then
            local hudH = screen.AbsoluteSize.Y
            local midY = 0.42 * hudH
            dy = math.min(0, (thumbTop - 10) - (midY + 222))
            dy = math.max(dy, 10 - (midY - 132))
            dy = math.floor(dy)
        end
        leftScale.Scale = 1
        leftPanel.AnchorPoint = Vector2.new(0, 0.5)
        leftPos = if leftCollapsed then UDim2.new(0, -210, 0.42, dy) else UDim2.new(0, 16, 0.42, dy)

        leftToggleScale.Scale = 1
        leftTogglePos = if leftCollapsed then UDim2.new(0, 8, 0.42, 44 + dy) else UDim2.new(0, 190, 0.42, 44 + dy)

        rightScale.Scale = 1
        rightPos = if rightCollapsed then UDim2.new(1, 260, 0, 14) else UDim2.new(1, -18, 0, 14)

        local brRight = if touch then jumpRight + 10 else 18
        brScale.Scale = 1
        brPos = if rightCollapsed then UDim2.new(1, 380, 1, -18) else UDim2.new(1, -brRight, 1, -18)

        rightToggleScale.Scale = 1
        rightTogglePos = if rightCollapsed then UDim2.new(1, -brRight, 1, -59) else UDim2.new(1, -(brRight + 352), 1, -59)

        if touch then
            placeSettingsTouch()
        else
            setScale.Scale = 1
            settingsWrap.AnchorPoint = Vector2.new(0, 1)
            settingsWrap.Position = UDim2.new(0, 16, 1, -18)
        end
    end

    leftToggleArrow.Text = if leftCollapsed then "▶" else "◀"
    rightToggleArrow.Text = if rightCollapsed then "◀" else "▶"
    updateLeftToggleDot()

    if animate then
        local ti = TweenInfo.new(0.26, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
        TweenService:Create(leftPanel, ti, { Position = leftPos }):Play()
        TweenService:Create(leftToggleWrap, ti, { Position = leftTogglePos }):Play()
        TweenService:Create(rightStack, ti, { Position = rightPos }):Play()
        TweenService:Create(bottomRight, ti, { Position = brPos }):Play()
        TweenService:Create(rightToggleWrap, ti, { Position = rightTogglePos }):Play()
    else
        leftPanel.Position = leftPos
        leftToggleWrap.Position = leftTogglePos
        rightStack.Position = rightPos
        bottomRight.Position = brPos
        rightToggleWrap.Position = rightTogglePos
    end
end

leftToggleBtn.Activated:Connect(function()
    leftCollapsed = not leftCollapsed
    player:SetAttribute("HudLeftCollapsed", leftCollapsed)
    applyHUDLayout(true)
end)

rightToggleBtn.Activated:Connect(function()
    rightCollapsed = not rightCollapsed
    player:SetAttribute("HudRightCollapsed", rightCollapsed)
    applyHUDLayout(true)
end)

player:GetAttributeChangedSignal("UnreadMailCount"):Connect(updateLeftToggleDot)

task.defer(function()
    local cam = workspace.CurrentCamera
    if cam then
        applyHUDLayout(false)
        cam:GetPropertyChangedSignal("ViewportSize"):Connect(function()
            applyHUDLayout(false)
        end)
    end
    -- [MobileLayout 2026-12-14] re-layout when Roblox's touch controls appear / move
    local pg = player:WaitForChild("PlayerGui")
    local pending = false
    local function relayoutSoon()
        if pending then return end
        pending = true
        task.delay(0.15, function()
            pending = false
            applyHUDLayout(false)
        end)
    end
    local function hookJump(jb: Instance)
        if (jb.Name == "JumpButton" or jb.Name == "ThumbstickStart") and jb:IsA("GuiObject") then
            jb:GetPropertyChangedSignal("AbsolutePosition"):Connect(relayoutSoon)
            jb:GetPropertyChangedSignal("AbsoluteSize"):Connect(relayoutSoon)
            relayoutSoon()
        end
    end
    for _, d in ipairs(pg:GetDescendants()) do hookJump(d) end
    pg.DescendantAdded:Connect(hookJump)
    game:GetService("GuiService"):GetPropertyChangedSignal("TopbarInset"):Connect(relayoutSoon)
    UserInputService:GetPropertyChangedSignal("TouchEnabled"):Connect(relayoutSoon)
end)

modalClose.Activated:Connect(closeModal)
UserInputService.InputBegan:Connect(function(input)
    if input.KeyCode == Enum.KeyCode.Escape or input.KeyCode == Enum.KeyCode.ButtonB then
        closeModal()
    end
end)

-- Visiting Bar actions
local function doSocialAction(action: string)
    if not visitingTargetUserId or not rSocial then return end
    local cok, sok, res = pcall(function() return rSocial:InvokeServer(action, visitingTargetUserId) end)
    if cok and sok and res then
        if res.Capped then -- [EconomyBalance 2026-12-13] ครบเพดานเหรียญช่วยเพื่อนรายวัน
            showToast(TF("SocialDailyCapReached", res.DailyCap or 1500), C.Wood)
        elseif action == "HelpFeed" then
            showToast(TF("SocialHelpFeedOk", res.TargetName, res.Reward), C.Green)
        elseif action == "HelpCure" then
            showToast(TF("SocialHelpCureOk", res.TargetName, res.Reward), C.Green)
        elseif action == "HelpCheer" then
            showToast(TF("SocialHelpCheerOk", res.TargetName, res.Reward), C.Purple)
        end
    else
        local err = tostring(res or "Unavailable")
        if string.sub(err, 1, 9) == "Cooldown:" then
            showToast(TF("SocialCooldown", tonumber(string.sub(err, 10)) or 5), C.Wood)
        elseif err == "NoSickPig" then
            showToast(T("SocialNoSickPig"), C.Wood)
        else
            showToast(T(err), C.Coral)
        end
    end
end

btnHelpFeed.Activated:Connect(function() doSocialAction("HelpFeed") end)
btnHelpCure.Activated:Connect(function() doSocialAction("HelpCure") end)
btnHelpCheer.Activated:Connect(function() doSocialAction("HelpCheer") end)
btnBackHome.Activated:Connect(function()
    visitBar.Visible = false
    visitingTargetUserId = nil
    if rSocial then pcall(function() rSocial:InvokeServer("TeleportHome") end) end
end)

-- World ProximityPrompt hooks (Factory, Mr. Celebration, Adventure Portal)
ProximityPromptService.PromptTriggered:Connect(function(prompt, who)
    if who ~= player then return end
    if prompt.Name == "FactoryPrompt" then
        openUpgradeModal("Factory")
    elseif prompt.Name == "CraftingPrompt" then
        openCraftingModal()
    elseif prompt.Name == "FarmhouseUpgradePrompt" then
        openUpgradeModal("Upgrade")
    elseif prompt.Name == "AdventurePortalPrompt" then
        openAdventure()
    elseif prompt.Name == "ActivatePigShower" then
        -- Cute R15 valve-turning hand animation via CareAnimationController (Stepped post-Animator)!
        local tgtPos = if prompt.Parent and prompt.Parent:IsA("Attachment") then prompt.Parent.WorldPosition
            elseif prompt.Parent and prompt.Parent:IsA("BasePart") then prompt.Parent.Position
            else nil
        local ctrlFolder = player:FindFirstChild("PlayerScripts") and player.PlayerScripts:FindFirstChild("Controllers")
        local careMod = ctrlFolder and ctrlFolder:FindFirstChild("CareAnimationController")
        if careMod and careMod:IsA("ModuleScript") then
            local okCare, careAnim = pcall(require, careMod)
            if okCare and careAnim and careAnim.PlayPlayerAction then
                careAnim.PlayPlayerAction("ValveTurn", tgtPos)
            end
        end
    end
end)

-- Real-time Social Notifications
if rSocialNotify then
    rSocialNotify.OnClientEvent:Connect(function(key: string, a: any, b: any)
        local color = if key == "SocialAlertHelped" then C.Green else C.Coral
        showToast(TF(key, a, b), color)
    end)
end

-- Real-time Factory Job Completion Toast
task.spawn(function()
    local rFactoryJobFinished = Remotes:WaitForChild("FactoryJobFinished", 15)
    if rFactoryJobFinished and rFactoryJobFinished:IsA("RemoteEvent") then
        rFactoryJobFinished.OnClientEvent:Connect(function(jobData: any)
            if type(jobData) ~= "table" then return end
            local isEn = lang() == "en"
            local jName = tostring(jobData.Name or "Pig")
            local jPayout = tonumber(jobData.Payout) or 0
            local jWeight = tonumber(jobData.Weight)
            local msg = if jWeight
                then (if isEn
                    then ("Factory finished %s (%.1f kg): +%s Coins!"):format(jName, jWeight, formatNumber(jPayout))
                    else ("โรงงานแปรรูป %s (%.1f กก.) เสร็จแล้ว! +%s เหรียญ"):format(jName, jWeight, formatNumber(jPayout)))
                else (if isEn
                    then ("Factory finished %s: +%s Coins!"):format(jName, formatNumber(jPayout))
                    else ("โรงงานแปรรูป %s เสร็จแล้ว! +%s เหรียญ"):format(jName, formatNumber(jPayout)))
            showToast(msg, C.Green)
            if modal.Visible and activeModal == "Factory" then
                openUpgradeModal("Factory")
            end
        end)
    end
end)

-- Attribute listeners
screen.DescendantAdded:Connect(applyLangFont)

player:GetAttributeChangedSignal("Coins"):Connect(refreshHudStats)
player:GetAttributeChangedSignal("CandyCanes"):Connect(refreshHudStats)
player:GetAttributeChangedSignal("PigUILanguage"):Connect(function()
    for _, d in ipairs(screen:GetDescendants()) do applyLangFont(d) end
    refreshTexts()
end)
player:GetAttributeChangedSignal("FarmLevel"):Connect(refreshHudStats)
player:GetAttributeChangedSignal("PigCount"):Connect(refreshHudStats)
player:GetAttributeChangedSignal("StoredPigCount"):Connect(refreshHudStats)
player:GetAttributeChangedSignal("FarmCapacity"):Connect(refreshHudStats)

for _, d in ipairs(screen:GetDescendants()) do applyLangFont(d) end
refreshTexts()

