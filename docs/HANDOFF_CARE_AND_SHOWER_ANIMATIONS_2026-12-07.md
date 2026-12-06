# Handoff Log — PigShower Water & Care Interaction Animations (Blender + Roblox Studio)

**Date**: 2026-12-07  
**Place**: `[BETA TEST] HAPPY PIG FARM` (`placeId: 117448148254928`, `universeId: 10780225925`)  
**Roblox Cloud Version**: **v353** (`Saved to Roblox`, `0` runtime script errors)

---

## 1. Summary of Changes

1. **4-Part Animated `PigShower` & 60 FPS Stylized Water System (`Farm 1`–`Farm 6`)**:
   - Split `08_PigShower.blend` (`SM_PigShower`) cleanly in Blender 5.3 into separately-animatable meshes preserving original UV/PBR textures (`assets/farm/08_PigShower/build_shower_anim_parts.py`):
     - `SM_PigShower_Base` (`101824594710087`) — pool, stone rim, arched green stem, leaves, valve post, hose
     - `SM_PigShower_Head` (`103209629383712`) — sunflower shower head (perk-up bounce + water-pressure pulse/sway)
     - `SM_PigShower_Valve` (`117142468236312`) — red hand-wheel valve (spins `+450°` open on `Gathering`/`Bathing` and `-450°` closed on `Drying` with spring overshoot)
     - `SM_PigShower_Duck` (`114250740446450`) — yellow rubber ducky (bobs and tilts playfully on pool waves)
   - Sculpted Blender stylized water FX (`SM_PigShower_Splash_F1`, `SM_PigShower_Splash_F2`, `SM_PigShower_Ripple`) and generated tileable glossy water-stream (`T_WaterStream_Beam`) + iridescent soap-bubble (`T_WaterBubble_Soft`) textures (`assets/farm/09_CareProps/build_care_props.py`).
   - Installed 4-part animated `StylizedPigShowerMesh` on all 6 farms (`Farm 1`–`Farm 6`), verified exact Roblox glTF coordinate alignment (`Valve` dead-center on wooden valve post, `Head` over tiled pool, `Duck` on front-right rim), re-aligned `ShowerButton`/`ActivationPoint`, and restored/upgraded `Rainhead1` gravity-arcing `WaterDroplets` & `WaterSpray` emitters + iridescent `SoapBubbles` on `ShowerTile.Slot1..4`.
   - Built **12 curved parabolic 60 FPS scrolling `Beam` water streams** per shower in `CareAnimationController` with smooth shoot-out (`0.42s`) and taper-off (`0.36s`), layered rotating `Splash_F1`/`Splash_F2` crowns, continuous expanding Blender `Ripple` rings, and turquoise pool glow.

2. **Stylized 3D Feed & Water Pouring (`FoodAndWaterStation` + `PigCareHUD`)**:
   - Sculpted and OPTIX-baked two new stylized 3D Farm Care Props in Blender 5.3 (`assets/farm/09_CareProps/build_care_props.py`):
     - `SM_FeedScoopBucket` (`106230268215447`) — wooden slatted feed bucket with bronze iron bands, arched rope/wood handle, and sculpted grain mound (`2,210` tris, 1K BC/R maps)
     - `SM_WateringCan` (`89178039874133`) — plump sky-blue enamel watering can with cream trim/handle, gooseneck spout, and golden brass rose (`1,070` tris, 1K BC/R maps)
   - Upgraded `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD`:
     - `playFoodPour3D`: uses `SM_FeedScoopBucket` with swoop-in, double-tap pouring shake, and 26 true-gravity parabolic Bezier tumbling 3D feed pellets + tier sparkles.
     - `playWaterPour3D`: uses `SM_WateringCan` with swoop-in, side-to-side sweeping tilt, **5 curved 60 FPS scrolling water `Beam`s** from the brass rose nozzle into `DrinkingWaterCompartment`, bubble splash droplets, and expanding Blender `Ripple` rings.
     - Wired local player `PourFood` / `PourWater` R15 character animation on `invokePour`.

3. **R15 / R6 Player Procedural Animations & Pig Care VFX (`CareAnimationController`)**:
   - Created `StarterPlayer.StarterPlayerScripts.Controllers.CareAnimationController` and registered it in `StarterPlayer.StarterPlayerScripts.Main`.
   - Runs player character animations (`ValveTurn`, `PourFood`, `PourWater`, `PetPig`, `CareMagic`) on **`RunService.Stepped`** (post-Animator) for zero-flicker R15 motion (with R6 fallback).
   - Migrated `GameHUD` `ActivatePigShower` hook to call `CareAnimationController.PlayPlayerAction("ValveTurn", tgtPos)`.
   - Wired `PigInspectController` (`Pet`, `Medicine`/`Cure`, `GrowthPotion`) to trigger `PetPig` / `CareMagic` player animations.
   - Bound all `FarmPig`-tagged models to react to:
     - `PetReactionAt` (from `PigCareService.Pet` and `SocialService.HelpCheer`): 6 floating `BillboardGui` hearts (`GameIcons.Heart`), golden-pink sparkles, pink ground ring, happy chime.
     - `CuredAt` (added to `FarmUpgradeAndFactoryService.Cure`, `PigService.Medicine`, `SocialService.HelpCure`): floating medicine icons, emerald healing sparkle burst, green ground wave, chime.
     - `JustGrewAt` (from `FarmUpgradeAndFactoryService.GrowthPotion`): floating star icons, golden-cyan starburst, golden ground ring, chime.
     - `CareState == "Eat"` / `"Drink"`: snout munching crumbs and drinking water lap droplets.

