# Hand-off Log — Permanent Fox-Fire Pregnancy, Cooldown & Growth Reduction (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `762` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 console errors.

## 2. Summary of Changes
Previously, `FoxFireBlessed` only reduced remaining pregnancy/growth time once at the moment `TriggerFoxFire` hit a pig. Pigs that already had `FoxFireBlessed == true` did not receive `-20%` pregnancy duration, breeding cooldown, or growth time afterward.

- **`ServerScriptService.Pigs.PigBreedingService`**:
  - `Breeding.Begin`: When `mother.FoxFireBlessed == true`, reduces `Duration` and `Remaining` by `20%` (`* 0.80`).
  - `grant`: When `parent.FoxFireBlessed == true`, reduces `BreedingCooldownRemaining` by `20%` (`* 0.80`).
- **`ServerScriptService.Pigs.PigProgression`**:
  - `Progression.Rate`: When `data.FoxFireBlessed == true`, multiplies growth rate by `1.25` (`-20%` total growth time to Adult).

## 3. Modified Studio Instances
- `ServerScriptService.Pigs.PigBreedingService` (`ModuleScript`)
- `ServerScriptService.Pigs.PigProgression` (`ModuleScript`)
