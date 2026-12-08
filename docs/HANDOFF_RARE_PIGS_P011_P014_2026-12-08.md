# Hand-off: Rare Pigs `P011`–`P014` — 3D Props, 2K PBR & Roblox Studio Integration (2026-12-08)

## Status
- **Roblox Place / Studio**: `[BETA TEST] HAPPY PIG FARM` (`Place ID: 117448148254928`, `Universe ID: 10780225925`, Studio `Edit` mode, saved to Roblox Cloud **`version 474`**).
- **Open Cloud Assets (`creator.userId = "124810140"`, No-Vertex-Color `.glb`, Approved & Active)**:
  - `P011` **Matcha Sprout Pig (`หมูมัทฉะใบอ่อน`)**: Model `81079566358494` | `MeshId`: `rbxassetid://116167086939456` | `ColorMap` / `TextureID`: `rbxassetid://89439032101856` | `NormalMap`: `rbxassetid://132675723577776` | `RoughnessMap`: `rbxassetid://92140018743611` | `MetalnessMap`: `rbxassetid://88299532869629`
  - `P012` **Honeybee Pig (`หมูผึ้งน้อย`)**: Model `110157668375401` | `MeshId`: `rbxassetid://130856842518539` | `ColorMap` / `TextureID`: `rbxassetid://139715473793844` | `NormalMap`: `rbxassetid://76798804796185` | `RoughnessMap`: `rbxassetid://81969293848811` | `MetalnessMap`: `rbxassetid://88299532869629`
  - `P013` **Sailor Berry Pig (`หมูกะลาสี`)**: Model `80820669010495` | `MeshId`: `rbxassetid://103303529302395` | `ColorMap` / `TextureID`: `rbxassetid://84573584493605` | `NormalMap`: `rbxassetid://128467869024794` | `RoughnessMap`: `rbxassetid://115022954945155` | `MetalnessMap`: `rbxassetid://88299532869629`
  - `P014` **Sakura Blossom Pig (`หมูซากุระ`)**: Model `118228420500667` | `MeshId`: `rbxassetid://71088674032259` | `ColorMap` / `TextureID`: `rbxassetid://98525224794208` | `NormalMap`: `rbxassetid://70860201337832` | `RoughnessMap`: `rbxassetid://140731183718743` | `MetalnessMap`: `rbxassetid://88299532869629`
- **Studio Templates**: Installed at `ServerStorage.AssetTemplates.Pigs.Rare.{P011,P012,P013,P014}` with 1:1 `P002` parity:
  - Uniform `Scale = 3.05` (base pig body width `2.2981` × length `3.9845` studs exact match to `P002`, `MinY = 0.0000`, `RootBoneWorldY = 0.0000`, `GroundOffsetFromMesh = (0, 0, 0)`).
  - Single unified skinned `MeshPart` (`24` bones, `Motor6D`, `AnimationController` + `Animator`, `AnimSaves`: `01_Idle`, `02_Walk`, `06_HappyJump`).
  - `mesh.TextureID = sa.ColorMap` and `mesh:SetAttribute("PortraitUseTextureID", true)` applied on every `MeshPart`.

---

## Breed Specifications (`P011`–`P014`)
| BreedId | Species | DisplayName | DisplayNameTH | Rarity | Stars | BasePower | Price | 3D Props & Rigging |
|---|---|---|---|---|---|---|---|---|
| `P011` | `MatchaSproutPig` | Matcha Sprout Pig | `หมูมัทฉะใบอ่อน` | `Rare` | 3★ | `42` | `1,200` coins | 3D 2-leaf matcha sprout on crown (`Head` bone, `15,062` tris) |
| `P012` | `HoneybeePig` | Honeybee Pig | `หมูผึ้งน้อย` | `Rare` | 3★ | `44` | `1,400` coins | 3D curved antennae (`Head` bone) + 3D frosted bee wings (`Spine` bone, `15,970` tris) |
| `P013` | `SailorBerryPig` | Sailor Berry Pig | `หมูกะลาสี` | `Rare` | 3★ | `45` | `1,500` coins | 3D white sailor cap (`Head` bone) + thickened navy sailor collar with double white stripes & red bow (kNN transferred `Chest`/`Neck`/`Spine` weights, `17,786` tris) |
| `P014` | `SakuraBlossomPig` | Sakura Blossom Pig | `หมูซากุระ` | `Rare` | 3★ | `46` | `1,600` coins | 3D 5-petal notched sakura blossom with stamen center tucked at left ear (`Head` bone) + painted flank blossom & floating petals (`15,726` tris) |

