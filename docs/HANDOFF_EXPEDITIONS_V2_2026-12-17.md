# Hand-off: ระบบสำรวจ V2 (Expeditions V2) 2026-12-17/18

ทำใหม่ทั้งระบบแทนระบบสำรวจเดิม ตามสเปก `expeditions-system-design-spec.md` และคำสั่ง owner:

- ไม่มีสเตตัสถาวร +1..+3 หลังสำรวจแล้ว ผู้เล่นต้องหาวัตถุดิบมาคราฟยารีสเตตัสเอง
- มี 10 โซน (โซน = ด่าน)
- UI ระหว่างเดินทางเป็นภาพ มีหมูเราและหมูเพื่อนอยู่บนเรือ ฉากตรงกับโซน และพับเก็บได้
- จบรอบแล้วหีบไปวางหน้าฟาร์ม เปิดรับของแล้วหีบหายไป
- คงสถานะพักฟื้นไว้ ให้ VIT และยาฟื้นพลังมีประโยชน์ และกันการส่งหมูตัวเดิมซ้ำ ๆ
- วัตถุดิบทุกชนิดคราฟเป็นยาได้ที่โต๊ะคราฟ
- มี "น้ำยารีเพดาน" สำหรับหมู Secret เท่านั้น และสูตรทำยาก

Studio: TeamCreate "[BETA TEST] Raise a Piggy!" (PlaceId 117448148254928) **v798 เซฟแล้ว ยังไม่ publish**
แท็กสำหรับค้นหาทุกจุดที่แก้: `[Expeditions 2026-12-17]`

## 1. สคริปต์ใหม่ (สร้างใหม่ทั้งหมด)

| Studio path | ไฟล์ใน repo | หน้าที่ |
|---|---|---|
| `ReplicatedStorage.Shared.Config.ExpeditionConfig` | `src/Shared/Config/ExpeditionConfig.lua` | ข้อมูล 10 โซน, tier, incident, relic, สูตรคำนวณ, asset ID ทุกรูป (ตาราง `A`) |
| `ReplicatedStorage.Shared.Modules.ExpeditionCalculator` | `src/Shared/Modules/ExpeditionCalculator.lua` | คำนวณคะแนนหมู/ทีม, tier, เวลาเดินทาง, เวลาพักฟื้น (ใช้ร่วมกัน client/server) |
| `ServerScriptService.Services.ExpeditionService` | `src/Server/Services/ExpeditionService.lua` | ระบบหลักฝั่ง server: Launch, Co-op, incident, กลับบ้าน, หีบ, พักฟื้น, ใช้ยา, softlock repair, migrate รอบเก่า |
| `ServerScriptService.Services.ExpeditionChestService` | `src/Server/Services/ExpeditionChestService.lua` | วางหีบหน้าฟาร์มของเจ้าของ (สีตาม tier), ProximityPrompt + Click, ลบหีบหลังเปิด |
| `StarterPlayer.StarterPlayerScripts.UI.ExpeditionUI` (LocalScript) | `src/Client/UI/ExpeditionUI.client.lua` | หน้าต่างท่าเรือเหาะ (แท็บ Solo/Co-op/Trips/Relics), แถบดูการเดินทาง, ปุ่มพับเป็นแคปซูล, popup เหตุการณ์, popup รางวัลหีบ, ป้ายพักฟื้นเหนือหมู |
| `ReplicatedStorage.Shared.ExpeditionUIOpen` (BindableEvent) | - | GameHUD ใช้สั่งเปิดหน้าต่าง: `Fire("Dock")` หรือ `Fire("Coop")` |

`Main` (ServerScriptService) เรียก `require(Services.ExpeditionService).Start()` เหมือนเดิม ไม่ต้องแก้

## 2. 10 โซน

