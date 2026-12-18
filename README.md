# Raise a Piggy! (formerly Happy Pig Farm) — 3D Remodel Assets & Pipeline

3D stylized asset library, Blender 5.3 headless generation scripts, PBR baked textures, glTF/GLB exports, and Roblox Studio remodel documentation for **`[BETA TEST] HAPPY PIG FARM`** (`Place ID: 117448148254928`, `Universe ID: 10780225925`).

---

## Project Structure

```text
raise-a-piggy/
├── README.md
├── .gitignore
├── docs/
│   ├── HANDOFF_ASTRAL_THUNDER_PIG_SECRET_2026-12-16.md # SC001 Astral Thunder Pig (Secret) 9 anims (09_Secret_ThunderCast), Stage-Progressive VFX, Solid Cascading Lightning, Adult 10m 2% Passive & Studio v716
│   ├── HANDOFF_IRON_PIG_MK85_SPECIAL_2026-12-16.md # SP003 Iron Pig MK 85 (Special) Blender 5.3 sculpted MK 85 armor, fixed spiral tail, 10 collections, GN surface nanotech growth, 7-phase 60fps transform, Idle + 7 game clips & Roblox GLB
│   ├── HANDOFF_NINETAIL_FOX_PIG_SECRET_2026-12-16.md # SC002 Nine-Tail Fox Pig (Secret) 35-bone 10-tail rig, 9 clips (09_Secret_FoxFireCast), Stage-Progressive VFX (Concentric Halo, Organic Orbs, Silky Ribbons, Head-First Galloping Spirit Wolves), Fox-Fire Passive & Synergy
│   ├── HANDOFF_CARE_AND_SHOWER_ANIMATIONS_2026-12-07.md # PigShower 4-part animations, water VFX & care props
│   ├── HANDOFF_CHIBI_CHARACTERS_2026-12-06.md   # 3-Character Chibi Pack (FarmerBoy, PinkPigGirl, ReindeerGirl)
│   ├── HANDOFF_CHRISTMAS_FOUNTAIN_2026-12-07.md # Permanent Plaza Fountain + Toggleable Christmas Overlay (v386)
│   ├── HANDOFF_CHRISTMAS_TERRAIN_2026-12-06.md  # Phase 4: Base Terrain, Christmas Theme, Day/Night & SeasonSwitcher
│   ├── HANDOFF_FARMER_BEN_AND_UX_2026-12-06.md  # Farmer Ben, Guided Tutorial, Logo & Farm UX handoff
│   ├── HANDOFF_FARMER_BEN_GUIDE_COLORING_2026-12-15.md # Farmer Ben Guide high-poly Blender 5.3 100% reference-faithful coloring & 360° PBR look-dev
│   ├── HANDOFF_FARM_REMODEL_2026-12-06.md       # Full 3D remodel plan & handoff notes
│   ├── HANDOFF_LOG_2026-12-04.md
│   ├── HANDOFF_LOG_2026-12-06.md
│   ├── HANDOFF_MECHA_PIG_WHITE_TIGER_2026-12-07.md # Transforming Robotic Pig <-> White Tiger native Blender 5.3 rig, VFX & 10 Actions
│   ├── HANDOFF_NORMAL_PIG_3D_2026-12-06.md      # Cute 3D Normal Pig Blender 5.3 asset, rig, anims & PBR handoff
│   ├── HANDOFF_NORMAL_PIG_REF_2026-12-06.md     # Cute 3D Normal Pig Blender orthographic reference pack
│   ├── HANDOFF_P002_SPOTTED_MOCHA_PIG_2026-12-07.md # P002 Spotted Mocha Pig Blender 5.3 asset, 2K PBR & Roblox Studio integration (v391)
│   ├── HANDOFF_PIG_BREED_CONCEPTS_2026-12-08.md # 20-breed concept sheets across Common/Uncommon/Rare/Epic/Legendary
│   ├── HANDOFF_COMMON_PIGS_P003_P006_2026-12-08.md # Common Pigs P003–P006 Blender 5.3 + Roblox Studio (v461)
│   ├── HANDOFF_UNCOMMON_PIGS_P007_P010_2026-12-08.md # Uncommon Pigs P007–P010 & PigPortrait3D true-color fix (v468)
│   ├── HANDOFF_RARE_PIGS_P011_P014_2026-12-08.md # Rare Pigs P011–P014 (3D props, 2K PBR, Studio v474)
│   ├── HANDOFF_EPIC_PIGS_P015_P018_2026-12-11.md # Epic Pigs P015–P018 (3D props, 2K PBR+Metallic, Studio v496)
│   ├── HANDOFF_LEGENDARY_PIGS_2026-12-11.md     # Legendary Pig P019 GoldenSunPig (3D props, 2K PBR+Metallic, Solar Aura, Studio v521) & Fast-Start Kit
│   ├── HANDOFF_LEGENDARY_PIGS_P020_2026-12-13.md # Legendary Pig P020 CelestialAngelPig (3D S-curved wings, 2K PBR+Metallic, Celestial Aura, Studio v526)
│   ├── HANDOFF_LEGENDARY_PIGS_P022_2026-12-13.md # Legendary Pig P022 MagmaDragonPig (3D horns/wings, demonic red eyes, 2K PBR+Metallic, Magma & Eye Flame Aura, Studio v539)
│   ├── HANDOFF_LEGENDARY_PIGS_P024_2026-12-13.md # Legendary Pig P024 RainbowNebulaPig (v2 halo-free 3D nebula mane, 2K PBR+Metallic, Bigger Rainbow Nebula Aura, Studio v572 — Legendary 4/4 Complete)
│   ├── HANDOFF_BATCH1_COMMON_PIGS_2026-12-13.md  # Batch 1 Common Pigs P026–P029 (BlueMistPig, HoneyCreamPig, CocoaSpotPig, ApricotStripePig, Studio v582)
│   ├── HANDOFF_BATCH2_UNCOMMON_2026-12-13.md    # Batch 2 Uncommon Pigs U006–U009 (CloverMeadowPig, ButtercupPig, PebbleGrayPig, CinnamonToastPig, Studio v585)
│   ├── HANDOFF_BATCH3_RARE_2026-12-13.md        # Batch 3 Rare Pigs R005–R008 (PumpkinHarvestPig, SunflowerFieldPig, AcornSquirrelPig, BlueberryMuffinPig, Studio v589)
│   ├── HANDOFF_BATCH4_EPIC_2026-12-13.md        # Batch 4 Epic Pigs E005–E008 (BakerBriochePig, GardenerBotanistPig, PostmanParcelPig, MinerLanternPig, Studio v596)
│   ├── HANDOFF_PIG_ID_MIGRATION_2026-12-13.md    # Per-Rarity Pig ID Prefix Migration (C/U/R/E/L/SC/SP/LM) + LegacyIdMap DataStore migration
│   ├── HANDOFF_PIPPA_NPC_BLENDER_2026-12-14.md  # Pippa NPC (NPCMODEL.fbx -> 18k retopo, 2K PBR, R15+bounce rig, 90f IDLE & Studio v649)
│   ├── HANDOFF_PIG_SHOP_UI_POLISH_2026-12-15.md # Pig Shop 3-step breeding guide, 8 illustrated 2D Rarity Badges, 8 Medallion Tab Icons & responsive UI overhaul (v669)
│   ├── HANDOFF_POPPY_PIGSHOP_NPC_2026-12-15.md  # Poppy Pig Shop NPC (Poppy.fbx -> 17.9k retopo, 2K PBR bake, R15+bounce rig, 90f IDLE & Studio v686)
│   ├── HANDOFF_PLAZA_3NPCS_IDLE_2026-12-16.md   # 3 Plaza NPCs (FarmerBen_v4, MayorHogwood, MrCelebration: R15 rig, relaxed Rest Pose, 90f stationary-leg IDLE & Studio v740)
│   ├── HANDOFF_LILY_NPC_IDLE_2026-12-16.md      # Lily General Merchant NPC (Lily_v4: smooth-shaded R15 rig, relaxed Rest Pose, 90f stationary-leg IDLE & Studio v741)
│   ├── HANDOFF_PREGNANCY_AND_RECOVERY_POTIONS_2026-12-15.md # Labor Potions Lv.1-3 & Recovery Potions Lv.1-4 (+79 R$ Self & Gift DevProducts), Auto-Gift/RobuxShop & Studio v693
│   ├── HANDOFF_SHOPKEEPER_BLEND_2026-12-07.md   # HappyPigFarm_Shopkeeper.blend (4-view model, Foot IK rig, Idle/Greet, Proximity_Greeting.py)
│   ├── PIG_BASE_REFERENCE.md                    # Measured NormalPig.blend landmarks, 24-bone rig/anim ranges & Roblox parity cheat sheet
│   └── HappyHog_Game_Study.md
├── assets/
│   ├── characters/
│   │   ├── FarmerBen/                       # Stylized Farmer Ben PBR textures & Cycles render
│   │   ├── FarmerBen_v4/                    # Farmer Ben R15 rig, relaxed Rest Pose, 90f stationary-leg IDLE, 2K PBR & renders
│   │   ├── FarmerBenGuide/                  # High-poly Farmer Ben Guide 100% reference-matched coloring scripts, projection texture & 6-angle renders
│   │   ├── FarmerBoy/                       # Chibi FarmerBoy v2 scripts, 18 PBR textures & Cycles renders (5-finger rig, 3 clips)
│   │   ├── HappyPigFarm_Shopkeeper/         # Shopkeeper NPC scripts, 9 stylized textures & renders (Foot IK, Idle/Greet, Proximity_Greeting.py)
│   │   ├── Lily_v4/                         # Lily General Merchant NPC (smooth-shaded R15 rig, relaxed Rest Pose, 90f stationary-leg IDLE, 2K PBR & Studio v741)
│   │   ├── MayorHogwood/                    # Mayor Hogwood R15 rig, relaxed Rest Pose, 90f stationary-leg IDLE, 2K PBR & renders
│   │   ├── MrCelebration/                   # Mr. Celebration R15 rig, relaxed Rest Pose, 90f stationary-leg IDLE, 2K PBR & renders
│   │   ├── PinkPigGirl/                     # Chibi PinkPigGirl v2 script, 10 PBR textures & Cycles renders (5-finger rig, 3 clips)
│   │   ├── Pippa/                           # Pippa NPC (NPCMODEL.fbx -> 18k retopo, 2K PBR textures, R15+bounce rig, 90f Pippa_Idle & renders)
│   │   ├── Poppy/                           # Poppy Pig Shop NPC (Poppy.fbx -> 17.9k retopo, 2K baked PBR, R15+bounce rig, 90f Poppy_Idle & Studio v686)
│   │   └── ReindeerGirl/                    # Chibi ReindeerGirl v2 script, 13 PBR textures & Cycles renders (5-finger rig, 3 clips)
│   ├── farm/                                # Phase 1: FarmKit (01_FenceKit .. 09_FoodWaterStation)
│   ├── plaza/                               # Phase 2: PlazaKit (01_GoldenPigMonument .. 04_AdventurePortalFrame)
│   ├── island/                              # Phase 3: IslandKit (01_StylizedTreesKit, 02_IslandLandmarks)
│   ├── christmas/                           # Phase 4: BaseTerrainKit, SnowFoliageKit, ChristmasOverlayKit, 04_ChristmasFountain
│   ├── pigs/
│   │   ├── AeroMechaPig/                    # Dual-state Aero Mecha Pig scripts, textures, renders & AnimSaves
│   │   ├── AngelPig/
│   │   ├── AstralThunderPig/                # SC001 Astral Thunder Pig (Secret) — 23-bone rig, 9 clips (09_Secret_ThunderCast), Stage-Progressive Living Dragon + Solid Cascading Lightning VFX, Studio v716
│   │   ├── IronPigMK85/                     # SP003 Iron Pig MK 85 (Special) — 17k sculpted MK85 armor, fixed spiral tail, 10 collections, GN surface nanotech growth, 60fps 7-phase transform & Stark HUD VFX
│   │   ├── NineTailFoxPig/                  # SC002 Nine-Tail Fox Pig (Secret) — 35-bone flowing 10-tail rig, 9 clips (09_Secret_FoxFireCast), Concentric Halo, 3 Organic Fox-Fire Orbs, Silky Ground Ribbons, 2 Galloping Spirit Wolves & Fox-Fire Passive
│   │   ├── MechaPigWhiteTiger/              # Transforming Robotic Pig <-> White Tiger Blender 5.3 scripts & 1280x720 renders
│   │   ├── MechaTitanPig/                   # P021/P022 AnimData & PBR textures
│   │   ├── NinjaPig/                        # Animation JSON exports
│   │   ├── NormalPig/                       # Stylized cute 3D Normal Pig scripts, 2K PBR textures & Cycles renders
│   │   ├── SpottedMochaPig/                 # P002 Spotted Mocha Pig (Uncommon) scripts, 2K PBR textures, renders & AnimSaves
│   │   ├── CreamyVanillaPig/                # P003 Creamy Vanilla Pig (Common)
│   │   ├── PeachApricotPig/                 # P004 Peach Apricot Pig (Common)
│   │   ├── CharcoalBerkshirePig/            # P005 Charcoal Berkshire Pig (Common)
│   │   ├── DustyLavenderPig/                # P006 Dusty Lavender Pig (Common)
│   │   ├── OreoSaddlePig/                   # P007 Oreo Saddle Pig (Uncommon)
│   │   ├── StrawberryMilkPig/               # P008 Strawberry Milk Pig (Uncommon)
│   │   ├── CalicoTriColorPig/               # P009 Calico Tri-Color Pig (Uncommon)
│   │   ├── MintChocoChipPig/                # P010 Mint Choco Chip Pig (Uncommon)
│   │   ├── MatchaSproutPig/                 # P011 Matcha Sprout Pig (Rare, 3D crown sprout)
│   │   ├── HoneybeePig/                     # P012 Honeybee Pig (Rare, 3D antennae & wings)
│   │   ├── SailorBerryPig/                  # P013 Sailor Berry Pig (Rare, 3D cap, collar & bow)
│   │   ├── SakuraBlossomPig/                # P014 Sakura Blossom Pig (Rare, 3D 5-petal sakura blossom)
│   │   ├── RoyalCrownPig/                   # P015 Royal Crown Pig (Epic, 3D gold crown, ruby, cream/gold mantle & gold hooves)
│   │   ├── StarlightAstroPig/               # P016 Starlight Astro Pig (Epic, 3D gold crescent, gold ear tips & constellations)
│   │   ├── CrystalAmethystPig/              # P017 Crystal Amethyst Pig (Epic, glossy amethyst crystal coat & 3D faceted spine crystals)
│   │   ├── NinjaShadowPig/                  # P018 Ninja Shadow Pig (Epic, 3D crimson headband/ribbons, gold shuriken & ankle wraps)
│   │   ├── GoldenSunPig/                    # P019 Golden Sun Pig (Legendary, 24K gold coat, 3D 9-ray sunburst halo & ivory-gold wings)
│   │   ├── CelestialAngelPig/               # P020 Celestial Angel Pig (Legendary, 3D S-curved angel wings, halo & Cool-Heavenly Aura)
│   │   ├── MagmaDragonPig/                  # P022 Magma Dragon Pig (Legendary, 3D dragon horns/wings, demonic red eyes & Magma Aura)
│   │   ├── RainbowNebulaPig/                # P024 Rainbow Nebula Pig (Legendary, v2 halo-free 3D nebula mane, iridescent cosmic coat & Bigger Rainbow Nebula Aura)
│   │   ├── BlueMistPig/                     # P026 Blue Mist Pig (Common, Batch 1)
│   │   ├── HoneyCreamPig/                   # P027 Honey Cream Pig (Common, Batch 1)
│   │   ├── CocoaSpotPig/                    # P028 Cocoa Spot Pig (Common, Batch 1)
│   │   ├── ApricotStripePig/                # P029 Apricot Stripe Pig (Common, Batch 1)
│   │   ├── CloverMeadowPig/                 # U006 Clover Meadow Pig (Uncommon, Batch 2)
│   │   ├── ButtercupPig/                    # U007 Buttercup Pig (Uncommon, Batch 2)
│   │   ├── PebbleGrayPig/                   # U008 Pebble Gray Pig (Uncommon, Batch 2)
│   │   ├── CinnamonToastPig/                # U009 Cinnamon Toast Pig (Uncommon, Batch 2)
│   │   ├── PumpkinHarvestPig/               # R005 Pumpkin Harvest Pig (Rare, Batch 3)
│   │   ├── SunflowerFieldPig/               # R006 Sunflower Field Pig (Rare, Batch 3)
│   │   ├── AcornSquirrelPig/                # R007 Acorn Squirrel Pig (Rare, Batch 3)
│   │   ├── BlueberryMuffinPig/              # R008 Blueberry Muffin Pig (Rare, Batch 3)
│   │   ├── BakerBriochePig/                 # E005 Baker Brioche Pig (Epic, Batch 4)
│   │   ├── GardenerBotanistPig/             # E006 Gardener Botanist Pig (Epic, Batch 4)
│   │   ├── PostmanParcelPig/                # E007 Postman Parcel Pig (Epic, Batch 4)
│   │   ├── MinerLanternPig/                 # E008 Miner Lantern Pig (Epic, Batch 4)
│   │   └── references/
│   │       └── NormalPig/                   # Stylized cute 3D Normal Pig Blender ortho refs (Front/Side/Top/Bottom/Back/3-4)
│   └── ui/                                  # Loading logo, HUD icons, biome/level cards & modal assets
└── tools/
    ├── blender-skills/                      # Headless Blender UV, OPTIX Bake, QA & Export utilities
    └── pig_pipeline/                        # Reusable fast-start pig breed library (pig_common, bake_export_render, export_clips)
```

