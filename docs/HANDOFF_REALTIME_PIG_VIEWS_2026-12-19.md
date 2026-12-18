# Live My Pigs and PigInfo

Raise a Piggy! [BETA], place 117448148254928, Team Create save 857.

My Pigs now updates existing cards when pig attributes change. That includes name, care values, weight, stage, growth progress, sickness, pregnancy and the lock badge. Passive cooldowns refresh while the roster is open. Ownership, visible farm membership and capacity changes trigger a roster refresh, with the tab and scroll position retained. Stored pigs use the saved storage snapshot and keep their paused timers.

PigInfo uses the existing status bar updates for the currently selected pig. General refreshes the age and Stats refreshes expedition recovery countdown against server time. The recovery badge returns to the actual state when the countdown expires. Relevant traits refresh the General tab when their attributes change.

## Verification

- Used a temporary Play Mode client to vary replicated model attributes. The open roster displayed the new weight, pregnancy time, lock and growth values in the same card. Ownership changes removed the entry and restored it.
- Confirmed all six Status labels and fill widths updated on the same rows after changing fullness, hydration, cleanliness, happiness, health and growth. Verified the expedition recovery badge expired and returned to the current state.
- Client and Server Console reported zero Script Errors. The fixture edits were confined to Play Mode.

## Studio patch

Studio GameHUD is ahead of the Git snapshot, and PigInspectController is maintained in Studio. The following patch targets the corresponding pre-change scripts in Studio. It validates every replacement before writing either script.

