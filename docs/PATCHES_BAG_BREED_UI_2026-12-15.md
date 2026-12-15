# Patch blocks: Bag + Breeding UI (2026-12-15)

The repo copies of `GameHUD.client.lua` (about 6,600 lines) and `PigInspectController` (not in the repo)
are far behind Studio (GameHUD has about 9,400 lines in Studio), and another session is editing
the same scripts in TeamCreate. So this file holds **only the blocks I added or changed**, copied
from Studio after the work (line numbers = Studio GameHUD on 2026-12-16).
`PigBreedingAnimationUI` is exported in full (byte-identical) at `src/Shared/Modules/PigBreedingAnimationUI.lua`.

Search for the marker `[BagBreedUI 2026-12-15]` in Studio to find every block.

---

## GameHUD: `StarterPlayer.StarterPlayerScripts.UI.GameHUD`

### 0. Follow-up (owner, 2026-12-15 16:53Z): Use button only after one tap

The tile Use button is hidden until that item tile is tapped once.
```lua
local bagTapId: string? = nil -- [BagBreedUI 2026-12-15] tile tapped once -> its Use button shows   (after bagKeepScroll)
if not wasOpen then bagPickItemId = nil; bagTapId = nil end                                       -- openInventory start
        useTile.Visible = (bagTapId == id) -- only after the item was tapped once                  -- tile build
            bagTapId = id                                                                          -- slot.Activated
```
Studio test hook also accepts `"TAP:<ItemId>"` (same as tapping a tile once).

### 1. Status helper (line ~347, before `local function formatNumber`)

```lua
-- [BagBreedUI 2026-12-15] post-breeding status for pig cards and the bag choose-pig page
local BREED_STATUS_ICONS = {
    Pregnant = "rbxassetid://129021255261524",
    Cooldown = "rbxassetid://78045363149522",
    Ready = "rbxassetid://110172871396999",
    Growing = "rbxassetid://124662608575886",
    Female = "rbxassetid://113061172488352",
    Male = "rbxassetid://131338234563371",
}
local function fmtBreedDur(sec: number): string
    sec = math.max(0, math.floor(sec))
    local h = sec // 3600
    local m = (sec % 3600) // 60
    local s = sec % 60
    if h > 0 then return ("%d:%02d:%02d"):format(h, m, s) end
    return ("%02d:%02d"):format(m, s)
end
local function pigBreedStatus(m: Model, isEn: boolean): (string, string, Color3)
    local stg = tostring(m:GetAttribute("GrowthStage") or "Baby")
    local adult = stg == "Adult" or m:GetAttribute("IsMature") == true
    local pregRem = tonumber(m:GetAttribute("PregnancyRemaining")) or 0
    if m:GetAttribute("IsPregnant") == true and pregRem > 0 then
        return BREED_STATUS_ICONS.Pregnant, (if isEn then "Pregnant • birth in %s" else "ตั้งท้อง • คลอดใน %s"):format(fmtBreedDur(pregRem)), Color3.fromRGB(206, 52, 128)
    end
    local cd = tonumber(m:GetAttribute("BreedingCooldown")) or 0
    if cd > 0 then
        return BREED_STATUS_ICONS.Cooldown, (if isEn then "Resting after breeding • %s left" else "พักฟื้นหลังผสม • อีก %s"):format(fmtBreedDur(cd)), Color3.fromRGB(208, 112, 30)
    end
    if adult then
        return BREED_STATUS_ICONS.Ready, (if isEn then "Adult • ready to breed" else "โตเต็มวัย • พร้อมผสมพันธุ์"), Color3.fromRGB(38, 146, 76)
    end
    local prog = math.floor(math.clamp(tonumber(m:GetAttribute("GrowthProgress")) or 0, 0, 1) * 100)
    local stTxt = if stg == "Baby" then (if isEn then "Baby" else "ลูกหมู") else (if isEn then "Young" else "วัยรุ่น")
    return BREED_STATUS_ICONS.Growing, (if isEn then "%s • growing %d%% (not ready to breed)" else "%s • กำลังโต %d%% (ยังผสมไม่ได้)"):format(stTxt, prog), Color3.fromRGB(52, 120, 200)
end
```

### 2. My Pigs card stats line (line ~6748): Health removed, status added for adults

