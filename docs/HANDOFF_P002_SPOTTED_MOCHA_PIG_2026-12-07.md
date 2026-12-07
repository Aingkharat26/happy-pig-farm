# Hand-off: P002 Spotted Mocha Pig (`หมูมอคค่าลายด่าง`) — Blender 5.3 Asset, 2K PBR, Roblox Integration & Live Playtest (2026-12-07)

## Status
- **Roblox Place / Studio**: `[BETA TEST] HAPPY PIG FARM` (`Place ID: 117448148254928`, `Universe ID: 10780225925`, Studio `Edit` mode, saved to Roblox Cloud **`version 391`**).
- **Open Cloud Asset (`SpottedMochaPig_P002`)**:
  - **Model (`SourceAssetId`)**: **`73684269690110`** (`Approved & Active`, uploaded via Open Cloud `.glb`)
  - **`MeshId`**: `rbxassetid://118415882771981`
  - **`SurfaceAppearance` Maps**:
    - ColorMap: `124068501871324`
    - NormalMap: `123785971042480`
    - MetalnessMap: `130943076754140`
    - RoughnessMap: `96714757996379`
- **Studio Template**: Installed at `ServerStorage.AssetTemplates.Pigs.Uncommon.P002` with exact 1:1 parity to `P001` (`scale = 3.05`, `bbox = 2.298 × 3.050 × 3.984` studs, `minY = 0.000037`, `24` bones, `AnimSaves`: `01_Idle`, `02_Walk`, `06_HappyJump`, `GroundOffsetFromMesh = (0, 0, 0)`).
- **Live Playtest QA**: **`0` console errors** — verified Shop purchase (`450` coins), Adult & Baby growth scaling, Pigdex discovery (`Found = 2/3`, `P002 = true`), Admin spawn, and active `Bone.Transform` animation parity with `P001`.
- **Repository**: Added reproducible Blender 5.3 build/bake/export scripts, 2K PBR PNGs, Cycles studio renders, Roblox live Playtest capture, and `SpottedMochaPig_RobloxClips.json` under `assets/pigs/SpottedMochaPig/` (heavy `.blend`, `.glb`, `.fbx` binaries are gitignored).

---

## Breed Specification (`P002`)
| Field | Value |
|---|---|
| `BreedId` | `"P002"` |
| `Species` | `"SpottedMochaPig"` |
| `DisplayName` | `"Spotted Mocha Pig"` |
| `DisplayNameTH` | `"หมูมอคค่าลายด่าง"` |
| `Rarity` | `"Uncommon"` (2★) |
| `BasePower` | `28` |
| `Price` (`PigEconomyConfig.PigPrices`) | `450` coins |
| `ObtainMethod` | `"Shop / Breeding"` |
| `Growth` | `5m 38s` Juvenile / `15m` Adult |
| `ModelReference` | `"P002"` |
| `AnimationProfile` | `"StandardPigLegacy"` |
| `IsObtainable` / `BreedingEnabled` | `true` / `true` |

---

## Blender 5.3 Asset Inventory (`assets/pigs/SpottedMochaPig/`)
Built 1:1 on the unified `P001` v2 topology & 24-bone rig (`assets/pigs/NormalPig/` left completely untouched), styled to match Option C (`C: Spotted Mocha`) using `tools/blender-skills` (`blender-core`, `blender-pbr-materials`, `blender-texture-baking`, `blender-asset-qa`, `blender-export-pipelines`, `blender-rendering`).

- **Lookdev Design (Option C — Spotted Mocha)**:
  - Rich dark espresso-brown base coat (readable under both Roblox Day & Night lighting, no crushed pure black), warm chestnut-brown forehead and left eye/cheek spots, creamy-tan left ear cap and lobed back/flank saddle with chestnut rump accent, dusty-rose mocha snout with recessed cocoa-berry nostrils, glossy dark espresso button eyes with clear catchlights, and dark chocolate hooves.
  - 3D Object-coordinate + Face-Corner Color Attributes baked seamlessly across UV seams at 2K via Cycles OPTIX.
