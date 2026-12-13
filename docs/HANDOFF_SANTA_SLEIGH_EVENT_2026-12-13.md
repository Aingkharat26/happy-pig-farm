# Hand-off — Christmas Sleigh Event: โมเดล Santa / กวางน้อย / ลากเลื่อน (Blender live, 2026-12-13)

## สรุป
สร้างใหม่ทั้งหมดใน **Blender 5.3.1 ที่เปิดอยู่บนเครื่อง** (ผ่านซ็อกเก็ต MCP add-on 127.0.0.1:9876, สคริปต์ `blender_live.py`)
ทับ draft เดิมที่ยังไม่เคยทดสอบ (`xmas_build.py` เวอร์ชันเก่าใช้หน่วย stud + หลาย material — เขียนใหม่ทั้งไฟล์)
สไตล์ chibi น่ารักตามชีตอ้างอิง, สีตาม palette: Crimson #C82333, Gold #F2C94C, Pine #2E6F40, Snow #F8F9FA, Reindeer Brown #8D5B4C, Brass #D4A359

## สิ่งที่สร้าง (ซีน `ChristmasSleighEvent` ใน `ChristmasSleighEvent.blend`)
| ชิ้น | ชื่อ object | Tris | ขนาด (ม.) | หมายเหตุ |
|---|---|---|---|---|
| Santa | `Santa` + armature `SantaRig` | 5,396 (< 6,000) | สูง 1.40 | กระดุม/เข็มขัดดำ หัวเข็มขัดทอง แว่นกลมทอง เคราขาว ผมขาวด้านหลัง หมวกแดงพับ ปอมขาว รองเท้า/ถุงมือน้ำตาลเข้ม |
| กวางน้อย | `Reindeer` + armature `ReindeerRig` | 4,638 (< 5,000) | สูงถึงปลายเขา 1.40 | ตาโตมีไฮไลต์ แก้มชมพู เขาเล็กมีกระดิ่งทอง ปลอกคอแดงหมุดทอง+กระดิ่งหน้า สายรัดแดง |
| ลากเลื่อน | `Sleigh_Body`, `Sleigh_GiftSack`, `Sleigh_Lantern`, `Sleigh_LanternGlass`, `Sleigh_Reins`, `Sleigh_Shafts` | รวม 7,474 (< 8,000) | ตัว 3.02 × 1.49 × 1.26 | ขอบทอง ลายก้นหอยทอง แท่นเลื่อนทอง เบาะเขียว+กระดุมทอง พวงสนมีผลฮอลลี่ 2 ข้าง ตะเกียงทองเหลืองบนเสา (แก้วแยก mesh, emissive) กระสอบผ้ากระสอบ+กล่องของขวัญ |
| ของดรอป | `DropItem_GiftBox`, `DropItem_CandyCane` | 580 / 1,224 | 0.51×0.51×0.63 / สูง 0.62 | ลูกกวาดลายเกลียวแดง-ขาว |

- หน่วยเมตร (1 stud = 0.28 m), ด้านหน้า = −Y, ขึ้น = +Z
- สี: vertex color attribute `Col` (byte, corner) + material เดียว `M_XMAS_VCol`; แก้วตะเกียงใช้ `M_XMAS_LanternGlass` (emissive)
- Origin: Santa/Reindeer อยู่กึ่งกลางระหว่างเท้า Z=0; `Sleigh_Body` origin = กึ่งกลาง bbox ตัวลากเลื่อน (สำหรับเอียงตอนเลี้ยว) ชิ้นอื่นของลากเลื่อนเป็นลูกของ `Sleigh_Body`
- Bones: SantaRig = `S_Root, S_Spine, S_Head, Arm_L, Arm_R, Leg_L, Leg_R` (A-pose) · ReindeerRig = `R_Root, R_Body, R_Neck, R_Head, R_Tail, Leg_FL, Leg_FR, Leg_BL, Leg_BR` (skin แบบ rigid ต่อชิ้น)
- Actions: `Santa_SitWave` (เฟรม 1–49 = 2 วิ @24fps, นั่ง ขาเหยียดไปหน้า มือซ้ายถือบังเหียน มือขวาโบก 4 ครั้ง วนลูปได้) · `Reindeer_FlyRun` (เฟรม 1–25 = 1 วิ ควบกลางอากาศ วนลูป)
  - หมายเหตุ: `Santa_SitWave` ไม่ได้ลด S_Root ลง — ตำแหน่งนั่งกำหนดตอนวางบนเบาะ (ดู layout ด้านล่าง)

