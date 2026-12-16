# Hand-off Log — Admin Panel Auto Pig Skill Trigger (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `773` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 console errors.

## 2. Summary of Changes
1. **Fixed Clipping in `StarterPlayer.StarterPlayerScripts.UI.AdminConsoleUI` (Players Tab)**:
   - `content` has `CONTENT_H = 490` with `ClipsDescendants = true`, so `y = 478..554` was clipped off below the bottom.
   - Repositioned `SERVER ANNOUNCEMENT` (`0, 386, 462, 104`) and **`PIG SKILL TRIGGER (AUTO)`** (`472, 386, 460, 104`) side-by-side at the bottom of the Players tab so both fit 100% inside `0..490` without clipping.
2. **Card Contents (`PIG SKILL TRIGGER (AUTO)`)**:
   - Auto-populated Skill Dropdown (`PigSkillRegistry.GetAll()`).
   - **True / False** Force Proc toggle (`☑ True (การันตี 100%)` / `☐ False (สุ่มตามจริง)`).
   - **`TRIGGER SKILL`** button -> `AdminPanelAction("TriggerPigSkill", ...)` for the selected target player.

## 3. Created / Modified Studio Instances
- `ReplicatedStorage.Shared.Config.PigSkillRegistry` (`ModuleScript`)
- `ServerScriptService.Services.RewardsAndAdminService` (`ModuleScript`)
- `StarterPlayer.StarterPlayerScripts.UI.AdminConsoleUI` (`LocalScript`)
