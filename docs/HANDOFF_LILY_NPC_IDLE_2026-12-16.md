# Hand-off Log — Lily General Merchant NPC (Blender 5.3 R15 Rig, Relaxed Standing Pose, Stationary-Leg IDLE & Roblox Studio Integration) — 2026-12-16

## 1. Status & Environment
- **Roblox Place**: `[BETA TEST] Raise a Piggy!` (`Place ID: 117448148254928`, `Universe ID: 10780225925`) — **Imported, Replaced in `CommunityPlaza.VillageNPCs.Lily` & `ServerStorage.MapAssetTemplates.VillageNPCs.Lily`, Verified in Play Mode & Saved to Studio (`TeamCreate`, Saved Version `741`)**.
- **Branch**: `DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)
- **Tooling**: Blender `5.3.0` (headless `--factory-startup`) + `tools/blender-skills/skills/` + `tools/rig_idle_lily.py` + Roblox Studio MCP (`open_cloud_invoke`, `insert_asset`, `execute_luau`, `save_place`).
- **Source Input**: `Lily.fbx` (`25.5 MB`, unrigged A-pose, `11,196` tris, `5,601` verts, `4096×4096` packed PBR textures).

---

## 2. Summary of Blender 5.3 Pipeline
- **Mesh & Shading Polish**: Applied FBX 90° X-rotation, centered symmetrically on `X = 0` (`+0.0074 m`), grounded soles at `Z = 0.000`, resolved all `19` non-manifold edges & `20` inconsistent face winding edges to **`0`**, cleared faceted FBX custom split normals / `sharp_edge` / `sharp_face` attributes for silky-smooth shading on her braided hair, face, and pleated skirt, and stripped all `color_attributes` (`COLOR_0: ABSENT`).
- **R15 Rig & Chibi Weight Refinement (`Lily_Rig`, `17` bones / `15` deform)**:
  - Rigid `Head` + left side hair bun (`x > 0.055, y > 0.025, z >= 0.660`) so hair bun never stretches with left shoulder.
  - Pleated skirt, right leather waist pouch, and left glass potion bottles isolated 100% to `LowerTorso` (zero arm pull).
  - Arms, wrists, and hands unconditionally isolated (`|x| > 0.200`) with strict `<= 4` normalized influences (`0` unweighted).
- **Relaxed Standing Rest Pose & Stationary-Leg Upper-Body IDLE (`Lily_Idle`)**:
  - Baked natural relaxed standing pose (arms lowered symmetrically `19.5°` down by her sides, cleanly clearing right pouch, left potion bottles, and skirt hem — zero A-pose) directly into Rest Pose.
  - Authored seamless 90-frame (`1..91`, `30 FPS`, `3.0s`) looping upper-body IDLE animation (`UpperTorso`, `Head`, `Arms/Hands` breathing & friendly glance) with **`LowerTorso` & all 6 leg bones 100% stationary (`0.0°` / `0.0 m`)**.
  - Exported full smooth 31-frame `Lily_Idle_RobloxClip.json` containing all 8 moving upper-body bones on every frame for buttery-smooth `ImportedNPCMotion` playback.

---

## 3. File Paths

### Tracked in Git (`DrNeet-DEV`)
- Script: `tools/rig_idle_lily.py`
- Roblox Runtime Clip JSON: `assets/characters/Lily_v4/export/Lily_Idle_RobloxClip.json` (`31` frames, `23.9 KB`)
- 2K PBR Textures (`2048×2048` PNG): `assets/characters/Lily_v4/textures/T_Lily_{BC,N,R,M}.png`
- Visual Verification Renders:
  - `assets/characters/Lily_v4/renders/Lily_Turnaround.png` (2×2 Front / 3/4 / Side / Back)
  - `assets/characters/Lily_v4/renders/Lily_Idle_Sheet.png` (3×2 IDLE frames `1, 16, 31, 46, 61, 76`)
  - `assets/characters/Lily_v4/renders/Lily_QA_Wire.png` (2×2 Wireframe QA sheet)

### Local Heavy Binaries (Gitignored per `.gitignore`)
- `assets/characters/Lily_v4/Lily.blend` (`28.1 MB`, packed textures + `Lily_Idle`)
- `assets/characters/Lily_v4/export/Lily.glb`, `Lily_Upload.glb` (`3.25 MB`, `1024×1024` PBR for Open Cloud), `Lily_Idle.fbx`

---

## 4. Blender QA & Verification Results
- **`qa_check.py --profile roblox` & `game`**: `11,175` tris, `5,601` verts, `0` ngons, `0` non-manifold edges, `0` inconsistent normals, `0` degenerate faces, `0` unweighted verts, `0` verts >4 influences, `uv_oob: 0.0%` (2 accepted invisible micro-overlap pairs inside boot shoelace knot from source AI mesh).
- **`rig_check.py --profile roblox`**: **PASS (`errors: []`, `warnings: []`)**.
- **`loop_check.py` (`Lily_Idle`, frames `1..91`)**: **PASS (`loops: true`, `pops: []`, `hitches: []`)**.
- **Leg-Lock Check (`1..91`)**: **`max_leg_deg: 0.0°`, `max_leg_m: 0.0 m`**.
- **Binary `.glb` Check**: **`COLOR_0: ABSENT`**, `animations: ["Lily_Idle"]`.
- **FBX Round-Trip (`Lily_Idle.fbx`)**: Scale `[1.0, 1.0, 1.0]`, `17` bones, `5,601` verts, action preserved.

---

## 5. Roblox Studio Integration (`Saved Version 741`)
- **Open Cloud Upload** (`creator.userId = "124810140"`, `1` upload, `Approved` & `Active`):
  - **Model Asset ID**: `90922891845218` (`Lily_Plaza_NPC_Rigged`, from `Lily_Upload.glb`)
  - **MeshId**: `rbxassetid://132131166427679` (`15` deform `Bone` instances)
  - **Auto-generated PBR Texture Asset IDs (`SurfaceAppearance`)**:
    - `ColorMap` & `TextureID`: `rbxassetid://74005355596646`
    - `NormalMap`: `rbxassetid://82879782995125`
    - `RoughnessMap`: `rbxassetid://94874387975939`
    - `MetalnessMap`: `rbxassetid://92833657685721`
