# Hand-off: Cute 3D Normal Pig — Blender 5.3 Asset, Rig, Animations & PBR Pipeline (2026-12-06)

## Status
- **Roblox Place / Studio**: `[BETA TEST] HAPPY PIG FARM` (`Place ID: 117448148254928`, `Universe ID: 10780225925`, Studio `Edit` mode).
  - Uploaded `NormalPig_Stylized` to Roblox Cloud (**Asset ID: `123426813723348`**, `Approved & Active`, SurfaceAppearance maps: Color `124945088037542`, Roughness `81992423239185`, Normal `123202038323203`).
  - Installed as the new base **`P001`** (`ServerStorage.AssetTemplates.Pigs.Common.P001`) with `scale = 3.05` (`bbox = 2.30 × 3.05 × 3.98` studs, `minY = 0.0000`, `24` bones, `AnimSaves`: `01_Idle`, `02_Walk`, `06_HappyJump`).
  - Removed **`P021`** (`Ninja Pig`) and **`P022`** (`Mecha Titan Pig`) from templates, registry, breeding/gacha/economy/growth configs, and UI — leaving ONLY **`P001` (หมูชมพู / Common base)** and **`P023` (หมูหุ่นรบเจ็ต / Limited)**.
- **Repository**: Added reproducible Blender 5.3 scripts (including `export_roblox_clips.py`), 2K PBR textures, and renders under `assets/pigs/NormalPig/` (heavy `.blend`, `.glb`, `.fbx` binaries are generated locally and respected by `.gitignore`).

## Summary of Changes
Built the complete game-ready stylized 3D **Normal Pig** character asset in Blender 5.3 matching the 6-view reference pack (`assets/pigs/references/NormalPig/`) using `tools/blender-skills` (`blender-core`, `blender-retopology-uv`, `blender-pbr-materials`, `blender-character-rigging`, `blender-animation`, `blender-texture-baking`, `blender-asset-qa`, `blender-export-pipelines`, `blender-rendering`).

### Asset Inventory (`assets/pigs/NormalPig/`)
- **Scripts (tracked)**:
  - `assets/pigs/NormalPig/scripts/build_normal_pig.py` — Procedural/bmesh stylized 3D pig mesh (`NormalPig_Mesh`), SLIM UVs, bake-ready lookdev material (`M_NormalPig_Lookdev`), and hidden aligned `References` collection.
  - `assets/pigs/NormalPig/scripts/rig_and_animate_normal_pig.py` — 24-bone quadruped game armature (`NormalPig_Armature`), clean normalized skin weights, and 3 looping 30 fps actions (`Idle`, `Walk`, `HappyHop`) via Blender 5.3 Action/slot/channelbag API + NLA tracks.
  - `assets/pigs/NormalPig/scripts/qa_bake_export_render.py` — 2K OPTIX GPU PBR bake, `M_NormalPig_Baked` wiring, `qa_check.py` validation, `.glb`/`.fbx` export + fresh-scene re-import verification, and Cycles studio renders.
  - `assets/pigs/NormalPig/scripts/export_roblox_clips.py` — Exports Blender 5.3 actions (`Idle`, `Walk`, `HappyHop`) to compact Roblox `KeyframeSequence` JSON (`01_Idle`, `02_Walk`, `06_HappyJump`).
- **Baked 2K PBR Textures (tracked)**:
  - `assets/pigs/NormalPig/textures/T_NormalPig_Color.png` (`2048×2048`, sRGB, `145.2 KB`)
  - `assets/pigs/NormalPig/textures/T_NormalPig_Roughness.png` (`2048×2048`, Non-Color, `926.8 KB`)
  - `assets/pigs/NormalPig/textures/T_NormalPig_Normal.png` (`2048×2048`, Non-Color, `167.9 KB`)
  - `assets/pigs/NormalPig/textures/T_NormalPig_AO.png` (`2048×2048`, Non-Color, `1,602.0 KB`)
- **Renders (tracked)**:
  - `assets/pigs/NormalPig/renders/NormalPig_Hero_34.png` (`1280×1280` Cycles OPTIX)
  - `assets/pigs/NormalPig/renders/NormalPig_Ortho_4View_Render.png` (`1600×1600` 2×2 Front/Side/Top/Bottom Cycles OPTIX)
  - `assets/pigs/NormalPig/renders/NormalPig_Rig_Poses.png` (`Idle` / `Walk` / `HappyHop` pose proof)
  - `assets/pigs/NormalPig/renders/NormalPig_QA_ContactSheet.png` (3×2 Workbench review via `review_shots.py`)
