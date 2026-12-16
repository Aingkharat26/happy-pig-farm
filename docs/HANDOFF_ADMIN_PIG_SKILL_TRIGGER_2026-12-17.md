# Hand-off Log — Admin Panel Auto Pig Skill Trigger (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `767` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 console errors (`Skills count: 2`, `TriggerPigSkill` tested for both `FoxFire` and `DivineThunderstrike`).

## 2. Summary of Changes
1. **Created `ReplicatedStorage.Shared.Config.PigSkillRegistry` (`ModuleScript`)**:
   - Central registry for pig passive skills (`DivineThunderstrike`, `FoxFire`) that also auto-discovers any future breed in `PigBreedRegistry` defining `PassiveSkill = { Id, Name, ChanceText? }`.
2. **Added `TriggerPigSkill` to `ServerScriptService.Services.RewardsAndAdminService`**:
   - Validates `SkillId` via `PigSkillRegistry.FindById(skillId)`.
   - Resolves target player from `selectedId` / `req.TargetUserId`.
   - Dynamically invokes `FarmUpgradeAndFactoryService["Trigger" .. skillInfo.Id](skillTarget, forceProc)`.
3. **Added `PIG SKILL TRIGGER (AUTO)` Card to `StarterPlayer.StarterPlayerScripts.UI.AdminConsoleUI` (Players Tab)**:
   - Auto-populated Skill Dropdown from `PigSkillRegistry.GetAll()`.
   - **True / False** Force Proc toggle (`☑ True (การันตีติด 100%)` / `☐ False (สุ่มโอกาสตามจริง)`).
   - **`TRIGGER SKILL`** button that triggers the chosen skill for whichever target player is selected in the Players tab.

## 3. Created / Modified Studio Instances
- `ReplicatedStorage.Shared.Config.PigSkillRegistry` (New `ModuleScript`)
- `ServerScriptService.Services.RewardsAndAdminService` (`ModuleScript`)
- `StarterPlayer.StarterPlayerScripts.UI.AdminConsoleUI` (`LocalScript`)
