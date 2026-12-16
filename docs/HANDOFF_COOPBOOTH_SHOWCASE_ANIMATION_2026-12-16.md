# Hand-off Log — Co-op Breeding Showcase Booth 3D Model, Animations & VFX Fix

- **Date**: 2026-12-16
- **Project**: Happy Pig Farm (`Place ID: 117448148254928`, `Universe ID: 10780225925`)
- **Studio Status**: Saved to Roblox TeamCreate (`version: 754`), Play mode verified with zero console errors.
- **Replication-Safe Fix**:
  - `CoopBoothService.buildDisplay`: forces `src.Archivable = true` during cloning, guards vertical `LookVector`, and logs any error instead of silent `pcall`.
  - `PigAnimationController`: uses `PigAnimationScheduler` (`schedule("CoopBoothDisplay", ...)`) so binding retries every `0.2s` until `DisplayPig` and its child custom 3D skin (`SC002`, `SC001`, `SP001`, etc.) finish replicating to the Client, and triggers Showcase Idle animations right away (`idleTimer = 1.2s`).

---

## 1. Root Cause Found
- `ServerScriptService.Services.CoopBoothService` (`buildDisplay`) cloned the active pig model onto `PigSpot`, but:
  1. Wiped all attributes (`BreedId`, `GrowthStage`, `Stage`, `SkinId`, `RigScale`, etc.),
  2. Destroyed all `ParticleEmitter` VFX,
  3. Anchored every `BasePart` (blocking `Motor6D` animation), and
  4. Removed all tags without binding `ImportedPigSkin` on the client.
- For custom 3D skin pigs (such as `SC002` Nine-Tail Fox Pig, `SC001` Astral Thunder Pig, `SP001`, `SP002`, `LM003`), the server model is an invisible placeholder rig until `ImportedPigSkin.Bind` runs on the client — leaving the booth visually empty!

## 2. Fixes Applied
1. **`ServerScriptService.Services.CoopBoothService` (`buildDisplay`)**:
   - Preserves visual/skin attributes (`BreedId`, `Species`, `Rarity`, `Stage`, `GrowthStage`, `IsMature`, `PigId`, `Gender`, `SkinId`, `BodyScale`, `RigScale`, `GoldenStruck`, `FoxFireBlessed`, `OwnerUserId`) and sets `IsBoothShowcase = true`, `PigState = "Idle"`, `MoveSpeed = 0`.
   - Keeps `ParticleEmitter` VFX intact.
   - Anchors **only** `PrimaryPart` so `Motor6D` joints and custom 3D skins animate freely.
2. **`StarterPlayer.StarterPlayerScripts.Controllers.PigAnimationController`**:
   - Added `attachBoothDisplay` and `stepBoothDisplays(camera, now, dt)` bound to `CollectionService` tag `"CoopBoothDisplay"`.
   - Binds `ImportedPigSkin.Bind(model)` + `ImportedSkin.Step(..., 3)` (full LOD 3 showcase animations & VFX!) plus procedural breathing/head/tail/ear animation for standard rigs.
3. **`StarterPlayer.StarterPlayerScripts.UI.CoopBoothUI`**:
   - Removed the old stiff `PivotTo` yaw wobble loop on `"CoopBoothDisplay"` so `PigAnimationController` drives smooth animations cleanly.
