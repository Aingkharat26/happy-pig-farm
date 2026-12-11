# Hand-off: Epic Pigs `P015`–`P018` — 3D Props, 2K PBR + Metallic & Roblox Studio Integration (2026-12-11)

## Status
- **Roblox Place / Studio**: `[BETA TEST] HAPPY PIG FARM` (`Place ID: 117448148254928`, `Universe ID: 10780225925`, Studio `Edit` mode, saved to Roblox Cloud **`version 496`**).
- **Open Cloud Assets (`creator.userId = "124810140"`, No-Vertex-Color `.glb`, Distinct PBR `MetalnessMap`, Approved & Active)**:
  - `P015` **Royal Crown Pig (`หมูมงกุฎราชา`)**: Model `107387187601197` | `MeshId`: `rbxassetid://115279368042974` | `ColorMap` / `TextureID`: `rbxassetid://78699938372320` | `NormalMap`: `rbxassetid://82751618854020` | `RoughnessMap`: `rbxassetid://112124850544393` | `MetalnessMap`: `rbxassetid://129877837730937`
  - `P016` **Starlight Astro Pig (`หมูดวงดาวจักรวาล`)**: Model `140192047198187` | `MeshId`: `rbxassetid://75556245531041` | `ColorMap` / `TextureID`: `rbxassetid://120111769131268` | `NormalMap`: `rbxassetid://75690244057712` | `RoughnessMap`: `rbxassetid://74993054356424` | `MetalnessMap`: `rbxassetid://131047341241237`
  - `P017` **Crystal Amethyst Pig (`หมูคริสตัลอเมทิสต์`)**: Model `111823892225474` | `MeshId`: `rbxassetid://97787495155249` | `ColorMap` / `TextureID`: `rbxassetid://106501309529419` | `NormalMap`: `rbxassetid://91564023772743` | `RoughnessMap`: `rbxassetid://120800859057367` | `MetalnessMap`: `rbxassetid://134797169706676`
  - `P018` **Ninja Shadow Pig (`หมูนินจาเงา`)**: Model `92054656834856` | `MeshId`: `rbxassetid://112115446436097` | `ColorMap` / `TextureID`: `rbxassetid://127047478717859` | `NormalMap`: `rbxassetid://117444916320815` | `RoughnessMap`: `rbxassetid://124171052114837` | `MetalnessMap`: `rbxassetid://136975621398901`
- **Studio Templates**: Installed at `ServerStorage.AssetTemplates.Pigs.Epic.{P015,P016,P017,P018}` with 1:1 `P002` / `P011`–`P014` parity:
  - Uniform `Scale = 3.05` (base pig body width `2.2981` × length `3.9845` studs exact match to `P002` & `P011`, `MinY = 0.0000`, `RootBoneWorldY = 0.0000`, `GroundOffsetFromMesh = (0, 0, 0)`).
  - Single unified skinned `MeshPart` (`24` bones, `0` bone name mismatches vs `P011`, `<Species>_MeshMotor6D`, `AnimationController` + `Animator`, `AnimSaves`: `01_Idle`, `02_Walk`, `06_HappyJump`).
  - `mesh.TextureID = sa.ColorMap` and `mesh:SetAttribute("PortraitUseTextureID", true)` applied on every Epic `MeshPart` so `ViewportFrame` / `PigPortrait3D` renders true colors in **น้องหมูของฉัน**.

---

