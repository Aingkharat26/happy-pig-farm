# Reroll cost icons for every entry

Raise a Piggy! [BETA], place 117448148254928, Team Create save 853.

The stat reroll dialog pairs each cost with its own icon. The potion uses ItemRegistry.I013.Icon, the coin uses GameIcons.Coin and the material uses MaterialRegistry. The existing amounts control affordability. Unaffordable costs are shown in dark red.

## Verification

Opened the actual dialog in Play Mode and tested zero through three locks. Potion and coin images loaded at all four levels. The materials showed Fairy Clover, Treasure Map Scrap and Aurora Crystal with their matching icons. Text fit in the tested layout. Client and Server logged zero Script Errors.

## Studio patch

PigInspectController lives in Studio. To replay this change, run the following in the Edit mode command bar after applying the preceding localized potion cost patch.

```lua
local controller = game.StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController
local edits = {
    {old = [=[	local rrCostLbl = label(rrDlg, 15, THEME.TextMain, Enum.Font.GothamBold, Enum.TextXAlignment.Left)
	rrCostLbl.Name = "CostDetails"
	rrCostLbl.Position = UDim2.fromOffset(46, 267)
	rrCostLbl.Size = UDim2.new(1, -62, 0, 31)
	rrCostLbl.TextWrapped = true
	rrCostLbl.ZIndex = 21
	fitText(rrCostLbl, 11, 15)

	do
		local potionIcon = Instance.new("ImageLabel")
		potionIcon.Name = "CostPotionIcon"
		potionIcon.BackgroundTransparency = 1
		potionIcon.Position = UDim2.fromOffset(16, 270)
		potionIcon.Size = UDim2.fromOffset(25, 25)
		potionIcon.ScaleType = Enum.ScaleType.Fit
		potionIcon.Image = require(Shared.Config.ItemRegistry).I013.Icon
		potionIcon.ZIndex = 21
		potionIcon.Parent = rrDlg
	end]=], new = [=[	local rrCosts = Instance.new("Frame")
	rrCosts.Name = "CostItems"
	rrCosts.BackgroundTransparency = 1
	rrCosts.Position = UDim2.fromOffset(16, 267)
	rrCosts.Size = UDim2.new(1, -32, 0, 31)
	rrCosts.ZIndex = 21
	rrCosts.Parent = rrDlg

	local function showRerollCost(order: number, start: number, width: number, image: string, text: string, affordable: boolean)
		local cell = Instance.new("Frame")
		cell.Name = "CostItem" .. order
		cell.BackgroundTransparency = 1
		cell.Position = UDim2.fromScale(start, 0)
		cell.Size = UDim2.fromScale(width, 1)
		cell.ZIndex = 21
		cell.Parent = rrCosts

		local picture = Instance.new("ImageLabel")
		picture.Name = "Icon"
		picture.BackgroundTransparency = 1
		picture.Position = UDim2.new(0, 0, .5, -11)
		picture.Size = UDim2.fromOffset(22, 22)
		picture.ScaleType = Enum.ScaleType.Fit
		picture.Image = image
		picture.ZIndex = 21
		picture.Parent = cell

		local caption = label(cell, 14, if affordable then THEME.TextMain else C(167, 61, 46), Enum.Font.GothamBold, Enum.TextXAlignment.Left)
		caption.Name = "Caption"
		caption.Position = UDim2.fromOffset(26, 0)
		caption.Size = UDim2.new(1, -32, 1, 0)
		caption.TextWrapped = true
		caption.Text = text
		caption.ZIndex = 21
		fitText(caption, 11, 14)
	end]=]},
    {old = [=[		local potion = require(Shared.Config.ItemRegistry).I013
		local potionName = if language == "en" then potion.Name else potion.TH
		local costParts = {
			("%s %d/%d"):format(potionName, havePotions, cost.Potions),
			(if language == "en" then "Coins %d" else "เหรียญ %d"):format(cost.Coins),
		}
		for matId, qty in pairs(cost.Materials or {}) do
			local m = MaterialRegistry[matId]
			local haveM = tonumber(invMats[matId]) or 0
			if haveM < qty then canAfford = false end
			table.insert(costParts, ("%s %d/%d"):format(m and (if language == "en" then m.Name else m.TH) or matId, haveM, qty))
		end

		rrCostTitle.Text = (if language == "en" then "Cost (%d locked)" else "ค่าใช้จ่าย (ล็อก %d ค่า)"):format(lockCount)
		rrCostLbl.Text = table.concat(costParts, "  •  ")
		rrCostLbl.TextColor3 = if canAfford then Color3.fromRGB(162, 246, 182) else Color3.fromRGB(255, 162, 146)]=], new = [=[		local potion = require(Shared.Config.ItemRegistry).I013
		local potionName = if language == "en" then potion.Name else potion.TH
		local materials = cost.Materials or {}
		local materialIds = {}
		for id in materials do
			table.insert(materialIds, id)
		end
		table.sort(materialIds)

		rrCosts:ClearAllChildren()
		rrCostTitle.Text = (if language == "en" then "Cost (%d locked)" else "ค่าใช้จ่าย (ล็อก %d ค่า)"):format(lockCount)
		local hasMaterials = #materialIds > 0
		local potionWidth = if hasMaterials then .38 else .57
		local coinWidth = if hasMaterials then .22 else .43
		showRerollCost(1, 0, potionWidth, potion.Icon,
			("%s %d/%d"):format(potionName, havePotions, cost.Potions), havePotions >= cost.Potions)
		showRerollCost(2, potionWidth, coinWidth, GameIcons.Coin,
			(if language == "en" then "Coins %d" else "เหรียญ %d"):format(cost.Coins), invCoins >= cost.Coins)

		local materialWidth = if hasMaterials then .4 / #materialIds else 0
		for index, matId in materialIds do
			local qty = materials[matId]
			local spec = MaterialRegistry[matId]
			local have = tonumber(invMats[matId]) or 0
			local affordable = have >= qty
			canAfford = canAfford and affordable
			local name = if spec then (if language == "en" then spec.Name else spec.TH) else matId
			showRerollCost(index + 2, potionWidth + coinWidth + (index - 1) * materialWidth, materialWidth,
				if spec then spec.Icon else "", ("%s %d/%d"):format(name, have, qty), affordable)
		end]=]},
}
local source = controller.Source
for _, edit in ipairs(edits) do
    local first, last = string.find(source, edit.old, 1, true)
    assert(first and last, "Expected reroll cost block was not found")
    assert(not string.find(source, edit.old, last + 1, true), "Ambiguous reroll cost block")
    source = source:sub(1, first - 1) .. edit.new .. source:sub(last + 1)
end
controller.Source = source
game:GetService("ChangeHistoryService"):SetWaypoint("Show every reroll cost icon")
```
