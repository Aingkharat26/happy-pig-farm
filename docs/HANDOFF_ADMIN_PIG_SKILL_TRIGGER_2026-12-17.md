# Hand-off Log — Admin Panel Auto Pig Skill Trigger in SERVER SETTINGS (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `774` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 console errors.

## 2. Summary of Changes
- **`StarterPlayer.StarterPlayerScripts.UI.AdminConsoleUI`**:
  - Restored `SERVER ANNOUNCEMENT` on the `PLAYERS` tab to its full-width layout (`0, 390, 932, 100`).
  - Reorganized **`SERVER SETTINGS`** tab (`CONTENT_H = 490`) so all controls fit cleanly without wasted space:
    - Compacted `FARM TOOLS (target player)` (`0, 0, 932, 130`, button height `36`).
    - Compacted `GAME BALANCE REPORT` (`0, 138, 610, 260`) and `SERVER CONTROL` (`620, 138, 312, 260`).
    - Added **`PIG SKILL TRIGGER (AUTO • target player)`** at the bottom (`0, 406, 932, 84`) with:
      - Auto-populated Skill Dropdown (`PigSkillRegistry.GetAll()`)
      - **True / False** Force Proc toggle (`☑ True (การันตี 100%)` / `☐ False (สุ่มตามจริง)`)
      - **`TRIGGER SKILL`** button -> `AdminPanelAction("TriggerPigSkill", ...)` for the currently selected `TARGET PLAYER` shown in the sidebar.

## 3. Modified Studio Instances
- `StarterPlayer.StarterPlayerScripts.UI.AdminConsoleUI` (`LocalScript`)
