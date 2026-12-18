# Handoff: Pig Information Previous / Next Pig Navigation Buttons (2026-12-18)

## Status
- **Roblox Place**: `Raise a Piggy! [BETA]` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Studio Save**: Saved to Roblox TeamCreate (latest save after Playtest verification)
- **Branch**: `DrNeet-DEV`

## Changes
- **Studio Script**: `game.StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`
  - Added glossy circular navigation buttons `PrevPigBtn` (`<`) and `NextPigBtn` (`>`) on the left and right edges of `PigInformation.Journal` (`AnchorPoint = (0.5, 0.5)`, `Position = (0, -6, 0.5, 16)` and `(1, 6, 0.5, 16)`, `Size = 44x44`, `ZIndex = 30`), styled with `styleGlossyButton` to match the warm amber/wood theme without overlapping inner content.
  - Added `getFarmPigs()` to collect all pigs in the player's current farm (`OwnerUserId == player.UserId`, `FarmId == player:GetAttribute("FarmId")`) sorted deterministically by `BirthTimestamp` then `PigId`.
  - Added `updatePigNavButtons()` (called in `open()`) so the buttons appear whenever the player has 2 or more pigs in the farm and hide otherwise.
  - Added `stepPig(delta)` to cycle forward/backward through the farm's pigs (wrapping around) while preserving the active tab (`{ AllowRemote = true, Tab = tab }`), guarded against `opening`/`closing` and open sub-dialogs (`RenameDialog`, `SaleDialog`, `BreedDialog`, `RerollDialog`, `GrowthDialog`).

## QA / Verification
- Verified in Roblox Studio Playtest (`Client` view) with 6 farm pigs: `PigInformation` displays `PrevPigBtn` (`<`) and `NextPigBtn` (`>`) cleanly at the left and right edges of the journal frame.
