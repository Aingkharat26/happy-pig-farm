# Hand-off: Legendary Pigs `P019` (`GoldenSunPig`) — 3D Props, 2K PBR + Metallic & Roblox Studio Integration (2026-12-11)

## Status
- **Roblox Place / Studio**: `[BETA TEST] HAPPY PIG FARM` (`Place ID: 117448148254928`, `Universe ID: 10780225925`, Studio `Edit` mode, saved to Roblox Cloud **`version 521`**).
- **Open Cloud Asset (`creator.userId = "124810140"`, No-Vertex-Color `.glb` v2, Distinct PBR `MetalnessMap`, Approved & Active)**:
  - `P019` **Golden Sun Pig (`หมูสุริยันทองคำ`)** *(v2 softer coral-rose snout + Solar Aura VFX)*: Model `71037842346302` *(v1 `90809239783844`)* | `MeshId`: `rbxassetid://81493474465776` | `ColorMap` / `TextureID`: `rbxassetid://131325233058792` | `NormalMap`: `rbxassetid://112105859232522` | `RoughnessMap`: `rbxassetid://72572496732832` | `MetalnessMap`: `rbxassetid://103035128353957` | `TexturePack`: `rbxassetid://74943009260127`
- **Studio Template**: Installed at `ServerStorage.AssetTemplates.Pigs.Legendary.P019` with 1:1 `P002` / `P011`–`P018` parity:
  - Uniform `Scale = 3.05` (`Size = 2.3712 × 3.7836 × 3.9845` studs; `Size.Z = 3.9845` studs exact 1:1 body length parity with `P002` & `P015`, `MinY = 0.0000`, `RootBoneWorldY = 0.0000`, `GroundOffsetFromMesh = (0, 0, 0)`).
  - Single unified skinned `MeshPart` (`GoldenSunPig_Mesh`, `24` bones, `0` bone name mismatches vs `P015`, `GoldenSunPig_MeshMotor6D`, `AnimationController` + `Animator`, `AnimSaves`: `01_Idle` 31 kf `Loop=true`, `02_Walk` 17 kf `Loop=true`, `06_HappyJump` 21 kf `Loop=false`).
  - `mesh.TextureID = sa.ColorMap`, `mesh:SetAttribute("PortraitUseTextureID", true)`, `BreedId = "P019"`, `Rarity = "Legendary"`, `Species = "GoldenSunPig"` applied so `ViewportFrame` / `PigPortrait3D` renders true colors in **น้องหมูของฉัน**.

---

## Breed Specifications (`P019`)
| BreedId | Species | DisplayName | DisplayNameTH | Rarity | Stars | BasePower | Price | 3D Props, PBR & Rigging |
|---|---|---|---|---|---|---|---|---|
| `P019` | `GoldenSunPig` | Golden Sun Pig | `หมูสุริยันทองคำ` | `Legendary` | 5★ | `75` | `8,000` coins | 24K brushed gold coat, polished gold hooves, soft glossy coral-rose snout (`#EC7488`, nostrils `#8F344A`) & black eyes, 3D 9-ray sunburst halo behind/between ears (`Head`), multi-layered ivory-white wings with raised gold feather borders & spiral wing-root scrolls (`Spine`/`Chest`), Tier-5 **Solar Aura VFX** (`P019_SunLight`, body/halo corona, solar embers & glints), `19,382` tris, Studio `Size: 2.3712 × 3.7836 × 3.9845` studs |

---

## Blender 5.3 Asset Inventory & Independent QA
`P019` `GoldenSunPig` was built headlessly on the read-only `assets/pigs/NormalPig/NormalPig.blend` base topology & 24-bone armature (`9,783` verts, `19,382` tris, 1 material `M_GoldenSunPig_Baked`, scale `[1, 1, 1]`, `min_z = 0.0000`) with a single non-overlapping 2K UV atlas, 2K Cycles OPTIX 5-map PBR bake (`Color`, `Metallic`, `Roughness`, `Normal`, `AO`, packed into glTF ORM `metallicRoughnessTexture`), and independently audited prior to Open Cloud upload:

