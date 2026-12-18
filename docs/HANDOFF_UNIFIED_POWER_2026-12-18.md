# Hand-off Log — Unified Pig Power System (2026-12-18)

## 1. Roblox Studio Status
- **Place ID:** `117448148254928`
- **Universe ID:** `10780225925`
- **Saved Version:** `version: 829` (TeamCreate, saved after final edit)
- **Playtest Status:** Passed (`Game Started` -> `Game Stopped`, zero script errors in `get_console_output`)

## 2. Summary of Changes
- **`ReplicatedStorage.Shared.Modules.PigStats`**:
  - Updated `PigStats.ComputeExpeditionCombatPower(pig, breedOverride)` to delegate directly to `PigStats.ComputePower(pig, breedOverride)` so Inspect (`PigInspectController`), Expedition (`ExpeditionService` / `ExpeditionCalculator`), Adventure (`AdventureService`), Co-op Boss (`CoopBossService`), and Leaderboard (`LeaderboardService`) all reference the exact same canonical `Power` formula.
- **`StarterPlayer.StarterPlayerScripts.UI.ExpeditionUI`**:
  - Updated `pigCard` to display `power` (`พลัง %d` / `Pwr %d`) instead of `score` (which included `WeightBonus` and `ThemeMultiplier`), so the Power displayed on each pig card matches the Power shown in the Inspect screen.

## 3. QA / Verification Results (Play Mode)
Verified on Server in Play mode for `SP003` (`Frost Queen Pig`, `Adult`, `STR=37, VIT=31, LUK=35, AGI=24, Health=100`):
- `ComputePower=230`
- `CombatPower=230`
- `CalcPigPower=230`
- Console output: zero script errors.

## 4. Next Steps
- Open the Expedition pig picker in Studio Play mode to visually confirm each pig card shows the same `พลัง` value as the Inspect screen.
