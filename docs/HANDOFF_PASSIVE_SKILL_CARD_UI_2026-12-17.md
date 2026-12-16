# Hand-off Log — Passive Skill & Cooldown Timer on Farm Pig Cards (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `763` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 console errors.

## 2. Summary of Changes
- **`ServerScriptService.Services.FarmUpgradeAndFactoryService`**:
  - Replicates `ThunderNextAt` (`SC001`) and `FoxFireNextAt` (`SC002`) server timestamps onto `Player` Attributes every tick so the UI can display live `MM:SS` skill cooldown countdowns.
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD`**:
  - Added a `PassiveSkillPill` badge on Row 2 (right next to the pig's name/breed) on the **In Farm** pig cards for pigs with Passive Skills (`SC001`, `SC002`, `P021`):
    - Adult `SC001`: `⚡ อัสนีประทานพร • MM:SS` (live countdown)
    - Adult `SC002`: `🔥 Fox-Fire • MM:SS` (live countdown)
    - Non-Adult `SC001` / `SC002`: `🔒 สกิล: โตเต็มวัยเพื่อปลดล็อก`
    - `P021`: `🥷 ดาวกระจายนินจา (คริ +40%)`

## 3. Modified Studio Instances
- `ServerScriptService.Services.FarmUpgradeAndFactoryService` (`ModuleScript`)
- `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`LocalScript`)
