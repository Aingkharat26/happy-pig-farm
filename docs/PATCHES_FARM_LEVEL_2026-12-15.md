# Farm Level hooks — สคริปต์ที่ยังไม่มีไฟล์ใน repo (2026-12-15)

ไฟล์เหล่านี้อยู่ใน Studio (TeamCreate) แต่ยังไม่มีสำเนาใน `src/` จึงจดจุดที่แก้ไว้ที่นี่ ทุกจุดติดแท็ก `[FarmLevel 2026-12-15]`
ต้นฉบับก่อนแก้อยู่ที่ `ServerStorage.Backups.FarmLevel_2026-12-15`

สคริปต์ที่มีใน repo แล้ว แก้ตรงในไฟล์: `src/Server/Feeding/FeedingManager.lua`, `src/Server/Pigs/PigCareService.lua`,
`src/Server/Services/DailyLoginService.lua`, `src/Server/Services/NPCOrderService.lua`, `src/Server/Main.server.lua`,
`src/Client/UI/HudLayoutGuard.client.lua`

## ServerScriptService.Services.PigService
หลัง `local PigService = {}`:
```lua
-- [FarmLevel 2026-12-15] EXP เลเวลฟาร์ม (หมูโต / ผสมพันธุ์ / คลอด / ขายหมู)
local function farmExp(player: Player?, amount: number?, source: string, pigId: string?)
    if not player then return end
    local ok, FL = pcall(require, script.Parent.FarmLevelService)
    if ok and FL then (FL :: any).AddExp(player, amount, source, pigId) end
end
```
- SellPig: เดิม `if ok then quotes[player]=nil end` → 
  ```lua
  if ok then
      quotes[player]=nil
      farmExp(player,nil,"SellPig",data.Id) -- [FarmLevel 2026-12-15]
  end
  ```
- advanceBreeding หลัง `birthRemote:FireClient(owner, ...)`: `farmExp(owner,nil,"Birth",child.Id)`
- หลัง Breeding.Begin สำเร็จ (`publishBreeding(player)`): `farmExp(player,nil,"Breed",data.Id)`
- ใน loop Growth.Step `if stage then`:
  ```lua
  if stage=="Juvenile" then farmExp(pig.Owner,nil,"GrowJuvenile",pig.Data.Id)
  elseif stage=="Adult" then farmExp(pig.Owner,nil,"GrowAdult",pig.Data.Id) end
  ```

## ServerScriptService.Services.AdventureService
หลัง `local AdventureService = {}`:
```lua
local FarmLevelConfig = require(Shared.Config.FarmLevelConfig)
local function farmExp(player: Player, amount: number?, source: string)
    local ok, FL = pcall(require, script.Parent.FarmLevelService)
    if ok and FL then (FL :: any).AddExp(player, amount, source) end
end
```
ก่อน return ผลการต่อสู้:
```lua
farmExp(player, if win then (FarmLevelConfig.AdventureWinExp[stageId :: number] or FarmLevelConfig.Sources.Adventure.Exp) else FarmLevelConfig.AdventureLoseExp, "Adventure")
```

## รูปแบบบล็อกเดียวกัน (ExpeditionService / CoopBossService / FarmUpgradeAndFactoryService)
```lua
do -- [FarmLevel 2026-12-15] EXP เลเวลฟาร์ม
    local okFL, FL = pcall(require, script.Parent.FarmLevelService)
    if okFL and FL then (FL :: any).AddExp(<player>, nil, "<Source>") end
end
```
| สคริปต์ | วางหลังบรรทัด | player | Source |
|---|---|---|---|
| ExpeditionService | `DailyQuestService.RecordProgress(player, "ExpeditionClaim", 1)` | player | Expedition |
| CoopBossService | `TelemetryService.RecordCoinsEarned(player, coins, "CoopExpedition")` | player | CoopExpedition |
| CoopBossService | `TelemetryService.RecordCoinsEarned(player, hitCoins, "WorldBossHit")` | player | BossHit |
| CoopBossService | `InventoryService.AddMaterial(pObj, spec.RewardMatId, spec.RewardMatQty)` (loop ผู้ร่วมตีบอส) | pObj | BossKill |
| FarmUpgradeAndFactoryService | `EconomyService.AddCoins(player, job.Payout)` (settleFactoryJobs) | player | FactoryPig |
| FarmUpgradeAndFactoryService | `DailyQuestService.RecordProgress(player, "FactoryCraft", 1)` | player | Craft |

## อาบน้ำ (Bath)
ไม่ได้แก้ PigShower — `FarmLevelService.Start()` ต่อ `PigShower.OnPigCleaned(id, pigId, ownerUserId)` เอง
