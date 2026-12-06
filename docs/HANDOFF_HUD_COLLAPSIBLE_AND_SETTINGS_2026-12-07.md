# Handoff Log — Bottom-Left Settings & Collapsible Left/Right HUD

**Date**: 2026-12-07  
**Place**: `[BETA TEST] HAPPY PIG FARM` (`placeId: 117448148254928`, `universeId: 10780225925`)  
**Roblox Cloud Version**: **v354** (`Saved to Roblox`, `0` runtime script errors)

---

## 1. Summary of Changes

1. **Moved Settings Button to Bottom-Left (`StarterPlayer.StarterPlayerScripts.UI.GameHUD`)**:
   - Relocated `SettingsBtnWrap` from the standalone `HappyPigTopbarSettings` ScreenGui (`UDim2.fromOffset(172, 12)`) directly into `HappyPigGameHUD` at the bottom-left (`AnchorPoint = Vector2.new(0, 1)`, `UDim2.new(0, 16, 1, -18)` desktop / `UDim2.new(0, 10, 1, -10)` compact mobile).
   - Upgraded button size to `52 × 55` (`52 × 50` button + `5 px` 3D lip, `30 × 30` gear icon) matching the cozy cream-wood HUD aesthetic, and consolidated hover bounce onto `SettingsButton` so `SettingsBtnWrap` keeps a single `UIScale`.
   - Remains visible independently when the left menu is collapsed, and hides automatically when `HappyPigGameHUD.Modal` opens.

2. **Collapsible Left & Right HUD Panels (`GameHUD` + `RewardsAndAdminUI`)**:
   - Added `makeCollapseTab` helper in `GameHUD` creating cozy cream-wood drawer handle tabs (`LeftCollapseWrap` / `LeftCollapseBtn` and `RightCollapseWrap` / `RightCollapseBtn`), both hidden automatically when `Modal` is visible.
   - **Left HUD Collapse (`LeftCollapseBtn`)**:
     - Smoothly slides `LeftIconMenu` off-screen left (`-210` desktop / `-math.ceil(180 * s) - 24` compact) and moves the handle tab to the left edge (`x = 8` / `6`), flipping the arrow (`◀` ↔ `▶`).
     - Added an unread mail notification dot (`NotifyDot`) on `LeftCollapseWrap` that appears when the left menu is collapsed and `UnreadMailCount > 0`.
     - Updated `RewardsAndAdminUI` (`CodesAndMailRow`) to sync its `Position`, `AnchorPoint`, and `UIScale` directly from `HappyPigGameHUD.LeftIconMenu`, keeping `Codes` and `Mail` aligned directly beneath `LeftIconMenu` in exact frame-by-frame lockstep on startup, viewport resize, and collapse/expand tweens.
   - **Right HUD Collapse (`RightCollapseBtn`)**:
     - Positioned `RightCollapseWrap` at mid-right (`UDim2.new(1, -10, 0.48, 0)` desktop / `UDim2.new(1, -6, 0.48, 0)` compact), flipping `▶` ↔ `◀`.
     - Smoothly slides both `RightResourceBars` (`CoinsPill`, `FarmStatsPill`) and `BottomRightIcons` (`Ranks`, `Bag`, `My Pigs`, `Friends`) off-screen right (`+260` and `+380`) and back in.
   - Guarded compact viewport detection (`vp.Y >= 100 and vp.Y < 560`) so uninitialized `(0, 0)` / `(1, 1)` startup frames don't trigger compact mobile offsets on desktop.

---

## 2. Modified Studio Instances & Repository Files

- **Roblox Studio Scripts**:
  - `StarterPlayer.StarterPlayerScripts.UI.GameHUD`
  - `StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI`
- **Documentation**:
  - `docs/HANDOFF_HUD_COLLAPSIBLE_AND_SETTINGS_2026-12-07.md` (NEW)

---

## 3. QA & Playtest Verification

- **Studio Playtest**:
  - Verified expanded state (`HUD_Expanded_Fixed`): `LeftIconMenu` (2×3) and `CodesAndMailRow` (1×2) stack cleanly without overlap, `LeftCollapseBtn` (`◀`) sits beside the left menu, `RightCollapseBtn` (`▶`) sits at mid-right, and `SettingsButton` sits cleanly at bottom-left.
  - Verified interactive mouse clicks via `user_mouse_input` + `screen_capture`:
    - `HUD_Left_Collapsed`: both `LeftIconMenu` and `CodesAndMailRow` slide off-screen left; `LeftCollapseBtn` moves to left edge (`▶`); bottom-left `SettingsButton` remains accessible.
    - `HUD_Both_Collapsed`: both `RightResourceBars` and `BottomRightIcons` slide off-screen right; `RightCollapseBtn` flips to `◀`.
    - `HUD_Settings_Open`: clicking bottom-left `SettingsButton` opens `ตั้งค่าเกม` modal and hides HUD panels and collapse tabs cleanly.
  - Console check (`get_console_output`): `0` script errors or warnings.

---

## 4. Pending / Next Steps

- Publish updated place (`v354`) to live beta when ready.
