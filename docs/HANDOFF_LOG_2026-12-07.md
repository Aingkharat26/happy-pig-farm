# Hand-off Log — 2026-12-07

- **Roblox Place**: `[BETA TEST] HAPPY PIG FARM` (`Place ID: 117448148254928`, `Universe ID: 10780225925`)
- **Studio Status**: Saved to Roblox Cloud (`TeamCreate Version 382`)

## Changes
1. **Relocated `CraftingTable` (`Farm 1`–`Farm 6`)**:
   - Moved `Workspace.World.FarmPlots["Farm N"].FarmObstacles.ProcessingFactory.CraftingTable` (`N = 1..6`) from the side of `ChristmasPorkFactory` to the front picket fence area (`farm:GetPivot() * CFrame.new(-19.5, 0, -32.3) * CFrame.Angles(0, math.rad(180), 0)`), centered cleanly between `HayBaleStack_FrontRight` and the snowy holly bush in front of `GrassFlowerBorder_02`, facing into the farm yard with `CraftingPrompt` preserved.
   - Verified visually in Studio (`assets/farm/renders/farm1_crafting_table_front.jpg`) with zero overlap and flush ground placement (`Y = 1.1656`).
2. **Removed Clipping `BarrelCrate_BackCenter` (`Farm 1`–`Farm 6`)**:
   - Destroyed `Workspace.World.FarmPlots["Farm N"].Decorations.YardBeautification.StylizedProps.BarrelCrate_BackCenter` (`N = 1..6`) that was clipping into the green rear wing of `ChristmasPorkFactory`.
   - Verified clean clearance (`assets/farm/renders/farm1_barrelcrate_removed.jpg`) and saved Place (`Version 371`).
3. **Updated `FACTORY_LEVEL_IMAGES` in `GameHUD` (`Lv1.png`–`Lv5.png`)**:
   - Uploaded all 5 custom Christmas Pork Factory LV1–LV5 UI card images (`assets/ui/factory/Lv1.png`..`Lv5.png`) via Roblox Open Cloud (`Approved`):
     - `LV1`: `rbxassetid://121493899453443`
     - `LV2`: `rbxassetid://89821349745411`
     - `LV3`: `rbxassetid://129699296543621`
     - `LV4`: `rbxassetid://112260378045252`
     - `LV5`: `rbxassetid://122325883233756`
   - Updated `StarterPlayer.StarterPlayerScripts.UI.GameHUD` lines `1906–1913` (`FACTORY_LEVEL_IMAGES`) via `multi_edit` and saved Place (`Version 377`).
4. **Mailbox Gift Delivery Fix (Require Claim Before Granting)**:
   - Updated `ServerScriptService.Services.RewardsAndAdminService` (`GiveCoins`, `GivePig`, `GiveItem`) and `ServerScriptService.Services.AdminCommandService` (`!givecoins`, `!givepig`, `!giveitem`) to deliver rewards via `MailService.SendAdminGift(...)` (`AutoClaimed = false`) instead of immediately adding coins/pigs/items upfront alongside `MailService.NotifyAdminGrant`.
   - Verified in Studio Playtest (`Client` + `Server`, `0` console errors): sending 500 coins via `AdminPanelAction` left player `Coins` unchanged (`2,510,161`) and incremented `UnreadMailCount` to `1` (`Claimed = false`), and invoking `MailAction("Claim")` granted `+500` (`2,510,661`) and cleared `UnreadMailCount` to `0`. Saved Place (`Version 378`).
5. **Removed Old `BarnSnowRoof` Overlays (`Farm 1`–`Farm 6`)**:
   - Destroyed `Workspace.World.FarmWorld.HappyPigValley.SeasonOverlay_Christmas.BuildingChristmasOverlays["Farm N_Christmas"].BarnSnowRoof` (`N = 1..6`) that was floating over the new Christmas Farmhouse roofs.
   - Verified visually in Studio (`assets/farm/renders/farm1_barnsnowroof_removed.jpg`) and saved Place (`Version 380`).
