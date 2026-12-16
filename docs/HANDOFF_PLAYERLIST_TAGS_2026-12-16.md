# Hand-off: Custom PlayerList with [ Dev ] / [ Beta Tester ] Tags & Level / Money

- **Date:** 2026-12-16
- **Roblox Place:** `[BETA TEST] Raise a Piggy!` (`PlaceId: 117448148254928`, `UniverseId: 10780225925`)
- **Git Branch:** `DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)

## Summary of Changes
1. **Beta Test Persistence (`ServerStorage.Modules.AdminConfig` & `ServerScriptService.Data.PigDataStore`)**:
   - Added `AdminConfig.IS_BETA_TEST = true`. While `true`, every joining player is permanently granted `economy.BetaTester = true` in DataStore (`IsBetaTester` attribute).
   - When the game officially launches, set `AdminConfig.IS_BETA_TEST = false`: existing Beta Testers keep `[ Beta Tester ]` permanently, while new post-launch players receive no tag.
2. **Server `leaderstats` & Role Tag (`ServerScriptService.ChristmasEventServer`)**:
   - Extended `leaderstats` with `Level` (`FarmExpLevel`) and `Money` (`Coins`), live-synced on attribute changes.
   - Replicated `PlayerRoleTag` (`"Dev"` for admins, `"Beta Tester"` for Beta Testers, `""` for post-launch players).
3. **Custom PlayerList UI (`StarterPlayer.StarterPlayerScripts.UI.CustomPlayerList`)**:
   - Disabled default `Enum.CoreGuiType.PlayerList` and replaced it with a sleek top-right semi-transparent `CustomPlayerListGui` (`Tab` key and `×` / `People (N)` pill toggle).
   - Displays `[ Dev ]` (gold `#FFD24C`), `[ Beta Tester ]` (sky blue `#6EE2FF`), or plain DisplayName (no tag post-launch), plus columns `People | Level | Money` (comma-formatted).

## Verification
- Playtest verified `PlayerRoleTag=Dev`, `leaderstats(Level=9, Money=462009)`, and live UI row `[ Dev ] DarkReconCH | Level=9 | Money=462,009` with `0` Lua errors.
- Saved to Roblox TeamCreate.