| # | Id | ชื่อ | เวลา | พลังแนะนำ | พักฟื้น | ธีม (+25%) | วัตถุดิบทั่วไป / หายาก | เหรียญฐาน |
|---|---|---|---|---|---|---|---|---|
| 1 | mushroom_woods | ป่าเห็ดและทุ่งหญ้า | 15 นาที | 120 | 10 นาที | Farm, Nature | M101 เห็ดหมวกเรืองแสง / M102 โคลเวอร์ภูติ | 60 |
| 2 | treasure_island | เกาะมหาสมบัติ | 30 นาที | 220 | 15 นาที | Pirate, Adventurer | M103 เหรียญโจรสลัด / M104 เศษแผนที่สมบัติ | 170 |
| 3 | sakura_valley | หุบเขาภูตซากุระ | 45 นาที | 360 | 20 นาที | Sakura, Spirit | M105 กลีบซากุระ / M106 ประกายโคมภูต | 310 |
| 4 | abyssal_trench | ร่องสมุทรลึก | 60 นาที | 520 | 25 นาที | Ocean, Diver | M107 ไข่มุกทะเล / M108 ปะการังห้วงลึก | 480 |
| 5 | crystal_cavern | ถ้ำผลึกน้ำแข็ง | 90 นาที | 720 | 35 นาที | Ice, Crystal | M109 เศษน้ำแข็ง / M110 ผลึกออโรร่า | 670 |
| 6 | volcano_forge | โรงตีเหล็กภูเขาไฟ | 120 นาที | 950 | 45 นาที | Fire, Dragon | M111 แร่ลาวา / M112 เกล็ดมังกร | 880 |
| 7 | candy_cloud | อาณาจักรเมฆลูกกวาด | 180 นาที | 1200 | 55 นาที | Sweet, Dessert | M113 ลูกกวาดเมฆ / M114 น้ำตาลสายรุ้ง | 1110 |
| 8 | clockwork_city | นครฟ้าจักรกล | 240 นาที | 1500 | 65 นาที | Tech, Mecha | M115 เฟืองทองเหลือง / M116 แกนพลังเมฆา (Legendary) | 1360 |
| 9 | cosmic_ruins | วิหารห้วงอวกาศ | 300 นาที | 1850 | 75 นาที | Cosmic, Star | M117 ละอองดาว / M118 แก่นเนบิวลา (Legendary) | 1620 |
| 10 | star_palace | พระราชวังดาราสวรรค์ | 360 นาที | 2300 | 90 นาที | Celestial, Royal, Mythic | M119 ขนนกสวรรค์ / M120 หัวใจดารา (Legendary) | 1900 |

- ปลดล็อกทีละโซน: ต้องเคลียร์โซนก่อนหน้าได้ระดับ **เงิน (Silver) ขึ้นไป** (`UnlockRule = "PrevSilver"`)
- **Tier หีบ** คิดจาก คะแนนทีม ÷ พลังแนะนำ
  - ทองแดง ≥ 0.5 (เหรียญ ×0.6)
  - เงิน ≥ 0.8 (×1.0)
  - ทอง ≥ 1.1 (×1.4)
  - รุ้ง ≥ 1.5 (×1.8)
  - ต่ำกว่า 0.5 ออกเดินทางไม่ได้
- **คะแนนหมู** = พลังหมู + floor(√น้ำหนักกก. × 5), หมูตรงธีม ×1.25, หมู Secret ×1.15
- **AGI** ลดเวลาเดินทาง 0.25% ต่อแต้ม (สูงสุด 30%)
- **LUK** เพิ่มโอกาส Great Success (ได้รางวัล ×2): 5% + 0.25% ต่อแต้ม (สูงสุด 35%)
- **VIT** ลดเวลาพักฟื้น 0.5% ต่อแต้ม (สูงสุด 50%)
- **ช่องเรือ**: ฟรี 2 ช่อง ช่องที่ 3 ได้จาก Game Pass (`SlotGamepassId = 0` เป็นตัวแทน รอ owner สร้าง)
- **Instant Return**: ใช้ตั๋วเร่ง I037 ได้ทันที ส่วนแบบ Robux ใช้ `InstantReturnProductId = 0` เป็นตัวแทน (ซ่อนปุ่มไว้จนกว่าจะใส่ id)
- **Co-op**
  - ผู้เล่น 2-4 คน ใช้ช่องหมูรวม 4 ช่อง คนละไม่เกิน 2 ตัว
  - โบนัส +10% ต่อเพื่อน 1 คน (สูงสุด +30%)
  - กันคนเกาะ: 70% แบ่งตามพลังที่ใส่ อีก 30% แบ่งเท่ากัน
  - ทุกคนต้องกด Ready แล้วหัวห้องกด Launch
  - ทุกคนได้หีบของตัวเองที่หน้าฟาร์มของตัวเอง
