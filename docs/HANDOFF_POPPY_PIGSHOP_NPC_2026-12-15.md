# Hand-off Log — Poppy Pig Shop NPC (Blender 5.3 Retopo, 2K PBR Bake, R15 Rig, IDLE Animation & Roblox Studio Integration) — 2026-12-15

## 1. Status & Environment
- **Place**: `[BETA TEST] Raise a Piggy!` (`Place ID: 117448148254928`, `Universe ID: 10780225925`) — **Imported, Verified in Play Mode & Saved to Studio (`TeamCreate`, Saved Version `686`)**.
- **Branch**: `DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)
- **Tooling**: Blender `5.3.0` (`NVIDIA GeForce RTX 5060 Ti` OPTIX GPU) + `tools/blender-skills/skills/` (`blender-core`, `blender-retopology-uv`, `blender-texture-baking`, `blender-pbr-materials`, `blender-character-rigging`, `blender-animation`, `blender-asset-qa`, `blender-export-pipelines`) + Roblox Studio MCP (`rbx-import-asset`, `open_cloud_invoke`, `insert_asset`).
- **Source Input**:
  - `Poppy.fbx` (`121.9 MB`, `1,499,884` tris, `749,890` verts, `4096×4096` packed PBR textures, `0` bones, `0` animations, `0.6765 × 0.4522 × 1.1632 m`).

---

## 2. Summary of Blender 5.3 Pipeline

| Stage | Blender Skill Used | Output / Key Metrics |
|---|---|---|
| 1. Retopology, Fold-Over Unfold & UV | `blender-retopology-uv` (`auto_retopo.py`, `uv_pack.py`, `texel_density.py`) | Decimated `1,499,884` → **`17,956` tris** (`8,929` verts, `0` n-gons, watertight `0` boundary / `0` non-manifold edges), unfolded all `80` decimate fold-over triangles (eliminating front-skirt & hair artifacts), unwrapped clean `0..1` UV atlas (`794.3 px/m`, `spread: 1.11`, `uv_overlap_pct: 0.12%`). |
| 2. 2K PBR Bake & Material | `blender-texture-baking` (`bake_maps.py`, OPTIX GPU), `blender-pbr-materials` (`build_pbr_material.py`) | Baked 2K `T_Poppy_BC.png` (sRGB), `T_Poppy_N.png` (OpenGL tangent), `T_Poppy_R.png`, `T_Poppy_M.png`, `T_Poppy_AO.png`, `T_Poppy_ORM.png` from `Poppy.fbx`'s 4K PBR maps + 1.5M sculpted detail (`extrusion = 0.004 m`, `64` samples, `16 px` margin); wired `M_Poppy` (`Specular IOR Level = 0.45`, `Normal Strength = 0.85`). |
| 3. R15 + Secondary Rig | `blender-character-rigging` (`bind_mesh.py`, `rig_check.py`, `stress_poses.py`) | Built `Poppy_Rig` (`21` bones: non-deforming `Root` at origin + `HumanoidRootNode`, all 15 Roblox R15 deform bones, plus symmetric `Pigtail.L/R` & `PigEar.L/R`); refined chibi weights (rigid face/head, satchel & skirt isolated from arms, strict `<= 4` normalized influences via Data API); verified spike-free on extreme stress poses. |
| 4. Seamless Looping IDLE | `blender-animation` (`loop_check.py`) | Authored Blender 5.3 Slotted Action `Poppy_Idle` (`90`-frame loop `1..91` @ `30 FPS` = `3.0s`, `QUATERNION` rotations, `0` scale keys, NLA track `CLIP_Idle`): relaxed shopkeeper stance clearing left-hip satchel, gentle chest breathing & cozy weight sway with grounded boots, curious head tilt/glance, and delayed secondary bounce on pigtails & floppy pig ears. |
| 5. QA & Multi-Format Export | `blender-asset-qa` (`qa_check.py`, `review_shots.py`), `blender-export-pipelines` (`export_asset.py`) | Exported `Poppy.blend` (packed 2K textures + Studio lighting), `Poppy.glb` (`roblox_gltf`, `12.96 MB`), `Poppy_Idle.fbx` (`roblox`, `11.88 MB`), and `Poppy_Idle_RobloxClip.json` (`31` frames, `19` bones, `43.8 KB`). |

---

## 3. File Paths

### Tracked in Git (`DrNeet-DEV`)
- Scripts:
  - `assets/characters/Poppy/scripts/step1_retopo_uv.py`
  - `assets/characters/Poppy/scripts/step2_bake_pbr.py`
  - `assets/characters/Poppy/scripts/step3_rig.py`
  - `assets/characters/Poppy/scripts/step4_animate_idle.py`
  - `assets/characters/Poppy/scripts/step5_qa_export_render.py`
- 2K PBR Textures (`2048×2048` PNG):
  - `assets/characters/Poppy/textures/T_Poppy_BC.png` (sRGB Base Color)
  - `assets/characters/Poppy/textures/T_Poppy_N.png` (Non-Color OpenGL Normal)
  - `assets/characters/Poppy/textures/T_Poppy_R.png` (Non-Color Roughness)
  - `assets/characters/Poppy/textures/T_Poppy_M.png` (Non-Color Metallic)
  - `assets/characters/Poppy/textures/T_Poppy_AO.png` (Non-Color AO)
  - `assets/characters/Poppy/textures/T_Poppy_ORM.png` (Non-Color glTF ORM)
- Roblox Runtime Clip JSON:
  - `assets/characters/Poppy/export/Poppy_Idle_RobloxClip.json` (`31` frames, `0.0s..3.0s`, `19` bones)
- Visual Verification Renders:
  - `assets/characters/Poppy/renders/Poppy_Turnaround.png` (2×2 Front / 3/4 / Side / Back)
  - `assets/characters/Poppy/renders/Poppy_Idle_Sheet.png` (3×2 IDLE loop frames `1, 16, 31, 46, 61, 76`)
  - `assets/characters/Poppy/renders/Poppy_QA_Wire.png` (2×2 Wireframe QA sheet)
  - `assets/characters/Poppy/renders/Poppy_RobloxStudio_BehindStall.jpg` (Edit-mode verification behind `PIG SHOP` stall)
  - `assets/characters/Poppy/renders/Poppy_RobloxStudio_PlayMode.jpg` (Live Play-mode IDLE verification behind `PIG SHOP` counter)

### Local Heavy Binaries (Gitignored per `.gitignore`)
- `assets/characters/Poppy/Poppy.blend` (`14.85 MB`, packed textures + `Poppy_Idle`)
- `assets/characters/Poppy/export/Poppy.glb` (`12.96 MB`, `roblox_gltf`)
- `assets/characters/Poppy/export/Poppy_Idle.fbx` (`11.88 MB`, `roblox`)

---

## 4. Blender QA & Verification Results
- **`qa_check.py --profile roblox`**: **PASS** (`errors: []`, `17,956 tris`, `8,929 verts`, `0 ngons`, `0 boundary_edges`, `0 nonmanifold_edges`, `0 duplicate_verts`, `0 unweighted_verts`, `0 verts_over_4_influences`, `uv_maps: 1`, `uv_oob_pct: 0.0`, `uv_overlap_pct: 0.12%`, `ground_z: 0.0002`; 1 accepted minor warning: `3` hidden back-to-back tri pairs inside hollow skirt rim).
- **`qa_check.py --profile game`**: **PASS** (`errors: []`).
- **`rig_check.py --profile roblox`**: **PASS** (`errors: []`, `warnings: []`, `21` bones / `19` deform, `r15_missing: []`, `unweighted: 0`, `over_4: 0`, `not_normalized: 0`, `weights_on_root: 0`, `weights_on_nondeform: 0`, `asymmetric_verts_sampled: 0`).
- **`loop_check.py` (`Poppy_Idle`, frames `1..91`)**: **PASS** (`loops: true`, `pops: []`, `hitches: []`).
- **Binary `.glb` Check (`Poppy.glb`)**: `COLOR_0: ABSENT`, `13,594,444` bytes, `meshes: 1`, `tris: 17,956`, `materials: 1`, `images: 3`, `skins: 1`, `animations: ["Poppy_Idle"]`.
- **FBX Round-Trip (`Poppy_Idle.fbx`)**: Re-imported cleanly into empty scene — `Poppy_Rig` scale `[1.0, 1.0, 1.0]`, `21` bones, `8,929` verts, `1` action preserved.

---

## 5. Roblox Studio Integration (`Saved Version 686`)
- **Open Cloud Upload** (`creator.userId = "124810140"`, `1` upload total, `Approved` & `Active`):
  - **Model Asset ID**: `78814698577586` (`Poppy_PigShop_NPC_Rigged`, from `Poppy.glb`)
  - **MeshId**: `rbxassetid://128130303249849` (`1` unified skinned `MeshPart` `Poppy`, `19` deform `Bone` instances)
  - **Auto-generated PBR Texture Asset IDs (`SurfaceAppearance`)**:
    - `ColorMap` & `TextureID`: `rbxassetid://133132310329702`
    - `NormalMap`: `rbxassetid://117768414509689`
    - `RoughnessMap`: `rbxassetid://83899721824884`
    - `MetalnessMap`: `rbxassetid://94967909629444`
