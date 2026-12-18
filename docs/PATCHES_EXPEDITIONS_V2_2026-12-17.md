# Patches: Expeditions V2 (2026-12-17/18)

This file lists every change made to existing Studio scripts. Each change is tagged `[Expeditions 2026-12-17]`.

The scripts below were exported **whole** from Studio. Each was checked with byte count + djb2 hash, so the repo copy equals Studio v798:

- `src/Server/Data/PigDataStore.lua`
  - Also brings in earlier Studio-only changes (Tutorial, FoxFire, Beta tag, SaveAll…) that were never exported.
- `src/Shared/Modules/ItemEffectInfo.lua`
- `src/Client/UI/HudLayoutGuard.client.lua`
- `src/Shared/Config/FactoryRecipeConfig.lua` (new in repo)

These new files are exact copies of Studio:

- `src/Shared/Config/ExpeditionConfig.lua`
- `src/Shared/Modules/ExpeditionCalculator.lua`
- `src/Server/Services/ExpeditionService.lua`
- `src/Server/Services/ExpeditionChestService.lua`
- `src/Client/UI/ExpeditionUI.client.lua`

The scripts below are **not** whole in the repo. The repo copy is missing or much older than Studio, so only the patch is recorded here.

## ServerScriptService.Data.PigDataStore (migrate)
```lua
record.ExpRestUntil=if type(entry.ExpRestUntil)=="number" and entry.ExpRestUntil>os.time() then math.floor(entry.ExpRestUntil) else nil -- [Expeditions 2026-12-17] resting after a run
```
It is placed right after the `ExpeditionId` line in `migrate()`.

## ServerScriptService.Services.RewardsAndAdminService (ResetCooldowns, line ~630)
Inside the per-pig loop:
```lua
if type(pig.ExpRestUntil) == "number" then -- [Expeditions 2026-12-17] clear resting
    pig.ExpRestUntil = nil
    expReset += 1
end
```
`RushExpeditions` is unchanged. It sets `EndsAt = now`, and V2 returns the run on the next tick.

## ServerScriptService.Services.CoopBossService
The old co-op expedition rooms are closed. The world boss part is kept.
```lua
elseif action == "CreateCoopRoom" then
    do return false, "UseExpeditionDock" end -- [Expeditions 2026-12-17] co-op expeditions moved to the airship dock (ExpeditionService)
...
elseif action == "JoinCoopRoom" then
    do return false, "UseExpeditionDock" end -- [Expeditions 2026-12-17]
```

## ReplicatedStorage.Shared.Config.MaterialRegistry
Added `M101`-`M120`, 2 per zone (common + rare/legendary). Each entry has `Zone`, an `Icon` (generated image, `Emoji = ""`), `Desc`/`DescTH` and `MaxStack = 9999`. Example:
```lua
M101 = table.freeze({
    Id = "M101", Name = "Glow Cap", TH = "เห็ดหมวกเรืองแสง", Rarity = "Common",
    Emoji = "", Icon = "rbxassetid://71438168960389", Accent = Color3.fromRGB(232, 70, 74), Zone = 1,
    Desc = "Common material from Mushroom Woods (Expedition zone 1). Craft potions at the crafting table.",
    DescTH = "วัตถุดิบจากโซนสำรวจ 1 ป่าเห็ดและทุ่งหญ้า ใช้คราฟยาที่โต๊ะคราฟ",
    MaxStack = 9999,
}),
```
| Id | Name | TH | Rarity | Icon |
|---|---|---|---|---|
| M101 | Glow Cap | เห็ดหมวกเรืองแสง | Common | 71438168960389 |
| M102 | Fairy Clover | โคลเวอร์ภูติ | Rare | 134510154895210 |
| M103 | Pirate Doubloon | เหรียญโจรสลัด | Common | 89901770120811 |
| M104 | Treasure Map Scrap | เศษแผนที่สมบัติ | Rare | 129291363453592 |
| M105 | Sakura Petal | กลีบซากุระ | Common | 75324359854646 |
| M106 | Spirit Lantern Ember | ประกายโคมภูต | Rare | 101580417800538 |
| M107 | Sea Pearl | ไข่มุกทะเล | Common | 79764473079983 |
| M108 | Abyss Coral | ปะการังห้วงลึก | Rare | 98097053318946 |
| M109 | Frost Shard | เศษน้ำแข็ง | Common | 100903264248356 |
| M110 | Aurora Crystal | ผลึกออโรร่า | Rare | 95779972749604 |
| M111 | Lava Ore | แร่ลาวา | Common | 91961155221858 |
| M112 | Dragon Scale | เกล็ดมังกร | Rare | 128246565181365 |
| M113 | Cloud Candy | ลูกกวาดเมฆ | Common | 99262479776405 |
| M114 | Rainbow Sugar | น้ำตาลสายรุ้ง | Rare | 77224604531883 |
| M115 | Brass Gear | เฟืองทองเหลือง | Rare | 111711640589918 |
| M116 | Sky Core | แกนพลังเมฆา | Legendary | 88644528504930 |
| M117 | Stardust | ละอองดาว | Rare | 133438691541360 |
| M118 | Nebula Essence | แก่นเนบิวลา | Legendary | 130185801453965 |
| M119 | Celestial Feather | ขนนกสวรรค์ | Rare | 92775786730743 |
| M120 | Heart of Stars | หัวใจดารา | Legendary | 125286520973209 |

