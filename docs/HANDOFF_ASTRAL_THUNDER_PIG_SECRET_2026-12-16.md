# Hand-off Log — SC001 Astral Thunder Pig (Secret) + Divine Thunderstrike Passive (2026-12-16)

## 1. Roblox Place / Studio Status
- **Experience**: `[BETA TEST] Raise a Piggy!` (`Place ID: 117448148254928`, `Universe ID: 10780225925`)
- **Saved Version**: **TeamCreate `v721`** (saved to Roblox Cloud after full live Playtest verification; `0` Lua script errors, `0` sound load errors, `0` console warnings).
- **Creator Account (Open Cloud)**: `userId = 1224025393`
- **Git Branch**: `DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)

---

## 2. Summary of Changes

### A. Blender 5.3 Asset, Rig, 8 Secret Animations & Living v4.5 VFX
- **Source Model Cleanup & Optimization**:
  - Backed up untouched source mesh at `D:\ModelPigHappyPigFarm\AstralThunderPig_Secret\AstralThunderPig_SourceBackup.blend`.
  - Decimated high-poly `Mesh_0` (`1,499,198` tris) to clean game-ready `AstralThunderPig_Mesh` (`8,752` verts, `17,500` tris, `0` n-gons, `0` QA errors/warnings, `ground_z = 0.0001`), preserving UV layout and exporting 1K PBR PNG maps (`Color`, `Normal`, `Roughness`, `Metallic`).
- **Rig & 9 Secret-Tier Animations** ([build_astral_animations.py](file:///d:/ModelPigHappyPigFarm/happy-pig-farm/assets/pigs/AstralThunderPig/scripts/build_astral_animations.py)):
  - `AstralThunderPig_Rig` (`23` bones: `22` deform + `Root`, `QUATERNION`, `rig_check` PASS: `0` unweighted, `0` over-4 influences, quaternion hemisphere continuity for silky 360° spins).
  - 9 authored clips exported to `SC001_AnimSaves.rbxm` (`SCALE = 5.28` studs/meter, `527,326` bytes) via [build_sc001_animsaves_rbxm.py](file:///d:/ModelPigHappyPigFarm/happy-pig-farm/assets/pigs/AstralThunderPig/scripts/build_sc001_animsaves_rbxm.py):
    1. `01_Idle`
    2. `02_Walk`
    3. `03_Run`
    4. `04_Eat`
    5. `05_Sleep`
    6. `06_HappyJump`
    7. `07_Secret_DivineThunderstrike` (levitation + wings flare + skyward thunder roar climax at frame 70)
    8. `08_Secret_StormHover`
    9. `09_Secret_ThunderCast` (**5.0s / 151f dedicated Secret Skill Cast animation**: Thunder Coil Crouch → Explosive Ascension + 360° Heroic Tornado Spin → Skyward Summon Climax Roar → Thunder Command Slam Thrust → Regal Touchdown)
- **User-Directed Secret VFX v4.5** ([build_astral_vfx.py](file:///d:/ModelPigHappyPigFarm/happy-pig-farm/assets/pigs/AstralThunderPig/scripts/build_astral_vfx.py)):
  - **Living Celestial Golden Aura Dragon** (`VFX_AuraDragon` -> `SC001_AuraDragon_v4.glb`): sleek translucent golden spirit body with Voronoi energy scale veins, dorsal flame ridge, ethereal claws, blazing white-gold eyes, roaring jaws with thunder orb, swept antler horns, flowing whiskers, smooth C²-continuous swan-neck arch (head gazing proudly forward-level, never upturned, never obstructing the pig's face/armor), animated `WAVE` slither + 360° wide orbit.
  - **Twin Opposite-Side Glowing Magic Circles** (`VFX_SideCircle_L` & `VFX_SideCircle_R`): BOTH spin rapidly on their own face axis (`±720°`) AND orbit 360° around the pig (counter-orbiting the dragon via `VFX_MagicCircles_OrbitPivot`).
  - **Progressive Cascading Downward Fractal Lightning ("ไล่ค่อยผ่าลงมา")**: organic midpoint-displaced dual-layer lightning (hot white-gold core + amber plasma halo) with branching forks animating top-to-bottom (`bevel_factor_end` -> `bevel_factor_start`) into glowing ground impact flashes — zero stiff body-wrapping tubes and zero ground obelisks.
  - **Rich Electric Aura**: rising ground rune arcs, horn/wing electric wisps, 3D crossed golden sparks, and clean flat rotating Golden Ground Rune Circle.
  - Saved live scene: `D:\ModelPigHappyPigFarm\AstralThunderPig_Secret\AstralThunderPig_Secret_AnimatedVFX.blend`.
  - Hero Beauty Render: [AstralThunderPig_Secret_HeroBeauty.png](file:///d:/ModelPigHappyPigFarm/happy-pig-farm/assets/pigs/AstralThunderPig/renders/AstralThunderPig_Secret_HeroBeauty.png).

### B. Roblox Studio Integration (`SC001` Template, Scripts & Secret Passive Skill)
- **Studio Template**: `ServerStorage.AssetTemplates.Pigs.Secret.SC001`
  - Attributes: `BreedId = "SC001"`, `Species = "AstralThunderPig"`, `Rarity = "Secret"`, `GroundOffsetFromMesh = Vector3.new(0, 0, 0)`, `AstralThunderAura = true`, `AstralThunderVersion = 4`, `PortraitUseTextureID = true`, `PortraitHasOuterAura = true`.
  - **Stage-Progressive VFX Evolution (`SC001Stage = 1 | 2 | 3` in `ImportedPigSkin`)**:
    - **Stage 1 (`Baby`)**: Ground Aura ONLY (`SC001_AuraGround`, `SC001_GroundCrackles`, `SC001_GroundSparks`, soft `SC001_AuraLight`). Twin circles, cascading bolts, body crackles, dragon, and passive skill are locked/hidden.
    - **Stage 2 (`Juvenile`)**: Unlocks **Twin Opposite-Side Orbiting & Self-Spinning Magic Circles** (`SC001_CirclesOrbitHub`, `SC001_SideCircle_L`/`R`) + **Dual-Layer Solid Glowing Cascading Lightning (`Seg1..Seg4` white-gold core + `SegHalo1..SegHalo4` golden plasma glow + `Fork1..2` + `ForkHalo1..2`, `Texture = ""`, live-locked to `Motor6D.C0` with `0.000` stud alignment error)** + body electric crackles (`SC001_BoltCrackles`, `SC001_ThunderSparks`). Aura Dragon & passive skill still locked.
    - **Stage 3 (`Adult`)**: Full Secret Awakening — unlocks **Living Golden Aura Dragon** (`SC001_DragonHub` -> `SC001_AuraDragon_Body` + `SC001_AuraDragon_Core_2` + `SC001_DragonSparks`) AND **Passive Skill (`Divine Thunderstrike`)**!
- **Passive Skill — `Divine Thunderstrike (อัสนีประทานพร)`**:
  - **Adult-Only Caster & Cadence** (`ServerScriptService.Services.FarmUpgradeAndFactoryService`):
    - Only **Adult** `SC001` pigs in the active pen activate the skill.
    - Casts every **10 minutes (`600s`)**, ALWAYS playing the Adult `SC001`'s 5.0-second **`09_Secret_ThunderCast`** animation (locked through completion even while walking) + golden caster surge ring + sky-to-target lightning VFX!
    - **2% Proc Chance (`THUNDER_PROC_CHANCE = 0.02`)**: On proc, permanently grants **`⚡ Golden-Struck (ต้องอัสนีทอง)`** (`GoldenStruck = true`, **+55% / x1.55** sale value across all channels, strict **No-Stacking**, persisted in `PigDataStore`). On non-proc (98%), shows subtle feedback Toast (`ยังไม่ติดบัฟ • โอกาส 2%`).
  - **Centralized Multi-Channel Value Boost (`+55%` / `x1.55`)**:
    - Implemented in `ReplicatedStorage.Shared.Modules.PigStats` (`GOLDEN_STRUCK_MULT = 1.55`, `IsGoldenStruck`, `GetTraitValueMultiplier`, `GetPigSaleValue`, `GetFactoryPayout`).
    - Wired into `PigService` (direct sell & Quote), `FarmUpgradeAndFactoryService` (Factory processing payout), and `LeaderboardService` (farm valuation).
  - **Live VFX, SFX & UI Feedback**:
    - `ReplicatedStorage.Remotes.AstralThunderStrike` fires on every cast (`CasterPigId`, `TargetPigId`, `TargetName`, `OwnerUserId`, `Proc`, `BonusPct`).
    - Caster `SC001` updates `ThunderStrikeAt` -> `ImportedPigSkin` immediately plays `09_Secret_ThunderCast` with dragon & twin-portal lightning storm surge.
    - `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD`: renders caster surge ring + 6-segment progressive sky-to-target golden lightning strike + expanding shockwave ring + 28 golden sparks + booming thunder SFX (`rbxassetid://9118666839`, `PlaybackSpeed = 0.65`) + owner golden Toast (proc & non-proc variants), plus persistent `GoldenStruckSparks` starbursts + `GoldenStruckBolts` subtle crackling golden lightning bolts around the pig's body + overhead **`⚡ +55%`** badge on all `GoldenStruck` pigs (verified `Sparks=true, Bolts=true` on proc and clean toggle-off).
    - `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`: shows `⚡+55%` on the Rarity card, `GoldenStruckBadge` / `SC001PassiveTag` in `detail.Message`, and `+55%` bonus line in the Sell confirmation summary.
    - Admin-only test action `"TriggerDivineThunderstrike"` on `PigActionExtra` (supports normal 2% roll or `"ForceProc"` for deterministic verification).

