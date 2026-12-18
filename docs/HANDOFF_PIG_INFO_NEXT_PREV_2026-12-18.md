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
  - Added `stepPig(delta)` with `pendingModel` tracking and `ForceSwitch = true` so rapid `<` / `>` clicks cycle cleanly through pigs while preserving the active tab (`{ AllowRemote = true, Tab = tab, ForceSwitch = true }`).
  - Enabled `screen.Enabled = true` before `resize()` and scheduled a deferred `updateScale()` (`portraitHandle:Reframe()`) after `screen.Enabled = true` so the 3D `ViewportFrame` pig portrait always mounts and frames properly on open and switch.
- **Studio Script**: `game.ServerScriptService.Services.PigService`
  - Removed `Config.InspectCooldown` rejection on read-only `Inspect` queries so switching pigs via `<` / `>` immediately after opening never returns `nil`.

## QA / Verification
- Verified in Roblox Studio Playtest (`Client` view): rapid switching between pigs updates header/stats/tab and renders the 3D pig portrait cleanly.
