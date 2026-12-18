# Hand-off Log — Beta Test Tag & Beta Thank-You Launch Rewards (2026-12-18)

## 1. Roblox Studio Status
- **Place ID:** `117448148254928`
- **Universe ID:** `10780225925`
- **Saved Version:** `version: 834` (TeamCreate, saved after final edit)
- **Playtest Status:** Passed (`Game Started` -> `Game Stopped`, zero script errors in `get_console_output`)

## 2. Summary of Changes
- **Beta Test Tag Status (`ServerStorage.Modules.AdminConfig` / `PigDataStore` / `ChristmasEventServer` / `CustomPlayerList` / `ChatStyler`)**:
  - Verified `AdminConfig.IS_BETA_TEST = true` is active; all players joining during Beta Test receive `economy.BetaTester = true` in DataStore (`OwnedPigs_v1`) and display the `[ Beta Test ]` tag in-game.
- **Launch Reset Safety (`ReplicatedStorage.Shared.Config.LaunchResetConfig`)**:
  - Kept `ResetEnabled = false` as requested (will only be enabled after backup & explicit confirmation).
  - Updated Beta Thank-You rewards:
    - `BetaThankYouCoins = 2000` (increased from `1000`)
    - `BetaThankYouPigBreedId = "LM001"`, `BetaThankYouPigQty = 1` (`AeroPig Mk-II` ×1)
    - `BetaThankYouItems`: `I009 = 1` (`Growth Potion Lv.4 (Instant)`) and `I028 = 1` (`Labor Potion Lv.3`)
- **Mailbox Delivery (`ServerScriptService.Services.MailService`)**:
  - Updated `MailService.ProcessLaunchCompensation` to include `BetaThankYouPigBreedId` (`LM001` ×1) alongside `BetaThankYouCoins` (`2000`) and `BetaThankYouItems` (`I009 ×1`, `I028 ×1`) in the `"ของขวัญเปิดเกมจริง (Beta Thank You!)"` mail.

## 3. Next Steps
- Keep `LaunchResetConfig.ResetEnabled = false` during Beta Test.
- On official launch (after DataStore backup & confirmation), set `LaunchResetConfig.ResetEnabled = true` and `AdminConfig.IS_BETA_TEST = false` to migrate players to `OwnedPigs_v2` and deliver the Beta Thank-You mail automatically.
