# Hand-off: ผู้เล่นกดคลอดลูกหมูเอง `[PlayerBirth 2026-12-19]`

งานจาก owner (2026-12-19, ข้อ 1): "คลอดลูกหมูเองได้ — เมื่อหมูตั้งท้องครบเวลา ให้ผู้เล่นกดที่หมูเพื่อเริ่มคลอดเอง"

- Studio: TeamCreate, save **v877** (+ save ล่าสุดหลังแก้คอมเมนต์หัวไฟล์ ดูเลข version ในรายงาน) — **ยังไม่ publish** (owner publish เอง)
- Tag ในโค้ดทุกจุด: `[PlayerBirth 2026-12-19]`

## สิ่งที่เปลี่ยน (พฤติกรรม)

1. ครรภ์ที่ครบเวลา (`Remaining == 0`) **ไม่คลอดอัตโนมัติแล้ว** ทั้งตอนออนไลน์ (`Breeding.Step`), ตอนออฟไลน์ (`PigDataStore.applyOffline` ไม่เคยคลอดเอง — แก้แค่คอมเมนต์) และตอนใช้น้ำยาเร่งคลอดจนเหลือ 0
2. แม่หมูที่พร้อมคลอดได้ attribute `ReadyToBirth = true` (จาก `Breeding.Publish`) → ฝั่ง client แสดง:
   - การ์ดตั้งท้องเดิมของ PigCareHUD เปลี่ยนข้อความเป็น **"พร้อมคลอด! กดที่หมู"**
   - ไอคอนใหม่ (หัวใจ + หน้าลูกหมู) เด้งดึ๋งอยู่ข้างการ์ด
   - ProximityPrompt **"คลอดลูกหมู"** (กด E ค้าง 0.5 วิ, ระยะ 14) — สร้างฝั่ง client เฉพาะหมูของตัวเอง
3. วิธีคลอด (ทั้งหมดไปที่ server ทางเดียวกัน):
   - **แตะ/คลิกที่ตัวแม่หมู** (หรือที่ไอคอน) → คลอดทันที (ไม่เปิดหน้าข้อมูลหมู)
   - กด ProximityPrompt
   - ในหน้าข้อมูลหมู ปุ่ม "ผสมพันธุ์" เปลี่ยนเป็นปุ่มชมพู **"คลอดลูกหมู"** (ไอคอนห่อผ้าลูกหมู) → คลอด + ปิดหน้าข้อมูล
4. หลังคลอด: spawn ลูก + `Remotes.PigBirth` ยิง 1 ครั้งต่อลูกเหมือนเดิมทุกอย่าง (ชื่อ remote/payload ไม่เปลี่ยน) → การ์ดเปิดตัวตามความหายาก (`PigBirthRevealUI`, งาน BirthReveal) ขึ้นตามปกติ, Farm EXP "Birth", Tutorial `OnOffspringBorn` ทำงานเหมือนเดิม
5. ถ้าฟาร์มเต็มตอนกดคลอด (หมูในฟาร์ม + ลูก > FarmCapacity) → ไม่คลอด ครรภ์ยังค้างอยู่ + toast "ฟาร์มเต็ม! ย้ายหมูเข้าโกดังก่อน แล้วกดคลอดอีกครั้ง"
6. ข้อความอื่นที่อัปเดตตามระบบใหม่: Offline toast ("แม่หมู N ตัวพร้อมคลอด กดที่หมูเพื่อคลอด"), Labor Potion ที่ลดจนครบ ("แม่หมูพร้อมคลอดแล้ว กดที่หมูเพื่อคลอด!"), Tutorial ขั้น 4 (เพิ่ม "-> กดที่แม่หมูเพื่อคลอด"), สถานะใน GameHUD (My Pigs/รายการหมู)

## ตำแหน่งในเกม (Studio)