---

## 3. Verified Roblox Asset IDs (`creator.userId = 1224025393`)

| Asset Name | Type | Asset ID | Usage |
| :--- | :--- | :--- | :--- |
| `SC001_AstralThunderPig` | Model (GLB) | `132907953486594` | Skinned `AstralThunderPig_Mesh` (`23` bones, `17.5k` tris) |
| `SC001_AuraDragon_v4_5` | Model (GLB) | `116629219990259` | Perfected living orbiting Golden Aura Dragon (2 primitives: body + core) |
| `SC001_AnimSaves_9Clips` | Model (RBXM) | `87355517493996` | 9 Secret-tier `KeyframeSequence` clips including `09_Secret_ThunderCast` (`SCALE = 5.28`) |
| `T_SC001_Color` | Image (PNG) | `rbxassetid://113561360746346` | 1K PBR Base Color (`SurfaceAppearance` + `TextureID`) |
| `T_SC001_Normal` | Image (PNG) | `rbxassetid://117043306540064` | 1K PBR Normal Map |
| `T_SC001_Roughness` | Image (PNG) | `rbxassetid://72022798384544` | 1K PBR Roughness Map |
| `T_SC001_Metallic` | Image (PNG) | `rbxassetid://138306972701542` | 1K PBR Metallic Map |
| `T_SC001_FX_GroundCircle` | Image (PNG) | `rbxassetid://84317749831599` | Flat rotating golden ground rune circle decal |
| `T_SC001_FX_RuneRing` | Image (PNG) | `rbxassetid://105710097086025` | Twin orbiting/spinning upper magic circle portals |
| `T_SC001_FX_LightningSpark` | Image (PNG) | `rbxassetid://99983677016515` | Starburst sparks (SC001 aura + GoldenStruck target sparks) |
| `T_SC001_FX_GoldenBolt` | Image (PNG) | `rbxassetid://138961355361352` | Cascading portal lightning Beams + crackling aura emitters |
| `StoneRumble` (Thunder SFX) | Audio (Verified) | `rbxassetid://9118666839` | Deep thunderclap SFX on `Divine Thunderstrike` (`PlaybackSpeed = 0.65`) |

