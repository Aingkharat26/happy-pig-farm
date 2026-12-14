# Handoff: Pig Template Walk Alignment Fix (2026-12-15)

## 1. Roblox Studio / Place Status
- **Place Name**: `[BETA TEST] Raise a Piggy!`
- **Place ID**: `117448148254928`
- **Universe ID**: `10780225925`
- **Studio Mode**: `Edit` (changes recorded via `ChangeHistoryService`; ready for user to Save / Publish in Roblox Studio)

## 2. Root Cause Summary
Players reported that several pig breeds walked diagonally/crooked instead of straight forward.
Auditing all 42 pig breed templates under `ServerStorage.AssetTemplates.Pigs` along with `PigAI`, `PinkPig`, `PigPlacement`, and `AnimSaves` (`Walk` / `Run` / `Idle` clips) confirmed:
- `PigAI` movement, internal bone skeletons, and all walk/run animations across all 42 breeds are properly aligned to local `-Z` (`0.00°`).
- **5 templates** had their `<Species>_Mesh` `MeshPart.CFrame` and `Motor6D.C0` rotated around Y relative to `RootPart`:
  - **4 Uncommon breeds rotated `+26.23°`** (visibly walking diagonally):
    - `ServerStorage.AssetTemplates.Pigs.Uncommon.U006` (`CloverMeadowPig`)
    - `ServerStorage.AssetTemplates.Pigs.Uncommon.U007` (`ButtercupPig`)
    - `ServerStorage.AssetTemplates.Pigs.Uncommon.U008` (`PebbleGrayPig`)
    - `ServerStorage.AssetTemplates.Pigs.Uncommon.U009` (`CinnamonToastPig`)
  - **1 Legendary breed rotated `-0.57°`** (slight yaw skew):
    - `ServerStorage.AssetTemplates.Pigs.Legendary.L003` (`MagmaDragonPig`)
- **8 Rare & Epic templates** also contained stale external `Motor6D` instances inside `RootPart` whose `Part1` still pointed to another template's `MeshPart` in `ServerStorage`:
  - `Rare/R005` (`PumpkinHarvestPig`), `R006` (`SunflowerFieldPig`), `R007` (`AcornSquirrelPig`), `R008` (`BlueberryMuffinPig`) — stale `CinnamonToastPig_MeshMotor6D` pointing to `Uncommon.U009.CinnamonToastPig_Mesh`
  - `Epic/E005` (`BakerBriochePig`), `E006` (`GardenerBotanistPig`), `E007` (`PostmanParcelPig`), `E008` (`MinerLanternPig`) — stale `PumpkinHarvestPig_MeshMotor6D` pointing to `Rare.R005.PumpkinHarvestPig_Mesh`

## 3. Changes Applied in Roblox Studio
1. **Zeroed Mesh & Motor6D Yaw (`0.00°`) while preserving exact Y height & `GroundOffsetFromMesh` (`0, 0, 0`)**:
   - `ServerStorage.AssetTemplates.Pigs.Uncommon.U006` — `CloverMeadowPig_Mesh` `(0, 26.23°, 0)` → `(0, 0, 0)`, `CloverMeadowPig_MeshMotor6D.C0` = `(0, 1.5004, 0)`
   - `ServerStorage.AssetTemplates.Pigs.Uncommon.U007` — `ButtercupPig_Mesh` `(0, 26.23°, 0)` → `(0, 0, 0)`, `ButtercupPig_MeshMotor6D.C0` = `(0, 1.4250, 0)`
   - `ServerStorage.AssetTemplates.Pigs.Uncommon.U008` — `PebbleGrayPig_Mesh` `(0, 26.23°, 0)` → `(0, 0, 0)`, `PebbleGrayPig_MeshMotor6D.C0` = `(0, 1.4722, 0)`
   - `ServerStorage.AssetTemplates.Pigs.Uncommon.U009` — `CinnamonToastPig_Mesh` `(0, 26.23°, 0)` → `(0, 0, 0)`, `CinnamonToastPig_MeshMotor6D.C0` = `(0, 1.4250, 0)`
   - `ServerStorage.AssetTemplates.Pigs.Legendary.L003` — `MagmaDragonPig_Mesh` `(0, -0.57°, 0)` → `(0, 0, 0)`, `MagmaDragonPig_MeshMotor6D.C0` = `(0, 1.6668, 0)`
2. **Removed 8 stale external `Motor6D`s**:
   - Deleted `CinnamonToastPig_MeshMotor6D` from `Rare/R005`, `R006`, `R007`, `R008`
   - Deleted `PumpkinHarvestPig_MeshMotor6D` from `Epic/E005`, `E006`, `E007`, `E008`

## 4. Verification Results
- Ran automated full-hierarchy audit across all **42 pig breed templates** in `ServerStorage.AssetTemplates.Pigs`:
  - `RootPart` rotation = `(0, 0, 0)` on all 42 breeds
  - `MeshPart` relative rotation to `RootPart` = `(0, 0, 0)` on all 42 breeds
  - All `Motor6D` / `Weld` / `WeldConstraint` joints internal, valid, `0.00°` net rotation, `0.000` mismatch
  - Head-to-Tail bone facing error = `0.00°` and Front-Leg left/right symmetry skew = `0.00°` across all 42 breeds
  - Result: **`PASS: All 42 pig breed templates verified: 0.00 deg yaw error, 0 mismatched/external joints!`**

## 5. Pending Next Steps
- Press **Save / Publish to Roblox** in Roblox Studio (`[BETA TEST] Raise a Piggy!`) so live/beta servers pick up the fixed templates.
