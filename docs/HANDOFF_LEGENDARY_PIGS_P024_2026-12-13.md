# Hand-off: Legendary Pigs `P024` (`RainbowNebulaPig`) — v2 Halo-Free 3D Nebula Mane, Iridescent Cosmic Coat, 2K PBR + Metallic & Bigger Rainbow Nebula Aura VFX (2026-12-13)

## Status
- **Legendary Phase 5 — COMPLETE (4/4)**: `RainbowNebulaPig` (`P024`, Panel D, v2 Halo-Free) completes the 4-breed 5★ Legendary Pig collection (`P019` `GoldenSunPig`, `P020` `CelestialAngelPig`, `P022` `MagmaDragonPig`, `P024` `RainbowNebulaPig`).
- **Roblox Place / Studio**: `[BETA TEST] HAPPY PIG FARM` (`PlaceId: 117448148254928`, `UniverseId: 10780225925`, Studio `Edit` workspace clean, saved to Roblox Cloud **`version 572`**).
- **Open Cloud Assets (`creator.userId = "124810140"`, v2 Halo-Free, Approved & Active)**:
  - `P024` **Rainbow Nebula Pig (`หมูเนบิวลาสายรุ้ง`)** *(v2 Halo-Free 3D Nebula Mane + Bigger Tier-5 Rainbow Nebula Aura VFX)*: Model `79133120184068` *(v1 `87190683364639` superseded)* | `ColorMap` / `TextureID`: `rbxassetid://131362250969190` | `NormalMap`: `rbxassetid://79448587930514` | `RoughnessMap`: `rbxassetid://103788146738468` | `MetalnessMap`: `rbxassetid://115169160848399` *(distinct & non-empty)*
- **Studio Template**: Installed at `ServerStorage.AssetTemplates.Pigs.Legendary.P024` with 1:1 `P002` / `P019` / `P020` / `P022` parity:
  - Uniform `Scale = 3.05`, `Size = 2.2981 × 3.2936 × 3.9845` studs (`Size.Z = 3.9845` studs exact 1:1 parity), `MinY = 0.0000`, `RootBoneWorldY = 0.0000`, `GroundOffsetFromMesh = Vector3.new(0, 0, 0)`.
  - Single unified skinned `MeshPart` (`RainbowNebulaPig_Mesh`, `24` bones, `AnimSaves`: `01_Idle` `31` frames `Loop=true`, `02_Walk` `17` frames `Loop=true`, `06_HappyJump` `21` frames `Loop=false`).
  - `TextureID = rbxassetid://131362250969190` (`ColorMap`), `PortraitUseTextureID = true` applied so `ViewportFrame` / `PigPortrait3D` renders true colors in **น้องหมูของฉัน**.

---

## Breed Specifications (`P024`)
| BreedId | Species | DisplayName | DisplayNameTH | Rarity | Stars | BasePower | Price | Source |
|---|---|---|---|---|---|---|---|---|
| `P024` | `RainbowNebulaPig` | Rainbow Nebula Pig | `หมูเนบิวลาสายรุ้ง` | `Legendary` | 5★ | `85` | `12,000` coins | `"Shop / Breeding"` |

*(Note: `P021` is occupied by `Special/CelestialStarPrincessPig`, `P022` by `MagmaDragonPig`, `P023` by `AeroMechaPig`, `P025` by `SleighPig`, and `P030` by `MechaTigerV2`, so `P024` was selected as the next free ID.)*

---

## Blender 5.3 Asset Inventory & Independent QA (v2 Halo-Free)
`P024` `RainbowNebulaPig` was built headlessly on the read-only `assets/pigs/NormalPig/NormalPig.blend` base topology & 24-bone armature via `assets/pigs/RainbowNebulaPig/scripts/build_rainbow_nebula_pig.py` (using `tools/pig_pipeline/pig_common.py`). In v2, the 3D halo ring and connecting stalk were completely removed (`halo_polys = 0`, `mane_polys = 850`) per user feedback while preserving the 3D layered nebula mane and iridescent cosmic coat:

- **Geometry & Rig**: `RainbowNebulaPig_Mesh` — `14,954` tris (`<= 20,000`), `7,511` verts, `7,555` faces, `17` islands (`11` base + `6` rooted mane locks), `24` bones (`23` deform), `0` Root weights, bounds `[-0.3767..0.3767, -0.6422..0.6642, 0.0000..1.0799]` (`0.7535 × 1.3064 × 1.0799 m`), single 2K UV atlas (`0.0%` OOB, `0.11%` overlap, `59.7%` coverage, `0` zero-area faces), 2K Cycles OPTIX 5-map PBR (`Color` 1733.1 KB, `Metallic` 314.4 KB [max 0.40, mean 0.142], `Roughness` 329.8 KB [max 0.42, mean 0.171], `Normal` 368.0 KB, `AO` 1672.2 KB).
- **3D Props & Material Highlights**:
  - **Cosmic Nebula Body & Features**: Iridescent pastel cyan/mint/lavender/pink nebula coat with crisp star sparkles, pastel pink-lavender snout, glossy dark eyes with catchlights, iridescent rainbow pearl hooves, and glowing cyan-purple curled tail.
  - **Halo-Free 3D Nebula Mane**: Layered cyan-to-magenta 3D nebula mane (`6` rooted locks) cleanly clear of both ears with zero residual nubs, holes, or AO artifacts on the mane crest across all 6 views.
