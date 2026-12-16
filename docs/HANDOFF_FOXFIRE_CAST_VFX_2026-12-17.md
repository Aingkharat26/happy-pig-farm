# Hand-off Log — Secret Skill Always Plays Cast Animation & VFX Before 2% Roll (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `761` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 console errors.

## 2. Summary of Changes
- **`ServerScriptService.Services.FarmUpgradeAndFactoryService` (`TriggerFoxFire`)**:
  - Now always selects an Adult `SC002` caster and sets `FoxFireCastAt` before rolling the `2%` Jackpot (`FOXFIRE_PROC_CHANCE`).
  - Even when `proc == false`, fires `FoxFireCast` with `Proc = false` and `Targets = {}` (matching `TriggerDivineThunderstrike` behavior) so players always see the pig casting its skill.
  - When `proc == true`, applies `FoxFireSpeedUntil`, picks up to 3 un-blessed targets, applies `FoxFireBlessed`, and fires `FoxFireCast` with `Proc = true` and `Targets`.
- **`StarterPlayer.StarterPlayerScripts.UI.PigCareHUD` (`playFoxFireCastVFX`)**:
  - When `Proc == false` (`#targets == 0`), plays the bell + flame SFX and spawns 3 Ruby-Gold Fox-Fire orbs swirling around the caster before fading out cleanly (without homing missiles, impact pillars, or the jackpot toast).
  - When `Proc == true`, runs the full homing missile + impact pillar + toast flow.

## 3. Modified Studio Instances
- `ServerScriptService.Services.FarmUpgradeAndFactoryService` (`ModuleScript`)
- `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD` (`LocalScript`)
