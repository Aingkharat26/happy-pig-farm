# Happy Pig Farm — 3D Remodel Assets & Pipeline

3D stylized asset library, Blender 5.3 headless generation scripts, PBR baked textures, glTF/GLB exports, and Roblox Studio remodel documentation for **`[BETA TEST] HAPPY PIG FARM`** (`Place ID: 117448148254928`, `Universe ID: 10780225925`).

---

## Project Structure

```text
happy-pig-farm/
├── README.md
├── .gitignore
├── docs/
│   ├── HANDOFF_CHIBI_CHARACTERS_2026-12-06.md   # 3-Character Chibi Pack (FarmerBoy, PinkPigGirl, ReindeerGirl)
│   ├── HANDOFF_FARMER_BEN_AND_UX_2026-12-06.md  # Farmer Ben, Guided Tutorial, Logo & Farm UX handoff
│   ├── HANDOFF_FARM_REMODEL_2026-12-06.md       # Full 3D remodel plan & handoff notes
│   ├── HANDOFF_LOG_2026-12-04.md
│   ├── HANDOFF_LOG_2026-12-06.md
│   ├── HANDOFF_SHOPKEEPER_BLEND_2026-12-07.md   # HappyPigFarm_Shopkeeper.blend (4-view model, Foot IK rig, Idle/Greet, Proximity_Greeting.py)
│   └── HappyHog_Game_Study.md
├── assets/
│   ├── characters/
│   │   ├── FarmerBen/                       # Stylized Farmer Ben PBR textures & Cycles render
│   │   ├── FarmerBoy/                       # Chibi FarmerBoy v2 scripts, 18 PBR textures & Cycles renders (5-finger rig, 3 clips)
│   │   ├── HappyPigFarm_Shopkeeper/         # Shopkeeper NPC scripts, 9 stylized textures & renders (Foot IK, Idle/Greet, Proximity_Greeting.py)
│   │   ├── PinkPigGirl/                     # Chibi PinkPigGirl v2 script, 10 PBR textures & Cycles renders (5-finger rig, 3 clips)
│   │   └── ReindeerGirl/                    # Chibi ReindeerGirl v2 script, 13 PBR textures & Cycles renders (5-finger rig, 3 clips)
│   ├── farm/                                # Phase 1: FarmKit (01_FenceKit .. 09_FoodWaterStation)
│   ├── plaza/                               # Phase 2: PlazaKit (01_GoldenPigMonument .. 04_AdventurePortalFrame)
│   ├── island/                              # Phase 3: IslandKit (01_StylizedTreesKit, 02_IslandLandmarks)
│   ├── pigs/
│   │   ├── AeroMechaPig/                    # Dual-state Aero Mecha Pig scripts, textures, renders & AnimSaves
│   │   ├── AngelPig/
│   │   ├── MechaTitanPig/                   # P021/P022 AnimData & PBR textures
│   │   ├── NinjaPig/                        # Animation JSON exports
│   │   └── references/
│   └── ui/                                  # Loading logo, HUD icons, biome/level cards & modal assets
└── tools/
    └── blender-skills/                      # Headless Blender UV, OPTIX Bake, QA & Export utilities
```

---

## Remodel Progress Summary