## ReplicatedStorage.Shared.Config.ItemRegistry
```lua
-- [Expeditions 2026-12-17] ไอเทมจากระบบสำรวจ (คราฟที่โต๊ะคราฟจากวัตถุดิบสำรวจ / ดรอปจากหีบ) ไม่ขายในร้าน
I033 = table.freeze({ Id="I033", Name="Vitality Tonic", TH="ยาฟื้นพลังสำรวจ", Category="Medicine", BagGroup="Medicine", Price=0, ForSale=false, ExpVitalityTonic=true, Icon="rbxassetid://83551706237368", Emoji="", Accent=Color3.fromRGB(96, 200, 110), Desc="Instantly ends a pig's Resting time after an Expedition so it can go again.", DescTH="ล้างเวลาพักฟื้นหลังออกสำรวจทันที ส่งหมูตัวนี้ออกสำรวจต่อได้เลย" }),
I034 = table.freeze({ Id="I034", Name="Focus Re-stat Potion", TH="น้ำยารีสเตตัสเจาะจง", Category="Medicine", BagGroup="Medicine", Price=0, ForSale=false, ExpFocusRestat=true, RestatFloor=0.50, Icon="rbxassetid://91449892328731", Emoji="", Accent=Color3.fromRGB(70, 150, 236), Desc="Re-rolls ONE stat you choose, never below 50% of the pig's cap.", DescTH="รีสุ่มสเตตัส 1 ค่าที่เลือกเอง ไม่ต่ำกว่า 50% ของเพดาน" }),
I035 = table.freeze({ Id="I035", Name="Prime Re-stat Potion", TH="น้ำยารีสเตตัสพรีเมียม", Category="Medicine", BagGroup="Medicine", Price=0, ForSale=false, ExpPrimeRestat=true, RestatFloor=0.45, Icon="rbxassetid://137627860759500", Emoji="", Accent=Color3.fromRGB(150, 96, 226), Desc="Re-rolls all 4 stats, each at least 45% of the pig's cap.", DescTH="รีสุ่มสเตตัสทั้ง 4 ค่า ทุกค่าไม่ต่ำกว่า 45% ของเพดาน" }),
I036 = table.freeze({ Id="I036", Name="Cap Reroll Potion", TH="น้ำยารีเพดาน", Category="Medicine", BagGroup="Medicine", Price=0, ForSale=false, ExpCapReroll=true, SecretOnly=true, Icon="rbxassetid://89672479865110", Emoji="", Accent=Color3.fromRGB(236, 120, 200), Desc="Secret pigs only: re-rolls the stat cap (Potential 3-5 stars, never more than 1 star lower).", DescTH="ใช้ได้กับหมู Secret เท่านั้น: สุ่มเพดานสเตตัสใหม่ (ศักยภาพ 3-5 ดาว ลดได้ไม่เกิน 1 ดาว)" }),
I037 = table.freeze({ Id="I037", Name="Airship Speed-up Ticket", TH="ตั๋วเร่งเรือเหาะ", Category="Boost", BagGroup="Boost", Price=0, ForSale=false, ExpSpeedTicket=true, Icon="rbxassetid://129838287847698", Emoji="", Accent=Color3.fromRGB(246, 180, 50), Desc="Finishes one of your expeditions right now (only your own trip).", DescTH="เรียกเรือเหาะกลับทันที 1 รอบ (มีผลเฉพาะรอบของเราเอง)" }),
```

