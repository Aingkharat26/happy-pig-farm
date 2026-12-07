# Hand-off — P025 Christmas Magic Sleigh Pig (Limited) — 2026-12-07

## สรุป
หมู Limited ตัวใหม่ **P025_SleighPig** แปลงร่างได้ 2 ฟอร์มใต้ Root เดียวกัน: หมูชิบิใส่หมวกซานต้า/หมวกนักบิน/แว่นทอง/ผ้าพันคอ/เป้ของขวัญ ⇄ รถเลื่อนเวทมนตร์สีแดงขอบทอง (หมูนั่งด้านหน้า เห็นหัวและตัวท่อนบน ไม่มีหมูซ้ำ)
สร้างสดใน Blender ที่เปิดอยู่ (ผ่าน socket 127.0.0.1:9876) ด้วยสคริปต์ทั้งหมด สร้างใหม่ได้จากสคริปต์

- ID ใช้ **P025** เพราะ P024 = Frost Knight Pig (ยังรออนุมัติ)
- ไฟล์ทั้งหมดอยู่ที่ `assets/pigs/SleighPig/` (ต้นฉบับบนเครื่อง: `D:\ModelPigHappyPigFarm\P025_SleighPig`)

## โมเดลและริก
- Mesh 3 ชิ้น: `P025_PigForm`, `P025_SleighForm`, `P025_FX_Rings` (ทุกชิ้นต่ำกว่า 20k tris ต่อ mesh ของ Roblox)
- รวมประมาณ **26k tris** เกินเป้า 5–10k ในสเปก (สเปกเขียนว่า "ขึ้นกับคุณภาพงาน") ถ้าต้องการเบากว่านี้ ทำ LOD แยกได้ภายหลัง
- Texture atlas 1024: `textures/T_P025_*` (Color, Metalness, Roughness, EmissiveColor, EmissiveMask)
- Transforms applied, ริกชื่อ `P025_Rig` มีกระดูก VFX: Transform_Center, Snow_Emitter, Trail_Left/Right, Lantern_Left/Right

## แอนิเมชัน (30 FPS, อยู่กับที่)
| Clip | เฟรม | Markers |
|---|---|---|
| Pig_Idle | 0–60 (loop) | – |
| Pig_Run | 0–24 (loop) | – |
| Pig_AirRun | 0–30 (loop) | – |
| Transform_ToSleigh | 0–36 | TransformStart 0, SwapToSleigh 12, FlightStart 36, TransformEnd 36 |
| Sleigh_Fly | 0–36 (loop) | – |
| Transform_ToPig | 0–18 | TransformBack 0, SwapToPig 6, TransformEnd 12 |
| Full_Transform_Loop | 0–96 (3.2 วิ, loop) | TransformStart 6, SwapToSleigh 18, FlightStart 42, TransformBack 78, SwapToPig 84, TransformEnd 90 |

`P025_Clips.json` = ข้อมูลทุกเฟรม (delta ใน armature space) ที่ใช้สร้าง KeyframeSequence ใน Roblox