| Script | การแก้ |
|---|---|
| `ServerScriptService.Pigs.PigBreedingService` | `Status().Ready`, `Publish` ตั้ง `ReadyToBirth`, ใหม่ `Breeding.ReadyRow/IsReady/Deliver`, `Step` ไม่เรียก `grant()` แล้ว (export เต็ม: `src/Server/Pigs/PigBreedingService.lua`) |
| `ServerScriptService.Services.PigService` | ใหม่ `deliverBirth()` (rate limit 0.8s/ผู้เล่น, `resolve()` เช็คเจ้าของ/ฟาร์ม) + คำสั่ง `"Deliver"` ใน `Remotes.PigInspect` → `Breeding.Deliver` แล้ว `advanceBreeding(player, farm, 0)` (spawn+notify) |
| `ServerScriptService.Data.PigDataStore` | คอมเมนต์ offline เท่านั้น (export เต็ม: `src/Server/Data/PigDataStore.lua` — ไฟล์นี้ใน repo เก่ากว่า Studio จึงมีโค้ด LaunchReset ของงานอื่นติดมาด้วย) |
| `StarterPlayerScripts.Controllers.PlayerBirthClient` (ใหม่, ModuleScript) | ป้าย/Prompt/toast/`PickReadyAt`/`Request` (export: `src/Client/Controllers/PlayerBirthClient.lua`) |
| `StarterPlayerScripts.Controllers.PigInspectController` | require + `Start()` PlayerBirthClient; `hit()` เช็ค `PickReadyAt` ก่อน raycast; ปุ่ม BreedAction → "คลอดลูกหมู"; refresh เมื่อ `ReadyToBirth` เปลี่ยน |
| `StarterPlayerScripts.UI.PigCareHUD` | การ์ดตั้งท้อง: `pregRem <= 0` → "พร้อมคลอด! กดที่หมู" (patch ใน `src/Client/UI/PigCareHUD.client.lua`) |
| `StarterPlayerScripts.UI.GameHUD` | `pigBreedStatus` + บรรทัดสถานะหมู แสดง "พร้อมคลอด! กดที่หมู" |
| `StarterPlayerScripts.UI.OfflineProgressToast` | ข้อความครรภ์ครบตอนออฟไลน์ (patch ใน `src/Client/UI/OfflineProgressToast.client.lua`) |
| `ReplicatedStorage.Shared.Config.Localization` | `LaborPotionBirthUsed` + keys ใหม่ `BirthAction`, `BirthReadyHint`, `BirthNotReady`, `BirthFarmFull` (th/en) (patch ใน `src/Shared/Config/Localization.lua`) |
| `ReplicatedStorage.Shared.Config.PigInformationText` | `BreedReady` = "พร้อมคลอด! กดที่หมู" + `BirthAction`, `BirthNotReady`, `BirthFarmFull` |
| `ReplicatedStorage.Shared.Config.GameIcons` | `BirthReady`, `BirthBundle` |
| `ReplicatedStorage.Shared.Config.TutorialConfig` | ขั้น 4 Dialogue/Prompt TH/EN |

### Patch สำหรับสคริปต์ที่ไม่มีใน `src/` (ถ้าต้อง replay)

**PigService** (วางก่อน `local function inspect(`):
```lua
local birthRate: {[Player]: number} = {}
local function deliverBirth(player: Player, pigId: unknown, farmId: unknown)
    local now=os.clock()
    if now-(birthRate[player] or -math.huge)<0.8 then return false,"Wait" end
    birthRate[player]=now
    local pig=resolve(player,pigId,farmId)
    if not pig or Store.Get(player,pig.Data.Id)~=pig.Data then return false,"BreedOwner" end
    local ok,value=Breeding.Deliver(player,pig.Data.Id)
    if not ok then
        publishBreeding(player)
        return false,value
    end
    advanceBreeding(player,pig.FarmId,0)
    return true,value
end
```
ใน `inspect()` หลังบรรทัด BreedList/Breed: `if command=="Deliver" then return deliverBirth(player,pigId,farmId) end`
และ `Players.PlayerRemoving` ของ lockRate ล้าง `birthRate[p] = nil` ด้วย

**PigInspectController**
- ใต้ `local GameIcons = ...`: `local PlayerBirthClient = require(script.Parent:WaitForChild("PlayerBirthClient"))`
- ต้น `Controller.Start()` หลัง `started = true`: `PlayerBirthClient.Start()`
- `hit(position)` หลัง `blockedAt`: `local readyPig = PlayerBirthClient.PickReadyAt(position); if readyPig then return PlayerBirthClient.Request(readyPig) end` และก่อน `return open(node)`: `if PlayerBirthClient.IsReady(node) then return PlayerBirthClient.Request(node) end`
- ใน `localize()` loop ปุ่ม: `birthReady = action == "BreedAction" and current ~= nil and PlayerBirthClient.IsReady(current)` → icon `GameIcons.BirthBundle`, label `tr("BirthAction")`, สีชมพู, `Active` เป็น true
- `detail.Actions.BreedAction.Activated`: ถ้า `PlayerBirthClient.IsReady(current)` → `Request(current)` แล้ว `close()` ไม่งั้น `openBreeding()`
- `AttributeChanged`: เพิ่ม key `ReadyToBirth` ในกลุ่ม IsPregnant (เรียก `localize()`)