---

## Blender 5.3 Asset Inventory & QA
All 4 Rare breeds were built headlessly on the read-only `assets/pigs/NormalPig/NormalPig.blend` base topology & 24-bone armature with single non-overlapping 2K UV atlases (`U ∈ [0.01, 0.78–0.80]` preserving original `NormalPig` seams; `U ∈ [0.81–0.83, 0.99]` for sculpted 3D props), 2K Cycles OPTIX PBR baked (`Color`, `Roughness`, `Normal`, `AO`), and independently audited prior to Open Cloud upload:

- **QA Suite**: `qa_check.py --profile game` & `roblox`: **PASS** (`0` errors); `rig_check.py`: **PASS** (`0` errors, `24` bones, `0` unweighted, `0` >4 influences); `loop_check.py`: **PASS** (`Idle`, `Walk`, `HappyHop` all `loops: true`, `0` pops/hitches); animated prop clearance & collar poke-through verified (`0` clipping across all 3 clips).
- **Vertex Color (`COLOR_0`) Guard**: All `color_attributes` (`PartBase`, `PartMask`, `IslandMask`, `EyeMask`) were stripped in-memory before `.glb` / `.fbx` export (preserving `.blend` editable). Independent binary `.glb` JSON inspection confirmed **`COLOR_0: ABSENT`** (`["JOINTS_0", "NORMAL", "POSITION", "TEXCOORD_0", "WEIGHTS_0"]`) across all 4 exports.
- **Asset Folders**:
  - `assets/pigs/MatchaSproutPig/` (`scripts/`, `textures/`, `renders/`, `exports/MatchaSproutPig_RobloxClips.json`)
  - `assets/pigs/HoneybeePig/` (`scripts/`, `textures/`, `renders/`, `exports/HoneybeePig_RobloxClips.json`)
  - `assets/pigs/SailorBerryPig/` (`scripts/`, `textures/`, `renders/`, `exports/SailorBerryPig_RobloxClips.json`)
  - `assets/pigs/SakuraBlossomPig/` (`scripts/`, `textures/`, `renders/`, `exports/SakuraBlossomPig_RobloxClips.json`)

---

## Modified Studio Scripts
1. `ReplicatedStorage.Shared.Config.PigBreedRegistry` — Added `P011`–`P014` rows (Thai names, `Rare`, `3★`, `BasePower` 42/44/45/46, `"Shop / Breeding"`), `modelRefs`, `animProfiles = "StandardPigLegacy"`, `isObtainable`.
2. `ReplicatedStorage.Shared.Config.PigEconomyConfig` — Added `P011=1200`, `P012=1400`, `P013=1500`, `P014=1600` to `PigPrices`.
3. `ServerScriptService.Pigs.PigBreedingService` — Updated `TIER_POOLS.Rare` (and fallback tiers `Epic`..`Secret` until Phase 4–5) to `{"P011", "P012", "P013", "P014"}`.

---

## Playtest Verification
- **Live World Spawn & Scale Parity** (`assets/pigs/references/concepts/Rare_Pigs_Roblox_Playtest.jpg`): Verified `P002`, `P011`, `P012`, `P013`, and `P014` side-by-side on the plaza with full 2K `SurfaceAppearance` PBR textures, `01_Idle` looping animation, exact body scale parity with `P002`, and `0` Luau errors.
- **`น้องหมูของฉัน` (`My Pigs` / `PigPortrait3D`) True-Color UI** (`assets/pigs/references/concepts/Rare_Pigs_MyPigs_Verified.jpg`): Verified `ReplicatedStorage.Shared.PigPreviews.{P011..P014}` and `PigPortrait3D.Mount` (`pcall=true`, `HasSA=false`, `TextureID` active); all 4 Rare pigs render in true colors with 3D props intact inside `น้องหมูของฉัน` and appear properly in the Admin Control Panel (`[P011]`–`[P014]`).
- **Saved to Roblox Cloud**: **`version 474`**.

---

## Pending Next Steps
- **Phase 4 — Epic Pigs (`P015`–`P018`)**: `RoyalCrownPig`, `StarlightAstroPig`, `CrystalAmethystPig`, `NinjaShadowPig` (`assets/pigs/references/concepts/04_Epic_Pig_Options.png`).
- **Phase 5 — Legendary Pigs (`P019`–`P022`)**: `GoldenSunPig`, `CelestialAngelPig`, `MagmaDragonPig`, `RainbowNebulaPig` (`assets/pigs/references/concepts/05_Legendary_Pig_Options.png`).