---

## Remodel Progress Summary

- **Phase 1 (`Farm 1`–`Farm 6`)**: Complete — All 6 farm plots upgraded with `FarmKit` (9 sets / 15 models), `FarmId = 1..6`, `FARM 01`–`FARM 06` signs bound via `FarmSignController`, all 36 `PigShower` `ObjectValue` pointers verified, and `FoodAndWaterStation.CradledBase` restored (`0` console errors).
- **Phase 2 (`CommunityPlaza`)**: Complete — All 4 `PlazaKit` sets (6 models) built, OPTIX-baked, QA-checked (`0` errors), uploaded via Open Cloud, and placed with all 4 NPCs (`VillageDialogue`), `PortalVortex` (`AdventurePortalPrompt`), and `PlazaSpawn` intact.
- **Phase 3 (`HappyPigValley` Trees, Landmarks & Roads)**: Complete — All 112 valley trees & bushes upgraded with `01_StylizedTreesKit`, `ValleyWindmill` replaced on the North hill, scenic `EastMeadowCove` built with `SM_WoodenBridge`, `SM_WoodenDock`, and `SM_RowBoat`, and `Roads` harmonized with Plaza cobblestone. Saved to Roblox Cloud (`version 324`, `0` playtest errors).
- **Farmer Ben, Guided Tutorial & Farm UX**: Complete — Stylized 28-bone `FarmerBen` (`122045782964219`) placed in `CommunityPlaza`, 5-step Guided Tutorial & bilingual Q&A wired in `NPCConfig`/`TutorialController`, Christmas `LoadingScreen` (`LOGO_ART_ID = rbxassetid://111535163532871`, `HERO_ART_ID = rbxassetid://109620822878187`, `ChristmasSnowLayer` + `LogoSnowLayer`) & `GameHUD` bugfixes, Pig Shower valve alignment + hand-turn animation, and `CraftingTable` + `openCraftingModal()` relocated along `StylizedFactoryBuilding`. See [`docs/HANDOFF_FARMER_BEN_AND_UX_2026-12-06.md`](./docs/HANDOFF_FARMER_BEN_AND_UX_2026-12-06.md).
- **Phase 4 (Reusable Base Terrain + Christmas Wonderland, Building Overlays, Day/Night Cycle & SeasonSwitcher)**: Complete — 2-layer seasonal architecture preserving all 112 original trees, Phase 1–2 farm/plaza meshes & Default presets in `ServerStorage.SeasonPresets.Default`, new 12-peak sculpted alpine valley terrain, rounded village crossroads & 3D road curbs, sunken `EastMeadowCove` basin (water/ice toggleable), 16 new Blender PBR assets (3 snow tree varieties, winter bushes/reeds, snowdrifts, wreaths, candy canes, snowmen, gifts), toggleable Christmas roof snow caps/wreaths/warm fairy lights across all 6 Farms & 4 Plaza Market Stalls, snow farm borders, seasonal Day/Night cycle (`DayNightService`), client snowfall (`SeasonAtmosphereController`), and 1-click `SeasonSwitcher` (`Default ↔ Christmas`). Saved to Roblox Cloud (`version 336`, `0` playtest errors, `0` buried/floating trees, `0` farm overlaps). See [`docs/HANDOFF_CHRISTMAS_TERRAIN_2026-12-06.md`](./docs/HANDOFF_CHRISTMAS_TERRAIN_2026-12-06.md).
- **PigShower Water, Feed/Water Pouring & Care Animations**: Complete — Split `SM_PigShower` into 4 animated Blender parts (`Base`/`Head`/`Valve`/`Duck`) across `Farm 1`–`Farm 6` with 60fps curved parabolic water `Beam`s, iridescent soap bubbles, splash crowns, and expanding pool ripples; sculpted stylized `SM_FeedScoopBucket` (`106230268215447`) & `SM_WateringCan` (`89178039874133`) in Blender 5.3; added `CareAnimationController` for post-Animator R15 player actions (`ValveTurn`, `PourFood`, `PourWater`, `PetPig`, `CareMagic`) and pig care VFX (floating hearts on Pet, healing aura on Cure/Medicine, growth burst on GrowthPotion, snout crumbs/droplets on Eat/Drink). Saved to Roblox Cloud (`version 353`, `0` console errors). See [`docs/HANDOFF_CARE_AND_SHOWER_ANIMATIONS_2026-12-07.md`](./docs/HANDOFF_CARE_AND_SHOWER_ANIMATIONS_2026-12-07.md).
- **Permanent Plaza Fountain & Toggleable Christmas Overlay (`04_ChristmasFountain`)**: Complete — Archived `GoldenPigMonument` safely to `ServerStorage.SeasonPresets.Default.LegacyGoldenPigMonument`, built a permanent 3-tier stylized stone plaza fountain (`SM_PlazaFountain_Base`, `132091381434123`, `8,832` tris) with 60fps `FountainWaterFX` (3 glowing pools, 12 curved parabolic `Beam`s, 13 splash/mist `ParticleEmitter`s), paired with a snap-fit toggleable Christmas overlay (`SM_PlazaFountain_XmasOverlay`, `79354062706314`, `9,940` tris: snow skirt/rim, holly garland, 4 crimson velvet bows, icicles, 3D golden star) + `ChristmasFountainLights` (17 `NightGlowOrb`, 6 `NightLight`s synced with `DayNightService`), and patched `SeasonSwitcher` to harmonize water tints (`Default ↔ Christmas`). Verified 38/38 automated QA checks, `0.85+` stud FarmerBen clearance, Day/Twilight/Night/Default visual checks, and `0` Playtest errors. Saved to Roblox Cloud (`version 386`). See [`docs/HANDOFF_CHRISTMAS_FOUNTAIN_2026-12-07.md`](./docs/HANDOFF_CHRISTMAS_FOUNTAIN_2026-12-07.md).
- **P002 Spotted Mocha Pig (`หมูมอคค่าลายด่าง`, Uncommon)**: Complete — Built 1:1 on the unified `P001` v2 mesh/rig (`13,410` tris, `24` bones, `3` looping actions, 2K OPTIX PBR maps), passed `qa_check.py --profile roblox` & `game`, `rig_check.py`, and `loop_check.py` (`0` errors, `0` warnings), uploaded via Open Cloud (`73684269690110`), installed at `ServerStorage.AssetTemplates.Pigs.Uncommon.P002` with exact `P001` parity (`scale = 3.05`), and wired across `PigBreedRegistry`, `PigEconomyConfig` (`450` coins), `PigBreedingService`, `PigMarketUI`, `AdminCommandService`, and `RewardsAndAdminService`. Verified live Playtest (`0` errors: Shop buy, Adult/Baby scaling, Pigdex discovery, `Bone.Transform` animations) and saved to Roblox Cloud (`version 391`). See [`docs/HANDOFF_P002_SPOTTED_MOCHA_PIG_2026-12-07.md`](./docs/HANDOFF_P002_SPOTTED_MOCHA_PIG_2026-12-07.md).
- **Rare Pigs (`P011`–`P014`: `MatchaSproutPig`, `HoneybeePig`, `SailorBerryPig`, `SakuraBlossomPig`, 3★ Rare)**: Complete — Built on unified `P001` v2 base topology & 24-bone rig with sculpted 3D props (crown sprout, curved antennae & frosted bee wings, sailor cap/navy collar/red bow, 5-petal sakura blossom), single non-overlapping 2K UV atlases, 2K OPTIX PBR maps, `COLOR_0` stripped before `.glb` export, uploaded via Open Cloud (`81079566358494`, `110157668375401`, `80820669010495`, `118228420500667`), installed at `ServerStorage.AssetTemplates.Pigs.Rare.P011`..`P014` (`scale = 3.05`, `TextureID = sa.ColorMap`, `PortraitUseTextureID = true`), wired into `PigBreedRegistry`, `PigEconomyConfig`, and `PigBreedingService`, Playtest verified (world lineup + true-color `น้องหมูของฉัน` UI, `0` script errors), and saved to Roblox Cloud (`version 474`). See [`docs/HANDOFF_RARE_PIGS_P011_P014_2026-12-08.md`](./docs/HANDOFF_RARE_PIGS_P011_P014_2026-12-08.md).
- **Epic Pigs (`P015`–`P018`: `RoyalCrownPig`, `StarlightAstroPig`, `CrystalAmethystPig`, `NinjaShadowPig`, 4★ Epic)**: Complete — Built on unified `P001` v2 base topology & 24-bone rig with sculpted 3D props (gold crown & ruby + kNN cream/gold mantle, 3D gold crescent + flank constellations, 11 faceted hexagonal amethyst crystals, crimson headband/ribbons + gold flank shuriken + kNN cream ankle wraps), single non-overlapping 2K UV atlases, 2K OPTIX PBR + `Metallic` maps, `COLOR_0` stripped before `.glb` export (`0` pose clipping across `Idle`/`Walk`/`HappyHop`), uploaded via Open Cloud (`107387187601197`, `140192047198187`, `111823892225474`, `92054656834856`), installed at `ServerStorage.AssetTemplates.Pigs.Epic.P015`..`P018` (`scale = 3.05`, distinct `MetalnessMap`, `TextureID = sa.ColorMap`, `PortraitUseTextureID = true`), wired into `PigBreedRegistry`, `PigEconomyConfig`, and `PigBreedingService`, Playtest verified (world lineup + true-color `น้องหมูของฉัน` UI, `0` game script errors), and saved to Roblox Cloud (`version 496`). See [`docs/HANDOFF_EPIC_PIGS_P015_P018_2026-12-11.md`](./docs/HANDOFF_EPIC_PIGS_P015_P018_2026-12-11.md).
- **Legendary Pig 1/4 (`P019`: `GoldenSunPig` / `หมูสุริยันทองคำ`, 5★ Legendary) + Fast-Start Pipeline Kit**: Complete — Built on unified `P001` v2 base topology & 24-bone rig with sculpted 3D 9-ray sunburst halo & multi-layered ivory-gold wings with spiral wing-root scrolls (`19,382` tris), single non-overlapping 2K UV atlas, 2K OPTIX 5-map PBR + `Metallic` map (`0.941` brushed gold body, `0.976` hooves, `0.961` trim, `0.000` glossy coral-rose snout/feathers), `COLOR_0` stripped before `.glb` export (`0` every-frame pose clipping across `Idle`/`Walk`/`HappyHop`), uploaded via Open Cloud (`71037842346302` v2), installed at `ServerStorage.AssetTemplates.Pigs.Legendary.P019` (`scale = 3.05`, `MinY = 0.0000`, `RootBoneWorldY = 0.0000`, distinct `MetalnessMap`, `TextureID = sa.ColorMap`, `PortraitUseTextureID = true`) with Tier-5 **Solar Aura VFX** (`P019_SunLight`, body/halo solar corona, embers & glints respecting `PigSpecialEffects`), wired into `PigBreedRegistry`, `PigEconomyConfig` (`8,000` coins), `PigBreedingService` (`TIER_POOLS.Legendary` & `Secret`), and `ImportedPigSkin`, Playtest verified (`P015` Epic vs `P019` Legendary vs `P021` Special + 5★ true-color `น้องหมูของฉัน` UI, `0` game script errors), and saved to Roblox Cloud (`version 521`). Also added reusable fast-start pipeline kit (`docs/PIG_BASE_REFERENCE.md`, `tools/pig_pipeline/`, `.agents/skills/happy-pig-pipeline/SKILL.md`). See [`docs/HANDOFF_LEGENDARY_PIGS_2026-12-11.md`](./docs/HANDOFF_LEGENDARY_PIGS_2026-12-11.md).
- **Legendary Pig 2/4 (`P020`: `CelestialAngelPig` / `หมูนางฟ้าสวรรค์`, 5★ Legendary)**: Complete — Built on unified `P001` v2 base topology & 24-bone rig via `tools/pig_pipeline/pig_common.py` with v2 sculpted 3D S-curved angel wings & rear-crown stem halo (`19,666` tris, `9,929` verts, `0` floating islands, `0` pose overlaps), single 2K UV atlas, 2K OPTIX 5-map PBR + `Metallic` map, `COLOR_0` stripped before `.glb` export, uploaded via Open Cloud (`114354834930703` v2), installed at `ServerStorage.AssetTemplates.Pigs.Legendary.P020` (`Scale = 3.05`, `Size = 3.4460 × 3.2940 × 3.9845` studs, `MinY = 0.0000`, `RootBoneWorldY = 0.0000`, distinct `MetalnessMap`, `TextureID = rbxassetid://107060054444708`, `PortraitUseTextureID = true`) with **Cool-Heavenly Celestial Angel Aura VFX** (`P020_AngelLight` `#EBF4FF`, `P020_HaloStars`, `P020_HeavenlyGlow`, `P020_WingMist`, `P020_FeatherDrift`, `P020_CelestialSparkles`), wired into `PigBreedRegistry` (removed legacy `FemaleOnly` override), `PigEconomyConfig` (`9,000` coins), `PigBreedingService`, and `ImportedPigSkin` (`^P019_` or `^P020_`), Playtest verified (`P002` & `P019` lineup on `CircularStonePlaza`, `AdminPanelAction`/`MailAction` grant & claim, true-color `น้องหมูของฉัน` portrait, `0` script errors), and saved to Roblox Cloud (`version 526`). See [`docs/HANDOFF_LEGENDARY_PIGS_P020_2026-12-13.md`](./docs/HANDOFF_LEGENDARY_PIGS_P020_2026-12-13.md).
- **Legendary Pig 3/4 (`P022`: `MagmaDragonPig` / `หมูมังกรแมกมา`, 5★ Legendary)**: Complete — Built on unified `P001` v2 base topology & 24-bone rig via `tools/pig_pipeline/pig_common.py` with sculpted 3D curved segmented dragon horns, 3-bay dragon wings, crisp Voronoi magma cracks, glowing lava hooves, and **demonic glowing red vertical-slit eyes** (`18,058` tris, `9,099` verts, `0` floating islands, `0` pose overlaps), single 2K UV atlas, 2K OPTIX 5-map PBR + `Metallic` map, `COLOR_0` stripped before `.glb` export, uploaded via Open Cloud (`122961224610815` v2), installed at `ServerStorage.AssetTemplates.Pigs.Legendary.P022` (`Scale = 3.05`, `Size = 3.5722 × 3.5335 × 3.9845` studs, `MinY = 0.0000`, `RootBoneWorldY = 0.0000`, distinct `MetalnessMap`, `TextureID = rbxassetid://84146086420487`, `PortraitUseTextureID = true`) with **Tier-5 Magma Dragon Aura VFX** (`P022_EyeFlameL/R`, `P022_EyeGlowL/R`, `P022_MagmaLight` `#FF4E0C`, `P022_MagmaEmberSmoke`, `P022_MagmaDroplets`), wired into `PigBreedRegistry` (`BasePower = 80`), `PigEconomyConfig` (`10,000` coins), `PigBreedingService`, and `ImportedPigSkin` (`^P019_`, `^P020_`, `^P022_`), Playtest verified (`P002`, `P019`, `P020`, `P022` lineup on `CircularStonePlaza`, `AdminPanelAction`/`MailAction` grant & claim, true-color `น้องหมูของฉัน` portrait, `0` script errors), and saved to Roblox Cloud (`version 539`). See [`docs/HANDOFF_LEGENDARY_PIGS_P022_2026-12-13.md`](./docs/HANDOFF_LEGENDARY_PIGS_P022_2026-12-13.md).
- **Legendary Pig 4/4 (`P024`: `RainbowNebulaPig` / `หมูเนบิวลาสายรุ้ง`, 5★ Legendary — Legendary Phase 5 Complete)**: Complete — Built on unified `P001` v2 base topology & 24-bone rig via `assets/pigs/RainbowNebulaPig/scripts/build_rainbow_nebula_pig.py` (`tools/pig_pipeline/pig_common.py`) with iridescent pastel cyan/mint/lavender/pink nebula coat, star sparkles, rainbow pearl hooves, and v2 halo-free layered 3D nebula mane (`14,954` tris, `7,511` verts, `17` islands, `0` floating islands, `0` pose overlaps), single 2K UV atlas, 2K OPTIX 5-map PBR + `Metallic` map, `COLOR_0` stripped before `.glb` export, uploaded via Open Cloud (`79133120184068` v2), installed at `ServerStorage.AssetTemplates.Pigs.Legendary.P024` (`Scale = 3.05`, `Size = 2.2981 × 3.2936 × 3.9845` studs, `MinY = 0.0000`, `RootBoneWorldY = 0.0000`, distinct `MetalnessMap: rbxassetid://115169160848399`, `TextureID: rbxassetid://131362250969190`, `PortraitUseTextureID = true`) with **Bigger Tier-5 Rainbow Nebula Aura VFX** (`P024_ManeSparkles`, `P024_ManePrismGlow`, `P024_NebulaLight` `RGB(185, 145, 255)` `Range = 14` `Brightness = 2.1`, `P024_NebulaMist`, `P024_CosmicStars`), wired into `PigBreedRegistry` (`BasePower = 85`), `PigEconomyConfig` (`12,000` coins), `PigBreedingService`, and `ImportedPigSkin` (`^P024_`), Playtest verified (all 4 Legendary pigs `P019`/`P020`/`P022`/`P024` side-by-side on `CircularStonePlaza` + true-color `น้องหมูของฉัน` portrait, `0` script errors), and saved to Roblox Cloud (`version 572`). See [`docs/HANDOFF_LEGENDARY_PIGS_P024_2026-12-13.md`](./docs/HANDOFF_LEGENDARY_PIGS_P024_2026-12-13.md).
- **Batch 1 Common Pigs (`P026`–`P029`: `BlueMistPig`, `HoneyCreamPig`, `CocoaSpotPig`, `ApricotStripePig`, 1★ Common)**: Complete — Built on unified `P001` v2 base topology & 24-bone rig (`--no-metallic` dielectric 2K PBR), uploaded via Open Cloud (`84855902891632`, `81718852584690`, `133529196375411`, `97161655157435`), installed at `ServerStorage.AssetTemplates.Pigs.Common.P026`..`P029` (`Scale = 3.05`, `MinY = 0.0000`, `TextureID = sa.ColorMap`, `PortraitUseTextureID = true`), wired into `PigBreedRegistry`, `PigEconomyConfig` (`250`/`250`/`300`/`300` coins), and `PigBreedingService`, Playtest verified (`0` game script errors, `AdminPanelAction("GivePig")` + `PigPreviews` verified), and saved to Roblox Cloud (`version 582`). See [`docs/HANDOFF_BATCH1_COMMON_PIGS_2026-12-13.md`](./docs/HANDOFF_BATCH1_COMMON_PIGS_2026-12-13.md).
- **Batch 2 Uncommon Pigs (`U006`–`U009`: `CloverMeadowPig`, `ButtercupPig`, `PebbleGrayPig`, `CinnamonToastPig`, 2★ Uncommon)**: Complete — Built on unified `NormalPig` 24-bone rig (`--no-metallic` dielectric 2K PBR), uploaded via Open Cloud (`128128057269152`, `136409538564817`, `115013160147155`, `120373305243719`), installed at `ServerStorage.AssetTemplates.Pigs.Uncommon.U006`..`U009` (`Scale = 3.05`, `MinY = 0.0000`, `RootBoneWorldY = 0.0000`, `TextureID = sa.ColorMap`, `PortraitUseTextureID = true`), wired into `PigBreedRegistry`, `PigEconomyConfig` (`500`/`500`/`550`/`550` coins), and `PigBreedingService` (auto-populated `TIER_POOLS.Uncommon`), Playtest verified (`0` game script errors, `AdminPanelAction("GivePig")` + `PigPreviews` verified), and saved to Roblox Cloud (`version 585`). See [`docs/HANDOFF_BATCH2_UNCOMMON_2026-12-13.md`](./docs/HANDOFF_BATCH2_UNCOMMON_2026-12-13.md).
- **Batch 4 Epic Pigs (`E005`–`E008`: `BakerBriochePig`, `GardenerBotanistPig`, `PostmanParcelPig`, `MinerLanternPig`, 4★ Epic)**: Complete — Built on unified `NormalPig` 24-bone rig with sculpted 3D career props & 5-map 2K OPTIX PBR (including distinct per-breed `MetalnessMap`), uploaded via Open Cloud (`138355463753385`, `73547558859450`, `95526465917435`, `126891725914207`), installed at `ServerStorage.AssetTemplates.Pigs.Epic.E005`..`E008` (`Scale = 3.05`, `MinY = 0.0000`, `RootBoneWorldY = 0.0000`, `TextureID = sa.ColorMap`, `PortraitUseTextureID = true`), wired into `PigBreedRegistry`, `PigEconomyConfig` (`3500`/`3800`/`4200`/`4500` coins), and `PigBreedingService`, Playtest verified (`0` game script errors, `AdminPanelAction("GivePig")` + `PigPreviews` + `CircularStonePlaza` close-up visual check), and saved to Roblox Cloud (`version 596`). See [`docs/HANDOFF_BATCH4_EPIC_2026-12-13.md`](./docs/HANDOFF_BATCH4_EPIC_2026-12-13.md).
- **Chibi 3-Character Pack v2 (`FarmerBoy`, `PinkPigGirl`, `ReindeerGirl`)**: Complete (v2 reference-fidelity polish, Blender 5.3 + `.glb` QA passed, `0` errors) — All 3 chibi characters upgraded to closely match the 3-row turnaround reference sheet while preserving **5 distinct sculpted & rigged fingers per hand** (`20` finger bones each), packed PBR textures, and 3 seamless 30 FPS looping animations (`Idle`, `Wave`, `HappyBounce`, `0` pops/hitches). Ready for optional Roblox Studio import. See [`docs/HANDOFF_CHIBI_CHARACTERS_2026-12-06.md`](./docs/HANDOFF_CHIBI_CHARACTERS_2026-12-06.md).
- **Happy Pig Farm Shopkeeper (`HappyPigFarm_Shopkeeper.blend` -> NPC `Lily` in Roblox Studio)**: Complete — Blender 5.3 packed Master v2 `.blend`, exported as 42-bone skinned `Lily_Shopkeeper_Stylized_v2` (`132354068711483`, `66,690` tris across 5 `MeshPart`s, `5.21` studs) with 12 OPTIX-baked `SurfaceAppearance` PBR maps and 6 `ImportedClips` (`Idle`, `Greeting`, `Wave`, `Talking`, `PresentProducts`, `LookAround`), replacing NPC `Lily` in `CommunityPlaza.VillageNPCs` and `ServerStorage.MapAssetTemplates.VillageNPCs` (`Saved Version 363`). See [`docs/HANDOFF_SHOPKEEPER_BLEND_2026-12-07.md`](./docs/HANDOFF_SHOPKEEPER_BLEND_2026-12-07.md).
- **P026 Mecha White Tiger Pig (`หมูหุ่นรบเสือขาว`, Limited — Blender 5.3 + Roblox Studio `Version 433`)**: Complete — Unified transforming mechanical rig (`Mecha_Pig_White_Tiger_Transformer.blend`, `0` QA errors at Pig & Tiger, `0` loop pops) exported as 5 rigid-skinned Roblox `MeshPart`s (`77797332551599`, `67,466` tris, `97` bones, 2K PBR `SurfaceAppearance` + `Neon` icy-blue core) with 9 Publish-safe local `KeyframeSequence`s (`74388571897578`) installed at `ServerStorage.AssetTemplates.Pigs.Limited.P026_MechaTigerPig`, wired across 8 game scripts (`TigerShow` 16.5s transformation + roar + speed-trail VFX + Pet-to-Transform + `🐯` Admin Panel card), Playtest verified (`0` errors) and saved (`Version 433`). See [`docs/HANDOFF_MECHA_PIG_WHITE_TIGER_2026-12-07.md`](./docs/HANDOFF_MECHA_PIG_WHITE_TIGER_2026-12-07.md).

