# Handoff: Bug Log Fixes — CoopBooth Male Status & PigInfo Nav (2026-12-19)

## Status
- **Roblox Place**: `Raise a Piggy! [BETA]` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Studio Save**: Saved to Roblox TeamCreate
- **Branch**: `DrNeet-DEV`

## Changes
1. **Co-op Breeding Booth — Male Pig Status (`src/Client/UI/CoopBoothUI.client.lua` & `StarterPlayerScripts.UI.CoopBoothUI`)**
   - Fixed `pigRow` sub-label in `CoopBoothUI` so when `row.Reason == "BreedReserved"` and `row.Gender == "Male"`, it displays `"เพิ่งผสมพันธุ์ (รอคู่คลอด)"` (TH) / `"Recently bred (mate pregnant)"` (EN) (with remaining cooldown if > 0) instead of `"หมูกำลังตั้งท้อง/รอคลอด"`.
2. **PigInformation `<` / `>` Navigation Polish (`StarterPlayerScripts.Controllers.PigInspectController`)**
   - Excluded pigs with `State == "Expedition"` from `getFarmPigs()` so `<` / `>` only cycles through inspectable farm pigs.
   - Updated `stepPig(delta)` to skip past any un-inspectable pig if `open()` returns `false`.
   - Skipped the `0.90 -> 1.0` shrink-and-bounce `headingTween` when switching pigs while `PigInformation` is already open (`wasOpen = screen.Enabled and forceSwitch`), eliminating scale bounce/glitching during rapid `<` / `>` clicks.

## QA / Verification
- Verified in Roblox Studio Playtest (`Client` view): clicking `NextPigBtn` (`>`) cycles cleanly through farm pigs without scale jitter or console errors.