---

## 2. New Roblox Asset IDs

| Asset | Name | Asset Type | Roblox Asset ID | Studio Path |
|---|---|---|---|---|
| Split Shower Base | `SM_PigShower_Base` | Model | `101824594710087` | `ReplicatedStorage.PigShowerFX.ShowerBase` + `Farm 1..6.PigShower` |
| Split Shower Head | `SM_PigShower_Head` | Model | `103209629383712` | `ReplicatedStorage.PigShowerFX.ShowerHead` + `Farm 1..6.PigShower` |
| Split Shower Valve | `SM_PigShower_Valve` | Model | `117142468236312` | `ReplicatedStorage.PigShowerFX.ShowerValve` + `Farm 1..6.PigShower` |
| Split Shower Duck | `SM_PigShower_Duck` | Model | `114250740446450` | `ReplicatedStorage.PigShowerFX.ShowerDuck` + `Farm 1..6.PigShower` |
| Pool Ripple Ring | `SM_PigShower_Ripple` | Model | `77867812384945` | `ReplicatedStorage.PigShowerFX.Ripple` |
| Splash Crown F1 | `SM_PigShower_Splash_F1` | Model | `136621645499952` | `ReplicatedStorage.PigShowerFX.Splash_F1` |
| Splash Crown F2 | `SM_PigShower_Splash_F2` | Model | `126901317154975` | `ReplicatedStorage.PigShowerFX.Splash_F2` |
| Feed Scoop Bucket | `SM_FeedScoopBucket` | Model | `106230268215447` | `ReplicatedStorage.PigShowerFX.FeedScoopBucket` |
| Watering Can | `SM_WateringCan` | Model | `89178039874133` | `ReplicatedStorage.PigShowerFX.WateringCan` |
| Water Stream Tex | `T_WaterStream_Beam` | Image (Decal `74294752409446`) | `81358746261101` | Used by `CareAnimationController` & `PigCareHUD` Beams |
| Soap Bubble Tex | `T_WaterBubble_Soft` | Image (Decal `70757288617234`) | `91162228217476` | Used by `PigShower` `SoapBubbles` & `PigCareHUD` droplets |

---

## 3. Repository & Studio File Paths

- **Blender Scripts & Textures (Repo)**:
  - `assets/farm/08_PigShower/build_shower_anim_parts.py`
  - `assets/farm/08_PigShower/build_shower_water_fx.py`
  - `assets/farm/09_CareProps/build_care_props.py`
  - `assets/farm/09_CareProps/textures/T_SM_FeedScoopBucket_BC.png`, `T_SM_FeedScoopBucket_R.png`
  - `assets/farm/09_CareProps/textures/T_SM_WateringCan_BC.png`, `T_SM_WateringCan_R.png`
  - `assets/farm/09_CareProps/textures/T_WaterStream_Beam.png`, `T_WaterBubble_Soft.png`
- **Roblox Studio Scripts**:
  - `StarterPlayer.StarterPlayerScripts.Controllers.CareAnimationController` (NEW)
  - `StarterPlayer.StarterPlayerScripts.Main`
  - `StarterPlayer.StarterPlayerScripts.UI.GameHUD`
  - `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD`
  - `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`
  - `ServerScriptService.Services.FarmUpgradeAndFactoryService`
  - `ServerScriptService.Services.PigService`
  - `ServerScriptService.Services.SocialService`

---

## 4. QA & Playtest Verification

- **Studio Playtest**:
  - Verified all 6 farms bind `ClientWaterFX` (`12` curved Beams each) cleanly under `StreamingEnabled = true`.
  - Visual screenshot verification (`Playtest_Shower_Bathing_4`): confirmed red valve wheel centered on wooden post, sunflower head aligned on arched stem, 12 glossy parabolic water streams landing inside tiled pool, iridescent soap bubbles, expanding ripple rings, and yellow ducky on front-right rim.
  - Visual screenshot verification (`Playtest_FeedWater_Pet_Live`): confirmed Blender `SM_FeedScoopBucket` and `SM_WateringCan` swooping and tilting cleanly over `FoodCompartment` and `DrinkingWaterCompartment` with cascading pellets and curved water streams.
  - Verified `PetReactionAt` binding on `FarmPig` tag + upgraded floating heart/medicine/star icons to `BillboardGui` `ImageLabel`s for crisp rendering with zero ParticleEmitter Decal warnings.
  - Console check: `0` Luau script errors.

---

## 5. Pending / Next Steps

- Optional: Add a quick direct world `ProximityPrompt` on pigs for 1-button `E` petting without opening `PigInformation` modal (if desired by player UX testing).
- Publish updated place (`v353`) to live beta when ready.
