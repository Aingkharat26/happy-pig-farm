# Hand-off Log — 2026-12-07

- **Roblox Place**: `[BETA TEST] HAPPY PIG FARM` (`Place ID: 117448148254928`, `Universe ID: 10780225925`)
- **Studio Status**: Saved to Roblox Cloud (`TeamCreate Version 371`)

## Changes
1. **Relocated `CraftingTable` (`Farm 1`–`Farm 6`)**:
   - Moved `Workspace.World.FarmPlots["Farm N"].FarmObstacles.ProcessingFactory.CraftingTable` (`N = 1..6`) from the side of `ChristmasPorkFactory` to the front picket fence area (`farm:GetPivot() * CFrame.new(-19.5, 0, -32.3) * CFrame.Angles(0, math.rad(180), 0)`), centered cleanly between `HayBaleStack_FrontRight` and the snowy holly bush in front of `GrassFlowerBorder_02`, facing into the farm yard with `CraftingPrompt` preserved.
   - Verified visually in Studio (`assets/farm/renders/farm1_crafting_table_front.jpg`) with zero overlap and flush ground placement (`Y = 1.1656`).
2. **Removed Clipping `BarrelCrate_BackCenter` (`Farm 1`–`Farm 6`)**:
   - Destroyed `Workspace.World.FarmPlots["Farm N"].Decorations.YardBeautification.StylizedProps.BarrelCrate_BackCenter` (`N = 1..6`) that was clipping into the green rear wing of `ChristmasPorkFactory`.
   - Verified clean clearance (`assets/farm/renders/farm1_barrelcrate_removed.jpg`) and saved Place (`Version 371`).