- **Local Binaries (gitignored)**:
  - `assets/pigs/NormalPig/NormalPig.blend` (final rigged, animated, baked PBR scene)
  - `assets/pigs/NormalPig/NormalPig_Mesh.blend` (clean pre-rig mesh scene)
  - `assets/pigs/NormalPig/exports/NormalPig.glb` (`3,060.9 KB` — embedded 2K PBR + 24 bones + 3 actions)
  - `assets/pigs/NormalPig/exports/NormalPig.fbx` (`2,263.0 KB` — 24 bones + 3 actions)

## QA & Verification Results
- **`qa_check.py` (`game` & `roblox` profiles)**: **`pass: true`, 0 errors, 0 warnings**
  - Geometry: `5,628` verts, `5,606` quads (`11,212` tris), `0` n-gons, `0` non-manifold/flipped/z-fighting/floating/duplicate/enclosed issues.
  - Bounds & Scale: `0.7535 × 1.3064 × 1.0000 m`, applied scale `(1, 1, 1)`, facing `-Y`, hoof soles at exact `Z = 0.0`.
  - UVs: Single `UVMap`, `0.0%` OOB, `0` zero-area faces, `0.11%` coarse overlap, `55.3%` coverage.
- **Rig & Animation QA**:
  - `rig_check.py`: `pass: true`, `0` errors (`24` bones: `Root` + `23` deform; `0` unweighted verts; `0` verts `>4` influences; `0` unnormalized; eyes weighted 100% rigid to `Head`).
  - `loop_check.py`: All 3 clips loop cleanly (`loops: true`, `0` pops, `0` hitches) — `Idle` (`1–60`, 2.00s), `Walk` (`1–32`, 1.07s), `HappyHop` (`1–40`, 1.33s).
- **Export Re-Import Verification**:
  - Both `NormalPig.glb` and `NormalPig.fbx` re-imported into clean Blender 5.3 scenes confirming `11,212` tris, `24` bones at `(1, 1, 1)` scale, `M_NormalPig_Baked`, and all 3 animations (`Idle`, `Walk`, `HappyHop`).

## Roblox Studio Integration & Cleanup Summary
- **Asset Templates (`ServerStorage.AssetTemplates.Pigs`)**:
  - Replaced `Common/P001` with `NormalPig_Stylized` (`rbxassetid://123426813723348`), `bbox = (2.30, 3.05, 3.98)` studs, `minY = 0.0000`, `24` bones, `GroundOffsetFromMesh = (0,0,0)`, `AnimSaves` (`01_Idle` 31 kf, `02_Walk` 17 kf, `06_HappyJump` 21 kf).
  - Removed `Epic/P021` (`Ninja Pig`) and `Limited/P022_MechaTitanPig` (`Mecha Titan Pig`).
  - Preserved `Limited/P023_AeroMechaPig` (`AeroPig Mk-II` / หมูหุ่นรบเจ็ต).
