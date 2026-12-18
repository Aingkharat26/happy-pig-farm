# Hand-off Log — Beta Test Tag & Launch Reset Enabled (2026-12-18)

## 1. Roblox Studio Status
- **Place ID:** `117448148254928`
- **Universe ID:** `10780225925`
- **Saved Version:** `version: 836` (TeamCreate, saved after final edit)
- **Playtest Status:** Passed (`Game Started` -> `Game Stopped`, zero script errors in `get_console_output`)

## 2. Summary of Changes
- **`ReplicatedStorage.Shared.Config.LaunchResetConfig`**:
  - Enabled `ResetEnabled = true` per owner confirmation. Players now start fresh in `OwnedPigs_v2` while `OwnedPigs_v1` remains preserved read-only.
  - Beta Thank-You Mail rewards: `BetaThankYouCoins = 2000`, `BetaThankYouPigBreedId = "LM001"` (`BetaThankYouPigQty = 1`), `BetaThankYouItems = { I009 = 1, I028 = 1 }`.
- **`ServerScriptService.Services.MailService`**:
  - Updated `ProcessLaunchCompensation` to include `LM001 ×1`, `2000` coins, `I009 ×1`, and `I028 ×1` in the `"ของขวัญเปิดเกมจริง (Beta Thank You!)"` mail.
  - Fixed join race condition in `MailService.Start()`: replaced the blind `task.delay(1.5)` with `initPlayerMail(p)` polling up to 20s for `PigDataStore.Economy(p) ~= nil` (and also running for players already in-game at `Start()`), so `ProcessLaunchCompensation` never silently skips when DataStore load takes >1.5s.
- **`ServerScriptService.Data.PigDataStore`**:
  - Allowed `legacyStore` (`OwnedPigs_v1`) to be initialized when `LaunchResetConfig.ResetEnabled` is true even in Studio (`pcall`-guarded) for end-to-end testing.

## 3. Next Steps
- **Publish to Roblox** (`File -> Publish to Roblox`) so live servers receive `version: 836` (`MailService` race-condition fix), then rejoin to receive the `"ของขวัญเปิดเกมจริง (Beta Thank You!)"` mail automatically.
- When exiting Beta Test later, set `AdminConfig.IS_BETA_TEST = false` so only players who joined during Beta retain the `[ Beta Test ]` tag.