---

## 4. Modified Studio Scripts & Local Files

### Roblox Studio Scripts
- `ReplicatedStorage.Shared.Config.PigBreedRegistry` (`SC001`, `AstralThunderPig`, `"Secret"`, `6★`, `BasePower = 95`, `"Breeding"`, `BodyScale = 1.45`, `AnimationProfile = "AstralThunderAura"`)
- `ReplicatedStorage.Shared.Config.PigEconomyConfig` (`SC001 = 50000`)
- `ReplicatedStorage.Shared.Config.Localization` (`GoldenStruckToast`, `GoldenStruckBadge`, `SC001PassiveTag`)
- `ReplicatedStorage.Shared.Types.PigData` (`GoldenStruck: boolean?`)
- `ReplicatedStorage.Shared.Modules.PigStats` (`GOLDEN_STRUCK_MULT = 1.55`, centralized `GetPigSaleValue` & `GetFactoryPayout`)
- `ReplicatedStorage.Shared.Modules.ImportedPigSkin` (`bindAstralThunderAura`, `stepAstralThunderAura` v4.5 dual-orbit circles + progressive 4-segment cascading lightning + living dragon orbit)
- `ServerScriptService.Data.PigDataStore` (persist `GoldenStruck`)
- `ServerScriptService.Services.PigService` (attributes `GoldenStruck`, `SaleMultiplier`, centralized `GetPigSaleValue`, `Quote.GoldenStruck`)
- `ServerScriptService.Services.LeaderboardService` (centralized `GetPigSaleValue`)
- `ServerScriptService.Services.FarmUpgradeAndFactoryService` (centralized `GetFactoryPayout`, `Remotes.AstralThunderStrike`, shared per-player passive cooldown loop, No-Stacking, admin `TriggerDivineThunderstrike`)
- `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD` (sky-to-target lightning strike VFX + thunder SFX + golden Toast + persistent `GoldenStruckSparks` + overhead `⚡ +55%` badge)
- `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController` (`⚡+55%` Rarity badge, `SC001PassiveTag` & `GoldenStruckBadge` message, Sell confirmation `+55%` bonus)

