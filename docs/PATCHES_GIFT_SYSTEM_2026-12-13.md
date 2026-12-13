# Patches — Gift System (2026-12-13)

โค้ดที่แก้ในสคริปต์ที่ repo ไม่ได้เก็บทั้งไฟล์ (หรือไฟล์ใน repo เก่ากว่า Studio) — ค้นใน Studio ด้วย `script_grep "GiftSystem 2026"`
ต้นฉบับก่อนแก้อยู่ที่ `ServerStorage.Backups.GiftSystem_2026-12-13`

## 1. `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (Robux shop, ~L7514)

หลัง `local robuxShopTab ... = "Passes"` เพิ่ม helper:

```lua
-- [GiftSystem 2026-12-13] gift-box buttons open UI.GiftShopUI (BindableEvent "OpenGiftUI" under the LocalPlayer)
local GiftCfg = require(Shared.Config.GiftConfig)
local function openGiftUI(giftKey: string?)
    local ev = player:FindFirstChild("OpenGiftUI")
    if ev and ev:IsA("BindableEvent") then
        ev:Fire(giftKey)
    else
        showToast(if lang() == "en" then "Gift shop is loading..." else "กำลังโหลดระบบส่งของขวัญ...", C.Coral)
    end
end
local function addGiftBoxBtn(card: Instance, giftKey: string)
    local gb = Instance.new("TextButton")
    gb.Name = "GiftBtn"
    gb.AnchorPoint = Vector2.new(0, 0)
    gb.Position = UDim2.new(0, 4, 0, 4)
    gb.Size = UDim2.fromOffset(34, 34)
    gb.BackgroundColor3 = Color3.fromRGB(236, 72, 120)
    gb.BorderSizePixel = 0
    gb.AutoButtonColor = true
    gb.Font = Enum.Font.FredokaOne
    gb.TextSize = 20
    gb.Text = "🎁"
    gb.TextColor3 = Color3.new(1, 1, 1)
    gb.ZIndex = 29
    gb.Parent = card
    corner(gb, 10)
    local gbs = Instance.new("UIStroke")
    gbs.Color = Color3.fromRGB(255, 255, 255)
    gbs.Thickness = 2
    gbs.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
    gbs.Parent = gb
    gb.Activated:Connect(function()
        openGiftUI(giftKey)
    end)
    return gb
end
```

ก่อน `local rwSlotLayer = Instance.new("Frame")` เพิ่มปุ่ม "🎁 ส่งของขวัญให้เพื่อน" ที่ขอบล่างกรอบร้าน:

```lua
-- [GiftSystem 2026-12-13] "send a gift" button on the Robux shop frame
do
    local sendGiftBtn = Instance.new("TextButton")
    sendGiftBtn.Name = "SendGiftBtn"
    sendGiftBtn.AnchorPoint = Vector2.new(0.5, 0)
    sendGiftBtn.Position = UDim2.fromScale(0.5, 0.895)
    sendGiftBtn.Size = UDim2.fromScale(0.34, 0.075)
    sendGiftBtn.BackgroundColor3 = Color3.fromRGB(236, 72, 120)
    sendGiftBtn.BorderSizePixel = 0
    sendGiftBtn.Font = Enum.Font.FredokaOne
    sendGiftBtn.TextScaled = true
    sendGiftBtn.TextColor3 = Color3.new(1, 1, 1)
    sendGiftBtn.Text = "🎁 ส่งของขวัญให้เพื่อน"
    sendGiftBtn.ZIndex = 28
    sendGiftBtn.Parent = robuxWoodFrame
    corner(sendGiftBtn, 12)
    -- UIStroke (Border) 2.4 white + UITextSizeConstraint 10..20 + UIPadding
    sendGiftBtn.Activated:Connect(function()
        openGiftUI(nil)
    end)
    robuxWoodFrame:GetPropertyChangedSignal("Visible"):Connect(function()
        sendGiftBtn.Text = if lang() == "en" then "🎁 Send a Gift" else "🎁 ส่งของขวัญให้เพื่อน"
    end)
end
```

ในแท็บ Passes:
```lua
local ownsVip = player:GetAttribute("IsVIP") == true or player:GetAttribute("Pass_VIPFarmPass") == true -- gifted VIP counts
...
if GiftCfg.Gifts.VIPPass and GiftCfg.Gifts.VIPPass.ProductId > 0 then
    addGiftBoxBtn(card, "VIPPass")
end
```
ในแท็บ Potions (ก่อนสร้างปุ่ม BuyRobux):
```lua
local giftSpec = GiftCfg.BySourceItemId[id]
if giftSpec and giftSpec.ProductId > 0 then
    addGiftBoxBtn(card, giftSpec.Key)
end
```

## 2. `StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI` (กล่องจดหมาย)

```lua
icoImg.Image = if isPass then "rbxassetid://93346868757470" elseif entry.Kind == "AdminGift" or entry.Kind == "PlayerGift" then "rbxassetid://119657031928659" else MAIL_ICON_ID
...
local isPlayerGift = entry.Kind == "PlayerGift" or entry.GiftRef ~= nil -- Robux gift box
actBtn.Text = if needsClaim and isPlayerGift then T("MailOpenGift") elseif needsClaim then T("MailClaim") elseif ...
```

## 3. `ReplicatedStorage.Shared.Config.Localization` (ต่อจาก `StorageFull`)

```lua
-- [GiftSystem 2026-12-13]
ItemStackFull = { th = "ไอเทมชนิดนี้ในกระเป๋าเต็มแล้ว ใช้ก่อนแล้วค่อยเปิดกล่อง", en = "Your bag is full of this item. Use some, then open the gift." },
MailOpenGift = { th = "🎁 เปิดกล่อง", en = "🎁 Open Gift" },
GiftSelf = { th = "ส่งของขวัญให้ตัวเองไม่ได้", en = "You can't gift yourself." },
GiftAlreadyOwned = { th = "ผู้เล่นคนนี้มี Pass นี้อยู่แล้ว", en = "This player already owns this pass." },
NotFound = { th = "ไม่พบผู้เล่นชื่อนี้", en = "Player not found." },
```
