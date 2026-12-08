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