- **QA Suite**: `qa_check.py --profile game` & `roblox`: **PASS** (`0` errors; benign warning: `20` back-to-back tri pairs; `0` z-fighting, `0` floating, `0` n-gons, `0` non-manifold/inverted, `0.0%` UV OOB); `rig_check.py`: **PASS** (`0` errors, `24` bones, `0` unweighted, `0` >4 influences, `0` unnormalized, `0` Root weights); `loop_check.py`: **PASS** (`Idle` 1–60, `Walk` 1–32, `HappyHop` 1–40 — all `loops: true`, `0` pops/hitches).
- **2K Metallic & Roughness Audit (`2048×2048`)**:
  - `T_GoldenSunPig_Metallic.png`: min `0.000`, max `0.980`, mean `0.548` (overall `56.25% > 0.90` / `43.71% < 0.10`; foreground UV audit `84.82% > 0.90` / `15.12% < 0.10` — 24K brushed gold body `0.941`, polished hooves `0.976` / max `0.980`, halo & wing raised gold borders/scroll `0.961`; dielectric `0.000` on glossy ruby snout, eyes, luminous cream halo core & ivory feather vanes).
  - `T_GoldenSunPig_Roughness.png`: min `0.000`, max `0.310`, mean `0.147` — brushed gold body `0.259` (`p10=0.255..p90=0.267`), polished hooves `0.129–0.147`, glossy ruby snout `p10=0.094`, eyes `0.071`, halo/wing gold trim `0.161–0.170`, satin pearl feather vanes `0.250`.
- **Every-Frame Animated Pose Clearance (`Idle`, `Walk`, `HappyHop`)**: **`0` overlap / poke-through pairs** across all frames (tightest clearance in `HappyHop`: `halo_vs_ears = 12.9 mm`, `halo_vs_wings = 133.2 mm`, `wings_vs_ears = 166.3 mm`, `wings_vs_tail = 320.4 mm`).
- **Vertex Color (`COLOR_0`) Guard**: All `color_attributes` were stripped in-memory right before `.glb` / `.fbx` export (preserving editable `GoldenSunPig.blend`). Independent binary `.glb` JSON inspection confirmed **`COLOR_0: ABSENT`** (`["JOINTS_0", "NORMAL", "POSITION", "TEXCOORD_0", "WEIGHTS_0"]`) and packed ORM `metallicRoughnessTexture` (`T_GoldenSunPig_AO-T_GoldenSunPig_Roughness-T_GoldenSunPig_Metallic`); fresh re-import of `.glb` and `.fbx` confirmed `0` `color_attributes`.
- **Asset Folder**:
  - `assets/pigs/GoldenSunPig/` (`scripts/`, `textures/` incl. `Metallic`, `renders/`, `exports/GoldenSunPig_RobloxClips.json`)

---

## Fast-Start Pig Pipeline Kit (Added Alongside `P019`)
To eliminate cold-start overhead on remaining Phase 5 Legendary Pigs and future breeds, a reusable headless Blender 5.3 pipeline kit was built and headlessly verified (`py_compile`, read-only `NormalPig.blend` import smoke test, and CLI `--help` all exit `0`):
- `docs/PIG_BASE_REFERENCE.md` — Single fast-read reference of `NormalPig.blend` measured landmarks, 24-bone hierarchy + animation envelopes, 2K UV/PBR/`COLOR_0` contract, QA gates, and Roblox Studio parity rules.
- `tools/pig_pipeline/` (`__init__.py`, `pig_common.py`, `bake_export_render.py`, `export_clips.py`) — Shared parameterized library & CLI for mesh/UV/weight/clearance helpers, 2K OPTIX 5-map bake, QA suite, renders, `COLOR_0`-stripped `.glb`/`.fbx` export, and Roblox clip JSON export.
- `.agents/skills/happy-pig-pipeline/SKILL.md` & `GEMINI.md` — Official workspace fast-start skill and updated Section 1 routing (preserving all mandatory QA, safety, and GitHub sync rules).

---