## Exports
- `exports/P025_SleighPig_Rigged.fbx` (ริก + mesh), `exports/P025_SleighPig_AllClips.glb` (ทุกคลิป)
- FBX แยกคลิปทั้ง 7 ไฟล์ และวิดีโอในเกม (20 MB) อยู่บนเครื่องเท่านั้น (`P025_SleighPig\exports\fbx_clips\`, `renders\P025_Roblox_Ingame_Transform.mp4`) ไม่ได้ใส่ใน repo เพราะไฟล์ใหญ่
- `P025_SleighPig.blend` = ไฟล์แก้ไขได้ (ริก, actions, NLA)

## Roblox (Place 117448148254928, บันทึก TeamCreate Version 416)
- Template: `ServerStorage.AssetTemplates.Pigs.Limited.P025_SleighPig` (Mesh asset `74851163413493`)
  - AnimSaves มี KeyframeSequence ครบ 7 คลิป พร้อม KeyframeMarker
  - VFX: SnowFall, IceTrail (Trail) + IceStreak (Beam) + FrostSparkle, MagicSwirl/MagicBurst/SnowBurst, MagicGlow (PointLight), MagicPillar (Beam), LanternLight + LanternSparkle
  - สีตามสเปก: วงแหวน #FFD76A, น้ำแข็ง #65DFFF, หิมะ #FFFFFF
- Controller: `ReplicatedStorage.Shared.Modules.SleighPigController`
  - `new(model)`, `Play(name, fade)`, `SetState("Idle"|"Run"|"AirRun"|"Fly"|"Showcase")`, `TransformToSleigh()`, `TransformToPig()`, `Toggle()`, `Start()/Stop()/Destroy()`
  - Events: `MarkerReached`, `FormChanged`; สลับการแสดงผลร่างที่ marker SwapToSleigh / SwapToPig (ตอนแสงสว่างที่สุด)
  - เคารพ attribute `Workspace.PigSpecialEffects`
- Texture IDs: Color `102111395754674`, Metal `83619588303293`, Rough `84947539185637`, Emissive `116418715002378`; VFX Snowflake `124099737920812`, Glow `81057301838675`, Sparkle `135691831476461`, IceStreak `70481746034386`
- ทดสอบใน Play mode แล้ว: วงจรแปลงร่าง, markers, หิมะ, โคม, หมูนั่งในรถเลื่อน ทำงานถูกต้อง (`renders/sheet_roblox_video.png`)

## ยังไม่ได้ทำ (รอคำสั่ง)
- **ยังไม่ได้เพิ่มใน PigBreedRegistry** และยังไม่ได้ต่อเข้ากับ `ImportedPigSkin` ของฟาร์ม (ชื่อคลิปไม่ตรงกับ 01_Idle/02_Walk/03_Run ของระบบเดิม)
- LOD เบา (5–10k tris) ถ้าต้องการ

## วิธีสร้างใหม่ / แก้ไข
1. `python scripts\blender_live.py scripts\build_p025.py` (Blender เปิดอยู่ + addon MCP)
2. `python scripts\blender_live.py scripts\animate_p025.py` → ได้ actions + `P025_Clips.json`
3. `scripts\export_p025.py` → exports
4. `python scripts\gen_install_p025.py` → `roblox\install_clip_*.lua`; แพ็คเป็น rbxm (`roblox\P025_Install.rbxm`) แล้วรันใน Studio

## ข้อควรระวัง
- FBX importer ของ Roblox ทิ้งกระดูกที่ไม่มี weight (กระดูก VFX) → installer สร้าง Bone ใหม่เอง
- SurfaceAppearance จาก importer ผิด (โมเดลเป็นสีเทา) → installer ตั้ง texture ID เอง
- Edit mode ของ Studio บางครั้ง yield ไม่ทำงาน ("Target is not reachable") → กด Play แล้วหยุด 1 รอบ

## อัปเดต 2026-12-07 (รอบ 2): หมูลากรถเลื่อนอยู่ด้านหน้า
ตามที่ผู้ใช้ขอ ตอนแปลงร่างหมูจะ**ไม่นั่งในรถเลื่อนแล้ว** แต่กระโดดไปอยู่หน้ารถเลื่อนและวิ่งกลางอากาศลากรถ (แบบกวางเรนเดียร์)
- โมเดล: เพิ่มสายรัดตัวสีทอง + ห่วงทองที่ตัวหมู, ห่วงทองที่หน้ารถเลื่อน และสายจูงสีแดง 2 เส้น (อยู่ใน mesh `P025_SleighForm` จึงเห็นเฉพาะร่างรถเลื่อน) สายจูงผูก weight ไล่จาก `SleighFront` ไป `BodyCore` จึงยืดตามระยะหมูกับรถเลื่อน
- เลย์เอาต์ร่างรถเลื่อน: รถเลื่อนเลื่อนไปข้างหลัง +1.00, หมูไปข้างหน้า 1.35 และสูงขึ้น 0.12 (`PULL_BACK/PULL_FWD/PULL_UP` ใน `build_p025.py` และ `animate_p025.py` ต้องตรงกัน)
- แอนิเมชัน: `Transform_ToSleigh` หมูกระโดดไปข้างหน้าหลัง SwapToSleigh แล้วรถเลื่อนประกอบตัวด้านหลัง; `Sleigh_Fly` หมูวิ่งกลางอากาศ (รอบ 1.2 วิ) ลากรถ; `Transform_ToPig` ทั้งคู่เลื่อนกลับมาตรงกลางขณะรถเลื่อนพับ markers เวลาเดิมทั้งหมด
- กระดูก VFX `Snow_Emitter`, `Trail_Left/Right` ย้ายไปเป็นลูกของ `SleighForm` (หิมะและ trail ตามรถเลื่อน) ทั้งใน rig และ installer
- tris รวม 27,144 (Pig 18,360 / Sleigh 7,632 / FX 1,152)
- Roblox: อัปโหลด FBX revision ใหม่ของ asset `74851163413493`, ติดตั้ง template + 7 คลิป + controller ใหม่ ทดสอบใน Play แล้ว (`renders/P025_Roblox_PullFly.jpg`, `renders/P025_Roblox_PullTransform.jpg`) เซฟ TeamCreate **v417**
## อัปเดต 2026-12-07 (รอบ 3): นำ P025 ลงเกม + เสกจากหน้า admin ได้ (TeamCreate v418)
- `ReplicatedStorage.Shared.Config.PigBreedRegistry`: เพิ่มแถว `P025 / SleighPig / Christmas Magic Sleigh Pig / หมูรถเลื่อนเวทมนตร์คริสต์มาส / Limited / ★6 / ⚡100 / Limited Event`, ModelReference `P025_SleighPig`, BodyScale `2.8` (รอบ 4: ผู้ใช้ขอให้ใหญ่กว่าหมูปกติ 1 เท่า = สูงประมาณ 2 เท่าของ Pink Pig โตเต็มวัย 3.05 studs; P025 สูง 2.2 studs ที่สเกล 1, TeamCreate v419), AnimationProfile `SleighTransformer`, SpecialMotion `SleighTransform`, IsObtainable = true
  - หน้า admin (จัดการหมู) ดึงรายการจาก registry อัตโนมัติ จึงมีการ์ด `🛷 [P025]` สีแดงพร้อมปุ่มเสก (`RewardsAndAdminUI` เพิ่มไอคอน/สีการ์ด)
- `ReplicatedStorage.Shared.Modules.ImportedPigSkin`: รองรับหมูสองร่าง — ถ้า AnimSaves มี `Transform_ToSleigh` + `Sleigh_Fly` จะใช้ `stepSleigh`
  - Idle/กิน/นอน → `Pig_Idle`, เดิน/วิ่ง → `Pig_Run` (ปรับความเร็ว), Happy/Jump/Excited → `Pig_AirRun`
  - action `SleighShow` (7.2 วิ) → `Transform_ToSleigh` → `Sleigh_Fly` → `Transform_ToPig`; ถ้าโดนขัดจังหวะตอนเป็นรถเลื่อนจะเล่น `Transform_ToPig` ก่อนเสมอ
  - สลับร่าง/วงแหวน/หิมะ/trail/โคม ตาม KeyframeMarker ของคลิป (กฎเดียวกับ `SleighPigController`)
- `ReplicatedStorage.Shared.Config.PigAnimationConfig`: เพิ่ม clip/action `SleighShow` (Duration 7.2)
- `ServerScriptService.Pigs.PigAI`: P025 แปลงร่างเองเป็นระยะเหมือน P023 (ใช้ `AeroJetFirstDelay` / `AeroJetCooldown` เดิม, action `SleighShow`)
- ทดสอบใน Play: เสกผ่าน `AdminPanelAction GivePig` → รับจาก Mail → หมูเกิดในฟาร์ม, เล่น SleighShow แล้วกลับเป็นหมู ไม่มี error จากสคริปต์