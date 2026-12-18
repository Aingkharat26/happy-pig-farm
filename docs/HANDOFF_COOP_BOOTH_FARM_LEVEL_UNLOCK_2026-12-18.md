# Handoff: Coop Booth Unlock FarmExpLevel Fix (2026-12-18)

## Status
- **Roblox Place**: `Raise a Piggy! [BETA]` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Studio Save**: Saved to Roblox TeamCreate
- **Branch**: `DrNeet-DEV`

## Problem
In `CoopBoothService.lua`, `isUnlocked(player)` only checked `player:GetAttribute("FarmLevel")` (the pen upgrade tier 1–5) instead of `player:GetAttribute("FarmExpLevel")` (the player's Farm Level shown in the HUD and leaderboard). Players at Farm Level 5 whose pen upgrade tier was still Lv.2 remained locked out of the Coop Booth (`Lv.2/3`).

## Changes
- **Files**:
  - `src/Server/Services/CoopBoothService.lua` (synced to `game.ServerScriptService.Services.CoopBoothService`)
- **Details**:
  - Updated `isUnlocked(player)` to compute `level = math.max(expLevel, upgradeLevel)` using both `FarmExpLevel` and `FarmLevel`, so reaching Farm Level 3+ (or pen upgrade Lv.3+) unlocks the Coop Booth for both hosting and borrowing.

## QA / Verification
- Verified logic in `CoopBoothService.lua` (`isUnlocked` is the single source of truth used for `GetMyBooth` `Unlocked`/`FarmLevel` and server-side host/guest unlock checks).
