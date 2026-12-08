# Hand-off: My Pigs UI — Rarity Card Styling & Minimal Gender Symbol (2026-12-08)

## Roblox Studio Status
- **Place**: `[BETA TEST] HAPPY PIG FARM` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Edited Script**: `game.StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`openMyPigs` — both **In Farm** and **Pig Storage** tabs)
- **Status**: Applied in Edit mode and visually verified in Play mode (0 script errors).

## Summary of Changes
1. **Rarity-Colored Card Background & Border (`MY_PIGS_RARITY_THEME` + `applyRarityCardStyle`)**:
   - Added vertical gradient card backgrounds and scaled rarity borders (`2.6px`–`3.8px`) for all rarities (`Common`, `Uncommon`, `Rare`, `Epic`, `Legendary`, `Special`, `Secret`, `Limited`) so players can immediately distinguish high-tier vs. low-tier pigs without counting stars.
   - Applied consistently to both **In Farm (`ในฟาร์ม`)** and **Pig Storage (`คลังเก็บหมู`)** cards, plus matching rarity borders (`2.6px`) on the 3D portrait thumbnail (`icoBg`).
   - Adjusted growth bar tracks (`gTrack`) to semi-transparent white (`BackgroundTransparency = 0.35`) for crisp contrast across all rarity background tints.
2. **Minimal Gender Symbol (No Background Box)**:
   - Replaced the solid rounded square `SexBadge` in `addPigCardTitle` with a clean transparent `TextLabel` (`SexSymbol`) showing `♂` in blue (`RGB(36, 134, 236)`) or `♀` in pink (`RGB(234, 68, 146)`) with a subtle white stroke (`1.2px`, `Transparency = 0.25`) for legibility on tinted backgrounds.
   - Tightened title horizontal offset (`titleX = 148`) so the pig name sits neatly beside the symbol.

## QA / Verification
- Started Play mode in Roblox Studio, checked console output (0 Luau errors).
- Opened **น้องหมูของฉัน (My Pigs)** modal and captured screenshot:
  - Verified `AeroPig Mk-II` (Limited, 6★) displays vivid pink border + soft pink gradient card background and matching portrait border.
  - Verified `Pink Pig` (Common, 1★) displays warm neutral stone-gray border + cream-gray gradient background.
  - Verified `♂` (blue) and `♀` (pink) render cleanly without any background box.

## Pending Next Steps
- Save / Publish place in Roblox Studio when ready to push live.

---

## Follow-up: Pig Inspect UI Cleanup & Click-to-Rename
- **Edited Script**: `game.StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`
- **Changes**:
  1. Hid redundant top-right language toggle (`head.Language`) and expanded `head.PigName` / `head.Breed` width.
  2. Removed `DragHint` (`ลากเพื่อหมุนดูรอบตัว 360°`) and hid `portrait.Rotate` (`หมุน`) button; expanded `portrait.Stage` full-width across the bottom of the 3D portrait (360° drag rotation still works directly on the portrait).
  3. Removed the idle hint message (`กดปุ่มดูแลด้านล่าง หรือลากหมูเพื่อหมุนดู 360°`) on non-Status tabs and hid the separate blue `detail.Rename` (`เปลี่ยนชื่อ`) button.
  4. Added click-to-rename (`openRenameDialog`) directly on **both** the header pig name (`head.PigName` via `NameRenameBtn`) and the **ชื่อหมู (Name)** info tile (`ClickToRename`, with hover highlight) when `record.CanRename == true`.
- **QA**: Verified in Play mode (0 Luau errors); fixed initial missing-glyph `✎` character on the Name tile so all text renders cleanly in `GothamBold`.

---

## Follow-up: Genetics Tab Overflow / Clipping Fix
- **Root Cause**: The `Genetics` (`พันธุกรรม`) tab previously stacked 10–11 single-column rows (`26px` + `5px` padding = `305px–336px`) inside a `260px` (`ClipsDescendants = true`) container, slicing row 9 (`สายพันธุ์`) in half and hiding row 10 (`ผสมพันธุ์ได้`).
- **Fix** (`game.StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`):
  - Converted the `Genetics` tab to the same clean **5-row × 2-column** card layout (`5 * 46 + 4 * 5 = 250px <= 256px`) used by the `General` tab, highlighting `Potential` (`ศักยภาพ`) and `Eligible` (`ผสมพันธุ์ได้`) in gold and folding pregnancy percentage inline into `Eligible` when pregnant.
- **QA**: Visually verified in Play mode (`Genetics` tab) — all 10 fields fit cleanly with zero clipping and 0 Luau errors.

---

## Follow-up: Breeding Dialog (`BreedDialog`) Readability Redesign
- **Edited Script**: `game.StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`
- **Changes**:
  1. Expanded `BreedDialog` `UISizeConstraint` max size from `440 × 330` to `660 × 520` so 3–4 partner cards are clearly visible at once without cramping.
  2. Added a golden-amber header banner with `ผสมพันธุ์` on the left and a crisp cream pill for fee/duration/free-slots on the right, plus a color-coded status/prediction banner below (soft rose for blockers, warm cream when ready, soft green with offspring prediction when a partner is chosen).
  3. Restyled `GenePanel` from harsh dark navy to Cozy Valley soft lavender/cream cards matching the rest of the UI.
  4. Redesigned partner rows (`68px` height, auto-sorted with eligible partners first): bare blue `♂` / pink `♀` gender symbol, 2-line left-aligned hierarchy (`Name • Breed (Stars)` + `Power • ★ • Gen • Health`), rarity-colored border/background for eligible mates, clean right-hand status pill (`พร้อมผสม` / `✓ เลือกแล้ว` / reason), and high-contrast green selection styling.
- **QA**: Visually verified in Play mode (`BreedDialog`) — zero Luau errors, crisp hierarchy and Cozy Valley theme consistency.

---

## Follow-up: Larger & Bolder Gender Symbols Across All Screens + Pig Inspect Header
- **Edited Scripts**:
  - `game.StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`addPigCardTitle`)
  - `game.StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController` (`HeadSex` in header + `Sex` in `BreedDialog` partner rows)