- **Scripts (tracked)**:
  - `assets/pigs/SpottedMochaPig/scripts/build_spotted_mocha_pig.py` — Builds `SpottedMochaPig_Mesh` (`M_SpottedMochaPig_Lookdev`) & `SpottedMochaPig_Armature` from unified `P001` v2 geometry/rig with Option C coat shader.
  - `assets/pigs/SpottedMochaPig/scripts/qa_bake_export_render.py` — 2K OPTIX PBR bake, `M_SpottedMochaPig_Baked` wiring, `qa_check.py` / `rig_check.py` / `loop_check.py` QA, `.glb`/`.fbx` export + fresh-scene re-import verification, and Cycles studio renders.
  - `assets/pigs/SpottedMochaPig/scripts/export_roblox_clips.py` — Exports Blender 5.3 actions (`Idle`, `Walk`, `HappyHop`) to compact Roblox `KeyframeSequence` JSON (`01_Idle`, `02_Walk`, `06_HappyJump`).
- **Baked 2K PBR Textures (tracked, `2048×2048`)**:
  - `assets/pigs/SpottedMochaPig/textures/T_SpottedMochaPig_Color.png` (`464,453` B, sRGB)
  - `assets/pigs/SpottedMochaPig/textures/T_SpottedMochaPig_Roughness.png` (`942,332` B, Non-Color)
  - `assets/pigs/SpottedMochaPig/textures/T_SpottedMochaPig_Normal.png` (`171,114` B, Non-Color OpenGL)
  - `assets/pigs/SpottedMochaPig/textures/T_SpottedMochaPig_AO.png` (`1,629,574` B, Non-Color)
- **Renders & Verification Captures (tracked)**:
  - `assets/pigs/SpottedMochaPig/renders/SpottedMochaPig_Hero_34.png` (`1280×1280` Cycles OPTIX 3/4 hero)
  - `assets/pigs/SpottedMochaPig/renders/SpottedMochaPig_Ortho_4View_Render.png` (`1600×1600` 2×2 orthographic Cycles OPTIX)
  - `assets/pigs/SpottedMochaPig/renders/SpottedMochaPig_QA_ContactSheet.png` (3×2 Workbench QA contact sheet)
  - `assets/pigs/SpottedMochaPig/renders/SpottedMochaPig_Roblox_Playtest.jpg` (live Roblox Studio Playtest capture on Farm 1 showing Adult & Baby `P002`)
- **Exports**:
  - Tracked: `assets/pigs/SpottedMochaPig/exports/SpottedMochaPig_RobloxClips.json` (`56,372` B; `01_Idle`, `02_Walk`, `06_HappyJump`)
  - Local Binaries (gitignored): `SpottedMochaPig.blend` (`619,395` B), `exports/SpottedMochaPig.glb` (`3,581,104` B), `exports/SpottedMochaPig.fbx` (`2,707,724` B)

---

## QA & Verification Results

### Gate 1 — Blender Asset QA & Visual Review (Independent Verification)
- **`qa_check.py --profile roblox` & `--profile game`**: **PASS** (`0` errors, `0` warnings)
  - Geometry: `6,727` verts, `6,705` quads (`13,410` tris), `0` n-gons, `0` non-manifold/boundary issues, applied `scale = [1, 1, 1]`, REST `dims = 0.7535 × 1.3064 × 1.0000 m`, facing `-Y`, `ground_z = 0.0`.
  - UVs: Single `UVMap`, `0.0%` OOB, clean dilation margins with zero seam bleed or stretching.
- **`rig_check.py`**: **PASS** (`0` errors — `24` bones / `23` deform + `Root`, `0` unweighted, `0` `>4` influences, `0` root weights).
- **`loop_check.py`**: **PASS** on all 3 looping 30fps actions (`Idle` 1–60, `Walk` 1–32, `HappyHop` 1–40 — all `loops: true`, `0` pops, `0` hitches).
- **Export Re-Import**: Fresh-scene `.glb` and `.fbx` re-import verified (`13,410` tris, `24` bones, `scale = 1.0`, `3` actions, `M_SpottedMochaPig_Baked` with 2K textures).

