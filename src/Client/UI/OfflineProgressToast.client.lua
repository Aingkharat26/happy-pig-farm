--!strict
--[[ [OfflineProgress 2026-12-15] แจ้งผลครั้งเดียวหลังเข้าเกม: ระหว่างที่ผู้เล่นไม่อยู่ หมูโตขึ้นกี่ตัว / คลอดลูกกี่ตัว
     Server: PigDataStore (Remotes.OfflineProgressSummary RemoteFunction, คืนค่าได้ครั้งเดียว)
     Theme: Cozy Valley (cream panel + wood stroke) ตาม GEMINI.md ]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local PIG_ICON = "rbxassetid://124662608575886" -- generated Pig icon (assets/ui/coop_booth)
local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local okL10n, L10n = pcall(require, Shared:WaitForChild("Config"):WaitForChild("Localization"))

local function isEn(): boolean
    return okL10n and L10n.GetLanguage(player) == "en"
end

local function findRemote(): RemoteFunction?
    local remotes = ReplicatedStorage:WaitForChild("Remotes", 30)
    local fn = remotes and remotes:WaitForChild("OfflineProgressSummary", 30)
        or ReplicatedStorage:FindFirstChild("OfflineProgressSummary")
    return if fn and fn:IsA("RemoteFunction") then fn else nil
end

local function loadingVisible(): boolean
    local g = playerGui:FindFirstChild("HappyPigLoadingScreen")
    if not g or not g:IsA("ScreenGui") or not g.Enabled then return false end
    for _, child in g:GetChildren() do
        if child:IsA("GuiObject") and child.Visible then return true end
    end
    return false
end

local function duration(sec: number, en: boolean): string
    sec = math.max(0, math.floor(sec))
    local h, m = sec // 3600, (sec % 3600) // 60
    if en then
        return if h > 0 then ("%dh %dm"):format(h, m) else ("%dm"):format(math.max(1, m))
    end
    return if h > 0 then ("%d ชม. %d นาที"):format(h, m) else ("%d นาที"):format(math.max(1, m))
end

local function show(summary: {[string]: any})
    local en = isEn()
    local grown = tonumber(summary.Grown) or 0
    local piglets = tonumber(summary.Piglets) or 0
    local seconds = tonumber(summary.Seconds) or 0
    local title = if en then ("While you were away (%s)"):format(duration(seconds, en))
        else ("ระหว่างที่คุณไม่อยู่ (%s)"):format(duration(seconds, en))
    local parts = {}
    if grown > 0 then table.insert(parts, if en then ("%d pig(s) grew up"):format(grown) else ("หมูโตขึ้น %d ตัว"):format(grown)) end
    -- [PlayerBirth 2026-12-19] ครรภ์ที่ครบตอนออฟไลน์ไม่คลอดเองแล้ว: แจ้งให้ผู้เล่นไปกดที่แม่หมู
    local births = tonumber(summary.Births) or 0
    if piglets > 0 then table.insert(parts, if en then ("%d mother pig(s) ready to give birth - tap her!"):format(math.max(1, births)) else ("แม่หมู %d ตัวพร้อมคลอด กดที่หมูเพื่อคลอด"):format(math.max(1, births))) end
    if #parts == 0 then table.insert(parts, if en then "Your pigs kept growing!" else "หมูเติบโตต่อระหว่างที่คุณไม่อยู่") end
    if summary.Capped then table.insert(parts, if en then "(max 48h counted)" else "(นับสูงสุด 48 ชม.)") end

    local screen = Instance.new("ScreenGui")
    screen.Name = "OfflineProgressToast"
    screen.ResetOnSpawn = false
    screen.DisplayOrder = 62
    screen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling

    local panel = Instance.new("Frame")
    panel.Name = "Panel"
    panel.AnchorPoint = Vector2.new(0.5, 0)
    panel.Position = UDim2.new(0.5, 0, 0, -120)
    panel.Size = UDim2.new(0.92, 0, 0, 76)
    panel.BackgroundColor3 = Color3.fromRGB(255, 246, 224)
    panel.BorderSizePixel = 0
    panel.Parent = screen
    local sizeLimit = Instance.new("UISizeConstraint")
    sizeLimit.MaxSize = Vector2.new(420, 76)
    sizeLimit.Parent = panel
    local fit = Instance.new("UIScale")
    fit.Name = "FitScale"
    fit.Parent = panel
    local function refit()
        fit.Scale = math.clamp(math.min(1, screen.AbsoluteSize.Y / 420), 0.72, 1)
    end
    refit()
    screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(refit)
    local c = Instance.new("UICorner"); c.CornerRadius = UDim.new(0, 14); c.Parent = panel
    local s = Instance.new("UIStroke"); s.Color = Color3.fromRGB(132, 74, 34); s.Thickness = 3; s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border; s.Parent = panel
    local g = Instance.new("UIGradient")
    g.Color = ColorSequence.new(Color3.fromRGB(255, 246, 224), Color3.fromRGB(246, 230, 198))
    g.Rotation = 90
    g.Parent = panel
    local pad = Instance.new("UIPadding")
    pad.PaddingLeft = UDim.new(0, 14); pad.PaddingRight = UDim.new(0, 14)
    pad.PaddingTop = UDim.new(0, 8); pad.PaddingBottom = UDim.new(0, 8)
    pad.Parent = panel

    local function label(text: string, y: number, h: number, color: Color3, maxSize: number, font: Enum.Font)
        local l = Instance.new("TextLabel")
        l.BackgroundTransparency = 1
        l.Position = UDim2.new(0, 62, y, 0)
        l.Size = UDim2.new(1, -62, h, 0)
        l.Text = text
        l.TextColor3 = color
        l.Font = font
        l.TextScaled = true
        l.TextWrapped = true
        l.TextTruncate = Enum.TextTruncate.AtEnd
        local lim = Instance.new("UITextSizeConstraint"); lim.MaxTextSize = maxSize; lim.MinTextSize = 10; lim.Parent = l
        l.Parent = panel
        return l
    end
    -- [BagBreedUI 2026-12-15] generated pig image icon (no emoji in game)
    local icon = Instance.new("ImageLabel")
    icon.Name = "PigIcon"
    icon.AnchorPoint = Vector2.new(0, 0.5)
    icon.Position = UDim2.new(0, 0, 0.5, 0)
    icon.Size = UDim2.fromOffset(54, 54)
    icon.BackgroundTransparency = 1
    icon.Image = PIG_ICON
    icon.ScaleType = Enum.ScaleType.Fit
    icon.Parent = panel
    label(title, 0, 0.48, Color3.fromRGB(72, 38, 16), 19, Enum.Font.GothamBlack)
    label(table.concat(parts, "  •  "), 0.52, 0.48, Color3.fromRGB(132, 86, 48), 17, Enum.Font.GothamBold)

    screen.Parent = playerGui
    local info = TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out)
    TweenService:Create(panel, info, {Position = UDim2.new(0.5, 0, 0, 72)}):Play()
    task.delay(7, function()
        local out = TweenService:Create(panel, TweenInfo.new(0.3), {Position = UDim2.new(0.5, 0, 0, -120)})
        out:Play()
        out.Completed:Wait()
        screen:Destroy()
    end)
end

task.spawn(function()
    local fn = findRemote()
    if not fn then return end
    -- session อาจยังโหลดไม่เสร็จตอน client เริ่ม: ลองใหม่ทุก 2 วิ (สูงสุด ~90 วิ)
    for _ = 1, 45 do
        local ok, summary = pcall(function() return fn:InvokeServer() end)
        if ok and summary == false then return end
        if ok and type(summary) == "table" then
            -- รอจนผู้เล่นผ่านหน้า Loading (HappyPigLoadingScreen) ก่อน ไม่งั้นป้ายจะโชว์ใต้หน้า Loading แล้วหายไป (สูงสุด 5 นาที)
            local started = os.clock()
            while loadingVisible() and os.clock() - started < 300 do task.wait(0.5) end
            task.wait(2)
            show(summary)
            return
        end
        task.wait(2)
    end
end)
