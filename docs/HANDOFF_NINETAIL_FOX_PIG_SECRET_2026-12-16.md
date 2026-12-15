# Hand-off: SC002 Nine-Tail Fox Pig (Secret Tier — หมูจิ้งจอกเก้าหาง)

- **Date:** 2026-12-16
- **Roblox Place:** `[BETA TEST] Raise a Piggy!` (`PlaceId: 117448148254928`, `UniverseId: 10780225925`)
- **Studio Save Status:** Saved to Roblox **TeamCreate v726**
- **Git Branch:** `DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)

---

## 1. Summary of Deliverables

### A. Blender 5.3 Model, 35-Bone Flowing 10-Tail Rig, 9 Secret Animations & VFX
Built from the user's open high-poly 10-tail fox pig source mesh (`Mesh_0`, 1.5M tris -> optimized game-ready mesh `8,726` verts / `17,500` tris with 1K PBR maps), incorporating every user refinement:
- **Zero Halo Crown Bone**: Strictly removed any bone on the sculpted golden back halo crown (`Halo_Crown` absent); the sculpted golden crown moves solidly with the upper body/head.
- **All 10 Fox Tails Rigged with Flowing 2-Segment Chains (`35` Bones total)**:
  - `Root`, `Body`, `Spine`, `Head`, `Ear_L`, `Ear_R`, 4 legs + hooves (`8`), `Tail_Root`, and **10 individual 2-segment flowing tail chains (`Tail_01_1/2` .. `Tail_10_1/2` = 20 tail bones)** with `bad_zero = 0`, `bad_over4 = 0`.
- **9 Secret Animation Clips (`SCALE = 4.25`)**:
  - `01_Idle`, `02_Walk`, `03_Run`, `04_Eat`, `05_Sleep`, `06_HappyJump`, `07_Secret_FoxSpiritShowcase`, `08_Secret_KitsuneDash`, and **`09_Secret_FoxFireCast`** (151 frames / 5.0s skill cast animation).
- **Polished Secret VFX (`build_foxfire_vfx.py` & `NineTailFoxPig_Secret_HeroBeauty.png`)**:
  - **Concentric Golden Runic Halo Ring (`VFX_RunicHalo`)**: Measured directly against the sculpted golden crown circle `(0.0, -0.1145, 0.6463)` (`r = 0.260`), placed concentrically flush behind it at `(0.0, -0.092, 0.6463)` (`sh = 0.345`) and parented to the `Head` bone so it stays centered on the golden Halo Crown across every animation frame.
  - **3 Organic Floating Fox-Fire Orbs (`VFX_FoxOrb_1..3`)**: Independent tilted elliptical 3D flowing orbits (no rigid shared stick), with pulsing Fresnel aura haze shells, velocity-leaning soft flame plumes, and mini orbiting sparks.
  - **12 Silky Undulating Ground Fire Ribbons (`VFX_FireRibbon_00..11`)**: Travelling-wave Shape Keys (`FlowSin`/`FlowCos`) + feathered gradient silk-flame shader rising smoothly from the glowing Runic Ground Circle.
  - **2 Clean Golden Translucent Spirit Wolves (`VFX_SpiritWolf_1..2`)**: Articulated 3-part (`Wolf_Body`, `Wolf_FrontLegs`, `Wolf_HindLegs`) galloping in a 360° circle around the pig with pumping legs and **zero flame blobs/stiff tail cones attached**.
  - **10 Bone-Attached Tail Flames (`VFX_TailFlame_01..10`)**: Parented directly to `Tail_01_2..Tail_10_2`, sized neatly over the red fur tip region of each tail.
  - **6 Floating Ruby Crystal Shards (`VFX_CrystalShard_1..6`)** + **74 Crimson-Gold Starburst Sparks**.

### B. Roblox Studio Template (`ServerStorage.AssetTemplates.Pigs.Secret.SC002`)
- **Stage-Progressive Secret VFX (`SC002Stage = 1 | 2 | 3`)** driven live in `ImportedPigSkin.stepNineTailFoxAura`:
  - **Stage 1 (`Baby`)**: Rotating Runic Ground Circle (`SC002_AuraGround`) + **6 Silky Swaying Spirit-Flame Beams (`SC002_GroundRibbon_1..6`)** + Ground Fire Vortex & Sparks + Aura Light.
  - **Stage 2 (`Juvenile`)**: + Concentric `SC002_RunicHalo` (at `(0, 2.747, -0.391)`, size `2.94`, tracking live `Head` Bone delta) + **3 Independent Organic Floating Fox-Fire Orbs (`SC002_FoxOrbMotor_1..3`)** with world-space trailing flames & embers + 6 Floating Crystal Shards + 10 Bone-Attached `SC002_TailFlame` emitters + Body Flame Aura.
  - **Stage 3 (`Adult`)**: + **2 Clean Golden Translucent Spirit Wolves** (`SC002_WolvesOrbitMotor6D`, exact shoulder/hip `C0`/`C1` pivots derived from `RAW` mesh centers so ears point `+Y` up & legs hang `-Y` below chest/hips, orbiting `-Y` clockwise so BOTH `WolfL` and `WolfR` gallop **head-first** 360° around the pig — raycast verified!) + **Passive Skill `🔥 Fox-Fire` UNLOCKED**.

### C. Secret Passive Skill — `🔥 Fox-Fire (ไฟจิ้งจอกเก้าหาง — Ahri W Concept)`
- **Trigger Rules**: **Adult `SC002` ONLY**, shared per-player cooldown **10 minutes (`600s`)**, slightly reduced when owning multiple Adult `SC002` pigs (`2x = 8m`, `3x = 6m`, `4+ = 5m` floor). **2% Jackpot trigger rate (`0.02`)** (silent cooldown reset on miss).
- **On 2% Proc**:
  1. **Cast & Speed Burst**: Caster plays **`09_Secret_FoxFireCast`** (5.0s priority-locked) + gains **`+50%` Movement Speed for 5 seconds** (`FoxFireSpeedUntil`, plays `08_Secret_KitsuneDash` when moving) + plays heavenly bell (`9114826043`) & spirit flame (`9114374049`).
  2. **Auto-Lock Homing Seekers**: 3 glowing crimson-gold Fox-Fire seeker orbs swirl swiftly around caster `SC002`, then launch in curved Bezier homing trajectories into **3 random un-blessed active farm pigs** (1 orb per pig), erupting in **Crimson-Gold Spirit Flame Pillars** on impact.
  3. **Permanent `🔥 Fox-Fire Blessing` on the 3 Targets** (persisted in `PigDataStore` until sold/processed):
     - **Value Boost (`+35%` to `+55%`)**: Random integer `35..55`, multiplied inside centralized `PigStats.GetTraitValueMultiplier` across Sell/Quote, Factory Payout, and Leaderboard.
     - **Synergy with `SC001` (`⚡ GoldenStruck`)**: Multiplicative stacking (`1.55 × (1 + pct/100)`, up to `2.4025x`!).
     - **No Self-Stacking**: Pigs with `FoxFireBlessed == true` are never targeted again.
     - **Permanent `+50%` Movement Speed**: Applied live in `PigAI.Move`.
     - **Growth / Pregnancy / Adult Bonus**:
       - Baby/Juvenile -> instantly reduces remaining growth time by **20%**.
       - Pregnant -> instantly reduces remaining pregnancy time by **20%**.
       - Adult -> grants **`+30%` coin/production bonus (`FoxFireProdBonus = 0.30`)** applied in `ExpeditionService` and `AdventureService`.
  4. **VFX & UI**:
     - Global Farm Toast (`🔥 [SECRET] สกิล Fox-Fire ทำงาน! ลูกไฟจิ้งจอกพุ่งล็อกเป้าหมายหมู %d ตัว!`).
     - Persistent 60 FPS orbiting small glowing Fox-Fire spirit orb (`FoxFireBlessedOrb`) + overhead badge **`🔥 Fox-Fire (+XX%)`** stacked cleanly with `⚡ +55%`, `Pregnant`, and `Sick` badges.
     - Displayed in `PigInspectController` (Rarity card, detail message, passive tag, and Sell confirmation summary).

---

## 2. Verified Roblox Asset IDs (`Creator UserId: 1224025393`)

| Asset | Type | Roblox Asset ID |
|---|---|---|
| `SC002_NineTailFoxPig` (35-bone 10-tail GLB) | Model | `105063695743323` |
| `SC002_AnimSaves_9Clips` (9 clips RBXM, `SCALE=4.25`) | Model | `74189547885559` |
| `SC002_SpiritWolf_Articulated` (3-part GLB) | Model | `116295981725137` |
| `SC002_FoxFireOrb` (Faceted Ruby-Gold Orb GLB) | Model | `91522256898776` |
| `SC002_CrystalShard` (Ruby Crystal Shard GLB) | Model | `95819460348554` |
| `T_SC002_Color` (1K PBR Albedo) | Image | `rbxassetid://96448424573282` |
| `T_SC002_Normal` (1K PBR Normal) | Image | `rbxassetid://85536051227816` |
| `T_SC002_Roughness` (1K PBR Roughness) | Image | `rbxassetid://110528468338854` |
| `T_SC002_Metallic` (1K PBR Metallic) | Image | `rbxassetid://100267187725751` |
| `T_SC002_FX_GroundRune` | Image | `rbxassetid://81831931298651` |
| `T_SC002_FX_RunicHalo` | Image | `rbxassetid://102454760613210` |
| `T_SC002_FX_FoxFireSpark` | Image | `rbxassetid://89590127392798` |
| `T_SC002_FX_FlameWisp` | Image | `rbxassetid://115294068956892` |