- **เหตุการณ์ระหว่างทาง (incident)**: เกิด 1 ครั้งตอนเดินทางได้ 50% มี 3 แบบ ได้แก่ หีบในซากเรือ, พายุ, จุดแร่หายาก
  - ถ้าไม่ตอบ ระบบเลือกทางปลอดภัยให้เมื่อกลับถึงบ้าน
  - ตอบได้ครั้งเดียว ตอบซ้ำจะได้ "Invalid"
- **โบราณวัตถุ (relic)**: 10 ชุด ชุดละ 3 ชิ้น ดรอปจากหีบ
  - ครบชุดแล้วได้บัฟถาวร เช่น ป่าเห็ด เหรียญ +5%, โจรสลัด Great +3%, ซากุระ พักฟื้น -10%
  - **หมายเหตุ:** บัฟบางชุดต่างจากตัวอย่างในสเปก (ปรับให้ตรงกับระบบที่มีอยู่จริง) ดูรายละเอียดใน `ExpeditionConfig.Relics`

## 3. วัตถุดิบ, ยา และสูตรคราฟ (โต๊ะคราฟเดิม, remote `FarmFactory` → `Craft`)

| สูตร | ได้ | วัตถุดิบ | เหรียญ |
|---|---|---|---|
| R_REROLL | I013 น้ำยารีสเตตัส | M101×6, M103×4, M105×3, M102×1 | 200 |
| R_REROLL_OLD | I013 น้ำยารีสเตตัส (สูตรเก่า) | M002×2, M005×2, M003×1 | 120 |
| R_VIT_TONIC | I033 ยาฟื้นพลังสำรวจ | M107×4, M105×3, M108×1 | 300 |
| R_SPEED_TICKET | I037 ตั๋วเร่งเรือเหาะ | M103×6, M109×4, M113×4 | 500 |
| R_FOCUS | I034 น้ำยารีสเตตัสเจาะจง (เลือก 1 ค่า, ขั้นต่ำ 50% ของเพดาน) | M109×6, M111×5, M110×2, M112×1 | 900 |
| R_PRIME | I035 น้ำยารีสเตตัสพรีเมียม (ทั้ง 4 ค่า, ขั้นต่ำ 45%) | M113×8, M115×6, M114×2, M116×1 | 2,500 |
| R_CAP | **I036 น้ำยารีเพดาน (หมู Secret เท่านั้น)** | M116×3, M118×3, M120×2, M117×15, M119×10, M110×4 | 25,000 |

- น้ำยารีเพดาน I036 สุ่มดาว Potential ใหม่ด้วยน้ำหนัก 3★=5, 4★=35, 5★=60 และไม่ลดต่ำกว่าเดิมเกิน 1 ดาว
  - server ตรวจเองว่าเป็นหมู Secret ถ้าไม่ใช่จะตอบ `CapSecretOnly` และ UI แสดง "ใช้ได้กับหมู Secret เท่านั้น"
- ไอเทม I033-I037 ไม่ขายในร้าน (`ForSale=false`) ได้จากการคราฟหรือดรอปจากหีบเท่านั้น
  - ข้อความผลของไอเทมอยู่ใน `ItemEffectInfo`
  - ในกระเป๋ากดใช้ได้ผ่านหน้าเลือกหมู (GameHUD `renderPickPage`)
  - I037 กดแล้วจะเปิดท่าเรือเหาะ
- ยาฟื้นพลัง I033 ใช้ได้กับหมูที่กำลังพักฟื้นเท่านั้น

## 4. สถานะหมู

`พร้อม (Ready)` → `กำลังสำรวจ (Expedition)` → `พักฟื้น (Resting)`

- **กำลังสำรวจ**: ฟิลด์ `ExpeditionId` ในเรคคอร์ด ระบบเดิมตรวจฟิลด์นี้อยู่แล้ว จึงห้ามขาย ห้ามผสม ห้ามแปรรูป ห้ามส่งออเดอร์ และโมเดลหมูถูกเอาออกจากคอก
- **พักฟื้น**: ฟิลด์ `ExpRestUntil` (os.time) ถูกเซฟใน `PigDataStore.migrate`
  - มี attribute บนโมเดลหมู
  - แสดงบนการ์ดข้อมูลหมู (Stats → สถานะ "พักฟื้น mm:ss")
  - มีป้ายเหนือหมูในคอก
  - ส่งหมูออกสำรวจซ้ำไม่ได้จนหมดเวลา (server ตอบ `Resting`)
