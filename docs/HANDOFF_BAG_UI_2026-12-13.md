# Hand-off Log — Bag UI Filtering, Concise Descriptions & Food/Care Split (2026-12-13)

## Summary
Updated the Player Backpack / Inventory modal (`openInventory()` in `src/Client/UI/GameHUD.client.lua` and `StarterPlayer.StarterPlayerScripts.UI.GameHUD`):
1. **Hide Unowned Items**:
   - Item grid now filters to only owned items (`qty > 0`, or `I001` when `looseFeed > 0`).
   - `Materials` tab now also filters to only owned materials (`qty > 0`), with an empty-state message when none are owned.
   - Empty category/bag state displays a centered EN/TH message and hides `InspectorCard`.
2. **Concise, Human-Friendly Descriptions**:
   - Added `BAG_SHORT_DESC` in `GameHUD.client.lua` for `I001`–`I013` in both EN and TH.
   - Food items (`I016`–`I025`) display a short weight-gain summary (`Pig food (+X kg per pig)` / `อาหารหมู เพิ่มน้ำหนัก +X กก./ตัว`).
3. **Separated Food & Medicine/Care Categories**:
   - Split the Bag category tabs into 5 tabs: `All` (`ทั้งหมด`), `Food` (`อาหาร`), `Care` (`ยา / ดูแล` / `Medicine`), `Boost` (`บูสต์`), and `Materials` (`วัตถุดิบ`).
   - Moved `I001` and `I016`–`I025` to `cat = "Food"`, keeping `I002`, `I004`, `I007`–`I009` in `cat = "Care"`.

## Feeding Trough UI (`PigCareHUD.client.lua` / `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD`)
4. **Larger, Less Cramped Trough Modal**:
   - Enlarged `FarmCareStation.Trough` from `560×428` to `720×540` (with responsive `UIScale` down to 0.55 on small screens).
   - Expanded `FeedTierGrid` height from `182` to `272` (`92px` tall cards with `12×10` padding and `8px` scrollbar) so 6 food cards fit comfortably at once.
   - Simplified card text to remove redundant `+X kg/ตัว` and `(ร้านลิลี่)` repetition (`มี X ถุง` / `X เหรียญ/ถุง`), and enlarged action buttons to `44px` height.
   - Added auto-selection of the first owned food in `refreshOwned()` when the currently selected food has `0` bags.
   - Verified in Roblox Studio Play mode with zero Lua errors.

## Files & Studio Paths
- Repo: `src/Client/UI/GameHUD.client.lua`, `src/Client/UI/PigCareHUD.client.lua`
- Roblox Studio (`[BETA TEST] Raise a Piggy!`, Place ID `117448148254928`, Universe ID `10780225925`): `StarterPlayer.StarterPlayerScripts.UI.GameHUD`, `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD`

## Verification
- Verified in Roblox Studio Play mode:
  - Bag UI opens cleanly with 5 category tabs (`ทั้งหมด (4)`, `อาหาร (2)`, `ยา / ดูแล (2)`, `บูสต์`, `วัตถุดิบ`).
  - Only owned items appear in the grid; empty categories show the empty-bag message.
  - Item inspector displays concise descriptions.
  - `get_console_output` showed zero Lua errors from `GameHUD`.