6. **Removed Old `FactorySnowRoof` Overlays (`Farm 1`–`Farm 6`)**:
   - Destroyed `Workspace.World.FarmWorld.HappyPigValley.SeasonOverlay_Christmas.BuildingChristmasOverlays["Farm N_Christmas"].FactorySnowRoof` (`N = 1..6`) that was floating over `ChristmasPorkFactory`.
   - Verified visually in Studio (`assets/farm/renders/farm1_factorysnowroof_removed.jpg`) and saved Place (`Version 381`).
7. **Removed Floating `GateChristmasDecor` (`Farm 1`–`Farm 6`) & `PlazaStalls_Christmas`**:
   - Destroyed `GateChristmasDecor` across `Farm 1_Christmas`..`Farm 6_Christmas` (floating wreath/snowballs/string lights from the pre-remodel gate) and `PlazaStalls_Christmas` (`StallSnow_1..4` floating snow slabs on the Plaza market stalls) inside `SeasonOverlay_Christmas.BuildingChristmasOverlays`.
   - Verified visually in Studio (`assets/plaza/renders/plaza_stall_clean.jpg`) and saved Place (`Version 382`).
8. **Removed Floating Plaza Corner Wreaths (`LampWreath_1`–`LampWreath_8`)**:
   - Destroyed all 8 `LampWreath_1`..`LampWreath_8` models inside `Workspace.World.FarmWorld.HappyPigValley.SeasonOverlay_Christmas.ChristmasWreaths` (`Remaining: 0`) that were floating at the corners of `CommunityPlaza`.
   - Verified visually in Studio (`assets/plaza/renders/plaza_wreaths_removed.jpg`) and saved Place (`Version 383`).
9. **Updated `FARM_LEVEL_IMAGES` in `GameHUD` (`Lv1.png`–`Lv5.png`)**:
   - Uploaded all 5 custom Christmas Farmhouse LV1–LV5 UI card images (`assets/ui/farmhouse/Lv1.png`..`Lv5.png`) via Roblox Open Cloud (`Approved`):
     - `LV1` (`T_ChristmasFarmhouse_LV1_Card`): `rbxassetid://112724363788714`
     - `LV2` (`T_ChristmasFarmhouse_LV2_Card`): `rbxassetid://72372039557270`
     - `LV3` (`T_ChristmasFarmhouse_LV3_Card`): `rbxassetid://91440318762229`
     - `LV4` (`T_ChristmasFarmhouse_LV4_Card`): `rbxassetid://110689142129525`
     - `LV5` (`T_ChristmasFarmhouse_LV5_Card`): `rbxassetid://75689187749604`
   - Updated `StarterPlayer.StarterPlayerScripts.UI.GameHUD` lines `1614–1621` (`FARM_LEVEL_IMAGES`) via `multi_edit`, verified updated source lines, and saved Place (`Version 384`).
10. **Cleaned Master Preset `ServerStorage.SeasonPresets.Christmas.SeasonOverlay_Christmas` (Root-Cause Fix for Reappearing Overlays)**:
    - **Root Cause**: `ServerStorage.SeasonPresets.SeasonSwitcher` clones `ServerStorage.SeasonPresets.Christmas.SeasonOverlay_Christmas` into `Workspace.World.FarmWorld.HappyPigValley.SeasonOverlay_Christmas` whenever seasons are toggled (`Default` <-> `Christmas`). The master preset in `ServerStorage` still contained the old overlays.
    - Removed all 27 legacy overlay items (`BarnSnowRoof`, `FactorySnowRoof`, `GateChristmasDecor` across `Farm 1_Christmas`..`Farm 6_Christmas`, `PlazaStalls_Christmas`, and `ChristmasWreaths`/`LampWreath_1..8`) from **both** `Workspace` and `ServerStorage.SeasonPresets.Christmas.SeasonOverlay_Christmas` so they will not return on season switches.
    - Verified `BarrelCrate_BackCenter` remains absent and `CraftingTable` positions remain intact across `Farm 1`–`Farm 6`; saved Place (`Version 387`).