## Modified Studio Scripts & Tier-Calibrated Solar Aura VFX (`v521`)
1. `ReplicatedStorage.Shared.Config.PigBreedRegistry` — Added `P019` row (`GoldenSunPig`, `Golden Sun Pig`, `หมูสุริยันทองคำ`, `Legendary`, `5★`, `BasePower = 75`, `"Shop / Breeding"`), `modelRefs.P019 = "P019"`, `animProfiles.P019 = "StandardPigLegacy"`, and `isObtainable` (`id == "P019"`).
2. `ReplicatedStorage.Shared.Config.PigEconomyConfig` — Added `P019 = 8000` to `PigPrices`.
3. `ServerScriptService.Pigs.PigBreedingService` — Updated `TIER_POOLS.Legendary` and `TIER_POOLS.Secret` to `{"P019"}`.
4. `ReplicatedStorage.Shared.Modules.ImportedPigSkin` — Added `bindTemplateAura` / `stepTemplateAura` so template-attached `P019_*` Solar Aura VFX obey `Workspace:GetAttribute("PigSpecialEffects")` (`PerformanceModeClient` + `PigPortrait3D.stripRuntimeJunk` compatible).
5. **Tier-5 Solar Aura VFX** on `ServerStorage.AssetTemplates.Pigs.Legendary.P019` (calibrated cleanly between `Epic P015` [0 VFX] and `Special P021` [4 Neon orbital rings + ground sigil + 36/s particles], leaving clear headroom for `Special`/`Secret`/`Limited`):
   - `...Spine.SolarBodyAttachment`: `P019_SunLight` (`PointLight`, `#FFBA38`, `Brightness=1.85`, `Range=9.5`, `Shadows=false`) + `P019_BodyCorona` (soft gold→amber nimbus behind body).
   - `...GoldenSunPig_Mesh`: `P019_SolarEmbers` (surface-emitted rising gold→orange solar embers, `Rate=18`) + `P019_BodySparks` (`Rate=5.5`).
   - `...Head.SunHaloAttachment`: `P019_HaloCorona` (rotating warm solar corona behind the 9-ray crown) + `P019_HaloSunRing` + `P019_HaloGlints`.

---

## Playtest Verification
- **Live World Spawn, Solar Aura Tier Comparison & v2 Coral-Rose Snout** (`assets/pigs/references/concepts/P019_GoldenSunPig_SolarAura_Playtest.jpg` & `P019_GoldenSunPig_Roblox_Playtest.jpg`): Verified `P019` side-by-side between `P015` (`Epic`, 0 VFX) and `P021` (`Special`, multi-ring Neon aura) on the Community Plaza with exact 1:1 body scale & ground parity, luminous living-sun halo corona & warm golden sunlight pool, softer coral-rose snout (baked mean sRGB `231, 111, 131`, nostrils `143, 52, 74`), `01_Idle` looping animation, and `0` game script errors.
- **`น้องหมูของฉัน` (`My Pigs` / `PigPortrait3D`) True-Color UI** (`assets/pigs/references/concepts/P019_GoldenSunPig_MyPigs_Verified.jpg`): Verified `ReplicatedStorage.Shared.PigPreviews.P019` (`TextureID = rbxassetid://131325233058792`, `PortraitUseTextureID = true`) and `PigPortrait3D.Mount` render the gold Legendary card `Golden Sun Pig • หมูสุริยันทองคำ (★★★★★)` in vivid true colors with the softer coral-rose snout, 3D halo & wings intact, and `0` particle/light artifacts.
- **Saved to Roblox Cloud**: **`version 521`** (`Edit` workspace clean, `0` temporary preview objects left behind).

---

## Pending Next Steps
- **Phase 5 — Remaining Legendary Pigs (2/4–4/4)**: `CelestialAngelPig`, `MagmaDragonPig`, `RainbowNebulaPig` (`assets/pigs/references/concepts/05_Legendary_Pig_Options.png`). Note: `P021` is already occupied by `P021_CelestialStarPrincess` (`ServerStorage.AssetTemplates.Pigs.Special.P021_CelestialStarPrincess`), so confirm non-colliding BreedIds in `PigBreedRegistry` before assigning IDs for 2/4–4/4.