- **Phase 1 (`Farm 1`–`Farm 6`)**: Complete — All 6 farm plots upgraded with `FarmKit` (9 sets / 15 models), `FarmId = 1..6`, `FARM 01`–`FARM 06` signs bound via `FarmSignController`, all 36 `PigShower` `ObjectValue` pointers verified, and `FoodAndWaterStation.CradledBase` restored (`0` console errors).
- **Phase 2 (`CommunityPlaza`)**: Complete — All 4 `PlazaKit` sets (6 models) built, OPTIX-baked, QA-checked (`0` errors), uploaded via Open Cloud, and placed with all 4 NPCs (`VillageDialogue`), `PortalVortex` (`AdventurePortalPrompt`), and `PlazaSpawn` intact.
- **Phase 3 (`HappyPigValley` Trees, Landmarks & Roads)**: Complete — All 112 valley trees & bushes upgraded with `01_StylizedTreesKit`, `ValleyWindmill` replaced on the North hill, scenic `EastMeadowCove` built with `SM_WoodenBridge`, `SM_WoodenDock`, and `SM_RowBoat`, and `Roads` harmonized with Plaza cobblestone. Saved to Roblox Cloud (`version 324`, `0` playtest errors).
- **Farmer Ben, Guided Tutorial & Farm UX**: Complete — Stylized 28-bone `FarmerBen` (`122045782964219`) placed in `CommunityPlaza`, 5-step Guided Tutorial & bilingual Q&A wired in `NPCConfig`/`TutorialController`, Christmas `LoadingScreen` (`LOGO_ART_ID = rbxassetid://111535163532871`, `HERO_ART_ID = rbxassetid://109620822878187`, `ChristmasSnowLayer` + `LogoSnowLayer`) & `GameHUD` bugfixes, Pig Shower valve alignment + hand-turn animation, and `CraftingTable` + `openCraftingModal()` relocated along `StylizedFactoryBuilding`. See [`docs/HANDOFF_FARMER_BEN_AND_UX_2026-12-06.md`](./docs/HANDOFF_FARMER_BEN_AND_UX_2026-12-06.md).
- **Chibi 3-Character Pack v2 (`FarmerBoy`, `PinkPigGirl`, `ReindeerGirl`)**: Complete (v2 reference-fidelity polish, Blender 5.3 + `.glb` QA passed, `0` errors) — All 3 chibi characters upgraded to closely match the 3-row turnaround reference sheet while preserving **5 distinct sculpted & rigged fingers per hand** (`20` finger bones each), packed PBR textures, and 3 seamless 30 FPS looping animations (`Idle`, `Wave`, `HappyBounce`, `0` pops/hitches). Ready for optional Roblox Studio import. See [`docs/HANDOFF_CHIBI_CHARACTERS_2026-12-06.md`](./docs/HANDOFF_CHIBI_CHARACTERS_2026-12-06.md).
- **Happy Pig Farm Shopkeeper (`HappyPigFarm_Shopkeeper.blend` -> NPC `Lily` in Roblox Studio)**: Complete — Blender 5.3 packed Master v2 `.blend`, exported as 42-bone skinned `Lily_Shopkeeper_Stylized_v2` (`132354068711483`, `66,690` tris across 5 `MeshPart`s, `5.21` studs) with 12 OPTIX-baked `SurfaceAppearance` PBR maps and 6 `ImportedClips` (`Idle`, `Greeting`, `Wave`, `Talking`, `PresentProducts`, `LookAround`), replacing NPC `Lily` in `CommunityPlaza.VillageNPCs` and `ServerStorage.MapAssetTemplates.VillageNPCs` (`Saved Version 363`). See [`docs/HANDOFF_SHOPKEEPER_BLEND_2026-12-07.md`](./docs/HANDOFF_SHOPKEEPER_BLEND_2026-12-07.md).

---

## Roblox Asset ID Catalog

### Phase 1 — `ServerStorage.AssetTemplates.FarmKit` (15 Models)
| Kit | Model | Roblox Asset ID | Studs | Tris |
|---|---|---|---|---|
| `01_FenceKit` | `SM_FencePanel_A` | `122307329757432` | `7.65 × 4.66 × 0.93` | `2,376` |
| `01_FenceKit` | `SM_FencePanel_B` | `119037020837898` | `7.65 × 4.87 × 2.64` | `4,420` |
| `01_FenceKit` | `SM_CornerLanternPillar` | `77293399185329` | `3.64 × 7.66 × 3.63` | `4,864` |
| `02_EntranceGate` | `SM_FarmEntranceGate` | `134236494292807` | `18.70 × 14.34 × 4.35` | `13,364` |
| `03_OwnerSign` | `SM_FarmOwnerSign` | `122103242333883` | `10.87 × 8.18 × 3.50` | `3,380` |
| `04_YardGroundKit` | `SM_CobblePathTile` | `100035600730051` | `5.72 × 0.32 × 5.00` | `2,700` |
| `04_YardGroundKit` | `SM_GrassFlowerBorder` | `90123327836077` | `11.04 × 1.43 × 3.21` | `2,268` |
| `04_YardGroundKit` | `SM_MudPuddle` | `103429491697345` | `7.77 × 0.77 × 6.07` | `1,956` |
| `05_FarmPropsKit` | `SM_HayBaleStack` | `138279556632639` | `10.49 × 3.96 × 3.83` | `1,028` |
| `05_FarmPropsKit` | `SM_FarmBarrelCrate` | `73170726892408` | `6.25 × 3.85 × 3.31` | `2,656` |
| `06_Farmhouse` | `SM_Farmhouse` | `132688792706268` | `22.29 × 19.42 × 22.35` | `14,432` |
| `07_ProcessingFactory` | `SM_ProcessingFactory` | `102353430929768` | `22.01 × 20.81 × 20.47` | `15,296` |
| `07_ProcessingFactory` | `SM_CraftingTable` | `133084432962750` | `6.43 × 3.74 × 3.58` | `3,652` |
| `08_PigShower` | `SM_PigShower` | `106951404848948` | `12.98 × 15.65 × 15.28` | `11,018` |
| `09_FoodWaterStation` | `SM_FoodWaterStation` | `123840469877057` | `19.42 × 4.82 × 5.14` | `8,580` |

