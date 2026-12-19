# Fix Secret & Special Pig Scale in Breeding Animation UI · 2026-12-19

Saved in **Raise a Piggy! [BETA]** on 2026-12-19. Place `117448148254928`, universe `10780225925`.

## Root Cause

In `ReplicatedStorage.Shared.Modules.PigBreedingAnimationUI`, `measureCoreExtents` only skipped parts matching `"aura_"` (with underscore) and accidentally skipped `NineTailFoxPig_Mesh` because its name contains `"tail"`:
- **`SC001` (`AstralThunderPig`)**: `SC001_AuraDragon_Body` / `Core_2` (`~7.98` studs) inflated `maxCoreDim` to `8.00`, shrinking the pig to `scale = 0.269`. In addition, its built-in dragon tail makes `Z = 6.16` while its body height is only `3.25`.
- **`SC002` (`NineTailFoxPig`)**: `n:find("tail")` excluded `NineTailFoxPig_Mesh` itself, falling back to `fallbackExtents` (`7.19` including wolves/orbs/shards) and shrinking the pig to `scale = 0.299`.
- **`SP001` / `SP002` / `SP004`**: Non-underscored aura parts (`P021_AuraGold`, `SP002_AuraRibbons`, `SP004_Halo`) also slightly shrunk those pigs.

## Changes

- **Modified**: `ReplicatedStorage.Shared.Modules.PigBreedingAnimationUI`
  - Updated `measureCoreExtents` to:
    - Skip invisible parts (`Transparency >= 0.99`) and aura/companion FX parts (`aura`, `wolf`, `foxorb`, `crystalshard`, `sidecircle`, `runichalo`, `orbithub`, `seal`, `halo`).
    - Always include primary mesh parts containing `_mesh` so `NineTailFoxPig_Mesh` is never excluded by `n:find("tail")`.
  - Updated `preparePig` so elongated single-mesh rigs (`maxCoreDim > coreExtents.Y * 1.45`, e.g. `SC001` with its dragon tail) use `targetDim = 3.10` instead of `2.15`, bringing `SC001`'s height (`~1.64` studs) in line with other tiers while clamping `touchX` to `[0.56, 1.55]`.

## Scale Comparison (Calculated from ServerStorage Templates)

| Breed | Old Scale | New Scale | New Viewport Height |
| --- | ---: | ---: | ---: |
| `C001` (baseline) | `0.540` | `0.540` | `1.65` |
| `L001` (baseline) | `0.540` | `0.540` | `2.04` |
| `SP001` | `0.292` | `0.543` | `1.86` |
| `SP002` | `0.421` | `0.540` | `1.74` |
| `SP003` | `0.508` | `0.508` | `1.64` |
| `SP004` | `0.454` | `0.579` | `1.71` |
| `SC001` (`AstralThunderPig`) | `0.269` | `0.503` | `1.64` |
| `SC002` (`NineTailFoxPig`) | `0.299` | `0.474` | `1.93` |
