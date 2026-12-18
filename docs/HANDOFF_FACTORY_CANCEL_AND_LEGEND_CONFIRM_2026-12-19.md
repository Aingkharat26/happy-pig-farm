# Handoff: Factory Cancel Processing & Legend+ 3-Step Confirmation (2026-12-19)

## Status
- **Roblox Place**: `Raise a Piggy! [BETA]` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Studio Save**: Saved to Roblox TeamCreate
- **Branch**: `DrNeet-DEV`

## Changes
1. **Cancel In-Progress Factory Processing (`ServerScriptService.Services.FarmUpgradeAndFactoryService` + `GameHUD`)**
   - Snapshots each pig's full record (`PigId`, `PigSnapshot`) onto its `FactoryJob` when `"Process"` begins.
   - Added `FarmFactory` `"Cancel"` action: removes the active job before completion, restores the pig record to `PigDataStore`, spawns it back in the player's farm (or moves it to storage if the pen is full), and syncs farm attributes.
   - Added a red `ยกเลิก` / `Cancel` button to each row in the Factory **Active Processing Queue** (`jCard`) in `GameHUD`.
2. **3-Step Confirmation for Legend+ Rarity (`StarterPlayerScripts.UI.GameHUD`)**
   - Added `isHighRarityForFactoryConfirm(rarity)` covering `Legendary`, `Legend`, `Special`, `Secret`, and `Limited`.
   - Expanded `confirmLimitedFactoryProcess` (used by both single-pig `Proc` and batch `Process`) to trigger the 3-step warning modal (`1/3`, `2/3`, `3/3`) for any pig of Legend rarity or higher.
