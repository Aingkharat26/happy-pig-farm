# Hand-off Log — Auto Feed Priority Dropdown (2026-12-17)

## 1. Roblox Studio Status
- **Place ID:** `117448148254928`
- **Universe ID:** `10780225925`
- **Saved Version:** `version: 788` (TeamCreate, saved after final edit)
- **Playtest Status:** Passed (`Game Started` -> `Game Stopped`, zero script errors in `get_console_output`)

## 2. Summary of Changes
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD` (Settings -> Gameplay -> `อาหารที่ให้ก่อน (Auto)` / `Auto Feed Priority`)**:
  - Replaced `<` / `>` arrow buttons with a **Dropdown button** (`FoodDropdownBtn`) showing `<FoodName>  ▼ / ▲`.
  - Clicking the dropdown toggles `FoodDropdownList` (`LayoutOrder = 27`, directly below `foodRow` in `modalBody`) listing all foods in `PigCareConfig.FoodOrder`.
  - Highlighted the active selection with `C.Green` and `✓`, saved immediately via `applyVisualAndGameplaySettings()`, and auto-collapsed on selection.

## 3. Next Steps
- Open Settings -> Gameplay in Studio Play mode and verify opening/closing the `อาหารที่ให้ก่อน (Auto)` dropdown list.
