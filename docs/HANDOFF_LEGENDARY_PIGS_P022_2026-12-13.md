# Hand-off: Legendary Pigs `P022` (`MagmaDragonPig`) — 3D Dragon Horns & Wings, Demonic Red Eyes, 2K PBR + Metallic & Roblox Studio Integration (2026-12-13)

## Status
- **Roblox Place / Studio**: `[BETA TEST] HAPPY PIG FARM` (`PlaceId: 117448148254928`, `UniverseId: 10780225925`, Studio `Edit` workspace clean, saved to Roblox Cloud **`version 539`**).
- **Open Cloud Assets (`creator.userId = "124810140"`, v2 Demonic Red Eyes, Approved & Active)**:
  - `P022` **Magma Dragon Pig (`หมูมังกรแมกมา`)** *(v2 Demonic Glowing Red Eyes + Tier-5 Magma Dragon Aura VFX)*: Model `122961224610815` *(v1 `103710679655525` superseded)* | `ColorMap` / `TextureID`: `rbxassetid://84146086420487` | `NormalMap`: `rbxassetid://127140947333800` | `RoughnessMap`: `rbxassetid://79095284975125` | `MetalnessMap`: `rbxassetid://112879417026300` *(distinct & non-empty)*
- **Studio Template**: Installed at `ServerStorage.AssetTemplates.Pigs.Legendary.P022` with 1:1 `P002` / `P019` / `P020` parity:
  - Uniform `Scale = 3.05`, `Size = 3.5722 × 3.5335 × 3.9845` studs (`Size.Z = 3.9845` studs exact 1:1 parity), `MinY = 0.0000`, `RootBoneWorldY = 0.0000`.
  - Single unified skinned `MeshPart` (`MagmaDragonPig_Mesh`, `24` bones, `AnimSaves`: `01_Idle` `31` frames `Loop=true`, `02_Walk` `17` frames `Loop=true`, `06_HappyJump` `21` frames `Loop=false`).
  - `TextureID = rbxassetid://84146086420487` (`ColorMap`), `PortraitUseTextureID = true` applied so `ViewportFrame` / `PigPortrait3D` renders true colors in **น้องหมูของฉัน**.

---

## Breed Specifications (`P022`)
| BreedId | Species | DisplayName | DisplayNameTH | Rarity | Stars | BasePower | Price | Source |
|---|---|---|---|---|---|---|---|---|
| `P022` | `MagmaDragonPig` | Magma Dragon Pig | `หมูมังกรแมกมา` | `Legendary` | 5★ | `80` | `10,000` coins | `"Shop / Breeding"` |

*(Note: `P021` is occupied by `Special/CelestialStarPrincessPig`, `P023` by `AeroMechaPig`, `P025` by `SleighPig`, and `P030` by `MechaTigerV2`, so `P022` was selected as the next free ID.)*

---

## Blender 5.3 Asset Inventory & Independent QA (v2 Demonic Red Eyes)
`P022` `MagmaDragonPig` was built headlessly on the read-only `assets/pigs/NormalPig/NormalPig.blend` base topology & 24-bone armature via `assets/pigs/MagmaDragonPig/scripts/build_magma_dragon_pig.py` (using `tools/pig_pipeline/pig_common.py`):

- **Geometry & Rig**: `MagmaDragonPig_Mesh` — `18,058` tris (`<= 20,000`), `9,099` verts, `24` bones (`23` deform), `0` Root weights, single 2K UV atlas (base `U [0.01, 0.78]`, props `U [0.80, 0.99]`, `0.0%` OOB, `0.12%` overlap), 2K Cycles OPTIX 5-map PBR (`Color`, `Metallic`, `Roughness`, `Normal`, `AO`).
- **3D Props & Material Highlights**:
  - **Body & Hooves**: Matte Charcoal Volcanic Rock (`Roughness` ~0.68–0.82) with crisp non-blurry Voronoi magma cracks across torso, forehead, and legs; glowing orange-yellow lava hooves; matte charcoal snout; **demonic glowing red vertical-slit eyes** (`Roughness = 0.08`) for high-contrast readability against the charcoal face.
  - **Dragon Horns (L/R)**: Curved segmented horns (`Head` bone `1.0` weight, `max |X| = 0.08744m <= 0.090m`, embedded 3–5mm), charcoal base transitioning to glowing orange-red tips.
  - **Dragon Wings (L/R)**: 3-bay bat/dragon wings (`pc.TORSO_BONES`, `0` Root weight, embedded 3–5mm into upper back), dark charcoal wing bones/claws with glowing fiery orange-red magma membranes.