11. **Redesigned Admin Panel UI (`RewardsAndAdminUI`) + Generated Custom Icon Set**:
    - Generated 6 cohesive 256×256 transparent-background 2D UI icons via `tools/generate_admin_icons.py` (`assets/ui/admin/`) and uploaded to Roblox Open Cloud (`Approved`):
      - `T_AdminUI_Shield`: `rbxassetid://133563960158214`
      - `T_AdminUI_QuickActions`: `rbxassetid://72798572171720`
      - `T_AdminUI_CoinsMail`: `rbxassetid://130368075618831`
      - `T_AdminUI_ItemsCrate`: `rbxassetid://93603290885992`
      - `T_AdminUI_PigSpawn`: `rbxassetid://132212478078940`
      - `T_AdminUI_BalanceStats`: `rbxassetid://107247459286833`
    - Replaced the single-scroll `AdminModal` in `StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI` with a modern 5-tab dashboard (`Quick`, `Coins & Mail`, `Items`, `Pigs`, `Stats`), clickable horizontal Target Player chips, live search + quantity selectors (`×1`/`×5`/`×10`/`×25`/`×50` for Items, `×1`/`×3`/`×5` + Rarity filter pills for Pigs), custom Coin & Pass inputs, `RushCoop` quick card, and 6-card Telemetry Dashboard.
    - Verified in Studio Playtest (`F2`, `0` Client console errors, `assets/ui/admin/admin_panel_v2_preview.jpg`), fixed `tabLayout.SortOrder = Enum.SortOrder.LayoutOrder`, and saved Place (`Version 398`).
12. **Admin Panel Sticker-Style Icons + Pig Gender Selector**:
    - Remade all 6 Admin UI icons (`tools/generate_admin_icons.py` -> `assets/ui/admin/*.png`) in the exact `HappyPigFarm_UI_Assets/icons/` die-cut white-sticker + dark-brown outline + glossy cel-shaded style and uploaded to Roblox Open Cloud (`Approved`):
      - `T_AdminUI_Sticker_Shield`: `rbxassetid://94797792674101`
      - `T_AdminUI_Sticker_QuickActions`: `rbxassetid://82882542505786`
      - `T_AdminUI_Sticker_CoinsMail`: `rbxassetid://83492882621099`
      - `T_AdminUI_Sticker_ItemsCrate`: `rbxassetid://98818681343710`
      - `T_AdminUI_Sticker_PigSpawn`: `rbxassetid://120102862246510`
      - `T_AdminUI_Sticker_BalanceStats`: `rbxassetid://111394001602293`
    - Added Pig Gender selection (`Random` / `Male` ♂ / `Female` ♀) to the `Pigs` tab in `RewardsAndAdminUI`, wired through `RewardsAndAdminService.GivePig` -> `MailService` (`PigGender`) -> `PigService.CreateOwnedPig(..., genderOverride)` (skipping genderless breeds like `P023` `FixedGender = "None"`).
    - Verified in Studio Playtest (`Sent Pink Pig (Female) ×1 mail -> DarkReconCH`, visual check `assets/ui/admin/admin_panel_v2_preview.jpg`) and saved Place (`Version 399`).
13. **P023_AeroMechaPig Model & 15 Animation Clips Re-installed (`docs/HANDOFF_P023_AEROMECHAPIG_2026-12-07.md`)**:
    - Replaced `ServerStorage.AssetTemplates.Pigs.Limited.P023_AeroMechaPig` with the 37-bone rig (`Root` + `BodyCore` + 35 bones) and moved all 15 clips (`01_Idle`–`15_JetLanding`) into `AnimSaves` with proper `Loop` flags (5 one-shot `false`: `07_BodyShake`, `09_HappyJump`, `10_TransformToJet`, `14_TransformToPig`, `15_JetLanding`; 10 looped `true`).
    - Verified `RootPart.Anchored = true`, `CanCollide = false`, `BreedId = "P023"`, `GroundOffsetFromMesh = (0, 0, 0)`, `Rarity = "Limited"`, `Species = "AeroMechaPig"`, and `Workspace.Scene` cleared.
