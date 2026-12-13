# Hand-off: Legendary Pigs `P024` (`RainbowNebulaPig`) — 3D Nebula Mane & Halo Ring, Iridescent Cosmic Coat, 2K PBR + Metallic & Roblox Studio Integration (2026-12-13)

## Status
- **Legendary Phase 5 — COMPLETE (4/4)**: `RainbowNebulaPig` (`P024`, Panel D) completes the 4-breed 5★ Legendary Pig collection (`P019` `GoldenSunPig`, `P020` `CelestialAngelPig`, `P022` `MagmaDragonPig`, `P024` `RainbowNebulaPig`).
- **Roblox Place / Studio**: `[BETA TEST] HAPPY PIG FARM` (`PlaceId: 117448148254928`, `UniverseId: 10780225925`, Studio `Edit` workspace clean, saved to Roblox Cloud **`version 561`**).
- **Open Cloud Assets (`creator.userId = "124810140"`, Approved & Active)**:
  - `P024` **Rainbow Nebula Pig (`หมูเนบิวลาสายรุ้ง`)** *(3D Nebula Mane & Halo Ring + Tier-5 Rainbow Nebula Aura VFX)*: Model `87190683364639` | `ColorMap` / `TextureID`: `rbxassetid://71330447346011` | `NormalMap`: `rbxassetid://97674070622494` | `RoughnessMap`: `rbxassetid://90588665880502` | `MetalnessMap`: `rbxassetid://94737073548989` *(distinct & non-empty)*
- **Studio Template**: Installed at `ServerStorage.AssetTemplates.Pigs.Legendary.P024` with 1:1 `P002` / `P019` / `P020` / `P022` parity:
  - Uniform `Scale = 3.05`, `Size = 2.2981 × 3.5220 × 3.9845` studs (`Size.Z = 3.9845` studs exact 1:1 parity), `MinY = 0.0000`, `RootBoneWorldY = 0.0000`, `GroundOffsetFromMesh = Vector3.new(0, 0, 0)`.
  - Single unified skinned `MeshPart` (`RainbowNebulaPig_Mesh`, `24` bones, `AnimSaves`: `01_Idle` `31` frames `Loop=true`, `02_Walk` `17` frames `Loop=true`, `06_HappyJump` `21` frames `Loop=false`).
  - `TextureID = rbxassetid://71330447346011` (`ColorMap`), `PortraitUseTextureID = true` applied so `ViewportFrame` / `PigPortrait3D` renders true colors in **น้องหมูของฉัน**.

---

## Breed Specifications (`P024`)
| BreedId | Species | DisplayName | DisplayNameTH | Rarity | Stars | BasePower | Price | Source |
|---|---|---|---|---|---|---|---|---|
| `P024` | `RainbowNebulaPig` | Rainbow Nebula Pig | `หมูเนบิวลาสายรุ้ง` | `Legendary` | 5★ | `85` | `12,000` coins | `"Shop / Breeding"` |

*(Note: `P021` is occupied by `Special/CelestialStarPrincessPig`, `P022` by `MagmaDragonPig`, `P023` by `AeroMechaPig`, `P025` by `SleighPig`, and `P030` by `MechaTigerV2`, so `P024` was selected as the next free ID.)*

---

## Blender 5.3 Asset Inventory & Independent QA
`P024` `RainbowNebulaPig` was built headlessly on the read-only `assets/pigs/NormalPig/NormalPig.blend` base topology & 24-bone armature via `assets/pigs/RainbowNebulaPig/scripts/build_rainbow_nebula_pig.py` (using `tools/pig_pipeline/pig_common.py`):

- **Geometry & Rig**: `RainbowNebulaPig_Mesh` — `16,386` tris (`<= 20,000`), `8,229` verts, `8,281` faces, `24` bones (`23` deform), `0` Root weights, bounds `[-0.3767..0.3767, -0.6422..0.6642, 0.0000..1.1548]` (`0.7535 × 1.3064 × 1.1548 m`), single 2K UV atlas (`0.0%` OOB, `0.11%` overlap, `59.6%` coverage, `0` zero-area faces), 2K Cycles OPTIX 5-map PBR (`Color` 1644.7 KB, `Metallic` 313.8 KB [max 0.40, mean 0.151], `Roughness` 331.5 KB [max 0.42, mean 0.165], `Normal` 302.0 KB, `AO` 1778.1 KB).
- **3D Props & Material Highlights (Panel D Fidelity)**:
  - **Cosmic Nebula Body & Features**: Iridescent pastel cyan/mint/lavender/pink nebula coat with crisp star dots, pastel pink-lavender snout, glossy dark eyes with catchlights, iridescent rainbow pearl hooves, and curled cyan-purple tail.
  - **3D Nebula Mane & Halo Ring**: Layered cyan-to-magenta 3D nebula mane clear of both ears, paired with a lavender-aqua 3D halo ring cleanly anchored via a thin mane-crest stalk (`0` floating islands, smooth shading across all 6 views).
