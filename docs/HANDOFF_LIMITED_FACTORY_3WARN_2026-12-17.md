# Hand-off Log — Limited Pig Factory Processing & 3-Step Warning (2026-12-17)

## 1. Roblox Studio Status
- **Place ID:** `117448148254928`
- **Universe ID:** `10780225925`
- **Saved Version:** `version: 786` (TeamCreate, saved after final edit)
- **Playtest Status:** Passed (`Game Started` -> `Game Stopped`, zero script errors in `get_console_output`)

## 2. Summary of Changes

### A. Allow `Limited` Pigs in Processing Factory (`ServerScriptService.Services.FarmUpgradeAndFactoryService`)
- Removed the `breed.Rarity == "Limited"` skip filter in the `"List"` action so adult `Limited` pigs appear in the Factory UI list.
- Removed the `LimitedNotAllowed` rejection in the `"Process"` action so `Limited` pigs can be queued and processed normally.

### B. Highest Factory Payout for `Limited` Rarity (`ReplicatedStorage.Shared.Config.PigEconomyConfig`)
- Added `LM001 = 80000`, `LM002 = 80000`, `LM003 = 85000` to `PigPrices` (strictly higher than `SC001 = 50000`, `SC002 = 55000`).
- Updated `FactoryRarityMultipliers.Limited` from `5.00` to `6.50` (strictly higher than `Secret = 5.50`).

### C. 3-Step Confirmation Warning Modal (`StarterPlayer.StarterPlayerScripts.UI.GameHUD`)
- Added `confirmLimitedFactoryProcess(limitedEntries, isEn, onConfirm)` overlay modal (`LimitedFactoryConfirmOverlay`).
- Whenever a player clicks either **Single Process** (`pBtn`) or **Batch Process** (`batchBtn`) with at least one `Limited` pig selected, the UI pops up **3 sequential confirmation warnings** (`1/3`, `2/3`, `3/3`) displaying the Limited pig name(s) and coin payout before invoking `FarmFactory:InvokeServer("Process", ...)`.
- Clicking **Cancel** on any step aborts without sending the pig(s) to the factory.

## 3. QA / Verification Results (Play Mode)
Verified `PigStats.GetFactoryPayout(..., 1)` on Server in Play mode:
- `SC001`: `payout = 360,937`, `rarMult = 5.50`
- `SC002`: `payout = 397,031`, `rarMult = 5.50`
- `LM001`: `payout = 682,500`, `rarMult = 6.50`
- `LM002`: `payout = 682,500`, `rarMult = 6.50`
- `LM003`: `payout = 725,156`, `rarMult = 6.50`

Console output during Play mode: zero script errors.

## 4. Next Steps
- Test the 3-step confirmation popup interactively in Studio Play mode with a `Limited` pig (`LM001`/`LM002`/`LM003`) in the farm pen to verify UI text wrapping on both Desktop and Mobile.
