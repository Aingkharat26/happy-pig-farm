# Happy Pig Farm — Base Pig Reference & Pipeline Contract

Single fast-read reference for building new Happy Pig breeds from the read-only `NormalPig.blend` template without re-measuring geometry, bones, or animations.

---

## 1. Environment & Headless Blender 5.3 CLI

- **Blender**: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (`5.3.0`, Cycles `OPTIX` on `NVIDIA GeForce RTX 5060 Ti`).
- **Headless CLI** (Windows PowerShell 5.1 — never clobber the user's open live Blender):
  ```powershell
  & "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python-exit-code 1 -P <script.py> -- [args]
  ```
- **Blender 5.3 API Gotchas**:
  - **Locale-safe node lookup**: Always match by `n.type` (e.g. `"BSDF_PRINCIPLED"`, `"OUTPUT_MATERIAL"`, `"BACKGROUND"`), never by localized node name. Use `pig_common.find_node()`.
  - **Action Slots**: After assigning `arm.animation_data.action = act`, bind `arm.animation_data.action_slot = act.slots[0]` when `hasattr(act, "slots") and len(act.slots) > 0`.
  - **Nodes & Render**: Use `ShaderNodeMix` (`data_type="RGBA"`) instead of removed `MixRGB`. Set `scene.render.image_settings.media_type = "IMAGE"` before `file_format = "PNG"` if attribute exists.

---

## 2. `NormalPig.blend` Measured Landmarks (Strictly Read-Only)

Source: `assets/pigs/NormalPig/NormalPig.blend` | Mesh: `NormalPig_Mesh` (`6,727` verts, `6,705` quads = `13,410` tris, `11` islands, UV: `UVMap`, attrs: `PartBase`, `PartMask`, `EyeMask`).
Orientation: **Facing `-Y`**, **`+Z` up**, **`+X` = pig's left**. Overall rest bounds: **`X [-0.3767, +0.3767]` (`0.7534 m`)**, **`Y [-0.6422, +0.6642]` (`1.3064 m`)**, **`Z [0.0000, +1.0000]` (`1.0000 m`)**.

### Anatomical Island Bounds (Meters, REST Pose)
| Part | Verts | X Range (m) | Y Range (m) | Z Range (m) | Key Anchor / Notes |
|---|---:|---|---|---|---|
| **Body** | 2,759 | `-0.3496..+0.3500` | `-0.5721..+0.4926` | `0.0404..0.9736` | Crown apex `Z=0.9736` (`Y≈-0.28`); forehead front `Y=-0.5718` |
| **Snout** | 1,538 | `-0.1243..+0.1243` | `-0.6422..-0.5183` | `0.5212..0.6954` | Center `(0, -0.5935, 0.6085)`; `PartMask.G <= 0.5` = nostrils |
| **Ear_L / Ear_R** | 466 ea | `±0.1092..±0.3767` | `-0.4048..-0.1989` | `0.7376..1.0000` | Base `(±0.1841, -0.2650, 0.8163)` → tip `(±0.3393, -0.3220, 0.9475)` |
| **Eye_L / Eye_R** | 98 ea | `±0.1069..±0.1953` | `-0.5632..-0.4829` | `0.6563..0.7490` | Centers `(±0.1510, -0.5232, 0.7025)` |
| **Tail** | 238 | `-0.0509..+0.0512` | `+0.4537..+0.6642` | `0.5526..0.6902` | Root `(0, 0.4677, 0.5806)` → tip `(0, 0.6602, 0.6332)` |
| **Hooves FL / FR** | 266 ea | `±0.0687..±0.2210` | `-0.2118..-0.0514` | `0.0000..0.0924` | Lower legs (`Z≤0.28`): `|X| 0.030..0.232`, `Y -0.212..-0.032` |
| **Hooves BL / BR** | 266 ea | `±0.0687..±0.2210` | `+0.2226..+0.3831` | `0.0000..0.0924` | Lower legs (`Z≤0.28`): `|X| 0.031..0.277`, `Y +0.030..+0.422` |

- **Safe Clearance Between / Behind Ears (Crowns, Hats, Halos)**:
  - Animated ear sweep across all 3 clips stays `|X| >= 0.0864` (`Y [-0.525, -0.007]`, `Z [0.688, 1.253]`).
  - `Head`-rigid props between ears are collision-free inside **`|X| <= 0.090`, `Y ∈ [-0.42, -0.18]`, `Z >= 0.94`** (or behind ears at `Y > -0.19`, or floating-style halo anchored by thin crown post above `Z >= 1.02`).
- **Back / Spine Centerline Surface Profile** (`|X| < 0.045`, `max Z` vs `Y`):
  - `Y=-0.55: 0.829` | `-0.45: 0.930` | `-0.35: 0.970` | `-0.25: 0.973` | `-0.15: 0.944` | `-0.05: 0.856` | `+0.05: 0.815` | `+0.15: 0.818` | `+0.25: 0.799` | `+0.35: 0.759` | `+0.45: 0.653`
- **Left / Right Flank Surface Profile** (`Z ∈ [0.40, 0.65]`, `max |X|` at `Z`):
  - `Y=-0.30: ±0.350 @ Z=0.644` | `-0.15: ±0.320 @ Z=0.614` | `0.00: ±0.319 @ Z=0.497` | `+0.15: ±0.339 @ Z=0.454` | `+0.30: ±0.314 @ Z=0.510` | `+0.45: ±0.204 @ Z=0.514`

---

## 3. 24-Bone Armature & Animation Motion Envelopes

Armature: `NormalPig_Armature` (`24` bones: `Root` non-deform at `(0, 0, 0)` + `23` deform bones). Rename to `<Species>_Armature` and update Action Slot display names.

```text
Root (non-deform, 0,0,0)
└─ Pelvis (0, 0.301, 0.479)
   ├─ Spine (0, 0.084, 0.489)
   │  └─ Chest (0, -0.118, 0.504)
   │     ├─ Neck (0, -0.223, 0.564) → Head (0, -0.298, 0.639) → Snout / Ear_L / Ear_R
   │     ├─ Leg_FL_Upper → Leg_FL_Lower → Hoof_FL
   │     └─ Leg_FR_Upper → Leg_FR_Lower → Hoof_FR
   ├─ Tail_1 → Tail_2 → Tail_3
   ├─ Leg_BL_Upper → Leg_BL_Lower → Hoof_BL
   └─ Leg_BR_Upper → Leg_BR_Lower → Hoof_BR
```

### Measured Max Pose Deltas (30 fps, `matrix_basis` Euler XYZ deg / Loc m)
| Bone Group | `Idle` (1–60) | `Walk` (1–32) | `HappyHop` (1–40) | Prop Rigging Guidance |
|---|---|---|---|---|
| **Pelvis** | `0.9°`, `ΔZ +4mm` | `3.9°`, `ΔX ±12mm, ΔZ +27mm` | `6.4°`, `ΔZ +220mm, ΔY +18mm` | Torso props must follow torso chain, never `Root` |
| **Spine / Chest / Neck** | `1.8°–2.6°` | `3.3°–4.0°` | `5.4°–6.4°` (pitch) | Mantles/wings/saddles: kNN on `{Pelvis, Spine, Chest, Neck}` |
| **Head / Snout** | `5.0°` / `2.8°` | `3.8°` / `3.0°` | `11.0°` / `4.4°` | Crowns/horns/headbands: rigid `1.0` weight to `Head` |
| **Ear_L / Ear_R** | `9.1°` (`X -7.5..+6.8°`) | `9.8°` (`X -1.1..+8.5°`) | `23.0°` (`X -7.2..+15.7°`) | Keep head props clear of ear bases or add ear cutouts |
| **Legs Upper / Lower / Hoof** | `1.0°` / `0°` / `0°` | `25.0°` / `-28.0°` / `15.3°` | `25.6°` / `-35.4°` / `15.8°` | Leg wraps: isolated per-leg kNN (never blend L↔R or torso) |
| **Tail_1 / 2 / 3** | `14.9°` / `19.2°` / `21.6°` | `16.3°` / `21.0°` / `23.4°` | `19.6°` / `26.9°` / `32.3°` | Back props end before `Y ≈ 0.44` to avoid tail clip |

---

## 4. UV Atlas, 2K PBR Baking & `COLOR_0` Export Contract

- **Mesh Budget**: Single unified skinned mesh `<Species>_Mesh`, **`<= 20,000` tris** (Roblox hard limit; target `14k–19k` with 3D props), `1` baked material `M_<Species>_Baked`, single `UVMap`.
- **Non-Overlapping 2K UV Atlas**:
  - Base pig body/snout/ears/eyes/hooves/tail remapped to **`U ∈ [0.01, 0.78]`, `V ∈ [0.01, 0.99]`**.
  - All 3D sculpted props packed into **`U ∈ [0.80, 0.99]`, `V ∈ [0.01, 0.99]`** with `>= 0.004` tile padding (`0%` OOB, `<= 5%` overlap).
- **2K Cycles OPTIX PBR Bake** (`2048×2048`, `16 px EXTEND` margin, REST pose):
  - `T_<Species>_Color.png` (`sRGB`, EMIT override from `Base Color`, 16 spp)
  - `T_<Species>_Metallic.png` (`Non-Color`, EMIT override from `Metallic`, 16 spp — omit only with `--no-metallic` for purely dielectric breeds)
  - `T_<Species>_Roughness.png` (`Non-Color`, `ROUGHNESS`, 16 spp)
  - `T_<Species>_Normal.png` (`Non-Color`, `NORMAL`, tangent `+X/+Y/+Z`, 16 spp)
  - `T_<Species>_AO.png` (`Non-Color`, `AO`, 64 spp → `glTF Material Output` `Occlusion` socket)
  - glTF 2.0 packs Metallic+Roughness(+AO) into ORM `metallicRoughnessTexture` automatically when wired to `M_<Species>_Baked`.
- **`COLOR_0` Strip Guard (CRITICAL)**:
  - Lookdev color attributes (`PartBase`, `PartMask`, `IslandMask`, `PropData`) multiply/tint textures dark in Roblox if exported!
  - Strip **all** `me.color_attributes` **in memory immediately before `.glb`/`.fbx` export** — **never overwrite `.blend` after stripping** so `.blend` stays editable.
  - Binary `.glb` JSON check MUST confirm **`COLOR_0: ABSENT`** (only `["JOINTS_0", "NORMAL", "POSITION", "TEXCOORD_0", "WEIGHTS_0"]`).

---

## 5. QA Gates (`qa_check.py`, `rig_check.py`, `loop_check.py`)

| Check | Command / Profile | Pass Criteria & Common Gotchas |
|---|---|---|
| **Mesh QA** | `qa_check.py --profile roblox` & `game` | `0` errors: `<= 20,000` tris, `0` z-fighting (`eps=1mm`), `0` floating islands (`tol=2mm` → **embed prop bases 3–5mm inside body**!), `0` inside-out closed islands, `0` inconsistent normals, `0` degenerate faces, `0` n-gons, scale `(1,1,1)`, UV OOB `0%`, `0` zero-area UV, `0` unweighted, `<= 4` influences, `Non-Color` on all data maps |
| **Rig QA** | `rig_check.py --profile game` | `0` errors: applied armature scale/rot, `0` zero-length bones, `0` unweighted, `<= 4` influences, normalized weights. *(Note: `--profile roblox` checks R15 humanoid names; quadruped pigs use `--profile game` + assert `weights_on_root == 0`.)* |
| **Loop QA** | `loop_check.py` (`Idle`, `Walk`, `HappyHop`) | All 3 clips `loops: true`, `0` pops (`tol-deg=0.5`, `tol-m=0.001`), `0` hitches |
| **Pose Clipping** | `pig_common.check_pose_clearance()` | `0` body poke-through vertices across sampled `Idle`/`Walk`/`HappyHop` frames |
| **Visual QA** | `Hero_34`, `Ortho_4View_Reference`, `QA_ContactSheet` | Inspect all 3 PNG renders via `read_file` before declaring Blender work done |

---

## 6. Roblox Studio & Open Cloud Integration Contract

- **Place / Universe**: `[BETA TEST] HAPPY PIG FARM` | `PlaceId = 117448148254928` | `UniverseId = 10780225925` | `creator.userId = "124810140"`.
- **Template Path**: `ServerStorage.AssetTemplates.Pigs.<Tier>.<BreedId>` (e.g. `Common.C006`, `Legendary.L001`, `Special.SP001`, `Limited.LM001`).
- **Per-Rarity Pig ID Prefix Standard (8 Tiers)**:
  - `Common` → `C001+`, `Uncommon` → `U001+`, `Rare` → `R001+`, `Epic` → `E001+`, `Legendary` → `L001+`, `Secret` → `SC001+`, `Special` → `SP001+`, `Limited` → `LM001+`.
  - Always assign the next unused ID in that rarity's prefix; legacy `P001`–`P030` saves auto-migrate via `PigBreedRegistry.ResolveId(id)`.
- **Exact Template Hierarchy**:
  - `Model` (`<BreedId>`): `PrimaryPart = RootPart`
    - `RootPart` (`Part`)
    - `<Species>_Mesh` (`MeshPart`: `24` `Bone`s, `SurfaceAppearance` with `ColorMap`, `NormalMap`, `RoughnessMap`, distinct non-empty `MetalnessMap` when metallic)
    - `<Species>_MeshMotor6D` (`Motor6D` linking `RootPart` ↔ `<Species>_Mesh`)
    - `AnimationController` → `Animator`
    - `AnimSaves` (`Folder` containing `KeyframeSequence`: `01_Idle`, `02_Walk`, `06_HappyJump`, imported from `<Species>_RobloxClips.json`)
- **1:1 Parity Metrics (vs `P002` / `P011`–`P018`)**:
  - Uniform **`Scale = 3.05`** (base body parity **`2.2981 × 3.9845` studs** width × length), **`MinY = 0.0000`**, **`RootBoneWorldY = 0.0000`**, **`GroundOffsetFromMesh = Vector3(0, 0, 0)`**.
  - **My Pigs / `ViewportFrame` True-Color Fix**: Set **`mesh.TextureID = sa.ColorMap`** and **`mesh:SetAttribute("PortraitUseTextureID", true)`** on `<Species>_Mesh`.
- **3 Studio Scripts to Update per Breed**:
  1. `ReplicatedStorage.Shared.Config.PigBreedRegistry` — `rows`, `modelRefs`, `animProfiles = "StandardPigLegacy"`, `isObtainable`.
  2. `ReplicatedStorage.Shared.Config.PigEconomyConfig` — `PigPrices[BreedId]`.
  3. `ServerScriptService.Pigs.PigBreedingService` — `TIER_POOLS.<Tier>`.
- **Shop Previews**: `ReplicatedStorage.Shared.PigPreviews` is **auto-generated at server start** by `PigService.publishShopPreviews()` — do not hand-build duplicate preview models.

---

## 7. Fast-Track Roblox Studio Phase B Cookbook & Swarm Token-Saving Playbook

### Swarm vs MCP Architecture (Critical Token Saver)
- **Swarm workers lack `Roblox_Studio` MCP access** (`server Roblox_Studio is not allowed in this context`). **NEVER** spawn a swarm worker for Roblox Studio or Open Cloud work.
- Always run Studio/Open Cloud tasks via a **`define_subagent(EnableMCPTools=true, EnableWriteTools=true)`** subagent, and **reuse the same subagent** across Phase A recon and Phase B upload/assembly/playtest.
- **Lean `/swarm` roster**: `sculptor` (`gemini-4-neon-xhigh`), `qa-verifier` (`gemini-4-neon-high`), `docs-git` (`gemini-4-neon-medium`), `monitor` (`gemini-4-neon-low`) — or shard `sculptor-1..N` across separate breed folders when building multiple pigs in parallel.

### Blender Script Token Saver
- **Do NOT copy** 1,100-line `qa_bake_export_render.py` or `export_roblox_clips.py` into each new breed folder.
- Write **ONLY** a lean `assets/pigs/<Species>/scripts/build_<species>_pig.py` (~300–400 lines) importing `tools/pig_pipeline/pig_common.py`, and invoke `tools/pig_pipeline/bake_export_render.py --blend ... --species ... --stage all` and `tools/pig_pipeline/export_clips.py --blend ... --species ...` directly.

### Roblox Phase B Fast Cookbook
1. **Open Cloud Upload (`open_cloud_invoke`)**:
   - Upload `.glb`: `POST /assets/v1/assets`, `scopes: ["asset:read", "asset:write"]`, `files: [{"name": "fileContent", "path": "<abs .glb path>"}]`, `body`:
     `{"request":{"assetType":"Model","displayName":"<Species>","description":"<DisplayName> (<BreedId> <Tier>) GLB rig with 2K PBR textures","creationContext":{"creator":{"userId":"124810140"}}}}`
   - Poll `GET /assets/v1/operations/<opId>` (`scopes: ["asset:read"]`) until `done: true` → extract `response.assetId` and verify moderation `Approved`/`Active` (`GET /assets/v1/assets/<assetId>`).
2. **Template Assembly (`ServerStorage.AssetTemplates.Pigs.<Tier>.<BreedId>`)**:
   - Load via `InsertService:LoadAsset(modelAssetId)` in `Edit` datamodel; scale uniformly to `Scale = 3.05` (`Size.Z = 3.9845` studs), seat so `MinY = 0.0000` & `RootBoneWorldY = 0.0000`, wire `RootPart`, `<Species>_MeshMotor6D`, and `AnimationController -> Animator`.
   - Build `AnimSaves` (`01_Idle` `Loop=true`, `02_Walk` `Loop=true`, `06_HappyJump` `Loop=false`) from `assets/pigs/<Species>/exports/<Species>_RobloxClips.json`.
   - Set `mesh.TextureID = sa.ColorMap`, `mesh:SetAttribute("PortraitUseTextureID", true)`, `GroundOffsetFromMesh = Vector3.new(0, 0, 0)`, `BreedId`, `Rarity`, `Species`; verify `sa.MetalnessMap` is non-empty and distinct from `ColorMap`/`NormalMap`/`RoughnessMap`.
3. **3 Studio Script Patch Points**:
   - `ReplicatedStorage.Shared.Config.PigBreedRegistry`: add `rows` entry, `modelRefs.<BreedId> = "<BreedId>"`, `animProfiles.<BreedId> = "StandardPigLegacy"`, and `isObtainable` (`id == "<BreedId>"`). **WARNING**: `P021` is already taken by `Special/CelestialStarPrincessPig` (`ServerStorage.AssetTemplates.Pigs.Special.P021_CelestialStarPrincess`) — never reuse `P021`!
   - `ReplicatedStorage.Shared.Config.PigEconomyConfig`: add `<BreedId> = <price>` in `PigPrices`.
   - `ServerScriptService.Pigs.PigBreedingService`: update `TIER_POOLS.<Tier>` (and fallback tiers if applicable).
4. **Playtest Showcase & `น้องหมูของฉัน` Verification**:
   - Spawn `<BreedId>` next to `P002` & `P015` on `CircularStonePlaza` (`groundY ≈ 3.456`: e.g. `[3.35, 3.456, 2.97]`, `[6.49, 3.456, 4.28]`, `[9.63, 3.456, 5.59]`; camera `[2.56, 7.29, 13.69]` → lookAt `[5.66, 5.04, 3.93]`) with `01_Idle` looping.
   - Grant & claim via remotes: `RS.Remotes.AdminPanelAction:InvokeServer("GivePig", lp.UserId, "<BreedId>", 1)` → `RS.Remotes.MailAction:InvokeServer("List")` → find unclaimed `entry.Rewards.PigBreedId == "<BreedId>"` → `RS.Remotes.MailAction:InvokeServer("Claim", mailId)`, then verify true-color 3D portrait in `น้องหมูของฉัน`.
   - Confirm **`0` game script errors**, stop Play mode, confirm Edit `Workspace` has **`0` temporary objects**, and call `save_place`.

### Git Push Non-Interactive Guard
- Always set `$env:GIT_TERMINAL_PROMPT="0"` (PowerShell) or `GIT_TERMINAL_PROMPT=0` before `git push origin DrNeet-DEV` so Windows Git Credential Manager fails fast instead of hanging. If credentials are required, leave the clean commit on local `DrNeet-DEV` and inform the user to push via **Fork**.
