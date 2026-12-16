# Hand-off Log — Farmer Ben Beginner Tutorial System (Phase 1 Audit + Phase 2 Implementation)

- **Date**: 2026-12-16
- **Project**: Happy Pig Farm (`Place ID: 117448148254928`, `Universe ID: 10780225925`)
- **Studio Status**: Saved to Roblox TeamCreate (`version: 746`), Play mode verified with zero console errors.

---

## 1. Phase 1 Codebase & Item Discovery Summary
- **Item & Potion Config**: `ReplicatedStorage.Shared.Config.ItemRegistry`
  - Basic Feed (`x3`): `I016` (*Rice Bran / รำข้าว*, `+0.5 kg`)
  - Premium Feed (`x2`): `I023` (*Premium Pellets / อาหารเม็ดพรีเมียม*, `+20.0 kg`)
  - Fattening Potion (`x1`, newly added with custom 2D icon): `I033` (*Fattening Potion / น้ำยาบำรุงน้ำหนัก*, `+8 kg & x1.5 weight bonus`, `rbxassetid://85248609164881`)
  - Growth Potion (`x1`): `I004` (*Growth Potion Lv.1 / โพชั่นเร่งโต ระดับ 1*)
  - Rapid Birth Potion (`x1`): `I026` (*Labor Potion Lv.1 / น้ำยาเร่งคลอด ระดับ 1*)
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
   - `ReplicatedStorage.Shared.Config.TutorialConfig` — Real Item IDs, StarterKit, Thai/English step dialogues (`0..6`), graduation rewards (`500` coins).
   - `ServerScriptService.Services.TutorialManager` — Server-authoritative state machine, `Remotes.TutorialAction` (`RemoteFunction`), `Remotes.TutorialState` (`RemoteEvent`), opposite-gender starter partner spawning (`PigService.CreateOwnedPig(..., partnerGender)`), rejoin consumable recovery, Step 3 guaranteed Adult promotion, Step 5 offspring processing completion & `500` coin grant, and Skip handler.
   - `StarterPlayer.StarterPlayerScripts.Controllers.TutorialClient` — `FarmerBenTutorial` HUD banner, `[ข้ามไกด์ / Skip]` confirmation modal, 3D `Beam` + `BillboardGui` guidance (including offspring-to-factory beam in Step 5), and `TutorialHighlightItems` attribute driving golden slot highlights in `GameHUD`.
2. **Custom Icon Asset (`GEMINI.md` Rule #4)**:
   - `assets/ui/icons/icon_fattening_potion.png` → uploaded as `rbxassetid://85248609164881`, wired into `ItemRegistry.I033`.
3. **Gameplay System Hooks**:
   - `ServerScriptService.Main` & `StarterPlayer.StarterPlayerScripts.Main` & `NPCInteractionController`
   - `ServerScriptService.Data.PigDataStore` & `ServerScriptService.Services.EconomyService` (lock persistence + `Store.Remove` & `Economy.CanSellOrDiscardItem` guards)
   - `ServerScriptService.Services.PigService` (`StorePig`, `Sell`, `LoadOwnedPigs`, `Breeding.Begin`, `advanceBreeding` birth hook)
   - `ServerScriptService.Pigs.FeedingManager` (`serve` -> `TutorialManager.OnPigFed`)
   - `ServerScriptService.Services.FarmUpgradeAndFactoryService` (`FatteningPotion` action, `GrowthPotion` / `LaborPotion` hooks, Factory `List`/`Process` lock guard + `IsTutorialOffspring` baby-processing bypass)
   - `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`I033` Bag picker + `TutorialHighlightItems` golden slot stroke)
   - `ReplicatedStorage.Shared.Config.Localization` (`FatteningPotionUsed`, `TutorialLocked`)