---

## 3. Exact Studio Paths Modified

- `ServerStorage.AssetTemplates.Pigs.Secret.SC002`
- `ReplicatedStorage.Remotes.FoxFireCast` (auto-created on server boot)
- `ReplicatedStorage.Shared.Config.PigBreedRegistry` (`SC002`, `BodyScale = 1.32`, `AnimationProfile = "NineTailFoxAura"`, `BreedingEnabled = true`)
- `ReplicatedStorage.Shared.Config.PigEconomyConfig` (`PigPrices.SC002 = 55000`)
- `ReplicatedStorage.Shared.Config.Localization` (`FoxFireToast`, `FoxFireBadge`, `SC002PassiveTag`)
- `ReplicatedStorage.Shared.Types.PigData` (`FoxFireBlessed`, `FoxFireBonusPct`, `FoxFireProdBonus`)
- `ReplicatedStorage.Shared.Modules.PigStats` (`IsFoxFireBlessed`, `GetFoxFireBonusPct`, multiplicative `GetTraitValueMultiplier`)
- `ReplicatedStorage.Shared.Modules.ImportedPigSkin` (`bindNineTailFoxAura`, `stepNineTailFoxAura`, `FoxFireCastAt` & `FoxFireSpeedUntil` animation wiring)
- `ServerScriptService.Data.PigDataStore` (persist & sanitize Fox-Fire fields)
- `ServerScriptService.Pigs.PigAI` (`+50%` Movement Speed for `FoxFireBlessed` targets & caster 5s `FoxFireSpeedUntil` burst)
- `ServerScriptService.Services.PigService` (publish attributes & include Fox-Fire fields in `Quote`)
- `ServerScriptService.Services.FarmUpgradeAndFactoryService` (`Service.TriggerFoxFire`, shared cooldown tick, admin test hook `"TriggerFoxFire"`, combined `SaleMultiplier` sync)
- `ServerScriptService.Services.ExpeditionService` & `ServerScriptService.Services.AdventureService` (`+30%` Adult `FoxFireProdBonus` coin multiplier)
- `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD` (`playFoxFireCastVFX`, 3 homing seekers + impact pillars, `FoxFireGlobalToast`, 60 FPS orbiting `FoxFireBlessedOrb`, stacked `PigFoxFireBadge`)
- `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController` (Rarity card tags, passive description, Sell confirmation summary)

