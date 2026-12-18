--!strict
--[[
    CustomPlayerList (LocalScript, StarterPlayerScripts.UI)
    Replaces default CoreGui PlayerList with a clean top-right list supporting:
      - Role tags in front of player name: [ Dev ] (gold) / [ Beta Test ] (sky blue)
      - Columns: People | Level | Money
      - Tab key + collapse button toggle
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")
local UserInputService = game:GetService("UserInputService")
local GuiService = game:GetService("GuiService") -- [PeopleButton 2026-12-18]

local TagTemplates = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("TagTemplates"))

local localPlayer = Players.LocalPlayer
local playerGui = localPlayer:WaitForChild("PlayerGui")

-- Disable built-in CoreGui PlayerList
task.spawn(function()
    for _ = 1, 10 do
        local ok = pcall(function()
            StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.PlayerList, false)
        end)
        if ok then break end
        task.wait(0.25)
    end
end)

local old = playerGui:FindFirstChild("CustomPlayerListGui")
if old then old:Destroy() end

local gui = Instance.new("ScreenGui")
gui.Name = "CustomPlayerListGui"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = false
gui.DisplayOrder = 50
gui.Parent = playerGui

local function formatComma(n: number): string
    local s = tostring(math.floor(n))
    local pos = #s % 3
    if pos == 0 then pos = 3 end
    local res = string.sub(s, 1, pos)
    for i = pos + 1, #s, 3 do
        res = res .. "," .. string.sub(s, i, i + 2)
    end
    return res
end

local PANEL_W = 360
local COL_LVL_W = 52
local COL_MONEY_W = 92

local function isMobileLayout(): boolean
    local sz = gui.AbsoluteSize
    return sz.X > 0 and (sz.X < 840 or (UserInputService.TouchEnabled and sz.X < 1020))
end

local function getRightHudLeftEdge(): number
    local sz = gui.AbsoluteSize
    local hud = playerGui:FindFirstChild("HappyPigGameHUD")
    local rightBars = hud and hud:FindFirstChild("RightResourceBars")
    if rightBars and rightBars:IsA("GuiObject") and rightBars.Visible and rightBars.AbsoluteSize.X > 20 then
        return math.max(110, rightBars.AbsolutePosition.X - 12)
    end
    return math.max(110, sz.X - 260)
end

local panel = Instance.new("Frame")
panel.Name = "PlayerListPanel"
panel.AnchorPoint = Vector2.new(1, 0)
panel.Position = UDim2.new(1, -12, 0, 12)
panel.Size = UDim2.fromOffset(PANEL_W, 96)
panel.BackgroundColor3 = Color3.fromRGB(24, 26, 32)
panel.BackgroundTransparency = 0.22
panel.BorderSizePixel = 0
panel.Parent = gui

local pCorner = Instance.new("UICorner")
pCorner.CornerRadius = UDim.new(0, 10)
pCorner.Parent = panel

local pStroke = Instance.new("UIStroke")
pStroke.Color = Color3.fromRGB(255, 255, 255)
pStroke.Transparency = 0.85
pStroke.Thickness = 1
pStroke.Parent = panel

-- Header Row
local header = Instance.new("Frame")
header.Name = "Header"
header.Size = UDim2.new(1, 0, 0, 32)
header.BackgroundTransparency = 1
header.Parent = panel

local closeBtn = Instance.new("TextButton")
closeBtn.Name = "CloseBtn"
closeBtn.Position = UDim2.fromOffset(6, 4)
closeBtn.Size = UDim2.fromOffset(24, 24)
closeBtn.BackgroundTransparency = 1
closeBtn.Font = Enum.Font.GothamBold
closeBtn.TextSize = 16
closeBtn.TextColor3 = Color3.fromRGB(220, 224, 232)
closeBtn.Text = "×"
closeBtn.Parent = header

local function makeHeaderLbl(name: string, xPos: UDim, w: number, text: string, align: Enum.TextXAlignment)
    local lbl = Instance.new("TextLabel")
    lbl.Name = name
    lbl.Position = xPos
    lbl.Size = UDim2.fromOffset(w, 32)
    lbl.BackgroundTransparency = 1
    lbl.Font = Enum.Font.GothamMedium
    lbl.TextSize = 13
    lbl.TextColor3 = Color3.fromRGB(190, 198, 212)
    lbl.TextXAlignment = align
    lbl.Text = text
    lbl.Parent = header
    return lbl
end

makeHeaderLbl("People", UDim2.fromOffset(32, 0), 170, "People", Enum.TextXAlignment.Left)
makeHeaderLbl("Money", UDim2.new(1, -COL_MONEY_W - 10, 0, 0), COL_MONEY_W, "Money", Enum.TextXAlignment.Right)
makeHeaderLbl("Level", UDim2.new(1, -COL_MONEY_W - COL_LVL_W - 14, 0, 0), COL_LVL_W, "Level", Enum.TextXAlignment.Right)

