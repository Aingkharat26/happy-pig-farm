# Hand-off — Co-op Breeding Booth (ซุ้มยืมพ่อแม่พันธุ์) 2026-12-15

สเปก: `docs/specs/Co-op_Breeding_Booth.md` · สร้างใน Studio Team Create (ยังไม่ publish — owner publish เอง)

## สรุปสั้น
ผู้เล่นที่ปลดล็อกแล้วตั้งหมูโตเต็มวัย 1 ตัวที่ "ซุ้มยืมพ่อแม่พันธุ์" หน้าฟาร์มตัวเอง ผู้เล่นคนอื่นเดินมากด E ที่ซุ้ม เลือกหมูของตัวเอง (ต่างเพศ) จ่ายเหรียญ แล้วได้ลูกหมู 1 ตัวเกิดในฟาร์มของคนยืมทันที เจ้าของซุ้มได้ค่าบริการหักภาษี 10% หมูเจ้าของซุ้มไม่ถูกแตะ (ไม่มีคูลดาวน์ ไม่หาย) นอกจากถูกล็อกไว้ระหว่างตั้งซุ้ม

## การตัดสินใจออกแบบ (ตาม brief)
| เรื่อง | ค่าที่ใช้ |
|---|---|
| ลูก | 1 ตัว/ครั้ง เกิดทันทีในฟาร์ม Guest (`AcquisitionMethod = "CoopBreeding"`, `Genetics.CoopBreeding = true`) |
| หมู Guest | ต้องผ่าน `Breeding.Reason` เดิม + ต่างเพศกับหมูในซุ้ม; คูลดาวน์ = `PigBreedingConfig.Cooldown × 1.25` |
| หมู Host | ไม่ถูกแก้ไขข้อมูลเลย มีแค่ล็อก (`PigLocks`) |
| ปลดล็อก | ผสมในฟาร์มตัวเองสำเร็จ ≥ 5 ครั้ง (`econ.CoopBooth.HomeBreeds`, attr `HomeBreeds`) **หรือ** `FarmLevel` (อัปเกรดฟาร์ม) ≥ 3 |
| ช่องว่างระดับ | ยืมหมูสูงกว่าหมูตัวเองได้ไม่เกิน +2 ขั้น (`RarityGap`) |
| Limited | ตั้งได้แบบ Showcase เท่านั้น (ไม่มีปุ่มผสม ค่าบริการ 0) และใช้เป็นหมู Guest ไม่ได้ (`LimitedNoBreed`) |
| ยีน | `avg = (ยีน Guest + ยีน Host × 0.8) / 2` → `BreedingLogic.GetChancesFromScore(avg + น้ำยา, Lucky Pass)` สูตรเดิมทุกอย่าง |
| ค่าบริการ | System Fee + Host Fee (0..เพดาน) ตามตารางสเปก; `hostIncome = floor(hostFee × 0.9)`; ส่วนที่เหลือหายจากเกม |
| Stamina | ซุ้มละ 5 แต้ม ฟื้น 1 แต้ม/600 วิ ผูกกับ HostUserId (เซฟใน `econ.CoopBooth.Stamina/StaminaAt`) |
| Guest → Host เดิม | ใช้ซ้ำได้ทุก 900 วิ (เซฟใน `econ.CoopBooth.GuestCD`) |
| ชื่อเสียง | 10 ครั้ง = ป้ายเงิน, 50 = น้ำยายีน Lv.1 ×1 (ไอเทม I010 / ถ้าเต็มส่งจดหมาย), 200 = ป้ายทอง + ฉายา `[ยอดนักเพาะพันธุ์]` |
| ประกาศทั้งเซิร์ฟ | ลูกระดับ Special / Secret |
| ป้ายลอย | owner สั่ง "เอาป้ายออก": ซุ้มปิด = ไม่มี BillboardGui (ปุ่ม E ยังอยู่ให้เจ้าของเปิด) — ป้ายข้อมูลแสดงเฉพาะตอนเปิดซุ้ม |
| Emoji | owner ตั้งกฎ "ห้ามใช้ emoji" → ทุกไอคอนเป็นรูปที่เจนใหม่ (ดูด้านล่าง) |