### Gate 2 — Roblox Studio Integration & Live Playtest
- **Template Parity (`ServerStorage.AssetTemplates.Pigs.Uncommon.P002`)**:
  - `scale = 3.05`, `bbox = 2.298 × 3.050 × 3.984` studs, `minY = 0.000037`, `24` bones (100% name & rest-pose match to `P001`), `SpottedMochaPig_MeshMotor6D`, `AnimationController` + `Animator`, `AnimSaves` (`01_Idle`, `02_Walk`, `06_HappyJump`), `GroundOffsetFromMesh = (0, 0, 0)`, `SourceAssetId = 73684269690110`.
- **Modified Studio Scripts (6)**:
  1. `ReplicatedStorage.Shared.Config.PigBreedRegistry` — Added `P002` row, `modelRefs.P002`, `animProfiles.P002 = "StandardPigLegacy"`, `isObtainable` updated (`P001`, `P002`, `P023`).
  2. `ReplicatedStorage.Shared.Config.PigEconomyConfig` — Updated `PigPrices = { P001 = 200, P002 = 450 }`.
  3. `ServerScriptService.Pigs.PigBreedingService` — Updated `TIER_POOLS`: `Common = {"P001"}`, `Uncommon`..`Secret` = `{"P002"}`.
  4. `StarterPlayer.StarterPlayerScripts.UI.PigMarketUI` — Added `P002`-specific bilingual Shop description.
  5. `ServerScriptService.Services.AdminCommandService` — Updated `!givepig` usage text to `<P001|P002|P023>`.
  6. `ServerScriptService.Services.RewardsAndAdminService` — Updated breed comment to `P001/P002/P023`.
- **Live Playtest Results**:
  - Console output: **`0` errors**.
  - Registry & Previews: `OrderedIds = {"P001", "P002", "P023"}`, `ReplicatedStorage.Shared.PigPreviews = [P001, P002, P023]`, `PigTemplates.Find("SpottedMochaPig") = Uncommon.P002`.
  - Gameplay checks: Admin spawn, `GrowAllAdult` (exact `P001` parity: `2.70 × 3.25 × 4.05`, `minY = 3.166`), Baby growth (`Scale = 0.480`), Pigdex discovery (`Found = 2/3`, `P002 = true`), Lily's Shop live `BuyPig("P002", 1)` (`-450` coins), and active `Bone.Transform` animation (`6/7` sampled bones matching `P001`).
  - Saved to Roblox Cloud: **`version 391`**.

### Update 2026-12-07 — Full Pig Template & Animation Restoration (`version 400`)
- Reverted the rejected white-sclera eye experiment cleanly back to original glossy button eyes for `P001` & `P002` and restored all three pig templates + NPC templates under `ServerStorage.AssetTemplates` & `ServerStorage.MapAssetTemplates`:
  - `ServerStorage.AssetTemplates.Pigs.Common.P001` (`139692542491965`, `24` bones, `AnimSaves`: `01_Idle`, `02_Walk`, `06_HappyJump` with `3.05×` translation scale, `WalkMovedBones = 23/23`).
  - `ServerStorage.AssetTemplates.Pigs.Uncommon.P002` (`73684269690110`, `24` bones, `AnimSaves`: `01_Idle`, `02_Walk`, `06_HappyJump` with `3.05×` translation scale, `WalkMovedBones = 23/23`).
  - `ServerStorage.AssetTemplates.Pigs.Limited.P023_AeroMechaPig` (`74370098994140`, `bbox = 2.906 × 3.000 × 3.625` studs, `minY = 0.00000`, `36` bones, all `15` `AnimSaves` clips `01_Idle`..`15_JetLanding`, verified `WalkMovedBones = 36/36` and `JetTransformMovedBones = 36/36`).
  - `ServerStorage.MapAssetTemplates.VillageNPCs` (`FarmerBen`, `MayorHogwood`, `Lily`, `MrCelebration`).
- Playtest verified all 3 `PigPreviews` (`P001`, `P002`, `P023`) and `PigTemplates.Find` resolve to their real 3D MeshPart models (zero procedural fallback pigs) with active `Bone.Transform` playback and saved to Roblox Cloud (**`version 400`**).

---

## Pending Next Steps
- Continue expanding Uncommon / Rare / Epic pig breeds on top of the unified `P001` v2 mesh & 24-bone rig pipeline.
- Optional: Add extra shared actions (`04_Eat`, `05_Sleep`, `07_BodyShake`) across `P001` and `P002` `AnimSaves`.