```lua
local scripts = {
    {game.StarterPlayer.StarterPlayerScripts.UI.GameHUD, {
        {[==[    local owned: { Model } = {}
    for _, m in ipairs(CollectionService:GetTagged(PigTag)) do
        if m:IsA("Model") and m:GetAttribute("OwnerUserId") == player.UserId and m.PrimaryPart then
            table.insert(owned, m)
        end
    end]==], [==[    local function findOwned()
        local models: { Model } = {}
        for _, m in CollectionService:GetTagged(PigTag) do
            if m:IsA("Model") and m:IsDescendantOf(workspace) and m:GetAttribute("OwnerUserId") == player.UserId and m.PrimaryPart then
                table.insert(models, m)
            end
        end
        return models
    end
    local owned = findOwned()]==]},
        {[==[    local availableSlots = if storageData then (tonumber(storageData.Available) or math.max(0, cap - #owned)) else math.max(0, cap - #owned)]==], [==[    local availableSlots = if storageData then (tonumber(storageData.Available) or math.max(0, cap - #owned)) else math.max(0, cap - #owned)

    -- Only rebuild for membership or capacity changes, and keep the current tab and scroll.
    local ownedSet = {}
    for _, model in owned do ownedSet[model] = true end
    local capacityAtOpen = player:GetAttribute("StorageCapacity")
    task.spawn(function()
        while isRenderCurrent(mySeq, "MyPigs") do
            task.wait(.75)
            if not isRenderCurrent(mySeq, "MyPigs") then break end
            local latest = findOwned()
            local changed = #latest ~= #owned
                or (tonumber(player:GetAttribute("FarmCapacity")) or 10) ~= cap
                or (tonumber(player:GetAttribute("StoredPigCount")) or 0) ~= cachedStoredCount
                or player:GetAttribute("StorageCapacity") ~= capacityAtOpen
            if not changed then
                for _, model in latest do
                    if not ownedSet[model] then
                        changed = true
                        break
                    end
                end
            end
            if changed then
                local scroll = modalBody.CanvasPosition
                local nextSeq = modalRenderSeq + 1
                openMyPigs(myPigsTab)
                task.wait()
                if isRenderCurrent(nextSeq, "MyPigs") then modalBody.CanvasPosition = scroll end
                break
            end
        end
    end)]==]},
        {[==[        local stage = tostring(pigModel:GetAttribute("GrowthStage") or "Baby")
        local weight = tonumber(pigModel:GetAttribute("CurrentWeight")) or 0
        local hunger = tonumber(pigModel:GetAttribute("Fullness")) or 100
        local thirst = tonumber(pigModel:GetAttribute("Hydration")) or 100
        local clean = tonumber(pigModel:GetAttribute("Cleanliness")) or 100
        local health = tonumber(pigModel:GetAttribute("Health")) or 100
        local isSick = pigModel:GetAttribute("IsSick") == true or pigModel:GetAttribute("IsPoisoned") == true]==], [==[        local stage = tostring(pigModel:GetAttribute("GrowthStage") or "Baby")]==]},
        {[==[        local adultSec = tonumber(pigModel:GetAttribute("GrowthDurationAdult")) or rarityDurations.AdultSeconds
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

        addPigCardTitle(card, pName, sex, breedName, stars, rarity)
        if pigModel:GetAttribute("Locked") == true then addPigLockBadge(card) end -- [PigLock 2026-12-15]]==], [==[        local function makePregnancyBadge()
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
            return pregCorner
        end
        local pregCorner = makePregnancyBadge()

        addPigCardTitle(card, pName, sex, breedName, stars, rarity)
        addPigLockBadge(card)
        local lockBadge = card:FindFirstChild("PigLockBadge") :: ImageLabel
        local title = card:FindFirstChild("Title") :: TextLabel
        local refreshPassiveCd: (() -> ())?]==]},
        {[==[            if not isAdultStage then
                pTxt.Text = if isEn then "🔒 Passive: Adult to unlock" else "🔒 สกิล: โตเต็มวัยเพื่อปลดล็อก"
                fitText(pTxt, 10, 13)
            else
                local attrKey = if breedId == "SC001" then "ThunderNextAt" else "FoxFireNextAt"
                local skillPrefix = if breedId == "SC001"
                    then (if isEn then "⚡ Thunderstrike" else "⚡ อัสนีประทานพร")
                    else "🔥 Fox-Fire"
                local function refreshPassiveCd()
                    local nextAt = tonumber(player:GetAttribute(attrKey)) or 0
                    local rem = math.max(0, math.ceil(nextAt - workspace:GetServerTimeNow()))
                    if nextAt <= 0 then
                        pTxt.Text = skillPrefix .. " • --:--"
                    elseif rem == 0 then
                        pTxt.Text = skillPrefix .. (if isEn then " • Ready!" else " • พร้อมใช้!")
                    else
                        local m, s = math.floor(rem / 60), rem % 60
                        pTxt.Text = ("%s • %02d:%02d"):format(skillPrefix, m, s)
                    end
                    fitText(pTxt, 10, 13)
                end
                refreshPassiveCd()
                task.spawn(function()
                    while pPill.Parent do
                        task.wait(1)
                        if not pPill.Parent then break end
                        refreshPassiveCd()
                    end
                end)
            end]==], [==[            local attrKey = if breedId == "SC001" then "ThunderNextAt" else "FoxFireNextAt"
            local skillName = if breedId == "SC001"
                then (if isEn then "⚡ Thunderstrike" else "⚡ อัสนีประทานพร")
                else "🔥 Fox-Fire"
            local pillOutline = pPill:FindFirstChildOfClass("UIStroke")
            refreshPassiveCd = function()
                local mature = pigModel:GetAttribute("GrowthStage") == "Adult" or pigModel:GetAttribute("IsMature") == true
                pPill.BackgroundColor3 = if mature then pillBg else Color3.fromRGB(238, 234, 226)
                if pillOutline then pillOutline.Color = if mature then pillStroke else Color3.fromRGB(164, 152, 136) end
                pTxt.TextColor3 = if mature then pillTextCol else C.WoodLight
                local nextAt = tonumber(player:GetAttribute(attrKey)) or 0
                local rem = math.max(0, math.ceil(nextAt - workspace:GetServerTimeNow()))
                if not mature then
                    pTxt.Text = if isEn then "🔒 Passive: Adult to unlock" else "🔒 สกิล: โตเต็มวัยเพื่อปลดล็อก"
                elseif nextAt <= 0 then
                    pTxt.Text = skillName .. " • --:--"
                elseif rem == 0 then
                    pTxt.Text = skillName .. (if isEn then " • Ready!" else " • พร้อมใช้!")
                else
                    pTxt.Text = ("%s • %02d:%02d"):format(skillName, rem // 60, rem % 60)
                end
            end
            fitText(pTxt, 10, 13)]==]},
        {[==[        local metaLine = makeLbl(card, "Meta", UDim2.fromOffset(metaX, 9), UDim2.new(1, metaWOff, 0, 26), 15, true, if isPreg then Color3.fromRGB(196, 48, 118) else rCol:Lerp(C.Wood, 0.25))
        metaLine.TextTruncate = Enum.TextTruncate.AtEnd
        local sickWarn = if isSick then (if isEn then "  [SICK!]" else "  [ป่วย!]") else ""
        metaLine.Text = ("%s  •  %.1f kg  •  %s%s%s"):format(stageText[stage] or stage, weight, etaStr, pregBadge, sickWarn)]==], [==[        local metaLine = makeLbl(card, "Meta", UDim2.fromOffset(metaX, 9), UDim2.new(1, metaWOff, 0, 26), 15, true, C.Wood)
        metaLine.TextTruncate = Enum.TextTruncate.AtEnd]==]},
        {[==[        local function refreshStatsLine()
            if not pigModel.Parent then return end
            local hNow = math.floor(tonumber(pigModel:GetAttribute("Fullness")) or hunger)
            local tNow = math.floor(tonumber(pigModel:GetAttribute("Hydration")) or thirst)
            local cNow = math.floor(tonumber(pigModel:GetAttribute("Cleanliness")) or clean)
            local hapNow = math.floor(tonumber(pigModel:GetAttribute("Happiness")) or 100)
            local hpNow = math.floor(tonumber(pigModel:GetAttribute("Health")) or 100)
            local pNow = math.clamp(tonumber(pigModel:GetAttribute("GrowthProgress")) or progress, 0, 1)
            local sNow = tostring(pigModel:GetAttribute("GrowthStage") or stage)
            local gNow = tonumber(pigModel:GetAttribute("GrowthRate")) or growthRate]==], [==[        local function refreshCard()
            if not card.Parent or not pigModel.Parent then return end
            local hNow = math.floor(tonumber(pigModel:GetAttribute("Fullness")) or 100)
            local tNow = math.floor(tonumber(pigModel:GetAttribute("Hydration")) or 100)
            local cNow = math.floor(tonumber(pigModel:GetAttribute("Cleanliness")) or 100)
            local hapNow = math.floor(tonumber(pigModel:GetAttribute("Happiness")) or 100)
            local hpNow = math.floor(tonumber(pigModel:GetAttribute("Health")) or 100)
            local pNow = math.clamp(tonumber(pigModel:GetAttribute("GrowthProgress")) or progress, 0, 1)
            local sNow = tostring(pigModel:GetAttribute("GrowthStage") or stage)
            local gNow = tonumber(pigModel:GetAttribute("GrowthRate"))
            local weight = tonumber(pigModel:GetAttribute("CurrentWeight")) or 0
            local juvSec = tonumber(pigModel:GetAttribute("GrowthDurationJuvenile")) or rarityDurations.JuvenileSeconds
            local adultSec = tonumber(pigModel:GetAttribute("GrowthDurationAdult")) or rarityDurations.AdultSeconds
            local eta = formatEta(sNow, pNow, juvSec, adultSec, gNow)
            local pregnant = pigModel:GetAttribute("IsPregnant") == true
            local remaining = math.max(0, math.ceil(tonumber(pigModel:GetAttribute("PregnancyRemaining")) or 0))
            local pregnancy = if pregnant then (if isEn then "  •  Pregnant %02d:%02d" else "  •  ตั้งท้อง %02d:%02d"):format(remaining // 60, remaining % 60) else ""
            local sick = pigModel:GetAttribute("IsSick") == true or pigModel:GetAttribute("IsPoisoned") == true
            local sickText = if sick then (if isEn then "  [SICK!]" else "  [ป่วย!]") else ""
            pName = tostring(pigModel:GetAttribute("PigDisplayName") or pigModel.Name)
            title.Text = ("%s  •  %s"):format(pName, breedName)
            metaLine.Text = ("%s  •  %.1f kg  •  %s%s%s"):format(stageText[sNow] or sNow, weight, eta, pregnancy, sickText)
            metaLine.TextColor3 = if pregnant then Color3.fromRGB(196, 48, 118) else rCol:Lerp(C.Wood, 0.25)
            pregCorner.Visible = pregnant
            lockBadge.Visible = pigModel:GetAttribute("Locked") == true
            gFill.Size = UDim2.fromScale(math.max(.03, pNow), 1)
            if refreshPassiveCd then refreshPassiveCd() end]==]},
        {[==[        refreshStatsLine()
        fitText(statsLine, 10, 15)
        task.spawn(function()
            while statsLine.Parent and isRenderCurrent(mySeq, "MyPigs") do
                task.wait(1)
                if not (statsLine.Parent and isRenderCurrent(mySeq, "MyPigs")) then break end
                refreshStatsLine()
            end
        end)]==], [==[        refreshCard()
        fitText(statsLine, 10, 15)
        local pending = false
        local live = pigModel.AttributeChanged:Connect(function()
            if pending then return end
            pending = true
            task.defer(function()
                pending = false
                if isRenderCurrent(mySeq, "MyPigs") then refreshCard() end
            end)
        end)
        card.Destroying:Once(function() live:Disconnect() end)
        task.spawn(function()
            while card.Parent and isRenderCurrent(mySeq, "MyPigs") do
                task.wait(1)
                if card.Parent and isRenderCurrent(mySeq, "MyPigs") then refreshCard() end
            end
            live:Disconnect()
        end)]==]},
        {[==[                        else ("นำ %s กลับเข้าฟาร์มแล้ว (เวลาเดินต่อ)"):format(pName), C.Green)
                    openMyPigs("Storage")]==], [==[                        else ("นำ %s กลับเข้าฟาร์มแล้ว (เวลาเดินต่อ)"):format(pName), C.Green)
                    if isRenderCurrent(mySeq, "MyPigs") then openMyPigs("Storage") end]==]},
        {[==[                    else ("เก็บ %s เข้าคลังแล้ว (หยุดเวลาทุกอย่าง)"):format(pName), C.Green)
                openMyPigs("Farm")]==], [==[                    else ("เก็บ %s เข้าคลังแล้ว (หยุดเวลาทุกอย่าง)"):format(pName), C.Green)
                if isRenderCurrent(mySeq, "MyPigs") then openMyPigs("Farm") end]==]},
    }},
    {game.StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController, {
        {[==[	local function renderTab()]==], [==[	local function liveStateText()
		if not current or not record then return "" end
		local state = tostring(current:GetAttribute("State") or record.State or "Ready")
		local untilAt = tonumber(current:GetAttribute("ExpRestUntil")) or 0
		local restLeft = math.max(0, math.ceil(untilAt - workspace:GetServerTimeNow()))
		if restLeft > 0 and state ~= "Expedition" then
			local time = if restLeft >= 3600
				then ("%d:%02d:%02d"):format(restLeft // 3600, restLeft % 3600 // 60, restLeft % 60)
				else ("%02d:%02d"):format(restLeft // 60, restLeft % 60)
			return "• " .. tr("StateResting") .. " " .. time
		end
		return "• " .. tr("State" .. state)
	end

	local function refreshInspectClock()
		if not current or not record then return end
		if tab == "General" then
			local age = detail.Content:FindFirstChild("LiveAge", true)
			if age and age:IsA("TextLabel") then
				age.Text = ageText(current:GetAttribute("BirthTimestamp") or record.BirthTimestamp)
			end
		elseif tab == "Stats" then
			local state = detail.Content:FindFirstChild("LivePigState", true)
			if state and state:IsA("TextLabel") then state.Text = liveStateText() end
		end
	end

	local function renderTab()]==]},
        {[==[			local pigState = tostring(current:GetAttribute("State") or record.State or "Ready")
			-- [Expeditions 2026-12-17] resting after an expedition (server sets model attribute ExpRestUntil, os.time)
			local restLeft = math.floor((tonumber(current:GetAttribute("ExpRestUntil")) or tonumber(record.ExpRestUntil) or 0) - workspace:GetServerTimeNow())
			local restSuffix = ""
			if restLeft > 0 and pigState ~= "Expedition" then
				pigState = "Resting"
				restSuffix = if restLeft >= 3600 then (" %d:%02d:%02d"):format(restLeft // 3600, (restLeft % 3600) // 60, restLeft % 60) else (" %02d:%02d"):format(restLeft // 60, restLeft % 60)
			end
			local stateBadge = "• "]==], [==[			local stateText = liveStateText()]==]},
        {[==[val = stateBadge .. tr("State" .. pigState) .. restSuffix,]==], [==[val = stateText,]==]},
        {[==[				local vLbl = label(tile, 17, if item.hi then THEME.TextGold else THEME.TextMain, Enum.Font.GothamBlack)
				vLbl.Position = UDim2.fromOffset(10, 21)
				vLbl.Size = UDim2.new(1, -18, 0, 23)
				vLbl.Text = item.val
				fitText(vLbl, 13, 17)]==], [==[				local vLbl = label(tile, 17, if item.hi then THEME.TextGold else THEME.TextMain, Enum.Font.GothamBlack)
				vLbl.Position = UDim2.fromOffset(10, 21)
				vLbl.Size = UDim2.new(1, -18, 0, 23)
				if item.key == "PigState" then vLbl.Name = "LivePigState" end
				vLbl.Text = item.val
				fitText(vLbl, 13, 17)]==]},
        {[==[						if isRenameTile then
							local nameHit]==], [==[						if pair[1] == "Age" then vLbl.Name = "LiveAge" end
						if isRenameTile then
							local nameHit]==]},
        {[==[		table.insert(connections, model.AttributeChanged:Connect(function(key)
			if key == "OwnerUserId"]==], [==[		table.insert(connections, model.AttributeChanged:Connect(function(key)
			if current ~= model or not model:IsDescendantOf(workspace) then return end
			if key == "ExpRestUntil" then
				refreshInspectClock()
			elseif key == "GoldenStruck" or key == "FoxFireBlessed" or key == "FoxFireBonusPct" then
				if tab == "General" then renderTab() end
			elseif key == "OwnerUserId"]==]},
        {[==[	local elapsed = 0
	Run.PreRender:Connect(function(dt)
		if not current or not screen.Enabled then return end]==], [==[	local elapsed = 0
	local uiClockElapsed = 0
	Run.PreRender:Connect(function(dt)
		if not current or not screen.Enabled then return end
		uiClockElapsed += dt
		if uiClockElapsed >= 1 then
			uiClockElapsed %= 1
			refreshInspectClock()
		end]==]},
    }},
}
local updates = {}
for _, entry in ipairs(scripts) do
    local target, edits = entry[1], entry[2]
    local source = target.Source
    for _, edit in ipairs(edits) do
        local first, last = string.find(source, edit[1], 1, true)
        assert(first and last, "Missing source block in " .. target.Name)
        assert(not string.find(source, edit[1], last + 1, true), "Ambiguous source block in " .. target.Name)
        source = source:sub(1, first - 1) .. edit[2] .. source:sub(last + 1)
    end
    updates[target] = source
end
for target, source in pairs(updates) do
    target.Source = source
end
game:GetService("ChangeHistoryService"):SetWaypoint("Live My Pigs and PigInfo")
```