local hLine = Instance.new("Frame")
hLine.Position = UDim2.fromOffset(8, 32)
hLine.Size = UDim2.new(1, -16, 0, 1)
hLine.BackgroundColor3 = Color3.fromRGB(255, 255, 255)
hLine.BackgroundTransparency = 0.86
hLine.BorderSizePixel = 0
hLine.Parent = panel

local listFrame = Instance.new("ScrollingFrame")
listFrame.Name = "Rows"
listFrame.Position = UDim2.fromOffset(0, 35)
listFrame.Size = UDim2.new(1, 0, 1, -39)
listFrame.BackgroundTransparency = 1
listFrame.BorderSizePixel = 0
listFrame.ScrollBarThickness = 4
listFrame.CanvasSize = UDim2.new()
listFrame.AutomaticCanvasSize = Enum.AutomaticSize.Y
listFrame.Parent = panel

local listLayout = Instance.new("UIListLayout")
listLayout.SortOrder = Enum.SortOrder.LayoutOrder
listLayout.Padding = UDim.new(0, 2)
listLayout.Parent = listFrame

-- Collapsed Pill Toggle
local openBtn = Instance.new("TextButton")
openBtn.Name = "OpenPlayerListBtn"
openBtn.AnchorPoint = Vector2.new(1, 0)
openBtn.Position = UDim2.new(1, -12, 0, 12)
openBtn.Size = UDim2.fromOffset(108, 30)
openBtn.BackgroundColor3 = Color3.fromRGB(24, 26, 32)
openBtn.BackgroundTransparency = 0.22
openBtn.BorderSizePixel = 0
openBtn.Font = Enum.Font.GothamBold
openBtn.TextSize = 13
openBtn.TextColor3 = Color3.fromRGB(235, 240, 248)
openBtn.Text = "People (1)"
openBtn.Visible = false
openBtn.Parent = gui

local obCorner = Instance.new("UICorner")
obCorner.CornerRadius = UDim.new(0, 8)
obCorner.Parent = openBtn

local listOpen = not isMobileLayout()

-- [PeopleButton 2026-12-18] full-screen panels that reach into the top-bar row (Expedition dock) hide the pill while open
local function fullscreenPanelOpen(): boolean
    local ex = playerGui:FindFirstChild("ExpeditionUI")
    local w = ex and ex:FindFirstChild("Window")
    return ex ~= nil and ex:IsA("ScreenGui") and ex.Enabled and w ~= nil and w:IsA("GuiObject") and w.Visible
end

local function setListVisible(show: boolean)
    listOpen = show
    panel.Visible = show
    -- On PC: works like default Roblox PlayerList (Tab shows, Tab hides completely with no leftover pill!)
    -- On Mobile: show compact People (N) pill at top-right corner when list is closed
    openBtn.Visible = (not show) and isMobileLayout() and not fullscreenPanelOpen()
end

local function applyResponsiveLayout()
    local sz = gui.AbsoluteSize
    if sz.X <= 0 then return end
    local mobile = isMobileLayout()

    local hud = playerGui:FindFirstChild("HappyPigGameHUD")
    local rightBars = hud and hud:FindFirstChild("RightResourceBars")
    if rightBars and rightBars:IsA("GuiObject") then
        local targetY = if mobile then 42 else 14
        if rightBars.Position.Y.Offset ~= targetY then
            rightBars.Position = UDim2.new(1, -18, 0, targetY)
        end
    end

    local count = #Players:GetPlayers()
    openBtn.Text = ("People (%d)"):format(count)
    openBtn.Visible = (not listOpen) and mobile and not fullscreenPanelOpen()

    if mobile then
        -- Top-right corner on mobile (RightResourceBars sits cleanly below at y=42)
        openBtn.AnchorPoint = Vector2.new(1, 0)
        openBtn.Size = UDim2.fromOffset(92, 26)
        openBtn.TextSize = 12
        openBtn.Position = UDim2.new(1, -12, 0, 8)
        -- [PeopleButton 2026-12-18] owner: move the People pill up into the Roblox top-bar row, far right,
        -- so it never covers panel headers / close buttons (the GUI area starts below the top bar)
        local tb = GuiService.TopbarInset
        if tb.Height >= 26 and tb.Width >= 120 then
            local origin = GuiService:GetGuiInset() -- screen offset of this GUI's (0,0)
            openBtn.Position = UDim2.fromOffset(tb.Max.X - 10 - origin.X, math.floor((tb.Height - 26) / 2) - origin.Y)
        end

        local pw = math.clamp(sz.X - 24, 260, 340)
        local rowH = 26
        local rowsH = math.min(count, 6) * (rowH + 2)
        panel.AnchorPoint = Vector2.new(1, 0)
        panel.Position = UDim2.new(1, -12, 0, 8)
        panel.Size = UDim2.fromOffset(pw, math.max(64, 40 + rowsH))
    else
        -- PC: very top-right corner (same spot as default Roblox PlayerList), toggled cleanly with Tab!
        local pw = math.min(PANEL_W, math.max(280, sz.X - 24))
        local rowH = 30
        local rowsH = math.min(count, 8) * (rowH + 2)
        panel.AnchorPoint = Vector2.new(1, 0)
        panel.Position = UDim2.new(1, -12, 0, 12)
        panel.Size = UDim2.fromOffset(pw, math.max(68, 40 + rowsH))
    end
