# Hand-off: Admin Panel (F2) Moderation — TP TO, BRING (Spectator), KICK, BAN & UNBAN

- **Date:** 2026-12-16
- **Roblox Place:** `[BETA TEST] Raise a Piggy!` (`PlaceId: 117448148254928`, `UniverseId: 10780225925`)
- **Git Branch:** `DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)

## Summary of Changes

1. **Cross-Server `TP TO` & `BRING` + Spectator Mode (`ServerScriptService.Services.PlayerService`, `AdminJoinService`, `RewardsAndAdminService`)**:
   - **`TP TO` (`TpTo`)**:
     - Same server: immediately teleports the Admin's character next to the target player.
     - Cross-server: resolves target `PlaceId`/`JobId` via `TeleportService:GetPlayerPlaceInstanceAsync`, teleports Admin with `TeleportData = { AdminTeleportToUserId }`, and `PlayerService.applyTeleportArrivalWarp` warps Admin right beside the target upon arrival. Uses the existing 2 reserved Admin slots (`AdminSpectator`) when all 6 farm plots are occupied.
   - **`BRING` (`Bring`)**:
     - Same server: immediately warps the target player in front of the Admin.
     - Cross-server: checks `MAX_SERVER_SLOTS = 8`; if all 6 normal farm plots (`NORMAL_PLAYER_CAP = 6`) are occupied and the Admin currently holds a farm plot, `PlayerService.EnterSpectatorMode(player)` cleanly saves & closes the Admin's farm and switches the Admin into Spectator Mode (`AdminSpectator = true`), then publishes via `MessagingService` (`AdminModAction_RaiseAPiggy`) to teleport the target into the Admin's server (`AdminBringToUserId` arrival warp).

2. **`KICK`, `BAN` & `UNBAN` (`ServerScriptService.Services.RewardsAndAdminService`, `AdminJoinService`)**:
   - **`KICK` (`Kick`)**: Supports both same-server `Player:Kick(reason)` and cross-server kick via `MessagingService` (`AdminModAction_RaiseAPiggy`).
   - **`BAN` (`Ban`)**: Uses Roblox official `Players:BanAsync({ ApplyToUniverse = true, ExcludeAltAccounts = false })` with custom `DisplayReason`, `PrivateReason`, and duration (Permanent `-1` or `1h / 24h / 7d / 30d`).
   - **`UNBAN` (`Unban`)**: Uses `Players:UnbanAsync({ ApplyToUniverse = true })` by UserId or Username.

3. **Admin Console UI (`StarterPlayer.StarterPlayerScripts.UI.AdminConsoleUI`)**:
   - Enabled **`TP TO`**, **`BRING`**, **`KICK`**, and **`BAN`** buttons in `PLAYER MANAGEMENT` (supporting both current-server target selection and cross-server Username/UserId typed into the search bar).
   - Added **Kick Modal** (`KickModal`) with reason input and quick reason presets.
   - Added **Ban / Unban Modal** (`BanModal`) with reason input, duration selector (`ถาวร`, `1 ชม.`, `24 ชม.`, `7 วัน`, `30 วัน`), `CONFIRM BAN PLAYER`, and `UNBAN USER` by UserId/Username.

## Verification
- Playtest verified `0` Lua errors in console output and confirmed `TpTo`, `Bring`, `Kick`, `Ban` (empty-reason guard + 24h test ban), and `Unban` all execute cleanly.
- Saved to Roblox TeamCreate.