- **Studio Instance Paths**:
  - Live Plaza Pig Shop NPC: `Workspace.World.FarmWorld.HappyPigValley.CommunityPlaza.VillageNPCs.PigShop`
  - Synced Template Cache: `ServerStorage.MapAssetTemplates.VillageNPCs.PigShop`
- **Repairs & Gameplay Wiring (`rbx-import-asset` Step 5)**:
  - **Scale**: Rescaled from `1.1626` studs (`1 m = 1 stud` import default) → **`5.75` studs tall** (`3.32 × 5.75 × 2.23` studs), grounded cleanly on the Plaza floor (`MinY = 10.7712`, `0` overlaps with stall counter).
  - **Anchoring & Orientation**: Anchored `Poppy` (`MeshPart`) and invisible `HumanoidRootPart` (`PrimaryPart`), facing straight toward customers in front of the `PIG SHOP` stall (`LookVector = [0.9593, 0, -0.2823]`; verified satchel on left hip and beanie bow on left forehead — zero mirroring).
  - **Textures & Color**: Verified all 4 `SurfaceAppearance` PBR maps survived intact; set `MeshPart.TextureID = ColorMap` and `Color = (1, 1, 1)`.
  - **Display Name, Prompt & Live IDLE Animation**:
    - Kept existing in-game Pig Shop identity `"Pippa"` per user confirmation (`NPCName` BillboardGui `"Pippa"` / `"PIG SHOP"`, `VillageDialogue` `ProximityPrompt` `"เปิดร้านขายหมู"` / `"Pippa - ร้านขายหมู (Pig Shop)"`).
    - Set attributes: `NPCId = "PigShop"`, `ImportedRig = true`, `PoseSeed = 3.56`, `GreetDuration = 2.4`.
    - Attached `ImportedClips/Idle` (`StringValue`, `31` seamless frames `0.0s..3.0s`, `19` bones) driven automatically by `NPCAnimationController` + `ImportedNPCMotion`.
- **Play-Mode Verification**:
  - Live Client bone telemetry over `1.0s`: `Head` rotated `5.84°`, `UpperTorso` `4.17°`, `LowerTorso` `2.87°` + `0.0333 studs` sway, `LeftUpperArm` `7.99°`, `RightUpperArm` `8.48°`, `PigEar.L` bounced `15.67°`, `Pigtail.L` bounced `14.80°` — `0` NPC/animation console errors, `VillageDialogue` enabled.
  - Visually verified live animated pose and textures behind the `PIG SHOP` counter via `screen_capture`.
- **Package Caveat (`rbx-import-asset` Step 6)**:
  - `VillageNPCs.PigShop` was inserted as a linked package (`PackageLink` retained). All Step 5 repairs (5.75-stud scale, anchoring, `HumanoidRootPart`, `ImportedClips/Idle`, prompt & nametag) live on this place copy until either unlinked locally or published as a new package version.

---

## 6. Pending Next Steps
- Press **Publish to Roblox (`Alt + P`)** in Studio when ready to push `version 686` live to players.
- Optional: decide whether to keep `VillageNPCs.PigShop` as an unlinked local copy or publish the repaired model as a new package version.