14. **Processing Factory Gameplay Overhaul (`PigEconomyConfig`, `FarmUpgradeAndFactoryService`, `GameHUD`)**:
    - Updated `PigEconomyConfig.FactoryUpgrades` Lv.1–5: `BonusPct` `0% -> 3% -> 6% -> 10% -> 15%` (Lv.5 = `+15%`), `ProcessSeconds` `20s -> 16s -> 12s -> 8s -> 5s`, `MaxSlots` `1 -> 2 -> 3 -> 4 -> 6` pigs concurrently.
    - Added `FactoryRarityMultipliers` (`Common` `1.00`, `Uncommon` `1.35`, `Rare` `1.85`, `Epic` `2.60`, `Legendary` `3.80`, `Special` `4.60`, `Secret` `5.50`, `Limited` `5.00`) and Weight scaling (`weightMult` relative to target weight, up to `2.50×`) in `computeFactoryPayout`.
    - Implemented multi-slot timed processing queue (`ActiveJobs`), `FactoryJobFinished` RemoteEvent toast, and batch processing UI in `GameHUD`.
15. **Admin Panel v3 Mockup Redesign + 8 Sticker Assets (`RewardsAndAdminUI`, `RewardsAndAdminService`)**:
    - Generated & uploaded 8 new 256×256 sticker assets (`assets/ui/admin/v3/*.png`, `Approved`): `T_AdminUI_V3_GrowAdult` (`112533357184263`), `T_AdminUI_V3_FullCare` (`102297887999182`), `T_AdminUI_V3_InstantBirth` (`75782976790463`), `T_AdminUI_V3_RushExp` (`102409213970678`), `T_AdminUI_V3_RushCoop` (`86999360393742`), `T_AdminUI_V3_ResetCD` (`124870997399887`), `T_AdminUI_V3_HeaderShield` (`108062062332555`), `T_AdminUI_V3_FooterPig` (`112504043749230`).
    - Rebuilt `AdminModal` with royal purple gradient, snow caps, fairy lights, corner lanterns, `HeaderShield` + `FooterPig`, 3×2 glossy white Quick Action cards, `ResetCooldowns` backend action, and ordered Rarity filter pills (`Common`, `Uncommon`, `Rare`, `Epic`, `Legendary`, `Special`, `Secret`, `Limited`).
16. **Fixed `PigPortrait3D` Blank Viewport + `My Pigs` Gender Symbols (`PigPortrait3D`, `GameHUD`)**:
    - Fixed `PigPortrait3D.cloneVisualPig` & `Mount` so Blender skinned `MeshPart`s (e.g. `P002` Spotted Mocha Pig) keep `Bone`-hosting `RootPart`s, reparent visible meshes first, reset `Bone.Transform`, and always render inside a `WorldModel`.
    - Updated `GameHUD.addPigCardTitle` to display `♂` / `♀` instead of `M` / `F` and omit the gender badge & robot icon completely for `gender == "None"` (`P023`).
    - Verified all UIs in Studio Playtest (`0` Client console errors, `assets/ui/admin/admin_panel_v3_quick.jpg`, `assets/ui/admin/admin_panel_v3_pigs.jpg`, `assets/ui/admin/mypigs_3d_gender_fixed.jpg`).