- Admin "รีเซ็ตคูลดาวน์" (RewardsAndAdminService ResetCooldowns) ล้าง `ExpRestUntil` ด้วย

## 5. Asset ID

ทุกรูปเจนใหม่ ไม่มี emoji ไฟล์ PNG และ `asset_ids.json` อยู่ที่ `assets/ui/expeditions_2026-12-17/` สคริปต์เจนรูปคือ `tools/gen_expedition_art.py`

- ฉาก z01-z10:
  - 87987044955044, 78012735132494, 134041435241220, 130252169352443, 83557522971070
  - 131518616795871, 82802217384908, 121390664504785, 123438822814674, 81429169912373
- เรือเหาะ: ชั้นหลัง 115651392561358, ชั้นหน้า 90090176870111
- หีบ (ปิด/เปิด):
  - ทองแดง 91652999050514 / 126102958278333
  - เงิน 127241587781269 / 107295730669978
  - ทอง 118494367316663 / 96162100586042
  - รุ้ง 74826912783987 / 105557434991780
- ไอคอน tier: ทองแดง 108164932443461, เงิน 116724844702043, ทอง 78220265009634, รุ้ง 113791853642823
- ไอคอนสถานะ: พร้อม 110172871396999, สำรวจ 81392624586942, พักฟื้น 98257292821000
- ไอเทม: I033 83551706237368, I034 91449892328731, I035 137627860759500, I036 89672479865110, I037 129838287847698
- วัตถุดิบ M101-M120 ไอคอนโซน (thumb) relic ไอคอน UI และไอคอน incident: ดูใน `asset_ids.json` (รวม 86 รูป)

## 6. สำรองไว้

`ServerStorage.Backups.Expeditions_2026-12-17` เก็บสคริปต์ก่อนแก้ไว้ 14 ตัว:

ExpeditionService (เดิม), ExpeditionConfig (เดิม), CoopBossService, GameHUD, PigDataStore, MaterialRegistry, ItemRegistry, FactoryRecipeConfig, ItemEffectInfo, RewardsAndAdminService, PigInspectController, HudLayoutGuard, PigInformationText, Main

- LocalScript/Script ถูกตั้งเป็น Disabled
- ModuleScript มีบรรทัดแรก `--[[BACKUP Expeditions 2026-12-17]] do return {} end`

**วิธีคืนค่า**

1. ลบบรรทัดแรกของ ModuleScript ออก
2. ย้ายสคริปต์กลับไปตำแหน่งเดิม แทนตัวใหม่
3. ถ้าคืน ExpeditionService เดิม ให้ลบ ExpeditionChestService, ExpeditionCalculator และ ExpeditionUI ใหม่ด้วย

## 7. ทดสอบแล้ว (Studio Play, 2026-12-18)

| เรื่อง | ผล |
|---|---|
| GetData: หมู 4 ตัว, ช่องเรือ 0/2, ปลดล็อก 1 โซน | ผ่าน |
| หน้าต่างท่าเรือ แท็บ Solo/Trips (เดสก์ท็อป + มือถือ 667x375) | ผ่าน (แก้ลำดับแท็บแล้ว) |
| ออกสำรวจเดี่ยว โซน 1 หมู 3 ตัว | ผ่าน, tier รุ้ง, 851 วินาที (AGI ลดเวลา) |
| หมูที่ออกสำรวจถูกล็อก (`ExpeditionId` ถูกตั้ง, โมเดลถูกเอาออก) | ผ่าน |
| แถบดูการเดินทาง: ฉากโซน, เรือเหาะ, หมูบนเรือ, % และเวลา, ชิปธีม | ผ่าน (ขยายหมูบนเรือให้เห็นชัดขึ้น) |
| Admin rush (`StudioRush`) แล้วหีบรุ้งโผล่หน้าฟาร์ม (ProximityPrompt ของเจ้าของ) | ผ่าน |
| เปิดหีบ: เหรียญ 135, M001×1, M101×7, M102×2, relic ป่าเห็ด ×1, popup รางวัล, หีบหายไป | ผ่าน |
| พักฟื้นหลังกลับ: 8-9 นาที (VIT ลดจาก 10 นาที), ส่งซ้ำโดนปฏิเสธ `Resting`, โซน 2 ปลดล็อก | ผ่าน |
| คราฟ R_VIT_TONIC และ R_FOCUS ผ่าน remote `FarmFactory` จริง | ผ่าน |
| ยาฟื้นพลัง I033 กับหมูที่พักฟื้น → หายพักทันที | ผ่าน |
| น้ำยาเจาะจง I034 (STR): 14 → 34 (เพดาน 40, ขั้นต่ำ 20) | ผ่าน |
| น้ำยารีเพดาน I036 กับหมูที่ไม่ใช่ Secret → `CapSecretOnly` | ผ่าน |
| เหตุการณ์ตอนเดินทางได้ 50% → popup "พบหีบในซากเรือ!" + ปุ่มเหตุการณ์บนแถบ, ตอบ Risk → CoinLoss, ตอบซ้ำ → Invalid | ผ่าน |
| พับแถบเป็นแคปซูล / ปิดแถบ (เรือยังบินต่อ) บนมือถือ 667x375 | ผ่าน ไม่ทับปุ่มขวาล่าง |
| 800x360: UIScale คำนวณได้ 0.81 หน้าต่างอยู่ในจอ | ผ่านจากการคำนวณ |
| Console: ไม่มี Lua error | ผ่าน |