---

## Roblox Asset ID Catalog

### Phase 1 — `ServerStorage.AssetTemplates.FarmKit` (15 Models)
| Kit | Model | Roblox Asset ID | Studs | Tris |
|---|---|---|---|---|
| `01_FenceKit` | `SM_FencePanel_A` | `122307329757432` | `7.65 × 4.66 × 0.93` | `2,376` |
| `01_FenceKit` | `SM_FencePanel_B` | `119037020837898` | `7.65 × 4.87 × 2.64` | `4,420` |
| `01_FenceKit` | `SM_CornerLanternPillar` | `77293399185329` | `3.64 × 7.66 × 3.63` | `4,864` |
| `02_EntranceGate` | `SM_FarmEntranceGate` | `134236494292807` | `18.70 × 14.34 × 4.35` | `13,364` |
| `03_OwnerSign` | `SM_FarmOwnerSign` | `122103242333883` | `10.87 × 8.18 × 3.50` | `3,380` |
| `04_YardGroundKit` | `SM_CobblePathTile` | `100035600730051` | `5.72 × 0.32 × 5.00` | `2,700` |
| `04_YardGroundKit` | `SM_GrassFlowerBorder` | `90123327836077` | `11.04 × 1.43 × 3.21` | `2,268` |
| `04_YardGroundKit` | `SM_MudPuddle` | `103429491697345` | `7.77 × 0.77 × 6.07` | `1,956` |
| `05_FarmPropsKit` | `SM_HayBaleStack` | `138279556632639` | `10.49 × 3.96 × 3.83` | `1,028` |
| `05_FarmPropsKit` | `SM_FarmBarrelCrate` | `73170726892408` | `6.25 × 3.85 × 3.31` | `2,656` |
| `06_Farmhouse` | `SM_Farmhouse` | `132688792706268` | `22.29 × 19.42 × 22.35` | `14,432` |
| `07_ProcessingFactory` | `SM_ProcessingFactory` | `102353430929768` | `22.01 × 20.81 × 20.47` | `15,296` |
| `07_ProcessingFactory` | `SM_CraftingTable` | `133084432962750` | `6.43 × 3.74 × 3.58` | `3,652` |
| `08_PigShower` | `SM_PigShower` | `106951404848948` | `12.98 × 15.65 × 15.28` | `11,018` |
| `09_FoodWaterStation` | `SM_FoodWaterStation` | `123840469877057` | `19.42 × 4.82 × 5.14` | `8,580` |