## Layout ของชุดบิน (พิกัดเทียบ origin ของ `Sleigh_Body`)
| | เมตร | studs |
|---|---|---|
| ราก Santa (`S_Root`) | (0, 0.331, −0.126) | (0, 1.18, −0.45) |
| ราก Reindeer | (0, −2.789, −0.335), scale 1.45 | (0, −9.96, −1.20) |
| origin ลากเลื่อนสูงจากพื้นแท่นเลื่อน | 0.635 | 2.27 |
(แกน Blender: −Y คือด้านหน้า → ใน Roblox คือ LookVector; ค่าเต็มอยู่ใน `exports/build_report.json`)

`SantaSleigh_Assembly.fbx` = ชุดบินแบบ static (Santa ท่านั่งโบกเฟรม 1, กวาง ×1.45 ท่าเหยียดขาเฟรม 19, คาน/สายรัดทอง-แดง, บังเหียนจากมือซ้าย Santa ไปปากกวาง) — ใน .blend ใช้ชื่อ `ASM_*` แต่ตอน export เปลี่ยนชื่อเป็นชื่อจริงชั่วคราว ดังนั้นใน FBX ชื่อเป็น `Santa`, `Reindeer`, `Sleigh_Body`, … เหมือนไฟล์เดี่ยว

## ไฟล์ (บนเครื่อง `D:\ModelPigHappyPigFarm\ChristmasSleighEvent\`)
- `ChristmasSleighEvent.blend` (ไม่ขึ้น git)
- `exports\Santa_Rigged.fbx`, `Reindeer_Rigged.fbx` (มีอนิเมชัน take `SantaRig|Santa_SitWave`, `ReindeerRig|Reindeer_FlyRun`), `Sleigh.fbx`, `SantaSleigh_Assembly.fbx`, `DropItem_GiftBox.fbx`, `DropItem_CandyCane.fbx` (ไม่ขึ้น git — `.gitignore` กัน *.fbx; สำเนาอยู่ใน repo folder บนเครื่องด้วย)
  - FBX: FBX_SCALE_UNITS, −Z forward / Y up, ไม่มี leaf bones, deform bones only, vertex color sRGB
- `scripts\xmas_build.py` (สร้างทั้งหมด), `xmas_lib_base.py` (helper), `xmas_render.py` (เรนเดอร์ตรวจ + contact sheet), `xmas_export.py` (export + ตรวจด้วยการ import กลับ), `xmas_viewport_shot.py` (จับภาพ viewport สด), `blender_live.py` (ส่งโค้ดเข้า Blender)
- `renders\ChristmasSleigh_ContactSheet.png` + ภาพย่อย 4 มุมของแต่ละโมเดล, กวางวิ่ง 4 เฟรม, hero ชุดบิน, Santa ท่านั่ง, ของดรอป, `viewport_live.png`
- ใน repo: `assets/christmas/05_SantaSleighEvent/{scripts,renders,exports/*.json}`

## ทดสอบแล้ว
- รันใน Blender ที่เปิดอยู่จริง (สร้างในซีนแยก `ChristmasSleighEvent`; ทุก datablock ติดแท็ก `xmas` และรันซ้ำจะลบ/สร้างใหม่เฉพาะของตัวเอง ซีน `Scene` เดิมไม่ถูกแตะ)
- นับ tris ผ่านงบทั้งหมด (ลด segment แล้วรอบหนึ่ง: เดิม 7,606 / 6,574 / 12,248)
- เรนเดอร์ EEVEE turnaround 4 มุม + กวางวิ่ง 4 เฟรม + hero + ของดรอป ตรวจด้วยตา → แก้แผงหน้าลากเลื่อนที่ยื่นออกนอกด้านข้างแล้ว
- Export 6 FBX สำเร็จ แล้ว import กลับเข้าซีนชั่วคราวเพื่อเช็ก: ชื่อ object/bone ครบ, มี `Col` ทุก mesh, take อนิเมชันช่วงเฟรมถูกต้อง (1–49, 1–25)

## ยังค้าง / ยังไม่ได้ทำ
- ยังไม่ได้อัปโหลดเข้า Roblox / ยังไม่มี asset ID (ตอน import ใน Studio ให้ตั้ง unit เป็นเมตร เพื่อให้ได้ขนาดเป็น studs ถูกต้อง)
- สคริปต์ Luau ของอีเวนต์ (ChristmasEventServer/Client + ตัวติดตั้ง Studio) ทำไว้แล้วโดย cloud session เป็น commit `b93e0c5` แต่ push ไม่ได้ — **จะถูกเพิ่มแยกต่างหาก** (ไม่ได้อยู่ใน commit นี้)
- ยังไม่ได้ทดสอบอนิเมชันใน Roblox (rigid skin ต่อชิ้น — ถ้าต้องการให้ข้อพับเนียนขึ้น ต้องทำ weight แบบ blend เพิ่ม)

