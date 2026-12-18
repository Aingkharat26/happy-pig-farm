# Localized stat reroll potion cost

Raise a Piggy! [BETA], place 117448148254928. Saved as Team Create version 851.

The stat reroll dialog now uses the localized name and icon of item I013 from ItemRegistry. The cost header has its own row. The potion icon sits before the potion name and counts on the next row. Coin and material costs remain in the same summary, and the coin label follows the active language.

## Play Mode verification

Opened the dialog from a pig's Stats tab. English with zero locks displayed Stat Reroll Potion 0/1 and Coins 100. Thai with one lock displayed น้ำยารีสเตตัส 0/2, เหรียญ 250 and the localized material cost. The icon loaded and the text fit in both states. Client and Server Console had zero Script Errors.

## Studio patch

PigInspectController is maintained in Roblox Studio. Run this patch in the Studio command bar in Edit mode when restoring the change to an earlier version.

```lua
local controller = game.StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController
local edits = {
    {old = [=[	local rrCostLbl = label(rerollDialog, 15, THEME.TextMain, Enum.Font.GothamBold, Enum.TextXAlignment.Left)
	rrCostLbl.Position = UDim2.fromOffset(16, 254)
	rrCostLbl.Size = UDim2.new(1, -32, 0, 44)
	rrCostLbl.TextWrapped = true
	rrCostLbl.ZIndex = 21
	fitText(rrCostLbl, 11, 15)]=], new = [=[	local rrCostTitle = label(rrDlg, 13, THEME.TextMain, Enum.Font.GothamBold, Enum.TextXAlignment.Left)
	rrCostTitle.Name = "CostTitle"
	rrCostTitle.Position = UDim2.fromOffset(16, 250)
	rrCostTitle.Size = UDim2.new(1, -32, 0, 17)
	rrCostTitle.ZIndex = 21
	fitText(rrCostTitle, 11, 13)

	local rrCostLbl = label(rrDlg, 15, THEME.TextMain, Enum.Font.GothamBold, Enum.TextXAlignment.Left)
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
	end]=]},
    {old = [=[		local costParts = {
			("Potions %d/%d"):format(havePotions, cost.Potions),
			("Coins %d"):format(cost.Coins),
		}]=], new = [=[		local potion = require(Shared.Config.ItemRegistry).I013
		local potionName = if language == "en" then potion.Name else potion.TH
		local costParts = {
			("%s %d/%d"):format(potionName, havePotions, cost.Potions),
			(if language == "en" then "Coins %d" else "เหรียญ %d"):format(cost.Coins),
		}]=]},
    {old = [=[		rrCostLbl.Text = (if language == "en" then "Cost (" else "ค่าใช้จ่าย (ล็อก ") .. lockCount .. (if language == "en" then " locked): " else " ค่า): ") .. table.concat(costParts, "  •  ")]=], new = [=[		rrCostTitle.Text = (if language == "en" then "Cost (%d locked)" else "ค่าใช้จ่าย (ล็อก %d ค่า)"):format(lockCount)
		rrCostLbl.Text = table.concat(costParts, "  •  ")]=]},
}

local source = controller.Source
for _, edit in ipairs(edits) do
    local first, last = string.find(source, edit.old, 1, true)
    assert(first and last, "Expected reroll cost block was not found")
    assert(not string.find(source, edit.old, last + 1, true), "Ambiguous reroll cost block")
    source = source:sub(1, first - 1) .. edit.new .. source:sub(last + 1)
end
controller.Source = source
game:GetService("ChangeHistoryService"):SetWaypoint("Localize stat reroll potion cost and icon")
```