## Breed Specifications (`P015`–`P018`)
| BreedId | Species | DisplayName | DisplayNameTH | Rarity | Stars | BasePower | Price | 3D Props, PBR & Rigging |
|---|---|---|---|---|---|---|---|---|
| `P015` | `RoyalCrownPig` | Royal Crown Pig | `หมูมงกุฎราชา` | `Epic` | 4★ | `60` | `3,500` coins | Velvet purple coat, metallic gold hooves, 3D 5-point gold royal crown with orbs & ruby gems (`Head`), 3D cream royal saddle mantle with thick metallic gold trim (`Spine`/`Chest` kNN weights, `18,182` tris, `Size: 2.2981 × 3.3853 × 3.9845` studs) |
| `P016` | `StarlightAstroPig` | Starlight Astro Pig | `หมูดวงดาวจักรวาล` | `Epic` | 4★ | `62` | `3,800` coins | Midnight-indigo satin coat, metallic gold ear tips, 3D beveled gold crescent moon on forehead (`Head`), luminous golden constellation stars & lines on both flanks (`14,150` tris, `Size: 2.2981 × 3.0500 × 3.9845` studs) |
| `P017` | `CrystalAmethystPig` | Crystal Amethyst Pig | `หมูคริสตัลอเมทิสต์` | `Epic` | 4★ | `64` | `4,200` coins | Glossy translucent-look amethyst purple crystal coat (low `Roughness` mean `0.13` body / `0.07` crystal) + glossy purple crystal hooves + 11 sharp faceted hexagonal amethyst quartz prisms along the spine (`Spine` anchor weights, `14,708` tris, `Size: 2.2981 × 3.4803 × 3.9845` studs) |
| `P018` | `NinjaShadowPig` | Ninja Shadow Pig | `หมูนินจาเงา` | `Epic` | 4★ | `65` | `4,500` coins | Matte stealth dark navy-black coat, 3D crimson ninja headband with knot & twin fluttering swallowtail ribbons (`Head`), 3D 4-point beveled gold shuriken on both flanks (`Spine`), 3D layered cream cloth ankle wraps on all 4 lower legs (isolated per-leg kNN weights, `18,174` tris, `Size: 2.2981 × 3.6782 × 3.9845` studs) |

---

## Blender 5.3 Asset Inventory & Independent QA
All 4 Epic breeds were built headlessly on the read-only `assets/pigs/NormalPig/NormalPig.blend` base topology & 24-bone armature with single non-overlapping 2K UV atlases (`U ∈ [0.01, 0.78–0.80]` base pig + `U ∈ [0.80–0.82, 0.99]` sculpted 3D props), 2K Cycles OPTIX PBR baked (`Color`, `Roughness`, `Normal`, `AO`, plus baked 2K `Metallic` maps for `P015`, `P016`, `P018` packed into glTF ORM `metallicRoughnessTexture`), and independently audited prior to Open Cloud upload:

- **QA Suite**: `qa_check.py --profile game` & `roblox`: **PASS** (`0` errors across all 4); `rig_check.py`: **PASS** (`0` errors, `24` bones, `0` unweighted, `0` >4 influences); `loop_check.py`: **PASS** (`Idle` 1–60, `Walk` 1–32, `HappyHop` 1–40 — all `loops: true`, `0` pops/hitches).
- **2K Metallic & Crystal Gloss Audit**:
  - `P015` `T_RoyalCrownPig_Metallic.png`: `min 0.000 / max 0.961` (`14.99% > 0.85` on crown, gold orbs, bezels, cape trim & hooves).
  - `P016` `T_StarlightAstroPig_Metallic.png`: `min 0.000 / max 0.949` (`16.68% > 0.85` on ear tips, 3D crescent moon & flank constellations).
  - `P017` `T_CrystalAmethystPig_Roughness.png`: crystal cluster mean `0.0700`, glossy crystal body mean `0.1308` (`Metallic = 0.0` dielectric quartz).
  - `P018` `T_NinjaShadowPig_Metallic.png`: `min 0.000 / max 0.961` (`0.663% > 0.85` on both 4-point golden flank shuriken).
