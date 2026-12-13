# Plaza Event Transformation — น้ำพุ ↔ ต้นคริสต์มาส (2026-12-13)

สถานะ: ติดตั้งใน Studio แล้ว (TeamCreate v515) **ยังไม่ publish**

## สรุป
ลานกลาง CommunityPlaza เปลี่ยนจากน้ำพุ PigFountain เป็นต้นคริสต์มาสยักษ์ (สูง 32 studs) พร้อมแอนิเมชัน 4 ขั้น
ผูกกับอีเว้นท์ซานต้า 30 นาที: ต้นไม้ขึ้นเมื่อ `SantaEvent_State` = Warning/Active, กลับเป็นน้ำพุทันทีที่อีเว้นท์จบ (Cleanup/Waiting)

| ขั้น | เดินหน้า (น้ำพุ → ต้นไม้) | ถอยกลับ (ต้นไม้ → น้ำพุ) |
|---|---|---|
| 1 | 0.0–1.8s น้ำพุจมลง 18 studs (Quad.In) + WaterSplash + StoneRumble, ปิดน้ำ | 0.0–1.2s ของประดับหดหาย (Back.In, หน่วง 0.04s), ปิดไฟ |
| 2 | 1.4–2.6s ฝาวงแหวนหิน 8 ชิ้นโผล่ขึ้นแล้วพับเปิด + วงแสงทองบนพื้น + GoldenVortex + MagicChime | 1.0–3.0s ฝาเปิด, vortex เบาๆ, ต้นไม้หมุน −360° ย่อ 1→0.25 จม 15 studs |
| 3 | 2.2–4.4s ต้นไม้ลอยขึ้น หมุน 360° ขยาย 0.25→1 (Back.Out) + TreeWhoosh, ฝาปิดใต้ฐาน | 2.8–5.0s น้ำพุลอยกลับ (Back.Out), ฝาปิดแล้วจมลง, WaterSplash + เปิดน้ำ |
| 4 | 4.4s StarBurst ที่ดาว + FestiveBell + ไฟ Neon/PointLight เปิด; 4.5s+ ของประดับเด้งทีละชิ้น 0.06s (SnowPiles → BenchGarlands → Gifts) + PopSparkle + PopSfx | — |

## ตำแหน่งในเกม (Studio)
- `Workspace.PlazaEventSystem` (Model, Persistent)
  - `CenterPoint` (-10.36, 3.50, 13.03) = พื้นกลางลาน
  - `FountainModel` = **ObjectValue** → `CommunityPlaza.PigFountain` (ไม่ได้ย้ายน้ำพุ เพราะ WorldBuilder/SeasonSwitcher อ้างชื่อเดิม)
  - `FountainExtra` = ObjectValue → `SeasonOverlay_Christmas.PlazaFountain_ChristmasOverlay` (เคลื่อนตามน้ำพุ)
  - `ChristmasTreeModel` (PrimaryPart `Root` ที่ฐานกลาง, `StarTopper` + StarLight, `Lights` = LightBulb_Warm/Red/Green/Blue + PointLight 12 ดวง)
  - `TrapdoorRing` (Trapdoor_Seg1..8, Trapdoor_Center, Trapdoor_Pit)
  - `EventProps/Gifts` (ของขวัญ 10 + หมูตุ๊กตา 2), `SnowPiles` (12), `BenchGarlands` (4 ม้านั่ง)
- `ReplicatedStorage.Events.PlazaTransformEvent` (RemoteEvent)
- `ReplicatedStorage.VFX.PlazaTransition`: WaterSplash, GoldenVortex, StarBurst, PopSparkle
- `ReplicatedStorage.SFX.PlazaTransition`: StoneRumble 9118666839, MagicChime 9116395089, TreeWhoosh 9114374049, FestiveBell 9114826043, PopSfx 106984966606682
- `ServerScriptService.PlazaTransformServer` (Script) + ลูก `PlazaTransformService` (ModuleScript)
- `StarterPlayer.StarterPlayerScripts.PlazaTransformClient` (LocalScript)
- repo: `src/Server/Events/PlazaTransformService.luau`, `PlazaTransformServer.server.luau`, `src/Client/Events/PlazaTransformClient.client.luau`

