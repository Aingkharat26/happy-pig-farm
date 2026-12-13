# Hand-off Log — Per-Rarity Pig ID Prefix Migration (`C`/`U`/`R`/`E`/`L`/`SC`/`SP`/`LM`)

- **Date**: 2026-12-13
- **Place / Universe**: `[BETA TEST] HAPPY PIG FARM` | `PlaceId = 117448148254928` | `UniverseId = 10780225925`
- **Branch**: `DrNeet-DEV`
- **Status**: ✅ All 30 pig templates renamed, all 38 active Studio scripts updated (`0` leftover standalone `P0xx` references), `PigBreedRegistry.LegacyIdMap` + `ResolveId(id)` added, `PigDataStore` auto-migration wired, Playtest verified (`30/30` `PigPreviews`, `0` game script errors), and saved via `save_place`.

---

## 1. Per-Rarity Prefix Standard (8 Rarity Tiers)

| Rarity Tier | Prefix | Current Range | Next Available ID |
|---|---|---|---|
| Common | `C` | `C001`–`C009` | `C010` |
| Uncommon | `U` | `U001`–`U005` | `U006` |
| Rare | `R` | `R001`–`R004` | `R005` |
| Epic | `E` | `E001`–`E004` | `E005` |
| Legendary | `L` | `L001`–`L004` | `L005` |
| Secret | `SC` | *(none yet)* | `SC001` |
| Special | `SP` | `SP001` | `SP002` |
| Limited | `LM` | `LM001`–`LM003` | `LM004` |

---

## 2. Complete Old → New ID Mapping (`30` Breeds)

| Old ID | New ID | Species | Rarity |
|---|---|---|---|
| `P001` | `C001` | `PinkPig` | Common |
| `P003` | `C002` | `CreamyVanillaPig` | Common |
| `P004` | `C003` | `PeachApricotPig` | Common |
| `P005` | `C004` | `CharcoalBerkshirePig` | Common |
| `P006` | `C005` | `DustyLavenderPig` | Common |
| `P026` | `C006` | `BlueMistPig` | Common |
| `P027` | `C007` | `HoneyCreamPig` | Common |
| `P028` | `C008` | `CocoaSpotPig` | Common |
| `P029` | `C009` | `ApricotStripePig` | Common |
| `P002` | `U001` | `SpottedMochaPig` | Uncommon |
| `P007` | `U002` | `OreoSaddlePig` | Uncommon |
| `P008` | `U003` | `StrawberryMilkPig` | Uncommon |
| `P009` | `U004` | `CalicoTriColorPig` | Uncommon |
| `P010` | `U005` | `MintChocoChipPig` | Uncommon |
| `P011` | `R001` | `MatchaSproutPig` | Rare |
| `P012` | `R002` | `HoneybeePig` | Rare |
| `P013` | `R003` | `SailorBerryPig` | Rare |
| `P014` | `R004` | `SakuraBlossomPig` | Rare |
| `P015` | `E001` | `RoyalCrownPig` | Epic |
| `P016` | `E002` | `StarlightAstroPig` | Epic |
| `P017` | `E003` | `CrystalAmethystPig` | Epic |
| `P018` | `E004` | `NinjaShadowPig` | Epic |
| `P019` | `L001` | `GoldenSunPig` | Legendary |
| `P020` | `L002` | `CelestialAngelPig` | Legendary |
| `P022` | `L003` | `MagmaDragonPig` | Legendary |
| `P024` | `L004` | `RainbowNebulaPig` | Legendary |
| `P021` | `SP001` | `CelestialStarPrincessPig` | Special |
| `P023` | `LM001` | `AeroMechaPig` | Limited |
| `P025` | `LM002` | `SleighPig` | Limited |
| `P030` | `LM003` | `MechaTigerV2` | Limited |

---

## 3. Legacy DataStore Migration Layer

- **`ReplicatedStorage.Shared.Config.PigBreedRegistry`**:
  - Exports `LegacyIdMap` (`P001`–`P030` → new IDs) and `ResolveId(id: string): string`.
- **`ServerScriptService.Data.PigDataStore`**:
  - `migrate()` resolves `record.BreedId` via `BreedRegistry.ResolveId(...)` on load and upgrades `record.BreedId` to the new ID.
  - `Store.Open()` resolves `result.Discoveries` keys and unclaimed `economy.Mailbox` `Rewards.PigBreedId` via `BreedRegistry.ResolveId(...)`.
  - `Store.ConsumeLegacyCompensation()` resolves legacy `rec.BreedId` via `BreedRegistry.ResolveId(...)`.
- **All 38 Active Scripts Updated** across `ReplicatedStorage`, `ServerScriptService`, and `StarterPlayer` (`0` leftover standalone `P0xx` references outside `PigBreedRegistry.LegacyIdMap` and `ServerStorage.Backups.*`).

---

## 4. Playtest Verification

- `PigBreedRegistry.OrderedIds`: `30` breeds.
- `ReplicatedStorage.Shared.PigPreviews`: `30/30` auto-published.
- `PigBreedRegistry.ResolveId(...)`: Verified `P001→C001`, `P002→U001`, `P011→R001`, `P015→E001`, `P019→L001`, `P021→SP001`, `P023→LM001`, `P026→C006`, `P030→LM003`, `C001→C001`.
- `AdminPanelAction("GivePig")`: Verified `C001`, `C006`, `C009`, `SP001` all returned `true`.
- Console: `0` game script errors.
