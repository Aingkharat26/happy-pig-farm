# Hand-off: Pregnancy Speedup (Labor) & Post-Breeding Recovery Potions (2026-12-15)

## Studio & Game Info
- **Place Name**: `[BETA TEST] Raise a Piggy!`
- **Place ID**: `117448148254928`
- **Universe ID**: `10780225925`
- **Studio Version**: Saved to TeamCreate **v693** (updated from `v692` with vibrant v2 `I032` artwork, clearer naming, Gift DevProduct `3746309034`, and automatic Robux Shop + Gift Shop synchronization)
- **Workspace Rule Update**: Added Rule #4 to `D:\ModelPigHappyPigFarm\GEMINI.md` requiring newly generated custom 2D icon PNGs (`assetType: "Image"`, never Emotes/Emoji) for every newly added item.

---

## Summary of Changes

### 1. New Potions & Custom Artwork (`I026`–`I032`)
All 7 icons were freshly illustrated (`512×512` transparent RGBA PNG), stored under `happy-pig-farm/assets/ui/icons/`, and uploaded to Roblox Open Cloud (`assetType: "Image"`, creator `1224025393`):

| Item ID | Name (EN / TH) | Effect | Price | DevProduct ID | Icon Asset ID | Local PNG |
|---|---|---|---|---|---|---|
| `I026` | Labor Potion Lv.1 / น้ำยาเร่งคลอด ระดับ 1 | Speeds up pregnant mother's remaining pregnancy by **5 min** (`300s`) | `120` Coins | — | `rbxassetid://106795963120548` | `assets/ui/icons/potion_labor_1.png` |
| `I027` | Labor Potion Lv.2 / น้ำยาเร่งคลอด ระดับ 2 | Speeds up pregnant mother's remaining pregnancy by **10 min** (`600s`) | `220` Coins | — | `rbxassetid://74710619055126` | `assets/ui/icons/potion_labor_2.png` |
| `I028` | Labor Potion Lv.3 / น้ำยาเร่งคลอด ระดับ 3 | Speeds up pregnant mother's remaining pregnancy by **15 min** (`900s`) | `320` Coins | — | `rbxassetid://73859578923071` | `assets/ui/icons/potion_labor_3.png` |
| `I029` | Recovery Potion Lv.1 / น้ำยาบำรุง ระดับ 1 | Cuts post-breeding cooldown by **15 min** (`900s`) — **1x per pig (Lv.1–3)** | `150` Coins | — | `rbxassetid://85111371136790` | `assets/ui/icons/potion_recovery_1.png` |
| `I030` | Recovery Potion Lv.2 / น้ำยาบำรุง ระดับ 2 | Cuts post-breeding cooldown by **30 min** (`1800s`) — **1x per pig (Lv.1–3)** | `280` Coins | — | `rbxassetid://74583143493082` | `assets/ui/icons/potion_recovery_2.png` |
| `I031` | Recovery Potion Lv.3 / น้ำยาบำรุง ระดับ 3 | Cuts post-breeding cooldown by **45 min** (`2700s`) — **1x per pig (Lv.1–3)** | `420` Coins | — | `rbxassetid://72241655853463` | `assets/ui/icons/potion_recovery_3.png` |
| `I032` | Instant Breed Refresh Lv.4 / ยาฟื้นพลังผสมทันที ระดับ 4 | Instantly clears remaining post-breeding cooldown to `0` | **`79 R$`** | `3746303817` (Gift: `3746309034`) | `rbxassetid://85892665523548` | `assets/ui/icons/potion_recovery_4.png` |

---

### 2. Server & Data Layer Changes (Roblox Studio `v692`)
- `ReplicatedStorage.Shared.Config.ItemRegistry`: Added `I026`–`I032` (all categorized as `Category="Medicine"`, `BagGroup="Medicine"`, `Emoji=""`, custom `Icon` strings).
- `ReplicatedStorage.Shared.Types.PigData`: Added `RecoveryPotionUsed: boolean?` to `PigData.Data`.
- `ReplicatedStorage.Shared.Config.Localization`: Added TH/EN keys (`LaborPotionUsed`, `LaborPotionBirthUsed`, `NotPregnant`, `RecoveryPotionUsed`, `RecoveryInstantUsed`, `RecoveryAlreadyUsed`, `NoBreedCooldown`, `LaborPotion`, `RecoveryPotion`).
- `ServerScriptService.Data.PigDataStore`: Preserves `record.RecoveryPotionUsed` across saves/loads.
- `ServerScriptService.Pigs.PigBreedingService`: Publishes `RecoveryPotionUsed = (data.RecoveryPotionUsed == true)` in `Breeding.Publish` attributes.
- `ServerScriptService.Services.PigService`: Added `PigService.AdvancePlayerBreeding(player, farmId, elapsed)` so immediate potion adjustments synchronously advance births and republish breeding attributes.
- `ServerScriptService.Services.FarmUpgradeAndFactoryService`:
  - `PigActionExtra` action `"LaborPotion"`: validates active `Pregnancy` row where `pregRow.MotherId == pigId and pregRow.Remaining > 0` (rejects with `"NotPregnant"` otherwise), subtracts `300`/`600`/`900`s, and calls `PigService.AdvancePlayerBreeding(player, fid, 0)` (triggers immediate birth when `Remaining` reaches `0`).
  - `PigActionExtra` action `"RecoveryPotion"`: validates `BreedingCooldownRemaining > 0` (`"NoBreedCooldown"` otherwise). For Lv.1–3 (`InstantRecovery ~= true`), strictly enforces `pig.RecoveryPotionUsed == true -> "RecoveryAlreadyUsed"` (never stacks or reuses on the same pig), deducts item, sets `RecoveryPotionUsed = true`, and subtracts `900`/`1800`/`2700`s. For Lv.4 (`I032`), clears `BreedingCooldownRemaining = 0` immediately.
