# Hand-off Log — SC001 Astral Thunder Pig (Secret) + Divine Thunderstrike Passive (2026-12-16)

## 1. Roblox Place / Studio Status
- **Experience**: `[BETA TEST] Raise a Piggy!` (`Place ID: 117448148254928`, `Universe ID: 10780225925`)
- **Saved Version**: **TeamCreate `v714`** (saved to Roblox Cloud after full live Playtest verification; `0` Lua script errors, `0` sound load errors).
- **Creator Account (Open Cloud)**: `userId = 1224025393`
- **Git Branch**: `DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)

---

## 2. Summary of Changes

### A. Blender 5.3 Asset, Rig, 8 Secret Animations & Living v4.5 VFX
- **Source Model Cleanup & Optimization**:
  - Backed up untouched source mesh at `D:\ModelPigHappyPigFarm\AstralThunderPig_Secret\AstralThunderPig_SourceBackup.blend`.
  - Decimated high-poly `Mesh_0` (`1,499,198` tris) to clean game-ready `AstralThunderPig_Mesh` (`8,752` verts, `17,500` tris, `0` n-gons, `0` QA errors/warnings, `ground_z = 0.0001`), preserving UV layout and exporting 1K PBR PNG maps (`Color`, `Normal`, `Roughness`, `Metallic`).
- **Rig & 8 Secret-Tier Animations** ([build_astral_animations.py](file:///d:/ModelPigHappyPigFarm/happy-pig-farm/assets/pigs/AstralThunderPig/scripts/build_astral_animations.py)):
  - `AstralThunderPig_Rig` (`23` bones: `22` deform + `Root`, `QUATERNION`, `rig_check` PASS: `0` unweighted, `0` over-4 influences).
  - 8 authored clips exported to `SC001_AnimSaves.rbxm` (`SCALE = 5.28` studs/meter) via [build_sc001_animsaves_rbxm.py](file:///d:/ModelPigHappyPigFarm/happy-pig-farm/assets/pigs/AstralThunderPig/scripts/build_sc001_animsaves_rbxm.py):
    1. `01_Idle`
    2. `02_Walk`
    3. `03_Run`
    4. `04_Eat`
    5. `05_Sleep`
    6. `06_HappyJump`
    7. `07_Secret_DivineThunderstrike` (levitation + wings flare + skyward thunder roar climax at frame 70)
    8. `08_Secret_StormHover`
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
  - Live lag-free v4.5 VFX hierarchy:
    - `SC001_AuraGround` (`SC001_GroundMotor6D`) + `SC001_GroundCrackles` + `SC001_GroundSparks`.
    - `SC001_DragonHub` (`SC001_DragonMotor6D`) -> `SC001_AuraDragon` (`SC001_AuraDragon_Body` translucent Neon `0.44` + `SC001_AuraDragon_Core_2` blazing white-gold eyes/horns/mane/orb + `SC001_DragonSparks`).
    - `SC001_CirclesOrbitHub` (`SC001_CirclesOrbitMotor6D`, 360° counter-orbit around pig) -> `SC001_SideCircle_L` & `SC001_SideCircle_R` (`SC001_CircleLMotor6D` / `SC001_CircleRMotor6D` fast self-spin), each driving a pre-allocated zero-GC **4-segment progressive cascading downward lightning chain (`Seg1..Seg4`) + 2 forks (`Fork1`, `Fork2`)** + `SC001_ImpactSparks` + `SC001_PortalCrackles` + `SC001_PortalSparks` + `SC001_PortalLight`.
    - `SC001_AuraBodyCenter`: `SC001_BoltCrackles` (`Rate = 20`) + `SC001_ThunderSparks` (`Rate = 26`) + `SC001_AuraLight`.
- **Passive Skill — `Divine Thunderstrike (อัสนีประทานพร)` (Style A)**:
  - **Shared Per-Player Cooldown** (`ServerScriptService.Services.FarmUpgradeAndFactoryService`):
    - 1x `SC001`: `10 min` (`600s`)
    - 2x `SC001`: `8 min` (`480s`)
    - 3x `SC001`: `6 min` (`360s`)
    - 4+ `SC001`: `5 min` (`300s` floor to prevent economy inflation)
  - **Strict No-Stacking Rule**: Selects 1 random active farm pig where `not PigStats.IsGoldenStruck(rec)`. Each pig can receive **`⚡ Golden-Struck (ต้องอัสนีทอง)`** at most **once** (`GoldenStruck = true`, persisted in `PigDataStore`).
  - **Centralized Multi-Channel Value Boost (`+55%` / `x1.55`)**:
    - Implemented in `ReplicatedStorage.Shared.Modules.PigStats` (`GOLDEN_STRUCK_MULT = 1.55`, `IsGoldenStruck`, `GetTraitValueMultiplier`, `GetPigSaleValue`, `GetFactoryPayout`).
    - Wired into `PigService` (direct sell & Quote), `FarmUpgradeAndFactoryService` (Factory processing payout), and `LeaderboardService` (farm valuation).
  - **Live VFX, SFX & UI Feedback**:
    - `ReplicatedStorage.Remotes.AstralThunderStrike` fires on every strike (`CasterPigId`, `TargetPigId`, `TargetName`, `OwnerUserId`, `TargetPos`).
    - Caster `SC001` updates `ThunderStrikeAt` -> `ImportedPigSkin` immediately plays `07_Secret_DivineThunderstrike` with dragon & portal surge.
    - `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD`: renders 6-segment progressive sky-to-target golden lightning strike + expanding shockwave ring + 28 golden sparks + booming thunder SFX (`rbxassetid://9118666839`, `PlaybackSpeed = 0.65`) + owner golden toast banner (`"⚡ สายฟ้าทองผ่าลงบน [ชื่อหมู]! มูลค่าเพิ่มขึ้น +55%"`), plus persistent `GoldenStruckSparks` particle & overhead **`⚡ +55%`** badge on all `GoldenStruck` pigs.
    - `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`: shows `⚡+55%` on the Rarity card, `GoldenStruckBadge` / `SC001PassiveTag` in `detail.Message`, and `+55%` bonus line in the Sell confirmation summary.
    - Admin-only test action `"TriggerDivineThunderstrike"` exposed on `PigActionExtra` for live Studio testing.