### Phase 2 — `ServerStorage.AssetTemplates.PlazaKit` (6 Models)
| Kit | Model | Roblox Asset ID | Studs | Tris |
|---|---|---|---|---|
| `01_GoldenPigMonument` | `SM_GoldenPigMonument` | `121491729660842` | `15.89 × 15.75 × 13.08` | `16,532` |
| `02_PlazaMarketStall` | `SM_PlazaMarketStall` | `88995990795366` | `9.07 × 4.17 × 9.19` | `13,382` |
| `03_PlazaDecorKit` | `SM_PlazaBench` | `136494037763644` | `6.20 × 2.41 × 3.25` | `8,392` |
| `03_PlazaDecorKit` | `SM_PlazaBannerLamp` | `104227180779471` | `2.88 × 2.11 × 11.00` | `8,084` |
| `03_PlazaDecorKit` | `SM_PlazaPlanterArc` | `133295097634091` | `14.55 × 3.89 × 2.59` | `12,252` |
| `04_AdventurePortalFrame` | `SM_AdventurePortalFrame` | `96539882949297` | `11.83 × 4.32 × 12.22` | `9,840` |

### Phase 3 — `ServerStorage.AssetTemplates.IslandKit` (8 Models)
| Kit | Model | Roblox Asset ID | Studs | Tris |
|---|---|---|---|---|
| `01_StylizedTreesKit` | `SM_StylizedPineTree` | `81369879158459` | `10.15 × 9.68 × 18.00` | `6,108` |
| `01_StylizedTreesKit` | `SM_StylizedAppleTree` | `90394563073100` | `12.97 × 12.79 × 16.98` | `11,170` |
| `01_StylizedTreesKit` | `SM_StylizedSakuraTree` | `103996590196217` | `13.50 × 13.50 × 14.50` | `9,588` |
| `01_StylizedTreesKit` | `SM_StylizedFlowerBush` | `87734419640061` | `4.50 × 4.00 × 2.79` | `5,640` |
| `02_IslandLandmarks` | `SM_ValleyWindmill` | `109595301001517` | `24.01 × 17.97 × 30.16` | `15,618` |
| `02_IslandLandmarks` | `SM_WoodenBridge` | `75483281605632` | `11.97 × 15.94 × 6.51` | `11,708` |
| `02_IslandLandmarks` | `SM_WoodenDock` | `124005568784217` | `8.45 × 13.96 × 4.21` | `8,666` |
| `02_IslandLandmarks` | `SM_RowBoat` | `112469514166871` | `4.32 × 9.02 × 2.42` | `5,664` |