- `ServerScriptService.Services.RobuxShopService`: Automatically indexes `I032.DevProductId = 3746303817` from `ItemRegistry` and grants `1x I032` with receipt deduplication.

### 3. Client & UI Changes
- `StarterPlayer.StarterPlayerScripts.UI.PigMarketUI`: Added `I026`–`I031` to `SUPPLY_POTION_IDS` and `ITEM_TAG_META` for Lily's Coin Shop.
- `StarterPlayer.StarterPlayerScripts.UI.GameHUD`:
  - Backpack (`openInventory`): Added `I026`–`I032` to `BAG_SHORT_DESC`, `itemMeta`, `allOrder` (Medicine tab), and inline Quick-Use Pig Picker (filters pregnant mothers for `I026`–`I028`; filters pigs on breeding cooldown for `I029`–`I032`, disabling `I029`–`I031` with `1x Used` badge when `RecoveryPotionUsed == true`).
  - Robux Shop (`Potions` tab): Added `I032` (`79 R$`) alongside `I009`, `I014`, `I015`, and `I003`.
- `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`:
  - Contextualized the 5th action button (`GrowthPotion`) so it switches live between Growth (`เร่งโต`), Labor (`เร่งคลอด` when pregnant), and Recovery (`ยาบำรุง` when on breeding cooldown), plus unified `GrowthPotionDialog` into a 3-mode picker supporting Growth, Labor, and Recovery potions (showing `1x Used` lock for Lv.1–3 and `79 R$` direct purchase option for Lv.4 if unowned).
- `StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI`: Added `I026`–`I032` to the Admin Give Item list.
- **Auto Robux Shop & Auto Gift Shop Sync (`v693`)**:
  - `ReplicatedStorage.Shared.Config.GiftConfig`: Refactored to automatically build gift entries (`GiftConfig.Gifts`, `ByProductId`, `BySourceItemId`, `Ordered`) for every `ItemRegistry` item that has `RobuxPrice > 0`, `GiftDevProductId > 0`, `ForSale ~= false`, and `Giftable ~= false`. Created Gift Developer Product `3746309034` (`"Gift: Recovery Potion Lv.4 (Instant)"`, `79 R$`, `iconImageAssetId: 118301632681675`) and updated self-purchase `3746303817` icon/name via Open Cloud.
  - `StarterPlayer.StarterPlayerScripts.UI.GameHUD`: `RobuxShop` `Potions` tab now dynamically collects all Robux `Medicine` / `Prank` items from `ItemRegistry` sorted by `RobuxOrder`, automatically rendering cards + `[🎁]` Gift buttons for any future Robux potions without manual UI lists.

---

## Playtest QA Verification Results
- **Asset Preload**: All 7 `rbxassetid://...` icon textures preloaded cleanly on client (`preloadOk = true`, `0` ContentId errors).
- **Shop Purchase Flow (`PigMarket`)**: Verified buying `I026`–`I031` with coins from Lily (`true, 1` for all 6 items).
- **Admin & Robux DevProduct**: Verified `AdminPanelAction("GiveItem", userId, "I032", 2)` succeeded and `SlotLayer` in Robux Shop Potions tab rendered `{ "I009", "I014", "I015", "I032", "I003" }`.
- **Labor Potion Flow (`PigActionExtra`)**:
  - Rejected non-pregnant pig & breeding father with `false, "NotPregnant"`.
  - Mother started pregnancy at `1800s` -> `I026` (`1500s`) -> `I027` (`900s`) -> `I028` (`0s`, immediate birth `LaborPotionBirthUsed`, both parents received `3599s` cooldown).
- **Recovery Potion Flow (`PigActionExtra`)**:
  - Mother (`3599s` cooldown): `I029` reduced cooldown to `2699s` and set `RecoveryPotionUsed = true`; subsequent `I030` attempt was rejected (`false, "RecoveryAlreadyUsed"`, `I030` count unchanged); `I032` (`InstantRecovery`) cleared cooldown immediately to `0` (`BreedEligible`).
  - Father (`3599s` cooldown): `I030` reduced cooldown to `1799s`; subsequent `I031` attempt was rejected (`false, "RecoveryAlreadyUsed"`).
- **Console Check**: `0` game runtime Lua errors and `0` image loading errors.