### Phase 2 — `ServerStorage.AssetTemplates.PlazaKit` (6 Models)
| Kit | Model | Roblox Asset ID | Studs | Tris |
|---|---|---|---|---|
| `01_GoldenPigMonument` | `SM_GoldenPigMonument` | `121491729660842` | `15.89 × 15.75 × 13.08` | `16,532` |
| `02_PlazaMarketStall` | `SM_PlazaMarketStall` | `88995990795366` | `9.07 × 4.17 × 9.19` | `13,382` |
| `03_PlazaDecorKit` | `SM_PlazaBench` | `136494037763644` | `6.20 × 2.41 × 3.25` | `8,392` |
| `03_PlazaDecorKit` | `SM_PlazaBannerLamp` | `104227180779471` | `2.88 × 2.11 × 11.00` | `8,084` |
| `03_PlazaDecorKit` | `SM_PlazaPlanterArc` | `133295097634091` | `14.55 × 3.89 × 2.59` | `12,252` |
| `04_AdventurePortalFrame` | `SM_AdventurePortalFrame` | `96539882949297` | `11.83 × 4.32 × 12.22` | `9,840` |

### Phase 3 — `ServerStorage.AssetTemplates.IslandKit` (8 Models)
| Kit | Model | Roblox Asset ID | Studs | Tris |
|---|---|---|---|---|
| `01_StylizedTreesKit` | `SM_StylizedPineTree` | `81369879158459` | `10.15 × 9.68 × 18.00` | `6,108` |
| `01_StylizedTreesKit` | `SM_StylizedAppleTree` | `90394563073100` | `12.97 × 12.79 × 16.98` | `11,170` |
| `01_StylizedTreesKit` | `SM_StylizedSakuraTree` | `103996590196217` | `13.50 × 13.50 × 14.50` | `9,588` |
| `01_StylizedTreesKit` | `SM_StylizedFlowerBush` | `87734419640061` | `4.50 × 4.00 × 2.79` | `5,640` |
| `02_IslandLandmarks` | `SM_ValleyWindmill` | `109595301001517` | `24.01 × 17.97 × 30.16` | `15,618` |
| `02_IslandLandmarks` | `SM_WoodenBridge` | `75483281605632` | `11.97 × 15.94 × 6.51` | `11,708` |
| `02_IslandLandmarks` | `SM_WoodenDock` | `124005568784217` | `8.45 × 13.96 × 4.21` | `8,666` |
| `02_IslandLandmarks` | `SM_RowBoat` | `112469514166871` | `4.32 × 9.02 × 2.42` | `5,664` |

### Characters & UI
| Category | Asset | Roblox Asset ID | Notes |
|---|---|---|---|
| `characters/FarmerBen` | `FarmerBen_Stylized` | `122045782964219` | 28-bone skinned NPC (`29,982` tris, `5.75` studs) |
| `characters/FarmerBoy` | `FarmerBoy` v2 (local `.glb`) | *Pending Roblox import* | 41-bone 5-finger rig (`35,184` tris, 3 clips: `Idle`/`Wave`/`HappyBounce`) |
| `characters/HappyPigFarm_Shopkeeper` | `Lily_Shopkeeper_Stylized_v2` (NPC `Lily`) | `132354068711483` | 42-bone skinned NPC (`66,690` tris, `5.21` studs, 12 PBR maps, 6 `ImportedClips`: `Idle`/`Greeting`/`Talking`/`PresentProducts`/`LookAround`) |
| `characters/PinkPigGirl` | `PinkPigGirl` v2 (local `.glb`) | *Pending Roblox import* | 52-bone 5-finger rig (`46,992` tris, `1.21 m`, 3 clips: `Idle`/`Wave`/`HappyBounce`) |
| `characters/ReindeerGirl` | `ReindeerGirl` v2 (local `.glb`) | *Pending Roblox import* | 46-bone 5-finger rig (`49,412` tris, 3 clips: `Idle`/`Wave`/`HappyBounce`) |
| `ui` | `HappyPigFarm_Logo_Fixed` | `96651003478868` | Transparent PNG (`372×253`), previous `LoadingScreen` `LOGO_ART_ID` |
| `ui/loading` | `logo_christmas_xmas` | `111535163532871` | Transparent PNG (`1024×682`), Christmas `LoadingScreen` `LOGO_ART_ID` |
| `ui/loading` | `bg_christmas_xmas` | `109620822878187` | Full-res PNG (`1024×576`), Christmas `LoadingScreen` `HERO_ART_ID` |
| `ui/icons` | `icon_vip_overhead` | `118836294020809` | Transparent PNG (`512×266`), remastered gold-ivory hexagonal VIP pig crest |

---

## Blender Headless Pipeline

All assets are procedurally generated, UV-packed (`1024px`, `8px` margin), OPTIX GPU-baked (`basecolor`, `roughness`, `metallic`, `normal` at 32 samples), QA-verified (`qa_check.py --profile roblox`, `0 errors`, `ground_z = 0.0`, outward normals), and exported with `export_asset.py --preset roblox_gltf`:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python-exit-code 1 -P <build_script.py>
```

> **Scale convention**: Roblox GLB import scales `1 m = 1 stud`, so imported models are scaled by `1 / 0.28` (`3.5714286×`) using `model:ScaleTo(model:GetScale() * factor)`, anchored (`Anchored = true`), with `PivotOffset` centered on `Y = 0`.