```lua
        -- [BagBreedUI 2026-12-15] Health removed (owner); adults show post-breeding status instead
        local _, bStatTxt = pigBreedStatus(pigModel, isEn)
        local breedSuffix = if stage == "Adult" or pigModel:GetAttribute("IsMature") == true then "  •  " .. bStatTxt else ""
        statsLine.Text = (if isEn
            then ("Food %d%%  Water %d%%  Clean %d%%  Grow %d%%"):format(hunger, thirst, clean, math.floor(progress * 100))
            ...  -- Thai line the same, then .. breedSuffix
```
The storage-card line (`sp.*`) also dropped the Health value.

### 3. Bag state (after `local bagUsePickerOpen = false`, line ~6821)

```lua
-- [BagBreedUI 2026-12-15] items that need a pig: pressing Use opens a separate choose-pig page
local bagPickItemId: string? = nil
local bagKeepScroll = false
local BAG_PICKER_ITEMS: { [string]: boolean } = {
    I002 = true, I004 = true, I007 = true, I008 = true, I009 = true, I013 = true,
    I026 = true, I027 = true, I028 = true, I029 = true, I030 = true, I031 = true, I032 = true,
}
```

### 4. Start of `openInventory()` (line ~6850): fetch first, keep scroll

```lua
    -- [BagBreedUI 2026-12-15] fetch first, then rebuild once: no blank flash, scroll position kept
    local wasOpen = activeModal == "Bag" and modal.Visible
    if not wasOpen then bagPickItemId = nil end
    local keepScroll: Vector2? = if bagKeepScroll and wasOpen then modalBody.CanvasPosition else nil
    bagKeepScroll = false
    local preSeq = modalRenderSeq

    -- (InventoryQuery InvokeServer -> items / materials / looseFeed, unchanged)
    if modalRenderSeq ~= preSeq then return end

    local mySeq = beginModal("Bag", if isEn then "My Backpack" else "กระเป๋าของฉัน")
    if keepScroll then
        local ks = keepScroll
        task.defer(function()
            if isRenderCurrent(mySeq, "Bag") then modalBody.CanvasPosition = ks end
        end)
        task.delay(0.08, function()
            if isRenderCurrent(mySeq, "Bag") then modalBody.CanvasPosition = ks end
        end)
    end
```

### 5. `runItemAction` + `renderPickPage` (lines ~6949-7234, before `-- 1. Top Summary Strip`)