end

closeBtn.Activated:Connect(function()
    setListVisible(false)
end)
openBtn.Activated:Connect(function()
    setListVisible(true)
end)

UserInputService.InputBegan:Connect(function(input, gp)
    if not gp and input.KeyCode == Enum.KeyCode.Tab then
        setListVisible(not listOpen)
    end
end)

gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(applyResponsiveLayout)
GuiService:GetPropertyChangedSignal("TopbarInset"):Connect(applyResponsiveLayout) -- [PeopleButton 2026-12-18]
task.spawn(function() -- [PeopleButton 2026-12-18] watch the Expedition dock window
    local ex = playerGui:WaitForChild("ExpeditionUI", 60)
    local w = ex and ex:WaitForChild("Window", 30)
    if ex and w then
        w:GetPropertyChangedSignal("Visible"):Connect(applyResponsiveLayout)
        ex:GetPropertyChangedSignal("Enabled"):Connect(applyResponsiveLayout)
        applyResponsiveLayout()
    end
end)
task.defer(function()
    local hud = playerGui:WaitForChild("HappyPigGameHUD", 10)
    local rb = hud and hud:WaitForChild("RightResourceBars", 10)
    if rb and rb:IsA("GuiObject") then
        rb:GetPropertyChangedSignal("AbsolutePosition"):Connect(applyResponsiveLayout)
        rb:GetPropertyChangedSignal("AbsoluteSize"):Connect(applyResponsiveLayout)
    end
    setListVisible(not isMobileLayout())
    applyResponsiveLayout()
end)

local rowsByPlayer: { [Player]: { frame: Frame, nameLbl: TextLabel, lvlLbl: TextLabel, moneyLbl: TextLabel, conns: { RBXScriptConnection } } } = {}

local function getStat(p: Player, statName: string, attrName: string, fallback: number): number
    local ls = p:FindFirstChild("leaderstats")
    local v = ls and ls:FindFirstChild(statName)
    if v and (v:IsA("IntValue") or v:IsA("NumberValue")) then
        return tonumber(v.Value) or fallback
    end
    local attr = p:GetAttribute(attrName)
    if type(attr) == "number" then
        return attr
    end
    return fallback
end

local escapeRich = TagTemplates.EscapeRich
local formatTagRich = TagTemplates.FormatTagRich

local function getRoleInfo(p: Player): (string, string, string, number)
    local custom = p:GetAttribute("CustomTag")
    if type(custom) == "string" and custom ~= "" then
        local st = tostring(p:GetAttribute("CustomTagStyle") or "Normal")
        local col = tostring(p:GetAttribute("CustomTagColor") or "#FFD24C")
        if custom == "Beta Tester" then custom = "Beta Test" end
        return custom, st, col, 0
    end
    local tag = p:GetAttribute("PlayerRoleTag")
    if tag == "Dev" or (tag == nil and p:GetAttribute("IsGameAdmin") == true) then
        return "Dev", "Normal", "#FFD24C", 0
    end
    if tag == "Beta Test" or tag == "Beta Tester" or (tag == nil and p:GetAttribute("IsBetaTester") == true) then
        return "Beta Test", "Normal", "#6EE2FF", 1000000
    end
    if type(tag) == "string" and tag ~= "" then
        return tag, "Normal", "#A8EEB2", 1500000
    end
    return "", "Normal", "#FFFFFF", 2000000
end

local function updateRow(p: Player)
    local r = rowsByPlayer[p]
    if not r then return end

    local tagText, style, hexCol, rankPri = getRoleInfo(p)
    local safeName = escapeRich(p.DisplayName or p.Name)
    if tagText ~= "" then
        r.nameLbl.Text = formatTagRich(tagText, style, hexCol) .. " " .. safeName
    else
        r.nameLbl.Text = safeName
    end

    local level = math.max(1, getStat(p, "Level", "FarmExpLevel", 1))
    local money = getStat(p, "Money", "Coins", 0)

    r.lvlLbl.Text = tostring(math.floor(level))
    r.moneyLbl.Text = formatComma(money)
    r.frame.LayoutOrder = rankPri - math.floor(money)