### Synced Repository Files (`happy-pig-farm`)
- `assets/pigs/AstralThunderPig/scripts/build_astral_animations.py`
- `assets/pigs/AstralThunderPig/scripts/build_sc001_animsaves_rbxm.py`
- `assets/pigs/AstralThunderPig/scripts/gen_astral_vfx_textures.py`
- `assets/pigs/AstralThunderPig/scripts/build_astral_vfx.py`
- `assets/pigs/AstralThunderPig/textures_vfx/T_SC001_FX_*.png`
- `assets/pigs/AstralThunderPig/renders/AstralThunderPig_Secret_HeroBeauty.png`
- `docs/HANDOFF_ASTRAL_THUNDER_PIG_SECRET_2026-12-16.md`

---

## 5. Playtest QA Verification Results (`v716`)
- **AnimSaves 9 Clips**: `AnimSaves Clips=9`, `Has09ThunderCast=true` verified on spawned `SC001`.
- **Stage-Progressive VFX & Solid Cascading Portal Lightning**:
  - `Stage 1 (Baby)`: `GroundVis=true`, `RingVis=false`, `CracklesOn=false`, `DragonVis=false`, `SegLit=0`, `HaloLit=0`.
  - `Stage 2 (Juvenile)`: `GroundVis=true`, `RingVis=true`, `CracklesOn=true`, `DragonVis=false`, `SegLit=33`, `HaloLit=33`, `N0Err=0.000`, `N4Y=0.12`.
  - `Stage 3 (Adult)`: `GroundVis=true`, `RingVis=true`, `CracklesOn=true`, `DragonVis=true`, `SegLit=21`, `HaloLit=21`, `N0Err=0.000`, `N4Y=0.12`.
- **Divine Thunderstrike Passive (Adult-Only, 10m, 2% Chance) & Economy**:
  - Normal 2% roll cast: `ok=true`, `Proc=false`, caster plays `09_Secret_ThunderCast` + surge ring + strike VFX.
  - `ForceProc` cast: `ok=true`, `Proc=true`, target gets `GoldenStruck=true`, `Toast=true`, `Badge=true`, `SaleValue` & `FactoryPayout` exact **`1.550x`**, strict No-Stacking verified.
- **Console**: `0` Lua errors, `0` sound load errors, `0` warnings.

## 6. Pending Next Steps
- Publish place from Roblox Studio (`File > Publish to Roblox`) when ready to push live to players.
- Optional: Add dedicated Secret rarity celebration fanfare / collection showcase pose if more `SC002+` Secret pigs are introduced.