## ป้ายบอกเวลาอีเวนต์ (เพิ่ม 2026-12-13 รอบ 2)
- ในเกมมีจุดว่าง `Workspace.World.FarmWorld.HappyPigValley.CommunityPlaza.EventPlaza.EventNoticeBoard` (EventConfig `Anchors.EventNoticeBoard = (-24, 0.06, -22)`) อยู่แล้ว → ทำป้ายนี้ไว้วางตรงนั้น
- สร้างด้วย `scripts/xmas_board.py` ในซีนเดียวกัน (collection `XMAS_Board`, ข้อความตัวอย่างใน `XMAS_BoardPreview` ไม่ export; แท็ก `xmas_board` → `xmas_build.py` ไม่ลบ), เรนเดอร์ `xmas_board_render.py`, export `xmas_board_export.py`
- Mesh ใน `EventBoard.fbx` (origin กลางฐาน Z=0, หน้า −Y, vertex color `Col`):
  | ชื่อ | Tris | ใช้ทำอะไร |
  |---|---|---|
  | `EventBoard` | 6,004 | ตัวป้ายทั้งหมด |
  | `EventBoard_Screen` | 2 | กระดานดำ 2.02×1.20 ม. (7.2×4.3 studs) สำหรับ SurfaceGui นับถอยหลัง |
  | `EventBoard_Header` | 2 | แผ่นครีม 1.86×0.28 ม. สำหรับ SurfaceGui ชื่ออีเวนต์ |
  | `EventBoard_ClockHandHour` / `_ClockHandMinute` | 52 / 52 | เข็มนาฬิกา, ท่าพัก = 12 นาฬิกา; มีจุดซ่อนในตัวนาฬิกาให้ bbox centre (= pivot ของ MeshPart) อยู่บนแกนนาฬิกา |
- สคริปต์ `roblox/EventBoardDisplay.client.luau` (LocalScript ใน StarterPlayerScripts): หาป้ายจาก CollectionService tag `SantaEventBoard` หรือชื่อ `SantaSleighEventBoard`, สร้าง SurfaceGui บน Header/Screen, อ่าน attribute บน ReplicatedStorage:
  - `SantaEvent_Active` (bool), `SantaEvent_NextStart`, `SantaEvent_EndsAt` (เวลาแบบ `workspace:GetServerTimeNow()`)
  - รอ: "ซานต้ามาในอีก mm:ss / รอบถัดไป HH:MM น." · ระหว่างอีเวนต์: "ซานต้ามาแล้ว! + เวลาที่เหลือ" · ไม่มี attribute: "เร็วๆ นี้"
  - ถ้าข้อความขึ้นผิดด้าน → แก้ `SCREEN_FACE`; ถ้าเข็มหมุนทวน → `CLOCK_DIR = -1`
- ยังไม่ได้ติดตั้ง/ทดสอบใน Studio และยังไม่ได้ผูกกับสคริปต์ server ของอีเวนต์ (ต้องให้ server ตั้ง 3 attribute ข้างบน)

## คำสั่งแอดมิน เปิดอีเวนต์ทันที (เพิ่ม 2026-12-13 รอบ 3, ติดตั้งใน Studio TeamCreate แล้ว ยังไม่ publish)
- โมดูลใหม่ `ServerScriptService.Services.SantaEventControl` (สำเนา: `assets/christmas/05_SantaSleighEvent/roblox/SantaEventControl.luau`)
  - `StartNow(by, duration)` (30–1800 วิ, ค่าเริ่ม 180) · `Stop(reason)` (แอดมินหยุด = ยกเลิกรอบที่ตั้งเวลาไว้ด้วย) · `ScheduleIn(minutes, by, duration)` (ถึงเวลาแล้วเปิดเอง)
  - ตั้ง attribute บน ReplicatedStorage: `SantaEvent_Active`, `_StartedAt`, `_EndsAt`, `_NextStart`, `_StartedBy` → ป้าย `EventBoardDisplay` อ่านตัวนี้
  - สัญญาณให้สคริปต์ server อีเวนต์: `ServerStorage.SantaEventSignals.StartRequested:Fire(duration, by)` / `StopRequested:Fire(reason)` หรือ `SantaEventControl.Started/Stopped`
