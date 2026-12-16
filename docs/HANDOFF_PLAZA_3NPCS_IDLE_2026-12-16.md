# Hand-off Log — 3 Plaza NPCs R15 Rig, Relaxed Standing Pose & Upper-Body IDLE Animation (Legs Stationary) — 2026-12-16

## 1. Status & Environment
- **Roblox Place**: `[BETA TEST] Raise a Piggy!` (`Place ID: 117448148254928`, `Universe ID: 10780225925`) — **Imported, Replaced in `CommunityPlaza.VillageNPCs` & `ServerStorage.MapAssetTemplates.VillageNPCs`, Verified in Play Mode & Saved to Studio (`TeamCreate`, Saved Version `740`)**.
- **Branch**: `DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)
- **Tooling**: Blender `5.3.0` (headless `--factory-startup`) + `tools/blender-skills/skills/` (`blender-core`, `blender-character-rigging`, `blender-animation`, `blender-asset-qa`, `blender-export-pipelines`) + `tools/rig_idle_3npcs.py`.
- **Source Inputs (workspace root, untouched)**:
  1. `20261216131828_19d75e60.fbx` (`30.1 MB`, unrigged A-pose, `8,432` tris) -> **FarmerBen** (`assets/characters/FarmerBen_v4/`)
  2. `20261216154506_bfe2977f.fbx` (`27.8 MB`, unrigged A-pose, `8,296` tris) -> **MayorHogwood** (`assets/characters/MayorHogwood/`)
  3. `20261216154544_fe809110.fbx` (`27.3 MB`, unrigged A-pose, `9,130` tris) -> **MrCelebration** (`assets/characters/MrCelebration/`)

---

## 2. Summary of Changes

All 3 unrigged A-pose character FBX models were cleaned, rigged with Roblox R15 skeletons, baked into a natural relaxed standing Rest Pose (arms down cleanly by their sides — no A-pose), and given seamless 90-frame (30 FPS, 3.0s) **upper-body IDLE animations with legs & hips 100% stationary** (`max_leg_deg = 0.0°`, `max_leg_m = 0.0 m`).

| Character | Rig (`17` bones / `15` deform) | Rest Pose | IDLE Clip (`1..91`, `30 FPS`) | Legs Motion | Tris / Verts |
|---|---|---|---|---|---|
| **FarmerBen** | `FarmerBen_Rig` | Arms relaxed down (`20.5°` drop, clears left waist pouch) | `FarmerBen_Idle` (warm chest breathing, friendly head tilt/glance, subtle arm float) | **`0.0°` / `0.0 m`** | `8,423` / `4,221` |
| **MayorHogwood** | `MayorHogwood_Rig` | Arms relaxed down (`23.0°` drop, clears maroon tailcoat) | `MayorHogwood_Idle` (dignified breathing, stately head glance, subtle arm float) | **`0.0°` / `0.0 m`** | `8,293` / `4,161` |
| **MrCelebration** | `MrCelebration_Rig` | Arms relaxed down (`22.0°` drop, clears teal tailcoat; crisp epaulettes) | `MrCelebration_Idle` (upbeat breathing, charismatic head tilt/glance, subtle arm float) | **`0.0°` / `0.0 m`** | `9,098` / `4,559` |

### Key Technical Highlights
- **Non-destructive Mesh QA Cleanup**: Applied FBX 90° X-rotation, centered symmetrically on `X = 0`, grounded soles strictly at `Z = 0.000`, dissolved degenerate/zero-area UV faces, resolved non-manifold pinch/septum edges & inconsistent winding to **0 errors** without disturbing UVs, seated small detail islands (FarmerBen's straw feather into hat ribbon; MayorHogwood's eyebrows flush to brow), and stripped all `color_attributes` (`COLOR_0: ABSENT`).
- **Clean A-Pose Skinning -> Relaxed Standing Rest Pose Bake**:
  - Skinned in clean A-pose first (`bind_mesh.py` + chibi weight refinement: 100% rigid Head/hat/face, zero arm-weight bleed on FarmerBen's waist pouch or Mayor/MrCelebration's tailcoats, unconditional hand/finger/thumb isolation, soft epaulette shoulder blend, strict `<= 4` normalized influences).
  - Lowered arms symmetrically into a natural relaxed standing pose and baked that pose into both mesh & Armature Rest Pose (`armature_apply`), so all 3 characters stand naturally (no arms spread out) **even statically before any animation plays**.
- **Stationary-Leg Upper-Body IDLE**:
  - `Root`, `HumanoidRootNode`, `LowerTorso`, and all 6 leg bones (`Left/Right UpperLeg`, `LowerLeg`, `Foot`) carry **zero translation and zero rotation** across all frames `1..91`.
  - Smooth periodic trigonometric quaternion curves (`0` scale keys) on `UpperTorso`, `Head`, and `Left/Right UpperArm/LowerArm/Hand` + muted NLA track `CLIP_Idle`.

---

## 3. File Paths

### Tracked in Git (`DrNeet-DEV`)
- Unified Pipeline Script:
  - `tools/rig_idle_3npcs.py`
- **FarmerBen** (`assets/characters/FarmerBen_v4/`):
  - `assets/characters/FarmerBen_v4/export/FarmerBen_Idle_RobloxClip.json` (`31` frames, `7.5 KB`)
  - `assets/characters/FarmerBen_v4/textures/T_FarmerBen_{BC,N,R,M}.png` (`2048×2048` PBR)
  - `assets/characters/FarmerBen_v4/renders/FarmerBen_Turnaround.png`
  - `assets/characters/FarmerBen_v4/renders/FarmerBen_Idle_Sheet.png`
  - `assets/characters/FarmerBen_v4/renders/FarmerBen_QA_Wire.png`
- **MayorHogwood** (`assets/characters/MayorHogwood/`):
  - `assets/characters/MayorHogwood/export/MayorHogwood_Idle_RobloxClip.json` (`31` frames, `5.1 KB`)
  - `assets/characters/MayorHogwood/textures/T_MayorHogwood_{BC,N,R,M}.png` (`2048×2048` PBR)
  - `assets/characters/MayorHogwood/renders/MayorHogwood_Turnaround.png`
  - `assets/characters/MayorHogwood/renders/MayorHogwood_Idle_Sheet.png`
  - `assets/characters/MayorHogwood/renders/MayorHogwood_QA_Wire.png`
- **MrCelebration** (`assets/characters/MrCelebration/`):
  - `assets/characters/MrCelebration/export/MrCelebration_Idle_RobloxClip.json` (`31` frames, `10.4 KB`)
  - `assets/characters/MrCelebration/textures/T_MrCelebration_{BC,N,R,M}.png` (`2048×2048` PBR)
  - `assets/characters/MrCelebration/renders/MrCelebration_Turnaround.png`
  - `assets/characters/MrCelebration/renders/MrCelebration_Idle_Sheet.png`
  - `assets/characters/MrCelebration/renders/MrCelebration_QA_Wire.png`

### Local Heavy Binaries (Gitignored per `.gitignore`)
- `assets/characters/FarmerBen_v4/FarmerBen.blend`, `export/FarmerBen_Idle.fbx`, `export/FarmerBen.glb`
- `assets/characters/MayorHogwood/MayorHogwood.blend`, `export/MayorHogwood_Idle.fbx`, `export/MayorHogwood.glb`
- `assets/characters/MrCelebration/MrCelebration.blend`, `export/MrCelebration_Idle.fbx`, `export/MrCelebration.glb`

---

## 4. QA & Verification Results

| Check | FarmerBen | MayorHogwood | MrCelebration |
|---|---|---|---|
| `qa_check.py --profile roblox` | **PASS** (`errors: []`) | **PASS** (`errors: []`) | **PASS** (`errors: []`) |
| `qa_check.py --profile game` | **PASS** (`errors: []`, `warnings: []`) | **PASS** (`errors: []`) | **PASS** (`errors: []`) |
| `rig_check.py --profile roblox` | **PASS** (`errors: []`, `<= 4` inf, `0` unweighted) | **PASS** (`errors: []`, `warnings: []`) | **PASS** (`errors: []`, `<= 4` inf, `0` unweighted) |
| `loop_check.py` (frames `1..91`) | **PASS** (`loops: true`, `0` pops, `0` hitches) | **PASS** (`loops: true`, `0` pops, `0` hitches) | **PASS** (`loops: true`, `0` pops, `0` hitches) |
| Leg-Lock Telemetry (`1..91`) | **`0.0°` / `0.0 m`** | **`0.0°` / `0.0 m`** | **`0.0°` / `0.0 m`** |
| Binary `.glb` Check | **`COLOR_0: ABSENT`**, `1` anim (`FarmerBen_Idle`) | **`COLOR_0: ABSENT`**, `1` anim (`MayorHogwood_Idle`) | **`COLOR_0: ABSENT`**, `1` anim (`MrCelebration_Idle`) |
| FBX Round-Trip Import | Scale `[1,1,1]`, `17` bones, `4,221` verts, `1` action | Scale `[1,1,1]`, `17` bones, `4,161` verts, `1` action | Scale `[1,1,1]`, `17` bones, `4,559` verts, `1` action |
| Visual Verification | Turnaround + 6-frame IDLE Sheet (zero spikes/clipping) | Turnaround + 6-frame IDLE Sheet (zero spikes/clipping) | Turnaround + 6-frame IDLE Sheet (zero spikes/clipping) |

---

## 5. Roblox Studio Integration (`Saved Version 740`)

- **Open Cloud Uploads** (`creator.userId = "124810140"`, `3` uploads total, all `Approved` & `Active`):
  1. **FarmerBen** (`assets/characters/FarmerBen_v4/export/FarmerBen_Upload.glb`, `3.48 MB`):
     - **Model Asset ID**: `81113203252982` (`FarmerBen_Plaza_NPC_Rigged`)
     - **MeshId**: `rbxassetid://75132041130695` (`15` deform `Bone` instances)
     - **SurfaceAppearance**: `ColorMap = rbxassetid://82410284408676`, `NormalMap = rbxassetid://103721723772320`, `RoughnessMap = rbxassetid://126560627698216`, `MetalnessMap = rbxassetid://93854086207221`
  2. **MayorHogwood** (`assets/characters/MayorHogwood/export/MayorHogwood_Upload.glb`, `3.29 MB`):
     - **Model Asset ID**: `77254261131794` (`MayorHogwood_Plaza_NPC_Rigged`)
     - **MeshId**: `rbxassetid://116125957561086` (`15` deform `Bone` instances)
     - **SurfaceAppearance**: `ColorMap = rbxassetid://93982283189546`, `NormalMap = rbxassetid://129702616485350`, `RoughnessMap = rbxassetid://133743616937930`, `MetalnessMap = rbxassetid://100766874005025`
  3. **MrCelebration** (`assets/characters/MrCelebration/export/MrCelebration_Upload.glb`, `3.36 MB`):
     - **Model Asset ID**: `138205022097852` (`MrCelebration_Plaza_NPC_Rigged`)
     - **MeshId**: `rbxassetid://83179406758358` (`15` deform `Bone` instances)
     - **SurfaceAppearance**: `ColorMap = rbxassetid://129209598946876`, `NormalMap = rbxassetid://79384545710517`, `RoughnessMap = rbxassetid://108536106313170`, `MetalnessMap = rbxassetid://109710426898817`
