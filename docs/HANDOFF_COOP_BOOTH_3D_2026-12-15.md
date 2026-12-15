# Hand-off: Co-op Breeding Showcase Booth 3D Model & Farm Deployment (2026-12-15)

## Roblox Studio Status
- **Place:** `[BETA TEST] Raise a Piggy!` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Published 3D Model Asset ID:** `rbxassetid://114655735654286` (`Approved` / `Active`)
- **Studio Template Path:** `ServerStorage.AssetTemplates.CoopBreedingBoothTemplate`
- **Deployed Across:** `Workspace.World.FarmPlots.Farm 1` through `Farm 6` (`CoopBooth`)
- **TeamCreate Saved Version:** **681**

## Deliverables
- **Blender Source:** `D:\ModelPigHappyPigFarm\CoopBreedingBooth.blend` (collection `CoopBreedingBooth`)
- **3D Exports:** `D:\ModelPigHappyPigFarm\CoopBreedingBooth.fbx`, `D:\ModelPigHappyPigFarm\CoopBreedingBooth.glb`
- **Studio Preview Render:** `D:\ModelPigHappyPigFarm\happy-pig-farm\assets\farm\CoopBreedingBooth_preview.png`

## Modular Parts & Roblox Wiring
- **Deck, Trim & Step:** `Booth_Deck`, `Booth_TrimWhite`, `Booth_Step` (grounded at `Z = 0` in Blender / `Y = 10.67` on all 6 farms).
- **Center Stage:** `Stage_WoodBase`, `Stage_RarityRug` + `Stage_RarityRug2` (crimson outer ring + cream dashed stitches + cream center), `Pig_SpawnAnchor` / `PigSpot` (`Y = 12.21`), plus `GlowRing` neon halo.
- **Structure & Details:** `Booth_Posts`, `Booth_BackWall` + white cap rail, `Booth_SideRailings`, `Booth_Ribbons` (coral-red bows + draped swags), `Booth_UpperBrackets` (white curved corner arches & gable V-trusses).
- **Roof & Festive Toggle:** `Roof_WoodFrame`, `Roof_Awning` + `Roof_Awning2` (11 pillowed red/cream stripes with semicircular scalloped valances), `Roof_SnowCaps` (separate mesh object for seasonal toggle), `Crest_WoodPlaque` + `Crest_Heart` (separate glossy pastel-pink 3D heart).
- **Hanging Signboard:** `Sign_Frame` (renamed `BoothSign` in cloned booths so `CoopBoothService` tints by `SignTier`) + `Sign_TextSurface` (flat light-wood front panel with `SignGui` `SurfaceGui` facing outward, `signFrontDot = 1.00`).
- **Hanging Side Lanterns:** `Lantern_Frame_L/R` + `Lantern_Glow_L/R` (`Neon` + warm `PointLight`).
- **Ground Accent Props:** `Props_HayBales` + `Props_HayBales2` (twine straps).

## Studio Script Updates
1. **`ServerScriptService.World.BuildCoopBooth`:**
   - Updated `Build.Build(farm)` to clone `ServerStorage.AssetTemplates.CoopBreedingBoothTemplate`, align to `Build.BaseCFrame(farm)`, and wire `Floor` (`PrimaryPart`), `BoothSign`, `Sign_TextSurface.SignGui`, `GlowRing`, `PigSpot`, `PromptPart.ProximityPrompt` (`CoopBoothFarmId`), and `BillboardAnchor.BoothBillboard`.
2. **`ServerScriptService.Services.CoopBoothService`:**
   - Updated `setRing(farmId, logic)` so `Stage_RarityRug` dynamically changes color to the active Pig's Rarity when open and reverts to crimson `(200, 75, 75)` when closed.

## QA & Verification
- **Blender QA:** Smooth shading, recalculated outward normals, applied transforms, clean UVs, front/right/top/3/4 visual checks passed, preview rendered (`CoopBreedingBooth_preview.png`).
- **Playtest QA:** Verified all 6 farms (`Farm 1`–`Farm 6`): `deckY = 10.67`, `spotY = 12.21`, `gateDot = 1.00`, `stepFrontDot = 1.00`, `signFrontDot = 1.00`, `signGui = true`, `rug = true`, `prompt = 1..6`, and **0 Lua errors**.

