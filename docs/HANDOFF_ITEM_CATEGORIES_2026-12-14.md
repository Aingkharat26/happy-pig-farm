# Hand-off: Item Categories Standardization (2026-12-14)

## Roblox Studio Status
- **Place:** `[BETA TEST] Raise a Piggy!` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Saved Version:** **609**
- **Status:** Verified in Playtest (0 Lua errors), saved to TeamCreate.

## Changes Made
1. **`ReplicatedStorage.Shared.Config.ItemRegistry`**
   - Standardized `Category` and `BagGroup` across all items:
     - **Food (`Category = "Food"`, `BagGroup = "Food"`):** `I001` (Legacy Basic Pig Feed), `I016`–`I025` (all 10 pig foods: Rice Bran through Golden Apple).
     - **Medicine / Potions (`Category = "Medicine"`, `BagGroup = "Medicine"`):**
       - `I002` (Medicine & Antidote)
       - `I004`, `I007`, `I008`, `I009` (Growth Potion Lv.1–4)
       - `I014`, `I015` (Growth Potion Lv.4 3-Pack & 5-Pack)
       - `I010`, `I011`, `I012` (Mutation Gene Lv.1–3)
       - `I013` (Stat Reroll Potion)
     - **Prank (`Category = "Prank"`, `BagGroup = "Prank"`):** `I003` (Prank Poison Vial).
     - **Legacy Boost (`Category = "Boost"`, `BagGroup = "Boost"`):** `I005` (Lucky Breed Charm, `Legacy = true`).

2. **`StarterPlayer.StarterPlayerScripts.UI.GameHUD` (Backpack / กระเป๋าของฉัน)**
   - Updated Bag category tabs to: `ทั้งหมด (All)` | `อาหาร (Food)` | `ยา (Medicine)` | `แกล้งเพื่อน (Prank)` | `วัตถุดิบ (Materials)`.
   - Moved `I002`, `I004`, `I007`, `I008`, `I009`, `I010`, `I011`, `I012`, `I013` into `cat = "Medicine"` with `ยา (...)` / `Medicine (...)` tags, and added `I003` (`แกล้งเพื่อน` / `Prank`) to `allOrder` and its own tab.

3. **`StarterPlayer.StarterPlayerScripts.UI.AdminConsoleUI`**
   - Added `Medicine = 2` to `ITEM_CATEGORY_ORDER` so Admin Console item sorting stays ordered cleanly (`Food`, `Medicine`, `Consumable`, `Boost`, `Bundle`, `Prank`).

## QA / Playtest Verification
- Verified `ItemRegistry` breakdown in Client Playtest: `Food/Food=11`, `Medicine/Medicine=11`, `Prank/Prank=1`, `Boost/Boost=1`.
- Opened `กระเป๋าของฉัน` (`Bag`) in Playtest: confirmed all 5 tabs (`ทั้งหมด (27)`, `อาหาร (5)`, `ยา (14)`, `แกล้งเพื่อน (8)`, `วัตถุดิบ (83)`) display accurate counts with 0 Lua errors.

---

## Follow-up: Complete Removal of `I001` (Basic Pig Feed / อาหารหมูพื้นฐาน)
- **TeamCreate Saved Version:** **610** (`placeId: 117448148254928`)
- **Changes Made:**
  - `ReplicatedStorage.Shared.Config.ItemRegistry`: Removed `I001` completely.
  - `ServerScriptService.Data.PigDataStore`: `economy.Items` automatically drops `I001` on load for all players (`EconomyItems[itemId] == nil`), and reset `economy.LooseFeed = 0` (removed `EconomyItems.I001.Units` dependency).
  - `ServerScriptService.Services.EconomyService`: Guarded `ConsumeFeed` and set `GrantFeed` developer action to return `false, "Removed"`.
  - `ReplicatedStorage.Shared.Config.PigCareConfig`: Removed `LegacyItemIds = {"I001"}` from `RiceBran`.
  - `ReplicatedStorage.Shared.Config.AdventureConfig`: Replaced Stage 1 `DropItemId = "I001"` with `"I016"` (Rice Bran / รำข้าว).
  - `ReplicatedStorage.Shared.Config.RewardsConfig`: Replaced `I001` in `WELCOME` redeem code and 5-minute Playtime reward with `I016` (Rice Bran / รำข้าว).
  - `StarterPlayer.StarterPlayerScripts.UI.GameHUD`, `PigMarketUI`, `RewardsAndAdminUI`: Removed all `I001` references and `LooseFeed` display.
- **Playtest Verification:** Confirmed `ItemRegistry.I001 == nil`, `snap.Items.I001 == nil`, `LooseFeed == 0`, 0 Lua errors.

---

## Follow-up: Auto-Breeding Pool Verification & Rarity Normalization
- **TeamCreate Saved Version:** **621** (`placeId: 117448148254928`)
- **Verified:** `PigBreedRegistry` (`rows`) automatically sets `BreedingEnabled = (rarity ~= "Limited")`, and `ServerScriptService.Pigs.PigBreedingService` automatically populates `TIER_POOLS` from `Registry.OrderedIds` for every non-Limited pig (`39/39` included, `3/3` Limited excluded).
- **Hardening (`PigBreedingService`):** Added `normRarity()` so both `"Legend"` and `"Legendary"` map cleanly into `TIER_POOLS["Legendary"]` whenever new pigs are added to `PigBreedRegistry`.

---

## Follow-up: Event Shop (`CandyCaneShop`) 1-Time Limit for `P025` (`LM002`)
- **TeamCreate Saved Version:** **623** (`placeId: 117448148254928`)
- **Changes Made:**
  - `ServerScriptService.Data.PigDataStore`: Persisted `economy.RedeemedCandyShopItems` (`{ [string]: boolean }`).
  - `ServerScriptService.Services.CandyCaneShopService`: Marked `ITEMS.Pig_P025` with `OneTime = true`; enforces server-side check (`AlreadyRedeemed`) and records `e.RedeemedCandyShopItems["Pig_P025"] = true` after successful `PigService.GrantAdultPig`; includes `RedeemedItems` in `GetState` & `Redeem` responses.
  - `StarterPlayer.StarterPlayerScripts.UI.CandyCaneShopUI`: Displays `✓ แลกรับแล้ว (1/1)` / `✓ Redeemed (1/1)` and disabled gray `แลกแล้ว` / `REDEEMED` button once redeemed, with toast feedback on duplicate attempt.
- **Playtest Verification:**
  - 1st `Redeem("Pig_P025")` succeeded (`GrantedPig`), 2nd `Redeem("Pig_P025")` rejected (`AlreadyRedeemed`), `GetState.RedeemedItems.Pig_P025 == true`.
  - Visually verified disabled `แลกแล้ว` state in `CandyCaneExchangeShopGui` with 0 Lua errors.

---

## Follow-up: Removed `CommunityQuestBoard` ("VILLAGE QUESTS / Community notice board")
- **TeamCreate Saved Version:** **631** (`placeId: 117448148254928`)
- **Changes Made:**
  - `Workspace.World.FarmWorld.HappyPigValley.CommunityPlaza`: Deleted `CommunityQuestBoard` and 2 `NoticeBoardPost` parts (`3` parts removed).
  - `ServerScriptService.Services.NPCService`: Removed `CommunityQuestBoard` and `NoticeBoardPost` generation from `NPCService.Build(plaza)` so it is not recreated.