ภาพหน้าจออยู่ที่ `docs/screenshots/expeditions_2026-12-17/` (01-09)

## 8. ยังค้าง / ข้อจำกัด

1. **ต้องให้ owner กด Publish เอง** (เซฟ TeamCreate v798 แล้ว)
2. ใส่ id จริงของ Game Pass ช่องที่ 3 (`ExpeditionConfig.SlotGamepassId`) และ dev product Instant Return (`InstantReturnProductId`) ตอนนี้เป็น 0
3. **ทดสอบ rejoin ใน Studio ไม่ได้**: Studio ไม่บันทึกข้อมูลหมูเลย (ค่า STR ที่รีไปแล้วก็กลับเป็นค่าเดิม)
   - รอบสำรวจ หีบ และเวลาพักฟื้นเก็บอยู่ใน PigDataStore เดียวกับหมู จะคงอยู่หลังเข้าเกมใหม่ในเซิร์ฟเวอร์จริง
   - หีบจะถูกวางใหม่ตอนเข้าเกม
   - ควรทดสอบซ้ำหลัง publish
4. Co-op 2-4 คนต้องทดสอบด้วยผู้เล่นจริงหลายคน (ทดสอบใน Studio คนเดียวไม่ได้)
5. ป้ายพักฟื้นเหนือหมูในคอก: โค้ดสร้าง BillboardGui ครบและตรวจแล้วว่ามีจริง แต่ `screen_capture` ของ Studio ไม่แสดง BillboardGui จึงยังไม่มีภาพยืนยัน ควรดูด้วยตาใน Play
6. ยังไม่มีหมู Secret ในเซฟทดสอบ จึงยังไม่ได้ลอง I036 กับหมู Secret จริง (ทดสอบแค่การปฏิเสธ)
7. สมดุล: ทีมหมูแข็งได้ tier รุ้งในโซน 1-2 ง่าย ถ้าต้องการให้ยากขึ้นให้ปรับ `RecommendedPower` ใน config
8. `src/Client/UI/GameHUD.client.lua` และ PigInspectController ใน repo ยังเก่ากว่า Studio มาก (ทีมไม่ได้ export มาหลายรอบ) จึงไม่ได้ export ทั้งไฟล์ จุดที่แก้ดูใน `docs/PATCHES_EXPEDITIONS_V2_2026-12-17.md`
9. ป้ายบนแถบเรือยังเป็นข้อความ (กำลังบินสำรวจ...) ไม่มี emoji

## 9. วิธีทดสอบ / Hook สำหรับ Studio

- **Client** ตั้ง `workspace:SetAttribute("ExpeditionUITest", v)` ค่า v ที่ใช้ได้:
  - `"open:Solo"`, `"open:Coop"`, `"open:Trips"`, `"open:Relics"`
  - `"strip"`, `"pill"`, `"close"`, `"incident"`
- **Server** `ExpeditionAction:InvokeServer("StudioRush")` ใช้ได้ใน Studio หรือกับแอดมิน ทำให้ทุกรอบกลับถึงบ้านทันที
  - Admin Console มีปุ่ม RushExpeditions เดิม (ตั้ง EndsAt = ตอนนี้) ใช้ร่วมกับ V2 ได้
