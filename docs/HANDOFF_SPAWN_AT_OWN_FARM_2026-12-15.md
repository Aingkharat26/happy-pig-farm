# Hand-off — Spawn at Own Farm (`PlayerService`) — 2026-12-15

## 1. Status & Scope
- **Place / Universe**: `[BETA TEST] Raise a Piggy!` (`PlaceId: 117448148254928`, `UniverseId: 10780225925`)
- **TeamCreate Save**: **Version `691`** (`Saved to Roblox.`)
- **Goal**: Spawn each player directly at the entrance of their own assigned farm (`Farm <id>.PlayerSpawn`) on initial join and respawn, instead of spawning in `CommunityPlaza.PlazaSpawn`.

## 2. Changes
- **`ServerScriptService.Services.PlayerService`** (Line `297`):
  - Changed `player.RespawnLocation = FarmService.GetCentralSpawn()` to `player.RespawnLocation = farmSpawn` (the `Farm <id>.PlayerSpawn` `SpawnLocation` returned and enabled by `FarmService.Create(player)`).
  - Kept `FarmService.GetCentralSpawn()` for `AdminSpectator` slots (7/8 when all 6 farm plots are occupied).

## 3. Verification
- **Playtest**: Verified `DarkReconCH` (`FarmId = 1`) spawned at `Workspace.World.FarmPlots.Farm 1.PlayerSpawn` (`HRP = (-65.35, 13.68, -65.98)`, `DistToSpawn = 2.80` studs) with `0` Lua errors.
