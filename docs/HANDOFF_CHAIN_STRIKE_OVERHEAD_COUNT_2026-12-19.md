# Handoff: Display Chain Strike Hit Count Overhead on Pigs (2026-12-19)

## Status
- **Roblox Place**: `Raise a Piggy! [BETA]` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Studio Save**: Saved to Roblox TeamCreate
- **Branch**: `DrNeet-DEV`

## Changes
- **`src/Server/Data/PigDataStore.lua`** (synced to `ServerScriptService.Data.PigDataStore`)
  - Persisted `ChainStrikeCount` on each pig record.
- **`ServerScriptService.Services.PigService`**
  - Published `ChainStrikeCount` attribute onto spawned pig models.
- **`ServerScriptService.Services.FarmUpgradeAndFactoryService`**
  - Incremented `target.ChainStrikeCount` and synced `ChainStrikeCount` attribute on `targetModel` whenever `Chain Strike` hits.
- **`StarterPlayer.StarterPlayerScripts.UI.PigCareHUD`**
  - Updated `PigGoldenStruckBadge` overhead `BillboardGui` to display `⚡ +55% • 🌩️×N` (widening the badge to `3.6 × 0.78` studs) whenever `ChainStrikeCount > 0`.
