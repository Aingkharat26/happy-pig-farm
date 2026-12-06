# Handoff Log — Bottom-Left Settings, Collapsible Left/Right HUD & Single-Border Tile Fix

**Date**: 2026-12-07  
**Place**: `[BETA TEST] HAPPY PIG FARM` (`placeId: 117448148254928`, `universeId: 10780225925`)  
**Roblox Cloud Version**: **v356** (`Saved to Roblox`, `0` runtime script errors)

---

## 1. Summary of Changes

1. **Moved Settings Button to Bottom-Left (`StarterPlayer.StarterPlayerScripts.UI.GameHUD`)**:
   - Relocated `SettingsBtnWrap` from `HappyPigTopbarSettings` directly into `HappyPigGameHUD` at the bottom-left (`AnchorPoint = Vector2.new(0, 1)`, `UDim2.new(0, 16, 1, -18)` desktop / `UDim2.new(0, 10, 1, -10)` compact mobile).
   - Remains visible independently when the left menu is collapsed, and hides automatically when `HappyPigGameHUD.Modal` opens.

2. **Collapsible Left & Right HUD Panels (`GameHUD` + `RewardsAndAdminUI`)**:
   - **Left HUD Collapse (`LeftCollapseBtn`)**:
     - Smoothly slides `LeftIconMenu` off-screen left (`-210` desktop / `-math.ceil(180 * s) - 24` compact) and moves `LeftCollapseWrap` to the left edge (`x = 8` / `6`), flipping `◀` ↔ `▶`.
     - Includes an unread mail `NotifyDot` on `LeftCollapseWrap` when collapsed and `UnreadMailCount > 0`.
     - Updated `RewardsAndAdminUI` (`CodesAndMailRow`) to sync its `Position`, `AnchorPoint`, and `UIScale` directly from `HappyPigGameHUD.LeftIconMenu` for exact frame-by-frame lockstep on startup, resize, and collapse/expand tweens.
   - **Right HUD Collapse (`RightCollapseBtn` at Bottom-Right next to `อันดับ` / `Leaderboard`)**:
     - Positioned `RightCollapseWrap` (`30 × 60`) directly to the left of `BottomRightIcons`'s `Leaderboard` tile (`UDim2.new(1, -370, 1, -59)` desktop / `-(12 + math.floor(342 * s) + 8)` compact) when expanded.
     - Clicking collapses both `BottomRightIcons` and `RightResourceBars` off-screen right (`+380` / `+260`) while sliding `RightCollapseWrap` smoothly to the bottom-right corner (`UDim2.new(1, -18, 1, -59)` desktop / `-12` compact) and flipping `▶` ↔ `◀`.
   - Guarded compact viewport detection (`vp.Y >= 100 and vp.Y < 560`) so uninitialized `(0, 0)` / `(1, 1)` startup frames don't misposition HUD rows on desktop.

3. **Fixed Double-Border / Overlapping Button Look (`GameHUD` & `RewardsAndAdminUI`)**:
   - Replaced the legacy dual-stroke `BaseLip` + `btn` + inner `UIStroke` + ungradiented `Sheen` stack across `makeGlossyIconTile`, `makeResourcePill`, `SettingsBtnWrap`, `makeCollapseTab`, and `RewardsAndAdminUI.makeHudSquareTile`.
   - Unified each tile/pill/tab under a **single** `ClipsDescendants = true` outer container with **one** `UIStroke` (`Border`, `2.4 px`) and a soft `UIGradient`-faded top `Sheen`, with the inner face (`Size = UDim2.new(1, 0, 1, -4)`) pressing cleanly into the `4 px` 3D lip without overlapping corner strokes.

---

## 2. Modified Studio Instances & Repository Files

- **Roblox Studio Scripts**:
  - `StarterPlayer.StarterPlayerScripts.UI.GameHUD`
  - `StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI`
- **Documentation**:
  - `docs/HANDOFF_HUD_COLLAPSIBLE_AND_SETTINGS_2026-12-07.md`

---

## 3. QA & Playtest Verification

- **Studio Playtest (v356)**:
  - Verified `CleanHUD_Expanded`: all HUD tiles, pills, collapse tabs, and bottom-left Settings button render with crisp single outer outlines and zero overlapping/doubled edges; `RightCollapseBtn` sits cleanly to the left of `อันดับ` (`Leaderboard`).
  - Verified `CleanHUD_Right_Collapsed`: clicking `RightCollapseBtn` slides `BottomRightIcons` and `RightResourceBars` off-screen right and moves the tab (`◀`) to the bottom-right corner.
  - Verified `CleanHUD_Both_Collapsed`: clicking `LeftCollapseBtn` slides both `LeftIconMenu` and `CodesAndMailRow` off-screen left (`▶`), leaving the viewport unobstructed while `SettingsButton` remains accessible at bottom-left.
  - Console check (`get_console_output`): `0` script errors or warnings.

---

## 4. Pending / Next Steps

- Push branch / merge to `origin/main` via Fork if non-interactive terminal push prompts for credentials.
- Publish updated place (`v356`) to live beta when ready.
