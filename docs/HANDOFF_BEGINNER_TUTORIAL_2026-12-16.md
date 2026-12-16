# Hand-off Log — Farmer Ben Beginner Tutorial System (Phase 1 Audit + Phase 2 Implementation)

- **Date**: 2026-12-16
- **Project**: Happy Pig Farm (`Place ID: 117448148254928`, `Universe ID: 10780225925`)
- **Studio Status**: Saved to Roblox TeamCreate (`version: 750`), Play mode verified with zero console errors.
- **Persistence**: Saves `TutorialCompleted` + `TutorialStep = 6` in `PigDataStore.Economy` (with immediate `Store.SavePlayer(player)`) AND in `HappyPigFarm_TutorialStatus_v1` DataStore so completed/skipped players never see the tutorial popup again on rejoin (in both Live Servers and Studio Playtest).
- **Hotfix**: Fixed `TutorialClient` `pcall(rAction:InvokeServer(...))` 2-tuple unpacking via `invokeAction(cmd)` helper (`ok, sok, payload`) so `Skip` / `AcceptStep1` / `TalkBen` / `GetState` never index a boolean.

---

## 1. Phase 1 Codebase & Item Discovery Summary
- **Item & Potion Config**: `ReplicatedStorage.Shared.Config.ItemRegistry`
  - Basic Feed (`x3`): `I016` (*Rice Bran / รำข้าว*, `+0.5 kg`)
  - Premium Feed (`x2`): `I023` (*Premium Pellets / อาหารเม็ดพรีเมียม*, `+20.0 kg`)
  - Growth Potion (`x1`): `I004` (*Growth Potion Lv.1 / โพชั่นเร่งโต ระดับ 1*)
  - Rapid Birth Potion (`x1`): `I026` (*Labor Potion Lv.1 / น้ำยาเร่งคลอด ระดับ 1*)
  - *(Note: Weight gain is taught via feeding `I016` / `I023` in Step 2; `I033` Fattening Potion was removed per user request.)*
- **DataStore & Player Persistence**: `ServerScriptService.Data.PigDataStore`
  - `session.Economy.TutorialStep` (`0..6`, replicated via `player:SetAttribute("TutorialStep", step)`)
  - `session.Economy.TutorialLockedItems`, `session.Economy.TutorialParentIds`, `session.Economy.TutorialOffspringId`
  - Pig record flags: `record.IsTutorialLocked`, `record.IsTutorialOffspring` (replicated via `IsTutorialLocked`, `IsTutorialOffspring` model attributes)
- **Workspace References**:
  - Farmer Ben: `Workspace.World.FarmWorld.HappyPigValley.CommunityPlaza.VillageNPCs` (`NPCId == "Ben"`, `ProximityPrompt` `"VillageDialogue"`)
  - Player Farm Pen: `Workspace.World.FarmPlots.Farm N` (`OwnerUserId == player.UserId`), `FarmObstacles.FoodAndWaterStation`, `FarmObstacles.ProcessingFactory`, `WalkableGround`

---

## 2. Phase 2 Scripts & Hooks Created / Updated
1. **New Modules**:
   - `ReplicatedStorage.Shared.Config.TutorialConfig` — Real Item IDs, StarterKit (`I016 x3`, `I023 x2`, `I004 x1`, `I026 x1`), Thai/English step dialogues (`0..6`), graduation rewards (`500` coins).
   - `ServerScriptService.Services.TutorialManager` — Server-authoritative state machine, `Remotes.TutorialAction` (`RemoteFunction`), `Remotes.TutorialState` (`RemoteEvent`), opposite-gender starter partner spawning (`PigService.CreateOwnedPig(..., partnerGender)`), sends Starter Kit (`I016 x3`, `I023 x2`, `I004 x1`, `I026 x1`) & Graduation/Skip `500` Coins via `MailService.SendMail`, rejoin consumable recovery, Step 3 guaranteed Adult promotion on `I004`, Step 5 offspring processing completion, and Skip handler.
   - `ServerScriptService.Services.MailService` — Hooks `TUTORIAL_STARTER_KIT` mail claim (`Claim` / `ClaimAll`) into `TutorialManager.OnStarterMailClaimed(player)` to apply `TutorialLockedItems` on claim.
   - `StarterPlayer.StarterPlayerScripts.Controllers.TutorialClient` — `FarmerBenTutorial` HUD banner, `[ข้ามไกด์ / Skip]` confirmation modal, 3D `Beam` + `BillboardGui` guidance (including offspring-to-factory beam in Step 5), and `TutorialHighlightItems` attribute driving golden slot highlights in `GameHUD`.
2. **Gameplay System Hooks**:
   - `ServerScriptService.Main` & `StarterPlayer.StarterPlayerScripts.Main` & `NPCInteractionController`
   - `ServerScriptService.Data.PigDataStore` & `ServerScriptService.Services.EconomyService` (lock persistence + `Store.Remove` & `Economy.CanSellOrDiscardItem` guards)
   - `ServerScriptService.Services.PigService` (`StorePig`, `Sell`, `LoadOwnedPigs`, `Breeding.Begin`, `advanceBreeding` birth hook)
   - `ServerScriptService.Pigs.FeedingManager` (`serve` -> `TutorialManager.OnPigFed`)
   - `ServerScriptService.Services.FarmUpgradeAndFactoryService` (`GrowthPotion` / `LaborPotion` hooks, Factory `List`/`Process` lock guard + `IsTutorialOffspring` baby-processing bypass)
   - `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`TutorialHighlightItems` golden slot stroke)
   - `ReplicatedStorage.Shared.Config.Localization` (`TutorialLocked`)