## ความปลอดภัย / กันโกง
- Server เป็นคนคำนวณทุกอย่าง (โอกาส ราคา เงื่อนไข) client แค่แสดงผล
- Mutex ต่อซุ้ม (`IsBusy`) — คนที่สองได้ `Busy`; ปิดซุ้มระหว่างผสมไม่ได้
- `RequestId` (8–64 ตัว) จำผลล่าสุด 50 รายการ/คน → ส่งซ้ำได้ผลเดิม `Duplicate = true` ไม่หักเงินซ้ำ
- `Revision` ของซุ้ม: เจ้าของเปลี่ยนหมู/ราคา → Revision เปลี่ยน → คำขอเก่าได้ `StaleRevision` (client โหลดใหม่ + แจ้ง)
- ระยะ ≤ 20 studs จากซุ้ม, rate limit 0.35 วิ, ตรวจชนิดข้อมูลทุก remote
- การหักเงิน + ใช้น้ำยา + สร้างลูก + คูลดาวน์หมู Guest อยู่ใน `Economy.Transaction` เดียว (พลาด = ไม่หักเงิน คืนน้ำยา)
- เงิน Host: ถ้าเครดิตไม่สำเร็จ → `econ.CoopBooth.PendingIncome` จ่ายตอนเข้าเกมครั้งถัดไป/เปิด UI ซุ้ม
- Host ออกเกม → ปิดซุ้ม ปลดล็อกหมู เซฟ stamina

### ล็อกหมูที่ตั้งซุ้ม (ทุกทางที่หมูจะหายหรือถูกใช้)
`PigLocks` (ServerScriptService.Pigs) ถูกเช็กใน: `Store.Remove` (ขาย/ออเดอร์ NPC/ทุกการลบ), โรงงาน (`FarmUpgradeAndFactoryService`), เก็บโกดัง (`PigService.StorePig`), ขาย/ประเมินราคา (`PigService` commerce), ออกสำรวจ (`ExpeditionService`), ผสมในฟาร์ม (`Breeding.Reason`). ข้อความ `BoothLocked` TH/EN ใน `Localization` + `PigInformationText`.

## ตำแหน่งใน Studio
| ของ | ที่อยู่ |
|---|---|
| Config | `ReplicatedStorage.Shared.Config.CoopBoothConfig` (ค่าทั้งหมด + `Icons`) |
| สูตรยีน | `ReplicatedStorage.Shared.Modules.BreedingLogic` (+ `GetGeneScore`, `GetCoopParentScore`, `GetChancesFromScore`, `RollFromScore`, `GetPotionBonus`; ของเดิมผลเท่าเดิม) |
| Server | `ServerScriptService.Services.CoopBoothService` (Start ใน `Main`) |
| ล็อก | `ServerScriptService.Pigs.PigLocks` |
| สร้างซุ้ม | `ServerScriptService.World.BuildCoopBooth` (`Build.All()` สร้างใหม่ทั้ง 6 ฟาร์ม) |
| โมเดลซุ้ม | `Workspace.World.FarmPlots["Farm 1..6"].CoopBooth` (ขวาป้ายชื่อฟาร์ม นอกรั้ว หันออก) |
| UI | `StarterPlayer.StarterPlayerScripts.UI.CoopBoothUI` (+ toast `CoopBoothToast`) |
| Remotes | `ReplicatedStorage.Remotes.CoopBooth`: `GetBoothInfo`, `OpenBooth`, `CloseBooth`, `GetCoopChances`, `RequestCoopBreed` (RemoteFunction), `BoothUpdated`, `CoopBreedResult` (RemoteEvent) |
| HUD | `HudLayoutGuard.PANEL_GUIS` + `"CoopBoothUI"` (ซ่อนไอคอน HUD ตอนเปิดหน้าต่าง) |

Repo: `src/Shared/Config/CoopBoothConfig.lua`, `src/Shared/Modules/BreedingLogic.lua`, `src/Server/Services/CoopBoothService.lua`, `src/Server/Pigs/PigLocks.lua`, `src/Server/Pigs/PigBreedingService.lua`, `src/Server/Data/PigDataStore.lua`, `src/Server/World/BuildCoopBooth.lua`, `src/Server/Main.server.lua`, `src/Client/UI/CoopBoothUI.client.lua`. สคริปต์ที่ไม่มีใน repo (PigService, ExpeditionService, FarmUpgradeAndFactoryService, Localization, PigInformationText, HudLayoutGuard): ดู `docs/PATCHES_COOP_BREEDING_BOOTH_2026-12-15.md`.

