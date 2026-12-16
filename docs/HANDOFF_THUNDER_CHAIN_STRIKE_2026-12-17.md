# Hand-off Log — SC001 Divine Thunderstrike (2% Primary Gate -> 1% Chain Strike +15% kg) (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `770` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 console errors.

## 2. Summary of Changes
- **`ServerScriptService.Services.FarmUpgradeAndFactoryService` (`TriggerDivineThunderstrike`)**:
  - **Step 1 — Divine Thunderstrike (`THUNDER_PROC_CHANCE = 0.02`, 2%)**: Always rolls 2% first. If it misses, Chain Strike cannot trigger.
  - **Step 2 — Chain Strike (`THUNDER_CHAIN_CHANCE = 0.01`, 1%)**: Only rolls when Divine Thunderstrike (2%) succeeds:
    - Grants `GoldenStruck` (`+55%` sale/processing value, fixed, non-stacking) to un-struck targets.
    - If Chain Strike (1%) succeeds, chains to up to **3 pigs** total (primary + 2 chained) and adds **`+15%` kg** weight immediately to every struck pig (repeatable, persisted via `FeedWeightBonus`, without stacking `+55%` value).
- **`StarterPlayer.StarterPlayerScripts.UI.PigCareHUD`, `Localization`, `PigSkillRegistry`**:
  - Updated toast messages, `SC001PassiveTag`, and `PigSkillRegistry` to reflect the 2% Primary -> 1% Chain Strike flow.

## 3. Modified Studio Instances
- `ServerScriptService.Services.FarmUpgradeAndFactoryService` (`ModuleScript`)
- `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD` (`LocalScript`)
- `ReplicatedStorage.Shared.Config.Localization` (`ModuleScript`)
- `ReplicatedStorage.Shared.Config.PigSkillRegistry` (`ModuleScript`)
