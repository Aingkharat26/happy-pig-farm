# Hand-off Log — My Pigs Real-Time Cooldown & Stats Countdown (2026-12-17)

## 1. Roblox Studio Status
- **Place ID:** `117448148254928`
- **Universe ID:** `10780225925`
- **Saved Version:** `version: 789` (TeamCreate, saved after final edit)
- **Playtest Status:** Passed (`Game Started` -> `Game Stopped`, zero script errors in `get_console_output`)

## 2. Summary of Changes
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`openMyPigs("Farm")`)**:
  - Wrapped `statsLine` population into `refreshStatsLine()` reading live pig model attributes (`Fullness`, `Hydration`, `Cleanliness`, `GrowthProgress`, `GrowthStage`, `GrowthRate`, `BreedingCooldown`, `PregnancyRemaining` via `pigBreedStatus`).
  - Added a `task.spawn` 1-second loop (scoped to `statsLine.Parent and isRenderCurrent(mySeq, "MyPigs")`) so `พักฟื้นหลังผสม • อีก MM:SS` / `ตั้งท้อง • คลอดใน MM:SS` and care stats count down in real time every second.

## 3. Next Steps
- Open My Pigs (`หมูของฉัน`) in Studio Play mode with a pig on breeding cooldown or pregnant to visually confirm the 1-second live countdown.
