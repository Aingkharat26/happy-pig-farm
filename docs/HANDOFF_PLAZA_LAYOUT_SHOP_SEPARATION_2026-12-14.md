# Hand-off Log — Plaza Layout, Gift/Bush Cleanup & Pig/Food Shop Separation (2026-12-14)

## 1. Roblox Studio & Place Status
- **Place**: `[BETA TEST] Raise a Piggy!`
- **Place ID**: `117448148254928`
- **Universe ID**: `10780225925`
- **Branch**: `DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)

---

## 2. Summary of Changes

### A. Plaza NPC Reorganization & Shop Separation
Separated the previously combined `Lily` General Merchant into two distinct shops (`Food/Item Shop` and `Pig Shop`) and reorganized all Community Plaza NPCs cleanly across the Plaza stalls:

| NPC | Role / Label | Stall / Landmark | Position `(X, Y, Z)` |
|---|---|---|---|
| `Lily` | Food & Item Shop (`ร้านอาหารและไอเทม`) | `VillageMarket` | `(8.5, 3.5, -4.5)` |
| `PigShop` (`Pippa`) | Pig Shop (`Pippa - ร้านขายหมู`) | `BakeryBooth` | `(-28.8, 3.5, 30.2)` |
| `MayorHogwood` | Mayor / Village Info | `SupplyBooth` | `(-28.8, 3.5, -4.5)` |
| `MrCelebration` | Festival / Event Host | `FestivalBooth` | `(10.0, 3.5, 31.5)` |
| `FarmerBen` | Guide / Tutorial | Near `PlazaSpawn` | `(-18.5, 3.5, 25.5)` |
| `MerryTheElf` | Christmas Event (kept at original spot) | Plaza Christmas Tree | `(1.6, 3.5, 13.03)` |

### B. Gift Boxes & Seasonal Foliage / Bush Cleanup
- **Gift Boxes**: Moved `SeasonOverlay_Christmas.GiftBoxes` (`GiftCluster_1..4`) out of stall fronts and walkways so all shopkeepers have unobstructed access, and mirrored the updated positions to `ServerStorage.SeasonPresets.Christmas.SeasonOverlay_Christmas.GiftBoxes`.
- **Bushes & Borders**:
  - Fixed **6** house-clipping `ChristmasFarmhouse.Bush_L` instances.
  - Fixed **65** fence-clipping `GrassFlowerBorder_*` / `FarmBerryBush_*` instances.
  - Mirrored all seasonal foliage fixes to `ServerStorage.SeasonPresets.Christmas`.
  - Verified **0** remaining fence or house overlaps.

### C. Shop Separation & Warp Scripts
- **Studio Scripts Updated**:
  - `NPCConfig`: Registered `PigShop` (`Pippa - ร้านขายหมู`) and updated `Lily` to Food & Item Shop.
  - `PigService`: Updated shop proximity validation (`ShopDistance`) to check the dedicated `PigShop` NPC for pig purchases and `Lily` for food/item purchases.
  - `NPCInteractionController`: Wired `PigShop` and `Lily` prompts to open `PigMarketUI` in their respective shop modes (`"Pigs"` vs `"Items"`).
  - `PigMarketUI`: Separated Pig Shop and Food/Item Shop views so each NPC opens only its dedicated shop mode.
  - `SocialService`:
    - Added `TeleportFoodShop` (warps directly in front of Lily's Food & Item Shop).
    - Added `TeleportPigShop` (warps directly in front of Pippa's Pig Shop).
    - Updated `PlazaSpawn` to `(-10.4, 3.6, 29.0)` facing the Plaza center.
- **Workspace Repo Updated**:
  - [`src/Client/UI/GameHUD.client.lua`](../src/Client/UI/GameHUD.client.lua): Updated Bag quick-shop warp buttons (`GoLilyShop` at L5183–5190 and Bag empty/buy button at L5546–5550) from `rSocial:InvokeServer("TeleportPlaza")` to `rSocial:InvokeServer("TeleportFoodShop")`.

---

## 3. QA & Verification
- Verified `0` remaining fence/house bush overlaps across farm plots.
- Verified `SeasonOverlay_Christmas` gift boxes and bushes are mirrored in `ServerStorage.SeasonPresets.Christmas` to persist across season switches.
- Verified Bag shop warp buttons in `GameHUD.client.lua` invoke `TeleportFoodShop`.

---

## 4. Pending Next Steps
- Press **Publish to Roblox** (`Alt + P`) in Roblox Studio after final playtest verification of `TeleportFoodShop`, `TeleportPigShop`, `PlazaSpawn`, and both separated shop NPCs (`Lily` and `Pippa`).
