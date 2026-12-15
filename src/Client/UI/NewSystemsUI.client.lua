--!strict
--[[ [NewSystems 2026-12-13] UI for: 7-day login streak (popup on join + HUD tile) and NPC order board
     (ProximityPrompt "NPCOrderBoardPrompt" on CommunityPlaza.NPCOrderBoard).
     Weekly leaderboards live in GameHUD's Leaderboard modal (second tab row).
     Studio path: StarterPlayer.StarterPlayerScripts.UI.NewSystemsUI (LocalScript)

     [v574 HUD 2026-12-13] OrdersTile removed from the HUD (orders open from the plaza board prompt only).
       LoginTile sits at x=88 inside LoginOrdersRow (next to the Mail tile of CodesAndMailRow) and follows
       HappyPigGameHUD.LeftIconMenu's UIScale + position (collapse tween, compact phones, touch tablets).
     [LoginRedesign 2026-12-15] 7-Day Login window redesigned in the Cozy Valley warm wood & cream theme:
       honey header bar + streak pill, streak progress bar, landscape = 3x2 Day 1-6 grid + tall Day 7 hero card,
       portrait/narrow (< 540px wide) = scrolling 2-column grid + full-width Day 7 hero, sticky 3D Claim CTA.
       The window is laid out at a logical size and shrunk with a UIScale on short phones (like GameHUD's
       fitModalToScreen); desktop / tablet keep scale 1. ]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local ProximityPromptService = game:GetService("ProximityPromptService")
local GuiService = game:GetService("GuiService")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local L10n = require(Shared.Config.Localization)
local ItemRegistry = require(Shared.Config.ItemRegistry)
local BreedRegistry = require(Shared.Config.PigBreedRegistry)
local Cfg = require(Shared.Config.NewSystemsConfig)
local GameIcons = require(Shared.Config.GameIcons)
local rLogin = Remotes:WaitForChild("DailyLoginAction", 30) :: RemoteFunction?
local rOrders = Remotes:WaitForChild("NPCOrderAction", 30) :: RemoteFunction?
local _ = BreedRegistry

local function rgb(r: number, g: number, b: number): Color3 return Color3.fromRGB(r, g, b) end

-- Cozy Valley palette (GEMINI.md Rule 3: warm wood & cream, never dark/black)
local C = {
    Panel1 = rgb(255, 246, 224), Panel2 = rgb(246, 230, 198), WoodStroke = rgb(132, 74, 34),
    Parchment = rgb(246, 230, 198), Tan = rgb(184, 132, 78),
    Card = rgb(255, 252, 244), Text = rgb(72, 38, 16), Text2 = rgb(132, 86, 48),
    Honey1 = rgb(246, 174, 52), Honey2 = rgb(224, 128, 32), HoneyStroke = rgb(168, 92, 24),
    Close = rgb(224, 68, 76),
    Green = rgb(46, 146, 84), GreenDark = rgb(30, 104, 56), Gold = rgb(218, 128, 22), GoldGlow = rgb(236, 160, 20),
    Coral = rgb(218, 72, 68), Muted = rgb(162, 146, 130), Blue = rgb(48, 138, 214), White = rgb(255, 252, 244),
    Rose1 = rgb(236, 92, 104), Rose2 = rgb(198, 58, 86), RoseGold = rgb(206, 112, 84),
}
-- legacy aliases used by the order board
local CW = { Cream = C.Card, Wood = C.Text, WoodLight = C.Text2 }

local function isEn(): boolean return L10n.GetLanguage(player) == "en" end
local function tx(th: string, en: string): string return if isEn() then en else th end

local function corner(i: Instance, r: number) local u = Instance.new("UICorner"); u.CornerRadius = UDim.new(0, r); u.Parent = i end
local function stroke(i: Instance, c: Color3, t: number): UIStroke
    local s = Instance.new("UIStroke"); s.Color = c; s.Thickness = t; s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border; s.Parent = i
    return s
end
local function textStroke(i: Instance, c: Color3, t: number): UIStroke
    local s = Instance.new("UIStroke"); s.Color = c; s.Thickness = t; s.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual; s.Parent = i
    return s
end
local function grad(i: Instance, c0: Color3, c1: Color3, rot: number?): UIGradient
    local g = Instance.new("UIGradient"); g.Color = ColorSequence.new(c0, c1); g.Rotation = rot or 90; g.Parent = i
    return g
end
local function pad(i: Instance, t: number, b: number, l: number, r: number)
    local p = Instance.new("UIPadding")
    p.PaddingTop = UDim.new(0, t); p.PaddingBottom = UDim.new(0, b); p.PaddingLeft = UDim.new(0, l); p.PaddingRight = UDim.new(0, r)
    p.Parent = i
end
local function textLimit(l: Instance, mn: number, mx: number)
    local lim = l:FindFirstChildOfClass("UITextSizeConstraint") or Instance.new("UITextSizeConstraint")
    lim.MinTextSize = mn; lim.MaxTextSize = math.max(mn, mx); lim.Parent = l
end
local function sheen(parent: Instance, r: number?, z: number?): Frame
    local s = Instance.new("Frame")
    s.Name = "Sheen"; s.Position = UDim2.fromOffset(5, 3); s.Size = UDim2.new(1, -10, 0.36, 0)
    s.BackgroundColor3 = Color3.new(1, 1, 1); s.BackgroundTransparency = 0.62; s.BorderSizePixel = 0
    s.ZIndex = z or 1; s.Active = false; s.Parent = parent
    corner(s, r or 12)
    local g = Instance.new("UIGradient"); g.Rotation = 90
    g.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.15), NumberSequenceKeypoint.new(1, 1) })
    g.Parent = s
    return s
end
local function lbl(parent: Instance, text: string, pos: UDim2, size: UDim2, ts: number, col: Color3?, xa: Enum.TextXAlignment?): TextLabel
    local l = Instance.new("TextLabel")
    l.BackgroundTransparency = 1; l.Position = pos; l.Size = size; l.Text = text
    l.TextColor3 = col or C.Text; l.Font = Enum.Font.GothamBold; l.TextScaled = true
    l.TextXAlignment = xa or Enum.TextXAlignment.Left; l.TextWrapped = true
    l.TextTruncate = Enum.TextTruncate.AtEnd
    textLimit(l, 10, ts)
    l.Parent = parent
    return l
end
local function btn(parent: Instance, text: string, pos: UDim2, size: UDim2, bg: Color3, ts: number?): TextButton
    local b = Instance.new("TextButton")
    b.Position = pos; b.Size = size; b.BackgroundColor3 = bg; b.Text = text; b.AutoButtonColor = true
    b.TextColor3 = Color3.new(1, 1, 1); b.Font = Enum.Font.GothamBlack; b.TextScaled = true; b.BorderSizePixel = 0
    textLimit(b, 10, ts or 18)
    corner(b, 10); stroke(b, C.WoodStroke, 2)
    textStroke(b, rgb(72, 38, 16), 1.2)
    pad(b, 2, 2, 8, 8)
    b.Parent = parent
    return b
end
local function icon(parent: Instance, id: string?, pos: UDim2, sz: number): ImageLabel
    local im = Instance.new("ImageLabel")
    im.BackgroundTransparency = 1; im.Image = id or ""; im.Position = pos; im.Size = UDim2.fromOffset(sz, sz)
    im.ScaleType = Enum.ScaleType.Fit; im.Parent = parent
    return im
end
local function pulse(s: UIStroke, toThickness: number)
    TweenService:Create(s, TweenInfo.new(0.75, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), { Thickness = toThickness }):Play()
