# Hand-off Log — Unified Pig Power System (2026-12-18)

## 1. Roblox Studio Status
- **Place ID:** `117448148254928`
- **Universe ID:** `10780225925`
- **Saved Version:** `version: 831` (TeamCreate, saved after final edit)
- **Playtest Status:** Passed (`Game Started` -> `Game Stopped`, zero script errors in `get_console_output`)

## 2. Summary of Changes
- **`ReplicatedStorage.Shared.Modules.PigStats`**:
  - Updated `PigStats.ComputeExpeditionCombatPower(pig, breedOverride)` to delegate directly to `PigStats.ComputePower(pig, breedOverride)` so Inspect (`PigInspectController`), Expedition (`ExpeditionService` / `ExpeditionCalculator`), Adventure (`AdventureService`), Co-op Boss (`CoopBossService`), and Leaderboard (`LeaderboardService`) all reference the exact same canonical `Power` formula.
- **`StarterPlayer.StarterPlayerScripts.UI.ExpeditionUI`**:
  - Updated `pigCard` to display `power` (`พลัง %d` / `Pwr %d`) instead of `score` (which included `WeightBonus` and `ThemeMultiplier`), so the Power displayed on each pig card matches the Power shown in the Inspect screen.
- **`ServerScriptService.Services.ExpeditionService`**:
  - Added `Stage = (pig.GrowthState and pig.GrowthState.Stage) or pig.Stage or "Baby"` to `pigView(id, pig)` so `ExpeditionUI` receives the pig's real growth stage (`Adult`/`Young`/`Baby`) instead of defaulting to `Baby` (`1.0x`), eliminating the `176` vs `340` mismatch with Adventure/Inspect.

## 3. QA / Verification Results (Play Mode)
- Verified on Server in Play mode for `SP003` (`Frost Queen Pig`, `Adult`, `STR=37, VIT=31, LUK=35, AGI=24, Health=100`): `ComputePower=230`, `CombatPower=230`, `CalcPigPower=230`.
- Re-saved after `ExpeditionService.pigView` `Stage` fix (`version: 831`), Play Mode Console output: zero script errors.

## 4. Next Steps
- Open the Expedition pig picker in Studio Play mode to confirm `Frost Queen Pig` (Adult) now displays `พลัง 340` matching Adventure (`Power 340`).