```lua
    -- [BagBreedUI 2026-12-15] one action per item, used by the tile Use button and the inspector button
    local function runItemAction(id: string)
        local spec = ItemRegistry[id]
        local meta = itemMeta[id]
        if not spec or not meta then return end
        local has = (tonumber(items[id]) or 0) > 0 or (id == "I001" and looseFeed > 0)
        local isRobux = type(spec.RobuxPrice) == "number" and spec.RobuxPrice > 0
        if not has and id ~= "I005" then
            if isRobux then
                local prodId = tonumber(spec.DevProductId) or 0
                if prodId > 0 then
                    pcall(function()
                        game:GetService("MarketplaceService"):PromptProductPurchase(player, prodId)
                    end)
                else
                    showToast(if isEn
                        then ("Developer Product ID (%d R$) not set in ItemRegistry.%s yet"):format(spec.RobuxPrice or 0, id)
                        else ("ยังไม่ได้ตั้งค่า Developer Product ID (%d R$) ใน ItemRegistry.%s"):format(spec.RobuxPrice or 0, id), C.Coral)
                end
            else
                closeModal()
                if rSocial then pcall(function() rSocial:InvokeServer("TeleportPlaza") end) end
            end
            return
        end
        if BAG_PICKER_ITEMS[id] then
            bagSelectedId = id
            bagPickItemId = id
            openInventory()
        elseif id == "I010" or id == "I011" or id == "I012" then
            openMyPigs("Farm")
            showToast(if isEn then "Select an Adult pig and press Breed to apply this Gene Vial!" else "เลือกน้องหมูโตเต็มวัยแล้วกด ผสมพันธุ์ เพื่อใช้ขวดยีนนี้ได้เลย!", meta.col)
        elseif id == "I003" then
            openSocial()
        elseif id == "I001" or spec.Category == "Food" then
            closeModal()
            if rSocial then pcall(function() rSocial:InvokeServer("TeleportHome") end) end
        else
            showToast(if isEn then "Lucky Breed Charm activates automatically when breeding!" else "เครื่องรางแรร์จะทำงานอัตโนมัติทันทีตอนผสมพันธุ์!", C.Green)
        end
    end

    -- [BagBreedUI 2026-12-15] separate full "choose pig" page for the item (Back returns to the bag)
    local function renderPickPage(): boolean
        local pickId = bagPickItemId
        if not pickId then return false end
        local spec = ItemRegistry[pickId]
        local meta = itemMeta[pickId]
        local cnt = tonumber(items[pickId]) or 0
        if not spec or not meta or cnt <= 0 then
            bagPickItemId = nil
            return false
        end
        local isGrowthItem = (pickId == "I004" or pickId == "I007" or pickId == "I008" or pickId == "I009")
        local isLaborItem = (pickId == "I026" or pickId == "I027" or pickId == "I028")
        local isRecoveryItem = (pickId == "I029" or pickId == "I030" or pickId == "I031" or pickId == "I032")
        local isRerollItem = (pickId == "I013")
        local isCure = (pickId == "I002")

        local head = makeCard(72, Color3.fromRGB(255, 250, 238))
        head.Name = "PickHeader"
        head.LayoutOrder = 1
        stroke(head, meta.col, 2.4)
        local back = makeBtn(head, "BagBack", UDim2.fromOffset(110, 46), Color3.fromRGB(156, 112, 66), 16)
        back.Position = UDim2.new(0, 10, 0.5, -23)
        back.Text = if isEn then "Back" else "ย้อนกลับ"
        fitText(back, 12, 17)
        back.Activated:Connect(function()
            bagPickItemId = nil
            openInventory()
        end)
        local icoBg = Instance.new("Frame")
        icoBg.Position = UDim2.fromOffset(130, 8)
        icoBg.Size = UDim2.fromOffset(56, 56)
        icoBg.BackgroundColor3 = meta.col:Lerp(Color3.new(1, 1, 1), 0.72)
        icoBg.BorderSizePixel = 0
        icoBg.Parent = head
        corner(icoBg, 14)
        stroke(icoBg, meta.col, 1.8)
        attachItemGraphic(icoBg, spec, meta, 46, false)
        local hName = makeLbl(head, "HName", UDim2.fromOffset(196, 6), UDim2.new(1, -206, 0, 30), 19, true, C.Wood)
        hName.Font = Enum.Font.GothamBlack
        hName.Text = (if isEn then "Use: %s  •  ×%d left" else "ใช้: %s  •  เหลือ ×%d"):format(if isEn then spec.Name else spec.TH, cnt)
        fitText(hName, 13, 19)
        local hHint = makeLbl(head, "HHint", UDim2.fromOffset(196, 38), UDim2.new(1, -206, 0, 26), 15, false, C.WoodLight)
        hHint.Text = if isCure then (if isEn then "Choose a pig to cure:" else "เลือกน้องหมูที่ต้องการรักษา:")
            elseif isRerollItem then (if isEn then "Choose a pig to reroll stats:" else "เลือกน้องหมูที่ต้องการรีสเตตัส:")
            elseif isLaborItem then (if isEn then "Choose a pregnant mother pig:" else "เลือกแม่หมูที่กำลังตั้งท้องเพื่อเร่งคลอด:")
            elseif isRecoveryItem then (if isEn then "Choose a pig resting after breeding:" else "เลือกน้องหมูที่ติดเวลาพักฟื้นหลังผสม:")
            else (if isEn then "Choose a growing pig to boost:" else "เลือกน้องหมูที่ต้องการเร่งโต:")
        fitText(hHint, 11, 15)

        local ownedPigs: { Model } = {}
        for _, m in ipairs(CollectionService:GetTagged(PigTag)) do
            if m:IsA("Model") and m:GetAttribute("OwnerUserId") == player.UserId and m.PrimaryPart then
                if isGrowthItem then
                    local st = tostring(m:GetAttribute("GrowthStage") or "Baby")
                    if st ~= "Adult" and m:GetAttribute("IsMature") ~= true then table.insert(ownedPigs, m) end
                elseif isLaborItem then
                    if m:GetAttribute("IsPregnant") == true and (tonumber(m:GetAttribute("PregnancyRemaining")) or 0) > 0 then table.insert(ownedPigs, m) end
                elseif isRecoveryItem then
                    if (tonumber(m:GetAttribute("BreedingCooldown")) or 0) > 0 then table.insert(ownedPigs, m) end
                else
                    table.insert(ownedPigs, m)
                end
            end
        end
        table.sort(ownedPigs, function(a, b)
            if isCure then
                local sa = (a:GetAttribute("IsSick") == true or a:GetAttribute("IsPoisoned") == true) and 1 or 0
                local sb = (b:GetAttribute("IsSick") == true or b:GetAttribute("IsPoisoned") == true) and 1 or 0
                if sa ~= sb then return sa > sb end
                return tostring(a:GetAttribute("PigId")) < tostring(b:GetAttribute("PigId"))
            elseif isLaborItem then
                return (tonumber(a:GetAttribute("PregnancyRemaining")) or 0) > (tonumber(b:GetAttribute("PregnancyRemaining")) or 0)
            elseif isRecoveryItem then
                return (tonumber(a:GetAttribute("BreedingCooldown")) or 0) > (tonumber(b:GetAttribute("BreedingCooldown")) or 0)
            else
                return (tonumber(a:GetAttribute("GrowthProgress")) or 0) < (tonumber(b:GetAttribute("GrowthProgress")) or 0)
            end
        end)

        if #ownedPigs == 0 then
            local noPigCard = makeCard(80, C.White)
            noPigCard.LayoutOrder = 2
            stroke(noPigCard, C.Parchment, 1.8)
            local np = makeLbl(noPigCard, "NP", UDim2.fromOffset(14, 0), UDim2.new(1, -28, 1, 0), 17, true, C.WoodLight)
            np.TextXAlignment = Enum.TextXAlignment.Center
            np.Text = if isGrowthItem then (if isEn then "All your pigs are already Adult!" else "น้องหมูทุกตัวโตเต็มวัยแล้ว!")
                elseif isLaborItem then (if isEn then "No pregnant pigs right now!" else "ยังไม่มีแม่หมูที่กำลังตั้งท้องในฟาร์ม!")
                elseif isRecoveryItem then (if isEn then "No pigs are resting after breeding!" else "ยังไม่มีหมูที่ติดเวลาพักฟื้นหลังผสม!")
                else (if isEn then "You don't have any pigs on your farm yet." else "ยังไม่มีน้องหมูในฟาร์ม")
            fitText(np, 12, 17)
            return true
        end

        local liveRows: { { Model: Model, Icon: ImageLabel, Text: TextLabel } } = {}
        for pIdx, pigM in ipairs(ownedPigs) do
            local pId = tostring(pigM:GetAttribute("PigId") or "")
            local pName = tostring(pigM:GetAttribute("PigDisplayName") or pigM.Name)
            local bId = tostring(pigM:GetAttribute("BreedId") or "C001")
            local br = BreedRegistry.ById[bId]
            local bName = if br then (if isEn then br.DisplayName else br.DisplayNameTH) else bId
            local sex = tostring(pigM:GetAttribute("Sex") or "")
            local isSick = pigM:GetAttribute("IsSick") == true or pigM:GetAttribute("IsPoisoned") == true
            local alreadyRecUsed = (isRecoveryItem and pickId ~= "I032" and pigM:GetAttribute("RecoveryPotionUsed") == true)

            local pRow = makeCard(100, if isSick and isCure then Color3.fromRGB(238, 252, 226) else C.White)
            pRow.Name = "PickPig_" .. pIdx
            pRow.LayoutOrder = 1 + pIdx
            stroke(pRow, if isSick and isCure then Color3.fromRGB(82, 186, 62) else meta.col, 1.8)

            local portrait = Instance.new("Frame")
            portrait.Name = "Portrait"
            portrait.Position = UDim2.fromOffset(8, 8)
            portrait.Size = UDim2.fromOffset(84, 84)
            portrait.BackgroundColor3 = Color3.new(1, 1, 1)
            portrait.BorderSizePixel = 0
            portrait.ClipsDescendants = true
            portrait.Parent = pRow
            corner(portrait, 14)
            mountMiniPigPortrait(portrait, bId, pId, meta.col)

            local textX = 102
            if sex == "Female" or sex == "Male" then
                local gIco = Instance.new("ImageLabel")
                gIco.Name = "Sex"
                gIco.Position = UDim2.fromOffset(textX, 9)
                gIco.Size = UDim2.fromOffset(22, 22)
                gIco.BackgroundTransparency = 1
                gIco.Image = if sex == "Male" then BREED_STATUS_ICONS.Male else BREED_STATUS_ICONS.Female
                gIco.ScaleType = Enum.ScaleType.Fit
                gIco.Parent = pRow
            end
            local pTitle = makeLbl(pRow, "N", UDim2.fromOffset(textX + 26, 6), UDim2.new(1, -(textX + 26) - 158, 0, 28), 17, true, C.Wood)
            pTitle.Text = ("%s (%s)"):format(pName, bName)
            pTitle.TextTruncate = Enum.TextTruncate.AtEnd
            fitText(pTitle, 12, 17)

            local sIcon, sText, sCol = pigBreedStatus(pigM, isEn)
            local stIco = Instance.new("ImageLabel")
            stIco.Name = "StatusIcon"
            stIco.Position = UDim2.fromOffset(textX, 39)
            stIco.Size = UDim2.fromOffset(22, 22)
            stIco.BackgroundTransparency = 1
            stIco.Image = sIcon
            stIco.ScaleType = Enum.ScaleType.Fit
            stIco.Parent = pRow
            local stLbl = makeLbl(pRow, "Status", UDim2.fromOffset(textX + 26, 37), UDim2.new(1, -(textX + 26) - 158, 0, 26), 15, true, sCol)
            stLbl.Text = sText
            fitText(stLbl, 11, 15)
            table.insert(liveRows, { Model = pigM, Icon = stIco, Text = stLbl })

            local hunger = tonumber(pigM:GetAttribute("Fullness")) or 100
            local thirst = tonumber(pigM:GetAttribute("Hydration")) or 100
            local clean = tonumber(pigM:GetAttribute("Cleanliness")) or 100
            local prog = math.floor(math.clamp(tonumber(pigM:GetAttribute("GrowthProgress")) or 0, 0, 1) * 100)
            local subTxt: string
            if isRerollItem then
                subTxt = ("Power %d  •  STR %d | VIT %d | LUK %d | AGI %d"):format(
                    tonumber(pigM:GetAttribute("Power")) or 0, tonumber(pigM:GetAttribute("StatSTR")) or 0,
                    tonumber(pigM:GetAttribute("StatVIT")) or 0, tonumber(pigM:GetAttribute("StatLUK")) or 0,
                    tonumber(pigM:GetAttribute("StatAGI")) or 0)
            else
                subTxt = (if isEn then "Food %d%%  Water %d%%  Clean %d%%  Grow %d%%" else "อิ่ม %d%%  น้ำ %d%%  สะอาด %d%%  โต %d%%"):format(hunger, thirst, clean, prog)
                if isCure then
                    subTxt = (if isSick then (if isEn then "[SICK]  " else "[ป่วย!]  ") else (if isEn then "[Healthy]  " else "[ปกติดี]  ")) .. subTxt
                end
                if alreadyRecUsed then
                    subTxt ..= if isEn then "  [Lv.1-3 used]" else "  [ใช้ Lv.1-3 แล้ว]"
                end
            end
            local pSub = makeLbl(pRow, "S", UDim2.fromOffset(textX, 68), UDim2.new(1, -textX - 158, 0, 24), 14, false, if (isSick and isCure) or alreadyRecUsed then C.Coral else C.WoodLight)
            pSub.Text = subTxt
            fitText(pSub, 10, 14)

            local useNow = makeBtn(pRow, "UseNow", UDim2.fromOffset(140, 50), if alreadyRecUsed then Color3.fromRGB(168, 162, 154) elseif isCure then C.Green elseif isGrowthItem then C.Gold else meta.col, 16)
            useNow.Position = UDim2.new(1, -150, 0.5, -25)
            useNow.Active = not alreadyRecUsed
            useNow.Text = if alreadyRecUsed then (if isEn then "Used" else "ใช้ครบแล้ว")
                elseif isCure then (if isEn then "Cure" else "รักษาเลย")
                elseif isRerollItem then (if isEn then "Reroll (100)" else "รีค่า (100 เหรียญ)")
                elseif isLaborItem then (if isEn then "Speed Birth" else "เร่งคลอดเลย")
                elseif isRecoveryItem then (if isEn then "Recover" else "บำรุงเลย")
                else (if isEn then "Boost" else "เร่งโตเลย")
            fitText(useNow, 12, 17)

            local usingNow = false
            useNow.Activated:Connect(function()
                if usingNow or alreadyRecUsed or not rExtra or pId == "" then return end
                usingNow = true
                useNow.Text = "..."
                local actName = if isCure then "Cure"
                    elseif isRerollItem then "RerollStats"
                    elseif isLaborItem then "LaborPotion"
                    elseif isRecoveryItem then "RecoveryPotion"
                    else "GrowthPotion"
                local cok, sok2, res = pcall(function()
                    if actName == "GrowthPotion" or actName == "LaborPotion" or actName == "RecoveryPotion" then
                        return rExtra:InvokeServer(actName, pId, pickId)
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
                        showToast(T(tostring(res or (if isCure then "CureSuccess" else "GrowthPotionUsed"))), C.Green)
                    end
                else
                    showToast(T(tostring(res or "Unavailable")), C.Coral)
                end
                -- stay on this page: refresh counts / statuses in place (scroll kept)
                if isRenderCurrent(mySeq, "Bag") then
                    bagKeepScroll = true
                    task.delay(0.15, function()
                        if isRenderCurrent(mySeq, "Bag") then openInventory() end
                    end)
                end
            end)
        end

        task.spawn(function()
            while isRenderCurrent(mySeq, "Bag") do
                task.wait(1)
                if not isRenderCurrent(mySeq, "Bag") then break end
                for _, r in ipairs(liveRows) do
                    if r.Model.Parent then
                        local ic, tx, col = pigBreedStatus(r.Model, isEn)
                        r.Icon.Image = ic
                        r.Text.Text = tx
                        r.Text.TextColor3 = col
                    end
                end
            end
        end)
        return true
    end

    if bagPickItemId and renderPickPage() then
        return
    end
```

