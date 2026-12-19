# SP004 · Rainbow Cloud Pig (หมูเมฆสายรุ้ง)

Saved in **Raise a Piggy! [BETA]** on 2026-12-19. Place `117448148254928`, universe `10780225925`, Team Create save **869**. The game was not published.

![Studio Edit Preview](../assets/pigs/RainbowCloudPig/SP004_EditPreview.jpg)

## Game integration

- Template path: `ServerStorage.AssetTemplates.Pigs.Special.SP004`
- Species: `RainbowCloudPig` (`Rainbow Cloud Pig` / `หมูเมฆสายรุ้ง`)
- Breed ID: `SP004` (`Special` rarity, 5 stars, 85 base power, 20,000 coins, `Breeding` obtain method)
- Body scale: `1.15` (adult height ~`4.55` studs alongside SP002/SP003)
- Expedition tags: `Celestial`, `Star`, `Cosmic`
- Animation profile: `RainbowCloudAura`
- Attributes on template: `BreedId="SP004"`, `Rarity="Special"`, `Species="RainbowCloudPig"`, `RainbowCloudAura=true`, `PortraitUseTextureID=true`, `GroundOffsetFromMesh=Vector3.zero`, `SourceAssetId=126971193102386`

### Modified scripts (Studio Edit DataModel)

1. `ReplicatedStorage.Shared.Config.PigBreedRegistry` — added `SP004` row, `modelRefs`, `bodyScales`, and `animProfiles`.
2. `ReplicatedStorage.Shared.Config.PigEconomyConfig` — added `SP004=20000` to `PigPrices`.
3. `ReplicatedStorage.Shared.Config.ExpeditionConfig` — added `SP004 = { "Celestial", "Star", "Cosmic" }` to `BreedTags`.
4. `ReplicatedStorage.Shared.Modules.ImportedPigSkin` — added `bindRainbowCloudAura` and `stepRainbowCloudAura` (client-side VFX, respects `PigSpecialEffects` toggle), hooked into `bindKeyframeRig`, reset, and update loop.

## Asset references

Uploaded under user `1224025393` via Roblox Open Cloud Assets API:

| Asset | Roblox ID | Status |
| --- | --- | --- |
| Source model (`RainbowCloudPig_Idle.fbx`) | `126971193102386` | Approved |
| Embedded color atlas (auto-imported) | `113523465126493` | Active on meshes |
| Backup color atlas (`Nimbus_Color.png`) | `76509047024168` | Reviewing |

Meshes inside `SP004`:
- `Nimbus_Cloud` (`rbxassetid://80197294093633`)
- `Nimbus_Details` (`rbxassetid://104862194320600`)
- `Nimbus_Voltage` (`rbxassetid://91348517544365`)

## Motion & VFX

All 11 bones (`Root`, `Body`, `Tail`, `Ear.L`, `Ear.R`, `BlinkTop`, `BlinkBottom`, `Front.L`, `Rear.L`, `Front.R`, `Rear.R`) are preserved from the FBX import. Animations were sampled directly from `RainbowCloudPig.blend` (converted via `S = diag(-1, 1, -1)` to Roblox bone space) and stored as embedded `KeyframeSequence`s in `SP004.AnimSaves`:

| Clip | Source | Length | Keys | Loop |
| --- | --- | ---: | ---: | :---: |
| `01_Idle` | Blender `Idle` (F1–73 @ 24 fps) | 3.0 s | 25 | Yes |
| `02_Walk` | Synthesized bouncy quadruped trot | 1.0 s | 13 | Yes |
| `06_HappyJump` | Blender `Rainbow_Hop` (F1–49 @ 24 fps) | 2.0 s | 25 | No |

### Client-side effects (`RainbowCloudAura`)

- `SP004_Spin` (`Motor6D`) rotates the pastel halo (`SP004_Halo`) carrying two cyan-to-violet-to-pink orbiting `Beam` ribbons (`SP004_Ribbon`), a soft `PointLight` (`SP004_Glow`), 4 pastel sparkle emitters (`SP004_Spark_*`), and 2 mist puff emitters (`SP004_Mist_*`).
- Four hoof voltage attachments (`SP004_Volt_FL/FR/RL/RR`) boost spark rate during `06_HappyJump` (`t >= 0.29s`).
- `SP004_HopBurst` emits pastel stars from the back socket at `t >= 0.96s` during `06_HappyJump`.
- `SP004_PrismBurst` emits a rainbow prism burst at the ground on touchdown (`t >= 1.375s`).

## Verification

- Fresh-module checks confirmed `PigBreedRegistry.ById["SP004"]`, `BySpecies["RainbowCloudPig"]`, `PigEconomyConfig.PigPrices["SP004"] == 20000`, and `ExpeditionConfig.BreedTags["SP004"]` all resolve cleanly.
- Verified template parts are unanchored, massless, non-colliding, facing local `-Z`, and scaled cleanly in Edit viewport (`SP004_EditPreview.jpg`).
- Temporary `ServerStorage.SP004_RawImport` and `Workspace.SP004_QA_Temp` cleaned up before saving Team Create version **869**.
- **Pending**: Full Play Mode test of live spawn/breeding, `02_Walk` trot, and `06_HappyJump` VFX trigger timing in-game. (Start Play briefly returned to Edit before running server checks.) Also note no custom 2D shop/inventory icon PNG was requested yet; add one via `assets/ui/icons/` if adding SP004 as a standalone icon item.