- **Studio Instance Paths**:
  - Live Plaza General Merchant NPC: `Workspace.World.FarmWorld.HappyPigValley.CommunityPlaza.VillageNPCs.Lily`
  - Synced Template Cache: `ServerStorage.MapAssetTemplates.VillageNPCs.Lily`
- **Repairs & Gameplay Wiring (`rbx-import-asset` Step 5)**:
  - **Scale & Grounding**: Rescaled to **`5.75` studs** tall (`2.44 × 5.75 × 2.10` studs), grounded cleanly on `CircularStonePlaza` (`MinY = 10.77125`), exact original position `[23.205, 13.646, 19.194]` and facing `LookVector = [-0.9593, 0, 0.2823]`.
  - **Prompt, Nametag & IDLE Clip**: Preserved `VillageDialogue` `ProximityPrompt` (`เปิดร้านอาหาร/ไอเทม` / `Lily - ร้านขายอาหารและของใช้`) and `NPCName` `BillboardGui` (`Lily` / `GENERAL MERCHANT`, `StudsOffset = (0, 3.85, 0)`) on anchored `HumanoidRootPart`, attributes (`NPCId = "Lily"`, `ImportedRig = true`, `PoseSeed = 3.56`, `GreetDuration = 2.4`), and attached `ImportedClips/Idle` (`31` frames).
- **Play-Mode Bone Telemetry (`0.8s` live Client sample)**:
  - `Head = 4.02°`, `UpperTorso = 1.09°`, `LeftUpperArm = 0.99°`, `RightUpperArm = 1.00°`, `LeftLowerArm = 1.94°`, `RightLowerArm = 1.94°`, `LeftHand = 2.73°`, `RightHand = 2.73°`
  - `LowerTorso` & all 6 leg bones = **`0°`** (`0` NPC/animation console errors).
- **Package Caveat (`rbx-import-asset` Step 6)**: Inserted with `PackageLink` retained; all Step 5 repairs live on this place copy (`version 741`) until unlinked or published as a new package version.

---

## 6. Pending Next Steps
- Press **Publish to Roblox (`Alt + P`)** in Studio when ready to push `version 741` (all 4 newly upgraded Plaza NPCs: `FarmerBen`, `MayorHogwood`, `MrCelebration`, and `Lily`) live to players.