- แชต (แอดมินเท่านั้น, ใน Studio ทุกคน): `/santaevent` · `/santaevent 300` · `/santaevent stop` · `/santaevent in 10 [วินาที]` (alias `/xmasevent`, `!santa`)
- แผงแอดมิน (F2 หรือ `/admin`) แท็บ Quick: การ์ด 🎅 "เปิดอีเวนต์เลื่อนซานต้าทันที" (180 วิ) และ "ปิดอีเวนต์เลื่อนซานต้า" → remote `AdminPanelAction` action `SantaEventStart` (param = วินาที) / `SantaEventStop`
- จุดที่แก้ในสคริปต์เดิม (หา "SantaEvent" ในแต่ละไฟล์): `AdminCommandService` (require + branch "4.5 SANTA SLEIGH EVENT" + TextChatCommand `AdminSantaEvent`), `RewardsAndAdminService` (require + 2 action), `RewardsAndAdminUI` (2 การ์ดในรายการ Quick)
- สำรอง: `ServerStorage.Backups.SantaEventAdmin_2026-12-13` — ย้อนกลับ: คัดลอก Source จากสำเนาสำรองกลับไปที่สคริปต์เดิม แล้วลบ `SantaEventControl`

## ติดตั้งในเกม (รอบ 4, 2026-12-13, Studio TeamCreate v509, ยังไม่ publish)
### นำเข้าโมเดล
- อัปโหลด FBX ด้วย Open Cloud (`POST /assets/v1/assets`, Model) แล้ว `InsertService:LoadAsset`
  - SantaSleigh_Assembly 137409803869936 · Reindeer_Rigged 104709346136432 · Santa_Rigged 94313558036565 · DropItem_GiftBox 106414823875695 · DropItem_CandyCane 134892203758188 · EventBoard 88069317497635
- สีจาก vertex colour แสดงใน Roblox ได้เลย (ไม่ต้องมี texture)
- MeshPart ที่ import มามี CFrame หมุน −90° รอบ X → ทุกโมเดลตั้ง `PrimaryPart.PivotOffset` ให้ pivot ตรงกับแกนโลก (ด้านหน้า = −Z = LookVector)
- `EventAssets.SantaSleigh` = ชุด Assembly แต่เปลี่ยนกวางเป็น Reindeer_Rigged (มีกระดูก) วางราก `R_Root` ที่ (0, −0.335, −2.789) จาก Sleigh_Body, scale 1.45 แล้วทั้งชุด `ScaleTo(7)` → ยาว 36.5 studs
- ของดรอป: GiftBox x4 (2.5 studs), CandyCane x4.6 (2.8 studs), part ชื่อ `Mesh`, attribute `Reward` 2 / 1
- ป้าย: x(1/0.28) สูง 12.25 studs, tag `SantaEventBoard`, `ModelStreamingMode = Atomic`
### ระบบ
- `ChristmasEventServer` (server-authoritative)
  - เฟส Waiting → Warning (60 วิ) → Active (180 วิ หรือตามแอดมิน) → Cleanup (120 วิ) → Waiting
  - เปิดเองทุก 30 นาทีตาม `GetServerTimeNow()` ผ่าน `SantaEventControl.StartNow` (แหล่งข้อมูลเดียว); ฟัง `Started/Stopped`
  - `SantaEvent_NextStart` = ค่าที่เร็วกว่าระหว่างรอบที่แอดมินตั้งกับรอบ 30 นาทีถัดไป
  - attribute บน ReplicatedStorage: `SantaEvent_State`, `_PhaseEndsAt`, `_EventStartsAt`, `_EventId`, `_Quota`; ผู้เล่น: `SantaEvent_Collected`
  - ดรอป: สุ่มในวงกลมรัศมี 36 รอบน้ำพุ, raycast ลง (ไม่นับโซน/ของดรอป/ตัวละคร/waypoints), ไม่เอาน้ำ, normal.Y < 0.55, จุดที่สูงกว่า Y 6 (หลังคา/น้ำพุ); ลองได้ 10 ครั้ง
  - วางก้น bounding box ที่จุดชนพื้น, Beam ทอง 45 studs + PointLight, Hitbox 6x6x6 (Touched + ProximityPrompt "เก็บ")
  - เก็บ: เช็คของยังอยู่/ยังไม่ถูกเก็บ, ระยะ HumanoidRootPart ≤ 15, โควตา 20/คน/รอบ (จำตาม UserId ออกแล้วเข้าใหม่ไม่รีเซ็ต)
  - ปรับเวลา Cleanup ตอนทดสอบได้ด้วย attribute `CleanupTime` บนสคริปต์
