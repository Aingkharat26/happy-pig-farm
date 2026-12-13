# Hand-off: Legendary Pigs `P020` (`CelestialAngelPig`) — 3D S-Curved Angel Wings, 2K PBR + Metallic & Roblox Studio Integration (2026-12-13)

## Status
- **Roblox Place / Studio**: `[BETA TEST] HAPPY PIG FARM` (`PlaceId: 117448148254928`, `UniverseId: 10780225925`, Studio `Edit` workspace clean, saved to Roblox Cloud **`version 529`**).
- **Open Cloud Assets (`creator.userId = "124810140"`, v2, Approved & Active)**:
  - `P020` **Celestial Angel Pig (`หมูนางฟ้าสวรรค์`)** *(v2 S-curved Angel Wings + Cool-Heavenly Aura VFX)*: Model `114354834930703` *(v1 `104755569660834` superseded)* | `MeshId`: `rbxassetid://91270797824766` | `ColorMap` / `TextureID`: `rbxassetid://107060054444708` | `NormalMap`: `rbxassetid://133184332102939` | `RoughnessMap`: `rbxassetid://80420597322103` | `MetalnessMap`: `rbxassetid://113061109368985` *(distinct & non-empty)*
  - Custom Feather Particle Texture (`assets/pigs/CelestialAngelPig/textures/T_AngelFeather_Particle.png`): Image Asset ID `137728789953381` (`rbxassetid://137728789953381`, Approved & Active)
- **Studio Template**: Installed at `ServerStorage.AssetTemplates.Pigs.Legendary.P020` with 1:1 `P002` / `P019` parity:
  - Uniform `Scale = 3.05`, `Size = 3.4460 × 3.2940 × 3.9845` studs (`Size.Z = 3.9845` studs exact 1:1 parity), `MinY = 0.0000`, `RootBoneWorldY = 0.0000`.
  - Single unified skinned `MeshPart` (`CelestialAngelPig_Mesh`, `24` bones, `AnimSaves`: `01_Idle` `Loop=true`, `02_Walk` `Loop=true`, `06_HappyJump` `Loop=false`).
  - `TextureID = rbxassetid://107060054444708` (`ColorMap`), `PortraitUseTextureID = true` applied so `ViewportFrame` / `PigPortrait3D` renders true colors in **น้องหมูของฉัน**.

---

## Breed Specifications (`P020`)
| BreedId | Species | DisplayName | DisplayNameTH | Rarity | Stars | BasePower | Price | Source |
|---|---|---|---|---|---|---|---|---|
| `P020` | `CelestialAngelPig` | Celestial Angel Pig | `หมูนางฟ้าสวรรค์` | `Legendary` | 5★ | `78` | `9,000` coins | `"Shop / Breeding"` |

---

## Blender 5.3 Asset Inventory & Independent QA (v2 S-Curved Angel Wings)
`P020` `CelestialAngelPig` was built headlessly on the read-only `assets/pigs/NormalPig/NormalPig.blend` base topology & 24-bone armature via `assets/pigs/CelestialAngelPig/scripts/build_celestial_angel_pig.py` (using `tools/pig_pipeline/pig_common.py`):

- **Geometry & Rig**: `CelestialAngelPig_Mesh` — `19,666` tris (`<= 20,000`), `9,929` verts, `24` bones, `0` Root weights, single 2K UV atlas, 2K Cycles OPTIX 5-map PBR (`Color`, `Metallic`, `Roughness`, `Normal`, `AO`).
- **QA Suite**:
  - `qa_check` (`game` & `roblox`): **PASS** (`0` errors, `0` floating islands via Option A slender rear-crown stem).
  - `rig_check`: **PASS** (`0` errors).
  - `loop_check`: **PASS**.
  - **Pose Clearance**: `0` overlaps across animated frames.
  - **Vertex Color (`COLOR_0`) & ORM Verification**: Binary `.glb` JSON confirmed **`COLOR_0: ABSENT`** + packed ORM `metallicRoughnessTexture` present.
- **Asset Folder**:
  - `assets/pigs/CelestialAngelPig/` (`scripts/build_celestial_angel_pig.py`, `textures/` 2K 5-map PBR incl. `Metallic` + `T_AngelFeather_Particle.png`, `renders/`, `exports/CelestialAngelPig_RobloxClips.json`)

---

## Modified Studio Scripts & Cool-Heavenly Celestial Angel Aura VFX (`v529`)
1. `ReplicatedStorage.Shared.Config.PigBreedRegistry` — Added `P020` row (`CelestialAngelPig`, `Celestial Angel Pig`, `หมูนางฟ้าสวรรค์`, `Legendary`, `5★`, `BasePower = 78`, `"Shop / Breeding"`), `modelRefs.P020`, `animProfiles.P020 = "StandardPigLegacy"`, and removed legacy `P020` `FixedGender = "Female"` / `FemaleOnly = true` overrides so `P020` rolls Male/Female and breeds normally.
2. `ReplicatedStorage.Shared.Config.PigEconomyConfig` — Added `P020 = 9000`.
3. `ServerScriptService.Pigs.PigBreedingService` — `TIER_POOLS.Legendary` auto-includes `P020` via `Registry.OrderedIds`.
4. `ReplicatedStorage.Shared.Modules.ImportedPigSkin` — Updated `bindTemplateAura` to match `^P019_` or `^P020_`.
5. **Cool-Heavenly Celestial Angel Aura VFX (`P020_*`)** on `ServerStorage.AssetTemplates.Pigs.Legendary.P020` (distinct from `P019`'s warm amber solar aura):
   - `Head.AngelHaloAttachment`: `P020_HaloStars` (tuned to `Rate = 2.5`, max `Size = 0.18`), `P020_HeavenlyGlow`.
   - `Spine.AngelBodyAttachment`: `P020_AngelLight` (`#EBF4FF`, `Brightness = 1.45`), `P020_WingMist`.
   - `CelestialAngelPig_Mesh`: `P020_FeatherDrift` using custom feather texture `rbxassetid://137728789953381` (`LightEmission = 0.25`, `Size = 0.05 -> 0.36 -> 0.40 -> 0`, `Rate = 7`, gentle downward drift + rotation); `P020_CelestialSparkles` removed from body mesh.

---

## Playtest Verification
- **Live World Spawn & Visual Parity**: Verified `P020` side-by-side with `P002` & `P019` on `CircularStonePlaza` (1:1 body scale & ground parity, cool-heavenly aura distinct from `P019` solar aura, real drifting angel feathers visible via `rbxassetid://137728789953381`, `0` script errors).
- **Grant, Claim & Portrait UI**: Granted & claimed via `AdminPanelAction` / `MailAction`; verified **น้องหมูของฉัน** true-color 3D portrait (`PortraitUseTextureID = true`) with **`0` script errors**.
- **Saved to Roblox Cloud**: **`version 529`** (`Edit` workspace clean).

---

## Pending Next Steps
- **Phase 5 — Remaining Legendary Pigs (3/4–4/4)**: `MagmaDragonPig`, `RainbowNebulaPig` (`assets/pigs/references/concepts/05_Legendary_Pig_Options.png`). Note: confirm non-colliding BreedIds in `PigBreedRegistry` (since `P021` is occupied by `P021_CelestialStarPrincess`).