17. **Re-installed `P002` (`Spotted Mocha Pig`) Model & Textures (`Version 413`)**:
    - **Root Cause**: The previous `P002` mesh (`rbxassetid://118415882771981`) carried Blender `PartBase`/`PartMask` vertex color attributes, causing `ViewportFrame` to either drop `SurfaceAppearance` or tint `TextureID` with RGB mask colors.
    - **Fix**:
      - Installed the newly imported `Workspace.Scene` (`SpottedMochaPig_Mesh`, `MeshId = rbxassetid://75077927077868`, `SurfaceAppearance.ColorMap = rbxassetid://111286713685997`) into `ServerStorage.AssetTemplates.Pigs.Uncommon.P002`.
      - Scaled uniformly to height `3.05` studs (`Size = 2.2981, 3.0500, 3.9845`), attached `RootPart` + `SpottedMochaPig_MeshMotor6D` (`C0 = (0, 1.425, 0)`), copied `BreedId = "P002"`, `Rarity = "Uncommon"`, `Species = "SpottedMochaPig"`, `GroundOffsetFromMesh = (0, 0, 0)`, and moved `Idle`/`Walk`/`HappyHop` from `ServerStorage.RBX_ANIMSAVES.Scene` into `P002.AnimSaves` as `01_Idle` (`Loop = true`), `02_Walk` (`Loop = true`), `06_HappyJump` (`Loop = false`).
      - Cleaned `Workspace.Scene` and `ServerStorage.RBX_ANIMSAVES.Scene`.
    - **Verified**: Studio Playtest (`0` Client console errors, `assets/ui/admin/p002_final_verified_2026-12-07.jpg`) confirmed `P002` renders in 3D with accurate mocha-brown coat, cream spots, and pink snout, and saved Place (`Version 413`).
18. **Fixed `P025_SleighPig` High-Altitude Sleigh Flight & Mid-Air `Pig_AirRun` Bug (`Version 427`)**:
    - **Root Causes**:
      - `ImportedPigSkin.sleighClipFor` mapped normal ground `Happy`/`Jump`/`Excited`/`SpinHop`/`ShowDance`/`Surprised` clips to `Pig_AirRun`, and `PigAnimationController` didn't exempt `P025` from `AnimateLife.Idle` while moving, causing `P025` to randomly float and run in place mid-air.
      - `SleighShow` (`Sleigh_Fly`) kept `Root.Transform` at `Y = 0` on the ground instead of climbing high into the sky and descending before transforming back to a pig.
    - **Fixes**:
      - Removed `Pig_AirRun` from ground `Happy`/`Jump`/`Excited`/`SpinHop`/`ShowDance` clips in `ReplicatedStorage.Shared.Modules.ImportedPigSkin` (`Pig_Run` / `Pig_Idle` used instead) and added `BreedId == "P025"` alongside `"P023"` in `StarterPlayer.StarterPlayerScripts.Controllers.PigAnimationController`.
      - Extended `PigAnimationConfig.Clips.SleighShow.Duration` to `11.0`s (`SLEIGH_SHOW_TIME = 11.0`, `SLEIGH_FLY_END = 9.6`), added smooth high-altitude flight (`+14` studs peak, `7.5` stud sky loop, pitch/roll banking) transformed into `Root` bone space in `ImportedPigSkin.stepSleigh`, and gated `Transform_ToPig` on `s.flyHeight <= 0.15` so `P025` always lands before transforming back into a pig (even if interrupted).
      - Updated `ServerScriptService.Pigs.PigAI` (`ForceSleep`, `AeroJetAfterWake`) to handle `SleighShow` cleanly.
    - **Verified**: Studio Playtest stepped `SleighShow` (`t=4.20s` -> `form=Sleigh`, `flyH=13.02`, `boneY=17.89`; `t=9.80s` -> landed `flyH=0.10` before `Transform_ToPig`; `t=10.30s` -> `form=Pig`, `flyH=0.00`; `Happy` -> `Pig_Run`, `flyH=0.00`) and saved Place (`Version 427`).
