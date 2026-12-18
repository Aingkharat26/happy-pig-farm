# Individual feeding in PigInfo

Raise a Piggy! [BETA], place 117448148254928, Team Create version 856.

The Feed button opens the shared item picker with the selected pig, its fullness and the existing farm food catalog. Each row displays the dish, owned count, weight and happiness benefits. The server verifies the active pig's ownership and that its Hunger is strictly below 50. It then consumes one bag of the selected food and applies the existing meal effects. Legacy items that count as the same food still work. The trough retains its own queue and thresholds.

## Verification

In Studio Play Mode, checked the Feed flag at 50 and 49, then selected Sweet Corn from PigInfo. Inventory went from two bags to one, the chosen pig reached 100 fullness, and a repeated request returned FeedTooFull. Missing cabbage and an invalid farm were rejected. The Client and Server logs had zero gameplay Script Errors. The Play Mode test helper was removed before saving.

## Studio patch

PigService and PigInspectController are maintained in Studio. Apply the following to the prior Studio version in the Edit command bar. The patch checks all source blocks before writing any script.

```lua
local scripts = {
    {game.ServerScriptService.Pigs.FeedingManager, {
        {[==[local function serve(s, entry)
	if entry.Done then return end
	entry.Done = true
	local pig = entry.Pig
	local data, model = pig.Data, pig.Brain.Model
	local mult = 1.0
	local gain = math.round(s.Food.WeightGainKg * 100) / 100]==], [==[local function applyMeal(pig, food)
	local data, model = pig.Data, pig.Brain.Model
	local gain = math.round(food.WeightGainKg * 100) / 100]==]},
        {[==[local happy = tonumber(s.Food.Happiness)]==], [==[local happy = tonumber(food.Happiness)]==]},
        {[==[	model:SetAttribute("LastFeedFoodId", s.Food.Id)
	s.Served += 1
	farmExp(s.Player, FarmLevelConfig.FeedExp[s.Food.Id], "Feed", data.Id) -- [FarmLevel 2026-12-15]
	do
		local okTM, TM = pcall(require, script.Parent.Parent.Services.TutorialManager)
		if okTM and TM then (TM :: any).OnPigFed(s.Player, data.Id, gain) end
	end
	table.insert(s.Log, { PigId = data.Id, Rarity = data.Rarity, Mult = mult,]==], [==[	model:SetAttribute("LastFeedFoodId", food.Id)
	return gain, before, happy, happyBefore
end

local function rewardMeal(player, pigId, food, gain)
	farmExp(player, FarmLevelConfig.FeedExp[food.Id], "Feed", pigId)
	local ok, tutorial = pcall(require, script.Parent.Parent.Services.TutorialManager)
	if ok and tutorial then tutorial.OnPigFed(player, pigId, gain) end
end

function FeedingManager.FeedOne(player, pig, foodId)
	if not alive(pig) or pig.Owner ~= player then return false, "Denied" end
	if (pig.Data.Hunger or 100) >= 50 then return false, "FeedTooFull" end
	if FeedingManager.IsQueued(pig) or pig.Brain.ShowerReserved then return false, "CareBusy" end
	local food = if type(foodId) == "string" then Config.Food[foodId] else nil
	if not food then return false, "Invalid" end
	if not takeFood(player, food, 1) then return false, "FeedNoFood" end
	local gain = applyMeal(pig, food)
	rewardMeal(player, pig.Data.Id, food, gain)
	return true, "FeedSuccess"
end

local function serve(s, entry)
	if entry.Done then return end
	entry.Done = true
	local pig = entry.Pig
	local data = pig.Data
	local gain, before, happy, happyBefore = applyMeal(pig, s.Food)
	s.Served += 1
	rewardMeal(s.Player, data.Id, s.Food, gain)
	table.insert(s.Log, { PigId = data.Id, Rarity = data.Rarity, Mult = 1.0,]==]},
    }},
    {game.ServerScriptService.Pigs.PigCareService, {
        {[==[    data.IsDirty=data.Cleanliness<=Config.Threshold.Cleanliness]==], [==[    local canFeed = data.Hunger < 50
    if model:GetAttribute("CanFeedIndividually") ~= canFeed then model:SetAttribute("CanFeedIndividually", canFeed) end
    data.IsDirty=data.Cleanliness<=Config.Threshold.Cleanliness]==]},
        {[==[function Care.Pet(pig,now)]==], [==[function Care.GetIndividualFood(player, pig)
    if pig.Data.Hunger >= 50 then return false, "FeedTooFull" end
    if Feeding.IsQueued(pig) or pig.Brain.ShowerReserved then return false, "CareBusy" end
    local counts = {}
    for _, foodId in Config.FoodOrder do
        counts[Config.FoodMenu[foodId].ItemId] = Feeding.GetOwnedFoodCount(player, Config.FoodMenu[foodId])
    end
    return true, counts
end

function Care.FeedOne(player, pig, foodId)
    return Feeding.FeedOne(player, pig, foodId)
end

function Care.Pet(pig,now)]==]},
    }},
    {game.ServerScriptService.Services.PigService, {
        {[==[    if command=="Pet" then
        local pig=resolve(player,pigId,farmId)]==], [==[    if command=="FeedOptions" or command=="Feed" then
        local pig=resolve(player,pigId,farmId)
        if not pig or Store.Get(player,pig.Data.Id)~=pig.Data then return false,"Denied" end
        if command=="FeedOptions" then return Care.GetIndividualFood(player,pig) end
        return Care.FeedOne(player,pig,name)
    end
    if command=="Pet" then
        local pig=resolve(player,pigId,farmId)]==]},
    }},
    {game.StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController, {
        {[==[local actions = { "Pet", "Medicine", "BreedAction", "Sell", "GrowthPotion" }]==], [==[local careConfig = require(Shared.Config.PigCareConfig)
local actions = { "Feed", "Pet", "Medicine", "BreedAction", "Sell", "GrowthPotion" }]==]},
        {[==[-- Action Buttons Grid (Clean 3 + 2 Cartoon Farm Layout — Feed/Water/Shower removed!)]==], [==[-- Action buttons with individual feeding.]==]},
        {[==[for _, hiddenAct in ipairs({ "Feed", "Water", "Shower" }) do]==], [==[if not detail.Actions:FindFirstChild("Feed") then
		local feed = Instance.new("TextButton")
		feed.Name = "Feed"
		feed.ZIndex = detail.Actions.Pet.ZIndex
		feed.Parent = detail.Actions
	end
	for _, hiddenAct in ipairs({ "Water", "Shower" }) do]==]},
        {[==[		Pet          = { pos = UDim2.new(0.000, 0, 0, 0),  size = UDim2.new(1/3, -6, 0, 39) },
		Medicine     = { pos = UDim2.new(1/3, 3, 0, 0),    size = UDim2.new(1/3, -6, 0, 39) },
		BreedAction  = { pos = UDim2.new(2/3, 6, 0, 0),    size = UDim2.new(1/3, -6, 0, 39) },]==], [==[		Feed         = { pos = UDim2.fromOffset(0, 0), size = UDim2.new(.25, -6, 0, 39) },
		Pet          = { pos = UDim2.fromScale(.25, 0), size = UDim2.new(.25, -6, 0, 39) },
		Medicine     = { pos = UDim2.fromScale(.5, 0),  size = UDim2.new(.25, -6, 0, 39) },
		BreedAction  = { pos = UDim2.fromScale(.75, 0), size = UDim2.new(.25, 0, 0, 39) },]==]},
        {[==[	local openGrowthDialog: (() -> ())? = nil
	local growthDialog: Frame? = nil]==], [==[	local openGrowthDialog: ((string?) -> ())? = nil
	local growthDialog: Frame? = nil

	local function refreshFeedButton()
		local button = detail.Actions.Feed
		local eligible = current ~= nil and record ~= nil and record.CanRename == true
			and current:GetAttribute("CanFeedIndividually") == true
		button.Active = eligible
		button.Selectable = eligible
		button.BackgroundTransparency = if eligible then 0 else .52
		button.TextTransparency = if eligible then 0 else .42
	end]==]},
        {[==[		refreshPigLockUi() -- [PigLock 2026-12-15]]==], [==[		refreshFeedButton()
		refreshPigLockUi() -- [PigLock 2026-12-15]]==]},
        {[==[			elseif key == "Cleanliness" or key == "GrowthProgress" or key == "Fullness"]==], [==[			elseif key == "CanFeedIndividually" then
				refreshFeedButton()
			elseif key == "Cleanliness" or key == "GrowthProgress" or key == "Fullness"]==]},
        {[==[	for _, action in { "Feed", "Water", "Shower" } do]==], [==[	detail.Actions.Feed.Activated:Connect(function()
		if openGrowthDialog and detail.Actions.Feed.Active then
			openGrowthDialog("Feed")
		end
	end)
	for _, action in { "Water", "Shower" } do]==]},
        {[==[	local function refreshGrowthDialog()]==], [==[	local foodIds = {}
	local foodsByItem = {}
	for _, foodId in careConfig.FoodOrder do
		local food = careConfig.FoodMenu[foodId]
		table.insert(foodIds, food.ItemId)
		foodsByItem[food.ItemId] = food
	end

	local function feedNotice(reason)
		local english = language == "en"
		if reason == "FeedTooFull" then return if english then "Fullness must be below 50%." else "ให้อาหารได้เมื่อความอิ่มต่ำกว่า 50%" end
		if reason == "FeedNoFood" then return if english then "This food is out of stock." else "อาหารชนิดนี้หมดแล้ว" end
		if reason == "FeedSuccess" then return if english then "Fed successfully!" else "ให้อาหารสำเร็จ!" end
		return tr(reason)
	end

	local function refreshGrowthDialog()]==]},
        {[==[		if gMode == "Medicine" then
			listIds = MEDICINE_POTION_IDS]==], [==[		if gMode == "Feed" then
			listIds = foodIds
			serverAction = "Feed"
			gTitle.Text = if isEn then "Choose Food" else "เลือกอาหารให้หมู"
			gSubLbl.Text = ("%s  •  %s %d%% (<50%%)"):format(nameText(),
				if isEn then "Fullness" else "ความอิ่ม", tonumber(current:GetAttribute("Fullness")) or 100)
			gSubLbl.TextColor3 = THEME.TextMain
		elseif gMode == "Medicine" then
			listIds = MEDICINE_POTION_IDS]==]},
        {[==[			local spec = ItemRegistry[pid]
			if spec then]==], [==[			local spec = ItemRegistry[pid]
			local food = if gMode == "Feed" then foodsByItem[pid] else nil
			if spec then]==]},
        {[==[				if gMode == "Medicine" then
					if pid == "I002" then]==], [==[				if food and current:GetAttribute("CanFeedIndividually") ~= true then
					ineligibleReason = feedNotice("FeedTooFull")
				elseif gMode == "Medicine" then
					if pid == "I002" then]==]},
        {[==[					else (if isEn then spec.Desc else spec.DescTH)]==], [==[					elseif food then ("+%g kg  •  +%d %s"):format(food.WeightGainKg, food.Happiness,
						if isEn then "happiness" else "ความสุข")
					else (if isEn then spec.Desc else spec.DescTH)]==]},
        {[==[					useBtn.Text = if isEn then "Use" else "ใช้เลย"]==], [==[					useBtn.Text = if food then (if isEn then "Feed" else "ให้อาหาร") else (if isEn then "Use" else "ใช้เลย")]==]},
        {[==[					if rowAction == "DirectMedicine" then]==], [==[					if food then
						called, ok, res = pcall(function()
							return remote:InvokeServer("Feed", record.Id, selected:GetAttribute("FarmId"), food.Id)
						end)
						gBusy = false
						if selected ~= current then return end
						local message = feedNotice(if called and type(res) == "string" then res else "Unavailable")
						if called and ok then
							localize()
							detail.Message.Text = message
							gDlg.Visible = false
						else
							refreshGrowthDialog()
							gStatusLbl.Text = message
							gStatusLbl.TextColor3 = C(167, 61, 46)
						end
						return
					elseif rowAction == "DirectMedicine" then]==]},
        {[==[		gMode = if type(modeArg) == "string" and modeArg ~= "" then modeArg else "Growth"
		gStatusLbl.Text = ""
		table.clear(gInvCache)
		local invRemote]==], [==[		if gBusy then return end
		gMode = if type(modeArg) == "string" and modeArg ~= "" then modeArg else "Growth"
		gStatusLbl.Text = ""
		table.clear(gInvCache)
		if gMode == "Feed" then
			if current:GetAttribute("CanFeedIndividually") ~= true then return end
			local selected = current
			gBusy = true
			local called, ok, result = pcall(function()
				return remote:InvokeServer("FeedOptions", record.Id, selected:GetAttribute("FarmId"))
			end)
			gBusy = false
			if selected ~= current or not screen.Enabled then return end
			if not called or not ok or type(result) ~= "table" then
				detail.Message.Text = feedNotice(if called and type(result) == "string" then result else "Unavailable")
				return
			end
			gInvCache = result
			gRowsWrap.CanvasPosition = Vector2.zero
			refreshGrowthDialog()
			gDlg.Visible = true
			return
		end
		local invRemote]==]},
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
game:GetService("ChangeHistoryService"):SetWaypoint("Individual PigInfo feeding")
```