end
local function fmt(n: number): string
    local s = tostring(math.floor(n))
    local out = s:reverse():gsub("(%d%d%d)", "%1,"):reverse()
    return (out:gsub("^,", ""))
end
local function mmss(sec: number): string
    sec = math.max(0, math.floor(sec))
    if sec >= 3600 then return ("%d:%02d:%02d"):format(sec // 3600, (sec % 3600) // 60, sec % 60) end
    return ("%d:%02d"):format(sec // 60, sec % 60)
end
local function itemName(id: string): string
    local it = ItemRegistry[id]
    if not it then return id end
    return if isEn() then it.Name else (it.TH or it.Name)
end

local screen = Instance.new("ScreenGui")
screen.Name = "NewSystemsUI"; screen.ResetOnSpawn = false; screen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
screen.DisplayOrder = 27; screen.Parent = playerGui

-- toast (cream / wood, matches the HUD)
local toast = Instance.new("TextLabel")
toast.Name = "Toast"; toast.AnchorPoint = Vector2.new(0.5, 0); toast.Position = UDim2.new(0.5, 0, 0, 70)
toast.Size = UDim2.new(0.9, 0, 0, 46); toast.BackgroundColor3 = C.Panel1; toast.TextColor3 = C.Text; toast.Font = Enum.Font.GothamBold
toast.TextScaled = true; toast.TextWrapped = true; toast.Visible = false; toast.ZIndex = 80; toast.Parent = screen
corner(toast, 12); stroke(toast, C.WoodStroke, 2.4)
do
    textLimit(toast, 10, 17); pad(toast, 4, 4, 12, 12)
    local m = Instance.new("UISizeConstraint"); m.MaxSize = Vector2.new(460, 46); m.Parent = toast
end
local toastSeq = 0
local function showToast(msg: string)
    toastSeq += 1
    local my = toastSeq
    toast.Text = msg; toast.Visible = true
    task.delay(3.5, function() if toastSeq == my then toast.Visible = false end end)
end

local ERR = {
    AlreadyClaimed = { "วันนี้รับไปแล้ว พรุ่งนี้มาใหม่นะ!", "Already claimed today. Come back tomorrow!" },
    DailyCap = { "วันนี้ส่งออร์เดอร์ครบ 15 ครั้งแล้ว", "You finished 15 orders today." },
    InStorage = { "หมูอยู่ในโกดัง นำออกมาก่อน", "That pig is in storage." },
    NotAdult = { "หมูยังไม่โตเต็มวัย", "Pig is not an adult yet." },
    TooLight = { "น้ำหนักหมูยังไม่ถึงที่ลูกค้าสั่ง", "Pig is too light for this order." },
    TooNew = { "ต้องเลี้ยงหมูตัวนี้อย่างน้อย 10 นาทีก่อน", "You must own this pig for at least 10 minutes." },
    WrongBreed = { "สายพันธุ์ไม่ตรงกับออร์เดอร์", "Wrong breed for this order." },
    BreedReserved = { "หมูกำลังผสมพันธุ์/ตั้งท้อง", "Pig is busy breeding." },
    OnExpedition = { "หมูกำลังออกสำรวจ", "Pig is on an expedition." },
    PigLocked = { "หมูตัวนี้ถูกล็อก ปลดล็อกก่อนส่งออเดอร์", "This pig is locked. Unlock it before delivering." }, -- [PigLock 2026-12-15]
    LastPig = { "ส่งหมูตัวสุดท้ายไม่ได้", "You can't deliver your last pig." },
    Wait = { "ช้าลงหน่อยนะ", "Please wait a moment." },
}
local function errText(code: any): string
    local c = tostring(code or "Unavailable")
    if c:sub(1, 9) == "Cooldown:" then
        return tx("รีเฟรชได้อีกครั้งใน ", "Refresh again in ") .. mmss(tonumber(c:sub(10)) or 0)
    end
    local e = ERR[c]
    if e then return tx(e[1], e[2]) end
    return tx("ทำไม่ได้ตอนนี้ (" .. c .. ")", "Not available (" .. c .. ")")
end

-- ============================================================ HUD tile (LoginTile only, v574)
-- LoginOrdersRow keeps its name so HudLayoutGuard can hide it under open panels / keep banners clear.
local ROW_GAP = 6
local row = Instance.new("Frame")
row.Name = "LoginOrdersRow"; row.Position = UDim2.new(0, 16, 0.42, 138); row.Size = UDim2.fromOffset(166, 84)
row.BackgroundTransparency = 1; row.Parent = screen
local rowScale = Instance.new("UIScale"); rowScale.Name = "FitScale"; rowScale.Scale = 1; rowScale.Parent = row

local TILE_TOP, TILE_BOT, TILE_BORDER = rgb(255, 251, 238), rgb(248, 234, 202), rgb(164, 118, 78)
local function tile(name: string, x: number, iconId: string): (TextButton, TextLabel, Frame)
    local wrap = Instance.new("Frame")
    wrap.Name = name; wrap.Position = UDim2.fromOffset(x, 0); wrap.Size = UDim2.fromOffset(78, 82)
    wrap.BackgroundColor3 = TILE_BOT:Lerp(TILE_BORDER, 0.34); wrap.BorderSizePixel = 0; wrap.ClipsDescendants = true
    wrap.Parent = row
    corner(wrap, 18); stroke(wrap, TILE_BORDER, 2.4)
    local b = Instance.new("TextButton")
    b.Name = "Button"; b.Size = UDim2.new(1, 0, 1, -4); b.BackgroundColor3 = Color3.new(1, 1, 1); b.Text = ""
    b.AutoButtonColor = false; b.BorderSizePixel = 0; b.ClipsDescendants = true; b.ZIndex = 2; b.Parent = wrap
    corner(b, 16)
    local g = Instance.new("UIGradient"); g.Rotation = 90
    g.Color = ColorSequence.new({
        ColorSequenceKeypoint.new(0, TILE_TOP),
        ColorSequenceKeypoint.new(0.7, TILE_BOT),
        ColorSequenceKeypoint.new(1, TILE_BOT:Lerp(TILE_BORDER, 0.12)),
    })
    g.Parent = b
    sheen(b, 12, 3)
    local im = icon(b, iconId, UDim2.new(0.5, 0, 0.38, 0), 44)
    im.Name = "Icon"; im.AnchorPoint = Vector2.new(0.5, 0.5); im.ZIndex = 6
    local cap = Instance.new("TextLabel")
    cap.Name = "Label"; cap.AnchorPoint = Vector2.new(0.5, 1); cap.Position = UDim2.new(0.5, 0, 1, -3)
    cap.Size = UDim2.new(1, -6, 0, 22); cap.BackgroundTransparency = 1; cap.TextColor3 = rgb(68, 34, 16)
    cap.Font = Enum.Font.GothamBlack; cap.TextScaled = true; cap.TextTruncate = Enum.TextTruncate.AtEnd; cap.Text = ""; cap.ZIndex = 7
    cap.Parent = b
    textLimit(cap, 13, 22)
    textStroke(cap, Color3.new(1, 1, 1), 2.6)
    -- press feedback (face dips onto the lip)
    b.MouseButton1Down:Connect(function() b.Position = UDim2.fromOffset(0, 2) end)
    b.MouseButton1Up:Connect(function() b.Position = UDim2.fromOffset(0, 0) end)
    b.MouseLeave:Connect(function() b.Position = UDim2.fromOffset(0, 0) end)
    -- unread dot lives on the row (the tile wrap clips its children)
    local badge = Instance.new("Frame")
    badge.Name = name .. "Badge"; badge.AnchorPoint = Vector2.new(1, 0); badge.Position = UDim2.fromOffset(x + 78 + 5, -5)
    badge.Size = UDim2.fromOffset(20, 20); badge.BackgroundColor3 = rgb(242, 46, 58); badge.Visible = false; badge.ZIndex = 8
    badge.Parent = row
    corner(badge, 10); stroke(badge, Color3.new(1, 1, 1), 2)
    return b, cap, badge
end
local loginBtn, loginCap, loginBadge = tile("LoginTile", 88, GameIcons.Daily)

local function applyCaptionLang()
    local en = isEn()
    loginCap.Text = tx("ล็อกอิน", "Login")
    loginCap.Font = if en then Enum.Font.FredokaOne else Enum.Font.GothamBlack
    if en then textLimit(loginCap, 12, 18) else textLimit(loginCap, 13, 22) end
end
applyCaptionLang()

-- follow HappyPigGameHUD.LeftIconMenu (UIScale + position): the row sits right under the icon grid,
-- exactly where RewardsAndAdminUI.CodesAndMailRow is (Mail at x=0, Login at x=88).
local function findGui(gui: string, name: string): GuiObject?
    local g = playerGui:FindFirstChild(gui)
    local o = g and g:FindFirstChild(name)
    if o and o:IsA("GuiObject") then return o end
    return nil
end
local function syncRow()
    local lp = findGui("HappyPigGameHUD", "LeftIconMenu")
    local codes = findGui("RewardsAndAdminUI", "CodesAndMailRow")
    local base = screen.AbsolutePosition
    if lp then
        local sc = lp:FindFirstChildOfClass("UIScale")
        local s = if sc then sc.Scale else 1
        rowScale.Scale = s
        row.AnchorPoint = Vector2.zero
        if codes then
            local p = codes.AbsolutePosition - base
            row.Position = UDim2.fromOffset(math.floor(p.X + 0.5), math.floor(p.Y + 0.5))
        else
            local p = lp.AbsolutePosition - base
            row.Position = UDim2.fromOffset(math.floor(p.X + 0.5), math.floor(p.Y + lp.AbsoluteSize.Y + ROW_GAP * s + 0.5))
        end
    else
        -- safe fallback: GameHUD layout constants (grid centred at 0.42H, 265px tall)
        local vpY = screen.AbsoluteSize.Y
        if vpY > 0 and vpY < 520 then
            local s = math.clamp(vpY / 580, 0.5, 0.84)
            rowScale.Scale = s
            row.Position = UDim2.fromOffset(10, math.floor(10 + (265 + ROW_GAP) * s))
        else
            rowScale.Scale = 1
            row.Position = UDim2.new(0, 16, 0.42, 138)
        end
    end
end
syncRow()
screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(syncRow)

local hookedAnchors: { [Instance]: boolean } = {}
local function hookAnchor(o: Instance?)
    if not o or hookedAnchors[o] or not o:IsA("GuiObject") then return end
    hookedAnchors[o] = true
    o:GetPropertyChangedSignal("AbsolutePosition"):Connect(syncRow)
    o:GetPropertyChangedSignal("AbsoluteSize"):Connect(syncRow)
    local function hookScale(c: Instance)
        if c:IsA("UIScale") then c:GetPropertyChangedSignal("Scale"):Connect(syncRow) end
    end
    for _, c in ipairs(o:GetChildren()) do hookScale(c) end
    o.ChildAdded:Connect(function(c) hookScale(c); syncRow() end)
    syncRow()
end
task.spawn(function()
    local hud = playerGui:WaitForChild("HappyPigGameHUD", 15)
    hookAnchor(hud and hud:WaitForChild("LeftIconMenu", 15))
    local modal = hud and hud:WaitForChild("Modal", 15)
    if modal and modal:IsA("GuiObject") then
        local function sync() row.Visible = not modal.Visible end
        modal:GetPropertyChangedSignal("Visible"):Connect(sync)
        sync()
    end
end)
task.spawn(function()
    local rag = playerGui:WaitForChild("RewardsAndAdminUI", 30)
    hookAnchor(rag and rag:WaitForChild("CodesAndMailRow", 30))
end)

-- ============================================================ shared window
local backdrop = Instance.new("TextButton")
backdrop.Name = "Backdrop"; backdrop.Text = ""; backdrop.AutoButtonColor = false
backdrop.Size = UDim2.fromScale(1, 1); backdrop.BackgroundColor3 = rgb(40, 24, 12); backdrop.BackgroundTransparency = 0.5
backdrop.Visible = false; backdrop.ZIndex = 40; backdrop.Parent = screen

local HEADER_H = 54
local BODY_TOP = 10 + HEADER_H + 8
local win = Instance.new("Frame")
win.Name = "Window"; win.AnchorPoint = Vector2.new(0.5, 0.5); win.Position = UDim2.fromScale(0.5, 0.5)
win.Size = UDim2.fromOffset(860, 560); win.BackgroundColor3 = Color3.new(1, 1, 1); win.BorderSizePixel = 0
win.Visible = false; win.ZIndex = 41; win.Parent = screen
corner(win, 22); stroke(win, C.WoodStroke, 3.5)
grad(win, C.Panel1, C.Panel2, 90)
local winScale = Instance.new("UIScale"); winScale.Name = "FitScale"; winScale.Scale = 1; winScale.Parent = win
do -- thin tan inner frame line
    local inner = Instance.new("Frame")
    inner.Name = "InnerLine"; inner.Position = UDim2.fromOffset(5, 5); inner.Size = UDim2.new(1, -10, 1, -10)
    inner.BackgroundTransparency = 1; inner.Active = false; inner.Parent = win
    corner(inner, 18)
    local s = stroke(inner, C.Tan, 1.4); s.Transparency = 0.45
end

local header = Instance.new("Frame")
header.Name = "Header"; header.Position = UDim2.fromOffset(10, 10); header.Size = UDim2.new(1, -20, 0, HEADER_H)
header.BackgroundColor3 = Color3.new(1, 1, 1); header.BorderSizePixel = 0; header.Parent = win
corner(header, 14); stroke(header, C.HoneyStroke, 2)
grad(header, C.Honey1, C.Honey2, 90)
sheen(header, 10)
local winTitle = lbl(header, "", UDim2.fromOffset(16, 0), UDim2.new(1, -190, 1, 0), 28, Color3.new(1, 1, 1))
winTitle.Name = "Title"; winTitle.Font = Enum.Font.GothamBlack; winTitle.TextYAlignment = Enum.TextYAlignment.Center
textLimit(winTitle, 12, 28)
textStroke(winTitle, rgb(120, 60, 16), 2)
pad(winTitle, 8, 8, 0, 0)

local streakPill = Instance.new("Frame")
streakPill.Name = "StreakPill"; streakPill.AnchorPoint = Vector2.new(1, 0.5); streakPill.Position = UDim2.new(1, -66, 0.5, 0)
streakPill.Size = UDim2.fromOffset(104, 32); streakPill.BackgroundColor3 = rgb(255, 248, 228); streakPill.Visible = false
streakPill.Parent = header
corner(streakPill, 16); stroke(streakPill, C.HoneyStroke, 2)
local streakTxt = lbl(streakPill, "", UDim2.fromOffset(8, 0), UDim2.new(1, -16, 1, 0), 18, C.Text, Enum.TextXAlignment.Center)
streakTxt.Font = Enum.Font.GothamBlack
pad(streakTxt, 5, 5, 0, 0)

local closeBtn = btn(header, "X", UDim2.new(1, -8, 0.5, 0), UDim2.fromOffset(44, 42), C.Close, 22)
closeBtn.Name = "CloseButton"; closeBtn.AnchorPoint = Vector2.new(1, 0.5)
do local s = closeBtn:FindFirstChildOfClass("UIStroke"); if s then s.Color = rgb(150, 36, 44) end end

local body = Instance.new("Frame")
body.Name = "Body"; body.Position = UDim2.fromOffset(14, BODY_TOP); body.Size = UDim2.new(1, -28, 1, -(BODY_TOP + 12))
body.BackgroundTransparency = 1; body.Parent = win

-- responsive fit: fixed logical layout size, shrunk with winScale on short / narrow screens
local LAND = { MinW = 640, MinH = 440, MaxW = 860, MaxH = 560 }
local PORT = { MinW = 340, MinH = 560, MaxW = 440, MaxH = 720 }
local winK = 1
local narrow = false
local function fitWindowToScreen()
    local sz = screen.AbsoluteSize
    if sz.X < 2 or sz.Y < 2 then return end
    local availW = sz.X * 0.94
    local availH = sz.Y * 0.92
    narrow = availW < 540
    local L = if narrow then PORT else LAND
    local k = math.min(1, availW / L.MinW, availH / L.MinH)
    k = math.max(k, 0.5)
    winK = k
    win.Size = UDim2.fromOffset(math.floor(math.min(L.MaxW, availW / k)), math.floor(math.min(L.MaxH, availH / k)))
    if win.Visible then winScale.Scale = k end
    -- header: smaller streak pill + 14px gap to CloseButton + title room on narrow windows
    local pillW = if narrow then 84 else 104
    streakPill.Size = UDim2.fromOffset(pillW, 32)
    local right = 8 + 44 + (if streakPill.Visible then 14 + pillW + 10 else 10)
    winTitle.Size = UDim2.new(1, -(16 + right), 1, 0)
end
local function bodyLogicalSize(): (number, number)
    return win.Size.X.Offset - 28, win.Size.Y.Offset - (BODY_TOP + 12)
end

local current: string? = nil
local function closeWin()
    win.Visible = false; backdrop.Visible = false; current = nil
end
closeBtn.Activated:Connect(closeWin)
backdrop.Activated:Connect(closeWin)
local function openWin(kind: string, title: string)
    current = kind
    winTitle.Text = title
    streakPill.Visible = kind == "Login"
    for _, c in ipairs(body:GetChildren()) do c:Destroy() end
    local wasVisible = win.Visible
    win.Visible = true; backdrop.Visible = true
    fitWindowToScreen()
    if not wasVisible then
        winScale.Scale = 0.88 * winK
        TweenService:Create(winScale, TweenInfo.new(0.22, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = winK }):Play()
    end
end

-- ============================================================ LOGIN STREAK
local loginState: any = nil
local function rewardLines(r: any): string
    local parts = {}
    if r.Coins then table.insert(parts, fmt(r.Coins) .. tx(" เหรียญ", " coins")) end
    for id, n in pairs(r.Items or {}) do table.insert(parts, itemName(id) .. " x" .. n) end
    if r.RarePig then table.insert(parts, tx("หมู Rare โตแล้ว 1 ตัว!", "1 adult Rare pig!")) end
    return table.concat(parts, "\n")
end
local function firstItemId(r: any): string?
    for id in pairs(r.Items or {}) do return id end
    return nil
end
local function rewardIcon(r: any): string
    local fi = firstItemId(r)
    if r.RarePig then return GameIcons.Pig end
    if fi and ItemRegistry[fi] and ItemRegistry[fi].Icon then return ItemRegistry[fi].Icon end
    return GameIcons.Coin
end

local renderLogin: () -> ()
local claiming = false
local function doClaim()
    local st = loginState
    if not st or st.ClaimedToday or claiming or not rLogin then return end
    claiming = true
    local ok, sok, res = pcall(function() return (rLogin :: RemoteFunction):InvokeServer("Claim") end)
    claiming = false
    if ok and sok and type(res) == "table" then
        loginState = res.Status
        local msg = tx("ได้รับ: ", "Received: ") .. rewardLines(res.Reward):gsub("\n", ", ")
        if res.Pig then
            local where = if res.Pig.Placed == "Farm" then tx("ในฟาร์ม", "on your farm") elseif res.Pig.Placed == "Storage" then tx("ในโกดัง (ฟาร์มเต็ม)", "in storage (farm full)") else tx("ทางจดหมาย", "by mail")
            msg = tx(("ได้หมู %s! อยู่%s"):format(res.Pig.NameTH or "", where), ("You got a %s! It's %s"):format(res.Pig.NameEN or "pig", where))
        end
        showToast(msg)
        loginBadge.Visible = false
        renderLogin()
    else
        showToast(errText(if ok then res else "Unavailable"))
    end
end

local function dayState(st: any, d: number): (boolean, boolean)
    local claimed = d <= (st.ClaimedThrough or 0)
    local isToday = d == st.Today and not st.ClaimedToday
    return claimed, isToday
end

-- status pill at the bottom of a card
local function statusPill(card: Instance, claimed: boolean, isToday: boolean, pos: UDim2, size: UDim2, ts: number)
    local p = Instance.new("Frame")
    p.Name = "Status"; p.AnchorPoint = Vector2.new(0.5, 1); p.Position = pos; p.Size = size
    p.BackgroundColor3 = Color3.new(1, 1, 1); p.BorderSizePixel = 0; p.Parent = card
    corner(p, 10)
    local txt: string
    local col: Color3
    if claimed then
        grad(p, rgb(92, 190, 104), C.Green, 90); stroke(p, C.GreenDark, 1.4)
        txt = tx("✓ รับแล้ว", "✓ Claimed"); col = Color3.new(1, 1, 1)
    elseif isToday then
        grad(p, C.Honey1, C.Honey2, 90); stroke(p, C.HoneyStroke, 1.6)
        txt = tx("วันนี้!", "Today!"); col = Color3.new(1, 1, 1)
    else
        p.BackgroundColor3 = C.Parchment; stroke(p, C.Tan, 1.2)
        txt = tx("🔒 ยังไม่ถึง", "🔒 Locked"); col = C.Text2
    end
    local l = lbl(p, txt, UDim2.fromOffset(4, 0), UDim2.new(1, -8, 1, 0), ts, col, Enum.TextXAlignment.Center)
    l.Font = Enum.Font.GothamBlack
    pad(l, 2, 2, 0, 0)
    if claimed or isToday then textStroke(l, if claimed then C.GreenDark else rgb(150, 76, 14), 0.8) end
end

local function checkBadge(card: Instance)
    local b = Instance.new("Frame")
    b.Name = "CheckBadge"; b.AnchorPoint = Vector2.new(1, 0); b.Position = UDim2.new(1, -5, 0, 5); b.Size = UDim2.fromOffset(24, 24)
    b.BackgroundColor3 = C.Green; b.ZIndex = 3; b.Parent = card
    corner(b, 12); stroke(b, Color3.new(1, 1, 1), 2)
    local l = lbl(b, "✓", UDim2.fromScale(0, 0), UDim2.fromScale(1, 1), 16, Color3.new(1, 1, 1), Enum.TextXAlignment.Center)
    l.Font = Enum.Font.GothamBlack; l.ZIndex = 4
end

local function cardShell(parent: Instance, name: string, claimed: boolean, isToday: boolean, hero: boolean): (TextButton, UIStroke)
    local card = Instance.new("TextButton")
    card.Name = name; card.Text = ""; card.AutoButtonColor = false; card.BorderSizePixel = 0
    card.BackgroundColor3 = Color3.new(1, 1, 1); card.ClipsDescendants = false; card.Parent = parent
    corner(card, if hero then 16 else 14)
    local s: UIStroke
    if claimed then
        grad(card, rgb(234, 248, 228), rgb(204, 236, 198), 90)
        s = stroke(card, C.Green, if hero then 2.6 else 2)
    elseif isToday then
        grad(card, rgb(255, 246, 200), rgb(255, 212, 108), 90)
        s = stroke(card, C.GoldGlow, 3.5)
        pulse(s, 5)
        card.Activated:Connect(doClaim)
    elseif hero then
        grad(card, rgb(255, 238, 222), rgb(250, 200, 168), 90)
        s = stroke(card, C.RoseGold, 3)
    else
        grad(card, rgb(255, 255, 255), rgb(255, 246, 226), 90)
        s = stroke(card, C.Tan, 1.6)
    end
    sheen(card, 12)
    return card, s
end

local function dayCard(parent: Instance, st: any, d: number): TextButton
    local r = (st.Rewards or Cfg.LoginRewards)[d] or {}
    local claimed, isToday = dayState(st, d)
    local card = cardShell(parent, "Day" .. d, claimed, isToday, false)
    card.LayoutOrder = d
    local dl = lbl(card, tx("วันที่ ", "Day ") .. d, UDim2.new(0, 28, 0.05, 0), UDim2.new(1, -56, 0.17, 0), 20,
        if claimed then C.GreenDark else C.Text, Enum.TextXAlignment.Center)
    dl.Name = "DayLabel"; dl.Font = Enum.Font.GothamBlack
    local im = icon(card, rewardIcon(r), UDim2.new(0.5, 0, 0.345, 0), 0)
    im.Name = "Icon"; im.AnchorPoint = Vector2.new(0.5, 0.5); im.Size = UDim2.new(0.68, 0, 0.24, 0)
    if claimed then im.ImageTransparency = 0.3 end
    local rl = lbl(card, rewardLines(r), UDim2.new(0, 4, 0.48, 0), UDim2.new(1, -8, 0.305, 0), 16, C.Text2, Enum.TextXAlignment.Center)
    rl.Name = "Reward"; rl.TextYAlignment = Enum.TextYAlignment.Center; textLimit(rl, 8, 16)
    statusPill(card, claimed, isToday, UDim2.new(0.5, 0, 0.955, 0), UDim2.new(0.84, 0, 0.17, 0), 15)
    if claimed then checkBadge(card) end
    return card
end

local function heroCard(parent: Instance, st: any): TextButton
    local r = (st.Rewards or Cfg.LoginRewards)[7] or {}
    local claimed, isToday = dayState(st, 7)
    local card = cardShell(parent, "Day7Hero", claimed, isToday, true)
    card.LayoutOrder = 7
    -- ribbon
    local rib = Instance.new("Frame")
    rib.Name = "Ribbon"; rib.AnchorPoint = Vector2.new(0.5, 0); rib.Position = UDim2.new(0.5, 0, 0.03, 0)
    rib.Size = UDim2.new(0.88, 0, 0.12, 0); rib.BackgroundColor3 = Color3.new(1, 1, 1); rib.BorderSizePixel = 0; rib.Parent = card
    corner(rib, 10); stroke(rib, rgb(150, 40, 60), 1.6); grad(rib, C.Rose1, C.Rose2, 90)
    local rl = lbl(rib, tx("★ รางวัลใหญ่! ★", "★ GRAND REWARD! ★"), UDim2.fromOffset(6, 0), UDim2.new(1, -12, 1, 0), 20, Color3.new(1, 1, 1), Enum.TextXAlignment.Center)
    rl.Font = Enum.Font.GothamBlack; pad(rl, 3, 3, 0, 0)
    textStroke(rl, rgb(120, 30, 50), 1.6)
    -- day label
    local dl = lbl(card, tx("วันที่ 7", "Day 7"), UDim2.new(0, 30, 0.165, 0), UDim2.new(1, -60, 0.1, 0), 26,
        if claimed then C.GreenDark else rgb(160, 60, 40), Enum.TextXAlignment.Center)
    dl.Name = "DayLabel"; dl.Font = Enum.Font.GothamBlack
    -- big pig + side reward icons
    local pig = icon(card, GameIcons.Pig, UDim2.new(0.5, 0, 0.41, 0), 0)
    pig.Name = "Icon"; pig.AnchorPoint = Vector2.new(0.5, 0.5); pig.Size = UDim2.new(0.56, 0, 0.25, 0)
    local coin = icon(card, GameIcons.Coin, UDim2.new(0.2, 0, 0.46, 0), 0)
    coin.AnchorPoint = Vector2.new(0.5, 0.5); coin.Size = UDim2.new(0.22, 0, 0.12, 0)
    local fi = firstItemId(r)
    local potion = icon(card, fi and ItemRegistry[fi] and ItemRegistry[fi].Icon or GameIcons.Coin, UDim2.new(0.8, 0, 0.46, 0), 0)
    potion.AnchorPoint = Vector2.new(0.5, 0.5); potion.Size = UDim2.new(0.22, 0, 0.12, 0)
    if claimed then pig.ImageTransparency = 0.3; coin.ImageTransparency = 0.3; potion.ImageTransparency = 0.3 end
    -- reward lines
    local rw = lbl(card, rewardLines(r), UDim2.new(0, 8, 0.57, 0), UDim2.new(1, -16, 0.245, 0), 18, C.Text, Enum.TextXAlignment.Center)
    rw.Name = "Reward"; rw.Font = Enum.Font.GothamBlack; rw.TextYAlignment = Enum.TextYAlignment.Center
    statusPill(card, claimed, isToday, UDim2.new(0.5, 0, 0.965, 0), UDim2.new(0.8, 0, 0.12, 0), 17)
    if claimed then checkBadge(card) end
    return card
end

-- glossy 3D CTA: darker lip frame + gradient face that dips when pressed
local function ctaButton(parent: Instance, text: string, enabled: boolean, widthScale: number): TextButton
    local lip, top, bot, edge = C.GreenDark, rgb(104, 206, 112), C.Green, rgb(24, 84, 44)
    if not enabled then lip, top, bot, edge = rgb(150, 124, 96), rgb(222, 206, 180), rgb(190, 168, 138), rgb(118, 92, 64) end
    local wrap = Instance.new("Frame")
    wrap.Name = "ClaimCTA"; wrap.AnchorPoint = Vector2.new(0.5, 1); wrap.Position = UDim2.new(0.5, 0, 1, -2)
    wrap.Size = UDim2.new(widthScale, 0, 0, 54); wrap.BackgroundColor3 = lip; wrap.BorderSizePixel = 0; wrap.Parent = parent
    corner(wrap, 14); stroke(wrap, edge, 2)
    local m = Instance.new("UISizeConstraint"); m.MaxSize = Vector2.new(340, 54); m.Parent = wrap
    local face = Instance.new("TextButton")
    face.Name = "Face"; face.Size = UDim2.new(1, 0, 1, -6); face.BackgroundTransparency = 1; face.BorderSizePixel = 0
    face.AutoButtonColor = false; face.Text = ""; face.Parent = wrap
    local bg = Instance.new("Frame")
    bg.Name = "Bg"; bg.Size = UDim2.fromScale(1, 1); bg.BackgroundColor3 = Color3.new(1, 1, 1); bg.BorderSizePixel = 0
    bg.ZIndex = 1; bg.Active = false; bg.Parent = face
    corner(bg, 14); grad(bg, top, bot, 90); sheen(bg, 10, 2)
    local cl = lbl(face, text, UDim2.fromScale(0, 0), UDim2.fromScale(1, 1), 24, Color3.new(1, 1, 1), Enum.TextXAlignment.Center)
    cl.Name = "Label"; cl.Font = Enum.Font.GothamBlack; cl.ZIndex = 3
    textLimit(cl, 12, 24); pad(cl, 6, 6, 14, 14)
    textStroke(cl, edge, 1.3)
    face.MouseButton1Down:Connect(function() face.Position = UDim2.fromOffset(0, 3) end)
    face.MouseButton1Up:Connect(function() face.Position = UDim2.fromOffset(0, 0) end)
    face.MouseLeave:Connect(function() face.Position = UDim2.fromOffset(0, 0) end)
    return face
end

renderLogin = function()
    if current ~= "Login" then return end
    for _, c in ipairs(body:GetChildren()) do c:Destroy() end
    local st = loginState
    if not st then
        streakTxt.Text = "🔥 -/7"
        lbl(body, tx("กำลังโหลด...", "Loading..."), UDim2.fromOffset(0, 0), UDim2.new(1, 0, 0, 30), 18)
        return
    end
    local done = math.clamp(st.ClaimedThrough or 0, 0, 7)
    streakTxt.Text = ("🔥 %d/7"):format(done)

    -- sticky top: subtitle + streak progress bar
    local subH = if narrow then 32 else 22
    local subText = if st.ClaimedToday
        then tx(("รับรางวัลวันที่ %d แล้ว! กลับมาพรุ่งนี้เพื่อรับวันถัดไป (ขาด 1 วันจะเริ่มนับใหม่)"):format(st.Today), ("Day %d claimed! Come back tomorrow (missing a day resets the streak)."):format(st.Today))
        else tx(("ล็อกอินต่อเนื่องวันที่ %d  •  วันที่ 7 รับของใหญ่!"):format(st.Today), ("Login streak day %d  •  Day 7 = big reward!"):format(st.Today))
    if st.Reset then subText = tx("ขาดไป 1 วัน เริ่มนับใหม่ที่วันที่ 1  •  วันที่ 7 รับของใหญ่!", "You missed a day - streak restarts at Day 1  •  Day 7 = big reward!") end
    local sub = lbl(body, subText, UDim2.fromOffset(2, 0), UDim2.new(1, -4, 0, subH), 17, C.Text2)
    sub.Name = "Subtitle"; sub.TextYAlignment = Enum.TextYAlignment.Center

    local track = Instance.new("Frame")
    track.Name = "StreakProgress"; track.Position = UDim2.fromOffset(0, subH + 4); track.Size = UDim2.new(1, 0, 0, 16)
    track.BackgroundColor3 = rgb(234, 214, 178); track.BorderSizePixel = 0; track.Parent = body
    corner(track, 8); stroke(track, C.Tan, 1.4)
    if done > 0 then
        local fill = Instance.new("Frame")
        fill.Name = "Fill"; fill.Size = UDim2.new(done / 7, 0, 1, 0); fill.BackgroundColor3 = Color3.new(1, 1, 1)
        fill.BorderSizePixel = 0; fill.Parent = track
        corner(fill, 8); grad(fill, rgb(132, 214, 104), C.Green, 90)
    end
    for i = 1, 6 do
        local t = Instance.new("Frame")
        t.Name = "Tick"; t.AnchorPoint = Vector2.new(0.5, 0); t.Position = UDim2.new(i / 7, 0, 0, 3); t.Size = UDim2.new(0, 2, 1, -6)
        t.BackgroundColor3 = C.Tan; t.BackgroundTransparency = 0.35; t.BorderSizePixel = 0; t.ZIndex = 2; t.Parent = track
    end
    local pt = lbl(track, ("%d / 7"):format(done), UDim2.fromScale(0, 0), UDim2.fromScale(1, 1), 13, Color3.new(1, 1, 1), Enum.TextXAlignment.Center)
    pt.Font = Enum.Font.GothamBlack; pt.ZIndex = 3; textStroke(pt, C.Text, 1.6)

    local topH = subH + 4 + 16 + 8
    local FOOT_H = 56
    local mid = Instance.new(if narrow then "ScrollingFrame" else "Frame") :: GuiObject
    mid.Name = if narrow then "LoginScroll" else "LoginCards"
    mid.Position = UDim2.fromOffset(0, topH); mid.Size = UDim2.new(1, 0, 1, -(topH + FOOT_H + 8))
    mid.BackgroundTransparency = 1; mid.BorderSizePixel = 0; mid.Parent = body

    if narrow then
        local sf = mid :: ScrollingFrame
        sf.ScrollBarThickness = 6; sf.ScrollBarImageColor3 = C.Tan; sf.ScrollingDirection = Enum.ScrollingDirection.Y
        sf.AutomaticCanvasSize = Enum.AutomaticSize.Y; sf.CanvasSize = UDim2.new(); sf.ElasticBehavior = Enum.ElasticBehavior.WhenScrollable
        pad(sf, 8, 12, 8, 14)
        local ll = Instance.new("UIListLayout"); ll.Padding = UDim.new(0, 12); ll.SortOrder = Enum.SortOrder.LayoutOrder; ll.Parent = sf
        local CELL_H, GAP = 132, 12
        local g = Instance.new("Frame")
        g.Name = "Days1to6"; g.LayoutOrder = 1; g.Size = UDim2.new(1, 0, 0, CELL_H * 3 + GAP * 2); g.BackgroundTransparency = 1; g.Parent = sf
        local gl = Instance.new("UIGridLayout")
        gl.CellSize = UDim2.new(0.5, -GAP / 2, 0, CELL_H); gl.CellPadding = UDim2.fromOffset(GAP, GAP)
        gl.SortOrder = Enum.SortOrder.LayoutOrder; gl.Parent = g
        for d = 1, 6 do dayCard(g, st, d) end
        local h = heroCard(sf, st)
        h.Size = UDim2.new(1, 0, 0, 210)
    else
        local g = Instance.new("Frame")
        g.Name = "Days1to6"; g.Size = UDim2.new(0.64, -6, 1, 0); g.BackgroundTransparency = 1; g.Parent = mid
        pad(g, 6, 6, 6, 6)
        local gl = Instance.new("UIGridLayout")
        gl.CellSize = UDim2.new(1 / 3, -8, 0.5, -6); gl.CellPadding = UDim2.fromOffset(12, 12)
        gl.SortOrder = Enum.SortOrder.LayoutOrder; gl.Parent = g
        for d = 1, 6 do dayCard(g, st, d) end
        local h = heroCard(mid, st)
        h.Position = UDim2.new(0.64, 6, 0, 4); h.Size = UDim2.new(0.36, -10, 1, -8)
    end

    local cta = ctaButton(body,
        if st.ClaimedToday then tx("✓ รับแล้ววันนี้ • กลับมาพรุ่งนี้", "✓ Claimed today • Come back tomorrow") else tx("รับรางวัลวันที่ ", "Claim Day ") .. st.Today,
        not st.ClaimedToday, if narrow then 0.9 else 0.5)
    cta.Activated:Connect(doClaim)
end

local function refreshLogin(): any
    if not rLogin then return nil end
    local ok, sok, res = pcall(function() return (rLogin :: RemoteFunction):InvokeServer("Get") end)
    if ok and sok and type(res) == "table" then
        loginState = res
        loginBadge.Visible = not res.ClaimedToday
        return res
    end
    return nil
end

local function openLogin()
    openWin("Login", tx("ล็อกอินรายวัน 7 วัน", "7-Day Login Rewards"))
    renderLogin()
    task.spawn(function()
        refreshLogin()
        renderLogin()
    end)
end
loginBtn.Activated:Connect(openLogin)

-- ============================================================ NPC ORDERS
local orderState: any = nil
local pickSlot: number? = nil
local renderOrders: () -> ()

local REASON = {
    InStorage = { "อยู่ในโกดัง", "In storage" }, NotAdult = { "ยังไม่โต", "Not adult" },
    TooLight = { "น้ำหนักไม่พอ", "Too light" }, TooNew = { "เพิ่งได้มา (<10 นาที)", "Too new (<10 min)" },
    WrongBreed = { "สายพันธุ์ไม่ตรง", "Wrong breed" }, BreedReserved = { "ติดผสมพันธุ์/สำรวจ", "Busy" },
    PigLocked = { "หมูถูกล็อก (ปลดล็อกก่อน)", "Locked (unlock first)" }, -- [PigLock 2026-12-15]
}
local function clientCheck(pig: any, order: any): string?
    if pig.InStorage then return "InStorage" end
    if pig.Locked then return "PigLocked" end -- [PigLock 2026-12-15]
    if pig.Reserved then return "BreedReserved" end
    if pig.Stage ~= "Adult" then return "NotAdult" end
    if order.BreedId then
        if pig.BreedId ~= order.BreedId then return "WrongBreed" end
    elseif order.Rarity and pig.Rarity ~= order.Rarity then return "WrongBreed" end
    if not table.find(Cfg.Orders.BreedPool, pig.BreedId or "") then return "WrongBreed" end
    if (pig.Weight or 0) + 0.05 < order.Kg then return "TooLight" end
    if (pig.OwnedSeconds or 0) < (orderState and orderState.MinOwnedSeconds or 600) then return "TooNew" end
    return nil
end
local function wantText(o: any): string
    local who = if o.BreedId then (if isEn() then (o.BreedNameEN or o.BreedId) else (o.BreedNameTH or o.BreedId)) else tx("หมู " .. o.Rarity .. " ตัวไหนก็ได้", "Any " .. o.Rarity .. " pig")
    return ("%s  ≥ %d kg"):format(who, o.Kg)
end

local busy = false
local function deliver(slot: number, pigId: string)
    if busy or not rOrders then return end
    busy = true
    local ok, sok, res = pcall(function() return (rOrders :: RemoteFunction):InvokeServer("Deliver", slot, pigId) end)
    busy = false
    if ok and sok and type(res) == "table" then
        local parts = {}
        for id, n in pairs(res.Items or {}) do table.insert(parts, itemName(id) .. " x" .. n) end
        showToast(tx("ส่งหมูสำเร็จ! ได้รับ: ", "Order complete! Got: ") .. table.concat(parts, ", "))
        orderState = res.State
        pickSlot = nil
        renderOrders()
    else
        showToast(errText(if ok then res else "Unavailable"))
    end
end

local function newScroll(name: string, pos: UDim2, size: UDim2): ScrollingFrame
    local sf = Instance.new("ScrollingFrame")
    sf.Name = name; sf.Position = pos; sf.Size = size; sf.BackgroundTransparency = 1; sf.BorderSizePixel = 0
    sf.ScrollBarThickness = 6; sf.ScrollBarImageColor3 = C.Tan; sf.ScrollingDirection = Enum.ScrollingDirection.Y
    sf.AutomaticCanvasSize = Enum.AutomaticSize.Y; sf.CanvasSize = UDim2.new()
    pad(sf, 6, 6, 6, 14)
    sf.Parent = body
    return sf
end
local function keepScroll(sf: ScrollingFrame, y: number)
    if y <= 0 then return end
    sf.CanvasPosition = Vector2.new(0, y)
    task.defer(function() if sf.Parent then sf.CanvasPosition = Vector2.new(0, y) end end)
end

renderOrders = function()
    if current ~= "Orders" then return end
    local prevScroll = 0
    local old = body:FindFirstChild("OrderScroll")
    if old and old:IsA("ScrollingFrame") then prevScroll = old.CanvasPosition.Y end
    for _, c in ipairs(body:GetChildren()) do c:Destroy() end
    local st = orderState
    if not st then
        lbl(body, tx("กำลังโหลด...", "Loading..."), UDim2.fromOffset(0, 0), UDim2.new(1, 0, 0, 30), 18)
        return
    end
    local head = lbl(body, tx(("ลูกค้าสั่งหมูอ้วน ส่งแล้วได้ไอเทม (ไม่ใช่เหรียญ)  •  วันนี้ส่งแล้ว %d/%d"):format(st.Done, st.DailyCap), ("Customers want fat pigs - paid in items (not coins)  •  Today %d/%d"):format(st.Done, st.DailyCap)),
        UDim2.fromOffset(4, 0), if narrow then UDim2.new(1, -8, 0, 40) else UDim2.new(1, -230, 0, 36), 17, CW.WoodLight)
    head.TextYAlignment = Enum.TextYAlignment.Center
    local canRefresh = (st.RefreshAllIn or 0) <= 0
    local rb = btn(body, if canRefresh then tx("รีเฟรชทั้งหมด (ฟรี)", "Refresh all (free)") else tx("รีเฟรชใน ", "Refresh in ") .. mmss(st.RefreshAllIn),
        if narrow then UDim2.fromOffset(0, 44) else UDim2.new(1, -216, 0, 0),
        if narrow then UDim2.new(1, 0, 0, 34) else UDim2.fromOffset(212, 36), if canRefresh then C.Blue else C.Muted, 16)
    rb.Activated:Connect(function()
        if busy or not rOrders then return end
        busy = true
        local ok, sok, res = pcall(function() return (rOrders :: RemoteFunction):InvokeServer("RefreshAll") end)
        busy = false
        if ok and sok and type(res) == "table" then
            orderState = res; pickSlot = nil; renderOrders()
            showToast(tx("ได้ออร์เดอร์ใหม่แล้ว!", "New orders!"))
        else
            showToast(errText(if ok then res else "Unavailable"))
        end
    end)
    local top0 = if narrow then 88 else 46

    if pickSlot then
        local o = st.Slots[pickSlot]
        if not o or o.Waiting then pickSlot = nil renderOrders() return end
        local pl = lbl(body, tx("เลือกหมูที่จะส่ง: ", "Choose a pig: ") .. wantText(o), UDim2.fromOffset(4, top0), UDim2.new(1, -140, 0, 30), 18, CW.Wood)
        pl.Font = Enum.Font.GothamBlack
        local back = btn(body, tx("ย้อนกลับ", "Back"), UDim2.new(1, -128, 0, top0 - 2), UDim2.fromOffset(124, 34), C.Text2, 16)
        back.Activated:Connect(function() pickSlot = nil renderOrders() end)
        local list = newScroll("OrderScroll", UDim2.fromOffset(0, top0 + 38), UDim2.new(1, 0, 1, -(top0 + 38)))
        local ll = Instance.new("UIListLayout"); ll.Padding = UDim.new(0, 8); ll.SortOrder = Enum.SortOrder.LayoutOrder; ll.Parent = list
        local pigs = table.clone(st.Pigs or {})
        table.sort(pigs, function(a, b)
            local ea, eb = clientCheck(a, o) == nil, clientCheck(b, o) == nil
            if ea ~= eb then return ea end
            return (a.Weight or 0) > (b.Weight or 0)
        end)
        for i, pig in ipairs(pigs) do
            local why = clientCheck(pig, o)
            local rowF = Instance.new("Frame")
            rowF.LayoutOrder = i; rowF.Size = UDim2.new(1, 0, 0, 46); rowF.BackgroundColor3 = if why then CW.Cream else rgb(226, 246, 222)
            rowF.Parent = list; corner(rowF, 10); stroke(rowF, if why then C.Tan else C.Green, 1.5)
            local bn = if isEn() then (pig.BreedNameEN or pig.BreedId) else (pig.BreedNameTH or pig.BreedId)
            lbl(rowF, ("%s  (%s, %s)"):format(tostring(pig.Name or "Pig"), tostring(bn), tostring(pig.Rarity)), UDim2.fromOffset(10, 3), UDim2.new(0.55, -12, 1, -6), 17, CW.Wood)
            lbl(rowF, ("%.1f kg"):format(pig.Weight or 0), UDim2.new(0.55, 0, 0, 3), UDim2.new(0.15, -4, 1, -6), 17, if (pig.Weight or 0) >= o.Kg then C.Green else C.Coral)
            if why then
                local r = REASON[why]
                lbl(rowF, if r then tx(r[1], r[2]) else why, UDim2.new(0.7, 0, 0, 3), UDim2.new(0.3, -10, 1, -6), 16, C.Coral, Enum.TextXAlignment.Right)
            else
                local sb = btn(rowF, tx("ส่งตัวนี้", "Deliver"), UDim2.new(0.7, 0, 0, 5), UDim2.new(0.3, -8, 0, 36), C.Green, 17)
                sb.Activated:Connect(function() deliver(pickSlot :: number, pig.Id) end)
            end
        end
        if #pigs == 0 then lbl(list, tx("ไม่มีหมู", "No pigs"), UDim2.fromOffset(0, 0), UDim2.new(1, 0, 0, 30), 18) end
        keepScroll(list, prevScroll)
        return
    end

    -- order cards: 3 columns on landscape (fit the body height, min 310), 1 column on narrow; scrolls if too short
    local MIN_CARD_H = 310
    local _, bodyH = bodyLogicalSize()
    local gridH = bodyH - top0
    local grid = newScroll("OrderScroll", UDim2.fromOffset(0, top0), UDim2.new(1, 0, 1, -top0))
    local lay = Instance.new("UIGridLayout")
    if narrow then
        lay.CellSize = UDim2.new(1, 0, 0, MIN_CARD_H); lay.CellPadding = UDim2.fromOffset(0, 12)
    else
        lay.CellSize = UDim2.new(1 / 3, -8, 0, math.max(MIN_CARD_H, gridH - 12)); lay.CellPadding = UDim2.fromOffset(12, 12)
    end
    lay.SortOrder = Enum.SortOrder.LayoutOrder; lay.Parent = grid
    for i, o in ipairs(st.Slots or {}) do
        local card = Instance.new("Frame")
        card.LayoutOrder = i; card.BackgroundColor3 = if o.Waiting then C.Parchment else CW.Cream; card.Parent = grid
        corner(card, 14); stroke(card, if o.Waiting then C.Tan else C.Gold, 2)
        if o.Waiting then
            lbl(card, tx("ลูกค้ากำลังมา...", "Next customer coming..."), UDim2.fromOffset(10, 20), UDim2.new(1, -20, 0, 30), 19, CW.WoodLight, Enum.TextXAlignment.Center)
            lbl(card, tx("ออร์เดอร์ใหม่ใน ", "New order in ") .. mmss(o.Remaining or 0), UDim2.fromOffset(10, 60), UDim2.new(1, -20, 0, 30), 20, CW.Wood, Enum.TextXAlignment.Center).Font = Enum.Font.GothamBlack
        else
            lbl(card, if isEn() then o.CustomerEN else o.CustomerTH, UDim2.fromOffset(10, 8), UDim2.new(1, -20, 0, 26), 17, CW.WoodLight, Enum.TextXAlignment.Center)
            local want = lbl(card, tx("ต้องการ: ", "Wants: ") .. wantText(o), UDim2.fromOffset(10, 36), UDim2.new(1, -20, 0, 48), 19, CW.Wood, Enum.TextXAlignment.Center)
            want.Font = Enum.Font.GothamBlack
            lbl(card, tx("ของรางวัล:", "Rewards:"), UDim2.fromOffset(10, 88), UDim2.new(1, -20, 0, 22), 16, C.Green)
            local y = 114
            for id, n in pairs(o.Items or {}) do
                local it = ItemRegistry[id]
                icon(card, it and it.Icon, UDim2.fromOffset(12, y), 30)
                lbl(card, ("%s  x%d"):format(itemName(id), n), UDim2.fromOffset(50, y + 2), UDim2.new(1, -60, 0, 26), 16, CW.Wood)
                y += 34
            end
            lbl(card, tx("มูลค่าราคาร้าน ~", "Shop value ~") .. fmt(o.Value or 0) .. tx(" เหรียญ", " coins"), UDim2.new(0, 10, 1, -92), UDim2.new(1, -20, 0, 24), 15, CW.WoodLight, Enum.TextXAlignment.Center)
            local db = btn(card, tx("ส่งหมู", "Deliver pig"), UDim2.new(0.5, 0, 1, -12), UDim2.new(0.8, 0, 0, 48), if st.Done >= st.DailyCap then C.Muted else C.Green, 20)
            db.AnchorPoint = Vector2.new(0.5, 1)
            do local m = Instance.new("UISizeConstraint"); m.MaxSize = Vector2.new(200, 48); m.Parent = db end
            db.Activated:Connect(function()
                if st.Done >= st.DailyCap then showToast(errText("DailyCap")) return end
                pickSlot = i
                renderOrders()
            end)
        end
    end
    keepScroll(grid, prevScroll)
end

local function refreshOrders()
    if not rOrders then return end
    local ok, sok, res = pcall(function() return (rOrders :: RemoteFunction):InvokeServer("Get") end)
    if ok and sok and type(res) == "table" then
        orderState = res
    end
end
local function openOrders()
    pickSlot = nil
    openWin("Orders", tx("บอร์ดออร์เดอร์ลูกค้า", "Customer Order Board"))
    renderOrders()
    task.spawn(function()
        refreshOrders()
        renderOrders()
    end)
end

ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt)
    if prompt.Name == "NPCOrderBoardPrompt" then
        openOrders()
    end
end)