- **Animated Pose Clearance (`Idle`, `Walk`, `HappyHop`)**: **`0` poke-through / clipping** verified across all 4 breeds (including `P015` mantle outer clearance `>= +2.03 mm` on `HappyHop` & `>= +12.2 mm` on `Idle`/`Walk`, and `P018` ankle wraps/headband/shuriken `0` poke verts + ribbon clearance `>= +6.4 mm` on `HappyHop`).
- **Vertex Color (`COLOR_0`) Guard**: All `color_attributes` (`PartBase`, `PartMask`, `IslandMask`, `EyeMask` / `PropData`) were stripped in-memory right before `.glb` / `.fbx` export (preserving editable `.blend` files). Independent binary `.glb` JSON inspection confirmed **`COLOR_0: ABSENT`** (`["JOINTS_0", "NORMAL", "POSITION", "TEXCOORD_0", "WEIGHTS_0"]`) across all 4 exports.
- **Asset Folders**:
  - `assets/pigs/RoyalCrownPig/` (`scripts/`, `textures/` incl. `Metallic`, `renders/`, `exports/RoyalCrownPig_RobloxClips.json`)
  - `assets/pigs/StarlightAstroPig/` (`scripts/`, `textures/` incl. `Metallic`, `renders/`, `exports/StarlightAstroPig_RobloxClips.json`)
  - `assets/pigs/CrystalAmethystPig/` (`scripts/`, `textures/`, `renders/`, `exports/CrystalAmethystPig_RobloxClips.json`)
  - `assets/pigs/NinjaShadowPig/` (`scripts/`, `textures/` incl. `Metallic`, `renders/`, `exports/NinjaShadowPig_RobloxClips.json`)

---

## Modified Studio Scripts
1. `ReplicatedStorage.Shared.Config.PigBreedRegistry` — Added `P015`–`P018` rows (Thai names, `Epic`, `4★`, `BasePower` 60/62/64/65, `"Shop / Breeding"`), `modelRefs`, `animProfiles = "StandardPigLegacy"`, `isObtainable`.
2. `ReplicatedStorage.Shared.Config.PigEconomyConfig` — Added `P015=3500`, `P016=3800`, `P017=4200`, `P018=4500` to `PigPrices`.
3. `ServerScriptService.Pigs.PigBreedingService` — Updated `TIER_POOLS.Epic` (and fallback tiers `Special`, `Legendary`, `Secret` until Phase 5) to `{"P015", "P016", "P017", "P018"}`.

---

## Playtest Verification
- **Live World Spawn & Scale Parity** (`assets/pigs/references/concepts/Epic_Pigs_Roblox_Playtest.jpg`): Verified `P002`, `P015`, `P016`, `P017`, and `P018` lined up side-by-side on the Community Plaza with full 2K `SurfaceAppearance` PBR + Metallic gold reflections + glossy amethyst sheen, `01_Idle` looping animation, exact body scale parity with `P002`, and `0` game script errors.
- **`น้องหมูของฉัน` (`My Pigs` / `PigPortrait3D`) True-Color UI** (`assets/pigs/references/concepts/Epic_Pigs_MyPigs_Verified.jpg`): Verified `ReplicatedStorage.Shared.PigPreviews.{P015..P018}` and `PigPortrait3D.Mount` (`pcall=true`, `HasSA=false`, `TextureID` active); granted all 4 Epic breeds from the Admin Control Panel (`[P015]`–`[P018]`) and verified all 4 render in true colors with 3D props intact inside `น้องหมูของฉัน` (`★★★★`).
- **Saved to Roblox Cloud**: **`version 496`** (`Edit` workspace clean, `0` temporary preview objects left behind).

---

## Pending Next Steps
- **Phase 5 — Legendary Pigs (`P019`–`P022`)**: `GoldenSunPig`, `CelestialAngelPig`, `MagmaDragonPig`, `RainbowNebulaPig` (`assets/pigs/references/concepts/05_Legendary_Pig_Options.png`). Note: Check existing `P021` (`CelestialStarPrincessPig`) ID numbering in `PigBreedRegistry` before assigning Legendary BreedIds.