## ไอคอน (เจนใหม่ทั้งหมด ไม่มี emoji)
สคริปต์: `tools/gen_coop_booth_icons.py` (Pillow, สไตล์สติกเกอร์ Cozy Valley) → `assets/ui/coop_booth/*.png` + `contact_sheet.png`; รายการ ID: `assets/ui/coop_booth/asset_ids.json`

| ไอคอน | Asset ID | ใช้ที่ |
|---|---|---|
| Booth | 101951707267351 | หัวหน้าต่าง |
| Pig | 124662608575886 | สำรอง |
| Gene | 86972135127130 | ยีน (รายการหมู, การ์ด Host, สูตร, ป้ายลอย) |
| Coin | 108138813772708 | ราคารวม (UI + ป้ายลอย) |
| Stamina | 78045363149522 | Stamina |
| Rest | 87125682611510 | ซุ้มพัก / รอคูลดาวน์ |
| Bell | 80301301267571 | แจ้งเตือนรายได้ Host |
| Celebrate | 112240773822689 | ประกาศทั้งเซิร์ฟ |
| Heart | 129021255261524 | ปุ่มผสม, ผสมติด, ป้ายไม้ซุ้ม |
| Star | 84596049031322 | ชื่อเสียงซุ้ม, Showcase |
| Lock | 119133557142258 | ปุ่มผสมถูกล็อก, ยังไม่ปลดล็อก |
| Warning | 77007050449198 | ข้อความผิดพลาด |
| PotionLv1/2/3 | 110178762026011 / 115040052080401 / 90876849785476 | ปุ่มน้ำยายีน |
| Male / Female | 131338234563371 / 113061172488352 | เพศหมู |
| Check | 110172871396999 | เปิดซุ้ม / สถานะเปิด |
| Refresh | 118733866088317 | อัปเดตซุ้ม |
| Stop | 80202837262390 | ปิดซุ้ม / สถานะปิด |

## สำรอง
`ServerStorage.Backups.CoopBooth_2026-12-15` (Disabled): BreedingLogic, PigBreedingService, PigService, PigDataStore, ExpeditionService, FarmUpgradeAndFactoryService, PigInformationText, Localization, Main, HudLayoutGuard (ต้นฉบับก่อนแก้) + `CoopBoothService_v1` (เวอร์ชันระหว่างทาง)

## ผลทดสอบ (Studio Play, data ในหน่วยความจำ ไม่แตะ DataStore จริง)
ทดสอบคนเดียวด้วยธง Studio-only `CoopBoothService.TestAllowSelf / TestSkipDistance / TestViewAsGuest` (ใช้ได้เฉพาะ `RunService:IsStudio()`), สคริปต์ทดสอบชั่วคราวใน ServerScriptService (ลบแล้ว)

