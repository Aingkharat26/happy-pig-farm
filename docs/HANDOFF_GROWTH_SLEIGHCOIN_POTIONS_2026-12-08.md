# Hand-off: Growth Rates, P025 3D Star Coins & Lv.4 Potion Packs (2026-12-08)

## 1. Roblox Studio & Place Status
- **Place Name**: `[BETA TEST] HAPPY PIG FARM`
- **Place ID**: `117448148254928` | **Universe ID**: `10780225925`
- **Creator User ID**: `1224025393`
- **Saved Studio Version**: TeamCreate **Version 441** (`Saved to Roblox`)

---

## 2. Summary of Changes

### A. Base Growth Times by Rarity & 150% Care Speed Cap
- Updated `game.ReplicatedStorage.Shared.Config.PigGrowthConfig`:
  - **Common**: `8 นาที` (`AdultSeconds = 480`, `JuvenileSeconds = 180`)
  - **Uncommon**: `20 นาที` (`AdultSeconds = 1200`, `JuvenileSeconds = 450`)
  - **Rare**: `45 นาที` (`AdultSeconds = 2700`, `JuvenileSeconds = 1020`)
  - **Epic**: `1 ชั่วโมง 30 นาที` (`AdultSeconds = 5400`, `JuvenileSeconds = 2025`)
  - **Legendary**: `3 ชั่วโมง` (`AdultSeconds = 10800`, `JuvenileSeconds = 4050`)
  - **Special**: `6 ชั่วโมง` (`AdultSeconds = 21600`, `JuvenileSeconds = 8100`)
  - **Secret**: `12 ชั่วโมง` (`AdultSeconds = 43200`, `JuvenileSeconds = 16200`)
  - **Limited**: `24 ชั่วโมง` (`AdultSeconds = 86400`, `JuvenileSeconds = 32400`)
  - **`CareBands.ExcellentRate = 1.5`** (เลี้ยงดีๆ โตไวสูงสุด **150%**).
- Updated **My Pigs (`GameHUD.lua`)** and **Pig Inspect (`PigInspectController.lua`)**:
  - Displays remaining time to **Juvenile (วัยรุ่น)** and **Adult (โตเต็มวัย)** adjusted by current care speed rate (`Speed / โตไว %`), plus the **150%** care bonus hint (`เลี้ยงดีๆ โตไวสุด 150%`).

### B. P025 (`SleighPig`) Sky-Flight 3D Star Coin Drops (`500–5,000 Coins`)
- Created 3D Star Coin asset `SM_StarCoin3D` from `icon_13_star_coin.png`:
  - Uploaded via Open Cloud: Model **`rbxassetid://76956218440825`** (`Approved`), Image **`rbxassetid://104764216986961`** (`Approved`).
  - Installed at `game.ReplicatedStorage.Shared.Assets.SM_StarCoin3D` (scaled to `2.20 × 0.33 × 2.20` studs, golden finish `RGB(255, 206, 52)`).
- Added **`game.ServerScriptService.Services.SleighCoinService`** (started in `ServerScriptService.Main`):
  - Monitors `P025` pigs performing `PigAction == "SleighShow"` during sky flight (`t = 1.4s..9.4s`), drops coins every `1.2s` onto raycasted farm ground.
  - Weighted random reward **500–5,000 Coins** (`Common 500–1,500`, `Medium 1,500–3,000`, `Rare 3,000–5,000`), server-validated claim (`EconomyService.AddCoins`) with `25s` lifetime.
- Added **`game.StarterPlayer.StarterPlayerScripts.Controllers.SleighCoinController`** (started in `StarterPlayerScripts.Main`):
  - Spawns upright spinning 3D `SM_StarCoin3D` coins with golden `PointLight` + sparkle `ParticleEmitter`.
  - Supports walk-into auto-collect (`4.75` studs), `ProximityPrompt`, and `ClickDetector`, with floating `"+X Coins!"` / `"★ LUCKY! +X Coins!"` billboard and chime sound.

