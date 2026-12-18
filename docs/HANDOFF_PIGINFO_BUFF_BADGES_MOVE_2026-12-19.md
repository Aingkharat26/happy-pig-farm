# Handoff: Move Buff Badges to PigInfo Message Line & Fix Raw Localization Keys (2026-12-19)

## Status
- **Roblox Place**: `Raise a Piggy! [BETA]` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Studio Save**: Saved to Roblox TeamCreate (or pending if Playtest active)
- **Branch**: `DrNeet-DEV`

## Changes
- **`StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`**
  - Removed inline `• ⚡+55% 🔥+44%` tags from the `Rarity` card on the General tab so it cleanly displays `Common` / the breed rarity only.
  - Fixed `detail.Message` (above the action buttons) where `tr("GoldenStruckBadge")`, `tr("FoxFireBadge")`, `tr("SC001PassiveTag")`, and `tr("SC002PassiveTag")` returned raw keys because they lived in `Localization` rather than `PigInformationText`. Now formats them cleanly in TH/EN:
    - `⚡ ต้องอัสนีทอง (+55%)` / `⚡ Golden-Struck (+55%)`
    - `🌩️ Chain Strike ×N` (when `ChainStrikeCount > 0`)
    - `🔥 Fox-Fire (+XX%) (+30% เหรียญ/ผลผลิต)`
    - Updated `SC001`/`SC002` passive descriptions to match `10% / 5%` rates.
  - Removed redundant `★ โตเต็มวัยแล้ว` (`"★ " .. tr("Mature")`) from `progressionMessage()` so `detail.Message` stays clean for buff badges on adult pigs.
  - Lowered `detail.Message` auto-fit floor from `fitText(detail.Message, 13, 16)` to `fitText(detail.Message, 8, 16)` with `TextTruncate = Enum.TextTruncate.AtEnd` and `ClipsDescendants = true` so multiple stacked buffs scale down cleanly inside the single slot.
- **`ServerScriptService.Services.PigService`**
  - Included `ChainStrikeCount` in the `Inspect` return table so `PigInspectController` can read it directly from `record`.
