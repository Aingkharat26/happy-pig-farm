# Patches: Bag Item Details (2026-12-17)

Tag in Studio: `[BagItemDetails 2026-12-17]` (8 in GameHUD, 1 in ItemEffectInfo, 1 in FarmUpgradeAndFactoryService).
Backups (before any edit): `ServerStorage.Backups.BagItemDetails_2026-12-17` → GameHUD (Disabled), ItemRegistry, FarmUpgradeAndFactoryService.

Line numbers are from the live Studio place (TeamCreate v782). The repo copy `src/Client/UI/GameHUD.client.lua` is older than Studio; apply by matching text, not line numbers.

---

## 1. NEW `ReplicatedStorage.Shared.Modules.ItemEffectInfo` (ModuleScript)

Full source: [`src/Shared/Modules/ItemEffectInfo.lua`](../src/Shared/Modules/ItemEffectInfo.lua)

- `ItemEffectInfo.Icons`: the 19 uploaded icon ids (`assets/ui/bag_item_details/asset_ids.json`)
- `ItemEffectInfo.Get(id, isEn) -> { {Icon, Text, Color, Note} }`: 1-3 effect lines, every number read from config at runtime
- `ItemEffectInfo.GetMaterialUse(matId, isEn) -> Line?`: "ใช้ทำ: X (xN), ..." from `FactoryRecipeConfig.Recipes`
- `ItemEffectInfo.FormatDuration(sec, isEn)`: 300 → "5 นาที", 3600 → "1 ชั่วโมง"

---

## 2. `ReplicatedStorage.Shared.Config.ItemRegistry` (I002)

Old:
```lua
I002 = table.freeze({ ..., Price=50, Health=40, Icon="rbxassetid://79995554045958", ... }),
```
New:
```lua
I002 = table.freeze({ ..., Price=50, Health=40, CureHealth=100, Icon="rbxassetid://79995554045958", ... }),
```

---

## 3. `ServerScriptService.Services.FarmUpgradeAndFactoryService` (action "Cure", ~line 726)

Old:
```lua
EconomyService.RemoveItem(player, "I002", 1)
pig.Health = 100
pig.IsSick = false
pig.IsPoisoned = false
if targetModel then
    targetModel:SetAttribute("Health", 100)
```
New:
```lua
EconomyService.RemoveItem(player, "I002", 1)
-- [BagItemDetails 2026-12-17] ค่าเลือดหลังรักษาอ่านจาก ItemRegistry.I002.CureHealth (ค่าเดิม 100) ให้ตรงกับที่กระเป๋าแสดง
local cureSpec = require(Shared.Config.ItemRegistry).I002
local cureHp = math.clamp(tonumber(cureSpec and cureSpec.CureHealth) or 100, 1, 100)
pig.Health = cureHp
pig.IsSick = false
pig.IsPoisoned = false
if targetModel then
    targetModel:SetAttribute("Health", cureHp)
```
The behaviour is unchanged (still 100). The value now lives in config, so the bag text and the server stay in step.

---

## 4. `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (LocalScript)

### 4a. State (after `local bagTapId`)
New line:
```lua
local bagGridScroll: Vector2? = nil -- [BagItemDetails 2026-12-17] item grid scroll kept across the tap rebuild
```

### 4b. `openInventory()` start
Old:
```lua
local ItemRegistry = require(Shared.Config.ItemRegistry)
local rInv = Remotes:FindFirstChild("InventoryQuery") :: RemoteFunction?
...
if not wasOpen then bagPickItemId = nil; bagTapId = nil end
local keepScroll: Vector2? = if bagKeepScroll and wasOpen then modalBody.CanvasPosition else nil
```
New:
```lua
local ItemRegistry = require(Shared.Config.ItemRegistry)
-- [BagItemDetails 2026-12-17] effect lines (numbers read from live config)
local okEffect, ItemEffectInfo = pcall(require, Shared.Modules.ItemEffectInfo)
if not okEffect then ItemEffectInfo = nil end
local rInv = Remotes:FindFirstChild("InventoryQuery") :: RemoteFunction?
...
if not wasOpen then bagPickItemId = nil; bagTapId = nil; bagGridScroll = nil end
local keepGridScroll: Vector2? = if wasOpen then bagGridScroll else nil -- [BagItemDetails 2026-12-17]
bagGridScroll = nil
local keepScroll: Vector2? = if bagKeepScroll and wasOpen then modalBody.CanvasPosition else nil
```

