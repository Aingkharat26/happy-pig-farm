# Hand-off Log — Batch 4 Epic Tier Pigs (`E005`–`E008`)

- **Date**: 2026-12-13
- **Place / Universe**: `[BETA TEST] HAPPY PIG FARM` | `PlaceId = 117448148254928` | `UniverseId = 10780225925` | `creator.userId = 124810140`
- **Studio Save Version**: `596` (`TeamCreate` — Saved to Roblox)
- **Branch**: `DrNeet-DEV`
- **Status**: ✅ Uploaded to Roblox Open Cloud (Approved/Active), assembled in `ServerStorage.AssetTemplates.Pigs.Epic`, wired into Studio scripts, playtested with `0` game script errors, visually verified on `CircularStonePlaza`, Edit workspace cleaned, and saved via `save_place`.

---

## 1. New Epic Tier Breeds & Roblox Asset IDs

| BreedId | Species | Display Name (EN / TH) | Rarity | Price | Tris | Model Asset ID | ColorMap | NormalMap | RoughnessMap | MetalnessMap (Distinct) |
|---|---|---|---|---:|---:|---|---|---|---|---|
| `E005` | `BakerBriochePig` | Baker Brioche Pig / หมูเชฟขนมปัง | Epic | 3500 | 18,986 | `138355463753385` | `rbxassetid://85948788815754` | `rbxassetid://117375116645670` | `rbxassetid://99437597580322` | `rbxassetid://99032286849179` |
| `E006` | `GardenerBotanistPig` | Gardener Botanist Pig / หมูนักจัดสวน | Epic | 3800 | 17,934 | `73547558859450` | `rbxassetid://138912874436004` | `rbxassetid://135745953250503` | `rbxassetid://90369300025581` | `rbxassetid://109910138239155` |
| `E007` | `PostmanParcelPig` | Postman Parcel Pig / หมูบุรุษไปรษณีย์ | Epic | 4200 | 16,030 | `95526465917435` | `rbxassetid://71603990216293` | `rbxassetid://114297092448500` | `rbxassetid://94380003592587` | `rbxassetid://119348665041553` |
| `E008` | `MinerLanternPig` | Miner Lantern Pig / หมูนักขุดเหมือง | Epic | 4500 | 18,114 | `126891725914207` | `rbxassetid://71049640897516` | `rbxassetid://85757122744283` | `rbxassetid://90286058590153` | `rbxassetid://71883784147312` |

---

## 2. Studio Template Parity & Script Wiring

- **Template Paths**: `ServerStorage.AssetTemplates.Pigs.Epic.E005` .. `E008`
- **Source Asset Folders**:
  - `assets/pigs/BakerBriochePig/`
  - `assets/pigs/GardenerBotanistPig/`
  - `assets/pigs/PostmanParcelPig/`
  - `assets/pigs/MinerLanternPig/`
- **Parity Metrics (all 4 pigs)**:
  - Uniform `Scale = 3.05` (`3.9845` studs base length):
    - `E005`: `2.3617 × 3.5000 × 3.9845`
    - `E006`: `2.5210 × 3.2658 × 3.9845`
    - `E007`: `2.5061 × 3.2298 × 3.9845`
    - `E008`: `2.3931 × 3.2201 × 3.9845`
  - `MinY = 0.0000`, `RootBoneWorldY = 0.0000`, `GroundOffsetFromMesh = Vector3.new(0, 0, 0)`, `24` Bones
  - `mesh.TextureID = sa.ColorMap`, `mesh:SetAttribute("PortraitUseTextureID", true)`
  - Distinct non-empty `sa.MetalnessMap` verified per breed (brass buckles, badges, tools, lantern hardware)
  - `RootPart`, `<Species>_MeshMotor6D`, `AnimationController -> Animator`, `AnimSaves` (`01_Idle` `Loop=true`, `02_Walk` `Loop=true`, `06_HappyJump` `Loop=false`)
- **Studio Scripts Updated**:
  1. `ReplicatedStorage.Shared.Config.PigBreedRegistry` — added `E005`..`E008` to `rows` (Stars=4, BasePower=60/62/64/65, Obtain="Breeding"), `modelRefs`, and `animProfiles = "StandardPigLegacy"`.
  2. `ReplicatedStorage.Shared.Config.PigEconomyConfig` — added `E005=3500, E006=3800, E007=4200, E008=4500` to `PigPrices`.
  3. `ServerScriptService.Pigs.PigBreedingService` — dynamically populates `TIER_POOLS.Epic` from `PigBreedRegistry.OrderedIds` (no manual hardcoding required).

---

## 3. Playtest & Verification

- **Playtest**:
  - Spawned `E005`..`E008` on `CircularStonePlaza` (`groundY = 3.456`) with `01_Idle` looping (`IsPlaying = true` for all 4).
  - Verified `RS.Shared.PigPreviews` auto-published `E005`..`E008` (`preview = true` for all 4).
  - Verified `RS.Remotes.AdminPanelAction:InvokeServer("GivePig", lp.UserId, id, 1)` returned `true` for all 4 breeds.
  - Visually verified all 4 breeds via `screen_capture` close-up on `CircularStonePlaza` (scale, ground contact, textures, props, and metallic sheen all clean).
  - Console check: `0` game script errors.
- **Cleanup & Save**: Stopped Play Mode, confirmed Edit `Workspace` is clean (`_Batch4Showcase = false`), and saved place via `save_place` (version `596`).

---

## 4. Next Steps

- Proceed to **Batch 5** (next tier / batch) in Blender (`tools/pig_pipeline/`) and Roblox Studio Phase B integration.