- **Scripts Updated in Studio**:
  - `ReplicatedStorage.Shared.Config.PigBreedRegistry` (`OrderedIds = {"P001", "P023"}`)
  - `ReplicatedStorage.Shared.Config.PigGrowthConfig` (removed `P021` override)
  - `ReplicatedStorage.Shared.Config.PigEconomyConfig` (cleared removed breed `BaseOverrides`)
  - `ReplicatedStorage.Shared.Config.PigBreedingConfig` (cleared dead `SecretRecipes` referencing removed breeds)
  - `ServerScriptService.Pigs.PigBreedingService` (cleaned `TIER_POOLS` to `P001`)
  - `ServerScriptService.Services.FestivalGachaService` (removed `P021` from `POOLS`)
  - `ServerScriptService.Services.AdminCommandService` (updated `!givepig` usage to `<P001|P023>`)
  - `StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI` (ordered via `OrderedIds`, highlighted `P023` as `[Jet]`)
  - `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (removed `P021` Ninja tag block)
- **Live Playtest Verification**:
  - `OrderedIds = P001, P023` and `PigPreviews = P001, P023`.
  - Both Adult and Juvenile `P001` pigs spawned on Farm 1 using `NormalPig_Mesh`, walked & played with active `Bone.Transform` animation updates, `0` console errors.
  - Visually verified `P001` side-by-side with `P023` in Roblox lighting (matching scale, facing `-Z`, grounded soles, crisp baked PBR).

- **Additional World Cleanup**:
  - Removed all `1,140` legacy procedural sphere bush/daisy parts (`BushLeaf`, `BushHighlight`, `DaisyPetal`, `DaisyCore`) — `660` parts across `Workspace.World.FarmPlots.Farm 1..6.Decorations.YardBeautification` and `480` parts in `ServerStorage.SeasonPresets.Default.Decorations`.
  - Disabled `Art.FlowerCluster` in `ServerScriptService.World.WorldArt` so world rebuilds never re-spawn the legacy sphere bushes.
  - Removed `13` overhanging/floating `SnowDriftMound` instances on steep cliff edges/slopes (including `PerimeterDrift_15` intersecting `CuteSnowman_7` at `(-47.0, 11.1, -134.2)`) from both `SeasonOverlay_Christmas.SnowDrifts` and `ServerStorage.SeasonPresets`.
  - Saved to Roblox Cloud (`version 343`).

## Update 2026-12-07 — Front Leg & Shoulder Smoothness Polish (`v2`)

### Root Causes Fixed
1. **Protruding Front-Leg Cylinder Cap (`build_normal_pig.py`)**: Previously the front leg cylinder flared outward (`x_shift = +0.028`) to `|x| = 0.286` at `z_top = 0.400`, sticking ~8 cm outside the tapering front chest wall (`|x| ≈ 0.204`) and forming sharp `60°–94.1°` horizontal shoulder ledges and neck creases.
2. **Coarse Leg Topology**: Upgraded `_BodyHead_Low` Quadriflow target from `1,650` to `2,800` quads, added a rounded chest/brisket transition volume, curved the upper front leg inward/backward into a recessed dome inside the torso, applied a fine voxel remesh (`0.0065` / `0.0062`) + smile-safe localized smooth + length-weighted `CORRECTIVE_SMOOTH` (`6` iterations). Max outer front-shoulder edge dihedral angle dropped from **`94.1°`** down to **`34.3°`** (53 sharp edges >31.5° → 8).
3. **Shoulder Skinning Pinch (`rig_and_animate_normal_pig.py`)**: Added smooth upper-shoulder/hip weight falloff (transferring `Leg_FL/FR_Upper` weight above `z = 0.245..0.385` into `Chest`/`Spine` and `Leg_BL/BR_Upper` into `Pelvis`) plus a 4-iteration topological Laplacian weight-smoothing pass on the body island before X-symmetry mirroring and 4-influence normalization. Verified wrinkle-free deformation in a macro raking-light Walk mid-stride close-up.

### Updated Asset & Roblox Studio Status
- **Blender Skills Used**: `blender-core`, `blender-sculpting`, `blender-retopology-uv`, `blender-character-rigging`, `blender-texture-baking`, `blender-asset-qa`, `blender-export-pipelines`. Also added the mandatory Blender Skills rule to `GEMINI.md`.
- **Geometry & QA (`qa_check.py` `game` & `roblox`)**: `pass: true`, `0` errors, `0` warnings — `6,727` verts, `6,705` quads (`13,410` tris), `0` n-gons/non-manifold/boundary/degenerate/unweighted/>4-influence verts, `0.0%` UV OOB, `55.4%` coverage, `dims = 0.7535 × 1.3064 × 1.0000 m`.
- **Re-baked 2K PBR & Exports**:
  - `assets/pigs/NormalPig/textures/T_NormalPig_{Color,Roughness,Normal,AO}.png` (2K OPTIX)
  - `assets/pigs/NormalPig/exports/NormalPig.glb` (`3,151.5 KB`, re-import verified: `13,410` tris, `24` bones, `3` actions)
  - `assets/pigs/NormalPig/exports/NormalPig.fbx` (`2,355.5 KB`, re-import verified)
  - `assets/pigs/NormalPig/exports/NormalPig_RobloxClips.json` (`56,372` bytes)
  - Updated studio renders (`NormalPig_Hero_34.png`, `NormalPig_Ortho_4View_Render.png`, `NormalPig_Rig_Poses.png`, `NormalPig_QA_ContactSheet.png`)
- **Roblox Studio (`[BETA TEST] HAPPY PIG FARM`, Place ID `117448148254928`)**:
  - Uploaded `NormalPig_Stylized_v2` via Open Cloud (**Asset ID: `139692542491965`**, `Approved & Active`; MeshId `rbxassetid://74288157047586`; SurfaceAppearance Color `109229419846194`, Roughness `138282558134904`, Normal `123785971042480`, Metalness `79480685241473`).
  - Swapped into `ServerStorage.AssetTemplates.Pigs.Common.P001` at exact `scale = 3.05` (`bbox = 2.298 × 3.050 × 3.984` studs, `minY = 0.00004`, `24` bones, `Motor6D`, `AnimSaves`: `01_Idle`, `02_Walk`, `06_HappyJump`, `SourceAssetId = 139692542491965`).
  - Playtest verified live Adult & Juvenile `P001` spawns on Farm 1 using `rbxassetid://74288157047586` with `0` console errors; saved to Roblox Cloud (**`version 349`**).

## Pending Next Steps
- Create new pig breed variants using `NormalPig.blend` (`P001` v2) as the unified base mesh/rig.
- Optional: Add extra `P001` actions (`04_Eat`, `05_Sleep`, `07_BodyShake`) to `AnimSaves`.
