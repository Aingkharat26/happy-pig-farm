# Hand-off Log — Shop Scroll Preservation & Quantity Input (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `760` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 console errors.

## 2. Summary of Changes
1. **Fixed Shop Scroll Reset After Purchase (`PigMarketUI`)**:
   - `renderShop()` now captures `SuppliesScroll.CanvasPosition.Y` into `savedSuppliesScrollY` before rebuilding children, and `renderSuppliesTab()` restores `CanvasPosition` (immediately and on `task.defer`) so buying an item no longer jumps the list back to the top.
   - `savedSuppliesScrollY` resets to `0` only when opening a closed shop or switching between Food and Potions/Medicine tabs.
2. **Added Custom Quantity Input (`PigMarketUI` & `PigService`)**:
   - Added a `[-]` / `[QtyInput]` / `[+]` stepper row (`1`–`999`) to every Food/Potion card in `renderSuppliesTab()`, persisting per-item typed quantities in `itemQtyMap` across refreshes.
   - Price label (`PriceText`) and `ซื้อ ×N` / `BUY ×N` button dynamically reflect `price * curQty` and player coin affordability, while keeping the quick `×5` button.
   - Updated `PigService` (`BuyItem`) to accept `qty` up to `math.max(Market.MaxPurchase or 20, Market.MaxStack or 999)` (`999`).

## 3. Modified Studio Instances
- `StarterPlayer.StarterPlayerScripts.UI.PigMarketUI` (`LocalScript`)
- `ServerScriptService.Services.PigService` (`ModuleScript`)
