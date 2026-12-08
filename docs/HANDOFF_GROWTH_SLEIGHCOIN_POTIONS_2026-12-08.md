# Hand-off: Growth Rates, P025 Farm-Bound Star Coins & Shop UI Redesign (2026-12-08)

## 1. Roblox Studio & Place Status
- **Place Name**: `[BETA TEST] HAPPY PIG FARM`
- **Place ID**: `117448148254928` | **Universe ID**: `10780225925`
- **Creator User ID**: `1224025393`
- **Saved Studio Version**: TeamCreate **Version 449** (`Saved to Roblox`)

---

## 2. Summary of Changes

### A. Base Growth Times by Rarity & 150% Care Speed Cap
- **`PigGrowthConfig`**: Common `8m` (`480s`), Uncommon `20m` (`1200s`), Rare `45m` (`2700s`), Epic `1h 30m` (`5400s`), Legendary `3h` (`10800s`), Special `6h` (`21600s`), Secret `12h` (`43200s`), Limited `24h` (`86400s`); `CareBands.ExcellentRate = 1.5` (150% max care growth).
- **UI**: Updated `GameHUD` (`MyPigs`) and `PigInspectController` to show Juvenile & Adult remaining times and clarify when VIP ×1.5 stacks (`โตไว 225% (ดูแลดีสูงสุด 150% × VIP 1.5x)` vs `เลี้ยงดีๆ โตไวสุด 150% • VIP ×1.5`).

### B. P025 (`SleighPig`) Farm-Bound Flight & Walk-Over 3D Star Coins (`100–500 Coins`)
- **`ImportedPigSkin.lua` & `SleighCoinService.lua`**:
  - Clamped `SleighShow` sky flight (`targetX`, `targetZ`) and dropped coin `startPos` / `landPos` strictly inside the owner's `FarmPlots` safe bounds (`[center ± (halfSize - 10)]`) so neither the sleigh nor dropped coins leave the fence.
  - Changed coin reward range to **100–500 Coins** (`Common` 65%: `100–220`, `Medium` 25%: `221–360`, `Rare` 10%: `361–500`).
  - Enforced **owner-only visibility & collection**: `Spawn`, `Sync`, `Collected`, and `Expire` fire only to `Players:GetPlayerByUserId(ownerId)` when `ownerId ~= 0`, and `handleClaim` + client `spawnVisualCoin` reject non-owners.
- **`SleighCoinController.lua`**:
  - Removed `ProximityPrompt` (`[E]`) and `ClickDetector` — players collect coins automatically by walking over them (`PICKUP_RADIUS = 5.75` studs).

### C. Robux Shop Redesign (`GameHUD.lua`)
- Rebuilt into a cozy wooden-farm frame (`ROBUX SHOP` / `ร้านค้า ROBUX`) with cream inner panel, red `×` close button, and two tabs (**`GAME PASSES` / `เกมพาส`** and **`POTIONS` / `โพชั่น`**).
- Shows only currently active products:
  - **Game Pass**: `VIP Farm Pass` golden highlight card (`VIP` pill) using the user-supplied VIP ticket icon (`rbxassetid://119966086694245`).
  - **Potions**: 3-column grid featuring `I009` Lv.4 1x (`99 R$`, `rbxassetid://85051331527795`), `I014` Lv.4 3-Pack (`249 R$` vs `297 R$`, `🔥 ขายดี`, `rbxassetid://81351868588986`), `I015` Lv.4 5-Pack (`389 R$` vs `495 R$`, `⭐ คุ้มสุด! (เหมือนซื้อ 4 แถม 1)`, `rbxassetid://132935852543104`), and `I003` (`5 R$`).
  - Wrapped Robux Shop modal construction inside a scoped `do ... end` block and attached to `screen` so `GameHUD` stays cleanly within Luau's 200-local limit.

### D. NPC Farm Shop Redesign (`PigMarketUI.lua`)
- Rebuilt into a cozy wooden-farm frame (`FARM SHOP` / `ร้านค้าฟาร์ม`) with top-left coin pill, red `×` close button, and **`PIGS` (`น้องหมู`)** / **`ITEMS` (`ไอเทม`)** tabs.
- **`PIGS` tab 2-column layout**:
  - **Left (~38%)**: Featured **Common Pig** card (`COMMON` pill, `🕒 8 นาที` / `🕒 8m`, golden `200 Coin` button with Coin icon after price).
  - **Right (~62%)**: **`BREED TO UNLOCK!`** (`ผสมพันธุ์เพื่อปลดล็อก!`) card with custom 2-pigs + heart → mystery `?` pig diagram (`rbxassetid://103736501608348`) and 3x2 colored rarity pills (`UNCOMMON`, `RARE`, `EPIC`, `LEGEND`, `SPECIAL`, `SECRET`).
- **`ITEMS` tab**: Removed Robux-only Lv.4 potions (`I009`, `I014`, `I015`) from NPC Shop so NPC Shop sells only Coin items (`I001`, `I002`, `I004`, `I007`, `I008`, `I010`, `I011`, `I012`).

---

## 3. Deliverable Assets (Mirrored in `happy-pig-farm`)
- [`assets/ui/shop/T_RobuxShop_VIPPass.png`](../assets/ui/shop/T_RobuxShop_VIPPass.png) (`rbxassetid://119966086694245`)
- [`assets/ui/shop/T_Potion_Lv4_Single.png`](../assets/ui/shop/T_Potion_Lv4_Single.png) (`rbxassetid://85051331527795`)
- [`assets/ui/shop/T_Potion_Lv4_Pack3.png`](../assets/ui/shop/T_Potion_Lv4_Pack3.png) (`rbxassetid://81351868588986`)
- [`assets/ui/shop/T_Potion_Lv4_Pack5.png`](../assets/ui/shop/T_Potion_Lv4_Pack5.png) (`rbxassetid://132935852543104`)
- [`assets/ui/shop/T_BreedToUnlock_Diagram.png`](../assets/ui/shop/T_BreedToUnlock_Diagram.png) (`rbxassetid://103736501608348`)
- QA Captures:
  - [`assets/ui/shop/qa_farm_shop_pigs_2026-12-08.jpg`](../assets/ui/shop/qa_farm_shop_pigs_2026-12-08.jpg)
  - [`assets/ui/shop/qa_robux_shop_vip_2026-12-08.jpg`](../assets/ui/shop/qa_robux_shop_vip_2026-12-08.jpg)
  - [`assets/ui/shop/qa_robux_shop_potions_2026-12-08.jpg`](../assets/ui/shop/qa_robux_shop_potions_2026-12-08.jpg)

---

## 4. QA / Playtest Verification
- **Studio Playtest**: `0` Client/Server script errors in `get_console_output`.
- **P025 Coins**: Verified `7` coins spawned strictly inside `Farm 1` bounds, `0` `ProximityPrompt`s, `0` `ClickDetector`s, owner-only `OwnerUserId = 1224025393`, and walk-over collection added Coins (`1,794,601 -> 1,795,831` across collected coins).
- **Shop UIs**: Verified both `ร้านค้า ROBUX` (`เกมพาส` VIP + `โพชั่น` 3-col grid) and `ร้านค้าฟาร์ม` (`น้องหมู` 2-col Common + Breed-to-Unlock + `200 Coin`, `ไอเทม` Coin-only) visually via `screen_capture`.