### Phase 4 — `BaseTerrainKit`, `SnowFoliageKit`, `ChristmasOverlayKit` & `04_ChristmasFountain` (18 Models)
| Kit | Model | Roblox Asset ID | Studs | Tris |
|---|---|---|---|---|
| `01_BaseTerrainKit` | `SM_CliffWall_A` | `80342061204802` | `26.00 × 12.00 × 22.00` | `986` |
| `01_BaseTerrainKit` | `SM_CliffWall_B` | `132787289408881` | `20.00 × 14.00 × 32.00` | `876` |
| `01_BaseTerrainKit` | `SM_BoulderCluster_A` | `93731633564815` | `10.00 × 8.00 × 5.20` | `1,164` |
| `01_BaseTerrainKit` | `SM_BoulderCluster_B` | `98734217511965` | `7.50 × 6.50 × 7.50` | `864` |
| `01_BaseTerrainKit` | `SM_RoadCurb_Straight` | `137654249285965` | `12.00 × 1.80 × 1.00` | `972` |
| `01_BaseTerrainKit` | `SM_RoadCurb_Corner` | `104707026133510` | `6.00 × 6.00 × 1.00` | `1,048` |
| `02_SnowFoliageKit` | `SM_SnowPineTree_Tall` | `132923988266757` | `10.76 × 10.26 × 19.00` | `5,522` |
| `02_SnowFoliageKit` | `SM_SnowPineTree_Round` | `93263569175587` | `11.82 × 12.19 × 14.00` | `7,528` |
| `02_SnowFoliageKit` | `SM_ChristmasTree_Ornament` | `117064500749841` | `13.18 × 12.82 × 17.50` | `10,480` |
| `02_SnowFoliageKit` | `SM_WinterBerryBush` | `101084060283640` | `4.80 × 4.40 × 3.00` | `3,722` |
| `02_SnowFoliageKit` | `SM_WinterReeds` | `98268337027284` | `4.20 × 3.80 × 4.50` | `1,940` |
| `03_ChristmasOverlayKit` | `SM_SnowDriftMound` | `130528791672686` | `16.00 × 9.00 × 3.20` | `836` |
| `03_ChristmasOverlayKit` | `SM_ChristmasWreath` | `85048894946847` | `2.60 × 0.85 × 2.80` | `2,596` |
| `03_ChristmasOverlayKit` | `SM_CandyCanePost` | `106966489175980` | `1.94 × 1.81 × 5.20` | `1,588` |
| `03_ChristmasOverlayKit` | `SM_CuteSnowman` | `87428484189710` | `5.06 × 4.26 × 7.20` | `4,188` |
| `03_ChristmasOverlayKit` | `SM_GiftBoxCluster` | `131688164987992` | `5.51 × 4.64 × 3.54` | `3,192` |
| `04_ChristmasFountain` | `SM_PlazaFountain_Base` | `132091381434123` | `15.60 × 12.25 × 15.60` | `8,832` |
| `04_ChristmasFountain` | `SM_PlazaFountain_XmasOverlay` | `79354062706314` | `15.88 × 15.50 × 15.88` | `9,940` |