- **เรียก service จริงระหว่าง Play** ต้องใช้ Script ชั่วคราวใน ServerScriptService แล้วเขียนผลลง attribute ของ workspace
  - ห้ามใช้ require ใน execute_luau ตรง ๆ เพราะได้ module คนละ instance
- ปิด popup เข้าเกมก่อนถ่ายภาพ: HappyPigLoadingScreen, RewardsAndAdminUI, NewSystemsUI.Window

## 10. อัปเดต 2026-12-18: แถบเดินทางใช้รูปของเจ้าของ + ฉากเลื่อน `[ExpeditionsArt 2026-12-18]`

Studio TeamCreate v801 (ไม่ publish) • สำรอง `ServerStorage.Backups.ExpeditionsArt_2026-12-18`

**เจ้าของเกมส่งรูปมาเอง** (ฉาก 10 โซนขนาด ~2986x1280 แบบ 21:9 + `airship.png` พื้นโปร่งใส) จึงไม่ได้เจนฉาก/เรือใหม่ ใช้รูปนั้นโดยตรง:
- ต้นฉบับ: `assets/ui/expeditions_2026-12-17/owner_art/` • ไฟล์ที่ย่อแล้ว (กว้าง 1024 คง 21:9, เรือตัดขอบโปร่งใสออก 1024x578): `owner_art/processed/` • สคริปต์ `tools/gen_expeditions_owner_art.py` • ID: `owner_art/asset_ids.json`

**แถบเดินทาง (TravelStrip) ใหม่** ขนาดออกแบบ 560x240 (ฉาก 560x180 + แถบล่าง 60), UIScale ย่อตามจอ (`fitScale(strip, 560, 240, 300, 180)`)
- `Scene` (Frame, ClipsDescendants, ZIndex 1) → `Pan` (ImageLabel 660x283, Crop) เลื่อน X จาก -8 ถึง -92 ตาม % (ease ไปหาค่าจริง) + drift ±6 px + `Wind1..6` เส้นลม
- `Scene.Airship` (ZIndex 2) สูง 108 (60% ของฉาก) กว้าง 191, AnchorPoint 0.5; กลางเรือ X = 0.25 → 0.78 (ขอบซ้าย 0.08 ตอน 0%), bob ±4 px, หมุน ±1.5°
- `Scene.Airship.PigDeck` (ZIndex 3) Position (0.24, 0.47) Size (0.36, 0.25) ของรูปเรือ = ช่องดาดฟ้ากลางลำ, หมูแต่ละตัว aspect 1:1 สูงเท่าดาดฟ้า, กว้างสูงสุด 1/n
- ปุ่มบนฉาก (ZIndex 10): `Collapse` (ui_collapse) มุมขวาบนห่าง 10 px, `IncidentBtn` ซ้ายของปุ่มพับ, `RunSwitch` ซ้ายบน, `PartyTag` ซ้ายล่าง (โหมดปาร์ตี้) — **ไม่มีปุ่ม X ปิดแล้ว** (ไม่มี action ยกเลิกการสำรวจในระบบ)
- `BottomBar`: `Dock` (ui_dock_gold), `Zone` #FFD54F 20px, `Theme` ชิป (ตัวทอง 16px ขอบทอง), `Clock` + `Time`, `Progress` (UIStroke ครีม, Fill ไล่สีทอง→เขียว, `Pct` กลางหลอด), `LootChest` = `Config.Tiers[run.LootTier].Chest`
- ตัวแปร Studio-only: workspace attribute `ExpeditionUIProgress` (0..1) บังคับ % เพื่อทดสอบภาพ

**โซน 7 → ทะเลทรายพีระมิดทอง** (Id `candy_cloud` คงไว้): ตารางข้อ 2 แถว 7 ตอนนี้คือ

| 7 | candy_cloud | ทะเลทรายพีระมิดทอง | 180 นาที | 1200 | 55 นาที | Desert, Ancient, Adventurer | M113 ทรายทองคำ / M114 ด้วงสคารับทอง | 1110 |

ชุดโบราณวัตถุโซน 7 = ชุดฟาโรห์ทองคำ (บัฟ Rare +5% เดิม). BreedTags: E007 + Desert, E004 + Ancient.

**การ์ดโซน/แบนเนอร์ในท่าเรือ:** `Thumb` ทุกโซน = รูปย่อจากรูปของเจ้าของ, แบนเนอร์ใช้ `Scene` ใหม่อยู่แล้ว

