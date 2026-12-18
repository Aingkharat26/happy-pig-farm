# Handoff: Secret Pigs (SC001 & SC002) Skill Rates 10% / 5% (2026-12-19)

## Status
- **Roblox Place**: `Raise a Piggy! [BETA]` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Studio Save**: Saved to Roblox TeamCreate
- **Branch**: `DrNeet-DEV`

## Changes
- **`ServerScriptService.Services.FarmUpgradeAndFactoryService`**
  - **SC001 (`DivineThunderstrike`)**:
    - Step 1 (`THUNDER_PROC_CHANCE`): `0.02` (2%) → `0.10` (10%)
    - Step 2 (`THUNDER_CHAIN_CHANCE`): `0.01` (1%) → `0.05` (5%) after Step 1 procs (effective joint chance `0.5%`, 1 in 200 cycles)
  - **SC002 (`FoxFire`)**:
    - Step 1 (`FOXFIRE_PROC_CHANCE`): `0.01` (1%) → `0.10` (10%) hitting 1 target orb
    - Added Step 2 (`FOXFIRE_CHAIN_CHANCE = 0.05`, 5% after Step 1 procs) to expand to 3 target orbs (effective joint chance `0.5%`, 1 in 200 cycles)
- **`ReplicatedStorage.Shared.Config.PigSkillRegistry`**
  - Updated `ChanceText` to `"10% / Chain 5%"` (SC001) and `"10% / 3-Orbs 5%"` (SC002).
- **`src/Shared/Config/Localization.lua` & `ReplicatedStorage.Shared.Config.Localization`**
  - Updated `SC001PassiveTag` and `SC002PassiveTag` descriptions (TH & EN) to reflect `10%` Step 1 and `5%` Step 2.
