# Hand-off Log — Batch 2 Uncommon Tier Pigs (`U006`–`U009`)

- **Date**: 2026-12-13
- **Place / Universe**: `[BETA TEST] HAPPY PIG FARM` | `PlaceId = 117448148254928` | `UniverseId = 10780225925` | `creator.userId = 124810140`
- **Studio Save Version**: `585` (`TeamCreate` — Saved to Roblox)
- **Branch**: `DrNeet-DEV`
- **Status**: ✅ Uploaded to Roblox Open Cloud (Approved/Active), assembled in `ServerStorage.AssetTemplates.Pigs.Uncommon`, wired into Studio scripts, playtested with `0` game script errors, Edit workspace cleaned, and saved via `save_place`.

---

## 1. New Uncommon Tier Breeds & Roblox Asset IDs

| BreedId | Species | Display Name (EN / TH) | Rarity | Price | Model Asset ID | ColorMap | NormalMap | RoughnessMap | MetalnessMap |
|---|---|---|---|---:|---|---|---|---|---|
| `U006` | `CloverMeadowPig` | Clover Meadow Pig / หมูทุ่งโคลเวอร์ | Uncommon | 500 | `128128057269152` | `rbxassetid://121520526788856` | `rbxassetid://108794574829320` | `rbxassetid://113483607281234` | `rbxassetid://105902014433622` |
| `U007` | `ButtercupPig` | Buttercup Pig / หมูเนยสด | Uncommon | 500 | `136409538564817` | `rbxassetid://127598795602074` | `rbxassetid://106180525091830` | `rbxassetid://89618367346972` | `rbxassetid://105902014433622` |
| `U008` | `PebbleGrayPig` | Pebble Gray Pig / หมูหินกรวด | Uncommon | 550 | `115013160147155` | `rbxassetid://101030160357116` | `rbxassetid://123893299040696` | `rbxassetid://96787992027546` | `rbxassetid://105902014433622` |
| `U009` | `CinnamonToastPig` | Cinnamon Toast Pig / หมูขนมปังอบเชย | Uncommon | 550 | `120373305243719` | `rbxassetid://139828709688478` | `rbxassetid://81459930533923` | `rbxassetid://118143683196233` | `rbxassetid://105902014433622` |

---

## 2. Studio Template Parity & Script Wiring

- **Template Paths**: `ServerStorage.AssetTemplates.Pigs.Uncommon.U006` .. `U009`
- **Parity Metrics (all 4 pigs)**:
  - Uniform `Scale = 3.05` (`2.2981 × 3.9845` studs base width × length; `U006` height `3.2007`, `U007` `3.0500`, `U008` `3.1444`, `U009` `3.0500`)
  - `MinY = 0.0000`, `RootBoneWorldY = 0.0000`, `GroundOffsetFromMesh = Vector3.new(0, 0, 0)`, `24` Bones
  - `mesh.TextureID = sa.ColorMap`, `mesh:SetAttribute("PortraitUseTextureID", true)`
  - `RootPart`, `<Species>_MeshMotor6D`, `AnimationController -> Animator`, `AnimSaves` (`01_Idle` `Loop=true`, `02_Walk` `Loop=true`, `06_HappyJump` `Loop=false`)
- **Studio Scripts Updated**:
  1. `ReplicatedStorage.Shared.Config.PigBreedRegistry` — added `U006`..`U009` to `rows`, `modelRefs`, and `animProfiles = "StandardPigLegacy"` (`IsObtainable = true`, `BreedingEnabled = true`).
  2. `ReplicatedStorage.Shared.Config.PigEconomyConfig` — added `U006=500, U007=500, U008=550, U009=550` to `PigPrices`.
  3. `ServerScriptService.Pigs.PigBreedingService` — dynamically populates `TIER_POOLS.Uncommon` from `PigBreedRegistry.OrderedIds` (no manual hardcoding required).

---

## 3. Playtest & Verification

- **Playtest**:
  - Spawned `U006`..`U009` on `CircularStonePlaza` (`groundY = 3.456`) with `01_Idle` looping.
  - Verified `RS.Shared.PigPreviews` auto-published `U006`..`U009` (`preview=true` for all 4).
  - Verified `RS.Remotes.AdminPanelAction:InvokeServer("GivePig", lp.UserId, id, 1)` returned `true` for all 4 breeds.
  - Console check: `0` game script errors.
- **Cleanup & Save**: Stopped Play Mode, removed temporary `_Batch2Showcase` folder from Edit `Workspace`, and saved place via `save_place` (version `585`).

---

## 4. Next Steps

- Proceed to **Batch 3: Rare Tier (`R005`–`R008`)** in Blender (`tools/pig_pipeline/`) and Roblox Studio Phase B integration.