19. **Fixed `PigShower` Collision Blocking Pigs & `P002` Black Texture Bug (`Version 429`)**:
    - **PigShower Fix**: `Workspace.World.FarmPlots["Farm 1".."Farm 6"].PigShower.StylizedPigShowerMesh.SM_PigShower_Base` (`Size = 12.98×15.65×15.28`) had `CanCollide = true`, and `PigService` includes `PigShower` in `obstacles`, which blocked `Route.Find` / `Spherecast` from entering `ShowerSlots` (`Slot1..Slot4`), causing `MissedCount = 4` and preventing `ShowerStatus` from reaching `"Bathing"` (no water spray). Set `SM_PigShower_Base.CanCollide = false` and `SunflowerRootCollider.CanCollide = true` across all 6 farms (`Farm 1`–`Farm 6`).
    - **P002 Texture Fix**: Restored `SurfaceAppearance` (`ColorMap = rbxassetid://111286713685997`, `NormalMap = rbxassetid://114859045314156`, `MetalnessMap = rbxassetid://128894724397379`, `RoughnessMap = rbxassetid://107654464822172`, `AlphaMode = Overlay`) and `TextureID = ""` on `ServerStorage.AssetTemplates.Pigs.Uncommon.P002.SpottedMochaPig_Mesh` (replacing the `116308201034620` `TextureID`-only setup that rendered solid black in `ViewportFrame`).
    - **Verified**: Studio Playtest confirmed `PigShower` routed pigs into the pool (`Missed = 0`, `ShowerStatus = Bathing -> Drying`, `Cleanliness = 98%`) and `P002` rendered with full mocha-brown/cream/pink-snout textures (`assets/farm/renders/pigshower_working_2026-12-07.jpg`, `assets/ui/admin/p002_restored_sa_2026-12-07.jpg`). Saved Place (`Version 429`).
20. **Transforming Robotic Pig ↔ Robotic White Tiger (Blender 5.3 Native, `docs/HANDOFF_MECHA_PIG_WHITE_TIGER_2026-12-07.md`)**:
    - Built complete native Blender 5.3 transforming mecha asset (`D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\Mecha_Pig_White_Tiger_Transformer.blend`, `1.05 MB`) matching both user reference silhouettes: `96` rigid hard-surface meshes (`94,124` tris), `10` named Collections (`01_Mechanical_Armor`..`10_Preview_Camera`), `159`-bone unified armature (`ARM_MechaPigTiger`, `Root_CTRL`) with interactive `TransformAmount` (`0.0 = Pig`, `0.5 = Mid`, `1.0 = Tiger`), `571` valid drivers (`0` invalid), `16` procedural PBR/VFX materials (including dynamic `M_Armor_TigerStriped`), native Geometry Nodes VFX (electrical arcs, lock sparks, piston steam, holo rings, ground shockwave, run trails), and all `10` named 30 FPS Slotted Actions (`Pig_Idle`, `Pig_Walk`, `Pig_Run`, `Transform_Pig_To_Tiger`, `Tiger_Idle`, `Tiger_Walk`, `Tiger_Run`, `Tiger_Roar`, `Transform_Tiger_To_Pig`, `Full_Transformation_Loop` active on `f 1..481` with `13` timeline markers).
    - **Verified**: `qa_check.py` **`PASS = True` (`0` errors)** at both Pig (`f=1`, `0.740×1.428×0.896 m`, `minZ=0.0012 m`) and Tiger (`f=211`, `0.866×2.624×1.155 m`, `minZ=0.0014 m`), `loop_check.py` **`0` pops** across all 7 looping actions, and `4` 1280×720 showcase renders mirrored to `assets/pigs/MechaPigWhiteTiger/` alongside the 6 generation scripts.