---

## Follow-up: SmoothPlastic Bright Materials & Stud-Only (พ่อพันธุ์อย่างเดียว)
- **TeamCreate Saved Version:** **682** (`placeId: 117448148254928`)
- **Material Fix (`CoopBreedingBoothTemplate` + all 6 farms rebuilt):**
  - Switched `Roof_Awning`, `Roof_Awning2`, `Stage_RarityRug`, `Stage_RarityRug2`, `Booth_Ribbons`, `Roof_SnowCaps`, and `Props_HayBales` from `Enum.Material.Fabric` / `Snow` (which darkened/muddied colors in Roblox) to `Enum.Material.SmoothPlastic` with bright coral-red (`216, 82, 82`), warm cream (`252, 245, 230`), and warm wood (`Enum.Material.Wood`) matching the Blender preview render.
- **Stud-Only (พ่อพันธุ์อย่างเดียว):**
  - `ServerScriptService.World.BuildCoopBooth` & all 6 farms' `SignGui`: Changed signboard text to `"ซุ้มยืมพ่อพันธุ์"`.
  - `ServerScriptService.Services.CoopBoothService`: `hostPigReason` now requires `data.Gender == "Male"` (returns `"StudMaleOnly"` for non-male pigs).
  - `StarterPlayer.StarterPlayerScripts.UI.CoopBoothUI`: Updated titles to `"ซุ้มยืมพ่อพันธุ์"` / `"ซุ้มของฉัน • ยืมพ่อพันธุ์"` and added `StudMaleOnly` message (`"ซุ้มนี้ตั้งได้เฉพาะหมูตัวผู้ (พ่อพันธุ์) เท่านั้น"`).
- **Playtest Verification:** `GetBoothInfo(1)` returned `MalePigs = 3`, `FemaleReasons = {"StudMaleOnly": 1}`, `Awning = SmoothPlastic`, `SignText = "ซุ้มยืมพ่อพันธุ์"`, 0 Lua errors.

---

## Follow-up: Pig Portraits & Male-Only Filter in `CoopBoothUI`
- **TeamCreate Saved Version:** **683** (`placeId: 117448148254928`)
- **Changes Made (`StarterPlayer.StarterPlayerScripts.UI.CoopBoothUI`):**
  - Updated `pigListRow()` to mount a `48×48` 3D `PigPortrait3D` (`ViewportFrame` from `CollectionService` tagged pigs / `Shared.PigPreviews`) with a rarity-tinted border on every pig row (Host & Guest).
  - Updated `renderHost()` to filter `info.Pigs` to `row.Gender == "Male"` only (with an empty-state message `"ยังไม่มีหมูตัวผู้ในฟาร์ม"` if none are owned).
- **Playtest Verification:** Opened `CoopBoothUI` via `ProximityPrompt` — confirmed `Rows = 3` (all Male pigs, Female pigs excluded), `Portraits(VP) = 3`, clean layout, and **0 Lua errors**.


---

## Follow-up: Remove Floating `BoothBillboard` Above Co-op Breeding Booth (2026-12-15)
- **Studio Save Version**: `690` (`TeamCreate` — Saved to Roblox).
- **Changes**:
  1. `ServerScriptService.World.BuildCoopBooth` — Removed creation of `BillboardAnchor` and `BoothBillboard` (`BillboardGui`) in both the 3D booth branch and legacy fallback branch.
  2. `ServerScriptService.Services.CoopBoothService` — Updated `refreshBillboard(farmId)` to destroy any `BoothBillboard` if present instead of enabling/populating it, while keeping `ProximityPrompt` and `BoothSign` color updates intact.
  3. `Workspace.World.FarmPlots.Farm 1..6.CoopBooth` — Removed all `6` existing `BillboardAnchor` / `BoothBillboard` instances.
- **Playtest Verification**: Verified `BoothBillboard/BillboardAnchor count = 0` across all `6` farm booths in Playtest with `0` Lua errors.
