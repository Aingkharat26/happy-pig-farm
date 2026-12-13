# Hand-off Log — Batch 1 Common Tier Pigs (`P026`–`P029`)

- **Date**: 2026-12-13
- **Place / Universe**: `[BETA TEST] HAPPY PIG FARM` | `PlaceId = 117448148254928` | `UniverseId = 10780225925` | `creator.userId = 124810140`
- **Branch**: `DrNeet-DEV`
- **Status**: ✅ Uploaded to Roblox Open Cloud (Approved/Active), assembled in `ServerStorage.AssetTemplates.Pigs.Common`, wired into Studio scripts, playtested with `0` game script errors, Edit workspace cleaned, and saved via `save_place`.

---

## 1. New Common Tier Breeds & Roblox Asset IDs

| BreedId | Species | Display Name (EN / TH) | Rarity | Price | Model Asset ID | ColorMap | NormalMap | RoughnessMap | MetalnessMap |
|---|---|---|---|---:|---|---|---|---|---|
| `P026` | `BlueMistPig` | Blue Mist Pig / หมูหมอกสีฟ้า | Common | 250 | `84855902891632` | `rbxassetid://135327526889453` | `rbxassetid://123785971042480` | `rbxassetid://134098351664605` | `rbxassetid://105902014433622` |
| `P027` | `HoneyCreamPig` | Honey Cream Pig / หมูครีมน้ำผึ้ง | Common | 250 | `81718852584690` | `rbxassetid://129051634915547` | `rbxassetid://123785971042480` | `rbxassetid://118753726921391` | `rbxassetid://105902014433622` |
| `P028` | `CocoaSpotPig` | Cocoa Spot Pig / หมูโกโก้ลายจุด | Common | 300 | `133529196375411` | `rbxassetid://135166186828635` | `rbxassetid://123785971042480` | `rbxassetid://101354932078471` | `rbxassetid://105902014433622` |
| `P029` | `ApricotStripePig` | Apricot Stripe Pig / หมูแอปริคอตลายทาง | Common | 300 | `97161655157435` | `rbxassetid://107036370071482` | `rbxassetid://123785971042480` | `rbxassetid://74853824146902` | `rbxassetid://105902014433622` |

---

## 2. Studio Template Parity & Script Wiring

- **Template Paths**: `ServerStorage.AssetTemplates.Pigs.Common.P026` .. `P029`
- **Parity Metrics (all 4 pigs)**:
  - Uniform `Scale = 3.05` (`MeshPart.Size = 2.2981 × 3.0500 × 3.9845` studs, 1:1 with `P003`)
  - `MinY = 0.0000`, `GroundOffsetFromMesh = Vector3.new(0, 0, 0)`, `24` Bones
  - `mesh.TextureID = sa.ColorMap`, `mesh:SetAttribute("PortraitUseTextureID", true)`
  - `RootPart`, `<Species>_MeshMotor6D`, `AnimationController -> Animator`, `AnimSaves` (`01_Idle` `Loop=true`, `02_Walk` `Loop=true`, `06_HappyJump` `Loop=false`)
- **Studio Scripts Updated**:
  1. `ReplicatedStorage.Shared.Config.PigBreedRegistry` — added `P026`..`P029` to `rows`, `modelRefs`, and `animProfiles = "StandardPigLegacy"` (`IsObtainable = true`, `BreedingEnabled = true`).
  2. `ReplicatedStorage.Shared.Config.PigEconomyConfig` — added `P026=250, P027=250, P028=300, P029=300` to `PigPrices`.
  3. `ServerScriptService.Pigs.PigBreedingService` — dynamically populates `TIER_POOLS.Common` from `PigBreedRegistry.OrderedIds` (no manual hardcoding required).

---

## 3. Playtest & Visual Verification

- **Playtest**:
  - Spawned `P026`..`P029` on `CircularStonePlaza` (`groundY = 3.456`).
  - Verified `RS.Remotes.AdminPanelAction:InvokeServer("GivePig", lp.UserId, id, 1)` returned `true` for all 4 breeds.
  - Verified `RS.Shared.PigPreviews` auto-published `P026`..`P029`.
  - Console check: `0` game script errors.
- **Visual Verification**: Captured `screen_capture` (`Batch1_CommonPigs_Showcase`) confirming true-color 2K PBR coats, grounded hooves, and clean proportions across all 4 breeds.
- **Cleanup & Save**: Stopped Play Mode, removed temporary showcase folder from Edit `Workspace`, and saved place via `save_place`.
