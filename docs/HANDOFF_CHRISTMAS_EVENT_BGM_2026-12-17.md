# Hand-off Log — Royalty-Free Christmas Event BGM (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `775` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 console errors. Audio `rbxassetid://1846821311` pre-verified in Play Mode (`Loaded=true`, `Len=32.44s`).

## 2. Summary of Changes
- **`StarterPlayer.StarterPlayerScripts.ChristmasEventClient`**:
  - Added `startChristmasBGM()` / `stopChristmasBGM()` using royalty-free Roblox APM Music **`rbxassetid://1846821311`** (*We Wish You A Merry Christmas*, APM Kids Holiday Crew).
  - Plays looped with a smooth `1.2s` fade-in when `ChristmasEvent` enters `"Active"`, and fades out cleanly on `"Cleanup"`, respecting `SoundService` Attributes `UserBgmEnabled` and `UserBgmVolume`.
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD`**:
  - Publishes `UserBgmEnabled` and `UserBgmVolume` on `SoundService`, and automatically pauses normal farm BGM (`BGM_EasyDays` / `BGM_SunsetCruise`) while `ChristmasEventBGM == true` so the tracks never overlap, then resumes normal BGM automatically when the event ends.

## 3. Modified Studio Instances
- `StarterPlayer.StarterPlayerScripts.ChristmasEventClient` (`LocalScript`)
- `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`LocalScript`)