### 6. Grid tile Use button (line ~7531, after the tile `nameLbl`)

```lua
        -- [BagBreedUI 2026-12-15] big Use button in the middle of the item picture
        local useTile = Instance.new("TextButton")
        useTile.Name = "UseTile"
        useTile.AnchorPoint = Vector2.new(0.5, 0.5)
        useTile.Position = UDim2.new(0.5, 0, 0.56, 0)
        useTile.Size = UDim2.new(0.72, 0, 0, 34)
        useTile.BackgroundTransparency = 0.08
        useTile.BackgroundColor3 = if BAG_PICKER_ITEMS[id] then Color3.fromRGB(46, 176, 96) else meta.col
        useTile.AutoButtonColor = true
        useTile.BorderSizePixel = 0
        useTile.Font = Enum.Font.GothamBlack
        useTile:SetAttribute("_ThFont", "GothamBlack")
        useTile.TextSize = 16
        useTile.TextColor3 = Color3.new(1, 1, 1)
        useTile.Text = if isEn then "Use" else "ใช้"
        useTile.ZIndex = 7
        useTile.Parent = slot
        corner(useTile, 10)
        do
            local uBorder = Instance.new("UIStroke")
            uBorder.Color = Color3.new(1, 1, 1)
            uBorder.Thickness = 2
            uBorder.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
            uBorder.Parent = useTile
            local uText = Instance.new("UIStroke")
            uText.Color = Color3.fromRGB(28, 40, 24)
            uText.Thickness = 1.4
            uText.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual
            uText.Parent = useTile
        end
        fitText(useTile, 13, 17)
        useTile.Activated:Connect(function()
            bagSelectedId = id
            runItemAction(id)
        end)

        addHoverBounce(slot, slot)
        slot.Activated:Connect(function()
            bagSelectedId = id
            bagKeepScroll = true
            openInventory()
        end)
```
The item pedestal was made 56 px (y 0.36) with 48 px art so the button does not hide the icon.