### 4c. Materials tab row
Old:
```lua
local mRow = makeCard(82, C.White)
mRow.LayoutOrder = 2 + shownMats
stroke(mRow, spec.Accent, 2)
...
local qtyLbl = makeLbl(mRow, "Qty", UDim2.new(1, -104, 0, 0), UDim2.fromOffset(88, 82), 22, true, spec.Accent)
```
New:
```lua
-- [BagItemDetails 2026-12-17] taller row + "crafts" line from FactoryRecipeConfig
local craftLine = if ItemEffectInfo then ItemEffectInfo.GetMaterialUse(matId, isEn) else nil
local mRow = makeCard(if craftLine then 108 else 82, C.White)
mRow.LayoutOrder = 2 + shownMats
stroke(mRow, spec.Accent, 2)
if craftLine then
    makeIcon(mRow, craftLine.Icon, 22, UDim2.fromOffset(74, 90))
    local mUse = makeLbl(mRow, "MUse", UDim2.fromOffset(102, 78), UDim2.new(1, -214, 0, 24), 14, true, craftLine.Color)
    mUse.Text = craftLine.Text
    mUse.TextTruncate = Enum.TextTruncate.AtEnd
    fitText(mUse, 11, 15)
end
...
local qtyLbl = makeLbl(mRow, "Qty", UDim2.new(1, -104, 0, 0), UDim2.new(0, 88, 1, 0), 22, true, spec.Accent)
```

### 4d. New item detail strip (inserted after the `selValid` block, before "3. Cozy Valley ... Item Grid")
```lua
-- [BagItemDetails 2026-12-17] 2.5 Item detail strip (tap a tile -> icon, name, count, 1-3 effect lines)
local fxTS = if modalFitK < 0.85 then 25 else 19
local chipH = fxTS + 16
local detailH = chipH + 24
if #filtered > 0 then
    -- Frame "ItemDetail" (LayoutOrder 3, AutomaticSize Y)
    --  * nothing tapped (or tapped item not in this tab): Info icon + "แตะไอเทมเพื่อดูรายละเอียด" / "Tap an item to see what it does"
    --  * tapped: "Art" box (item graphic) + "Effects" frame with a wrapping horizontal UIListLayout:
    --      DName "<name>  ×<count>" + chips Fx1..Fx3 (ImageLabel icon + GothamBold text, colour from the line)
    --  * task.defer: if the row wraps (AbsoluteContentSize.Y > 1.5 x name height) destroy chips with IsNote=true
end
```
(Full code: GameHUD lines 7489-7619 in Studio.)

### 4e. Grid
Old:
```lua
local gridH = math.clamp(bodyH - 134, 240, 560)
...
gridWrap.LayoutOrder = 3
```
New:
```lua
local gridH = math.clamp(bodyH - 134 - (if #filtered > 0 then detailH + 8 else 0), 200, 560) -- [BagItemDetails 2026-12-17] room for the detail strip
...
gridWrap.LayoutOrder = 4
...
if keepGridScroll then -- [BagItemDetails 2026-12-17] stay on the row the player tapped
    local gs = keepGridScroll
    task.defer(function()
        if isRenderCurrent(mySeq, "Bag") and gridWrap.Parent then gridWrap.CanvasPosition = gs end
    end)
    task.delay(0.08, function()
        if isRenderCurrent(mySeq, "Bag") and gridWrap.Parent then gridWrap.CanvasPosition = gs end
    end)
end
```

### 4f. Tile tap
Old:
```lua
slot.Activated:Connect(function()
    bagSelectedId = id
    bagTapId = id
    bagKeepScroll = true
    openInventory()
end)
```
New:
```lua
slot.Activated:Connect(function()
    bagSelectedId = id
    bagTapId = id
    bagKeepScroll = true
    bagGridScroll = gridWrap.CanvasPosition -- [BagItemDetails 2026-12-17]
    openInventory()
end)
```

Not touched: the older hard-coded `BAG_SHORT_DESC` table in GameHUD. The new strip doesn't use it.
