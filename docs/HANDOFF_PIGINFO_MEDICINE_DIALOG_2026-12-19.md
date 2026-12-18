# Handoff: PigInfo Medicine Picker Dialog (2026-12-19)

## Status
- **Roblox Place**: `Raise a Piggy! [BETA]` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Studio Save**: Saved to Roblox TeamCreate
- **Branch**: `DrNeet-DEV`

## Changes
- **`StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`**
  - Clicking the **Medicine** button in `PigInformation` now opens the potion/medicine selector modal (`openGrowthDialog("Medicine")`) instead of immediately consuming an item.
  - Upgraded `gRowsWrap` to a `ScrollingFrame` (`AutomaticCanvasSize = Y`) so all medicine items scroll cleanly.
  - Lists each medicine item (`I002` Medicine & Antidote, `I033` Vitality Tonic, `I029–I032` Recovery Potions, `I026–I028` Labor Potions) with its owned quantity `(xN)` and clear per-pig eligibility status:
    - `I002`: Usable when `IsSick`/`IsPoisoned` or `Health < 100` (otherwise shows `"ใช้ไม่ได้: สุขภาพเต็ม 100% แล้ว"` / `"Cannot use: Health is already 100%"`).
    - `I033`: Usable when resting from an expedition (`ExpRestUntil > now`).
    - `I029–I032`: Usable when `BreedingCooldown > 0` (respecting 1x Lv.1–3 limit).
    - `I026–I028`: Usable when `IsPregnant`.
  - Routes each item's `Use` button to the appropriate remote (`Cure`, `PigInspect "Medicine"`, `ExpeditionAction "UseItem"`, `RecoveryPotion`, `LaborPotion`).
