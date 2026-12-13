--!strict
--[[ [NewSystems 2026-12-13] UI for: 7-day login streak (popup on join + HUD tile) and NPC order board
     (HUD tile + ProximityPrompt "NPCOrderBoardPrompt" on CommunityPlaza.NPCOrderBoard).
     Weekly leaderboards live in GameHUD's Leaderboard modal (second tab row).
     Studio path: StarterPlayer.StarterPlayerScripts.UI.NewSystemsUI (LocalScript) ]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local ProximityPromptService = game:GetService("ProximityPromptService")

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

local C = {
    Cream = Color3.fromRGB(255, 248, 232), Parchment = Color3.fromRGB(246, 231, 202),
    Wood = Color3.fromRGB(98, 60, 38), WoodLight = Color3.fromRGB(150, 102, 68),
    Green = Color3.fromRGB(46, 146, 84), Gold = Color3.fromRGB(218, 128, 22),
    Coral = Color3.fromRGB(218, 72, 68), Muted = Color3.fromRGB(162, 146, 130),
    Blue = Color3.fromRGB(48, 138, 214), White = Color3.fromRGB(255, 252, 244),
}
local function isEn(): boolean return L10n.GetLanguage(player) == "en" end
local function tx(th: string, en: string): string return if isEn() then en else th end

local function corner(i: Instance, r: number) local u = Instance.new("UICorner"); u.CornerRadius = UDim.new(0, r); u.Parent = i end
local function stroke(i: Instance, c: Color3, t: number) local s = Instance.new("UIStroke"); s.Color = c; s.Thickness = t; s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border; s.Parent = i; return s end
local function lbl(parent: Instance, text: string, pos: UDim2, size: UDim2, ts: number, col: Color3?, xa: Enum.TextXAlignment?): TextLabel
    local l = Instance.new("TextLabel")
    l.BackgroundTransparency = 1; l.Position = pos; l.Size = size; l.Text = text
    l.TextColor3 = col or C.Wood; l.Font = Enum.Font.GothamBold; l.TextScaled = true
    l.TextXAlignment = xa or Enum.TextXAlignment.Left; l.TextWrapped = true
    local lim = Instance.new("UITextSizeConstraint"); lim.MaxTextSize = ts; lim.MinTextSize = 9; lim.Parent = l
    l.Parent = parent
    return l
end
local function btn(parent: Instance, text: string, pos: UDim2, size: UDim2, bg: Color3, ts: number?): TextButton
    local b = Instance.new("TextButton")
    b.Position = pos; b.Size = size; b.BackgroundColor3 = bg; b.Text = text; b.AutoButtonColor = true
    b.TextColor3 = Color3.new(1, 1, 1); b.Font = Enum.Font.GothamBlack; b.TextScaled = true; b.BorderSizePixel = 0
    local lim = Instance.new("UITextSizeConstraint"); lim.MaxTextSize = ts or 18; lim.MinTextSize = 9; lim.Parent = b
    corner(b, 10); stroke(b, Color3.fromRGB(48, 26, 12), 2)
    local ts2 = Instance.new("UIStroke"); ts2.Color = Color3.fromRGB(28, 16, 10); ts2.Thickness = 1.2; ts2.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual; ts2.Parent = b
    b.Parent = parent
    return b
end
local function icon(parent: Instance, id: string?, pos: UDim2, sz: number): ImageLabel
    local im = Instance.new("ImageLabel")
    im.BackgroundTransparency = 1; im.Image = id or ""; im.Position = pos; im.Size = UDim2.fromOffset(sz, sz)
    im.ScaleType = Enum.ScaleType.Fit; im.Parent = parent
    return im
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

-- toast
local toast = Instance.new("TextLabel")
toast.AnchorPoint = Vector2.new(0.5, 0); toast.Position = UDim2.new(0.5, 0, 0, 70); toast.Size = UDim2.fromOffset(460, 46)
toast.BackgroundColor3 = Color3.fromRGB(22, 28, 42); toast.TextColor3 = C.White; toast.Font = Enum.Font.GothamBold
toast.TextScaled = true; toast.Visible = false; toast.ZIndex = 80; toast.Parent = screen
corner(toast, 12); stroke(toast, Color3.fromRGB(72, 214, 224), 2)
do local l = Instance.new("UITextSizeConstraint"); l.MaxTextSize = 17; l.Parent = toast; local p = Instance.new("UIPadding"); p.PaddingLeft = UDim.new(0, 12); p.PaddingRight = UDim.new(0, 12); p.Parent = toast end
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

-- ============================================================ HUD tiles
local row = Instance.new("Frame")
row.Name = "LoginOrdersRow"; row.Position = UDim2.new(0, 16, 0.42, 230); row.Size = UDim2.fromOffset(166, 84)
row.BackgroundTransparency = 1; row.Parent = screen
local function tile(name: string, x: number, iconId: string, th: string, en: string): (TextButton, TextLabel, Frame)
    local wrap = Instance.new("Frame")
    wrap.Name = name; wrap.Position = UDim2.fromOffset(x, 0); wrap.Size = UDim2.fromOffset(78, 82)
    wrap.BackgroundColor3 = Color3.fromRGB(214, 186, 146); wrap.BorderSizePixel = 0; wrap.Parent = row
    corner(wrap, 18); stroke(wrap, Color3.fromRGB(164, 118, 78), 2.4)
    local b = Instance.new("TextButton")
    b.Size = UDim2.new(1, 0, 1, -4); b.BackgroundColor3 = Color3.fromRGB(252, 242, 220); b.Text = ""; b.AutoButtonColor = true
    b.BorderSizePixel = 0; b.Parent = wrap; corner(b, 16)
    icon(b, iconId, UDim2.new(0.5, -23, 0.37, -23), 46)
    local cap = lbl(b, tx(th, en), UDim2.new(0, 3, 1, -26), UDim2.new(1, -6, 0, 22), 17, Color3.fromRGB(68, 34, 16), Enum.TextXAlignment.Center)
    cap.Font = Enum.Font.GothamBlack
    local badge = Instance.new("Frame")
    badge.AnchorPoint = Vector2.new(1, 0); badge.Position = UDim2.new(1, 5, 0, -5); badge.Size = UDim2.fromOffset(20, 20)
    badge.BackgroundColor3 = Color3.fromRGB(242, 46, 58); badge.Visible = false; badge.ZIndex = 5; badge.Parent = wrap
    corner(badge, 10); stroke(badge, Color3.new(1, 1, 1), 2)
    return b, cap, badge
end
local loginBtn, loginCap, loginBadge = tile("LoginTile", 0, GameIcons.Daily, "ล็อกอิน", "Login")
local ordersBtn, ordersCap = tile("OrdersTile", 88, GameIcons.QuestScroll, "ออร์เดอร์", "Orders")

task.spawn(function()
    local hud = playerGui:WaitForChild("HappyPigGameHUD", 15)
    local modal = hud and hud:WaitForChild("Modal", 15)
    if modal and modal:IsA("GuiObject") then
        local function sync() row.Visible = not modal.Visible end
        modal:GetPropertyChangedSignal("Visible"):Connect(sync)
        sync()
    end
end)

-- ============================================================ shared window
local backdrop = Instance.new("TextButton")
backdrop.Name = "Backdrop"; backdrop.Text = ""; backdrop.AutoButtonColor = false
backdrop.Size = UDim2.fromScale(1, 1); backdrop.BackgroundColor3 = Color3.fromRGB(16, 12, 22); backdrop.BackgroundTransparency = 0.45
backdrop.Visible = false; backdrop.ZIndex = 40; backdrop.Parent = screen
local win = Instance.new("Frame")
win.Name = "Window"; win.AnchorPoint = Vector2.new(0.5, 0.5); win.Position = UDim2.fromScale(0.5, 0.5)
win.Size = UDim2.new(0.92, 0, 0.84, 0); win.BackgroundColor3 = C.Parchment; win.Visible = false; win.ZIndex = 41; win.Parent = screen
corner(win, 20); stroke(win, C.Wood, 3)
do local lim = Instance.new("UISizeConstraint"); lim.MaxSize = Vector2.new(820, 520); lim.Parent = win end
local winTitle = lbl(win, "", UDim2.fromOffset(20, 10), UDim2.new(1, -90, 0, 40), 28, C.Wood)
winTitle.Font = Enum.Font.GothamBlack
local closeBtn = btn(win, "X", UDim2.new(1, -56, 0, 10), UDim2.fromOffset(44, 40), C.Coral, 22)
local body = Instance.new("Frame")
body.Name = "Body"; body.Position = UDim2.fromOffset(16, 58); body.Size = UDim2.new(1, -32, 1, -72)
body.BackgroundTransparency = 1; body.Parent = win
local current: string? = nil
local function closeWin()
    win.Visible = false; backdrop.Visible = false; current = nil
end
closeBtn.Activated:Connect(closeWin)
backdrop.Activated:Connect(closeWin)
local function openWin(kind: string, title: string)
    current = kind
    winTitle.Text = title
    for _, c in ipairs(body:GetChildren()) do c:Destroy() end
    win.Visible = true; backdrop.Visible = true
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

local renderLogin: () -> ()
local claiming = false
renderLogin = function()
    if current ~= "Login" then return end
    for _, c in ipairs(body:GetChildren()) do c:Destroy() end
    local st = loginState
    if not st then
        lbl(body, tx("กำลังโหลด...", "Loading..."), UDim2.fromOffset(0, 0), UDim2.new(1, 0, 0, 30), 18)
        return
    end
    local sub = lbl(body, if st.ClaimedToday
        then tx(("รับรางวัลวันที่ %d แล้ว! กลับมาพรุ่งนี้เพื่อรับวันถัดไป (ขาด 1 วันจะเริ่มนับใหม่)"):format(st.Today), ("Day %d claimed! Come back tomorrow (missing a day resets the streak)."):format(st.Today))
        else tx(("ล็อกอินต่อเนื่องวันที่ %d  •  วันที่ 7 รับของใหญ่!"):format(st.Today), ("Login streak day %d  •  Day 7 = big reward!"):format(st.Today)),
        UDim2.fromOffset(4, 0), UDim2.new(1, -8, 0, 28), 18, C.WoodLight)
    if st.Reset then sub.Text = tx("ขาดไป 1 วัน เริ่มนับใหม่ที่วันที่ 1  •  วันที่ 7 รับของใหญ่!", "You missed a day - streak restarts at Day 1  •  Day 7 = big reward!") end
    local grid = Instance.new("Frame")
    grid.Position = UDim2.fromOffset(0, 36); grid.Size = UDim2.new(1, 0, 1, -100); grid.BackgroundTransparency = 1; grid.Parent = body
    local lay = Instance.new("UIGridLayout")
    lay.CellSize = UDim2.new(1 / 7, -8, 1, 0); lay.CellPadding = UDim2.fromOffset(8, 0); lay.SortOrder = Enum.SortOrder.LayoutOrder; lay.Parent = grid
    for d = 1, 7 do
        local r = (st.Rewards or Cfg.LoginRewards)[d]
        local claimed = d <= (st.ClaimedThrough or 0)
        local isToday = d == st.Today and not st.ClaimedToday
        local big = d == 7
        local card = Instance.new("Frame")
        card.LayoutOrder = d
        card.BackgroundColor3 = if claimed then Color3.fromRGB(222, 244, 220) elseif isToday then Color3.fromRGB(255, 240, 190) elseif big then Color3.fromRGB(255, 228, 240) else C.Cream
        card.Parent = grid
        corner(card, 12)
        stroke(card, if isToday then C.Gold elseif claimed then C.Green elseif big then Color3.fromRGB(196, 72, 150) else C.Muted, if isToday or big then 3 else 1.5)
        lbl(card, tx("วันที่ ", "Day ") .. d, UDim2.fromOffset(4, 6), UDim2.new(1, -8, 0, 24), 18, if big then Color3.fromRGB(176, 48, 120) else C.Wood, Enum.TextXAlignment.Center).Font = Enum.Font.GothamBlack
        local firstItem = nil
        for id in pairs(r.Items or {}) do firstItem = id break end
        local iconId = if r.RarePig then GameIcons.Pig elseif firstItem and ItemRegistry[firstItem] then ItemRegistry[firstItem].Icon else GameIcons.Coin
        icon(card, iconId, UDim2.new(0.5, -26, 0, 34), 52)
        lbl(card, rewardLines(r), UDim2.fromOffset(4, 92), UDim2.new(1, -8, 1, -130), 15, C.Wood, Enum.TextXAlignment.Center)
        local stTxt = if claimed then tx("รับแล้ว ✓", "Claimed ✓") elseif isToday then tx("วันนี้!", "Today!") else tx("ยังไม่ถึง", "Locked")
        lbl(card, stTxt, UDim2.new(0, 4, 1, -32), UDim2.new(1, -8, 0, 26), 16, if claimed then C.Green elseif isToday then C.Gold else C.Muted, Enum.TextXAlignment.Center).Font = Enum.Font.GothamBlack
    end
    local claimBtn = btn(body, if st.ClaimedToday then tx("รับแล้ววันนี้", "Claimed today") else tx("รับรางวัลวันที่ ", "Claim Day ") .. st.Today,
        UDim2.new(0.5, -130, 1, -54), UDim2.fromOffset(260, 50), if st.ClaimedToday then C.Muted else C.Green, 22)
    claimBtn.Activated:Connect(function()
        if st.ClaimedToday or claiming or not rLogin then return end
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
    end)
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
}
local function clientCheck(pig: any, order: any): string?
    if pig.InStorage then return "InStorage" end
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

