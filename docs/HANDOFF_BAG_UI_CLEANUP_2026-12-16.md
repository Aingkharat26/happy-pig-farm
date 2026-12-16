# Hand-off: Remove Bottom InspectorCard from Backpack UI

- **Date:** 2026-12-16
- **Roblox Place:** `[BETA TEST] Raise a Piggy!` (`PlaceId: 117448148254928`, `UniverseId: 10780225925`)
- **Git Branch:** `DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)

## Summary of Changes
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD`** (`openInventory`):
  - Removed the bottom `InspectorCard` detail/action panel from the Backpack (`กระเป๋าของฉัน`) modal as requested.
  - Expanded `ItemGrid` height (`math.clamp(bodyH - 134, 240, 560)`) so the item grid fills the modal cleanly without leaving empty space at the bottom.
  - Players continue to use items directly via the tap-to-use (`ใช้`) button on each item tile.

## Verification
- Verified in Roblox Studio Play mode with `0` Lua errors in console output.
- Saved to Roblox TeamCreate.