| เคส | ผล |
|---|---|
| ยังไม่ปลดล็อก (HomeBreeds 0, Lv.2) เปิดซุ้ม | `CoopLocked` ✔ |
| `AddHomeBreed` ×5 | HomeBreeds = 5 + attribute ✔ |
| Host Fee 15,001 / −1 (Legend เพดาน 15,000) | `FeeOutOfRange` ทั้งคู่ ✔ |
| เปิดซุ้ม Legend Fee 5,000 | เปิด, Revision 1, หมูโชว์บนแท่น ✔ |
| หมูที่ตั้งซุ้ม: `Store.Remove` / `StorePig` / `Breeding.Reason` | false / `BoothLocked` / `BoothLocked` ✔ |
| โอกาส Epic + Legend (avg 61) | Server = สูตร ทุกช่อง (C 57.37, U 21.18, R 15.67, E 4.51, L 0.98, Sp 0.29, Se 0) ✔ |
| สุ่มจริง 20,000 ครั้ง vs โอกาส | C 57.58/57.37, U 20.72/21.18, R 15.90/15.67, E 4.54/4.51, L 0.92/0.98, Sp 0.33/0.29 ✔ |
| Guest Uncommon กับ Legend (ห่าง 3 ขั้น) | `RarityGap` ✔ · เพศเดียวกัน `BreedSex` ✔ · Rare (ห่าง 2) ผ่าน ✔ |
| ใช้หมูในซุ้มเป็นหมู Guest | `BoothLocked` ✔ |
| Revision เก่า | `StaleRevision` ✔ |
| ผสมจริง Legend Fee 5,000 | จ่าย 15,000, Host ได้ 4,500 (เล่นคนเดียว delta −10,500 ตรง) ✔, ลูก E004 Epic, พ่อแม่ L001/E001, CoopBreeding flag ✔, หมู Guest คูลดาวน์ 4,500 วิ (3600×1.25) ✔, หมู Host คูลดาวน์ 0 ✔, Stamina 5→4 (เซฟ) ✔, Popularity 1 ✔ |
| RequestId ซ้ำ | `Duplicate = true`, เงินไม่ถูกหักซ้ำ, ไม่มีลูกเพิ่ม ✔ |
| Guest ใช้ซุ้มเดิมซ้ำทันที | `GuestCooldown` 899 วิ (เซฟใน GuestCD) ✔ |
| หมู Guest ที่เพิ่งผสม | `BreedCooldown` ✔ |
| ซุ้ม `IsBusy` (จำลองอีกคนกำลังผสม) | ผสม `Busy`, ปิดซุ้ม `Busy` ✔ |
| Stamina 0 | `NoStamina` NextIn 599 ✔ → +601 วิ = 1 ✔ → +6,000 วิ = 5/5 (ไม่เกิน Max) ✔ |
| เงิน 100 | `Insufficient` ✔ · น้ำยา Lv.3 ไม่มีของ `NoGeneVial` ✔ |
| ผสมครั้งที่ 2 (Rare) | สำเร็จ, Stamina 3, Popularity 2 ✔ |
| ปิดซุ้ม | ปลดล็อกหมู ✔ |
| Limited | เปิดเป็น Showcase (fee 0) ✔, ผสมกับ Showcase `Showcase` ✔, Limited เป็น Guest `LimitedNoBreed` ✔ |
| คอกเต็ม | `FarmFull` ✔ (ลูกหมูจะ spawn ได้เมื่อคอกมีที่ ถ้า spawn ไม่ได้ record ยังอยู่และ spawn ตอนเข้าเกม) |
| Console | ไม่มี Lua error จาก CoopBooth |

รอบไอคอน (หลังลบ Emoji): ไอคอนขึ้นครบทั้ง UI และป้ายลอย (Gene/Coin/Stamina), ป้ายไม้ซุ้มมีไอคอนหัวใจทั้ง 6 ซุ้ม, Console 0 error ทั้ง Client/Server; สแกน Emoji ในสคริปต์ซุ้มทั้ง 4 = 0

ภาพหน้าจอ (`docs/screenshots/coop_booth/`): `host_desktop_914x572.jpg`, `guest_desktop_914x572.jpg`, `guest_galaxy_a06_800x360.jpg`, `host_iphone7_667x375.jpg`

## สิ่งที่ยังค้าง
- owner Publish place เอง
- ทดสอบ 2 ผู้เล่นจริง (Team Test / เซิร์ฟจริง) — ทดสอบคนเดียวใช้ธง Studio แทน
- ป้ายสีเงิน/ทองเปลี่ยนสีป้ายไม้ + ขอบป้ายลอย (ยังไม่มีโมเดลป้ายพิเศษแยก)
- ระบบ Farm Level / EXP เป็นงานอีก session (ไม่ได้อยู่ในงานนี้)

## วิธีทำต่อ
- ปรับตัวเลข: `CoopBoothConfig` (Fees, Stamina, Cooldown, Milestones, ตำแหน่ง `BoothOffsetRight/Look`) แล้ว `require(ServerScriptService.World.BuildCoopBooth).All()` ใน command bar ถ้าเปลี่ยนตำแหน่ง/หน้าตาซุ้ม
- เปิดหน้าต่างทดสอบ: Play แล้ว (Client) `workspace:SetAttribute("CoopBoothOpenFarm", 1)`; ดูหน้า Guest ของซุ้มตัวเอง: สคริปต์ server ชั่วคราว `require(CoopBoothService).TestViewAsGuest = true` (+ `TestAllowSelf`, `TestSkipDistance`)
- ไอคอนใหม่: แก้/เพิ่มใน `tools/gen_coop_booth_icons.py` → รัน → อัปโหลด (Studio MCP `upload_image` จาก `python -m http.server`) → ใส่ ID ใน `CoopBoothConfig.Icons`