end

local function resizePanel()
    applyResponsiveLayout()
end

local function addPlayer(p: Player)
    if rowsByPlayer[p] then return end

    local row = Instance.new("Frame")
    row.Name = "Player_" .. p.Name
    row.Size = UDim2.new(1, 0, 0, 30)
    row.BackgroundColor3 = Color3.fromRGB(255, 255, 255)
    row.BackgroundTransparency = if p == localPlayer then 0.90 else 1
    row.BorderSizePixel = 0
    row.Parent = listFrame

    local nameLbl = Instance.new("TextLabel")
    nameLbl.Name = "NameTag"
    nameLbl.Position = UDim2.fromOffset(10, 0)
    nameLbl.Size = UDim2.new(1, -(COL_MONEY_W + COL_LVL_W + 28), 1, 0)
    nameLbl.BackgroundTransparency = 1
    nameLbl.RichText = true
    nameLbl.Font = Enum.Font.GothamBold
    nameLbl.TextSize = 14
    nameLbl.TextColor3 = Color3.fromRGB(246, 248, 252)
    nameLbl.TextXAlignment = Enum.TextXAlignment.Left
    nameLbl.TextTruncate = Enum.TextTruncate.AtEnd
    nameLbl.Parent = row

    local function makeCell(name: string, xPos: UDim, w: number, col: Color3): TextLabel
        local lbl = Instance.new("TextLabel")
        lbl.Name = name
        lbl.Position = xPos
        lbl.Size = UDim2.fromOffset(w, 30)
        lbl.BackgroundTransparency = 1
        lbl.Font = Enum.Font.GothamBold
        lbl.TextSize = 14
        lbl.TextColor3 = col
        lbl.TextXAlignment = Enum.TextXAlignment.Right
        lbl.Parent = row
        return lbl
    end

    local moneyLbl = makeCell("Money", UDim2.new(1, -COL_MONEY_W - 10, 0, 0), COL_MONEY_W, Color3.fromRGB(255, 232, 138))
    local lvlLbl = makeCell("Level", UDim2.new(1, -COL_MONEY_W - COL_LVL_W - 14, 0, 0), COL_LVL_W, Color3.fromRGB(168, 238, 178))

    local conns: { RBXScriptConnection } = {}
    local function hookAttr(attr: string)
        table.insert(conns, p:GetAttributeChangedSignal(attr):Connect(function()
            updateRow(p)
        end))
    end
    hookAttr("FarmExpLevel")
    hookAttr("Coins")
    hookAttr("PlayerRoleTag")
    hookAttr("IsGameAdmin")
    hookAttr("IsBetaTester")
    hookAttr("CustomTag")
    hookAttr("CustomTagStyle")
    hookAttr("CustomTagColor")

    local function hookLeaderstats(ls: Instance)
        for _, child in ipairs(ls:GetChildren()) do
            if child:IsA("IntValue") or child:IsA("NumberValue") then
                table.insert(conns, child.Changed:Connect(function()
                    updateRow(p)
                end))
            end
        end
        table.insert(conns, ls.ChildAdded:Connect(function(child)
            if child:IsA("IntValue") or child:IsA("NumberValue") then
                table.insert(conns, child.Changed:Connect(function()
                    updateRow(p)
                end))
                updateRow(p)
            end
        end))
    end

    local ls = p:FindFirstChild("leaderstats")
    if ls then hookLeaderstats(ls) end
    table.insert(conns, p.ChildAdded:Connect(function(ch)
        if ch.Name == "leaderstats" then
            hookLeaderstats(ch)
            updateRow(p)
        end
    end))

    rowsByPlayer[p] = {
        frame = row,
        nameLbl = nameLbl,
        lvlLbl = lvlLbl,
        moneyLbl = moneyLbl,
        conns = conns,
    }
    updateRow(p)
    resizePanel()
end

local function removePlayer(p: Player)
    local r = rowsByPlayer[p]
    if not r then return end
    for _, c in ipairs(r.conns) do
        c:Disconnect()
    end
    r.frame:Destroy()
    rowsByPlayer[p] = nil
    resizePanel()
end

Players.PlayerAdded:Connect(addPlayer)
Players.PlayerRemoving:Connect(removePlayer)
for _, p in ipairs(Players:GetPlayers()) do
    addPlayer(p)
end
resizePanel()
