# Handoff: Restore Factory Weight Multiplier Cap 2.50 (2026-12-19)

## Status
- **Roblox Place**: `Raise a Piggy! [BETA]` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Studio Save**: Saved to Roblox TeamCreate
- **Branch**: `DrNeet-DEV`

## Changes
- **`ReplicatedStorage.Shared.Modules.PigStats`**:
  - Restored `local weightMult = math.clamp(0.75 + (weightRatio - 0.75) * 1.2, 0.75, 2.50)` per owner request so the Factory weight multiplier remains capped at `×2.50`.