21. **Imported `P026_MechaTigerPig` (`หมูหุ่นรบเสือขาว`, Limited) into Roblox Studio & Playtest Verified (`Version 433`)**:
    - Exported 5 Roblox-optimized rigid-skinned `MeshPart`s (`67,466` tris total, each `< 18k` tris, `97` deform bones) + baked 2K PBR texture atlas (`Color`/`Normal`/`Metalness`/`Roughness`) via `step06_export_roblox.py` and uploaded via Open Cloud:
      - Model GLB Asset ID: `rbxassetid://77797332551599` (`Approved`, auto-imported PBR maps `75740861777940` / `136792566605854` / `85182396443404` / `102522367250588`)
      - 9-Clip Binary `.rbxm` `AnimSaves` Asset ID: `rbxassetid://74388571897578` (`Approved`, generated by `step08_build_animsaves_rbxm.py`)
    - Installed unlinked template at `ServerStorage.AssetTemplates.Pigs.Limited.P026_MechaTigerPig` (`-Z` forward, `3.14` studs base height, `Neon` icy-blue `P026_EnergyCore_Mesh`, hidden-at-rest `P026_TigerArmor_Mesh` & `P026_TigerPawsFangs_Mesh`, all `9` local `KeyframeSequence`s in `AnimSaves` playable after Publish via `PigKeyframeTrack`).
    - Wired `P026` across 8 scripts (`PigBreedRegistry`, `PigAnimationConfig`, `ImportedPigSkin` with `TigerShow` 16.5s showcase + sparks/steam/shockwave/run-trail VFX, `PigAI`, `PigCareService` Pet-to-Transform, `PigInformationText`, `PigAnimationController`, `RewardsAndAdminUI` `🐯` Admin card).
    - **Verified**: Live Studio Playtest (`0` script errors) confirmed Adult `P026` (`BodyScale = 1.65`) Pig Form, full Robotic White Tiger Roar + shockwave + stripes + claws + clean return to Pig Form, and `PigPortrait3D` (`visParts = 3`, `bones = 97`). Saved Place (`TeamCreate Version 433`). See `docs/HANDOFF_MECHA_PIG_WHITE_TIGER_2026-12-07.md`.

## Christmas Farmhouse LV.1–LV.5 (Claude, Blender)
- สร้างบ้านฟาร์มคริสต์มาสครบ 5 เลเวล + อนิเมชันอัปเกรด 4 คลิป (60 FPS) + idle (กังหัน/ระฆัง/ควัน) ในโปรเจกต์แยก `ChristmasFarmhouse/HappyPigFarm_ChristmasFarmhouse.blend`
- tris: LV1 9,982 / LV2 12,732 / LV3 18,366 / LV4 22,558 / LV5 39,364 — ทุกเลเวลอยู่ใน footprint 30×26×30 studs
- สคริปต์, ภาพ, data JSON/Lua, AnimationController: `assets/farm/ChristmasFarmhouse/` — รายละเอียด `docs/HANDOFF_CHRISTMAS_FARMHOUSE_2026-12-07.md`
- ยังไม่ได้ import เข้า Studio
- **Christmas Farmhouse เข้า Studio แล้ว:** แทนบ้านเดิมใน Farm 1–6, ซิงก์กับ FarmLevel, อนิเมชันอัปเกรดฝั่ง client, ของเดิม + BarnSnowRoof สำรองใน `ServerStorage.ChristmasFarmhouseBackup`, เซฟ TeamCreate v374 (ยังไม่ publish), assets 70786683937708 / 110804376154660
- **รูปการ์ดขยายฟาร์ม:** เปลี่ยน FARM_LEVEL_IMAGES ใน GameHUD เป็นรูปบ้านฟาร์มคริสต์มาส LV1–5 (ดู HANDOFF_CHRISTMAS_FARMHOUSE)

## Claude: การ์ดอัปเกรดบ้านและโรงงานรุ่นใหม่ (2026-12-07)
- เปลี่ยนรูปการ์ดใน GameHUD ทั้ง `FARM_LEVEL_IMAGES` และ `FACTORY_LEVEL_IMAGES` เป็นแบบใหม่ที่มีฉากหิมะ ท้องฟ้า เงา และขอบเรืองแสง ทำด้วย `compose_cards.py`
- รายละเอียดอยู่ใน HANDOFF_CHRISTMAS_FARMHOUSE (รอบ 4) และ HANDOFF_CHRISTMAS_PORK_FACTORY
- เซฟเพลสแล้ว (version 376) ยังไม่ publish

