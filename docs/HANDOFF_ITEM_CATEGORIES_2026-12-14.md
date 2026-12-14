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
