# Hand-off Log — Slower Thirst (<50 Threshold) & Lv.50 Auto Feed with 5-Min Alert (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `785` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 script errors.

## 2. Summary of Changes
1. **Slower Thirst & `< 50` Drinking Threshold**:
   - `ReplicatedStorage.Shared.Config.PigCareConfig`: Reduced `Decay.Thirst` from `12` to `4` per minute (3× slower) and lowered `Threshold.Thirst` from `76` to `50`.
   - `ServerScriptService.Pigs.PigCareService` (`prioritize`): Changed `w <= Config.Threshold.Thirst` to `w < Config.Threshold.Thirst` so pigs with Hydration `>= 50` will not walk to drink.
2. **Lv.50 Auto Feed + Food Priority + 5-Minute Out-of-Stock Alert**:
   - `ServerScriptService.PlayerSettingsService`: Persists `autoFeed` (boolean) and `autoFeedFood` (string) and replicates `SettingAutoFeed` / `SettingAutoFeedFood` Attributes.
   - `ServerScriptService.Pigs.PigCareService`: Added a 5-second Auto Feed loop for owners with `FarmExpLevel >= 50` and `SettingAutoFeed ~= false` using their selected `SettingAutoFeedFood`. When `Feeding.FeedTrough` returns `"NotEnoughFood"`, fires `PigCareFeedback` (`AutoFeedOutOfStock:<foodId>`) at most once every `300` seconds (5 minutes).
   - `StarterPlayer.StarterPlayerScripts.UI.GameHUD`: Added **Auto Feed** toggle (locked until Lv.50) and **Auto Feed Priority** food selector (`<` / `>`) inside **Settings > Gameplay & Display**.
   - `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD`: Displays a warning toast banner when `AutoFeedOutOfStock:<foodId>` is received.

## 3. Modified Studio Instances
- `ReplicatedStorage.Shared.Config.PigCareConfig` (`ModuleScript`)
- `ReplicatedStorage.Shared.Config.FarmLevelConfig` (`ModuleScript`)
- `ServerScriptService.PlayerSettingsService` (`Script`)
- `ServerScriptService.Pigs.PigCareService` (`ModuleScript`)
- `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`LocalScript`)
- `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD` (`LocalScript`)
