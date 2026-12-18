# Handoff: Uncap Factory Weight Multiplier (2026-12-19)

## Status
- **Roblox Place**: `Raise a Piggy! [BETA]` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Studio Save**: Saved to Roblox TeamCreate
- **Branch**: `DrNeet-DEV`

## Problem
In `ReplicatedStorage.Shared.Modules.PigStats.GetFactoryPayout`, `weightMult` was clamped to a maximum of `2.50` (`math.clamp(0.75 + (weightRatio - 0.75) * 1.2, 0.75, 2.50)`), so increasing a pig's weight past ~2.2× target weight (e.g. `404.3 kg` vs `614.9 kg`) produced the exact same payout.

## Changes
- **`ReplicatedStorage.Shared.Modules.PigStats`**:
  - Replaced `math.clamp(..., 0.75, 2.50)` with `math.max(0.75, 0.75 + (weightRatio - 0.75) * 1.2)` so heavier pigs continue to scale their Factory payout proportionally without hitting a `×2.50` ceiling.