**GameHUD**: `pigBreedStatus` เพิ่มเคส `IsPregnant and ReadyToBirth` → "พร้อมคลอด! กดที่หมู"; บรรทัด `pregnancy` ถ้า `remaining <= 0` → "  •  พร้อมคลอด! กดที่หมู"

## Asset ID (รูปใหม่ทั้งหมด ไม่ใช้ emoji)

สร้างด้วย `tools/gen_player_birth_icons.py` → `assets/ui/player_birth/` (+ `asset_ids.json`, `contact_sheet.png`)
- `BirthReady` = `rbxassetid://116680517503987` — หัวใจชมพู + หน้าลูกหมู + ดาว (ป้ายเด้งเหนือแม่หมู)
- `BirthBundle` = `rbxassetid://115501651761580` — ลูกหมูหลับในห่อผ้าโบว์ฟ้า (ปุ่ม/ toast)

## สิ่งที่สำรองไว้

`ServerStorage.Backups.PlayerBirth_2026-12-19`: PigBreedingService, PigService, PigDataStore, PigInformationText, GameIcons, PigInspectController, OfflineProgressToast (Disabled), Localization, GameHUD (Disabled), PigCareHUD (Disabled), TutorialConfig
วิธีย้อน: ลบ `Controllers.PlayerBirthClient` แล้วคัดลอก Source จาก backup กลับไปทับสคริปต์ตัวจริง

## สิ่งที่ทดสอบแล้ว (Play Mode, harness ชั่วคราว — ลบแล้ว)

- เริ่มผสมจริงผ่าน `Breeding.Begin` → advance 99999 วิ → ครรภ์ `Status=Pregnant, Remaining=0`, **ไม่คลอดเอง**, `ReadyToBirth=true`, มี BirthPrompt + ป้าย (`01_ready_badge_and_card.jpg`)
- กด ProximityPrompt (InputHoldBegin/End) → คลอด, `PigBirth` ยิง 1 ครั้ง, prompt/ป้ายหาย, การ์ด reveal ขึ้น, Farm EXP เพิ่ม
- คลิกเมาส์จริงที่ตัวแม่หมูในโลก 3D → คลอด 1 ครั้ง ไม่เปิดหน้าข้อมูล (`03_after_tap_birth_reveal.jpg`)
- หน้าข้อมูลหมู: ปุ่มเป็น "คลอดลูกหมู" (`02_piginfo_birth_button.jpg`) → คลิก → คลอด 1 ครั้ง + ปิดหน้า
- ฟาร์มเต็ม (ลด FarmCapacity หลังครรภ์พร้อม) → ไม่คลอด, ครรภ์ยังอยู่, toast "ฟาร์มเต็ม!..."
- จำลอง rejoin (RemovePlayer → Store.Close → Open +3600 วิ → LoadOwnedPigs) → ครรภ์ยัง `Pregnant/Remaining 0`, `ReadyToBirth=true`, ไม่คลอดเอง
- LogService Client/Server: ไม่มี error

## หมายเหตุ / สิ่งที่ยังค้าง

- พบระหว่างทำ: หมูอยู่ collision group `FarmPig` ซึ่งตั้งไม่ชนกับ `Default` → `workspace:Raycast` ใน `PigInspectController.hit()` (ไม่ได้ตั้ง CollisionGroup) **ยิงไม่โดนหมูเลย** แปลว่าการแตะหมูปกติเพื่อเปิดหน้าข้อมูลน่าจะไม่ทำงาน (เป็นของเดิม ไม่ได้แก้ในงานนี้) — งานนี้ใช้การเลือกจากตำแหน่งบนจอ (`PickReadyAt`) แทน จึงแตะแม่หมูที่พร้อมคลอดได้แน่นอน ถ้าอยากให้แตะหมูทั่วไปเปิดหน้าข้อมูลได้ ใช้วิธีเดียวกันได้
- ยังไม่ได้ทดสอบบนมือถือจริง/Device Simulator (การแตะใช้ทางเดียวกับคลิกเมาส์; Prompt บนมือถือเป็นปุ่มแตะ)
- ยังไม่ publish

## วิธีทำต่อ

- ทดสอบเร็ว: Play → ผสมหมู → ใช้น้ำยาเร่งคลอดหรือ Studio `PigService.DeveloperCare(...,"BreedAdvance",n)` ให้ครรภ์ครบ → เห็นป้าย/การ์ด → แตะหมู
- ปรับตำแหน่งไอคอน: `badge.SizeOffset` / `StudsOffsetWorldSpace` ใน `PlayerBirthClient.refresh`
- ปรับระยะ Prompt/เวลาค้าง: `prompt.MaxActivationDistance` / `HoldDuration`
