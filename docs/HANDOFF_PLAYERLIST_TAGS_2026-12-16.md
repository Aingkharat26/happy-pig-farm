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
   - **Desktop / PC**: anchored at the **very top-right corner** (`UDim2.new(1, -12, 0, 12)`), toggled cleanly with **`Tab`** (hides completely with no leftover `People` pill when closed, matching default Roblox behavior).
   - **Mobile / Compact Responsive**: placed at the **top-right corner** (`UDim2.new(1, -12, 0, 8)`), starting collapsed as a compact `People (N)` pill (`92×26`) while shifting `RightResourceBars` cleanly below (`y = 42`) so nothing overlaps.
   - Displays `[ Dev ]` (gold `#FFD24C`), `[ Beta Tester ]` (sky blue `#6EE2FF`), or plain DisplayName (no tag post-launch), plus columns `People | Level | Money` (comma-formatted).

4. **Admin Panel (`F2`) Player Tag Customizer (`StarterPlayer.StarterPlayerScripts.UI.AdminConsoleUI` & `ServerScriptService.Services.RewardsAndAdminService`)**:
   - Added a **`TAG`** button in `PLAYER MANAGEMENT` (Players tab) opening a rich `TagModal` customizer (no Admin rights granted to the tagged player).
   - Supports custom tag text (1–20 chars) + 7 quick presets (`VIP`, `Mod`, `Supporter`, `MVP`, `King`, `Beta Tester`, `Dev`).
   - Supports **8 Style Templates**: `Normal`, `BoldUpper` (ตัวพิมพ์ใหญ่), `Rainbow` (สีรุ้ง), `RainbowUpper` (สีรุ้ง + พิมพ์ใหญ่), `Gold`, `Fire`, `Neon`, and `Galaxy`.
   - Supports **10 Color Swatches** + custom **`#RRGGBB` Hex** input with live RichText preview, `APPLY TAG TO PLAYER`, and `CLEAR CUSTOM TAG`.
   - Saved permanently in `PigDataStore` (`CustomTag`, `CustomTagStyle`, `CustomTagColor`).

## Verification
- Playtest verified `IsBetaTester=true`, `leaderstats(Level=9, Money=462009)`, `SetPlayerTag` (`RainbowUpper`, `BoldUpper #FF55AA`, and `Clear` fallback to `[ Dev ]`) updating `CustomPlayerListGui` live with `0` Lua errors.
- Saved to Roblox TeamCreate.