renderOrders = function()
    if current ~= "Orders" then return end
    for _, c in ipairs(body:GetChildren()) do c:Destroy() end
    local st = orderState
    if not st then
        lbl(body, tx("กำลังโหลด...", "Loading..."), UDim2.fromOffset(0, 0), UDim2.new(1, 0, 0, 30), 18)
        return
    end
    local head = lbl(body, tx(("ลูกค้าสั่งหมูอ้วน ส่งแล้วได้ไอเทม (ไม่ใช่เหรียญ)  •  วันนี้ส่งแล้ว %d/%d"):format(st.Done, st.DailyCap), ("Customers want fat pigs - paid in items (not coins)  •  Today %d/%d"):format(st.Done, st.DailyCap)),
        UDim2.fromOffset(4, 0), UDim2.new(1, -230, 0, 36), 17, C.WoodLight)
    head.TextYAlignment = Enum.TextYAlignment.Center
    local canRefresh = (st.RefreshAllIn or 0) <= 0
    local rb = btn(body, if canRefresh then tx("รีเฟรชทั้งหมด (ฟรี)", "Refresh all (free)") else tx("รีเฟรชใน ", "Refresh in ") .. mmss(st.RefreshAllIn),
        UDim2.new(1, -216, 0, 0), UDim2.fromOffset(212, 36), if canRefresh then C.Blue else C.Muted, 16)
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

    if pickSlot then
        local o = st.Slots[pickSlot]
        if not o or o.Waiting then pickSlot = nil renderOrders() return end
        lbl(body, tx("เลือกหมูที่จะส่ง: ", "Choose a pig: ") .. wantText(o), UDim2.fromOffset(4, 44), UDim2.new(1, -140, 0, 30), 18, C.Wood).Font = Enum.Font.GothamBlack
        local back = btn(body, tx("ย้อนกลับ", "Back"), UDim2.new(1, -128, 0, 42), UDim2.fromOffset(124, 34), C.WoodLight, 16)
        back.Activated:Connect(function() pickSlot = nil renderOrders() end)
        local list = Instance.new("ScrollingFrame")
        list.Position = UDim2.fromOffset(0, 84); list.Size = UDim2.new(1, 0, 1, -84); list.BackgroundTransparency = 1
        list.ScrollBarThickness = 8; list.AutomaticCanvasSize = Enum.AutomaticSize.Y; list.CanvasSize = UDim2.new(); list.BorderSizePixel = 0
        list.Parent = body
        local ll = Instance.new("UIListLayout"); ll.Padding = UDim.new(0, 6); ll.SortOrder = Enum.SortOrder.LayoutOrder; ll.Parent = list
        local pigs = table.clone(st.Pigs or {})
        table.sort(pigs, function(a, b)
            local ea, eb = clientCheck(a, o) == nil, clientCheck(b, o) == nil
            if ea ~= eb then return ea end
            return (a.Weight or 0) > (b.Weight or 0)
        end)
        for i, pig in ipairs(pigs) do
            local why = clientCheck(pig, o)
            local rowF = Instance.new("Frame")
            rowF.LayoutOrder = i; rowF.Size = UDim2.new(1, -12, 0, 46); rowF.BackgroundColor3 = if why then C.Cream else Color3.fromRGB(226, 246, 222)
            rowF.Parent = list; corner(rowF, 10); stroke(rowF, if why then C.Muted else C.Green, 1.5)
            local bn = if isEn() then (pig.BreedNameEN or pig.BreedId) else (pig.BreedNameTH or pig.BreedId)
            lbl(rowF, ("%s  (%s, %s)"):format(tostring(pig.Name or "Pig"), tostring(bn), tostring(pig.Rarity)), UDim2.fromOffset(12, 3), UDim2.new(0.55, -12, 1, -6), 17, C.Wood)
            lbl(rowF, ("%.1f kg"):format(pig.Weight or 0), UDim2.new(0.55, 0, 0, 3), UDim2.new(0.15, 0, 1, -6), 17, if (pig.Weight or 0) >= o.Kg then C.Green else C.Coral)
            if why then
                local r = REASON[why]
                lbl(rowF, if r then tx(r[1], r[2]) else why, UDim2.new(0.7, 0, 0, 3), UDim2.new(0.3, -10, 1, -6), 16, C.Coral, Enum.TextXAlignment.Right)
            else
                local sb = btn(rowF, tx("ส่งตัวนี้", "Deliver"), UDim2.new(1, -130, 0, 5), UDim2.fromOffset(120, 36), C.Green, 17)
                sb.Activated:Connect(function() deliver(pickSlot :: number, pig.Id) end)
            end
        end
        if #pigs == 0 then lbl(list, tx("ไม่มีหมู", "No pigs"), UDim2.fromOffset(0, 0), UDim2.new(1, 0, 0, 30), 18) end
        return
    end

    local grid = Instance.new("Frame")
    grid.Position = UDim2.fromOffset(0, 46); grid.Size = UDim2.new(1, 0, 1, -46); grid.BackgroundTransparency = 1; grid.Parent = body
    local lay = Instance.new("UIGridLayout")
    lay.CellSize = UDim2.new(1 / 3, -10, 1, 0); lay.CellPadding = UDim2.fromOffset(12, 0); lay.SortOrder = Enum.SortOrder.LayoutOrder; lay.Parent = grid
    for i, o in ipairs(st.Slots or {}) do
        local card = Instance.new("Frame")
        card.LayoutOrder = i; card.BackgroundColor3 = if o.Waiting then Color3.fromRGB(232, 222, 206) else C.Cream; card.Parent = grid
        corner(card, 14); stroke(card, if o.Waiting then C.Muted else C.Gold, 2)
        if o.Waiting then
            lbl(card, tx("ลูกค้ากำลังมา...", "Next customer coming..."), UDim2.fromOffset(10, 20), UDim2.new(1, -20, 0, 30), 19, C.WoodLight, Enum.TextXAlignment.Center)
            lbl(card, tx("ออร์เดอร์ใหม่ใน ", "New order in ") .. mmss(o.Remaining or 0), UDim2.fromOffset(10, 60), UDim2.new(1, -20, 0, 30), 20, C.Wood, Enum.TextXAlignment.Center).Font = Enum.Font.GothamBlack
        else
            lbl(card, if isEn() then o.CustomerEN else o.CustomerTH, UDim2.fromOffset(10, 8), UDim2.new(1, -20, 0, 26), 17, C.WoodLight, Enum.TextXAlignment.Center)
            local want = lbl(card, tx("ต้องการ: ", "Wants: ") .. wantText(o), UDim2.fromOffset(10, 36), UDim2.new(1, -20, 0, 48), 19, C.Wood, Enum.TextXAlignment.Center)
            want.Font = Enum.Font.GothamBlack
            lbl(card, tx("ของรางวัล:", "Rewards:"), UDim2.fromOffset(10, 88), UDim2.new(1, -20, 0, 22), 16, C.Green)
            local y = 114
            for id, n in pairs(o.Items or {}) do
                local it = ItemRegistry[id]
                icon(card, it and it.Icon, UDim2.fromOffset(12, y), 34)
                lbl(card, ("%s  x%d"):format(itemName(id), n), UDim2.fromOffset(52, y + 2), UDim2.new(1, -62, 0, 30), 16, C.Wood)
                y += 40
            end
            lbl(card, tx("มูลค่าราคาร้าน ~", "Shop value ~") .. fmt(o.Value or 0) .. tx(" เหรียญ", " coins"), UDim2.new(0, 10, 1, -96), UDim2.new(1, -20, 0, 24), 15, C.WoodLight, Enum.TextXAlignment.Center)
            local db = btn(card, tx("ส่งหมู", "Deliver pig"), UDim2.new(0.5, -90, 1, -62), UDim2.fromOffset(180, 48), if st.Done >= st.DailyCap then C.Muted else C.Green, 20)
            db.Activated:Connect(function()
                if st.Done >= st.DailyCap then showToast(errText("DailyCap")) return end
                pickSlot = i
                renderOrders()
            end)
        end
    end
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
ordersBtn.Activated:Connect(openOrders)

ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt)
    if prompt.Name == "NPCOrderBoardPrompt" then
        openOrders()
    end
end)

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

-- language refresh for tile captions
task.spawn(function()
    while true do
        task.wait(2)
        loginCap.Text = tx("ล็อกอิน", "Login")
        ordersCap.Text = tx("ออร์เดอร์", "Orders")
    end
end)

-- popup on join if today's reward is not claimed yet
task.delay(8, function()
    local st = refreshLogin()
    if st and not st.ClaimedToday and current == nil then
        openLogin()
    end
end)