---

## 3. Verified Roblox Asset IDs (`creator.userId = 1224025393`)

| Asset Name | Type | Asset ID | Usage |
| :--- | :--- | :--- | :--- |
| `SC001_AstralThunderPig` | Model (GLB) | `132907953486594` | Skinned `AstralThunderPig_Mesh` (`23` bones, `17.5k` tris) |
| `SC001_AuraDragon_v4_5` | Model (GLB) | `116629219990259` | Perfected living orbiting Golden Aura Dragon (2 primitives: body + core) |
| `SC001_AnimSaves` | Model (RBXM) | `71475450618550` | 8 Secret-tier `KeyframeSequence` clips (`SCALE = 5.28`) |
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

## 5. Playtest QA Verification Results
- **SC001 Spawn & Hierarchy**: `Workspace.World.FarmPlots.Farm 1.Astral Thunder Pig` verified (`Mesh=true`, `Dragon=true`, `OrbitHub=true`, `CircleL=true`, `CircleR=true`, `SegsL=4`, `Crackles=true`, `Clips=8`).
- **Live VFX Motors**: `DragonMotor6D`, `CirclesOrbitMotor6D`, `CircleLMotor6D` all actively transforming during runtime.
- **Divine Thunderstrike Passive & Economy**:
  - `SaleValue C001`: Base `360` -> Golden `558` (**exact `1.550x`**).
  - `FactoryPayout C001`: Base `462` -> Golden `716` (**exact `1.550x`**).
  - Target received `GoldenStruck = true`, `GoldenStruckSparks = true`, `PigGoldenStruckBadge = true`, and Client displayed `DivineThunderToast = true`.
  - **No-Stacking verified**: Repeatedly triggered until all 11 pen pigs were struck -> `Duplicate = false`, stopped cleanly with `AllAlreadyGoldenStruck`.
- **Console**: `0` Lua errors, `0` sound load errors.

## 6. Pending Next Steps
- Publish place from Roblox Studio (`File > Publish to Roblox`) when ready to push live to players.
- Optional: Add dedicated Secret rarity celebration fanfare / collection showcase pose if more `SC002+` Secret pigs are introduced.