- **Changes**:
  1. Upgraded `♂` / `♀` symbols in **My Pigs** (`TextSize = 34`) and **Breeding Dialog** (`TextSize = 32`) to `Enum.Font.GothamBlack` with a same-color contextual `UIStroke` (`1.3px`) so the glyphs render thick, bold, and immediately readable.
  2. Added `HeadSex` (`TextSize = 36`, `GothamBlack`, vivid blue/pink with dark-wood `2.4px` stroke) directly in front of `head.PigName` in the **Pig Inspect** header, automatically shifting `head.PigName` and hiding cleanly for genderless pigs.
- **QA**: Visually verified both **My Pigs** and **Pig Inspect** in Play mode — bold symbols aligned cleanly with zero errors.

---

## Follow-up: Unified Bold Thai Typography & Crisp Button Text Outlines Across All UI Scripts
- **Root Cause**: `Enum.Font.FredokaOne` lacks Thai bold glyphs (falling back to thin regular Thai), and `makeBtn`/`polishSmallBtn` in `GameHUD`, `makeButton` in `PigMarketUI`, and `makeBtn` in `RewardsAndAdminUI` used faint (`0.6px`, `0.48` transparency) or missing contextual text strokes.
- **Edited Scripts**:
  - `game.StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`makeBtn`, `polishSmallBtn`, and all 36 `FredokaOne` -> `GothamBlack`)
  - `game.StarterPlayer.StarterPlayerScripts.UI.PigMarketUI` (`makeButton` contextual `TextOutline` `1.6px` + all 11 `FredokaOne` -> `GothamBlack`)
  - `game.StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI` (`makeBtn` stroke upgraded to `1.6px` opaque + all 10 `FredokaOne` -> `GothamBlack`)
  - `game.StarterPlayer.StarterPlayerScripts.UI.PigCareHUD` (all 12 `FredokaOne` -> `GothamBlack`)
- **QA**: Visually verified **My Pigs** in Play mode — all Thai tabs, buttons, and titles now render crisp and bold with clean dark outlines and 0 Luau errors.

---

## Follow-up: Restrict Factory / Workshop / Farmhouse Prompts to Own Farm Only
- **Root Cause**: `ProximityPromptService.PromptTriggered` in `GameHUD` opened `Factory`, `Crafting`, and `FarmhouseUpgrade` modals without checking whether the prompt's `FarmId` matched `player:GetAttribute("FarmId")`, and other farms' prompts remained `Enabled = true` on the client.
- **Edited Script**: `game.StarterPlayer.StarterPlayerScripts.UI.GameHUD`
- **Changes**:
  - Added `OWN_FARM_ONLY_PROMPTS` (`FactoryPrompt`, `CraftingPrompt`, `FarmhouseUpgradePrompt`, `OpenTroughUI`, `ActivatePigShower`), `getPromptFarmId`, `isOwnFarmPrompt`, and automatic client-side visibility sync (`syncAllOwnFarmPrompts` + `workspace.DescendantAdded` + `FarmId` attribute listener + `Enabled` property guard against server cooldown re-enable) so other players' farm prompts are hidden (`Enabled = false`) on the client.
  - Added ownership guard + warning toast inside `PromptTriggered` for factory/crafting/farmhouse prompts and guarded `ActivatePigShower` animation trigger.
- **QA**: Verified live in Play mode (`LocalPlayer FarmId = 1`) — `Farm 1` (`ActivatePigShower`, `CraftingPrompt`, `FactoryPrompt`, `OpenTroughUI`) are all `Enabled=true`, while `Farm 2..6` are all `Enabled=false` (0 Luau errors).