### 7. Inspector action button (line ~7682)

The old inline "5. Inline Quick-Use Pig Picker" section (255 lines) was removed. The button text for
picker items is now `"ใช้ - เลือกหมู"` / `"Use - Choose Pig"` and it calls `runItemAction(actId)`:

```lua
        elseif BAG_PICKER_ITEMS[bagSelectedId] then
            actBtn.BackgroundColor3 = if bagSelectedId == "I002" then Color3.fromRGB(46, 168, 92) else selMeta.col
            actBtn.Text = if isEn then "Use - Choose Pig" else "ใช้ - เลือกหมู"
        ...
        local actId = bagSelectedId
        actBtn.Activated:Connect(function()
            runItemAction(actId)
        end)
```

### 8. Studio-only test hook (after `navButtons.Bag.Activated:Connect(openInventory)`, line ~8975)

```lua
-- [BagBreedUI 2026-12-15] Studio-only test hook (device simulator blocks mouse clicks):
-- LocalPlayer:SetAttribute("StudioBagPickTest", "I002") opens the choose-pig page. No effect in live servers.
if RunService:IsStudio() then
    player:GetAttributeChangedSignal("StudioBagPickTest"):Connect(function()
        local v = player:GetAttribute("StudioBagPickTest")
        if type(v) ~= "string" or v == "" then return end
        if v == "GRID" then
            bagPickItemId = nil
            openInventory()
            return
        end
        if not (activeModal == "Bag" and modal.Visible) then openInventory() end
        bagSelectedId = v
        bagPickItemId = v
        openInventory()
    end)
end
```