- **QA Suite**:
  - `qa_check` (`game` & `roblox`): **PASS** (`0` errors, `0` warnings, `0` floating islands, `0` z-fighting).
  - `rig_check` (`game`): **PASS** (`0` errors, `weights_on_root: 0`).
  - `loop_check`: **PASS** (`Idle` 1–60, `Walk` 1–32, `HappyHop` 1–40 — all `loops: true`, `0` pops/hitches).
  - **Pose Clearance (`--check-poke`)**: `0` overlaps across `Idle`/`Walk`/`HappyHop` (`horns_vs_ears: 77.89mm`, `wings_vs_ears: 100.3mm`, `wings_vs_tail: 339.17mm`).
  - **Vertex Color (`COLOR_0`) & ORM Verification**: Binary `.glb` JSON confirmed **`COLOR_0: ABSENT`** + packed ORM `metallicRoughnessTexture` present.
- **Asset Folder**:
  - `assets/pigs/MagmaDragonPig/` (`scripts/build_magma_dragon_pig.py`, `textures/` 2K 5-map PBR incl. `Metallic`, `renders/`, `exports/MagmaDragonPig_RobloxClips.json`)

---

## Modified Studio Scripts & Tier-5 Magma Dragon Aura VFX (`v539`)
1. `ReplicatedStorage.Shared.Config.PigBreedRegistry` — Added `P022` row (`MagmaDragonPig`, `Magma Dragon Pig`, `หมูมังกรแมกมา`, `Legendary`, `5★`, `BasePower = 80`, `"Shop / Breeding"`), `modelRefs.P022 = "P022"`, `animProfiles.P022 = "StandardPigLegacy"`, `isObtainable`.
2. `ReplicatedStorage.Shared.Config.PigEconomyConfig` — Added `P022 = 10000` to `PigPrices`.
3. `ServerScriptService.Pigs.PigBreedingService` — `TIER_POOLS.Legendary` auto-includes `P022` via `Registry.OrderedIds`.
4. `ReplicatedStorage.Shared.Modules.ImportedPigSkin` — Updated `bindTemplateAura` to match `^P019_`, `^P020_`, or `^P022_`.
5. **Tier-5 Magma Dragon Aura VFX (`P022_*`)** on `ServerStorage.AssetTemplates.Pigs.Legendary.P022` (distinct from `P019` solar embers and `P020` heavenly feathers):
   - `Head.P022_EyeAuraL` & `Head.P022_EyeAuraR` (anchored to left/right demonic eye centers on `Head` bone):
     - `P022_EyeFlameL` / `P022_EyeFlameR` (`ParticleEmitter`, fiery gold -> crimson-orange wisps drifting up/back, `LightEmission = 1.0`, `Rate = 18`, `Lifetime = 0.28..0.45`).
     - `P022_EyeGlowL` / `P022_EyeGlowR` (`ParticleEmitter`, `LockedToPart = true`, tight fiery crimson-orange eye glow halo, `LightEmission = 1.0`, `Rate = 5`).
   - `Spine.MagmaDragonAuraAttachment`:
     - `P022_MagmaLight` (`PointLight`, molten lava orange `RGB(255, 78, 12)`, `Range = 11`, `Brightness = 1.85`, `Shadows = false`).
     - `P022_MagmaEmberSmoke` (`ParticleEmitter`, glowing magma heat-embers cooling into dark volcanic smoke wisps, `LightEmission = 0.55`, `Rate = 10`, `Lifetime = 1.2..1.9`).
   - `MagmaDragonPig_Mesh`:
     - `P022_MagmaDroplets` (`ParticleEmitter`, `EmissionDirection = Top`, `Shape = Box`, `ShapeInOut = Outward`, molten lava droplets arcing with gravity `Acceleration = (0, -3.2, 0)` from incandescent yellow-white -> magma orange -> dark crusted red, `LightEmission = 0.85`, `Rate = 15`, `Lifetime = 0.65..1.15`).

---

## Playtest Verification
- **Live World Spawn & Visual Parity**: Verified `P022` side-by-side with `P002`, `P019`, and `P020` on `CircularStonePlaza` (1:1 body scale & ground parity, demonic glowing red vertical-slit eyes clearly visible against dark charcoal face, distinct Tier-5 Magma Dragon Aura VFX, `0` script errors).
- **Grant, Claim & Portrait UI**: Granted & claimed `P022` via `AdminPanelAction` / `MailAction`; verified **น้องหมูของฉัน** true-color 3D portrait (`PortraitUseTextureID = true`) shows demonic red eyes and magma details with **`0` script errors**.
- **Saved to Roblox Cloud**: **`version 539`** (`Edit` workspace & `ServerStorage` clean).

---

## Pending Next Steps
- **Phase 5 — Remaining Legendary Pig (4/4)**: `RainbowNebulaPig` (`assets/pigs/references/concepts/05_Legendary_Pig_Options.png`, Panel D). Note: `P021`, `P022`, `P023`, `P025`, `P030` are occupied, so check `P024` as the next free `BreedId`.
