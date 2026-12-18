# Handoff: Remove Pig Rename Cooldown (2026-12-19)

## Status
- **Roblox Place**: `Raise a Piggy! [BETA]` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Studio Save**: Saved to Roblox TeamCreate
- **Branch**: `DrNeet-DEV`

## Changes
- **`ReplicatedStorage.Shared.Config.PigInformationConfig`**: Set `RenameCooldown = 0` (was `60`).
- **`ServerScriptService.Services.PigService`**: Removed the `lastRename[player]` cooldown check in `inspect(..., "Rename", ...)` while keeping `editPending[player]` in-flight guard so players can rename pigs immediately without waiting.