- **Studio Instance Paths**:
  - Live Plaza NPCs: `Workspace.World.FarmWorld.HappyPigValley.CommunityPlaza.VillageNPCs.{FarmerBen, MayorHogwood, MrCelebration}`
  - Synced Template Cache: `ServerStorage.MapAssetTemplates.VillageNPCs.{FarmerBen, MayorHogwood, MrCelebration}`
- **Repairs & Gameplay Wiring (`rbx-import-asset` Step 5)**:
  - **Scale & Grounding**: Rescaled from `1 m = 1 stud` import default to **`5.75` studs tall**, grounded cleanly on `CircularStonePlaza` (`MinY = 10.77125`) with exact original positions and facing `LookVector`s preserved.
  - **Anchoring & Textures**: Anchored `MeshPart` + invisible `HumanoidRootPart` (`PrimaryPart`, `2×5.75×2`), set `MeshPart.TextureID = ColorMap`, `Color = (1, 1, 1)`, and preserved all 4 `SurfaceAppearance` PBR maps.
  - **Prompt, Nametag & IDLE Clip**: Preserved `VillageDialogue` `ProximityPrompt` and `NPCName` `BillboardGui` (`StudsOffset = (0, 3.85, 0)`), attributes (`NPCId`, `ImportedRig = true`, `PoseSeed`), and attached `ImportedClips/Idle` (`StringValue`, `31` seamless frames `0.0s..3.0s`).
- **Play-Mode Bone Telemetry (`0.8s` sample)**:
  - `FarmerBen`: `Head = 6.14°`, `LowerTorso` & all 6 leg bones = **`0°`**
  - `MayorHogwood`: `Head = 7.18°`, `LowerTorso` & all 6 leg bones = **`0°`**
  - `MrCelebration`: `Head = 6.98°`, `LowerTorso` & all 6 leg bones = **`0°`**
  - `0` NPC/animation console errors.
- **Package Caveat (`rbx-import-asset` Step 6)**:
  - Models were inserted with `PackageLink` retained; all Step 5 repairs (5.75-stud scale, `HumanoidRootPart`, `ImportedClips/Idle`, prompt & nametag) live on this place copy until unlinked or published as new package versions.

---

## 6. Pending Next Steps
- Press **Publish to Roblox (`Alt + P`)** in Studio when ready to push `version 740` live to players.
