# Co-op Breeding Booth — แพตช์สคริปต์ที่ไม่มีใน repo (2026-12-15)

สคริปต์เหล่านี้อยู่ใน Studio แต่ยังไม่มีไฟล์ใน `src/` จึงบันทึกเฉพาะส่วนที่แก้ (ค้นหาแท็ก `[CoopBooth 2026-12-15]` ใน Studio ได้). ต้นฉบับก่อนแก้: `ServerStorage.Backups.CoopBooth_2026-12-15`.

#### `ServerScriptService.Services.ExpeditionService`

เดิม:
```lua
    if pig.ExpeditionId or pig.State == "Expedition" then
        return false, "OnExpedition"
    end
    if pig.PregnancyId then
```
ใหม่:
```lua
    if pig.ExpeditionId or pig.State == "Expedition" then
        return false, "OnExpedition"
    end
    -- [CoopBooth 2026-12-15] หมูที่ตั้งในซุ้มยืมพ่อแม่พันธุ์ออกสำรวจไม่ได้
    local lockReason = PigLocks.Reason(pig.Id)
    if lockReason then
        return false, lockReason
    end
    if pig.PregnancyId then
```

#### `ServerScriptService.Services.ExpeditionService`

เดิม:
```lua
local TelemetryService = require(script.Parent.TelemetryService)

```
ใหม่:
```lua
local TelemetryService = require(script.Parent.TelemetryService)
local PigLocks = require(script.Parent.Parent.Pigs.PigLocks) -- [CoopBooth 2026-12-15]

```

#### `ServerScriptService.Services.FarmUpgradeAndFactoryService`

เดิม:
```lua
                if not pig or pig.InStorage or pig.ExpeditionId or pig.State == "Expedition" then
                    return false, "Unavailable"
                end
                local stage = pig.GrowthState and pig.GrowthState.Stage or "Baby"
```
ใหม่:
```lua
                if not pig or pig.InStorage or pig.ExpeditionId or pig.State == "Expedition" then
                    return false, "Unavailable"
                end
                -- [CoopBooth 2026-12-15] หมูที่ตั้งในซุ้มยืมพ่อแม่พันธุ์แปรรูปไม่ได้ (ต้องเช็กก่อนคำนวณเงิน เพราะ fallback ด้านล่างไม่เช็กผล Remove)
                if require(script.Parent.Parent.Pigs.PigLocks).IsLocked(id) then
                    return false, "BoothLocked"
                end
                local stage = pig.GrowthState and pig.GrowthState.Stage or "Baby"
```

#### `ServerScriptService.Services.PigService`

เดิม:
```lua
local FarmService = require(script.Parent.FarmService)

```
ใหม่:
```lua
local FarmService = require(script.Parent.FarmService)
local PigLocks = require(script.Parent.Parent.Pigs.PigLocks) -- [CoopBooth 2026-12-15]

```

#### `ServerScriptService.Services.PigService`

เดิม:
```lua
    if data.InStorage then return false, "AlreadyStored" end
    if data.ExpeditionId or data.State == "Expedition" then return false, "OnExpedition" end
    local farmId = player:GetAttribute("FarmId")
    if type(farmId) ~= "number" or not FarmService.CanEdit(player, farmId) then return false, "Denied" end
    local _, storageCap
```
ใหม่:
```lua
    if data.InStorage then return false, "AlreadyStored" end
    if data.ExpeditionId or data.State == "Expedition" then return false, "OnExpedition" end
    local lockReason = PigLocks.Reason(id) -- [CoopBooth 2026-12-15] หมูในซุ้มเก็บโกดังไม่ได้
    if lockReason then return false, lockReason end
    local farmId = player:GetAttribute("FarmId")
    if type(farmId) ~= "number" or not FarmService.CanEdit(player, farmId) then return false, "Denied" end
    local _, storageCap
```

#### `ServerScriptService.Services.PigService`

เดิม:
```lua
    if command~="Medicine" and (pig.Data.PregnancyId or pig.Data.ExpeditionId or Breeding.PendingBirth(player,pig.Data)) then return false,"BreedReserved" end
```
ใหม่:
```lua
    if command~="Medicine" and (pig.Data.PregnancyId or pig.Data.ExpeditionId or Breeding.PendingBirth(player,pig.Data)) then return false,"BreedReserved" end
    if command~="Medicine" and PigLocks.IsLocked(pig.Data.Id) then return false,PigLocks.Reason(pig.Data.Id) end -- [CoopBooth 2026-12-15] ห้ามขายหมูในซุ้ม
```

#### `ServerScriptService.Services.PigService`

เดิม:
```lua
function PigService.RemoveOwnedPig(player: Player,id: string): boolean
```
ใหม่:
```lua
-- [CoopBooth 2026-12-15] spawn ลูกหมูที่ Insert แล้วเข้าฟาร์ม + ยิง PigBirth ให้ client เหมือนการคลอดปกติ
function PigService.SpawnBornChild(player: Player, id: string): Model?
    local farmId = player:GetAttribute("FarmId")
    if type(farmId) ~= "number" then return nil end
    local model = PigService.SpawnOwnedPig(player, farmId, id)
    syncCounts(player)
    local data = Store.Get(player, id)
    if model and data and birthRemote then
        birthRemote:FireClient(player, data.BreedId, data.Gender, data.Generation, data.Id, data.Genetics)
    end
    return model
end

function PigService.GetActiveModel(id: string): Model?
    local pig = active[id]
    return if pig then pig.Brain.Model else nil
end

function PigService.RemoveOwnedPig(player: Player,id: string): boolean
```

#### `ReplicatedStorage.Shared.Config.Localization`

เดิม:
```lua
    AdminInstantBirth = { th = "เร่งคลอดลูกหมูทันที (พร้อมรีเซ็ตคูลดาวน์ผสม)", en = "Instant Birth All (+ Reset Breed Cooldown)" },
}
```
ใหม่:
```lua
    AdminInstantBirth = { th = "เร่งคลอดลูกหมูทันที (พร้อมรีเซ็ตคูลดาวน์ผสม)", en = "Instant Birth All (+ Reset Breed Cooldown)" },

    -- === CO-OP BREEDING BOOTH [CoopBooth 2026-12-15] ===
    BoothLocked = { th = "หมูตัวนี้ตั้งอยู่ที่ซุ้มยืมพ่อแม่พันธุ์ ปิดซุ้มก่อน", en = "This pig is in your Co-op Breeding Booth. Close the booth first." },
}
```

#### `ReplicatedStorage.Shared.Config.PigInformationText`

เดิม:
```lua
 BreedCooldown={"กำลังพักหลังการผสมพันธุ์","Breeding cooldown"},
```
ใหม่:
```lua
 BreedCooldown={"กำลังพักหลังการผสมพันธุ์","Breeding cooldown"},
 BoothLocked={"อยู่ที่ซุ้มยืมพ่อแม่พันธุ์ (ปิดซุ้มก่อน)","In your Co-op Breeding Booth (close it first)"}, -- [CoopBooth 2026-12-15]
```

#### `StarterPlayer.StarterPlayerScripts.UI.HudLayoutGuard`

เดิม:
```lua
local PANEL_GUIS = { "PigInformation", "GiftShopUI", "CandyCaneExchangeShopGui", "AdminConsoleUI", "VillageDialogue" }
```
ใหม่:
```lua
local PANEL_GUIS = { "PigInformation", "GiftShopUI", "CandyCaneExchangeShopGui", "AdminConsoleUI", "VillageDialogue", "CoopBoothUI" } -- [CoopBooth 2026-12-15] +CoopBoothUI
```