## ReplicatedStorage.Shared.Config.PigInformationText
```lua
StateResting={"พักฟื้น","Resting"}, -- [Expeditions 2026-12-17]
```
It is added to the same line as `StateExpedition`.

## StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController (Stats tab, ~line 1532)
```lua
-- [Expeditions 2026-12-17] resting after an expedition (server sets model attribute ExpRestUntil, os.time)
local restLeft = math.floor((tonumber(current:GetAttribute("ExpRestUntil")) or tonumber(record.ExpRestUntil) or 0) - workspace:GetServerTimeNow())
local restSuffix = ""
if restLeft > 0 and pigState ~= "Expedition" then
    pigState = "Resting"
    restSuffix = if restLeft >= 3600 then (" %d:%02d:%02d"):format(restLeft // 3600, (restLeft % 3600) // 60, restLeft % 60) else (" %02d:%02d"):format(restLeft // 60, restLeft % 60)
end
```
The state tile's value is now `stateBadge .. tr("State" .. pigState) .. restSuffix`.

## StarterPlayer.StarterPlayerScripts.UI.GameHUD
GameHUD has 7 tagged spots: lines 4939, 5713, 7111, 7273, 7300, 7368 and 7543 in Studio v798.

1. **Social tab 2 (Co-op)**: shows a card with the button "ไปท่าเรือเหาะ (ปาร์ตี้)". The button calls `Shared.ExpeditionUIOpen:Fire("Coop")`, then the tab returns. The old co-op room UI can no longer be reached.
2. **`openExpedition`**: when `expModalTab ~= "Quests"`, it runs `closeModal()`, then `ExpeditionUIOpen:Fire("Dock")`, then `return`. The Quests tab works as before.
3. **`BAG_PICKER_ITEMS`**: added `I033`-`I036`.
4. **`runItemAction`**: `I037` runs `closeModal()`, then `Fire("Dock")`.
5. **`renderPickPage`**:
   - New flags: `isExpTonic`, `isExpFocus`, `isExpPrime`, `isExpCap`, `isExpItem`.
   - New error texts `EXP_ERR` and helper `expResultText` (Thai/English).
   - Focus potion adds a stat-chooser card with STR/VIT/LUK/AGI buttons.
   - The tonic list shows only resting pigs (`ExpRestUntil > server time`). The Cap potion list shows only Secret breeds.
   - The subtext shows stats, rest time left and potential.
   - The Use button calls `Remotes.ExpeditionAction:InvokeServer("UseItem", pigId, itemId, focusStat)`.

## StarterPlayer.StarterPlayerScripts.UI.HudLayoutGuard (exported whole)
- Added `ExpeditionUI.Window`, `ExpeditionUI.IncidentPopup` and `ExpeditionUI.RewardPopup` to `PANELS`.
- Added `IncidentPopup` and `RewardPopup` to the watch list.

## ReplicatedStorage.Shared.Modules.ItemEffectInfo (exported whole)
Added effect lines for I033-I037, before the I002 case.

## Removed / replaced in Studio
- The old `ServerScriptService.Services.ExpeditionService` and `ReplicatedStorage.Shared.Config.ExpeditionConfig` were deleted and replaced by V2. Copies are in `ServerStorage.Backups.Expeditions_2026-12-17`.
- Old in-flight runs are migrated on load. `LegacyZoneMap` maps old zone ids to new ones, and the run gets a chest when it returns.

## How to restore
1. Open `ServerStorage.Backups.Expeditions_2026-12-17`.
2. Remove the first line `--[[BACKUP Expeditions 2026-12-17]] do return {} end` from each ModuleScript.
3. Move each script back to its original path, replacing the V2 one.
4. Delete `ExpeditionChestService`, `ExpeditionCalculator`, `ExpeditionUI` and `ExpeditionUIOpen`.
