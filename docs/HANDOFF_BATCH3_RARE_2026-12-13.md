# Hand-off Log — Batch 3 Rare Tier Pigs (`R005`–`R008`)

- **Date**: 2026-12-13
- **Place / Universe**: `[BETA TEST] HAPPY PIG FARM` | `PlaceId = 117448148254928` | `UniverseId = 10780225925` | `creator.userId = 124810140`
- **Studio Save Version**: `589` (`TeamCreate` — Saved to Roblox)
- **Branch**: `DrNeet-DEV`
- **Status**: ✅ Uploaded to Roblox Open Cloud (Approved/Active), assembled in `ServerStorage.AssetTemplates.Pigs.Rare`, wired into Studio scripts, playtested with `0` game script errors, visually verified on `CircularStonePlaza`, Edit workspace cleaned, and saved via `save_place`.

---

## 1. New Rare Tier Breeds & Roblox Asset IDs

| BreedId | Species | Display Name (EN / TH) | Rarity | Price | Model Asset ID | ColorMap | NormalMap | RoughnessMap | MetalnessMap |
|---|---|---|---|---:|---|---|---|---|---|
| `R005` | `PumpkinHarvestPig` | Pumpkin Harvest Pig / หมูฟักทองเก็บเกี่ยว | Rare | 1200 | `99431068613894` | `rbxassetid://126459089909790` | `rbxassetid://88717757153026` | `rbxassetid://95547818327639` | `rbxassetid://83548520101828` |
| `R006` | `SunflowerFieldPig` | Sunflower Field Pig / หมูทุ่งทานตะวัน | Rare | 1400 | `105668248469837` | `rbxassetid://102007156488135` | `rbxassetid://115766986043107` | `rbxassetid://76521148902656` | `rbxassetid://83548520101828` |
| `R007` | `AcornSquirrelPig` | Acorn Squirrel Pig / หมูลูกโอ๊ค | Rare | 1500 | `88253786102094` | `rbxassetid://109701553900686` | `rbxassetid://139095090906024` | `rbxassetid://106602323048243` | `rbxassetid://83548520101828` |
| `R008` | `BlueberryMuffinPig` | Blueberry Muffin Pig / หมูมัฟฟินบลูเบอร์รี | Rare | 1600 | `99583532117861` | `rbxassetid://78227671488689` | `rbxassetid://131967803042674` | `rbxassetid://124878539253548` | `rbxassetid://83548520101828` |

---

## 2. Studio Template Parity & Script Wiring

- **Template Paths**: `ServerStorage.AssetTemplates.Pigs.Rare.R005` .. `R008`
- **Parity Metrics (all 4 pigs)**:
  - Uniform `Scale = 3.05` (`3.9845` studs base length; `R005` `2.2981 × 3.2506 × 3.9845`, `R006` `2.3320 × 3.2042 × 3.9845`, `R007` `2.2981 × 3.3447 × 3.9845`, `R008` `2.2981 × 3.3284 × 3.9845`)
  - `MinY = 0.0000`, `RootBoneWorldY = 0.0000`, `GroundOffsetFromMesh = Vector3.new(0, 0, 0)`, `24` Bones
  - `mesh.TextureID = sa.ColorMap`, `mesh:SetAttribute("PortraitUseTextureID", true)`
  - `RootPart`, `<Species>_MeshMotor6D`, `AnimationController -> Animator`, `AnimSaves` (`01_Idle` `Loop=true`, `02_Walk` `Loop=true`, `06_HappyJump` `Loop=false`)
- **Studio Scripts Updated**:
  1. `ReplicatedStorage.Shared.Config.PigBreedRegistry` — added `R005`..`R008` to `rows`, `modelRefs`, and `animProfiles = "StandardPigLegacy"` (`IsObtainable = true`, `BreedingEnabled = true`).
  2. `ReplicatedStorage.Shared.Config.PigEconomyConfig` — added `R005=1200, R006=1400, R007=1500, R008=1600` to `PigPrices`.
  3. `ServerScriptService.Pigs.PigBreedingService` — dynamically populates `TIER_POOLS.Rare` from `PigBreedRegistry.OrderedIds` (no manual hardcoding required).

---

## 3. Playtest & Verification

- **Playtest**:
  - Spawned `R005`..`R008` on `CircularStonePlaza` (`groundY = 3.456`) with `01_Idle` looping (`IsPlaying = true` for all 4).
  - Verified `RS.Shared.PigPreviews` auto-published `R005`..`R008` (`preview = true` for all 4).
  - Verified `RS.Remotes.AdminPanelAction:InvokeServer("GivePig", lp.UserId, id, 1)` returned `true` for all 4 breeds.
  - Visually verified all 4 breeds via `screen_capture` on `CircularStonePlaza` (textures, props, scale, and grounding all clean).
  - Console check: `0` game script errors.
- **Cleanup & Save**: Stopped Play Mode, confirmed Edit `Workspace` is clean (`_Batch3Showcase = false`), and saved place via `save_place` (version `589`).

---

## 4. Next Steps

- Proceed to **Batch 4: Epic Tier** in Blender (`tools/pig_pipeline/`) and Roblox Studio Phase B integration.