### Characters, Pigs & UI
| Category | Asset | Roblox Asset ID | Notes |
|---|---|---|---|
| `pigs/NormalPig` | `NormalPig_Stylized_v2` (`P001`) | `139692542491965` | Base normal pig (`13,410` tris, smooth front-leg/shoulder topology & weights, 24-bone rig, 2K baked PBR, `Idle`/`Walk`/`HappyJump`; active roster: `P001`, `P002`, `P023`) |
| `pigs/SpottedMochaPig` | `SpottedMochaPig_P002` (`P002`) | `118722991982404` | Uncommon Spotted Mocha Pig (`หมูมอคค่าลายด่าง`, 2★, `450` coins, `BasePower = 28`, no-vertex-color v2 `.glb`, `TextureID: rbxassetid://124068501871324`) |
| `pigs/MatchaSproutPig` | `P011_MatchaSproutPig` (`P011`) | `81079566358494` | Rare Matcha Sprout Pig (`หมูมัทฉะใบอ่อน`, 3★, `1,200` coins, `BasePower = 42`, 3D leaf sprout, `15,062` tris, `TextureID: rbxassetid://89439032101856`) |
| `pigs/HoneybeePig` | `P012_HoneybeePig` (`P012`) | `110157668375401` | Rare Honeybee Pig (`หมูผึ้งน้อย`, 3★, `1,400` coins, `BasePower = 44`, 3D antennae & bee wings, `15,970` tris, `TextureID: rbxassetid://139715473793844`) |
| `pigs/SailorBerryPig` | `P013_SailorBerryPig` (`P013`) | `80820669010495` | Rare Sailor Berry Pig (`หมูกะลาสี`, 3★, `1,500` coins, `BasePower = 45`, 3D cap, navy collar & red bow, `17,786` tris, `TextureID: rbxassetid://84573584493605`) |
| `pigs/SakuraBlossomPig` | `P014_SakuraBlossomPig` (`P014`) | `118228420500667` | Rare Sakura Blossom Pig (`หมูซากุระ`, 3★, `1,600` coins, `BasePower = 46`, 3D 5-petal sakura blossom, `15,726` tris, `TextureID: rbxassetid://98525224794208`) |
| `pigs/RoyalCrownPig` | `P015_RoyalCrownPig` (`P015`) | `107387187601197` | Epic Royal Crown Pig (`หมูมงกุฎราชา`, 4★, `3,500` coins, `BasePower = 60`, 3D gold crown/ruby & cream/gold mantle, `18,182` tris, `TextureID: rbxassetid://78699938372320`, `MetalnessMap: rbxassetid://129877837730937`) |
| `pigs/StarlightAstroPig` | `P016_StarlightAstroPig` (`P016`) | `140192047198187` | Epic Starlight Astro Pig (`หมูดวงดาวจักรวาล`, 4★, `3,800` coins, `BasePower = 62`, 3D gold crescent, gold ear tips & constellations, `14,150` tris, `TextureID: rbxassetid://120111769131268`, `MetalnessMap: rbxassetid://131047341241237`) |
| `pigs/CrystalAmethystPig` | `P017_CrystalAmethystPig` (`P017`) | `111823892225474` | Epic Crystal Amethyst Pig (`หมูคริสตัลอเมทิสต์`, 4★, `4,200` coins, `BasePower = 64`, glossy crystal body & 11 faceted hexagonal spine crystals, `14,708` tris, `TextureID: rbxassetid://106501309529419`) |
| `pigs/NinjaShadowPig` | `P018_NinjaShadowPig` (`P018`) | `92054656834856` | Epic Ninja Shadow Pig (`หมูนินจาเงา`, 4★, `4,500` coins, `BasePower = 65`, 3D crimson headband/ribbons, gold shuriken & 4 ankle wraps, `18,174` tris, `TextureID: rbxassetid://127047478717859`, `MetalnessMap: rbxassetid://136975621398901`) |
| `pigs/GoldenSunPig` | `P019_GoldenSunPig` (`P019`) | `71037842346302` | Legendary Golden Sun Pig (`หมูสุริยันทองคำ`, 5★, `8,000` coins, `BasePower = 75`, 24K brushed gold coat, soft coral-rose snout, 3D 9-ray sunburst halo, ivory-gold wings & Solar Aura VFX, `19,382` tris, `TextureID: rbxassetid://131325233058792`, `MetalnessMap: rbxassetid://103035128353957`) |
| `pigs/CelestialAngelPig` | `P020_CelestialAngelPig` (`P020`) | `114354834930703` | Legendary Celestial Angel Pig (`หมูนางฟ้าสวรรค์`, 5★, `9,000` coins, `BasePower = 78`, v2 3D S-curved angel wings, rear-crown stem halo & Cool-Heavenly Aura VFX, `19,666` tris, `TextureID: rbxassetid://107060054444708`, `MetalnessMap: rbxassetid://113061109368985`) |
| `pigs/MagmaDragonPig` | `P022_MagmaDragonPig` (`P022`) | `122961224610815` | Legendary Magma Dragon Pig (`หมูมังกรแมกมา`, 5★, `10,000` coins, `BasePower = 80`, 3D dragon horns/wings, demonic glowing red eyes & Magma Aura VFX, `18,058` tris, `TextureID: rbxassetid://84146086420487`, `MetalnessMap: rbxassetid://112879417026300`) |
| `pigs/RainbowNebulaPig` | `P024_RainbowNebulaPig` (`P024`) | `79133120184068` | Legendary Rainbow Nebula Pig (`หมูเนบิวลาสายรุ้ง`, 5★, `12,000` coins, `BasePower = 85`, v2 halo-free 3D nebula mane, iridescent cosmic coat & Bigger Rainbow Nebula Aura VFX, `14,954` tris, `TextureID: rbxassetid://131362250969190`, `NormalMap: rbxassetid://79448587930514`, `RoughnessMap: rbxassetid://103788146738468`, `MetalnessMap: rbxassetid://115169160848399`, script: `assets/pigs/RainbowNebulaPig/scripts/build_rainbow_nebula_pig.py`) |
| `pigs/AstralThunderPig` | `SC001_AstralThunderPig` (`SC001`) | `132907953486594` | Secret Astral Thunder Pig (`หมูมังกรอัสนีทอง`, 6★, `50,000` coins, `BasePower = 95`, `Breeding`, `17,500` tris, 23-bone rig, `AnimSaves: 87355517493996` 9 clips incl. `09_Secret_ThunderCast`, Living Aura Dragon `116629219990259`, Stage-Progressive VFX (Baby Ground → Juvenile Dual-Orbit Circles + Solid Cascading Lightning → Adult Dragon + Skill), Adult Passive `Divine Thunderstrike` every 10m / 2% proc `+55%` / `x1.55`, Studio `v716`) |
| `pigs/NineTailFoxPig` | `SC002_NineTailFoxPig` (`SC002`) | `105063695743323` | Secret Nine-Tail Fox Pig (`หมูจิ้งจอกเก้าหาง`, 6★, `55,000` coins, `BasePower = 98`, `Breeding`, `17,500` tris, 35-bone flowing 10-tail rig / no Halo bone, `AnimSaves: 74189547885559` 9 clips incl. `09_Secret_FoxFireCast`, Articulated Spirit Wolves `116295981725137`, Fox-Fire Orbs `91522256898776`, Crystal Shards `95819460348554`, Stage-Progressive VFX (Baby Ground + Silky Ribbons → Juvenile Concentric Halo + 3 Organic Floating Orbs + 10 Bone-Attached Tail Flames → Adult 2 Head-First Circular Galloping Spirit Wolves), Adult Passive `Fox-Fire` every 10m / 2% Jackpot firing 3 homing orbs `+35%..+55%` value (Synergy with `SC001`), `+50%` speed, `-20%` rem grow/preg or `+30%` Adult coins) |
| `characters/FarmerBen` | `FarmerBen_Stylized` | `122045782964219` | 28-bone skinned NPC (`29,982` tris, `5.75` studs) |
| `characters/FarmerBenGuide` | `FarmerBenGuide_Colored.blend` (local Blender) | *Blender high-poly* | 1.5M-tri sculpt colored 100% to reference in Blender 5.3 (`UV_FrontProj` + 360° procedural/vertex PBR, `0` QA errors) |
| `characters/FarmerBoy` | `FarmerBoy` v2 (local `.glb`) | *Pending Roblox import* | 41-bone 5-finger rig (`35,184` tris, 3 clips: `Idle`/`Wave`/`HappyBounce`) |
| `characters/HappyPigFarm_Shopkeeper` | `Lily_Shopkeeper_Stylized_v2` (NPC `Lily`) | `132354068711483` | 42-bone skinned NPC (`66,690` tris, `5.21` studs, 12 PBR maps, 6 `ImportedClips`: `Idle`/`Greeting`/`Talking`/`PresentProducts`/`LookAround`) |
| `characters/PinkPigGirl` | `PinkPigGirl` v2 (local `.glb`) | *Pending Roblox import* | 52-bone 5-finger rig (`46,992` tris, `1.21 m`, 3 clips: `Idle`/`Wave`/`HappyBounce`) |
| `characters/Poppy` | `Poppy_PigShop_NPC_Rigged` (NPC `PigShop`) | `78814698577586` | 19-deform-bone R15+bounce Pig Shop NPC (`17,956` tris, `5.75` studs, 2K baked PBR: `ColorMap: rbxassetid://133132310329702`, `NormalMap: rbxassetid://117768414509689`, `RoughnessMap: rbxassetid://83899721824884`, `MetalnessMap: rbxassetid://94967909629444`, `ImportedClips/Idle` 90f loop, Studio `v686`) |
| `characters/ReindeerGirl` | `ReindeerGirl` v2 (local `.glb`) | *Pending Roblox import* | 46-bone 5-finger rig (`49,412` tris, 3 clips: `Idle`/`Wave`/`HappyBounce`) |
| `farm/08_PigShower` | `SM_PigShower_Base` / `Head` / `Valve` / `Duck` | `101824594710087` / `103209629383712` / `117142468236312` / `114250740446450` | Split 4-part animated PigShower (`Farm 1`–`Farm 6`) |
| `farm/08_PigShower` | `SM_PigShower_Ripple` / `Splash_F1` / `Splash_F2` | `77867812384945` / `136621645499952` / `126901317154975` | Stylized Blender water ripple & splash crown FX (`ReplicatedStorage.PigShowerFX`) |
| `farm/09_CareProps` | `SM_FeedScoopBucket` / `SM_WateringCan` | `106230268215447` / `89178039874133` | Stylized 3D feeding bucket (`2,210` tris) & watering can (`1,070` tris) |
| `farm/09_CareProps` | `T_WaterStream_Beam` / `T_WaterBubble_Soft` | `81358746261101` / `91162228217476` | Seamless flowing water Beam texture & iridescent soap bubble texture |
| `ui` | `HappyPigFarm_Logo_Fixed` | `96651003478868` | Transparent PNG (`372×253`), previous `LoadingScreen` `LOGO_ART_ID` |
| `ui/loading` | `logo_christmas_xmas` | `111535163532871` | Transparent PNG (`1024×682`), Christmas `LoadingScreen` `LOGO_ART_ID` |
| `ui/loading` | `bg_christmas_xmas` | `109620822878187` | Full-res PNG (`1024×576`), Christmas `LoadingScreen` `HERO_ART_ID` |
| `ui/icons` | `icon_vip_overhead` | `118836294020809` | Transparent PNG (`512×266`), remastered gold-ivory hexagonal VIP pig crest |
| `ui/rarity_badges` | `badge_common` .. `badge_limited` (8 tiers) | `103888024511281` (`Common`), `73611875261556` (`Uncommon`), `129198051865868` (`Rare`), `139922164057130` (`Epic`), `78703723400675` (`Legendary`), `85181414077741` (`Special`), `113855136748411` (`Secret`), `125740558931352` (`Limited`) | Custom-illustrated 2D game-art Pig Rarity Badges synced across `PigMarketUI`, `GameHUD` (My Pigs 2-row responsive header & Piggy Collection detail stack), and `PigInspectController` (Studio `v669`) |
| `ui/rarity_badges` | `icon_common` .. `icon_limited` (8 tiers) | `109413469529270` (`Common`), `92342862951821` (`Uncommon`), `105809113471234` (`Rare`), `110542831575907` (`Epic`), `92704395648837` (`Legendary`), `101748619860460` (`Special`), `115946826920768` (`Secret`), `98740744684314` (`Limited`) | Standalone `160×160` Pig-Gem Medallion Tab Icons for single-line `Piggy Collection` filter tabs (`GameHUD`, Studio `v669`) |
| `ui/icons` | `potion_labor_1..3` (`I026`–`I028`) | `106795963120548` / `74710619055126` / `73859578923071` | Custom 512×512 transparent Labor Acceleration Potions (-5m / -10m / -15m pregnancy time, `120`/`220`/`320` Coins, Studio `v692`) |
| `ui/icons` | `potion_recovery_1..4` (`I029`–`I032`) | `85111371136790` / `74583143493082` / `72241655853463` / `85892665523548` | Custom 512×512 transparent Post-Breeding Recovery Potions (`I029`–`I031` 1x/pig Lv.1–3 Coins; `I032` Instant Breed Refresh `79 R$`, DevProduct `3746303817` & Gift DevProduct `3746309034`, Auto-Gift & Auto-RobuxShop `v693`) |

---

## Blender Headless Pipeline

All assets are procedurally generated, UV-packed (`1024px`, `8px` margin), OPTIX GPU-baked (`basecolor`, `roughness`, `metallic`, `normal` at 32 samples), QA-verified (`qa_check.py --profile roblox`, `0 errors`, `ground_z = 0.0`, outward normals), and exported with `export_asset.py --preset roblox_gltf`:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python-exit-code 1 -P <build_script.py>
```

> **Scale convention**: Roblox GLB import scales `1 m = 1 stud`, so imported models are scaled by `1 / 0.28` (`3.5714286×`) using `model:ScaleTo(model:GetScale() * factor)`, anchored (`Anchored = true`), with `PivotOffset` centered on `Y = 0`.
