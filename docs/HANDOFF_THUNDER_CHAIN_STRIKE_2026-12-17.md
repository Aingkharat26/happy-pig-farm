# Hand-off Log — SC001 Divine Thunderstrike 1% Chain Strike & Repeatable +15% Weight (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `768` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 console errors (`Chain Strike test: true DivineThunderstrike (Force=true, Proc=true) -> DarkReconCH`).

## 2. Summary of Changes
- **`ServerScriptService.Services.FarmUpgradeAndFactoryService` (`TriggerDivineThunderstrike`)**:
  - Updated `THUNDER_PROC_CHANCE` from `0.02` to `0.01` (**1%**).
  - Implemented **Chain Strike**: hits **1 primary pig + up to 2 chained pigs** (up to **3 pigs** total per proc), prioritizing un-struck pigs first and allowing repeat hits on already `GoldenStruck` pigs.
  - **First Hit**: Grants `GoldenStruck` (`+55%` sale/processing value, fixed, non-stacking) + **`+15%` kg** weight boost.
  - **Repeat Hit**: Does **not** stack `+55%` value, and adds **`+15%` kg** weight immediately every time struck (persisted via `GrowthState.FeedWeightBonus`).
- **`StarterPlayer.StarterPlayerScripts.UI.PigCareHUD`**:
  - Added multi-target golden-cyan **Chain Strike** lightning arcs + impact shockwaves/sparks jumping from the primary target to chained targets, and updated `showThunderToast` for `1%` and hit count.
- **`ReplicatedStorage.Shared.Config.Localization` & `PigSkillRegistry`**:
  - Updated `SC001PassiveTag` and `PigSkillRegistry` to reflect `1%` Chain Strike + repeatable `+15% kg`.

## 3. Modified Studio Instances
- `ServerScriptService.Services.FarmUpgradeAndFactoryService` (`ModuleScript`)
- `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD` (`LocalScript`)
- `ReplicatedStorage.Shared.Config.Localization` (`ModuleScript`)
- `ReplicatedStorage.Shared.Config.PigSkillRegistry` (`ModuleScript`)