---

## 4. Playtest QA Results (Passed — 0 `SC002`/Fox-Fire Errors)

- **Rig & Template Verification**: `35` Bones (`Halo_Crown = false`), `9` KeyframeSequences (`09_Secret_FoxFireCast` verified), `10` bone-attached `SC002_TailFlame`, `6` `SC002_GroundRibbon`, `3` independent `SC002_FoxOrbMotor`, `0` `SC002_WolfFireFlames`.
- **Stage-Progressive VFX Verified Side-by-Side**:
  - `Baby`: Ground `0.06` + Ribbons `true` | Halo `1.00`, Orbs `1.00`, TailFlames `false`, Wolves `1.00` | Passive cast blocked (`NoAdultNineTailFoxPig`).
  - `Juvenile`: Ground `0.06` + Ribbons `true` + Halo `0.05` + Orbs `0.04` + TailFlames `true` | Wolves `1.00`.
  - `Adult`: Ground `0.06` + Ribbons `true` + Halo `0.05` + Orbs `0.04` + TailFlames `true` + Wolves `0.34` | Passive UNLOCKED.
- **Fox-Fire Live Trigger & Synergy**:
  - Verified live cast blessed 3 pigs (`+44%`, `+38%`, `+37%`, Adult `Prod = 0.30`, Baby/Juvenile `Prod = 0` with `-20%` remaining growth), spawned `3` `PigFoxFireBadge` HUDs & `3` orbiting `FoxFireBlessedOrb`s, and enforced No Self-Stacking (`AllAlreadyFoxFireBlessed` on repeat).
  - Verified exact multiplicative Synergy math (`GoldenStruck x1.55 × FoxFire +55% = x2.4025`) in both `PigStats.GetPigSaleValue` and `PigStats.GetFactoryPayout`.

---

## 5. Local Files Mirrored to Git (`happy-pig-farm`)

- `assets/pigs/NineTailFoxPig/scripts/rig_and_animate_sc002.py`
- `assets/pigs/NineTailFoxPig/scripts/build_sc002_animsaves_rbxm.py`
- `assets/pigs/NineTailFoxPig/scripts/gen_foxfire_vfx_textures.py`
- `assets/pigs/NineTailFoxPig/scripts/build_foxfire_vfx.py`
- `assets/pigs/NineTailFoxPig/textures_vfx/T_SC002_FX_*.png` (4 VFX textures)
- `assets/pigs/NineTailFoxPig/renders/NineTailFoxPig_Secret_HeroBeauty.png`
- `docs/HANDOFF_NINETAIL_FOX_PIG_SECRET_2026-12-16.md`