-- re-fit + re-layout the open window when the screen size / orientation changes
local refitQueued = false
screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
    if refitQueued then return end
    refitQueued = true
    task.defer(function()
        refitQueued = false
        fitWindowToScreen()
        if current == "Login" then renderLogin() elseif current == "Orders" then renderOrders() end
    end)
end)
GuiService:GetPropertyChangedSignal("TopbarInset"):Connect(syncRow)
fitWindowToScreen()

-- countdown refresh while the order window is open
task.spawn(function()
    while true do
        task.wait(1)
        if current == "Orders" and orderState and not pickSlot then
            local changed = false
            for _, s in ipairs(orderState.Slots or {}) do
                if s.Waiting then
                    s.Remaining = math.max(0, (s.Remaining or 0) - 1)
                    changed = true
                    if s.Remaining <= 0 then
                        refreshOrders()
                        break
                    end
                end
            end
            if (orderState.RefreshAllIn or 0) > 0 then
                orderState.RefreshAllIn -= 1
                changed = true
            end
            if changed then renderOrders() end
        end
    end
end)

-- language refresh for the tile caption (+ periodic re-sync of the row with the left icon menu)
task.spawn(function()
    while true do
        task.wait(2)
        applyCaptionLang()
        syncRow()
    end
end)

-- popup on join if today's reward is not claimed yet
task.delay(8, function()
    local st = refreshLogin()
    if st and not st.ClaimedToday and current == nil then
        openLogin()
    end
end)