- **Independent QA Suite**:
  - `qa_check` (`game` & `roblox`): **PASS** (`0` errors, `0` floating islands, `0` z-fighting, `0` inside-out, `0` degenerate, `0` n-gons, `0` non-manifold, `uv_oob_pct = 0.0%`, `uv_overlap_pct = 0.11%`, `uv_zero_area_faces = 0`).
  - `rig_check` (`game`): **PASS** (`0` errors, `unweighted = 0`, `over_4 = 0`, `not_normalized = 0`, `weights_on_root = 0`, `weights_on_nondeform = 0`).
  - `loop_check`: **PASS** (`Idle` 1–60, `Walk` 1–32, `HappyHop` 1–40 — all `loops: true`, `0` pops/hitches).
  - **Pose Clearance (`check_pose_clearance`)**: **PASS** (`0` body poke verts, `0` ear poke verts, `max_penetration_m = 0.0` across `Idle`/`Walk`/`HappyHop`, `850` mane polys tested against `3,691` body verts & `1,094` ear verts).
  - **Vertex Color (`COLOR_0`) & ORM Verification**: Binary `.glb` JSON confirmed **`COLOR_0: ABSENT`** (`["JOINTS_0", "NORMAL", "POSITION", "TEXCOORD_0", "WEIGHTS_0"]`), `reimport_color_attributes_count = 0`, `baseColorTexture = true`, `metallicRoughnessTexture = true` (2K ORM), `normalTexture = true`, `occlusionTexture = true`.
- **Asset Folder**:
  - `assets/pigs/RainbowNebulaPig/` (`scripts/build_rainbow_nebula_pig.py`, `textures/` 2K 5-map PBR incl. `Metallic`, `renders/`, `exports/RainbowNebulaPig_RobloxClips.json`)

---

## Modified Studio Scripts & Bigger Tier-5 Rainbow Nebula Aura VFX (`v572`)
1. `ReplicatedStorage.Shared.Config.PigBreedRegistry` — Added `P024` row (`RainbowNebulaPig`, `Rainbow Nebula Pig`, `หมูเนบิวลาสายรุ้ง`, `Legendary`, `5★`, `BasePower = 85`, `"Shop / Breeding"`), `modelRefs.P024 = "P024"`, `animProfiles.P024 = "StandardPigLegacy"`, `isObtainable`.
2. `ReplicatedStorage.Shared.Config.PigEconomyConfig` — Added `P024 = 12000` to `PigPrices`.
3. `ServerScriptService.Pigs.PigBreedingService` — `TIER_POOLS.Legendary` auto-includes `P024` via `PigBreedRegistry.OrderedIds`.
4. `ReplicatedStorage.Shared.Modules.ImportedPigSkin` — Updated `bindTemplateAura` to also match `^P024_` (alongside `^P019_`, `^P020_`, `^P022_`).
5. **Bigger Tier-5 Rainbow Nebula Aura VFX (`P024_*`, halo-free — no `NebulaHaloAttachment`)** on `ServerStorage.AssetTemplates.Pigs.Legendary.P024` (distinct from `P019`, `P020`, and `P022`):
   - `Head.NebulaCrestAttachment`:
     - `P024_ManeSparkles` (`ParticleEmitter`, `Size: 0.35 -> 0.65 -> 0`, `Rate = 18`, `LightEmission = 1.0`).
     - `P024_ManePrismGlow` (`ParticleEmitter`, `Size: 1.1 -> 1.8 -> 1.4`, `Rate = 8`, `LightEmission = 0.85`).
   - `Spine.NebulaBodyAttachment`:
     - `P024_NebulaLight` (`PointLight`, `RGB(185, 145, 255)`, `Range = 14`, `Brightness = 2.1`, `Shadows = false`).
     - `P024_NebulaMist` (`ParticleEmitter`, `Size: 1.4 -> 2.3 -> 2.8`, `Rate = 18`, `LightEmission = 0.75`).
   - `RainbowNebulaPig_Mesh`:
     - `P024_CosmicStars` (`ParticleEmitter`, `Size: 0.32 -> 0.58 -> 0`, `Rate = 24`, `LightEmission = 1.0`).

---

## Playtest Verification
- **Live World Spawn & Legendary 4/4 Lineup**: Verified all 4 Legendary pigs (`P019`, `P020`, `P022`, `P024`) side-by-side on `CircularStonePlaza` (v2 halo-free silhouette, 1:1 body scale & ground parity, bigger Tier-5 Rainbow Nebula Aura VFX, `0` script errors).
- **Grant, Claim & Portrait UI**: Verified **น้องหมูของฉัน** true-color 3D portrait (`PortraitUseTextureID = true`, `TextureID = rbxassetid://131362250969190`) with **`0` script errors**.
- **Saved to Roblox Cloud**: **`version 572`** (`Edit` workspace clean).

---

## Legendary Phase 5 — Complete 4/4 Roster Summary
| BreedId | Species | DisplayNameTH | Model Asset ID | BasePower | Price | Tier-5 Aura VFX | Studio Version |
|---|---|---|---|---|---|---|---|
| `P019` | `GoldenSunPig` | `หมูสุริยันทองคำ` | `71037842346302` | `75` | `8,000` | Solar Aura (`P019_*`) | `v521` |
| `P020` | `CelestialAngelPig` | `หมูนางฟ้าสวรรค์` | `114354834930703` | `78` | `9,000` | Cool-Heavenly Aura (`P020_*`) | `v526` |
| `P022` | `MagmaDragonPig` | `หมูมังกรแมกมา` | `122961224610815` | `80` | `10,000` | Magma & Eye Flame Aura (`P022_*`) | `v539` |
| `P024` | `RainbowNebulaPig` | `หมูเนบิวลาสายรุ้ง` | `79133120184068` | `85` | `12,000` | Rainbow Nebula Aura (`P024_*`) | `v572` |