## Asset IDs
ChristmasTreeModel 92874280695801 · TrapdoorRing 93732217605318 · EventProps 135925111574057 · ตัวติดตั้งสคริปต์ 85777124907797

## วิธีทดสอบ
- Studio Play → เลือก `ServerScriptService.PlazaTransformServer` → ติ๊ก attribute `TestChristmasMode` (true = ต้นไม้, false = น้ำพุ)
- แอดมิน (attribute `IsGameAdmin`) หรือใน Studio พิมพ์แชท `/plaza on`, `/plaza off`, `/plaza toggle`
- โค้ดอื่นบน server: `require(ServerScriptService.PlazaTransformServer.PlazaTransformService).SetPlazaState(true)`

## ทดสอบแล้ว
- Play: เดินหน้า/ถอยกลับหลายรอบ ไม่มี error; วัดค่าทุก 0.3s: น้ำพุจม 0→1.8s, pit โผล่ 1.0s, ฝาพับ 1.4–2.6s, ต้นไม้ 2.2–4.4s (scale 0.25→1, overshoot 1.07 แล้วกลับ 1.00), ดาว Neon 4.4s, ของขวัญเด้งครบ, จบที่ y/scale เดิมทุกรอบ (ไม่ drift)
- ผู้เล่นยืนห่างกลาง 5 studs → ถูกดันออกไป 16.00 studs; หลังจบ foliage CanCollide = true, PlazaTransitioning = false
- ภาพ: `assets/christmas/06_PlazaTransform/renders/roblox/01–05`, Blender `renders/blender/01–04`

## ข้อควรรู้
- server จอดของที่ซ่อนไว้ใต้ดิน 80 studs หลังทุกการเปลี่ยน; client แอนิเมตเองแบบ local แล้วจบตำแหน่งเดียวกัน
- ผู้เล่นที่เข้าเกมกลางทาง snap ตาม `Workspace.PlazaChristmasMode` ทันที (ไม่เล่นแอนิเมชัน)
- ใน Edit mode ต้นไม้/ของประดับวางทับน้ำพุอยู่ (ตำแหน่ง Home) — ตอนรันเกม server จะซ่อนเอง
- กองหิมะ/พวงม้านั่ง ไม่ชน (เดินผ่านได้); ต้นไม้ ฐาน ฝาวงแหวน ของขวัญ ชน
- ถอนการติดตั้ง: ลบ instance ใหม่ตามรายการด้านบน (น้ำพุ/ม้านั่งเดิมไม่ได้แก้ใน Edit) — โน้ตอยู่ที่ `ServerStorage.Backups.PlazaTransformInstall_2026-12-13`

## Setup checklist: Blender → Roblox
1. `assets/christmas/06_PlazaTransform/blender/plaza_build.py` สร้างทุกชิ้นใน scene `PlazaTransform` (หน่วย 1 = 1 stud, origin ฐานกลาง (0,0,0), scale 1, vertex colour `Col`)
   รัน: `python ChristmasSleighEvent/scripts/blender_live.py PlazaTransform/scripts/plaza_build.py` → `plaza_preview.py` → `plaza_export.py`
2. Export 1 FBX ต่อกลุ่ม (`-Z forward`, `Y up`, triangulate, SRGB vertex colour): `ChristmasTreeModel.fbx` (35.9k tris, 10 mesh, ทุก mesh < 20k), `TrapdoorRing.fbx` (1.4k), `EventProps.fbx` (15.7k, 26 mesh)
3. อัปโหลดเป็น Model (Open Cloud) → `InsertService:LoadAsset` → ได้ขนาดจริง 1:1 studs ไม่หมุน
4. ใส่ `Root` part ที่ (0,0,0) เป็น PrimaryPart แล้ว `PivotTo(CenterPoint)`; ตั้ง attribute `HomePivot`
5. EventProps: เลื่อนทั้งก้อนไปที่ CenterPoint แล้วแยกทีละชิ้นเป็น Model (WorldPivot = ฐานกลาง bbox, attribute `HomePivot`); พวงม้านั่งโคลน 4 ชุดไปวางบนพนักพิง (ฝั่ง +Z ของม้านั่ง)
6. ตั้ง attribute `PlazaCollide = true` ให้ชิ้นที่ต้องชน
