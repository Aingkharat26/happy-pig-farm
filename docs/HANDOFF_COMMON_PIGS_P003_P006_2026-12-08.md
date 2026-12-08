# Hand-off: Common Pigs `P003`–`P006` — Blender 5.3 Assets, 2K PBR & Roblox Studio Integration (2026-12-08)

## Status
- **Roblox Place / Studio**: `[BETA TEST] HAPPY PIG FARM` (`Place ID: 117448148254928`, `Universe ID: 10780225925`, Studio `Edit` mode, saved to Roblox Cloud **`version 461`**).
- **Open Cloud Assets (Uploaded & Approved)**:
  - `P003` **Creamy Vanilla Pig (`หมูครีมวนิลา`)**: Model `114678877398972` | Color `94143133861182`, Normal `123785971042480`, Metalness `113656795831236`, Roughness `104487069254476`
  - `P004` **Peach Apricot Pig (`หมูพีชแอปริคอต`)**: Model `131869892059842` | Color `121714780280566`, Normal `123785971042480`, Metalness `88299532869629`, Roughness `125163796131460`
  - `P005` **Charcoal Berkshire Pig (`หมูดำเบิร์กเชียร์`)**: Model `85154225259397` | Color `73974351995414`, Normal `123785971042480`, Metalness `88299532869629`, Roughness `118870160762177`
  - `P006` **Dusty Lavender Pig (`หมูลาเวนเดอร์`)**: Model `127520502543284` | Color `118558859445830`, Normal `123785971042480`, Metalness `88299532869629`, Roughness `117824253765878`
- **Studio Templates**: Installed at `ServerStorage.AssetTemplates.Pigs.Common.{P003,P004,P005,P006}` with exact 1:1 parity to `P001` / `P002` (`scale = 3.05`, `Size = 2.298 × 3.050 × 3.985` studs, `minY = 0.000000`, `24` bones, `Motor6D`, `AnimationController` + `Animator`, `AnimSaves`: `01_Idle`, `02_Walk`, `06_HappyJump`, `GroundOffsetFromMesh = (0, 0, 0)`).

---

## Breed Specifications (`P003`–`P006`)
| BreedId | Species | DisplayName | DisplayNameTH | Rarity | Stars | BasePower | Price |
|---|---|---|---|---|---|---|---|
| `P003` | `CreamyVanillaPig` | Creamy Vanilla Pig | `หมูครีมวนิลา` | `Common` | 1★ | `22` | `250` coins |
| `P004` | `PeachApricotPig` | Peach Apricot Pig | `หมูพีชแอปริคอต` | `Common` | 1★ | `22` | `250` coins |
| `P005` | `CharcoalBerkshirePig` | Charcoal Berkshire Pig | `หมูดำเบิร์กเชียร์` | `Common` | 1★ | `24` | `300` coins |
| `P006` | `DustyLavenderPig` | Dusty Lavender Pig | `หมูลาเวนเดอร์` | `Common` | 1★ | `24` | `300` coins |

---

## Blender 5.3 Asset Inventory & QA
All 4 breeds were built headless on the unified `P001` v2 topology & 24-bone rig (`13,410` tris, `6,727` verts, `0.7535 × 1.3064 × 1.0000 m`, facing `-Y`, `Z = 0.0`), 2K Cycles OPTIX PBR baked, QA-checked (`qa_check.py --profile roblox` & `game`: `0` errors, `0` warnings; `rig_check.py`: `0` errors; `loop_check.py`: `loops: true` on `Idle`, `Walk`, `HappyHop`), exported (`.glb`, `.fbx`, `*_RobloxClips.json`), and visually verified:
- `assets/pigs/CreamyVanillaPig/` (`scripts/`, `textures/`, `renders/`, `exports/CreamyVanillaPig_RobloxClips.json`)
- `assets/pigs/PeachApricotPig/` (`scripts/`, `textures/`, `renders/`, `exports/PeachApricotPig_RobloxClips.json`)
- `assets/pigs/CharcoalBerkshirePig/` (`scripts/`, `textures/`, `renders/`, `exports/CharcoalBerkshirePig_RobloxClips.json`)
- `assets/pigs/DustyLavenderPig/` (`scripts/`, `textures/`, `renders/`, `exports/DustyLavenderPig_RobloxClips.json`)

---

## Modified Studio Scripts
1. `ReplicatedStorage.Shared.Config.PigBreedRegistry` — Added `P003`–`P006` rows (with Thai names), `modelRefs`, `animProfiles = "StandardPigLegacy"`, `isObtainable`.
2. `ReplicatedStorage.Shared.Config.PigEconomyConfig` — Added `P003=250`, `P004=250`, `P005=300`, `P006=300` to `PigPrices`.
3. `ServerScriptService.Pigs.PigBreedingService` — Updated `TIER_POOLS.Common = {"P001", "P003", "P004", "P005", "P006"}`.
4. `ServerScriptService.Services.FestivalGachaService` — Updated `POOLS.Common = {"P001", "P003", "P004", "P005", "P006"}`.

## Playtest Verification
- Verified `OrderedIds = {P001, P002, P003, P004, P005, P006, P023, P025, P030}`, `PigPreviews` Models, `PigTemplates.Find`, `PigPrices`, and live visual spawn of all 4 breeds with PBR `SurfaceAppearance` textures (`assets/pigs/references/concepts/Common_Pigs_Roblox_Playtest.jpg`).
- Saved to Roblox Cloud: **`version 461`**.

## Pending Next Steps
- Proceed to Phase 2: **Uncommon Pigs (`P007`–`P010`)** (`OreoSaddlePig`, `StrawberryMilkPig`, `CalicoTriColorPig`, `MintChocoChipPig`), followed by Rare (`P011`–`P014`), Epic (`P015`–`P018`), and Legendary (`P019`–`P022`).