- **Independent QA Suite**:
  - `qa_check` (`game` & `roblox`): **PASS** (`0` errors, `0` floating islands, `0` z-fighting, `0` inside-out, `0` degenerate, `0` n-gons, `0` non-manifold, `uv_oob_pct = 0.0%`, `uv_overlap_pct = 0.11%`, `uv_zero_area_faces = 0`).
  - `rig_check` (`game`): **PASS** (`0` errors, `unweighted = 0`, `over_4 = 0`, `not_normalized = 0`, `weights_on_root = 0`, `weights_on_nondeform = 0`).
  - `loop_check`: **PASS** (`Idle` 1–60, `Walk` 1–32, `HappyHop` 1–40 — all `loops: true`, `0` pops/hitches).
  - **Pose Clearance (`check_pose_clearance`)**: **PASS** (`0` body poke verts, `0` ear poke verts, `max_penetration_m = 0.0` across `Idle`/`Walk`/`HappyHop`, `1,576` prop polys checked).
  - **Vertex Color (`COLOR_0`) & ORM Verification**: Binary `.glb` JSON confirmed **`COLOR_0: ABSENT`** (`["JOINTS_0", "NORMAL", "POSITION", "TEXCOORD_0", "WEIGHTS_0"]`), `reimport_color_attributes_count = 0`, `baseColorTexture = true`, `metallicRoughnessTexture = true` (2K ORM), `normalTexture = true`, `occlusionTexture = true`.
- **Asset Folder**:
  - `assets/pigs/RainbowNebulaPig/` (`scripts/build_rainbow_nebula_pig.py`, `textures/` 2K 5-map PBR incl. `Metallic`, `renders/`, `exports/RainbowNebulaPig_RobloxClips.json`)

---

## Modified Studio Scripts & Tier-5 Rainbow Nebula Aura VFX (`v561`)
1. `ReplicatedStorage.Shared.Config.PigBreedRegistry` — Added `P024` row (`RainbowNebulaPig`, `Rainbow Nebula Pig`, `หมูเนบิวลาสายรุ้ง`, `Legendary`, `5★`, `BasePower = 85`, `"Shop / Breeding"`), `modelRefs.P024 = "P024"`, `animProfiles.P024 = "StandardPigLegacy"`, `isObtainable`.
2. `ReplicatedStorage.Shared.Config.PigEconomyConfig` — Added `P024 = 12000` to `PigPrices`.
3. `ServerScriptService.Pigs.PigBreedingService` — `TIER_POOLS.Legendary` auto-includes `P024` via `PigBreedRegistry.OrderedIds`.
4. `ReplicatedStorage.Shared.Modules.ImportedPigSkin` — Updated `bindTemplateAura` to also match `^P024_` (alongside `^P019_`, `^P020_`, `^P022_`).
5. **Tier-5 Rainbow Nebula Aura VFX (`P024_*`)** on `ServerStorage.AssetTemplates.Pigs.Legendary.P024` (distinct from `P019`, `P020`, and `P022`):
   - `Head.NebulaHaloAttachment`:
     - `P024_HaloOrbitSparkles` (`ParticleEmitter`, `LightEmission = 1.0`, `LockedToPart = true`).
     - `P024_HaloPrismGlow` (`ParticleEmitter`, `LockedToPart = true`).
   - `Spine.NebulaBodyAttachment`:
     - `P024_NebulaLight` (`PointLight`, `RGB(185, 145, 255)`, `Range = 10.5`, `Brightness = 1.55`, `Shadows = false`).
     - `P024_NebulaMist` (`ParticleEmitter`).
   - `RainbowNebulaPig_Mesh`:
     - `P024_CosmicStars` (`ParticleEmitter`, `LightEmission = 1.0`).

---

## Playtest Verification
- **Live World Spawn & Legendary 4/4 Lineup**: Verified all 4 Legendary pigs (`P019`, `P020`, `P022`, `P024`) side-by-side on `CircularStonePlaza` (1:1 body scale & ground parity, distinct Tier-5 Rainbow Nebula Aura VFX, `0` script errors).
- **Grant, Claim & Portrait UI**: Granted & claimed `P024` and verified **น้องหมูของฉัน** true-color 3D portrait (`PortraitUseTextureID = true`) with **`0` script errors**.
- **Saved to Roblox Cloud**: **`version 561`** (`Edit` workspace clean).

---

## Legendary Phase 5 — Complete 4/4 Roster Summary
| BreedId | Species | DisplayNameTH | Model Asset ID | BasePower | Price | Tier-5 Aura VFX | Studio Version |
|---|---|---|---|---|---|---|---|
| `P019` | `GoldenSunPig` | `หมูสุริยันทองคำ` | `71037842346302` | `75` | `8,000` | Solar Aura (`P019_*`) | `v521` |
| `P020` | `CelestialAngelPig` | `หมูนางฟ้าสวรรค์` | `114354834930703` | `78` | `9,000` | Cool-Heavenly Aura (`P020_*`) | `v526` |
| `P022` | `MagmaDragonPig` | `หมูมังกรแมกมา` | `122961224610815` | `80` | `10,000` | Magma & Eye Flame Aura (`P022_*`) | `v539` |
| `P024` | `RainbowNebulaPig` | `หมูเนบิวลาสายรุ้ง` | `87190683364639` | `85` | `12,000` | Rainbow Nebula Aura (`P024_*`) | `v561` |
