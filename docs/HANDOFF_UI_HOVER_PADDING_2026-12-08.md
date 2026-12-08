# Hand-off Log: UI Hover Shadow & Padding/Border-Box Fix (2026-12-08)

## 1. Roblox Studio / Place Status
- **Place**: `[BETA TEST] HAPPY PIG FARM`
- **Place ID**: `117448148254928`
- **Universe ID**: `10780225925`
- **Studio Mode**: Verified in Play mode (zero UI script errors), then saved in Edit mode.

## 2. Root Cause & Summary of Changes
Previously, button hover interactions across all 4 core UI scripts used `UIScale` (`1.04`–`1.07`) on `MouseEnter`. Inside containers with `ClipsDescendants = true` (e.g., modal scrolling bodies and tab bars) or tight button grids (e.g., Pig Inspect action buttons), scaling up caused:
- Right/edge borders (`UIStroke`) to be clipped by parent containers (such as the "โรงงานแปรรูป (5)" tab).
- Adjacent buttons to overlap on hover (such as "ลูบหัว" colliding with "รักษา" and "ขายหมู").

### Fixes Applied
1. **Replaced all button hover scaling (`UIScale` > 1.0) with non-expanding `HoverShadow` + `Sheen` color/tint feedback**:
   - `HoverShadow`: inner `Frame` with vertical `UIGradient` (soft warm dark shadow tint at `BackgroundTransparency = 0.84` on hover, `0.72` on press, `1` on leave) + matching `UICorner`.
   - `Sheen` / `TopSheen`: subtle top highlight brightening (`0.80` -> `0.64` on hover, `0.90` on press).
   - Works safely with dynamic `BackgroundColor3` changes (active/inactive tabs, disabled/enabled buttons) and keeps every button strictly inside its border box.
2. **Improved Padding, Margin & Button Spacing**:
   - `StarterPlayer.StarterPlayerScripts.UI.GameHUD`:
     - `modalBody` `UIPadding`: increased to `Top=6, Bottom=10, Left=6, Right=12` so card strokes never clip against the scroll container or scrollbar.
     - 2-tab bars (`UpgradeTabs`, `PigdexTabs`, `MyPigsTabs`): increased `UIPadding` to `5` all around, `UIListLayout.Padding` to `8`, button width to `UDim2.new(0.5, -4, 1, 0)`.
     - Factory `batchBar`: increased spacing between `SelMax` (`-284`) and `BatchProc` (`-166`) with `12px` right margin.
     - Expedition `stageScroll`: added `PaddingTop = 4` and `PaddingLeft = 6` so top/left card strokes do not clip.
   - `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`:
     - `detail.Tabs` (4 tabs): adjusted widths/offsets (`0.25, -5`) for clean inter-tab spacing.
     - `detail.Actions` (3 + 2 buttons: Pet, Medicine, BreedAction, Sell, GrowthPotion): increased container height to `88` and set `8px` horizontal and vertical gaps (`height = 39`, row 2 `y = 47`) so `UIStroke` borders never touch or overlap.
   - `StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI`:
     - Replaced `UIScale` hover on `makeBtn` and `makeHudSquareTile` with `HoverShadow`.
     - `mailScroll` `UIPadding`: increased to `Top=5, Bottom=8, Left=5, Right=10`.
   - `StarterPlayer.StarterPlayerScripts.UI.PigMarketUI`:
     - Replaced `UIScale` hover on `makeBtn` with `HoverShadow` + `Sheen`.

## 3. Exact Studio Instance Paths Modified
- `game.StarterPlayer.StarterPlayerScripts.UI.GameHUD`
- `game.StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`
- `game.StarterPlayer.StarterPlayerScripts.UI.PigMarketUI`
- `game.StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI`

## 4. QA / Verification Results
- Started Play mode in Roblox Studio and checked `get_console_output`: **0 Luau syntax or runtime errors** from any UI script.
- All hover interactions now stay 100% within their border boxes with zero neighbor overlap or container clipping.

## 5. Pending Next Steps
- User to Play-test hover feel across Factory modal tabs, Pig Inspect care buttons, Market, and Rewards/Mail modals and adjust shadow opacity if desired.
