# Hand-off Log — Passive Skill & Cooldown Timer + Cast Result Toast (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `765` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 console errors.

## 2. Summary of Changes
- **`ServerScriptService.Services.FarmUpgradeAndFactoryService`**:
  - Replicates `ThunderNextAt` (`SC001`) and `FoxFireNextAt` (`SC002`) server timestamps onto `Player` Attributes every tick so the UI can display live `MM:SS` skill cooldown countdowns.
- **`ServerScriptService.Pigs.PigBreedingService`**:
  - `Breeding.Begin`: Applies `-20%` pregnancy duration (`* 0.80`) whenever either `mother.FoxFireBlessed == true` or `father.FoxFireBlessed == true`.
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD`**:
  - Added `PassiveSkillPill` badge on Row 2 of **In Farm** pig cards for `SC001` and `SC002` (removed `P021` since it was removed from the game):
    - Adult `SC001`: `⚡ อัสนีประทานพร • MM:SS`
    - Adult `SC002`: `🔥 Fox-Fire • MM:SS`
    - Non-Adult `SC001` / `SC002`: `🔒 สกิล: โตเต็มวัยเพื่อปลดล็อก`
- **`StarterPlayer.StarterPlayerScripts.UI.PigCareHUD`**:
  - `showFoxFireToast(hitCount, proc)`: Now displays a clear result toast banner for both `proc == true` (locked onto N pigs) and `proc == false` (`🔥 [SECRET] สกิล Fox-Fire ทำงาน! (ยังไม่ติดบัฟ • โอกาส 2%)`), matching `showThunderToast`.

## 3. Modified Studio Instances
- `ServerScriptService.Services.FarmUpgradeAndFactoryService` (`ModuleScript`)
- `ServerScriptService.Pigs.PigBreedingService` (`ModuleScript`)
- `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`LocalScript`)
- `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD` (`LocalScript`)
