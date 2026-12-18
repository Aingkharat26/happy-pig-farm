# Handoff: Factory 3D Portrait Fallback & Pregnant Badge (2026-12-19)

## Status
- **Roblox Place**: `Raise a Piggy! [BETA]` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Studio Save**: Saved to Roblox TeamCreate
- **Branch**: `DrNeet-DEV`

## Changes
1. **Server (`ServerScriptService.Services.FarmUpgradeAndFactoryService`)**
   - In `FarmFactory` `"List"`, added `IsPregnant` to each adult pig entry by checking `PigDataStore.Pregnancies(player)` (`pregRow.MotherId == id and pregRow.Status == "Pregnant"`).
2. **Client (`src/Client/UI/GameHUD.client.lua` & `StarterPlayerScripts.UI.GameHUD`)**
   - **3D Portrait Fallback:** If `modelsById[pig.Id]` is missing (e.g. streamed out) or lacks `PrimaryPart`, falls back to `ReplicatedStorage.Assets.BreedModels[pig.BreedId]` or any tagged pig model with matching `BreedId` before falling back to the 2D pig sticker icon.
   - **Pregnant Indicator:** When `pig.IsPregnant == true` (or `worldModel:GetAttribute("IsPregnant") == true`), appends `[ตั้งท้องอยู่]` / `[Pregnant]` to the pig title and highlights the rarity/weight line in pink with `• กำลังตั้งท้อง` / `• Pregnant`.
