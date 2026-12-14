# Hand-off Log — Pippa NPC (Blender 5.3 Retopo, 2K PBR Paint, R15 Rig & IDLE Animation) — 2026-12-14

## 1. Status & Environment
- **Place**: `[BETA TEST] Raise a Piggy!` (`Place ID: 117448148254928`, `Universe ID: 10780225925`) — **Imported & Live in Studio (`TeamCreate`, Saved Version `649`)**.
- **Branch**: `DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)
- **Tooling**: Blender `5.3.0` (`NVIDIA GeForce RTX 5060 Ti` OPTIX GPU) + `tools/blender-skills/skills/` (`blender-core`, `blender-retopology-uv`, `blender-texture-baking`, `blender-pbr-materials`, `blender-character-rigging`, `blender-animation`, `blender-asset-qa`, `blender-export-pipelines`) + live Blender MCP viewport display.
- **Source Inputs**:
  - High-poly untextured sculpt: `NPCMODEL.fbx` (`1,500,000` tris, `749,948` verts, 0 UVs, 0 materials, 0 bones, `1.163m` tall)
  - Color reference: `assets/characters/concepts_v4/02_Pippa_Solo.jpg` (confirmed by user)

---

## 2. Summary of Changes & Pipeline

| Stage | Blender Skill Used | Output / Key Metrics |
|---|---|---|
| 1. Retopology & UV | `blender-retopology-uv` (`auto_retopo.py`, `uv_pack.py`, `texel_density.py`) | Decimated `1,500,000` → **`18,000` tris** (`8,948` verts, `0` n-gons, watertight `0` boundary/non-manifold edges, `1` UV map in `0..1`, `766.7 px/m`, spread `1.0`) |
| 2. High→Low Bake | `blender-texture-baking` (`bake_maps.py`, OPTIX GPU) | Baked 2K OpenGL Normal (`T_Pippa_N.png`), AO (`T_Pippa_AO.png`), Curvature (`T_Pippa_CURV.png`) from 1.5M sculpt (`extrusion=0.012m`, 64 samples, 16px margin) |
| 3. 2K PBR Paint & Wiring | `blender-pbr-materials` (`build_pbr_material.py`) | Generated 2K `T_Pippa_BC.png` (sRGB), `T_Pippa_R.png`, `T_Pippa_M.png`, `T_Pippa_ORM.png` via landmark-calibrated front projection (`02_Pippa_Solo.jpg` with foreground dilation + BVHTree front depth occlusion) seamlessly blended with 360° semantic paint (knitted pink piggy beanie & gingham bow, honey-peach hair & twin pigtails with pink ribbons, glossy anime eyes, warm cream puff-sleeve blouse, metallic gold bell/buttons/buckles `M=0.90–0.92, R=0.22–0.24`, pink pinafore dress & piggy pocket, 360° cream ruffled underskirt hem, cognac crossbody satchel & diagonal strap front+back, 360° pink/cream striped socks, chestnut buckled boots) |
| 4. R15 + Secondary Rig | `blender-character-rigging` (`bind_mesh.py`, `rig_check.py`, `stress_poses.py`) | Built `Pippa_Rig` (`21` bones total: non-deforming `Root` at origin + `HumanoidRootNode`, all 15 Roblox R15 deform bones, plus symmetric `Pigtail.L/R` & `PigEar.L/R` bounce bones); refined chibi weights (rigid face/head, isolated arms vs satchel/skirt) and verified spike-free on extreme stress poses |
| 5. Looping IDLE Animation | `blender-animation` (`loop_check.py`) | Authored Blender 5.3 Slotted Action `Pippa_Idle` (`90`-frame seamless loop `1..91` @ `30 FPS` = `3.0s`, `QUATERNION` rotations, 0 scale keys, NLA track `CLIP_Idle`): relaxed natural shopkeeper stance, gentle chest breathing & cozy weight sway with planted boots, curious head tilt/glance, and delayed secondary bounce on pigtails & floppy pig ears |
| 6. QA, Export & Live View | `blender-asset-qa` (`qa_check.py`, `review_shots.py`), `blender-export-pipelines` (`export_asset.py`) | Exported `Pippa.blend` (packed textures + Studio Lookdev), `Pippa.glb` (`roblox_gltf`), `Pippa_Idle.fbx` (`roblox`), rendered contact sheets, and appended animated `Pippa` + `Pippa_Rig` directly into the user's live Blender viewport playing `Pippa_Idle` in `MATERIAL` preview |

---

## 3. File Paths

### Tracked in Git (`DrNeet-DEV`)
- Scripts:
  - `assets/characters/Pippa/scripts/step1_retopo_uv.py`
  - `assets/characters/Pippa/scripts/step2_bake.py`
  - `assets/characters/Pippa/scripts/step3_paint_pbr.py`
  - `assets/characters/Pippa/scripts/step4_rig.py`
  - `assets/characters/Pippa/scripts/step5_animate_idle.py`
  - `assets/characters/Pippa/scripts/step6_qa_export_render.py`
  - `assets/characters/Pippa/scripts/export_roblox_clip.py`
- 2K PBR Textures (`2048×2048` PNG):
  - `assets/characters/Pippa/textures/T_Pippa_BC.png` (sRGB Base Color)
  - `assets/characters/Pippa/textures/T_Pippa_N.png` (Non-Color OpenGL Normal)
  - `assets/characters/Pippa/textures/T_Pippa_R.png` (Non-Color Roughness)
  - `assets/characters/Pippa/textures/T_Pippa_M.png` (Non-Color Metallic)
  - `assets/characters/Pippa/textures/T_Pippa_AO.png` (Non-Color AO)
  - `assets/characters/Pippa/textures/T_Pippa_CURV.png` (Non-Color Curvature)
  - `assets/characters/Pippa/textures/T_Pippa_ORM.png` (Non-Color glTF ORM)
- Visual Verification Renders:
  - `assets/characters/Pippa/renders/Pippa_Turnaround.png` (2×2 Front / 3/4 / Side / Back)
  - `assets/characters/Pippa/renders/Pippa_Idle_Sheet.png` (3×2 IDLE loop frames `1, 16, 31, 46, 61, 76`)
  - `assets/characters/Pippa/renders/Pippa_QA_Wire.png` (2×2 Wireframe QA sheet)
  - `assets/characters/Pippa/renders/Pippa_RobloxStudio_FullBody.jpg` (Full-body Studio verification in front of PIG SHOP)
  - `assets/characters/Pippa/renders/Pippa_RobloxStudio_BehindStall.jpg` (Installed behind PIG SHOP wooden counter)
- Local Roblox Clip JSON (gitignored or inside `export/`):
  - `assets/characters/Pippa/export/Pippa_Idle_RobloxClip.json` (`31` frames, `19` deform bones, `43.5 KB`)

### Local Heavy Binaries (Gitignored per `.gitignore`)
- `assets/characters/Pippa/Pippa.blend` (`13.26 MB`, packed 2K textures + `Pippa_Idle` + Studio lighting)
- `assets/characters/Pippa/export/Pippa.glb` (`12.69 MB`, `roblox_gltf` preset)
- `assets/characters/Pippa/export/Pippa_Idle.fbx` (`10.94 MB`, `roblox` preset with embedded textures)

---

## 4. QA & Verification Results
- **`qa_check.py --profile roblox`**: **PASS** (`errors: []`, `warnings: []`, `18,000 tris`, `0 ngons`, `0 boundary_edges`, `0 nonmanifold_edges`, `0 duplicate_verts`, `0 unweighted_verts`, `0 verts_over_4_influences`, `uv_maps: 1`, `uv_oob_pct: 0.0`, `ground_z: 0.0002`)
- **`qa_check.py --profile game`**: **PASS** (`errors: []`, `warnings: []`)
- **`rig_check.py --profile roblox`**: **PASS** (`errors: []`, `21` bones / `19` deform, `r15_missing: []`, `unweighted: 0`, `over_4: 0`, `weights_on_root: 0`, `weights_on_nondeform: 0`; accepted warning: `~2` sampled asymmetric vertices due to Pippa's intentionally asymmetric left-hip crossbody satchel)
- **`loop_check.py` (`Pippa_Idle`, frames `1..91`)**: **PASS** (`loops: true`, `pops: []`, `hitches: []`)
- **Binary `.glb` Inspection (`Pippa.glb`)**: `COLOR_0: ABSENT`, `meshes: 1`, `tris: 18,000`, `materials: 1`, `images: 3`, `skins: 1`, `animations: ["Pippa_Idle"]`
- **FBX Round-Trip (`Pippa_Idle.fbx`)**: Re-imported cleanly into empty scene — `Pippa_Rig` scale `[1.0, 1.0, 1.0]`, `21` bones, `8,948` verts, `1` action preserved.
- **Visual Verification**: Verified via `Pippa_Turnaround.png`, `Pippa_Idle_Sheet.png`, `Pippa_QA_Wire.png`, deformation stress renders (`f01, f10, f20, f50`), and live Blender MCP `look` viewport capture.

---

## 5. Roblox Studio Integration (`version 649`)
- **Open Cloud Upload** (`creator.userId = "124810140"`, `1` upload total, `Approved` & `Active`):
  - **Model Asset ID**: `113642187927328` (`Pippa_NPC_Rigged`, from `Pippa.glb`)
  - **MeshId**: `rbxassetid://120878435933690` (`1` unified skinned `MeshPart`, `19` deform `Bone` instances)
  - **Auto-generated PBR Texture Asset IDs (`SurfaceAppearance`)**:
    - `ColorMap` & `TextureID`: `rbxassetid://94458077312200`
    - `NormalMap`: `rbxassetid://108450601757117`
    - `RoughnessMap`: `rbxassetid://76091430682848`
    - `MetalnessMap`: `rbxassetid://125022875803126`
