# Hand-off Log — Reset Tutorial Status for OwnedPigs_v2 (2026-12-18)

## 1. Roblox Studio Status
- **Place ID:** `117448148254928`
- **Universe ID:** `10780225925`
- **Saved Version:** `version: 838` (TeamCreate, saved after final edit)
- **Playtest Status:** Passed (`Game Started` -> `Game Stopped`, zero script errors in `get_console_output`)

## 2. Summary of Changes
- **`ServerScriptService.Services.TutorialManager`**:
  - Switched `tutorialStatusStore` from hardcoded `"HappyPigFarm_TutorialStatus_v1"` to `"HappyPigFarm_TutorialStatus_v2"` when `LaunchResetConfig.ResetEnabled` is `true`, so players resetting into `OwnedPigs_v2` get the Beginner Tutorial again.
  - Added a one-time `econ.TutorialV2Fixed` check in `"GetState"`: if a player already entered `OwnedPigs_v2` earlier (when `TutorialManager` still read `v1` and marked `TutorialCompleted = true`), and `HappyPigFarm_TutorialStatus_v2` has no completion record for them, it resets `TutorialCompleted = false` and `TutorialStep = 0` once so the tutorial starts cleanly.

## 3. Next Steps
- **Publish to Roblox** (`File -> Publish to Roblox`) so live servers receive `version: 838`, then rejoin to see the Farmer Ben Beginner Tutorial start from Step 0.