**วิธีทดสอบที่ใช้:** temp Script `_ExpArtTest` ใน ServerScriptService (ลบแล้วก่อน Save) ฟัง workspace attr `ExpArtInject` = zoneId แล้วใส่ run ปลอม (`_ArtTest=true`, 1-4 breeds, LootTier, ThemeCount, Coop) ลง `PigDataStore.Expeditions(player)`; ฝั่ง client ตั้ง `ExpeditionUIProgress` + `ExpeditionUITest=strip|pill`; มือถือใช้ `StudioDeviceSimulatorService` (samsung_galaxy_a06 + `SetResolutionAsync(667,375)` / `(800,360)`). ก่อนถ่ายภาพปิด `NewSystemsUI` (มี Backdrop มืด), `OfflineProgressToast`, `HappyPigLoadingScreen`, `RewardsAndAdminUI`.

ภาพ: `docs/screenshots/expeditions_2026-12-18/` (desktop โซน 1/4/7/10 ที่ 0/50/100%, แบบพับ, การ์ดโซน, มือถือ 667x375 + 800x360)

## 11. อัปเดต 2026-12-18 (รอบ 3): หมูยืนบนดาดฟ้า (แก้ "หมูลอย")
- PigDeck = ช่วงดาดฟ้าที่วัดจากรูปเรือจริง (x 379-558 / 1024, y 0.46-0.75); เท้าหมูอยู่ใต้เส้นกราบเรือ (y 0.715)
- HullFront = รูปเรือเดียวกัน crop (300,295,380,185) วางทับหมู ZIndex 4 → ราว/ตัวเรือบังขาหมู
- เรือ 65% ของความสูงฉาก, ไม่มี Rotation (Rotation บน ancestor ทำให้ ViewportFrame ไม่ render)
- ทดสอบ 1/2/3/4 หมู desktop + 667x375 + 800x360, 0 error; รูป `docs/screenshots/expeditions_2026-12-18/pigs_on_deck_*.jpg`
- Studio TeamCreate v806 (ไม่ publish)
## 12. อัปเดต 2026-12-18 (รอบ 4): หีบ 5 ระดับตามรูปของเจ้าของ `[ExpeditionsChests 2026-12-18]`
- ระดับใหม่ **Wood (ไม้)** 25-49% (CoinMult 0.30, วัตถุดิบธรรมดา 1 ชิ้น, ไม่มีวัตถุดิบเก่า/ไอเทม); Bronze .50 / Silver .80 / Gold 1.10 / Rainbow 1.50 คงเดิม; `MinLaunchRatio` 0.50 → 0.25 (รอเจ้าของยืนยัน)
- `ExpV2.Best` (เลขระดับแบบ 4 ขั้น) แปลงครั้งเดียว → `TierV = 2` ผ่าน `Config.LegacyTierIds`; id อื่นเป็นข้อความอยู่แล้ว
- หีบ 3D: `ServerStorage.ExpeditionChestModels.<TierId>` (builder: `tools/build_expedition_chests.luau`), ไม่มี PrimaryPart, WorldPivot = จุดกลางพื้น, หน้า = -Z, attr `HingeRel`/`TopY`; ภายในมี `FX` (Glow PointLight, Sparkle, Aura, OpenBurst), `Lid` (ทุกชิ้นหมุน 105° รอบบานพับ), `Treasure` (เหรียญ)
- FX: Rainbow ออร่า+ประกาย+แสงไล่สี (client `ExpeditionChestFXClient`), Gold แสงอุ่นนิดๆ+ประกายน้อย, Silver แสงเย็นนิดๆ+ประกายจาง, Bronze/Wood ไม่มีแสง
- ChestService: เลือกช่อง `Slot` ว่างต่ำสุด (แก้หีบซ้อนกัน), ระยะห่าง `5.5 + floor(offset/2)*6.5`
- UI: LootChest/มาตรวัด 5 ช่อง/ป๊อปอัปรางวัลใช้รูป `owner_chest_*` (asset: wood 97689496850320, bronze 107019858027988, silver 128322526800556, gold 110395275108427, rainbow 90948272892386)
- Hook Studio: `StudioFakeRun(tier, zoneId, secs)`, `StudioRush(runId, tier)`
- สำรอง: `ServerStorage.Backups.ExpeditionsChests_2026-12-18`; ทดสอบ Play 5 ระดับ + iphone_14 sim, 0 error; รูป `docs/screenshots/expeditions_2026-12-18/chest_tier_*.jpg`; Studio TeamCreate v812 (ไม่ publish)
## 13. อัปเดต 2026-12-18 (รอบ 5): รูปโบราณวัตถุของเจ้าของ `[ExpeditionsRelics 2026-12-18]`
- `Zones[].Relic` ทั้ง 10 โซน = รูปของเจ้าของ (`assets/ui/expeditions_2026-12-17/owner_relics/`, ตัดขอบแล้วย่อเป็น 512 ใน `icon512/`, ดู asset_ids.json)
- หน้าโบราณวัตถุ: ชิ้นที่ 1/2/3 = รูปของชุด + ป้ายเลข (`pieceBadge`), ชิ้นที่ยังไม่มี = เงามืด (`SILHOUETTE` 58,50,44); ป๊อปอัปรางวัลมีป้ายเลขชิ้น
- Hook: `StudioFakeRun(tier, zone, a3 < 0)` → `run.StudioForceRelic` ได้ชิ้นที่ยังขาดแน่นอน (ใช้ได้เฉพาะใน Studio)
- สำรอง: `ServerStorage.Backups.ExpeditionsRelics_2026-12-18`; ทดสอบ desktop + 800x360, 0 error; รูป `relic_*.jpg`; Studio TeamCreate v813 (ไม่ publish)
## 14. อัปเดต 2026-12-18 (รอบ 6): ไอคอนวัตถุดิบ + ไอเทมสำรวจของเจ้าของ `[ExpeditionsMaterials 2026-12-18]` `[ExpeditionsItems 2026-12-18]`
- MaterialRegistry: เปลี่ยนไอคอน M101-M116 เป็นรูปของเจ้าของ (`owner_materials/asset_ids.json`) ส่วน M117-M120 ยังเป็นรูปเดิม (รอเจ้าของแนบไฟล์)
- ItemRegistry: เปลี่ยนไอคอน I033-I037 เป็นรูปของเจ้าของ (`owner_items/asset_ids.json`)
- กระเป๋า (GameHUD):
  - แท็บวัตถุดิบแสดง M101-M120 แล้ว (ก่อนหน้านี้นับจำนวนแต่ไม่แสดง)
  - แท็บยาแสดง I033-I037 แล้ว