---

## PigInspectController: `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`

Breeding partner rows (line ~2326): a 52x52 pig portrait, sex sticker moved onto its corner, name pushed to x=70.

```lua
			-- [BagBreedUI 2026-12-15] partner picture (3D portrait) so pigs are easy to recognise
			local portraitBox = Instance.new("Frame")
			portraitBox.Name = "Portrait"
			portraitBox.Position = UDim2.fromOffset(8, 5)
			portraitBox.Size = UDim2.fromOffset(52, 52)
			portraitBox.BackgroundColor3 = Color3.new(1, 1, 1)
			portraitBox.BorderSizePixel = 0
			portraitBox.ClipsDescendants = true
			portraitBox.ZIndex = 23
			portraitBox.Parent = b
			corner(portraitBox, 10)
			setStroke(portraitBox, "PortraitBorder", defaultBorder, 1.6, Enum.ApplyStrokeMode.Border)
			do
				local pg = Instance.new("UIGradient")
				pg.Rotation = 90
				pg.Color = ColorSequence.new({
					ColorSequenceKeypoint.new(0, C(112, 210, 255)),
					ColorSequenceKeypoint.new(0.55, C(190, 242, 214)),
					ColorSequenceKeypoint.new(1, C(118, 200, 108)),
				})
				pg.Parent = portraitBox
				local src: Model? = rData.Id and pigModelsById[rData.Id] or nil
				if not src then
					local previews = Shared:FindFirstChild("PigPreviews")
					local cand = previews and rData.BreedId and previews:FindFirstChild(rData.BreedId)
					if cand and cand:IsA("Model") then src = cand end
				end
				if src then
					local pvp = Instance.new("ViewportFrame")
					pvp.Name = "PortraitVP"
					pvp.Size = UDim2.fromScale(1, 1)
					pvp.BackgroundTransparency = 1
					pvp.ZIndex = 24
					pvp.Parent = portraitBox
					pcall(function()
						PigPortrait3D.Mount(pvp, src, { ShowPedestal = false, InitialAngle = -0.52, Pitch = 0.22, FOV = 32, FillFactor = 1.92 })
					end)
				end
			end

			local hasGender = rData.Gender == "Male" or rData.Gender == "Female"
			if hasGender then
				local sexIcon = Instance.new("ImageLabel")
				sexIcon.Name = "SexIcon"
				sexIcon.Position = UDim2.fromOffset(42, 39)
				sexIcon.Size = UDim2.fromOffset(22, 22)
				sexIcon.BackgroundTransparency = 1
				sexIcon.Image = if rData.Gender == "Male" then SEX_ICONS.Male else SEX_ICONS.Female
				sexIcon.ScaleType = Enum.ScaleType.Fit
				sexIcon.ZIndex = 26
				sexIcon.Parent = b
			end

			local nameX = 70
```
