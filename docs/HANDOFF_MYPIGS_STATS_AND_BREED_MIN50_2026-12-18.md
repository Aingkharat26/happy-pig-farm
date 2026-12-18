# Handoff: My Pigs Full Status Display & Breeding Minimum 50 (2026-12-18)

## Status
- **Roblox Place**: `Raise a Piggy! [BETA]` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Studio Save**: Saved to Roblox TeamCreate
- **Branch**: `DrNeet-DEV`

## Changes
1. **My Pigs / Storage / Bag Pig Picker Status Line (`game.StarterPlayer.StarterPlayerScripts.UI.GameHUD`)**
   - Updated the status summary line in the **My Pigs** (`ในฟาร์ม`), **Storage** (`คลังเก็บหมู`), and **Bag item target picker** panels to display all 6 stats including **Happiness** (`สุข %d%%` / `Happy %d%%`) and **Health** (`สุขภาพ %d%%` / `Health %d%%`):
     - TH: `อิ่ม %d%%  น้ำ %d%%  สะอาด %d%%  สุข %d%%  สุขภาพ %d%%  โต %d%%`
     - EN: `Food %d%%  Water %d%%  Clean %d%%  Happy %d%%  Health %d%%  Grow %d%%`
   - Adjusted `fitText(statsLine, 10, 15)` on the My Pigs and Storage cards so the fuller status line fits cleanly without clipping.
2. **Breeding Minimum Thresholds Reduced to 50 (`game.ReplicatedStorage.Shared.Config.PigBreedingConfig` & `PigInspectController`)**
   - Lowered `PigBreedingConfig.Minimum` from `{Health=80, Hunger=60, Thirst=60, Cleanliness=60, Happiness=50}` to `{Health=50, Hunger=50, Thirst=50, Cleanliness=50, Happiness=50}` so any pig meeting `>= 50` across all care stats is eligible to breed.
   - Updated `BREED_MINIMUM_FALLBACK` in `game.StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController` to match `{ Health = 50, Hunger = 50, Thirst = 50, Cleanliness = 50, Happiness = 50 }`.

## QA / Verification
- Verified in Roblox Studio Playtest (`Client` view): `PigBreedingConfig.Minimum` evaluates to `(50, 50, 50, 50, 50)` and `GameHUD` compiles and runs without errors.
