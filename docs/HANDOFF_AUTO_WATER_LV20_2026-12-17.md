# Hand-off Log — Lv.20 Auto Water Refill & Settings PlaceholderColor3 Fix (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Play Mode QA**: Passed with 0 script errors.

## 2. Summary of Changes
- **`ServerScriptService.Pigs.PigCareService`**:
  - Added a 2-second Auto Water loop in `Care.Step`: when a farm owner has `FarmExpLevel >= 20` and `SettingAutoWater ~= false`, automatically refills their water trough to `Config.Water.Capacity` whenever it drops below full and summons thirsty pigs to drink.
- **`ServerScriptService.PlayerSettingsService`**:
  - Added `autoWater` (`boolean`, default `true`) to `RULES` and replicated `SettingAutoWater` on the `Player` instance on join and whenever settings are saved.
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD`**:
  - Added `autoWater` to `userSettings` / `SETTINGS_KEYS`, `SettingAutoWater` Attribute sync, and Reset Defaults.
  - Added **`เติมน้ำอัตโนมัติ (Auto Water)`** toggle row inside **Settings > Gameplay & Display** (`เกมเพลย์และหน้าจอ`).
  - Fixed `openSettings()` line 8568 `PlaceholderColor3 = C.Muted` (`nil`) -> `C.WoodLight or Color3.fromRGB(168, 146, 118)`.
- **`ReplicatedStorage.Shared.Config.FarmLevelConfig`**:
  - Documented the Lv.20 Auto Water Refill unlock in `MilestoneItems[20]`.

## 3. Modified Studio Instances
- `ServerScriptService.Pigs.PigCareService` (`ModuleScript`)
- `ServerScriptService.PlayerSettingsService` (`Script`)
- `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`LocalScript`)
- `ReplicatedStorage.Shared.Config.FarmLevelConfig` (`ModuleScript`)
