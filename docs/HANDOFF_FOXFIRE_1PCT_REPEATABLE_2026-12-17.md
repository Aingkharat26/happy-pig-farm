# Hand-off Log — Fox-Fire 1% Chance & Repeatable Growth/Pregnancy Reduction (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `766` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 console errors.

## 2. Summary of Changes
- **`ServerScriptService.Services.FarmUpgradeAndFactoryService` (`TriggerFoxFire`)**:
  - Updated `FOXFIRE_PROC_CHANCE` from `0.02` to `0.01` (**1%**).
  - Updated target selection so pigs that already have `FoxFireBlessed` can still be targeted (prioritizing un-blessed pigs first, then pregnant/growing blessed pigs, then other active farm pigs) instead of blocking with `AllAlreadyFoxFireBlessed`.
  - Value bonus (`FoxFireBlessed` / `FoxFireBonusPct`) **does not stack** on repeat hits, while the instant `-20%` remaining pregnancy time and `-20%` remaining growth time apply on every hit.
- **`StarterPlayer.StarterPlayerScripts.UI.PigCareHUD` & `ReplicatedStorage.Shared.Config.Localization`**:
  - Updated Fox-Fire fail toast and `SC002PassiveTag` descriptions from `2%` to `1%`.

## 3. Modified Studio Instances
- `ServerScriptService.Services.FarmUpgradeAndFactoryService` (`ModuleScript`)
- `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD` (`LocalScript`)
- `ReplicatedStorage.Shared.Config.Localization` (`ModuleScript`)
