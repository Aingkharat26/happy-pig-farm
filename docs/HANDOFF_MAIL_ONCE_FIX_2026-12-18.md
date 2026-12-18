# Hand-off Log — Fix Duplicate Beta Compensation Mail on Rejoin (2026-12-18)

## 1. Roblox Studio Status
- **Place ID:** `117448148254928`
- **Universe ID:** `10780225925`
- **Saved Version:** `version: 839` (TeamCreate, saved after final edit)
- **Playtest Status:** Passed (`Game Started` -> `Game Stopped`, zero script errors in `get_console_output`)

## 2. Root Cause & Summary of Changes
- **Root Cause:** `PigDataStore.ConsumeLegacyCompensation` stored `LaunchResetConfig.ClaimFlag` (`"BetaLaunchCompensated_v1"`) as a string key inside `session.Economy.History`, which is an **array** (`table.insert` in `EconomyService`). Roblox DataStore drops string keys from mixed array/dictionary tables on JSON serialization, so the flag was never saved and every rejoin re-sent the Beta compensation mails.
- **`ServerScriptService.Data.PigDataStore`**:
  - Moved `LaunchResetConfig.ClaimFlag` storage to `session.Economy[LaunchResetConfig.ClaimFlag] = true` (top-level dictionary key on `Economy`).
  - Added a safeguard checking `session.Economy.Mailbox` for existing `"Official Launch Gift (Beta Thank You!)"` / `"Restored Robux Items from Beta"` entries so players who already received them before `version 839` do not get another duplicate.
- **`ServerScriptService.Services.MailService`**:
  - Added `task.defer(PigDataStore.SavePlayer, player)` at the end of `ProcessLaunchCompensation` so the claim flag and delivered mails are persisted immediately.

## 3. Next Steps
- **Publish to Roblox** (`File -> Publish to Roblox`) so live servers receive `version: 839`.