## Claude: P024 Aurora Frost Pig (หมู Limited ตัวใหม่, Blender)
- ออกแบบและปั้นหมูน้ำแข็งออโรร่าธีมคริสต์มาส: มงกุฎน้ำแข็ง, รัศมีเกล็ดหิมะลอย, คริสตัลออโรร่าเรืองแสงบนหลังและหาง, ผ้าพันคอลายแดงขาว + กระดิ่งทอง
- 2 meshes (HeadAssembly 5,512 + Body 6,876 tris), 1 material atlas, rig 25 bones, asset QA (roblox) ผ่าน, export FBX + GLB ตรวจด้วยการ import กลับแล้ว
- ไฟล์ local `D:\ModelPigHappyPigFarm\P024_AuroraFrostPig`, สคริปต์/ภาพ/texture ใน `assets/pigs/AuroraFrostPig/` — รายละเอียด `docs/HANDOFF_P024_AURORAFROSTPIG_2026-12-07.md`
- ยังไม่ทำแอนิเมชัน ยังไม่ติดตั้งใน Studio (รออนุมัติดีไซน์)
- **ผู้ใช้ไม่เอาดีไซน์นี้** ทำใหม่เป็น P024 Frost Knight Pig (หมูอัศวินน้ำแข็ง) ปั้นสดใน Blender ที่เปิดอยู่ผ่าน socket ของ add-on (`blender_live.py`) — 26,212 tris, rig 23 bones, QA ผ่าน, export FBX + GLB — รายละเอียด `docs/HANDOFF_P024_FROSTKNIGHTPIG_2026-12-07.md`

## Claude: P025 Christmas Magic Sleigh Pig (หมู Limited แปลงร่างเป็นรถเลื่อน, Blender + Studio)
- หมูชิบิธีมคริสต์มาส (หมวกซานต้าทับหมวกนักบิน, แว่นทองเลนส์ฟ้า, ผ้าพันคอ, เป้ของขวัญ) แปลงร่างเป็นรถเลื่อนเวทมนตร์สีแดงขอบทอง 2 ฟอร์มใต้ Root เดียวกัน ปั้นสดใน Blender ที่เปิดอยู่
- 7 คลิป 30 FPS พร้อม markers (TransformStart, SwapToSleigh, FlightStart, TransformBack, SwapToPig, TransformEnd), Full_Transform_Loop 3.2 วิ
- ประมาณ 26k tris ใน 3 MeshParts, atlas 1024, export FBX ริก + GLB ทุกคลิป + .blend ใน `assets/pigs/SleighPig/`
- ติดตั้งใน Studio แล้ว: template `ServerStorage.AssetTemplates.Pigs.Limited.P025_SleighPig` + `ReplicatedStorage.Shared.Modules.SleighPigController` + VFX (หิมะ, trail น้ำแข็ง, แสงเวท, โคม) ทดสอบใน Play แล้ว เซฟ TeamCreate v416 (ยังไม่ publish)
- ยังไม่เพิ่มใน PigBreedRegistry / ImportedPigSkin — รายละเอียด `docs/HANDOFF_P025_SLEIGHPIG_2026-12-07.md`- **รอบ 2:** เปลี่ยนร่างรถเลื่อนให้หมูอยู่ด้านหน้าลากรถด้วยสายจูง (ไม่นั่งในรถแล้ว) อัปเดตโมเดล/คลิป/Studio เซฟ v417
- **รอบ 3:** P025 อยู่ใน PigBreedRegistry แล้ว เสกได้จากหน้า admin, เล่นแอนิเมชัน/แปลงร่างในฟาร์มผ่าน ImportedPigSkin + PigAI (SleighShow) เซฟ v418
- **รอบ 4:** P025 BodyScale 2.8 (ใหญ่ประมาณ 2 เท่าของหมูปกติ) เซฟ v419
