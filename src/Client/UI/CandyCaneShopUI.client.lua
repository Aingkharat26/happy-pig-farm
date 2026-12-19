--!strict
--[[
    ============================================================
    CANDY CANE EXCHANGE SHOP UI (Merry the Elf NPC)
    ============================================================
    Triggered by ProximityPrompt "CandyCaneShopPrompt" on MerryTheElf.
    - Slots 1-4: Empty / Coming Soon
    - Slot 5: Christmas Farm Arch (Gate Skin) - 300 CC
    - Slot 6: LM002 Christmas Magic Sleigh Pig - 1,500 CC
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ProximityPromptService = game:GetService("ProximityPromptService")
local UserInputService = game:GetService("UserInputService")
local TweenService = game:GetService("TweenService")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local PigPortrait3D = require(Shared.Modules.PigPortrait3D)

local BG_ASSET = "rbxassetid://133842668917679"
local ARCH_ICON_ASSET = "rbxassetid://117667353433160"
local PIG_P025_ICON_ASSET = "rbxassetid://140497757083588"

local function isEn(): boolean
    return (player:GetAttribute("PigUILanguage") or "th") == "en"
end

local function formatNumber(n: number): string
    local s = tostring(math.floor(n))
    local k
    while true do
        s, k = string.gsub(s, "^(-?%d+)(%d%d%d)", "%1,%2")
        if k == 0 then break end
    end
    return s
end

local function addCorner(inst: Instance, r: number)
    local c = Instance.new("UICorner")
    c.CornerRadius = UDim.new(0, r)
    c.Parent = inst
end

local function addStroke(inst: Instance, col: Color3, thick: number)
    local st = Instance.new("UIStroke")
    st.Color = col
    st.Thickness = thick
    st.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
    st.Parent = inst
end

local function fitText(lbl: TextLabel | TextButton, minSz: number, maxSz: number)
    lbl.TextScaled = true
    lbl.TextTruncate = Enum.TextTruncate.AtEnd
    local tc = Instance.new("UITextSizeConstraint")
    tc.MinTextSize = minSz
    tc.MaxTextSize = maxSz
    tc.Parent = lbl
end

-- ScreenGui (IgnoreGuiInset = true so zero dark topbar behind GUI!)
local gui = Instance.new("ScreenGui")
gui.Name = "CandyCaneExchangeShopGui"
gui.ResetOnSpawn = false
-- [MobileLayout 2026-12-14] false = the board stays below the Roblox top-bar buttons on phones
gui.IgnoreGuiInset = false
gui.ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets
gui.DisplayOrder = 32
gui.Enabled = false
gui.Parent = playerGui

-- Invisible click-catcher backdrop (transparent per user preference)
local backdrop = Instance.new("TextButton")
backdrop.Name = "Backdrop"
backdrop.Size = UDim2.fromScale(1, 1)
backdrop.BackgroundTransparency = 1
backdrop.Text = ""
backdrop.AutoButtonColor = false
backdrop.ZIndex = 1
backdrop.Parent = gui

-- Main Shop Board Image (1024x867 aspect = 1.1811, responsive UIScale for short phones)
local board = Instance.new("ImageLabel")
board.Name = "ShopBoard"
board.AnchorPoint = Vector2.new(0.5, 0.5)
board.Position = UDim2.fromScale(0.5, 0.5)
board.Size = UDim2.fromOffset(860, 728)
board.BackgroundTransparency = 1
board.Image = BG_ASSET
board.ScaleType = Enum.ScaleType.Fit
board.ZIndex = 5
board.Parent = gui

local boardScale = Instance.new("UIScale")
boardScale.Name = "FitScale"
boardScale.Scale = 1
boardScale.Parent = board

local boardFitK = 1
local function fitBoardToScreen()
    local area = gui.AbsoluteSize
    if area.X < 2 or area.Y < 2 then return end
    boardFitK = math.clamp(math.min((area.X * 0.94) / 860, (area.Y * 0.94) / 728), 0.35, 1)
    if gui.Enabled then
        boardScale.Scale = boardFitK
    end
end
fitBoardToScreen()
gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(fitBoardToScreen)

-- Toast notification bar inside shop
local toastLbl = Instance.new("TextLabel")
toastLbl.Name = "Toast"
toastLbl.AnchorPoint = Vector2.new(0.5, 1)
toastLbl.Position = UDim2.fromScale(0.5, 0.98)
toastLbl.Size = UDim2.fromScale(0.68, 0.055)
toastLbl.BackgroundColor3 = Color3.fromRGB(28, 72, 42)
toastLbl.BackgroundTransparency = 0.08
toastLbl.Font = Enum.Font.FredokaOne
toastLbl.TextColor3 = Color3.fromRGB(255, 250, 232)
toastLbl.Text = ""
toastLbl.Visible = false
toastLbl.ZIndex = 40
toastLbl.Parent = board
addCorner(toastLbl, 10)
addStroke(toastLbl, Color3.fromRGB(242, 198, 78), 2)
fitText(toastLbl, 11, 18)

local toastSeq = 0
local function showShopToast(msg: string, bgCol: Color3)
    toastSeq += 1
    local mySeq = toastSeq
    toastLbl.Text = msg
    toastLbl.BackgroundColor3 = bgCol
    toastLbl.Visible = true
    task.delay(2.8, function()
        if toastSeq == mySeq then
            toastLbl.Visible = false
        end
    end)
end

-- Close X Hit Button (aligned over painted red X circle)
local closeBtn = Instance.new("TextButton")
closeBtn.Name = "CloseBtn"
closeBtn.Position = UDim2.fromScale(0.9063, 0.0346)
closeBtn.Size = UDim2.fromScale(0.0645, 0.0761)
closeBtn.BackgroundTransparency = 1
closeBtn.Text = ""
closeBtn.ZIndex = 20
closeBtn.Parent = board

-- Top Subtitle Text
local subLbl = Instance.new("TextLabel")
subLbl.Name = "Subtitle"
subLbl.Position = UDim2.fromScale(0.22, 0.112)
subLbl.Size = UDim2.fromScale(0.54, 0.036)
subLbl.BackgroundTransparency = 1
subLbl.Font = Enum.Font.FredokaOne
subLbl.TextColor3 = Color3.fromRGB(255, 244, 212)
subLbl.TextStrokeTransparency = 0.35
subLbl.TextStrokeColor3 = Color3.fromRGB(16, 46, 28)
subLbl.ZIndex = 12
subLbl.Parent = board
fitText(subLbl, 10, 17)

-- Live Candy Canes Value inside top-right pill
local ccValLbl = Instance.new("TextLabel")
ccValLbl.Name = "CandyCaneValue"
ccValLbl.Position = UDim2.fromScale(0.816, 0.146)
ccValLbl.Size = UDim2.fromScale(0.088, 0.038)
ccValLbl.BackgroundTransparency = 1
ccValLbl.Font = Enum.Font.FredokaOne
ccValLbl.TextColor3 = Color3.fromRGB(255, 246, 208)
ccValLbl.TextXAlignment = Enum.TextXAlignment.Left
ccValLbl.ZIndex = 12
ccValLbl.Parent = board
fitText(ccValLbl, 10, 18)

-- Dynamic Cards Overlay Layer
local cardsLayer = Instance.new("Frame")
cardsLayer.Name = "CardsLayer"
cardsLayer.Size = UDim2.fromScale(1, 1)
cardsLayer.BackgroundTransparency = 1
cardsLayer.ZIndex = 10
cardsLayer.Parent = board

-- Exact measured grid coordinates on 1024x867 template
local COL_PREVIEW_X = { 0.1162, 0.3887, 0.6611 }
local COL_TEXT_X    = { 0.1152, 0.3877, 0.6602 }
local ROW_PREVIEW_Y = { 0.2238, 0.5767 }
local ROW_TITLE_Y   = { 0.4106, 0.7636 }
local ROW_PRICE_Y   = { 0.4452, 0.7982 }
local ROW_BTN_Y     = { 0.4810, 0.8339 }

local state = {
    CandyCanes = tonumber(player:GetAttribute("CandyCanes")) or 0,
    UnlockedSkins = {} :: { [string]: boolean },
    EquippedSkin = "",
    RedeemedItems = {} :: { [string]: boolean },
}
local busy = false

local function closeShop()
    gui.Enabled = false
end
closeBtn.Activated:Connect(closeShop)
backdrop.Activated:Connect(closeShop)

local renderCards: () -> ()

local function refreshBalanceText()
    local cc = tonumber(player:GetAttribute("CandyCanes")) or state.CandyCanes or 0
    state.CandyCanes = cc
    ccValLbl.Text = formatNumber(cc) .. " CC"
end

local function invokeShop(action: string, itemId: string?)
    local remote = Remotes:FindFirstChild("CandyCaneShopAction") :: RemoteFunction?
    if not remote then return false, "Unavailable" end
    local ok, sok, res = pcall(function()
        return remote:InvokeServer(action, itemId)
    end)
    if not ok then return false, "Unavailable" end
    return sok, res
end

renderCards = function()
    for _, ch in ipairs(cardsLayer:GetChildren()) do
        ch:Destroy()
    end

    local en = isEn()
    subLbl.Text = if en
        then "🎄 LIMITED CHRISTMAS EVENT • CANDY CANE EXCHANGE! 🎄"
        else "🎄 กิจกรรมคริสต์มาส • ร้านแลกแคนดี้ (Merry the Elf) 🎄"
    refreshBalanceText()

    -- Ribbon labels for Slots 5 & 6
    local rib5 = Instance.new("TextLabel")
    rib5.Position = UDim2.fromScale(0.4268, 0.5709)
    rib5.Size = UDim2.fromScale(0.1494, 0.0219)
    rib5.BackgroundTransparency = 1
    rib5.Font = Enum.Font.FredokaOne
    rib5.TextColor3 = Color3.fromRGB(255, 245, 200)
    rib5.Text = if en then "EVENT SPECIAL" else "สกินพิเศษคริสต์มาส"
    rib5.ZIndex = 16
    rib5.Parent = cardsLayer
    fitText(rib5, 8, 13)

    local rib6 = Instance.new("TextLabel")
    rib6.Position = UDim2.fromScale(0.6992, 0.5709)
    rib6.Size = UDim2.fromScale(0.1494, 0.0219)
    rib6.BackgroundTransparency = 1
    rib6.Font = Enum.Font.FredokaOne
    rib6.TextColor3 = Color3.fromRGB(255, 245, 200)
    rib6.Text = if en then "LIMITED EVENT PIG" else "หมูลิมิเต็ดอีเว้นท์"
    rib6.ZIndex = 16
    rib6.Parent = cardsLayer
    fitText(rib6, 8, 13)

    local slotDefs = {
        { slot = 1, col = 1, row = 1, kind = "Empty" },
        { slot = 2, col = 2, row = 1, kind = "Empty" },
        { slot = 3, col = 3, row = 1, kind = "Empty" },
        { slot = 4, col = 1, row = 2, kind = "Empty" },
        {
            slot = 5, col = 2, row = 2, kind = "GateSkin",
            id = "Skin_ChristmasFarmArch", skinName = "ChristmasFarmArch",
            titleEN = "Christmas Farm Arch", titleTH = "ซุ้มประตูฟาร์มคริสต์มาส",
            cost = 300,
        },
        {
            slot = 6, col = 3, row = 2, kind = "Pig",
            id = "Pig_P025", breedId = "LM002",
            titleEN = "Christmas Sleigh Pig", titleTH = "หมูรถเลื่อนคริสต์มาส",
            cost = 1500,
        },
    }

    for _, def in ipairs(slotDefs) do
        local px = COL_PREVIEW_X[def.col]
        local tx = COL_TEXT_X[def.col]
        local py = if def.slot >= 5 then 0.6044 else ROW_PREVIEW_Y[def.row]
        local ph = if def.slot >= 5 then 0.1453 else 0.1730

        -- Preview Container (inset slightly so dashed border frames the rounded card!)
        local prevFrame = Instance.new("Frame")
        prevFrame.Name = "Preview_" .. def.slot
        prevFrame.Position = UDim2.fromScale(px + 0.004, py + 0.003)
        prevFrame.Size = UDim2.fromScale(0.2186, ph - 0.007)
        prevFrame.BackgroundTransparency = 1
        prevFrame.ClipsDescendants = true
        prevFrame.ZIndex = 12
        prevFrame.Parent = cardsLayer

        -- Title Label
        local titleLbl = Instance.new("TextLabel")
        titleLbl.Position = UDim2.fromScale(tx, ROW_TITLE_Y[def.row])
        titleLbl.Size = UDim2.fromScale(0.2275, 0.0334)
        titleLbl.BackgroundTransparency = 1
        titleLbl.Font = Enum.Font.FredokaOne
        titleLbl.TextColor3 = Color3.fromRGB(78, 46, 28)
        titleLbl.ZIndex = 14
        titleLbl.Parent = cardsLayer
        fitText(titleLbl, 9, 16)

        -- Price Label
        local priceLbl = Instance.new("TextLabel")
        priceLbl.Position = UDim2.fromScale(tx, ROW_PRICE_Y[def.row])
        priceLbl.Size = UDim2.fromScale(0.2275, 0.0334)
        priceLbl.BackgroundTransparency = 1
        priceLbl.Font = Enum.Font.FredokaOne
        priceLbl.TextColor3 = Color3.fromRGB(184, 44, 44)
        priceLbl.ZIndex = 14
        priceLbl.Parent = cardsLayer
        fitText(priceLbl, 9, 16)

        -- Action Button
        local btn = Instance.new("TextButton")
        btn.Position = UDim2.fromScale(tx, ROW_BTN_Y[def.row])
        btn.Size = UDim2.fromScale(0.2275, 0.0461)
        btn.Font = Enum.Font.FredokaOne
        btn.TextColor3 = Color3.fromRGB(255, 252, 244)
        btn.BorderSizePixel = 0
        btn.ZIndex = 15
        btn.Parent = cardsLayer
        addCorner(btn, 9)
        fitText(btn, 10, 17)

        if def.kind == "Empty" then
            local soonLbl = Instance.new("TextLabel")
            soonLbl.Size = UDim2.fromScale(1, 1)
            soonLbl.BackgroundTransparency = 1
            soonLbl.Font = Enum.Font.FredokaOne
            soonLbl.TextColor3 = Color3.fromRGB(178, 154, 122)
            soonLbl.Text = if en then "Coming Soon" else "เร็วๆ นี้"
            soonLbl.ZIndex = 13
            soonLbl.Parent = prevFrame
            fitText(soonLbl, 10, 18)

            titleLbl.Text = "---"
            titleLbl.TextColor3 = Color3.fromRGB(168, 148, 124)
            priceLbl.Text = "--- CC"
            priceLbl.TextColor3 = Color3.fromRGB(168, 148, 124)
            btn.Text = if en then "COMING SOON" else "เร็วๆ นี้"
            btn.BackgroundColor3 = Color3.fromRGB(168, 158, 142)
            btn.AutoButtonColor = false
            btn.Active = false
            addStroke(btn, Color3.fromRGB(132, 122, 108), 1.5)
        elseif def.kind == "GateSkin" then
            local img = Instance.new("ImageLabel")
            img.Size = UDim2.fromScale(1, 1)
            img.BackgroundTransparency = 1
            img.Image = ARCH_ICON_ASSET
            img.ScaleType = Enum.ScaleType.Fit
            img.ZIndex = 13
            img.Parent = prevFrame
            addCorner(img, 8)

            titleLbl.Text = if en then def.titleEN else def.titleTH
            local owned = state.UnlockedSkins[def.skinName] == true
            local equipped = state.EquippedSkin == def.skinName
            if owned then
                priceLbl.Text = if equipped
                    then (if en then "✓ Equipped on Farm" else "✓ กำลังใช้งานที่ฟาร์ม")
                    else (if en then "✓ Unlocked" else "✓ ปลดล็อกแล้ว")
                priceLbl.TextColor3 = Color3.fromRGB(46, 134, 68)
                btn.Text = if equipped
                    then (if en then "UNEQUIP" else "ถอดสกินออก")
                    else (if en then "EQUIP SKIN" else "สวมใส่สกิน")
                btn.BackgroundColor3 = if equipped then Color3.fromRGB(216, 142, 36) else Color3.fromRGB(48, 134, 206)
                addStroke(btn, if equipped then Color3.fromRGB(146, 88, 18) else Color3.fromRGB(28, 86, 142), 2)
            else
                priceLbl.Text = "🍬 " .. formatNumber(def.cost) .. " CC"
                local canBuy = state.CandyCanes >= def.cost
                btn.Text = if en then "REDEEM" else "แลกรับสกิน"
                btn.BackgroundColor3 = if canBuy then Color3.fromRGB(58, 166, 74) else Color3.fromRGB(142, 146, 138)
                addStroke(btn, if canBuy then Color3.fromRGB(32, 108, 44) else Color3.fromRGB(102, 106, 98), 2)
            end

            btn.Activated:Connect(function()
                if busy then return end
                busy = true
                btn.Text = "..."
                local ok, res = invokeShop("Redeem", def.id)
                busy = false
                if ok and type(res) == "table" then
                    state.CandyCanes = res.CandyCanes or state.CandyCanes
                    state.UnlockedSkins = res.UnlockedSkins or state.UnlockedSkins
                    state.EquippedSkin = res.EquippedSkin or ""
                    if res.Action == "UnlockedAndEquipped" then
                        showShopToast(if en then "Unlocked & Equipped Christmas Farm Arch!" else "แลกและติดตั้งซุ้มประตูฟาร์มคริสต์มาสแล้ว!", Color3.fromRGB(44, 136, 68))
                    elseif res.Action == "Equipped" then
                        showShopToast(if en then "Equipped Christmas Farm Arch!" else "ติดตั้งซุ้มประตูฟาร์มคริสต์มาสแล้ว!", Color3.fromRGB(42, 122, 192))
                    else
                        showShopToast(if en then "Restored Default Farm Arch." else "เปลี่ยนกลับเป็นซุ้มประตูฟาร์มเดิมแล้ว", Color3.fromRGB(132, 92, 48))
                    end
                    renderCards()
                else
                    local errMsg = if res == "InsufficientCandyCanes"
                        then (if en then "Not enough Candy Canes (Need 300 CC)" else "แคนดี้ไม่พอ! (ต้องการ 300 CC)")
                        else (if en then "Exchange failed!" else "ไม่สามารถแลกได้ในขณะนี้")
                    showShopToast(errMsg, Color3.fromRGB(186, 52, 52))
                    renderCards()
                end
            end)
        elseif def.kind == "Pig" then
            local img = Instance.new("ImageLabel")
            img.Size = UDim2.fromScale(1, 1)
            img.BackgroundTransparency = 1
            img.Image = PIG_P025_ICON_ASSET
            img.ScaleType = Enum.ScaleType.Fit
            img.ZIndex = 13
            img.Parent = prevFrame
            addCorner(img, 8)

            titleLbl.Text = if en then def.titleEN else def.titleTH
            local alreadyRedeemed = state.RedeemedItems[def.id] == true
            if alreadyRedeemed then
                priceLbl.Text = if en then "✓ Redeemed (1/1)" else "✓ แลกรับแล้ว (1/1)"
                priceLbl.TextColor3 = Color3.fromRGB(46, 134, 68)
                btn.Text = if en then "REDEEMED" else "แลกแล้ว"
                btn.BackgroundColor3 = Color3.fromRGB(142, 146, 138)
                btn.AutoButtonColor = false
                btn.Active = false
                addStroke(btn, Color3.fromRGB(102, 106, 98), 2)
            else
                priceLbl.Text = "🍬 " .. formatNumber(def.cost) .. " CC"
                local canBuy = state.CandyCanes >= def.cost
                btn.Text = if en then "REDEEM" else "แลกหมู LM002"
                btn.BackgroundColor3 = if canBuy then Color3.fromRGB(58, 166, 74) else Color3.fromRGB(142, 146, 138)
                addStroke(btn, if canBuy then Color3.fromRGB(32, 108, 44) else Color3.fromRGB(102, 106, 98), 2)
            end

            btn.Activated:Connect(function()
                if busy or state.RedeemedItems[def.id] == true then return end
                busy = true
                btn.Text = "..."
                local ok, res = invokeShop("Redeem", def.id)
                busy = false
                if ok and type(res) == "table" then
                    state.CandyCanes = res.CandyCanes or state.CandyCanes
                    state.RedeemedItems = res.RedeemedItems or state.RedeemedItems
                    state.RedeemedItems[def.id] = true
                    local destTH = if res.Destination == "Storage" then "คลังเก็บหมู" else "ฟาร์มของคุณ"
                    local destEN = if res.Destination == "Storage" then "Storage" else "your Farm"
                    showShopToast(if en
                        then ("Redeemed Christmas Sleigh Pig (sent to %s)!"):format(destEN)
                        else ("แลกหมูรถเลื่อนคริสต์มาสสำเร็จ! (ส่งเข้า%sแล้ว)"):format(destTH), Color3.fromRGB(44, 136, 68))
                    renderCards()
                else
                    if res == "AlreadyRedeemed" then
                        state.RedeemedItems[def.id] = true
                    end
                    local errMsg = if res == "AlreadyRedeemed"
                        then (if en then "You already redeemed this pig (1 per player)!" else "คุณแลกหมูตัวนี้ไปแล้ว (จำกัด 1 ครั้ง)")
                        elseif res == "InsufficientCandyCanes"
                        then (if en then "Not enough Candy Canes (Need 1,500 CC)" else "แคนดี้ไม่พอ! (ต้องการ 1,500 CC)")
                        else (if en then "Exchange failed!" else "ไม่สามารถแลกได้ในขณะนี้")
                    showShopToast(errMsg, Color3.fromRGB(186, 52, 52))
                    renderCards()
                end
            end)
        end
    end
end

local function openShop()
    gui.Enabled = true
    fitBoardToScreen()
    boardScale.Scale = 0.88 * boardFitK
    TweenService:Create(boardScale, TweenInfo.new(0.18, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
        Scale = boardFitK,
    }):Play()
    renderCards()
    task.spawn(function()
        local ok, res = invokeShop("GetState")
        if ok and type(res) == "table" then
            state.CandyCanes = res.CandyCanes or state.CandyCanes
            state.UnlockedSkins = res.UnlockedSkins or {}
            state.EquippedSkin = res.EquippedSkin or ""
            state.RedeemedItems = res.RedeemedItems or {}
            if gui.Enabled then
                renderCards()
            end
        end
    end)
end

ProximityPromptService.PromptTriggered:Connect(function(prompt, who)
    if who ~= player then return end
    if prompt.Name == "CandyCaneShopPrompt" then
        openShop()
    end
end)

player:GetAttributeChangedSignal("CandyCanes"):Connect(function()
    if gui.Enabled then
        renderCards()
    end
end)

player:GetAttributeChangedSignal("PigUILanguage"):Connect(function()
    if gui.Enabled then
        renderCards()
    end
end)

UserInputService.InputBegan:Connect(function(input, gp)
    if gp or not gui.Enabled then return end
    if input.KeyCode == Enum.KeyCode.Escape or input.KeyCode == Enum.KeyCode.ButtonB then
        closeShop()
    end
end)