- `ChristmasEventClient`
  - การ์ดเวลาบนกลางจอ (แตะเพื่อย่อ), แบนเนอร์เตือน, เสียงจาก `EventAssets.Sounds` ถ้ามี
  - กลางคืน: เกมมี `ServerScriptService.World.DayNightService` เขียน Lighting 10 ครั้ง/วิ → client จำค่าจาก server แล้ว blend ไปค่ากลางคืนทุกเฟรม (ClockTime 21.5, Ambient, OutdoorAmbient, Brightness 2, Atmosphere) พอ blend กลับ 0 ค่าของ server กลับมาเอง
  - แสงเหนือ (Beam 4 เส้น), หิมะรอบกล้อง, ParticleEmitter tag `ChristmasSnow` (หรือชื่อมี snow) Rate 120, part tag `ChristmasLight` เป็น Neon + เปิดไฟ
  - ลากเลื่อนบินใน CurrentCamera: Catmull-Rom วงปิด ความเร็วคงที่ 45 วิ/รอบ ตำแหน่งจากเวลา server (ทุกคนเห็นตรงกัน), เอียงตามความเร็วเลี้ยว (สูงสุด 32°), ร่อนลงมาใน 5 วิแรก, ตอน Cleanup บินขึ้นหายใน 8 วิ
  - กวางควบด้วย Bone.Transform (Leg_FL/FR/BL/BR, R_Body, R_Neck, R_Head, R_Tail)
  - เก็บของ: ประกาย + "+N 🍬" ลอยขึ้น
- `EventBoardDisplay`: เลือกหน้าที่จะแสดงข้อความจาก LookVector ของ pivot ป้าย (ไม่ fix หน้า)
### ทดสอบ (Studio Play)
- การ์ดแอดมิน (remote `SantaEventStart` 90 วิ / 40 วิ) → Active, ลากเลื่อนบิน, ท้องฟ้ากลางคืน
- ลากเลื่อนเอียง −24.9°…−7.2° ระหว่างเลี้ยววง
- ของ 5 ชิ้นแรก: ก้นชิ้น = พื้น 3.46 (CircularStonePlaza) ทุกชิ้น
- ระยะ: ตัวละครอยู่ห่าง 40 studs แต่มี part แตะ hitbox → ไม่ได้ของ
- เดินชน: เก็บได้ 20 ชิ้น หลังจากนั้นเก็บต่ออีก 3 ครั้งไม่ได้; RewardGranted ยิง 20 ครั้ง
- Cleanup: ลากเลื่อนบินออกแล้วหาย, แสงเหนือหาย, ค่า Lighting ของ client = server (18.82 / 18.83), ของหายหมด, กลับ Waiting พร้อมรอบถัดไป
- ตั้งเวลา `ScheduleIn` → Warning → Active เอง
- ไม่มี script error ใน Output
- ภาพ: `assets/christmas/05_SantaSleighEvent/renders/roblox/01–05`
### ค้าง
- สกุลรางวัล: CandyCanes (ชั่วคราว ไม่ save) หรือ Coins → ต่อ `ChristmasEventServer.RewardGranted`
- เสียง: ใส่ Sound ชื่อ `JingleBells`, `HoHoHo`, `Collect` ใน `ReplicatedStorage.EventAssets.Sounds` ระบบจะเล่นเอง
- Santa ในลากเลื่อนเป็นท่านิ่งจาก Assembly (Santa_Rigged อัปโหลดไว้แล้วถ้าจะทำท่าโบกมือ)
- publish ให้ผู้ใช้กดเอง

## วิธีทำต่อ
1. เปิด Blender + เปิด server ของ add-on "MCP for Blender" (พอร์ต 9876)
2. `python ChristmasSleighEvent\scripts\blender_live.py D:/ModelPigHappyPigFarm/ChristmasSleighEvent/scripts/xmas_build.py` (สร้างใหม่) → `xmas_render.py` (ภาพตรวจ) → `xmas_export.py` (FBX + save .blend)
3. ปรับรูปร่างแก้ใน `xmas_build.py` (แต่ละโมเดลออกแบบในหน่วย design แล้วสเกลใน `Model.finish`; งบ tris คุมด้วย `DET[0]` ต่อโมเดล)
