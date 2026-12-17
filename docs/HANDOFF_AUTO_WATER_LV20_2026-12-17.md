# Hand-off Log — Lv.20 Auto Water Refill & Gameplay Setting Toggle (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `783` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 console errors.

## 2. Summary of Changes
- **`ServerScriptService.Pigs.PigCareService`**:
  - Added a 2-second Auto Water loop in `Care.Step`: when a farm owner has `FarmExpLevel >= 20` and `SettingAutoWater ~= false`, automatically refills their water trough to `Config.Water.Capacity` whenever it drops below full and summons thirsty pigs to drink.
- **`ServerScriptService.PlayerSettingsService`**:
  - Added `autoWater` (`boolean`, default `true`) to `RULES` and replicated `SettingAutoWater` on the `Player` instance on join and whenever settings are saved.
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD`**:
  - Added `autoWater` to `userSettings` / `SETTINGS_KEYS`, `SettingAutoWater` Attribute sync, and Reset Defaults.
  - Added **`เติมน้ำอัตโนมัติ (Auto Water)`** toggle row inside **Settings > Gameplay & Display** (`เกมเพลย์และหน้าจอ`), showing a locked state (`🔒 ปลดล็อกที่เลเวลฟาร์ม Lv.20`) below Lv.20 and an active ON/OFF toggle at Lv.20+.
- **`ReplicatedStorage.Shared.Config.FarmLevelConfig`**:
  - Documented the Lv.20 Auto Water Refill unlock in `MilestoneItems[20]`.

## 3. Modified Studio Instances
- `ServerScriptService.Pigs.PigCareService` (`ModuleScript`)
- `ServerScriptService.PlayerSettingsService` (`Script`)
- `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`LocalScript`)
- `ReplicatedStorage.Shared.Config.FarmLevelConfig` (`ModuleScript`)
