# Hand-off Log — Pig Model Watchdog & Auto-Respawn Fix (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `779` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 script errors.

## 2. Summary of Changes
Previously, if a pig model in the farm was destroyed, fell below `FallenPartsDestroyHeight`, or failed its initial `Placement.Resolve` check at its spawn marker, `PigService` kept the stale `active[id]` entry (or never retried), leaving the pig missing until the player rejoined.

- **`ServerScriptService.Services.PigService`**:
  1. **Added 3-second Pig Watchdog in `Heartbeat`**:
     - Cleans up any `active[id]` / `owned[player][id]` entry whose `Brain.Model` or `Brain.Root` is missing or unparented (`Parent == nil`).
     - Scans `Store.List(player)` for any active farm pig (`not InStorage and not ExpeditionId and DataVersion == SchemaVersion`) missing from `active` and automatically respawns it via `PigService.SpawnOwnedPig`.
  2. **Spawn Fallback in `spawn()`**:
     - If `Placement.Resolve` fails at the `PigSpawnXX` marker, falls back to `bedding.Position + Vector3.new(0, bedding.Size.Y / 2 + 1, 0)` so pigs never fail to spawn due to marker raycast misses.
  3. **Heartbeat Loop Safety**:
     - Guarded both `for _, pig in active do` loops in `Heartbeat` against nil/unparented `Brain.Model` / `Brain.Root` so one broken model never interrupts AI/growth updates for other pigs.

## 3. Modified Studio Instances
- `ServerScriptService.Services.PigService` (`ModuleScript`)