- Hook ทดสอบ: `StudioBagPickTest="CRAFT"` (มีแค่ใน Studio)
- Studio TeamCreate v820; repo มี MaterialRegistry.lua และ ItemRegistry.lua เป็นไฟล์ใหม่
- ทดสอบ desktop และจอ 800x360 แล้ว ไม่มี Lua error; รูปอยู่ใน `docs/screenshots/expeditions_2026-12-18/`
## 15. อัปเดต 2026-12-18 (รอบ 7): ลบวัตถุดิบเก่า M001-M006 `[RemoveLegacyMats 2026-12-18]`
- วัตถุดิบที่ผู้เล่นมีอยู่แปลงตาม `LegacyMaterialMap`: M001→M101, M004→M103, M002→M102, M005→M104, M003→M110, M006→M112 (แปลงใน PigDataStore.Open; AddMaterial และ ExpeditionService.grant ก็แปลง id เก่าด้วย)
- สูตรคราฟใหม่:
  - R_GROW_1 = M101×2 + M103×2
  - R_GROW_2 = M101×3 + M103×3 + M102×1
  - R_MED = M101×2 + M102×1
  - R_GENE_1 = M102×2 + M104×2
  - R_GENE_2 = M104×2 + M110×1 + M112×1
  - ลบ R_REROLL_OLD
- ExpeditionConfig: ลบ `Legacy` ของทุกโซน และตั้ง `LegacyMatChance=0`
- PigConfig, DailyQuest, Coop, LiveOps เปลี่ยน id ตามตารางเดียวกัน
- Studio v821; โฟลเดอร์สำรอง `ServerStorage.Backups.RemoveLegacyMats_2026-12-18`
## 16. อัปเดต 2026-12-18 (รอบ 8): ไอคอน M117-M120 ของเจ้าของ
- M117 74605956538920 · M118 122058130122290 · M119 122706222836794 · M120 76186262389509
- วัตถุดิบสำรวจ M101-M120 ใช้รูปของเจ้าของครบทุกตัวแล้ว
- Studio v822