### C. Potions Lv.1–4 & Lv.4 Robux Shop Packs
- Updated **`game.ReplicatedStorage.Shared.Config.ItemRegistry`**:
  - **Lv.1 (`I004`)**: `+5 นาที` (`GrowthBoostSeconds = 300`).
  - **Lv.2 (`I007`)**: `+20 นาที` (`GrowthBoostSeconds = 1200`).
  - **Lv.3 (`I008`)**: `+1 ชั่วโมง` (`GrowthBoostSeconds = 3600`).
  - **Lv.4 1 ขวด (`I009`)**: `99 R$` (`DevProductId = 3739719274`).
  - **Lv.4 แพ็ค 3 ขวด (`I014`)**: `249 R$` (ปกติ `297 R$`, ลด `48 R$` ~16%, `~83 R$/ขวด`, ป้าย **`🔥 ขายดี`**), `DevProductId = 3741585737`, Icon **`rbxassetid://138173914863963`**.
  - **Lv.4 แพ็ค 5 ขวด (`I015`)**: `389 R$` (ปกติ `495 R$`, ลด `106 R$` ~21%, `~78 R$/ขวด`, ป้าย **`⭐ คุ้มสุด! (เหมือนซื้อ 4 แถม 1)`**), `DevProductId = 3741586043`, Icon **`rbxassetid://134465975929293`**.
- Updated **`FarmUpgradeAndFactoryService.lua`**, **`RobuxShopService.lua`**, **`PigMarketUI.lua`**, and **`GameHUD.lua`**:
  - Added `GrowthBoostSeconds` support for time-based potions (`I004`/`I007`/`I008`), `GrantItemId` + `GrantQuantity` bundle granting for `I014`/`I015`, strikethrough original prices, per-bottle price display, and promotional badges.

---

## 3. Deliverable Assets (Mirrored in `happy-pig-farm`)
- [`assets/ui/shop/T_Potion_Lv4_Pack3.png`](../assets/ui/shop/T_Potion_Lv4_Pack3.png) (`rbxassetid://138173914863963`)
- [`assets/ui/shop/T_Potion_Lv4_Pack5.png`](../assets/ui/shop/T_Potion_Lv4_Pack5.png) (`rbxassetid://134465975929293`)
- [`assets/ui/shop/qa_shop_5pack_2026-12-08.jpg`](../assets/ui/shop/qa_shop_5pack_2026-12-08.jpg)
- [`assets/ui/shop/qa_shop_3pack_1pack_2026-12-08.jpg`](../assets/ui/shop/qa_shop_3pack_1pack_2026-12-08.jpg)
- [`assets/ui/shop/qa_sleigh_starcoin_2026-12-08.jpg`](../assets/ui/shop/qa_sleigh_starcoin_2026-12-08.jpg)

---

## 4. QA / Playtest Verification
- **Studio Playtest #1 & #2**: `0` Client/Server script errors in `get_console_output` (only pre-existing Studio `TexturePack` reference warning).
- **Verified**:
  - `PigGrowthConfig` durations (`480s` Common .. `86400s` Limited) & `ExcellentRate = 1.5`.
  - `P025` `SleighShow` spawned 3D Star Coins (`SleighCoinsClient`); walking onto a coin increased player `Coins` by `+782` (`1,817,086 -> 1,817,868`), upright vertical spin verified in Playtest #2.
  - Shop Robux & Game Pass UI visually verified with 5-Pack (`389 R$`), 3-Pack (`249 R$`), and 1x (`99 R$`) cards, badges, and custom pack icons.

---

## 5. Pending Next Steps (Creator Dashboard)
- Verify in **Roblox Creator Dashboard** that `I009` (`3739719274`) is priced at **99 R$**, `I014` (`3741585737`) at **249 R$**, and `I015` (`3741586043`) at **389 R$**.