- **Studio Instance Paths**:
  - Live Plaza NPC: `Workspace.World.FarmWorld.HappyPigValley.CommunityPlaza.VillageNPCs.PigShop`
  - Synced Template Cache: `ServerStorage.MapAssetTemplates.VillageNPCs.PigShop`
- **Repairs & Gameplay Wiring (`rbx-import-asset` Step 5)**:
  - **Scale**: Rescaled from `1.1626` studs (`1 m = 1 stud` import default) → **`5.75` studs tall** (`3.34 × 5.75 × 2.23` studs), grounded cleanly on the Plaza floor (`MinY = 10.7712`) so Pippa's head, gold bell, and piggy pocket frame clearly above the wooden `PIG SHOP` counter.
  - **Anchoring & Orientation**: Anchored `Pippa` (`MeshPart`) and invisible `HumanoidRootPart` (`PrimaryPart`), facing straight out toward customers in front of the stall (`LookVector = [0.959, 0, -0.282]`, satchel bag verified on Pippa's left hip and gingham bow on left forehead — zero mirroring).
  - **Textures & Color**: Verified all 4 `SurfaceAppearance` maps survived intact; set `MeshPart.TextureID = ColorMap` and `Color = (1, 1, 1)`.
  - **Dialogue, Nametag & Live IDLE Animation**:
    - Transferred `VillageDialogue` `ProximityPrompt` (`เปิดร้านขายหมู` / `Pippa - ร้านขายหมู (Pig Shop)`) + cloned `NPCName` `BillboardGui` (`Pippa` / `PIG SHOP`) onto `HumanoidRootPart`.
    - Set `NPCId = "PigShop"`, `ImportedRig = true`, `PoseSeed = 3.56`, `GreetDuration = 2.4`.
    - Attached `ImportedClips/Idle` (`StringValue`, `31` seamless frames `0.0s..3.0s`, `19` bones) driven automatically by `NPCAnimationController` + `ImportedNPCMotion`.
- **Play-Mode Verification**:
  - Live Client bone telemetry over `0.85s`: `Head` rotated `10.04°`, `PigEar.L` bounced `7.30°`, `LeftUpperArm` breathed `6.07°`, `LowerTorso` swayed `0.0585` studs — `0` NPC script errors, `VillageDialogue` enabled.
- **Package Caveat**: `VillageNPCs.PigShop` was inserted as a linked package (`PackageLink` retained per `rbx-import-asset` Step 6); local repairs (scale, placement, `HumanoidRootPart`, `ImportedClips/Idle`) live on this place copy until either unlinked or published as a new package version.

---

## 6. Pending Next Steps
- Press **Publish to Roblox (`Alt + P`)** in Studio when ready to push `version 649` live to players.
- Optional: decide whether to keep `VillageNPCs.PigShop` as an unlinked local copy or publish the repaired model as a new package version.
- Ready to repeat the exact same pipeline for the remaining 4 Plaza NPCs (`Lily`, `MayorHogwood`, `MrCelebration`, `FarmerBen`) whenever you have their `.fbx` sculpts!
